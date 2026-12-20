"""Fungsi pemetaan alamat ke bank memori dan model biaya logika perangkat keras."""

from __future__ import annotations

from typing import Optional

from src.models import HardwareCost, MemoryConfig


def map_address_to_bank(address: int, config: MemoryConfig) -> int:
    """Memetakan alamat byte 32-bit ke indeks bank (0 .. num_banks - 1)."""
    if config.mapping_policy == "single_bank" or config.num_banks == 1:
        return 0

    bank_mask = config.num_banks - 1
    word_addr = address >> config.word_offset_bits
    b = config.bank_bits

    if config.mapping_policy == "high_order":
        return (address >> config.high_order_shift) & bank_mask
    if config.mapping_policy == "low_order":
        return word_addr & bank_mask
    if config.mapping_policy == "xor_2tap":
        return (word_addr ^ (word_addr >> b)) & bank_mask
    if config.mapping_policy == "xor_4tap_multifold":
        return (
            word_addr
            ^ (word_addr >> b)
            ^ (word_addr >> (2 * b))
            ^ (word_addr >> (3 * b))
        ) & bank_mask

    raise ValueError(f"Kebijakan pemetaan tidak dikenal: {config.mapping_policy!r}")


def compute_hardware_cost(
    config: MemoryConfig,
    baseline_cost_score: Optional[float] = None,
) -> HardwareCost:
    """Menghitung estimasi biaya area/logika pengendali dan susunan bank memori.

    Kapasitas sel memori utama dianggap tetap (800 unit dasar), lalu ditambahkan
    overhead dekoder per bank, multiplexer bus, pohon gerbang XOR, serta antrean reorder.
    """
    base_array_units = 800.0
    bank_periphery = 12.0 * config.num_banks
    bank_mux_units = 0 if config.num_banks == 1 else config.num_banks

    b = max(1, config.bank_bits)
    if config.mapping_policy == "xor_2tap":
        xor_gates = b
    elif config.mapping_policy == "xor_4tap_multifold":
        xor_gates = 3 * b
    else:
        xor_gates = 0

    queue_entries = config.reorder_window
    if config.reorder_window > 1:
        # Pembanding alamat berpasangan (RAW/WAR/WAW) + pembanding status bank siap
        pairwise = (config.reorder_window * (config.reorder_window - 1)) // 2
        hazard_comparators = pairwise + config.reorder_window
    else:
        hazard_comparators = 0

    cost_score = (
        base_array_units
        + bank_periphery
        + (4.0 * bank_mux_units)
        + (2.0 * xor_gates)
        + (10.0 * queue_entries)
        + (12.0 * hazard_comparators)
    )
    rel_cost = 1.0 if not baseline_cost_score else round(cost_score / baseline_cost_score, 3)

    return HardwareCost(
        num_banks=config.num_banks,
        xor_gates=xor_gates,
        queue_entries=queue_entries,
        hazard_comparators=hazard_comparators,
        bank_mux_units=bank_mux_units,
        cost_score=cost_score,
        relative_cost_to_baseline=rel_cost,
    )
