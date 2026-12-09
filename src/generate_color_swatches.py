import csv
import os
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as patches

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
SUMMARY_CSV = os.path.join(BASE_DIR, 'data', 'ringkasan_evaluasi_kontrol.csv')
SWATCH_OUTPUT_PATH = os.path.join(BASE_DIR, 'results', 'visual_color_matching_swatches.png')


def rgb_to_norm(rgb):
    return np.clip(np.array(rgb, dtype=float) / 255.0, 0.0, 1.0)


def generate_swatches():
    """Dynamically render visual color matching swatches directly from simulation summary CSV (no hardcoded values)."""
    if not os.path.exists(SUMMARY_CSV):
        raise FileNotFoundError(
            f"Ringkasan evaluasi tidak ditemukan di {SUMMARY_CSV}. Jalankan 'python src/closed_loop_controller.py --mode simulate' terlebih dahulu."
        )

    rows = []
    with open(SUMMARY_CSV, 'r', encoding='utf-8') as f:
        for r in csv.DictReader(f):
            rows.append(r)

    # Group by target (2 trials per target: Percobaan 1 Tengah & Percobaan 2 Redup)
    targets = []
    seen = {}
    for r in rows:
        t = r['Target']
        if t not in seen:
            seen[t] = []
            targets.append(t)
        seen[t].append(r)

    fig, axes = plt.subplots(len(targets), 1, figsize=(14, 3.4 * len(targets)))
    if len(targets) == 1:
        axes = [axes]
    fig.patch.set_facecolor('#F8FAFC')

    for t_name, ax in zip(targets, axes):
        trials = seen[t_name]
        t_rgb = (int(trials[0]['Target_R']), int(trials[0]['Target_G']), int(trials[0]['Target_B']))

        ax.set_facecolor('#FFFFFF')
        ax.set_xlim(0, 14)
        ax.set_ylim(0, 3.2)
        ax.axis('off')

        card = patches.FancyBboxPatch(
            (0.1, 0.1), 13.8, 3.0, boxstyle="round,pad=0.08,rounding_size=0.18",
            edgecolor='#CBD5E1', facecolor='#FFFFFF', linewidth=1.2,
        )
        ax.add_patch(card)

        ax.text(0.4, 2.7, t_name, fontsize=12.5, fontweight='bold', color='#0F172A')
        ax.text(
            0.4, 2.38,
            f"Uji 1 (Tengah): M={trials[0]['Tot_M']}, K={trials[0]['Tot_K']}, B={trials[0]['Tot_B']} ({trials[0]['Tot_Vol_ml']} ml)   |   "
            f"Uji 2 (Redup): M={trials[1]['Tot_M']}, K={trials[1]['Tot_K']}, B={trials[1]['Tot_B']} ({trials[1]['Tot_Vol_ml']} ml)",
            fontsize=9.5, color='#475569',
        )

        # Swatch 1: Target Color
        c_tgt = rgb_to_norm(t_rgb)
        txt_tgt = '#FFFFFF' if np.mean(c_tgt) < 0.55 else '#0F172A'
        ax.add_patch(patches.FancyBboxPatch((0.45, 0.35), 2.5, 1.75, boxstyle="round,pad=0.04,rounding_size=0.1", edgecolor='#0F172A', facecolor=c_tgt, linewidth=1.5))
        ax.text(1.7, 1.48, 'TARGET ACUAN', fontsize=9.5, fontweight='bold', color=txt_tgt, ha='center')
        ax.text(1.7, 0.95, f"RGB({t_rgb[0]}, {t_rgb[1]}, {t_rgb[2]})", fontsize=9, fontweight='bold', color=txt_tgt, ha='center')

        # Swatch 2: Initial Clear Water
        init_rgb = (245, 245, 245)
        ax.add_patch(patches.FancyBboxPatch((3.3, 0.35), 2.2, 1.75, boxstyle="round,pad=0.04,rounding_size=0.1", edgecolor='#CBD5E1', facecolor=rgb_to_norm(init_rgb), linewidth=1.2))
        ax.text(4.4, 1.48, 'AIR AWAL', fontsize=9.5, fontweight='bold', color='#334155', ha='center')
        ax.text(4.4, 1.05, 'RGB(245, 245, 245)', fontsize=8.5, color='#64748B', ha='center')
        ax.text(4.4, 0.65, f"E0 = {trials[0]['E_Init']}", fontsize=8.5, fontweight='bold', color='#DC2626', ha='center')

        # Arrow
        ax.annotate('', xy=(6.2, 1.22), xytext=(5.65, 1.22), arrowprops=dict(facecolor='#2563EB', edgecolor='#2563EB', width=2.5, headwidth=7))

        # Swatch 3 & 4: Trial 1 (Tengah) & Trial 2 (Redup) Final Results (Strictly Final Step!)
        for idx, (tr, x_pos, lbl) in enumerate(zip(trials, [6.4, 10.1], ['UJI 1 (CAHAYA TENGAH)', 'UJI 2 (CAHAYA REDUP)'])):
            f_rgb = (float(tr['Final_Rc']), float(tr['Final_Gc']), float(tr['Final_Bc']))
            c_fin = rgb_to_norm(f_rgb)
            txt_fin = '#FFFFFF' if np.mean(c_fin) < 0.55 else '#0F172A'
            is_pass = tr['Toleransi_Tercapai'] == 'Ya'
            border_c = '#16A34A' if is_pass else '#D97706'
            badge_bg = '#DCFCE7' if is_pass else '#FEF3C7'
            badge_fg = '#15803D' if is_pass else '#B45309'

            ax.add_patch(patches.FancyBboxPatch((x_pos, 0.35), 3.4, 1.75, boxstyle="round,pad=0.04,rounding_size=0.1", edgecolor=border_c, facecolor=c_fin, linewidth=2.0))
            ax.text(x_pos + 1.7, 1.78, lbl, fontsize=8.5, fontweight='bold', color=txt_fin, ha='center')
            ax.text(x_pos + 1.7, 1.38, f"RGB({f_rgb[0]:.0f}, {f_rgb[1]:.0f}, {f_rgb[2]:.0f})", fontsize=9, fontweight='bold', color=txt_fin, ha='center')
            ax.text(
                x_pos + 1.7, 0.85,
                f"E_akhir = {tr['E_Final']} (-{tr['Reduction_Pct']}%) | {tr['Steps']} step",
                fontsize=8.5, fontweight='bold', color=badge_fg, ha='center',
                bbox=dict(boxstyle='round,pad=0.25', facecolor=badge_bg, edgecolor=border_c, linewidth=0.8),
            )

    fig.suptitle(
        'Validasi Visual Pencocokan Warna Closed-Loop ANN + Fuzzy (3 Target × 2 Skenario Cahaya — Data Dinamis dari CSV)',
        fontsize=13.5, fontweight='bold', color='#0F172A', y=0.98,
    )
    plt.tight_layout()
    plt.savefig(SWATCH_OUTPUT_PATH, dpi=300, bbox_inches='tight')
    plt.close()
    print(f"Visual color swatch successfully saved to: {SWATCH_OUTPUT_PATH}")


if __name__ == '__main__':
    generate_swatches()
