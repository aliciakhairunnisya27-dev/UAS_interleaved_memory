# Panduan Presentasi 8 Slide, Demo 5 Menit, dan Tanya Jawab Individu

**Pembagian Waktu (15 Menit):** 5 menit paparan (maks. 8 slide) + 5 menit demo langsung + 5 menit tanya jawab individu.

---

## Garis Besar 8 Slide

1. **Slide 1 — Judul & Pembagian Kontribusi (33,3% Rata):**
   - Tema Memori: *Organisasi Memori Interleaved 8-Bank dengan Multi-Fold XOR & Reorder Bebas-Hazard*.
   - Fahsya Salsabila (`G1A025011`), Alicia Khairunnisya (`G1A025025`), Jenny Ramadhani Putri (`G1A025075`).
2. **Slide 2 — Dilema Awal & Asumsi yang Dikritisi:**
   - Mengapa 1 bank (`8,00` siklus/akses) dan *High-Order* gagal di akses sekuensial, sedangkan *Low-Order* gagal di *strided* pangkat dua (`5,67` siklus/akses di `W3`).
3. **Slide 3 — Spesifikasi 4 Workload & Metrik Uji:**
   - `W1` Sekuensial, `W2` Acak, `W3` Strided Matriks (`32 B, 256 B, 36 B`), `W4` Campuran Berfase (masing-masing 1.024 akses, 8 bank × 8 siklus layanan).
4. **Slide 4 — Perbandingan Pemetaan Klasik:**
   - `Baseline-SingleBank` (`1,00x`) vs `Alt-HighOrder-8Bank` (`1,14x`) vs `Alt-LowOrder-8Bank` (`1,14x`).
5. **Slide 5 — Desain Awal v1 (`2-Tap XOR + FIFO`) & Temuan Kelemahan:**
   - `v1` memangkas `W3` dari `5.808` ke `3.675` siklus, namun tetap gagal pada *stride* 256 B dan masih terhambat antrean *Head-of-Line* di `W2` (`2.860` siklus).
6. **Slide 6 — Inovasi & Revisi v2 (`4-Tap Multi-Fold XOR + 4-Entry Reorder`):**
   - Diagram blok `w ^ (w>>3) ^ (w>>6) ^ (w>>9)` + jendela *reorder* 4-entri yang memeriksa hazard `RAW/WAR/WAW`.
7. **Slide 7 — Hasil Eksperimen & Trade-off Biaya vs Kinerja:**
   - `W2 Random`: turun ke `1.681` siklus (**1,77x lebih cepat** dari Low-Order); `W3 Strided`: turun ke `1.928` siklus (**3,01x lebih cepat** dari Low-Order, *imbalance* turun `5,67 → 1,21`); biaya logika naik wajar ke `1,34x` (`+17,5%` di atas 8-bank standar).
8. **Slide 8 — Verifikasi 10 Unit Test, Batas Model & Kesimpulan:**
   - 10/10 pengujian lulus (`0,002s`), batas simulasi (*single-channel controller* tanpa model *row-buffer* DRAM fisik), dan kesimpulan perubahan perspektif.

---

## Panduan Demo Langsung (5 Menit)

1. Buka Windows PowerShell:
   ```powershell
   cd C:\Users\alici\Documents\uas-oak-interleaved-memory
   ```
2. Jalankan 10 *unit test* (tunjukkan pembuktian *stride* 256 B & penjagaan *hazard* `RAW/WAR/WAW`):
   ```powershell
   python -m unittest discover -s tests -v
   ```
3. Jalankan simulator lengkap dengan trace detail pada `W3` dan rincian biaya logika:
   ```powershell
   python -m src.cli --trace-steps 12 --show-cost
   ```
   Tunjukkan perbedaan langsung di layar: pada `Alt-LowOrder-8Bank` empat permintaan awal jatuh ke `bank=0` sehingga antrean macet (`stall=7`), sedangkan pada `Proposed-v2-FoldXOR-Reorder` permintaan `step=0003` dan `step=0004` langsung menyalip (`reordered=1`, `stall=0`) ke `bank=1` dan `bank=2`.
4. Buka dashboard visual di browser:
   ```powershell
   start results\dashboard.html
   ```
   Klik tab **W1**, **W2**, **W3**, dan **W4** untuk memperlihatkan grafik batang dan pergeseran nilai *BLP* serta *Imbalance Ratio*.

---

## Tanya Jawab Individu (Ringkasan Pertahanan Desain)

- **Mengapa pada `W1 Sequential` murni, `Alt-LowOrder` (`1.031` siklus) sedikit lebih cepat daripada `Proposed-v2` (`1.143` siklus)?**  
  Karena *Low-Order* menaruh kata berurutan tepat ke Bank `0,1,2,3,4,5,6,7` tanpa bentrok di batas blok 8-kata, sedangkan pemetaan *XOR* menukar urutan bank tiap pindah blok 8-kata sehingga muncul sedikit tabrakan di batas blok (`2,73%`). Ini adalah *trade-off* nyata: kita mengorbankan ~10% pada sekuensial murni demi meraih **kecepatan 1,77x lebih tinggi di acak (`W2`) dan 3,01x di strided matriks (`W3`)**.
- **Bagaimana menjamin *reorder* tidak merusak kebenaran program saat membaca/menulis alamat yang sama?**  
  Fungsi `_has_address_hazard` selalu memeriksa apakah ada permintaan yang lebih tua di jendela 4-entri dengan `word_addr` yang sama dan minimal salah satunya adalah operasi tulis (`W`). Jika ada hazard `RAW`, `WAR`, atau `WAW`, permintaan lebih muda ditahan sampai permintaan lebih tua selesai dijadwalkan (terverifikasi pada `test_07`).
