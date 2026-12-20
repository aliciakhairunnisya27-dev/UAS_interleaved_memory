# Laporan Project Akhir Organisasi dan Arsitektur Komputer

**Judul:** Perancangan Organisasi Memori Interleaved 8-Bank dengan Pemetaan Multi-Fold XOR dan Penjadwal Reorder Bebas-Hazard  
**Program Studi:** Informatika — Fakultas Teknik — Universitas Bengkulu  
**Tema:** Memori (*Rancang organisasi memori interleaved untuk pola akses tertentu*)

## Identitas dan Pembagian Kontribusi Kelompok (Sama Rata)

| No | Nama Lengkap | NPM | Peran | Rincian Kontribusi | Persentase |
| :---: | :--- | :---: | :--- | :--- | :---: |
| 1 | **Fahsya Salsabila** | `G1A025011` | *Architecture Designer* | Merumuskan masalah *bank conflict*, menyusun 4 spesifikasi workload (`W1`–`W4`), merancang pemetaan bank (*Single*, *High-Order*, *Low-Order*, *XOR*), diagram blok, dan proposal awal. | **33,3%** |
| 2 | **Alicia Khairunnisya** | `G1A025025` | *Simulation Engineer* | Mengimplementasikan simulator Python (`models.py`, `bank_mapping.py`, `memory_sim.py`, `cli.py`), pemetaan *4-Tap Multi-Fold XOR*, jendela *reorder* bebas-hazard, dan 10 *unit test*. | **33,3%** |
| 3 | **Jenny Ramadhani Putri** | `G1A025075` | *Performance Analyst* | Menjalankan eksperimen terkontrol, menganalisis siklus/BLP/imbalance/biaya logika, mengoordinasikan *peer review* & revisi `v1 → v2`, membuat grafik evaluasi, serta menyusun laporan akhir. | **33,3%** |

---

## 1. Pendahuluan, Pertanyaan Pemantik, Workload, dan Asumsi

### 1.1 Dilema Awal, Refleksi Kritis, dan Enam Tahap Pembelajaran
Kecepatan prosesor modern jauh melampaui waktu akses memori utama (DRAM). Proyek ini bertolak dari pertanyaan pemantik: **"Bagaimana organisasi dan arsitektur komputer (khususnya subsistem memori utama) dapat dirancang ulang agar efektif untuk berbagai pola akses dengan keterbatasan jumlah bank dan biaya logika?"**

Proses perancangan kami jalankan melalui enam tahap:
1. **Dilema awal:** Kami mencatat dua asumsi umum: (a) *low-order interleaving* 8-bank (`word_addr & 0x7`) sudah cukup untuk meniadakan antrean bank pada berbagai beban kerja, dan (b) pemetaan XOR 2-tap (`w ^ (w>>3)`) dengan antrean FIFO sudah optimal untuk pola *strided*.
2. **Refleksi kritis:** Pengujian awal menunjukkan kedua asumsi tersebut tidak bertahan di semua kondisi: *low-order interleaving* kolaps pada akses kolom matriks berjarak pangkat dua (`W3`, `5.808` siklus, konflik `70,80%`), sedangkan *XOR 2-tap FIFO* (**v1**) tetap macet pada *stride* 256 B (`100%` konflik) dan mengalami hambatan *Head-of-Line* pada akses acak (`W2`, `2.860` siklus).
3. **Eksplorasi kolaboratif:** Membandingkan `Baseline-SingleBank`, `Alt-HighOrder-8Bank`, `Alt-LowOrder-8Bank`, `Proposed-v1-XOR-InOrder`, dan `Proposed-v2-FoldXOR-Reorder`.
4. **Konstruksi pengetahuan:** Menyusun diagram blok, aturan deteksi *hazard* `RAW/WAR/WAW`, metrik paralelisme bank (*BLP*), dan 10 skenario uji otomatis.
5. **Penciptaan (C6):** Merancang arsitektur usulan `v2` yang menggabungkan pemetaan *4-Tap Multi-Fold XOR* dan jendela *reorder* 4-entri bebas-hazard.
6. **Reintegrasi:** Mengukur ulang seluruh metrik, menimbang *trade-off* biaya logika vs *speedup*, dan merevisi `v1 → v2` berdasarkan bukti eksperimen.

### 1.2 Definisi Workload dan Spesifikasi Input–Output
Setiap model diuji dari kondisi awal bank kosong (*idle*) pada 4 *trace* deterministik (1.024 akses per workload):
- **W1 (`w1_sequential.csv`):** Akses berurutan `+4 Byte` (80% *Read*, 20% *Write*) untuk menguji penyaluran paralel antar-bank.
- **W2 (`w2_random.csv`):** Akses acak seragam (*seed=42*) pada ruang alamat 32 KB (75% *Read*, 25% *Write*) untuk menguji kemacetan antrean *Head-of-Line*.
- **W3 (`w3_strided_matrix.csv`):** Akses kolom matriks bergantian dengan *stride* `32 B`, `256 B`, dan `36 B` pada tiga aliran alamat (*75% R / 25% W*).
- **W4 (`w4_mixed_phased.csv`):** Beban kerja campuran berfase (256 Sekuensial → 256 Acak → 256 Strided → 256 Sekuensial).

**Spesifikasi I/O & Asumsi Batas Simulasi:** Input berupa berkas JSON (`configs/*.json`) dan trace CSV (`step,op,address,label`). Lebar kata = 4 Byte, latensi layanan tiap bank = `8` siklus, dan antarmuka bus mampu mengeluarkan `1` permintaan per siklus ke bank yang sedang *idle*. Simulator memodelkan siklus abstrak subsistem bank memori kanal tunggal (bukan waktu fisik *wall-clock*) dan tidak memodelkan *row-buffer hit/miss* DRAM fisik.

---

## 2. Alternatif Desain dan Diagram Blok

| Model | Pemetaan Alamat ke Bank | Antrean Kontroler | Skor Biaya | Biaya Relatif |
| :--- | :--- | :--- | :---: | :---: |
| `Baseline-SingleBank` | 1 Bank tunggal (`bank = 0`) | In-Order FIFO | 822 | `1,00x` |
| `Alt-HighOrder-8Bank` | 8 Bank, bit tinggi `(addr >> 12) & 0x7` | In-Order FIFO | 938 | `1,14x` |
| `Alt-LowOrder-8Bank` | 8 Bank, bit rendah `w & 0x7` | In-Order FIFO | 938 | `1,14x` |
| `Proposed-v1-XOR-InOrder` | 8 Bank, 2-Tap XOR `(w ^ (w >> 3)) & 0x7` | In-Order FIFO | 944 | `1,15x` |
| **`Proposed-v2-FoldXOR-Reorder`** | **8 Bank, 4-Tap Multi-Fold XOR** | **4-Entry Reorder Window** | **1.106** | **`1,34x`** |

```mermaid
flowchart LR
    CPU["CPU / Memory Port (32-bit Addr, R/W)"] --> MAP["4-Tap Multi-Fold XOR Mapper: w^(w>>3)^(w>>6)^(w>>9)"]
    CPU --> WIN["4-Entry Hazard-Safe Reorder Window"]
    MAP --> WIN
    WIN -- "Bebas RAW/WAR/WAW & Bank Idle" --> B03["Banks 0..3 (8 cyc service)"]
    WIN -- "Bypass HoL Stall" --> B47["Banks 4..7 (8 cyc service)"]
```

---

## 3. Implementasi dan Kontribusi Inovasi

Simulator ditulis secara modular dengan Python 3 tanpa pustaka eksternal:
- [`src/models.py`](../src/models.py): definisi `MemoryAccess`, validasi `MemoryConfig` (pangkat 2), `HardwareCost`, dan `SimulationResult`.
- [`src/bank_mapping.py`](../src/bank_mapping.py): implementasi `map_address_to_bank` dan `compute_hardware_cost` dengan anggaran susunan memori dasar tetap (`800` unit) ditambah overhead dekoder bank, multiplexer, gerbang XOR, dan pembanding antrean.
- [`src/memory_sim.py`](../src/memory_sim.py): `InterleavedMemorySimulator` mengelola waktu sibuk 8 bank (`bank_free_at[0..7]`) serta penjadwalan *reorder window*.

**Inovasi (v2):**
1. **Pemetaan 4-Tap Multi-Fold XOR:** Melipat bit kata `[2:0] ^ [5:3] ^ [8:6] ^ [11:9]` memakai 9 gerbang XOR2. Teknik ini memecah konflik *stride* `32 B`, `256 B`, hingga `2 KB` yang sebelumnya membuat `Alt-LowOrder` maupun `v1` lumpuh.
2. **Jendela Reorder 4-Entri Bebas-Hazard:** Ketika permintaan terdepan menarget bank yang masih sibuk, kontroler memeriksa hingga 3 permintaan berikutnya dan mengizinkan permintaan ke bank kosong untuk mendahului (*bypass*), selama tidak ada dependensi `RAW`, `WAR`, atau `WAW` pada `word_addr` yang sama.

---

## 4. Pengujian Fungsional dan Kasus Batas

Seluruh 10 skenario uji pada [`tests/test_memory_models.py`](../tests/test_memory_models.py) lulus **10/10 (`OK` dalam `0,002s`)**:
- `test_01`: baseline 1-bank melayani 10 akses sekuensial dalam tepat 80 siklus (`BLP = 1,00`).
- `test_02`: kasus batas alamat `0x00000000`, `0x00000003`, `0x00000004`, dan batas atas 32-bit `0xFFFFFFFC`.
- `test_03`: *High-Order* (128 siklus) vs *Low-Order* (23 siklus) pada 16 akses berurutan.
- `test_04`: konflik 100% *Low-Order* pada *stride* 32 B terpecahkan di `v1`.
- `test_05`: *aliasing* *stride* 256 B pada `v1` (128 siklus) terpecahkan di `v2` (23 siklus, 0 konflik).
- `test_06`: jendela *reorder* melompati permintaan bank sibuk (`[0, 2, 3, 1]`, 2 *bypass*).
- `test_07`: penjagaan ketat urutan `RAW`, `WAR`, dan `WAW` pada alamat yang sama.
- `test_08`: *Read-After-Read* tetap aman tanpa *deadlock*.
- `test_09`: ketidakseimbangan bank *strided* turun dari `> 4,0` (*Low-Order*) ke `< 1,5` (`v2`).
- `test_10`: penolakan konfigurasi dan alamat 32-bit yang tidak valid.

---

## 5. Hasil Eksperimen, Metrik, Trade-off, dan Revisi (v1 → v2)

Data diambil dari [`results/summary_metrics.csv`](../results/summary_metrics.csv):

| Workload | Model | Cycles | AvgCyc | Tput/1k | Konflik % | Stall | Bypass | BLP | Imbal | Cost |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **W1 Sequential** | `Baseline-SingleBank` | 8.192 | 8,00 | 125,00 | 99,90% | 7.161 | 0 | 1,00 | 1,00 | 1,00x |
| | `Alt-HighOrder-8Bank` | 8.192 | 8,00 | 125,00 | 99,90% | 7.161 | 0 | 1,00 | 8,00 | 1,14x |
| | `Alt-LowOrder-8Bank` | 1.031 | 1,01 | 993,21 | 0,00% | 0 | 0 | 7,95 | 1,00 | 1,14x |
| | `Proposed-v1-XOR-InOrder` | 1.408 | 1,38 | 727,27 | 12,40% | 377 | 0 | 5,82 | 1,00 | 1,15x |
| | **`Proposed-v2-FoldXOR-Reorder`** | **1.143** | **1,12** | **895,89** | **2,73%** | **112** | **448** | **7,17** | **1,00** | **1,34x** |
| **W2 Random** | `Baseline-SingleBank` | 8.192 | 8,00 | 125,00 | 99,90% | 7.161 | 0 | 1,00 | 1,00 | 1,00x |
| | `Alt-HighOrder-8Bank` | 2.909 | 2,84 | 352,01 | 33,11% | 1.878 | 0 | 2,82 | 1,09 | 1,14x |
| | `Alt-LowOrder-8Bank` | 2.971 | 2,90 | 344,67 | 33,69% | 1.940 | 0 | 2,76 | 1,16 | 1,14x |
| | `Proposed-v1-XOR-InOrder` | 2.860 | 2,79 | 358,04 | 33,01% | 1.829 | 0 | 2,86 | 1,12 | 1,15x |
| | **`Proposed-v2-FoldXOR-Reorder`** | **1.681** | **1,64** | **609,16** | **29,59%** | **650** | **686** | **4,87** | **1,17** | **1,34x** |
| **W3 Strided** | `Baseline-SingleBank` | 8.192 | 8,00 | 125,00 | 99,90% | 7.161 | 0 | 1,00 | 1,00 | 1,00x |
| | `Alt-HighOrder-8Bank` | 5.521 | 5,39 | 185,47 | 67,48% | 4.490 | 0 | 1,48 | 1,62 | 1,14x |
| | `Alt-LowOrder-8Bank` | 5.808 | 5,67 | 176,31 | 70,80% | 4.777 | 0 | 1,41 | 5,67 | 1,14x |
| | `Proposed-v1-XOR-InOrder` | 3.675 | 3,59 | 278,64 | 46,58% | 2.644 | 0 | 2,23 | 2,07 | 1,15x |
| | **`Proposed-v2-FoldXOR-Reorder`** | **1.928** | **1,88** | **531,12** | **30,96%** | **897** | **710** | **4,25** | **1,21** | **1,34x** |
| **W4 Mixed** | `Baseline-SingleBank` | 8.192 | 8,00 | 125,00 | 99,90% | 7.161 | 0 | 1,00 | 1,00 | 1,00x |
| | `Alt-HighOrder-8Bank` | 6.161 | 6,02 | 166,21 | 74,51% | 5.130 | 0 | 1,33 | 5,25 | 1,14x |
| | `Alt-LowOrder-8Bank` | 2.673 | 2,61 | 383,09 | 26,37% | 1.642 | 0 | 3,06 | 2,12 | 1,14x |
| | `Proposed-v1-XOR-InOrder` | 2.356 | 2,30 | 434,63 | 26,07% | 1.325 | 0 | 3,48 | 1,56 | 1,15x |
| | **`Proposed-v2-FoldXOR-Reorder`** | **1.558** | **1,52** | **657,25** | **19,43%** | **527** | **581** | **5,26** | **1,22** | **1,34x** |

### Analisis Trade-off & Bukti Revisi
- **Revisi `v1 → v2`:** Pada `v1`, pemetaan *XOR 2-tap* gagal memecah *stride* `256 B` dan masih terhambat antrean FIFO (`3.675` siklus di `W3`, `2.860` siklus di `W2`). Penambahan *4-Tap Multi-Fold XOR* dan *4-Entry Reorder* pada `v2` memangkas total siklus `W3` hampir separuh (**1,91x** lebih cepat dari `v1` dan **3,01x** dari *Low-Order*) sekaligus menurunkan *bank imbalance* dari `5,67` menjadi `1,21`.
- **Trade-off Terukur:** Pada pola sekuensial murni (`W1`), *Low-Order* (`1.031` siklus) sedikit lebih cepat daripada `v2` (`1.143` siklus) karena tanpa pengacakan bit lintas batas 8-kata, namun `v2` unggul telak pada akses acak (`1,77x`), *strided matriks* (`3,01x`), dan campuran (`1,72x`), dengan tambahan biaya logika kontroler yang moderat (`1,34x` vs `1,14x` pada 8-bank standar).

---

## 6. Referensi
1. Patterson, D. A., & Hennessy, J. L. (2020). *Computer Organization and Design RISC-V Edition: The Hardware/Software Interface* (2nd ed.). Morgan Kaufmann. ISBN: 978-0128203316.
2. Wang, M., Zhang, Z., Cheng, Y., & Nepal, S. (2020). "DRAMDig: A Knowledge-assisted Tool to Uncover DRAM Address Mapping." *57th ACM/IEEE Design Automation Conference (DAC)*, DOI: `10.1145/3372799.3394365`.
3. Li, X., Yuan, Z., Guan, Y., Sun, G., Zhang, T., Wei, R., & Niu, D. (2022). "Flatfish: A Reinforcement Learning Approach for Application-Aware Address Mapping." *IEEE Transactions on Computer-Aided Design of Integrated Circuits and Systems (TCAD)*, DOI: `10.1109/TCAD.2022.3160947`.
4. Du, H., Qin, Y., Chen, S., & Kang, Y. (2024). "FASA-DRAM: Reducing DRAM Latency with Destructive Activation and Delayed Restoration." *ACM Transactions on Architecture and Code Optimization (TACO)*, DOI: `10.1145/3652600`.
5. Guan, X., Zhou, H., Bao, G., Li, H., Zhu, L., & Yao, J. (2024). "PresCount: Effective Register Allocation for Bank Conflict Reduction." *2024 IEEE/ACM International Symposium on Code Generation and Optimization (CGO)*, DOI: `10.1109/CGO57630.2024.10444841`.
