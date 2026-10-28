"""
Các phương pháp Giải chập (Deconvolution) xác định động học hấp thu In Vivo từ nồng độ huyết tương đường uống:
1. Phương pháp Wagner-Nelson (Mô hình 1 ngăn)
2. Phương pháp Loo-Riegelman (Mô hình 2 ngăn - Công thức xấp xỉ hình thang chính xác Proost 1985)
3. Giải chập Số học (Numerical Deconvolution - Phương trình tích phân Volterra với điều chuẩn Tikhonov)

Xuất đồng thời:
- %F(t): Phần trăm liều uống đi vào tuần hoàn chung (tiệm cận về F * 100%)
- %F_abs(t): Phân suất hấp thu đã chuẩn hóa về 100% (dùng để lập tương quan IVIVC ở Tab 4)
- R_in(t): Tốc độ hấp thu tức thời (mg/h)
- Bảng tính trung gian "Hộp trắng toán học" (White-Box Step-by-Step Table).
"""

from typing import Dict, Any, List, Optional
import numpy as np
import pandas as pd
from scipy.optimize import nnls


def _prepare_time_conc(t: np.ndarray, c: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    t = np.asarray(t, dtype=float)
    c = np.asarray(c, dtype=float)
    order = np.argsort(t)
    t = t[order]
    c = np.maximum(c[order], 0.0)
    if len(t) == 0 or t[0] > 0.0:
        t = np.insert(t, 0, 0.0)
        c = np.insert(c, 0, 0.0)
    return t, c


def wagner_nelson_deconvolution(
    t: np.ndarray,
    c: np.ndarray,
    k10: float,
    vc: float = 10.0,
    dose_oral: float = 100.0,
    auc_0_inf: Optional[float] = None,
) -> Dict[str, Any]:
    """
    Giải chập bằng phương pháp Wagner-Nelson (Mô hình 1 ngăn):
    A_abs(t) / Vc = C(t) + k10 * AUC_{0-t}
    """
    t, c = _prepare_time_conc(t, c)
    k10 = max(float(k10), 1e-5)
    vc = max(float(vc), 1e-4)

    dt = np.diff(t)
    d_auc = 0.5 * (c[:-1] + c[1:]) * dt
    cum_auc = np.concatenate([[0.0], np.cumsum(d_auc)])

    if auc_0_inf is None or auc_0_inf <= cum_auc[-1]:
        auc_0_inf = float(cum_auc[-1] + c[-1] / k10)

    k10_auc = k10 * cum_auc
    c_plus_k10_auc = c + k10_auc
    denom_inf = max(k10 * auc_0_inf, float(np.max(c_plus_k10_auc)))

    # Lượng thuốc hấp thu tích lũy A_abs(t) [mg]
    a_abs = vc * c_plus_k10_auc
    a_abs_mono = np.maximum.accumulate(a_abs)
    a_abs_inf = max(float(a_abs_mono[-1]), vc * denom_inf, 1e-6)

    pct_f_bio = (a_abs_mono / max(dose_oral, 1e-6)) * 100.0
    pct_f_abs = np.clip((a_abs_mono / a_abs_inf) * 100.0, 0.0, 100.0)

    # Tốc độ hấp thu tức thời R_in(t) [mg/h]
    r_in = np.gradient(a_abs_mono, t, edge_order=1)
    r_in = np.maximum(r_in, 0.0)

    step_df = pd.DataFrame(
        {
            "Thời gian t (h)": np.round(t, 2),
            "C(t) (mg/L)": np.round(c, 4),
            "ΔAUC (mg·h/L)": np.round(np.concatenate([[0.0], d_auc]), 4),
            "AUC_0-t (mg·h/L)": np.round(cum_auc, 4),
            "k10 · AUC_0-t (mg/L)": np.round(k10_auc, 4),
            "C(t) + k10·AUC_0-t": np.round(c_plus_k10_auc, 4),
            "A_abs(t) (mg)": np.round(a_abs_mono, 3),
            "R_in(t) (mg/h)": np.round(r_in, 3),
            "%F(t) (% Liều)": np.round(pct_f_bio, 2),
            "%F_abs(t) (Chuẩn hóa %)": np.round(pct_f_abs, 2),
        }
    )

    return {
        "method": "Wagner-Nelson (1 ngăn)",
        "t": t,
        "c": c,
        "A_abs": a_abs_mono,
        "R_in": r_in,
        "pct_F": pct_f_bio,
        "pct_F_abs": pct_f_abs,
        "F_estimated": float(a_abs_inf / dose_oral),
        "step_df": step_df,
    }


def loo_riegelman_deconvolution(
    t: np.ndarray,
    c: np.ndarray,
    k10: float,
    k12: float,
    k21: float,
    vc: float = 10.0,
    dose_oral: float = 100.0,
    auc_0_inf: Optional[float] = None,
) -> Dict[str, Any]:
    """
    Giải chập bằng phương pháp Loo-Riegelman (Mô hình 2 ngăn) với công thức hình thang chính xác Proost (1985):
    (Xp / Vc)_i = (Xp / Vc)_{i-1} * e^{-k21 * dt}
                  + (k12 / k21) * C_{i-1} * (1 - e^{-k21 * dt})
                  + (k12 / k21) * (dC / dt) * (dt - (1 - e^{-k21 * dt}) / k21)
    """
    t, c = _prepare_time_conc(t, c)
    k10 = max(float(k10), 1e-5)
    k12 = max(float(k12), 0.0)
    k21 = max(float(k21), 1e-5)
    vc = max(float(vc), 1e-4)

    n = len(t)
    dt = np.diff(t)
    d_auc = 0.5 * (c[:-1] + c[1:]) * dt
    cum_auc = np.concatenate([[0.0], np.cumsum(d_auc)])

    xp_vc = np.zeros(n, dtype=float)
    if k12 > 0:
        for i in range(1, n):
            dti = dt[i - 1]
            if dti <= 0:
                xp_vc[i] = xp_vc[i - 1]
                continue
            exp_term = np.exp(-k21 * dti)
            one_minus_exp = 1.0 - exp_term
            dc_dt = (c[i] - c[i - 1]) / dti
            xp_vc[i] = (
                xp_vc[i - 1] * exp_term
                + (k12 / k21) * c[i - 1] * one_minus_exp
                + (k12 / k21) * dc_dt * (dti - one_minus_exp / k21)
            )

    k10_auc = k10 * cum_auc
    ab_over_vc = c + xp_vc + k10_auc
    a_abs = vc * ab_over_vc
    a_abs_mono = np.maximum.accumulate(a_abs)

    if auc_0_inf is not None and auc_0_inf > cum_auc[-1]:
        a_abs_inf = max(float(a_abs_mono[-1]), vc * k10 * float(auc_0_inf))
    else:
        a_abs_inf = max(float(a_abs_mono[-1]), 1e-6)

    pct_f_bio = (a_abs_mono / max(dose_oral, 1e-6)) * 100.0
    pct_f_abs = np.clip((a_abs_mono / a_abs_inf) * 100.0, 0.0, 100.0)

    r_in = np.gradient(a_abs_mono, t, edge_order=1)
    r_in = np.maximum(r_in, 0.0)

    step_df = pd.DataFrame(
        {
            "Thời gian t (h)": np.round(t, 2),
            "C(t) (mg/L)": np.round(c, 4),
            "ΔAUC (mg·h/L)": np.round(np.concatenate([[0.0], d_auc]), 4),
            "AUC_0-t (mg·h/L)": np.round(cum_auc, 4),
            "k10 · AUC_0-t (mg/L)": np.round(k10_auc, 4),
            "Xp(t) / Vc (mg/L)": np.round(xp_vc, 4),
            "C + Xp/Vc + k10·AUC": np.round(ab_over_vc, 4),
            "A_abs(t) (mg)": np.round(a_abs_mono, 3),
            "R_in(t) (mg/h)": np.round(r_in, 3),
            "%F(t) (% Liều)": np.round(pct_f_bio, 2),
            "%F_abs(t) (Chuẩn hóa %)": np.round(pct_f_abs, 2),
        }
    )

    return {
        "method": "Loo-Riegelman (2 ngăn - Proost 1985)",
        "t": t,
        "c": c,
        "Xp_over_Vc": xp_vc,
        "A_abs": a_abs_mono,
        "R_in": r_in,
        "pct_F": pct_f_bio,
        "pct_F_abs": pct_f_abs,
        "F_estimated": float(a_abs_inf / dose_oral),
        "step_df": step_df,
    }


def numerical_deconvolution(
    t: np.ndarray,
    c: np.ndarray,
    macro_pairs_unit: List[tuple[float, float]],
    dose_oral: float = 100.0,
    tikhonov_lambda: float = 0.02,
) -> Dict[str, Any]:
    """
    Giải chập Số học (Numerical Deconvolution - Phương pháp Ma trận Bậc thang Staircase Input Rate)
    giải phương trình tích phân Volterra:
        C_oral(t) = int_0^t R_in(tau) * c_delta(t - tau) d_tau
    Trong đó macro_pairs_unit là danh sách [(c_1, lambda_1), (c_2, lambda_2), ...] của hàm đáp ứng xung đơn vị
    c_delta(t) = sum c_m * exp(-lambda_m * t) [đơn vị: (mg/L)/mg = 1/L].

    Với tốc độ đầu vào bậc thang R_j không đổi trên mỗi khoảng [t_{j-1}, t_j] (j = 1..M):
    Đóng góp của khoảng j vào nồng độ tại thời điểm t_i (i >= j) được tính bằng tích phân giải tích chính xác:
        K_{i, j} = int_{t_{j-1}}^{t_j} c_delta(t_i - tau) d_tau
                 = sum_m (c_m / lambda_m) * [exp(-lambda_m * (t_i - t_j)) - exp(-lambda_m * (t_i - t_{j-1}))]
    Kết hợp điều chuẩn Tikhonov bậc 1 và ràng buộc không âm (NNLS) để thu được tốc độ hấp thu mượt, không dao động.
    """
    t, c = _prepare_time_conc(t, c)
    n_pts = len(t)
    m_intervals = n_pts - 1
    if m_intervals < 1:
        return {
            "method": "Giải chập Số học (Volterra - Tikhonov)",
            "t": t,
            "c": c,
            "A_abs": np.zeros_like(t),
            "R_in": np.zeros_like(t),
            "pct_F": np.zeros_like(t),
            "pct_F_abs": np.zeros_like(t),
            "F_estimated": 0.0,
            "step_df": pd.DataFrame(),
        }

    # Xây dựng ma trận nhân chập tam giác dưới K (kích thước m_intervals x m_intervals)
    k_mat = np.zeros((m_intervals, m_intervals), dtype=float)
    for i in range(1, n_pts):
        ti = t[i]
        for j in range(1, i + 1):
            t_start = t[j - 1]
            t_end = t[j]
            val = 0.0
            for c_m, l_m in macro_pairs_unit:
                l_m = max(float(l_m), 1e-6)
                val += (float(c_m) / l_m) * (
                    np.exp(-l_m * (ti - t_end)) - np.exp(-l_m * (ti - t_start))
                )
            k_mat[i - 1, j - 1] = val

    y_vec = c[1:]

    # Ma trận sai phân bậc 1 cho điều chuẩn Tikhonov (làm mượt tốc độ hấp thu R_j)
    if m_intervals > 1 and tikhonov_lambda > 0:
        d_mat = np.zeros((m_intervals - 1, m_intervals), dtype=float)
        for j in range(m_intervals - 1):
            d_mat[j, j] = -1.0
            d_mat[j, j + 1] = 1.0
        scale = float(np.linalg.norm(k_mat) / max(np.linalg.norm(d_mat), 1.0)) * float(tikhonov_lambda)
        a_aug = np.vstack([k_mat, scale * d_mat])
        b_aug = np.concatenate([y_vec, np.zeros(m_intervals - 1, dtype=float)])
    else:
        a_aug = k_mat
        b_aug = y_vec

    r_stair, _ = nnls(a_aug, b_aug)
    c_recon = np.concatenate([[0.0], k_mat @ r_stair])

    dt = np.diff(t)
    d_amount = r_stair * dt
    a_abs = np.concatenate([[0.0], np.cumsum(d_amount)])
    a_abs_inf = max(float(a_abs[-1]), 1e-6)

    pct_f_bio = (a_abs / max(dose_oral, 1e-6)) * 100.0
    pct_f_abs = np.clip((a_abs / a_abs_inf) * 100.0, 0.0, 100.0)

    r_in_nodes = np.concatenate([[r_stair[0]], r_stair])

    step_df = pd.DataFrame(
        {
            "Thời gian t (h)": np.round(t, 2),
            "Khoảng Δt (h)": np.round(np.concatenate([[0.0], dt]), 2),
            "C_obs(t) (mg/L)": np.round(c, 4),
            "C_tái tạo(t) (mg/L)": np.round(c_recon, 4),
            "Tốc độ bậc thang R_in (mg/h)": np.round(r_in_nodes, 3),
            "Lượng hấp thu ΔA (mg)": np.round(np.concatenate([[0.0], d_amount]), 3),
            "A_abs(t) tích lũy (mg)": np.round(a_abs, 3),
            "%F(t) (% Liều)": np.round(pct_f_bio, 2),
            "%F_abs(t) (Chuẩn hóa %)": np.round(pct_f_abs, 2),
        }
    )

    return {
        "method": "Giải chập Số học (Volterra - Tikhonov)",
        "t": t,
        "c": c,
        "c_recon": c_recon,
        "A_abs": a_abs,
        "R_in": r_in_nodes,
        "pct_F": pct_f_bio,
        "pct_F_abs": pct_f_abs,
        "F_estimated": float(a_abs_inf / dose_oral),
        "step_df": step_df,
    }


def run_all_deconvolutions_for_formulation(
    df_oral: pd.DataFrame,
    dose_oral: float,
    locked_uir_model: Dict[str, Any],
    nca_res: Dict[str, Any],
    tikhonov_lambda: float = 0.02,
) -> Dict[str, Dict[str, Any]]:
    """
    Chạy đồng thời cả 3 phương pháp giải chập (Wagner-Nelson, Loo-Riegelman, Giải chập Số học)
    cho một công thức đường uống để sinh viên so sánh trực quan.
    """
    t = df_oral.iloc[:, 0].to_numpy(dtype=float)
    c = df_oral.iloc[:, 1].to_numpy(dtype=float)

    pk_iv = locked_uir_model.get("pk_params", {})
    k10 = float(pk_iv.get("k10", nca_res.get("lambda_z", 0.25)))
    k12 = float(pk_iv.get("k12", 0.0))
    k21 = float(pk_iv.get("k21", 0.30))
    vc = float(pk_iv.get("Vc", 10.0))
    dose_iv = float(locked_uir_model.get("dose", 100.0))

    macro_pairs_iv = locked_uir_model.get("macro_pairs", [(7.6923, 0.80), (2.3077, 0.15)])
    macro_pairs_unit = [(float(a_i) / dose_iv, float(l_i)) for a_i, l_i in macro_pairs_iv]

    auc_inf_oral = float(nca_res.get("AUC_0_inf", 0.0))

    wn_res = wagner_nelson_deconvolution(
        t=t,
        c=c,
        k10=k10,
        vc=vc,
        dose_oral=dose_oral,
        auc_0_inf=auc_inf_oral,
    )
    lr_res = loo_riegelman_deconvolution(
        t=t,
        c=c,
        k10=k10,
        k12=k12,
        k21=k21,
        vc=vc,
        dose_oral=dose_oral,
        auc_0_inf=auc_inf_oral,
    )
    num_res = numerical_deconvolution(
        t=t,
        c=c,
        macro_pairs_unit=macro_pairs_unit,
        dose_oral=dose_oral,
        tikhonov_lambda=tikhonov_lambda,
    )

    return {
        "Wagner-Nelson (1 ngăn)": wn_res,
        "Loo-Riegelman (2 ngăn - Proost 1985)": lr_res,
        "Giải chập Số học (Volterra - Tikhonov)": num_res,
    }
