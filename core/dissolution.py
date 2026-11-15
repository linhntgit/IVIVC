"""
Mô hình hóa Động học Hòa tan In Vitro (Dissolution Modeling - Tab 3):
- Ma trận Hệ số tương đồng f2 và Hệ số khác biệt f1 theo tiêu chuẩn FDA
- Tính Thời gian Hòa tan Trung bình (MDT_vitro) bằng phương pháp Diện tích giữa hai đường cong (ABC)
- Khớp 6 phương trình động học hòa tan: Weibull, Hill (Sigmoid Emax), Wagner (Bậc 1),
  Korsmeyer-Peppas (kèm cảnh báo F_diss <= 60%), Higuchi, và Makoid-Banakar
- Hỗ trợ Nội suy đơn điệu từng khúc PCHIP và hàm ngược tìm t_vitro từ %F_diss phục vụ Levy Plot.
"""

from typing import Dict, Any, List, Tuple
import numpy as np
import pandas as pd
from scipy.optimize import curve_fit, brentq
from scipy.interpolate import PchipInterpolator

from core.metrics import compute_gof_metrics, compute_f1_f2


def compute_mdt_vitro(t: np.ndarray, f_diss: np.ndarray, monotone_tol: float = 1.5) -> Dict[str, Any]:
    """
    Tính Thời gian Hòa tan Trung bình (MDT_vitro) bằng phương pháp Diện tích ABC (Area Between Curves):
    ABC = int_0^{t_last} (F_last - F_diss(t)) dt
    MDT_vitro = ABC / F_last
    Đồng thời xuất bảng tính chi tiết từng phân đoạn cho sinh viên đối chiếu.
    """
    t = np.asarray(t, dtype=float)
    f_diss = np.asarray(f_diss, dtype=float)
    order = np.argsort(t)
    t = t[order]
    f_diss = np.clip(f_diss[order], 0.0, 100.0)
    if len(t) == 0 or t[0] > 0.0:
        t = np.insert(t, 0, 0.0)
        f_diss = np.insert(f_diss, 0, 0.0)

    dt = np.diff(t)
    df_raw = np.diff(f_diss)
    t_mid = 0.5 * (t[:-1] + t[1:])

    is_monotone_within_tol = bool(np.all(df_raw >= -float(monotone_tol)))
    monotonicity_adjusted = bool(is_monotone_within_tol and np.any(df_raw < 0.0))
    f_calc = np.maximum.accumulate(f_diss) if monotonicity_adjusted else f_diss
    df_calc = np.diff(f_calc)
    f_inf = float(f_calc[-1])

    # Diện tích dưới đường cong hòa tan AUC_diss và diện tích phần bù ABC
    d_auc_diss = 0.5 * (f_calc[:-1] + f_calc[1:]) * dt
    d_abc = (f_inf - 0.5 * (f_calc[:-1] + f_calc[1:])) * dt
    d_moment = t_mid * df_calc

    abc_total = float(np.sum(d_abc))
    mdt_abc = float(abc_total / f_inf) if f_inf > 0 and is_monotone_within_tol else np.nan

    step_df = pd.DataFrame(
        {
            "Khoảng thời gian (h)": [f"{t[i]:.2f} → {t[i+1]:.2f}" for i in range(len(dt))],
            "t_tb (h)": np.round(t_mid, 3),
            "Δt (h)": np.round(dt, 3),
            "ΔF_diss (%)": np.round(df_calc, 3),
            "t_tb · ΔF_diss": np.round(d_moment, 3),
            "ΔABC (%·h)": np.round(d_abc, 3),
        }
    )

    return {
        "MDT_vitro": mdt_abc,
        "ABC": abc_total,
        "F_inf": f_inf,
        "monotonicity_adjusted": monotonicity_adjusted,
        "step_df": step_df,
    }


def compute_f1_f2_matrix(df_diss_dict: Dict[str, pd.DataFrame]) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """
    Tính ma trận f2, ma trận f1 và bảng tổng hợp đánh giá cặp công thức theo tiêu chuẩn FDA.
    """
    names = list(df_diss_dict.keys())
    n = len(names)
    f2_mat = pd.DataFrame(np.full((n, n), 100.0), index=names, columns=names)
    f1_mat = pd.DataFrame(np.zeros((n, n)), index=names, columns=names)
    pair_rows = []

    for i in range(n):
        for j in range(i + 1, n):
            name_r = names[i]
            name_t = names[j]
            df_r = df_diss_dict[name_r]
            df_t = df_diss_dict[name_t]
            res = compute_f1_f2(
                df_r.iloc[:, 0].to_numpy(dtype=float),
                df_r.iloc[:, 1].to_numpy(dtype=float),
                df_t.iloc[:, 0].to_numpy(dtype=float),
                df_t.iloc[:, 1].to_numpy(dtype=float),
            )
            f2_val = res["f2"]
            f1_val = res["f1"]
            f2_mat.loc[name_r, name_t] = round(f2_val, 2)
            f2_mat.loc[name_t, name_r] = round(f2_val, 2)
            f1_mat.loc[name_r, name_t] = round(f1_val, 2)
            f1_mat.loc[name_t, name_r] = round(f1_val, 2)

            distinct_ok = (f2_val < 50.0) or (res["mean_diff"] >= 10.0)
            pair_rows.append(
                {
                    "Cặp công thức so sánh": f"{name_r} vs. {name_t}",
                    "Số mốc thời gian (n)": res["n_points"],
                    "Chênh lệch TB (%)": round(res["mean_diff"], 2),
                    "Hệ số khác biệt f1": round(f1_val, 2),
                    "Hệ số tương đồng f2": round(f2_val, 2),
                    "Đánh giá khác biệt cho IVIVC (FDA)": (
                        "ĐẠT (Khác biệt rõ rệt: f2 < 50)" if distinct_ok else "CẢNH BÁO (Quá giống nhau: f2 ≥ 50)"
                    ),
                }
            )

    return f2_mat, f1_mat, pd.DataFrame(pair_rows)


# --- Định nghĩa 6 hàm động học hòa tan chuẩn ---

def fn_weibull(t: np.ndarray, alpha: float, beta: float, fmax: float, tlag: float) -> np.ndarray:
    t = np.asarray(t, dtype=float)
    dt = np.maximum(t - tlag, 0.0)
    val = fmax * (1.0 - np.exp(-(dt ** beta) / max(alpha, 1e-6)))
    val[t <= tlag] = 0.0
    return val


def fn_hill(t: np.ndarray, t50: float, gamma: float, fmax: float, tlag: float) -> np.ndarray:
    t = np.asarray(t, dtype=float)
    dt = np.maximum(t - tlag, 0.0)
    num = dt ** gamma
    den = (max(t50, 1e-5) ** gamma) + num
    val = fmax * (num / np.maximum(den, 1e-12))
    val[t <= tlag] = 0.0
    return val


def fn_wagner(t: np.ndarray, kd: float, fmax: float, tlag: float) -> np.ndarray:
    t = np.asarray(t, dtype=float)
    dt = np.maximum(t - tlag, 0.0)
    val = fmax * (1.0 - np.exp(-kd * dt))
    val[t <= tlag] = 0.0
    return val


def fn_korsmeyer_peppas(t: np.ndarray, k_kp: float, n_exp: float) -> np.ndarray:
    t = np.asarray(t, dtype=float)
    t_pos = np.maximum(t, 0.0)
    return np.minimum(k_kp * (t_pos ** n_exp), 100.0)


def fn_higuchi(t: np.ndarray, k_h: float) -> np.ndarray:
    t = np.asarray(t, dtype=float)
    t_pos = np.maximum(t, 0.0)
    return np.minimum(k_h * np.sqrt(t_pos), 100.0)


def fn_makoid_banakar(t: np.ndarray, k_mb: float, n_exp: float, c_decay: float) -> np.ndarray:
    t = np.asarray(t, dtype=float)
    t_pos = np.maximum(t, 0.0)
    return np.clip(k_mb * (t_pos ** n_exp) * np.exp(-c_decay * t_pos), 0.0, 105.0)


def fit_all_dissolution_models(df_diss: pd.DataFrame) -> Dict[str, Any]:
    """
    Khớp cả 6 mô hình động học hòa tan (Weibull, Hill, Wagner, Korsmeyer-Peppas, Higuchi, Makoid-Banakar)
    cho 1 bảng dữ liệu hòa tan, xếp hạng theo AIC và kèm nội suy PCHIP.
    """
    t = df_diss.iloc[:, 0].to_numpy(dtype=float)
    f = df_diss.iloc[:, 1].to_numpy(dtype=float)
    order = np.argsort(t)
    t = t[order]
    f = np.clip(f[order], 0.0, 100.0)

    t_max = max(float(np.max(t)), 24.0)
    t_smooth = np.linspace(0.0, t_max, 300)

    models_out: Dict[str, Dict[str, Any]] = {}
    ranking_rows = []

    # 1. Weibull
    try:
        popt_w, _ = curve_fit(
            fn_weibull,
            t,
            f,
            p0=[8.0, 1.2, max(float(np.max(f)), 95.0), 0.0],
            bounds=([0.05, 0.1, 40.0, 0.0], [500.0, 5.0, 105.0, 4.0]),
            maxfev=20000,
        )
    except Exception:
        popt_w = np.array([8.0, 1.2, 99.0, 0.0])
    f_pred_w = fn_weibull(t, *popt_w)
    gof_w = compute_gof_metrics(f, f_pred_w, n_params=4)
    models_out["Weibull"] = {
        "model_name": "Weibull",
        "params": {
            "alpha": float(popt_w[0]),
            "beta": float(popt_w[1]),
            "Fmax": float(popt_w[2]),
            "Tlag": float(popt_w[3]),
        },
        "equation_str": (
            f"F_diss(t) = {popt_w[2]:.2f} · [1 - exp(-((t - {popt_w[3]:.2f})^{popt_w[1]:.3f}) / {popt_w[0]:.3f})]"
        ),
        "gof": gof_w,
        "t_obs": t,
        "f_obs": f,
        "f_pred": f_pred_w,
        "t_smooth": t_smooth,
        "f_smooth": fn_weibull(t_smooth, *popt_w),
        "warning": None,
    }

    # 2. Hill (Sigmoid Emax)
    try:
        popt_h, _ = curve_fit(
            fn_hill,
            t,
            f,
            p0=[4.0, 1.5, max(float(np.max(f)), 95.0), 0.0],
            bounds=([0.05, 0.2, 40.0, 0.0], [100.0, 8.0, 105.0, 4.0]),
            maxfev=20000,
        )
    except Exception:
        popt_h = np.array([4.0, 1.5, 99.0, 0.0])
    f_pred_h = fn_hill(t, *popt_h)
    gof_h = compute_gof_metrics(f, f_pred_h, n_params=4)
    models_out["Hill (Sigmoid Emax)"] = {
        "model_name": "Hill (Sigmoid Emax)",
        "params": {
            "t50": float(popt_h[0]),
            "gamma": float(popt_h[1]),
            "Fmax": float(popt_h[2]),
            "Tlag": float(popt_h[3]),
        },
        "equation_str": (
            f"F_diss(t) = {popt_h[2]:.2f} · (t - {popt_h[3]:.2f})^{popt_h[1]:.3f} / "
            f"({popt_h[0]:.2f}^{popt_h[1]:.3f} + (t - {popt_h[3]:.2f})^{popt_h[1]:.3f})"
        ),
        "gof": gof_h,
        "t_obs": t,
        "f_obs": f,
        "f_pred": f_pred_h,
        "t_smooth": t_smooth,
        "f_smooth": fn_hill(t_smooth, *popt_h),
        "warning": None,
    }

    # 3. Wagner (Bậc 1 có Fmax)
    try:
        popt_wag, _ = curve_fit(
            fn_wagner,
            t,
            f,
            p0=[0.25, max(float(np.max(f)), 95.0), 0.0],
            bounds=([0.001, 40.0, 0.0], [10.0, 105.0, 4.0]),
            maxfev=20000,
        )
    except Exception:
        popt_wag = np.array([0.25, 99.0, 0.0])
    f_pred_wag = fn_wagner(t, *popt_wag)
    gof_wag = compute_gof_metrics(f, f_pred_wag, n_params=3)
    models_out["Wagner (Bậc 1)"] = {
        "model_name": "Wagner (Bậc 1)",
        "params": {
            "kd": float(popt_wag[0]),
            "Fmax": float(popt_wag[1]),
            "Tlag": float(popt_wag[2]),
        },
        "equation_str": f"F_diss(t) = {popt_wag[1]:.2f} · [1 - exp(-{popt_wag[0]:.4f} · (t - {popt_wag[2]:.2f}))]",
        "gof": gof_wag,
        "t_obs": t,
        "f_obs": f,
        "f_pred": f_pred_wag,
        "t_smooth": t_smooth,
        "f_smooth": fn_wagner(t_smooth, *popt_wag),
        "warning": None,
    }

    # 4. Korsmeyer-Peppas (ưu tiên khớp vùng F <= 60% nếu có đủ >= 3 điểm, đánh giá trên toàn miền)
    mask_60 = (t > 0) & (f <= 65.0)
    t_kp = t[mask_60] if np.sum(mask_60) >= 3 else t[t > 0]
    f_kp = f[mask_60] if np.sum(mask_60) >= 3 else f[t > 0]
    try:
        popt_kp, _ = curve_fit(
            fn_korsmeyer_peppas,
            t_kp,
            f_kp,
            p0=[25.0, 0.55],
            bounds=([0.1, 0.05], [100.0, 2.5]),
            maxfev=15000,
        )
    except Exception:
        popt_kp = np.array([25.0, 0.55])
    f_pred_kp_sub = fn_korsmeyer_peppas(t_kp, *popt_kp)
    gof_kp_sub = compute_gof_metrics(f_kp, f_pred_kp_sub, n_params=2)
    f_pred_kp = fn_korsmeyer_peppas(t, *popt_kp)
    gof_kp_full = compute_gof_metrics(f, f_pred_kp, n_params=2)
    gof_kp = dict(gof_kp_sub)
    gof_kp.update(
        {
            "AIC_full_curve": float(gof_kp_full["AIC"]),
            "BIC_full_curve": float(gof_kp_full["BIC"]),
            "R2_full_curve": float(gof_kp_full["R2"]),
            "R2_adj_full_curve": float(gof_kp_full["R2_adj"]),
            "WSS_full_curve": float(gof_kp_full["WSS"]),
            "n_fit_points": int(len(t_kp)),
        }
    )
    models_out["Korsmeyer-Peppas"] = {
        "model_name": "Korsmeyer-Peppas",
        "params": {"k_KP": float(popt_kp[0]), "n": float(popt_kp[1])},
        "equation_str": f"F_diss(t) = {popt_kp[0]:.3f} · t^{popt_kp[1]:.3f}",
        "gof": gof_kp,
        "t_obs": t,
        "f_obs": f,
        "f_pred": f_pred_kp,
        "t_smooth": t_smooth,
        "f_smooth": fn_korsmeyer_peppas(t_smooth, *popt_kp),
        "warning": "Lưu ý lý thuyết: Phương trình Korsmeyer-Peppas chỉ có giá trị cơ chế chính xác ở phần đường cong F_diss ≤ 60%.",
    }

    # 5. Higuchi
    try:
        popt_hig, _ = curve_fit(
            fn_higuchi,
            t,
            f,
            p0=[22.0],
            bounds=([0.1], [100.0]),
            maxfev=10000,
        )
    except Exception:
        popt_hig = np.array([22.0])
    f_pred_hig = fn_higuchi(t, *popt_hig)
    gof_hig = compute_gof_metrics(f, f_pred_hig, n_params=1)
    models_out["Higuchi"] = {
        "model_name": "Higuchi",
        "params": {"k_H": float(popt_hig[0])},
        "equation_str": f"F_diss(t) = {popt_hig[0]:.3f} · √t",
        "gof": gof_hig,
        "t_obs": t,
        "f_obs": f,
        "f_pred": f_pred_hig,
        "t_smooth": t_smooth,
        "f_smooth": fn_higuchi(t_smooth, *popt_hig),
        "warning": None,
    }

    # 6. Makoid-Banakar
    try:
        popt_mb, _ = curve_fit(
            fn_makoid_banakar,
            t,
            f,
            p0=[25.0, 0.85, 0.04],
            bounds=([0.1, 0.05, 0.0], [150.0, 3.0, 2.0]),
            maxfev=20000,
        )
    except Exception:
        popt_mb = np.array([25.0, 0.85, 0.04])
    f_pred_mb = fn_makoid_banakar(t, *popt_mb)
    gof_mb = compute_gof_metrics(f, f_pred_mb, n_params=3)
    models_out["Makoid-Banakar"] = {
        "model_name": "Makoid-Banakar",
        "params": {
            "k_MB": float(popt_mb[0]),
            "n": float(popt_mb[1]),
            "c": float(popt_mb[2]),
        },
        "equation_str": f"F_diss(t) = {popt_mb[0]:.3f} · t^{popt_mb[1]:.3f} · exp(-{popt_mb[2]:.4f}·t)",
        "gof": gof_mb,
        "t_obs": t,
        "f_obs": f,
        "f_pred": f_pred_mb,
        "t_smooth": t_smooth,
        "f_smooth": fn_makoid_banakar(t_smooth, *popt_mb),
        "warning": None,
    }

    # Tổng hợp bảng xếp hạng
    for m_name, m_data in models_out.items():
        g = m_data["gof"]
        p_str = ", ".join([f"{k}={v:.3f}" for k, v in m_data["params"].items()])
        ranking_rows.append(
            {
                "Mô hình Hòa tan": m_name,
                "Phương trình khớp": m_data["equation_str"],
                "Tham số ước lượng": p_str,
                "Số tham số (p)": g["p"],
                "WSS (SSR)": g["WSS"],
                "R²": g["R2"],
                "R²_adj": g["R2_adj"],
                "AIC": g["AIC"],
                "BIC": g["BIC"],
            }
        )

    ranking_df = pd.DataFrame(ranking_rows)
    comparable_aics = np.array(
        [
            float(models_out[m_name]["gof"].get("AIC_full_curve", models_out[m_name]["gof"]["AIC"]))
            for m_name in ranking_df["Mô hình Hòa tan"]
        ],
        dtype=float,
    )
    best_idx = int(np.nanargmin(comparable_aics)) if np.any(np.isfinite(comparable_aics)) else 0
    best_model_name = str(ranking_df.loc[best_idx, "Mô hình Hòa tan"])

    # Nội suy PCHIP đơn điệu từng khúc dự phòng
    t_unique, idx_u = np.unique(t, return_index=True)
    f_mono = np.maximum.accumulate(f[idx_u])
    pchip_fn = PchipInterpolator(t_unique, f_mono, extrapolate=True)
    f_pchip_smooth = np.clip(pchip_fn(t_smooth), 0.0, float(f_mono[-1]))

    models_out["Nội suy đơn điệu PCHIP"] = {
        "model_name": "Nội suy đơn điệu PCHIP",
        "params": {"n_nodes": len(t_unique)},
        "equation_str": "Nội suy đa thức bậc 3 đơn điệu từng khúc PCHIP qua các mốc thực nghiệm",
        "gof": {"p": len(t_unique), "WSS": 0.0, "R2": 1.0, "R2_adj": 1.0, "AIC": np.nan, "BIC": np.nan},
        "t_obs": t_unique,
        "f_obs": f_mono,
        "f_pred": f_mono,
        "t_smooth": t_smooth,
        "f_smooth": f_pchip_smooth,
        "warning": None,
    }

    mdt_info = compute_mdt_vitro(t, f)

    return {
        "models": models_out,
        "ranking_df": ranking_df,
        "best_model_name": best_model_name,
        "mdt_info": mdt_info,
    }


def evaluate_dissolution_model(model_info: Dict[str, Any], t: np.ndarray) -> np.ndarray:
    """Tính giá trị %F_diss(t) tại mảng thời gian t bất kỳ từ mô hình hòa tan đã chọn."""
    t = np.asarray(t, dtype=float)
    name = model_info.get("model_name", "Weibull")
    p = model_info.get("params", {})

    if name == "Weibull":
        return fn_weibull(t, p.get("alpha", 8.0), p.get("beta", 1.2), p.get("Fmax", 100.0), p.get("Tlag", 0.0))
    if name == "Hill (Sigmoid Emax)":
        return fn_hill(t, p.get("t50", 4.0), p.get("gamma", 1.5), p.get("Fmax", 100.0), p.get("Tlag", 0.0))
    if name == "Wagner (Bậc 1)":
        return fn_wagner(t, p.get("kd", 0.25), p.get("Fmax", 100.0), p.get("Tlag", 0.0))
    if name == "Korsmeyer-Peppas":
        return fn_korsmeyer_peppas(t, p.get("k_KP", 25.0), p.get("n", 0.55))
    if name == "Higuchi":
        return fn_higuchi(t, p.get("k_H", 22.0))
    if name == "Makoid-Banakar":
        return fn_makoid_banakar(t, p.get("k_MB", 25.0), p.get("n", 0.85), p.get("c", 0.04))

    # Nội suy PCHIP
    t_obs = np.asarray(model_info.get("t_obs", [0.0, 24.0]), dtype=float)
    f_obs = np.asarray(model_info.get("f_obs", [0.0, 100.0]), dtype=float)
    mask = np.isfinite(t_obs) & np.isfinite(f_obs)
    t_obs = t_obs[mask]
    f_obs = f_obs[mask]
    if len(t_obs) == 0:
        return np.zeros_like(t)
    if len(t_obs) == 1:
        return np.full_like(t, float(f_obs[0]))
    t_u, idx_u = np.unique(t_obs, return_index=True)
    if len(t_u) < 2:
        return np.full_like(t, float(f_obs[idx_u[0]]))
    f_u = np.maximum.accumulate(f_obs[idx_u])
    interp = PchipInterpolator(t_u, f_u, extrapolate=True)
    res = np.clip(interp(np.clip(t, float(t_u[0]), float(t_u[-1]))), 0.0, float(f_u[-1]))
    res[t <= 0] = 0.0
    return res


def invert_dissolution_model(model_info: Dict[str, Any], target_pct: float) -> float:
    """
    Hàm ngược của mô hình hòa tan: Tìm thời gian t_vitro (h) để đạt mức hòa tan target_pct (%).
    Phục vụ xây dựng Levy Plot ở Tab 4.
    """
    target_pct = float(target_pct)
    if target_pct <= 0.0:
        return 0.0

    name = model_info.get("model_name", "Weibull")
    p = model_info.get("params", {})

    if name == "Weibull":
        fmax = float(p.get("Fmax", 100.0))
        alpha = float(p.get("alpha", 8.0))
        beta = float(p.get("beta", 1.2))
        tlag = float(p.get("Tlag", 0.0))
        if target_pct >= fmax:
            return np.nan
        ratio = target_pct / fmax
        return float(tlag + ((-alpha * np.log(1.0 - ratio)) ** (1.0 / beta)))

    if name == "Hill (Sigmoid Emax)":
        fmax = float(p.get("Fmax", 100.0))
        t50 = float(p.get("t50", 4.0))
        gamma = float(p.get("gamma", 1.5))
        tlag = float(p.get("Tlag", 0.0))
        if target_pct >= fmax:
            return np.nan
        ratio = target_pct / fmax
        return float(tlag + t50 * ((ratio / (1.0 - ratio)) ** (1.0 / gamma)))

    if name == "Wagner (Bậc 1)":
        fmax = float(p.get("Fmax", 100.0))
        kd = float(p.get("kd", 0.25))
        tlag = float(p.get("Tlag", 0.0))
        if target_pct >= fmax:
            return np.nan
        ratio = target_pct / fmax
        return float(tlag - np.log(1.0 - ratio) / max(kd, 1e-6))

    # Giải số học trên đoạn [0, 72h] cho các mô hình còn lại hoặc PCHIP
    def _obj(x):
        return float(evaluate_dissolution_model(model_info, np.array([x]))[0]) - target_pct

    try:
        if _obj(0.0) >= 0:
            return 0.0
        for hi in (24.0, 48.0, 96.0):
            if _obj(hi) >= 0:
                return float(brentq(_obj, 0.0, hi, xtol=1e-4))
    except Exception:
        pass
    return np.nan
