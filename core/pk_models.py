"""
Mô hình hóa Dược động học Ngăn (Compartmental PK Modeling: 1, 2, 3 ngăn)
cho đường Tĩnh mạch nhanh (IV Bolus), Truyền tĩnh mạch (IV Infusion), Dung dịch uống (Oral Solution)
và Đường uống giải phóng kéo dài (Oral Compartmental PK).
Tích hợp thuật toán Tách phần dư (Method of Residuals / Feathering) xuất bảng chi tiết từng bước
và tối ưu hóa phi tuyến có trọng số (Weighted Nonlinear Least Squares).
"""

from typing import Dict, Any, Tuple, List, Optional, Sequence
import numpy as np
import pandas as pd
from scipy.optimize import curve_fit

from core.metrics import compute_gof_metrics, compute_weighted_residuals


def feathering_initial_guess(
    t: np.ndarray,
    c: np.ndarray,
    n_comp: int = 2,
) -> Tuple[List[float], pd.DataFrame]:
    """
    Thực hiện thuật toán Tách phần dư (Method of Residuals / Feathering)
    để tìm bộ thông số khởi tạo [A_1, lambda_1, A_2, lambda_2, ...] (với lambda_1 > lambda_2 > ...)
    và xuất bảng tính chi tiết "Hộp trắng toán học" phục vụ giảng dạy.
    """
    t = np.asarray(t, dtype=float)
    c = np.asarray(c, dtype=float)
    mask = (t > 0) & (c > 0)
    t_pos = t[mask]
    c_pos = c[mask]

    if len(t_pos) < 3:
        if n_comp == 1:
            return [10.0, 0.2], pd.DataFrame()
        elif n_comp == 2:
            return [6.0, 0.8, 4.0, 0.15], pd.DataFrame()
        else:
            return [5.0, 1.5, 3.0, 0.5, 2.0, 0.12], pd.DataFrame()

    # Bước 1: Tách pha thải trừ cuối cùng (Pha chậm nhất lambda_z) từ 4 điểm cuối
    n_tail = min(max(3, len(t_pos) // 3), len(t_pos))
    t_tail = t_pos[-n_tail:]
    ln_c_tail = np.log(c_pos[-n_tail:])
    slope_z, intercept_z = np.polyfit(t_tail, ln_c_tail, 1)
    lambda_z = float(max(-slope_z, 0.02))
    a_z = float(np.exp(intercept_z))

    c_tail_extrap = a_z * np.exp(-lambda_z * t_pos)
    res_1 = c_pos - c_tail_extrap

    feather_df = pd.DataFrame(
        {
            "Thời gian t (h)": t_pos,
            "C_obs (mg/L)": c_pos,
            "ln(C_obs)": np.round(np.log(c_pos), 4),
            "C_ngoại suy pha cuối": np.round(c_tail_extrap, 4),
            "Phần dư bậc 1 (R1 = C_obs - C_cuối)": np.round(res_1, 4),
        }
    )

    if n_comp == 1:
        return [a_z, lambda_z], feather_df

    # Bước 2: Tách pha phân bố (cho mô hình 2 hoặc 3 ngăn) từ các điểm đầu có R1 > 0
    early_mask = (t_pos < t_tail[0]) & (res_1 > 1e-4)
    if np.sum(early_mask) >= 2:
        t_early = t_pos[early_mask]
        ln_r1 = np.log(res_1[early_mask])
        slope_1, intercept_1 = np.polyfit(t_early, ln_r1, 1)
        lambda_1 = float(max(-slope_1, lambda_z * 2.2))
        a_1 = float(np.exp(intercept_1))
    else:
        lambda_1 = lambda_z * 4.5
        a_1 = max(float(c_pos[0]) - a_z, a_z * 0.5)

    r1_extrap = a_1 * np.exp(-lambda_1 * t_pos)
    feather_df["R1_ngoại suy pha phân bố"] = np.round(r1_extrap, 4)

    if n_comp == 2:
        return [a_1, lambda_1, a_z, lambda_z], feather_df

    # Bước 3: Cho mô hình 3 ngăn (pha phân bố nhanh, pha phân bố trung gian, pha thải trừ cuối)
    res_2 = res_1 - r1_extrap
    feather_df["Phần dư bậc 2 (R2)"] = np.round(res_2, 4)
    a_fast = a_1 * 0.65
    lambda_fast = lambda_1 * 2.2
    a_mid = a_1 * 0.35
    lambda_mid = max(lambda_1 * 0.65, lambda_z * 2.0)
    return [a_fast, lambda_fast, a_mid, lambda_mid, a_z, lambda_z], feather_df


def eval_polyexp_iv_bolus(t: np.ndarray, params: Sequence[float]) -> np.ndarray:
    """Tính nồng độ C(t) cho IV Bolus từ các cặp (A_i, lambda_i)."""
    t = np.asarray(t, dtype=float)
    res = np.zeros_like(t, dtype=float)
    n_comp = len(params) // 2
    for i in range(n_comp):
        a_i = params[2 * i]
        l_i = params[2 * i + 1]
        res += a_i * np.exp(-l_i * np.maximum(t, 0.0))
    return res


def eval_polyexp_iv_infusion(t: np.ndarray, params: Sequence[float], t_inf: float) -> np.ndarray:
    """
    Tính nồng độ C(t) cho Truyền tĩnh mạch (IV Infusion trong thời gian t_inf).
    Ở đây A_i trong params là hệ số tương ứng với Bolus cùng liều D (tức là c_i * D).
    Khi truyền với tốc độ R0 = D / t_inf:
    - Với t <= t_inf: C(t) = sum (A_i / (lambda_i * t_inf)) * (1 - exp(-lambda_i * t))
    - Với t > t_inf:  C(t) = sum (A_i / (lambda_i * t_inf)) * (1 - exp(-lambda_i * t_inf)) * exp(-lambda_i * (t - t_inf))
    """
    t = np.asarray(t, dtype=float)
    t_inf = max(float(t_inf), 1e-4)
    res = np.zeros_like(t, dtype=float)
    n_comp = len(params) // 2
    for i in range(n_comp):
        a_i = params[2 * i]
        l_i = max(params[2 * i + 1], 1e-6)
        coeff = a_i / (l_i * t_inf)
        during = t <= t_inf
        after = t > t_inf
        res[during] += coeff * (1.0 - np.exp(-l_i * np.maximum(t[during], 0.0)))
        res[after] += coeff * (1.0 - np.exp(-l_i * t_inf)) * np.exp(-l_i * (t[after] - t_inf))
    return res


def eval_polyexp_oral_solution(t: np.ndarray, params: Sequence[float]) -> np.ndarray:
    """
    Tính nồng độ C(t) cho Dung dịch uống (Oral Solution) có hằng số hấp thu ka ở cuối danh sách params:
    params = [A_1, lambda_1, ..., A_n, lambda_n, ka]
    Trong đó A_i là hệ số chuẩn của đáp ứng xung nhân với F*D:
    C(t) = sum A_i * (ka / (ka - lambda_i)) * (exp(-lambda_i * t) - exp(-ka * t))
    """
    t = np.asarray(t, dtype=float)
    ka = max(float(params[-1]), 1e-4)
    n_comp = (len(params) - 1) // 2
    res = np.zeros_like(t, dtype=float)
    t_pos = np.maximum(t, 0.0)
    for i in range(n_comp):
        a_i = params[2 * i]
        l_i = params[2 * i + 1]
        if abs(ka - l_i) < 1e-4:
            l_i = ka - 1e-4
        res += a_i * (ka / (ka - l_i)) * (np.exp(-l_i * t_pos) - np.exp(-ka * t_pos))
    res[t <= 0] = 0.0
    return np.maximum(res, 0.0)


def convert_macro_to_micro(
    macro_pairs: List[Tuple[float, float]],
    dose: float,
) -> Dict[str, float]:
    """
    Quy đổi từ các thông số vĩ mô (A_i, lambda_i) của đáp ứng Bolus tương đương (đã sắp xếp lambda_1 > lambda_2 > ...)
    sang thông số vi mô (k10, k12, k21, k13, k31) và thông số dược động học hệ thống (Vc, Vdss, CL, AUC_inf, MRT, t1/2).
    """
    # Sắp xếp giảm dần theo lambda_i (pha nhanh -> pha chậm)
    pairs = sorted(macro_pairs, key=lambda x: x[1], reverse=True)
    n = len(pairs)
    a_vals = np.array([max(p[0], 1e-8) for p in pairs], dtype=float)
    l_vals = np.array([max(p[1], 1e-8) for p in pairs], dtype=float)

    c0 = float(np.sum(a_vals))
    vc = float(dose / c0) if c0 > 0 else np.nan
    auc_inf = float(np.sum(a_vals / l_vals))
    aumc_inf = float(np.sum(a_vals / (l_vals ** 2)))
    mrt_iv = (aumc_inf / auc_inf) if auc_inf > 0 else np.nan
    cl = (dose / auc_inf) if auc_inf > 0 else np.nan
    vdss = (cl * mrt_iv) if (np.isfinite(cl) and np.isfinite(mrt_iv)) else np.nan
    k10 = (cl / vc) if (np.isfinite(cl) and np.isfinite(vc) and vc > 0) else float(l_vals[-1])
    lambda_z = float(l_vals[-1])
    t_half_z = float(np.log(2.0) / lambda_z)

    result: Dict[str, float] = {
        "n_comp": n,
        "C0": c0,
        "Vc": vc,
        "Vdss": vdss,
        "CL": cl,
        "AUC_0_inf": auc_inf,
        "AUMC_0_inf": aumc_inf,
        "MRT": mrt_iv,
        "lambda_z": lambda_z,
        "t_half_z": t_half_z,
        "k10": k10,
        "k12": 0.0,
        "k21": 0.0,
        "k13": 0.0,
        "k31": 0.0,
        "Vp1": 0.0,
        "Vp2": 0.0,
    }

    for i in range(n):
        result[f"A{i+1}"] = float(a_vals[i])
        result[f"lambda{i+1}"] = float(l_vals[i])
        result[f"c{i+1}_unit"] = float(a_vals[i] / dose)

    if n == 2:
        a1, a2 = a_vals[0], a_vals[1]
        l1, l2 = l_vals[0], l_vals[1]
        k21 = float((a1 * l2 + a2 * l1) / (a1 + a2))
        k10 = float((l1 * l2) / k21) if k21 > 0 else k10
        k12 = float(max(l1 + l2 - k21 - k10, 0.0))
        vp1 = float(vc * (k12 / k21)) if k21 > 0 else 0.0
        result.update({"k10": k10, "k12": k12, "k21": k21, "Vp1": vp1})

    elif n == 3:
        a1, a2, a3 = a_vals[0], a_vals[1], a_vals[2]
        l1, l2, l3 = l_vals[0], l_vals[1], l_vals[2]
        # Hệ phương trình bậc hai cho k21 và k31 từ phần dư chuẩn hóa (f_i = A_i / C0)
        f1, f2, f3 = a1 / c0, a2 / c0, a3 / c0
        b_sum = f1 * (l2 + l3) + f2 * (l1 + l3) + f3 * (l1 + l2)
        c_prod = f1 * l2 * l3 + f2 * l1 * l3 + f3 * l1 * l2
        disc = max(b_sum ** 2 - 4.0 * c_prod, 0.0)
        k21 = float(0.5 * (b_sum + np.sqrt(disc)))
        k31 = float(max(0.5 * (b_sum - np.sqrt(disc)), 1e-5))
        k10 = float((l1 * l2 * l3) / (k21 * k31)) if (k21 * k31) > 0 else k10
        sum_l = l1 + l2 + l3
        sum_ll = l1 * l2 + l1 * l3 + l2 * l3
        if abs(k21 - k31) > 1e-5:
            k12 = float(max(((k21 ** 2) - k21 * (sum_l - k10 - k31) + (sum_ll - k10 * (k21 + k31) - k21 * k31)) / (k31 - k21), 0.0))
            k13 = float(max(sum_l - k10 - k21 - k31 - k12, 0.0))
        else:
            k12 = float(max(0.5 * (sum_l - k10 - k21 - k31), 0.0))
            k13 = k12
        vp1 = float(vc * (k12 / k21)) if k21 > 0 else 0.0
        vp2 = float(vc * (k13 / k31)) if k31 > 0 else 0.0
        result.update(
            {
                "k10": k10,
                "k12": k12,
                "k21": k21,
                "k13": k13,
                "k31": k31,
                "Vp1": vp1,
                "Vp2": vp2,
            }
        )

    return result


def fit_single_reference_model(
    t: np.ndarray,
    c: np.ndarray,
    n_comp: int,
    dose: float = 100.0,
    route: str = "Tiêm tĩnh mạch nhanh (IV Bolus)",
    t_inf: float = 1.0,
    weighting: str = "1",
) -> Dict[str, Any]:
    """Khớp một mô hình (1, 2 hoặc 3 ngăn) cho dữ liệu tham chiếu ở Tab 1."""
    t = np.asarray(t, dtype=float)
    c = np.asarray(c, dtype=float)
    mask = np.isfinite(t) & np.isfinite(c) & (t >= 0) & (c > 0)
    t_fit = t[mask]
    c_fit = c[mask]

    p0_base, feather_df = feathering_initial_guess(t_fit, c_fit, n_comp=n_comp)

    eps = 1e-6
    if "1/Y^2" in weighting or "1/Y2" in weighting:
        sigma = np.maximum(c_fit, eps)
        w_code = "1/Y^2"
    elif "1/Y" in weighting:
        sigma = np.sqrt(np.maximum(c_fit, eps))
        w_code = "1/Y"
    else:
        sigma = np.ones_like(c_fit)
        w_code = "1"

    is_infusion = "Infusion" in route or "Truyền" in route
    is_oral_sol = "Oral" in route or "Dung dịch" in route

    if is_oral_sol:
        p0 = p0_base + [2.5]
        lower = [1e-5] * len(p0)
        upper = [max(float(np.max(c_fit)) * 25.0, 100.0), 30.0] * n_comp + [50.0]

        def _model_fn(x, *p):
            return eval_polyexp_oral_solution(x, p)

    elif is_infusion:
        p0 = p0_base
        lower = [1e-5] * len(p0)
        upper = [max(float(np.max(c_fit)) * 25.0, 100.0), 30.0] * n_comp

        def _model_fn(x, *p):
            return eval_polyexp_iv_infusion(x, p, t_inf=t_inf)

    else:
        p0 = p0_base
        lower = [1e-5] * len(p0)
        upper = [max(float(np.max(c_fit)) * 25.0, 100.0), 30.0] * n_comp

        def _model_fn(x, *p):
            return eval_polyexp_iv_bolus(x, p)

    try:
        popt, _ = curve_fit(
            _model_fn,
            t_fit,
            c_fit,
            p0=p0,
            sigma=sigma,
            absolute_sigma=False,
            bounds=(lower, upper),
            maxfev=25000,
        )
    except Exception:
        popt = np.array(p0, dtype=float)

    c_pred = _model_fn(t_fit, *popt)
    gof = compute_gof_metrics(c_fit, c_pred, n_params=len(popt), weighting=w_code)
    wres = compute_weighted_residuals(c_fit, c_pred, weighting=w_code)

    macro_pairs = [(float(popt[2 * i]), float(popt[2 * i + 1])) for i in range(n_comp)]
    macro_pairs_sorted = sorted(macro_pairs, key=lambda x: x[1], reverse=True)
    pk_params = convert_macro_to_micro(macro_pairs_sorted, dose=dose)
    if is_oral_sol:
        pk_params["ka_ref"] = float(popt[-1])

    # Tạo lưới thời gian mịn để vẽ đồ thị
    t_max_plot = max(float(np.max(t_fit)), 24.0)
    t_smooth = np.linspace(0.01, t_max_plot, 300)
    c_smooth = _model_fn(t_smooth, *popt)

    return {
        "n_comp": n_comp,
        "model_name": f"Mô hình {n_comp} ngăn",
        "route": route,
        "dose": dose,
        "t_inf": t_inf,
        "weighting": w_code,
        "popt": [float(x) for x in popt],
        "macro_pairs": macro_pairs_sorted,
        "pk_params": pk_params,
        "gof": gof,
        "t_obs": t_fit,
        "c_obs": c_fit,
        "c_pred": c_pred,
        "wres": wres,
        "t_smooth": t_smooth,
        "c_smooth": c_smooth,
        "feather_df": feather_df,
    }


def fit_all_reference_models(
    df_iv: pd.DataFrame,
    dose: float = 100.0,
    route: str = "Tiêm tĩnh mạch nhanh (IV Bolus)",
    t_inf: float = 1.0,
    weighting: str = "Đồng nhất (w = 1)",
) -> Dict[str, Any]:
    """
    Khớp đồng thời cả 3 mô hình (1 ngăn, 2 ngăn, 3 ngăn) cho dữ liệu ở Tab 1,
    xếp hạng theo AIC và xác định mô hình tối ưu.
    """
    t = df_iv.iloc[:, 0].to_numpy(dtype=float)
    c = df_iv.iloc[:, 1].to_numpy(dtype=float)

    models_dict: Dict[int, Dict[str, Any]] = {}
    summary_rows = []

    for n_c in (1, 2, 3):
        res = fit_single_reference_model(
            t=t,
            c=c,
            n_comp=n_c,
            dose=dose,
            route=route,
            t_inf=t_inf,
            weighting=weighting,
        )
        models_dict[n_c] = res
        pk = res["pk_params"]
        gof = res["gof"]
        summary_rows.append(
            {
                "Mô hình": f"Mô hình {n_c} ngăn",
                "Số ngăn": n_c,
                "Số tham số (p)": gof["p"],
                "WSS": gof["WSS"],
                "R²": gof["R2"],
                "R²_adj": gof["R2_adj"],
                "AIC": gof["AIC"],
                "BIC": gof["BIC"],
                "Vc (L)": pk["Vc"],
                "Vdss (L)": pk["Vdss"],
                "CL (L/h)": pk["CL"],
                "k10 (h⁻¹)": pk["k10"],
                "k12 (h⁻¹)": pk["k12"],
                "k21 (h⁻¹)": pk["k21"],
                "t1/2,λz (h)": pk["t_half_z"],
                "AUC_0-∞ (mg·h/L)": pk["AUC_0_inf"],
                "MRT_IV (h)": pk["MRT"],
            }
        )

    summary_df = pd.DataFrame(summary_rows)
    best_idx = int(summary_df["AIC"].idxmin())
    best_n_comp = int(summary_df.loc[best_idx, "Số ngăn"])

    return {
        "models": models_dict,
        "summary_df": summary_df,
        "best_n_comp": best_n_comp,
    }


def evaluate_uir_from_locked_model(locked_model: Dict[str, Any], t: np.ndarray) -> np.ndarray:
    """
    Đánh giá hàm đáp ứng xung đơn vị UIR c_delta(t) = (1/D) * sum A_i * exp(-lambda_i * t)
    tại mảng thời gian t bất kỳ từ mô hình đã khóa ở Tab 1.
    """
    t = np.asarray(t, dtype=float)
    res = np.zeros_like(t, dtype=float)
    pos = t >= 0
    t_pos = t[pos]
    dose = float(locked_model.get("dose", 100.0))
    pairs = locked_model.get("macro_pairs", [])
    for a_i, l_i in pairs:
        res[pos] += (float(a_i) / dose) * np.exp(-float(l_i) * t_pos)
    return res


def fit_oral_compartmental_model(
    t: np.ndarray,
    c: np.ndarray,
    n_comp: int = 1,
    use_tlag: bool = True,
    weighting: str = "1",
) -> Dict[str, Any]:
    """
    Khớp mô hình 1, 2 hoặc 3 ngăn hấp thu bậc 1 (có hoặc không có T_lag)
    cho dữ liệu đường uống ở Phần 2.1 (Tab 2).
    """
    t = np.asarray(t, dtype=float)
    c = np.asarray(c, dtype=float)
    mask = np.isfinite(t) & np.isfinite(c) & (t >= 0)
    t_f = t[mask]
    c_f = np.maximum(c[mask], 0.0)

    c_max = float(np.max(c_f)) if len(c_f) > 0 else 5.0
    if n_comp == 1:
        p0 = [c_max * 1.4, 0.14, 0.65, 0.15] if use_tlag else [c_max * 1.4, 0.14, 0.65]
    elif n_comp == 2:
        p0 = [c_max * 0.9, 0.45, c_max * 0.6, 0.12, 0.85, 0.15] if use_tlag else [c_max * 0.9, 0.45, c_max * 0.6, 0.12, 0.85]
    else:
        p0 = (
            [c_max * 0.6, 0.9, c_max * 0.5, 0.35, c_max * 0.4, 0.11, 1.1, 0.15]
            if use_tlag
            else [c_max * 0.6, 0.9, c_max * 0.5, 0.35, c_max * 0.4, 0.11, 1.1]
        )

    def _oral_fn(x, *p):
        if use_tlag:
            tlag = p[-1]
            core_p = p[:-1]
        else:
            tlag = 0.0
            core_p = p
        dt = np.maximum(x - tlag, 0.0)
        val = eval_polyexp_oral_solution(dt, core_p)
        val[x <= tlag] = 0.0
        return val

    lower = [1e-5] * (2 * n_comp + 1) + ([0.0] if use_tlag else [])
    upper = [c_max * 30.0, 20.0] * n_comp + [25.0] + ([5.0] if use_tlag else [])

    try:
        popt, _ = curve_fit(_oral_fn, t_f, c_f, p0=p0, bounds=(lower, upper), maxfev=25000)
    except Exception:
        popt = np.array(p0, dtype=float)

    c_pred = _oral_fn(t_f, *popt)
    gof = compute_gof_metrics(c_f, c_pred, n_params=len(popt), weighting=weighting)

    if use_tlag:
        tlag_fit = float(popt[-1])
        ka_fit = float(popt[-2])
    else:
        tlag_fit = 0.0
        ka_fit = float(popt[-1])

    t_smooth = np.linspace(0.0, max(float(np.max(t_f)), 24.0), 300)
    c_smooth = _oral_fn(t_smooth, *popt)

    return {
        "n_comp": n_comp,
        "use_tlag": use_tlag,
        "ka": ka_fit,
        "Tlag": tlag_fit,
        "gof": gof,
        "t_obs": t_f,
        "c_obs": c_f,
        "c_pred": c_pred,
        "t_smooth": t_smooth,
        "c_smooth": c_smooth,
    }
