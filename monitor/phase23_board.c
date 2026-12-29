/* SPDX-License-Identifier: GPL-2.0-or-later
 * Compile alongside the pinned local Z63 translation unit for its UART only.
 * A Linux test fixture. No flash, RTOS, device passthrough or camera firmware.
 */
#include "nikon-z63.c"
#include "target/arm/internals.h"

typedef struct {
    NikonZ63State uart;
    MemoryRegion rtc, power, ipcu;
    uint64_t start;
    unsigned rx, tx;
    bool reject_clock;
    unsigned ipc_reads, ipc_writes;
} P23;

static uint64_t p23_read(void *opaque, hwaddr off, unsigned size)
{
    return 0;
}

static void p23_halt(void *opaque, hwaddr off, uint64_t value, unsigned size)
{
    P23 *p = opaque;
    if (!off && size == 4 && value == 0x544c4148) {
        error_report("P23 HALT ipcu_reads=%u ipcu_writes=%u",
                     p->ipc_reads, p->ipc_writes);
        qemu_system_shutdown_request(SHUTDOWN_CAUSE_GUEST_SHUTDOWN);
    }
}

static const MemoryRegionOps p23_power_ops = {
    .read = p23_read, .write = p23_halt, .endianness = DEVICE_LITTLE_ENDIAN,
};

/* Observe accesses without claiming a peer or fabricating a successful reply. */
static MemTxResult p23_ipc_read(void *opaque, hwaddr off, uint64_t *data,
                               unsigned size, MemTxAttrs attrs)
{
    P23 *p = opaque;
    *data = 0;
    if (p->ipc_reads++ == 0) {
        error_report("P23 IPCU read rejected at +0x%" PRIx64, off);
    }
    return MEMTX_ERROR;
}

static MemTxResult p23_ipc_write(void *opaque, hwaddr off, uint64_t val,
                                unsigned size, MemTxAttrs attrs)
{
    P23 *p = opaque;
    if (p->ipc_writes++ == 0) {
        error_report("P23 IPCU write rejected at +0x%" PRIx64, off);
    }
    return MEMTX_ERROR;
}

static const MemoryRegionOps p23_ipc_ops = {
    .read_with_attrs = p23_ipc_read, .write_with_attrs = p23_ipc_write,
    .endianness = DEVICE_LITTLE_ENDIAN,
};

static bool p23_reject_get(Object *obj, Error **errp)
{
    return ((P23 *)obj)->reject_clock;
}

static void p23_reject_set(Object *obj, bool value, Error **errp)
{
    ((P23 *)obj)->reject_clock = value;
}

/* Probe only. The clock generator has no working PLL or frequency model. */
static MemTxResult p23_clock_read(void *opaque, hwaddr off, uint64_t *data,
                                  unsigned size, MemTxAttrs attrs)
{
    P23 *p = opaque;
    bool reject = p->reject_clock || (off != 0 && off != 0xa0) || size != 4;
    error_report("P23 CGN read +0x%" PRIx64 " size=%u %s", off, size,
                 reject ? "rejected" : "zero fixture");
    *data = 0;
    return reject ? MEMTX_ERROR : MEMTX_OK;
}

static MemTxResult p23_clock_write(void *opaque, hwaddr off, uint64_t value,
                                   unsigned size, MemTxAttrs attrs)
{
    error_report("P23 CGN write rejected +0x%" PRIx64, off);
    return MEMTX_ERROR;
}

static const MemoryRegionOps p23_clock_ops = {
    .read_with_attrs = p23_clock_read, .write_with_attrs = p23_clock_write,
    .endianness = DEVICE_LITTLE_ENDIAN,
};

static void p23_reg(hwaddr addr, uint32_t value)
{
    uint32_t le = cpu_to_le32(value);
    cpu_physical_memory_write(addr, &le, sizeof(le));
}

static void p23_reset(MachineState *machine, ResetType type)
{
    P23 *p = (P23 *)machine;
    ARMCPU *cpu = p->uart.cpu[0];
    qemu_devices_reset(type);
    cpu_reset(CPU(cpu));
    /* Virtual initial conditions only. Group 1 and routing to affinity 3. */
    p23_reg(Z63_GIC_DIST_BASE, 0x52);
    for (unsigned i = 1; i < Z63_GIC_NUM_IRQ / 32; i++) {
        p23_reg(Z63_GIC_DIST_BASE + 0x80 + 4 * i, UINT32_MAX);
    }
    p23_reg(Z63_GIC_DIST_BASE + 0x6000 + 8 * (32 + p->rx), 3);
    p23_reg(Z63_GIC_DIST_BASE + 0x6000 + 8 * (32 + p->tx), 3);
    p->uart.uart_reg[0][0] = 1;
    cpu->env.xregs[0] = p->start + 16 * MiB;
    cpu->env.xregs[1] = cpu->env.xregs[2] = cpu->env.xregs[3] = 0;
    cpu->env.pc = p->start;
    error_report("P23 entry=0x%" PRIx64 " dtb=0x%" PRIx64 " EL%d",
                 p->start, cpu->env.xregs[0], arm_current_el(&cpu->env));
}

static void p23_init(MachineState *m)
{
    P23 *p = (P23 *)m;
    NikonZ63State *s = &p->uart;
    MemoryRegion *mem = get_system_memory();
    Object *cpu = object_new(m->cpu_type);
    g_autofree char *dt = NULL;
    gsize len;
    if (!m->dtb || !m->kernel_filename || !m->initrd_filename ||
        !g_file_get_contents(m->dtb, &dt, &len, NULL) ||
        fdt_check_full(dt, len) || fdt_node_check_compatible(dt, 0, "nikon,xxx")) {
        error_report("P23 needs a verified candidate DTB, Linux and initrd");
        exit(1);
    }
    bool base = fdt_path_offset(dt, "/memory@807800000") >= 0;
    bool pt1 = fdt_node_offset_by_compatible(dt, -1, "nikon,xxx-ipcu") >= 0;
    p->start = base ? 0x807800000ULL : 0xa07800000ULL;
    uint64_t rtc = pt1 ? 0xa15bff000ULL : p->start + 0x7fff000;
    p->rx = base ? 175 : 173;
    p->tx = base ? 178 : 176;
    if (m->ram_size != (pt1 ? 212 : 120) * MiB) {
        error_report("P23 unexpected RAM size");
        exit(1);
    }
    memory_region_init_ram(&s->dram, NULL, "p23.ram", m->ram_size, &error_fatal);
    memory_region_add_subregion(mem, p->start, &s->dram);
    object_property_add_child(OBJECT(m), "cpu", cpu);
    object_property_set_bool(cpu, "has_el3", false, &error_fatal);
    object_property_set_bool(cpu, "has_el2", false, &error_fatal);
    object_property_set_int(cpu, "mp-affinity", 3, &error_fatal);
    s->cpu[0] = ARM_CPU(cpu);
    qdev_realize(DEVICE(cpu), NULL, &error_fatal);
    object_unref(cpu);

    DeviceState *gic = qdev_new(TYPE_ARM_GICV3);
    qdev_prop_set_uint32(gic, "revision", 3);
    qdev_prop_set_uint32(gic, "num-cpu", 1);
    qdev_prop_set_uint32(gic, "num-irq", Z63_GIC_NUM_IRQ);
    qdev_prop_set_bit(gic, "has-security-extensions", false);
    QList *frames = qlist_new();
    qlist_append_int(frames, 1);
    qdev_prop_set_array(gic, "redist-region-count", frames);
    sysbus_realize_and_unref(SYS_BUS_DEVICE(gic), &error_fatal);
    sysbus_mmio_map(SYS_BUS_DEVICE(gic), 0, Z63_GIC_DIST_BASE);
    sysbus_mmio_map(SYS_BUS_DEVICE(gic), 1, 0xd0e0000);
    static const int timer[] = { [GTIMER_PHYS] = 30, [GTIMER_VIRT] = 27,
        [GTIMER_SEC] = 29, [GTIMER_HYP] = 26, [GTIMER_S_EL2_PHYS] = 20 };
    for (unsigned i = 0; i < ARRAY_SIZE(timer); i++) {
        qdev_connect_gpio_out(DEVICE(cpu), i,
            qdev_get_gpio_in(gic, Z63_GIC_PPI(0, timer[i])));
    }
    sysbus_connect_irq(SYS_BUS_DEVICE(gic), 0, qdev_get_gpio_in(DEVICE(cpu), ARM_CPU_IRQ));
    sysbus_connect_irq(SYS_BUS_DEVICE(gic), 1, qdev_get_gpio_in(DEVICE(cpu), ARM_CPU_FIQ));

    /* Translate the single DT-selected port to the model's connected channel. */
    s->uart_irq[0] = qdev_get_gpio_in(gic, p->rx);
    s->uart_tx_irq[0] = qdev_get_gpio_in(gic, p->tx);
    qemu_chr_fe_init(&s->serial, serial_hd(0), &error_fatal);
    qemu_chr_fe_set_handlers(&s->serial, z63_uart_can_receive, z63_uart_receive,
                              z63_uart_event, NULL, s, NULL, true);
    memory_region_init_io(&s->uart_region, OBJECT(m), &z63_uart_ops, s, "p23.nkj", 16);
    memory_region_add_subregion(mem, Z63_UART_BASE + (base ? 0x20 : 0), &s->uart_region);
    /* Zero-filled RTC storage has no time source. */
    memory_region_init_ram(&p->rtc, NULL, "p23.rtc", 256, &error_fatal);
    memory_region_add_subregion(mem, rtc, &p->rtc);
    memory_region_init_io(&p->power, OBJECT(m), &p23_power_ops, p, "p23.power", 4);
    memory_region_add_subregion(mem, rtc + 256, &p->power);
    memory_region_init_io(&s->cgn, OBJECT(m), &p23_clock_ops, p, "p23.cgn", 4096);
    memory_region_add_subregion(mem, 0x0d152000, &s->cgn);
    if (pt1) {
        memory_region_init_io(&p->ipcu, OBJECT(m), &p23_ipc_ops, p, "p23.ipcu", 4096);
        memory_region_add_subregion(mem, 0x0c851000, &p->ipcu);
    }
    load_image_targphys(m->kernel_filename, p->start, 16 * MiB, &error_fatal);
    load_image_targphys(m->dtb, p->start + 16 * MiB, 2 * MiB, &error_fatal);
    load_image_targphys(m->initrd_filename, p->start + 32 * MiB, 32 * MiB, &error_fatal);
}

static void p23_class(ObjectClass *oc, const void *data)
{
    MachineClass *mc = MACHINE_CLASS(oc);
    mc->desc = "Z50 II GPL Linux device tree test only";
    object_class_property_add_bool(oc, "reject-clock", p23_reject_get, p23_reject_set);
    mc->init = p23_init;
    mc->reset = p23_reset;
    mc->default_cpu_type = ARM_CPU_TYPE_NAME("cortex-a53");
    mc->max_cpus = 1;
    mc->default_ram_size = 120 * MiB;
}

static const TypeInfo p23_info = {
    .name = MACHINE_TYPE_NAME("z50ii-gpl"),
    .parent = TYPE_MACHINE,
    .instance_size = sizeof(P23),
    .class_init = p23_class,
    .interfaces = arm_machine_interfaces,
};
static void p23_register(void)
{
    type_register_static(&p23_info);
}
type_init(p23_register)
