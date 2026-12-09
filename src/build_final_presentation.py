import csv
import os
import pptx
from pptx.util import Inches, Pt
from pptx.enum.text import PP_ALIGN
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
OUTPUT_DECK = os.path.join(BASE_DIR, 'presentation', 'Presentasi_Akhir_Terintegrasi_Sistem_Cerdas_Telkom.pptx')
PREVIEW_DIR = os.path.join(BASE_DIR, 'presentation', 'previews_final')

RESULTS_DIR = os.path.join(BASE_DIR, 'results')
DATA_DIR = os.path.join(BASE_DIR, 'data')

IMG_SETUP = os.path.join(RESULTS_DIR, 'sample_setup_visual.png')
IMG_LOSS = os.path.join(RESULTS_DIR, 'grafik_loss_pelatihan_ann.png')
IMG_UNSEEN = os.path.join(RESULTS_DIR, 'grafik_evaluasi_unseen_lighting.png')
IMG_CHAR = os.path.join(RESULTS_DIR, 'karakterisasi_respon_pewarna.png')
IMG_MF = os.path.join(RESULTS_DIR, 'grafik_fungsi_keanggotaan_fuzzy.png')
IMG_CONV = os.path.join(RESULTS_DIR, 'grafik_konvergensi_closed_loop.png')
IMG_SWATCH = os.path.join(RESULTS_DIR, 'visual_color_matching_swatches.png')


def load_csv_rows(path):
    with open(path, 'r', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def generate_final_presentation():
    eval_ann = load_csv_rows(os.path.join(DATA_DIR, 'evaluasi_model_ann_mae.csv'))
    eval_unseen = load_csv_rows(os.path.join(DATA_DIR, 'evaluasi_unseen_lighting.csv'))
    sim_summary = load_csv_rows(os.path.join(DATA_DIR, 'ringkasan_evaluasi_kontrol.csv'))

    prs = pptx.Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    # Executive Engineering Color Palette (Telkom University)
    C_RED = RGBColor(176, 28, 46)        # #B01C2E
    C_DARK = RGBColor(15, 23, 42)        # #0F172A
    C_CHARCOAL = RGBColor(30, 41, 59)    # #1E293B
    C_MUTED = RGBColor(100, 116, 139)    # #64748B
    C_BG = RGBColor(248, 250, 252)       # #F8FAFC
    C_WHITE = RGBColor(255, 255, 255)
    C_SOFT = RGBColor(241, 245, 249)     # #F1F5F9
    C_BORDER = RGBColor(226, 232, 240)   # #E2E8F0
    C_GREEN = RGBColor(22, 163, 74)
    C_GREEN_BG = RGBColor(240, 253, 244)
    C_GOLD = RGBColor(202, 138, 4)
    C_GOLD_BG = RGBColor(254, 252, 232)
    C_RED_BG = RGBColor(254, 242, 242)
    C_BLUE = RGBColor(37, 99, 235)
    C_BLUE_BG = RGBColor(239, 246, 255)

    TOTAL_SLIDES = 12

    def set_bg(slide, color):
        fill = slide.background.fill
        fill.solid()
        fill.fore_color.rgb = color

    def add_card(slide, l, t, w, h, bg=C_WHITE, border=C_BORDER, lw=1.0):
        shp = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, l, t, w, h)
        shp.fill.solid()
        shp.fill.fore_color.rgb = bg
        if border:
            shp.line.color.rgb = border
            shp.line.width = Pt(lw)
        else:
            shp.line.fill.background()
        return shp

    def add_badge(slide, l, t, w, h, text, bg, fg):
        shp = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, l, t, w, h)
        shp.fill.solid()
        shp.fill.fore_color.rgb = bg
        shp.line.fill.background()
        tf = shp.text_frame
        tf.word_wrap = False
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        p = tf.paragraphs[0]
        p.text = text
        p.font.name = "Arial"
        p.font.size = Pt(9.5)
        p.font.bold = True
        p.font.color.rgb = fg
        p.alignment = PP_ALIGN.CENTER
        return shp

    def add_header(slide, title, chapter, badge):
        hb = slide.shapes.add_textbox(Inches(0.75), Inches(0.32), Inches(8.6), Inches(0.28))
        tf = hb.text_frame
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        p = tf.paragraphs[0]
        p.text = "TELKOM UNIVERSITY  |  FAKULTAS TEKNIK ELEKTRO — S1 TEKNIK FISIKA"
        p.font.name = "Arial"
        p.font.size = Pt(9.5)
        p.font.bold = True
        p.font.color.rgb = C_MUTED

        add_badge(slide, Inches(9.55), Inches(0.30), Inches(1.2), Inches(0.28), chapter, C_SOFT, C_CHARCOAL)
        add_badge(slide, Inches(10.85), Inches(0.30), Inches(1.75), Inches(0.28), badge, C_RED_BG, C_RED)

        tb = slide.shapes.add_textbox(Inches(0.75), Inches(0.65), Inches(11.85), Inches(0.5))
        tf = tb.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        p = tf.paragraphs[0]
        p.text = title
        p.font.name = "Arial"
        p.font.size = Pt(22)
        p.font.bold = True
        p.font.color.rgb = C_DARK

    def add_footer(slide, num):
        fb = slide.shapes.add_textbox(Inches(0.75), Inches(7.08), Inches(11.85), Inches(0.28))
        tf = fb.text_frame
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        p = tf.paragraphs[0]
        p.text = f"Tugas Besar Sistem Cerdas 2026  •  Laporan Akhir Terintegrasi (CPMK-2 & CPMK-3)  •  Dosen: CMI, DDW, AQR          Slide {num} / {TOTAL_SLIDES}"
        p.font.name = "Calibri"
        p.font.size = Pt(9.5)
        p.font.color.rgb = C_MUTED

    def add_bullets(slide, l, t, w, h, heading, items, accent=C_RED, body_size=11.0):
        tb = slide.shapes.add_textbox(l, t, w, h)
        tf = tb.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        p = tf.paragraphs[0]
        p.text = heading
        p.font.name = "Arial"
        p.font.size = Pt(15)
        p.font.bold = True
        p.font.color.rgb = C_DARK
        for h_txt, b_txt in items:
            p = tf.add_paragraph()
            p.space_before = Pt(6)
            r1 = p.add_run()
            r1.text = "• " + h_txt
            r1.font.name = "Calibri"
            r1.font.bold = True
            r1.font.size = Pt(body_size)
            r1.font.color.rgb = accent
            r2 = p.add_run()
            r2.text = b_txt
            r2.font.name = "Calibri"
            r2.font.size = Pt(body_size)
            r2.font.color.rgb = C_CHARCOAL

    def style_table_cell(cell, text, bg, fg, bold=False, size=10.5, align=PP_ALIGN.CENTER):
        cell.fill.solid()
        cell.fill.fore_color.rgb = bg
        p = cell.text_frame.paragraphs[0]
        p.text = str(text)
        p.font.name = "Arial"
        p.font.size = Pt(size)
        p.font.bold = bold
        p.font.color.rgb = fg
        p.alignment = align

    # =========================================================================
    # SLIDE 1: EXECUTIVE COVER
    # =========================================================================
    s1 = prs.slides.add_slide(blank)
    set_bg(s1, C_DARK)
    add_card(s1, Inches(0.65), Inches(0.6), Inches(12.03), Inches(6.3), bg=RGBColor(24, 33, 47), border=C_RED, lw=1.6)

    add_badge(s1, Inches(1.1), Inches(0.95), Inches(4.5), Inches(0.35), "TELKOM UNIVERSITY  |  FAKULTAS TEKNIK ELEKTRO", RGBColor(38, 50, 70), C_WHITE)
    add_badge(s1, Inches(5.75), Inches(0.95), Inches(2.2), Inches(0.35), "S1 TEKNIK FISIKA", RGBColor(38, 50, 70), C_GOLD)
    add_badge(s1, Inches(8.1), Inches(0.95), Inches(3.2), Inches(0.35), "PRESENTASI AKHIR TERINTEGRASI", C_RED_BG, C_RED)

    tb = s1.shapes.add_textbox(Inches(1.1), Inches(1.5), Inches(11.1), Inches(1.45))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = "Pengembangan Sistem Pengukuran dan Pencocokan Warna Berbasis Smartphone Menggunakan ANN dan Fuzzy Logic"
    p.font.name = "Arial"
    p.font.size = Pt(27)
    p.font.bold = True
    p.font.color.rgb = C_WHITE

    sub = s1.shapes.add_textbox(Inches(1.1), Inches(2.98), Inches(11.1), Inches(0.55))
    tf = sub.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = "Integrasi Koreksi Pencahayaan PyTorch MLP (CPMK-2) & Kontrol Pencampuran Pewarna Fuzzy Mamdani Closed-Loop (CPMK-3)"
    p.font.name = "Calibri"
    p.font.size = Pt(13.5)
    p.font.color.rgb = RGBColor(203, 213, 225)

    m2_row = eval_ann[2]
    metrics = [
        ("90 Citra", "30 Resep × 3 Cahaya (20/4/6 Split)", C_BLUE),
        (m2_row['Penurunan Error (%)'], f"Reduksi MAE ANN ({eval_ann[0]['Mean MAE']} → {m2_row['Mean MAE']})", C_GREEN),
        ("19 Aturan", "Fuzzy Mamdani 3-Input 3-Output", C_GOLD),
        ("6 Uji", "Closed-Loop (3 Target × 2 Cahaya)", C_RED),
    ]
    for i, (val, lbl, col) in enumerate(metrics):
        add_card(s1, Inches(1.1 + i * 2.82), Inches(3.7), Inches(2.65), Inches(1.0), bg=RGBColor(30, 41, 59), border=col, lw=1.1)
        bm = s1.shapes.add_textbox(Inches(1.25 + i * 2.82), Inches(3.8), Inches(2.35), Inches(0.8))
        tfm = bm.text_frame
        tfm.word_wrap = True
        p1 = tfm.paragraphs[0]
        p1.text = val
        p1.font.name = "Arial"
        p1.font.size = Pt(20)
        p1.font.bold = True
        p1.font.color.rgb = col
        p2 = tfm.add_paragraph()
        p2.text = lbl
        p2.font.name = "Calibri"
        p2.font.size = Pt(9.5)
        p2.font.color.rgb = RGBColor(203, 213, 225)

    add_card(s1, Inches(1.1), Inches(4.95), Inches(11.1), Inches(1.65), bg=RGBColor(20, 28, 42), border=RGBColor(51, 65, 85))
    ib = s1.shapes.add_textbox(Inches(1.3), Inches(5.05), Inches(10.7), Inches(1.45))
    tfi = ib.text_frame
    tfi.word_wrap = True
    meta_lines = [
        ("Mata Kuliah : Sistem Cerdas (Tugas Besar 2026 — CPMK-2 & CPMK-3)", C_GOLD, True),
        ("Anggota 1   : Rakensa Dwifa Noverdiastra (NIM: 101042330033) — Kelas TF-47-02", C_WHITE, False),
        ("Anggota 2–3 : [Nama Anggota 2 — NIM]  |  [Nama Anggota 3 — NIM]", RGBColor(203, 213, 225), False),
        ("Tim Dosen   : CMI, DDW, AQR  |  Program Studi S1 Teknik Fisika, Telkom University", RGBColor(148, 163, 184), False),
    ]
    for idx, (txt, col, is_b) in enumerate(meta_lines):
        p = tfi.paragraphs[0] if idx == 0 else tfi.add_paragraph()
        p.text = txt
        p.font.name = "Calibri"
        p.font.size = Pt(11.5)
        p.font.bold = is_b
        p.font.color.rgb = col
        if idx > 0:
            p.space_before = Pt(3)

    # =========================================================================
    # SLIDE 2: PROBLEM STATEMENT & INTEGRATED SYSTEM ARCHITECTURE
    # =========================================================================
    s2 = prs.slides.add_slide(blank)
    set_bg(s2, C_BG)
    add_header(s2, "Latar Belakang, Rumusan Masalah & Arsitektur Terintegrasi", "BAB I", "CPMK-2 & 3")
    add_footer(s2, 2)

    # Top Pipeline Flow (6 Blocks)
    add_card(s2, Inches(0.75), Inches(1.3), Inches(11.85), Inches(1.6), bg=C_WHITE)
    add_badge(s2, Inches(0.95), Inches(1.45), Inches(3.2), Inches(0.28), "SIKLUS CLOSED-LOOP TERINTEGRASI", C_BLUE_BG, C_BLUE)
    steps_flow = [
        ("1. Akuisisi", "Foto wadah + kartu\nabu-abu 18%", C_CHARCOAL),
        ("2. ROI Mean", "[Rs, Gs, Bs] &\n[Rref, Gref, Bref]", C_BLUE),
        ("3. PyTorch ANN", "Koreksi cahaya ->\n[Rc, Gc, Bc]", C_RED),
        ("4. Error RGB", "e = Target - Rc\nE_RGB <= 15.0", C_GOLD),
        ("5. Fuzzy Mamdani", "19 Aturan ->\ndM, dK, dB", C_GREEN),
        ("6. Aksi & Ulang", "Tetes, aduk 5 dtk,\nfoto ulang", C_CHARCOAL),
    ]
    for i, (st_t, st_d, col) in enumerate(steps_flow):
        x = Inches(0.95 + i * 1.92)
        add_card(s2, x, Inches(1.85), Inches(1.78), Inches(0.9), bg=C_SOFT, border=col, lw=1.2)
        tb_f = s2.shapes.add_textbox(x + Inches(0.08), Inches(1.92), Inches(1.62), Inches(0.76))
        tff = tb_f.text_frame
        tff.word_wrap = True
        p1 = tff.paragraphs[0]
        p1.text = st_t
        p1.font.name = "Arial"
        p1.font.size = Pt(10)
        p1.font.bold = True
        p1.font.color.rgb = col
        p1.alignment = PP_ALIGN.CENTER
        p2 = tff.add_paragraph()
        p2.text = st_d
        p2.font.name = "Calibri"
        p2.font.size = Pt(9)
        p2.font.color.rgb = C_CHARCOAL
        p2.alignment = PP_ALIGN.CENTER

    # Bottom Left & Right
    add_card(s2, Inches(0.75), Inches(3.1), Inches(5.8), Inches(3.75), bg=C_WHITE)
    add_badge(s2, Inches(0.95), Inches(3.28), Inches(2.5), Inches(0.28), "TANTANGAN REKAYASA", C_RED_BG, C_RED)
    add_bullets(s2, Inches(0.95), Inches(3.65), Inches(5.4), Inches(3.0), "Mengapa ANN + Fuzzy Diperlukan?", [
        ("Distorsi Iluminansi:", " Pembacaan RGB smartphone berubah drastis saat intensitas & suhu warna lampu berubah (E = I × R)."),
        ("Non-Linearitas Sensor & Optik:", " Koreksi linier sederhana tidak cukup menangkap interaksi sensor CMOS dan absorpsi larutan."),
        ("Sifat Subtraktif & Irreversible:", " Penambahan pewarna hanya menurunkan intensitas RGB dan tidak dapat dibatalkan bila berlebih."),
        ("Kebutuhan Umpan Balik:", " Kontroler Fuzzy butuh nilai RGB stabil (terkoreksi ANN) agar tidak salah memberi rekomendasi tetes."),
    ], accent=C_RED)

    add_card(s2, Inches(6.8), Inches(3.1), Inches(5.8), Inches(3.75), bg=C_WHITE)
    add_badge(s2, Inches(7.0), Inches(3.28), Inches(2.6), Inches(0.28), "6 RUMUSAN MASALAH TOR", C_GREEN_BG, C_GREEN)
    add_bullets(s2, Inches(7.0), Inches(3.65), Inches(5.4), Inches(3.0), "Cakupan Pemenuhan TOR 2026", [
        ("RM 1 (Dataset):", " Akuisisi 30 campuran × 3 pencahayaan + kartu abu-abu 18% secara konsisten."),
        ("RM 2–3 (ANN):", " Desain 2 arsitektur ANN & uji generalisasi pada campuran serta cahaya unseen."),
        ("RM 4 (Fuzzy):", " Karakterisasi pewarna M, K, B -> fungsi keanggotaan & 19 aturan Mamdani."),
        ("RM 5–6 (Integrasi & Limitasi):", " Evaluasi closed-loop (E_RGB <= 15) serta audit error pengukuran, model, dan overshoot."),
    ], accent=C_GREEN)

    # =========================================================================
    # SLIDE 3: DATASET & EXPERIMENT PROTOCOL
    # =========================================================================
    s3 = prs.slides.add_slide(blank)
    set_bg(s3, C_BG)
    add_header(s3, "Desain Eksperimen, Dataset 90 Citra & Zero-Leakage Split", "BAB II", "TAHAP I (ANN)")
    add_footer(s3, 3)

    add_card(s3, Inches(0.75), Inches(1.3), Inches(6.1), Inches(5.55), bg=C_WHITE)
    add_badge(s3, Inches(0.95), Inches(1.48), Inches(2.9), Inches(0.28), "STANDARISASI AKUISISI DATA", C_BLUE_BG, C_BLUE)
    add_bullets(s3, Inches(0.95), Inches(1.85), Inches(5.7), Inches(4.8), "Protokol Pengukuran & Pembagian Data", [
        ("30 Resep Campuran:", " 6 primer (M1, M5, K1, K5, B1, B5), 15 biner (M+K, K+B, M+B), 9 tersier (M+K+B) dalam 100 ml air bersih."),
        ("Penakaran Tetes:", " Botol tetes tegak 90° (~0.05 ml/tetes), pengadukan homogen 5 detik tanpa gelembung."),
        ("Kamera Pro Mode Terkunci:", " ISO 400, White Balance 5500K, Shutter 1/8s, Manual Focus, Auto-HDR/AI nonaktif."),
        ("3 Kondisi Pencahayaan (90 Citra):", " Terang (Acuan 5500K), Tengah (hangat), dan Redup (~40% fluks cahaya)."),
        ("ROI Spasial Statis:", " Sampel Y=[430:510], X=[600:680] (6.400 px); Kartu 18% Y=[450:550], X=[200:300] (10.000 px)."),
        ("Zero-Leakage Group Split 20/4/6:", " 20 campuran Train (60), 4 campuran Validation (12), 6 campuran Unseen Test (18) — tanpa kebocoran campuran."),
    ], accent=C_BLUE, body_size=10.8)

    add_card(s3, Inches(7.1), Inches(1.3), Inches(5.5), Inches(3.2), bg=C_WHITE)
    if os.path.exists(IMG_SETUP):
        s3.shapes.add_picture(IMG_SETUP, Inches(7.25), Inches(1.42), width=Inches(5.2), height=Inches(2.95))

    add_card(s3, Inches(7.1), Inches(4.68), Inches(5.5), Inches(2.17), bg=C_GOLD_BG, border=C_GOLD)
    add_bullets(s3, Inches(7.3), Inches(4.82), Inches(5.1), Inches(1.9), "Daftar 6 Campuran Uji (Unseen Test)", [
        ("Primer & Biner:", " B5, M3 K3, K2 B4, M2 B4."),
        ("Tersier:", " M1 K1 B3 & M4 K2 B1."),
        ("Validasi (4 Campuran):", " K5, M2 K4, K3 B3, M2 K2 B2 (dipakai khusus memantau overfitting & memilih best epoch)."),
    ], accent=C_GOLD, body_size=10.5)

    # =========================================================================
    # SLIDE 4: ANN ARCHITECTURE & TRAINING CURVES
    # =========================================================================
    s4 = prs.slides.add_slide(blank)
    set_bg(s4, C_BG)
    add_header(s4, "Pemodelan PyTorch ANN & Analisis Kurva Validasi", "BAB III", "CPMK-2")
    add_footer(s4, 4)

    add_card(s4, Inches(0.75), Inches(1.3), Inches(7.45), Inches(4.2), bg=C_WHITE)
    if os.path.exists(IMG_LOSS):
        s4.shapes.add_picture(IMG_LOSS, Inches(0.85), Inches(1.42), width=Inches(7.25), height=Inches(3.95))

    add_card(s4, Inches(8.4), Inches(1.3), Inches(4.2), Inches(5.55), bg=C_WHITE)
    add_badge(s4, Inches(8.6), Inches(1.48), Inches(2.4), Inches(0.28), "DESAIN & OVERFITTING", C_RED_BG, C_RED)
    add_bullets(s4, Inches(8.6), Inches(1.85), Inches(3.8), Inches(4.8), "Komparasi 2 Konfigurasi ANN", [
        ("Normalisasi:", " Input 6 fitur & target 3 kanal dibagi 255.0 ke rentang [0, 1]."),
        ("Model 1 (Baseline):", " 6 -> 16 -> 3 (ReLU, 163 parameter). Val MAE 14.08, Test MAE 11.18."),
        ("Model 2 (Champion):", " 6 -> 32 -> 16 -> 3 (ReLU, 803 parameter). Val MAE 10.73, Test MAE 10.67."),
        ("Best Val Checkpoint:", " Model 2 mencapai Validation MSE minimum (0.00283) di epoch 1267, mencegah mild overfitting di akhir pelatihan."),
        ("Optimizer & Loss:", " Adam (lr=0.005), MSE Loss, seed=42 untuk keterulangan penuh."),
    ], accent=C_RED, body_size=10.5)

    add_card(s4, Inches(0.75), Inches(5.68), Inches(7.45), Inches(1.17), bg=C_GREEN_BG, border=C_GREEN)
    add_bullets(s4, Inches(0.95), Inches(5.78), Inches(7.05), Inches(0.98), "Formulasi Matematis (TOR Bagian 6)", [
        ("Pemetaan Non-Linier:", " [Rc, Gc, Bc] = f_ANN(Rs, Gs, Bs, Rref, Gref, Bref). Vektor referensi abu-abu 18% membantu ANN membedakan cairan pekat dari lampu redup."),
    ], accent=C_GREEN, body_size=10.5)

    # =========================================================================
    # SLIDE 5: ANN BENCHMARK MAE & UNSEEN LIGHTING
    # =========================================================================
    s5 = prs.slides.add_slide(blank)
    set_bg(s5, C_BG)
    add_header(s5, "Validasi Kinerja ANN: Benchmark MAE & Pencahayaan Unseen", "BAB III", "CPMK-2")
    add_footer(s5, 5)

    # Top Table: Benchmark MAE
    tbl_shp = s5.shapes.add_table(4, 7, Inches(0.75), Inches(1.3), Inches(11.85), Inches(1.9))
    tbl = tbl_shp.table
    headers = ["Konfigurasi Model", "Best Ep", "Val MAE", "MAE R", "MAE G", "MAE B", "Mean MAE (Reduksi)"]
    for ci, h in enumerate(headers):
        style_table_cell(tbl.cell(0, ci), h, C_DARK, C_WHITE, bold=True, size=10.5)
    for ri, row in enumerate(eval_ann):
        is_champ = ri == 2
        bg = RGBColor(254, 245, 246) if is_champ else (C_WHITE if ri % 2 == 0 else C_SOFT)
        vals = [
            row['Konfigurasi'], row['Best Epoch'], row['Val MAE'],
            row['MAE R'], row['MAE G'], row['MAE B'],
            f"{row['Mean MAE']} ({row['Penurunan Error (%)']})",
        ]
        for ci, v in enumerate(vals):
            style_table_cell(
                tbl.cell(ri + 1, ci), v, bg,
                C_RED if (is_champ and ci == 6) else C_CHARCOAL,
                bold=(is_champ or ci == 0), size=10.5,
                align=(PP_ALIGN.LEFT if ci == 0 else PP_ALIGN.CENTER),
            )

    # Bottom Left: Unseen Lighting Plot
    add_card(s5, Inches(0.75), Inches(3.4), Inches(6.5), Inches(3.45), bg=C_WHITE)
    if os.path.exists(IMG_UNSEEN):
        s5.shapes.add_picture(IMG_UNSEEN, Inches(0.85), Inches(3.48), width=Inches(6.3), height=Inches(3.28))

    # Bottom Right: Unseen Lighting & Residual Analysis
    add_card(s5, Inches(7.45), Inches(3.4), Inches(5.15), Inches(3.45), bg=C_WHITE)
    add_badge(s5, Inches(7.65), Inches(3.55), Inches(3.1), Inches(0.28), "UJI UNSEEN LIGHTING & RESIDU", C_BLUE_BG, C_BLUE)
    u0, u1 = eval_unseen[0], eval_unseen[1]
    add_bullets(s5, Inches(7.65), Inches(3.9), Inches(4.75), Inches(2.8), "Generalisasi Cahaya Baru (TOR §8)", [
        ("Interpolasi (Leave-Out Tengah):", f" Dilatih di Terang+Redup -> uji cahaya Tengah unseen: MAE {u0['MAE_Sebelum_Unseen6']} -> {u0['MAE_Sesudah_Unseen6']} (-{u0['Reduksi_Unseen6_Pct']}%)."),
        ("Ekstrapolasi (Leave-Out Redup):", f" Dilatih di Terang+Tengah -> uji cahaya Redup unseen: MAE {u1['MAE_Sebelum_Unseen6']} -> {u1['MAE_Sesudah_Unseen6']} (-{u1['Reduksi_Unseen6_Pct']}%)."),
        ("Kasus Memburuk (Wajib TOR §11):", " Pada 6/18 sampel kondisi acuan Terang (error awal 0.00), koreksi ANN memunculkan residu aproksimasi 2.57–27.72 (maks di M2 B4)."),
    ], accent=C_BLUE, body_size=10.3)

    # =========================================================================
    # SLIDE 6: DYE CHARACTERIZATION & DATA QUALITY AUDIT
    # =========================================================================
    s6 = prs.slides.add_slide(blank)
    set_bg(s6, C_BG)
    add_header(s6, "Karakterisasi Pencampuran Pewarna & Audit Kualitas Data", "BAB IV", "TAHAP II")
    add_footer(s6, 6)

    add_card(s6, Inches(0.75), Inches(1.3), Inches(7.0), Inches(5.55), bg=C_WHITE)
    if os.path.exists(IMG_CHAR):
        s6.shapes.add_picture(IMG_CHAR, Inches(0.85), Inches(1.42), width=Inches(6.8), height=Inches(5.3))

    add_card(s6, Inches(7.95), Inches(1.3), Inches(4.65), Inches(5.55), bg=C_WHITE)
    add_badge(s6, Inches(8.15), Inches(1.48), Inches(3.0), Inches(0.28), "ABSORPSI SUBTRAKTIF & AUDIT", C_GOLD_BG, C_GOLD)
    add_bullets(s6, Inches(8.15), Inches(1.85), Inches(4.25), Inches(4.85), "Temuan Fisika & Transparansi Data", [
        ("Merah (M1 -> M5):", " Menyerap Hijau paling kuat (-8.07/tetes) diikuti R (-3.79) & B (-1.61)."),
        ("Kuning (K1 -> K5):", " Menyerap Biru sangat tajam hingga jenuh (12.01 -> 0.29), R & G stabil tinggi."),
        ("Biru (B1 -> B5):", " Menyerap Merah drastis sejak tetes pertama (~78), lalu menekan G (-8.45/tetes) & B (-13.28/tetes)."),
        ("Regresi Subset Bersih (n=16):", " dM -> G (-16.17/tetes), dB -> R (-14.50/tetes), dK -> B (-8.00/tetes)."),
        ("Audit Anomali ROI (Jujur TOR §14):", " 14 sampel biner/tersier punya RGB sampel mirip kartu referensi (indikasi geser ROI) + 1 anomali M1 K4 B2 Redup > Tengah. Basis aturan Fuzzy tetap diturunkan dari fisika subtraktif terverifikasi."),
    ], accent=C_GOLD, body_size=10.3)

    # =========================================================================
    # SLIDE 7: FUZZY LOGIC CONTROLLER DESIGN (MEMBERSHIP FUNCTIONS)
    # =========================================================================
    s7 = prs.slides.add_slide(blank)
    set_bg(s7, C_BG)
    add_header(s7, "Perancangan Kontroler Fuzzy Mamdani 3-Input 3-Output", "BAB IV", "CPMK-3")
    add_footer(s7, 7)

    add_card(s7, Inches(0.75), Inches(1.3), Inches(7.6), Inches(5.55), bg=C_WHITE)
    if os.path.exists(IMG_MF):
        s7.shapes.add_picture(IMG_MF, Inches(0.85), Inches(1.42), width=Inches(7.4), height=Inches(5.3))

    add_card(s7, Inches(8.55), Inches(1.3), Inches(4.05), Inches(5.55), bg=C_WHITE)
    add_badge(s7, Inches(8.75), Inches(1.48), Inches(2.6), Inches(0.28), "SPESIFIKASI MAMDANI", C_GREEN_BG, C_GREEN)
    add_bullets(s7, Inches(8.75), Inches(1.85), Inches(3.65), Inches(4.85), "Alasan Desain Variabel Fuzzy", [
        ("3 Masukan Error ([-255, 255]):", " eR=Rt-Rc, eG=Gt-Gc, eB=Bt-Bc. Rentang penuh mencegah saturasi clipping saat mulai dari air bening."),
        ("5 Himpunan Input:", " VLN (sangat negatif), LN (negatif besar), SN (negatif kecil), Z (nol/target), P (positif/terlalu pekat)."),
        ("3 Keluaran Tetes ([0, 5]):", " dM, dK, dB dengan himpunan Z (0), S (~1), M (~2–3), L (~4–5 tetes)."),
        ("Inferensi & Defuzzifikasi:", " Mamdani (MIN-MAX) dengan Centroid, dibulatkan ke tetes diskrit (~0.05 ml/tetes)."),
        ("Kendala Kontrol (TOR §7.7):", " Maks 5 tetes/warna/langkah, maks 25 tetes total (1.25 ml), maks 6 langkah."),
    ], accent=C_GREEN, body_size=10.3)

    # =========================================================================
    # SLIDE 8: MAMDANI RULE BASE & ACTIVE RULE TRACKING
    # =========================================================================
    s8 = prs.slides.add_slide(blank)
    set_bg(s8, C_BG)
    add_header(s8, "Basis Aturan Mamdani (19 Aturan) & Proteksi Cross-Channel", "BAB IV", "CPMK-3")
    add_footer(s8, 8)

    tbl8 = s8.shapes.add_table(7, 4, Inches(0.75), Inches(1.3), Inches(11.85), Inches(3.75)).table
    h8 = ["Kelompok Aturan", "Kondisi Antecedent (IF)", "Konsekuen (THEN)", "Alasan Fisika Subtraktif"]
    for ci, h in enumerate(h8):
        style_table_cell(tbl8.cell(0, ci), h, C_DARK, C_WHITE, bold=True, size=10.5)

    r8_data = [
        ["R1 – R4 (Merah dM)", "eG = VLN/LN/SN & ~eB = P (ditahan jika eR=VLN)", "dM = L / M / S", "Merah dominan menyerap Hijau; ditahan saat Biru juga bekerja keras"],
        ["R5 – R6 (Stop dM)", "eG = Z|P atau eB = P atau (eR=VLN & eG=LN|SN)", "dM = Z (0 tetes)", "Mencegah overshoot gelap pada kanal G & B"],
        ["R7 – R10 (Kuning dK)", "eB = VLN/LN/SN (ditahan jika eG = VLN/LN)", "dK = L / M / S", "Kuning menyerap Biru tajam tanpa mengubah R & G"],
        ["R11 – R12 (Stop dK)", "eB = Z|P atau ((eG=VLN|LN) & (eB=LN|SN))", "dK = Z (0 tetes)", "Melindungi target Ungu dari kontaminasi Kuning"],
        ["R13 – R16 (Biru dB)", "eR = VLN/LN/SN & ~eG = P", "dB = L / M / S", "Biru dominan menyerap Merah (dan sekunder Hijau)"],
        ["R17 – R19 (Stop dB/All)", "eR = Z|P | eG = P | (eR=SN & eB=VLN|LN) | All Z|P", "dB = Z / All = Z", "Melindungi target Oranye dari kontaminasi Biru & henti saat on-target"],
    ]
    for ri, row in enumerate(r8_data):
        bg = C_WHITE if ri % 2 == 0 else C_SOFT
        for ci, v in enumerate(row):
            style_table_cell(tbl8.cell(ri + 1, ci), v, bg, C_CHARCOAL, bold=(ci == 0), size=9.8, align=PP_ALIGN.LEFT)

    add_card(s8, Inches(0.75), Inches(5.25), Inches(11.85), Inches(1.6), bg=C_BLUE_BG, border=C_BLUE)
    add_bullets(s8, Inches(0.95), Inches(5.36), Inches(11.45), Inches(1.4), "Transparansi Inferensi: Pelacakan Aturan Aktif (TOR Bagian 11)", [
        ("Contoh Step 1 Target Oranye:", " Error (-30, -105, -205) mengaktifkan R18 (0.71, blokir Biru -> dB=0), R7 (0.67 -> dK=L), R2 (0.40 -> dM=M) sehingga keluar M=3, K=3, B=0 tanpa mengotori warna oranye."),
        ("Pelaporan Otomatis:", " Setiap langkah di log CSV menyimpan 3 aturan dengan derajat penyalaan (firing strength) tertinggi untuk audit & ujian lisan individu."),
    ], accent=C_BLUE, body_size=10.5)

    # =========================================================================
    # SLIDE 9: INTEGRATED CLOSED-LOOP EVALUATION (6 TRIALS)
    # =========================================================================
    s9 = prs.slides.add_slide(blank)
    set_bg(s9, C_BG)
    add_header(s9, "Hasil Evaluasi Closed-Loop (3 Target × 2 Skenario Pencahayaan)", "BAB V", "INTEGRASI")
    add_footer(s9, 9)

    add_card(s9, Inches(0.75), Inches(1.28), Inches(11.85), Inches(3.05), bg=C_WHITE)
    if os.path.exists(IMG_CONV):
        s9.shapes.add_picture(IMG_CONV, Inches(0.95), Inches(1.34), width=Inches(11.45), height=Inches(2.92))

    # Summary Table of 6 trials
    tbl9 = s9.shapes.add_table(7, 8, Inches(0.75), Inches(4.48), Inches(11.85), Inches(2.4)).table
    h9 = ["Target Warna", "Percobaan", "E Awal", "E Akhir", "Reduksi", "Langkah", "Tetes (M,K,B) / Vol", "Toleransi <=15"]
    for ci, h in enumerate(h9):
        style_table_cell(tbl9.cell(0, ci), h, C_DARK, C_WHITE, bold=True, size=9.5)
    for ri, r in enumerate(sim_summary):
        is_ok = r['Toleransi_Tercapai'] == 'Ya'
        bg = C_GREEN_BG if is_ok else (C_WHITE if ri % 2 == 0 else C_SOFT)
        short_t = r['Target'].split(':')[1].strip()
        vals = [
            short_t,
            r['Lighting'],
            r['E_Init'],
            r['E_Final'],
            f"{r['Reduction_Pct']}%",
            r['Steps'],
            f"({r['Tot_M']},{r['Tot_K']},{r['Tot_B']}) / {r['Tot_Vol_ml']} ml",
            "TERCAPAI" if is_ok else "Berhenti Aman",
        ]
        for ci, v in enumerate(vals):
            fg = C_GREEN if (ci == 7 and is_ok) else (C_GOLD if ci == 7 else C_CHARCOAL)
            style_table_cell(tbl9.cell(ri + 1, ci), v, bg, fg, bold=(ci in [0, 3, 7]), size=9.5, align=(PP_ALIGN.LEFT if ci == 0 else PP_ALIGN.CENTER))

    # =========================================================================
    # SLIDE 10: VISUAL SWATCHES & SUCCESS/FAILURE ANALYSIS
    # =========================================================================
    s10 = prs.slides.add_slide(blank)
    set_bg(s10, C_BG)
    add_header(s10, "Validasi Visual Swatch & Analisis Keberhasilan vs Kegagalan", "BAB V", "ANALISIS")
    add_footer(s10, 10)

    add_card(s10, Inches(0.75), Inches(1.28), Inches(7.7), Inches(5.6), bg=C_WHITE)
    if os.path.exists(IMG_SWATCH):
        s10.shapes.add_picture(IMG_SWATCH, Inches(0.85), Inches(1.38), width=Inches(7.5), height=Inches(5.4))

    add_card(s10, Inches(8.65), Inches(1.28), Inches(3.95), Inches(5.6), bg=C_WHITE)
    add_badge(s10, Inches(8.85), Inches(1.45), Inches(2.9), Inches(0.28), "DIAGNOSIS KINERJA KONTROL", C_RED_BG, C_RED)
    add_bullets(s10, Inches(8.85), Inches(1.82), Inches(3.55), Inches(4.9), "Mengapa Berhasil / Belum Tercapai?", [
        ("Sukses Target 1 (Oranye):", " Kedua uji (Tengah & Redup) konvergen <=15.0 dalam 3 langkah (E=14.89 & 14.65; reduksi >82%) karena aturan R18 memblokir kontaminasi Biru."),
        ("Target 2 (Hijau, E=23.2–25.3):", " Reduksi >74%. Penambahan M=2 di Step 1 membuat kanal G sedikit overshoot (+22.6 s.d. +26.5), lalu aturan R17 otomatis menghentikan tetes agar tidak makin gelap."),
        ("Target 3 (Ungu, E=32.0–32.8):", " Reduksi >65%. Penambahan K=2 di Step 1 menyerap kanal B kuat (k=0.25) dan tidak bisa dibalik (irreversible), menggeser ungu ke kecokelatan."),
        ("Peran Kritis ANN:", " Hasil uji Cahaya Tengah & Redup hampir identik — membuktikan koreksi ANN membuat kontroler invarian terhadap iluminasi."),
    ], accent=C_RED, body_size=10.0)

    # =========================================================================
    # SLIDE 11: LIMITATIONS, RECOMMENDATIONS & AI ETHICS
    # =========================================================================
    s11 = prs.slides.add_slide(blank)
    set_bg(s11, C_BG)
    add_header(s11, "Keterbatasan Sistem, Rekomendasi & Transparansi Etika", "BAB VI", "TOR §4.6 & §14")
    add_footer(s11, 11)

    add_card(s11, Inches(0.75), Inches(1.3), Inches(5.8), Inches(5.55), bg=C_WHITE)
    add_badge(s11, Inches(0.95), Inches(1.48), Inches(2.8), Inches(0.28), "KETERBATASAN & PERBAIKAN", C_RED_BG, C_RED)
    add_bullets(s11, Inches(0.95), Inches(1.85), Inches(5.4), Inches(4.8), "Akar Keterbatasan & Arah Pengembangan", [
        ("Kesalahan Pengukuran:", " 14 sampel biner/tersier terindikasi pergeseran ROI/pantulan latar. Perbaikan: pakai penanda fisik (jig wadah) & deteksi kontur ROI otomatis."),
        ("Kesalahan Model ANN:", " Aproksimasi global menimbulkan residu 2.6–27.7 pada kondisi acuan Terang. Perbaikan: tambah dataset (>150 citra) & gunakan residual learning (y = x + f(x))."),
        ("Irreversibilitas Pewarna:", " Tetes salah pada langkah awal tak dapat ditarik kembali. Perbaikan: kendali bertahap konservatif (penetesan dominan dulu, koreksi halus belakangan) & penambahan air pelarut terkontrol."),
        ("Status Simulasi vs Lab Fisik:", " 6 percobaan evaluasi dilakukan pada simulator absorpsi optik Bouguer-Lambert; mode CLI interaktif ber-auto-log siap digunakan untuk validasi lab fisik."),
    ], accent=C_RED, body_size=10.4)

    add_card(s11, Inches(6.8), Inches(1.3), Inches(5.8), Inches(5.55), bg=C_WHITE)
    add_badge(s11, Inches(7.0), Inches(1.48), Inches(3.2), Inches(0.28), "KESELAMATAN & ETIKA (TOR §14)", C_BLUE_BG, C_BLUE)
    add_bullets(s11, Inches(7.0), Inches(1.85), Inches(5.4), Inches(4.8), "Kepatuhan Integritas Akademik", [
        ("Anti-Rekayasa Data:", " Seluruh data 90 citra, 14 anomali ROI, 6 kasus residu Terang, dan 4 uji yang belum mencapai E_RGB <= 15 dilaporkan apa adanya."),
        ("Keselamatan Lab:", " Larutan pewarna diberi label non-konsumsi, jauh dari perangkat listrik, limbah dibuang sesuai ketentuan lab."),
        ("Pustaka Sumber Terbuka:", " PyTorch, NumPy, SciPy, scikit-fuzzy, OpenCV, Matplotlib, python-pptx, python-docx."),
        ("Pengungkapan Penggunaan AI Generatif:", " AI generatif digunakan sebagai asisten penyusunan struktur kode Python, debugging skrip visualisasi, dan penyuntingan struktur dokumentasi. Desain eksperimen, akuisisi foto, verifikasi fisis, serta pertanggungjawaban hasil sepenuhnya dilakukan mahasiswa."),
    ], accent=C_BLUE, body_size=10.4)

    # =========================================================================
    # SLIDE 12: CONCLUSION, ROLE DIVISION & DEMO READINESS
    # =========================================================================
    s12 = prs.slides.add_slide(blank)
    set_bg(s12, C_DARK)
    add_card(s12, Inches(0.65), Inches(0.6), Inches(12.03), Inches(6.3), bg=RGBColor(24, 33, 47), border=C_RED, lw=1.6)

    add_badge(s12, Inches(1.05), Inches(0.95), Inches(2.9), Inches(0.32), "BAB VI: KESIMPULAN AKHIR", C_SOFT, C_CHARCOAL)
    add_badge(s12, Inches(4.1), Inches(0.95), Inches(3.2), Inches(0.32), "CPMK-2 & CPMK-3 TERINTEGRASI", C_GREEN_BG, C_GREEN)

    tb12 = s12.shapes.add_textbox(Inches(1.05), Inches(1.4), Inches(11.2), Inches(0.65))
    tf12 = tb12.text_frame
    tf12.word_wrap = True
    p = tf12.paragraphs[0]
    p.text = "Sistem Koreksi Warna ANN & Kontrol Fuzzy Mamdani Siap Didemonstrasikan"
    p.font.name = "Arial"
    p.font.size = Pt(22)
    p.font.bold = True
    p.font.color.rgb = C_WHITE

    # Left Card: Key Achievements
    add_card(s12, Inches(1.05), Inches(2.2), Inches(5.45), Inches(4.3), bg=RGBColor(30, 41, 59), border=RGBColor(71, 85, 105))
    add_badge(s12, Inches(1.25), Inches(2.4), Inches(2.6), Inches(0.28), "CAPAIAN KUNCI PROYEK", C_BLUE_BG, C_BLUE)
    tb_l = s12.shapes.add_textbox(Inches(1.25), Inches(2.8), Inches(5.05), Inches(3.5))
    tfl = tb_l.text_frame
    tfl.word_wrap = True
    conc_items = [
        "CPMK-2 (ANN): Model 2 (6-32-16-3) menurunkan MAE data uji unseen sebesar 68.3% (33.64 -> 10.67) dan tetap akurat pada cahaya unseen (-68.1% s.d. -77.1%).",
        "CPMK-3 (Fuzzy): 19 aturan Mamdani dengan centroid & proteksi cross-channel berhasil mengonvergensikan Target Oranye (E <= 15.0) dalam 3 langkah pada 2 kondisi cahaya.",
        "Integrasi & Reproducibility: Seluruh pipeline kode, bobot .pt, log CSV, grafik, laporan DOCX/PDF/MD, dan mode CLI interaktif siap direproduksi penuh.",
    ]
    for idx, txt in enumerate(conc_items):
        p = tfl.paragraphs[0] if idx == 0 else tfl.add_paragraph()
        p.text = "✓  " + txt
        p.font.name = "Calibri"
        p.font.size = Pt(11.5)
        p.font.color.rgb = RGBColor(226, 232, 240)
        if idx > 0:
            p.space_before = Pt(10)

    # Right Card: Team Roles & CLI Demo
    add_card(s12, Inches(6.75), Inches(2.2), Inches(5.45), Inches(4.3), bg=RGBColor(30, 41, 59), border=C_RED, lw=1.2)
    add_badge(s12, Inches(6.95), Inches(2.4), Inches(3.2), Inches(0.28), "PEMBAGIAN PERAN & DEMO CLI", C_GOLD_BG, C_GOLD)
    tb_r = s12.shapes.add_textbox(Inches(6.95), Inches(2.8), Inches(5.05), Inches(3.5))
    tfr = tb_r.text_frame
    tfr.word_wrap = True
    role_items = [
        "Peran 1 (Eksperimen & Data): Persiapan 30 larutan, akuisisi 90 citra Pro Mode, ekstraksi ROI & audit kualitas data.",
        "Peran 2 (Pemodelan ANN): Preprocessing, group split 20/4/6, pelatihan Model 1 & 2, uji unseen lighting.",
        "Peran 3 (Kontrol & Integrasi): Karakterisasi pewarna, desain 19 aturan Mamdani, engine closed-loop & pelaporan.",
        "Perintah Demo Cepat:\n  • python src/train_ann.py\n  • python src/closed_loop_controller.py --mode simulate\n  • python src/closed_loop_controller.py --mode interactive",
    ]
    for idx, txt in enumerate(role_items):
        p = tfr.paragraphs[0] if idx == 0 else tfr.add_paragraph()
        p.text = "→  " + txt
        p.font.name = "Calibri"
        p.font.size = Pt(11)
        p.font.color.rgb = C_GOLD if idx == 3 else C_WHITE
        if idx > 0:
            p.space_before = Pt(9)

    prs.save(OUTPUT_DECK)
    print(f"Final Integrated Presentation saved to: {OUTPUT_DECK}")


def export_previews_via_com():
    try:
        import win32com.client
        os.makedirs(PREVIEW_DIR, exist_ok=True)
        ppt = win32com.client.Dispatch("PowerPoint.Application")
        pres = ppt.Presentations.Open(os.path.abspath(OUTPUT_DECK), WithWindow=False)
        for i in range(1, pres.Slides.Count + 1):
            slide = pres.Slides(i)
            slide.SlideShowTransition.EntryEffect = 770 if i in [1, pres.Slides.Count] else 3896
            slide.SlideShowTransition.Duration = 0.65
            out_png = os.path.abspath(os.path.join(PREVIEW_DIR, f"slide_{i:02d}.png"))
            slide.Export(out_png, "PNG", 1920, 1080)
        pres.Save()
        pres.Close()
        print(f"Exported slide previews and transitions to: {PREVIEW_DIR}")
    except Exception as exc:
        print(f"Skipping PowerPoint COM transitions/preview export: {exc}")


if __name__ == '__main__':
    generate_final_presentation()
    export_previews_via_com()
