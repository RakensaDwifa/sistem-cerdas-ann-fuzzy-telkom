# Pengembangan Sistem Pengukuran dan Pencocokan Warna Berbasis Smartphone Menggunakan Artificial Neural Network dan Fuzzy Logic

[![Telkom University](https://img.shields.io/badge/Telkom%20University-FTE%20%7C%20S1%20Teknik%20Fisika-B01C2E.svg)](https://telkomuniversity.ac.id/)
[![Course](https://img.shields.io/badge/Mata%20Kuliah-Sistem%20Cerdas%202026-0F172A.svg)]()
[![PyTorch](https://img.shields.io/badge/PyTorch-2.x%20MLP-EE4C2C.svg?logo=pytorch&logoColor=white)](https://pytorch.org/)
[![Fuzzy Logic](https://img.shields.io/badge/Fuzzy%20Logic-Mamdani%2019%20Rules-2563EB.svg)]()
[![Error Reduction](https://img.shields.io/badge/MAE%20Reduction-68.3%25-16A34A.svg)]()

> **Tugas Besar Mata Kuliah Sistem Cerdas 2026**  
> **Fakultas Teknik Elektro — Program Studi S1 Teknik Fisika — Telkom University**  
> **Tim Dosen Pengampu & Penguji:** CMI, DDW, AQR

---

## Ringkasan Eksekutif Proyek

Proyek ini mengembangkan sistem optik cerdas untuk mengatasi distorsi pencahayaan eksternal pada pengukuran warna cairan berbasis kamera smartphone, lalu mengintegrasikannya dengan kontroler pencampuran pewarna *closed-loop* sesuai **Term of Reference (TOR) Sistem Cerdas 2026**:

1. **Tahap I (CPMK-2 — ANN Koreksi RGB):** Pemodelan koreksi non-linier menggunakan **PyTorch Multi-Layer Perceptron (`6 → 32 → 16 → 3`)** dengan masukan kartu referensi abu-abu netral 18% ($L^*=50$) dan *zero-leakage group split* **20/4/6** (Train / Validation / Unseen Test). Berhasil menurunkan MAE data uji *unseen* sebesar **68.3%** (`33.64 → 10.67`), serta menurunkan MAE pada uji **kondisi pencahayaan *unseen*** sebesar **68.1%** (*Leave-Out Tengah*) dan **77.1%** (*Leave-Out Redup*).
2. **Tahap II (CPMK-3 — Fuzzy Logic Mamdani & Integrasi Closed-Loop):** Karakterisasi respons subtraktif pewarna Merah (M), Kuning (K), dan Biru (B) beserta audit kualitas data secara transparan, dilanjutkan perancangan **Kontroler Fuzzy Mamdani 3-Input 3-Output (19 aturan, defuzzifikasi Centroid, pelacakan aturan aktif, batas 5 tetes/langkah, batas total 25 tetes / 1.25 ml, maks 6 langkah)**. Pengujian *closed-loop* pada **3 warna target × 2 kondisi pencahayaan (`Tengah` & `Redup`) = 6 percobaan simulasi komputasi** menghasilkan konvergensi toleransi $E_{RGB} \le 15.0$ pada Target Oranye di kedua pencahayaan dalam 3 langkah (`14.89` & `14.65`), serta penghentian aman berbasis aturan pengaman *overshoot* pada Target Hijau (`23.20–25.29`) dan Ungu (`32.01–32.79`).

---

## Arsitektur Sistem Terintegrasi

$$\text{Wadah Sampel + Kartu 18\%} \xrightarrow{\text{Kamera Pro Mode}} \text{ROI Spasial} \begin{bmatrix} R_s, G_s, B_s \\ R_{ref}, G_{ref}, B_{ref} \end{bmatrix} \xrightarrow{\text{PyTorch ANN}} \begin{bmatrix} R_c \\ G_c \\ B_c \end{bmatrix} \xrightarrow{e = T - C} \begin{bmatrix} e_R \\ e_G \\ e_B \end{bmatrix} \xrightarrow{\text{Fuzzy Mamdani (19 Aturan)}} \begin{bmatrix} \Delta V_M \\ \Delta V_K \\ \Delta V_B \end{bmatrix}$$

---

## Hasil Utama Tahap I (ANN — CPMK-2)

### 1. Perbandingan Konfigurasi (Zero-Leakage Group Split 20/4/6)

| Konfigurasi Model | Best Val Epoch | Val MAE | MAE R | MAE G | MAE B | Mean MAE | Penurunan Error |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| Sebelum Koreksi (Baseline) | - | - | 36.27 | 36.02 | 28.63 | 33.64 | 0.0% |
| Model 1 (1 Hidden Layer: 16, 163 param) | 1500 | 14.08 | 11.64 | 12.27 | 9.63 | 11.18 | 66.8% |
| **Model 2 (2 Hidden Layer: 32-16, 803 param) — Champion** | **1267** | **10.73** | **10.11** | **11.29** | **10.63** | **10.67** | **68.3%** |

*Catatan Transparansi (`TOR §11`):* Pada 6 sampel kondisi pencahayaan acuan `Terang` (error awal `0.00`), koreksi ANN memunculkan residu aproksimasi `2.57–27.72`, yang seluruhnya tercatat pada `data/prediksi_data_uji_ann.csv`.

### 2. Generalisasi pada Pencahayaan Tidak Dilatih (*Unseen Lighting*, `TOR §4.3 & §8`)

| Skenario *Leave-One-Lighting-Out* | Cahaya Latih | Cahaya Uji (*Unseen*) | MAE Sebelum (Unseen-6) | MAE Sesudah (Unseen-6) | Reduksi Error |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Leave-Out Tengah (Interpolasi)** | Terang + Redup | Tengah | 39.08 | **12.47** | **68.1%** |
| **Leave-Out Redup (Ekstrapolasi)** | Terang + Tengah | Redup | 61.85 | **14.14** | **77.1%** |

---

## Hasil Utama Tahap II (Fuzzy Mamdani & Closed-Loop — CPMK-3)

### 1. Karakterisasi Pewarna & Audit Kualitas Data
- **Merah (`M1 → M5`):** Menyerap kanal Hijau paling kuat (`-8.07/tetes` primer; `-16.17/tetes` subset bersih).
- **Kuning (`K1 → K5`):** Menyerap kanal Biru hingga jenuh (`12.01 → 0.29`; `-8.00/tetes` subset bersih).
- **Biru (`B1 → B5`):** Menyerap kanal Merah drastis sejak tetes pertama (`-14.50/tetes` subset bersih) serta menekan G (`-8.45/tetes`) dan B (`-13.28/tetes`).
- **Audit Jujur (`TOR §14`):** Ditemukan 14 sampel biner/tersier dengan RGB sampel mirip kartu referensi (indikasi pergeseran ROI) dan 1 anomali urutan iluminansi (`M1 K4 B2`). Detail lengkap tercatat pada `docs/laporan_karakterisasi_pewarna.txt`.

### 2. Evaluasi Closed-Loop (3 Target × 2 Skenario Pencahayaan = 6 Uji Simulasi)

| Target Warna | Pencahayaan | E Awal | E Akhir | Reduksi | Langkah | Tetes (M, K, B) / Vol | Toleransi ($E_{RGB} \le 15$) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Target 1: Oranye (M2 K3)** | Tengah | 88.47 | **14.89** | **83.2%** | 3 | (5, 6, 1) / 0.60 ml | **Ya (Konvergen)** |
| **Target 1: Oranye (M2 K3)** | Redup | 83.35 | **14.65** | **82.4%** | 3 | (4, 6, 0) / 0.50 ml | **Ya (Konvergen)** |
| **Target 2: Hijau Botol (K3 B2)** | Tengah | 101.79 | 23.20 | 77.2% | 3 | (3, 4, 7) / 0.70 ml | Belum (Berhenti Aman) |
| **Target 2: Hijau Botol (K3 B2)** | Redup | 97.41 | 25.29 | 74.0% | 3 | (3, 4, 7) / 0.70 ml | Belum (Berhenti Aman) |
| **Target 3: Ungu Indigo (M3 B3)** | Tengah | 95.61 | 32.79 | 65.7% | 3 | (7, 3, 4) / 0.70 ml | Belum (Berhenti Aman) |
| **Target 3: Ungu Indigo (M3 B3)** | Redup | 93.11 | 32.01 | 65.6% | 3 | (7, 2, 4) / 0.65 ml | Belum (Berhenti Aman) |

![Validasi Visual Swatch Warna](results/visual_color_matching_swatches.png)

---

## Daftar Perangkat & Bahan (`TOR §9.7 & §14`)
- **Perangkat Keras:** 1 unit smartphone (*Pro Mode* terkunci: ISO 400, WB 5500K, Shutter 1/8s, Manual Focus, tanpa Auto-HDR/AI), tripod statis, lampu LED meja 5500K, alas putih polos, kartu abu-abu netral 18% ($L^*=50$).
- **Bahan & Alat Ukur:** Gelas plastik transparan, spuit ukur 50 ml (untuk tepat 100 ml air bersih per sampel), larutan stok pewarna makanan Merah (M), Kuning (K), dan Biru (B) dalam botol tetes tegak 90° (`~0.05 ml/tetes`).
- **Perangkat Lunak:** Python 3.10+ (`torch`, `numpy`, `scipy`, `scikit-fuzzy`, `opencv-python`, `matplotlib`, `python-pptx`, `python-docx`, `pywin32` untuk ekspor COM di Windows).

---

## Struktur Direktori Repositori

```text
├── README.md                                                      # Dokumentasi utama proyek
├── requirements.txt                                               # Daftar dependensi Python
├── src/
│   ├── train_ann.py                                               # Pelatihan ANN 20/4/6 split + uji unseen lighting
│   ├── characterize_mixing.py                                     # Karakterisasi pewarna + audit kualitas data
│   ├── fuzzy_controller.py                                        # Kontroler Fuzzy Mamdani 19 aturan + pelacakan aturan aktif
│   ├── closed_loop_controller.py                                  # Engine closed-loop (simulate 6 uji & interactive auto-log)
│   ├── generate_color_swatches.py                                 # Generator swatch visual dinamis dari CSV
│   ├── build_presentation.py                                      # Generator slide Tahap I (10 slide)
│   ├── build_final_presentation.py                                # Generator slide Akhir Terintegrasi (12 slide)
│   └── build_final_report.py                                      # Generator Laporan Akhir (.md, .docx, .pdf)
├── models/
│   └── model_ann_koreksi_terbaik.pt                               # Bobot PyTorch ANN Model 2 (best val epoch 1267)
├── data/
│   ├── dataset_sistem_cerdas_90.csv                               # Dataset 90 citra (30 campuran x 3 cahaya)
│   ├── evaluasi_model_ann_mae.csv                                 # Benchmark MAE Model 1 vs Model 2
│   ├── evaluasi_unseen_lighting.csv                               # Hasil uji Leave-One-Lighting-Out
│   ├── prediksi_data_uji_ann.csv                                  # Rincian prediksi 18 sampel unseen (termasuk residu)
│   ├── karakterisasi_pewarna.csv                                  # Tabel gradien karakterisasi primer, bersih & penuh
│   ├── log_simulasi_closed_loop_fuzzy.csv                         # Log detail 6 percobaan + aturan Fuzzy aktif
│   └── ringkasan_evaluasi_kontrol.csv                             # Ringkasan evaluasi 3 target x 2 cahaya
├── results/
│   ├── sample_setup_visual.png
│   ├── grafik_loss_pelatihan_ann.png
│   ├── grafik_evaluasi_unseen_lighting.png
│   ├── karakterisasi_respon_pewarna.png
│   ├── grafik_fungsi_keanggotaan_fuzzy.png
│   ├── grafik_konvergensi_closed_loop.png
│   └── visual_color_matching_swatches.png
├── presentation/
│   ├── Presentasi_Laporan_Tahap_1_Sistem_Cerdas_Telkom.pptx       # Slide Tahap I (CPMK-2)
│   ├── Presentasi_Akhir_Terintegrasi_Sistem_Cerdas_Telkom.pptx    # Slide Akhir Terintegrasi (CPMK-2 & 3)
│   ├── previews/                                                  # Pratinjau PNG Tahap I
│   └── previews_final/                                            # Pratinjau PNG Presentasi Akhir
└── docs/
    ├── TOR_Sistem_Cerdas_2026.pdf                                 # Dokumen acuan TOR
    ├── laporan_karakterisasi_pewarna.txt                          # Laporan karakterisasi & audit anomali ROI
    ├── Laporan_Akhir_Terintegrasi_Sistem_Cerdas_2026.md           # Laporan Akhir (Markdown)
    ├── Laporan_Akhir_Terintegrasi_Sistem_Cerdas_2026.docx         # Laporan Akhir (Word siap edit/cetak)
    └── Laporan_Akhir_Terintegrasi_Sistem_Cerdas_2026.pdf          # Laporan Akhir (PDF siap kumpul)
```

---

## Panduan Menjalankan Program

```bash
# 1. Instal dependensi
pip install -r requirements.txt

# 2. Tahap I: Latih ANN, evaluasi MAE & unseen lighting
python src/train_ann.py

# 3. Tahap II: Karakterisasi pewarna, plot Fuzzy MF, simulasi 6 uji & swatch visual
python src/characterize_mixing.py
python src/fuzzy_controller.py
python src/closed_loop_controller.py --mode simulate
python src/generate_color_swatches.py

# 4. Mode Interaktif Laboratorium Fisik (auto-log ke data/log_eksperimen_fisik_closed_loop.csv)
python src/closed_loop_controller.py --mode interactive

# 5. Bangun ulang Slide Presentasi Akhir & Laporan Akhir (MD, DOCX, PDF)
python src/build_final_presentation.py
python src/build_final_report.py
```

---

## Identitas Kelompok, Pembagian Peran & Etika (`TOR §7, §13, §14`)

- **Anggota 1:** Rakensa Dwifa Noverdiastra (`101042330033`) — Kelas TF-47-02
- **Anggota 2:** `[Nama Anggota 2]` (`[NIM Anggota 2]`)
- **Anggota 3 (Opsional):** `[Nama Anggota 3]` (`[NIM Anggota 3]`)
- **Pernyataan Etika & Penggunaan AI Generatif:** Seluruh data dataset, anomali ROI, kasus residu kondisi `Terang`, serta percobaan yang belum mencapai toleransi dilaporkan jujur tanpa rekayasa. AI generatif digunakan sebagai asisten penyusunan struktur kode Python, *debugging*, visualisasi grafik/slide, dan penyuntingan dokumen; perancangan eksperimen, pengumpulan data, verifikasi fisis, serta pertanggungjawaban penuh tetap dilakukan oleh mahasiswa.
