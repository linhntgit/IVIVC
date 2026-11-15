"""
Các phương pháp Giải chập (Deconvolution) xác định động học hấp thu In Vivo từ nồng độ huyết tương đường uống:
1. Phương pháp Wagner-Nelson (Mô hình 1 ngăn cổ điển)
2. Phương pháp Wagner-Nelson hiệu chỉnh (Modified Wagner-Nelson: F.A.T./Bình nguyên, 2 ngăn Wagner 1974, Phi tuyến Michaelis-Menten Hayashi 2001)
3. Phương pháp Loo-Riegelman (Mô hình 2 ngăn - Công thức xấp xỉ hình thang chính xác Proost 1985)
4. Giải chập Số học (Numerical Deconvolution - Phương trình tích phân Volterra với điều chuẩn Tikhonov)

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
    a_abs_max = max(float(np.max(a_abs)), 1e-9)
    incomplete_absorption_warning = bool(len(a_abs) >= 3 and (a_abs[-1] - a_abs[-3]) > 0.02 * a_abs_max)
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
            "A_abs ban đầu (mg)": np.round(a_abs, 3),
            "Điều chỉnh đơn điệu (mg)": np.round(a_abs_mono - a_abs, 3),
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
        "incomplete_absorption_warning": incomplete_absorption_warning,
        "step_df": step_df,
    }


def modified_wagner_nelson_deconvolution(
    t: np.ndarray,
    c: np.ndarray,
    k10: float,
    vc: float = 10.0,
    dose_oral: float = 100.0,
    auc_0_inf: Optional[float] = None,
    mode: str = "plateau_fat",
    k12: float = 0.0,
    k21: float = 0.30,
    vmax: Optional[float] = None,
    km: Optional[float] = None,
    fat_threshold: float = 0.02,
) -> Dict[str, Any]:
    """
    Giải chập bằng phương pháp Wagner-Nelson Hiệu chỉnh (Modified Wagner-Nelson):
    1. Chế độ 'plateau_fat' (Mặc định - Khuyến nghị):
       Hiệu chỉnh thời gian hấp thu hữu hạn (Finite Absorption Time - F.A.T. / Macheras & Chryssafidis 2020)
       và lọc tiệm cận bình nguyên (Asymptotic Plateau Filter). Triệt tiêu dao động / trôi dạt (drift)
       ở các điểm lấy mẫu cuối mà không phụ thuộc gượng ép vào công thức ngoại suy Clast/k10.
    2. Chế độ 'two_compartment_feathering' (Wagner 1974):
       Cân bằng khối lượng 2 ngăn khi không có IV hoặc khi hiệu chỉnh phân bố mô sâu:
       A_abs(t) / Vc = C(t) + Xp(t)/Vc + k10 * AUC_{0-t}.
       Xp(t)/Vc tính theo công thức tích phân giải tích chính xác (Proost 1985).
    3. Chế độ 'michaelis_menten' (Hayashi et al. 2001):
       Hiệu chỉnh cho dược chất có quá trình thải trừ bão hòa / phi tuyến Michaelis-Menten:
       dE/dt = Vmax * C / (Km + C).
    """
    t, c = _prepare_time_conc(t, c)
    k10 = max(float(k10), 1e-5)
    vc = max(float(vc), 1e-4)
    n = len(t)

    dt = np.diff(t)
    d_auc = 0.5 * (c[:-1] + c[1:]) * dt
    cum_auc = np.concatenate([[0.0], np.cumsum(d_auc)])

    if mode == "two_compartment_feathering":
        # Chế độ B: Cân bằng khối lượng 2 ngăn mở (Wagner 1974 - Bổ sung lượng thuốc mô sâu Xp)
        k12 = max(float(k12), 0.0)
        k21 = max(float(k21), 1e-5)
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
        a_abs_raw = vc * ab_over_vc
        a_abs_mono = np.maximum.accumulate(a_abs_raw)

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
                "A_abs ban đầu (mg)": np.round(a_abs_raw, 3),
                "Hiệu chỉnh phân bố Xp (mg)": np.round(vc * xp_vc, 3),
                "A_abs(t) hiệu chỉnh (mg)": np.round(a_abs_mono, 3),
                "R_in(t) (mg/h)": np.round(r_in, 3),
                "%F(t) (% Liều)": np.round(pct_f_bio, 2),
                "%F_abs(t) (Chuẩn hóa %)": np.round(pct_f_abs, 2),
            }
        )

        return {
            "method": "Wagner-Nelson hiệu chỉnh (2 ngăn - Wagner 1974)",
            "mode": mode,
            "t": t,
            "c": c,
            "A_abs": a_abs_mono,
            "R_in": r_in,
            "pct_F": pct_f_bio,
            "pct_F_abs": pct_f_abs,
            "F_estimated": float(a_abs_inf / dose_oral),
            "incomplete_absorption_warning": bool(len(a_abs_raw) >= 3 and (a_abs_raw[-1] - a_abs_raw[-3]) > 0.02 * max(float(np.max(a_abs_raw)), 1e-9)),
            "km_is_heuristic_default": False,
            "step_df": step_df,
        }

    elif mode == "michaelis_menten":
        # Chế độ C: Thải trừ bão hòa phi tuyến Michaelis-Menten (Hayashi et al. 2001)
        c_max = float(np.max(c))
        km_is_heuristic_default = bool(km is None or km <= 0 or vmax is None or vmax <= 0)
        if km is None or km <= 0:
            km = max(c_max * 0.5, 0.1)
        if vmax is None or vmax <= 0:
            vmax = k10 * vc * km  # Khớp độ thanh thải ban đầu Vmax/Km = k10*Vc

        v_elim = (vmax * c) / (km + c)
        d_elim = 0.5 * (v_elim[:-1] + v_elim[1:]) * dt
        cum_elim = np.concatenate([[0.0], np.cumsum(d_elim)])

        a_abs_raw = vc * c + cum_elim
        a_abs_mono = np.maximum.accumulate(a_abs_raw)

        cl_last = vmax / (km + max(c[-1], 1e-6))
        tail_elim = cl_last * (c[-1] / k10)
        a_abs_inf = max(float(a_abs_mono[-1]), float(cum_elim[-1] + tail_elim), 1e-6)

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
                "Tốc độ thải trừ v_elim (mg/h)": np.round(v_elim, 4),
                "Lượng thải trừ tích lũy (mg)": np.round(cum_elim, 3),
                "A_abs(t) hiệu chỉnh (mg)": np.round(a_abs_mono, 3),
                "R_in(t) (mg/h)": np.round(r_in, 3),
                "%F(t) (% Liều)": np.round(pct_f_bio, 2),
                "%F_abs(t) (Chuẩn hóa %)": np.round(pct_f_abs, 2),
            }
        )

        return {
            "method": "Wagner-Nelson hiệu chỉnh (Michaelis-Menten - Hayashi 2001)",
            "mode": mode,
            "t": t,
            "c": c,
            "A_abs": a_abs_mono,
            "R_in": r_in,
            "pct_F": pct_f_bio,
            "pct_F_abs": pct_f_abs,
            "F_estimated": float(a_abs_inf / dose_oral),
            "step_df": step_df,
            "vmax": vmax,
            "km": km,
            "km_is_heuristic_default": km_is_heuristic_default,
            "incomplete_absorption_warning": bool(len(a_abs_raw) >= 3 and (a_abs_raw[-1] - a_abs_raw[-3]) > 0.02 * max(float(np.max(a_abs_raw)), 1e-9)),
        }

    else:
        # Chế độ A: Finite Absorption Time (F.A.T.) & Asymptotic Plateau Filter (Macheras & Chryssafidis 2020)
        k10_auc = k10 * cum_auc
        c_plus_k10_auc = c + k10_auc
        a_raw = vc * c_plus_k10_auc

        delta_t = np.diff(t)
        delta_a = np.diff(a_raw)
        rates = np.zeros(n, dtype=float)
        for i in range(1, n):
            dti = delta_t[i - 1]
            if dti > 0:
                rates[i] = max(delta_a[i - 1] / dti, 0.0)

        max_rate = max(float(np.max(rates)), 1e-4)
        t_max_idx = int(np.argmax(c))
        k_cutoff = n - 1
        for i in range(max(t_max_idx, 2), n):
            remaining_rates = rates[i:]
            if np.all(remaining_rates <= fat_threshold * max_rate):
                k_cutoff = i
                break

        a_mono = np.maximum.accumulate(a_raw)
        a_plat = float(a_mono[k_cutoff]) if k_cutoff < n else float(a_mono[-1])
        a_plat = max(a_plat, float(np.max(a_raw)), 1e-6)

        a_mod = a_mono.copy()
        if k_cutoff < n - 1:
            a_mod[k_cutoff:] = a_plat

        a_inf = a_plat
        pct_f_bio = (a_mod / max(dose_oral, 1e-6)) * 100.0
        pct_f_abs = np.clip((a_mod / a_inf) * 100.0, 0.0, 100.0)

        r_in = np.gradient(a_mod, t, edge_order=1)
        r_in = np.maximum(r_in, 0.0)
        if k_cutoff < n - 1:
            r_in[k_cutoff:] = 0.0

        step_df = pd.DataFrame(
            {
                "Thời gian t (h)": np.round(t, 2),
                "C(t) (mg/L)": np.round(c, 4),
                "ΔAUC (mg·h/L)": np.round(np.concatenate([[0.0], d_auc]), 4),
                "AUC_0-t (mg·h/L)": np.round(cum_auc, 4),
                "k10 · AUC_0-t (mg/L)": np.round(k10_auc, 4),
                "A_abs ban đầu (mg)": np.round(a_raw, 3),
                "Hiệu chỉnh bình nguyên (mg)": np.round(a_mod - a_raw, 3),
                "A_abs(t) hiệu chỉnh (mg)": np.round(a_mod, 3),
                "R_in(t) (mg/h)": np.round(r_in, 3),
                "%F(t) (% Liều)": np.round(pct_f_bio, 2),
                "%F_abs(t) (Chuẩn hóa %)": np.round(pct_f_abs, 2),
            }
        )

        return {
            "method": "Wagner-Nelson hiệu chỉnh (Modified W-N)",
            "mode": "plateau_fat",
            "t": t,
            "c": c,
            "A_abs": a_mod,
            "R_in": r_in,
            "pct_F": pct_f_bio,
            "pct_F_abs": pct_f_abs,
            "F_estimated": float(a_inf / dose_oral),
            "step_df": step_df,
            "t_cutoff": float(t[k_cutoff]),
            "km_is_heuristic_default": False,
            "incomplete_absorption_warning": bool(len(a_raw) >= 3 and (a_raw[-1] - a_raw[-3]) > 0.02 * max(float(np.max(a_raw)), 1e-9)),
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
            "A_abs ban đầu (mg)": np.round(a_abs, 3),
            "Điều chỉnh đơn điệu (mg)": np.round(a_abs_mono - a_abs, 3),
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
    mod_wn_mode: str = "plateau_fat",
    mod_wn_vmax: Optional[float] = None,
    mod_wn_km: Optional[float] = None,
) -> Dict[str, Dict[str, Any]]:
    """
    Chạy đồng thời cả 4 phương pháp giải chập:
    1. Wagner-Nelson (1 ngăn cổ điển)
    2. Wagner-Nelson hiệu chỉnh (Modified W-N: F.A.T./Bình nguyên, 2 ngăn Wagner 1974, Michaelis-Menten)
    3. Loo-Riegelman (2 ngăn - Proost 1985)
    4. Giải chập Số học (Volterra - Tikhonov)
    cho một công thức đường uống để người dùng so sánh trực quan và chọn phương pháp tối ưu.
    """
    t = df_oral.iloc[:, 0].to_numpy(dtype=float)
    c = df_oral.iloc[:, 1].to_numpy(dtype=float)

    pk_iv = locked_uir_model.get("pk_params", {})
    macro_pairs_iv = locked_uir_model.get("macro_pairs", [(7.6923, 0.80), (2.3077, 0.15)])
    n_comp_ref = int(locked_uir_model.get("n_comp", pk_iv.get("n_comp", len(macro_pairs_iv))))
    k10 = float(pk_iv.get("k10", nca_res.get("lambda_z", 0.25)))
    k12 = float(pk_iv.get("k12", 0.0))
    k21 = float(pk_iv.get("k21", 0.30))
    vc = float(pk_iv.get("Vc", 10.0))
    dose_iv = float(locked_uir_model.get("dose", 100.0))

    if n_comp_ref >= 2:
        lz_ref = float(pk_iv.get("lambda_z", np.nan))
        if not np.isfinite(lz_ref) or lz_ref <= 0:
            lz_ref = min((float(l_i) for _, l_i in macro_pairs_iv), default=k10)
        cl_ref = float(pk_iv.get("CL", vc * k10))
        ke_wn = lz_ref if (np.isfinite(lz_ref) and lz_ref > 0) else k10
        vc_wn = (cl_ref / ke_wn) if ke_wn > 0 else vc
        wn_multicomp_warning = True
    else:
        ke_wn = k10
        vc_wn = vc
        wn_multicomp_warning = False

    macro_pairs_unit = [(float(a_i) / dose_iv, float(l_i)) for a_i, l_i in macro_pairs_iv]

    auc_inf_oral = float(nca_res.get("AUC_0_inf", 0.0))

    wn_res = wagner_nelson_deconvolution(
        t=t,
        c=c,
        k10=ke_wn,
        vc=vc_wn,
        dose_oral=dose_oral,
        auc_0_inf=auc_inf_oral,
    )
    wn_res["wn_multicomp_warning"] = wn_multicomp_warning
    wn_res["ke_used"] = float(ke_wn)
    wn_res["v_used"] = float(vc_wn)
    mod_wn_res = modified_wagner_nelson_deconvolution(
        t=t,
        c=c,
        k10=k10,
        vc=vc,
        dose_oral=dose_oral,
        auc_0_inf=auc_inf_oral,
        mode=mod_wn_mode,
        k12=k12,
        k21=k21,
        vmax=mod_wn_vmax,
        km=mod_wn_km,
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
        "Wagner-Nelson hiệu chỉnh (Modified W-N)": mod_wn_res,
        "Loo-Riegelman (2 ngăn - Proost 1985)": lr_res,
        "Giải chập Số học (Volterra - Tikhonov)": num_res,
    }
