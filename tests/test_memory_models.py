"""Pengujian fungsional, skenario hazard, dan kasus batas model memori interleaved."""

from __future__ import annotations

import unittest

from src.bank_mapping import map_address_to_bank
from src.memory_sim import InterleavedMemorySimulator
from src.models import MemoryAccess, MemoryConfig


def cfg_single() -> MemoryConfig:
    return MemoryConfig(name="Test-Single", mapping_policy="single_bank", num_banks=1)


def cfg_high() -> MemoryConfig:
    return MemoryConfig(name="Test-High", mapping_policy="high_order", num_banks=8)


def cfg_low() -> MemoryConfig:
    return MemoryConfig(name="Test-Low", mapping_policy="low_order", num_banks=8)


def cfg_v1() -> MemoryConfig:
    return MemoryConfig(name="Test-v1", mapping_policy="xor_2tap", num_banks=8, reorder_window=1)


def cfg_v2() -> MemoryConfig:
    return MemoryConfig(name="Test-v2", mapping_policy="xor_4tap_multifold", num_banks=8, reorder_window=4)


class TestInterleavedMemory(unittest.TestCase):
    def test_01_single_bank_baseline_sequential(self) -> None:
        trace = [MemoryAccess(i, "R", 0x1000 + i * 4) for i in range(10)]
        res = InterleavedMemorySimulator(cfg_single()).run(trace)
        self.assertEqual(res.total_cycles, 80)
        self.assertEqual(res.bank_access_counts, {0: 10})
        self.assertEqual(res.effective_blp, 1.0)

    def test_02_boundary_addresses_0_and_32bit_max(self) -> None:
        c = cfg_low()
        self.assertEqual(map_address_to_bank(0x00000000, c), 0)
        self.assertEqual(map_address_to_bank(0x00000003, c), 0)
        self.assertEqual(map_address_to_bank(0x00000004, c), 1)
        self.assertEqual(map_address_to_bank(0xFFFFFFFC, c), 7)

    def test_03_high_order_vs_low_order_sequential(self) -> None:
        trace = [MemoryAccess(i, "R", 0x00010000 + i * 4) for i in range(16)]
        high_res = InterleavedMemorySimulator(cfg_high()).run(trace)
        low_res = InterleavedMemorySimulator(cfg_low()).run(trace)

        self.assertEqual(high_res.total_cycles, 128)
        self.assertEqual(high_res.bank_conflict_events, 15)

        self.assertEqual(low_res.total_cycles, 23)
        self.assertEqual(low_res.bank_conflict_events, 0)

    def test_04_low_order_stride_32b_conflict_vs_xor_v1(self) -> None:
        trace = [MemoryAccess(i, "R", 0x00030000 + i * 32) for i in range(16)]
        low_res = InterleavedMemorySimulator(cfg_low()).run(trace)
        v1_res = InterleavedMemorySimulator(cfg_v1()).run(trace)

        self.assertEqual(low_res.total_cycles, 128)
        self.assertEqual(low_res.bank_access_counts[0], 16)

        self.assertEqual(v1_res.total_cycles, 23)
        self.assertEqual(v1_res.bank_conflict_events, 0)

    def test_05_xor_v1_stride_256b_aliasing_vs_multifold_v2(self) -> None:
        # Stride 256B (+64 kata) mengaliaskan bit [2:0] dan [5:3] -> macet di v1, tersebar di v2
        trace = [MemoryAccess(i, "R", 0x00030000 + i * 256) for i in range(16)]
        v1_res = InterleavedMemorySimulator(cfg_v1()).run(trace)
        v2_res = InterleavedMemorySimulator(cfg_v2()).run(trace)

        self.assertEqual(v1_res.total_cycles, 128)
        self.assertEqual(v1_res.bank_access_counts[0], 16)

        self.assertEqual(v2_res.total_cycles, 23)
        self.assertEqual(v2_res.bank_conflict_events, 0)

    def test_06_reorder_window_bypasses_busy_bank(self) -> None:
        # step 0 & 1 sama-sama ke bank 0; step 2 ke bank 1; step 3 ke bank 2
        trace = [
            MemoryAccess(0, "R", 0x00000000),  # bank 0
            MemoryAccess(1, "R", 0x00000100),  # bank 0 (kena konflik di v1/low!)
            MemoryAccess(2, "R", 0x00000004),  # bank 1
            MemoryAccess(3, "R", 0x00000008),  # bank 2
        ]
        c_v2_lowmap = MemoryConfig(
            name="Test-Reorder",
            mapping_policy="low_order",
            num_banks=8,
            reorder_window=4,
        )
        res = InterleavedMemorySimulator(c_v2_lowmap).run(trace)
        order = [ev.step for ev in res.events]
        self.assertEqual(order, [0, 2, 3, 1])
        self.assertEqual(res.reordered_bypasses, 2)

    def test_07_raw_war_waw_hazard_preservation(self) -> None:
        # Pastikan operasi W/R pada alamat yang sama tidak pernah saling mendahului
        trace = [
            MemoryAccess(0, "W", 0x00000000),  # W word 0 (bank 0)
            MemoryAccess(1, "R", 0x00000000),  # RAW word 0 -> harus setelah step 0
            MemoryAccess(2, "W", 0x00000000),  # WAW/WAR word 0 -> harus setelah step 1
            MemoryAccess(3, "R", 0x00000004),  # Independen di bank 1 -> boleh menyalip!
        ]
        c_reorder = MemoryConfig(
            name="Test-Hazard",
            mapping_policy="low_order",
            num_banks=8,
            reorder_window=4,
        )
        res = InterleavedMemorySimulator(c_reorder).run(trace)
        order = [ev.step for ev in res.events]
        self.assertLess(order.index(0), order.index(1))
        self.assertLess(order.index(1), order.index(2))
        self.assertEqual(order[0], 0)
        self.assertEqual(order[1], 3)

    def test_08_rar_allows_safe_execution(self) -> None:
        trace = [
            MemoryAccess(0, "R", 0x00000000),
            MemoryAccess(1, "R", 0x00000000),
            MemoryAccess(2, "R", 0x00000004),
        ]
        c_reorder = MemoryConfig(name="Test-RAR", mapping_policy="low_order", num_banks=8, reorder_window=4)
        res = InterleavedMemorySimulator(c_reorder).run(trace)
        self.assertEqual(len(res.events), 3)
        self.assertEqual([ev.step for ev in res.events], [0, 2, 1])

    def test_09_bank_balance_on_strided_pattern(self) -> None:
        # Pola campuran stride 32B dan 256B
        trace = []
        for i in range(64):
            addr = 0x30000 + (i // 2) * 32 if i % 2 == 0 else 0x40000 + (i // 2) * 256
            trace.append(MemoryAccess(i, "R", addr))
        low_res = InterleavedMemorySimulator(cfg_low()).run(trace)
        v2_res = InterleavedMemorySimulator(cfg_v2()).run(trace)
        self.assertGreater(low_res.bank_imbalance_ratio, 4.0)
        self.assertLess(v2_res.bank_imbalance_ratio, 1.5)

    def test_10_invalid_config_and_address_validation(self) -> None:
        with self.assertRaises(ValueError):
            MemoryConfig(name="BadBanks", mapping_policy="low_order", num_banks=6)
        with self.assertRaises(ValueError):
            MemoryConfig(name="BadSingle", mapping_policy="single_bank", num_banks=8)
        with self.assertRaises(ValueError):
            MemoryAccess(0, "X", 0x1000)  # type: ignore[arg-type]
        with self.assertRaises(ValueError):
            MemoryAccess(0, "R", 0x1_0000_0000)


if __name__ == "__main__":
    unittest.main()
