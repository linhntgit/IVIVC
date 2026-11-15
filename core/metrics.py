"""
Module tính toán các chỉ số Dược động học Không ngăn (NCA), Thống kê Độ phù hợp Mô hình (GOF),
Hệ số Tương đồng Hòa tan (f1, f2), và Sai số Dự đoán Phần trăm (%PE) theo hướng dẫn FDA (1997).
"""

from typing import Dict, Any, Tuple, List
import numpy as np
import pandas as pd


def compute_gof_metrics(
    y_obs: np.ndarray,
    y_pred: np.ndarray,
    n_params: int,
    weighting: str = "1",
) -> Dict[str, float]:
    """
    Tính bộ chỉ số Goodness-of-Fit (GOF) cho hồi quy phi tuyến:
    - WSS (Weighted Sum of Squares)
    - SSR (Unweighted Residual Sum of Squares)
    - R2 (Hệ số xác định)
    - R2_adj (Hệ số xác định hiệu chỉnh)
    - AIC (Tiêu chuẩn thông tin Akaike: N * ln(WSS) + 2*p)
    - BIC (Tiêu chuẩn thông tin Bayes: N * ln(WSS) + p*ln(N))
    """
    y_obs = np.asarray(y_obs, dtype=float)
    y_pred = np.asarray(y_pred, dtype=float)
    mask = np.isfinite(y_obs) & np.isfinite(y_pred)
    y_o = y_obs[mask]
    y_p = y_pred[mask]
    n = len(y_o)
    if n == 0:
        return {
            "N": 0,
            "p": n_params,
            "WSS": np.nan,
            "SSR": np.nan,
            "R2": np.nan,
            "R2_adj": np.nan,
            "AIC": np.nan,
            "BIC": np.nan,
        }

    # Tính trọng số w_i
    eps = 1e-8
    if weighting in ("1/Y", "1/Y_obs"):
        w = 1.0 / np.maximum(np.abs(y_o), eps)
    elif weighting in ("1/Y^2", "1/Y2", "1/Y_obs^2"):
        w = 1.0 / (np.maximum(np.abs(y_o), eps) ** 2)
    else:
        w = np.ones_like(y_o)

    residuals = y_o - y_p
    wss = float(np.sum(w * (residuals ** 2)))
    ssr = float(np.sum(residuals ** 2))
    sst = float(np.sum((y_o - np.mean(y_o)) ** 2))

    r2 = 1.0 - (ssr / sst) if sst > 1e-15 else 1.0
    if n > n_params:
        r2_adj = 1.0 - ((1.0 - r2) * (n - 1.0) / (n - n_params))
    else:
        r2_adj = r2

    wss_safe = max(wss, 1e-30)
    aic = float(n * np.log(wss_safe) + 2.0 * n_params)
    bic = float(n * np.log(wss_safe) + n_params * np.log(max(n, 1)))

    return {
        "N": int(n),
        "p": int(n_params),
        "WSS": wss,
        "SSR": ssr,
        "R2": float(r2),
        "R2_adj": float(r2_adj),
        "AIC": aic,
        "BIC": bic,
    }


def compute_weighted_residuals(
    y_obs: np.ndarray,
    y_pred: np.ndarray,
    weighting: str = "1",
) -> np.ndarray:
    """Tính phần dư có trọng số WRES = sqrt(w_i) * (Y_obs - Y_pred)."""
    y_obs = np.asarray(y_obs, dtype=float)
    y_pred = np.asarray(y_pred, dtype=float)
    eps = 1e-8
    if weighting in ("1/Y", "1/Y_obs"):
        w = 1.0 / np.maximum(np.abs(y_obs), eps)
    elif weighting in ("1/Y^2", "1/Y2", "1/Y_obs^2"):
        w = 1.0 / (np.maximum(np.abs(y_obs), eps) ** 2)
    else:
        w = np.ones_like(y_obs)
    return np.sqrt(w) * (y_obs - y_pred)


def compute_nca_parameters(
    t: np.ndarray,
    c: np.ndarray,
    dose: float = 100.0,
    auc_inf_iv: float = None,
    dose_iv: float = None,
    n_terminal_points: int = 4,
    auto_lambda_z: bool = True,
    is_iv: bool = False,
    lloq: float = 0.0,
    auc_method: str = "linear",
    extrapolate_iv_c0: bool = False,
) -> Dict[str, Any]:
    """
    Tính toán đầy đủ các thông số Phân tích Không ngăn (Non-Compartmental Analysis - NCA)
    kèm bảng chi tiết từng phân đoạn hình thang (White-Box Step-by-Step Table).
    """
    t = np.asarray(t, dtype=float)
    c = np.asarray(c, dtype=float)
    if (t.ndim != 1 or c.ndim != 1 or len(t) != len(c) or len(t) < 2
            or not np.all(np.isfinite(t)) or not np.all(np.isfinite(c))
            or np.any(t < 0) or np.any(c < 0) or len(np.unique(t)) != len(t)):
        raise ValueError("NCA requires paired finite, nonnegative observations at distinct times.")
    order = np.argsort(t)
    t = t[order]
    c = np.maximum(c[order], 0.0)

    if not np.isfinite(lloq) or lloq < 0:
        raise ValueError("LLOQ phải hữu hạn và không âm.")
    blq = (c < lloq) | (c == 0)
    blq_times = t[blq].tolist()
    c[blq] = 0.0
    quantifiable = np.flatnonzero(~blq)
    if quantifiable.size:
        last = quantifiable[-1] + 1
        t, c = t[:last], c[:last]

    # Only assume a zero predose concentration for oral data, never an IV bolus.
    c0_back_extrap = np.nan
    if is_iv and len(t) > 0:
        if t[0] > 0:
            if len(t) >= 2 and c[0] > 0 and c[1] > 0 and c[0] > c[1] and (t[1] - t[0]) > 0:
                slope_0 = np.log(c[1] / c[0]) / (t[1] - t[0])
                c0_back_extrap = float(c[0] * np.exp(-slope_0 * t[0]))
            else:
                c0_back_extrap = float(c[0])
        else:
            c0_back_extrap = float(c[0])

    if len(t) > 0 and t[0] > 0 and not is_iv:
        t_calc = np.insert(t, 0, 0.0)
        c_calc = np.insert(c, 0, 0.0)
    elif len(t) > 0 and t[0] > 0 and is_iv and extrapolate_iv_c0:
        t_calc = np.insert(t, 0, 0.0)
        c_calc = np.insert(c, 0, c0_back_extrap)
    else:
        t_calc = t.copy()
        c_calc = c.copy()

    idx_max = int(np.argmax(c_calc))
    c_max = float(c_calc[idx_max])
    t_max = float(t_calc[idx_max])

    # Tính diện tích hình thang (linear hoặc linear-up / log-down) từng phân đoạn (AUC và AUMC)
    dt = np.diff(t_calc)
    tc = t_calc * c_calc
    use_log_down = "log" in str(auc_method).lower()
    if use_log_down:
        d_auc = np.zeros_like(dt, dtype=float)
        d_aumc = np.zeros_like(dt, dtype=float)
        for idx_seg in range(len(dt)):
            dt_i = float(dt[idx_seg])
            if dt_i <= 0.0:
                continue
            c1, c2 = float(c_calc[idx_seg]), float(c_calc[idx_seg + 1])
            t1, t2 = float(t_calc[idx_seg]), float(t_calc[idx_seg + 1])
            if c2 < c1 and c1 > 0.0 and c2 > 0.0:
                ln_ratio = np.log(c1 / c2)
                k_seg = ln_ratio / dt_i
                d_auc[idx_seg] = (c1 - c2) / k_seg
                d_aumc[idx_seg] = ((t1 * c1 - t2 * c2) / k_seg) + ((c1 - c2) / (k_seg ** 2))
            else:
                d_auc[idx_seg] = 0.5 * (c1 + c2) * dt_i
                d_aumc[idx_seg] = 0.5 * (t1 * c1 + t2 * c2) * dt_i
    else:
        d_auc = 0.5 * (c_calc[:-1] + c_calc[1:]) * dt
        d_aumc = 0.5 * (tc[:-1] + tc[1:]) * dt

    cum_auc = np.concatenate([[0.0], np.cumsum(d_auc)])
    cum_aumc = np.concatenate([[0.0], np.cumsum(d_aumc)])

    auc_0_t = float(cum_auc[-1])
    aumc_0_t = float(cum_aumc[-1])

    # Ước lượng hằng số tốc độ thải trừ pha cuối lambda_z thông minh (Smart lambda_z Selection theo R2_adj & AIC)
    pos_after_tmax = np.where((t_calc > t_max) & (c_calc > 0))[0]

    lambda_z = np.nan
    r2_lz = np.nan
    r2_adj_lz = np.nan
    aic_lz = np.nan
    n_pts_used = 0
    t_term = np.array([])

    if len(pos_after_tmax) >= 3 and auto_lambda_z:
        best_cand = None
        for k_cand in range(3, len(pos_after_tmax) + 1):
            sub_idx = pos_after_tmax[-k_cand:]
            t_cand = t_calc[sub_idx]
            ln_c_cand = np.log(c_calc[sub_idx])
            if np.max(t_cand) - np.min(t_cand) < 1e-4:
                continue
            slope, intercept = np.polyfit(t_cand, ln_c_cand, 1)
            lz_cand = -float(slope)
            if lz_cand <= 1e-5:
                continue
            res_cand = ln_c_cand - (slope * t_cand + intercept)
            ss_res = float(np.sum(res_cand ** 2))
            ss_tot = float(np.sum((ln_c_cand - np.mean(ln_c_cand)) ** 2))
            r2_c = float(1.0 - ss_res / ss_tot) if ss_tot > 1e-12 else 1.0
            r2_adj_c = float(1.0 - ((1.0 - r2_c) * (k_cand - 1) / (k_cand - 2)))
            mse_c = max(ss_res / k_cand, 1e-12)
            aic_c = float(k_cand * np.log(mse_c) + 2.0 * 2)
            cand_dict = {
                "k": k_cand,
                "lambda_z": float(lz_cand),
                "R2": r2_c,
                "R2_adj": r2_adj_c,
                "AIC": aic_c,
                "t_term": t_cand,
            }
            if best_cand is None:
                best_cand = cand_dict
            else:
                if cand_dict["R2_adj"] > best_cand["R2_adj"] + 1e-4:
                    best_cand = cand_dict
                elif abs(cand_dict["R2_adj"] - best_cand["R2_adj"]) <= 1e-4 and cand_dict["k"] > best_cand["k"]:
                    best_cand = cand_dict

        if best_cand is not None:
            lambda_z = best_cand["lambda_z"]
            r2_lz = best_cand["R2"]
            r2_adj_lz = best_cand["R2_adj"]
            aic_lz = best_cand["AIC"]
            n_pts_used = best_cand["k"]
            t_term = best_cand["t_term"]
    elif len(pos_after_tmax) >= 3:
        k_pts = min(max(n_terminal_points, 3), len(pos_after_tmax))
        sub_idx = pos_after_tmax[-k_pts:]
        t_term = t_calc[sub_idx]
        ln_c_term = np.log(c_calc[sub_idx])
        slope, intercept = np.polyfit(t_term, ln_c_term, 1)
        lambda_z = float(-slope) if slope < -1e-5 else np.nan
        ss_res = np.sum((ln_c_term - (slope * t_term + intercept)) ** 2)
        ss_tot = np.sum((ln_c_term - np.mean(ln_c_term)) ** 2)
        r2_lz = float(1.0 - ss_res / ss_tot) if ss_tot > 1e-12 else 1.0
        r2_adj_lz = float(1.0 - ((1.0 - r2_lz) * (k_pts - 1) / max(k_pts - 2, 1)))
        n_pts_used = k_pts if np.isfinite(lambda_z) else 0

    t_half = float(np.log(2.0) / lambda_z) if np.isfinite(lambda_z) else np.nan
    t_last = float(t_calc[-1])
    c_last = float(c_calc[-1])

    auc_extrap = c_last / lambda_z if np.isfinite(lambda_z) else np.nan
    auc_0_inf = auc_0_t + auc_extrap
    pct_auc_extrap = (auc_extrap / auc_0_inf * 100.0) if auc_0_inf > 0 else np.nan

    aumc_extrap = ((t_last * c_last / lambda_z) + (c_last / (lambda_z ** 2))) if np.isfinite(lambda_z) else np.nan
    aumc_0_inf = aumc_0_t + aumc_extrap

    mrt = (aumc_0_inf / auc_0_inf) if auc_0_inf > 0 else np.nan
    cl_f = (dose / auc_0_inf) if auc_0_inf > 0 else np.nan
    vz_f = (cl_f / lambda_z) if np.isfinite(lambda_z) and lambda_z > 0 else np.nan

    if auc_inf_iv is not None and auc_inf_iv > 0 and dose_iv is not None and dose > 0:
        f_abs_bioavail = float((auc_0_inf * dose_iv) / (auc_inf_iv * dose))
    else:
        f_abs_bioavail = np.nan

    # Tạo bảng chi tiết từng phân đoạn ("Hộp trắng toán học")
    step_rows = []
    for i in range(len(t_calc)):
        step_rows.append(
            {
                "Mốc i": i,
                "Thời gian t_i (h)": float(t_calc[i]),
                "Nồng độ C_i (mg/L)": float(c_calc[i]),
                "t_i * C_i (mg·h/L)": float(tc[i]),
                "ΔAUC (t_{i-1}→t_i)": float(d_auc[i - 1]) if i > 0 else 0.0,
                "AUC tích lũy (0→t_i)": float(cum_auc[i]),
                "ΔAUMC (t_{i-1}→t_i)": float(d_aumc[i - 1]) if i > 0 else 0.0,
                "AUMC tích lũy (0→t_i)": float(cum_aumc[i]),
            }
        )

    return {
        "Cmax": c_max,
        "Tmax": t_max,
        "lambda_z": lambda_z,
        "R2_lambda_z": r2_lz,
        "R2_adj_lambda_z": r2_adj_lz,
        "AIC_lambda_z": aic_lz,
        "n_points_lambda_z": n_pts_used,
        "lambda_z_points": t_term.tolist() if len(t_term) > 0 else [],
        "t_half": t_half,
        "AUC_0_t": auc_0_t,
        "AUC_0_inf": auc_0_inf,
        "pct_AUC_extrap": pct_auc_extrap,
        "AUMC_0_t": aumc_0_t,
        "AUMC_0_inf": aumc_0_inf,
        "MRT": mrt,
        "CL_F": cl_f,
        "Vz_F": vz_f,
        "F": f_abs_bioavail,
        "step_table": pd.DataFrame(step_rows),
        "lloq": lloq,
        "blq_times": blq_times,
        "t_last": t_last if quantifiable.size else np.nan,
        "t_calc": t_calc,
        "c_calc": c_calc,
        "cum_auc": cum_auc,
        "C0_back_extrap": c0_back_extrap,
    }


def compute_f1_f2(
    t_ref: np.ndarray,
    diss_ref: np.ndarray,
    t_test: np.ndarray,
    diss_test: np.ndarray,
    apply_fda_85_cutoff: bool = True,
) -> Dict[str, Any]:
    """
    Tính Hệ số Khác biệt f1 và Hệ số Tương đồng f2 giữa 2 đường cong hòa tan In Vitro.
    Theo hướng dẫn FDA:
    f1 = {[sum |R_t - T_t|] / [sum R_t]} * 100
    f2 = 50 * log10( {[1 + (1/n)*sum (R_t - T_t)^2]^(-0.5)} * 100 )
    """
    df_r = pd.DataFrame({"t": np.round(t_ref, 4), "R": diss_ref}).query("t > 0")
    df_t = pd.DataFrame({"t": np.round(t_test, 4), "T": diss_test}).query("t > 0")
    merged = pd.merge(df_r, df_t, on="t", how="inner").sort_values("t")

    was_interpolated = False
    interpolated_timepoints: List[float] = []
    if merged.empty:
        # Nếu khác mốc thời gian, nội suy trên các mốc dương của ref
        t_pos = np.asarray(t_ref, dtype=float)
        t_pos = t_pos[t_pos > 0]
        r_vals = np.interp(t_pos, t_ref, diss_ref)
        t_vals = np.interp(t_pos, t_test, diss_test)
        merged = pd.DataFrame({"t": t_pos, "R": r_vals, "T": t_vals})
        was_interpolated = len(t_pos) > 0
        interpolated_timepoints = [float(val) for val in t_pos]

    if apply_fda_85_cutoff:
        # Include the first time either product exceeds 85% (EMA Q&A 3.11).
        either_over_85 = np.where((merged["R"].values > 85.0) | (merged["T"].values > 85.0))[0]
        if len(either_over_85) > 0:
            cutoff_idx = either_over_85[0] + 1
            merged_used = merged.iloc[:cutoff_idx].copy()
        else:
            merged_used = merged.copy()
    else:
        merged_used = merged.copy()

    r = merged_used["R"].values
    t_v = merged_used["T"].values
    n = len(r)
    if n == 0:
        return {
            "f1": np.nan,
            "f2": np.nan,
            "n_points": 0,
            "n_points_used": 0,
            "regulatory_valid_points": False,
            "interpolated": was_interpolated,
            "interpolated_timepoints": interpolated_timepoints,
            "warning": "Không có mốc thời gian hợp lệ để tính f1/f2.",
            "mean_diff": np.nan,
            "detail_df": pd.DataFrame(),
        }

    diff = r - t_v
    abs_diff = np.abs(diff)
    sum_r = np.sum(r)
    f1 = float(np.sum(abs_diff) / sum_r * 100.0) if sum_r > 0 else 0.0
    mse = float(np.mean(diff ** 2))
    f2 = float(50.0 * np.log10(((1.0 + mse) ** -0.5) * 100.0))
    mean_diff = float(np.mean(abs_diff))

    merged_used["|R_t - T_t|"] = abs_diff
    merged_used["(R_t - T_t)^2"] = diff ** 2

    regulatory_valid_points = bool(n >= 3)
    warnings_list = []
    if was_interpolated:
        warnings_list.append("Lưới thời gian R và T không trùng khớp nên đã nội suy tuyến tính trên T theo R.")
    if not regulatory_valid_points:
        warnings_list.append(f"Số mốc đánh giá trước/tại ngưỡng 85% chỉ có n={n} (< 3 mốc chuẩn pháp quy FDA/EMA).")

    return {
        "f1": f1,
        "f2": f2,
        "n_points": int(n),
        "n_points_used": int(n),
        "regulatory_valid_points": regulatory_valid_points,
        "interpolated": was_interpolated,
        "interpolated_timepoints": interpolated_timepoints,
        "warning": " ".join(warnings_list),
        "mean_diff": mean_diff,
        "detail_df": merged_used,
    }


def compute_percent_pe(obs: float, pred: float) -> float:
    """
    Tính Sai số Dự đoán Phần trăm (%PE) theo hướng dẫn IVIVC của FDA (1997):
    %PE = |Obs - Pred| / Obs * 100%
    """
    if obs is None or not np.isfinite(obs) or obs <= 0:
        return np.nan
    return float(abs(obs - pred) / abs(obs) * 100.0)
