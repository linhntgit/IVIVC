"""
Module Động cơ Mô phỏng Thử nghiệm Tương đương Sinh học Ảo (Virtual Bioequivalence - VBE Engine - Tab 7):
Thực hiện chuỗi quy trình 7 bước tích hợp trực tiếp với Mô hình IVIVC Mức A (Level A IVIVC) và Hàm Đáp ứng Xung (UIR):
1. Kiểm tra & Chuẩn hóa Dữ liệu Hòa tan của Thuốc Đối chiếu (R) và Thuốc Thử (T) (Mean, CV%, n hoặc Dữ liệu từng viên)
2. Đánh giá Tương đồng Hòa tan f1 / f2 theo Chế độ Pháp quy riêng biệt (US FDA và EMA / EU, kèm Bootstrap f2 khi có dữ liệu từng viên)
3. Khớp Mô hình Động học Hòa tan Độc lập cho R và T (Weibull & Hill có ràng buộc vật lý, trọng số ổn định, RMSE, AIC/AICc, BIC, SE)
4. Thiết kế Nghiên cứu BE Ảo (2x2 Crossover, Parallel, 4-Period Full Replicate, 3-Period Partial Replicate) & Tách biệt 3 nguồn biến thiên
5. Sinh Đường cong Hòa tan Cá thể có tương quan thời gian & Mô phỏng C_plasma(t) Cá thể qua Chuỗi Phép chập IVIVC Mức A
6. Phân tích Dược động học Không ngăn (NCA: Hình thang Tuyến tính hoặc Linear-Up / Log-Down) cho từng Hồ sơ Cá thể
7. Phân tích Thống kê Tương đương Sinh học Pháp quy (TOST 90% CI, ANOVA/LME cho Crossover/Parallel/Replicate, EMA ABEL & FDA RSABE cho HVD)
   và Tính Xác suất Thành công P(BE) Đa thử nghiệm kèm Khoảng tin cậy Monte Carlo & Phân tích Độ nhạy.
"""

from typing import Dict, Any, List, Optional, Tuple
import numpy as np
import pandas as pd
from scipy import stats
from scipy.optimize import least_squares
from scipy.integrate import quad

from core.ivivc import (
    physical_absorption_fraction,
    invert_levy_scaling,
    normalize_ivivc_response_mode,
)


REQUIRED_SUMMARY_COLS = [
    "Time",
    "R Mean (%)",
    "R CV (%)",
    "R n",
    "T Mean (%)",
    "T CV (%)",
    "T n",
]

STUDY_DESIGN_OPTIONS = [
    "2x2 Crossover (TR / RT)",
    "Parallel (T / R)",
    "4-Period Full Replicate (TRTR / RTRT)",
    "3-Period Partial Replicate (TRR / RTR / RRT)",
]

REGULATORY_AUTHORITIES = [
    "US FDA (ICH M13A / FDA Guidance)",
    "EMA / EU (EMA BE Guideline / ICH M13A)",
]


def cv_to_lognormal_sigma(cv_pct: float) -> float:
    """Chuyển đổi chính xác hệ số biến thiên số học CV (%) sang độ lệch chuẩn thang log tự nhiên: sigma = sqrt(ln(1 + (CV/100)^2))."""
    cv_frac = max(float(cv_pct), 0.0) / 100.0
    return float(np.sqrt(np.log(1.0 + cv_frac ** 2)))


def lognormal_sigma_to_cv(sigma: float) -> float:
    """Chuyển đổi độ lệch chuẩn thang log tự nhiên sigma sang hệ số biến thiên số học CV (%): CV = 100 * sqrt(exp(sigma^2) - 1)."""
    s = max(float(sigma), 0.0)
    return float(100.0 * np.sqrt(max(np.exp(min(s ** 2, 20.0)) - 1.0, 0.0)))


# ==============================================================================
# BƯỚC 1: KIỂM TRA & CHUẨN HÓA DỮ LIỆU HÒA TAN (R & T)
# ==============================================================================

def validate_and_prepare_vbe_dissolution(
    df_input: pd.DataFrame,
    time_unit: str = "h",
    df_individual_units: Optional[pd.DataFrame] = None,
) -> Dict[str, Any]:
    """
    Kiểm tra tính hợp lệ của bảng dữ liệu hòa tan R & T (Mean, CV%, n),
    tự động quy đổi đơn vị thời gian về giờ (h) cho bộ mô hình hóa nội bộ,
    tính SD = Mean * CV / 100 nhưng TUYỆT ĐỐI KHÔNG tự ý sửa đổi số liệu gốc của người dùng.
    """
    errors: List[str] = []
    warnings: List[str] = []

    if df_input is None or df_input.empty:
        return {
            "is_valid": False,
            "errors": ["Bảng dữ liệu hòa tan R & T đang trống."],
            "warnings": [],
            "df_clean": pd.DataFrame(),
        }

    # Chuẩn hóa tên cột nếu người dùng tải file có khoảng trắng thừa hoặc BOM
    df_raw = df_input.copy()
    df_raw.columns = [str(c).strip().lstrip("\ufeff") for c in df_raw.columns]

    missing_cols = [c for c in REQUIRED_SUMMARY_COLS if c not in df_raw.columns]
    if missing_cols:
        # Hỗ trợ ánh xạ theo thứ tự nếu đủ 7 cột
        if len(df_raw.columns) >= 7:
            col_map = {df_raw.columns[i]: REQUIRED_SUMMARY_COLS[i] for i in range(7)}
            df_raw = df_raw.rename(columns=col_map)
            warnings.append("Đã tự động ánh xạ 7 cột đầu tiên theo cấu trúc chuẩn: Time, R Mean (%), R CV (%), R n, T Mean (%), T CV (%), T n.")
        else:
            return {
                "is_valid": False,
                "errors": [f"Thiếu các cột bắt buộc: {', '.join(missing_cols)}"],
                "warnings": warnings,
                "df_clean": df_raw,
            }

    df = df_raw[REQUIRED_SUMMARY_COLS].copy()
    for col in REQUIRED_SUMMARY_COLS:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    if df.isna().any().any():
        n_na = int(df.isna().sum().sum())
        errors.append(f"Phát hiện {n_na} ô dữ liệu trống hoặc không phải là số hợp lệ.")
        df = df.dropna().reset_index(drop=True)

    if len(df) < 3:
        errors.append("Cần tối thiểu 3 mốc thời gian lấy mẫu hợp lệ để phân tích và khớp mô hình hòa tan.")

    if not df.empty:
        t_raw = df["Time"].to_numpy(dtype=float)
        if np.any(t_raw < 0.0):
            errors.append("Thời gian lấy mẫu (Time) không được nhận giá trị âm.")

        if len(np.unique(np.round(t_raw, 6))) < len(t_raw):
            errors.append("Các mốc thời gian lấy mẫu (Time) bị trùng lặp; mỗi mốc thời gian phải là duy nhất.")

        if not np.all(np.diff(t_raw) > 0):
            warnings.append("Các mốc thời gian chưa sắp xếp tăng dần; hệ thống sẽ hiển thị theo thứ tự thời gian nhưng giữ nguyên giá trị gốc.")
            df = df.sort_values("Time").reset_index(drop=True)
            t_raw = df["Time"].to_numpy(dtype=float)

        r_mean = df["R Mean (%)"].to_numpy(dtype=float)
        t_mean = df["T Mean (%)"].to_numpy(dtype=float)
        r_cv = df["R CV (%)"].to_numpy(dtype=float)
        t_cv = df["T CV (%)"].to_numpy(dtype=float)
        r_n = df["R n"].to_numpy(dtype=float)
        t_n = df["T n"].to_numpy(dtype=float)

        if np.any(r_mean < 0.0) or np.any(t_mean < 0.0) or np.any(r_mean > 115.0) or np.any(t_mean > 115.0):
            errors.append("Giá trị phần trăm hòa tan trung bình (Mean %) phải nằm trong khoảng vật lý hợp lệ [0%, 115%].")

        if np.any(r_cv < 0.0) or np.any(t_cv < 0.0):
            errors.append("Hệ số biến thiên CV (%) không được nhận giá trị âm.")

        if np.any(r_n < 1) or np.any(t_n < 1) or not (np.allclose(r_n, np.round(r_n)) and np.allclose(t_n, np.round(t_n))):
            errors.append("Cỡ mẫu số đơn vị thử (R n, T n) phải là số nguyên dương (≥ 1).")

        if np.any(r_n < 12) or np.any(t_n < 12):
            warnings.append("Cỡ mẫu thử hòa tan n < 12 viên tại một số thời điểm (FDA/EMA yêu cầu chuẩn n ≥ 12 viên để xét tương đồng f2 chính thức).")

        # Cảnh báo nếu đường hòa tan không đơn điệu tăng (nhưng bảo toàn nguyên vẹn số liệu gốc)
        if np.any(np.diff(r_mean) < -0.5):
            warnings.append("Hồ sơ hòa tan trung bình của Thuốc Đối chiếu (R) có đoạn giảm nhẹ theo thời gian (không đơn điệu tăng). Dữ liệu gốc vẫn được giữ nguyên.")
        if np.any(np.diff(t_mean) < -0.5):
            warnings.append("Hồ sơ hòa tan trung bình của Thuốc Thử (T) có đoạn giảm nhẹ theo thời gian (không đơn điệu tăng). Dữ liệu gốc vẫn được giữ nguyên.")

    scale_to_h = (1.0 / 60.0) if str(time_unit).lower().startswith("min") or "phút" in str(time_unit).lower() else 1.0
    df_clean = df.copy()
    df_clean["Time_h"] = np.round(df_clean["Time"].to_numpy(dtype=float) * scale_to_h, 5)
    df_clean["R SD (%)"] = np.round(df_clean["R Mean (%)"] * df_clean["R CV (%)"] / 100.0, 4)
    df_clean["T SD (%)"] = np.round(df_clean["T Mean (%)"] * df_clean["T CV (%)"] / 100.0, 4)
    df_clean["R SE (%)"] = np.round(df_clean["R SD (%)"] / np.sqrt(np.maximum(df_clean["R n"], 1.0)), 4)
    df_clean["T SE (%)"] = np.round(df_clean["T SD (%)"] / np.sqrt(np.maximum(df_clean["T n"], 1.0)), 4)

    # Kiểm tra dữ liệu từng viên (nếu có)
    indiv_info = {"has_individual_data": False, "n_units_R": 0, "n_units_T": 0, "R_matrix": None, "T_matrix": None, "times_h": None}
    if df_individual_units is not None and not df_individual_units.empty:
        indiv_info = _parse_individual_tablet_df(df_individual_units, scale_to_h, warnings)

    return {
        "is_valid": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
        "time_unit_input": time_unit,
        "scale_to_h": scale_to_h,
        "df_clean": df_clean,
        "individual_info": indiv_info,
    }


def _parse_individual_tablet_df(
    df_indiv: pd.DataFrame,
    scale_to_h: float,
    warnings: List[str],
) -> Dict[str, Any]:
    """Phân tích bảng dữ liệu hòa tan từng viên độc lập (nếu người dùng cung cấp) để phục vụ Bootstrap f2."""
    try:
        cols = [str(c).strip().lstrip("\ufeff") for c in df_indiv.columns]
        df_i = df_indiv.copy()
        df_i.columns = cols
        if {"Product", "Unit_ID", "Time", "Dissolved (%)"}.issubset(set(cols)):
            df_i["Time_h"] = pd.to_numeric(df_i["Time"], errors="coerce") * scale_to_h
            df_i["Dissolved (%)"] = pd.to_numeric(df_i["Dissolved (%)"], errors="coerce")
            df_i = df_i.dropna(subset=["Time_h", "Dissolved (%)"])
            piv_r = df_i[df_i["Product"].astype(str).str.upper().str.startswith("R")].pivot(
                index="Unit_ID", columns="Time_h", values="Dissolved (%)"
            ).dropna()
            piv_t = df_i[df_i["Product"].astype(str).str.upper().str.startswith("T")].pivot(
                index="Unit_ID", columns="Time_h", values="Dissolved (%)"
            ).dropna()
            common_t = sorted(list(set(piv_r.columns).intersection(set(piv_t.columns))))
            if len(common_t) >= 3 and len(piv_r) >= 6 and len(piv_t) >= 6:
                return {
                    "has_individual_data": True,
                    "n_units_R": int(len(piv_r)),
                    "n_units_T": int(len(piv_t)),
                    "times_h": np.array(common_t, dtype=float),
                    "R_matrix": piv_r[common_t].to_numpy(dtype=float),
                    "T_matrix": piv_t[common_t].to_numpy(dtype=float),
                }
        warnings.append("Bảng dữ liệu từng viên chưa đủ cột chuẩn (Product, Unit_ID, Time, Dissolved (%)) hoặc thiếu mốc chung.")
    except Exception as exc:
        warnings.append(f"Không thể trích xuất ma trận từng viên: {exc}")
    return {"has_individual_data": False, "n_units_R": 0, "n_units_T": 0, "R_matrix": None, "T_matrix": None, "times_h": None}


# ==============================================================================
# BƯỚC 2: SO SÁNH ĐƯỜNG CONG HÒA TAN BẰNG HỆ SỐ f1 VÀ f2 (FDA & EMA)
# ==============================================================================

def evaluate_regulatory_f1_f2(
    df_clean: pd.DataFrame,
    regulatory_mode: str = "US FDA (ICH M13A / FDA Guidance)",
    apply_85_rule: bool = True,
    individual_info: Optional[Dict[str, Any]] = None,
    n_boot: int = 5000,
    seed: int = 42,
) -> Dict[str, Any]:
    """
    Tính toán hệ số khác biệt f1 và hệ số tương đồng f2 giữa R và T,
    kiểm tra các điều kiện pháp quy riêng biệt của US FDA và EMA:
    - Tối thiểu 3 mốc thời gian (t > 0)
    - Cỡ mẫu n >= 12 đơn vị tại mỗi mốc
    - Quy tắc EMA: giữ tới mốc đầu tiên một trong R/T vượt 85%.
    - Kiểm tra hòa tan rất nhanh (Rapid Dissolution >= 85% trong <= 15 phút = 0.25 h)
    - Kiểm tra giới hạn biến thiên CV% (mốc đầu <= 20%, các mốc sau <= 10%)
    - Hỗ trợ Bootstrap f2 theo EMA khi có dữ liệu từng viên; nếu chỉ có Mean/CV/n thì cảnh báo rõ ràng.
    """
    is_ema = "EMA" in str(regulatory_mode).upper()
    df_pos = df_clean[df_clean["Time_h"] > 0.0].copy().reset_index(drop=True)

    if df_pos.empty:
        return {
            "f1": np.nan,
            "f2": np.nan,
            "n_points_used": 0,
            "regulatory_mode": regulatory_mode,
            "status_code": "NOT_ASSESSABLE",
            "status_label": "KHÔNG ĐỦ DỮ LIỆU ĐÁNH GIÁ (NOT ASSESSABLE)",
            "criteria_checks": [],
            "violations": ["Không có mốc thời gian lấy mẫu dương (t > 0)."],
            "comparison_df": pd.DataFrame(),
            "bootstrap_info": None,
        }

    # Kiểm tra trường hợp hòa tan rất nhanh (Very Rapid / Rapid Dissolution: >= 85% tại <= 0.25h / 15 phút)
    sub_15m = df_pos[df_pos["Time_h"] <= 0.2501]
    rapid_85_in_15min = False
    if not sub_15m.empty:
        max_r_15 = float(sub_15m["R Mean (%)"].max())
        max_t_15 = float(sub_15m["T Mean (%)"].max())
        if max_r_15 >= 85.0 and max_t_15 >= 85.0:
            rapid_85_in_15min = True

    # EMA Q&A 3.11: include all prespecified times up to and including
    # the first time EITHER product exceeds 85%, not the first time both do.
    r_all = df_pos["R Mean (%)"].to_numpy(dtype=float)
    t_all = df_pos["T Mean (%)"].to_numpy(dtype=float)
    either_gt_85_idx = np.where((r_all > 85.0) | (t_all > 85.0))[0]

    included_flags = np.ones(len(df_pos), dtype=bool)
    if apply_85_rule and len(either_gt_85_idx) > 0:
        first_85_idx = int(either_gt_85_idx[0])
        included_flags[first_85_idx + 1 :] = False

    df_pos["Được chọn tính f1/f2"] = np.where(included_flags, "Có (Included)", "Loại trừ (>85% rule)")
    df_used = df_pos[included_flags].copy().reset_index(drop=True)

    r_used = df_used["R Mean (%)"].to_numpy(dtype=float)
    t_used = df_used["T Mean (%)"].to_numpy(dtype=float)
    n_pts = len(r_used)

    if n_pts > 0:
        diff = r_used - t_used
        abs_diff = np.abs(diff)
        sq_diff = diff ** 2
        sum_r = float(np.sum(r_used))
        f1_val = float(100.0 * np.sum(abs_diff) / sum_r) if sum_r > 1e-9 else 0.0
        mse = float(np.mean(sq_diff))
        f2_val = float(50.0 * np.log10(100.0 / np.sqrt(1.0 + mse)))
    else:
        f1_val, f2_val = np.nan, np.nan

    df_pos["|Rt - Tt| (%)"] = np.round(np.abs(df_pos["R Mean (%)"] - df_pos["T Mean (%)"]), 3)
    df_pos["(Rt - Tt)²"] = np.round((df_pos["R Mean (%)"] - df_pos["T Mean (%)"]) ** 2, 3)

    # Kiểm tra các tiêu chí pháp quy FDA / EMA
    criteria_checks: List[Dict[str, str]] = []
    violations: List[str] = []

    # 1. Số mốc thời gian (n >= 3)
    pts_ok = (n_pts >= 3) or rapid_85_in_15min
    criteria_checks.append(
        {
            "Tiêu chí Pháp quy": "Số mốc thời gian so sánh hợp lệ (n ≥ 3 trước khi vượt 85%)",
            "Giá trị Thực tế": f"n = {n_pts} mốc" + (" (Hòa tan ≥85% trong ≤15 phút)" if rapid_85_in_15min else ""),
            "Trạng thái": "ĐẠT (PASS)" if pts_ok else "VI PHẠM (VIOLATED)",
        }
    )
    if not pts_ok:
        violations.append(f"Số mốc thời gian hợp lệ để tính f2 là n = {n_pts} (< 3 mốc theo quy định FDA/EMA).")

    # 2. Số đơn vị thử nghiệm tại mỗi mốc (n_units >= 12)
    min_n_units = int(min(df_used["R n"].min(), df_used["T n"].min())) if n_pts > 0 else 0
    units_ok = min_n_units >= 12
    criteria_checks.append(
        {
            "Tiêu chí Pháp quy": "Số đơn vị thuốc thử nghiệm tại mỗi mốc (n ≥ 12 viên)",
            "Giá trị Thực tế": f"Tối thiểu {min_n_units} viên",
            "Trạng thái": "ĐẠT (PASS)" if units_ok else "VI PHẠM (VIOLATED)",
        }
    )
    if not units_ok:
        violations.append(f"Số đơn vị thử nghiệm nhỏ hơn 12 viên (min n = {min_n_units}).")

    # 3. Giới hạn biến thiên CV% (Mốc đầu tiên <= 20%, các mốc tiếp theo <= 10%)
    if n_pts > 0:
        early_cv_max = float(max(df_used["R CV (%)"].iloc[0], df_used["T CV (%)"].iloc[0]))
        later_cv_max = (
            float(max(df_used["R CV (%)"].iloc[1:].max(), df_used["T CV (%)"].iloc[1:].max()))
            if n_pts > 1
            else 0.0
        )
    else:
        early_cv_max, later_cv_max = 0.0, 0.0

    cv_ok = (early_cv_max <= 20.0) and (later_cv_max <= 10.0)
    criteria_checks.append(
        {
            "Tiêu chí Pháp quy": "Giới hạn biến thiên CV% (Mốc đầu ≤ 20%, các mốc sau ≤ 10%)",
            "Giá trị Thực tế": f"Mốc đầu max CV = {early_cv_max:.2f}%, các mốc sau max CV = {later_cv_max:.2f}%",
            "Trạng thái": "ĐẠT (PASS)" if cv_ok else "VƯỢT NGƯỠNG (HIGH VARIABILITY)",
        }
    )
    if not cv_ok:
        violations.append(
            f"Độ biến thiên hòa tan CV% vượt ngưỡng cho phép của f2 truyền thống (Mốc đầu = {early_cv_max:.2f}% [≤20%], các mốc sau = {later_cv_max:.2f}% [≤10%])."
        )

    # 4. Tiêu chí f2 >= 50 (và f1 <= 15 cho FDA)
    f2_pass_num = np.isfinite(f2_val) and (50.0 <= f2_val <= 100.0)
    f1_pass_num = np.isfinite(f1_val) and (0.0 <= f1_val <= 15.0)
    criteria_checks.append(
        {
            "Tiêu chí Pháp quy": "Hệ số tương đồng f2 ∈ [50.0, 100.0]",
            "Giá trị Thực tế": f"f2 = {f2_val:.2f}" if np.isfinite(f2_val) else "N/A",
            "Trạng thái": "ĐẠT (≥ 50)" if f2_pass_num else "KHÔNG ĐẠT (< 50)",
        }
    )
    if not is_ema:
        criteria_checks.append(
            {
                "Tiêu chí Pháp quy": "Hệ số khác biệt f1 ∈ [0.0, 15.0] (Tiêu chí tham chiếu US FDA)",
                "Giá trị Thực tế": f"f1 = {f1_val:.2f}" if np.isfinite(f1_val) else "N/A",
                "Trạng thái": "ĐẠT (≤ 15)" if f1_pass_num else "VƯỢT NGƯỠNG (> 15)",
            }
        )
    else:
        criteria_checks.append(
            {
                "Tiêu chí Pháp quy": "Hệ số khác biệt f1 (Chỉ báo cáo mô tả theo EMA, không dùng làm ngưỡng loại trừ)",
                "Giá trị Thực tế": f"f1 = {f1_val:.2f}" if np.isfinite(f1_val) else "N/A",
                "Trạng thái": "Thông tin mô tả (Descriptive)",
            }
        )

    # Xử lý trường hợp CV cao / Bootstrap f2
    bootstrap_info: Optional[Dict[str, Any]] = None
    has_indiv = bool(individual_info and individual_info.get("has_individual_data", False))
    if has_indiv:
        indiv_times = np.asarray(individual_info.get("times_h", []), dtype=float)
        matched = [np.flatnonzero(np.isclose(indiv_times, t, atol=1e-5))
                   for t in df_used["Time_h"].to_numpy(dtype=float)]
        has_indiv = (all(len(idx) == 1 for idx in matched)
                     and individual_info["R_matrix"].shape[0] >= 12
                     and individual_info["T_matrix"].shape[0] >= 12)

    if has_indiv:
        # Tính Bootstrap kỳ vọng f2 chính thống từ dữ liệu từng viên thực tế
        rng = np.random.default_rng(seed)
        selected_cols = [int(idx[0]) for idx in matched]
        r_mat = np.asarray(individual_info["R_matrix"], dtype=float)[:, selected_cols]
        t_mat = np.asarray(individual_info["T_matrix"], dtype=float)[:, selected_cols]
        n_r_u, n_t_u = r_mat.shape[0], t_mat.shape[0]
        n_boot = max(5000, int(n_boot)) if is_ema else max(1, int(n_boot))
        boot_f2_vals = []
        for _ in range(n_boot):
            idx_r = rng.integers(0, n_r_u, size=n_r_u)
            idx_t = rng.integers(0, n_t_u, size=n_t_u)
            rm_b = np.mean(r_mat[idx_r, :], axis=0)
            tm_b = np.mean(t_mat[idx_t, :], axis=0)
            # Expected-f2 (Ma et al., 2000; EMA Q&A 3.11), with unequal
            # reference/test unit counts handled separately in variance terms.
            var_r = np.var(r_mat[idx_r, :], axis=0, ddof=1)
            var_t = np.var(t_mat[idx_t, :], axis=0, ddof=1)
            expected_mse = float(np.mean((rm_b - tm_b) ** 2 + var_r / n_r_u + var_t / n_t_u))
            boot_f2_vals.append(50.0 * np.log10(100.0 / np.sqrt(1.0 + expected_mse)))
        boot_arr = np.array(boot_f2_vals, dtype=float)
        ci5_lower = float(np.percentile(boot_arr, 5.0))
        bootstrap_info = {
            "mode": "EMPIRICAL_EXPECTED_F2_BOOTSTRAP",
            "n_boot": n_boot,
            "boot_mean_f2": float(np.mean(boot_arr)),
            "boot_median_f2": float(np.median(boot_arr)),
            "boot_ci5_lower": ci5_lower,
            "boot_pass": ci5_lower >= 50.0,
            "note": (
                f"Bootstrap f2 thực nghiệm từ dữ liệu từng viên ({n_boot} lần lấy mẫu lại): "
                f"Trung bình f2 = {np.mean(boot_arr):.2f}, Cận dưới 90% CI (phân vị thứ 5) = {ci5_lower:.2f}."
            ),
        }
    elif not cv_ok and n_pts >= 3:
        # Chỉ có Mean/CV/n: tuyệt đối không gọi là Bootstrap từng viên chính thức; chỉ tính mô phỏng tham số thăm dò
        rng = np.random.default_rng(seed)
        r_sd = df_used["R SD (%)"].to_numpy(dtype=float)
        t_sd = df_used["T SD (%)"].to_numpy(dtype=float)
        r_n_arr = np.maximum(df_used["R n"].to_numpy(dtype=float), 1.0)
        t_n_arr = np.maximum(df_used["T n"].to_numpy(dtype=float), 1.0)
        # Tạo ma trận tương quan tự hồi quy AR(1) rho=0.85 giữa các mốc thời gian cho sai số trung bình mẫu
        idx_mat = np.abs(np.subtract.outer(np.arange(n_pts), np.arange(n_pts)))
        corr_mat = 0.85 ** idx_mat
        cov_r = np.outer(r_sd / np.sqrt(r_n_arr), r_sd / np.sqrt(r_n_arr)) * corr_mat
        cov_t = np.outer(t_sd / np.sqrt(t_n_arr), t_sd / np.sqrt(t_n_arr)) * corr_mat
        sim_f2_vals = []
        for _ in range(n_boot):
            r_draw = np.clip(rng.multivariate_normal(r_used, cov_r + np.eye(n_pts) * 1e-8), 0.0, 100.0)
            t_draw = np.clip(rng.multivariate_normal(t_used, cov_t + np.eye(n_pts) * 1e-8), 0.0, 100.0)
            mse_s = float(np.mean((r_draw - t_draw) ** 2))
            sim_f2_vals.append(50.0 * np.log10(100.0 / np.sqrt(1.0 + mse_s)))
        sim_arr = np.array(sim_f2_vals, dtype=float)
        bootstrap_info = {
            "mode": "EXPLORATORY_PARAMETRIC_ONLY",
            "n_boot": n_boot,
            "boot_mean_f2": float(np.mean(sim_arr)),
            "boot_median_f2": float(np.median(sim_arr)),
            "boot_ci5_lower": float(np.percentile(sim_arr, 5.0)),
            "boot_pass": False,
            "note": (
                "CẢNH BÁO PHÁP QUY: Do chỉ có dữ liệu tóm tắt (Mean/CV/n) mà không có hồ sơ hòa tan của từng viên thuốc (individual tablet profiles), "
                "không thể thực hiện Bootstrap f2 phi tham số theo hướng dẫn EMA. Khoảng giá trị trên chỉ là mô phỏng tham số thăm dò (giả định tương quan AR(1) ρ=0.85) "
                "và KHÔNG ĐƯỢC DÙNG để kết luận tương đồng pháp quy."
            ),
        }

    # Tổng hợp kết luận pháp quy
    if rapid_85_in_15min and units_ok:
        status_code = "PASS_RAPID_DISSOLUTION"
        status_label = "ĐẠT TƯƠNG ĐỒNG HÒA TAN (Hòa tan rất nhanh ≥ 85% trong ≤ 15 phút)"
    elif not pts_ok or not units_ok:
        status_code = "NOT_ASSESSABLE"
        status_label = "KHÔNG ĐỦ ĐIỀU KIỆN ĐÁNH GIÁ CHÍNH THỨC (NOT ASSESSABLE — Thiếu mốc thời gian hoặc n < 12)"
    elif not cv_ok:
        if is_ema and bootstrap_info and bootstrap_info["mode"] == "EMPIRICAL_EXPECTED_F2_BOOTSTRAP":
            if bootstrap_info["boot_pass"]:
                status_code = "PASS_EMA_BOOTSTRAP"
                status_label = "ĐẠT TƯƠNG ĐỒNG THEO BOOTSTRAP f2 CỦA EMA (Cận dưới 90% CI ≥ 50)"
            else:
                status_code = "FAIL_EMA_BOOTSTRAP"
                status_label = "KHÔNG ĐẠT TƯƠNG ĐỒNG THEO BOOTSTRAP f2 CỦA EMA (Cận dưới 90% CI < 50)"
        else:
            status_code = "NOT_ASSESSABLE_HIGH_CV"
            status_label = (
                "KHÔNG ĐỦ ĐIỀU KIỆN DÙNG f2 TRUYỀN THỐNG (CV% vượt ngưỡng; cần dữ liệu từng viên để chạy Bootstrap f2)"
            )
    else:
        if is_ema:
            if f2_pass_num:
                status_code = "PASS"
                status_label = "ĐẠT TƯƠNG ĐỒNG HÒA TAN IN VITRO THEO EMA (f2 ≥ 50)"
            else:
                status_code = "FAIL"
                status_label = "KHÔNG ĐẠT TƯƠNG ĐỒNG HÒA TAN IN VITRO THEO EMA (f2 < 50)"
        else:
            if f2_pass_num and f1_pass_num:
                status_code = "PASS"
                status_label = "ĐẠT TƯƠNG ĐỒNG HÒA TAN IN VITRO THEO US FDA (f2 ≥ 50 và f1 ≤ 15)"
            elif f2_pass_num and not f1_pass_num:
                status_code = "WARNING_F1"
                status_label = "ĐẠT f2 ≥ 50 NHƯNG f1 > 15 (Cần lưu ý độ lệch trung bình theo US FDA)"
            else:
                status_code = "FAIL"
                status_label = "KHÔNG ĐẠT TƯƠNG ĐỒNG HÒA TAN IN VITRO THEO US FDA (f2 < 50)"

    return {
        "f1": f1_val,
        "f2": f2_val,
        "n_points_used": int(n_pts),
        "rapid_85_in_15min": rapid_85_in_15min,
        "regulatory_mode": regulatory_mode,
        "status_code": status_code,
        "status_label": status_label,
        "criteria_checks": criteria_checks,
        "criteria_df": pd.DataFrame(criteria_checks),
        "violations": violations,
        "comparison_df": df_pos,
        "bootstrap_info": bootstrap_info,
    }


# ==============================================================================
# BƯỚC 3: KHỚP MÔ HÌNH ĐỘNG HỌC HÒA TAN (WEIBULL, HILL, WAGNER, KP, HIGUCHI, MAK-BAN)
# ==============================================================================

VBE_DISSOLUTION_MODELS: List[str] = [
    "Weibull",
    "Hill",
    "Wagner",
    "Korsmeyer-Peppas",
    "Higuchi",
    "Makoid-Banakar",
]


def normalize_vbe_model_name(name_str: str) -> str:
    """Chuẩn hóa tên mô hình hòa tan về 1 trong 6 tên chuẩn của VBE."""
    s = str(name_str).strip().lower()
    if "hill" in s:
        return "Hill"
    if "wagner" in s or "first" in s:
        return "Wagner"
    if "korsmeyer" in s or "peppas" in s or s == "kp":
        return "Korsmeyer-Peppas"
    if "higuchi" in s:
        return "Higuchi"
    if "makoid" in s or "banakar" in s or s == "mb":
        return "Makoid-Banakar"
    return "Weibull"


def eval_vbe_weibull(t: np.ndarray, dmax: float, tau: float, beta: float, tlag: float = 0.0) -> np.ndarray:
    """
    Hàm động học hòa tan Weibull chuẩn:
    D(t) = Dmax * {1 - exp[-((t - tlag) / tau)^beta]} cho t > tlag, và D(t) = 0 khi t <= tlag.
    """
    t_arr = np.asarray(t, dtype=float)
    dt = np.maximum(t_arr - float(tlag), 0.0)
    tau_safe = max(float(tau), 1e-5)
    beta_safe = max(float(beta), 0.05)
    val = float(dmax) * (1.0 - np.exp(-((dt / tau_safe) ** beta_safe)))
    val[t_arr <= float(tlag)] = 0.0
    return np.clip(val, 0.0, 105.0)


def eval_vbe_hill(t: np.ndarray, dmax: float, t50: float, h: float, tlag: float = 0.0) -> np.ndarray:
    """
    Hàm động học hòa tan Hill (Sigmoid Emax):
    D(t) = Dmax * (t - tlag)^h / (t50^h + (t - tlag)^h) cho t > tlag, và D(t) = 0 khi t <= tlag.
    """
    t_arr = np.asarray(t, dtype=float)
    dt = np.maximum(t_arr - float(tlag), 0.0)
    t50_safe = max(float(t50), 1e-5)
    h_safe = max(float(h), 0.05)
    num = dt ** h_safe
    den = (t50_safe ** h_safe) + num
    val = float(dmax) * (num / np.maximum(den, 1e-12))
    val[t_arr <= float(tlag)] = 0.0
    return np.clip(val, 0.0, 105.0)


def eval_vbe_wagner(t: np.ndarray, dmax: float, kd: float, tlag: float = 0.0) -> np.ndarray:
    """
    Hàm động học hòa tan Wagner (Bậc 1):
    D(t) = Dmax * [1 - exp(-kd * (t - tlag))] cho t > tlag, và D(t) = 0 khi t <= tlag.
    """
    t_arr = np.asarray(t, dtype=float)
    dt = np.maximum(t_arr - float(tlag), 0.0)
    kd_safe = max(float(kd), 1e-6)
    val = float(dmax) * (1.0 - np.exp(-kd_safe * dt))
    val[t_arr <= float(tlag)] = 0.0
    return np.clip(val, 0.0, 105.0)


def eval_vbe_korsmeyer_peppas(t: np.ndarray, k_kp: float, n_exp: float, dmax: float = 100.0, tlag: float = 0.0) -> np.ndarray:
    """
    Hàm động học hòa tan Korsmeyer-Peppas:
    D(t) = min(k_kp * (t - tlag)^n_exp, Dmax) cho t > tlag, và D(t) = 0 khi t <= tlag.
    """
    t_arr = np.asarray(t, dtype=float)
    dt = np.maximum(t_arr - float(tlag), 0.0)
    k_safe = max(float(k_kp), 1e-6)
    n_safe = max(float(n_exp), 0.02)
    dmax_safe = float(np.clip(dmax, 10.0, 105.0))
    val = np.minimum(k_safe * (dt ** n_safe), dmax_safe)
    val[t_arr <= float(tlag)] = 0.0
    return np.clip(val, 0.0, 105.0)


def eval_vbe_higuchi(t: np.ndarray, k_h: float, dmax: float = 100.0, tlag: float = 0.0) -> np.ndarray:
    """
    Hàm động học hòa tan Higuchi (Khuếch tán nền ma trận):
    D(t) = min(k_h * sqrt(t - tlag), Dmax) cho t > tlag, và D(t) = 0 khi t <= tlag.
    """
    t_arr = np.asarray(t, dtype=float)
    dt = np.maximum(t_arr - float(tlag), 0.0)
    k_safe = max(float(k_h), 1e-6)
    dmax_safe = float(np.clip(dmax, 10.0, 105.0))
    val = np.minimum(k_safe * np.sqrt(dt), dmax_safe)
    val[t_arr <= float(tlag)] = 0.0
    return np.clip(val, 0.0, 105.0)


def eval_vbe_makoid_banakar(
    t: np.ndarray,
    k_mb: float,
    n_exp: float,
    c_decay: float,
    dmax: float = 100.0,
    tlag: float = 0.0,
    enforce_monotonic: bool = True,
) -> np.ndarray:
    """
    Hàm động học hòa tan Makoid-Banakar:
    D(t) = min(k_mb * (t_eff)^n_exp * exp(-c_decay * t_eff), Dmax).
    Khi enforce_monotonic=True: bảo toàn tính đơn điệu không giảm sau đỉnh turnover t_peak = n / c_decay,
    tránh hiện tượng tốc độ hấp thu âm trong giải chập / tích chập dược động học.
    """
    t_arr = np.asarray(t, dtype=float)
    dt = np.maximum(t_arr - float(tlag), 0.0)
    k_safe = max(float(k_mb), 1e-6)
    n_safe = max(float(n_exp), 0.02)
    c_safe = max(float(c_decay), 0.0)
    dmax_safe = float(np.clip(dmax, 10.0, 105.0))

    if enforce_monotonic and c_safe > 1e-9:
        t_peak = n_safe / c_safe
        dt_eff = np.minimum(dt, t_peak)
    else:
        dt_eff = dt

    val = np.minimum(k_safe * (dt_eff ** n_safe) * np.exp(-c_safe * dt_eff), dmax_safe)
    val[t_arr <= float(tlag)] = 0.0
    return np.clip(val, 0.0, 105.0)


def evaluate_vbe_dissolution_profile(model_dict: Dict[str, Any], t_query: np.ndarray) -> np.ndarray:
    """Đánh giá hàm hòa tan cho bất kỳ mô hình nào trong 6 mô hình tại mảng thời gian t_query (h)."""
    m_type = str(model_dict.get("model_type", "Weibull")).strip().lower()
    p = model_dict.get("params", {})
    dmax = float(p.get("Dmax", p.get("fmax", 100.0)))
    tlag = float(p.get("tlag", 0.0))

    if "hill" in m_type:
        t50 = float(p.get("t50", 4.0))
        h = float(p.get("h", p.get("gamma", 1.5)))
        return eval_vbe_hill(t_query, dmax=dmax, t50=t50, h=h, tlag=tlag)

    if "wagner" in m_type or "first" in m_type:
        kd = float(p.get("kd", 0.35))
        return eval_vbe_wagner(t_query, dmax=dmax, kd=kd, tlag=tlag)

    if "korsmeyer" in m_type or "peppas" in m_type or m_type == "kp":
        k_kp = float(p.get("k_kp", 35.0))
        n_exp = float(p.get("n_exp", p.get("n", 0.5)))
        return eval_vbe_korsmeyer_peppas(t_query, k_kp=k_kp, n_exp=n_exp, dmax=dmax, tlag=tlag)

    if "higuchi" in m_type:
        k_h = float(p.get("k_h", 35.0))
        return eval_vbe_higuchi(t_query, k_h=k_h, dmax=dmax, tlag=tlag)

    if "makoid" in m_type or "banakar" in m_type or m_type == "mb":
        k_mb = float(p.get("k_mb", 40.0))
        n_exp = float(p.get("n_exp", p.get("n", 0.6)))
        c_decay = float(p.get("c_decay", p.get("c", 0.05)))
        return eval_vbe_makoid_banakar(t_query, k_mb=k_mb, n_exp=n_exp, c_decay=c_decay, dmax=dmax, tlag=tlag, enforce_monotonic=True)

    # Mặc định: Weibull (hỗ trợ cả quy ước tau và alpha = tau^beta)
    beta = max(float(p.get("beta", 1.2)), 0.05)
    if "tau" in p:
        tau = float(p["tau"])
    elif "alpha" in p:
        tau = float(max(float(p["alpha"]), 1e-6) ** (1.0 / beta))
    else:
        tau = 4.0
    return eval_vbe_weibull(t_query, dmax=dmax, tau=tau, beta=beta, tlag=tlag)


def _fit_single_product_dissolution(
    t_h: np.ndarray,
    mean_pct: np.ndarray,
    sd_pct: np.ndarray,
    n_units: np.ndarray,
    allow_lag_time: bool = False,
    weighting_mode: str = "Uniform (OLS)",
) -> Dict[str, Any]:
    """Khớp độc lập toàn bộ 6 mô hình hòa tan cho một sản phẩm (R hoặc T) với chẩn đoán thống kê đầy đủ."""
    t = np.asarray(t_h, dtype=float)
    y = np.asarray(mean_pct, dtype=float)
    sd = np.asarray(sd_pct, dtype=float)
    n_u = np.maximum(np.asarray(n_units, dtype=float), 1.0)
    n_obs = len(t)

    # Tính trọng số ổn định (tránh chia cho 0 tại t=0 hoặc khi SD rất nhỏ)
    if "sd" in weighting_mode.lower() or "cv" in weighting_mode.lower() or "se" in weighting_mode.lower():
        se = sd / np.sqrt(n_u)
        pos_se = se[se > 0.05]
        floor_se = float(np.percentile(pos_se, 15)) if len(pos_se) > 0 else 0.5
        se_stabilized = np.maximum(se, max(floor_se, 0.25))
        weights_sqrt = 1.0 / se_stabilized
        weights_sqrt = weights_sqrt / np.mean(weights_sqrt)
    else:
        weights_sqrt = np.ones_like(y)

    t_max = max(float(np.max(t)), 12.0)
    t_smooth = np.linspace(0.0, t_max, 250)
    max_y = float(np.clip(np.max(y), 50.0, 102.0))
    tlag_ub = min(t_max * 0.25, 2.5)

    models_res: Dict[str, Dict[str, Any]] = {}

    for m_type in VBE_DISSOLUTION_MODELS:
        if m_type == "Weibull":
            p_names = ["Dmax", "tau", "beta", "tlag"] if allow_lag_time else ["Dmax", "tau", "beta"]
            x0 = [max_y, max(t_max * 0.28, 0.5), 1.15, 0.0] if allow_lag_time else [max_y, max(t_max * 0.28, 0.5), 1.15]
            lb = [20.0, 0.01, 0.15, 0.0] if allow_lag_time else [20.0, 0.01, 0.15]
            ub = [105.0, 240.0, 6.0, tlag_ub] if allow_lag_time else [105.0, 240.0, 6.0]

            def _res_fn_w(p_vec: np.ndarray) -> np.ndarray:
                tl = float(p_vec[3]) if allow_lag_time else 0.0
                pred = eval_vbe_weibull(t, dmax=p_vec[0], tau=p_vec[1], beta=p_vec[2], tlag=tl)
                return weights_sqrt * (pred - y)

            _res_fn = _res_fn_w

        elif m_type == "Hill":
            p_names = ["Dmax", "t50", "h", "tlag"] if allow_lag_time else ["Dmax", "t50", "h"]
            x0 = [max_y, max(t_max * 0.25, 0.5), 1.4, 0.0] if allow_lag_time else [max_y, max(t_max * 0.25, 0.5), 1.4]
            lb = [20.0, 0.01, 0.15, 0.0] if allow_lag_time else [20.0, 0.01, 0.15]
            ub = [105.0, 240.0, 8.0, tlag_ub] if allow_lag_time else [105.0, 240.0, 8.0]

            def _res_fn_h(p_vec: np.ndarray) -> np.ndarray:
                tl = float(p_vec[3]) if allow_lag_time else 0.0
                pred = eval_vbe_hill(t, dmax=p_vec[0], t50=p_vec[1], h=p_vec[2], tlag=tl)
                return weights_sqrt * (pred - y)

            _res_fn = _res_fn_h

        elif m_type == "Wagner":
            p_names = ["Dmax", "kd", "tlag"] if allow_lag_time else ["Dmax", "kd"]
            kd_init = float(np.clip(np.log(2.0) / max(t_max * 0.25, 0.1), 0.01, 5.0))
            x0 = [max_y, kd_init, 0.0] if allow_lag_time else [max_y, kd_init]
            lb = [20.0, 1e-4, 0.0] if allow_lag_time else [20.0, 1e-4]
            ub = [105.0, 50.0, tlag_ub] if allow_lag_time else [105.0, 50.0]

            def _res_fn_wag(p_vec: np.ndarray) -> np.ndarray:
                tl = float(p_vec[2]) if allow_lag_time else 0.0
                pred = eval_vbe_wagner(t, dmax=p_vec[0], kd=p_vec[1], tlag=tl)
                return weights_sqrt * (pred - y)

            _res_fn = _res_fn_wag

        elif m_type == "Korsmeyer-Peppas":
            p_names = ["k_kp", "n_exp", "Dmax", "tlag"] if allow_lag_time else ["k_kp", "n_exp", "Dmax"]
            k_init = float(np.clip(max_y / (max(t_max * 0.25, 0.2) ** 0.55), 5.0, 150.0))
            x0 = [k_init, 0.55, max_y, 0.0] if allow_lag_time else [k_init, 0.55, max_y]
            lb = [0.01, 0.05, 20.0, 0.0] if allow_lag_time else [0.01, 0.05, 20.0]
            ub = [500.0, 2.5, 105.0, tlag_ub] if allow_lag_time else [500.0, 2.5, 105.0]

            def _res_fn_kp(p_vec: np.ndarray) -> np.ndarray:
                tl = float(p_vec[3]) if allow_lag_time else 0.0
                pred = eval_vbe_korsmeyer_peppas(t, k_kp=p_vec[0], n_exp=p_vec[1], dmax=p_vec[2], tlag=tl)
                return weights_sqrt * (pred - y)

            _res_fn = _res_fn_kp

        elif m_type == "Higuchi":
            p_names = ["k_h", "Dmax", "tlag"] if allow_lag_time else ["k_h", "Dmax"]
            kh_init = float(np.clip(max_y / np.sqrt(max(t_max * 0.25, 0.2)), 5.0, 150.0))
            x0 = [kh_init, max_y, 0.0] if allow_lag_time else [kh_init, max_y]
            lb = [0.01, 20.0, 0.0] if allow_lag_time else [0.01, 20.0]
            ub = [500.0, 105.0, tlag_ub] if allow_lag_time else [500.0, 105.0]

            def _res_fn_hig(p_vec: np.ndarray) -> np.ndarray:
                tl = float(p_vec[2]) if allow_lag_time else 0.0
                pred = eval_vbe_higuchi(t, k_h=p_vec[0], dmax=p_vec[1], tlag=tl)
                return weights_sqrt * (pred - y)

            _res_fn = _res_fn_hig

        else:  # Makoid-Banakar
            p_names = ["k_mb", "n_exp", "c_decay", "Dmax", "tlag"] if allow_lag_time else ["k_mb", "n_exp", "c_decay", "Dmax"]
            k_init = float(np.clip(max_y / (max(t_max * 0.25, 0.2) ** 0.6), 5.0, 150.0))
            x0 = [k_init, 0.60, 0.02, max_y, 0.0] if allow_lag_time else [k_init, 0.60, 0.02, max_y]
            lb = [0.01, 0.05, 0.0, 20.0, 0.0] if allow_lag_time else [0.01, 0.05, 0.0, 20.0]
            ub = [500.0, 3.0, 5.0, 105.0, tlag_ub] if allow_lag_time else [500.0, 3.0, 5.0, 105.0]

            def _res_fn_mb(p_vec: np.ndarray) -> np.ndarray:
                tl = float(p_vec[4]) if allow_lag_time else 0.0
                pred = eval_vbe_makoid_banakar(t, k_mb=p_vec[0], n_exp=p_vec[1], c_decay=p_vec[2], dmax=p_vec[3], tlag=tl, enforce_monotonic=True)
                return weights_sqrt * (pred - y)

            _res_fn = _res_fn_mb

        n_params = len(p_names)
        ident_warnings: List[str] = []
        try:
            opt = least_squares(_res_fn, x0=x0, bounds=(lb, ub), max_nfev=5000)
            p_opt = opt.x
            converged = bool(opt.success)
            dof = max(n_obs - n_params, 1)
            wss = float(np.sum(opt.fun ** 2))
            s2 = wss / dof
            try:
                jtj_inv = np.linalg.pinv(opt.jac.T @ opt.jac)
                p_se = np.sqrt(np.maximum(np.diag(jtj_inv) * s2, 0.0))
            except Exception:
                p_se = np.full(len(p_opt), np.nan)
        except Exception as exc:
            p_opt = np.array(x0, dtype=float)
            p_se = np.full(len(x0), np.nan)
            converged = False
            ident_warnings.append(f"Tối ưu hóa không hội tụ hoàn toàn: {exc}")

        params_dict = {k: float(v) for k, v in zip(p_names, p_opt)}
        if not allow_lag_time:
            params_dict["tlag"] = 0.0
        se_dict = {k: float(s) for k, s in zip(p_names, p_se)}

        # Thêm alias alpha cho Weibull để tương thích ngược
        if m_type == "Weibull":
            params_dict["alpha"] = float(params_dict["tau"] ** params_dict["beta"])

        # Kiểm tra chạm biên tham số
        for k, val, low_b, up_b in zip(p_names, p_opt, lb, ub):
            if abs(val - low_b) < 1e-3 or abs(val - up_b) < 1e-3:
                ident_warnings.append(f"Tham số {k} ({val:.3f}) chạm biên ràng buộc vật lý [{low_b}, {up_b}].")

        m_info_tmp = {"model_type": m_type, "params": params_dict}
        y_pred = evaluate_vbe_dissolution_profile(m_info_tmp, t)
        y_smooth = evaluate_vbe_dissolution_profile(m_info_tmp, t_smooth)
        raw_res = y - y_pred
        w_res = weights_sqrt * raw_res

        ssr = float(np.sum(raw_res ** 2))
        wss_val = float(np.sum(w_res ** 2))
        rmse = float(np.sqrt(np.mean(raw_res ** 2)))
        sst = float(np.sum((y - np.mean(y)) ** 2))
        r2 = float(1.0 - ssr / max(sst, 1e-12))
        r2_adj = float(1.0 - (1.0 - r2) * (n_obs - 1.0) / max(n_obs - n_params - 1.0, 1.0)) if n_obs > n_params + 1 else r2

        wss_safe = max(wss_val, 1e-24)
        aic = float(n_obs * np.log(wss_safe / max(n_obs, 1)) + 2.0 * n_params)
        if n_obs > n_params + 1:
            aicc = float(aic + (2.0 * n_params * (n_params + 1.0)) / (n_obs - n_params - 1.0))
        else:
            aicc = aic
        bic = float(n_obs * np.log(wss_safe / max(n_obs, 1)) + n_params * np.log(max(n_obs, 1)))

        if m_type == "Weibull":
            eq_str = (
                f"D(t) = {params_dict['Dmax']:.2f} · [1 - exp(-((t - {params_dict['tlag']:.2f}) / {params_dict['tau']:.3f})^{params_dict['beta']:.3f})]"
            )
        elif m_type == "Hill":
            eq_str = (
                f"D(t) = {params_dict['Dmax']:.2f} · (t - {params_dict['tlag']:.2f})^{params_dict['h']:.3f} / "
                f"({params_dict['t50']:.3f}^{params_dict['h']:.3f} + (t - {params_dict['tlag']:.2f})^{params_dict['h']:.3f})"
            )
        elif m_type == "Wagner":
            eq_str = (
                f"D(t) = {params_dict['Dmax']:.2f} · [1 - exp(-{params_dict['kd']:.4f} · (t - {params_dict['tlag']:.2f}))]"
            )
        elif m_type == "Korsmeyer-Peppas":
            eq_str = (
                f"D(t) = min({params_dict['k_kp']:.3f} · (t - {params_dict['tlag']:.2f})^{params_dict['n_exp']:.3f}, {params_dict['Dmax']:.2f})"
            )
        elif m_type == "Higuchi":
            eq_str = (
                f"D(t) = min({params_dict['k_h']:.3f} · √(t - {params_dict['tlag']:.2f}), {params_dict['Dmax']:.2f})"
            )
        else:  # Makoid-Banakar
            eq_str = (
                f"D(t) = min({params_dict['k_mb']:.3f} · (t - {params_dict['tlag']:.2f})^{params_dict['n_exp']:.3f} · exp(-{params_dict['c_decay']:.4f}·(t - {params_dict['tlag']:.2f})), {params_dict['Dmax']:.2f})"
            )

        models_res[m_type] = {
            "model_type": m_type,
            "model_name": m_type,
            "params": params_dict,
            "param_se": se_dict,
            "n_params": n_params,
            "converged": converged,
            "warnings": ident_warnings,
            "RMSE": rmse,
            "WSS": wss_val,
            "SSR": ssr,
            "R2": r2,
            "R2_adj": r2_adj,
            "AIC": aic,
            "AICc": aicc,
            "BIC": bic,
            "equation_str": eq_str,
            "t_obs": t,
            "y_obs": y,
            "y_pred": y_pred,
            "raw_residuals": raw_res,
            "weighted_residuals": w_res,
            "t_smooth": t_smooth,
            "y_smooth": y_smooth,
        }

    converged_models = [m for m, o in models_res.items() if o.get("converged", False)]
    candidate_pool = converged_models if len(converged_models) > 0 else list(models_res.keys())
    recommended = min(candidate_pool, key=lambda m: models_res[m]["AICc"])
    return {
        "models": models_res,
        "recommended_model": recommended,
    }


def _format_model_key_param_str(m_name: str, p: Dict[str, float], se: Dict[str, float]) -> str:
    """Định dạng chuỗi tham số động học hòa tan chính kèm SE cho bảng chẩn đoán."""
    if m_name == "Weibull":
        return f"τ = {p['tau']:.3f} ± {se.get('tau', np.nan):.3f} h, β = {p['beta']:.3f} ± {se.get('beta', np.nan):.3f}"
    if m_name == "Hill":
        return f"t50 = {p['t50']:.3f} ± {se.get('t50', np.nan):.3f} h, h = {p['h']:.3f} ± {se.get('h', np.nan):.3f}"
    if m_name == "Wagner":
        return f"kd = {p['kd']:.4f} ± {se.get('kd', np.nan):.4f} h⁻¹"
    if m_name == "Korsmeyer-Peppas":
        return f"k_kp = {p['k_kp']:.3f} ± {se.get('k_kp', np.nan):.3f}, n = {p['n_exp']:.3f} ± {se.get('n_exp', np.nan):.3f}"
    if m_name == "Higuchi":
        return f"k_h = {p['k_h']:.3f} ± {se.get('k_h', np.nan):.3f} %·h^(-0.5)"
    if m_name == "Makoid-Banakar":
        return f"k_mb = {p['k_mb']:.3f}, n = {p['n_exp']:.3f}, c = {p['c_decay']:.4f} h⁻¹"
    return ", ".join(f"{k}={v:.3f}" for k, v in p.items() if k not in ["Dmax", "tlag"])


def fit_vbe_dissolution_models(
    df_clean: pd.DataFrame,
    allow_lag_time: bool = False,
    weighting_mode: str = "Uniform (OLS)",
) -> Dict[str, Any]:
    """
    Khớp độc lập 6 mô hình hòa tan (Weibull, Hill, Wagner, Korsmeyer-Peppas, Higuchi, Makoid-Banakar)
    cho cả Thuốc Đối chiếu (R) và Thuốc Thử (T), tạo bảng tổng hợp chẩn đoán và đề xuất mô hình tối ưu theo AICc.
    """
    t_h = df_clean["Time_h"].to_numpy(dtype=float)
    r_fit = _fit_single_product_dissolution(
        t_h=t_h,
        mean_pct=df_clean["R Mean (%)"].to_numpy(dtype=float),
        sd_pct=df_clean["R SD (%)"].to_numpy(dtype=float),
        n_units=df_clean["R n"].to_numpy(dtype=float),
        allow_lag_time=allow_lag_time,
        weighting_mode=weighting_mode,
    )
    t_fit = _fit_single_product_dissolution(
        t_h=t_h,
        mean_pct=df_clean["T Mean (%)"].to_numpy(dtype=float),
        sd_pct=df_clean["T SD (%)"].to_numpy(dtype=float),
        n_units=df_clean["T n"].to_numpy(dtype=float),
        allow_lag_time=allow_lag_time,
        weighting_mode=weighting_mode,
    )

    diag_rows = []
    for prod_label, fit_suite in [("Reference (R)", r_fit), ("Test (T)", t_fit)]:
        rec_m = fit_suite["recommended_model"]
        for m_name, m_obj in fit_suite["models"].items():
            p = m_obj["params"]
            se = m_obj["param_se"]
            diag_rows.append(
                {
                    "Sản phẩm": prod_label,
                    "Mô hình Hòa tan": m_name,
                    "Dmax (%) ± SE": f"{p['Dmax']:.2f} ± {se.get('Dmax', np.nan):.2f}" if "Dmax" in p else "—",
                    "Tham số Động học chính": _format_model_key_param_str(m_name, p, se),
                    "tlag (h)": round(p.get("tlag", 0.0), 3),
                    "RMSE (%)": round(m_obj["RMSE"], 4),
                    "R²": round(m_obj["R2"], 5),
                    "R²_adj": round(m_obj["R2_adj"], 5),
                    "AIC": round(m_obj["AIC"], 2),
                    "AICc": round(m_obj["AICc"], 2),
                    "BIC": round(m_obj["BIC"], 2),
                    "Hội tụ": "Hội tụ (OK)" if m_obj["converged"] else "Cảnh báo",
                    "Đề xuất (AICc)": "★ Khuyên dùng" if m_name == rec_m else "",
                }
            )

    return {
        "R": r_fit,
        "T": t_fit,
        "recommended_R": r_fit["recommended_model"],
        "recommended_T": t_fit["recommended_model"],
        "diagnostics_df": pd.DataFrame(diag_rows),
    }


# ==============================================================================
# BƯỚC 4: THIẾT KẾ NGHIÊN CỨU VBE & SINH LỊCH PHÂN BỔ NGẪU NHIÊN
# ==============================================================================

def get_design_sequences(study_design: str) -> Tuple[List[str], int]:
    """Trả về danh sách trình tự (sequences) và số giai đoạn (periods) cho thiết kế nghiên cứu."""
    des = str(study_design)
    if "Parallel" in des:
        return ["T", "R"], 1
    if "4-Period" in des or "TRTR" in des:
        return ["TRTR", "RTRT"], 4
    if "3-Period" in des or "TRR" in des:
        return ["TRR", "RTR", "RRT"], 3
    return ["TR", "RT"], 2


def generate_study_design_schedule(
    n_subjects: int,
    study_design: str = "2x2 Crossover (TR / RT)",
    allocation_ratio_str: str = "1:1",
    seed: int = 12345,
) -> Dict[str, Any]:
    """
    Sinh bảng phân bổ ngẫu nhiên người tình nguyện vào các trình tự (Sequences) và giai đoạn (Periods).
    Đảm bảo thiết kế song song (Parallel) dùng các cá thể khác nhau cho T và R,
    và thiết kế chéo / lặp lại giữ nguyên mã định danh cá thể qua các giai đoạn.
    """
    sequences, n_periods = get_design_sequences(study_design)
    n_seq = len(sequences)
    n_sub = max(int(n_subjects), n_seq * 2)

    # Phân tích tỷ lệ phân bổ
    try:
        parts = [float(x.strip()) for x in str(allocation_ratio_str).split(":") if x.strip()]
        if len(parts) != n_seq or any(p <= 0 for p in parts):
            weights = np.ones(n_seq) / n_seq
        else:
            weights = np.array(parts, dtype=float) / np.sum(parts)
    except Exception:
        weights = np.ones(n_seq) / n_seq

    counts = np.floor(n_sub * weights).astype(int)
    counts = np.maximum(counts, 1)
    rem = n_sub - int(np.sum(counts))
    for i in range(abs(rem)):
        if rem > 0:
            counts[i % n_seq] += 1
        elif counts[i % n_seq] > 1:
            counts[i % n_seq] -= 1

    seq_Pool: List[str] = []
    for seq_label, cnt in zip(sequences, counts):
        seq_Pool.extend([seq_label] * int(cnt))

    rng = np.random.default_rng(seed)
    rng.shuffle(seq_Pool)

    schedule_rows = []
    for s_idx, seq_str in enumerate(seq_Pool, start=1):
        subj_id = f"{s_idx:03d}"
        for p_idx, trt_char in enumerate(seq_str, start=1):
            schedule_rows.append(
                {
                    "Subject": subj_id,
                    "Sequence": seq_str,
                    "Period": int(p_idx),
                    "Treatment": trt_char,
                }
            )

    return {
        "study_design": study_design,
        "sequences": sequences,
        "n_periods": n_periods,
        "n_subjects": len(seq_Pool),
        "sequence_counts": {seq: int(cnt) for seq, cnt in zip(sequences, counts)},
        "schedule_df": pd.DataFrame(schedule_rows),
    }


# ==============================================================================
# BƯỚC 5: SINH HỒ SƠ HÒA TAN CÁ THỂ & MÔ PHỎNG C_PLASMA(t) QUA LEVEL A IVIVC
# ==============================================================================

def check_ivivc_applicability(
    locked_ivivc: Optional[Dict[str, Any]],
    locked_uir_model: Optional[Dict[str, Any]],
    val_internal: Optional[Dict[str, Any]],
    val_external: Optional[Dict[str, Any]],
    r_model_info: Dict[str, Any],
    t_model_info: Dict[str, Any],
    washout_days: float = 7.0,
) -> Dict[str, Any]:
    """
    Kiểm tra tính khả dụng và miền áp dụng của mô hình Level A IVIVC trước khi chạy mô phỏng VBE.
    """
    errors: List[str] = []
    warnings: List[str] = []

    if locked_ivivc is None:
        errors.append("Chưa có mô hình Tương quan IVIVC Mức A (Level A IVIVC) được khóa từ Tab 4.")
    if locked_uir_model is None:
        errors.append("Chưa có mô hình Tham chiếu Hệ thống / Đáp ứng xung đơn vị (UIR) được khóa từ Tab 1.")

    val_status = "UNVALIDATED"
    if val_internal is not None:
        if val_internal.get("overall_pass", False):
            val_status = "INTERNAL_VALIDATED"
        else:
            warnings.append("Mô hình Level A IVIVC chưa đạt đầy đủ tiêu chuẩn Thẩm định Nội (%PE) tại Tab 5.")
    else:
        warnings.append("Trạng thái Thẩm định Nội của mô hình IVIVC chưa được thực thi tại Tab 5.")

    if (val_status == "INTERNAL_VALIDATED" and val_external is not None
            and val_external.get("status_code") == "PASS"):
        val_status = "INTERNAL_AND_EXTERNAL_VALIDATED"

    # Kiểm tra nguy cơ ngoại suy ngoài miền hiệu chuẩn IVIVC
    if locked_ivivc is not None:
        r_dmax = float(r_model_info.get("params", {}).get("Dmax", 100.0))
        t_dmax = float(t_model_info.get("params", {}).get("Dmax", 100.0))
        if r_dmax < 65.0 or t_dmax < 65.0:
            warnings.append(
                f"Độ hòa tan cực đại ước lượng (Dmax: R={r_dmax:.1f}%, T={t_dmax:.1f}%) thấp hơn đáng kể so với miền hiệu chuẩn chuẩn [0% - 99%]."
            )

    # Kiểm tra thời gian rửa thuốc (Washout adequacy >= 5 * t1/2)
    t_half_iv = 4.0
    if locked_uir_model is not None:
        pk_p = locked_uir_model.get("pk_params", {})
        lz_iv = float(pk_p.get("lambda_z", pk_p.get("beta", pk_p.get("k10", 0.18))))
        t_half_iv = float(np.log(2.0) / max(lz_iv, 1e-3))

    washout_h = float(washout_days) * 24.0
    min_washout_h = 5.0 * t_half_iv
    carryover_warning = None
    if washout_h < min_washout_h:
        carryover_warning = (
            f"CẢNH BÁO RỬA THUỐC (CARRYOVER RISK): Thời gian nghỉ giữa hai giai đoạn ({washout_days:.1f} ngày = {washout_h:.1f} h) "
            f"ngắn hơn 5 lần thời gian bán thải cuối (5 × t1/2 = {min_washout_h:.1f} h). Có nguy cơ tồn dư thuốc sang giai đoạn sau!"
        )
        warnings.append(carryover_warning)

    return {
        "is_applicable": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
        "validation_status": val_status,
        "t_half_systemic_h": t_half_iv,
        "min_washout_recommended_h": min_washout_h,
        "carryover_warning": carryover_warning,
    }


def generate_individual_dissolution_params(
    base_model_info: Dict[str, Any],
    mean_cv_pct: float,
    diss_cv_multiplier: float,
    rng: np.random.Generator,
) -> Dict[str, Any]:
    """
    Sinh bộ tham số đường cong hòa tan mượt và nhất quán theo thời gian cho từng đơn vị liều dùng (dosage unit),
    áp dụng đúng mức độ biến thiên hòa tan CV (%) thực nghiệm cho bất kỳ mô hình nào trong 6 mô hình hòa tan.

    Đảm bảo các nguyên lý toán học và dược động học:
    1. Zero-CV Identity: Khi mean_cv_pct * diss_cv_multiplier == 0, trả về chính xác tham số gốc (zero drift).
    2. Điểm tựa chiều thứ nguyên (Dimensional Pivot) cho các mô hình hàm mũ (Korsmeyer-Peppas, Makoid-Banakar):
       Nhiễu loạn thời gian hòa tan đặc trưng t_char và số mũ n, sau đó tái cấu trúc k_kp / k_mb quanh mốc 65% Dmax,
       tránh hiện tượng nổ phương sai ở các thời điểm muộn.
    3. Bảo toàn tính đơn điệu và đỉnh hòa tan cho Makoid-Banakar:
       Đồng chuẩn hóa c_decay = n / t_peak để các viên thuốc mô phỏng không bị suy giảm nồng độ hòa tan ở pha sau (dD/dt >= 0).
    4. Đối với Wagner: biến thiên k_d theo nghịch đảo (-z1) để tính nhất quán với quy ước thời gian (z1 > 0 nghĩa là hòa tan chậm hơn).
    5. Đối với Higuchi: biến thiên k_h theo -z1 bảo toàn phương sai CV[D(t)] == CV_eff trước ngưỡng bão hòa Dmax.
    """
    m_type_raw = str(base_model_info.get("model_type", "Weibull")).strip()
    m_key = m_type_raw.lower()
    p_base = dict(base_model_info.get("params", {}))

    eff_cv = max(float(mean_cv_pct) * float(diss_cv_multiplier), 0.0)
    if eff_cv <= 1e-6:
        return {"model_type": m_type_raw, "params": dict(p_base)}

    # Quy đổi độ biến thiên CV% sang độ lệch chuẩn thang log-normal
    sigma_rate = cv_to_lognormal_sigma(eff_cv * 1.15)
    sigma_rate_direct = cv_to_lognormal_sigma(eff_cv * 1.00)
    sigma_shape = cv_to_lognormal_sigma(eff_cv * 0.35)
    sigma_shape_power = cv_to_lognormal_sigma(eff_cv * 0.22)
    sigma_dmax = eff_cv * 0.18
    sigma_tlag = min(cv_to_lognormal_sigma(eff_cv * 0.50), 0.35)

    # Biến ngẫu nhiên chuẩn tắc có tương quan (z1: tốc độ hòa tan, z2: hình dạng/độ dốc)
    z1 = float(rng.normal(0.0, 1.0))
    z2 = float(0.4 * z1 + np.sqrt(1.0 - 0.16) * rng.normal(0.0, 1.0))
    z_dmax = float(rng.normal(0.0, 1.0))
    z_tlag = float(rng.normal(0.0, 1.0))

    # Dung lượng hòa tan tối đa Dmax & thời gian tiềm tàng tlag
    dmax_base = float(p_base.get("Dmax", p_base.get("fmax", 99.0)))
    dmax_i = float(
        np.clip(
            dmax_base + sigma_dmax * z_dmax,
            max(50.0, dmax_base - 12.0),
            min(100.0, max(dmax_base + 5.0, 100.0)),
        )
    )
    tlag_base = float(p_base.get("tlag", 0.0))
    tlag_i = (
        float(max(0.0, tlag_base * np.exp(sigma_tlag * z_tlag)))
        if tlag_base > 1e-4
        else 0.0
    )

    # 1. HILL (Sigmoid Emax)
    if "hill" in m_key:
        t50_base = max(float(p_base.get("t50", 4.0)), 0.02)
        h_base = max(float(p_base.get("h", p_base.get("gamma", 1.4))), 0.15)
        t50_i = float(np.clip(t50_base * np.exp(sigma_rate * z1), 0.02, 240.0))
        h_i = float(np.clip(h_base * np.exp(sigma_shape * z2), 0.20, 6.0))
        return {
            "model_type": "Hill",
            "params": {"Dmax": dmax_i, "t50": t50_i, "h": h_i, "tlag": tlag_i},
        }

    # 2. WAGNER (Bậc 1 / First-Order)
    if "wagner" in m_key or "first" in m_key:
        kd_base = max(float(p_base.get("kd", 0.35)), 1e-4)
        # Lưu ý: -z1 để khi z1 > 0 (viên hòa tan chậm), kd giảm tương ứng (nhất quán với tau/t50 tăng)
        kd_i = float(np.clip(kd_base * np.exp(-sigma_rate * z1), 1e-4, 50.0))
        return {
            "model_type": "Wagner",
            "params": {"Dmax": dmax_i, "kd": kd_i, "tlag": tlag_i},
        }

    # 3. KORSMEYER-PEPPAS
    if "korsmeyer" in m_key or "peppas" in m_key or m_key == "kp":
        k_base = max(float(p_base.get("k_kp", 35.0)), 0.05)
        n_base = float(np.clip(p_base.get("n_exp", p_base.get("n", 0.5)), 0.08, 2.2))
        d_ref = float(np.clip(0.65 * dmax_base, 25.0, 85.0))
        t_char_base = float(np.clip((d_ref / k_base) ** (1.0 / n_base), 0.05, 120.0))
        t_char_i = float(np.clip(t_char_base * np.exp(sigma_rate_direct * z1), 0.02, 240.0))
        n_i = float(np.clip(n_base * np.exp(sigma_shape_power * z2), 0.08, 2.2))
        k_kp_i = float(np.clip(d_ref * (t_char_i ** (-n_i)), 0.01, 500.0))
        return {
            "model_type": "Korsmeyer-Peppas",
            "params": {"k_kp": k_kp_i, "n_exp": n_i, "Dmax": dmax_i, "tlag": tlag_i},
        }

    # 4. HIGUCHI
    if "higuchi" in m_key:
        kh_base = max(float(p_base.get("k_h", 35.0)), 0.05)
        kh_i = float(np.clip(kh_base * np.exp(-sigma_rate_direct * z1), 0.01, 500.0))
        return {
            "model_type": "Higuchi",
            "params": {"k_h": kh_i, "Dmax": dmax_i, "tlag": tlag_i},
        }

    # 5. MAKOID-BANAKAR
    if "makoid" in m_key or "banakar" in m_key or m_key == "mb":
        k_base = max(float(p_base.get("k_mb", 40.0)), 0.05)
        n_base = float(np.clip(p_base.get("n_exp", p_base.get("n", 0.6)), 0.08, 2.5))
        c_base = max(float(p_base.get("c_decay", p_base.get("c", 0.05))), 0.0)

        n_i = float(np.clip(n_base * np.exp(sigma_shape_power * z2), 0.08, 2.5))

        if c_base > 1e-6:
            t_peak_base = float(np.clip(n_base / c_base, 0.25, 240.0))
            t_peak_i = float(np.clip(t_peak_base * np.exp(sigma_rate_direct * z1), 0.25, 360.0))
            c_i = float(np.clip(n_i / t_peak_i, 1e-6, 5.0))
            t_piv = float(np.clip(0.35 * t_peak_base, 0.1, 24.0))
        else:
            c_i = 0.0
            d_ref = float(np.clip(0.65 * dmax_base, 25.0, 85.0))
            t_piv = float(np.clip((d_ref / k_base) ** (1.0 / n_base), 0.1, 24.0))

        y_piv_base = k_base * (t_piv ** n_base) * np.exp(-c_base * t_piv)
        t_piv_i = t_piv * np.exp(sigma_rate_direct * z1)
        denom_i = max((t_piv_i ** n_i) * np.exp(-c_i * t_piv_i), 1e-8)
        k_mb_i = float(np.clip(y_piv_base / denom_i, 0.01, 500.0))

        return {
            "model_type": "Makoid-Banakar",
            "params": {
                "k_mb": k_mb_i,
                "n_exp": n_i,
                "c_decay": c_i,
                "Dmax": dmax_i,
                "tlag": tlag_i,
            },
        }

    # 6. WEIBULL (Mặc định)
    beta_base = max(float(p_base.get("beta", 1.2)), 0.15)
    if "tau" in p_base:
        tau_base = max(float(p_base["tau"]), 0.02)
    elif "alpha" in p_base:
        tau_base = float(max(float(p_base["alpha"]), 1e-6) ** (1.0 / beta_base))
    else:
        tau_base = 5.0

    tau_i = float(np.clip(tau_base * np.exp(sigma_rate * z1), 0.02, 240.0))
    beta_i = float(np.clip(beta_base * np.exp(sigma_shape * z2), 0.20, 5.0))
    return {
        "model_type": "Weibull",
        "params": {"Dmax": dmax_i, "tau": tau_i, "beta": beta_i, "tlag": tlag_i},
    }


def _evaluate_subject_uir_grid(
    locked_uir_model: Dict[str, Any],
    t_grid: np.ndarray,
    cl_factor: float,
    vc_factor: float,
) -> np.ndarray:
    """
    Tính hàm đáp ứng xung đơn vị cá thể c_delta,i(t) khi độ thanh thải CL_i = CL_pop * cl_factor
    và thể tích phân bố trung tâm Vc_i = Vc_pop * vc_factor (đảm bảo tính dương và bảo toàn cấu trúc ngăn).
    """
    pk_p = locked_uir_model.get("pk_params", {})
    n_comp = int(locked_uir_model.get("n_comp", 2))
    vc_base = max(float(pk_p.get("Vc", 10.0)), 1e-4)
    k10_base = max(float(pk_p.get("k10", 0.25)), 1e-5)

    vc_i = max(vc_base * float(vc_factor), 1e-4)
    # CL = k10 * Vc => k10_i = CL_i / Vc_i = k10_base * (cl_factor / vc_factor)
    k10_i = max(k10_base * (float(cl_factor) / max(float(vc_factor), 1e-4)), 1e-5)

    if n_comp == 1:
        return (1.0 / vc_i) * np.exp(-k10_i * t_grid)

    if n_comp == 2:
        k12 = max(float(pk_p.get("k12", 0.35)), 1e-5)
        k21 = max(float(pk_p.get("k21", 0.30)), 1e-5)
        s_sum = k10_i + k12 + k21
        disc = max(s_sum ** 2 - 4.0 * k10_i * k21, 1e-9)
        l1 = 0.5 * (s_sum + np.sqrt(disc))
        l2 = max(0.5 * (s_sum - np.sqrt(disc)), 1e-5)
        denom = max(l1 - l2, 1e-6)
        c1_u = (k21 - l1) / (-denom) / vc_i
        c2_u = (l2 - k21) / (-denom) / vc_i
        return np.maximum(c1_u * np.exp(-l1 * t_grid) + c2_u * np.exp(-l2 * t_grid), 0.0)

    if n_comp == 3:
        k12 = max(float(pk_p.get("k12", 0.0)), 0.0)
        k21 = max(float(pk_p.get("k21", 0.0)), 0.0)
        k13 = max(float(pk_p.get("k13", 0.0)), 0.0)
        k31 = max(float(pk_p.get("k31", 0.0)), 0.0)
        if k21 > 0.0 and k31 > 0.0 and (k12 > 0.0 or k13 > 0.0):
            a2 = k10_i + k12 + k13 + k21 + k31
            a1 = k10_i * (k21 + k31) + k12 * k31 + k13 * k21 + k21 * k31
            a0 = k10_i * k21 * k31
            roots = np.roots([1.0, -a2, a1, -a0])
            if np.max(np.abs(np.imag(roots))) < 1e-6:
                lambdas = np.sort(np.real(roots))[::-1]
                if np.all(lambdas > 1e-6) and (lambdas[0] - lambdas[1] > 1e-6) and (lambdas[1] - lambdas[2] > 1e-6):
                    val = np.zeros_like(t_grid, dtype=float)
                    for m_idx in range(3):
                        lm = float(lambdas[m_idx])
                        num = (k21 - lm) * (k31 - lm)
                        den = vc_i * float(np.prod([lambdas[j] - lm for j in range(3) if j != m_idx]))
                        cm = num / den if abs(den) > 1e-18 else 0.0
                        val += cm * np.exp(-lm * t_grid)
                    return np.maximum(val, 0.0)

    # Dự phòng nếu thiếu vi hằng số 3 ngăn hoặc số ngăn > 3: đọc macro_pairs / pk_params chuẩn
    rate_scale = float(cl_factor) / max(float(vc_factor), 1e-4)
    val = np.zeros_like(t_grid, dtype=float)
    macro_pairs = locked_uir_model.get("macro_pairs", [])
    dose_ref = max(float(locked_uir_model.get("dose", 1.0)), 1e-9)
    if macro_pairs:
        for a_i, l_i in macro_pairs:
            ci = (float(a_i) / dose_ref) / max(float(vc_factor), 1e-4)
            li = max(float(l_i) * rate_scale, 1e-5)
            val += ci * np.exp(-li * t_grid)
    else:
        for idx in range(1, n_comp + 1):
            ci = float(pk_p.get(f"c{idx}_unit", 0.0)) / max(float(vc_factor), 1e-4)
            li = max(float(pk_p.get(f"lambda{idx}", 0.1)) * rate_scale, 1e-5)
            val += ci * np.exp(-li * t_grid)
    return np.maximum(val, 0.0)


def simulate_vbe_trials_with_ivivc(
    df_clean: pd.DataFrame,
    r_model_info: Dict[str, Any],
    t_model_info: Dict[str, Any],
    locked_ivivc: Dict[str, Any],
    locked_uir_model: Dict[str, Any],
    n_subjects: int = 24,
    study_design: str = "2x2 Crossover (TR / RT)",
    allocation_ratio_str: str = "1:1",
    n_trials: int = 5,
    dose_mg: float = 100.0,
    pk_sampling_times: Optional[List[float]] = None,
    cv_inter_pct: float = 20.0,
    cv_intra_pct: float = 12.0,
    cv_intra_R_pct: Optional[float] = None,
    cv_intra_T_pct: Optional[float] = None,
    deduct_dissolution_var_from_intra: bool = True,
    diss_cv_multiplier: float = 1.0,
    residual_error_cv_pct: float = 2.0,
    dropout_rate_pct: float = 0.0,
    washout_days: float = 7.0,
    seed: int = 2026,
    max_Detailed_trials_stored: int = 3,
    progress_callback: Optional[Any] = None,
) -> Dict[str, Any]:
    """
    Thực thi chuỗi mô phỏng VBE hoàn chỉnh:
    Individual Dissolution Profile -> Level A IVIVC Transformation -> In Vivo Absorption Rate R_in(t)
    -> Convolution with Subject-Specific Systemic UIR -> Individual C_plasma(t).
    """
    if pk_sampling_times is None:
        t_sample = np.array([0.0, 0.5, 1.0, 1.5, 2.0, 3.0, 4.0, 6.0, 8.0, 10.0, 12.0, 16.0, 20.0, 24.0, 30.0, 36.0])
    else:
        t_sample = np.unique(np.sort(np.asarray(pk_sampling_times, dtype=float)))
        if len(t_sample) < 3 or not np.all(np.isfinite(t_sample)) or t_sample[0] < 0:
            raise ValueError("PK sampling requires >=3 distinct, finite, non-negative time points.")

    dt_fine = 0.05
    t_max_grid = max(float(np.max(t_sample)), 36.0)
    t_vivo_grid = np.arange(0.0, t_max_grid + dt_fine, dt_fine)

    # Thông số IVIVC đã khóa từ Tab 4
    use_levy = bool(locked_ivivc.get("use_levy_scaling", True))
    a_base = float(locked_ivivc.get("levy_a", 0.20)) if use_levy else 0.0
    b_base = max(float(locked_ivivc.get("levy_b", 1.35)), 1e-4) if use_levy else 1.0
    f_bio_pop = float(locked_ivivc.get("mean_F_bioavail", 0.85))
    levy_model_info = locked_ivivc.get("levy_reg")
    level_a_model_info = locked_ivivc.get("level_a_reg")
    slope_base = float(locked_ivivc.get("level_a_slope", 1.0))
    intercept_base = float(locked_ivivc.get("level_a_intercept", 0.0))
    resp_mode = normalize_ivivc_response_mode(locked_ivivc.get("ivivc_response_mode", "normalized_f_abs"))
    use_tcutoff = bool(locked_ivivc.get("use_tcutoff", False))
    tcutoff_h = float(locked_ivivc.get("tcutoff_h", 12.0))

    # Độ biến thiên hòa tan trung bình của R và T từ dữ liệu thực nghiệm (t > 0)
    df_pos = df_clean[df_clean["Time_h"] > 0.0]
    mean_cv_r = float(df_pos["R CV (%)"].mean()) if not df_pos.empty else 5.0
    mean_cv_t = float(df_pos["T CV (%)"].mean()) if not df_pos.empty else 5.0

    # Phân tách phương sai (Variance Segregation): không tính trùng lặp biến thiên hòa tan vào biến thiên nội cá thể
    eff_intra_r_pct = float(cv_intra_R_pct) if cv_intra_R_pct is not None else float(cv_intra_pct)
    eff_intra_t_pct = float(cv_intra_T_pct) if cv_intra_T_pct is not None else float(cv_intra_pct)

    sigma_bsv = cv_to_lognormal_sigma(cv_inter_pct)
    sigma_wsv_r_tot = cv_to_lognormal_sigma(eff_intra_r_pct)
    sigma_wsv_t_tot = cv_to_lognormal_sigma(eff_intra_t_pct)

    if deduct_dissolution_var_from_intra:
        # Khấu trừ phần đóng góp biến thiên sinh khả dụng/tốc độ từ biến thiên hòa tan của viên thuốc
        sigma_diss_r_contrib = cv_to_lognormal_sigma(mean_cv_r * diss_cv_multiplier * 0.45)
        sigma_diss_t_contrib = cv_to_lognormal_sigma(mean_cv_t * diss_cv_multiplier * 0.45)
        sigma_wsv_r_sys = float(np.sqrt(max(sigma_wsv_r_tot ** 2 - sigma_diss_r_contrib ** 2, 0.01 ** 2)))
        sigma_wsv_t_sys = float(np.sqrt(max(sigma_wsv_t_tot ** 2 - sigma_diss_t_contrib ** 2, 0.01 ** 2)))
    else:
        sigma_wsv_r_sys = sigma_wsv_r_tot
        sigma_wsv_t_sys = sigma_wsv_t_tot

    sigma_res_err = max(float(residual_error_cv_pct), 0.0) / 100.0

    # Lưới t_vitro cơ sở từ Levy Plot (áp dụng giới hạn T_cutoff nếu bật)
    t_vivo_for_map = np.minimum(t_vivo_grid, tcutoff_h) if (use_tcutoff and tcutoff_h > 0.0) else t_vivo_grid
    t_vitro_base_grid = invert_levy_scaling(
        t_vivo_vals=t_vivo_for_map,
        levy_model_info=levy_model_info,
        use_levy_scaling=use_levy,
        fallback_a=a_base,
        fallback_b=b_base,
    )

    all_cplasma_dfs: List[pd.DataFrame] = []
    diss_trajectories_trial1: List[Dict[str, Any]] = []
    trial_seeds: List[int] = []

    t_vit_plot_grid = np.linspace(0.0, max(float(df_clean["Time_h"].max()), 24.0), 60)
    n_trials_int = max(int(n_trials), 1)

    for tr_idx in range(1, n_trials_int + 1):
        tr_seed = int(seed + tr_idx * 1009)
        trial_seeds.append(tr_seed)
        rng = np.random.default_rng(tr_seed)

        des_info = generate_study_design_schedule(
            n_subjects=n_subjects,
            study_design=study_design,
            allocation_ratio_str=allocation_ratio_str,
            seed=tr_seed,
        )
        sched_df = des_info["schedule_df"]
        unique_subjects = sched_df["Subject"].unique()

        # Sinh hiệu ứng ngẫu nhiên giữa các cá thể (Between-Subject Variability - BSV) cố định qua mọi giai đoạn
        subj_effects: Dict[str, Dict[str, float]] = {}
        for s_id in unique_subjects:
            if dropout_rate_pct > 0.0 and rng.uniform(0.0, 100.0) < dropout_rate_pct and len(unique_subjects) > 4:
                subj_effects[s_id] = {"dropped": True}
                continue
            eta_cl = float(rng.normal(0.0, sigma_bsv))
            eta_vc = float(0.55 * eta_cl + np.sqrt(1.0 - 0.55 ** 2) * rng.normal(0.0, sigma_bsv))
            eta_f = float(rng.normal(0.0, sigma_bsv * 0.40))
            subj_effects[s_id] = {
                "dropped": False,
                "cl_bsv": float(np.exp(np.clip(eta_cl, -1.8, 1.8))),
                "vc_bsv": float(np.exp(np.clip(eta_vc, -1.8, 1.8))),
                "f_bsv": float(np.exp(np.clip(eta_f, -1.2, 1.2))),
            }

        trial_rows: List[Dict[str, Any]] = []

        for _, row in sched_df.iterrows():
            s_id = str(row["Subject"])
            if subj_effects[s_id].get("dropped", False):
                continue
            seq_str = str(row["Sequence"])
            per_num = int(row["Period"])
            trt_code = str(row["Treatment"])

            # 1. Sinh đường cong hòa tan cá thể của viên thuốc uống trong giai đoạn này
            base_diss = r_model_info if trt_code == "R" else t_model_info
            mean_cv_prod = mean_cv_r if trt_code == "R" else mean_cv_t
            indiv_diss_model = generate_individual_dissolution_params(
                base_model_info=base_diss,
                mean_cv_pct=mean_cv_prod,
                diss_cv_multiplier=diss_cv_multiplier,
                rng=rng,
            )

            if tr_idx == 1 and len(diss_trajectories_trial1) < 80:
                diss_trajectories_trial1.append(
                    {
                        "Subject": s_id,
                        "Period": per_num,
                        "Treatment": trt_code,
                        "t_grid": t_vit_plot_grid,
                        "diss_pct": evaluate_vbe_dissolution_profile(indiv_diss_model, t_vit_plot_grid),
                    }
                )

            # 2. Sinh hiệu ứng ngẫu nhiên nội cá thể theo từng giai đoạn (Within-Subject Variability - WSV / IOV)
            sig_w = sigma_wsv_r_sys if trt_code == "R" else sigma_wsv_t_sys
            _w_sys_norm = float(np.hypot(0.72, 0.65))
            kappa_f = float(rng.normal(0.0, sig_w * (0.72 / _w_sys_norm)))
            kappa_cl = float(rng.normal(0.0, sig_w * (0.65 / _w_sys_norm)))
            kappa_b = float(rng.normal(0.0, sig_w * 0.45))

            # 3. Chuyển đổi qua mô hình Level A IVIVC sang %F_abs,i(t) và tốc độ hấp thu R_in,i(t)
            b_occ_factor = float(np.exp(np.clip(kappa_b, -0.8, 0.8)))
            t_vitro_i = t_vitro_base_grid / b_occ_factor
            f_diss_grid_i = evaluate_vbe_dissolution_profile(indiv_diss_model, t_vitro_i)

            # Same zero-origin Level A mapping as deterministic validation;
            # Levy lag is already encoded in t_vitro_i (no extra smoothing).
            f_abs_pct_i = physical_absorption_fraction(
                f_diss_grid_i, level_a_model_info,
                slope=slope_base, intercept=intercept_base,
            )

            # Sinh khả dụng cá thể F_ik (đảm bảo nằm trong khoảng sinh lý (0.01, 0.995])
            if resp_mode == "dose_fraction_tcutoff":
                f_mult_ik = float(np.clip(subj_effects[s_id]["f_bsv"] * np.exp(kappa_f), 0.2, 3.0))
                a_abs_i = float(dose_mg) * np.minimum(f_mult_ik * (f_abs_pct_i / 100.0), 0.995)
            else:
                f_ik = float(
                    np.clip(
                        f_bio_pop * subj_effects[s_id]["f_bsv"] * np.exp(kappa_f),
                        0.02,
                        0.995,
                    )
                )
                a_abs_i = float(dose_mg) * f_ik * (f_abs_pct_i / 100.0)
            r_in_i = np.zeros_like(a_abs_i)
            r_in_i[1:] = np.maximum(np.diff(a_abs_i), 0.0) / dt_fine
            if use_tcutoff and tcutoff_h > 0.0:
                r_in_i[t_vivo_grid > (tcutoff_h + 1e-9)] = 0.0

            # 4. Tích phân chập với hàm đáp ứng xung cá thể c_delta,ik(t)
            cl_tot_factor = subj_effects[s_id]["cl_bsv"] * float(np.exp(np.clip(kappa_cl, -1.2, 1.2)))
            vc_tot_factor = subj_effects[s_id]["vc_bsv"]
            uir_grid_i = _evaluate_subject_uir_grid(
                locked_uir_model=locked_uir_model,
                t_grid=t_vivo_grid,
                cl_factor=cl_tot_factor,
                vc_factor=vc_tot_factor,
            )
            c_pred_grid_i = np.convolve(r_in_i, uir_grid_i)[: len(t_vivo_grid)] * dt_fine
            c_sample_i = np.interp(t_sample, t_vivo_grid, c_pred_grid_i)
            c_sample_i[t_sample <= 0.0] = 0.0

            # 5. Nhiễu sai số định lượng / phân tích tồn dư (Residual Assay Error)
            if sigma_res_err > 0.0:
                err_mult = np.exp(rng.normal(0.0, sigma_res_err, size=len(c_sample_i)))
                err_mult[t_sample <= 0.0] = 1.0
                c_sample_i = np.maximum(c_sample_i * err_mult, 0.0)

            for t_val, c_val in zip(t_sample, c_sample_i):
                trial_rows.append(
                    {
                        "Trial": tr_idx,
                        "Subject": s_id,
                        "Sequence": seq_str,
                        "Period": per_num,
                        "Treatment": trt_code,
                        "Time": float(t_val),
                        "Cplasma": float(c_val),
                    }
                )

        if trial_rows:
            all_cplasma_dfs.append(pd.DataFrame(trial_rows))

        if progress_callback is not None:
            progress_callback(tr_idx, n_trials_int)

    full_cplasma_df = pd.concat(all_cplasma_dfs, ignore_index=True) if all_cplasma_dfs else pd.DataFrame()
    stored_cplasma_df = (
        full_cplasma_df[full_cplasma_df["Trial"] <= max_Detailed_trials_stored].copy()
        if not full_cplasma_df.empty
        else pd.DataFrame()
    )

    return {
        "full_cplasma_df": full_cplasma_df,
        "stored_cplasma_df": stored_cplasma_df,
        "diss_trajectories_trial1": diss_trajectories_trial1,
        "trial_seeds": trial_seeds,
        "t_sample": t_sample,
        "variance_segregation_info": {
            "cv_inter_pct": cv_inter_pct,
            "cv_intra_R_pct": eff_intra_r_pct,
            "cv_intra_T_pct": eff_intra_t_pct,
            "mean_diss_cv_R_pct": mean_cv_r,
            "mean_diss_cv_T_pct": mean_cv_t,
            "deducted_dissolution_var": deduct_dissolution_var_from_intra,
            "sigma_bsv": round(sigma_bsv, 4),
            "sigma_wsv_R_systemic": round(sigma_wsv_r_sys, 4),
            "sigma_wsv_T_systemic": round(sigma_wsv_t_sys, 4),
        },
    }


# ==============================================================================
# BƯỚC 6: PHÂN TÍCH DƯỢC ĐỘNG HỌC KHÔNG NGĂN (NCA) CHO TỪNG HỒ SƠ CÁ THỂ
# ==============================================================================

def compute_single_profile_nca(
    t: np.ndarray,
    c: np.ndarray,
    method: str = "Linear-Up / Log-Down",
    lloq: float = 0.0,
    min_terminal_points: int = 3,
) -> Dict[str, Any]:
    """
    Tính toán NCA chuẩn xác cho một đường cong nồng độ - thời gian cá thể:
    - Cmax và Tmax lấy trực tiếp từ các mốc lấy mẫu quan sát
    - Hỗ trợ tích phân hình thang Linear Trapezoidal hoặc Linear-Up / Log-Down
    - Xử lý giá trị dưới ngưỡng định lượng (BLQ < LLOQ)
    - Ước lượng hằng số tốc độ thải trừ pha cuối lambda_z, t1/2, AUC0-t, AUC0-inf, %AUC_extrap và gắn nhãn NCA status.
    """
    t_arr = np.asarray(t, dtype=float)
    c_arr = np.asarray(c, dtype=float)
    valid_mask = np.isfinite(t_arr) & np.isfinite(c_arr)
    t_arr = t_arr[valid_mask]
    c_arr = c_arr[valid_mask]

    if len(t_arr) < 3:
        return {
            "Cmax": np.nan,
            "Tmax": np.nan,
            "AUC0_t": np.nan,
            "AUC0_inf": np.nan,
            "lambda_z": np.nan,
            "t_half": np.nan,
            "pct_extrap": np.nan,
            "NCA_status": "FAILED_INSUFFICIENT_POINTS",
        }

    order = np.argsort(t_arr)
    t_arr = t_arr[order]
    c_arr = np.maximum(c_arr[order], 0.0)

    # Quy tắc xử lý BLQ: các giá trị < LLOQ được gán bằng 0
    if lloq > 0.0:
        c_arr = np.where(c_arr < float(lloq), 0.0, c_arr)

    pos_indices = np.where(c_arr > 0.0)[0]
    if len(pos_indices) == 0:
        return {
            "Cmax": 0.0,
            "Tmax": 0.0,
            "AUC0_t": 0.0,
            "AUC0_inf": np.nan,
            "lambda_z": np.nan,
            "t_half": np.nan,
            "pct_extrap": np.nan,
            "NCA_status": "FAILED_ALL_BLQ",
        }

    idx_max = int(np.argmax(c_arr))
    cmax = float(c_arr[idx_max])
    tmax = float(t_arr[idx_max])
    last_pos_idx = int(pos_indices[-1])

    # Tích phân AUC từ 0 đến mốc nồng độ dương cuối cùng t_last (AUC0-t)
    t_up_to_last = t_arr[: last_pos_idx + 1]
    c_up_to_last = c_arr[: last_pos_idx + 1]
    use_log_down = "log" in str(method).lower()

    auc_0_t = 0.0
    for i in range(len(t_up_to_last) - 1):
        dt = float(t_up_to_last[i + 1] - t_up_to_last[i])
        if dt <= 0.0:
            continue
        c1, c2 = float(c_up_to_last[i]), float(c_up_to_last[i + 1])
        if use_log_down and c2 < c1 and c1 > 0 and c2 > 0:
            auc_0_t += (c1 - c2) / np.log(c1 / c2) * dt
        else:
            auc_0_t += 0.5 * (c1 + c2) * dt

    # Ước lượng lambda_z thông minh (Smart lambda_z Selection: Tối đa hóa R^2_adj và Tối thiểu hóa AIC)
    term_candidates = np.where((t_arr > tmax) & (c_arr > 0))[0]
    lambda_z = np.nan
    r2_adj_best = -np.inf
    aic_best = np.inf
    points_best = 0

    if len(term_candidates) >= min_terminal_points:
        # Lựa chọn số thời điểm cuối thông minh (Smart lambda_z Selection theo chuẩn EMA / Phoenix WinNonlin)
        # Duyệt từ min_terminal_points (k >= 3) đến toàn bộ các điểm khả dĩ sau Tmax
        max_k = len(term_candidates)
        for k_pts in range(min_terminal_points, max_k + 1):
            sub_idx = term_candidates[-k_pts:]
            t_sub = t_arr[sub_idx]
            lnc_sub = np.log(c_arr[sub_idx])
            if np.allclose(t_sub, t_sub[0]):
                continue
            slope, intercept = np.polyfit(t_sub, lnc_sub, 1)
            if slope >= -1e-5:
                continue
            pred_lnc = intercept + slope * t_sub
            ssr = float(np.sum((lnc_sub - pred_lnc) ** 2))
            sst = float(np.sum((lnc_sub - np.mean(lnc_sub)) ** 2))
            r2 = 1.0 - ssr / max(sst, 1e-12)
            r2_adj = 1.0 - (1.0 - r2) * (k_pts - 1.0) / max(k_pts - 2.0, 1.0)
            aic = float(k_pts * np.log(max(ssr / k_pts, 1e-12)) + 4.0)

            is_better = False
            if r2_adj > r2_adj_best + 0.0001:
                is_better = True
            elif abs(r2_adj - r2_adj_best) <= 0.0001 and k_pts > points_best:
                is_better = True

            if is_better:
                r2_adj_best = r2_adj
                aic_best = aic
                lambda_z = float(-slope)
                points_best = k_pts

    c_last = float(c_arr[last_pos_idx])
    if np.isfinite(lambda_z) and lambda_z > 1e-5:
        t_half = float(np.log(2.0) / lambda_z)
        auc_extrap = c_last / lambda_z
        auc_0_inf = float(auc_0_t + auc_extrap)
        pct_extrap = float((auc_extrap / auc_0_inf) * 100.0)
        if pct_extrap > 20.0:
            status = "WARNING_EXTRAP_GT_20PCT"
        else:
            status = "VALID"
    else:
        t_half = np.nan
        auc_0_inf = np.nan
        pct_extrap = np.nan
        status = "WARNING_NO_LAMBDA_Z"

    return {
        "Cmax": cmax,
        "Tmax": tmax,
        "AUC0_t": float(auc_0_t),
        "AUC0_inf": auc_0_inf,
        "lambda_z": lambda_z,
        "lambda_z_r2_adj": r2_adj_best if np.isfinite(lambda_z) else np.nan,
        "lambda_z_aic": aic_best if np.isfinite(lambda_z) else np.nan,
        "lambda_z_points": points_best if np.isfinite(lambda_z) else 0,
        "t_half": t_half,
        "pct_extrap": pct_extrap,
        "NCA_status": status,
    }


def compute_vbe_individual_nca(
    cplasma_df: pd.DataFrame,
    integration_method: str = "Linear-Up / Log-Down",
    lloq: float = 0.0,
) -> pd.DataFrame:
    """
    Thực hiện NCA độc lập cho từng hồ sơ Trial × Subject × Period × Treatment.
    """
    if cplasma_df is None or cplasma_df.empty:
        return pd.DataFrame(
            columns=[
                "Trial",
                "Subject",
                "Sequence",
                "Period",
                "Treatment",
                "Cmax",
                "Tmax",
                "AUC0-t",
                "AUC0-inf",
                "lambda_z",
                "t1/2",
                "%AUC_extrap",
                "NCA status",
            ]
        )

    nca_rows: List[Dict[str, Any]] = []
    grouped = cplasma_df.groupby(["Trial", "Subject", "Sequence", "Period", "Treatment"], sort=False)

    for (tr_id, subj_id, seq_str, per_id, trt_code), grp in grouped:
        res = compute_single_profile_nca(
            t=grp["Time"].to_numpy(dtype=float),
            c=grp["Cplasma"].to_numpy(dtype=float),
            method=integration_method,
            lloq=lloq,
        )
        nca_rows.append(
            {
                "Trial": int(tr_id),
                "Subject": str(subj_id),
                "Sequence": str(seq_str),
                "Period": int(per_id),
                "Treatment": str(trt_code),
                "Cmax": res["Cmax"],
                "Tmax": res["Tmax"],
                "AUC0-t": res["AUC0_t"],
                "AUC0-inf": res["AUC0_inf"],
                "lambda_z": res["lambda_z"],
                "R2_adj_λz": res.get("lambda_z_r2_adj", np.nan),
                "Điểm pha cuối": res.get("lambda_z_points", 0),
                "t1/2": res["t_half"],
                "%AUC_extrap": res["pct_extrap"],
                "NCA status": res["NCA_status"],
            }
        )

    return pd.DataFrame(nca_rows)


# ==============================================================================
# BƯỚC 7: PHÂN TÍCH THỐNG KÊ TƯƠNG ĐƯƠNG SINH HỌC (FDA / EMA / ICH M13A) & P(BE)
# ==============================================================================

def compute_power_tost(
    n_subjects: int,
    cv_intra_pct: float,
    gmr_pct: float = 95.0,
    theta_low: float = 80.0,
    theta_high: float = 125.0,
    alpha: float = 0.05,
    study_design: str = "2x2 Crossover (TR / RT)",
) -> Dict[str, Any]:
    """
    Tính toán Lực Thống kê (Statistical Power) cho Hai Kiểm định Một Phía (TOST) theo Schuirmann (1987) & Phillips (1990).
    Áp dụng tích phân số chính xác trên phân phối t và hàm mật độ chi-bình phương (Owen's Q / Phillips 1990).
    """
    s2 = np.log(1.0 + (max(float(cv_intra_pct), 0.1) / 100.0) ** 2)
    s = np.sqrt(s2)
    des_str = str(study_design)
    n_sub_int = max(int(n_subjects), 2)
    if "Parallel" in des_str:
        se_factor = np.sqrt(4.0 / n_sub_int)
        nu = max(int(n_subjects) - 2, 1)
    elif "Replicate" in des_str:
        is_partial_3p = any(tok in des_str for tok in ("3-Period", "3-period", "Partial", "TRR", "RTR")) and "Full" not in des_str
        if is_partial_3p:
            se_factor = np.sqrt(1.5 / n_sub_int)
            nu = max(2 * int(n_subjects) - 3, 1)
        else:
            se_factor = np.sqrt(1.0 / n_sub_int)
            nu = max(3 * int(n_subjects) - 4, 1)
    else:
        se_factor = np.sqrt(2.0 / n_sub_int)
        nu = max(int(n_subjects) - 2, 1)

    se = s * se_factor
    delta = np.log(max(float(gmr_pct), 0.1) / 100.0)
    th1 = np.log(max(float(theta_low), 0.1) / 100.0)
    th2 = np.log(max(float(theta_high), 0.1) / 100.0)
    t_crit = float(stats.t.ppf(1.0 - alpha, nu))

    def integrand(chi_norm: float) -> float:
        z = np.sqrt(max(float(chi_norm), 1e-12))
        arg1 = (delta - th1) / se - t_crit * z
        arg2 = (delta - th2) / se + t_crit * z
        p = float(stats.norm.cdf(arg1) - stats.norm.cdf(arg2))
        return max(p, 0.0) * float(stats.chi2.pdf(chi_norm * nu, nu)) * float(nu)

    try:
        val, _ = quad(integrand, 0.0, 10.0, limit=100)
        p_pct = float(val * 100.0)
    except Exception:
        p1 = float(stats.t.cdf((delta - th1) / se - t_crit, nu))
        p2 = float(stats.t.cdf((delta - th2) / se + t_crit, nu))
        p_pct = float(max(0.0, p1 - p2) * 100.0)

    p_pct = float(np.clip(p_pct, 0.0, 100.0))
    return {
        "power_pct": round(p_pct, 2),
        "n_subjects": int(n_subjects),
        "cv_intra_pct": round(float(cv_intra_pct), 2),
        "gmr_pct": round(float(gmr_pct), 2),
        "theta_low": round(float(theta_low), 2),
        "theta_high": round(float(theta_high), 2),
        "alpha": float(alpha),
        "is_adequate": bool(p_pct >= 80.0),
    }


def compute_crossover_anova(
    df_trial_nca: pd.DataFrame,
    endpoint_col: str,
    study_design: str = "2x2 Crossover (TR / RT)",
) -> Dict[str, Any]:
    """
    Phân tích Phương sai ANOVA Đầy đủ (Full ANOVA Table) cho Thiết kế Thử nghiệm BE:
    - 2x2 Crossover: Phân tách trực giao chuẩn FDA/EMA thành Sequence (kiểm định qua Subject(Seq)),
      Subject(Sequence), Period (kiểm định qua Residual Error), Treatment (kiểm định qua Residual Error),
      và Residual Error.
    - Replicate & Parallel: Phân tích mô hình tuyến tính tổng quát GLM / Type III SS tương ứng.
    - Ước lượng Hệ số Biến thiên Nội cá thể CV_intra (%) và Liên cá thể CV_inter (%).
    """
    sub = df_trial_nca.dropna(subset=[endpoint_col]).copy()
    sub = sub[sub[endpoint_col] > 0.0]

    if len(sub) < 4:
        return {
            "is_valid": False,
            "anova_table": pd.DataFrame(),
            "cv_intra_pct": np.nan,
            "cv_inter_pct": np.nan,
            "ms_res": np.nan,
            "ms_subj_seq": np.nan,
        }

    sub["ln_val"] = np.log(sub[endpoint_col].to_numpy(dtype=float))
    des_str = str(study_design)

    if "Parallel" in des_str:
        sub_t = sub[sub["Treatment"] == "T"]["ln_val"].to_numpy(dtype=float)
        sub_r = sub[sub["Treatment"] == "R"]["ln_val"].to_numpy(dtype=float)
        n_t, n_r = len(sub_t), len(sub_r)
        if n_t < 2 or n_r < 2:
            return {
                "is_valid": False,
                "anova_table": pd.DataFrame(),
                "cv_intra_pct": np.nan,
                "cv_inter_pct": np.nan,
                "ms_res": np.nan,
                "ms_subj_seq": np.nan,
            }
        df_trt = 1
        df_res = max(n_t + n_r - 2, 1)
        df_tot = n_t + n_r - 1
        mean_all = float(sub["ln_val"].mean())
        ss_trt = float(n_t * (np.mean(sub_t) - mean_all) ** 2 + n_r * (np.mean(sub_r) - mean_all) ** 2)
        ss_res = float(np.sum((sub_t - np.mean(sub_t)) ** 2) + np.sum((sub_r - np.mean(sub_r)) ** 2))
        ss_tot = ss_trt + ss_res
        ms_trt = ss_trt / df_trt
        ms_res = ss_res / df_res
        f_trt = ms_trt / max(ms_res, 1e-12)
        p_trt = float(stats.f.sf(f_trt, df_trt, df_res))

        cv_intra = np.nan
        cv_inter = float(100.0 * np.sqrt(max(np.exp(ms_res) - 1.0, 0.0)))

        rows = [
            {"Nguồn Biến thiên": "Chế phẩm (Treatment)", "Tổng Bình phương (SS)": round(ss_trt, 5), "Bậc Tự do (DF)": df_trt, "Trung bình Bình phương (MS)": round(ms_trt, 5), "F-thống kê": round(f_trt, 3), "p-value": round(p_trt, 4)},
            {"Nguồn Biến thiên": "Sai số Dư (Residual Error)", "Tổng Bình phương (SS)": round(ss_res, 5), "Bậc Tự do (DF)": df_res, "Trung bình Bình phương (MS)": round(ms_res, 5), "F-thống kê": np.nan, "p-value": np.nan},
            {"Nguồn Biến thiên": "Tổng cộng (Total)", "Tổng Bình phương (SS)": round(ss_tot, 5), "Bậc Tự do (DF)": df_tot, "Trung bình Bình phương (MS)": np.nan, "F-thống kê": np.nan, "p-value": np.nan},
        ]
        return {
            "is_valid": True,
            "anova_table": pd.DataFrame(rows),
            "cv_intra_pct": cv_intra,
            "cv_inter_pct": cv_inter,
            "ms_res": ms_res,
            "ms_subj_seq": np.nan,
        }

    # Crossover or Replicate
    subj_trt = sub.groupby("Subject")["Treatment"].nunique()
    paired_subjs = subj_trt[subj_trt >= 2].index.tolist()
    sub_paired = sub[sub["Subject"].isin(paired_subjs)].copy()

    if len(paired_subjs) < 3:
        return {
            "is_valid": False,
            "anova_table": pd.DataFrame(),
            "cv_intra_pct": np.nan,
            "cv_inter_pct": np.nan,
            "ms_res": np.nan,
            "ms_subj_seq": np.nan,
        }

    pers = sorted(sub_paired["Period"].unique())
    seqs = sorted(sub_paired["Sequence"].unique()) if "Sequence" in sub_paired.columns else []

    y_vec = sub_paired["ln_val"].to_numpy(dtype=float)
    n_obs = len(y_vec)
    n_sub = len(paired_subjs)
    n_per = len(pers)

    if len(seqs) >= 2:
        subj_means_df = sub_paired.groupby(["Subject", "Sequence"])["ln_val"].mean().reset_index()
        mean_all = float(sub_paired["ln_val"].mean())
        ss_seq = 0.0
        ss_subj_seq = 0.0
        for sq_code, grp_sq in subj_means_df.groupby("Sequence"):
            n_sq = len(grp_sq)
            sq_mean = float(grp_sq["ln_val"].mean())
            obs_per_subj = len(sub_paired[sub_paired["Sequence"] == sq_code]) / max(n_sq, 1)
            ss_seq += obs_per_subj * n_sq * ((sq_mean - mean_all) ** 2)
            ss_subj_seq += obs_per_subj * float(np.sum((grp_sq["ln_val"] - sq_mean) ** 2))
        df_seq = len(seqs) - 1
        df_subj_seq = max(n_sub - len(seqs), 1)
    else:
        ss_seq = 0.0
        df_seq = 0
        mean_all = float(sub_paired["ln_val"].mean())
        subj_means_df = sub_paired.groupby("Subject")["ln_val"].mean()
        obs_per_subj = n_obs / max(n_sub, 1)
        ss_subj_seq = obs_per_subj * float(np.sum((subj_means_df - mean_all) ** 2))
        df_subj_seq = max(n_sub - 1, 1)

    ms_seq = ss_seq / max(df_seq, 1) if df_seq > 0 else 0.0
    ms_subj_seq = ss_subj_seq / df_subj_seq
    f_seq = ms_seq / max(ms_subj_seq, 1e-12) if df_seq > 0 else np.nan
    p_seq = float(stats.f.sf(f_seq, df_seq, df_subj_seq)) if (df_seq > 0 and np.isfinite(f_seq)) else np.nan

    subj_dummies = pd.get_dummies(sub_paired["Subject"], drop_first=True, dtype=float).to_numpy()
    per_dummies = pd.get_dummies(sub_paired["Period"], drop_first=True, dtype=float).to_numpy()
    trt_col = (sub_paired["Treatment"] == "T").astype(float).to_numpy()

    X_full = np.column_stack([np.ones(n_obs), subj_dummies, per_dummies, trt_col])
    beta_f, _, rank_f, _ = np.linalg.lstsq(X_full, y_vec, rcond=None)
    res_f = y_vec - X_full @ beta_f
    df_res = max(n_obs - rank_f, 1)
    ss_res = float(np.sum(res_f ** 2))
    ms_res = ss_res / df_res

    X_notrt = np.column_stack([np.ones(n_obs), subj_dummies, per_dummies])
    beta_nt, _, rank_nt, _ = np.linalg.lstsq(X_notrt, y_vec, rcond=None)
    res_nt = y_vec - X_notrt @ beta_nt
    ss_trt = max(float(np.sum(res_nt ** 2)) - ss_res, 0.0)
    df_trt = 1
    ms_trt = ss_trt / df_trt
    f_trt = ms_trt / max(ms_res, 1e-12)
    p_trt = float(stats.f.sf(f_trt, df_trt, df_res))

    X_noper = np.column_stack([np.ones(n_obs), subj_dummies, trt_col])
    beta_np, _, rank_np, _ = np.linalg.lstsq(X_noper, y_vec, rcond=None)
    res_np = y_vec - X_noper @ beta_np
    ss_per = max(float(np.sum(res_np ** 2)) - ss_res, 0.0)
    df_per = max(len(pers) - 1, 1)
    ms_per = ss_per / df_per
    f_per = ms_per / max(ms_res, 1e-12)
    p_per = float(stats.f.sf(f_per, df_per, df_res))

    ss_tot = float(np.sum((y_vec - np.mean(y_vec)) ** 2))
    df_tot = n_obs - 1

    cv_intra = float(100.0 * np.sqrt(max(np.exp(ms_res) - 1.0, 0.0)))
    var_between = max((ms_subj_seq - ms_res) / max(n_per, 1), 0.0)
    cv_inter = float(100.0 * np.sqrt(max(np.exp(var_between) - 1.0, 0.0)))

    rows = []
    if df_seq > 0:
        rows.append({"Nguồn Biến thiên": "Trình tự (Sequence)", "Tổng Bình phương (SS)": round(ss_seq, 5), "Bậc Tự do (DF)": df_seq, "Trung bình Bình phương (MS)": round(ms_seq, 5), "F-thống kê": round(f_seq, 3), "p-value": round(p_seq, 4)})
    rows.append({"Nguồn Biến thiên": "Cá thể lồng trong Trình tự [Subject(Sequence)]", "Tổng Bình phương (SS)": round(ss_subj_seq, 5), "Bậc Tự do (DF)": df_subj_seq, "Trung bình Bình phương (MS)": round(ms_subj_seq, 5), "F-thống kê": np.nan, "p-value": np.nan})
    rows.append({"Nguồn Biến thiên": "Thời kỳ (Period)", "Tổng Bình phương (SS)": round(ss_per, 5), "Bậc Tự do (DF)": df_per, "Trung bình Bình phương (MS)": round(ms_per, 5), "F-thống kê": round(f_per, 3), "p-value": round(p_per, 4)})
    rows.append({"Nguồn Biến thiên": "Chế phẩm (Treatment)", "Tổng Bình phương (SS)": round(ss_trt, 5), "Bậc Tự do (DF)": df_trt, "Trung bình Bình phương (MS)": round(ms_trt, 5), "F-thống kê": round(f_trt, 3), "p-value": round(p_trt, 4)})
    rows.append({"Nguồn Biến thiên": "Sai số Dư Nội cá thể (Residual Error)", "Tổng Bình phương (SS)": round(ss_res, 5), "Bậc Tự do (DF)": df_res, "Trung bình Bình phương (MS)": round(ms_res, 5), "F-thống kê": np.nan, "p-value": np.nan})
    rows.append({"Nguồn Biến thiên": "Tổng cộng (Total)", "Tổng Bình phương (SS)": round(ss_tot, 5), "Bậc Tự do (DF)": df_tot, "Trung bình Bình phương (MS)": np.nan, "F-thống kê": np.nan, "p-value": np.nan})

    return {
        "is_valid": True,
        "anova_table": pd.DataFrame(rows),
        "cv_intra_pct": cv_intra,
        "cv_inter_pct": cv_inter,
        "ms_res": ms_res,
        "ms_subj_seq": ms_subj_seq,
    }


def analyze_tmax_nonparametric(
    df_trial_nca: pd.DataFrame,
    confidence_level: float = 0.90,
    study_design: str = "2x2 Crossover (TR / RT)",
) -> Dict[str, Any]:
    """
    Phân tích Thống kê Phi tham số cho Tmax theo Hướng dẫn EMA (Section 4.1.8) & US FDA:
    - Báo cáo Trung vị (Median) và Khoảng giá trị [Min – Max] của Tmax cho T và R.
    - Kiểm định Dấu xếp hạng Wilcoxon (Wilcoxon Signed-Rank Test cho cặp ghép) hoặc Mann-Whitney U.
    - Ước lượng Điểm Hodges-Lehmann (HL Point Estimate) cho độ dịch chuyển trung vị.
    - Khoảng Tin cậy Phi tham số 90% Hodges-Lehmann / Tukey.
    """
    sub = df_trial_nca.dropna(subset=["Tmax"]).copy()
    if len(sub) < 4:
        return {"is_valid": False, "summary_df": pd.DataFrame()}

    sub_t = sub[sub["Treatment"] == "T"]
    sub_r = sub[sub["Treatment"] == "R"]

    if len(sub_t) < 2 or len(sub_r) < 2:
        return {"is_valid": False, "summary_df": pd.DataFrame()}

    des_str = str(study_design)
    med_t = float(sub_t["Tmax"].median())
    min_t, max_t = float(sub_t["Tmax"].min()), float(sub_t["Tmax"].max())
    med_r = float(sub_r["Tmax"].median())
    min_r, max_r = float(sub_r["Tmax"].min()), float(sub_r["Tmax"].max())

    if "Parallel" in des_str:
        vals_t = sub_t["Tmax"].to_numpy(dtype=float)
        vals_r = sub_r["Tmax"].to_numpy(dtype=float)
        diffs = (vals_t[:, None] - vals_r[None, :]).ravel()
        diffs_sorted = np.sort(diffs)
        m = len(diffs_sorted)
        hl_est = float(np.median(diffs_sorted))

        u_stat, p_val = stats.mannwhitneyu(vals_t, vals_r, alternative="two-sided")
        n1, n2 = len(vals_t), len(vals_r)
        alpha = 1.0 - confidence_level
        z = float(stats.norm.ppf(1.0 - alpha / 2.0))
        mean_u = n1 * n2 / 2.0
        var_u = n1 * n2 * (n1 + n2 + 1) / 12.0
        sd_u = np.sqrt(var_u)
        k = int(np.floor(mean_u - z * sd_u))
        k = max(0, min(k, m - 1))
        ci_low = float(diffs_sorted[k])
        ci_high = float(diffs_sorted[m - 1 - k])
        test_name = "Mann-Whitney U Test (Hai mẫu độc lập)"
        stat_name = "U-thống kê"
        w_stat = float(u_stat)
    else:
        t_by_s = sub_t.groupby("Subject")["Tmax"].first()
        r_by_s = sub_r.groupby("Subject")["Tmax"].first()
        common = t_by_s.index.intersection(r_by_s.index)

        if len(common) < 3:
            return {"is_valid": False, "summary_df": pd.DataFrame()}

        t_arr = t_by_s.loc[common].to_numpy(dtype=float)
        r_arr = r_by_s.loc[common].to_numpy(dtype=float)
        diff_arr = t_arr - r_arr
        n = len(diff_arr)

        walsh = []
        for i in range(n):
            for j in range(i, n):
                walsh.append((diff_arr[i] + diff_arr[j]) / 2.0)
        walsh = np.sort(np.asarray(walsh))
        m = len(walsh)
        hl_est = float(np.median(walsh))

        try:
            nonzero_diffs = diff_arr[diff_arr != 0.0]
            if len(nonzero_diffs) == 0:
                w_stat, p_val = 0.0, 1.0
            else:
                w_res = stats.wilcoxon(t_arr, r_arr, zero_method="wilcox", alternative="two-sided")
                w_stat, p_val = float(w_res.statistic), float(w_res.pvalue)
        except Exception:
            w_stat, p_val = np.nan, np.nan

        alpha = 1.0 - confidence_level
        z = float(stats.norm.ppf(1.0 - alpha / 2.0))
        mean_w = n * (n + 1) / 4.0
        var_w = n * (n + 1) * (2 * n + 1) / 24.0
        sd_w = np.sqrt(var_w)
        k = int(np.floor(mean_w - z * sd_w))
        k = max(0, min(k, m - 1))
        ci_low = float(walsh[k])
        ci_high = float(walsh[m - 1 - k])
        test_name = "Wilcoxon Signed-Rank Test (Cặp ghép)"
        stat_name = "W-thống kê"

    p_str = f"p = {p_val:.4f}" if np.isfinite(p_val) else "N/A"
    concl_str = "Có khác biệt ý nghĩa thống kê (p < 0.05)" if (np.isfinite(p_val) and p_val < 0.05) else "Không có khác biệt ý nghĩa thống kê (p ≥ 0.05)"

    summary_rows = [
        {"Chỉ tiêu Thống kê Phi tham số": "Trung vị Tmax Thuốc Thử (T) [Khoảng Min - Max]", "Giá trị": f"{med_t:.2f} h [{min_t:.2f} – {max_t:.2f} h]"},
        {"Chỉ tiêu Thống kê Phi tham số": "Trung vị Tmax Thuốc Đối chiếu (R) [Khoảng Min - Max]", "Giá trị": f"{med_r:.2f} h [{min_r:.2f} – {max_r:.2f} h]"},
        {"Chỉ tiêu Thống kê Phi tham số": "Hiệu số Trung vị Trực tiếp (Median difference)", "Giá trị": f"{med_t - med_r:+.2f} h"},
        {"Chỉ tiêu Thống kê Phi tham số": "Ước lượng Điểm Hodges-Lehmann (HL Point Estimate)", "Giá trị": f"{hl_est:+.2f} h"},
        {"Chỉ tiêu Thống kê Phi tham số": f"Khoảng Tin cậy Phi tham số {int(confidence_level * 100)}% Hodges-Lehmann", "Giá trị": f"[{ci_low:+.2f} h, {ci_high:+.2f} h]"},
        {"Chỉ tiêu Thống kê Phi tham số": f"Kiểm định Ý nghĩa ({test_name})", "Giá trị": f"{stat_name} = {w_stat:.1f}, {p_str}"},
        {"Chỉ tiêu Thống kê Phi tham số": "Kết luận Khác biệt Tmax (Mức ý nghĩa alpha = 0.05)", "Giá trị": concl_str},
    ]

    return {
        "is_valid": True,
        "summary_df": pd.DataFrame(summary_rows),
        "median_t": med_t,
        "range_t": (min_t, max_t),
        "median_r": med_r,
        "range_r": (min_r, max_r),
        "hl_est": hl_est,
        "ci90": (ci_low, ci_high),
        "w_stat": w_stat,
        "p_val": p_val,
        "test_name": test_name,
    }


def detect_pk_outliers(
    df_trial_nca: pd.DataFrame,
    endpoint_col: str,
    studentized_threshold: float = 3.0,
    study_design: str = "2x2 Crossover (TR / RT)",
    regulatory_mode: str = "US FDA (ICH M13A / FDA Guidance)",
) -> Dict[str, Any]:
    """
    Nhận diện Sai số Thô & Phân tích Độ nhạy (Outlier Detection & Sensitivity Analysis) theo EMA (Section 4.1.10) & US FDA:
    - Tính Phần dư Chuẩn hóa Ngoại hóa (Studentized Residuals r) từ mô hình tuyến tính OLS.
    - Tiêu chí Hàng rào Khoảng Tứ phân vị Tukey (Tukey's IQR Fences: 1.5xIQR và 3.0xIQR) trên hiệu số nội cá thể.
    - Cảnh báo đối tượng nghi ngờ ngoại lai (|r| > 3.0 hoặc vi phạm Tukey 3.0xIQR).
    - Lập Bảng Chẩn đoán Ngoại lai và Bảng Phân tích Độ nhạy.
    """
    sub = df_trial_nca.dropna(subset=[endpoint_col]).copy()
    sub = sub[sub[endpoint_col] > 0.0]

    if len(sub) < 6:
        return {
            "has_outliers": False,
            "n_outliers": 0,
            "outlier_subjects": [],
            "diagnostics_df": pd.DataFrame(),
            "sensitivity_df": pd.DataFrame(),
        }

    sub["ln_val"] = np.log(sub[endpoint_col].to_numpy(dtype=float))
    des_str = str(study_design)

    if "Parallel" in des_str:
        n_obs = len(sub)
        y_vec = sub["ln_val"].to_numpy(dtype=float)
        trt_col = (sub["Treatment"] == "T").astype(float).to_numpy()
        X = np.column_stack([np.ones(n_obs), trt_col])
        rank = 2
        beta, _, _, _ = np.linalg.lstsq(X, y_vec, rcond=None)
        y_hat = X @ beta
        residuals = y_vec - y_hat
        df_e = max(n_obs - rank, 1)
        s2 = np.sum(residuals ** 2) / df_e
        s = np.sqrt(s2)
        try:
            xtx_inv = np.linalg.pinv(X.T @ X)
            h = np.sum((X @ xtx_inv) * X, axis=1)
        except Exception:
            h = np.full(n_obs, rank / max(n_obs, 1))
        h = np.clip(h, 0.0, 0.999)
        denom = np.maximum(s * np.sqrt(np.maximum(1.0 - h, 1e-12)), 1e-12)
        std_residuals = residuals / denom

        flag_col = [
            "Suspected Outlier (|r| > 3.0)" if abs(r) > studentized_threshold
            else ("Potential Outlier (|r| > 2.5)" if abs(r) > 2.5 else "Normal")
            for r in std_residuals
        ]
        sub["y_hat"] = y_hat
        sub["residual"] = residuals
        sub["std_residual"] = std_residuals
        sub["Flag_Studentized"] = flag_col
        sub["Flag_Tukey_IQR"] = "N/A (Parallel)"

        outlier_rows = sub[sub["Flag_Studentized"] == "Suspected Outlier (|r| > 3.0)"]
        outlier_subjects = sorted(outlier_rows["Subject"].unique().tolist())
    else:
        subj_trt = sub.groupby("Subject")["Treatment"].nunique()
        paired_subjs = subj_trt[subj_trt >= 2].index.tolist()
        sub_paired = sub[sub["Subject"].isin(paired_subjs)].copy()

        if len(paired_subjs) < 3:
            return {
                "has_outliers": False,
                "n_outliers": 0,
                "outlier_subjects": [],
                "diagnostics_df": pd.DataFrame(),
                "sensitivity_df": pd.DataFrame(),
            }

        n_obs = len(sub_paired)
        y_vec = sub_paired["ln_val"].to_numpy(dtype=float)
        trt_col = (sub_paired["Treatment"] == "T").astype(float).to_numpy()
        per_dummies = pd.get_dummies(sub_paired["Period"], drop_first=True, dtype=float).to_numpy()
        subj_dummies = pd.get_dummies(sub_paired["Subject"], drop_first=True, dtype=float).to_numpy()

        X = np.column_stack([np.ones(n_obs), trt_col, per_dummies, subj_dummies])
        p = X.shape[1]

        beta, _, rank, _ = np.linalg.lstsq(X, y_vec, rcond=None)
        y_hat = X @ beta
        residuals = y_vec - y_hat
        df_e = max(n_obs - rank, 1)
        s2 = np.sum(residuals ** 2) / df_e
        s = np.sqrt(s2)

        try:
            xtx_inv = np.linalg.pinv(X.T @ X)
            h = np.sum((X @ xtx_inv) * X, axis=1)
        except Exception:
            h = np.full(n_obs, rank / max(n_obs, 1))

        h = np.clip(h, 0.0, 0.999)
        denom = np.maximum(s * np.sqrt(np.maximum(1.0 - h, 1e-12)), 1e-12)
        std_residuals = residuals / denom

        flag_col = [
            "Suspected Outlier (|r| > 3.0)" if abs(r) > studentized_threshold
            else ("Potential Outlier (|r| > 2.5)" if abs(r) > 2.5 else "Normal")
            for r in std_residuals
        ]
        sub_paired["y_hat"] = y_hat
        sub_paired["residual"] = residuals
        sub_paired["std_residual"] = std_residuals
        sub_paired["Flag_Studentized"] = flag_col

        wide_t = sub_paired[sub_paired["Treatment"] == "T"].groupby("Subject")["ln_val"].first()
        wide_r = sub_paired[sub_paired["Treatment"] == "R"].groupby("Subject")["ln_val"].first()
        common_sub = wide_t.index.intersection(wide_r.index)
        diff_s = wide_t.loc[common_sub] - wide_r.loc[common_sub]

        q1 = float(diff_s.quantile(0.25))
        q3 = float(diff_s.quantile(0.75))
        iqr = q3 - q1
        tukey_low = q1 - 1.5 * iqr
        tukey_high = q3 + 1.5 * iqr
        tukey_severe_low = q1 - 3.0 * iqr
        tukey_severe_high = q3 + 3.0 * iqr

        tukey_flag_map = {}
        for s_id, d_val in diff_s.items():
            if d_val < tukey_severe_low or d_val > tukey_severe_high:
                tukey_flag_map[s_id] = "Extreme Outlier (3.0×IQR)"
            elif d_val < tukey_low or d_val > tukey_high:
                tukey_flag_map[s_id] = "Mild Outlier (1.5×IQR)"
            else:
                tukey_flag_map[s_id] = "Normal"

        sub_paired["Flag_Tukey_IQR"] = sub_paired["Subject"].map(tukey_flag_map).fillna("Normal")
        sub = sub_paired

        outlier_rows = sub[
            (sub["Flag_Studentized"] == "Suspected Outlier (|r| > 3.0)")
            | (sub["Flag_Tukey_IQR"] == "Extreme Outlier (3.0×IQR)")
        ]
        outlier_subjects = sorted(outlier_rows["Subject"].unique().tolist())

    has_outliers = len(outlier_subjects) > 0

    diag_df = pd.DataFrame({
        "Cá thể (Subject)": sub["Subject"],
        "Trình tự (Sequence)": sub["Sequence"] if "Sequence" in sub.columns else "N/A",
        "Thời kỳ (Period)": sub["Period"],
        "Chế phẩm (Treatment)": sub["Treatment"],
        f"Giá trị Quan sát {endpoint_col}": sub[endpoint_col].round(3),
        "Giá trị Dự đoán": np.exp(sub["y_hat"]).round(3),
        "Phần dư (Residual)": sub["residual"].round(4),
        "Phần dư Chuẩn hóa (Studentized r)": sub["std_residual"].round(3),
        "Cảnh báo Studentized (|r| > 3.0)": sub["Flag_Studentized"],
        "Cảnh báo Tukey IQR (Hiệu số T-R)": sub["Flag_Tukey_IQR"],
    })

    # Phân tích Độ nhạy (Sensitivity Analysis): BE khi có vs khi loại trừ Outliers
    sens_rows = []
    # 1. Toàn bộ mẫu
    res_all = _analyze_endpoint_single_trial(
        df_trial_nca=df_trial_nca,
        endpoint_col=endpoint_col,
        study_design=study_design,
        regulatory_mode=regulatory_mode,
        skip_outlier_recurse=True,
    )
    sens_rows.append({
        "Kịch bản Đánh giá": "1. Toàn bộ Dữ liệu (All Subjects - Khuyến cáo chuẩn EMA/FDA)",
        "Cỡ mẫu (N)": len(sub["Subject"].unique()),
        "GMR T/R (%)": round(res_all["GMR_pct"], 2) if np.isfinite(res_all["GMR_pct"]) else np.nan,
        "90% CI (%)": f"[{res_all['CI90_lower_pct']:.2f}%, {res_all['CI90_upper_pct']:.2f}%]" if res_all["evaluable"] else "N/A",
        "CV_intra (%)": round(res_all["CV_intra_pct"], 2) if np.isfinite(res_all["CV_intra_pct"]) else np.nan,
        "Kết luận BE": "PASS (ĐẠT)" if res_all["pass_be"] else "FAIL (KHÔNG ĐẠT)",
        "Ghi chú Pháp quy": "Bao gồm toàn bộ đối tượng theo EMA Section 4.1.10",
    })

    if has_outliers:
        clean_df = df_trial_nca[~df_trial_nca["Subject"].isin(outlier_subjects)].copy()
        res_no = _analyze_endpoint_single_trial(
            df_trial_nca=clean_df,
            endpoint_col=endpoint_col,
            study_design=study_design,
            regulatory_mode=regulatory_mode,
            skip_outlier_recurse=True,
        )
        sens_rows.append({
            "Kịch bản Đánh giá": f"2. Loại trừ Cá thể Ngoại lai ({', '.join(outlier_subjects)})",
            "Cỡ mẫu (N)": len(clean_df["Subject"].unique()),
            "GMR T/R (%)": round(res_no["GMR_pct"], 2) if np.isfinite(res_no["GMR_pct"]) else np.nan,
            "90% CI (%)": f"[{res_no['CI90_lower_pct']:.2f}%, {res_no['CI90_upper_pct']:.2f}%]" if res_no["evaluable"] else "N/A",
            "CV_intra (%)": round(res_no["CV_intra_pct"], 2) if np.isfinite(res_no["CV_intra_pct"]) else np.nan,
            "Kết luận BE": "PASS (ĐẠT)" if res_no["pass_be"] else "FAIL (KHÔNG ĐẠT)",
            "Ghi chú Pháp quy": "Đánh giá mức độ nhạy cảm của kết luận BE",
        })

    return {
        "has_outliers": has_outliers,
        "n_outliers": len(outlier_subjects),
        "outlier_subjects": outlier_subjects,
        "diagnostics_df": diag_df,
        "sensitivity_df": pd.DataFrame(sens_rows),
    }


def _replicate_fda_statistics(sub: pd.DataFrame, *, require_test_repeats: bool = False) -> Dict[str, float]:
    """FDA 2026 Appendices F/G: sequence-adjusted subject I/D contrasts.

    Only complete subject contrasts contribute to scaled analyses.  The
    reference variance is MS(D | sequence)/2, not pooled OLS residual MSE.
    """
    rows = []
    for (sequence, subject), group in sub.groupby(["Sequence", "Subject"], sort=False):
        ref = group[group["Treatment"] == "R"].sort_values("Period")["ln_val"].to_numpy()
        test = group[group["Treatment"] == "T"].sort_values("Period")["ln_val"].to_numpy()
        if len(ref) != 2 or len(test) < (2 if require_test_repeats else 1):
            continue
        rows.append({"Sequence": sequence, "Subject": subject,
                     "I": float(np.mean(test) - np.mean(ref)),
                     "D_R": float(ref[0] - ref[1]),
                     "D_T": float(test[0] - test[1]) if len(test) == 2 else np.nan})
    contrasts = pd.DataFrame(rows)
    if contrasts.empty:
        return {}
    counts = contrasts.groupby("Sequence").size()
    if len(counts) < 2 or (counts < 2).any():
        return {}
    df = int(len(contrasts) - len(counts))
    if df < 2:
        return {}
    n_seq = len(counts)
    means = contrasts.groupby("Sequence")["I"].mean()
    estimate = float(means.mean())  # FDA SAS estimate: equal sequence weights.
    ss_i = float(sum(((g["I"] - g["I"].mean()) ** 2).sum()
                     for _, g in contrasts.groupby("Sequence")))
    mse_i = ss_i / df
    se = float(np.sqrt(mse_i * sum(1 / n for n in counts) / n_seq ** 2))

    def within_var(column: str) -> float:
        ss = float(sum(((g[column] - g[column].mean()) ** 2).sum()
                       for _, g in contrasts.groupby("Sequence")))
        return ss / (2.0 * df)

    swr2 = within_var("D_R")
    swt2 = within_var("D_T") if contrasts["D_T"].notna().all() else np.nan
    return {"diff_log": estimate, "se_diff": se, "dof": df,
            "s_wr2": swr2, "s_wt2": swt2, "df_wr": df,
            "df_wt": df if np.isfinite(swt2) else np.nan,
            "n_complete_subjects": len(contrasts)}


def _fda_scaled_upper_bound(diff: float, se: float, s_wr2: float,
                            df_wr: int, df_diff: int, *, nti: bool = False) -> float:
    """Howe Approximation I, FDA May 2026 Appendix F/G (95% upper bound)."""
    if not (df_wr > 0 and df_diff > 0 and s_wr2 > 0 and np.isfinite(se)):
        return np.nan
    theta = (np.log(1.0 / 0.9) / 0.1) ** 2 if nti else (np.log(1.25) / 0.25) ** 2
    tcrit = stats.t.ppf(0.95, df_diff)
    x = diff ** 2 - se ** 2
    boundx = max(abs(diff - tcrit * se), abs(diff + tcrit * se)) ** 2
    y = -theta * s_wr2
    boundy = y * df_wr / stats.chi2.ppf(0.95, df_wr)
    return float(x + y + np.hypot(boundx - x, boundy - y))


def _analyze_endpoint_single_trial(
    df_trial_nca: pd.DataFrame,
    endpoint_col: str,
    study_design: str,
    regulatory_mode: str = "US FDA (ICH M13A / FDA Guidance)",
    enable_rsabe_hvd: bool = False,
    is_nti_drug: bool = False,
    skip_outlier_recurse: bool = False,
    theta_low: Optional[float] = None,
    theta_high: Optional[float] = None,
    include_trial_diagnostics: bool = True,
) -> Dict[str, Any]:
    """
    Phân tích thống kê BE cho 1 thông số PK (Cmax, AUC0-t, hoặc AUC0-inf) trong 1 thử nghiệm ảo:
    - Chuyển đổi log tự nhiên Y = ln(PK)
    - Áp dụng đúng mô hình thống kê theo thiết kế:
      * Parallel: Kiểm định 2 nhóm độc lập trên thang log (df = n_T + n_R - 2)
      * 2x2 Crossover: Mô hình tuyến tính GLM/ANOVA có hiệu ứng Sequence, Period, Treatment và Subject(Sequence)
      * Replicate (TRTR/RTRT, TRR/RTR/RRT): Mô hình hiệu ứng hỗn hợp / tương phản nội cá thể (Within-Subject Contrast)
        kèm ước lượng phương sai nội cá thể của thuốc đối chiếu s_wR^2.
    - Hỗ trợ tiêu chuẩn BE trung bình chuẩn (80.00% - 125.00%), Thuốc có biến thiên cao (HVD: EMA ABEL & FDA RSABE)
      và Thuốc có khoảng trị liệu hẹp (NTI: 90.00% - 111.11%).
    """
    is_ema = "EMA" in str(regulatory_mode).upper()
    sub = df_trial_nca.dropna(subset=[endpoint_col]).copy()
    sub = sub[sub[endpoint_col] > 0.0]

    sub_r = sub[sub["Treatment"] == "R"]
    sub_t = sub[sub["Treatment"] == "T"]

    if len(sub_r) < 2 or len(sub_t) < 2:
        return {
            "evaluable": False,
            "endpoint": endpoint_col,
            "geom_mean_R": np.nan,
            "geom_mean_T": np.nan,
            "GMR_pct": np.nan,
            "CI90_lower_pct": np.nan,
            "CI90_upper_pct": np.nan,
            "CV_intra_pct": np.nan,
            "CV_wR_pct": np.nan,
            "CV_inter_pct": np.nan,
            "lower_limit_pct": 80.0,
            "upper_limit_pct": 125.0,
            "method_used": "NON_EVALUABLE",
            "pass_be": False,
        }

    sub["ln_val"] = np.log(sub[endpoint_col].to_numpy(dtype=float))
    gm_r = float(np.exp(sub[sub["Treatment"] == "R"]["ln_val"].mean()))
    gm_t = float(np.exp(sub[sub["Treatment"] == "T"]["ln_val"].mean()))

    des_str = str(study_design)
    s_wr = np.nan
    cv_wr_pct = np.nan

    if "Parallel" in des_str:
        # Thiết kế song song (Parallel): 2 nhóm cá thể độc lập
        y_t = sub[sub["Treatment"] == "T"]["ln_val"].to_numpy(dtype=float)
        y_r = sub[sub["Treatment"] == "R"]["ln_val"].to_numpy(dtype=float)
        n_t, n_r = len(y_t), len(y_r)
        dof = max(n_t + n_r - 2, 1)
        diff_log = float(np.mean(y_t) - np.mean(y_r))
        s2_pool = float(((n_t - 1) * np.var(y_t, ddof=1) + (n_r - 1) * np.var(y_r, ddof=1)) / dof)
        se_diff = float(np.sqrt(max(s2_pool * (1.0 / n_t + 1.0 / n_r), 1e-12)))
        cv_intra_est = np.nan
        cv_inter_est = lognormal_sigma_to_cv(np.sqrt(max(s2_pool, 0.0)))
    else:
        # Thiết kế Chéo 2x2 (Crossover) hoặc Thiết kế Lặp lại (Replicate)
        # Lập ma trận thiết kế OLS với các hiệu ứng cố định: Subject + Period + Treatment (I(Treatment == 'T'))
        subjects = sorted(sub["Subject"].unique())
        periods = sorted(sub["Period"].unique())

        if len(subjects) < 2 or len(periods) < 2:
            return {
                "evaluable": False,
                "endpoint": endpoint_col,
                "geom_mean_R": gm_r,
                "geom_mean_T": gm_t,
                "GMR_pct": np.nan,
                "CI90_lower_pct": np.nan,
                "CI90_upper_pct": np.nan,
                "CV_intra_pct": np.nan,
                "CV_wR_pct": np.nan,
                "CV_inter_pct": np.nan,
                "lower_limit_pct": 80.0,
                "upper_limit_pct": 125.0,
                "method_used": "NON_EVALUABLE",
                "pass_be": False,
            }

        # Chỉ giữ các cá thể có cả T và R để ước lượng tương phản nội cá thể chính xác
        subj_trt_counts = sub.groupby("Subject")["Treatment"].nunique()
        valid_subjs = subj_trt_counts[subj_trt_counts >= 2].index.tolist()
        sub_paired = sub[sub["Subject"].isin(valid_subjs)].copy()

        if len(valid_subjs) < 2:
            return {
                "evaluable": False,
                "endpoint": endpoint_col,
                "geom_mean_R": gm_r,
                "geom_mean_T": gm_t,
                "GMR_pct": np.nan,
                "CI90_lower_pct": np.nan,
                "CI90_upper_pct": np.nan,
                "CV_intra_pct": np.nan,
                "CV_wR_pct": np.nan,
                "CV_inter_pct": np.nan,
                "lower_limit_pct": 80.0,
                "upper_limit_pct": 125.0,
                "method_used": "NON_EVALUABLE",
                "pass_be": False,
            }

        y_vec = sub_paired["ln_val"].to_numpy(dtype=float)
        trt_col = (sub_paired["Treatment"] == "T").astype(float).to_numpy()

        subj_dummies = pd.get_dummies(sub_paired["Subject"], drop_first=True, dtype=float).to_numpy()
        per_dummies = pd.get_dummies(sub_paired["Period"], drop_first=True, dtype=float).to_numpy()
        x_mat = np.column_stack([np.ones(len(sub_paired)), trt_col, per_dummies, subj_dummies])

        beta_hat, _, rank, _ = np.linalg.lstsq(x_mat, y_vec, rcond=None)
        y_hat = x_mat @ beta_hat
        res_vec = y_vec - y_hat
        dof = max(len(y_vec) - int(rank), 1)
        mse_within = float(np.sum(res_vec ** 2) / dof)

        xtx_inv = np.linalg.pinv(x_mat.T @ x_mat)
        diff_log = float(beta_hat[1])
        se_diff = float(np.sqrt(max(mse_within * xtx_inv[1, 1], 1e-12)))

        cv_intra_est = lognormal_sigma_to_cv(np.sqrt(max(mse_within, 0.0)))
        subj_means = sub_paired.groupby("Subject")["ln_val"].mean().to_numpy(dtype=float)
        var_between = max(float(np.var(subj_means, ddof=1)) - mse_within / len(periods), 0.0)
        cv_inter_est = lognormal_sigma_to_cv(np.sqrt(var_between))

        # Nếu là thiết kế Replicate (Full hoặc Partial Replicate), tính phương sai nội cá thể của Reference (s_wR^2)
        if "Replicate" in des_str:
            r_only = sub_paired[sub_paired["Treatment"] == "R"]
            r_counts = r_only.groupby("Subject")["ln_val"].count()
            rep_r_subjs = r_counts[r_counts >= 2].index.tolist()
            if len(rep_r_subjs) >= 2:
                r_rep_df = r_only[r_only["Subject"].isin(rep_r_subjs)]
                # Phương sai nội cá thể của R gộp qua các trình tự theo hướng dẫn FDA/EMA
                ss_wr = 0.0
                df_wr = 0
                for _, grp_s in r_rep_df.groupby("Subject"):
                    vals_r = grp_s["ln_val"].to_numpy(dtype=float)
                    ss_wr += float(np.sum((vals_r - np.mean(vals_r)) ** 2))
                    df_wr += len(vals_r) - 1
                if df_wr >= 1:
                    s_wr = float(np.sqrt(ss_wr / df_wr))
                    cv_wr_pct = lognormal_sigma_to_cv(s_wr)

    replicate_stats = {}
    if "Replicate" in des_str:
        replicate_stats = _replicate_fda_statistics(
            sub, require_test_repeats=(is_nti_drug and not is_ema)
        )
        if replicate_stats:
            s_wr = float(np.sqrt(max(replicate_stats["s_wr2"], 0.0)))
            cv_wr_pct = lognormal_sigma_to_cv(s_wr)
            if not is_ema:
                # US FDA: contrast estimator and reference variance follow sequence-adjusted I/D analysis (Appendix F/G).
                diff_log = replicate_stats["diff_log"]
                se_diff = replicate_stats["se_diff"]
                dof = replicate_stats["dof"]
            # EMA Method A: retain fixed-effects ANOVA OLS (Subject + Period + Treatment) diff_log, se_diff, dof
            # computed above while keeping s_wr from repeated R replicates for ABEL limit expansion.

    t_crit = float(stats.t.ppf(0.95, dof))
    ci_low_log = diff_log - t_crit * se_diff
    ci_up_log = diff_log + t_crit * se_diff

    gmr_pct = float(100.0 * np.exp(diff_log))
    ci_low_pct = float(100.0 * np.exp(ci_low_log))
    ci_up_pct = float(100.0 * np.exp(ci_up_log))

    # Xác định giới hạn chấp nhận BE và phương pháp đánh giá theo FDA / EMA
    if theta_low is not None and theta_high is not None and theta_low > 0 and theta_high > theta_low:
        lower_lim = float(theta_low)
        upper_lim = float(theta_high)
    elif is_nti_drug and is_ema:
        lower_lim = 90.00
        upper_lim = 111.11
    else:
        lower_lim = 80.00
        upper_lim = 125.00
    method_label = f"Average BE ({lower_lim:.2f}% - {upper_lim:.2f}%)"
    scaled_upper_95 = np.nan
    variance_ratio_upper_90 = np.nan
    regulatory_evaluable = True

    if is_nti_drug:
        if is_ema:
            lower_lim = float(theta_low) if theta_low is not None else 90.00
            upper_lim = float(theta_high) if theta_high is not None else 111.11
            method_label = f"EMA NTI Narrow Limits ({lower_lim:.2f}% - {upper_lim:.2f}%)"
            pass_be = (ci_low_pct >= lower_lim) and (ci_up_pct <= upper_lim)
        else:
            # FDA May 2026 Appendix F: full replicate only, scaled 95% upper
            # bound + ordinary 80-125% ABE + 90% upper CI of sWT/sWR <= 2.5.
            if "Full Replicate" in des_str and bool(replicate_stats):
                lower_lim, upper_lim = 80.00, 125.00
                method_label = "FDA NTI: scaled UCB95 + ABE 80-125 + sWT/sWR UCL90"
                regulatory_evaluable = bool(replicate_stats)
                if regulatory_evaluable:
                    swt2 = replicate_stats["s_wt2"]
                    swr2 = replicate_stats["s_wr2"]
                    regulatory_evaluable = np.isfinite(swt2) and swr2 > 0
                if regulatory_evaluable:
                    scaled_upper_95 = _fda_scaled_upper_bound(
                        diff_log, se_diff, swr2, replicate_stats["df_wr"], dof, nti=True
                    )
                    variance_ratio_upper_90 = float(np.sqrt(
                        (swt2 / swr2) / stats.f.ppf(0.05, replicate_stats["df_wt"], replicate_stats["df_wr"])
                    ))
                    pass_be = bool(np.isfinite(scaled_upper_95) and scaled_upper_95 <= 0.0
                                   and ci_low_pct >= 80.0 and ci_up_pct <= 125.0
                                   and variance_ratio_upper_90 <= 2.5)
                else:
                    pass_be = False
            else:
                # Fallback for FDA NTI when design is not a Full Replicate (e.g. 2x2 Crossover)
                lower_lim = float(theta_low) if theta_low is not None else 90.00
                upper_lim = float(theta_high) if theta_high is not None else 111.11
                method_label = f"FDA NTI Fixed Limits ({lower_lim:.2f}% - {upper_lim:.2f}%)"
                pass_be = (ci_low_pct >= lower_lim) and (ci_up_pct <= upper_lim)
    elif enable_rsabe_hvd and ("Replicate" in des_str) and np.isfinite(s_wr):
        if is_ema:
            # EMA ABEL chỉ áp dụng cho Cmax khi CV_wR > 30% (s_wR > 0.29356); AUC luôn giữ 80.00 - 125.00%
            if endpoint_col == "Cmax" and s_wr > 0.29356:
                s_wr_capped = min(s_wr, 0.47238)  # Giới hạn trần tại CV_wR = 50%
                k_ema = 0.760
                lower_lim = float(100.0 * np.exp(-k_ema * s_wr_capped))
                upper_lim = float(100.0 * np.exp(k_ema * s_wr_capped))
                method_label = f"EMA ABEL Expanded Limits ({lower_lim:.2f}% - {upper_lim:.2f}% + GMR ∈ [80, 125]%)"
                pass_be = (
                    (ci_low_pct >= lower_lim)
                    and (ci_up_pct <= upper_lim)
                    and (80.00 <= gmr_pct <= 125.00)
                )
            else:
                pass_be = (ci_low_pct >= 80.00) and (ci_up_pct <= 125.00)
        else:
            # US FDA RSABE áp dụng khi s_wR >= 0.294 (cho Cmax và AUC)
            if s_wr >= 0.294:
                theta_s = (np.log(1.25) ** 2) / (0.25 ** 2)  # ~ 0.7966
                # FDA May 2026 Appendix G requires 95% UCB (Howe I), not
                # merely the plug-in point estimate or expanded 90% CI.
                if replicate_stats:
                    scaled_upper_95 = _fda_scaled_upper_bound(
                        diff_log, se_diff, replicate_stats["s_wr2"],
                        replicate_stats["df_wr"], dof
                    )
                lower_lim = float(100.0 * np.exp(-np.sqrt(theta_s) * s_wr))
                upper_lim = float(100.0 * np.exp(np.sqrt(theta_s) * s_wr))
                method_label = f"FDA RSABE UCB95 (s_wR={s_wr:.3f}) + GMR 80-125%"
                regulatory_evaluable = bool(replicate_stats) and np.isfinite(scaled_upper_95)
                pass_be = bool(regulatory_evaluable and scaled_upper_95 <= 0.0
                               and 80.00 <= gmr_pct <= 125.00)
            else:
                pass_be = (ci_low_pct >= 80.00) and (ci_up_pct <= 125.00)
    else:
        pass_be = (ci_low_pct >= lower_lim) and (ci_up_pct <= upper_lim)

    # Phân tích ANOVA, Power TOST và Nhận diện Ngoại lai (chỉ cần cho Trial #1 trong đánh giá đa thử nghiệm)
    if include_trial_diagnostics:
        anova_res = compute_crossover_anova(df_trial_nca=sub, endpoint_col=endpoint_col, study_design=study_design)
        n_subjs_count = len(sub["Subject"].unique()) if "Subject" in sub.columns else len(sub)
        cv_for_power = cv_intra_est if np.isfinite(cv_intra_est) else (cv_inter_est if np.isfinite(cv_inter_est) else 15.0)
        gmr_for_power = gmr_pct if (np.isfinite(gmr_pct) and gmr_pct > 0.0) else 95.0
        power_res = compute_power_tost(
            n_subjects=n_subjs_count,
            cv_intra_pct=cv_for_power,
            gmr_pct=gmr_for_power,
            theta_low=lower_lim,
            theta_high=upper_lim,
            alpha=0.05,
            study_design=study_design,
        )
        if not skip_outlier_recurse:
            outlier_res = detect_pk_outliers(
                df_trial_nca=sub,
                endpoint_col=endpoint_col,
                studentized_threshold=3.0,
                study_design=study_design,
                regulatory_mode=regulatory_mode,
            )
        else:
            outlier_res = {}
    else:
        anova_res = {}
        power_res = {}
        outlier_res = {}

    return {
        "evaluable": bool(regulatory_evaluable),
        "endpoint": endpoint_col,
        "geom_mean_R": gm_r,
        "geom_mean_T": gm_t,
        "GMR_pct": gmr_pct,
        "CI90_lower_pct": ci_low_pct,
        "CI90_upper_pct": ci_up_pct,
        "CV_intra_pct": cv_intra_est,
        "CV_wR_pct": cv_wr_pct,
        "CV_inter_pct": cv_inter_est,
        "lower_limit_pct": lower_lim,
        "upper_limit_pct": upper_lim,
        "method_used": method_label,
        "pass_be": bool(pass_be),
        "scaled_criterion_ucb95": scaled_upper_95,
        "swt_swr_ratio_ucb90": variance_ratio_upper_90,
        "replicate_complete_subjects": replicate_stats.get("n_complete_subjects", 0),
        "anova": anova_res,
        "power_tost": power_res,
        "outliers": outlier_res,
    }


def evaluate_regulatory_be_statistics(
    nca_df: pd.DataFrame,
    n_trials_requested: int,
    study_design: str = "2x2 Crossover (TR / RT)",
    regulatory_mode: str = "US FDA (ICH M13A / FDA Guidance)",
    dosage_form_type: str = "Modified-Release (MR)",
    enable_rsabe_hvd: bool = False,
    is_nti_drug: bool = False,
    theta_low: Optional[float] = None,
    theta_high: Optional[float] = None,
) -> Dict[str, Any]:
    """
    Thực hiện phân tích thống kê BE cho toàn bộ các thử nghiệm ảo (Multiple Virtual Trials),
    xác định kết quả từng chỉ tiêu (Cmax, AUC0-t, AUC0-inf), kết quả tổng thể từng thử nghiệm,
    và xác suất đạt tương đương sinh học P(BE) kèm khoảng tin cậy 95% Wilson.
    """
    is_ema = "EMA" in str(regulatory_mode).upper()
    # FDA May 2026 PK-endpoint guidance: IR -> Cmax/AUC0-t;
    # MR -> Cmax/AUC0-t/AUC0-inf. Product-specific partial AUC remains outside
    # this generic engine; EMA/ICH M13A IR uses Cmax/AUC0-t.
    dosage_upper = str(dosage_form_type).upper()
    is_ir = "IMMEDIATE" in dosage_upper or dosage_upper.startswith("IR")
    primary_endpoints = ["Cmax", "AUC0-t"]
    if not is_ema and not is_ir:
        primary_endpoints.append("AUC0-inf")

    if nca_df is None or nca_df.empty:
        return {
            "n_requested": n_trials_requested,
            "n_completed": 0,
            "n_evaluable": 0,
            "n_passing": 0,
            "n_failing": 0,
            "n_non_evaluable": n_trials_requested,
            "P_BE_pct": 0.0,
            "P_BE_ci95_low": 0.0,
            "P_BE_ci95_high": 0.0,
            "P_BE_itt_pct": 0.0,
            "P_BE_itt_ci95_low": 0.0,
            "P_BE_itt_ci95_high": 0.0,
            "realized_cv_intra_cmax_pct": np.nan,
            "realized_cv_intra_auc_pct": np.nan,
            "trial_summary_df": pd.DataFrame(),
            "endpoint_details_df": pd.DataFrame(),
            "trial1_endpoint_df": pd.DataFrame(),
        }

    completed_trials = sorted(nca_df["Trial"].unique())
    n_completed = len(completed_trials)
    n_evaluable = 0
    n_passing = 0
    n_failing = 0

    trial_rows: List[Dict[str, Any]] = []
    endpoint_rows: List[Dict[str, Any]] = []
    trial1_ep_res_map: Dict[str, Dict[str, Any]] = {}

    for tr_id in completed_trials:
        sub_tr = nca_df[nca_df["Trial"] == tr_id]
        ep_res_map: Dict[str, Dict[str, Any]] = {}
        for ep in ["Cmax", "AUC0-t", "AUC0-inf"]:
            res_ep = _analyze_endpoint_single_trial(
                df_trial_nca=sub_tr,
                endpoint_col=ep,
                study_design=study_design,
                regulatory_mode=regulatory_mode,
                enable_rsabe_hvd=enable_rsabe_hvd,
                is_nti_drug=is_nti_drug,
                theta_low=theta_low,
                theta_high=theta_high,
                include_trial_diagnostics=(tr_id == completed_trials[0]),
            )
            ep_res_map[ep] = res_ep
            endpoint_rows.append(
                {
                    "Trial": int(tr_id),
                    "Thông số PK": ep,
                    "Bắt buộc Chính (Primary)": "Có (Primary)" if ep in primary_endpoints else "Phụ (Secondary)",
                    "Geom Mean R": round(res_ep["geom_mean_R"], 4) if np.isfinite(res_ep["geom_mean_R"]) else np.nan,
                    "Geom Mean T": round(res_ep["geom_mean_T"], 4) if np.isfinite(res_ep["geom_mean_T"]) else np.nan,
                    "GMR T/R (%)": round(res_ep["GMR_pct"], 2) if np.isfinite(res_ep["GMR_pct"]) else np.nan,
                    "90% CI Cận Dưới (%)": round(res_ep["CI90_lower_pct"], 2) if np.isfinite(res_ep["CI90_lower_pct"]) else np.nan,
                    "90% CI Cận Trên (%)": round(res_ep["CI90_upper_pct"], 2) if np.isfinite(res_ep["CI90_upper_pct"]) else np.nan,
                    "CV_intra (%)": round(res_ep["CV_intra_pct"], 2) if np.isfinite(res_ep["CV_intra_pct"]) else np.nan,
                    "CV_wR (%)": round(res_ep["CV_wR_pct"], 2) if np.isfinite(res_ep["CV_wR_pct"]) else np.nan,
                    "CV_inter (%)": round(res_ep["CV_inter_pct"], 2) if np.isfinite(res_ep["CV_inter_pct"]) else np.nan,
                    "Khoảng Chấp nhận (%)": f"{res_ep['lower_limit_pct']:.2f}% – {res_ep['upper_limit_pct']:.2f}%",
                    "Phương pháp Thống kê": res_ep["method_used"],
                    "FDA scaled UCB 95%": res_ep.get("scaled_criterion_ucb95", np.nan),
                    "FDA sWT/sWR UCL 90%": res_ep.get("swt_swr_ratio_ucb90", np.nan),
                    "Số cá thể replicate hợp lệ": res_ep.get("replicate_complete_subjects", 0),
                    "Kết luận Chỉ tiêu": "PASS (ĐẠT)" if res_ep["pass_be"] else ("FAIL (KHÔNG ĐẠT)" if res_ep["evaluable"] else "NON-EVALUABLE"),
                }
            )

        # Kiểm tra thử nghiệm có đánh giá được cho mọi chỉ tiêu chính không
        prim_eval = all(ep_res_map[ep]["evaluable"] for ep in primary_endpoints)
        if not prim_eval:
            overall_status = "NON-EVALUABLE"
        else:
            n_evaluable += 1
            # Quy tắc nghiêm ngặt: Thử nghiệm chỉ PASS khi TẤT CẢ các chỉ tiêu chính đều PASS
            all_prim_pass = all(ep_res_map[ep]["pass_be"] for ep in primary_endpoints)
            if all_prim_pass:
                n_passing += 1
                overall_status = "PASS"
            else:
                n_failing += 1
                overall_status = "FAIL"

        if tr_id == completed_trials[0]:
            trial1_ep_res_map = ep_res_map

        c_res = ep_res_map["Cmax"]
        a_res = ep_res_map["AUC0-t"]
        ai_res = ep_res_map["AUC0-inf"]

        trial_rows.append(
            {
                "Trial": int(tr_id),
                "GMR Cmax (%)": round(c_res["GMR_pct"], 2) if np.isfinite(c_res["GMR_pct"]) else np.nan,
                "90% CI Cmax (%)": f"[{c_res['CI90_lower_pct']:.2f}, {c_res['CI90_upper_pct']:.2f}]" if c_res["evaluable"] else "N/A",
                "Kết quả Cmax": "PASS" if c_res["pass_be"] else ("FAIL" if c_res["evaluable"] else "N/A"),
                "GMR AUC0-t (%)": round(a_res["GMR_pct"], 2) if np.isfinite(a_res["GMR_pct"]) else np.nan,
                "90% CI AUC0-t (%)": f"[{a_res['CI90_lower_pct']:.2f}, {a_res['CI90_upper_pct']:.2f}]" if a_res["evaluable"] else "N/A",
                "Kết quả AUC0-t": "PASS" if a_res["pass_be"] else ("FAIL" if a_res["evaluable"] else "N/A"),
                "Kết quả AUC0-inf": "PASS" if ai_res["pass_be"] else ("FAIL" if ai_res["evaluable"] else "N/A"),
                "Kết luận Chung Thử nghiệm": overall_status,
            }
        )

    n_req = max(int(n_trials_requested), 1)
    n_non_eval = max(int(n_trials_requested) - n_evaluable, 0)
    z = 1.95996

    def _wilson_ci(k_pass: int, n_tot: int) -> Tuple[float, float]:
        if n_tot <= 0:
            return 0.0, 0.0
        p_hat_loc = k_pass / n_tot
        denom_loc = 1.0 + (z ** 2) / n_tot
        center_loc = (p_hat_loc + (z ** 2) / (2.0 * n_tot)) / denom_loc
        half_loc = (z * np.sqrt((p_hat_loc * (1.0 - p_hat_loc) + (z ** 2) / (4.0 * n_tot)) / n_tot)) / denom_loc
        return float(max(0.0, (center_loc - half_loc) * 100.0)), float(min(100.0, (center_loc + half_loc) * 100.0))

    if n_evaluable > 0:
        p_be = float((n_passing / n_evaluable) * 100.0)
        p_hat = n_passing / n_evaluable
        ci_low, ci_high = _wilson_ci(n_passing, n_evaluable)
    else:
        p_be, ci_low, ci_high = 0.0, 0.0, 0.0
        p_hat = 0.0

    p_be_itt = float((n_passing / n_req) * 100.0) if n_trials_requested > 0 else 0.0
    ci_itt_low, ci_itt_high = _wilson_ci(n_passing, n_req) if n_trials_requested > 0 else (0.0, 0.0)

    ep_df = pd.DataFrame(endpoint_rows)
    realized_cv_cmax = np.nan
    realized_cv_auc = np.nan
    if not ep_df.empty and "CV_intra (%)" in ep_df.columns:
        c_cv = pd.to_numeric(ep_df.loc[ep_df["Thông số PK"] == "Cmax", "CV_intra (%)"], errors="coerce").dropna()
        a_cv = pd.to_numeric(ep_df.loc[ep_df["Thông số PK"] == "AUC0-t", "CV_intra (%)"], errors="coerce").dropna()
        if not c_cv.empty:
            realized_cv_cmax = round(float(c_cv.median()), 2)
        if not a_cv.empty:
            realized_cv_auc = round(float(a_cv.median()), 2)
    tr1_df = ep_df[ep_df["Trial"] == completed_trials[0]].copy() if completed_trials else pd.DataFrame()

    # Phân tích phi tham số Tmax cho Thử nghiệm #1
    trial1_id = completed_trials[0] if completed_trials else None
    tmax_nonpar_res: Dict[str, Any] = {}
    if trial1_id is not None:
        sub_tr1 = nca_df[nca_df["Trial"] == trial1_id]
        tmax_nonpar_res = analyze_tmax_nonparametric(
            df_trial_nca=sub_tr1,
            confidence_level=0.90,
            study_design=study_design,
        )

    all_endpoints = ["Cmax", "AUC0-t", "AUC0-inf"]
    trial1_anova = {ep: trial1_ep_res_map[ep].get("anova", {}) for ep in all_endpoints if ep in trial1_ep_res_map}
    trial1_power = {ep: trial1_ep_res_map[ep].get("power_tost", {}) for ep in all_endpoints if ep in trial1_ep_res_map}
    trial1_outliers = {ep: trial1_ep_res_map[ep].get("outliers", {}) for ep in all_endpoints if ep in trial1_ep_res_map}

    return {
        "regulatory_mode": regulatory_mode,
        "dosage_form_type": dosage_form_type,
        "primary_endpoints": primary_endpoints,
        "n_requested": int(n_trials_requested),
        "n_completed": int(n_completed),
        "n_evaluable": int(n_evaluable),
        "n_passing": int(n_passing),
        "n_failing": int(n_failing),
        "n_non_evaluable": int(n_non_eval),
        "P_BE_pct": round(p_be, 2),
        "P_BE_mcse_pct": (100 * np.sqrt(p_hat * (1 - p_hat) / n_evaluable)
                          if n_evaluable else np.nan),
        "P_BE_ci95_low": round(ci_low, 2),
        "P_BE_ci95_high": round(ci_high, 2),
        "P_BE_itt_pct": round(p_be_itt, 2),
        "P_BE_itt_ci95_low": round(ci_itt_low, 2),
        "P_BE_itt_ci95_high": round(ci_itt_high, 2),
        "realized_cv_intra_cmax_pct": realized_cv_cmax,
        "realized_cv_intra_auc_pct": realized_cv_auc,
        "trial_summary_df": pd.DataFrame(trial_rows),
        "endpoint_details_df": ep_df,
        "trial1_endpoint_df": tr1_df,
        "trial1_anova": trial1_anova,
        "trial1_power_tost": trial1_power,
        "trial1_outliers": trial1_outliers,
        "trial1_tmax_nonpar": tmax_nonpar_res,
    }


def run_vbe_sensitivity_grid(
    df_clean: pd.DataFrame,
    r_model_info: Dict[str, Any],
    t_model_info: Dict[str, Any],
    locked_ivivc: Dict[str, Any],
    locked_uir_model: Dict[str, Any],
    n_subjects: int = 24,
    study_design: str = "2x2 Crossover (TR / RT)",
    regulatory_mode: str = "US FDA (ICH M13A / FDA Guidance)",
    dose_mg: float = 100.0,
    base_cv_intra: float = 12.0,
    base_cv_inter: float = 20.0,
    n_trials_per_scenario: int = 5,
    seed: int = 9000,
) -> pd.DataFrame:
    """
    Chạy phân tích độ nhạy (Sensitivity Analysis) đánh giá sự thay đổi của P(BE) và GMR
    khi thay đổi: (1) Độ biến thiên hòa tan In Vitro, (2) CV nội cá thể (Intra-subject CV), và (3) CV liên cá thể (Inter-subject CV).
    """
    scenarios = [
        ("Kịch bản Cơ sở (Baseline)", 1.0, base_cv_intra, base_cv_inter),
        ("Giảm Biến thiên Hòa tan (0.5× CV_diss)", 0.5, base_cv_intra, base_cv_inter),
        ("Tăng Biến thiên Hòa tan (1.8× CV_diss)", 1.8, base_cv_intra, base_cv_inter),
        ("Biến thiên Nội cá thể Thấp (CV_intra = 8%)", 1.0, 8.0, base_cv_inter),
        ("Biến thiên Nội cá thể Cao (CV_intra = 24%)", 1.0, 24.0, base_cv_inter),
        ("Biến thiên Liên cá thể Cao (CV_inter = 35%)", 1.0, base_cv_intra, 35.0),
    ]

    sens_rows = []
    for idx, (label, diss_mult, c_intra, c_inter) in enumerate(scenarios):
        sim = simulate_vbe_trials_with_ivivc(
            df_clean=df_clean,
            r_model_info=r_model_info,
            t_model_info=t_model_info,
            locked_ivivc=locked_ivivc,
            locked_uir_model=locked_uir_model,
            n_subjects=n_subjects,
            study_design=study_design,
            n_trials=n_trials_per_scenario,
            dose_mg=dose_mg,
            cv_inter_pct=c_inter,
            cv_intra_pct=c_intra,
            diss_cv_multiplier=diss_mult,
            seed=seed + idx * 500,
        )
        nca = compute_vbe_individual_nca(sim["full_cplasma_df"])
        stats_res = evaluate_regulatory_be_statistics(
            nca_df=nca,
            n_trials_requested=n_trials_per_scenario,
            study_design=study_design,
            regulatory_mode=regulatory_mode,
        )
        ts = stats_res["trial_summary_df"]
        mean_gmr_cmax = float(ts["GMR Cmax (%)"].mean()) if not ts.empty else np.nan
        mean_gmr_auc = float(ts["GMR AUC0-t (%)"].mean()) if not ts.empty else np.nan
        sens_rows.append(
            {
                "Kịch bản Phân tích Độ nhạy": label,
                "Hệ số CV Hòa tan": f"{diss_mult:.1f}×",
                "CV Nội cá thể (%)": round(c_intra, 1),
                "CV Liên cá thể (%)": round(c_inter, 1),
                "GMR Cmax TB (%)": round(mean_gmr_cmax, 2) if np.isfinite(mean_gmr_cmax) else np.nan,
                "GMR AUC0-t TB (%)": round(mean_gmr_auc, 2) if np.isfinite(mean_gmr_auc) else np.nan,
                "Số thử nghiệm Đạt / Tổng": f"{stats_res['n_passing']} / {stats_res['n_evaluable']}",
                "Ước lượng P(BE) (%)": stats_res["P_BE_pct"],
            }
        )

    return pd.DataFrame(sens_rows)
