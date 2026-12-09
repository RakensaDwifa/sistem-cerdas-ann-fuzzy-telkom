import os
import numpy as np
import skfuzzy as fuzz
from skfuzzy import control as ctrl
import matplotlib.pyplot as plt

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))


def create_fuzzy_color_controller():
    """
    Create Mamdani 3-Input 3-Output Fuzzy Logic Controller for subtractive color mixing (CPMK-3).
    Inputs : eR, eG, eB in [-255, 255] where e = Target_RGB - Corrected_RGB.
    Outputs: dM, dK, dB in [0, 5] drops per step (max 0.25 ml/step), defuzzified via centroid.
    """
    # 1. Universe of Discourse (full 8-bit RGB error range to prevent clipping distortion)
    eR = ctrl.Antecedent(np.arange(-255, 256, 1), 'eR')
    eG = ctrl.Antecedent(np.arange(-255, 256, 1), 'eG')
    eB = ctrl.Antecedent(np.arange(-255, 256, 1), 'eB')

    dM = ctrl.Consequent(np.arange(0, 5.05, 0.05), 'dM', defuzzify_method='centroid')
    dK = ctrl.Consequent(np.arange(0, 5.05, 0.05), 'dK', defuzzify_method='centroid')
    dB = ctrl.Consequent(np.arange(0, 5.05, 0.05), 'dB', defuzzify_method='centroid')

    # 2. Membership Functions
    # Input terms: VLN (Very Large Negative), LN (Large Negative), SN (Small Negative), Z (Zero), P (Positive/Over-darkened)
    for err in [eR, eG, eB]:
        err['VLN'] = fuzz.trapmf(err.universe, [-255, -255, -145, -85])
        err['LN'] = fuzz.trimf(err.universe, [-125, -75, -30])
        err['SN'] = fuzz.trimf(err.universe, [-50, -22, -4])
        err['Z'] = fuzz.trimf(err.universe, [-14, 0, 14])
        err['P'] = fuzz.trapmf(err.universe, [4, 20, 255, 255])

    # Output terms: Z (Zero), S (Small ~1 drop), M (Medium ~2-3 drops), L (Large ~4-5 drops)
    for out in [dM, dK, dB]:
        out['Z'] = fuzz.trimf(out.universe, [0.0, 0.0, 0.45])
        out['S'] = fuzz.trimf(out.universe, [0.25, 1.0, 1.85])
        out['M'] = fuzz.trimf(out.universe, [1.5, 2.5, 3.5])
        out['L'] = fuzz.trapmf(out.universe, [3.0, 4.0, 5.0, 5.0])

    # 3. Mamdani Rule Base (Subtractive Dye Absorption Physics with Cross-Channel Coupling Protection)
    # Physical basis:
    # - Red dye (M)    : strongly absorbs Green (G), moderately absorbs Blue (B).
    # - Yellow dye (K) : strongly absorbs Blue (B), minimal absorption on R & G.
    # - Blue dye (B)   : strongly absorbs Red (R), moderately absorbs Green (G).
    rule_specs = [
        # --- Red Dye (dM): controls Green channel ---
        ('R1_dM_L',  eG['VLN'] & ~eR['VLN'] & ~eB['P'],             dM['L']),
        ('R2_dM_M1', eG['LN'] & ~eR['VLN'] & ~eB['P'],              dM['M']),
        ('R3_dM_S1', eG['SN'] & ~eR['VLN'] & ~eB['P'],              dM['S']),
        ('R4_dM_S2', eG['VLN'] & eR['VLN'] & ~eB['P'],              dM['S']),  # Hold back M while B is also absorbing G
        ('R5_dM_Z',  eG['Z'] | eG['P'] | eB['P'],                   dM['Z']),
        ('R6_dM_Z2', eR['VLN'] & (eG['LN'] | eG['SN']),             dM['Z']),  # Let Blue absorb G first on Green/Blue targets

        # --- Yellow Dye (dK): controls Blue channel ---
        ('R7_dK_L',  eB['VLN'] & ~eG['VLN'],                        dK['L']),
        ('R8_dK_M',  eB['LN'] & ~eG['VLN'] & ~eG['LN'],             dK['M']),
        ('R9_dK_S1', eB['SN'] & ~eG['VLN'] & ~eG['LN'],             dK['S']),
        ('R10_dK_S2', eB['VLN'] & eG['VLN'],                        dK['S']),  # Hold back K while M is absorbing B
        ('R11_dK_Z1', eB['Z'] | eB['P'],                            dK['Z']),
        ('R12_dK_Z2', (eG['VLN'] | eG['LN']) & (eB['LN'] | eB['SN']), dK['Z']),  # Protect Purple from Yellow contamination

        # --- Blue Dye (dB): controls Red channel ---
        ('R13_dB_L',  eR['VLN'] & ~eG['P'],                         dB['L']),
        ('R14_dB_M',  eR['LN'] & ~eG['P'] & ~eB['VLN'],             dB['M']),
        ('R15_dB_S1', eR['SN'] & ~eG['P'] & ~eB['VLN'] & ~eB['LN'], dB['S']),
        ('R16_dB_S2', eR['LN'] & eB['VLN'] & ~eG['P'],              dB['S']),  # Gentle Blue when B is also very negative
        ('R17_dB_Z1', eR['Z'] | eR['P'] | eG['P'],                  dB['Z']),
        ('R18_dB_Z2', eR['SN'] & (eB['VLN'] | eB['LN']),            dB['Z']),  # Protect Orange from Blue contamination

        # --- Global Equilibrium / On-Target ---
        ('R19_ALL_Z', (eR['Z'] | eR['P']) & (eG['Z'] | eG['P']) & (eB['Z'] | eB['P']), (dM['Z'], dK['Z'], dB['Z'])),
    ]

    rules = [ctrl.Rule(ant, cons, label=lbl) for lbl, ant, cons in rule_specs]
    control_system = ctrl.ControlSystem(rules)
    sim = ctrl.ControlSystemSimulation(control_system)
    return sim, (eR, eG, eB), (dM, dK, dB), rules


def get_membership_degrees(eR_ant, eG_ant, eB_ant, eR_val, eG_val, eB_val):
    """Evaluate membership degrees for all terms across the three input errors."""
    eR_c = float(np.clip(eR_val, -255, 255))
    eG_c = float(np.clip(eG_val, -255, 255))
    eB_c = float(np.clip(eB_val, -255, 255))

    def eval_var(ant, val):
        return {term: float(fuzz.interp_membership(ant.universe, ant[term].mf, val)) for term in ['VLN', 'LN', 'SN', 'Z', 'P']}

    return eval_var(eR_ant, eR_c), eval_var(eG_ant, eG_c), eval_var(eB_ant, eB_c)


def compute_active_rules(eR_ant, eG_ant, eB_ant, eR_val, eG_val, eB_val):
    """Return list of active rules (firing strength > 0.05) for transparent TOR Section 11 reporting."""
    muR, muG, muB = get_membership_degrees(eR_ant, eG_ant, eB_ant, eR_val, eG_val, eB_val)

    def NOT(x):
        return 1.0 - x

    def AND(*xs):
        return min(xs)

    def OR(*xs):
        return max(xs)

    firing = [
        ('R1: eG=VLN & ~eR=VLN & ~eB=P -> dM=L', AND(muG['VLN'], NOT(muR['VLN']), NOT(muB['P']))),
        ('R2: eG=LN & ~eR=VLN & ~eB=P -> dM=M', AND(muG['LN'], NOT(muR['VLN']), NOT(muB['P']))),
        ('R3: eG=SN & ~eR=VLN & ~eB=P -> dM=S', AND(muG['SN'], NOT(muR['VLN']), NOT(muB['P']))),
        ('R4: eG=VLN & eR=VLN & ~eB=P -> dM=S', AND(muG['VLN'], muR['VLN'], NOT(muB['P']))),
        ('R5: eG=Z|P | eB=P -> dM=Z', OR(muG['Z'], muG['P'], muB['P'])),
        ('R6: eR=VLN & (eG=LN|SN) -> dM=Z', AND(muR['VLN'], OR(muG['LN'], muG['SN']))),
        ('R7: eB=VLN & ~eG=VLN -> dK=L', AND(muB['VLN'], NOT(muG['VLN']))),
        ('R8: eB=LN & ~eG=VLN & ~eG=LN -> dK=M', AND(muB['LN'], NOT(muG['VLN']), NOT(muG['LN']))),
        ('R9: eB=SN & ~eG=VLN & ~eG=LN -> dK=S', AND(muB['SN'], NOT(muG['VLN']), NOT(muG['LN']))),
        ('R10: eB=VLN & eG=VLN -> dK=S', AND(muB['VLN'], muG['VLN'])),
        ('R11: eB=Z|P -> dK=Z', OR(muB['Z'], muB['P'])),
        ('R12: (eG=VLN|LN) & (eB=LN|SN) -> dK=Z', AND(OR(muG['VLN'], muG['LN']), OR(muB['LN'], muB['SN']))),
        ('R13: eR=VLN & ~eG=P -> dB=L', AND(muR['VLN'], NOT(muG['P']))),
        ('R14: eR=LN & ~eG=P & ~eB=VLN -> dB=M', AND(muR['LN'], NOT(muG['P']), NOT(muB['VLN']))),
        ('R15: eR=SN & ~eG=P & ~eB=VLN & ~eB=LN -> dB=S', AND(muR['SN'], NOT(muG['P']), NOT(muB['VLN']), NOT(muB['LN']))),
        ('R16: eR=LN & eB=VLN & ~eG=P -> dB=S', AND(muR['LN'], muB['VLN'], NOT(muG['P']))),
        ('R17: eR=Z|P | eG=P -> dB=Z', OR(muR['Z'], muR['P'], muG['P'])),
        ('R18: eR=SN & (eB=VLN|LN) -> dB=Z', AND(muR['SN'], OR(muB['VLN'], muB['LN']))),
        ('R19: All Z|P -> dM=Z, dK=Z, dB=Z', AND(OR(muR['Z'], muR['P']), OR(muG['Z'], muG['P']), OR(muB['Z'], muB['P']))),
    ]
    active = [(lbl, round(alpha, 3)) for lbl, alpha in firing if alpha > 0.05]
    active.sort(key=lambda x: x[1], reverse=True)
    return active


def compute_fuzzy_drops(sim, eR_val, eG_val, eB_val, antecedents=None):
    sim.input['eR'] = float(np.clip(eR_val, -255, 255))
    sim.input['eG'] = float(np.clip(eG_val, -255, 255))
    sim.input['eB'] = float(np.clip(eB_val, -255, 255))
    sim.compute()

    dM_raw = float(sim.output.get('dM', 0.0))
    dK_raw = float(sim.output.get('dK', 0.0))
    dB_raw = float(sim.output.get('dB', 0.0))

    # Discretize to integer drops within [0, 5] drops per step
    dM_int = int(np.clip(np.round(dM_raw), 0, 5))
    dK_int = int(np.clip(np.round(dK_raw), 0, 5))
    dB_int = int(np.clip(np.round(dB_raw), 0, 5))

    active_rules = []
    if antecedents is not None:
        active_rules = compute_active_rules(antecedents[0], antecedents[1], antecedents[2], eR_val, eG_val, eB_val)

    return (dM_raw, dK_raw, dB_raw), (dM_int, dK_int, dB_int), active_rules


def plot_membership_functions(save_path=None):
    if save_path is None:
        save_path = os.path.join(BASE_DIR, 'results', 'grafik_fungsi_keanggotaan_fuzzy.png')
    _, (eR, eG, eB), (dM, dK, dB), _ = create_fuzzy_color_controller()

    fig, axes = plt.subplots(2, 2, figsize=(13.5, 8.2))

    # Input Error MFs
    for term in ['VLN', 'LN', 'SN', 'Z', 'P']:
        axes[0, 0].plot(eR.universe, eR[term].mf, label=term, linewidth=2.0)
    axes[0, 0].set_title('Fungsi Keanggotaan Input Error (eR, eG, eB)', fontsize=11.5, fontweight='bold')
    axes[0, 0].set_xlabel('Error RGB (e = Target - Terkoreksi ANN)')
    axes[0, 0].set_ylabel('Derajat Keanggotaan (μ)')
    axes[0, 0].grid(True, linestyle=':', alpha=0.6)
    axes[0, 0].legend(ncol=2, fontsize=9)

    outputs = [
        (axes[0, 1], dM, 'Fungsi Keanggotaan Output Tetes Merah (dM)', 'Volume Tetes Merah (tetes/langkah)'),
        (axes[1, 0], dK, 'Fungsi Keanggotaan Output Tetes Kuning (dK)', 'Volume Tetes Kuning (tetes/langkah)'),
        (axes[1, 1], dB, 'Fungsi Keanggotaan Output Tetes Biru (dB)', 'Volume Tetes Biru (tetes/langkah)'),
    ]
    for ax, out_var, title, xlabel in outputs:
        for term in ['Z', 'S', 'M', 'L']:
            ax.plot(out_var.universe, out_var[term].mf, label=term, linewidth=2.0)
        ax.set_title(title, fontsize=11.5, fontweight='bold')
        ax.set_xlabel(xlabel)
        ax.set_ylabel('Derajat Keanggotaan (μ)')
        ax.grid(True, linestyle=':', alpha=0.6)
        ax.legend(fontsize=9.5)

    plt.suptitle('Desain Kontroler Fuzzy Logic Mamdani 3-Input 3-Output (CPMK-3)', fontsize=14, fontweight='bold')
    plt.tight_layout()
    plt.savefig(save_path, dpi=300, bbox_inches='tight')
    plt.close()
    print(f"Fuzzy membership plots saved to: {save_path}")


if __name__ == '__main__':
    plot_membership_functions()
    sim, ants, _, rules = create_fuzzy_color_controller()
    print(f"Total aturan Mamdani: {len(rules)} aturan")

    test_errors = [
        (-30, -105, -205),   # Target Oranye dari air bening -> dominan K & M, B=0
        (-180, -110, -170),  # Target Hijau dari air bening -> dominan B & K, M=0
        (-125, -185, -135),  # Target Ungu dari air bening -> dominan M & B, K=0
        (0, 0, 0),           # On target -> All 0
        (30, 20, 10),        # Over-saturated -> All 0
    ]
    print("\n--- TEST KONTROLER FUZZY MAMDANI ---")
    for er, eg, eb in test_errors:
        raw, discrete, active = compute_fuzzy_drops(sim, er, eg, eb, antecedents=ants)
        top_r = ', '.join(f"{lbl.split(':')[0]}({a:.2f})" for lbl, a in active[:4])
        print(
            f"Error ({er:4d}, {eg:4d}, {eb:4d}) -> "
            f"Raw: M={raw[0]:.2f}, K={raw[1]:.2f}, B={raw[2]:.2f} => "
            f"Diskrit: M={discrete[0]}, K={discrete[1]}, B={discrete[2]} | Aktif: {top_r}"
        )
