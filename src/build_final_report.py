import csv
import os
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
DATA_DIR = os.path.join(BASE_DIR, 'data')
RESULTS_DIR = os.path.join(BASE_DIR, 'results')
DOCS_DIR = os.path.join(BASE_DIR, 'docs')

MD_PATH = os.path.join(DOCS_DIR, 'Laporan_Akhir_Terintegrasi_Sistem_Cerdas_2026.md')
DOCX_PATH = os.path.join(DOCS_DIR, 'Laporan_Akhir_Terintegrasi_Sistem_Cerdas_2026.docx')
PDF_PATH = os.path.join(DOCS_DIR, 'Laporan_Akhir_Terintegrasi_Sistem_Cerdas_2026.pdf')


def load_csv(name):
    with open(os.path.join(DATA_DIR, name), 'r', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def build_markdown_report(eval_ann, pred_ann, unseen_ann, char_rows, sim_sum, sim_log):
    m0, m1, m2 = eval_ann[0], eval_ann[1], eval_ann[2]
    u0, u1 = unseen_ann[0], unseen_ann[1]

    def md_table(headers, rows):
        lines = [
            '| ' + ' | '.join(headers) + ' |',
            '| ' + ' | '.join(['---'] * len(headers)) + ' |',
        ]
        for r in rows:
            lines.append('| ' + ' | '.join(str(x) for x in r) + ' |')
        return '\n'.join(lines)

    tbl_ann = md_table(
        ['Konfigurasi', 'Best Epoch', 'Val MAE', 'MAE R', 'MAE G', 'MAE B', 'Mean MAE', 'Penurunan Error'],
        [[r['Konfigurasi'], r['Best Epoch'], r['Val MAE'], r['MAE R'], r['MAE G'], r['MAE B'], r['Mean MAE'], r['Penurunan Error (%)']] for r in eval_ann],
    )

    tbl_pred = md_table(
        ['Campuran', 'Kondisi', 'Raw RGB', 'Prediksi ANN (Rc, Gc, Bc)', 'Target Acuan (Rt, Gt, Bt)', 'E Sebelum', 'E Sesudah', 'Status'],
        [[
            r['Mixture'], r['Condition'],
            f"({r['Rs_raw']}, {r['Gs_raw']}, {r['Bs_raw']})",
            f"({r['Rc_pred']}, {r['Gc_pred']}, {r['Bc_pred']})",
            f"({r['Rt_target']}, {r['Gt_target']}, {r['Bt_target']})",
            r['Error_Sebelum'], r['Error_Sesudah'], r['Status_Koreksi'],
        ] for r in pred_ann],
    )

    tbl_unseen = md_table(
        ['Skenario', 'Cahaya Latih', 'Cahaya Uji (Unseen)', 'Best Ep', 'MAE Sebelum (Unseen-6)', 'MAE Sesudah (Unseen-6)', 'Reduksi (Unseen-6)', 'MAE All-30 (Reduksi)'],
        [[
            r['Skenario'], r['Cahaya_Latih'], r['Cahaya_Uji_Unseen'], r['Best_Epoch'],
            r['MAE_Sebelum_Unseen6'], r['MAE_Sesudah_Unseen6'], f"{r['Reduksi_Unseen6_Pct']}%",
            f"{r['MAE_Sesudah_All30']} ({r['Reduksi_All30_Pct']}%)",
        ] for r in unseen_ann],
    )

    tbl_char = md_table(
        ['Metode Analisis', 'Pewarna', 'dR/tetes', 'dG/tetes', 'dB/tetes', 'Catatan Fisika'],
        [[r['Metode'], r['Pewarna'], r['dR_per_tetes'], r['dG_per_tetes'], r['dB_per_tetes'], r['Catatan']] for r in char_rows],
    )

    tbl_sim_sum = md_table(
        ['Target Warna', 'Percobaan', 'Target RGB', 'Akhir ANN RGB', 'E Awal', 'E Akhir', 'Reduksi', 'Langkah', 'Tetes (M,K,B) / Vol', 'Toleransi <=15'],
        [[
            r['Target'].split(':')[1].strip(), r['Lighting'],
            f"({r['Target_R']}, {r['Target_G']}, {r['Target_B']})",
            f"({r['Final_Rc']}, {r['Final_Gc']}, {r['Final_Bc']})",
            r['E_Init'], r['E_Final'], f"{r['Reduction_Pct']}%", r['Steps'],
            f"({r['Tot_M']},{r['Tot_K']},{r['Tot_B']}) / {r['Tot_Vol_ml']} ml",
            r['Toleransi_Tercapai'],
        ] for r in sim_sum],
    )

    tbl_sim_log = md_table(
        ['Target', 'Cahaya', 'Step', 'ANN (Rc,Gc,Bc)', 'Error (eR,eG,eB)', 'E_RGB', 'Tetes (+M,+K,+B)', 'Tot Vol (ml)', 'Aturan Aktif Dominan'],
        [[
            r['Target'].split(':')[0], r['Lighting'], r['Step'],
            f"({r['Rc']},{r['Gc']},{r['Bc']})",
            f"({r['eR']},{r['eG']},{r['eB']})",
            r['E_RGB'],
            f"({r['Add_M']},{r['Add_K']},{r['Add_B']})",
            r['Tot_Vol_ml'],
            r['Active_Rules'].replace('|', '/'),
        ] for r in sim_log],
    )

    md = f"""# LAPORAN AKHIR TERINTEGRASI TUGAS BESAR SISTEM CERDAS 2026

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

1. **Tahap I — Koreksi Pencahayaan RGB Berbasis PyTorch ANN (CPMK-2):** Dataset terdiri atas **30 campuran pewarna makanan × 3 kondisi pencahayaan = 90 citra** yang diambil bersama kartu referensi abu-abu netral 18% menggunakan *Pro Mode* terkunci, lalu dibagi dengan *zero-leakage group split* **20/4/6** (60 Train / 12 Validation / 18 Unseen Test). Dari perbandingan 2 konfigurasi, **Model 2 (`6 → 32 → 16 → 3`, 803 parameter)** dengan *best validation checkpoint* (epoch `{m2['Best Epoch']}`) menurunkan rata-rata MAE data uji dari **`{m0['Mean MAE']}` menjadi `{m2['Mean MAE']}` (reduksi `{m2['Penurunan Error (%)']}`)**. Pengujian pada pencahayaan yang tidak dilatih (*unseen lighting*) turut menurunkan MAE sebesar **`{u0['Reduksi_Unseen6_Pct']}%`** (skenario interpolasi *Leave-Out Tengah*) dan **`{u1['Reduksi_Unseen6_Pct']}%`** (skenario ekstrapolasi *Leave-Out Redup*).
2. **Tahap II — Karakterisasi Pewarna & Kontrol Pencampuran Fuzzy Mamdani (CPMK-3):** Karakterisasi pewarna primer mengonfirmasi sifat absorpsi optik subtraktif (Merah menyerap Hijau dominan `-8.07/tetes`, Kuning menyerap Biru hingga jenuh `12.01 → 0.29`, Biru menyerap Merah drastis sejak tetes pertama). Audit kualitas data secara jujur mengidentifikasi 14 sampel biner/tersier dengan indikasi pergeseran ROI serta 1 anomali urutan pencahayaan (`M1 K4 B2`). Kontroler **Fuzzy Mamdani 3-Input 3-Output (19 aturan, defuzzifikasi Centroid)** dengan batas 5 tetes/langkah, batas total 25 tetes (`1.25 ml`), dan maks 6 langkah diuji secara *closed-loop* pada **3 warna target × 2 kondisi pencahayaan (`Tengah` & `Redup`) = 6 percobaan simulasi komputasi**. Target 1 (Oranye) mencapai toleransi $E_{{RGB}} \\le 15.0$ pada kedua pencahayaan dalam **3 langkah** (`E = 14.89` dan `14.65`, reduksi >82%), sedangkan Target 2 (Hijau, `E = 23.20–25.29`) dan Target 3 (Ungu, `E = 32.01–32.79`) berhenti secara aman oleh aturan proteksi *overshoot* akibat *cross-channel dye coupling* dan sifat *irreversible* pewarna.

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
- **Tahap I (CPMK-2):** Pemetaan 6 masukan ke 3 keluaran $[R_c, G_c, B_c] = f_{{ANN}}(R_s, G_s, B_s, R_{{ref}}, G_{{ref}}, B_{{ref}})$, membandingkan minimal 2 konfigurasi ANN.
- **Tahap II (CPMK-3):** Kontroler Fuzzy Mamdani dengan masukan error kanal $e_R = R_t - R_c$, $e_G = G_t - G_c$, $e_B = B_t - B_c$ dan keluaran volume penambahan larutan stok pewarna $(\\Delta V_M, \\Delta V_K, \\Delta V_B)$ secara manual tanpa kewajiban pompa otomatis.
- **Batas Kontrol Terdokumentasi (`TOR §7.7`):** Maksimal **5 tetes/warna/langkah** (`0.25 ml`), batas volume total **25 tetes** (`1.25 ml`) dalam 100 ml air, maksimal **6 langkah**, dan toleransi numerik $E_{{RGB}} \\le 15.0$.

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
- **ROI Sampel Cairan:** `Y=[430:510], X=[600:680]` (6.400 piksel) $\\rightarrow [R_s, G_s, B_s]$.
- **ROI Kartu Referensi 18%:** `Y=[450:550], X=[200:300]` (10.000 piksel) $\\rightarrow [R_{{ref}}, G_{{ref}}, B_{{ref}}]$.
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
Pada kedua arsitektur, *Train Loss* dan *Validation Loss* turun tajam dalam 250 epoch awal lalu melandai stabil di bawah `0.005`. Pada **Model 2**, *Validation MSE* mencapai titik minimum (`0.00283`) pada **epoch `{m2['Best Epoch']}`**; setelah titik tersebut, *Train Loss* terus sedikit turun sementara *Validation Loss* mendatar/sedikit naik — indikasi awal *mild overfitting*. Penggunaan *best validation checkpoint* secara efektif mengunci bobot pada kapasitas generalisasi terbaiknya.

### 3.2 Evaluasi Benchmark MAE Sebelum & Sesudah Koreksi

{tbl_ann}

**Model 2** terpilih sebagai model final (`models/model_ann_koreksi_terbaik.pt`) karena menghasilkan *Validation MAE* (`{m2['Val MAE']}`) dan *Test MAE* (`{m2['Mean MAE']}`) terendah, menekan rata-rata kesalahan pengukuran hingga **`{m2['Penurunan Error (%)']}`** dibandingkan baseline sebelum koreksi (`{m0['Mean MAE']}`).

### 3.3 Rincian Prediksi 18 Sampel Uji & Pelaporan Kasus Memburuk (TOR Bagian 11)

{tbl_pred}

**Pelaporan Kondisi Ketika Koreksi Memperburuk Hasil (Wajib TOR §11):**
Pada **6 dari 18 sampel** uji yang berada pada kondisi pencahayaan acuan `Terang` (error awal `0.00` karena nilai mentah sudah menjadi *ground truth*), koreksi ANN menimbulkan residu aproksimasi global berkisar **`2.57` hingga `27.72`** (residu terbesar terjadi pada `M2 B4 Terang` = `27.72`, sedangkan terkecil pada `K2 B4 Terang` = `2.57`). Hal ini wajar pada pemetaan non-linier tanpa *identity skip-connection*, namun sangat sepadan karena pada 12 sampel kondisi `Tengah` dan `Redup` error ditekan drastis (contoh: `K2 B4 Redup` turun dari `81.44 → 11.59`, `M1 K1 B3 Redup` dari `71.60 → 3.39`, dan `M4 K2 B1 Redup` dari `40.44 → 2.58`).

### 3.4 Evaluasi pada Pencahayaan Tidak Dilatih (*Unseen Lighting*, TOR Bagian 4.3 & 8)
Untuk menjawab Rumusan Masalah 3 secara ketat, dilakukan dua eksperimen *Leave-One-Lighting-Out* menggunakan arsitektur Model 2 di mana **satu kondisi pencahayaan dikeluarkan seluruhnya dari data latih dan validasi**:

{tbl_unseen}

![Evaluasi Generalisasi ANN pada Pencahayaan Unseen](../results/grafik_evaluasi_unseen_lighting.png)

Hasil membuktikan bahwa keberadaan vektor kartu referensi abu-abu $[R_{{ref}}, G_{{ref}}, B_{{ref}}]$ membuat ANN mampu menggeneralisasi **baik secara interpolasi** (*Leave-Out Tengah*: reduksi `{u0['Reduksi_Unseen6_Pct']}%` pada 6 campuran *unseen*) **maupun ekstrapolasi** (*Leave-Out Redup*: reduksi `{u1['Reduksi_Unseen6_Pct']}%` pada 6 campuran *unseen*).

### 3.5 Contoh Perhitungan Manual ANN (Persiapan Ujian Individu CPMK-2)
Sebagai bukti pemahaman matematis individu (`TOR §5.7, §15`), berikut alur perhitungan inferensi ANN untuk sampel `B5 Tengah`:
1. **Input Mentah:** $[R_s, G_s, B_s, R_{{ref}}, G_{{ref}}, B_{{ref}}] = [49.01, 56.12, 55.35, 155.13, 160.30, 99.31]$.
2. **Normalisasi ke $[0, 1]$:**
   $$x = \\frac{{[49.01, 56.12, 55.35, 155.13, 160.30, 99.31]}}{{255}} = [0.1922, 0.2201, 0.2171, 0.6084, 0.6286, 0.3895]$$
3. **Propagasi Maju (*Forward Pass* Model 2):**
   - Lapisan Tersembunyi 1 (32 neuron): $h^{{(1)}} = \\text{{ReLU}}(W^{{(1)}} x + b^{{(1)}})$, dengan $\\text{{ReLU}}(z) = \\max(0, z)$.
   - Lapisan Tersembunyi 2 (16 neuron): $h^{{(2)}} = \\text{{ReLU}}(W^{{(2)}} h^{{(1)}} + b^{{(2)}})$.
   - Lapisan Keluaran (3 neuron): $\\hat{{y}} = W^{{(3)}} h^{{(2)}} + b^{{(3)}} = [0.3290, 0.3655, 0.3306]$.
4. **Denormalisasi ke Skala 8-bit:** $[R_c, G_c, B_c] = 255 \\times \\hat{{y}} = [83.9, 93.2, 84.3]$.
5. **Perhitungan Error terhadap Ground Truth $[80.2, 86.9, 86.6]$:**
   - Error Euclidean sebelum koreksi: $E_{{sebelum}} = \\sqrt{{\\frac{{(49.0-80.2)^2 + (56.1-86.9)^2 + (55.3-86.6)^2}}{{3}}}} = 31.06$.
   - Error Euclidean sesudah koreksi: $E_{{sesudah}} = \\sqrt{{\\frac{{(83.9-80.2)^2 + (93.2-86.9)^2 + (84.3-86.6)^2}}{{3}}}} = 4.39$ (penurunan **85.9%**).

---

## BAB IV — KARAKTERISASI PEWARNA & DESAIN FUZZY LOGIC (TAHAP II / CPMK-3)

### 4.1 Karakterisasi Pengaruh Penambahan Pewarna terhadap RGB
Analisis karakterisasi dijalankan melalui `src/characterize_mixing.py` pada kondisi acuan `Terang`. Tabel berikut merangkum perbandingan hasil pengukuran langsung pewarna primer murni, regresi multivariat subset bersih (`n=16`), dan regresi seluruh 30 resep:

{tbl_char}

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
- **3 Keluaran Tetes per Langkah:** $\\Delta V_M, \\Delta V_K, \\Delta V_B$ pada semesta **$[0, 5]$ tetes** (`0.00–0.25 ml/langkah`), dibulatkan ke tetes diskrit integer:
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
1. **Hitung Error:** $e_R = +22.0$, $e_G = -49.24$, $e_B = -143.43$, sehingga $E_{{RGB}} = \\sqrt{{(22.0^2 + (-49.24)^2 + (-143.43)^2)/3}} = 88.47$.
2. **Fuzzifikasi (Derajat Keanggotaan $\\mu$):**
   - Pada $e_R = +22.0$: $\\mu_P(22) = 1.00$, lainnya `0.00`.
   - Pada $e_G = -49.24$: $\\mu_{{LN}}(-49.24) = \\frac{{-30 - (-49.24)}}{{-30 - (-75)}} = 0.428$, $\\mu_{{SN}}(-49.24) = \\frac{{-49.24 - (-50)}}{{-22 - (-50)}} = 0.027$.
   - Pada $e_B = -143.43$: $\\mu_{{VLN}}(-143.43) = \\frac{{-85 - (-143.43)}}{{-85 - (-145)}} = 0.974$.
3. **Evaluasi Aturan Aktif (Operator MIN untuk AND, $1-\\mu$ untuk NOT):**
   - **R17 (`eR=P → dB=Z`):** $\\alpha_{{17}} = 1.00 \\Rightarrow$ memotong himpunan `dB=Z` pada 1.00.
   - **R7 (`eB=VLN AND NOT eG=VLN → dK=L`):** $\\alpha_7 = \\min(0.974, 1 - 0) = 0.974 \\Rightarrow$ memotong `dK=L` pada 0.974.
   - **R2 (`eG=LN AND NOT eR=VLN AND NOT eB=P → dM=M`):** $\\alpha_2 = \\min(0.428, 1, 1) = 0.428 \\Rightarrow$ memotong `dM=M` pada 0.428.
4. **Defuzzifikasi Centroid ($z^* = \\frac{{\\int z \\cdot \\mu_{{agg}}(z)\\,dz}}{{\\int \\mu_{{agg}}(z)\\,dz}}$):**
   - Keluaran kontinu: $dM^* \\approx 2.4$, $dK^* \\approx 4.2$, $dB^* \\approx 0.15$.
   - Pembulatan diskrit: **Tambah Merah = 2 tetes, Kuning = 4 tetes, Biru = 0 tetes** (tepat sesuai log simulasi Step 1!).

---

## BAB V — INTEGRASI SISTEM & EVALUASI KONTROL CLOSED-LOOP

### 5.1 Arsitektur Eksekusi & Transparansi Status Uji
Sistem terintegrasi (`src/closed_loop_controller.py`) menghubungkan seluruh rantai kerja: **Akuisisi ROI → Koreksi PyTorch ANN (`Model 2`) → Perhitungan Error & $E_{{RGB}}$ → Inferensi Fuzzy Mamdani (19 Aturan + Pelacakan Aturan Aktif) → Pembatasan Volume Total (`TOR §7.7`) → Penambahan Pewarna → Pengukuran Ulang**.

> **Catatan Transparansi Akademik (`TOR §14`):** Evaluasi 6 percobaan di bawah ini merupakan **pengujian simulasi komputasi *closed-loop*** yang memadukan bobot PyTorch ANN riil, profil pelemahan cahaya empiris (`Tengah` & `Redup`) dari `dataset_sistem_cerdas_90.csv`, serta model absorpsi optik subtraktif Bouguer-Lambert. Pengujian fisik laboratorium riil menggunakan mode CLI interaktif (`python src/closed_loop_controller.py --mode interactive`) yang telah dilengkapi fitur penyimpanan log otomatis ke `data/log_eksperimen_fisik_closed_loop.csv` — format lembar pencatatannya disediakan pada Subbab 5.4.

### 5.2 Hasil Evaluasi 6 Percobaan (3 Warna Target × 2 Skenario Pencahayaan)

{tbl_sim_sum}

![Dinamika Konvergensi Closed-Loop 3 Target x 2 Percobaan](../results/grafik_konvergensi_closed_loop.png)

![Validasi Visual Color Matching Swatches](../results/visual_color_matching_swatches.png)

### 5.3 Log Langkah-per-Langkah & Aturan Fuzzy Aktif

{tbl_sim_log}

**Analisis Penyebab Keberhasilan dan Kegagalan (`TOR §5.6 & §11`):**
1. **Keberhasilan Target 1 (Jingga / Oranye — Konvergen 2/2 Percobaan):** Pada kondisi cahaya `Tengah` maupun `Redup`, sistem mencapai $E_{{RGB}} \\le 15.0$ tepat pada **langkah ke-3** (`E = 14.89` dengan `0.60 ml` dan `E = 14.65` dengan `0.50 ml`, reduksi >82%). Keberhasilan ini disebabkan oleh aktifnya aturan proteksi `R17/R18` yang memblokir penambahan Biru pada Step 1 sehingga warna tetap hangat dan tidak menjadi keruh.
2. **Keterbatasan Target 2 (Hijau Botol — Berhenti Aman di `E = 23.20` & `25.29`):** Error turun drastis >74% dari ~100 ke ~24, tetapi belum menembus batas 15.0. Penyebabnya adalah *cross-channel coupling*: pada Step 1 (`eG = -54.2`), aturan `R2` masih menambahkan `M=2` bersamaan dengan `B=4`. Karena Biru juga menyerap kanal Hijau ($k_{{B,G}}=0.09$), kanal G mengalami *overshoot* menjadi positif (`+26.5` dan `+22.6`) pada Step 3. Aturan pengaman `R5` dan `R17` (`firing = 1.00`) langsung menghentikan seluruh tetesan agar larutan tidak semakin gelap.
3. **Keterbatasan Target 3 (Ungu Indigo — Berhenti Aman di `E = 32.01` & `32.79`):** Error turun >65%, namun pada Step 1 `eB = -73.4` sempat memicu `K=2` (absorpsi biru sangat kuat $k_{{K,B}}=0.25$). Karena pewarna tidak dapat ditarik kembali (*irreversible*), kanal B jatuh ke `74–88` di bawah target `110` (`eB = +21.75` s.d. `+36.05`), memicu `R5` & `R11` untuk berhenti aman sebelum warna semakin kecokelatan.
4. **Bukti Invariansi Pencahayaan ANN:** Perhatikan bahwa lintasan penurunan $E_{{RGB}}$ dan konsumsi tetes antara **Cahaya Tengah** dan **Cahaya Redup** hampir identik di semua target. Hal ini membuktikan modul koreksi ANN berhasil menstabilkan umpan balik bagi kontroler Fuzzy meskipun pencahayaan ruangan berubah drastis.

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
- Perluas dataset (>150 citra) mencakup kondisi lampu kuning/outdoor murni, serta terapkan *residual ANN* ($y = x_{{raw}} + \\Delta f(x)$) agar residu pada pencahayaan acuan `Terang` mendekati nol.
- Terapkan strategi *staged dosing* (hanya meneteskan 1–2 pewarna paling dominan di langkah awal dengan gain konservatif 50–70%) serta fitur pengenceran terukur bila terjadi *overshoot* ringan.

### 6.3 Keselamatan Laboratorium & Etika Akademik (TOR Bagian 14)
- **Keselamatan:** Seluruh larutan diberi label non-konsumsi, dijauhkan dari perangkat listrik/laptop, tumpahan segera dibersihkan, dan limbah dibuang sesuai prosedur laboratorium.
- **Sumber Pustaka:** PyTorch (`torch`), NumPy (`numpy`), SciPy (`scipy`), `scikit-fuzzy`, OpenCV (`opencv-python`), Matplotlib, `python-pptx`, dan `python-docx`.
- **Pernyataan Etika & Pengungkapan Penggunaan AI Generatif:** Seluruh data dataset 90 citra, temuan 14 anomali ROI, 6 kasus residu pada kondisi `Terang`, serta 4 percobaan simulasi yang belum mencapai $E_{{RGB}} \\le 15.0$ dilaporkan secara jujur tanpa rekayasa. **AI generatif** (Antigravity / asisten pemrograman AI) digunakan untuk membantu penyusunan struktur skrip Python modular, *debugging* bug sintaks (`import os`), perancangan visualisasi grafik/slide, serta penyuntingan tata bahasa laporan. Perancangan eksperimen, pengumpulan data citra, validasi fisis, keputusan arsitektur, dan pertanggungjawaban penuh atas seluruh hasil tetap dipegang oleh mahasiswa.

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

1. **Pencapaian CPMK-2 (ANN):** Model 2 (`6 → 32 → 16 → 3`, *best validation checkpoint* epoch `{m2['Best Epoch']}`) berhasil mengoreksi distorsi pencahayaan RGB berbasis kartu referensi abu-abu 18% dengan penurunan MAE **`{m2['Penurunan Error (%)']}`** (`{m0['Mean MAE']} → {m2['Mean MAE']}`) pada data uji *unseen* serta penurunan **`{u0['Reduksi_Unseen6_Pct']}%`–`{u1['Reduksi_Unseen6_Pct']}%`** pada kondisi pencahayaan yang tidak dilatih.
2. **Pencapaian CPMK-3 (Fuzzy Logic & Integrasi):** Kontroler Fuzzy Mamdani 19 aturan dengan defuzzifikasi Centroid dan batas kendala kontrol (`TOR §7.7`) berhasil menurunkan error pada seluruh 6 uji simulasi *closed-loop* (`65.6%–83.2%`), mencapai toleransi $E_{{RGB}} \\le 15.0$ pada kedua uji Target Oranye dalam 3 langkah, serta menghentikan penambahan pewarna secara aman ketika *cross-channel overshoot* terdeteksi pada Target Hijau dan Ungu.
3. **Keterulangan & Kesiapan Demonstrasi:** Seluruh kode, dataset, bobot terlatih, log CSV, grafik, slide presentasi akhir, serta laporan akhir telah terverifikasi sinkron dan siap digunakan untuk demonstrasi langsung maupun pengujian fisik laboratorium lanjutan.
"""
    with open(MD_PATH, 'w', encoding='utf-8') as f:
        f.write(md)
    print(f"Markdown Final Report saved to: {MD_PATH}")


def set_cell_shading(cell, color_hex):
    shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{color_hex}"/>')
    cell._tc.get_or_add_tcPr().append(shading)


def set_cell_margins(cell, top=60, bottom=60, left=100, right=100):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement('w:tcMar')
    for m, val in [('top', top), ('bottom', bottom), ('left', left), ('right', right)]:
        node = OxmlElement(f'w:{m}')
        node.set(qn('w:w'), str(val))
        node.set(qn('w:type'), 'dxa')
        tcMar.append(node)
    tcPr.append(tcMar)


def add_page_number_footer(section):
    footer = section.footer
    p = footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    r1 = p.add_run("Laporan Akhir Terintegrasi Sistem Cerdas 2026 — S1 Teknik Fisika Telkom University  |  Halaman ")
    r1.font.name = "Calibri"
    r1.font.size = Pt(8.5)
    r1.font.color.rgb = RGBColor(100, 116, 139)

    fld = OxmlElement('w:fldSimple')
    fld.set(qn('w:instr'), 'PAGE')
    p._p.append(fld)


def build_docx_report(eval_ann, pred_ann, unseen_ann, char_rows, sim_sum, sim_log):
    m0, m1, m2 = eval_ann[0], eval_ann[1], eval_ann[2]
    u0, u1 = unseen_ann[0], unseen_ann[1]

    doc = docx.Document()

    # Page margins (A4 portrait, academic 2.5 cm)
    for sec in doc.sections:
        sec.page_width = Inches(8.27)
        sec.page_height = Inches(11.69)
        sec.top_margin = Inches(0.95)
        sec.bottom_margin = Inches(0.95)
        sec.left_margin = Inches(1.0)
        sec.right_margin = Inches(0.95)
        sec.different_first_page_header_footer = True
        add_page_number_footer(sec)

    # Base Normal style
    style_normal = doc.styles['Normal']
    style_normal.font.name = 'Calibri'
    style_normal.font.size = Pt(10.5)
    style_normal.font.color.rgb = RGBColor(30, 41, 59)
    style_normal.paragraph_format.line_spacing = 1.18
    style_normal.paragraph_format.space_after = Pt(5)

    C_RED = RGBColor(176, 28, 46)
    C_DARK = RGBColor(15, 23, 42)
    C_MUTED = RGBColor(100, 116, 139)

    def add_h1(text):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(14)
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.keep_with_next = True
        r = p.add_run(text)
        r.font.name = 'Arial'
        r.font.size = Pt(13.5)
        r.font.bold = True
        r.font.color.rgb = C_RED
        # Bottom accent border under H1
        pPr = p._p.get_or_add_pPr()
        pBdr = parse_xml(f'<w:pBdr {nsdecls("w")}><w:bottom w:val="single" w:sz="8" w:space="3" w:color="B01C2E"/></w:pBdr>')
        pPr.append(pBdr)
        return p

    def add_h2(text):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(10)
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.keep_with_next = True
        r = p.add_run(text)
        r.font.name = 'Arial'
        r.font.size = Pt(11.5)
        r.font.bold = True
        r.font.color.rgb = C_DARK
        return p

    def add_body(text, bold_prefix=None):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        if bold_prefix:
            r0 = p.add_run(bold_prefix)
            r0.bold = True
            r0.font.color.rgb = C_DARK
        p.add_run(text)
        return p

    def add_bullet(bold_prefix, text):
        p = doc.add_paragraph(style='List Bullet')
        p.paragraph_format.space_after = Pt(3)
        r0 = p.add_run(bold_prefix)
        r0.bold = True
        r0.font.color.rgb = C_DARK
        p.add_run(text)
        return p

    def add_styled_table(headers, rows, font_size=8.5, highlight_rows=None):
        highlight_rows = highlight_rows or set()
        table = doc.add_table(rows=1 + len(rows), cols=len(headers))
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        table.style = 'Table Grid'

        # Repeat header row across pages and prevent any row from splitting mid-cell
        tr0_pr = table.rows[0]._tr.get_or_add_trPr()
        tr0_pr.append(parse_xml(f'<w:tblHeader {nsdecls("w")}/>'))
        tr0_pr.append(parse_xml(f'<w:cantSplit {nsdecls("w")}/>'))

        for ci, h in enumerate(headers):
            cell = table.cell(0, ci)
            set_cell_shading(cell, '0F172A')
            set_cell_margins(cell, 70, 70, 80, 80)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_after = Pt(0)
            r = p.add_run(str(h))
            r.font.name = 'Arial'
            r.font.size = Pt(font_size)
            r.font.bold = True
            r.font.color.rgb = RGBColor(255, 255, 255)

        for ri, row in enumerate(rows):
            table.rows[ri + 1]._tr.get_or_add_trPr().append(parse_xml(f'<w:cantSplit {nsdecls("w")}/>'))
            bg = 'FEF2F2' if ri in highlight_rows else ('FFFFFF' if ri % 2 == 0 else 'F8FAFC')
            for ci, val in enumerate(row):
                cell = table.cell(ri + 1, ci)
                set_cell_shading(cell, bg)
                set_cell_margins(cell, 55, 55, 75, 75)
                p = cell.paragraphs[0]
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT if ci == 0 else WD_ALIGN_PARAGRAPH.CENTER
                p.paragraph_format.space_after = Pt(0)
                r = p.add_run(str(val))
                r.font.name = 'Calibri'
                r.font.size = Pt(font_size)
                r.font.bold = (ri in highlight_rows and ci in [0, len(headers) - 1])
                r.font.color.rgb = RGBColor(176, 28, 46) if (ri in highlight_rows and ci == len(headers) - 1) else RGBColor(30, 41, 59)

        sp = doc.add_paragraph()
        sp.paragraph_format.space_after = Pt(4)
        return table

    def add_figure(img_name, caption, width_in=6.1):
        img_path = os.path.join(RESULTS_DIR, img_name)
        if not os.path.exists(img_path):
            return
        p_img = doc.add_paragraph()
        p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_img.paragraph_format.space_before = Pt(6)
        p_img.paragraph_format.space_after = Pt(2)
        p_img.paragraph_format.keep_with_next = True
        p_img.add_run().add_picture(img_path, width=Inches(width_in))

        p_cap = doc.add_paragraph()
        p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_cap.paragraph_format.space_after = Pt(8)
        r = p_cap.add_run(caption)
        r.font.size = Pt(9.0)
        r.font.italic = True
        r.font.color.rgb = C_MUTED

    # =========================================================================
    # COVER PAGE
    # =========================================================================
    p_top = doc.add_paragraph()
    p_top.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_top.paragraph_format.space_before = Pt(36)
    r = p_top.add_run("LAPORAN AKHIR TERINTEGRASI\nTUGAS BESAR MATA KULIAH SISTEM CERDAS 2026")
    r.font.name = 'Arial'
    r.font.size = Pt(14)
    r.font.bold = True
    r.font.color.rgb = C_RED

    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_title.paragraph_format.space_before = Pt(28)
    p_title.paragraph_format.space_after = Pt(14)
    r = p_title.add_run(
        "Pengembangan Sistem Pengukuran dan Pencocokan Warna Berbasis Smartphone "
        "Menggunakan Artificial Neural Network dan Fuzzy Logic"
    )
    r.font.name = 'Arial'
    r.font.size = Pt(19)
    r.font.bold = True
    r.font.color.rgb = C_DARK

    p_sub = doc.add_paragraph()
    p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_sub.paragraph_format.space_after = Pt(30)
    r = p_sub.add_run(
        "Tahap I (CPMK-2): Pemodelan Koreksi RGB Berbasis PyTorch ANN\n"
        "Tahap II (CPMK-3): Kontrol Pencampuran Pewarna Berbasis Fuzzy Logic Mamdani Closed-Loop"
    )
    r.font.size = Pt(11)
    r.font.color.rgb = C_MUTED

    # Cover metadata box table
    add_styled_table(
        ['Identitas Akademik', 'Keterangan'],
        [
            ['Mata Kuliah / Kode', 'Sistem Cerdas (Tugas Besar 2026 — CPMK-2 & CPMK-3)'],
            ['Tim Dosen Pengampu & Penguji', 'CMI, DDW, AQR'],
            ['Anggota 1', 'Rakensa Dwifa Noverdiastra (NIM: 101042330033) — Kelas TF-47-02'],
            ['Anggota 2', '[Nama Anggota 2] (NIM: [NIM Anggota 2])'],
            ['Anggota 3 (Opsional)', '[Nama Anggota 3] (NIM: [NIM Anggota 3])'],
            ['Program Studi', 'S1 Teknik Fisika'],
            ['Fakultas / Institusi', 'Fakultas Teknik Elektro — Telkom University, Bandung'],
        ],
        font_size=10.0,
    )

    p_bot = doc.add_paragraph()
    p_bot.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_bot.paragraph_format.space_before = Pt(48)
    r = p_bot.add_run("PROGRAM STUDI S1 TEKNIK FISIKA\nFAKULTAS TEKNIK ELEKTRO\nTELKOM UNIVERSITY\n2026")
    r.font.name = 'Arial'
    r.font.size = Pt(12)
    r.font.bold = True
    r.font.color.rgb = C_DARK
    doc.add_page_break()

    # =========================================================================
    # RINGKASAN EKSEKUTIF
    # =========================================================================
    add_h1("RINGKASAN EKSEKUTIF")
    add_body(
        f"Proyek tugas besar ini mengembangkan sistem pengukuran dan pencocokan warna larutan berbasis kamera smartphone "
        f"dalam dua tahap terintegrasi sesuai Term of Reference (TOR) Sistem Cerdas 2026. Pada Tahap I (CPMK-2), "
        f"dataset 90 citra (30 campuran × 3 kondisi pencahayaan) diakuisisi bersama kartu referensi abu-abu netral 18% "
        f"dan dibagi menggunakan zero-leakage group split 20/4/6 (60 Train / 12 Validation / 18 Unseen Test). "
        f"Model champion PyTorch ANN 2-Hidden-Layer (6-32-16-3, best validation epoch {m2['Best Epoch']}) menurunkan "
        f"MAE data uji unseen sebesar {m2['Penurunan Error (%)']} (dari {m0['Mean MAE']} menjadi {m2['Mean MAE']}). "
        f"Pada uji generalisasi kondisi pencahayaan yang tidak dilatih (unseen lighting), ANN tetap menurunkan MAE "
        f"sebesar {u0['Reduksi_Unseen6_Pct']}% (Leave-Out Tengah) dan {u1['Reduksi_Unseen6_Pct']}% (Leave-Out Redup)."
    )
    add_body(
        "Pada Tahap II (CPMK-3), karakterisasi pewarna primer mengonfirmasi perilaku absorpsi optik subtraktif "
        "(Merah menyerap Hijau, Kuning menyerap Biru, Biru menyerap Merah & Hijau), disertai audit jujur terhadap "
        "14 anomali ROI dan 1 anomali pencahayaan pada dataset. Kontroler Fuzzy Logic Mamdani 3-Input 3-Output "
        "(19 aturan, defuzzifikasi Centroid, batas 5 tetes/langkah, 25 tetes total, 6 langkah) diintegrasikan dengan "
        "ANN dan diuji pada 3 warna target × 2 kondisi pencahayaan (6 percobaan simulasi komputasi). Target Oranye "
        "konvergen mencapai toleransi E_RGB <= 15.0 dalam 3 langkah di kedua pencahayaan (14.89 dan 14.65), sedangkan "
        "Target Hijau (23.20–25.29) dan Target Ungu (32.01–32.79) berhenti secara aman akibat cross-channel dye coupling "
        "dan sifat penambahan pewarna yang tidak dapat dibatalkan (irreversible)."
    )

    # =========================================================================
    # BAB I
    # =========================================================================
    add_h1("BAB I — PENDAHULUAN")
    add_h2("1.1 Latar Belakang")
    add_body(
        "Kamera smartphone berpotensi menjadi sensor warna yang mudah diakses, namun pembacaan kanal Red, Green, dan Blue (RGB) "
        "sangat dipengaruhi oleh intensitas dan suhu warna pencahayaan eksternal serta respons non-linier sensor CMOS. "
        "Dengan memotret objek referensi abu-abu netral 18% secara bersamaan, Artificial Neural Network (ANN) dapat memodelkan "
        "pemetaan non-linier menuju ruang warna pencahayaan acuan. Nilai RGB terkoreksi selanjutnya dipakai sebagai umpan balik "
        "kontroler Fuzzy Logic Mamdani untuk menentukan penambahan larutan stok pewarna makanan hingga mendekati target warna."
    )

    add_h2("1.2 Rumusan Masalah (TOR Bagian 4)")
    for idx, q in enumerate([
        "Bagaimana memperoleh dataset warna berbasis smartphone yang konsisten dan dapat ditelusuri?",
        "Bagaimana merancang ANN untuk mengoreksi pengaruh pencahayaan eksternal terhadap pengukuran RGB?",
        "Seberapa baik ANN melakukan koreksi pada campuran baru dan kondisi pencahayaan yang tidak digunakan saat pelatihan?",
        "Bagaimana menyusun fungsi keanggotaan dan aturan Fuzzy berdasarkan pengaruh penambahan pewarna terhadap RGB?",
        "Bagaimana mengintegrasikan pengukuran, koreksi ANN, dan kontrol Fuzzy untuk mendekati warna target?",
        "Apa keterbatasan sistem akibat kesalahan pengukuran, kesalahan model, dan penambahan pewarna yang tidak dapat dibatalkan?",
    ], 1):
        add_bullet(f"RM {idx}: ", q)

    add_h2("1.3 Tujuan & Ruang Lingkup (TOR Bagian 5, 6, 7)")
    add_bullet("Tahap I (CPMK-2): ", "Pemetaan [Rc, Gc, Bc] = f_ANN(Rs, Gs, Bs, Rref, Gref, Bref) dengan perbandingan minimal 2 arsitektur ANN dan evaluasi sebelum vs sesudah koreksi.")
    add_bullet("Tahap II (CPMK-3): ", "Karakterisasi pewarna M, K, B; kontroler Fuzzy Mamdani 3 masukan error (eR, eG, eB) dan 3 keluaran volume tetes (dM, dK, dB) secara manual (tanpa pompa otomatis).")
    add_bullet("Batasan Kontrol (TOR §7.7): ", "Maksimal 5 tetes/warna/langkah (0.25 ml), batas volume total 25 tetes (1.25 ml) dalam 100 ml air, maksimal 6 langkah, dan toleransi E_RGB <= 15.0.")

    # =========================================================================
    # BAB II
    # =========================================================================
    add_h1("BAB II — METODOLOGI EKSPERIMEN & DATASET")
    add_h2("2.1 Daftar Perangkat dan Bahan (TOR Bagian 9.7 & 14)")
    add_styled_table(
        ['Kategori', 'Perangkat / Bahan', 'Spesifikasi & Prosedur Terkendali'],
        [
            ['Kamera', 'Smartphone (1 unit tetap)', 'Pro Mode terkunci: ISO 400, WB 5500K, Shutter 1/8s, Manual Focus, Auto-HDR & AI nonaktif'],
            ['Referensi & Latar', 'Kartu Abu-Abu 18% & Alas Putih', 'L*=50 berjarak 5 cm dari wadah; alas putih polos bebas pantulan spekular'],
            ['Pencahayaan', 'Lampu LED 5500K + Dimmer', '3 skenario: Terang (Acuan 5500K, 25 cm), Tengah (hangat), Redup (~40% fluks)'],
            ['Wadah & Ukur', 'Gelas Transparan & Spuit 50 ml', 'Volume pelarut konstan 100 ml air bersih (50 ml x 2) tiap sampel'],
            ['Pewarna', 'Pewarna Makanan M, K, B', 'Stok tetap terdokumentasi ([Merek/Konsentrasi]), tetes vertikal 90° (~0.05 ml/tetes)'],
            ['Perangkat Lunak', 'Python 3.13.5', 'PyTorch, NumPy, SciPy, scikit-fuzzy, OpenCV, Matplotlib, python-pptx, python-docx'],
        ],
        font_size=9.0,
    )

    add_h2("2.2 Akuisisi 90 Citra, Ekstraksi ROI & Zero-Leakage Group Split")
    add_body(
        "Sebanyak 30 resep campuran (6 primer, 15 biner, 9 tersier) dipotret pada 3 kondisi cahaya (total 90 citra). "
        "Nilai RGB diekstrak melalui rata-rata spasial pada ROI Sampel Cairan Y=[430:510], X=[600:680] (6.400 piksel) "
        "dan ROI Kartu Referensi Y=[450:550], X=[200:300] (10.000 piksel). Data dibagi berdasarkan identitas campuran "
        "(tanpa kebocoran foto antar split): 20 campuran Train (60 sampel), 4 campuran Validation (12 sampel: K5, M2 K4, "
        "K3 B3, M2 K2 B2), dan 6 campuran Test Unseen (18 sampel: B5, M3 K3, K2 B4, M2 B4, M1 K1 B3, M4 K2 B1)."
    )
    add_figure("sample_setup_visual.png", "Gambar 2.1 Dokumentasi Setup Wadah Sampel Cairan dan Kartu Referensi Abu-Abu 18%.", width_in=4.3)

    # =========================================================================
    # BAB III
    # =========================================================================
    add_h1("BAB III — PEMODELAN & EVALUASI ANN (TAHAP I / CPMK-2)")
    add_h2("3.1 Komparasi Arsitektur, Kurva Validasi & Indikasi Overfitting")
    add_body(
        "Dua konfigurasi ANN dilatih menggunakan normalisasi [0, 1], optimizer Adam (lr=0.005), MSE Loss, 1500 epoch, "
        "dan seed=42: Model 1 (6->16->3, 163 parameter) dan Model 2 (6->32->16->3, 803 parameter). Untuk mengendalikan "
        "overfitting, bobot akhir dipilih berdasarkan Validation MSE terendah (Model 2 mencapai titik optimum pada "
        f"epoch {m2['Best Epoch']} dengan Val MSE = 0.00283, mencegah mild overfitting pada akhir pelatihan)."
    )
    add_figure("grafik_loss_pelatihan_ann.png", "Gambar 3.1 Kurva Pelatihan dan Validasi Model 1 vs Model 2 (Zero-Leakage Group Split 20/4/6).", width_in=6.1)

    add_h2("3.2 Benchmark MAE per Kanal Sebelum & Sesudah Koreksi")
    add_styled_table(
        ['Konfigurasi', 'Best Ep', 'Val MAE', 'MAE R', 'MAE G', 'MAE B', 'Mean MAE', 'Reduksi'],
        [[r['Konfigurasi'], r['Best Epoch'], r['Val MAE'], r['MAE R'], r['MAE G'], r['MAE B'], r['Mean MAE'], r['Penurunan Error (%)']] for r in eval_ann],
        font_size=8.8,
        highlight_rows={2},
    )

    add_h2("3.3 Detail 18 Sampel Uji Unseen & Pelaporan Kasus Memburuk (TOR §11)")
    add_body(
        "Sesuai indikator keberhasilan TOR Bagian 11, seluruh hasil prediksi termasuk kondisi ketika koreksi menambah "
        "error tetap dilaporkan secara terbuka. Pada 6 sampel kondisi acuan Terang (error awal 0.00), aproksimasi global "
        "ANN menimbulkan residu 2.57–27.72; namun pada 12 sampel kondisi Tengah & Redup error turun tajam."
    )
    add_styled_table(
        ['Campuran', 'Kondisi', 'Raw RGB', 'Prediksi ANN', 'Target Acuan', 'E Sblm', 'E Ssdh', 'Status'],
        [[
            r['Mixture'], r['Condition'],
            f"({r['Rs_raw']},{r['Gs_raw']},{r['Bs_raw']})",
            f"({r['Rc_pred']},{r['Gc_pred']},{r['Bc_pred']})",
            f"({r['Rt_target']},{r['Gt_target']},{r['Bt_target']})",
            r['Error_Sebelum'], r['Error_Sesudah'],
            'Residu Acuan' if 'Memburuk' in r['Status_Koreksi'] else 'Membaik',
        ] for r in pred_ann],
        font_size=7.8,
    )

    add_h2("3.4 Uji Generalisasi Pencahayaan Unseen (TOR Bagian 4.3 & 8)")
    add_body(
        "Eksperimen Leave-One-Lighting-Out menguji kemampuan ANN pada kondisi pencahayaan yang sama sekali tidak "
        "hadir dalam data latih maupun validasi, baik untuk skenario interpolasi (Leave-Out Tengah) maupun ekstrapolasi "
        "(Leave-Out Redup)."
    )
    add_styled_table(
        ['Skenario', 'Latih', 'Uji Unseen', 'Best Ep', 'MAE Sblm (6 Mix)', 'MAE Ssdh (6 Mix)', 'Reduksi', 'All-30 (Reduksi)'],
        [[
            r['Skenario'], r['Cahaya_Latih'], r['Cahaya_Uji_Unseen'], r['Best_Epoch'],
            r['MAE_Sebelum_Unseen6'], r['MAE_Sesudah_Unseen6'], f"{r['Reduksi_Unseen6_Pct']}%",
            f"{r['MAE_Sesudah_All30']} ({r['Reduksi_All30_Pct']}%)",
        ] for r in unseen_ann],
        font_size=8.3,
    )
    add_figure("grafik_evaluasi_unseen_lighting.png", "Gambar 3.2 Evaluasi Generalisasi ANN pada Campuran dan Kondisi Pencahayaan Unseen.", width_in=5.5)

    add_h2("3.5 Contoh Perhitungan Manual ANN (Persiapan Ujian Individu CPMK-2)")
    add_body(
        "Sampel B5 Tengah memiliki input mentah [49.01, 56.12, 55.35, 155.13, 160.30, 99.31]. "
        "Normalisasi (/255) menghasilkan x = [0.1922, 0.2201, 0.2171, 0.6084, 0.6286, 0.3895]. "
        "Propagasi maju h1 = ReLU(W1·x + b1), h2 = ReLU(W2·h1 + b2), dan y_hat = W3·h2 + b3 menghasilkan "
        "y_hat = [0.3290, 0.3655, 0.3306]. Denormalisasi (x255) menghasilkan [Rc, Gc, Bc] = [83.9, 93.2, 84.3]. "
        "Terhadap target [80.2, 86.9, 86.6], error Euclidean turun dari 31.06 menjadi 4.39 (reduksi 85.9%)."
    )

    # =========================================================================
    # BAB IV
    # =========================================================================
    add_h1("BAB IV — KARAKTERISASI PEWARNA & DESAIN FUZZY LOGIC (CPMK-3)")
    add_h2("4.1 Hasil Karakterisasi & Audit Kualitas Data")
    add_styled_table(
        ['Metode Analisis', 'Pewarna', 'dR/tetes', 'dG/tetes', 'dB/tetes', 'Catatan Fisika'],
        [[r['Metode'], r['Pewarna'], r['dR_per_tetes'], r['dG_per_tetes'], r['dB_per_tetes'], r['Catatan']] for r in char_rows],
        font_size=8.2,
    )
    add_figure("karakterisasi_respon_pewarna.png", "Gambar 4.1 Karakterisasi Respons Pewarna Primer (M, K, B) dan Gradien Regresi Subset Bersih (n=16).", width_in=6.0)
    add_body(
        "Audit data (TOR §14) mengungkap 14 sampel biner/tersier yang nilai RGB sampelnya nyaris identik dengan kartu "
        "abu-abu referensi (selisih rata-rata 1.1–19.7, indikasi geser ROI/pantulan latar) serta 1 anomali iluminansi pada "
        "M1 K4 B2 (Redup Rs=76.3 > Tengah Rs=49.4). Anomali ini menyebabkan regresi linear seluruh 30 resep memiliki gradien "
        "positif. Oleh sebab itu, perancangan Fuzzy berpegang pada hukum absorpsi subtraktif yang terverifikasi pada sampel "
        "primer murni dan subset bersih (n=16)."
    )

    add_h2("4.2 Desain Fungsi Keanggotaan & 19 Basis Aturan Mamdani")
    add_body(
        "Kontroler Fuzzy Mamdani menggunakan 3 masukan error eR, eG, eB pada semesta penuh [-255, 255] dengan 5 himpunan "
        "(VLN, LN, SN, Z, P) dan 3 keluaran volume tetes dM, dK, dB pada semesta [0, 5] dengan 4 himpunan (Z, S, M, L), "
        "inferensi MIN–MAX, dan defuzzifikasi Centroid."
    )
    add_figure("grafik_fungsi_keanggotaan_fuzzy.png", "Gambar 4.2 Fungsi Keanggotaan Masukan Error (eR, eG, eB) dan Keluaran Tetes (dM, dK, dB).", width_in=6.0)

    add_styled_table(
        ['ID', 'Aturan IF (Antecedent)', 'THEN', 'Alasan Fisika Subtraktif'],
        [
            ['R1–R3', 'eG=VLN/LN/SN & ~eR=VLN & ~eB=P', 'dM=L/M/S', 'Merah menyerap Hijau dominan sesuai besar defisit G'],
            ['R4', 'eG=VLN & eR=VLN & ~eB=P', 'dM=S', 'Tahan Merah saat Biru juga bekerja menyerap G'],
            ['R5–R6', 'eG=Z|P | eB=P | (eR=VLN & eG=LN|SN)', 'dM=Z', 'Cegah overshoot G & B; prioritaskan Biru pada target Hijau'],
            ['R7–R9', 'eB=VLN/LN/SN (tanpa eG=VLN/LN)', 'dK=L/M/S', 'Kuning menyerap Biru tajam tanpa mengganggu R & G'],
            ['R10', 'eB=VLN & eG=VLN', 'dK=S', 'Tahan Kuning saat Merah juga ikut menyerap B'],
            ['R11–R12', 'eB=Z|P | ((eG=VLN|LN) & (eB=LN|SN))', 'dK=Z', 'Lindungi target Ungu dari kontaminasi Kuning'],
            ['R13–R16', 'eR=VLN/LN/SN & ~eG=P (proteksi eB)', 'dB=L/M/S', 'Biru menyerap Merah dominan dan Hijau sekunder'],
            ['R17–R18', 'eR=Z|P | eG=P | (eR=SN & eB=VLN|LN)', 'dB=Z', 'Lindungi target Oranye dari kontaminasi Biru & henti overshoot'],
            ['R19', '(eR=Z|P) & (eG=Z|P) & (eB=Z|P)', 'All = Z', 'On-target / saturasi -> hentikan seluruh tetesan'],
        ],
        font_size=8.3,
    )

    add_h2("4.3 Contoh Perhitungan Manual Fuzzy Mamdani (Persiapan Ujian Individu CPMK-3)")
    add_body(
        "Pada Target 1 Oranye Step 1 (Cahaya Tengah), error e = (+22.0, -49.24, -143.43) dengan E_RGB = 88.47. "
        "Fuzzifikasi menghasilkan mu_P(eR)=1.00, mu_LN(eG)=0.428, mu_SN(eG)=0.027, dan mu_VLN(eB)=0.974. "
        "Evaluasi operator MIN mengaktifkan R17 (alpha=1.00 -> dB=Z), R7 (alpha=0.974 -> dK=L), dan R2 (alpha=0.428 -> dM=M). "
        "Agregasi MAX dan defuzzifikasi Centroid menghasilkan nilai kontinu dM*=2.4, dK*=4.2, dB*=0.15 yang dibulatkan "
        "menjadi rekomendasi diskrit: +2 tetes Merah, +4 tetes Kuning, +0 tetes Biru."
    )

    # =========================================================================
    # BAB V
    # =========================================================================
    add_h1("BAB V — INTEGRASI & EVALUASI KONTROL CLOSED-LOOP")
    add_h2("5.1 Ringkasan Hasil 6 Percobaan (3 Target × 2 Skenario Pencahayaan)")
    add_body(
        "Catatan Transparansi (TOR §14): Enam percobaan di bawah merupakan pengujian simulasi komputasi closed-loop "
        "menggunakan bobot ANN riil, profil pelemahan pencahayaan empiris (Tengah & Redup), dan model absorpsi "
        "Bouguer-Lambert. Mode CLI interaktif (--mode interactive) telah disediakan untuk pengujian fisik laboratorium "
        "beserta auto-logging ke data/log_eksperimen_fisik_closed_loop.csv."
    )
    add_styled_table(
        ['Target', 'Cahaya', 'Target RGB', 'Akhir ANN', 'E0', 'E Akhir', 'Reduksi', 'Step', 'Tetes (M,K,B) / ml', '<=15?'],
        [[
            r['Target'].split(':')[1].strip(), r['Lighting'],
            f"({r['Target_R']},{r['Target_G']},{r['Target_B']})",
            f"({r['Final_Rc']},{r['Final_Gc']},{r['Final_Bc']})",
            r['E_Init'], r['E_Final'], f"{r['Reduction_Pct']}%", r['Steps'],
            f"({r['Tot_M']},{r['Tot_K']},{r['Tot_B']}) / {r['Tot_Vol_ml']}",
            r['Toleransi_Tercapai'],
        ] for r in sim_sum],
        font_size=8.0,
        highlight_rows={0, 1},
    )
    add_figure("grafik_konvergensi_closed_loop.png", "Gambar 5.1 Kurva Konvergensi Error Euclidean (E_RGB) untuk 3 Target × 2 Kondisi Pencahayaan.", width_in=6.2)
    add_figure("visual_color_matching_swatches.png", "Gambar 5.2 Validasi Visual Swatch Warna (Target vs Awal vs Akhir Uji 1 & Uji 2 — Dinamis dari CSV).", width_in=6.2)

    add_h2("5.2 Log Langkah & Pelacakan Aturan Aktif")
    add_styled_table(
        ['Target', 'Cahaya', 'Stp', 'ANN RGB', 'Error (eR,eG,eB)', 'E_RGB', 'Add (M,K,B)', 'Vol(ml)', 'Aturan Aktif Dominan'],
        [[
            r['Target'].split(':')[0], r['Lighting'], r['Step'],
            f"({r['Rc']},{r['Gc']},{r['Bc']})",
            f"({r['eR']},{r['eG']},{r['eB']})",
            r['E_RGB'], f"({r['Add_M']},{r['Add_K']},{r['Add_B']})", r['Tot_Vol_ml'],
            r['Active_Rules'][:58] + ('...' if len(r['Active_Rules']) > 58 else ''),
        ] for r in sim_log],
        font_size=7.0,
    )

    add_h2("5.3 Analisis Keberhasilan vs Kegagalan & Template Uji Fisik")
    add_bullet("Keberhasilan Target 1 (Oranye): ", "Kedua uji (Tengah & Redup) mencapai E_RGB <= 15.0 pada langkah ke-3 (14.89 & 14.65; reduksi >82%) berkat aturan R17/R18 yang mencegah kontaminasi Biru.")
    add_bullet("Target 2 (Hijau, E=23.20–25.29) & Target 3 (Ungu, E=32.01–32.79): ", "Reduksi 65–77%, namun kelebihan tetes sekunder di Step 1 (M=2 pada Hijau; K=2 pada Ungu) menyebabkan overshoot irreversibel pada kanal G/B. Aturan pengaman R5/R11/R17 otomatis menghentikan tetesan agar warna tidak semakin gelap.")
    add_bullet("Template Uji Fisik Lab: ", "Tersedia pada dokumen Markdown dan auto-log CSV (--mode interactive) untuk mencatat 6 percobaan laboratorium fisik secara langsung tanpa rekayasa data.")

    # =========================================================================
    # BAB VI & VII
    # =========================================================================
    add_h1("BAB VI — KETERBATASAN, REKOMENDASI, KESELAMATAN, ETIKA & PERAN")
    add_bullet("Keterbatasan Pengukuran & Model: ", "Pergeseran posisi gelas terhadap ROI statis (14 sampel anomali), refraksi meniskus gelas, residu ANN pada kondisi acuan Terang (2.57–27.72), serta irreversibilitas penambahan pewarna.")
    add_bullet("Rekomendasi Perbaikan: ", "Jig wadah permanen + deteksi kontur ROI otomatis, penambahan dataset (>150 citra) + residual ANN (y = x + f(x)), serta strategi staged dosing konservatif.")
    add_bullet("Keselamatan Lab: ", "Larutan berlabel non-konsumsi, jauh dari perangkat listrik, limbah dikelola sesuai prosedur laboratorium.")
    add_bullet("Pernyataan Etika & Penggunaan AI Generatif (TOR §14): ", "Data tidak direkayasa; seluruh anomali dan uji belum konvergen dilaporkan jujur. AI generatif digunakan sebagai asisten penyusunan skrip Python, debugging sintaks, tata letak grafik/slide, dan penyuntingan teks laporan. Desain eksperimen, akuisisi data, verifikasi fisis, dan pertanggungjawaban penuh dilakukan mahasiswa.")

    add_h2("6.1 Pembagian Peran Kelompok (TOR Bagian 10 & 13)")
    add_styled_table(
        ['Peran TOR', 'Anggota Penanggung Jawab', 'Tanggung Jawab Utama'],
        [
            ['Eksperimen & Data', 'Rakensa Dwifa N. (101042330033) / [Anggota 2]', 'Persiapan 30 larutan, akuisisi 90 citra Pro Mode, ekstraksi ROI & audit kualitas data'],
            ['Pemodelan ANN', 'Rakensa Dwifa N. (101042330033) / [Anggota 2]', 'Preprocessing, group split 20/4/6, pelatihan Model 1 & 2, uji unseen lighting, penyimpanan .pt'],
            ['Kontrol & Integrasi', 'Rakensa Dwifa N. (101042330033) / [Anggota 3]', 'Karakterisasi pewarna, desain 19 aturan Fuzzy Mamdani, engine closed-loop, laporan & slide'],
        ],
        font_size=8.8,
    )

    add_h1("BAB VII — KESIMPULAN")
    add_body(
        f"Sistem koreksi pengukuran warna berbasis PyTorch ANN dan kontrol pencampuran pewarna berbasis Fuzzy Logic "
        f"Mamdani telah dirancang, diintegrasikan, dan dievaluasi secara menyeluruh sesuai TOR Sistem Cerdas 2026. "
        f"Model 2 ANN menurunkan MAE sebesar {m2['Penurunan Error (%)']} ({m0['Mean MAE']} -> {m2['Mean MAE']}) pada "
        f"campuran unseen serta {u0['Reduksi_Unseen6_Pct']}%–{u1['Reduksi_Unseen6_Pct']}% pada pencahayaan unseen. "
        f"Integrasi closed-loop dengan 19 aturan Mamdani berhasil mengonvergensikan Target Oranye (E_RGB <= 15.0) "
        f"dalam 3 langkah pada dua kondisi pencahayaan berbeda serta memproteksi Target Hijau dan Ungu dari overshoot berlebih."
    )

    doc.save(DOCX_PATH)
    print(f"DOCX Final Report saved to: {DOCX_PATH}")


def export_docx_to_pdf():
    try:
        import win32com.client
        word = win32com.client.Dispatch("Word.Application")
        word.Visible = False
        doc = word.Documents.Open(os.path.abspath(DOCX_PATH))
        doc.SaveAs(os.path.abspath(PDF_PATH), FileFormat=17)  # 17 = wdFormatPDF
        doc.Close(False)
        word.Quit()
        print(f"PDF Final Report exported to: {PDF_PATH}")
    except Exception as exc:
        print(f"Skipping Word COM PDF export: {exc}")


def main():
    eval_ann = load_csv('evaluasi_model_ann_mae.csv')
    pred_ann = load_csv('prediksi_data_uji_ann.csv')
    unseen_ann = load_csv('evaluasi_unseen_lighting.csv')
    char_rows = load_csv('karakterisasi_pewarna.csv')
    sim_sum = load_csv('ringkasan_evaluasi_kontrol.csv')
    sim_log = load_csv('log_simulasi_closed_loop_fuzzy.csv')

    build_markdown_report(eval_ann, pred_ann, unseen_ann, char_rows, sim_sum, sim_log)
    build_docx_report(eval_ann, pred_ann, unseen_ann, char_rows, sim_sum, sim_log)
    export_docx_to_pdf()


if __name__ == '__main__':
    main()
