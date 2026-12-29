/* SPDX-License-Identifier: GPL-2.0-or-later
 * QEMU-only, one sequential mailbox. Loop TX n into RX n+8.
 * No peer protocol, camera commands or external transport.
 */
#include "phase23_board.c"
#include "hw/irq.h"
#include "ui/console.h"
#include <zlib.h>
#include "ui/input.h"
#include "hw/sd/sdhci.h"
#include "hw/sd/sd.h"
#include "hw/qdev-properties-system.h"
#include "system/block-backend.h"
#include "system/blockdev.h"

#define PANEL_WIDTH 960
#define PANEL_HEIGHT 540
#define FRAME_BYTES (PANEL_WIDTH * PANEL_HEIGHT * 4)
#define PRESENT_TEST_FRAME 0x514c4344

typedef struct {
    P23 parent;
    MemoryRegion loop, shared;
    MemoryRegion sd_dma, sd_window, sd_extra;
    uint8_t keys[32];
    unsigned next_key, key_count;
    QemuConsole *console;
    bool dirty;
    qemu_irq rx[8];
    uint32_t payload[9];
    unsigned words, channel, received, sent;
    bool owned, addressed, configured, pending;
} LoopBoard;

/* Test controls on the QEMU console. Return one key with each display ACK. */
static void pt1_key(DeviceState *dev, QemuConsole *src, InputEvent *event)
{
    LoopBoard *b = (LoopBoard *)qdev_get_machine();
    InputKeyEvent *key = event->u.key.data;
    static const int codes[] = {
        Q_KEY_CODE_M, Q_KEY_CODE_RET, Q_KEY_CODE_D, Q_KEY_CODE_UP,
        Q_KEY_CODE_DOWN, Q_KEY_CODE_LEFT, Q_KEY_CODE_RIGHT, Q_KEY_CODE_S,
        Q_KEY_CODE_ESC, Q_KEY_CODE_SPC,
    };
    if (!key->down || b->key_count >= ARRAY_SIZE(b->keys)) {
        return;
    }
    int code = qemu_input_key_value_to_qcode(key->key);
    for (unsigned i = 0; i < ARRAY_SIZE(codes); i++) {
        if (codes[i] == code) {
            b->keys[(b->next_key + b->key_count++) % ARRAY_SIZE(b->keys)] = i + 1;
            break;
        }
    }
}

static const QemuInputHandler pt1_keys = {
    .name = "PT1 test controls",
    .mask = INPUT_EVENT_MASK_KEY,
    .event = pt1_key,
};

/* This lab substitutes an SD card for the original tree's Broadcom SDIO child.
 * Limit the SD controller's DMA view to the guest RAM slice of dma-offset[0].
 * Extension words retain writes only. They model no voltage or clock behavior.
 */
static void pt1_sd(LoopBoard *b, DeviceState *gic)
{
    DriveInfo *di = drive_get(IF_SD, 0, 0);
    DeviceState *host = qdev_new(TYPE_SYSBUS_SDHCI);
    DeviceState *card = qdev_new(TYPE_SD_CARD);
    memory_region_init(&b->sd_dma, OBJECT(b), "pt1.sd-dma", 1ULL << 32);
    memory_region_init_alias(&b->sd_window, OBJECT(b), "pt1.sd-dma-ram",
                             &b->parent.uart.dram, 0, 212 * MiB);
    memory_region_add_subregion(&b->sd_dma, 0x47800000, &b->sd_window);
    object_property_set_link(OBJECT(host), "dma", OBJECT(&b->sd_dma), &error_fatal);
    qdev_prop_set_uint8(host, "sd-spec-version", 3);
    sysbus_realize_and_unref(SYS_BUS_DEVICE(host), &error_fatal);
    sysbus_mmio_map(SYS_BUS_DEVICE(host), 0, 0x17830000);
    sysbus_connect_irq(SYS_BUS_DEVICE(host), 0, qdev_get_gpio_in(gic, 97));
    memory_region_init_ram(&b->sd_extra, NULL, "pt1.sd-extra", 0x200, &error_fatal);
    memory_region_add_subregion(get_system_memory(), 0x17830100, &b->sd_extra);
    if (di) {
        qdev_prop_set_drive_err(card, "drive", blk_by_legacy_dinfo(di), &error_fatal);
    }
    qdev_realize_and_unref(card, qdev_get_child_bus(host, "sd-bus"), &error_fatal);
}

/* Local diagnostic scanout only, unrelated to Nikon's LCD controller. */
static void panel_update(void *opaque)
{
    LoopBoard *b = opaque;
    if (b->dirty) {
        b->dirty = false;
        dpy_gfx_update_full(b->console);
    }
}

static const GraphicHwOps panel_ops = { .gfx_update = panel_update };

static void present(LoopBoard *b)
{
    DisplaySurface *ds = qemu_console_surface(b->console);
    uint8_t *ram = memory_region_get_ram_ptr(&b->shared);
    assert(surface_width(ds) == PANEL_WIDTH && surface_height(ds) == PANEL_HEIGHT);
    assert(surface_stride(ds) == PANEL_WIDTH * 4);
    memcpy(surface_data(ds), ram, FRAME_BYTES);
    b->payload[8] = crc32(0, (uint8_t *)surface_data(ds), FRAME_BYTES);
    b->payload[6] = 0;
    if (b->key_count) {
        b->payload[6] = b->keys[b->next_key];
        b->next_key = (b->next_key + 1) % ARRAY_SIZE(b->keys);
        b->key_count--;
    }
    b->dirty = true;
    if (b->sent <= 50) {
        error_report("pt1 frame bytes=%d crc=%08x", FRAME_BYTES, b->payload[8]);
    }
}

static MemTxResult loop_read(void *opaque, hwaddr off, uint64_t *value,
                             unsigned size, MemTxAttrs attrs)
{
    LoopBoard *b = opaque;
    if (off == 0x900 && size == 1) {
        *value = b->owned ? 0xff : 0;
    } else if (off == 0x100 && size == 1) {
        *value = b->owned;
    } else if (b->pending && off == 0xa0 + 4 * b->channel && size == 2) {
        *value = 0x100;
    } else if (b->pending && off >= 0x140 && off < 0x164 &&
               size == 4 && !(off & 3)) {
        *value = b->payload[(off - 0x140) / 4];
    } else {
        error_report("loop rejected read +0x%" PRIx64 " size=%u", off, size);
        return MEMTX_ERROR;
    }
    return MEMTX_OK;
}

static MemTxResult loop_write(void *opaque, hwaddr off, uint64_t val,
                              unsigned size, MemTxAttrs attrs)
{
    LoopBoard *b = opaque;
    if (b->pending && off == 0x114 && size == 2 && val == (1u << (8 + b->channel))) {
        qemu_irq_lower(b->rx[b->channel]);
        b->pending = b->owned = b->addressed = b->configured = false;
        b->words = 0;
        b->received++;
        if (b->received <= 50) {
            error_report("loop clear channel=%u total=%u", b->channel, b->received);
        }
    } else if (!b->owned && off == 0x100 && size == 1 && val == 1) {
        b->owned = true;
    } else if (b->owned && !b->pending && off == 0x110 && size == 1 &&
               val && val <= 128 && !(val & (val - 1))) {
        b->channel = ctz32(val);
        b->addressed = true;
    } else if (b->addressed && !b->pending && off == 0x104 && size == 1 && val == 4) {
        b->configured = true;
    } else if (b->configured && !b->pending && b->words < 9 &&
               off == 0x140 + 4 * b->words && size == 4) {
        b->payload[b->words++] = val;
    } else if (!b->pending && b->words == 9 && off == 0x108 && size == 1 && val == 1) {
        b->pending = true;
        b->sent++;
        if (b->channel == 7 && b->payload[0] == PRESENT_TEST_FRAME &&
            b->payload[1] == FRAME_BYTES) {
            present(b);
        }
        if (b->sent <= 50) {
            error_report("loop send channel=%u total=%u", b->channel, b->sent);
        }
        qemu_irq_raise(b->rx[b->channel]);
    } else {
        error_report("loop rejected write +0x%" PRIx64 " size=%u", off, size);
        return MEMTX_ERROR;
    }
    return MEMTX_OK;
}

static const MemoryRegionOps loop_ops = {
    .read_with_attrs = loop_read, .write_with_attrs = loop_write,
    .endianness = DEVICE_LITTLE_ENDIAN,
    .valid = { .min_access_size = 1, .max_access_size = 4 },
};

static void loop_reset(MachineState *m, ResetType type)
{
    LoopBoard *b = (LoopBoard *)m;
    p23_reset(m, type);
    p23_reg(Z63_GIC_DIST_BASE + 0x6000 + 8 * 129, 3);
    b->key_count = b->next_key = 0;
    b->pending = b->owned = b->configured = b->addressed = false;
    b->words = b->sent = b->received = 0;
    for (unsigned i = 0; i < 8; i++) {
        qemu_irq_lower(b->rx[i]);
        p23_reg(Z63_GIC_DIST_BASE + 0x6000 + 8 * (47 + i), 3);
    }
}

static void loop_init(MachineState *m)
{
    LoopBoard *b = (LoopBoard *)m;
    bool ambiguous = false;
    p23_init(m);
    Object *gic = object_resolve_path_type("", TYPE_ARM_GICV3, &ambiguous);
    if (!gic || ambiguous || m->ram_size != 212 * MiB) {
        error_report("expected pt1 and one GICv3");
        exit(1);
    }
    for (unsigned i = 0; i < 8; i++) {
        b->rx[i] = qdev_get_gpio_in(DEVICE(gic), 15 + i);
    }
    memory_region_init_ram(&b->shared, NULL, "pt1.share_mem", 0xfff000, &error_fatal);
    memory_region_add_subregion(get_system_memory(), 0xa14c00000ULL, &b->shared);
    b->console = graphic_console_init(NULL, 0, &panel_ops, b);
    qemu_console_resize(b->console, PANEL_WIDTH, PANEL_HEIGHT);
    qemu_input_handler_register(NULL, &pt1_keys);
    pt1_sd(b, DEVICE(gic));
    memory_region_init_io(&b->loop, OBJECT(m), &loop_ops, b, "pt1.ipcu-loop", 4096);
    memory_region_add_subregion_overlap(get_system_memory(), 0x0c851000, &b->loop, 1);
}

static void loop_class(ObjectClass *oc, const void *data)
{
    MachineClass *mc = MACHINE_CLASS(oc);
    mc->desc = "Z50 II pt1 GPL Linux with local IPCU loopback";
    mc->init = loop_init;
    mc->reset = loop_reset;
    mc->default_ram_size = 212 * MiB;
}

static const TypeInfo loop_info = {
    .name = MACHINE_TYPE_NAME("z50ii-pt1"),
    .parent = MACHINE_TYPE_NAME("z50ii-gpl"),
    .instance_size = sizeof(LoopBoard),
    .class_init = loop_class,
};
static void loop_register(void)
{
    type_register_static(&loop_info);
}
type_init(loop_register)
