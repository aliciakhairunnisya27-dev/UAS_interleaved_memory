# Lembar Proposal 1 Halaman (Lampiran A)

**Judul Project:** Perancangan Organisasi Memori Interleaved 8-Bank dengan Pemetaan Multi-Fold XOR dan Penjadwal Reorder Bebas-Hazard  
**Tema:** Memori — *Rancang organisasi memori interleaved untuk pola akses tertentu*  
**Anggota / NPM:**  
1. **Fahsya Salsabila** (`G1A025011`) — *Architecture Designer* (33,3%)  
2. **Alicia Khairunnisya** (`G1A025025`) — *Simulation Engineer* (33,3%)  
3. **Jenny Ramadhani Putri** (`G1A025075`) — *Performance Analyst* (33,3%)  

---

| Komponen proposal (1 halaman) | Isian kelompok |
| :--- | :--- |
| **Workload, masalah dan desain awal** | Kami menguji 4 pola akses memori 32-bit (1.024 akses/trace, kata 4 Byte): **(W1) Sekuensial** (`+4 B`), **(W2) Acak/Random** (ruang 32 KB), **(W3) Strided Matriks** (campuran *stride* 32 B, 256 B, dan 36 B), dan **(W4) Campuran Berfase**. Masalah desain awal: memori 1-bank (`Baseline-SingleBank`) selalu mengalami antrean penuh `8` siklus/akses (`125` akses/1k siklus), sedangkan *Low-Order Interleaving* 8-bank (`word_addr & 0x7`) langsung kolaps pada akses kolom matriks berjarak pangkat dua (*stride* 32 B & 256 B) karena seluruh permintaan jatuh ke bank yang sama. |
| **Asumsi awal dan bukti yang dibutuhkan** | **Asumsi yang dikritik:** (1) membagi memori menjadi 8 bank (*low-order*) otomatis mempercepat semua pola akses; (2) fungsi XOR sederhana 2-tap (`w ^ (w>>3)`) sudah cukup menghapus konflik *strided*. **Bukti yang dibutuhkan:** total siklus, rata-rata latensi per akses, *throughput* (akses/1k siklus), tingkat konflik bank (%), *Bank-Level Parallelism (BLP)*, rasio ketidakseimbangan bank, dan biaya logika relatif pada kondisi awal bank kosong (*idle*). |
| **Spesifikasi, diagram blok dan simulator** | Simulator ditulis menggunakan **Python 3** (pustaka standar) dengan input konfigurasi JSON (`configs/*.json`) dan trace CSV (`step,op,address,label`). Spesifikasi: lebar kata 4 Byte, latensi layanan tiap bank `8` siklus, laju isu bus `1` akses/siklus. Aliran data: `CPU/Bus -> Pemetaan Bank (4-Tap XOR) -> Reorder Window 4-Entri (Cek Hazard RAW/WAR/WAW) -> 8 Bank Memori Independen`. |
| **Dua alternatif desain dan pilihan awal** | 1. **Baseline:** `Baseline-SingleBank` (1 bank, biaya `1,00x`).<br>2. **Alternatif Pembanding:** `Alt-HighOrder-8Bank` (bit atas, biaya `1,14x`) dan `Alt-LowOrder-8Bank` (bit bawah, biaya `1,14x`).<br>**Pilihan awal (v1):** `Proposed-v1-XOR-InOrder` (pemetaan 2-tap XOR dengan antrean FIFO). |
| **Kontribusi inovasi dan metrik kinerja** | **Kontribusi Orisinal (Revisi v2):** Kombinasi **Pemetaan 4-Tap Multi-Fold XOR** (`w ^ (w>>3) ^ (w>>6) ^ (w>>9)`) untuk memecah *stride* 32 B maupun 256 B bersama **Jendela Reorder 4-Entri Bebas-Hazard** agar permintaan ke bank yang sedang kosong dapat mendahului permintaan yang tertahan konflik (*bypass Head-of-Line*) tanpa melanggar dependensi `RAW/WAR/WAW`. **Metrik:** Total Siklus, Latensi Rata-rata, *Throughput*, Konflik Bank (%), BLP, Imbalance Ratio, dan Biaya Logika Relatif. |
