import argparse
import csv
import os
import cv2
import numpy as np
import torch
import torch.nn as nn
import matplotlib.pyplot as plt
from fuzzy_controller import create_fuzzy_color_controller, compute_fuzzy_drops

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
DATASET_PATH = os.path.join(BASE_DIR, 'data', 'dataset_sistem_cerdas_90.csv')
MODEL_PT_PATH = os.path.join(BASE_DIR, 'models', 'model_ann_koreksi_terbaik.pt')
SIM_LOG_CSV = os.path.join(BASE_DIR, 'data', 'log_simulasi_closed_loop_fuzzy.csv')
SIM_SUMMARY_CSV = os.path.join(BASE_DIR, 'data', 'ringkasan_evaluasi_kontrol.csv')
LAB_LOG_CSV = os.path.join(BASE_DIR, 'data', 'log_eksperimen_fisik_closed_loop.csv')
CONVERGENCE_PLOT_PATH = os.path.join(BASE_DIR, 'results', 'grafik_konvergensi_closed_loop.png')

# Control constraints per TOR Section 7.7 & Section 11
MAX_STEPS = 6
MAX_DROPS_PER_STEP = 5
MAX_TOTAL_DROPS = 25          # Total cap: 25 drops (~1.25 ml total dye in 100 ml water)
DROP_VOLUME_ML = 0.05         # ~0.05 ml per vertical drop
TOLERANCE_E_RGB = 15.0        # Agreed numerical color matching tolerance


class ANN_2Layer(nn.Module):
    def __init__(self):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(6, 32),
            nn.ReLU(),
            nn.Linear(32, 16),
            nn.ReLU(),
            nn.Linear(16, 3),
        )

    def forward(self, x):
        return self.net(x)


def load_trained_ann():
    model = ANN_2Layer()
    checkpoint = torch.load(MODEL_PT_PATH, weights_only=True)
    model.load_state_dict(checkpoint['model_state_dict'])
    model.eval()
    return model


def predict_corrected_rgb(model, sample_rgb, ref_rgb):
    x_input = list(sample_rgb) + list(ref_rgb)
    x_tensor = torch.tensor([x_input], dtype=torch.float32) / 255.0
    with torch.no_grad():
        y_pred = model(x_tensor) * 255.0
    return np.clip(y_pred.numpy()[0], 0.0, 255.0)


def extract_roi_from_image(image_path):
    """
    Extract spatial mean RGB for liquid sample ROI and 18% gray reference card ROI.
    Standardized coordinates:
      Sample ROI: Y=[430:510], X=[600:680]
      Ref ROI   : Y=[450:550], X=[200:300]
    """
    img = cv2.imread(image_path)
    if img is None:
        raise FileNotFoundError(f"Gagal membaca citra dari: {image_path}")
    img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    roi_sample = img_rgb[430:510, 600:680]
    roi_ref = img_rgb[450:550, 200:300]
    return np.mean(roi_sample, axis=(0, 1)), np.mean(roi_ref, axis=(0, 1))


def load_empirical_lighting_profiles():
    """Compute empirical mean reference RGB and sample attenuation ratios for Tengah and Redup from dataset."""
    by_cond = {'Terang': [], 'Tengah': [], 'Redup': []}
    ratios = {'Tengah': [], 'Redup': []}
    with open(DATASET_PATH, 'r', encoding='utf-8') as f:
        for row in csv.DictReader(f):
            c = row['condition']
            by_cond[c].append([float(row['Rref']), float(row['Gref']), float(row['Bref'])])
            if c in ratios and float(row['Rt']) > 20 and float(row['Gt']) > 20 and float(row['Bt']) > 20:
                ratios[c].append([
                    float(row['Rs']) / float(row['Rt']),
                    float(row['Gs']) / float(row['Gt']),
                    float(row['Bs']) / float(row['Bt']),
                ])
    profiles = {}
    for c in ['Tengah', 'Redup']:
        profiles[c] = {
            'ref_rgb': np.mean(by_cond[c], axis=0),
            'attenuation': np.median(ratios[c], axis=0),
        }
    return profiles


def simulate_optical_absorption(current_rgb, dM, dK, dB):
    """
    Subtractive Bouguer-Lambert optical absorption simulator for computational verification:
      - Red (M)    : absorbs Green & Blue
      - Yellow (K) : absorbs Blue sharply
      - Blue (B)   : absorbs Red & Green
    """
    k_M = np.array([0.02, 0.08, 0.06])
    k_K = np.array([0.01, 0.01, 0.25])
    k_B = np.array([0.15, 0.09, 0.02])

    total_k = (k_M * dM) + (k_K * dK) + (k_B * dB)
    transmittance = np.exp(-total_k)
    return np.clip(current_rgb * transmittance, 0.0, 255.0)


def enforce_total_drop_cap(dM, dK, dB, cum_drops):
    """Enforce TOR Section 7.7 total volume constraint across all dyes."""
    used = cum_drops['M'] + cum_drops['K'] + cum_drops['B']
    remaining = max(0, MAX_TOTAL_DROPS - used)
    requested = dM + dK + dB
    if requested <= remaining:
        return dM, dK, dB, False
    if remaining == 0:
        return 0, 0, 0, True
    # Scale down proportionally while keeping integer drops within remaining budget
    scale = remaining / float(requested)
    new_m = int(np.floor(dM * scale))
    new_k = int(np.floor(dK * scale))
    new_b = int(np.floor(dB * scale))
    rem_left = remaining - (new_m + new_k + new_b)
    for key, req in sorted([('M', dM), ('K', dK), ('B', dB)], key=lambda x: x[1], reverse=True):
        if rem_left <= 0:
            break
        if req > 0:
            if key == 'M':
                new_m += 1
            elif key == 'K':
                new_k += 1
            else:
                new_b += 1
            rem_left -= 1
    return new_m, new_k, new_b, True


def run_closed_loop_simulation():
    print("=========================================================================")
    print("  SIMULASI CLOSED-LOOP ANN + FUZZY LOGIC (3 TARGET x 2 PERCOBAAN = 6)    ")
    print("=========================================================================")

    ann_model = load_trained_ann()
    fuzzy_sim, ants, _, _ = create_fuzzy_color_controller()
    light_profiles = load_empirical_lighting_profiles()

    targets = [
        {
            'id': 'T1',
            'name': 'Target 1: Jingga / Oranye (M2 K3)',
            'target_rgb': np.array([215.0, 140.0, 40.0]),
        },
        {
            'id': 'T2',
            'name': 'Target 2: Hijau Botol (K3 B2)',
            'target_rgb': np.array([65.0, 135.0, 75.0]),
        },
        {
            'id': 'T3',
            'name': 'Target 3: Ungu Indigo (M3 B3)',
            'target_rgb': np.array([120.0, 60.0, 110.0]),
        },
    ]

    # 2 independent trials per target under 2 distinct lighting conditions (Tengah & Redup)
    trials = [
        ('Percobaan 1 (Cahaya Tengah)', 'Tengah', np.array([245.0, 245.0, 245.0])),
        ('Percobaan 2 (Cahaya Redup)', 'Redup', np.array([242.0, 244.0, 240.0])),
    ]

    all_logs = []
    summaries = []
    plot_data = {t['name']: {} for t in targets}

    for target in targets:
        t_name = target['name']
        t_rgb = target['target_rgb']

        for trial_label, cond_name, init_true_rgb in trials:
            profile = light_profiles[cond_name]
            ref_rgb = profile['ref_rgb']
            atten = profile['attenuation']

            print(f"\n>>> {t_name} | {trial_label}")
            print(f"    Target RGB : [R={t_rgb[0]:.1f}, G={t_rgb[1]:.1f}, B={t_rgb[2]:.1f}] | Ref ({cond_name}): [{ref_rgb[0]:.1f}, {ref_rgb[1]:.1f}, {ref_rgb[2]:.1f}]")

            curr_true_rgb = init_true_rgb.copy()
            cum_drops = {'M': 0, 'K': 0, 'B': 0}
            history_E_rgb = []
            final_status = 'MAX_STEPS_REACHED'
            final_E_rgb = None
            final_rgb = None
            steps_used = 0
            e_init = None

            for step in range(1, MAX_STEPS + 1):
                steps_used = step
                # Simulate smartphone capture under distorted lighting condition
                measured_raw_rgb = np.clip(curr_true_rgb * atten, 0.0, 255.0)
                # Step A: ANN Lighting Correction
                corrected_rgb = predict_corrected_rgb(ann_model, measured_raw_rgb, ref_rgb)

                # Step B: Error computation per TOR Section 6 & 11
                eR = t_rgb[0] - corrected_rgb[0]
                eG = t_rgb[1] - corrected_rgb[1]
                eB = t_rgb[2] - corrected_rgb[2]
                E_rgb = float(np.sqrt((eR ** 2 + eG ** 2 + eB ** 2) / 3.0))
                if e_init is None:
                    e_init = E_rgb
                history_E_rgb.append(E_rgb)
                final_E_rgb = E_rgb
                final_rgb = corrected_rgb.copy()

                # Check stopping criterion
                if E_rgb <= TOLERANCE_E_RGB:
                    final_status = 'CONVERGED'
                    print(f"  Step {step}: Corrected=[{corrected_rgb[0]:.1f}, {corrected_rgb[1]:.1f}, {corrected_rgb[2]:.1f}] | E_RGB={E_rgb:.2f} -> [CONVERGED <= {TOLERANCE_E_RGB}]")
                    all_logs.append({
                        'Target': t_name, 'Trial': trial_label, 'Lighting': cond_name,
                        'Step': step, 'Status': 'CONVERGED',
                        'Rs_raw': round(float(measured_raw_rgb[0]), 2),
                        'Gs_raw': round(float(measured_raw_rgb[1]), 2),
                        'Bs_raw': round(float(measured_raw_rgb[2]), 2),
                        'Rc': round(float(corrected_rgb[0]), 2),
                        'Gc': round(float(corrected_rgb[1]), 2),
                        'Bc': round(float(corrected_rgb[2]), 2),
                        'eR': round(float(eR), 2), 'eG': round(float(eG), 2), 'eB': round(float(eB), 2),
                        'E_RGB': round(E_rgb, 2),
                        'Add_M': 0, 'Add_K': 0, 'Add_B': 0,
                        'Tot_M': cum_drops['M'], 'Tot_K': cum_drops['K'], 'Tot_B': cum_drops['B'],
                        'Tot_Vol_ml': round((cum_drops['M'] + cum_drops['K'] + cum_drops['B']) * DROP_VOLUME_ML, 2),
                        'Active_Rules': 'TARGET_TERCAPAI',
                    })
                    break

                # Step C: Mamdani Fuzzy Inference + Active Rules Tracking
                _, (dM_int, dK_int, dB_int), active_rules = compute_fuzzy_drops(fuzzy_sim, eR, eG, eB, antecedents=ants)
                dM_int, dK_int, dB_int, capped = enforce_total_drop_cap(dM_int, dK_int, dB_int, cum_drops)
                top_rules_str = '; '.join(f"{lbl} ({a:.2f})" for lbl, a in active_rules[:3])

                step_status = 'CAP_REACHED' if capped else ('STOP_ZERO_DROP' if (dM_int + dK_int + dB_int == 0) else 'IN_PROGRESS')
                print(
                    f"  Step {step}: Raw=[{measured_raw_rgb[0]:.1f},{measured_raw_rgb[1]:.1f},{measured_raw_rgb[2]:.1f}] -> "
                    f"ANN=[{corrected_rgb[0]:.1f},{corrected_rgb[1]:.1f},{corrected_rgb[2]:.1f}] | "
                    f"e=({eR:+.1f},{eG:+.1f},{eB:+.1f}) | E_RGB={E_rgb:.2f} -> Add(M={dM_int}, K={dK_int}, B={dB_int})"
                )

                next_m = cum_drops['M'] + dM_int
                next_k = cum_drops['K'] + dK_int
                next_b = cum_drops['B'] + dB_int

                all_logs.append({
                    'Target': t_name, 'Trial': trial_label, 'Lighting': cond_name,
                    'Step': step, 'Status': step_status,
                    'Rs_raw': round(float(measured_raw_rgb[0]), 2),
                    'Gs_raw': round(float(measured_raw_rgb[1]), 2),
                    'Bs_raw': round(float(measured_raw_rgb[2]), 2),
                    'Rc': round(float(corrected_rgb[0]), 2),
                    'Gc': round(float(corrected_rgb[1]), 2),
                    'Bc': round(float(corrected_rgb[2]), 2),
                    'eR': round(float(eR), 2), 'eG': round(float(eG), 2), 'eB': round(float(eB), 2),
                    'E_RGB': round(E_rgb, 2),
                    'Add_M': dM_int, 'Add_K': dK_int, 'Add_B': dB_int,
                    'Tot_M': next_m, 'Tot_K': next_k, 'Tot_B': next_b,
                    'Tot_Vol_ml': round((next_m + next_k + next_b) * DROP_VOLUME_ML, 2),
                    'Active_Rules': top_rules_str,
                })

                if dM_int == 0 and dK_int == 0 and dB_int == 0:
                    final_status = 'STOP_NO_FURTHER_DROP'
                    break

                cum_drops['M'] = next_m
                cum_drops['K'] = next_k
                cum_drops['B'] = next_b

                # Step D: Update physical liquid color state
                curr_true_rgb = simulate_optical_absorption(curr_true_rgb, dM_int, dK_int, dB_int)

            plot_data[t_name][trial_label] = history_E_rgb
            tot_drops = cum_drops['M'] + cum_drops['K'] + cum_drops['B']
            red_pct = ((e_init - final_E_rgb) / e_init) * 100.0 if e_init else 0.0
            summaries.append({
                'Target': t_name,
                'Trial': trial_label,
                'Lighting': cond_name,
                'Target_R': int(t_rgb[0]), 'Target_G': int(t_rgb[1]), 'Target_B': int(t_rgb[2]),
                'Final_Rc': round(float(final_rgb[0]), 1),
                'Final_Gc': round(float(final_rgb[1]), 1),
                'Final_Bc': round(float(final_rgb[2]), 1),
                'E_Init': round(float(e_init), 2),
                'E_Final': round(float(final_E_rgb), 2),
                'Reduction_Pct': round(float(red_pct), 1),
                'Steps': steps_used,
                'Tot_M': cum_drops['M'], 'Tot_K': cum_drops['K'], 'Tot_B': cum_drops['B'],
                'Tot_Drops': tot_drops,
                'Tot_Vol_ml': round(tot_drops * DROP_VOLUME_ML, 2),
                'Toleransi_Tercapai': 'Ya' if final_status == 'CONVERGED' else 'Belum',
                'Status_Akhir': final_status,
            })

    # Save detailed step log CSV
    with open(SIM_LOG_CSV, 'w', newline='', encoding='utf-8') as f:
        fieldnames = [
            'Target', 'Trial', 'Lighting', 'Step', 'Status',
            'Rs_raw', 'Gs_raw', 'Bs_raw', 'Rc', 'Gc', 'Bc',
            'eR', 'eG', 'eB', 'E_RGB',
            'Add_M', 'Add_K', 'Add_B', 'Tot_M', 'Tot_K', 'Tot_B', 'Tot_Vol_ml', 'Active_Rules',
        ]
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(all_logs)
    print(f"\nLog detail 6 percobaan tersimpan di: {SIM_LOG_CSV}")

    # Save summary table CSV
    with open(SIM_SUMMARY_CSV, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(summaries[0].keys()))
        w.writeheader()
        w.writerows(summaries)
    print(f"Ringkasan evaluasi kontrol tersimpan di: {SIM_SUMMARY_CSV}")

    # Plot 1x3 convergence panels (comparing Percobaan 1 Tengah vs Percobaan 2 Redup per target)
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.8), sharey=True)
    accent_colors = ['#EA580C', '#16A34A', '#7C3AED']

    for ax, target, col in zip(axes, targets, accent_colors):
        t_name = target['name']
        short_title = t_name.split(':')[1].strip()
        for (trial_label, errs), style, mk, alpha in zip(
            plot_data[t_name].items(), ['-', '--'], ['o', 's'], [1.0, 0.85]
        ):
            steps = list(range(1, len(errs) + 1))
            short_lbl = 'Uji 1: Cahaya Tengah' if 'Tengah' in trial_label else 'Uji 2: Cahaya Redup'
            ax.plot(steps, errs, linestyle=style, marker=mk, color=col, alpha=alpha, linewidth=2.2, markersize=6.5, label=short_lbl)
        ax.axhline(y=TOLERANCE_E_RGB, color='#DC2626', linestyle=':', linewidth=1.6, label=f'Toleransi E_RGB={TOLERANCE_E_RGB:.0f}')
        ax.set_title(short_title, fontsize=11.5, fontweight='bold')
        ax.set_xlabel('Langkah Pencampuran (Step)')
        ax.set_xticks(range(1, MAX_STEPS + 1))
        ax.grid(True, linestyle=':', alpha=0.6)
        ax.legend(fontsize=8.5, loc='upper right')

    axes[0].set_ylabel('Error Euclidean RGB (E_RGB)')
    plt.suptitle('Dinamika Konvergensi Closed-Loop ANN + Fuzzy (3 Target × 2 Percobaan Independen)', fontsize=13.5, fontweight='bold')
    plt.tight_layout()
    plt.savefig(CONVERGENCE_PLOT_PATH, dpi=300)
    plt.close()
    print(f"Grafik konvergensi tersimpan di: {CONVERGENCE_PLOT_PATH}")


def run_interactive_mode():
    print("=========================================================================")
    print("  MODE INTERAKTIF CLOSED-LOOP ANN + FUZZY (LABORATORIUM FISIK + AUTO-LOG)")
    print("=========================================================================")
    ann_model = load_trained_ann()
    fuzzy_sim, ants, _, _ = create_fuzzy_color_controller()

    target_name = input("Nama Target Warna (mis. Target 1 Oranye): ").strip() or "Target Fisik"
    trial_name = input("Nomor Percobaan (mis. Percobaan 1): ").strip() or "Percobaan 1"
    lighting_name = input("Kondisi Pencahayaan (Terang/Tengah/Redup/Lainnya): ").strip() or "Tengah"

    try:
        r_t = float(input("  Target Red   (0-255): "))
        g_t = float(input("  Target Green (0-255): "))
        b_t = float(input("  Target Blue  (0-255): "))
    except ValueError:
        print("Input tidak valid. Menggunakan target default Oranye (215, 140, 40).")
        r_t, g_t, b_t = 215.0, 140.0, 40.0

    target_rgb = np.array([r_t, g_t, b_t])
    cum_drops = {'M': 0, 'K': 0, 'B': 0}

    file_exists = os.path.exists(LAB_LOG_CSV)
    fieldnames = [
        'Target', 'Trial', 'Lighting', 'Step', 'Image_Path', 'Status',
        'Rs_raw', 'Gs_raw', 'Bs_raw', 'Rref', 'Gref', 'Bref',
        'Rc', 'Gc', 'Bc', 'eR', 'eG', 'eB', 'E_RGB',
        'Add_M', 'Add_K', 'Add_B', 'Tot_M', 'Tot_K', 'Tot_B', 'Tot_Vol_ml', 'Active_Rules',
    ]

    with open(LAB_LOG_CSV, 'a', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        if not file_exists:
            writer.writeheader()

        for step in range(1, MAX_STEPS + 1):
            print(f"\n--- LANGKAH {step} / {MAX_STEPS} ---")
            img_path = input("Masukkan path foto larutan saat ini (atau 'q' untuk keluar): ").strip('\"\'')
            if img_path.lower() == 'q':
                break
            if not os.path.exists(img_path):
                print(f"File '{img_path}' tidak ditemukan. Coba lagi.")
                continue

            sample_rgb, ref_rgb = extract_roi_from_image(img_path)
            corrected_rgb = predict_corrected_rgb(ann_model, sample_rgb, ref_rgb)
            eR = target_rgb[0] - corrected_rgb[0]
            eG = target_rgb[1] - corrected_rgb[1]
            eB = target_rgb[2] - corrected_rgb[2]
            E_rgb = float(np.sqrt((eR ** 2 + eG ** 2 + eB ** 2) / 3.0))

            print(f"  ROI Sample Raw : [{sample_rgb[0]:.1f}, {sample_rgb[1]:.1f}, {sample_rgb[2]:.1f}]")
            print(f"  ROI Ref Card   : [{ref_rgb[0]:.1f}, {ref_rgb[1]:.1f}, {ref_rgb[2]:.1f}]")
            print(f"  ANN Corrected  : [{corrected_rgb[0]:.1f}, {corrected_rgb[1]:.1f}, {corrected_rgb[2]:.1f}]")
            print(f"  Error Kanal    : [eR={eR:+.1f}, eG={eG:+.1f}, eB={eB:+.1f}] | E_RGB = {E_rgb:.2f}")

            if E_rgb <= TOLERANCE_E_RGB:
                print(f"\n[SUKSES!] Toleransi warna tercapai pada langkah ke-{step} (E_RGB <= {TOLERANCE_E_RGB})!")
                writer.writerow({
                    'Target': target_name, 'Trial': trial_name, 'Lighting': lighting_name,
                    'Step': step, 'Image_Path': img_path, 'Status': 'CONVERGED',
                    'Rs_raw': round(float(sample_rgb[0]), 2), 'Gs_raw': round(float(sample_rgb[1]), 2), 'Bs_raw': round(float(sample_rgb[2]), 2),
                    'Rref': round(float(ref_rgb[0]), 2), 'Gref': round(float(ref_rgb[1]), 2), 'Bref': round(float(ref_rgb[2]), 2),
                    'Rc': round(float(corrected_rgb[0]), 2), 'Gc': round(float(corrected_rgb[1]), 2), 'Bc': round(float(corrected_rgb[2]), 2),
                    'eR': round(float(eR), 2), 'eG': round(float(eG), 2), 'eB': round(float(eB), 2), 'E_RGB': round(E_rgb, 2),
                    'Add_M': 0, 'Add_K': 0, 'Add_B': 0,
                    'Tot_M': cum_drops['M'], 'Tot_K': cum_drops['K'], 'Tot_B': cum_drops['B'],
                    'Tot_Vol_ml': round((cum_drops['M'] + cum_drops['K'] + cum_drops['B']) * DROP_VOLUME_ML, 2),
                    'Active_Rules': 'TARGET_TERCAPAI',
                })
                break

            _, (dM, dK, dB), active_rules = compute_fuzzy_drops(fuzzy_sim, eR, eG, eB, antecedents=ants)
            dM, dK, dB, capped = enforce_total_drop_cap(dM, dK, dB, cum_drops)
            cum_drops['M'] += dM
            cum_drops['K'] += dK
            cum_drops['B'] += dB
            top_rules_str = '; '.join(f"{lbl} ({a:.2f})" for lbl, a in active_rules[:3])

            print(f"  Aturan Aktif   : {top_rules_str}")
            print(f"\n>>> REKOMENDASI TETES FUZZY (Batas Total {MAX_TOTAL_DROPS} tetes = {MAX_TOTAL_DROPS * DROP_VOLUME_ML:.2f} ml):")
            print(f"    + Merah (M) : {dM} tetes | + Kuning (K) : {dK} tetes | + Biru (B) : {dB} tetes")
            tot_d = cum_drops['M'] + cum_drops['K'] + cum_drops['B']
            print(f"    Akumulasi   : M={cum_drops['M']}, K={cum_drops['K']}, B={cum_drops['B']} (Total={tot_d} tetes / {tot_d * DROP_VOLUME_ML:.2f} ml)")

            writer.writerow({
                'Target': target_name, 'Trial': trial_name, 'Lighting': lighting_name,
                'Step': step, 'Image_Path': img_path, 'Status': 'CAP_REACHED' if capped else 'IN_PROGRESS',
                'Rs_raw': round(float(sample_rgb[0]), 2), 'Gs_raw': round(float(sample_rgb[1]), 2), 'Bs_raw': round(float(sample_rgb[2]), 2),
                'Rref': round(float(ref_rgb[0]), 2), 'Gref': round(float(ref_rgb[1]), 2), 'Bref': round(float(ref_rgb[2]), 2),
                'Rc': round(float(corrected_rgb[0]), 2), 'Gc': round(float(corrected_rgb[1]), 2), 'Bc': round(float(corrected_rgb[2]), 2),
                'eR': round(float(eR), 2), 'eG': round(float(eG), 2), 'eB': round(float(eB), 2), 'E_RGB': round(E_rgb, 2),
                'Add_M': dM, 'Add_K': dK, 'Add_B': dB,
                'Tot_M': cum_drops['M'], 'Tot_K': cum_drops['K'], 'Tot_B': cum_drops['B'],
                'Tot_Vol_ml': round(tot_d * DROP_VOLUME_ML, 2),
                'Active_Rules': top_rules_str,
            })
            f.flush()
            if capped:
                print("    [BATAS VOLUME TOTAL TERCAPAI] Pengujian dihentikan sesuai kendala TOR §7.7.")
                break

    print(f"\nLog eksperimen fisik otomatis tersimpan di: {LAB_LOG_CSV}")


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description="Closed-Loop ANN + Fuzzy Logic Color Matching")
    parser.add_argument(
        '--mode', choices=['simulate', 'interactive'], default='simulate',
        help="Pilih 'simulate' untuk uji komputasi 3 target x 2 percobaan, atau 'interactive' untuk lab fisik",
    )
    args = parser.parse_args()
    if args.mode == 'simulate':
        run_closed_loop_simulation()
    else:
        run_interactive_mode()
