# Logbook Kontribusi, Peer Review, dan Refleksi Individu (Lampiran A & B)

---

## A. Pembagian Peran dan Kontribusi Kelompok (Sama Rata: 33,3% per Anggota)

| No | Nama / NPM | Peran Utama | Rincian Kontribusi Nyata | Porsi |
| :---: | :--- | :--- | :--- | :---: |
| 1 | **Fahsya Salsabila** (`G1A025011`) | *Architecture Designer* | Merumuskan masalah *bank conflict*, mendefinisikan 4 workload uji (`W1`–`W4`), merancang pemetaan bank (*Single*, *High-Order*, *Low-Order*, *XOR*), menyusun diagram blok arsitektur, dan menyusun proposal awal. | **33,3%** |
| 2 | **Alicia Khairunnisya** (`G1A025025`) | *Simulation Engineer* | Mengimplementasikan simulator Python (`models.py`, `bank_mapping.py`, `memory_sim.py`, `cli.py`), logika *4-Tap Multi-Fold XOR*, jendela *reorder* bebas-hazard (`RAW/WAR/WAW`), serta menulis 10 *unit test*. | **33,3%** |
| 3 | **Jenny Ramadhani Putri** (`G1A025075`) | *Performance Analyst* | Menjalankan eksperimen terkontrol, mengolah metrik siklus/BLP/konflik/biaya logika, mengoordinasikan *peer review* & revisi `v1 → v2`, membuat grafik analisis & dashboard, serta menyusun laporan akhir. | **33,3%** |

---

## B. Logbook Kontribusi (Lampiran A)

| Hari | Nama / NPM | Aktivitas dan Hasil | Bukti / Tautan |
| :---: | :--- | :--- | :--- |
| 1–2 | Fahsya Salsabila (`G1A025011`), Alicia Khairunnisya (`G1A025025`), Jenny Ramadhani Putri (`G1A025075`) | Penentuan tema **Memori** (*interleaved memory*), perumusan asumsi awal, definisi 4 workload (`W1`–`W4`), dan penyusunan proposal 1 halaman. | `docs/PROPOSAL_1_HALAMAN.md` |
| 3–4 | Fahsya Salsabila (`G1A025011`) & Alicia Khairunnisya (`G1A025025`) | Perancangan diagram blok 8-bank, fungsi pemetaan bit, kalkulasi biaya logika, dan generator trace CSV deterministik. | `configs/*.json`, `workloads/generate_workloads.py` |
| 5–7 | Alicia Khairunnisya (`G1A025025`) | Implementasi `InterleavedMemorySimulator`, `Baseline-SingleBank`, `Alt-HighOrder`, `Alt-LowOrder`, dan `Proposed-v1-XOR-InOrder`. | `src/bank_mapping.py`, `src/memory_sim.py` |
| 8–10 | Alicia Khairunnisya (`G1A025025`) & Jenny Ramadhani Putri (`G1A025075`) | Penyusunan serta eksekusi 10 skenario uji fungsional, *hazard* `RAW/WAR/WAW`, dan kasus batas alamat. | `tests/test_memory_models.py` |
| 11–12 | Jenny Ramadhani Putri (`G1A025075`) | Eksperimen awal `v1` menemukan kegagalan aliasing *stride* 256 B & blokade antrean *Head-of-Line* pada akses acak; pelaksanaan *peer review* dengan 2 mahasiswa luar kelompok. | `results/summary_metrics.csv`, Bagian C |
| 13 | Fahsya Salsabila (`G1A025011`), Alicia Khairunnisya (`G1A025025`), Jenny Ramadhani Putri (`G1A025075`) | Revisi arsitektur menjadi **v2 (`4-Tap Multi-Fold XOR + 4-Entry Reorder`)**, verifikasi ulang seluruh metrik, pembuatan dashboard & laporan akhir. | `results/dashboard.html`, `docs/Laporan_Akhir_UAS_OAK.docx` |
| 14 | Seluruh anggota | Penyusunan bahan presentasi maksimal 8 slide dan persiapan demo langsung + tanya jawab individu. | `docs/SLIDE_OUTLINE_8_SLIDE.md` |

---

## C. Lembar Peer Review (Oleh 2 Mahasiswa di Luar Kelompok)

> Catat masukan nyata dari 2 mahasiswa di luar kelompok Anda sebelum pengumpulan final.

| Reviewer (Nama / NPM / Kelompok Asal) | Aspek yang Dinilai | Masukan / Temuan Reviewer | Tindak Lanjut Kelompok |
| :--- | :--- | :--- | :--- |
| **Reviewer 1:** `[Nama Mahasiswa Luar Kelompok 1 / NPM]` | `[Aspek pemetaan strided / antrean]` | `[Isi masukan nyata dari reviewer 1]` | `[Isi revisi / klarifikasi yang dilakukan]` |
| **Reviewer 2:** `[Nama Mahasiswa Luar Kelompok 2 / NPM]` | `[Aspek verifikasi hazard / biaya logika]` | `[Isi masukan nyata dari reviewer 2]` | `[Isi revisi / klarifikasi yang dilakukan]` |

---

## D. Penilaian Sejawat Internal (Lampiran B)

*Skor `1` (sangat terbatas) sampai `4` (sangat baik).*

| Nama Rekan | Kontribusi | Kolaborasi | Tanggung Jawab | Bukti Singkat |
| :--- | :---: | :---: | :---: | :--- |
| Fahsya Salsabila (`G1A025011`) | `[1-4]` | `[1-4]` | `[1-4]` | Desain arsitektur bank, 4 workload, diagram blok (33,3%). |
| Alicia Khairunnisya (`G1A025025`) | `[1-4]` | `[1-4]` | `[1-4]` | Implementasi simulator, reorder bebas-hazard, 10 unit test (33,3%). |
| Jenny Ramadhani Putri (`G1A025075`) | `[1-4]` | `[1-4]` | `[1-4]` | Eksperimen metrik, analisis trade-off, revisi v1→v2, laporan (33,3%). |

---

## E. Refleksi Individu (200–300 Kata per Anggota — Lampiran B)

*Masing-masing anggota melengkapi refleksi pribadi 200–300 kata menjawab 6 pertanyaan wajib: (1) asumsi awal, (2) bukti pengubah asumsi, (3) keputusan desain yang dikontribusikan, (4) trade-off yang ditemukan, (5) hal yang direvisi, dan (6) perbaikan pada proyek berikutnya.*

### 1. Fahsya Salsabila (`G1A025011`) — *Architecture Designer*
`[Tulis 200–300 kata di sini mengenai perancangan pemetaan bank & 4 workload uji.]`

### 2. Alicia Khairunnisya (`G1A025025`) — *Simulation Engineer*
`[Tulis 200–300 kata di sini mengenai implementasi simulator, 4-Tap Multi-Fold XOR, dan jendela reorder bebas-hazard.]`

### 3. Jenny Ramadhani Putri (`G1A025075`) — *Performance Analyst*
`[Tulis 200–300 kata di sini mengenai eksperimen metrik, analisis trade-off biaya vs BLP, dan revisi v1->v2.]`
