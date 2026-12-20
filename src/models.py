"""Model data, konfigurasi arsitektur memori, dan metrik biaya perangkat keras."""

from dataclasses import dataclass, field
from typing import Dict, List, Literal


AccessOp = Literal["R", "W"]
MappingPolicy = Literal[
    "single_bank",
    "high_order",
    "low_order",
    "xor_2tap",
    "xor_4tap_multifold",
]


@dataclass(frozen=True)
class MemoryAccess:
    """Permintaan akses memori dari CPU ke subsistem memori utama."""

    step: int
    op: AccessOp
    address: int
    label: str = ""

    def __post_init__(self) -> None:
        if self.op not in ("R", "W"):
            raise ValueError(f"Operasi memori tidak valid: {self.op!r}. Gunakan 'R' atau 'W'.")
        if not (0 <= self.address <= 0xFFFFFFFF):
            raise ValueError(f"Alamat 0x{self.address:X} di luar jangkauan 32-bit.")


@dataclass(frozen=True)
class MemoryConfig:
    """Konfigurasi arsitektur bank memori, pemetaan alamat, dan penjadwalan."""

    name: str
    mapping_policy: MappingPolicy
    num_banks: int = 8
    word_size_bytes: int = 4
    address_bits: int = 32
    high_order_shift: int = 12
    bank_service_cycles: int = 8
    bus_issue_cycles: int = 1
    reorder_window: int = 1

    def __post_init__(self) -> None:
        if self.num_banks <= 0 or (self.num_banks & (self.num_banks - 1)) != 0:
            raise ValueError(f"num_banks harus bilangan pangkat 2 positif, diterima {self.num_banks}.")
        if self.word_size_bytes <= 0 or (self.word_size_bytes & (self.word_size_bytes - 1)) != 0:
            raise ValueError(f"word_size_bytes harus pangkat 2 positif, diterima {self.word_size_bytes}.")
        if self.bank_service_cycles <= 0 or self.bus_issue_cycles <= 0:
            raise ValueError("bank_service_cycles dan bus_issue_cycles harus >= 1.")
        if self.reorder_window < 1:
            raise ValueError("reorder_window minimal 1 (in-order).")
        if self.mapping_policy == "single_bank" and self.num_banks != 1:
            raise ValueError("mapping_policy 'single_bank' wajib menggunakan num_banks=1.")

    @property
    def word_offset_bits(self) -> int:
        return self.word_size_bytes.bit_length() - 1

    @property
    def bank_bits(self) -> int:
        return self.num_banks.bit_length() - 1


@dataclass(frozen=True)
class HardwareCost:
    """Estimasi biaya logika relatif untuk dekoder bank, gerbang XOR, dan antrean reorder."""

    num_banks: int
    xor_gates: int
    queue_entries: int
    hazard_comparators: int
    bank_mux_units: int
    cost_score: float
    relative_cost_to_baseline: float


@dataclass
class AccessScheduleEvent:
    """Catatan detail penjadwalan satu akses memori."""

    step: int
    op: AccessOp
    address: int
    word_addr: int
    bank_id: int
    issue_cycle: int
    done_cycle: int
    stall_cycles: int
    was_reordered: bool


@dataclass
class SimulationResult:
    """Ringkasan metrik kinerja, konflik bank, paralelisme, dan biaya perangkat keras."""

    model_name: str
    mapping_policy: str
    workload_name: str
    total_accesses: int
    reads: int
    writes: int
    total_cycles: int
    avg_cycles_per_access: float
    throughput_accesses_per_1k_cycles: float
    bank_conflict_events: int
    bank_conflict_rate_pct: float
    total_stall_cycles: int
    reordered_bypasses: int
    effective_blp: float
    bank_access_counts: Dict[int, int]
    bank_imbalance_ratio: float
    hardware_cost: HardwareCost
    events: List[AccessScheduleEvent] = field(default_factory=list)
