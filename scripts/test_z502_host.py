"""Synthetic QMP replies test the acceptance criteria. No emulator or images required."""
import contextlib
import io
import json
import subprocess
import unittest
from unittest.mock import patch

from check_z502_mac import BOARD, preconfig


class MachineChecks(unittest.TestCase):
    def run_case(self, *, board=BOARD, maximum=5, running=False, result=1,
                 diagnostic="nikon-z502-c103 requires mcu-image (524288 bytes)"):
        fields = {"qmp_capabilities": {}, "query-status": {"running": running},
                  "type": board + "-machine", "mcu-spi-peer": "1:0+4:1",
                  "mcu-peer": False, "image-in-dram": False, "gfx-skip-unmodelled": False,
                  "smp": {"cpus": 4, "maxcpus": maximum}, "quit": {}}
        data = "\n".join(json.dumps({"return": v, "id": k}) for k, v in fields.items())
        replies = [subprocess.CompletedProcess([], 0, data, ""),
                   subprocess.CompletedProcess([], result, "", diagnostic)]
        with patch("check_z502_mac.sp.run", side_effect=replies) as call:
            with contextlib.redirect_stdout(io.StringIO()):
                preconfig("qemu-system-aarch64", ".")
            for event in call.call_args_list:
                args = event.args[0]
                self.assertIn("-S", args)
                self.assertEqual(args[args.index("-machine")+1], BOARD)
                self.assertEqual(args[args.index("-nic")+1], "none")
                self.assertTrue({"-drive", "-bios", "-kernel"}.isdisjoint(args))

    def test_known_stop(self):
        self.run_case()

    def test_other_board(self):
        with self.assertRaisesRegex(SystemExit, "type"):
            self.run_case(board="nikon-zf")

    def test_wrong_cpu_limit(self):
        with self.assertRaisesRegex(SystemExit, "SMP"):
            self.run_case(maximum=4)

    def test_guest_must_stay_paused(self):
        with self.assertRaisesRegex(SystemExit, "execution"):
            self.run_case(running=True)

    def test_unrelated_error_and_success_are_rejected(self):
        for props in [{"result": 0}, {"diagnostic": "unknown machine"}]:
            with self.subTest(props=props), self.assertRaisesRegex(SystemExit, "startup"):
                self.run_case(**props)
