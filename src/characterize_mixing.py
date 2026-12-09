import csv
import os
import re
import numpy as np
import matplotlib.pyplot as plt

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
DATASET_PATH = os.path.join(BASE_DIR, 'data', 'dataset_sistem_cerdas_90.csv')
CHAR_PLOT_PATH = os.path.join(BASE_DIR, 'results', 'karakterisasi_respon_pewarna.png')
CHAR_REPORT_PATH = os.path.join(BASE_DIR, 'docs', 'laporan_karakterisasi_pewarna.txt')
CHAR_CSV_PATH = os.path.join(BASE_DIR, 'data', 'karakterisasi_pewarna.csv')


def parse_drops(mixture_name):
    """Parse drop counts from mixture label such as 'M1 K1 B3', 'M5', or 'K2 B4'."""
    m_drops, k_drops, b_drops = 0, 0, 0
    for part in mixture_name.strip().split():
        if m := re.match(r'^M(\d+)$', part):
            m_drops = int(m.group(1))
        elif k := re.match(r'^K(\d+)$', part):
            k_drops = int(k.group(1))
        elif b := re.match(r'^B(\d+)$', part):
            b_drops = int(b.group(1))
    return m_drops, k_drops, b_drops


def fit_linear_gradients(recipe_subset):
    X, y_r, y_g, y_b = [], [], [], []
    for val in recipe_subset.values():
        X.append([val['dM'], val['dK'], val['dB'], 1.0])
        y_r.append(val['R'])
        y_g.append(val['G'])
        y_b.append(val['B'])
    X = np.array(X, dtype=float)
    w_r, _, _, _ = np.linalg.lstsq(X, np.array(y_r), rcond=None)
    w_g, _, _, _ = np.linalg.lstsq(X, np.array(y_g), rcond=None)
    w_b, _, _, _ = np.linalg.lstsq(X, np.array(y_b), rcond=None)
    return w_r, w_g, w_b


def main():
    recipes = {}
    lighting_rows = {}
    with open(DATASET_PATH, 'r', encoding='utf-8') as f:
        for row in csv.DictReader(f):
            m = row['mixture']
            cond = row['condition']
            lighting_rows.setdefault(m, {})[cond] = {
                'Rs': float(row['Rs']),
                'Gs': float(row['Gs']),
                'Bs': float(row['Bs']),
                'Rref': float(row['Rref']),
                'Gref': float(row['Gref']),
                'Bref': float(row['Bref']),
            }
            if cond == 'Terang':
                dM, dK, dB = parse_drops(m)
                recipes[m] = {
                    'dM': dM,
                    'dK': dK,
                    'dB': dB,
                    'total_drops': dM + dK + dB,
                    'R': float(row['Rt']),
                    'G': float(row['Gt']),
                    'B': float(row['Bt']),
                    'Rref': float(row['Rref']),
                    'Gref': float(row['Gref']),
                    'Bref': float(row['Bref']),
                }

    # Audit data quality: detect potential ROI shift / background bleed anomalies
    # Criterion: high dye total (>=3 drops) yet sample RGB stays nearly identical to neutral gray reference card
    roi_anomalies = []
    lighting_anomalies = []
    clean_recipes = {}

    for m, val in sorted(recipes.items()):
        diff_ref = np.mean([
            abs(val['R'] - val['Rref']),
            abs(val['G'] - val['Gref']),
            abs(val['B'] - val['Bref']),
        ])
        is_roi_suspect = (val['total_drops'] >= 3 and diff_ref < 22.0 and val['B'] > 120.0)
        if is_roi_suspect:
            roi_anomalies.append((m, val, diff_ref))
        else:
            clean_recipes[m] = val

        # Check monotonic brightness across Terang >= Tengah >= Redup
        lmap = lighting_rows[m]
        if lmap['Redup']['Rs'] > lmap['Tengah']['Rs'] or lmap['Redup']['Gs'] > lmap['Tengah']['Gs']:
            lighting_anomalies.append((m, lmap))

    # Pure primary dye slopes (1 drop -> 5 drops, strictly measured values)
    def primary_delta(p1, p5):
        r1, g1, b1 = recipes[p1]['R'], recipes[p1]['G'], recipes[p1]['B']
        r5, g5, b5 = recipes[p5]['R'], recipes[p5]['G'], recipes[p5]['B']
        return (r5 - r1) / 4.0, (g5 - g1) / 4.0, (b5 - b1) / 4.0

    dm_r, dm_g, dm_b = primary_delta('M1', 'M5')
    dk_r, dk_g, dk_b = primary_delta('K1', 'K5')
    db_r, db_g, db_b = primary_delta('B1', 'B5')

    # Linear regression on all 30 mixtures vs optically clean subset
    wR_all, wG_all, wB_all = fit_linear_gradients(recipes)
    wR_cln, wG_cln, wB_cln = fit_linear_gradients(clean_recipes)

    # Save structured characterization summary CSV
    with open(CHAR_CSV_PATH, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['Metode', 'Pewarna', 'dR_per_tetes', 'dG_per_tetes', 'dB_per_tetes', 'Catatan'])
        w.writerow(['Primer Murni (M1->M5)', 'Merah (M)', f'{dm_r:+.2f}', f'{dm_g:+.2f}', f'{dm_b:+.2f}', 'Menyerap G paling kuat (-8.08/tetes) & B'])
        w.writerow(['Primer Murni (K1->K5)', 'Kuning (K)', f'{dk_r:+.2f}', f'{dk_g:+.2f}', f'{dk_b:+.2f}', 'Menyerap B hingga mendekati nol (12.01 -> 0.29)'])
        w.writerow(['Primer Murni (B1->B5)', 'Biru (B)', f'{db_r:+.2f}', f'{db_g:+.2f}', f'{db_b:+.2f}', 'R sudah terserap kuat sejak B1 (~78), G & B turun tajam'])
        w.writerow([f'Regresi Subset Bersih (n={len(clean_recipes)})', 'Merah (M)', f'{wR_cln[0]:+.2f}', f'{wG_cln[0]:+.2f}', f'{wB_cln[0]:+.2f}', 'Bebas sampel anomali ROI'])
        w.writerow([f'Regresi Subset Bersih (n={len(clean_recipes)})', 'Kuning (K)', f'{wR_cln[1]:+.2f}', f'{wG_cln[1]:+.2f}', f'{wB_cln[1]:+.2f}', 'Bebas sampel anomali ROI'])
        w.writerow([f'Regresi Subset Bersih (n={len(clean_recipes)})', 'Biru (B)', f'{wR_cln[2]:+.2f}', f'{wG_cln[2]:+.2f}', f'{wB_cln[2]:+.2f}', 'Bebas sampel anomali ROI'])
        w.writerow(['Regresi Seluruh Dataset (n=30)', 'Merah (M)', f'{wR_all[0]:+.2f}', f'{wG_all[0]:+.2f}', f'{wB_all[0]:+.2f}', 'Terdistorsi anomali ROI biner/tersier'])
        w.writerow(['Regresi Seluruh Dataset (n=30)', 'Kuning (K)', f'{wR_all[1]:+.2f}', f'{wG_all[1]:+.2f}', f'{wB_all[1]:+.2f}', 'Terdistorsi anomali ROI biner/tersier'])
        w.writerow(['Regresi Seluruh Dataset (n=30)', 'Biru (B)', f'{wR_all[2]:+.2f}', f'{wG_all[2]:+.2f}', f'{wB_all[2]:+.2f}', 'Terdistorsi anomali ROI biner/tersier'])

    anomaly_lines = '\n'.join(
        f"  - {m:9s} (total {v['total_drops']} tetes): Sampel RGB=({v['R']:.1f}, {v['G']:.1f}, {v['B']:.1f}) vs Ref=({v['Rref']:.1f}, {v['Gref']:.1f}, {v['Bref']:.1f}) | Selisih rata-rata={d:.1f}"
        for m, v, d in roi_anomalies
    )
    light_anom_lines = '\n'.join(
        f"  - {m}: Terang Rs={lm['Terang']['Rs']:.1f}, Tengah Rs={lm['Tengah']['Rs']:.1f}, Redup Rs={lm['Redup']['Rs']:.1f}"
        for m, lm in lighting_anomalies
    )

    report = f"""=== HASIL KARAKTERISASI PENCAMPURAN PEWARNA (TOR TAHAP II) ===
Total campuran dianalisis: {len(recipes)} resep (kondisi acuan Terang)
Subset bersih (tanpa indikasi pergeseran ROI): {len(clean_recipes)} resep
Sampel terindikasi anomali ROI / latar belakang: {len(roi_anomalies)} resep

1. RESPONS PEWARNA PRIMER MURNI (Pengukuran Langsung 1 -> 5 Tetes):
   a) Merah (M1 -> M5):
      - M1: R={recipes['M1']['R']:.2f}, G={recipes['M1']['G']:.2f}, B={recipes['M1']['B']:.2f}
      - M5: R={recipes['M5']['R']:.2f}, G={recipes['M5']['G']:.2f}, B={recipes['M5']['B']:.2f}
      - Gradien rata-rata per tetes: dR={dm_r:+.2f}, dG={dm_g:+.2f}, dB={dm_b:+.2f}
      - Interpretasi fisis: Menyerap kanal Hijau (G) paling kuat, diikuti kanal Biru (B) dan sedikit Merah (R).

   b) Kuning (K1 -> K5):
      - K1: R={recipes['K1']['R']:.2f}, G={recipes['K1']['G']:.2f}, B={recipes['K1']['B']:.2f}
      - K5: R={recipes['K5']['R']:.2f}, G={recipes['K5']['G']:.2f}, B={recipes['K5']['B']:.2f}
      - Gradien rata-rata per tetes: dR={dk_r:+.2f}, dG={dk_g:+.2f}, dB={dk_b:+.2f}
      - Interpretasi fisis: Daya serap spektrum Biru (B) sangat tinggi hingga kanal B turun drastis ke 12.01 (1 tetes) dan jenuh mendekati 0.29 (5 tetes), sementara R dan G tetap tinggi.

   c) Biru (B1 -> B5):
      - B1: R={recipes['B1']['R']:.2f}, G={recipes['B1']['G']:.2f}, B={recipes['B1']['B']:.2f}
      - B5: R={recipes['B5']['R']:.2f}, G={recipes['B5']['G']:.2f}, B={recipes['B5']['B']:.2f}
      - Gradien rata-rata per tetes: dR={db_r:+.2f}, dG={db_g:+.2f}, dB={db_b:+.2f}
      - Interpretasi fisis: Kanal Merah (R) langsung terserap sangat kuat sejak tetes pertama (~78), sedangkan penambahan lanjutan (B1->B5) menurunkan kanal G (-8.45/tetes) dan mempergelap B (-13.29/tetes).

2. REGRESI LINEAR MULTIVARIAT — SUBSET BERSIH (n = {len(clean_recipes)} resep):
   Kanal R: delta R = ({wR_cln[0]:+.2f} * dM) + ({wR_cln[1]:+.2f} * dK) + ({wR_cln[2]:+.2f} * dB) | Base={wR_cln[3]:.1f}
   Kanal G: delta G = ({wG_cln[0]:+.2f} * dM) + ({wG_cln[1]:+.2f} * dK) + ({wG_cln[2]:+.2f} * dB) | Base={wG_cln[3]:.1f}
   Kanal B: delta B = ({wB_cln[0]:+.2f} * dM) + ({wB_cln[1]:+.2f} * dK) + ({wB_cln[2]:+.2f} * dB) | Base={wB_cln[3]:.1f}

3. REGRESI LINEAR MULTIVARIAT — SELURUH 30 RESEP (DILAPORKAN JUJUR SESUAI TOR §14):
   Kanal R: delta R = ({wR_all[0]:+.2f} * dM) + ({wR_all[1]:+.2f} * dK) + ({wR_all[2]:+.2f} * dB) | Base={wR_all[3]:.1f}
   Kanal G: delta G = ({wG_all[0]:+.2f} * dM) + ({wG_all[1]:+.2f} * dK) + ({wG_all[2]:+.2f} * dB) | Base={wG_all[3]:.1f}
   Kanal B: delta B = ({wB_all[0]:+.2f} * dM) + ({wB_all[1]:+.2f} * dK) + ({wB_all[2]:+.2f} * dB) | Base={wB_all[3]:.1f}

4. AUDIT KUALITAS DATA & KETERBATASAN PENGUKURAN (TOR §4.6 & §14):
   Catatan penting: Regresi seluruh 30 resep menghasilkan beberapa gradien positif (mis. dB pada kanal G & B) yang secara fisis berlawanan dengan hukum absorpsi subtraktif. Audit data menunjukkan terdapat {len(roi_anomalies)} sampel biner/tersier yang nilai RGB sampelnya hampir identik dengan kartu referensi abu-abu/latar belakang (indikasi pergeseran wadah terhadap ROI statis atau pantulan latar):
{anomaly_lines}

   Anomali urutan intensitas pencahayaan (Redup > Tengah):
{light_anom_lines if light_anom_lines else '  - Tidak ditemukan'}

   Kesimpulan desain untuk Tahap II:
   Perancangan basis aturan Fuzzy Mamdani didasarkan pada karakteristik absorpsi subtraktif fisis yang terverifikasi pada sampel primer murni (M menyerap G&B, K menyerap B, B menyerap R&G) serta subset bersih, bukan pada koefisien regresi mentah yang terdistorsi anomali ROI.
"""

    print(report)
    with open(CHAR_REPORT_PATH, 'w', encoding='utf-8') as f:
        f.write(report)

    # Plot 2x2 characterization figure: 3 primary dye plots + clean vs all gradient summary
    fig, axes = plt.subplots(2, 2, figsize=(13, 9))
    drops_range = [1, 5]

    primaries = [
        (axes[0, 0], 'M', 'Respons Pewarna Primer Merah (M1 -> M5)'),
        (axes[0, 1], 'K', 'Respons Pewarna Primer Kuning (K1 -> K5)'),
        (axes[1, 0], 'B', 'Respons Pewarna Primer Biru (B1 -> B5)'),
    ]
    for ax, code, title in primaries:
        r_vals = [recipes[f'{code}1']['R'], recipes[f'{code}5']['R']]
        g_vals = [recipes[f'{code}1']['G'], recipes[f'{code}5']['G']]
        b_vals = [recipes[f'{code}1']['B'], recipes[f'{code}5']['B']]
        ax.plot(drops_range, r_vals, color='#DC2626', marker='o', linewidth=2.2, label='Kanal R')
        ax.plot(drops_range, g_vals, color='#16A34A', marker='s', linewidth=2.2, label='Kanal G')
        ax.plot(drops_range, b_vals, color='#2563EB', marker='^', linewidth=2.2, label='Kanal B')
        ax.set_title(title, fontsize=11.5, fontweight='bold')
        ax.set_xlabel('Jumlah Tetes')
        ax.set_ylabel('Intensitas RGB (0-255)')
        ax.set_xticks([1, 5])
        ax.set_ylim(-5, 255)
        ax.grid(True, linestyle=':', alpha=0.6)
        ax.legend(fontsize=9.5)

    # Panel 4: Clean subset regression gradients per dye
    ax4 = axes[1, 1]
    dyes = ['Merah (dM)', 'Kuning (dK)', 'Biru (dB)']
    x = np.arange(len(dyes))
    w = 0.25
    ax4.bar(x - w, [wR_cln[0], wR_cln[1], wR_cln[2]], w, label='dR/tetes', color='#DC2626', alpha=0.85)
    ax4.bar(x, [wG_cln[0], wG_cln[1], wG_cln[2]], w, label='dG/tetes', color='#16A34A', alpha=0.85)
    ax4.bar(x + w, [wB_cln[0], wB_cln[1], wB_cln[2]], w, label='dB/tetes', color='#2563EB', alpha=0.85)
    ax4.axhline(0, color='#0F172A', linewidth=1.0)
    ax4.set_title(f'Gradien Regresi Subtraktif Subset Bersih (n={len(clean_recipes)})', fontsize=11.5, fontweight='bold')
    ax4.set_ylabel('Perubahan RGB per Tetes')
    ax4.set_xticks(x)
    ax4.set_xticklabels(dyes)
    ax4.grid(axis='y', linestyle=':', alpha=0.6)
    ax4.legend(fontsize=9.5)

    plt.suptitle('Karakterisasi Pengaruh Penambahan Pewarna M, K, B terhadap Kanal RGB (CPMK-3)', fontsize=13.5, fontweight='bold')
    plt.tight_layout()
    plt.savefig(CHAR_PLOT_PATH, dpi=300, bbox_inches='tight')
    plt.close()
    print(f"Plot karakterisasi tersimpan di: {CHAR_PLOT_PATH}")
    print(f"CSV karakterisasi tersimpan di: {CHAR_CSV_PATH}")


if __name__ == '__main__':
    main()
