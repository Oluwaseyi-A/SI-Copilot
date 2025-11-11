# tools.py
import math
import os
from typing import Dict, Any, Tuple

def hammerstad_microstrip_width(Z0_target: float, Er: float, h_mm: float, w_guess_mm: float = None) -> Dict[str, Any]:
    """
    Compute microstrip width for target Z0 (Ohm) using Hammerstad approx.
    Return dict: {w_mm, w_h, eps_eff, Z0_calc}
    """

    # Helper: compute Z0 for given w
    def Z0_from_w(w_mm: float) -> Tuple[float, float]:
        wh = w_mm / h_mm
        if wh <= 1.0:
            eps_eff = (Er + 1)/2.0 + (Er - 1)/2.0 * (1.0 / math.sqrt(1.0 + 12.0/wh)) + 0.04 * (1 - wh)**2
            Z0 = (60.0 / math.sqrt(eps_eff)) * math.log(8.0/wh + 0.25*wh)
        else:
            eps_eff = (Er + 1)/2.0 + (Er - 1)/2.0 * (1.0 / math.sqrt(1.0 + 12.0/wh))
            Z0 = (120.0 * math.pi) / (math.sqrt(eps_eff) * (wh + 1.393 + 0.667 * math.log(wh + 1.444)))
        return Z0, eps_eff

    # Search for w by scanning reasonable range (0.01 mm to 20 mm)
    best = None
    for w_hundredth_mm in range(1, 2000):   # 0.01 mm .. 20 mm
        w = w_hundredth_mm / 100.0
        Z0, eps = Z0_from_w(w)
        err = abs(Z0 - Z0_target)
        if best is None or err < best[0]:
            best = (err, w, Z0, eps)
    err, w_best, Z0_best, eps_best = best

    return {
        "w_mm": round(w_best, 4),
        "w_h": round(w_best / h_mm, 4),
        "eps_eff": round(eps_best, 6),
        "Z0_calc": round(Z0_best, 6),
        "error_ohm": round(err, 6)
    }

def analyze_sparam_csv(csv_path: str, center_freq_ghz: float):
    """
    Given path to CSV with columns: "Freq [GHz]","dB(S(1,1)) []","dB(S(2,1)) []"
    Return measured S11, S21 at closest frequency to center_freq_ghz
    """
    if not os.path.exists(csv_path):
        raise FileNotFoundError(csv_path)

    import pandas as pd
    df = pd.read_csv(csv_path)
    # normalize column names
    cols = [c.strip() for c in df.columns]
    df.columns = cols
    # find closest freq
    key_freq_col = None
    for c in df.columns:
        if "Freq" in c:
            key_freq_col = c
            break
    if key_freq_col is None:
        raise ValueError("CSV missing frequency column")

    freq_vals = df[key_freq_col].values
    import numpy as np
    idx = (np.abs(freq_vals - center_freq_ghz)).argmin()
    # heuristics for s11/s21 columns
    s11_col = None
    s21_col = None
    for c in df.columns:
        if "S(1,1)" in c or "S(1, 1)" in c:
            s11_col = c
        if "S(2,1)" in c or "S(2, 1)" in c:
            s21_col = c
    if s11_col is None: s11_col = df.columns[1]
    if s21_col is None: s21_col = df.columns[2]

    s11 = float(df.iloc[idx][s11_col])
    s21 = float(df.iloc[idx][s21_col])
    f = float(df.iloc[idx][key_freq_col])
    return {"freq_ghz": float(f), "s11_db": s11, "s21_db": s21}
