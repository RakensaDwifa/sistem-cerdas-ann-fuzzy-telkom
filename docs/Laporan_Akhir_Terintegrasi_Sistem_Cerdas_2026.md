# LAPORAN AKHIR TERINTEGRASI TUGAS BESAR SISTEM CERDAS 2026

## Pengembangan Sistem Pengukuran dan Pencocokan Warna Berbasis Smartphone Menggunakan Artificial Neural Network dan Fuzzy Logic

- **Mata Kuliah:** Sistem Cerdas (Capaian CPMK-2 & CPMK-3)
- **Tim Dosen Pengampu & Penguji:** CMI, DDW, AQR
- **Program Studi:** S1 Teknik Fisika, Fakultas Teknik Elektro, Telkom University
- **Tahun Akademik:** 2026
- **Anggota Kelompok:**
  1. **Rakensa Dwifa Noverdiastra** — NIM `101042330033` (Kelas TF-47-02)
  2. `[Nama Anggota 2]` — NIM `[NIM Anggota 2]` *(silakan lengkapi sesuai anggota kelompok)*
  3. `[Nama Anggota 3]` — NIM `[NIM Anggota 3]` *(opsional, sesuai TOR kelompok 2–3 mahasiswa)*

---

## Ringkasan Eksekutif

Laporan akhir terintegrasi ini mendokumentasikan perancangan, implementasi, pengujian, dan analisis kritis sistem pengukuran serta pencocokan warna larutan berbasis kamera *smartphone* yang memadukan **Artificial Neural Network (ANN)** pada Tahap I (CPMK-2) dan **Fuzzy Logic Controller (Mamdani)** pada Tahap II (CPMK-3), sesuai seluruh ketentuan **Term of Reference (TOR) Sistem Cerdas 2026**.

1. **Tahap I — Koreksi Pencahayaan RGB Berbasis PyTorch ANN (CPMK-2):** Dataset terdiri atas **30 campuran pewarna makanan × 3 kondisi pencahayaan = 90 citra** yang diambil bersama kartu referensi abu-abu netral 18% menggunakan *Pro Mode* terkunci, lalu dibagi dengan *zero-leakage group split* **20/4/6** (60 Train / 12 Validation / 18 Unseen Test). Dari perbandingan 2 konfigurasi, **Model 2 (`6 → 32 → 16 → 3`, 803 parameter)** dengan *best validation checkpoint* (epoch `1267`) menurunkan rata-rata MAE data uji dari **`33.64` menjadi `10.67` (reduksi `68.3%`)**. Pengujian pada pencahayaan yang tidak dilatih (*unseen lighting*) turut menurunkan MAE sebesar **`68.10%`** (skenario interpolasi *Leave-Out Tengah*) dan **`77.14%`** (skenario ekstrapolasi *Leave-Out Redup*).
2. **Tahap II — Karakterisasi Pewarna & Kontrol Pencampuran Fuzzy Mamdani (CPMK-3):** Karakterisasi pewarna primer mengonfirmasi sifat absorpsi optik subtraktif (Merah menyerap Hijau dominan `-8.07/tetes`, Kuning menyerap Biru hingga jenuh `12.01 → 0.29`, Biru menyerap Merah drastis sejak tetes pertama). Audit kualitas data secara jujur mengidentifikasi 14 sampel biner/tersier dengan indikasi pergeseran ROI serta 1 anomali urutan pencahayaan (`M1 K4 B2`). Kontroler **Fuzzy Mamdani 3-Input 3-Output (19 aturan, defuzzifikasi Centroid)** dengan batas 5 tetes/langkah, batas total 25 tetes (`1.25 ml`), dan maks 6 langkah diuji secara *closed-loop* pada **3 warna target × 2 kondisi pencahayaan (`Tengah` & `Redup`) = 6 percobaan simulasi komputasi**. Target 1 (Oranye) mencapai toleransi $E_{RGB} \le 15.0$ pada kedua pencahayaan dalam **3 langkah** (`E = 14.89` dan `14.65`, reduksi >82%), sedangkan Target 2 (Hijau, `E = 23.20–25.29`) dan Target 3 (Ungu, `E = 32.01–32.79`) berhenti secara aman oleh aturan proteksi *overshoot* akibat *cross-channel dye coupling* dan sifat *irreversible* pewarna.

---

## BAB I — PENDAHULUAN

### 1.1 Latar Belakang
Pengukuran warna menggunakan kamera *smartphone* menawarkan alternatif instrumentasi optik berbiaya rendah dibandingkan spektrofotometer laboratorium. Namun, intensitas RGB digital yang direkam sensor CMOS merupakan fungsi perkalian antara spektrum sumber cahaya eksternal, reflektansi/transmitansi objek, serta respons non-linier sensor. Akibatnya, sampel larutan yang identik dapat menghasilkan pembacaan RGB sangat berbeda ketika intensitas maupun suhu warna lampu berubah.

Untuk menstabilkan pengukuran tersebut, sistem ini menambahkan objek acuan berupa **kartu abu-abu netral 18%** dalam bingkai foto yang sama dan melatih **Artificial Neural Network (ANN)** guna memetakan nilai RGB terdistorsi kembali ke ruang RGB pencahayaan acuan. Keluaran RGB terkoreksi tersebut selanjutnya diumpankan ke **kontroler Fuzzy Logic Mamdani** untuk menentukan volume penambahan larutan stok pewarna Merah (M), Kuning (K), dan Biru (B) secara berulang (*closed-loop*) hingga mendekati warna target. Objek eksperimen berupa larutan pewarna makanan dalam 100 ml air sebagai penyederhanaan proses pencampuran cat.

### 1.2 Rumusan Masalah (TOR Bagian 4)
1. Bagaimana memperoleh dataset warna berbasis *smartphone* yang konsisten dan dapat ditelusuri?
2. Bagaimana merancang arsitektur ANN untuk mengoreksi pengaruh pencahayaan eksternal terhadap pengukuran RGB?
3. Seberapa baik kinerja generalisasi ANN pada campuran baru dan kondisi pencahayaan yang tidak digunakan saat pelatihan?
4. Bagaimana menyusun fungsi keanggotaan dan basis aturan Fuzzy berdasarkan karakterisasi pengaruh penambahan pewarna terhadap RGB?
5. Bagaimana mengintegrasikan akuisisi RGB, koreksi ANN, dan inferensi Fuzzy dalam siklus *closed-loop* untuk mendekati warna target?
6. Apa saja keterbatasan sistem akibat kesalahan pengukuran, kesalahan model ANN, dan sifat penambahan pewarna yang tidak dapat dibatalkan (*irreversible*)?

### 1.3 Tujuan (TOR Bagian 5)
1. Merancang eksperimen pengukuran warna berbasis *smartphone* secara terkontrol.
2. Mengolah dataset dan menerapkan ANN untuk pemodelan koreksi pencahayaan RGB.
3. Menjelaskan arsitektur, normalisasi, pembagian data, proses pelatihan, indikasi *overfitting*, dan evaluasi ANN.
4. Merancang kontroler Fuzzy Mamdani multivariabel (3 masukan error, 3 keluaran volume tetes).
5. Mengintegrasikan ANN dan Fuzzy dalam siklus pencampuran warna *closed-loop*.
6. Mengevaluasi kinerja sistem secara objektif serta menjelaskan penyebab keberhasilan maupun kegagalannya.
7. Mendemonstrasikan pemahaman teknis melalui perhitungan manual, pengujian terverifikasi, dan penjelasan individu.

### 1.4 Ruang Lingkup & Kendala Sistem (TOR Bagian 6 & 7)
- **Tahap I (CPMK-2):** Pemetaan 6 masukan ke 3 keluaran $[R_c, G_c, B_c] = f_{ANN}(R_s, G_s, B_s, R_{ref}, G_{ref}, B_{ref})$, membandingkan minimal 2 konfigurasi ANN.
- **Tahap II (CPMK-3):** Kontroler Fuzzy Mamdani dengan masukan error kanal $e_R = R_t - R_c$, $e_G = G_t - G_c$, $e_B = B_t - B_c$ dan keluaran volume penambahan larutan stok pewarna $(\Delta V_M, \Delta V_K, \Delta V_B)$ secara manual tanpa kewajiban pompa otomatis.
- **Batas Kontrol Terdokumentasi (`TOR §7.7`):** Maksimal **5 tetes/warna/langkah** (`0.25 ml`), batas volume total **25 tetes** (`1.25 ml`) dalam 100 ml air, maksimal **6 langkah**, dan toleransi numerik $E_{RGB} \le 15.0$.

---

## BAB II — METODOLOGI EKSPERIMEN & PENGOLAHAN DATASET

### 2.1 Daftar Perangkat dan Bahan (TOR Bagian 9.7 & 14)

| Kategori | Perangkat / Bahan | Spesifikasi & Standar Penggunaan |
| :--- | :--- | :--- |
| **Sensor Optik** | Smartphone (1 unit tetap) | Kamera *Pro Mode* terkunci: ISO 400, WB 5500K, Shutter 1/8s, Manual Focus, Auto-HDR & AI Scene Enhancer nonaktif. *(Catat model unit saat sidang: `[Model Smartphone]`)* |
| **Penopang & Latar** | Tripod & Latar Belakang Putih | Posisi kamera tegak lurus tetap; alas kertas putih polos bebas kilap. |
| **Objek Referensi** | Kartu Abu-Abu Netral 18% | $L^* = 50$, diletakkan permanen 5 cm di samping wadah, bebas bayangan wadah. |
| **Pencahayaan** | Lampu LED Meja + Dimmer/Jarak | 3 kondisi: Terang (Acuan 5500K, jarak 25 cm), Tengah (hangat/sedang), Redup (~40% fluks). |
| **Wadah & Alat Ukur** | Gelas Plastik Transparan & Spuit 50 ml | Volume pelarut tetap **100 ml** air bersih (`50 ml × 2`) untuk menjaga konsistensi tinggi kolom cairan. |
| **Larutan Stok Pewarna** | Pewarna Makanan Merah (M), Kuning (K), Biru (B) | Konsentrasi stok tetap dari botol tetes pabrikan *(merek & rasio pengenceran bila ada: `[Merek Pewarna / Stok 100%]`)*. Diteteskan vertikal 90° (`~0.05 ml/tetes`). |
| **Komputasi & Pustaka** | Python 3.13.5 | `torch`, `numpy`, `scipy`, `scikit-fuzzy`, `opencv-python`, `matplotlib`, `python-pptx`, `python-docx`. |

### 2.2 Protokol Pengumpulan 90 Citra & Ekstraksi ROI
Dataset dibangun dari **30 resep campuran berbeda** (6 primer monokromatik: `M1, M5, K1, K5, B1, B5`; 15 campuran biner `M+K`, `K+B`, `M+B`; dan 9 campuran tersier `M+K+B`). Masing-masing campuran diaduk perlahan selama 5 detik hingga homogen tanpa gelembung, lalu dipotret pada 3 kondisi pencahayaan sehingga total terkumpul **90 citra** (`data/dataset_sistem_cerdas_90.csv`).

Untuk mereduksi *shot-noise* piksel tunggal dan menghindari refraksi meniskus tepi gelas, ekstraksi RGB menggunakan rata-rata spasial (*spatial mean*) pada dua *Region of Interest* (ROI) baku:
- **ROI Sampel Cairan:** `Y=[430:510], X=[600:680]` (6.400 piksel) $\rightarrow [R_s, G_s, B_s]$.
- **ROI Kartu Referensi 18%:** `Y=[450:550], X=[200:300]` (10.000 piksel) $\rightarrow [R_{ref}, G_{ref}, B_{ref}]$.
- **Ground Truth Target Acuan:** Nilai $[R_t, G_t, B_t]$ diambil dari pengukuran campuran yang sama pada kondisi pencahayaan `Terang`.

![Setup Visual Pengambilan Sampel dan Kartu Referensi](../results/sample_setup_visual.png)

### 2.3 Normalisasi & Zero-Leakage Group Split (20/4/6)
Sesuai larangan TOR bahwa *foto dari campuran yang sama tidak boleh tersebar pada data latih dan data uji*, pembagian dilakukan ketat berbasis identitas campuran:
- **Data Latih (`Train` — 66.7%):** 20 campuran × 3 pencahayaan = **60 sampel**.
- **Data Validasi (`Validation` — 13.3%):** 4 campuran proporsional (`K5`, `M2 K4`, `K3 B3`, `M2 K2 B2`) × 3 pencahayaan = **12 sampel**, dipakai untuk memantau *overfitting* dan menyimpan *best validation checkpoint*.
- **Data Uji Independen (`Test Unseen` — 20.0%):** 6 campuran yang sama sekali belum pernah dilihat selama pelatihan maupun validasi (`B5`, `M3 K3`, `K2 B4`, `M2 B4`, `M1 K1 B3`, `M4 K2 B1`) × 3 pencahayaan = **18 sampel**.

Seluruh fitur masukan dan target dinormalisasi secara linear ke rentang $[0.0, 1.0]$ dengan membagi nilai 8-bit terhadap `255.0` guna menstabilkan gradien *optimizer* Adam.

---

## BAB III — PEMODELAN & EVALUASI ANN (TAHAP I / CPMK-2)

### 3.1 Perbandingan Dua Konfigurasi Arsitektur ANN
Dua arsitektur *Multi-Layer Perceptron* (MLP) dilatih pada pembagian data 20/4/6 yang identik menggunakan PyTorch (`torch.manual_seed(42)`), *optimizer* **Adam (`lr = 0.005`)**, fungsi kehilangan **Mean Squared Error (MSE)**, selama **1500 epoch** dengan mekanisme penyimpanan bobot pada *Validation MSE* terendah:
1. **Model 1 (Baseline — 1 Hidden Layer):** `Input(6) → Linear(16) → ReLU → Linear(3)` (total **163 parameter**).
2. **Model 2 (Champion — 2 Hidden Layers):** `Input(6) → Linear(32) → ReLU → Linear(16) → ReLU → Linear(3)` (total **803 parameter**).

![Kurva Pelatihan dan Validasi ANN](../results/grafik_loss_pelatihan_ann.png)

**Analisis Kurva Loss & Indikasi Overfitting:**
Pada kedua arsitektur, *Train Loss* dan *Validation Loss* turun tajam dalam 250 epoch awal lalu melandai stabil di bawah `0.005`. Pada **Model 2**, *Validation MSE* mencapai titik minimum (`0.00283`) pada **epoch `1267`**; setelah titik tersebut, *Train Loss* terus sedikit turun sementara *Validation Loss* mendatar/sedikit naik — indikasi awal *mild overfitting*. Penggunaan *best validation checkpoint* secara efektif mengunci bobot pada kapasitas generalisasi terbaiknya.

### 3.2 Evaluasi Benchmark MAE Sebelum & Sesudah Koreksi

| Konfigurasi | Best Epoch | Val MAE | MAE R | MAE G | MAE B | Mean MAE | Penurunan Error |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Sebelum Koreksi (Baseline) | - | - | 36.27 | 36.02 | 28.63 | 33.64 | 0.0% |
| Model 1 (1 Hidden Layer: 16) | 1500 | 14.08 | 11.64 | 12.27 | 9.63 | 11.18 | 66.8% |
| Model 2 (2 Hidden Layer: 32-16) | 1267 | 10.73 | 10.11 | 11.29 | 10.63 | 10.67 | 68.3% |

**Model 2** terpilih sebagai model final (`models/model_ann_koreksi_terbaik.pt`) karena menghasilkan *Validation MAE* (`10.73`) dan *Test MAE* (`10.67`) terendah, menekan rata-rata kesalahan pengukuran hingga **`68.3%`** dibandingkan baseline sebelum koreksi (`33.64`).

### 3.3 Rincian Prediksi 18 Sampel Uji & Pelaporan Kasus Memburuk (TOR Bagian 11)

| Campuran | Kondisi | Raw RGB | Prediksi ANN (Rc, Gc, Bc) | Target Acuan (Rt, Gt, Bt) | E Sebelum | E Sesudah | Status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| B5 | Terang | (80.2, 86.9, 86.6) | (89.3, 105.9, 103.3) | (80.2, 86.9, 86.6) | 0.00 | 15.50 | Memburuk (Residu Acuan) |
| B5 | Tengah | (49.0, 56.1, 55.3) | (83.9, 93.2, 84.3) | (80.2, 86.9, 86.6) | 31.06 | 4.39 | Membaik |
| B5 | Redup | (31.7, 38.4, 38.5) | (88.4, 95.1, 74.5) | (80.2, 86.9, 86.6) | 48.34 | 9.64 | Membaik |
| K2 B4 | Terang | (221.9, 227.6, 160.2) | (226.1, 228.6, 161.3) | (221.9, 227.6, 160.2) | 0.00 | 2.57 | Memburuk (Residu Acuan) |
| K2 B4 | Tengah | (169.8, 176.2, 117.8) | (220.8, 225.4, 156.5) | (221.9, 227.6, 160.2) | 48.84 | 2.58 | Membaik |
| K2 B4 | Redup | (133.9, 138.0, 96.0) | (210.3, 213.5, 151.9) | (221.9, 227.6, 160.2) | 81.44 | 11.59 | Membaik |
| M1 K1 B3 | Terang | (167.0, 185.3, 124.6) | (181.0, 199.4, 141.0) | (167.0, 185.3, 124.6) | 0.00 | 14.90 | Memburuk (Residu Acuan) |
| M1 K1 B3 | Tengah | (121.0, 136.2, 87.4) | (178.7, 195.6, 139.2) | (167.0, 185.3, 124.6) | 44.38 | 12.35 | Membaik |
| M1 K1 B3 | Redup | (92.1, 105.9, 65.7) | (166.5, 180.3, 121.5) | (167.0, 185.3, 124.6) | 71.60 | 3.39 | Membaik |
| M2 B4 | Terang | (148.1, 155.7, 110.1) | (174.4, 183.3, 139.4) | (148.1, 155.7, 110.1) | 0.00 | 27.72 | Memburuk (Residu Acuan) |
| M2 B4 | Tengah | (112.2, 120.8, 80.4) | (173.6, 183.7, 133.7) | (148.1, 155.7, 110.1) | 33.61 | 25.74 | Membaik |
| M2 B4 | Redup | (94.9, 100.4, 68.8) | (174.1, 179.6, 128.6) | (148.1, 155.7, 110.1) | 50.33 | 23.01 | Membaik |
| M3 K3 | Terang | (225.8, 222.0, 161.1) | (221.3, 214.3, 158.3) | (225.8, 222.0, 161.1) | 0.00 | 5.37 | Memburuk (Residu Acuan) |
| M3 K3 | Tengah | (171.3, 171.3, 116.1) | (214.8, 213.5, 151.7) | (225.8, 222.0, 161.1) | 50.22 | 9.70 | Membaik |
| M3 K3 | Redup | (136.6, 134.6, 93.1) | (208.4, 205.9, 150.2) | (225.8, 222.0, 161.1) | 82.08 | 15.09 | Membaik |
| M4 K2 B1 | Terang | (87.6, 86.7, 53.1) | (85.6, 82.0, 49.2) | (87.6, 86.7, 53.1) | 0.00 | 3.73 | Memburuk (Residu Acuan) |
| M4 K2 B1 | Tengah | (55.8, 58.3, 32.1) | (82.4, 81.3, 43.1) | (87.6, 86.7, 53.1) | 27.47 | 7.22 | Membaik |
| M4 K2 B1 | Redup | (40.1, 43.8, 24.7) | (87.7, 88.1, 48.9) | (87.6, 86.7, 53.1) | 40.44 | 2.58 | Membaik |

**Pelaporan Kondisi Ketika Koreksi Memperburuk Hasil (Wajib TOR §11):**
Pada **6 dari 18 sampel** uji yang berada pada kondisi pencahayaan acuan `Terang` (error awal `0.00` karena nilai mentah sudah menjadi *ground truth*), koreksi ANN menimbulkan residu aproksimasi global berkisar **`2.57` hingga `27.72`** (residu terbesar terjadi pada `M2 B4 Terang` = `27.72`, sedangkan terkecil pada `K2 B4 Terang` = `2.57`). Hal ini wajar pada pemetaan non-linier tanpa *identity skip-connection*, namun sangat sepadan karena pada 12 sampel kondisi `Tengah` dan `Redup` error ditekan drastis (contoh: `K2 B4 Redup` turun dari `81.44 → 11.59`, `M1 K1 B3 Redup` dari `71.60 → 3.39`, dan `M4 K2 B1 Redup` dari `40.44 → 2.58`).

### 3.4 Evaluasi pada Pencahayaan Tidak Dilatih (*Unseen Lighting*, TOR Bagian 4.3 & 8)
Untuk menjawab Rumusan Masalah 3 secara ketat, dilakukan dua eksperimen *Leave-One-Lighting-Out* menggunakan arsitektur Model 2 di mana **satu kondisi pencahayaan dikeluarkan seluruhnya dari data latih dan validasi**:

| Skenario | Cahaya Latih | Cahaya Uji (Unseen) | Best Ep | MAE Sebelum (Unseen-6) | MAE Sesudah (Unseen-6) | Reduksi (Unseen-6) | MAE All-30 (Reduksi) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Leave-Out Tengah (Interpolasi) | Terang+Redup | Tengah | 1455 | 39.08 | 12.47 | 68.10% | 10.12 (74.55%) |
| Leave-Out Redup (Ekstrapolasi) | Terang+Tengah | Redup | 868 | 61.85 | 14.14 | 77.14% | 20.29 (67.86%) |

![Evaluasi Generalisasi ANN pada Pencahayaan Unseen](../results/grafik_evaluasi_unseen_lighting.png)

Hasil membuktikan bahwa keberadaan vektor kartu referensi abu-abu $[R_{ref}, G_{ref}, B_{ref}]$ membuat ANN mampu menggeneralisasi **baik secara interpolasi** (*Leave-Out Tengah*: reduksi `68.10%` pada 6 campuran *unseen*) **maupun ekstrapolasi** (*Leave-Out Redup*: reduksi `77.14%` pada 6 campuran *unseen*).

### 3.5 Contoh Perhitungan Manual ANN (Persiapan Ujian Individu CPMK-2)
Sebagai bukti pemahaman matematis individu (`TOR §5.7, §15`), berikut alur perhitungan inferensi ANN untuk sampel `B5 Tengah`:
1. **Input Mentah:** $[R_s, G_s, B_s, R_{ref}, G_{ref}, B_{ref}] = [49.01, 56.12, 55.35, 155.13, 160.30, 99.31]$.
2. **Normalisasi ke $[0, 1]$:**
   $$x = \frac{[49.01, 56.12, 55.35, 155.13, 160.30, 99.31]}{255} = [0.1922, 0.2201, 0.2171, 0.6084, 0.6286, 0.3895]$$
3. **Propagasi Maju (*Forward Pass* Model 2):**
   - Lapisan Tersembunyi 1 (32 neuron): $h^{(1)} = \text{ReLU}(W^{(1)} x + b^{(1)})$, dengan $\text{ReLU}(z) = \max(0, z)$.
   - Lapisan Tersembunyi 2 (16 neuron): $h^{(2)} = \text{ReLU}(W^{(2)} h^{(1)} + b^{(2)})$.
   - Lapisan Keluaran (3 neuron): $\hat{y} = W^{(3)} h^{(2)} + b^{(3)} = [0.3290, 0.3655, 0.3306]$.
4. **Denormalisasi ke Skala 8-bit:** $[R_c, G_c, B_c] = 255 \times \hat{y} = [83.9, 93.2, 84.3]$.
5. **Perhitungan Error terhadap Ground Truth $[80.2, 86.9, 86.6]$:**
   - Error Euclidean sebelum koreksi: $E_{sebelum} = \sqrt{\frac{(49.0-80.2)^2 + (56.1-86.9)^2 + (55.3-86.6)^2}{3}} = 31.06$.
   - Error Euclidean sesudah koreksi: $E_{sesudah} = \sqrt{\frac{(83.9-80.2)^2 + (93.2-86.9)^2 + (84.3-86.6)^2}{3}} = 4.39$ (penurunan **85.9%**).

---

## BAB IV — KARAKTERISASI PEWARNA & DESAIN FUZZY LOGIC (TAHAP II / CPMK-3)

### 4.1 Karakterisasi Pengaruh Penambahan Pewarna terhadap RGB
Analisis karakterisasi dijalankan melalui `src/characterize_mixing.py` pada kondisi acuan `Terang`. Tabel berikut merangkum perbandingan hasil pengukuran langsung pewarna primer murni, regresi multivariat subset bersih (`n=16`), dan regresi seluruh 30 resep:

| Metode Analisis | Pewarna | dR/tetes | dG/tetes | dB/tetes | Catatan Fisika |
| --- | --- | --- | --- | --- | --- |
| Primer Murni (M1->M5) | Merah (M) | -3.79 | -8.07 | -1.61 | Menyerap G paling kuat (-8.08/tetes) & B |
| Primer Murni (K1->K5) | Kuning (K) | +1.21 | -1.28 | -2.93 | Menyerap B hingga mendekati nol (12.01 -> 0.29) |
| Primer Murni (B1->B5) | Biru (B) | +0.58 | -8.45 | -13.28 | R sudah terserap kuat sejak B1 (~78), G & B turun tajam |
| Regresi Subset Bersih (n=16) | Merah (M) | -7.34 | -16.17 | -1.51 | Bebas sampel anomali ROI |
| Regresi Subset Bersih (n=16) | Kuning (K) | -1.30 | -3.40 | -8.00 | Bebas sampel anomali ROI |
| Regresi Subset Bersih (n=16) | Biru (B) | -14.50 | -2.17 | +14.74 | Bebas sampel anomali ROI |
| Regresi Seluruh Dataset (n=30) | Merah (M) | +0.51 | -1.78 | +7.35 | Terdistorsi anomali ROI biner/tersier |
| Regresi Seluruh Dataset (n=30) | Kuning (K) | +1.57 | -0.34 | -1.49 | Terdistorsi anomali ROI biner/tersier |
| Regresi Seluruh Dataset (n=30) | Biru (B) | -0.18 | +7.12 | +17.67 | Terdistorsi anomali ROI biner/tersier |

![Karakterisasi Pengaruh Pewarna M, K, B terhadap Kanal RGB](../results/karakterisasi_respon_pewarna.png)

**Audit Kualitas Data Karakterisasi (Transparansi TOR §14):**
Regresi linear pada seluruh 30 resep memunculkan gradien positif yang tidak fisis (`dB` menaikkan G sebesar `+7.12` dan B sebesar `+17.67`). Audit objektif terhadap `dataset_sistem_cerdas_90.csv` mengungkap akar penyebabnya:
1. Terdapat **14 sampel campuran biner/tersier** (`K1 B5`, `K2 B4`, `K3 B3`, `K4 B2`, `K5 B1`, `M1 B5`, `M1 K1 B1`, `M2 K2 B2`, `M3 B3`, `M3 K3`, `M4 B2`, `M4 K2`, `M5 B1`, `M5 K1`) yang nilai RGB sampelnya hampir identik dengan kartu abu-abu referensi (selisih rata-rata 1.1–19.7), mengindikasikan pergeseran posisi gelas terhadap koordinat ROI statis atau pantulan kuat latar putih.
2. Terdapat **1 anomali urutan iluminansi** pada `M1 K4 B2` di mana `Redup Rs=76.3` lebih tinggi daripada `Tengah Rs=49.4`.

Oleh karena itu, sesuai prinsip rekayasa dan etika ilmiah, data tidak direkayasa; sebaliknya anomali dilaporkan secara transparan, dan perancangan kontroler Fuzzy diturunkan dari **kaidah absorpsi optik subtraktif yang terverifikasi pada sampel primer murni dan subset bersih (`n=16`)**:
- **Merah (M):** Menyerap kanal **Hijau (G)** dominan (`-8.07` primer / `-16.17` subset bersih) serta sekunder Biru (B).
- **Kuning (K):** Menyerap kanal **Biru (B)** sangat tajam (`12.01 → 0.29` pada `K1→K5`, `-8.00` subset bersih) dengan pengaruh minim pada R & G.
- **Biru (B):** Menyerap kanal **Merah (R)** drastis sejak tetes pertama (`-14.50` subset bersih) serta sekunder Hijau (G).

### 4.2 Variabel, Semesta Pembicaraan & Fungsi Keanggotaan Fuzzy Mamdani
Kontroler dirancang pada `src/fuzzy_controller.py` menggunakan inferensi **Mamdani (MIN–MAX)** dan **defuzzifikasi Centroid**:
- **3 Masukan Error:** $e_R = R_t - R_c$, $e_G = G_t - G_c$, $e_B = B_t - B_c$ pada semesta penuh **$[-255, 255]$** (menghindari saturasi *clipping* saat mulai dari air bening `RGB 245, 245, 245`).
  - `VLN` (*Very Large Negative*): Trapesium `[-255, -255, -145, -85]`
  - `LN` (*Large Negative*): Segitiga `[-125, -75, -30]`
  - `SN` (*Small Negative*): Segitiga `[-50, -22, -4]`
  - `Z` (*Zero / On-Target*): Segitiga `[-14, 0, 14]`
  - `P` (*Positive / Over-Darkened*): Trapesium `[4, 20, 255, 255]`
- **3 Keluaran Tetes per Langkah:** $\Delta V_M, \Delta V_K, \Delta V_B$ pada semesta **$[0, 5]$ tetes** (`0.00–0.25 ml/langkah`), dibulatkan ke tetes diskrit integer:
  - `Z` (Zero): Segitiga `[0.0, 0.0, 0.45]`
  - `S` (Small, ~1 tetes): Segitiga `[0.25, 1.0, 1.85]`
  - `M` (Medium, ~2–3 tetes): Segitiga `[1.5, 2.5, 3.5]`
  - `L` (Large, ~4–5 tetes): Trapesium `[3.0, 4.0, 5.0, 5.0]`

![Desain Fungsi Keanggotaan Fuzzy Logic Mamdani](../results/grafik_fungsi_keanggotaan_fuzzy.png)

### 4.3 Basis Aturan Mamdani (19 Aturan) & Alasan Desain

| ID | Antecedent (IF) | Konsekuen (THEN) | Alasan Desain Fisika Subtraktif |
| :---: | :--- | :---: | :--- |
| **R1** | `eG=VLN AND NOT eR=VLN AND NOT eB=P` | `dM = L` | Defisit hijau sangat besar tanpa dominasi biru → tetes Merah besar |
| **R2** | `eG=LN AND NOT eR=VLN AND NOT eB=P` | `dM = M` | Defisit hijau besar → tetes Merah sedang |
| **R3** | `eG=SN AND NOT eR=VLN AND NOT eB=P` | `dM = S` | Defisit hijau kecil → koreksi halus 1 tetes Merah |
| **R4** | `eG=VLN AND eR=VLN AND NOT eB=P` | `dM = S` | Tahan Merah saat Biru juga bekerja keras menyerap G |
| **R5** | `eG=Z OR eG=P OR eB=P` | `dM = Z` | Hentikan Merah jika G tercapai/overshoot atau B sudah terlalu gelap |
| **R6** | `eR=VLN AND (eG=LN OR eG=SN)` | `dM = Z` | Biarkan Biru menyerap G terlebih dulu pada target Hijau/Biru |
| **R7** | `eB=VLN AND NOT eG=VLN` | `dK = L` | Defisit biru sangat besar → tetes Kuning besar |
| **R8** | `eB=LN AND NOT eG=VLN AND NOT eG=LN` | `dK = M` | Defisit biru besar (bukan target ungu) → tetes Kuning sedang |
| **R9** | `eB=SN AND NOT eG=VLN AND NOT eG=LN` | `dK = S` | Koreksi halus kanal biru → 1 tetes Kuning |
| **R10** | `eB=VLN AND eG=VLN` | `dK = S` | Tahan Kuning saat Merah juga turut menyerap B |
| **R11** | `eB=Z OR eB=P` | `dK = Z` | Hentikan Kuning saat kanal B sudah mencapai/melewati target |
| **R12** | `(eG=VLN OR eG=LN) AND (eB=LN OR eB=SN)` | `dK = Z` | Proteksi target Ungu dari kontaminasi Kuning |
| **R13** | `eR=VLN AND NOT eG=P` | `dB = L` | Defisit merah sangat besar → tetes Biru besar |
| **R14** | `eR=LN AND NOT eG=P AND NOT eB=VLN` | `dB = M` | Defisit merah besar → tetes Biru sedang |
| **R15** | `eR=SN AND NOT eG=P AND NOT eB=VLN AND NOT eB=LN` | `dB = S` | Koreksi halus kanal merah → 1 tetes Biru |
| **R16** | `eR=LN AND eB=VLN AND NOT eG=P` | `dB = S` | Tetes Biru lembut saat B juga sangat negatif |
| **R17** | `eR=Z OR eR=P OR eG=P` | `dB = Z` | Hentikan Biru saat R sudah tercapai atau G sudah overshoot |
| **R18** | `eR=SN AND (eB=VLN OR eB=LN)` | `dB = Z` | Proteksi target Oranye dari kontaminasi Biru |
| **R19** | `(eR=Z|P) AND (eG=Z|P) AND (eB=Z|P)` | `dM=Z, dK=Z, dB=Z` | Kondisi seimbang / on-target / jenuh → stop total |

### 4.4 Contoh Perhitungan Manual Fuzzy Mamdani (Persiapan Ujian Individu CPMK-3)
Contoh kasus **Target 1 Oranye (Step 1, Cahaya Tengah)**: dari air awal terkoreksi ANN $[193.0, 189.24, 183.43]$ menuju target $[215, 140, 40]$:
1. **Hitung Error:** $e_R = +22.0$, $e_G = -49.24$, $e_B = -143.43$, sehingga $E_{RGB} = \sqrt{(22.0^2 + (-49.24)^2 + (-143.43)^2)/3} = 88.47$.
2. **Fuzzifikasi (Derajat Keanggotaan $\mu$):**
   - Pada $e_R = +22.0$: $\mu_P(22) = 1.00$, lainnya `0.00`.
   - Pada $e_G = -49.24$: $\mu_{LN}(-49.24) = \frac{-30 - (-49.24)}{-30 - (-75)} = 0.428$, $\mu_{SN}(-49.24) = \frac{-49.24 - (-50)}{-22 - (-50)} = 0.027$.
   - Pada $e_B = -143.43$: $\mu_{VLN}(-143.43) = \frac{-85 - (-143.43)}{-85 - (-145)} = 0.974$.
3. **Evaluasi Aturan Aktif (Operator MIN untuk AND, $1-\mu$ untuk NOT):**
   - **R17 (`eR=P → dB=Z`):** $\alpha_{17} = 1.00 \Rightarrow$ memotong himpunan `dB=Z` pada 1.00.
   - **R7 (`eB=VLN AND NOT eG=VLN → dK=L`):** $\alpha_7 = \min(0.974, 1 - 0) = 0.974 \Rightarrow$ memotong `dK=L` pada 0.974.
   - **R2 (`eG=LN AND NOT eR=VLN AND NOT eB=P → dM=M`):** $\alpha_2 = \min(0.428, 1, 1) = 0.428 \Rightarrow$ memotong `dM=M` pada 0.428.
4. **Defuzzifikasi Centroid ($z^* = \frac{\int z \cdot \mu_{agg}(z)\,dz}{\int \mu_{agg}(z)\,dz}$):**
   - Keluaran kontinu: $dM^* \approx 2.4$, $dK^* \approx 4.2$, $dB^* \approx 0.15$.
   - Pembulatan diskrit: **Tambah Merah = 2 tetes, Kuning = 4 tetes, Biru = 0 tetes** (tepat sesuai log simulasi Step 1!).

---

## BAB V — INTEGRASI SISTEM & EVALUASI KONTROL CLOSED-LOOP

### 5.1 Arsitektur Eksekusi & Transparansi Status Uji
Sistem terintegrasi (`src/closed_loop_controller.py`) menghubungkan seluruh rantai kerja: **Akuisisi ROI → Koreksi PyTorch ANN (`Model 2`) → Perhitungan Error & $E_{RGB}$ → Inferensi Fuzzy Mamdani (19 Aturan + Pelacakan Aturan Aktif) → Pembatasan Volume Total (`TOR §7.7`) → Penambahan Pewarna → Pengukuran Ulang**.

> **Catatan Transparansi Akademik (`TOR §14`):** Evaluasi 6 percobaan di bawah ini merupakan **pengujian simulasi komputasi *closed-loop*** yang memadukan bobot PyTorch ANN riil, profil pelemahan cahaya empiris (`Tengah` & `Redup`) dari `dataset_sistem_cerdas_90.csv`, serta model absorpsi optik subtraktif Bouguer-Lambert. Pengujian fisik laboratorium riil menggunakan mode CLI interaktif (`python src/closed_loop_controller.py --mode interactive`) yang telah dilengkapi fitur penyimpanan log otomatis ke `data/log_eksperimen_fisik_closed_loop.csv` — format lembar pencatatannya disediakan pada Subbab 5.4.

### 5.2 Hasil Evaluasi 6 Percobaan (3 Warna Target × 2 Skenario Pencahayaan)

| Target Warna | Percobaan | Target RGB | Akhir ANN RGB | E Awal | E Akhir | Reduksi | Langkah | Tetes (M,K,B) / Vol | Toleransi <=15 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Jingga / Oranye (M2 K3) | Tengah | (215, 140, 40) | (192.9, 148.0, 50.6) | 88.47 | 14.89 | 83.2% | 3 | (5,6,1) / 0.6 ml | Ya |
| Jingga / Oranye (M2 K3) | Redup | (215, 140, 40) | (200.2, 158.1, 49.9) | 83.35 | 14.65 | 82.4% | 3 | (4,6,0) / 0.5 ml | Ya |
| Hijau Botol (K3 B2) | Tengah | (65, 135, 75) | (95.0, 108.5, 71.3) | 101.79 | 23.2 | 77.2% | 3 | (3,4,7) / 0.7 ml | Belum |
| Hijau Botol (K3 B2) | Redup | (65, 135, 75) | (102.3, 112.4, 70.4) | 97.41 | 25.29 | 74.0% | 3 | (3,4,7) / 0.7 ml | Belum |
| Ungu Indigo (M3 B3) | Tengah | (120, 60, 110) | (123.0, 103.8, 74.0) | 95.61 | 32.79 | 65.7% | 3 | (7,3,4) / 0.7 ml | Belum |
| Ungu Indigo (M3 B3) | Redup | (120, 60, 110) | (124.1, 110.8, 88.3) | 93.11 | 32.01 | 65.6% | 3 | (7,2,4) / 0.65 ml | Belum |

![Dinamika Konvergensi Closed-Loop 3 Target x 2 Percobaan](../results/grafik_konvergensi_closed_loop.png)

![Validasi Visual Color Matching Swatches](../results/visual_color_matching_swatches.png)

### 5.3 Log Langkah-per-Langkah & Aturan Fuzzy Aktif

| Target | Cahaya | Step | ANN (Rc,Gc,Bc) | Error (eR,eG,eB) | E_RGB | Tetes (+M,+K,+B) | Tot Vol (ml) | Aturan Aktif Dominan |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Target 1 | Tengah | 1 | (193.0,189.24,183.43) | (22.0,-49.24,-143.43) | 88.47 | (2,4,0) | 0.3 | R17: eR=Z/P / eG=P -> dB=Z (1.00); R7: eB=VLN & ~eG=VLN -> dK=L (0.97); R2: eG=LN & ~eR=VLN & ~eB=P -> dM=M (0.43) |
| Target 1 | Tengah | 2 | (241.19,208.14,96.84) | (-26.19,-68.14,-56.84) | 53.42 | (3,2,1) | 0.6 | R2: eG=LN & ~eR=VLN & ~eB=P -> dM=M (0.85); R12: (eG=VLN/LN) & (eB=LN/SN) -> dK=Z (0.60); R18: eR=SN & (eB=VLN/LN) -> dB=Z (0.60) |
| Target 1 | Tengah | 3 | (192.89,148.0,50.59) | (22.11,-8.0,-10.59) | 14.89 | (0,0,0) | 0.6 | TARGET_TERCAPAI |
| Target 1 | Redup | 1 | (190.59,190.6,172.99) | (24.41,-50.6,-132.99) | 83.35 | (2,4,0) | 0.3 | R17: eR=Z/P / eG=P -> dB=Z (1.00); R7: eB=VLN & ~eG=VLN -> dK=L (0.80); R2: eG=LN & ~eR=VLN & ~eB=P -> dM=M (0.46) |
| Target 1 | Redup | 2 | (214.18,187.43,83.56) | (0.82,-47.43,-43.56) | 37.19 | (2,2,0) | 0.5 | R17: eR=Z/P / eG=P -> dB=Z (0.94); R2: eG=LN & ~eR=VLN & ~eB=P -> dM=M (0.39); R8: eB=LN & ~eG=VLN & ~eG=LN -> dK=M (0.30) |
| Target 1 | Redup | 3 | (200.23,158.12,49.86) | (14.77,-18.12,-9.86) | 14.65 | (0,0,0) | 0.5 | TARGET_TERCAPAI |
| Target 2 | Tengah | 1 | (193.0,189.24,183.43) | (-128.0,-54.24,-108.43) | 101.79 | (2,3,4) | 0.45 | R13: eR=VLN & ~eG=P -> dB=L (0.72); R6: eR=VLN & (eG=LN/SN) -> dM=Z (0.54); R7: eB=VLN & ~eG=VLN -> dK=L (0.39) |
| Target 2 | Tengah | 2 | (144.76,154.35,108.15) | (-79.76,-19.35,-33.15) | 51.11 | (1,1,3) | 0.7 | R14: eR=LN & ~eG=P & ~eB=VLN -> dB=M (0.91); R3: eG=SN & ~eR=VLN & ~eB=P -> dM=S (0.85); R9: eB=SN & ~eG=VLN & ~eG=LN -> dK=S (0.60) |
| Target 2 | Tengah | 3 | (94.96,108.46,71.33) | (-29.96,26.54,3.67) | 23.2 | (0,0,0) | 0.7 | R5: eG=Z/P / eB=P -> dM=Z (1.00); R17: eR=Z/P / eG=P -> dB=Z (1.00); R11: eB=Z/P -> dK=Z (0.74) |
| Target 2 | Redup | 1 | (190.59,190.6,172.99) | (-125.59,-55.6,-97.99) | 97.41 | (2,3,4) | 0.45 | R13: eR=VLN & ~eG=P -> dB=L (0.68); R6: eR=VLN & (eG=LN/SN) -> dM=Z (0.57); R12: (eG=VLN/LN) & (eB=LN/SN) -> dK=Z (0.54) |
| Target 2 | Redup | 2 | (141.31,148.82,99.24) | (-76.31,-13.82,-24.24) | 46.91 | (1,1,3) | 0.7 | R14: eR=LN & ~eG=P & ~eB=VLN -> dB=M (0.97); R9: eB=SN & ~eG=VLN & ~eG=LN -> dK=S (0.92); R3: eG=SN & ~eR=VLN & ~eB=P -> dM=S (0.55) |
| Target 2 | Redup | 3 | (102.26,112.43,70.42) | (-37.26,22.57,4.58) | 25.29 | (0,0,0) | 0.7 | R5: eG=Z/P / eB=P -> dM=Z (1.00); R17: eR=Z/P / eG=P -> dB=Z (1.00); R11: eB=Z/P -> dK=Z (0.67) |
| Target 3 | Tengah | 1 | (193.0,189.24,183.43) | (-73.0,-129.24,-73.43) | 95.61 | (4,2,3) | 0.45 | R14: eR=LN & ~eG=P & ~eB=VLN -> dB=M (0.96); R1: eG=VLN & ~eR=VLN & ~eB=P -> dM=L (0.74); R12: (eG=VLN/LN) & (eB=LN/SN) -> dK=Z (0.74) |
| Target 3 | Tengah | 2 | (154.5,146.6,121.27) | (-34.5,-86.6,-11.27) | 54.21 | (3,1,1) | 0.7 | R2: eG=LN & ~eR=VLN & ~eB=P -> dM=M (0.77); R15: eR=SN & ~eG=P & ~eB=VLN & ~eB=LN -> dB=S (0.55); R12: (eG=VLN/LN) & (eB=LN/SN) -> dK=Z (0.40) |
| Target 3 | Tengah | 3 | (122.97,103.78,73.95) | (-2.97,-43.78,36.05) | 32.79 | (0,0,0) | 0.7 | R5: eG=Z/P / eB=P -> dM=Z (1.00); R11: eB=Z/P -> dK=Z (1.00); R17: eR=Z/P / eG=P -> dB=Z (0.79) |
| Target 3 | Redup | 1 | (190.59,190.6,172.99) | (-70.59,-130.6,-62.99) | 93.11 | (4,2,3) | 0.45 | R14: eR=LN & ~eG=P & ~eB=VLN -> dB=M (0.90); R1: eG=VLN & ~eR=VLN & ~eB=P -> dM=L (0.76); R12: (eG=VLN/LN) & (eB=LN/SN) -> dK=Z (0.73) |
| Target 3 | Redup | 2 | (148.89,142.65,109.45) | (-28.89,-82.65,0.55) | 50.55 | (3,0,1) | 0.65 | R11: eB=Z/P -> dK=Z (0.96); R2: eG=LN & ~eR=VLN & ~eB=P -> dM=M (0.85); R15: eR=SN & ~eG=P & ~eB=VLN & ~eB=LN -> dB=S (0.75) |
| Target 3 | Redup | 3 | (124.07,110.83,88.25) | (-4.07,-50.83,21.75) | 32.01 | (0,0,0) | 0.65 | R5: eG=Z/P / eB=P -> dM=Z (1.00); R11: eB=Z/P -> dK=Z (1.00); R17: eR=Z/P / eG=P -> dB=Z (0.71) |

**Analisis Penyebab Keberhasilan dan Kegagalan (`TOR §5.6 & §11`):**
1. **Keberhasilan Target 1 (Jingga / Oranye — Konvergen 2/2 Percobaan):** Pada kondisi cahaya `Tengah` maupun `Redup`, sistem mencapai $E_{RGB} \le 15.0$ tepat pada **langkah ke-3** (`E = 14.89` dengan `0.60 ml` dan `E = 14.65` dengan `0.50 ml`, reduksi >82%). Keberhasilan ini disebabkan oleh aktifnya aturan proteksi `R17/R18` yang memblokir penambahan Biru pada Step 1 sehingga warna tetap hangat dan tidak menjadi keruh.
2. **Keterbatasan Target 2 (Hijau Botol — Berhenti Aman di `E = 23.20` & `25.29`):** Error turun drastis >74% dari ~100 ke ~24, tetapi belum menembus batas 15.0. Penyebabnya adalah *cross-channel coupling*: pada Step 1 (`eG = -54.2`), aturan `R2` masih menambahkan `M=2` bersamaan dengan `B=4`. Karena Biru juga menyerap kanal Hijau ($k_{B,G}=0.09$), kanal G mengalami *overshoot* menjadi positif (`+26.5` dan `+22.6`) pada Step 3. Aturan pengaman `R5` dan `R17` (`firing = 1.00`) langsung menghentikan seluruh tetesan agar larutan tidak semakin gelap.
3. **Keterbatasan Target 3 (Ungu Indigo — Berhenti Aman di `E = 32.01` & `32.79`):** Error turun >65%, namun pada Step 1 `eB = -73.4` sempat memicu `K=2` (absorpsi biru sangat kuat $k_{K,B}=0.25$). Karena pewarna tidak dapat ditarik kembali (*irreversible*), kanal B jatuh ke `74–88` di bawah target `110` (`eB = +21.75` s.d. `+36.05`), memicu `R5` & `R11` untuk berhenti aman sebelum warna semakin kecokelatan.
4. **Bukti Invariansi Pencahayaan ANN:** Perhatikan bahwa lintasan penurunan $E_{RGB}$ dan konsumsi tetes antara **Cahaya Tengah** dan **Cahaya Redup** hampir identik di semua target. Hal ini membuktikan modul koreksi ANN berhasil menstabilkan umpan balik bagi kontroler Fuzzy meskipun pencahayaan ruangan berubah drastis.

### 5.4 Lembar Pencatatan Validasi Fisik Laboratorium (Siap Isi Saat Praktikum/Demo)
Jalankan `python src/closed_loop_controller.py --mode interactive` di laboratorium; hasil akan otomatis terekam ke `data/log_eksperimen_fisik_closed_loop.csv` dan dapat disalin ke tabel berikut:

| Target Warna | Percobaan | Kondisi Cahaya | E Awal | E Akhir | Jumlah Langkah | Total Tetes (M, K, B) | Total Vol (ml) | Toleransi <=15 (Ya/Tidak) | Catatan Fisik / Kegagalan |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| Target 1 (Oranye) | Uji Fisik 1 | `[isi]` | `[isi]` | `[isi]` | `[isi]` | `[isi]` | `[isi]` | `[isi]` | `[isi]` |
| Target 1 (Oranye) | Uji Fisik 2 | `[isi]` | `[isi]` | `[isi]` | `[isi]` | `[isi]` | `[isi]` | `[isi]` | `[isi]` |
| Target 2 (Hijau) | Uji Fisik 1 | `[isi]` | `[isi]` | `[isi]` | `[isi]` | `[isi]` | `[isi]` | `[isi]` | `[isi]` |
| Target 2 (Hijau) | Uji Fisik 2 | `[isi]` | `[isi]` | `[isi]` | `[isi]` | `[isi]` | `[isi]` | `[isi]` | `[isi]` |
| Target 3 (Ungu) | Uji Fisik 1 | `[isi]` | `[isi]` | `[isi]` | `[isi]` | `[isi]` | `[isi]` | `[isi]` | `[isi]` |
| Target 3 (Ungu) | Uji Fisik 2 | `[isi]` | `[isi]` | `[isi]` | `[isi]` | `[isi]` | `[isi]` | `[isi]` | `[isi]` |

---

## BAB VI — KETERBATASAN, REKOMENDASI, KESELAMATAN, ETIKA & PERAN KELOMPOK

### 6.1 Analisis Keterbatasan Sistem (TOR Bagian 4.6)
1. **Kesalahan Pengukuran (Sensor & Geometri):** 14 sampel biner/tersier terindikasi mengalami pergeseran posisi gelas terhadap ROI statis atau pantulan latar, dan struktur dinding gelas plastik bergelombang menimbulkan refraksi meniskus.
2. **Kesalahan Model ANN:** Dengan 60 sampel latih dan variasi distribusi warna terbatas, aproksimasi global ANN menyisakan residu `2.57–27.72` pada kondisi acuan `Terang` dan error tinggi (`~23–27`) pada campuran ekstrem seperti `M2 B4`.
3. **Sifat Penambahan Pewarna *Irreversible*:** Tidak seperti kontrol suhu/kecepatan dua arah, aksi kontrol pewarna hanya satu arah (monoton menurunkan RGB). Sedikit kelebihan tetes di awal langsung membatasi batas error terendah yang mungkin dicapai.

### 6.2 Rekomendasi Perbaikan
- Gunakan dudukan fisik (*jig* wadah) dan deteksi kontur ROI otomatis berbasis OpenCV agar tidak bergantung pada koordinat piksel statis.
- Perluas dataset (>150 citra) mencakup kondisi lampu kuning/outdoor murni, serta terapkan *residual ANN* ($y = x_{raw} + \Delta f(x)$) agar residu pada pencahayaan acuan `Terang` mendekati nol.
- Terapkan strategi *staged dosing* (hanya meneteskan 1–2 pewarna paling dominan di langkah awal dengan gain konservatif 50–70%) serta fitur pengenceran terukur bila terjadi *overshoot* ringan.

### 6.3 Keselamatan Laboratorium & Etika Akademik (TOR Bagian 14)
- **Keselamatan:** Seluruh larutan diberi label non-konsumsi, dijauhkan dari perangkat listrik/laptop, tumpahan segera dibersihkan, dan limbah dibuang sesuai prosedur laboratorium.
- **Sumber Pustaka:** PyTorch (`torch`), NumPy (`numpy`), SciPy (`scipy`), `scikit-fuzzy`, OpenCV (`opencv-python`), Matplotlib, `python-pptx`, dan `python-docx`.
- **Pernyataan Etika & Pengungkapan Penggunaan AI Generatif:** Seluruh data dataset 90 citra, temuan 14 anomali ROI, 6 kasus residu pada kondisi `Terang`, serta 4 percobaan simulasi yang belum mencapai $E_{RGB} \le 15.0$ dilaporkan secara jujur tanpa rekayasa. **AI generatif** (Antigravity / asisten pemrograman AI) digunakan untuk membantu penyusunan struktur skrip Python modular, *debugging* bug sintaks (`import os`), perancangan visualisasi grafik/slide, serta penyuntingan tata bahasa laporan. Perancangan eksperimen, pengumpulan data citra, validasi fisis, keputusan arsitektur, dan pertanggungjawaban penuh atas seluruh hasil tetap dipegang oleh mahasiswa.

### 6.4 Pembagian Peran & Log Kegiatan Kelompok (TOR Bagian 10 & 13)

| Peran TOR | Penanggung Jawab | Lingkup Kontribusi Utama |
| :--- | :--- | :--- |
| **Eksperimen & Data** | Rakensa Dwifa Noverdiastra (`101042330033`) / `[Anggota 2]` | Persiapan 30 larutan pewarna, akuisisi 90 citra Pro Mode, ekstraksi ROI, pemeriksaan kualitas dataset. |
| **Pemodelan ANN** | Rakensa Dwifa Noverdiastra (`101042330033`) / `[Anggota 2]` | Normalisasi, *group split* 20/4/6, pelatihan komparatif Model 1 & 2, uji *unseen lighting*, penyimpanan bobot `.pt`. |
| **Kontrol & Integrasi** | Rakensa Dwifa Noverdiastra (`101042330033`) / `[Anggota 3]` | Karakterisasi pewarna, desain 19 aturan Fuzzy Mamdani, engine *closed-loop*, pelaporan & presentasi. |

*Catatan: Sesuai TOR Bagian 13, pembagian peran tidak membatasi kewajiban pemahaman—setiap anggota wajib menguasai perhitungan dan penjelasan ANN maupun Fuzzy untuk asesmen individu.*

### 6.5 Petunjuk Menjalankan Program (TOR Bagian 9.7)
```bash
pip install -r requirements.txt
python src/train_ann.py
python src/characterize_mixing.py
python src/fuzzy_controller.py
python src/closed_loop_controller.py --mode simulate
python src/generate_color_swatches.py
python src/closed_loop_controller.py --mode interactive   # Untuk pengujian fisik laboratorium
```

---

## BAB VII — KESIMPULAN

1. **Pencapaian CPMK-2 (ANN):** Model 2 (`6 → 32 → 16 → 3`, *best validation checkpoint* epoch `1267`) berhasil mengoreksi distorsi pencahayaan RGB berbasis kartu referensi abu-abu 18% dengan penurunan MAE **`68.3%`** (`33.64 → 10.67`) pada data uji *unseen* serta penurunan **`68.10%`–`77.14%`** pada kondisi pencahayaan yang tidak dilatih.
2. **Pencapaian CPMK-3 (Fuzzy Logic & Integrasi):** Kontroler Fuzzy Mamdani 19 aturan dengan defuzzifikasi Centroid dan batas kendala kontrol (`TOR §7.7`) berhasil menurunkan error pada seluruh 6 uji simulasi *closed-loop* (`65.6%–83.2%`), mencapai toleransi $E_{RGB} \le 15.0$ pada kedua uji Target Oranye dalam 3 langkah, serta menghentikan penambahan pewarna secara aman ketika *cross-channel overshoot* terdeteksi pada Target Hijau dan Ungu.
3. **Keterulangan & Kesiapan Demonstrasi:** Seluruh kode, dataset, bobot terlatih, log CSV, grafik, slide presentasi akhir, serta laporan akhir telah terverifikasi sinkron dan siap digunakan untuk demonstrasi langsung maupun pengujian fisik laboratorium lanjutan.
