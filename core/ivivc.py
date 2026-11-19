"""
Module Thiết lập và Phân tích Tương quan In Vitro - In Vivo (IVIVC) cho cả 4 Mức:
- Mức A (Level A): Đồng bộ hóa thời gian qua Đồ thị Levy (Levy Plot) + Tương quan Điểm - Điểm (Point-to-Point)
  hỗ trợ cả Hồi quy Tuyến tính (Linear) và các Phương trình Phi tuyến (Đa thức Bậc 2/3, Lũy thừa Power,
  Bão hòa Michaelis-Menten, Tiệm cận Mũ Exponential Saturation, Sigmoid / Hill - Polli 1996).
- Mức B (Level B): Tương quan Thời gian Lưu / Hấp thu Trung bình Thống kê (MRT_oral & MAT_vivo theo MDT_vitro)
  với bộ phương trình Tuyến tính, Lũy thừa, Lôgarit, Hàm Mũ, Bão hòa Michaelis-Menten và Đa thức Bậc 2.
- Mức C Đơn điểm & Đa điểm (Single & Multiple Level C): Tương quan giữa % Hòa tan tại một hoặc nhiều thời điểm
  với C_max, AUC_0-t, AUC_0-inf theo các phương trình Tuyến tính và Phi tuyến.
- Mức D (Level D): Tương quan Thứ bậc (Rank-Order Correlation: Spearman's rho & Kendall's tau).
"""

from typing import Dict, Any, List, Optional
import numpy as np
import pandas as pd
from scipy import stats
from scipy.interpolate import PchipInterpolator
from scipy.optimize import least_squares

from core.dissolution import evaluate_dissolution_model, invert_dissolution_model
from core.metrics import compute_gof_metrics as compute_regression_metrics


LEVEL_A_MODEL_NAMES = [
    "Tuyến tính (Linear: Y = β0 + β1·X)",
    "Đa thức Bậc 2 (Quadratic: Y = β0 + β1·X + β2·X²)",
    "Đa thức Bậc 3 (Cubic: Y = β0 + β1·X + β2·X² + β3·X³)",
    "Lũy thừa (Power: Y = α·X^β + γ)",
    "Bão hòa Michaelis-Menten (Y = Vmax·X / (Km + X))",
    "Tiệm cận Mũ (Exp Saturation: Y = Ymax·(1 - e^(-k·X)) + Y0)",
    "Sigmoid / Hill (Polli 1996: Y = Ymax·X^γ / (X50^γ + X^γ))",
]

LEVY_MODEL_NAMES = [
    "Tuyến tính (Linear: t_vivo = a + b·t_vitro)",
    "Đa thức Bậc 2 (Quadratic: t_vivo = a + b1·t_vitro + b2·t_vitro²)",
    "Lũy thừa (Power: t_vivo = a + b·t_vitro^c)",
]

LEVEL_BC_MODEL_NAMES = [
    "Tuyến tính (Linear: Y = β0 + β1·X)",
    "Lũy thừa (Power: Y = α·X^β)",
    "Lôgarit (Logarithmic: Y = β0 + β1·ln(X))",
    "Hàm Mũ (Exponential: Y = α·e^(β·X))",
    "Bão hòa Michaelis-Menten (Y = Ymax·X / (Km + X))",
    "Đa thức Bậc 2 (Quadratic: Y = β0 + β1·X + β2·X²)",
]

IVIVC_RESPONSE_MODES: Dict[str, str] = {
    "normalized_f_abs": "Chuẩn hóa %F_abs(t) (0–100%) + F_tb trung bình (Chuẩn mặc định khi F tương đương)",
    "dose_fraction_tcutoff": "Theo % Liều hấp thu %F(t) + Giới hạn thời gian hấp thu T_cutoff (Khi F phụ thuộc tốc độ nhả)",
}


def normalize_ivivc_response_mode(mode_val: Any) -> str:
    """Chuẩn hóa mã hoặc nhãn hiển thị của chế độ biến đáp ứng In Vivo."""
    s = str(mode_val or "").strip()
    if s == "dose_fraction_tcutoff" or "T_cutoff" in s or "%F(t)" in s:
        return "dose_fraction_tcutoff"
    return "normalized_f_abs"


def linear_regression_with_ci(x: np.ndarray, y: np.ndarray, confidence: float = 0.95) -> Dict[str, Any]:
    """
    Thực hiện hồi quy tuyến tính Y = slope * X + intercept kèm khoảng tin cậy 95% (95% CI),
    R^2, R^2_adj, p-value, sai số chuẩn (SE) và dải băng dự đoán trên lưới mịn.
    """
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    mask = np.isfinite(x) & np.isfinite(y)
    x = x[mask]
    y = y[mask]
    n = len(x)

    if n < 2 or np.allclose(x, x[0]):
        return {
            "model_name": "Tuyến tính (Linear: Y = β0 + β1·X)",
            "model_code": "linear",
            "n_params": 2,
            "params": {"intercept": 0.0, "slope": 1.0},
            "slope": 1.0,
            "intercept": 0.0,
            "r_value": 0.0,
            "R2": 0.0,
            "R2_adj": 0.0,
            "WSS": 0.0,
            "AIC": np.nan,
            "BIC": np.nan,
            "p_value": 1.0,
            "std_err": 0.0,
            "slope_ci": (1.0, 1.0),
            "intercept_ci": (0.0, 0.0),
            "formula_text": "Y = 1.0000·X + 0.0000",
            "formula_latex": r"Y = 1.0000 \cdot X + 0.0000",
            "x_grid": np.linspace(0, 100, 100),
            "y_grid": np.linspace(0, 100, 100),
            "ci_lower_grid": np.linspace(0, 100, 100),
            "ci_upper_grid": np.linspace(0, 100, 100),
            "residuals": np.zeros_like(x),
            "y_pred": y.copy(),
        }

    res = stats.linregress(x, y)
    slope = float(res.slope)
    intercept = float(res.intercept)
    r_val = float(res.rvalue)
    r2 = float(r_val ** 2)
    p_val = float(res.pvalue)
    se_slope = float(res.stderr) if res.stderr is not None else 0.0

    y_pred = intercept + slope * x
    residuals = y - y_pred
    dof = max(n - 2, 1)
    s_err = np.sqrt(np.sum(residuals ** 2) / dof)
    t_crit = float(stats.t.ppf((1.0 + confidence) / 2.0, dof)) if n > 2 else 1.96

    x_mean = float(np.mean(x))
    s_xx = float(np.sum((x - x_mean) ** 2))
    se_intercept = s_err * np.sqrt(1.0 / n + (x_mean ** 2) / max(s_xx, 1e-12))

    slope_ci = (slope - t_crit * se_slope, slope + t_crit * se_slope)
    intercept_ci = (intercept - t_crit * se_intercept, intercept + t_crit * se_intercept)

    reg_metrics = compute_regression_metrics(y, y_pred, n_params=2)
    r2_adj = float(reg_metrics["R2_adj"]) if np.isfinite(reg_metrics["R2_adj"]) else r2

    x_min, x_max = float(np.min(x)), float(np.max(x))
    span = max(x_max - x_min, 1.0)
    x_grid = np.linspace(max(0.0, x_min - 0.02 * span), x_max + 0.02 * span, 100)
    y_grid = intercept + slope * x_grid

    if n > 2 and s_xx > 1e-12:
        ci_band = t_crit * s_err * np.sqrt(1.0 / n + ((x_grid - x_mean) ** 2) / s_xx)
    else:
        ci_band = np.zeros_like(x_grid)

    sign_str = "+" if intercept >= 0 else "-"
    formula_text = f"Y = {slope:.4f}·X {sign_str} {abs(intercept):.4f}"
    formula_latex = rf"Y = {slope:.4f} \cdot X {sign_str} {abs(intercept):.4f}"

    return {
        "model_name": "Tuyến tính (Linear: Y = β0 + β1·X)",
        "model_code": "linear",
        "n_params": 2,
        "params": {"intercept": intercept, "slope": slope},
        "slope": slope,
        "intercept": intercept,
        "r_value": r_val,
        "R2": r2,
        "R2_adj": r2_adj,
        "WSS": float(reg_metrics["WSS"]),
        "AIC": float(reg_metrics["AIC"]) if np.isfinite(reg_metrics["AIC"]) else np.nan,
        "BIC": float(reg_metrics["BIC"]) if np.isfinite(reg_metrics["BIC"]) else np.nan,
        "p_value": p_val,
        "std_err": se_slope,
        "slope_ci": slope_ci,
        "intercept_ci": intercept_ci,
        "formula_text": formula_text,
        "formula_latex": formula_latex,
        "x_grid": x_grid,
        "y_grid": y_grid,
        "ci_lower_grid": y_grid - ci_band,
        "ci_upper_grid": y_grid + ci_band,
        "residuals": residuals,
        "y_pred": y_pred,
    }


def evaluate_ivivc_correlation(model_info: Dict[str, Any], x_vals: np.ndarray) -> np.ndarray:
    """
    Tính giá trị đầu ra Y từ phương trình tương quan IVIVC (Tuyến tính hoặc Phi tuyến) tại mảng X.
    Hỗ trợ đầy đủ cho cả Level A, Level B, Level C và Levy Plot.
    """
    x = np.asarray(x_vals, dtype=float)
    code = model_info.get("model_code", "linear")
    p = model_info.get("params", {})

    if code == "linear":
        b0 = float(p.get("intercept", model_info.get("intercept", 0.0)))
        b1 = float(p.get("slope", model_info.get("slope", 1.0)))
        return b0 + b1 * x

    if code == "quadratic":
        b0 = float(p.get("b0", 0.0))
        b1 = float(p.get("b1", 1.0))
        b2 = float(p.get("b2", 0.0))
        return b0 + b1 * x + b2 * (x ** 2)

    if code == "cubic":
        b0 = float(p.get("b0", 0.0))
        b1 = float(p.get("b1", 1.0))
        b2 = float(p.get("b2", 0.0))
        b3 = float(p.get("b3", 0.0))
        return b0 + b1 * x + b2 * (x ** 2) + b3 * (x ** 3)

    if code == "power_shifted":
        alpha = float(p.get("alpha", 1.0))
        beta = float(p.get("beta", 1.0))
        gamma = float(p.get("gamma", 0.0))
        x_pos = np.maximum(x, 0.0)
        return alpha * (x_pos ** beta) + gamma

    if code == "power":
        alpha = float(p.get("alpha", 1.0))
        beta = float(p.get("beta", 1.0))
        x_pos = np.maximum(x, 1e-9)
        return alpha * (x_pos ** beta)

    if code == "logarithmic":
        b0 = float(p.get("b0", 0.0))
        b1 = float(p.get("b1", 1.0))
        x_pos = np.maximum(x, 1e-6)
        return b0 + b1 * np.log(x_pos)

    if code == "exponential":
        alpha = float(p.get("alpha", 1.0))
        beta = float(p.get("beta", 0.01))
        return alpha * np.exp(np.clip(beta * x, -50.0, 50.0))

    if code == "michaelis_menten":
        vmax = float(p.get("Vmax", 100.0))
        km = max(float(p.get("Km", 50.0)), 1e-6)
        x_pos = np.maximum(x, 0.0)
        return (vmax * x_pos) / (km + x_pos)

    if code == "exp_saturation":
        ymax = float(p.get("Ymax", 100.0))
        k = max(float(p.get("k", 0.02)), 1e-6)
        y0 = float(p.get("Y0", 0.0))
        x_pos = np.maximum(x, 0.0)
        return ymax * (1.0 - np.exp(-k * x_pos)) + y0

    if code == "sigmoid_hill":
        ymax = float(p.get("Ymax", 100.0))
        x50 = max(float(p.get("X50", 50.0)), 1e-6)
        gamma = max(float(p.get("gamma", 1.5)), 0.1)
        x_pos = np.maximum(x, 0.0)
        num = ymax * (x_pos ** gamma)
        den = (x50 ** gamma) + (x_pos ** gamma)
        return num / np.maximum(den, 1e-12)

    # Fallback về tuyến tính
    b0 = float(model_info.get("intercept", 0.0))
    b1 = float(model_info.get("slope", 1.0))
    return b0 + b1 * x


def physical_absorption_fraction(
    dissolution_pct: np.ndarray,
    level_a_model_info: Optional[Dict[str, Any]] = None,
    slope: float = 1.0,
    intercept: float = 0.0,
) -> np.ndarray:
    """Map cumulative dissolution to a physically bounded cumulative absorption fraction.

    Unconstrained Level A regressions may have a nonzero intercept, although
    release-dependent absorption must start at zero. Subtract the regression
    value at zero release and rescale its *increment* so that complete release
    retains the predicted terminal fraction (bounded to 0..100%). This is a
    boundary correction of the fitted correlation, not an artificial lag.

    A negative Levy time intercept can map t_vivo=0 onto positive in-vitro
    dissolution. In that case, re-reference the increment to the *initial*
    mapped release rather than introducing a bolus from a time-axis mismatch.
    """
    dissolution = np.asarray(dissolution_pct, dtype=float)
    if dissolution.ndim != 1 or dissolution.size == 0 or not np.all(np.isfinite(dissolution)):
        raise ValueError("Dissolution must be a non-empty finite 1D profile.")
    dissolution = np.maximum.accumulate(np.clip(dissolution, 0.0, 100.0))

    if isinstance(level_a_model_info, dict) and "model_code" in level_a_model_info:
        raw = evaluate_ivivc_correlation(level_a_model_info, dissolution)
        origin = float(evaluate_ivivc_correlation(level_a_model_info, np.array([0.0]))[0])
        terminal_raw = float(evaluate_ivivc_correlation(level_a_model_info, np.array([100.0]))[0])
    else:
        raw = float(slope) * dissolution + float(intercept)
        origin = float(intercept)
        terminal_raw = 100.0 * float(slope) + float(intercept)

    if not np.all(np.isfinite(raw)) or not np.isfinite(origin) or not np.isfinite(terminal_raw):
        raise ValueError("Level A correlation produced non-finite absorption percentages.")

    # At t=0, any positive fitted intercept or time-axis offset is a baseline,
    # not a known, instantaneous dose entering systemic circulation.
    baseline = max(origin, float(raw[0]))
    terminal = float(np.clip(terminal_raw, 0.0, 100.0))
    dynamic_range = terminal_raw - baseline
    if terminal <= 0.0 or dynamic_range <= 1e-10:
        return np.zeros_like(dissolution)

    result = terminal * np.maximum(raw - baseline, 0.0) / dynamic_range
    result = np.maximum.accumulate(np.clip(result, 0.0, terminal))
    result[0] = 0.0
    return result


def describe_effective_level_a_mapping(
    level_a_model_info: Optional[Dict[str, Any]] = None,
    slope: float = 1.0,
    intercept: float = 0.0,
    is_dose_mode: bool = False,
) -> Dict[str, Any]:
    """Describe the effective boundary-adjusted Level A mapping equation after F_abs(0)=0 enforcement."""
    if isinstance(level_a_model_info, dict) and "model_code" in level_a_model_info:
        origin = float(evaluate_ivivc_correlation(level_a_model_info, np.array([0.0]))[0])
        terminal_raw = float(evaluate_ivivc_correlation(level_a_model_info, np.array([100.0]))[0])
        raw_latex = str(level_a_model_info.get("formula_latex", ""))
        raw_text = str(level_a_model_info.get("formula_text", ""))
    else:
        origin = float(intercept)
        terminal_raw = 100.0 * float(slope) + float(intercept)
        raw_latex = rf"\%F_{{abs}} = {float(slope):.4f}\cdot \%F_{{diss}} + {float(intercept):.3f}"
        raw_text = f"%F_abs = {float(slope):.4f}*%F_diss + {float(intercept):.3f}"

    baseline = float(origin)
    terminal = float(np.clip(terminal_raw, 0.0, 100.0))
    dynamic_range = float(terminal_raw - baseline)
    boundary_applied = bool(abs(origin) > 1e-4 or terminal_raw > 100.0 + 1e-4 or terminal_raw < -1e-4)

    y_sym = r"\%F" if is_dose_mode else r"\%F_{abs}"
    if boundary_applied and dynamic_range > 1e-10 and terminal > 0.0:
        eff_latex = (
            rf"{y_sym}^{{\text{{eff}}}}(\%F_{{diss}}) = "
            rf"{terminal:.2f} \cdot \frac{{\max\left(f_{{\text{{raw}}}}(\%F_{{diss}}) - ({baseline:.3f}),\, 0\right)}}{{{dynamic_range:.3f}}}"
        )
        eff_text = (
            f"{'%F' if is_dose_mode else '%F_abs'}_eff = "
            f"{terminal:.2f} * max(f_raw - ({baseline:.3f}), 0) / {dynamic_range:.3f}"
        )
    else:
        eff_latex = raw_latex.replace(r"\%F_{abs}", y_sym) if is_dose_mode else raw_latex
        eff_text = raw_text

    return {
        "boundary_correction_applied": boundary_applied,
        "origin": origin,
        "terminal_raw": terminal_raw,
        "terminal_capped": terminal,
        "raw_equation_latex": raw_latex,
        "effective_equation_latex": eff_latex,
        "effective_equation_text": eff_text,
    }


def _build_nonlinear_model_result(
    model_name: str,
    model_code: str,
    params: Dict[str, float],
    n_params: int,
    x: np.ndarray,
    y: np.ndarray,
    formula_text: str,
    formula_latex: str,
    confidence: float = 0.95,
) -> Dict[str, Any]:
    """Đóng gói kết quả khớp mô hình phi tuyến kèm dải tin cậy xấp xỉ và các chỉ số thống kê."""
    temp_info = {"model_code": model_code, "params": params}
    y_pred = evaluate_ivivc_correlation(temp_info, x)
    residuals = y - y_pred
    n = len(x)
    reg_metrics = compute_regression_metrics(y, y_pred, n_params=n_params)

    r2 = float(reg_metrics["R2"]) if np.isfinite(reg_metrics["R2"]) else 0.0
    r2_adj = float(reg_metrics["R2_adj"]) if np.isfinite(reg_metrics["R2_adj"]) else r2
    wss = float(reg_metrics["WSS"])
    aic = float(reg_metrics["AIC"]) if np.isfinite(reg_metrics["AIC"]) else np.nan
    bic = float(reg_metrics["BIC"]) if np.isfinite(reg_metrics["BIC"]) else np.nan

    # Tính p-value tương đương từ kiểm định F của mô hình hồi quy
    dof_res = max(n - n_params, 1)
    dof_mod = max(n_params - 1, 1)
    tss = float(np.sum((y - np.mean(y)) ** 2))
    ess = max(tss - wss, 0.0)
    if n > n_params and wss > 1e-12 and tss > 1e-12:
        f_stat = (ess / dof_mod) / (wss / dof_res)
        p_val = float(1.0 - stats.f.cdf(max(f_stat, 0.0), dof_mod, dof_res))
    else:
        p_val = 0.0 if r2 > 0.99 else 1.0

    x_min, x_max = float(np.min(x)), float(np.max(x))
    span = max(x_max - x_min, 1.0)
    x_grid = np.linspace(max(0.0, x_min - 0.02 * span), x_max + 0.02 * span, 100)
    y_grid = evaluate_ivivc_correlation(temp_info, x_grid)

    s_err = np.sqrt(wss / dof_res) if n > n_params else 0.0
    t_crit = float(stats.t.ppf((1.0 + confidence) / 2.0, dof_res)) if n > n_params else 1.96
    x_mean = float(np.mean(x))
    s_xx = float(np.sum((x - x_mean) ** 2))
    if n > n_params and s_xx > 1e-12:
        ci_band = t_crit * s_err * np.sqrt(1.0 / n + ((x_grid - x_mean) ** 2) / s_xx)
    else:
        ci_band = np.zeros_like(x_grid)

    # Tương thích ngược với các thuộc tính slope / intercept (xấp xỉ tuyến tính cục bộ)
    lin_fallback = stats.linregress(x, y) if n >= 2 and not np.allclose(x, x[0]) else None
    slope_equiv = float(lin_fallback.slope) if lin_fallback is not None else 1.0
    intercept_equiv = float(lin_fallback.intercept) if lin_fallback is not None else 0.0
    if n >= 2 and np.std(x) > 1e-12 and np.std(y) > 1e-12:
        r_sign = -1.0 if float(np.corrcoef(x, y)[0, 1]) < 0.0 else 1.0
    else:
        r_sign = 1.0

    return {
        "model_name": model_name,
        "model_code": model_code,
        "n_params": n_params,
        "params": params,
        "slope": slope_equiv,
        "intercept": intercept_equiv,
        "r_value": float(r_sign * np.sqrt(max(r2, 0.0))),
        "R2": r2,
        "R2_adj": r2_adj,
        "WSS": wss,
        "AIC": aic,
        "BIC": bic,
        "p_value": p_val,
        "std_err": float(s_err),
        "slope_ci": (slope_equiv, slope_equiv),
        "intercept_ci": (intercept_equiv, intercept_equiv),
        "formula_text": formula_text,
        "formula_latex": formula_latex,
        "x_grid": x_grid,
        "y_grid": y_grid,
        "ci_lower_grid": y_grid - ci_band,
        "ci_upper_grid": y_grid + ci_band,
        "residuals": residuals,
        "y_pred": y_pred,
    }


def fit_level_a_models(x: np.ndarray, y: np.ndarray) -> Dict[str, Any]:
    """
    Khớp đồng thời 7 phương trình tương quan Mức A (1 Tuyến tính + 6 Phi tuyến):
    1. Tuyến tính (Linear): Y = β0 + β1·X
    2. Đa thức Bậc 2 (Quadratic): Y = β0 + β1·X + β2·X²
    3. Đa thức Bậc 3 (Cubic): Y = β0 + β1·X + β2·X² + β3·X³
    4. Lũy thừa (Power / Allometric - Dunne 1997): Y = α·X^β + γ
    5. Bão hòa Michaelis-Menten (Hyperbolic Saturation): Y = Vmax·X / (Km + X)
    6. Tiệm cận Mũ (Exponential Saturation): Y = Ymax·(1 - e^(-k·X)) + Y0
    7. Sigmoid / Hill (Polli 1996): Y = Ymax·X^γ / (X50^γ + X^γ)
    """
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    mask = np.isfinite(x) & np.isfinite(y)
    x = x[mask]
    y = y[mask]
    n = len(x)

    models: Dict[str, Dict[str, Any]] = {}

    # 1. Tuyến tính (Linear)
    lin_res = linear_regression_with_ci(x, y)
    models[LEVEL_A_MODEL_NAMES[0]] = lin_res

    if n < 4 or np.allclose(x, x[0]):
        for m_name in LEVEL_A_MODEL_NAMES[1:]:
            cp = dict(lin_res)
            cp["model_name"] = m_name
            models[m_name] = cp
        summary_df = _create_models_comparison_df(models)
        return {"models": models, "summary_df": summary_df, "best_model_name": LEVEL_A_MODEL_NAMES[0]}

    # 2. Đa thức Bậc 2 (Quadratic): Y = b0 + b1*X + b2*X^2
    try:
        coefs2 = np.polyfit(x, y, 2)
        b2, b1, b0 = float(coefs2[0]), float(coefs2[1]), float(coefs2[2])
        txt2 = f"Y = {b0:.3f} + {b1:.4f}·X + ({b2:.5f})·X²"
        lat2 = rf"\%F_{{abs}} = {b0:.3f} + {b1:.4f}\cdot \%F_{{diss}} + ({b2:.5f})\cdot \%F_{{diss}}^2"
        models[LEVEL_A_MODEL_NAMES[1]] = _build_nonlinear_model_result(
            model_name=LEVEL_A_MODEL_NAMES[1],
            model_code="quadratic",
            params={"b0": b0, "b1": b1, "b2": b2},
            n_params=3,
            x=x,
            y=y,
            formula_text=txt2,
            formula_latex=lat2,
        )
    except Exception:
        models[LEVEL_A_MODEL_NAMES[1]] = dict(lin_res, model_name=LEVEL_A_MODEL_NAMES[1])

    # 3. Đa thức Bậc 3 (Cubic): Y = b0 + b1*X + b2*X^2 + b3*X^3
    try:
        coefs3 = np.polyfit(x, y, 3)
        b3, b2, b1, b0 = float(coefs3[0]), float(coefs3[1]), float(coefs3[2]), float(coefs3[3])
        txt3 = f"Y = {b0:.3f} + {b1:.4f}·X + ({b2:.5f})·X² + ({b3:.6f})·X³"
        lat3 = rf"\%F_{{abs}} = {b0:.3f} + {b1:.4f}\cdot \%F_{{diss}} + ({b2:.5f})\cdot \%F_{{diss}}^2 + ({b3:.6f})\cdot \%F_{{diss}}^3"
        models[LEVEL_A_MODEL_NAMES[2]] = _build_nonlinear_model_result(
            model_name=LEVEL_A_MODEL_NAMES[2],
            model_code="cubic",
            params={"b0": b0, "b1": b1, "b2": b2, "b3": b3},
            n_params=4,
            x=x,
            y=y,
            formula_text=txt3,
            formula_latex=lat3,
        )
    except Exception:
        models[LEVEL_A_MODEL_NAMES[2]] = dict(lin_res, model_name=LEVEL_A_MODEL_NAMES[2])

    # 4. Lũy thừa (Power): Y = alpha * X^beta + gamma
    try:
        x_pos = np.maximum(x, 0.0)
        res_pow = least_squares(
            lambda p: (p[0] * (x_pos ** p[1]) + p[2]) - y,
            x0=[max(lin_res["slope"], 0.1), 1.0, lin_res["intercept"]],
            bounds=([1e-5, 0.1, -30.0], [200.0, 4.0, 50.0]),
            max_nfev=2000,
        )
        alpha_p, beta_p, gamma_p = float(res_pow.x[0]), float(res_pow.x[1]), float(res_pow.x[2])
        sign_g = "+" if gamma_p >= 0 else "-"
        txt_p = f"Y = {alpha_p:.4f}·X^{beta_p:.4f} {sign_g} {abs(gamma_p):.3f}"
        lat_p = rf"\%F_{{abs}} = {alpha_p:.4f}\cdot (\%F_{{diss}})^{{{beta_p:.4f}}} {sign_g} {abs(gamma_p):.3f}"
        models[LEVEL_A_MODEL_NAMES[3]] = _build_nonlinear_model_result(
            model_name=LEVEL_A_MODEL_NAMES[3],
            model_code="power_shifted",
            params={"alpha": alpha_p, "beta": beta_p, "gamma": gamma_p},
            n_params=3,
            x=x,
            y=y,
            formula_text=txt_p,
            formula_latex=lat_p,
        )
    except Exception:
        models[LEVEL_A_MODEL_NAMES[3]] = dict(lin_res, model_name=LEVEL_A_MODEL_NAMES[3])

    y_max_obs = max(float(np.max(y)) if len(y) else 100.0, 10.0)
    fmax_low = max(0.5 * y_max_obs, 5.0)
    fmax_init = max(1.2 * y_max_obs, 20.0)

    # 5. Bão hòa Michaelis-Menten: Y = Vmax * X / (Km + X)
    try:
        x_pos = np.maximum(x, 0.0)
        res_mm = least_squares(
            lambda p: (p[0] * x_pos / (p[1] + x_pos)) - y,
            x0=[max(fmax_init, fmax_low + 1.0), 100.0],
            bounds=([fmax_low, 5.0], [5000.0, 5000.0]),
            max_nfev=2000,
        )
        vmax_m, km_m = float(res_mm.x[0]), float(res_mm.x[1])
        txt_mm = f"Y = ({vmax_m:.2f}·X) / ({km_m:.2f} + X)"
        lat_mm = rf"\%F_{{abs}} = \frac{{{vmax_m:.2f} \cdot \%F_{{diss}}}}{{{km_m:.2f} + \%F_{{diss}}}}"
        models[LEVEL_A_MODEL_NAMES[4]] = _build_nonlinear_model_result(
            model_name=LEVEL_A_MODEL_NAMES[4],
            model_code="michaelis_menten",
            params={"Vmax": vmax_m, "Km": km_m},
            n_params=2,
            x=x,
            y=y,
            formula_text=txt_mm,
            formula_latex=lat_mm,
        )
    except Exception:
        models[LEVEL_A_MODEL_NAMES[4]] = dict(lin_res, model_name=LEVEL_A_MODEL_NAMES[4])

    # 6. Tiệm cận Mũ (Exponential Saturation): Y = Ymax * (1 - exp(-k * X)) + Y0
    try:
        x_pos = np.maximum(x, 0.0)
        res_es = least_squares(
            lambda p: (p[0] * (1.0 - np.exp(-p[1] * x_pos)) + p[2]) - y,
            x0=[max(fmax_init, fmax_low + 1.0), 0.01, 0.0],
            bounds=([fmax_low, 1e-4, -25.0], [5000.0, 0.5, 40.0]),
            max_nfev=2000,
        )
        ymax_e, k_e, y0_e = float(res_es.x[0]), float(res_es.x[1]), float(res_es.x[2])
        sign_y0 = "+" if y0_e >= 0 else "-"
        txt_es = f"Y = {ymax_e:.2f}·(1 - e^(-{k_e:.4f}·X)) {sign_y0} {abs(y0_e):.3f}"
        lat_es = rf"\%F_{{abs}} = {ymax_e:.2f}\cdot\left(1 - e^{{-{k_e:.4f}\cdot \%F_{{diss}}}}\right) {sign_y0} {abs(y0_e):.3f}"
        models[LEVEL_A_MODEL_NAMES[5]] = _build_nonlinear_model_result(
            model_name=LEVEL_A_MODEL_NAMES[5],
            model_code="exp_saturation",
            params={"Ymax": ymax_e, "k": k_e, "Y0": y0_e},
            n_params=3,
            x=x,
            y=y,
            formula_text=txt_es,
            formula_latex=lat_es,
        )
    except Exception:
        models[LEVEL_A_MODEL_NAMES[5]] = dict(lin_res, model_name=LEVEL_A_MODEL_NAMES[5])

    # 7. Sigmoid / Hill (Polli 1996): Y = Ymax * X^gamma / (X50^gamma + X^gamma)
    try:
        x_pos = np.maximum(x, 0.0)
        res_hill = least_squares(
            lambda p: (p[0] * (x_pos ** p[2]) / np.maximum((p[1] ** p[2]) + (x_pos ** p[2]), 1e-12)) - y,
            x0=[min(max(fmax_init, fmax_low + 1.0), 2400.0), 55.0, 1.3],
            bounds=([fmax_low, 5.0, 0.3], [2500.0, 1500.0, 5.0]),
            max_nfev=2500,
        )
        ymax_h, x50_h, gam_h = float(res_hill.x[0]), float(res_hill.x[1]), float(res_hill.x[2])
        txt_h = f"Y = ({ymax_h:.2f}·X^{gam_h:.3f}) / ({x50_h:.2f}^{gam_h:.3f} + X^{gam_h:.3f})"
        lat_h = rf"\%F_{{abs}} = \frac{{{ymax_h:.2f}\cdot (\%F_{{diss}})^{{{gam_h:.3f}}}}}{{{x50_h:.2f}^{{{gam_h:.3f}}} + (\%F_{{diss}})^{{{gam_h:.3f}}}}}"
        models[LEVEL_A_MODEL_NAMES[6]] = _build_nonlinear_model_result(
            model_name=LEVEL_A_MODEL_NAMES[6],
            model_code="sigmoid_hill",
            params={"Ymax": ymax_h, "X50": x50_h, "gamma": gam_h},
            n_params=3,
            x=x,
            y=y,
            formula_text=txt_h,
            formula_latex=lat_h,
        )
    except Exception:
        models[LEVEL_A_MODEL_NAMES[6]] = dict(lin_res, model_name=LEVEL_A_MODEL_NAMES[6])

    summary_df = _create_models_comparison_df(models)
    best_name = str(summary_df.loc[summary_df["Tối ưu (AIC)"] == "★ Tối ưu nhất", "Dạng Phương trình Tương quan"].iloc[0])
    return {"models": models, "summary_df": summary_df, "best_model_name": best_name}


def fit_levy_scaling_models(t_vitro: np.ndarray, t_vivo: np.ndarray) -> Dict[str, Any]:
    """
    Khớp các phương trình co giãn thang thời gian Levy Plot (t_vivo theo t_vitro):
    1. Tuyến tính (Linear): t_vivo = a + b * t_vitro
    2. Đa thức Bậc 2 (Quadratic): t_vivo = a + b1 * t_vitro + b2 * t_vitro^2
    3. Lũy thừa (Power): t_vivo = a + b * (t_vitro)^c
    """
    x = np.asarray(t_vitro, dtype=float)
    y = np.asarray(t_vivo, dtype=float)
    mask = np.isfinite(x) & np.isfinite(y)
    x = x[mask]
    y = y[mask]

    models: Dict[str, Dict[str, Any]] = {}
    lin = linear_regression_with_ci(x, y)
    lin["model_name"] = LEVY_MODEL_NAMES[0]
    lin["formula_text"] = f"t_vivo = {lin['intercept']:.4f} + {lin['slope']:.4f}·t_vitro"
    lin["formula_latex"] = rf"t_{{vivo}} = {lin['intercept']:.3f} + {lin['slope']:.3f} \cdot t_{{vitro}}"
    models[LEVY_MODEL_NAMES[0]] = lin

    if len(x) >= 4 and not np.allclose(x, x[0]):
        try:
            c2 = np.polyfit(x, y, 2)
            b2, b1, a0 = float(c2[0]), float(c2[1]), float(c2[2])
            models[LEVY_MODEL_NAMES[1]] = _build_nonlinear_model_result(
                model_name=LEVY_MODEL_NAMES[1],
                model_code="quadratic",
                params={"b0": a0, "b1": b1, "b2": b2},
                n_params=3,
                x=x,
                y=y,
                formula_text=f"t_vivo = {a0:.4f} + {b1:.4f}·t_vitro + ({b2:.5f})·t_vitro²",
                formula_latex=rf"t_{{vivo}} = {a0:.3f} + {b1:.3f}\cdot t_{{vitro}} + ({b2:.4f})\cdot t_{{vitro}}^2",
            )
        except Exception:
            models[LEVY_MODEL_NAMES[1]] = dict(lin, model_name=LEVY_MODEL_NAMES[1])

        try:
            x_pos = np.maximum(x, 0.0)
            res_p = least_squares(
                lambda p: (p[2] + p[0] * (x_pos ** p[1])) - y,
                x0=[max(lin["slope"], 0.2), 1.0, lin["intercept"]],
                bounds=([0.05, 0.2, -5.0], [20.0, 3.5, 10.0]),
                max_nfev=1500,
            )
            b_p, c_p, a_p = float(res_p.x[0]), float(res_p.x[1]), float(res_p.x[2])
            models[LEVY_MODEL_NAMES[2]] = _build_nonlinear_model_result(
                model_name=LEVY_MODEL_NAMES[2],
                model_code="power_shifted",
                params={"alpha": b_p, "beta": c_p, "gamma": a_p},
                n_params=3,
                x=x,
                y=y,
                formula_text=f"t_vivo = {a_p:.4f} + {b_p:.4f}·(t_vitro)^{c_p:.4f}",
                formula_latex=rf"t_{{vivo}} = {a_p:.3f} + {b_p:.3f}\cdot (t_{{vitro}})^{{{c_p:.3f}}}",
            )
        except Exception:
            models[LEVY_MODEL_NAMES[2]] = dict(lin, model_name=LEVY_MODEL_NAMES[2])
    else:
        for m_name in LEVY_MODEL_NAMES[1:]:
            models[m_name] = dict(lin, model_name=m_name)

    summary_df = _create_models_comparison_df(models)
    return {"models": models, "summary_df": summary_df}


def invert_levy_scaling(
    t_vivo_vals: np.ndarray,
    levy_model_info: Optional[Dict[str, Any]] = None,
    use_levy_scaling: bool = True,
    fallback_a: float = 0.0,
    fallback_b: float = 1.0,
) -> np.ndarray:
    """
    Quy đổi ngược từ mốc thời gian In Vivo (t_vivo) sang thời gian Hòa tan In Vitro tương đương (t_vitro_scaled)
    hỗ trợ cả Levy Plot Tuyến tính, Đa thức Bậc 2 và Hàm Lũy thừa.
    """
    t_vivo = np.asarray(t_vivo_vals, dtype=float)
    if not use_levy_scaling:
        return np.maximum(t_vivo, 0.0)

    if levy_model_info is None or levy_model_info.get("model_code", "linear") == "linear":
        a = float(levy_model_info.get("intercept", fallback_a)) if levy_model_info else float(fallback_a)
        b = max(float(levy_model_info.get("slope", fallback_b)) if levy_model_info else float(fallback_b), 1e-4)
        return np.maximum((t_vivo - a) / b, 0.0)

    code = levy_model_info.get("model_code", "linear")
    p = levy_model_info.get("params", {})

    if code == "power_shifted":
        a = float(p.get("gamma", fallback_a))
        b = max(float(p.get("alpha", fallback_b)), 1e-4)
        c = max(float(p.get("beta", 1.0)), 0.1)
        base = np.maximum((t_vivo - a) / b, 0.0)
        return np.maximum(base ** (1.0 / c), 0.0)

    if code == "quadratic":
        # Sử dụng bảng tra ngược đơn điệu trên lưới t_vitro [0, 72h]
        t_vitro_dense = np.linspace(0.0, 72.0, 1441)
        t_vivo_dense = evaluate_ivivc_correlation(levy_model_info, t_vitro_dense)
        t_vivo_mono = np.maximum.accumulate(t_vivo_dense)
        t_u, idx_u = np.unique(t_vivo_mono, return_index=True)
        v_u = t_vitro_dense[idx_u]
        if len(t_u) >= 2:
            return np.clip(np.interp(t_vivo, t_u, v_u, left=0.0, right=float(v_u[-1])), 0.0, 72.0)

    return np.maximum((t_vivo - fallback_a) / max(fallback_b, 1e-4), 0.0)


def _to_latex_symbol(symbol: str) -> str:
    """
    Chuyển đổi chuỗi tên biến thành ký hiệu LaTeX chuẩn xác để hiển thị toán học qua st.latex (KaTeX).
    Xử lý triệt để ký tự gạch dưới _, ký tự %, và định dạng đúng chỉ số trên/dưới.
    """
    s = str(symbol).strip()
    if s == "MRT_oral":
        return r"\mathrm{MRT}_{\mathrm{oral}}"
    elif s == "MAT_vivo":
        return r"\mathrm{MAT}_{\mathrm{vivo}}"
    elif s == "MDT_vitro":
        return r"\mathrm{MDT}_{\mathrm{vitro}}"
    elif s == "Cmax":
        return r"C_{\max}"
    elif s == "AUC_0-t":
        return r"\mathrm{AUC}_{0-t}"
    elif s in ("AUC_0-∞", "AUC_0-inf"):
        return r"\mathrm{AUC}_{0-\infty}"
    elif s in ("%Fdiss", "%F_diss"):
        return r"\%F_{\mathrm{diss}}"
    elif s.startswith("%Fdiss(") and s.endswith(")"):
        t_str = s[7:-1]
        return rf"\%F_{{\mathrm{{diss}}}}({t_str})"
    elif s in ("%Fabs", "%F_abs"):
        return r"\%F_{\mathrm{abs}}"
    elif "_" in s or "%" in s:
        clean_s = s.replace("%", r"\%")
        parts = clean_s.split("_", 1)
        if len(parts) == 2:
            return rf"\mathrm{{{parts[0]}}}_{{\mathrm{{{parts[1]}}}}}"
        return rf"\mathrm{{{clean_s}}}"
    else:
        return rf"\mathrm{{{s}}}"


def fit_level_bc_models(x: np.ndarray, y: np.ndarray, x_symbol: str = "X", y_symbol: str = "Y") -> Dict[str, Any]:
    """
    Khớp đồng thời 6 phương trình tương quan cho Mức B (Level B) và Mức C (Level C):
    1. Tuyến tính (Linear): Y = β0 + β1·X
    2. Lũy thừa (Power / Allometric): Y = α·X^β
    3. Lôgarit (Logarithmic): Y = β0 + β1·ln(X)
    4. Hàm Mũ (Exponential): Y = α·e^(β·X)
    5. Bão hòa Michaelis-Menten: Y = Ymax·X / (Km + X)
    6. Đa thức Bậc 2 (Quadratic): Y = β0 + β1·X + β2·X²
    """
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    mask = np.isfinite(x) & np.isfinite(y)
    x = x[mask]
    y = y[mask]
    n = len(x)

    x_lat = _to_latex_symbol(x_symbol)
    y_lat = _to_latex_symbol(y_symbol)

    models: Dict[str, Dict[str, Any]] = {}
    lin_res = linear_regression_with_ci(x, y)
    sign_l = "+" if lin_res["intercept"] >= 0 else "-"
    lin_res["formula_text"] = f"{y_symbol} = {lin_res['slope']:.4f}·{x_symbol} {sign_l} {abs(lin_res['intercept']):.4f}"
    lin_res["formula_latex"] = rf"{y_lat} = {lin_res['slope']:.4f}\cdot {x_lat} {sign_l} {abs(lin_res['intercept']):.3f}"
    models[LEVEL_BC_MODEL_NAMES[0]] = lin_res

    if n < 2 or np.allclose(x, x[0]):
        for m_name in LEVEL_BC_MODEL_NAMES[1:]:
            models[m_name] = dict(lin_res, model_name=m_name)
        summary_df = _create_models_comparison_df(models)
        return {"models": models, "summary_df": summary_df, "best_model_name": LEVEL_BC_MODEL_NAMES[0]}

    # 2. Lũy thừa (Power): Y = alpha * X^beta
    try:
        x_pos = np.maximum(x, 1e-4)
        y_pos = np.maximum(y, 1e-4)
        lin_log = stats.linregress(np.log(x_pos), np.log(y_pos))
        alpha0 = float(np.exp(lin_log.intercept))
        beta0 = float(lin_log.slope)
        res_p = least_squares(
            lambda p: (p[0] * (x_pos ** p[1])) - y,
            x0=[max(alpha0, 1e-4), np.clip(beta0, -3.0, 4.0)],
            bounds=([1e-6, -4.0], [1e5, 5.0]),
            max_nfev=1500,
        )
        a_p, b_p = float(res_p.x[0]), float(res_p.x[1])
        models[LEVEL_BC_MODEL_NAMES[1]] = _build_nonlinear_model_result(
            model_name=LEVEL_BC_MODEL_NAMES[1],
            model_code="power",
            params={"alpha": a_p, "beta": b_p},
            n_params=2,
            x=x,
            y=y,
            formula_text=f"{y_symbol} = {a_p:.4f}·({x_symbol})^{b_p:.4f}",
            formula_latex=rf"{y_lat} = {a_p:.4f}\cdot ({x_lat})^{{{b_p:.4f}}}",
        )
    except Exception:
        models[LEVEL_BC_MODEL_NAMES[1]] = dict(lin_res, model_name=LEVEL_BC_MODEL_NAMES[1])

    # 3. Lôgarit (Logarithmic): Y = b0 + b1 * ln(X)
    try:
        x_pos = np.maximum(x, 1e-4)
        lin_ln = stats.linregress(np.log(x_pos), y)
        b0_ln, b1_ln = float(lin_ln.intercept), float(lin_ln.slope)
        sign_ln = "+" if b0_ln >= 0 else "-"
        models[LEVEL_BC_MODEL_NAMES[2]] = _build_nonlinear_model_result(
            model_name=LEVEL_BC_MODEL_NAMES[2],
            model_code="logarithmic",
            params={"b0": b0_ln, "b1": b1_ln},
            n_params=2,
            x=x,
            y=y,
            formula_text=f"{y_symbol} = {b1_ln:.4f}·ln({x_symbol}) {sign_ln} {abs(b0_ln):.4f}",
            formula_latex=rf"{y_lat} = {b1_ln:.4f}\cdot\ln({x_lat}) {sign_ln} {abs(b0_ln):.3f}",
        )
    except Exception:
        models[LEVEL_BC_MODEL_NAMES[2]] = dict(lin_res, model_name=LEVEL_BC_MODEL_NAMES[2])

    # 4. Hàm Mũ (Exponential): Y = alpha * exp(beta * X)
    try:
        y_pos = np.maximum(y, 1e-4)
        lin_exp = stats.linregress(x, np.log(y_pos))
        a_e0 = float(np.exp(lin_exp.intercept))
        b_e0 = float(lin_exp.slope)
        res_e = least_squares(
            lambda p: (p[0] * np.exp(np.clip(p[1] * x, -30.0, 30.0))) - y,
            x0=[max(a_e0, 1e-4), np.clip(b_e0, -1.0, 1.0)],
            bounds=([1e-5, -2.0], [1e5, 2.0]),
            max_nfev=1500,
        )
        a_e, b_e = float(res_e.x[0]), float(res_e.x[1])
        models[LEVEL_BC_MODEL_NAMES[3]] = _build_nonlinear_model_result(
            model_name=LEVEL_BC_MODEL_NAMES[3],
            model_code="exponential",
            params={"alpha": a_e, "beta": b_e},
            n_params=2,
            x=x,
            y=y,
            formula_text=f"{y_symbol} = {a_e:.4f}·e^({b_e:.4f}·{x_symbol})",
            formula_latex=rf"{y_lat} = {a_e:.4f}\cdot e^{{{b_e:.4f}\cdot {x_lat}}}",
        )
    except Exception:
        models[LEVEL_BC_MODEL_NAMES[3]] = dict(lin_res, model_name=LEVEL_BC_MODEL_NAMES[3])

    # 5. Bão hòa Michaelis-Menten: Y = Vmax * X / (Km + X)
    try:
        x_pos = np.maximum(x, 0.0)
        y_max_guess = max(float(np.max(y)) * 1.5, 1.0)
        km_guess = max(float(np.median(x_pos)), 1.0)
        res_mm = least_squares(
            lambda p: (p[0] * x_pos / (p[1] + x_pos)) - y,
            x0=[y_max_guess, km_guess],
            bounds=([1e-3, 1e-3], [y_max_guess * 50.0, max(float(np.max(x_pos)) * 50.0, 100.0)]),
            max_nfev=1500,
        )
        vmax_m, km_m = float(res_mm.x[0]), float(res_mm.x[1])
        models[LEVEL_BC_MODEL_NAMES[4]] = _build_nonlinear_model_result(
            model_name=LEVEL_BC_MODEL_NAMES[4],
            model_code="michaelis_menten",
            params={"Vmax": vmax_m, "Km": km_m},
            n_params=2,
            x=x,
            y=y,
            formula_text=f"{y_symbol} = ({vmax_m:.3f}·{x_symbol}) / ({km_m:.3f} + {x_symbol})",
            formula_latex=rf"{y_lat} = \frac{{{vmax_m:.3f}\cdot {x_lat}}}{{{km_m:.3f} + {x_lat}}}",
        )
    except Exception:
        models[LEVEL_BC_MODEL_NAMES[4]] = dict(lin_res, model_name=LEVEL_BC_MODEL_NAMES[4])

    # 6. Đa thức Bậc 2 (Quadratic): Y = b0 + b1*X + b2*X^2
    if n >= 3:
        try:
            c2 = np.polyfit(x, y, 2)
            b2, b1, b0 = float(c2[0]), float(c2[1]), float(c2[2])
            models[LEVEL_BC_MODEL_NAMES[5]] = _build_nonlinear_model_result(
                model_name=LEVEL_BC_MODEL_NAMES[5],
                model_code="quadratic",
                params={"b0": b0, "b1": b1, "b2": b2},
                n_params=3,
                x=x,
                y=y,
                formula_text=f"{y_symbol} = {b0:.3f} + {b1:.4f}·{x_symbol} + ({b2:.5f})·{x_symbol}²",
                formula_latex=rf"{y_lat} = {b0:.3f} + {b1:.4f}\cdot {x_lat} + ({b2:.5f})\cdot ({x_lat})^2",
            )
        except Exception:
            models[LEVEL_BC_MODEL_NAMES[5]] = dict(lin_res, model_name=LEVEL_BC_MODEL_NAMES[5])
    else:
        models[LEVEL_BC_MODEL_NAMES[5]] = dict(lin_res, model_name=LEVEL_BC_MODEL_NAMES[5])

    summary_df = _create_models_comparison_df(models)
    best_name = str(summary_df.loc[summary_df["Tối ưu (AIC)"] == "★ Tối ưu nhất", "Dạng Phương trình Tương quan"].iloc[0])
    return {"models": models, "summary_df": summary_df, "best_model_name": best_name}


def _create_models_comparison_df(models: Dict[str, Dict[str, Any]]) -> pd.DataFrame:
    """Tạo bảng xếp hạng các phương trình tương quan theo R², R²_adj, WSS, AIC, BIC."""
    rows = []
    best_aic = np.inf
    best_name = None

    for m_name, m_info in models.items():
        aic_val = float(m_info.get("AIC", np.nan))
        r2_val = float(m_info.get("R2", 0.0))
        score = aic_val if np.isfinite(aic_val) else -r2_val * 100.0
        if score < best_aic:
            best_aic = score
            best_name = m_name

    for m_name, m_info in models.items():
        rows.append(
            {
                "Dạng Phương trình Tương quan": m_name,
                "Phương trình Khớp thực nghiệm": m_info.get("formula_text", ""),
                "Số tham số (p)": int(m_info.get("n_params", 2)),
                "R²": round(float(m_info.get("R2", 0.0)), 5),
                "R²_adj": round(float(m_info.get("R2_adj", 0.0)), 5),
                "WSS (Sai số bình phương)": round(float(m_info.get("WSS", 0.0)), 4),
                "AIC": round(float(m_info.get("AIC", np.nan)), 2) if np.isfinite(m_info.get("AIC", np.nan)) else np.nan,
                "BIC": round(float(m_info.get("BIC", np.nan)), 2) if np.isfinite(m_info.get("BIC", np.nan)) else np.nan,
                "Tối ưu (AIC)": "★ Tối ưu nhất" if m_name == best_name else "",
            }
        )
    return pd.DataFrame(rows)


def _extract_deconv_profile_arrays(
    dec_info: Dict[str, Any],
    mode_code: str,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, float]:
    """Trích xuất (t_vivo, f_target, f_norm, f_dose, F_estimated) từ kết quả giải chập Phân hệ 2."""
    f_est = float(dec_info.get("F_estimated", dec_info.get("F_bioavail", 0.85)))
    if "t" in dec_info and "pct_F_abs" in dec_info:
        t_vivo_arr = np.asarray(dec_info["t"], dtype=float)
        f_norm_arr = np.asarray(dec_info["pct_F_abs"], dtype=float)
        if "pct_F" in dec_info:
            f_dose_arr = np.asarray(dec_info["pct_F"], dtype=float)
        else:
            f_dose_arr = f_norm_arr * f_est
    else:
        dec_df = dec_info["table"]
        t_vivo_arr = dec_df["Thời gian (h)"].to_numpy(dtype=float)
        if "%F_abs(t) (Chuẩn hóa %)" in dec_df.columns:
            f_norm_arr = dec_df["%F_abs(t) (Chuẩn hóa %)"].to_numpy(dtype=float)
        else:
            f_norm_arr = dec_df["% Hấp thu In Vivo (%F_abs)"].to_numpy(dtype=float)
        if "%F(t) (% Liều)" in dec_df.columns:
            f_dose_arr = dec_df["%F(t) (% Liều)"].to_numpy(dtype=float)
        else:
            f_dose_arr = f_norm_arr * f_est
    f_target_arr = f_dose_arr if mode_code == "dose_fraction_tcutoff" else f_norm_arr
    return t_vivo_arr, f_target_arr, f_norm_arr, f_dose_arr, f_est


def estimate_optimal_tcutoff(
    selected_formulations: List[str],
    deconv_by_form: Dict[str, Dict[str, Any]],
    diss_models_by_form: Dict[str, Dict[str, Any]],
    levy_reg: Dict[str, Any],
    use_levy_scaling: bool,
    a_shift: float,
    b_scale: float,
    selected_level_a_model: str = LEVEL_A_MODEL_NAMES[0],
    response_mode: str = "dose_fraction_tcutoff",
) -> float:
    """
    Ước lượng thời gian giới hạn hấp thu tiêu hóa tối ưu T_cutoff (h) bằng tìm kiếm lưới [3.0, 24.0] h
    nhằm cực tiểu hóa tổng bình phương sai số điểm-điểm Level A khi F phụ thuộc tốc độ nhả.
    """
    mode_code = normalize_ivivc_response_mode(response_mode)
    form_profiles: List[tuple[np.ndarray, np.ndarray, Dict[str, Any]]] = []
    t_vivo_max_list: List[float] = []
    for form_name in selected_formulations:
        if form_name not in deconv_by_form or form_name not in diss_models_by_form:
            continue
        t_vivo_arr, f_target_arr, _, _, _ = _extract_deconv_profile_arrays(deconv_by_form[form_name], mode_code)
        mask = (t_vivo_arr > 0.0) & np.isfinite(t_vivo_arr) & np.isfinite(f_target_arr)
        if np.any(mask):
            t_vivo_valid = t_vivo_arr[mask]
            t_vivo_max_list.append(float(np.max(t_vivo_valid)))
            form_profiles.append((t_vivo_valid, f_target_arr[mask], diss_models_by_form[form_name]))

    if len(form_profiles) < 2:
        return 12.0

    t_vivo_max_obs = max(t_vivo_max_list) if t_vivo_max_list else 24.0
    t_search_low = 3.0 if t_vivo_max_obs >= 6.0 else max(0.5, 0.15 * t_vivo_max_obs)
    use_quad = "Đa thức Bậc 2" in str(selected_level_a_model)
    candidates = np.linspace(t_search_low, max(t_vivo_max_obs, t_search_low + 1.0), 85)
    scores: List[tuple[float, float]] = []

    for t_cut in candidates:
        x_chunks = []
        y_chunks = []
        term_pairs = []
        for t_arr, y_arr, diss_m in form_profiles:
            t_eff = np.minimum(t_arr, float(t_cut))
            t_vit = invert_levy_scaling(
                t_vivo_vals=t_eff,
                levy_model_info=levy_reg,
                use_levy_scaling=use_levy_scaling,
                fallback_a=a_shift,
                fallback_b=b_scale,
            )
            x_diss = evaluate_dissolution_model(diss_m, t_vit)
            x_chunks.append(x_diss)
            y_chunks.append(y_arr)
            term_pairs.append((float(y_arr[-1]), float(x_diss[-1])))

        x_all = np.concatenate(x_chunks)
        y_all = np.concatenate(y_chunks)
        if len(x_all) < 3 or np.allclose(x_all, x_all[0]):
            continue

        deg = 2 if (use_quad and len(np.unique(x_all)) >= 4) else 1
        try:
            coefs = np.polyfit(x_all, y_all, deg)
            y_hat = np.polyval(coefs, x_all)
        except Exception:
            continue

        if deg == 1 and coefs[0] <= 0.0:
            continue
        sse_points = float(np.sum((y_all - y_hat) ** 2))
        sse_term = 0.0
        for y_term, x_term in term_pairs:
            y_term_hat = float(np.polyval(coefs, x_term))
            sse_term += 2.0 * ((y_term - y_term_hat) ** 2)
        scores.append((float(t_cut), sse_points + sse_term))

    if not scores:
        return 12.0

    min_sse = min(s for _, s in scores)
    tied = [tc for tc, s in scores if s <= min_sse * 1.002 + 1e-9]
    return float(max(tied))


def build_levy_plot_and_level_a(
    selected_formulations: List[str],
    deconv_by_form: Dict[str, Dict[str, Any]],
    diss_models_by_form: Dict[str, Dict[str, Any]],
    use_levy_scaling: bool = True,
    selected_level_a_model: str = LEVEL_A_MODEL_NAMES[0],
    selected_levy_model: str = LEVY_MODEL_NAMES[0],
    response_mode: str = "normalized_f_abs",
    use_tcutoff: bool = False,
    tcutoff_h: float = 12.0,
    auto_tcutoff: bool = True,
) -> Dict[str, Any]:
    """
    Thiết lập Đồ thị Levy (Levy Plot) và Mô hình Tương quan Điểm - Điểm Mức A (Level A Correlation)
    hỗ trợ đầy đủ Hồi quy Tuyến tính (Linear) và 6 dạng Phương trình Phi tuyến (Đa thức Bậc 2/3,
    Lũy thừa Power, Bão hòa Michaelis-Menten, Tiệm cận Mũ, Sigmoid / Hill), cùng hai chế độ biến
    đáp ứng: chuẩn hóa %F_abs(t) (0–100%) + F_tb hoặc %F(t) (% Liều) + T_cutoff.
    """
    mode_code = normalize_ivivc_response_mode(response_mode)
    percent_Targets = (
        [5, 10, 15, 20, 30, 40, 50, 60, 70, 80, 90]
        if mode_code == "dose_fraction_tcutoff"
        else [10, 20, 30, 40, 50, 60, 70, 80, 90]
    )
    levy_rows = []

    for form_name in selected_formulations:
        if form_name not in deconv_by_form or form_name not in diss_models_by_form:
            continue
        dec_info = deconv_by_form[form_name]
        diss_m = diss_models_by_form[form_name]

        t_vivo_arr, f_target_arr, _, _, _ = _extract_deconv_profile_arrays(dec_info, mode_code)
        f_abs_mono = np.maximum.accumulate(np.clip(f_target_arr, 0.0, 100.0))
        max_quantile_limit = 0.92 * float(np.max(f_abs_mono)) if mode_code == "dose_fraction_tcutoff" else 100.0

        observed_times = np.asarray(diss_m.get("t_obs", []), dtype=float)
        t_vitro_lim = max(float(np.max(observed_times)) if observed_times.size else 24.0, 24.0) * 1.5
        t_vivo_lim = max(float(np.max(t_vivo_arr)) if len(t_vivo_arr) else 24.0, 24.0) * 2.0
        for pct in percent_Targets:
            if np.max(f_abs_mono) < pct or pct > max_quantile_limit:
                continue
            f_unique, idx_u = np.unique(f_abs_mono, return_index=True)
            t_unique = t_vivo_arr[idx_u]
            if len(f_unique) < 2 or not f_unique[0] <= pct <= f_unique[-1]:
                continue
            pchip_inv_vivo = PchipInterpolator(f_unique, t_unique)
            t_vivo_pct = float(max(0.0, pchip_inv_vivo(pct)))
            t_vitro_pct = invert_dissolution_model(diss_m, float(pct))

            if np.isfinite(t_vitro_pct) and np.isfinite(t_vivo_pct) and t_vitro_pct <= t_vitro_lim and t_vivo_pct <= t_vivo_lim:
                levy_rows.append(
                    {
                        "Công thức": form_name,
                        "Mức phần trăm (%)": f"{pct}%",
                        "Phần trăm số (%)": float(pct),
                        "Ngoại suy thời gian in vitro": (bool(t_vitro_pct < observed_times.min() or t_vitro_pct > observed_times.max())
                                                         if observed_times.size else None),
                        "t_vitro (h)": round(t_vitro_pct, 3),
                        "t_vivo (h)": round(t_vivo_pct, 3),
                        "Tỷ số t_vivo / t_vitro": round(t_vivo_pct / max(t_vitro_pct, 1e-3), 3),
                    }
                )

    levy_df = pd.DataFrame(levy_rows)
    if not levy_df.empty and len(levy_df) >= 2:
        levy_fit_suite = fit_levy_scaling_models(
            levy_df["t_vitro (h)"].to_numpy(),
            levy_df["t_vivo (h)"].to_numpy(),
        )
        levy_models = levy_fit_suite["models"]
        levy_summary_df = levy_fit_suite["summary_df"]
        active_levy_name = selected_levy_model if selected_levy_model in levy_models else LEVY_MODEL_NAMES[0]
        levy_reg = levy_models[active_levy_name]
        lin_levy = levy_models[LEVY_MODEL_NAMES[0]]
        a_shift = float(lin_levy["intercept"]) if use_levy_scaling else 0.0
        b_scale = max(float(lin_levy["slope"]), 0.05) if use_levy_scaling else 1.0
    else:
        lin_levy = linear_regression_with_ci(np.array([0.0, 1.0]), np.array([0.0, 1.0]))
        levy_models = {m: dict(lin_levy, model_name=m) for m in LEVY_MODEL_NAMES}
        levy_summary_df = _create_models_comparison_df(levy_models)
        active_levy_name = LEVY_MODEL_NAMES[0]
        levy_reg = levy_models[active_levy_name]
        a_shift, b_scale = 0.0, 1.0

    # --- Ước lượng hoặc áp dụng giới hạn thời gian hấp thu tiêu hóa T_cutoff ---
    estimated_tcutoff_h = estimate_optimal_tcutoff(
        selected_formulations=selected_formulations,
        deconv_by_form=deconv_by_form,
        diss_models_by_form=diss_models_by_form,
        levy_reg=levy_reg,
        use_levy_scaling=use_levy_scaling,
        a_shift=a_shift,
        b_scale=b_scale,
        selected_level_a_model=selected_level_a_model,
        response_mode="dose_fraction_tcutoff",
    )
    effective_tcutoff_h = float(estimated_tcutoff_h) if (use_tcutoff and auto_tcutoff) else float(tcutoff_h)

    # --- Bước 2: Xây dựng bảng Điểm - Điểm Mức A (Point-to-Point Level A) ---
    point_rows = []
    f_bio_list: List[float] = []
    f_bio_by_form: Dict[str, float] = {}

    for form_name in selected_formulations:
        if form_name not in deconv_by_form or form_name not in diss_models_by_form:
            continue
        dec_info = deconv_by_form[form_name]
        diss_m = diss_models_by_form[form_name]

        t_vivo_arr, f_target_arr, _, _, f_est = _extract_deconv_profile_arrays(dec_info, mode_code)
        f_bio_list.append(f_est)
        f_bio_by_form[form_name] = f_est

        t_vivo_for_map = (
            np.minimum(t_vivo_arr, effective_tcutoff_h)
            if (use_tcutoff and effective_tcutoff_h > 0.0)
            else t_vivo_arr
        )
        t_vitro_scaled_arr = invert_levy_scaling(
            t_vivo_vals=t_vivo_for_map,
            levy_model_info=levy_reg,
            use_levy_scaling=use_levy_scaling,
            fallback_a=a_shift,
            fallback_b=b_scale,
        )

        for t_vivo, f_abs, t_vitro_scaled in zip(t_vivo_arr, f_target_arr, t_vitro_scaled_arr):
            if t_vivo <= 0.0:
                continue
            f_diss_scaled = float(evaluate_dissolution_model(diss_m, np.array([t_vitro_scaled]))[0])
            point_rows.append(
                {
                    "Công thức": form_name,
                    "t_vivo (h)": round(float(t_vivo), 2),
                    "t_vitro quy đổi (h)": round(float(t_vitro_scaled), 3),
                    "% Hòa tan In Vitro (%F_diss)": round(f_diss_scaled, 2),
                    "% Hấp thu In Vivo (%F_abs)": round(float(f_abs), 2),
                }
            )

    level_a_df = pd.DataFrame(point_rows)
    if not level_a_df.empty and len(level_a_df) >= 2:
        x_a = level_a_df["% Hòa tan In Vitro (%F_diss)"].to_numpy(dtype=float)
        y_a = level_a_df["% Hấp thu In Vivo (%F_abs)"].to_numpy(dtype=float)
        level_a_suite = fit_level_a_models(x_a, y_a)
        level_a_models = level_a_suite["models"]
        level_a_models_df = level_a_suite["summary_df"]
        best_model_name = level_a_suite["best_model_name"]

        active_model_name = selected_level_a_model if selected_level_a_model in level_a_models else LEVEL_A_MODEL_NAMES[0]
        level_a_reg = level_a_models[active_model_name]

        level_a_df["%F_abs Dự đoán (%)"] = np.round(level_a_reg["y_pred"], 2)
        level_a_df["Phần dư (Residual %)"] = np.round(level_a_reg["residuals"], 3)
    else:
        lin_default = linear_regression_with_ci(np.array([0.0, 100.0]), np.array([0.0, 100.0]))
        level_a_models = {m: dict(lin_default, model_name=m) for m in LEVEL_A_MODEL_NAMES}
        level_a_models_df = _create_models_comparison_df(level_a_models)
        best_model_name = LEVEL_A_MODEL_NAMES[0]
        active_model_name = LEVEL_A_MODEL_NAMES[0]
        level_a_reg = level_a_models[active_model_name]

    mean_f_bio = float(np.mean(f_bio_list)) if f_bio_list else 0.85
    f_bio_spread = float(max(f_bio_list) - min(f_bio_list)) if len(f_bio_list) >= 2 else 0.0
    n_forms = len(f_bio_by_form)

    return {
        "levy_df": levy_df,
        "levy_reg": levy_reg,
        "levy_models": levy_models,
        "levy_summary_df": levy_summary_df,
        "selected_levy_model": active_levy_name,
        "levy_a": a_shift,
        "levy_b": b_scale,
        "levy_raw_a": float(lin_levy["intercept"]),
        "levy_raw_b": float(lin_levy["slope"]),
        "use_levy_scaling": use_levy_scaling,
        "level_a_df": level_a_df,
        "level_a_reg": level_a_reg,
        "level_a_models": level_a_models,
        "level_a_models_df": level_a_models_df,
        "selected_level_a_model": active_model_name,
        "best_level_a_model": best_model_name,
        "level_a_slope": float(level_a_reg["slope"]),
        "level_a_intercept": float(level_a_reg["intercept"]),
        "mean_F_bioavail": mean_f_bio,
        "ivivc_response_mode": mode_code,
        "use_tcutoff": bool(use_tcutoff),
        "tcutoff_h": float(effective_tcutoff_h if use_tcutoff else tcutoff_h),
        "auto_tcutoff": bool(auto_tcutoff),
        "estimated_tcutoff_h": float(estimated_tcutoff_h),
        "f_bio_by_form": f_bio_by_form,
        "f_bio_spread": f_bio_spread,
        "n_formulations": n_forms,
        "is_single_formulation": bool(n_forms < 2),
    }


def build_level_b_correlation(
    selected_formulations: List[str],
    diss_stage_by_form: Dict[str, Dict[str, Any]],
    oral_nca_by_form: Dict[str, Dict[str, Any]],
    mrt_iv: float,
    selected_level_b_model: str = LEVEL_BC_MODEL_NAMES[0],
) -> Dict[str, Any]:
    """
    Thiết lập Tương quan Mức B (Level B Correlation):
    Hồi quy Thời gian Lưu Trung bình Đường uống (MRT_oral) và Thời gian Hấp thu Trung bình (MAT = MRT_oral - MRT_IV)
    theo Thời gian Hòa tan Trung bình In Vitro (MDT_vitro) với đầy đủ các dạng phương trình Tuyến tính & Phi tuyến.
    """
    rows = []
    nonpositive_mat_forms: List[str] = []
    for form_name in selected_formulations:
        mdt_vitro = diss_stage_by_form.get(form_name, {}).get("mdt_info", {}).get("MDT_vitro", np.nan)
        mrt_oral = oral_nca_by_form.get(form_name, {}).get("MRT", np.nan)
        mat_vivo = (float(mrt_oral) - float(mrt_iv)) if np.isfinite(mrt_oral) else np.nan
        if np.isfinite(mdt_vitro) and np.isfinite(mrt_oral):
            if np.isfinite(mat_vivo) and mat_vivo <= 0.0:
                nonpositive_mat_forms.append(form_name)
            rows.append(
                {
                    "Công thức": form_name,
                    "MDT_vitro (h)": round(float(mdt_vitro), 3),
                    "MRT_IV (h)": round(float(mrt_iv), 3),
                    "MRT_oral (h)": round(float(mrt_oral), 3),
                    "MAT_vivo = MRT_oral - MRT_IV (h)": round(float(mat_vivo), 3),
                    "Tỷ số MAT_vivo / MDT_vitro": round(float(mat_vivo) / max(float(mdt_vitro), 1e-3), 3),
                }
            )

    df_b = pd.DataFrame(rows)
    if not df_b.empty and len(df_b) >= 2:
        x_mdt = df_b["MDT_vitro (h)"].to_numpy(dtype=float)
        y_mrt = df_b["MRT_oral (h)"].to_numpy(dtype=float)
        y_mat = df_b["MAT_vivo = MRT_oral - MRT_IV (h)"].to_numpy(dtype=float)

        suite_mrt = fit_level_bc_models(x_mdt, y_mrt, x_symbol="MDT_vitro", y_symbol="MRT_oral")
        suite_mat = fit_level_bc_models(x_mdt, y_mat, x_symbol="MDT_vitro", y_symbol="MAT_vivo")

        active_b = selected_level_b_model if selected_level_b_model in suite_mrt["models"] else LEVEL_BC_MODEL_NAMES[0]
        reg_mrt = suite_mrt["models"][active_b]
        reg_mat = suite_mat["models"][active_b]
        models_mrt_df = suite_mrt["summary_df"]
        models_mat_df = suite_mat["summary_df"]
        b_available = True
        b_reason = ""
    else:
        reg_mrt = linear_regression_with_ci(np.array([]), np.array([]))
        reg_mat = linear_regression_with_ci(np.array([]), np.array([]))
        models_mrt_df = pd.DataFrame()
        models_mat_df = pd.DataFrame()
        active_b = LEVEL_BC_MODEL_NAMES[0]
        b_available = False
        b_reason = (
            "Cần tối thiểu 2 công thức bào chế (FDA 1997 khuyến nghị ≥ 3) để thiết lập tương quan Mức B "
            "(MRT_oral / MAT_vivo theo MDT_vitro). Hiện chỉ có dữ liệu mô-men của 1 công thức."
            if len(df_b) == 1
            else "Chưa có đủ dữ liệu mô-men thống kê (MDT_vitro, MRT_oral) từ tối thiểu 2 công thức để thiết lập Mức B."
        )

    return {
        "available": b_available,
        "unavailable_reason": b_reason,
        "df_level_b": df_b,
        "reg_mrt": reg_mrt,
        "reg_mat": reg_mat,
        "models_mrt_df": models_mrt_df,
        "models_mat_df": models_mat_df,
        "selected_level_b_model": active_b,
        "has_nonpositive_mat": bool(len(nonpositive_mat_forms) > 0),
        "nonpositive_mat_forms": nonpositive_mat_forms,
    }


def build_level_c_correlations(
    selected_formulations: List[str],
    diss_models_by_form: Dict[str, Dict[str, Any]],
    oral_nca_by_form: Dict[str, Dict[str, Any]],
    single_time_h: float = 4.0,
    single_pk_metric: str = "Cmax",
    multi_times_h: Optional[List[float]] = None,
    selected_level_c_model: str = LEVEL_BC_MODEL_NAMES[0],
) -> Dict[str, Any]:
    """
    Thiết lập Tương quan Mức C Đơn điểm (Single Level C) và Đa điểm (Multiple Level C)
    với bộ phương trình Tuyến tính và Phi tuyến (Lũy thừa, Lôgarit, Hàm Mũ, Michaelis-Menten, Đa thức Bậc 2).
    """
    if multi_times_h is None or len(multi_times_h) == 0:
        multi_times_h = [2.0, 6.0, 12.0]

    pk_col_map = {
        "Cmax": ("Cmax", "Cmax (mg/L)"),
        "AUC_0-t": ("AUC_0_t", "AUC_0-t (mg·h/L)"),
        "AUC_0-∞": ("AUC_0_inf", "AUC_0-∞ (mg·h/L)"),
    }
    nca_key, pk_label = pk_col_map.get(single_pk_metric, ("Cmax", "Cmax (mg/L)"))

    # 1. Single Level C
    single_rows = []
    for form_name in selected_formulations:
        if form_name not in diss_models_by_form or form_name not in oral_nca_by_form:
            continue
        diss_m = diss_models_by_form[form_name]
        f_diss_t = float(evaluate_dissolution_model(diss_m, np.array([single_time_h]))[0])
        nca = oral_nca_by_form[form_name]
        pk_val = float(nca.get(nca_key, np.nan))
        single_rows.append(
            {
                "Công thức": form_name,
                f"% Hòa tan tại {single_time_h:g}h (%)": round(f_diss_t, 2),
                pk_label: round(pk_val, 4),
                "Cmax (mg/L)": round(float(nca.get("Cmax", np.nan)), 4),
                "AUC_0-t (mg·h/L)": round(float(nca.get("AUC_0_t", np.nan)), 3),
                "AUC_0-∞ (mg·h/L)": round(float(nca.get("AUC_0_inf", np.nan)), 3),
            }
        )

    df_single = pd.DataFrame(single_rows)
    col_x = f"% Hòa tan tại {single_time_h:g}h (%)"
    col_y = pk_label
    if not df_single.empty and len(df_single) >= 2:
        suite_single = fit_level_bc_models(
            df_single[col_x].to_numpy(dtype=float),
            df_single[col_y].to_numpy(dtype=float),
            x_symbol=f"%Fdiss({single_time_h:g}h)",
            y_symbol=single_pk_metric,
        )
        single_models = suite_single["models"]
        single_models_df = suite_single["summary_df"]
        active_c = selected_level_c_model if selected_level_c_model in single_models else LEVEL_BC_MODEL_NAMES[0]
        single_reg = single_models[active_c]
        c_available = True
        c_reason = ""
    else:
        single_reg = linear_regression_with_ci(np.array([]), np.array([]))
        single_models = {m: dict(single_reg, model_name=m) for m in LEVEL_BC_MODEL_NAMES}
        single_models_df = _create_models_comparison_df(single_models)
        active_c = LEVEL_BC_MODEL_NAMES[0]
        c_available = False
        c_reason = (
            "Cần tối thiểu 2 công thức bào chế (khuyến nghị ≥ 3 để có bậc tự do dư) để thiết lập tương quan "
            "Mức C Đơn điểm và Đa điểm. Hiện chỉ có dữ liệu của 1 công thức."
            if len(df_single) == 1
            else "Chưa có đủ dữ liệu tối thiểu 2 công thức để thiết lập tương quan Mức C."
        )

    # 2. Multiple Level C (Ma trận tại tất cả các thời điểm chọn trước theo phương trình đang chọn)
    multi_matrix_rows = []
    multi_detail_points = []
    multi_curves_by_time: Dict[str, Dict[str, Any]] = {}

    for t_pt in multi_times_h:
        x_vals, cmax_vals, auct_vals, aucinf_vals = [], [], [], []
        for form_name in selected_formulations:
            if form_name not in diss_models_by_form or form_name not in oral_nca_by_form:
                continue
            fd_val = float(evaluate_dissolution_model(diss_models_by_form[form_name], np.array([t_pt]))[0])
            nca = oral_nca_by_form[form_name]
            x_vals.append(fd_val)
            cmax_vals.append(float(nca.get("Cmax", np.nan)))
            auct_vals.append(float(nca.get("AUC_0_t", np.nan)))
            aucinf_vals.append(float(nca.get("AUC_0_inf", np.nan)))
            multi_detail_points.append(
                {
                    "Thời điểm Hòa tan": f"t = {t_pt:g} h",
                    "Công thức": form_name,
                    "% Hòa tan": fd_val,
                    "Cmax (mg/L)": float(nca.get("Cmax", np.nan)),
                    "AUC_0-t (mg·h/L)": float(nca.get("AUC_0_t", np.nan)),
                }
            )

        suite_cmax = fit_level_bc_models(np.array(x_vals), np.array(cmax_vals), x_symbol="%Fdiss", y_symbol="Cmax")
        suite_auct = fit_level_bc_models(np.array(x_vals), np.array(auct_vals), x_symbol="%Fdiss", y_symbol="AUC_0-t")
        suite_aucinf = fit_level_bc_models(np.array(x_vals), np.array(aucinf_vals), x_symbol="%Fdiss", y_symbol="AUC_0-∞")

        reg_cmax = suite_cmax["models"].get(active_c, suite_cmax["models"][LEVEL_BC_MODEL_NAMES[0]])
        reg_auct = suite_auct["models"].get(active_c, suite_auct["models"][LEVEL_BC_MODEL_NAMES[0]])
        reg_aucinf = suite_aucinf["models"].get(active_c, suite_aucinf["models"][LEVEL_BC_MODEL_NAMES[0]])
        multi_curves_by_time[f"t = {t_pt:g} h"] = reg_cmax

        mean_diss = float(np.mean(x_vals)) if len(x_vals) > 0 else 0.0
        stage_label = "Giai đoạn đầu (~25%)" if mean_diss < 40 else ("Giai đoạn giữa (~50%)" if mean_diss < 72 else "Giai đoạn cuối (≥80%)")
        n_cmax = int(np.sum(np.isfinite(x_vals) & np.isfinite(cmax_vals)))
        n_auc = int(np.sum(np.isfinite(x_vals) & np.isfinite(auct_vals)))
        multi_matrix_rows.append(
            {
                "Mốc Thời gian t (h)": f"{t_pt:g} h",
                "Giai đoạn Giải phóng": stage_label,
                "% Hòa tan TB": round(mean_diss, 1),
                "Phương trình với Cmax": reg_cmax["formula_text"],
                "R² (Cmax)": round(reg_cmax["R2"], 4),
                "Phương trình với AUC_0-t": reg_auct["formula_text"],
                "R² (AUC_0-t)": round(reg_auct["R2"], 4),
                "R² (AUC_0-∞)": round(reg_aucinf["R2"], 4),
                "Số công thức": len(x_vals),
                "Số tham số Cmax": reg_cmax["n_params"],
                "Bậc tự do dư Cmax": n_cmax - reg_cmax["n_params"],
                "Bậc tự do dư AUC0-t": n_auc - reg_auct["n_params"],
                "Miền % hòa tan": f"{min(x_vals):.2f}–{max(x_vals):.2f}" if x_vals else "—",
                "Đánh giá Tương quan": (
                    "Chưa đủ dữ liệu đánh giá sai số hồi quy"
                    if n_cmax <= reg_cmax["n_params"] or n_auc <= reg_auct["n_params"] or len(set(x_vals)) < 2
                    else "R² mô tả độ khớp trên tập hiệu chuẩn"
                ),
            }
        )

    return {
        "available": c_available,
        "unavailable_reason": c_reason,
        "df_single": df_single,
        "single_col_x": col_x,
        "single_col_y": col_y,
        "single_reg": single_reg,
        "single_models": single_models,
        "single_models_df": single_models_df,
        "selected_level_c_model": active_c,
        "df_multi_matrix": pd.DataFrame(multi_matrix_rows),
        "df_multi_points": pd.DataFrame(multi_detail_points),
        "multi_curves_by_time": multi_curves_by_time,
    }


def build_level_d_correlation(
    selected_formulations: List[str],
    diss_stage_by_form: Dict[str, Dict[str, Any]],
    diss_models_by_form: Dict[str, Dict[str, Any]],
    oral_nca_by_form: Dict[str, Dict[str, Any]],
    eval_time_h: float = 4.0,
) -> Dict[str, Any]:
    """
    Thiết lập Tương quan Mức D (Level D Correlation - Tương quan Thứ bậc / Bán định lượng):
    Xếp hạng tốc độ hòa tan In Vitro và tốc độ hấp thu In Vivo, tính hệ số tương quan hạng Spearman & Kendall.
    """
    t_eval = max(float(eval_time_h), 1e-4)
    diss_col = "% Hòa tan tại 4h (%)" if abs(t_eval - 4.0) < 1e-6 else f"% Hòa tan tại {t_eval:g}h (%)"
    rows = []
    for form_name in selected_formulations:
        mdt_vitro = diss_stage_by_form.get(form_name, {}).get("mdt_info", {}).get("MDT_vitro", np.nan)
        diss_m = diss_models_by_form.get(form_name, {})
        f_diss_eval = float(evaluate_dissolution_model(diss_m, np.array([t_eval]))[0])
        t50_vitro = invert_dissolution_model(diss_m, 50.0)
        nca = oral_nca_by_form.get(form_name, {})
        cmax = float(nca.get("Cmax", np.nan))
        tmax = float(nca.get("Tmax", np.nan))
        mrt_oral = float(nca.get("MRT", np.nan))

        row_item = {
            "Công thức": form_name,
            diss_col: round(f_diss_eval, 2),
            "t_50% In Vitro (h)": round(t50_vitro, 2) if np.isfinite(t50_vitro) else np.nan,
            "MDT_vitro (h)": round(mdt_vitro, 2) if np.isfinite(mdt_vitro) else np.nan,
            "Cmax In Vivo (mg/L)": round(cmax, 4),
            "Tmax In Vivo (h)": round(tmax, 2),
            "MRT_oral In Vivo (h)": round(mrt_oral, 2),
        }
        rows.append(row_item)

    df_d = pd.DataFrame(rows)
    if not df_d.empty and len(df_d) >= 2:
        # Xếp hạng tốc độ giải phóng In Vitro (1 = Chậm nhất -> N = Nhanh nhất theo % Hòa tan tại t_eval)
        df_d["Hạng Tốc độ In Vitro"] = df_d[diss_col].rank(ascending=True, method="min").astype(int)
        df_d["Hạng Tốc độ In Vivo (Cmax)"] = df_d["Cmax In Vivo (mg/L)"].rank(ascending=True, method="min").astype(int)
        df_d["Khớp Thứ bậc (Rank Match)"] = np.where(
            df_d["Hạng Tốc độ In Vitro"] == df_d["Hạng Tốc độ In Vivo (Cmax)"],
            "Đúng thứ tự (✓)",
            "Lệch thứ tự (✗)",
        )
        rho_s, p_spearman = stats.spearmanr(df_d[diss_col], df_d["Cmax In Vivo (mg/L)"])
        tau_k, p_kendall = stats.kendalltau(df_d[diss_col], df_d["Cmax In Vivo (mg/L)"])
        d_available = True
        d_reason = ""
    else:
        rho_s, p_spearman, tau_k, p_kendall = np.nan, np.nan, np.nan, np.nan
        d_available = False
        d_reason = (
            "Cần tối thiểu 2 công thức bào chế (khuyến nghị ≥ 3) để xếp hạng và tính tương quan thứ bậc Mức D "
            "(Spearman ρ_s, Kendall τ_k). Hiện chỉ có dữ liệu của 1 công thức."
            if len(df_d) == 1
            else "Chưa có đủ dữ liệu tối thiểu 2 công thức để thiết lập tương quan Mức D."
        )

    return {
        "available": d_available,
        "unavailable_reason": d_reason,
        "df_level_d": df_d,
        "eval_time_h": t_eval,
        "diss_col_name": diss_col,
        "spearman_rho": float(rho_s) if np.isfinite(rho_s) else np.nan,
        "spearman_p": float(p_spearman) if np.isfinite(p_spearman) else np.nan,
        "kendall_tau": float(tau_k) if np.isfinite(tau_k) else np.nan,
        "kendall_p": float(p_kendall) if np.isfinite(p_kendall) else np.nan,
    }
