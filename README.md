# Organisasi Memori Interleaved 8-Bank dengan Pemetaan Multi-Fold XOR dan Reorder Bebas-Hazard

Project Akhir **Organisasi dan Arsitektur Komputer** — Program Studi Informatika, Fakultas Teknik, Universitas Bengkulu.  
**Tema:** Memori (*Rancang organisasi memori interleaved untuk pola akses tertentu*)

**Anggota Kelompok:**
1. **Fahsya Salsabila** (`G1A025011`) — *Architecture Designer* (33,3%)
2. **Alicia Khairunnisya** (`G1A025025`) — *Simulation Engineer* (33,3%)
3. **Jenny Ramadhani Putri** (`G1A025075`) — *Performance Analyst* (33,3%)

---

## Ringkasan Arsitektur & Kontribusi

Sistem ini memodelkan dan membandingkan lima organisasi memori pada kapasitas susunan sel memori yang setara (`800` unit susunan dasar, lebar kata 4 Byte, latensi layanan per bank `8` siklus, antarmuka isu `1` permintaan/siklus):

| Model | Pemetaan Bank | Antrean Kontroler | Biaya Relatif |
| :--- | :--- | :--- | :---: |
| **`Baseline-SingleBank`** | 1 Bank tunggal (non-interleaved) | In-order FIFO | `1,00x` |
| **`Alt-HighOrder-8Bank`** | 8 Bank, bit tinggi `(addr >> 12) & 0x7` | In-order FIFO | `1,14x` |
| **`Alt-LowOrder-8Bank`** | 8 Bank, bit rendah `(addr >> 2) & 0x7` | In-order FIFO | `1,14x` |
| **`Proposed-v1-XOR-InOrder`** | 8 Bank, 2-Tap XOR `w ^ (w >> 3)` | In-order FIFO | `1,15x` |
| **`Proposed-v2-FoldXOR-Reorder`** | 8 Bank, 4-Tap Multi-Fold XOR `w ^ (w>>3) ^ (w>>6) ^ (w>>9)` | **4-Entry Hazard-Safe Reorder** | `1,34x` |

---

## Struktur Proyek

```text
uas-oak-interleaved-memory/
├── configs/                  # 5 konfigurasi JSON arsitektur memori
├── workloads/                # Generator trace deterministik & 4 file CSV (W1–W4)
├── src/                      # Kode simulator Python 3 (tanpa pustaka luar)
│   ├── models.py             # Struktur MemoryAccess, MemoryConfig, HardwareCost, SimulationResult
│   ├── bank_mapping.py       # Fungsi pemetaan bank & kalkulasi biaya gerbang logika
│   ├── memory_sim.py         # Simulator siklus-akurat & penjadwal reorder bebas-hazard
│   └── cli.py                # Antarmuka terminal & tabel evaluasi terkontrol
├── tests/                    # 10 skenario uji fungsional, hazard, dan kasus batas
├── scripts/                  # Pembuat aset CSV/JSON, dashboard HTML, gambar, dan laporan Word
├── results/                  # Keluaran metrik, grafik PNG, dan dashboard.html
└── docs/                     # Proposal, Laporan Kelompok (.docx/.md), Logbook, dan Outline Slide
```

---

## Cara Menjalankan Eksperimen (Reproduksibilitas)

Buka Windows PowerShell pada folder proyek:

```powershell
cd C:\Users\alici\Documents\uas-oak-interleaved-memory
```

1. **Jalankan 10 skenario uji fungsional & batas:**
   ```powershell
   python -m unittest discover -s tests -v
   ```
2. **Generate ulang 4 workload trace CSV:**
   ```powershell
   python workloads/generate_workloads.py
   ```
3. **Jalankan simulasi lengkap dengan trace langkah awal & rincian biaya logika:**
   ```powershell
   python -m src.cli --trace-steps 12 --show-cost
   ```
4. **Perbarui aset hasil & buka dashboard interaktif:**
   ```powershell
   python scripts/generate_report_assets.py
   start results\dashboard.html
   ```

Lisensi kode sumber: **MIT** ([LICENSE](LICENSE)).
