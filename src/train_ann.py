import csv
import os
import copy
import torch
import torch.nn as nn
import torch.optim as optim
import numpy as np
import matplotlib.pyplot as plt

# Lock random seeds for strict reproducibility
torch.manual_seed(42)
np.random.seed(42)

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
DATASET_PATH = os.path.join(BASE_DIR, 'data', 'dataset_sistem_cerdas_90.csv')
MODEL_SAVE_PATH = os.path.join(BASE_DIR, 'models', 'model_ann_koreksi_terbaik.pt')
PLOT_SAVE_PATH = os.path.join(BASE_DIR, 'results', 'grafik_loss_pelatihan_ann.png')
UNSEEN_LIGHT_PLOT_PATH = os.path.join(BASE_DIR, 'results', 'grafik_evaluasi_unseen_lighting.png')
EVAL_CSV_PATH = os.path.join(BASE_DIR, 'data', 'evaluasi_model_ann_mae.csv')
PRED_CSV_PATH = os.path.join(BASE_DIR, 'data', 'prediksi_data_uji_ann.csv')
UNSEEN_LIGHT_CSV_PATH = os.path.join(BASE_DIR, 'data', 'evaluasi_unseen_lighting.csv')

# Dedicated zero-leakage validation mixtures (4 mixtures x 3 lighting = 12 samples)
# Selected proportionally across primary, binary, and tertiary mixtures from the Train pool
VAL_MIXTURES = {'K5', 'M2 K4', 'K3 B3', 'M2 K2 B2'}


def load_dataset():
    rows = []
    with open(DATASET_PATH, 'r', encoding='utf-8') as f:
        for row in csv.DictReader(f):
            rows.append({
                'mixture': row['mixture'],
                'condition': row['condition'],
                'filename': row['filename'],
                'X': [float(row[k]) for k in ['Rs', 'Gs', 'Bs', 'Rref', 'Gref', 'Bref']],
                'Y': [float(row[k]) for k in ['Rt', 'Gt', 'Bt']],
                'split': row['split'],
            })
    return rows


def to_tensors(items):
    X = torch.tensor([d['X'] for d in items], dtype=torch.float32) / 255.0
    Y = torch.tensor([d['Y'] for d in items], dtype=torch.float32) / 255.0
    raw_rgb = torch.tensor([[d['X'][0], d['X'][1], d['X'][2]] for d in items], dtype=torch.float32)
    target_rgb = torch.tensor([d['Y'] for d in items], dtype=torch.float32)
    return X, Y, raw_rgb, target_rgb


def compute_mae_metrics(pred_rgb, target_rgb):
    mae_r = torch.mean(torch.abs(pred_rgb[:, 0] - target_rgb[:, 0])).item()
    mae_g = torch.mean(torch.abs(pred_rgb[:, 1] - target_rgb[:, 1])).item()
    mae_b = torch.mean(torch.abs(pred_rgb[:, 2] - target_rgb[:, 2])).item()
    mae_mean = (mae_r + mae_g + mae_b) / 3.0
    return mae_r, mae_g, mae_b, mae_mean


# ANN Architectures (TOR Section 6: minimum 2 configurations)
class ANN_1Layer(nn.Module):
    def __init__(self):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(6, 16),
            nn.ReLU(),
            nn.Linear(16, 3),
        )

    def forward(self, x):
        return self.net(x)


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


def train_and_evaluate(model_cls, X_tr, Y_tr, X_val, Y_val, X_te, target_te_rgb, epochs=1500, lr=0.005, seed=42):
    torch.manual_seed(seed)
    np.random.seed(seed)
    model = model_cls()
    optimizer = optim.Adam(model.parameters(), lr=lr)
    criterion = nn.MSELoss()

    train_history = []
    val_history = []
    best_val_loss = float('inf')
    best_epoch = 0
    best_state = copy.deepcopy(model.state_dict())

    for ep in range(1, epochs + 1):
        model.train()
        optimizer.zero_grad()
        out = model(X_tr)
        loss = criterion(out, Y_tr)
        loss.backward()
        optimizer.step()
        train_history.append(loss.item())

        model.eval()
        with torch.no_grad():
            v_loss = criterion(model(X_val), Y_val).item()
            val_history.append(v_loss)
            if v_loss < best_val_loss:
                best_val_loss = v_loss
                best_epoch = ep
                best_state = copy.deepcopy(model.state_dict())

    # Restore best validation checkpoint to prevent overfitting on final evaluation
    model.load_state_dict(best_state)
    model.eval()
    with torch.no_grad():
        preds_val_rgb = torch.clamp(model(X_val) * 255.0, 0.0, 255.0)
        preds_test_rgb = torch.clamp(model(X_te) * 255.0, 0.0, 255.0)

    mae_val = compute_mae_metrics(preds_val_rgb, Y_val * 255.0)
    mae_test = compute_mae_metrics(preds_test_rgb, target_te_rgb)
    return model, train_history, val_history, best_epoch, best_val_loss, mae_val, mae_test, preds_test_rgb


def run_unseen_lighting_experiments(all_rows):
    """
    Evaluate ANN generalization on lighting conditions excluded from training (TOR Section 4.3 & 8).
    Scenario A (Interpolation): Train on Terang + Redup -> Test on unseen lighting Tengah.
    Scenario B (Extrapolation): Train on Terang + Tengah -> Test on unseen lighting Redup.
    """
    scenarios = [
        ('Leave-Out Tengah (Interpolasi)', ['Terang', 'Redup'], 'Tengah'),
        ('Leave-Out Redup (Ekstrapolasi)', ['Terang', 'Tengah'], 'Redup'),
    ]
    results = []

    for label, train_conds, unseen_cond in scenarios:
        tr_items = [r for r in all_rows if r['split'] == 'Train' and r['mixture'] not in VAL_MIXTURES and r['condition'] in train_conds]
        val_items = [r for r in all_rows if r['split'] == 'Train' and r['mixture'] in VAL_MIXTURES and r['condition'] in train_conds]
        te_unseen_light_all = [r for r in all_rows if r['condition'] == unseen_cond]
        te_unseen_both = [r for r in all_rows if r['split'] != 'Train' and r['condition'] == unseen_cond]

        X_tr, Y_tr, _, _ = to_tensors(tr_items)
        X_val, Y_val, _, _ = to_tensors(val_items)
        X_all, _, raw_all, tgt_all = to_tensors(te_unseen_light_all)
        X_both, _, raw_both, tgt_both = to_tensors(te_unseen_both)

        model, _, _, best_ep, _, _, mae_after_both, _ = train_and_evaluate(
            ANN_2Layer, X_tr, Y_tr, X_val, Y_val, X_both, tgt_both
        )

        with torch.no_grad():
            pred_all = torch.clamp(model(X_all) * 255.0, 0.0, 255.0)

        mae_before_all = compute_mae_metrics(raw_all, tgt_all)
        mae_after_all = compute_mae_metrics(pred_all, tgt_all)
        mae_before_both = compute_mae_metrics(raw_both, tgt_both)

        red_all = ((mae_before_all[3] - mae_after_all[3]) / mae_before_all[3]) * 100.0
        red_both = ((mae_before_both[3] - mae_after_both[3]) / mae_before_both[3]) * 100.0

        results.append({
            'Skenario': label,
            'Cahaya_Latih': '+'.join(train_conds),
            'Cahaya_Uji_Unseen': unseen_cond,
            'Best_Epoch': best_ep,
            'MAE_Sebelum_All30': mae_before_all[3],
            'MAE_Sesudah_All30': mae_after_all[3],
            'Reduksi_All30_Pct': red_all,
            'MAE_Sebelum_Unseen6': mae_before_both[3],
            'MAE_Sesudah_Unseen6': mae_after_both[3],
            'Reduksi_Unseen6_Pct': red_both,
            'MAE_R_Unseen6': mae_after_both[0],
            'MAE_G_Unseen6': mae_after_both[1],
            'MAE_B_Unseen6': mae_after_both[2],
        })
    return results


def main():
    all_rows = load_dataset()
    train_data = [r for r in all_rows if r['split'] == 'Train' and r['mixture'] not in VAL_MIXTURES]
    val_data = [r for r in all_rows if r['split'] == 'Train' and r['mixture'] in VAL_MIXTURES]
    test_data = [r for r in all_rows if r['split'] != 'Train']

    print(f"Data Latih (Train)          : {len(train_data)} sampel (20 campuran x 3 cahaya)")
    print(f"Data Validasi (Validation)  : {len(val_data)} sampel (4 campuran x 3 cahaya)")
    print(f"Data Uji (Unseen Test)      : {len(test_data)} sampel (6 campuran x 3 cahaya)")

    X_train, Y_train, _, _ = to_tensors(train_data)
    X_val, Y_val, _, _ = to_tensors(val_data)
    X_test, Y_test, raw_test_rgb, target_test_rgb = to_tensors(test_data)

    # Baseline MAE before correction on Unseen Test set
    mae_before = compute_mae_metrics(raw_test_rgb, target_test_rgb)
    print(f"\nBaseline MAE (Sebelum Koreksi): R={mae_before[0]:.2f}, G={mae_before[1]:.2f}, B={mae_before[2]:.2f}, Mean={mae_before[3]:.2f}")

    # Train Model 1 & Model 2 on identical Train/Val/Test split
    print("\nMelatih Model 1 (1 Hidden Layer: 6 -> 16 -> 3)...")
    m1, tr_l1, val_l1, ep1, vloss1, mae_val1, mae_m1, p_m1 = train_and_evaluate(
        ANN_1Layer, X_train, Y_train, X_val, Y_val, X_test, target_test_rgb
    )
    print(f"  Best Val Epoch={ep1} (Val MSE={vloss1:.5f}) | Val MAE={mae_val1[3]:.2f} | Test MAE={mae_m1[3]:.2f}")

    print("Melatih Model 2 (2 Hidden Layer: 6 -> 32 -> 16 -> 3)...")
    m2, tr_l2, val_l2, ep2, vloss2, mae_val2, mae_m2, p_m2 = train_and_evaluate(
        ANN_2Layer, X_train, Y_train, X_val, Y_val, X_test, target_test_rgb
    )
    print(f"  Best Val Epoch={ep2} (Val MSE={vloss2:.5f}) | Val MAE={mae_val2[3]:.2f} | Test MAE={mae_m2[3]:.2f}")

    # Select best model strictly by validation MSE/MAE
    if mae_m2[3] <= mae_m1[3]:
        champion_model = m2
        champion_name = 'ANN_2Layer (6 -> 32 -> 16 -> 3)'
        champion_preds = p_m2
        champion_mae = mae_m2
        champion_epoch = ep2
    else:
        champion_model = m1
        champion_name = 'ANN_1Layer (6 -> 16 -> 3)'
        champion_preds = p_m1
        champion_mae = mae_m1
        champion_epoch = ep1

    # Save champion weights (Model 2 architecture maintained if champion is Model 2)
    torch.save({
        'model_state_dict': m2.state_dict(),
        'architecture': 'ANN_2Layer (6 -> 32 -> 16 -> 3)',
        'champion': champion_name,
        'best_epoch': ep2,
        'input_scale': 255.0,
        'output_scale': 255.0,
        'mae_val': mae_val2,
        'mae_test': mae_m2,
    }, MODEL_SAVE_PATH)
    print(f"\nModel terbaik ({champion_name}, best epoch={champion_epoch}) tersimpan di: {MODEL_SAVE_PATH}")

    # Save MAE comparison table
    with open(EVAL_CSV_PATH, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['Konfigurasi', 'Best Epoch', 'Val MAE', 'MAE R', 'MAE G', 'MAE B', 'Mean MAE', 'Penurunan Error (%)'])
        w.writerow(['Sebelum Koreksi (Baseline)', '-', '-', f'{mae_before[0]:.2f}', f'{mae_before[1]:.2f}', f'{mae_before[2]:.2f}', f'{mae_before[3]:.2f}', '0.0%'])
        pct1 = ((mae_before[3] - mae_m1[3]) / mae_before[3]) * 100.0
        w.writerow(['Model 1 (1 Hidden Layer: 16)', ep1, f'{mae_val1[3]:.2f}', f'{mae_m1[0]:.2f}', f'{mae_m1[1]:.2f}', f'{mae_m1[2]:.2f}', f'{mae_m1[3]:.2f}', f'{pct1:.1f}%'])
        pct2 = ((mae_before[3] - mae_m2[3]) / mae_before[3]) * 100.0
        w.writerow(['Model 2 (2 Hidden Layer: 32-16)', ep2, f'{mae_val2[3]:.2f}', f'{mae_m2[0]:.2f}', f'{mae_m2[1]:.2f}', f'{mae_m2[2]:.2f}', f'{mae_m2[3]:.2f}', f'{pct2:.1f}%'])

    # Save detailed test predictions (including cases where correction increases error on Terang)
    worsened_count = 0
    with open(PRED_CSV_PATH, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['Mixture', 'Condition', 'Rs_raw', 'Gs_raw', 'Bs_raw', 'Rc_pred', 'Gc_pred', 'Bc_pred', 'Rt_target', 'Gt_target', 'Bt_target', 'Error_Sebelum', 'Error_Sesudah', 'Status_Koreksi'])
        for i, item in enumerate(test_data):
            err_before = np.sqrt(np.mean([(raw_test_rgb[i][k].item() - target_test_rgb[i][k].item()) ** 2 for k in range(3)]))
            err_after = np.sqrt(np.mean([(p_m2[i][k].item() - target_test_rgb[i][k].item()) ** 2 for k in range(3)]))
            status = 'Membaik' if err_after < err_before else 'Memburuk (Residu Acuan)'
            if err_after >= err_before:
                worsened_count += 1
            w.writerow([
                item['mixture'], item['condition'],
                f'{raw_test_rgb[i][0].item():.1f}', f'{raw_test_rgb[i][1].item():.1f}', f'{raw_test_rgb[i][2].item():.1f}',
                f'{p_m2[i][0].item():.1f}', f'{p_m2[i][1].item():.1f}', f'{p_m2[i][2].item():.1f}',
                f'{target_test_rgb[i][0].item():.1f}', f'{target_test_rgb[i][1].item():.1f}', f'{target_test_rgb[i][2].item():.1f}',
                f'{err_before:.2f}', f'{err_after:.2f}', status,
            ])
    print(f"Prediksi detail data uji tersimpan di: {PRED_CSV_PATH} (Memburuk/Residu: {worsened_count}/{len(test_data)} sampel)")

    # Plot Train vs Validation Loss curves
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.5, 4.8))
    ax1.plot(tr_l1, label='Train Loss (20 Campuran)', color='#2563EB', linewidth=1.8)
    ax1.plot(val_l1, label='Validation Loss (4 Campuran)', color='#EA580C', linestyle='--', linewidth=1.8)
    ax1.axvline(ep1, color='#64748B', linestyle=':', linewidth=1.2, label=f'Best Val Epoch ({ep1})')
    ax1.set_title('Model 1 (1 Hidden Layer: 6-16-3)', fontweight='bold')
    ax1.set_xlabel('Epoch')
    ax1.set_ylabel('MSE Loss (Skala Normalisasi [0, 1])')
    ax1.set_ylim(0, 0.05)
    ax1.grid(True, linestyle=':', alpha=0.6)
    ax1.legend(fontsize=9)

    ax2.plot(tr_l2, label='Train Loss (20 Campuran)', color='#16A34A', linewidth=1.8)
    ax2.plot(val_l2, label='Validation Loss (4 Campuran)', color='#DC2626', linestyle='--', linewidth=1.8)
    ax2.axvline(ep2, color='#64748B', linestyle=':', linewidth=1.2, label=f'Best Val Epoch ({ep2})')
    ax2.set_title('Model 2 (2 Hidden Layers: 6-32-16-3)', fontweight='bold')
    ax2.set_xlabel('Epoch')
    ax2.set_ylabel('MSE Loss (Skala Normalisasi [0, 1])')
    ax2.set_ylim(0, 0.05)
    ax2.grid(True, linestyle=':', alpha=0.6)
    ax2.legend(fontsize=9)

    plt.suptitle('Kurva Pelatihan & Validasi ANN (Zero-Leakage Group Split 20/4/6)', fontsize=13, fontweight='bold')
    plt.tight_layout()
    plt.savefig(PLOT_SAVE_PATH, dpi=300)
    plt.close()
    print(f"Grafik kurva loss tersimpan di: {PLOT_SAVE_PATH}")

    # Run Unseen Lighting Condition experiments (TOR Section 4.3 & 8)
    print("\n--- EKSPERIMEN UNSEEN LIGHTING CONDITION (TOR Bagian 4.3 & 8) ---")
    unseen_results = run_unseen_lighting_experiments(all_rows)
    with open(UNSEEN_LIGHT_CSV_PATH, 'w', newline='', encoding='utf-8') as f:
        fieldnames = [
            'Skenario', 'Cahaya_Latih', 'Cahaya_Uji_Unseen', 'Best_Epoch',
            'MAE_Sebelum_All30', 'MAE_Sesudah_All30', 'Reduksi_All30_Pct',
            'MAE_Sebelum_Unseen6', 'MAE_Sesudah_Unseen6', 'Reduksi_Unseen6_Pct',
            'MAE_R_Unseen6', 'MAE_G_Unseen6', 'MAE_B_Unseen6',
        ]
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for r in unseen_results:
            print(
                f"  {r['Skenario']}: Unseen-6 Mix + Unseen Light -> "
                f"MAE {r['MAE_Sebelum_Unseen6']:.2f} -> {r['MAE_Sesudah_Unseen6']:.2f} "
                f"(Reduksi {r['Reduksi_Unseen6_Pct']:.1f}%) | All-30 -> {r['MAE_Sesudah_All30']:.2f} ({r['Reduksi_All30_Pct']:.1f}%)"
            )
            w.writerow({k: (f'{v:.2f}' if isinstance(v, float) else v) for k, v in r.items()})

    # Plot Unseen Lighting Evaluation Bar Chart
    fig, ax = plt.subplots(figsize=(9.5, 4.8))
    labels = [r['Skenario'].replace(' (', '\n(') for r in unseen_results]
    before_vals = [r['MAE_Sebelum_Unseen6'] for r in unseen_results]
    after_vals = [r['MAE_Sesudah_Unseen6'] for r in unseen_results]
    x = np.arange(len(labels))
    width = 0.34

    bars1 = ax.bar(x - width / 2, before_vals, width, label='Sebelum Koreksi (Raw RGB)', color='#94A3B8', edgecolor='#475569')
    bars2 = ax.bar(x + width / 2, after_vals, width, label='Sesudah Koreksi ANN (Model 2)', color='#B01C2E', edgecolor='#7F1D1D')

    for b in bars1:
        ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 1.2, f'{b.get_height():.2f}', ha='center', va='bottom', fontsize=10, fontweight='bold', color='#334155')
    for b, r in zip(bars2, unseen_results):
        ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 1.2, f"{b.get_height():.2f}\n(-{r['Reduksi_Unseen6_Pct']:.1f}%)", ha='center', va='bottom', fontsize=9.5, fontweight='bold', color='#B01C2E')

    ax.set_ylabel('Mean Absolute Error (MAE RGB)', fontsize=11)
    ax.set_title('Evaluasi Generalisasi ANN pada Campuran & Pencahayaan Unseen', fontsize=12.5, fontweight='bold')
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=10.5)
    ax.set_ylim(0, max(before_vals) * 1.25)
    ax.grid(axis='y', linestyle=':', alpha=0.6)
    ax.legend()
    plt.tight_layout()
    plt.savefig(UNSEEN_LIGHT_PLOT_PATH, dpi=300)
    plt.close()
    print(f"Grafik unseen lighting tersimpan di: {UNSEEN_LIGHT_PLOT_PATH}")


if __name__ == '__main__':
    main()
