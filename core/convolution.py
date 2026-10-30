"""
Module Phép chập Số học (Numerical Convolution), Thẩm định Nội/Ngoại Mô hình IVIVC (Tab 5),
Mô phỏng Đa liều theo Nguyên lý Chồng chất (Principle of Superposition) và Không gian An toàn BE (Tab 6).
"""

from typing import Dict, Any, List, Optional
import numpy as np
import pandas as pd
from scipy.interpolate import PchipInterpolator

from core.metrics import compute_nca_parameters, compute_percent_pe
from core.pk_models import evaluate_uir_from_locked_model
from core.dissolution import evaluate_dissolution_model
from core.ivivc import physical_absorption_fraction, invert_levy_scaling


def predict_plasma_from_dissolution(
    locked_ivivc: Dict[str, Any],
    locked_uir_model: Dict[str, Any],
    dose_oral: float = 100.0,
    diss_model_info: Optional[Dict[str, Any]] = None,
    t_vitro_obs: Optional[np.ndarray] = None,
    f_diss_obs: Optional[np.ndarray] = None,
    t_sample_eval: Optional[np.ndarray] = None,
    dt_fine: float = 0.01,
) -> Dict[str, Any]:
    """
    Thuật toán Phép chập Chuẩn (Reverse Prediction Pipeline) gồm 6 bước:
    1. Từ đường hòa tan %F_diss(t_vitro), quy đổi sang thang thời gian In Vivo: t_vivo = a + b * t_vitro.
    2. Áp dụng Level A với điều kiện F_abs(0) = 0 và bảo toàn tỷ lệ hấp thu cuối.
    3. Nhân với Liều dùng D_oral và Sinh khả dụng trung bình F: A_abs,pred(t) = D_oral * F * %F_abs,pred(t) / 100.
    4. Tính tốc độ hấp thu trung bình theo từng ô thời gian từ ΔA_abs/Δt để bảo toàn khối lượng.
    5. Thực hiện tích phân chập số học với hàm đáp ứng xung đơn vị c_delta(t) từ Tab 1:
       C_pred(t) = int_0^t R_in,pred(tau) * c_delta(t - tau) d_tau.
    6. Trích xuất C_pred(t) tại đúng các mốc lấy mẫu thực nghiệm để tính C_max,pred và AUC_0-t,pred.
    """
    if t_sample_eval is None:
        t_sample_eval = np.array([0.0, 0.5, 1.0, 1.5, 2.0, 3.0, 4.0, 6.0, 8.0, 10.0, 12.0, 16.0, 20.0, 24.0, 30.0, 36.0])
    else:
        t_sample_eval = np.asarray(t_sample_eval, dtype=float)

    t_max_grid = max(float(np.max(t_sample_eval)), 36.0)
    t_vivo_grid = np.arange(0.0, t_max_grid + dt_fine, dt_fine)

    use_levy = bool(locked_ivivc.get("use_levy_scaling", True))
    a = float(locked_ivivc.get("levy_a", 0.20)) if use_levy else 0.0
    b = max(float(locked_ivivc.get("levy_b", 1.35)), 1e-4) if use_levy else 1.0
    slope = float(locked_ivivc.get("level_a_slope", 0.98))
    intercept = float(locked_ivivc.get("level_a_intercept", 1.0))
    f_bio = float(locked_ivivc.get("mean_F_bioavail", 0.85))
    levy_model_info = locked_ivivc.get("levy_reg")
    level_a_model_info = locked_ivivc.get("level_a_reg")

    # Bước 1: Tính %F_diss tại t_vitro tương ứng với từng mốc t_vivo_grid (hỗ trợ cả Levy Tuyến tính & Phi tuyến)
    t_vitro_equiv = invert_levy_scaling(
        t_vivo_vals=t_vivo_grid,
        levy_model_info=levy_model_info,
        use_levy_scaling=use_levy,
        fallback_a=a,
        fallback_b=b,
    )

    if diss_model_info is not None:
        f_diss_grid = evaluate_dissolution_model(diss_model_info, t_vitro_equiv)
    else:
        if t_vitro_obs is None or f_diss_obs is None:
            raise ValueError("Cần cung cấp t_vitro_obs và f_diss_obs khi không có mô hình hòa tan.")
        t_v = np.asarray(t_vitro_obs, dtype=float)
        f_v = np.asarray(f_diss_obs, dtype=float)
        mask = np.isfinite(t_v) & np.isfinite(f_v)
        t_v = t_v[mask]
        f_v = f_v[mask]
        if len(t_v) < 2:
            raise ValueError("Dữ liệu hòa tan in vitro thực nghiệm cần tối thiểu 2 điểm thời gian hợp lệ.")
        order = np.argsort(t_v)
        t_u, idx_u = np.unique(t_v[order], return_index=True)
        f_u = np.clip(np.maximum.accumulate(f_v[order][idx_u]), 0.0, 100.0)
        if len(t_u) == 0 or t_u[0] > 0.0:
            t_u = np.insert(t_u, 0, 0.0)
            f_u = np.insert(f_u, 0, 0.0)
        if len(t_u) < 2:
            raise ValueError("Dữ liệu hòa tan in vitro thực nghiệm cần tối thiểu 2 điểm thời gian phân biệt.")
        pchip = PchipInterpolator(t_u, f_u, extrapolate=True)
        f_diss_grid = np.clip(pchip(np.minimum(t_vitro_equiv, float(t_u[-1]))), 0.0, float(f_u[-1]))
        f_diss_grid[t_vitro_equiv <= 0.0] = 0.0

    # Bước 2: Hiệu chỉnh điều kiện biên của mô hình Level A, không thêm độ trễ giả.
    f_abs_pct = physical_absorption_fraction(
        f_diss_grid, level_a_model_info, slope=slope, intercept=intercept,
    )

    # Bước 3 & 4: Tính A_abs,pred(t) [mg] và đạo hàm tốc độ đầu vào R_in,pred(t) [mg/h]
    a_abs_pred = float(dose_oral) * f_bio * (f_abs_pct / 100.0)
    # Finite-volume rates conserve the absorbed amount exactly on the grid.
    # Each bin represents absorption during (t[i-1], t[i]].
    r_in_pred = np.zeros_like(a_abs_pred)
    r_in_pred[1:] = np.maximum(np.diff(a_abs_pred), 0.0) / dt_fine

    # Bước 5: Tích phân chập số học với hàm đáp ứng xung đơn vị c_delta(t)
    uir_grid = evaluate_uir_from_locked_model(locked_uir_model, t_vivo_grid)
    c_pred_grid = np.convolve(r_in_pred, uir_grid)[: len(t_vivo_grid)] * dt_fine

    # Bước 6: Trích xuất C_pred tại đúng các mốc thời gian thực nghiệm t_sample_eval
    c_pred_sample = np.interp(t_sample_eval, t_vivo_grid, c_pred_grid)
    c_pred_sample[t_sample_eval <= 0.0] = 0.0

    nca_pred = compute_nca_parameters(t_sample_eval, c_pred_sample, dose=dose_oral)

    # Tạo bảng chi tiết từng mốc lấy mẫu ("Hộp trắng toán học")
    f_diss_at_sample = np.interp(t_sample_eval, t_vivo_grid, f_diss_grid)
    f_abs_at_sample = np.interp(t_sample_eval, t_vivo_grid, f_abs_pct)
    a_abs_at_sample = np.interp(t_sample_eval, t_vivo_grid, a_abs_pred)
    r_in_at_sample = np.interp(t_sample_eval, t_vivo_grid, r_in_pred)

    t_vitro_sample = invert_levy_scaling(
        t_vivo_vals=t_sample_eval,
        levy_model_info=levy_model_info,
        use_levy_scaling=use_levy,
        fallback_a=a,
        fallback_b=b,
    )

    step_df = pd.DataFrame(
        {
            "t_vivo lấy mẫu (h)": np.round(t_sample_eval, 2),
            "t_vitro quy đổi (h)": np.round(t_vitro_sample, 3),
            "%F_diss(t_vitro) (%)": np.round(f_diss_at_sample, 2),
            "%F_abs,pred(t_vivo) (%)": np.round(f_abs_at_sample, 2),
            "A_abs,pred(t) (mg)": np.round(a_abs_at_sample, 3),
            "R_in,pred(t) (mg/h)": np.round(r_in_at_sample, 3),
            "C_pred(t) (mg/L)": np.round(c_pred_sample, 4),
        }
    )

    return {
        "t_grid": t_vivo_grid,
        "f_diss_grid": f_diss_grid,
        "f_abs_pct_grid": f_abs_pct,
        "A_abs_grid": a_abs_pred,
        "R_in_grid": r_in_pred,
        "absorption_scheme": "zero_origin_finite_volume_v1",
        "initial_dissolution_pct": float(f_diss_grid[0]),
        "c_pred_grid": c_pred_grid,
        "t_sample": t_sample_eval,
        "c_pred_sample": c_pred_sample,
        "Cmax_pred": float(nca_pred["Cmax"]),
        "Tmax_pred": float(nca_pred["Tmax"]),
        "AUC_0_t_pred": float(nca_pred["AUC_0_t"]),
        "AUC_0_inf_pred": float(nca_pred["AUC_0_inf"]),
        "step_df": step_df,
    }


def run_internal_validation(
    selected_formulations: List[str],
    df_oral_dict: Dict[str, pd.DataFrame],
    oral_doses_dict: Dict[str, float],
    diss_models_by_form: Dict[str, Dict[str, Any]],
    locked_ivivc: Dict[str, Any],
    locked_uir_model: Dict[str, Any],
) -> Dict[str, Any]:
    """
    Thực hiện Thẩm định Nội (Internal Predictability - Phần 5.1):
    Tính %PE cho C_max và AUC_0-t của từng công thức dùng xây dựng IVIVC và kết luận tự động theo FDA (1997).
    """
    by_form: Dict[str, Dict[str, Any]] = {}
    rows = []

    for form_name in selected_formulations:
        if form_name not in df_oral_dict or form_name not in diss_models_by_form:
            continue
        df_o = df_oral_dict[form_name]
        if df_o is None:
            continue
        try:
            df_o_clean = df_o.dropna().astype(float)
        except Exception:
            continue
        if len(df_o_clean) < 2:
            continue

        t_obs = df_o_clean.iloc[:, 0].to_numpy(dtype=float)
        c_obs = df_o_clean.iloc[:, 1].to_numpy(dtype=float)
        if (len(t_obs) < 2 or not np.all(np.isfinite(t_obs)) or
                not np.all(np.isfinite(c_obs)) or len(np.unique(t_obs)) != len(t_obs)):
            continue

        dose_o = float(oral_doses_dict.get(form_name, 100.0))

        try:
            nca_obs = compute_nca_parameters(t_obs, c_obs, dose=dose_o)
            pred_res = predict_plasma_from_dissolution(
                locked_ivivc=locked_ivivc,
                locked_uir_model=locked_uir_model,
                dose_oral=dose_o,
                diss_model_info=diss_models_by_form[form_name],
                t_sample_eval=t_obs,
            )
        except Exception:
            continue

        cmax_obs = float(nca_obs["Cmax"])
        cmax_pred = float(pred_res["Cmax_pred"])
        pe_cmax = compute_percent_pe(cmax_obs, cmax_pred)
        signed_pe_cmax = float((cmax_pred - cmax_obs) / cmax_obs * 100.0) if cmax_obs > 0 else np.nan

        auct_obs = float(nca_obs["AUC_0_t"])
        auct_pred = float(pred_res["AUC_0_t_pred"])
        pe_auct = compute_percent_pe(auct_obs, auct_pred)
        signed_pe_auct = float((auct_pred - auct_obs) / auct_obs * 100.0) if auct_obs > 0 else np.nan

        mean_pe_form = float((pe_cmax + pe_auct) / 2.0)
        indiv_pass = (pe_cmax <= 15.0) and (pe_auct <= 15.0)

        pred_res["t_obs"] = t_obs
        pred_res["c_obs"] = c_obs
        pred_res["Cmax_obs"] = cmax_obs
        pred_res["AUC_0_t_obs"] = auct_obs
        pred_res["PE_Cmax"] = pe_cmax
        pred_res["PE_AUC"] = pe_auct
        pred_res["signed_PE_Cmax"] = signed_pe_cmax
        pred_res["signed_PE_AUC"] = signed_pe_auct
        pred_res["mean_PE_form"] = mean_pe_form
        by_form[form_name] = pred_res

        rows.append(
            {
                "Công thức": form_name,
                "Cmax Quan sát (mg/L)": round(cmax_obs, 4),
                "Cmax Dự đoán (mg/L)": round(cmax_pred, 4),
                "%PE (Cmax) [≤15%]": round(pe_cmax, 2),
                "AUC_0-t Quan sát (mg·h/L)": round(auct_obs, 3),
                "AUC_0-t Dự đoán (mg·h/L)": round(auct_pred, 3),
                "%PE (AUC_0-t) [≤15%]": round(pe_auct, 2),
                "Sai số TB Công thức (%)": round(mean_pe_form, 2),
                "Tiêu chuẩn Đơn lẻ (≤15%)": "ĐẠT (PASS)" if indiv_pass else "KHÔNG ĐẠT (FAIL)",
            }
        )

    summary_df = pd.DataFrame(rows)
    if not summary_df.empty:
        mean_pe_cmax = float(summary_df["%PE (Cmax) [≤15%]"].mean())
        max_pe_cmax = float(summary_df["%PE (Cmax) [≤15%]"].max())
        mean_pe_auc = float(summary_df["%PE (AUC_0-t) [≤15%]"].mean())
        max_pe_auc = float(summary_df["%PE (AUC_0-t) [≤15%]"].max())
        overall_mean_pe = float((mean_pe_cmax + mean_pe_auc) / 2.0)

        signed_cmax_vals = [r["signed_PE_Cmax"] for r in by_form.values() if np.isfinite(r.get("signed_PE_Cmax", np.nan))]
        signed_auc_vals = [r["signed_PE_AUC"] for r in by_form.values() if np.isfinite(r.get("signed_PE_AUC", np.nan))]
        mean_signed_pe_cmax = float(np.mean(signed_cmax_vals)) if signed_cmax_vals else 0.0
        mean_signed_pe_auc = float(np.mean(signed_auc_vals)) if signed_auc_vals else 0.0
        overall_mean_signed_pe = float((mean_signed_pe_cmax + mean_signed_pe_auc) / 2.0)

        pass_cmax = (mean_pe_cmax <= 10.0) and (max_pe_cmax <= 15.0)
        pass_auc = (mean_pe_auc <= 10.0) and (max_pe_auc <= 15.0)
        pass_overall_mean = (overall_mean_pe <= 10.0)
        overall_pass = pass_cmax and pass_auc and pass_overall_mean

        # Bổ sung dòng tổng kết trực tiếp vào DataFrame summary_df theo hướng dẫn FDA (1997)
        avg_row = {
            "Công thức": "🎯 TRUNG BÌNH (%MAPE / Mean %PE)",
            "Cmax Quan sát (mg/L)": np.nan,
            "Cmax Dự đoán (mg/L)": np.nan,
            "%PE (Cmax) [≤15%]": round(mean_pe_cmax, 2),
            "AUC_0-t Quan sát (mg·h/L)": np.nan,
            "AUC_0-t Dự đoán (mg·h/L)": np.nan,
            "%PE (AUC_0-t) [≤15%]": round(mean_pe_auc, 2),
            "Sai số TB Công thức (%)": round(overall_mean_pe, 2),
            "Tiêu chuẩn Đơn lẻ (≤15%)": "ĐẠT (PASS ≤10%)" if (pass_overall_mean and pass_cmax and pass_auc) else "KHÔNG ĐẠT (FAIL)",
        }
        summary_df = pd.concat([summary_df, pd.DataFrame([avg_row])], ignore_index=True)
    else:
        mean_pe_cmax, max_pe_cmax, mean_pe_auc, max_pe_auc, overall_mean_pe = np.nan, np.nan, np.nan, np.nan, np.nan
        mean_signed_pe_cmax = mean_signed_pe_auc = overall_mean_signed_pe = 0.0
        pass_cmax = pass_auc = pass_overall_mean = overall_pass = False

    return {
        "by_formulation": by_form,
        "absorption_scheme": "zero_origin_finite_volume_v1",
        "summary_df": summary_df,
        "mean_PE_Cmax": mean_pe_cmax,
        "max_PE_Cmax": max_pe_cmax,
        "mean_PE_AUC": mean_pe_auc,
        "max_PE_AUC": max_pe_auc,
        "overall_mean_PE": overall_mean_pe,
        "mean_signed_PE_Cmax": mean_signed_pe_cmax,
        "mean_signed_PE_AUC": mean_signed_pe_auc,
        "overall_mean_signed_PE": overall_mean_signed_pe,
        "pass_Cmax": pass_cmax,
        "pass_AUC": pass_auc,
        "pass_overall_mean": pass_overall_mean,
        "overall_pass": overall_pass,
    }


def run_external_validation(
    df_ext_diss: Any = None,
    df_ext_plasma: Any = None,
    dose_oral: float = 100.0,
    locked_ivivc: Optional[Dict[str, Any]] = None,
    locked_uir_model: Optional[Dict[str, Any]] = None,
    batch_name: str = "Lô Ngoại 1 (Trung bình - Nhanh)",
    df_ext_diss_dict: Optional[Dict[str, pd.DataFrame]] = None,
    df_ext_plasma_dict: Optional[Dict[str, pd.DataFrame]] = None,
    ext_val_doses_dict: Optional[Dict[str, float]] = None,
    selected_formulations: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """
    Thực hiện Thẩm định Ngoại (External Predictability - Phần 5.2):
    Hỗ trợ đánh giá đồng thời một hoặc NHIỀU công thức / lô kiểm định ngoại độc lập theo 3 mức kết luận của FDA (1997):
    - %PE <= 10%: ĐẠT (PASS)
    - 10% < %PE <= 20%: KHÔNG KẾT LUẬN ĐƯỢC (INCONCLUSIVE)
    - %PE > 20%: KHÔNG ĐẠT (FAIL)
    """
    # Chuẩn hóa đầu vào: hỗ trợ cả từ điển đa công thức và DataFrame đơn lẻ
    if df_ext_diss_dict is None:
        if isinstance(df_ext_diss, dict):
            df_ext_diss_dict = df_ext_diss
        elif isinstance(df_ext_diss, pd.DataFrame):
            df_ext_diss_dict = {batch_name: df_ext_diss}
        else:
            df_ext_diss_dict = {}

    if df_ext_plasma_dict is None:
        if isinstance(df_ext_plasma, dict):
            df_ext_plasma_dict = df_ext_plasma
        elif isinstance(df_ext_plasma, pd.DataFrame):
            df_ext_plasma_dict = {batch_name: df_ext_plasma}
        else:
            df_ext_plasma_dict = {}

    if ext_val_doses_dict is None:
        ext_val_doses_dict = {k: float(dose_oral) for k in df_ext_diss_dict.keys()}

    all_ext_keys = [k for k in df_ext_diss_dict.keys() if k in df_ext_plasma_dict]
    if selected_formulations:
        eval_keys = [k for k in selected_formulations if k in all_ext_keys]
        if not eval_keys:
            eval_keys = all_ext_keys
    else:
        eval_keys = all_ext_keys

    by_form: Dict[str, Dict[str, Any]] = {}
    rows: List[Dict[str, Any]] = []

    for f_name in eval_keys:
        df_d = df_ext_diss_dict.get(f_name)
        df_p = df_ext_plasma_dict.get(f_name)
        if df_d is None or df_p is None:
            continue
        try:
            df_d_clean = df_d.dropna().astype(float)
            df_p_clean = df_p.dropna().astype(float)
        except Exception:
            continue
        if len(df_d_clean) < 2 or len(df_p_clean) < 2:
            continue

        t_vit = df_d_clean.iloc[:, 0].to_numpy(dtype=float)
        f_vit = df_d_clean.iloc[:, 1].to_numpy(dtype=float)
        t_obs = df_p_clean.iloc[:, 0].to_numpy(dtype=float)
        c_obs = df_p_clean.iloc[:, 1].to_numpy(dtype=float)

        if (len(t_obs) < 2 or len(t_vit) < 2 or
                not np.all(np.isfinite(t_obs)) or not np.all(np.isfinite(c_obs)) or
                not np.all(np.isfinite(t_vit)) or not np.all(np.isfinite(f_vit)) or
                len(np.unique(t_obs)) != len(t_obs)):
            continue

        d_val = float(ext_val_doses_dict.get(f_name, dose_oral))

        try:
            nca_obs = compute_nca_parameters(t_obs, c_obs, dose=d_val)
            pred_res = predict_plasma_from_dissolution(
                locked_ivivc=locked_ivivc,
                locked_uir_model=locked_uir_model,
                dose_oral=d_val,
                diss_model_info=None,
                t_vitro_obs=t_vit,
                f_diss_obs=f_vit,
                t_sample_eval=t_obs,
            )
        except Exception:
            continue

        cmax_obs = float(nca_obs["Cmax"])
        cmax_pred = float(pred_res["Cmax_pred"])
        pe_cmax = compute_percent_pe(cmax_obs, cmax_pred)
        signed_pe_cmax = float((cmax_pred - cmax_obs) / cmax_obs * 100.0) if cmax_obs > 0 else np.nan

        auct_obs = float(nca_obs["AUC_0_t"])
        auct_pred = float(pred_res["AUC_0_t_pred"])
        pe_auct = compute_percent_pe(auct_obs, auct_pred)
        signed_pe_auct = float((auct_pred - auct_obs) / auct_obs * 100.0) if auct_obs > 0 else np.nan

        mean_pe_form = float((pe_cmax + pe_auct) / 2.0)
        max_pe_form = max(pe_cmax, pe_auct)
        if max_pe_form <= 10.0:
            f_code = "PASS"
            f_status = "ĐẠT (PASS ≤10%)"
        elif max_pe_form <= 20.0:
            f_code = "INCONCLUSIVE"
            f_status = "CHƯA KẾT LUẬN (10–20%)"
        else:
            f_code = "FAIL"
            f_status = "KHÔNG ĐẠT (>20%)"

        pred_res["t_vit"] = t_vit
        pred_res["f_vit"] = f_vit
        pred_res["t_obs"] = t_obs
        pred_res["c_obs"] = c_obs
        pred_res["dose_oral"] = d_val
        pred_res["Cmax_obs"] = cmax_obs
        pred_res["Cmax_pred"] = cmax_pred
        pred_res["PE_Cmax"] = pe_cmax
        pred_res["AUC_0_t_obs"] = auct_obs
        pred_res["AUC_0_t_pred"] = auct_pred
        pred_res["PE_AUC"] = pe_auct
        pred_res["signed_PE_Cmax"] = signed_pe_cmax
        pred_res["signed_PE_AUC"] = signed_pe_auct
        pred_res["mean_PE_form"] = mean_pe_form
        pred_res["status_code"] = f_code
        pred_res["status_label"] = f_status
        by_form[f_name] = pred_res

        rows.append(
            {
                "Công thức Kiểm định Ngoại": f_name,
                "Liều (mg)": round(d_val, 1),
                "Cmax Quan sát (mg/L)": round(cmax_obs, 4),
                "Cmax Dự đoán (mg/L)": round(cmax_pred, 4),
                "%PE (Cmax) [≤10%]": round(pe_cmax, 2),
                "AUC_0-t Quan sát (mg·h/L)": round(auct_obs, 3),
                "AUC_0-t Dự đoán (mg·h/L)": round(auct_pred, 3),
                "%PE (AUC_0-t) [≤10%]": round(pe_auct, 2),
                "Sai số TB Công thức (%)": round(mean_pe_form, 2),
                "Kết luận FDA (≤10%)": f_status,
            }
        )

    summary_df = pd.DataFrame(rows)

    if not summary_df.empty:
        mean_pe_cmax = float(summary_df["%PE (Cmax) [≤10%]"].mean())
        max_pe_cmax = float(summary_df["%PE (Cmax) [≤10%]"].max())
        mean_pe_auc = float(summary_df["%PE (AUC_0-t) [≤10%]"].mean())
        max_pe_auc = float(summary_df["%PE (AUC_0-t) [≤10%]"].max())
        overall_mean_pe = float((mean_pe_cmax + mean_pe_auc) / 2.0)
        overall_max_pe = max(max_pe_cmax, max_pe_auc)

        signed_cmax_vals = [r["signed_PE_Cmax"] for r in by_form.values() if np.isfinite(r.get("signed_PE_Cmax", np.nan))]
        signed_auc_vals = [r["signed_PE_AUC"] for r in by_form.values() if np.isfinite(r.get("signed_PE_AUC", np.nan))]
        mean_signed_pe_cmax = float(np.mean(signed_cmax_vals)) if signed_cmax_vals else 0.0
        mean_signed_pe_auc = float(np.mean(signed_auc_vals)) if signed_auc_vals else 0.0
        overall_mean_signed_pe = float((mean_signed_pe_cmax + mean_signed_pe_auc) / 2.0)

        if overall_mean_pe <= 10.0 and mean_pe_cmax <= 10.0 and mean_pe_auc <= 10.0 and overall_max_pe <= 10.0:
            status_code = "PASS"
            conclusion_vi = (
                f"ĐẠT (PASS) — Toàn bộ {len(rows)} công thức kiểm định ngoại đều có %PE ≤ 10% "
                f"(Sai số TB chung = {overall_mean_pe:.2f}%, Mean %PE Cmax = {mean_pe_cmax:.2f}%, Mean %PE AUC = {mean_pe_auc:.2f}%, Max %PE = {overall_max_pe:.2f}%): "
                f"Xác lập thành công khả năng dự đoán ngoại theo tiêu chuẩn FDA (1997)."
            )
        elif overall_mean_pe <= 10.0 and overall_max_pe <= 20.0:
            status_code = "INCONCLUSIVE"
            conclusion_vi = (
                f"CHƯA KẾT LUẬN ĐƯỢC (INCONCLUSIVE) — Sai số TB chung = {overall_mean_pe:.2f}% (≤ 10%), nhưng có công thức có 10% < %PE cá biệt ({overall_max_pe:.2f}%) ≤ 20% "
                f"(Mean %PE Cmax = {mean_pe_cmax:.2f}%, Mean %PE AUC = {mean_pe_auc:.2f}%): "
                f"Cần bổ sung thêm dữ liệu kiểm định ngoại theo hướng dẫn FDA (1997)."
            )
        else:
            status_code = "FAIL"
            conclusion_vi = (
                f"KHÔNG ĐẠT (FAIL) — Sai số dự đoán ngoại vượt ngưỡng cho phép của FDA (1997) "
                f"(Sai số TB chung = {overall_mean_pe:.2f}%, Max %PE = {overall_max_pe:.2f}%): "
                f"Mô hình IVIVC không đạt yêu cầu thẩm định ngoại."
            )

        # Bổ sung dòng tổng kết trực tiếp vào DataFrame summary_df theo hướng dẫn FDA (1997)
        avg_row = {
            "Công thức Kiểm định Ngoại": "🎯 TRUNG BÌNH (%MAPE / Mean %PE)",
            "Liều (mg)": np.nan,
            "Cmax Quan sát (mg/L)": np.nan,
            "Cmax Dự đoán (mg/L)": np.nan,
            "%PE (Cmax) [≤10%]": round(mean_pe_cmax, 2),
            "AUC_0-t Quan sát (mg·h/L)": np.nan,
            "AUC_0-t Dự đoán (mg·h/L)": np.nan,
            "%PE (AUC_0-t) [≤10%]": round(mean_pe_auc, 2),
            "Sai số TB Công thức (%)": round(overall_mean_pe, 2),
            "Kết luận FDA (≤10%)": "ĐẠT (PASS ≤10%)" if (overall_mean_pe <= 10.0 and overall_max_pe <= 10.0) else ("CHƯA KẾT LUẬN (10–20%)" if (overall_mean_pe <= 10.0 and overall_max_pe <= 20.0) else "KHÔNG ĐẠT (>20%)"),
        }
        summary_df = pd.concat([summary_df, pd.DataFrame([avg_row])], ignore_index=True)

        first_key = eval_keys[0]
        first_res = by_form[first_key]
    else:
        mean_pe_cmax = max_pe_cmax = mean_pe_auc = max_pe_auc = overall_mean_pe = overall_max_pe = np.nan
        mean_signed_pe_cmax = mean_signed_pe_auc = overall_mean_signed_pe = 0.0
        status_code = "FAIL"
        conclusion_vi = "Chưa có dữ liệu công thức kiểm định ngoại."
        first_key = batch_name
        first_res = {
            "t_obs": np.array([0.0]),
            "c_obs": np.array([0.0]),
            "Cmax_obs": 0.0,
            "Cmax_pred": 0.0,
            "PE_Cmax": 0.0,
            "AUC_0_t_obs": 0.0,
            "AUC_0_t_pred": 0.0,
            "PE_AUC": 0.0,
            "t_grid": np.array([0.0]),
            "c_pred_grid": np.array([0.0]),
            "t_sample": np.array([0.0]),
            "c_pred_sample": np.array([0.0]),
            "step_df": pd.DataFrame(),
        }

    return {
        "by_formulation": by_form,
        "absorption_scheme": "zero_origin_finite_volume_v1",
        "summary_df": summary_df,
        "mean_PE_Cmax": mean_pe_cmax,
        "max_PE_Cmax": max_pe_cmax,
        "mean_PE_AUC": mean_pe_auc,
        "max_PE_AUC": max_pe_auc,
        "overall_mean_PE": overall_mean_pe,
        "overall_max_PE": overall_max_pe,
        "mean_signed_PE_Cmax": mean_signed_pe_cmax,
        "mean_signed_PE_AUC": mean_signed_pe_auc,
        "overall_mean_signed_PE": overall_mean_signed_pe,
        "status_code": status_code,
        "conclusion_vi": conclusion_vi,
        # Khóa tương thích ngược cho trường hợp truy cập công thức đầu tiên
        "batch_name": first_key,
        "pred_res": first_res,
        "t_obs": first_res["t_obs"],
        "c_obs": first_res["c_obs"],
        "Cmax_obs": first_res["Cmax_obs"],
        "Cmax_pred": first_res["Cmax_pred"],
        "PE_Cmax": first_res["PE_Cmax"],
        "AUC_0_t_obs": first_res["AUC_0_t_obs"],
        "AUC_0_t_pred": first_res["AUC_0_t_pred"],
        "PE_AUC": first_res["PE_AUC"],
    }


def simulate_multiple_dose_superposition(
    t_single: np.ndarray,
    c_single: np.ndarray,
    dose_single: float = 100.0,
    dose_maint: float = 100.0,
    dose_load: float = 100.0,
    tau: float = 12.0,
    n_doses: int = 8,
) -> Dict[str, Any]:
    """
    Mô phỏng chế độ Đa liều bằng Nguyên lý Chồng chất (Principle of Superposition - Chức năng 6.2):
    C_multi(t) = (D_load / D_single) * C_single(t) + sum_{k=1}^{N_doses-1} (D_m / D_single) * C_single(t - k*tau)
    Và trích xuất các thông số ở Trạng thái Cân bằng (Steady-State):
    C_max,ss, C_min,ss, C_avg,ss, AUC_0-tau,ss, Hệ số tích lũy R_ac, và Độ dao động đỉnh-đáy %Fluctuation.
    """
    t_s = np.asarray(t_single, dtype=float)
    c_s = np.asarray(c_single, dtype=float)
    order = np.argsort(t_s)
    t_s = t_s[order]
    c_s = np.maximum(c_s[order], 0.0)

    # Ngoại suy pha thải trừ cuối của đường đơn liều nếu thời gian mô phỏng đa liều vượt quá t_s[-1]
    pos_idx = np.where(c_s > 1e-4)[0]
    if len(pos_idx) >= 3:
        tail_idx = pos_idx[-4:]
        slope, _ = np.polyfit(t_s[tail_idx], np.log(c_s[tail_idx]), 1)
        lz = max(-float(slope), 0.05)
    else:
        lz = 0.15

    dt = 0.05
    t_total = float(n_doses * tau)
    t_multi = np.arange(0.0, t_total + dt, dt)

    def _eval_single_extrap(t_query: np.ndarray) -> np.ndarray:
        res = np.zeros_like(t_query, dtype=float)
        in_range = (t_query >= 0.0) & (t_query <= t_s[-1])
        over_range = t_query > t_s[-1]
        res[in_range] = np.interp(t_query[in_range], t_s, c_s)
        if np.any(over_range) and c_s[-1] > 0:
            res[over_range] = c_s[-1] * np.exp(-lz * (t_query[over_range] - t_s[-1]))
        return res

    c_multi = np.zeros_like(t_multi, dtype=float)
    for k in range(n_doses):
        t_shift = t_multi - k * tau
        mask = t_shift >= 0.0
        scale = (dose_load / max(dose_single, 1e-6)) if k == 0 else (dose_maint / max(dose_single, 1e-6))
        c_multi[mask] += scale * _eval_single_extrap(t_shift[mask])

    # Phân tích Liều 1 [0, tau] và Liều cuối [(N-1)*tau, N*tau] (Steady-State)
    mask_d1 = (t_multi >= 0.0) & (t_multi <= tau)
    t_d1 = t_multi[mask_d1]
    c_d1 = c_multi[mask_d1]
    cmax_d1 = float(np.max(c_d1)) if len(c_d1) > 0 else np.nan
    auc_tau_d1 = float(np.trapezoid(c_d1, t_d1)) if hasattr(np, "trapezoid") else float(np.trapz(c_d1, t_d1))

    t_ss_start = (n_doses - 1) * tau
    t_ss_end = n_doses * tau
    mask_ss = (t_multi >= t_ss_start) & (t_multi <= t_ss_end)
    t_ss = t_multi[mask_ss]
    c_ss = c_multi[mask_ss]

    cmax_ss = float(np.max(c_ss)) if len(c_ss) > 0 else np.nan
    cmin_ss = float(np.min(c_ss)) if len(c_ss) > 0 else np.nan
    auc_tau_ss = float(np.trapezoid(c_ss, t_ss)) if hasattr(np, "trapezoid") else float(np.trapz(c_ss, t_ss))
    cavg_ss = float(auc_tau_ss / tau) if tau > 0 else np.nan
    fluctuation_pct = float(((cmax_ss - cmin_ss) / cavg_ss) * 100.0) if cavg_ss > 0 else np.nan
    r_ac_auc = float(auc_tau_ss / auc_tau_d1) if auc_tau_d1 > 0 else np.nan
    r_ac_cmax = float(cmax_ss / cmax_d1) if cmax_d1 > 0 else np.nan

    ss_table = pd.DataFrame(
        [
            {"Thông số Trạng thái Cân bằng (Steady-State)": "Nồng độ Đỉnh cân bằng (C_max,ss)", "Giá trị": round(cmax_ss, 4), "Đơn vị": "mg/L"},
            {"Thông số Trạng thái Cân bằng (Steady-State)": "Nồng độ Đáy cân bằng (C_min,ss)", "Giá trị": round(cmin_ss, 4), "Đơn vị": "mg/L"},
            {"Thông số Trạng thái Cân bằng (Steady-State)": "Nồng độ Trung bình (C_avg,ss = AUC_0-τ,ss / τ)", "Giá trị": round(cavg_ss, 4), "Đơn vị": "mg/L"},
            {"Thông số Trạng thái Cân bằng (Steady-State)": "Diện tích dưới đường cong trong 1 khoảng liều (AUC_0-τ,ss)", "Giá trị": round(auc_tau_ss, 3), "Đơn vị": "mg·h/L"},
            {"Thông số Trạng thái Cân bằng (Steady-State)": "Hệ số Tích lũy theo AUC (R_ac,AUC)", "Giá trị": round(r_ac_auc, 3), "Đơn vị": "Lần"},
            {"Thông số Trạng thái Cân bằng (Steady-State)": "Hệ số Tích lũy theo Cmax (R_ac,Cmax)", "Giá trị": round(r_ac_cmax, 3), "Đơn vị": "Lần"},
            {"Thông số Trạng thái Cân bằng (Steady-State)": "Độ dao động Đỉnh - Đáy (%Fluctuation)", "Giá trị": round(fluctuation_pct, 2), "Đơn vị": "%"},
        ]
    )

    return {
        "t_multi": t_multi,
        "c_multi": c_multi,
        "Cmax_ss": cmax_ss,
        "Cmin_ss": cmin_ss,
        "Cavg_ss": cavg_ss,
        "AUC_tau_ss": auc_tau_ss,
        "R_ac_AUC": r_ac_auc,
        "R_ac_Cmax": r_ac_cmax,
        "Fluctuation_pct": fluctuation_pct,
        "ss_table": ss_table,
    }


def evaluate_safe_space_specifications(
    df_spec_limits: pd.DataFrame,
    dose_oral: float,
    locked_ivivc: Dict[str, Any],
    locked_uir_model: Dict[str, Any],
) -> Dict[str, Any]:
    """
    Chức năng 6.3 - Thiết lập Tiêu chuẩn Hòa tan & Không gian An toàn (Safe Space):
    Chạy phép chập cho Biên dưới (Lower Limit), Đường Đích (Target) và Biên trên (Upper Limit),
    kiểm tra quy định của FDA: Chênh lệch Cmax và AUC dự đoán giữa biên trên và biên dưới <= 20%.
    """
    if df_spec_limits is None or df_spec_limits.shape[1] < 4:
        raise ValueError("Bảng biên tiêu chuẩn hòa tan cần đủ 4 cột (Thời gian, Biên Dưới, Đích, Biên Trên).")
    try:
        df_clean = df_spec_limits.dropna().astype(float)
    except Exception as e:
        raise ValueError("Dữ liệu trong bảng biên tiêu chuẩn hòa tan phải là số hợp lệ.") from e
    if len(df_clean) < 2:
        raise ValueError("Bảng biên tiêu chuẩn hòa tan cần tối thiểu 2 hàng dữ liệu hợp lệ.")

    t_vit = df_clean.iloc[:, 0].to_numpy(dtype=float)
    f_lower = df_clean.iloc[:, 1].to_numpy(dtype=float)
    f_target = df_clean.iloc[:, 2].to_numpy(dtype=float)
    f_upper = df_clean.iloc[:, 3].to_numpy(dtype=float)

    pred_lower = predict_plasma_from_dissolution(
        locked_ivivc=locked_ivivc,
        locked_uir_model=locked_uir_model,
        dose_oral=dose_oral,
        t_vitro_obs=t_vit,
        f_diss_obs=f_lower,
    )
    pred_target = predict_plasma_from_dissolution(
        locked_ivivc=locked_ivivc,
        locked_uir_model=locked_uir_model,
        dose_oral=dose_oral,
        t_vitro_obs=t_vit,
        f_diss_obs=f_target,
    )
    pred_upper = predict_plasma_from_dissolution(
        locked_ivivc=locked_ivivc,
        locked_uir_model=locked_uir_model,
        dose_oral=dose_oral,
        t_vitro_obs=t_vit,
        f_diss_obs=f_upper,
    )

    cmax_l, cmax_t, cmax_u = pred_lower["Cmax_pred"], pred_target["Cmax_pred"], pred_upper["Cmax_pred"]
    auc_l, auc_t, auc_u = pred_lower["AUC_0_t_pred"], pred_target["AUC_0_t_pred"], pred_upper["AUC_0_t_pred"]

    diff_cmax_pct = abs(cmax_u - cmax_l) / max(cmax_t, 1e-6) * 100.0
    diff_auc_pct = abs(auc_u - auc_l) / max(auc_t, 1e-6) * 100.0
    ratio_l_t_cmax = (cmax_l / max(cmax_t, 1e-6)) * 100.0
    ratio_u_t_cmax = (cmax_u / max(cmax_t, 1e-6)) * 100.0
    ratio_l_t_auc = (auc_l / max(auc_t, 1e-6)) * 100.0
    ratio_u_t_auc = (auc_u / max(auc_t, 1e-6)) * 100.0

    fda_pass = (diff_cmax_pct <= 20.0) and (diff_auc_pct <= 20.0)

    spec_summary_df = pd.DataFrame(
        [
            {
                "Biên Tiêu chuẩn Hòa tan": "Giới hạn Dưới (Lower Limit)",
                "Cmax Dự đoán (mg/L)": round(cmax_l, 4),
                "Tỷ số Cmax so với Đích (%)": round(ratio_l_t_cmax, 2),
                "AUC_0-t Dự đoán (mg·h/L)": round(auc_l, 3),
                "Tỷ số AUC so với Đích (%)": round(ratio_l_t_auc, 2),
            },
            {
                "Biên Tiêu chuẩn Hòa tan": "Công thức Đích (Target Reference)",
                "Cmax Dự đoán (mg/L)": round(cmax_t, 4),
                "Tỷ số Cmax so với Đích (%)": 100.0,
                "AUC_0-t Dự đoán (mg·h/L)": round(auc_t, 3),
                "Tỷ số AUC so với Đích (%)": 100.0,
            },
            {
                "Biên Tiêu chuẩn Hòa tan": "Giới hạn Trên (Upper Limit)",
                "Cmax Dự đoán (mg/L)": round(cmax_u, 4),
                "Tỷ số Cmax so với Đích (%)": round(ratio_u_t_cmax, 2),
                "AUC_0-t Dự đoán (mg·h/L)": round(auc_u, 3),
                "Tỷ số AUC so với Đích (%)": round(ratio_u_t_auc, 2),
            },
        ]
    )

    return {
        "pred_lower": pred_lower,
        "pred_target": pred_target,
        "pred_upper": pred_upper,
        "diff_Cmax_pct": diff_cmax_pct,
        "diff_AUC_pct": diff_auc_pct,
        "fda_pass": fda_pass,
        "spec_summary_df": spec_summary_df,
    }
