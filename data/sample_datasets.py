"""
Bộ Dữ liệu Mẫu Chuẩn có Tính Nhất quán Toán học Nội tại (Ground-Truth Synthetic PK/IVIVC Datasets).
Tuân thủ đặc tả Mục 6 của tài liệu thiết kế:
- Tham chiếu IV Bolus (Liều 100 mg): Mô hình 2 ngăn chuẩn (Vc = 10 L, k10 = 0.25 h^-1, k12 = 0.40 h^-1, k21 = 0.30 h^-1,
  tương ứng lambda1 = 0.80 h^-1, lambda2 = 0.15 h^-1).
- 3 Công thức giải phóng kéo dài (ER) dùng xây dựng IVIVC (Liều 100 mg):
  + Công thức A (Chậm): Weibull (alpha = 18.0, beta = 1.25, Fmax = 98%)
  + Công thức B (Trung bình): Weibull (alpha = 8.5, beta = 1.20, Fmax = 99%)
  + Công thức C (Nhanh): Weibull (alpha = 3.5, beta = 1.15, Fmax = 100%)
- Quy luật IVIVC ẩn (Ground-Truth Link):
  + Co giãn thời gian Levy Plot: t_vivo = 0.20 + 1.35 * t_vitro
  + Tương quan Level A: %F_abs(t_vivo) = 0.98 * %F_diss(t_vitro) + 1.0% (chuẩn hóa về [0%, 100%])
  + Sinh khả dụng tuyệt đối: F = 0.85
  + Tích phân chập chính xác với UIR(t) của Tab 1 để tạo dữ liệu C_plasma cho Tab 2, Tab 5 và Tab 6.
"""

from typing import Dict, Any
import numpy as np
import pandas as pd


# Thông số Ground-Truth của mô hình 2 ngăn tham chiếu (Vc = 10 L, k10 = 0.25, k12 = 0.40, k21 = 0.30)
_SUM_K = 0.25 + 0.40 + 0.30
_PROD_K = 0.25 * 0.30
_DISC_K = np.sqrt(_SUM_K ** 2 - 4.0 * _PROD_K)
_L1 = 0.5 * (_SUM_K + _DISC_K)
_L2 = 0.5 * (_SUM_K - _DISC_K)

GROUND_TRUTH_IV_PARAMS = {
    "dose_mg": 100.0,
    "Vc_L": 10.0,
    "k10": 0.25,
    "k12": 0.40,
    "k21": 0.30,
    "lambda1": float(_L1),
    "lambda2": float(_L2),
    "c1_unit": float((_L1 - 0.30) / (10.0 * (_L1 - _L2))),
    "c2_unit": float((0.30 - _L2) / (10.0 * (_L1 - _L2))),
}

GROUND_TRUTH_IVIVC_LINK = {
    "levy_a": 0.20,       # Time-shift a (h)
    "levy_b": 1.35,       # Time-scale b
    "level_a_slope": 0.98,
    "level_a_intercept": 1.0,
    "F_bioavail": 0.85,
    "oral_dose_mg": 100.0,
}

FORMULATION_SPECS = {
    "Công thức A (Chậm)": {"alpha": 18.0, "beta": 1.25, "Fmax": 98.0, "Tlag": 0.0, "code": "Slow"},
    "Công thức B (Trung bình)": {"alpha": 8.5, "beta": 1.20, "Fmax": 99.0, "Tlag": 0.0, "code": "Medium"},
    "Công thức C (Nhanh)": {"alpha": 3.5, "beta": 1.15, "Fmax": 100.0, "Tlag": 0.0, "code": "Fast"},
}

EXTERNAL_VAL_SPEC = {
    "name": "Lô Ngoại 1 (Trung bình - Nhanh)",
    "alpha": 5.5,
    "beta": 1.18,
    "Fmax": 99.5,
    "Tlag": 0.0,
    "dose_mg": 100.0,
}

EXTERNAL_VAL_SPECS = {
    "Lô Ngoại 1 (Trung bình - Nhanh)": {
        "alpha": 5.5,
        "beta": 1.18,
        "Fmax": 99.5,
        "Tlag": 0.0,
        "dose_mg": 100.0,
        "seed": 305,
    },
    "Lô Ngoại 2 (Trung bình - Chậm)": {
        "alpha": 12.5,
        "beta": 1.22,
        "Fmax": 98.5,
        "Tlag": 0.0,
        "dose_mg": 100.0,
        "seed": 306,
    },
}


def weibull_dissolution(t: np.ndarray, alpha: float, beta: float, fmax: float = 100.0, tlag: float = 0.0) -> np.ndarray:
    """Tính % hòa tan theo phương trình Weibull: F_diss(t) = Fmax * [1 - exp(-((t - Tlag)^beta) / alpha)]."""
    t = np.asarray(t, dtype=float)
    dt = np.maximum(t - tlag, 0.0)
    val = fmax * (1.0 - np.exp(-(dt ** beta) / alpha))
    val[t <= tlag] = 0.0
    return val


def ground_truth_uir(t: np.ndarray) -> np.ndarray:
    """Hàm đáp ứng xung đơn vị c_delta(t) [mg/L trên mỗi 1 mg thuốc vào tuần hoàn]."""
    t = np.asarray(t, dtype=float)
    c1 = GROUND_TRUTH_IV_PARAMS["c1_unit"]
    c2 = GROUND_TRUTH_IV_PARAMS["c2_unit"]
    l1 = GROUND_TRUTH_IV_PARAMS["lambda1"]
    l2 = GROUND_TRUTH_IV_PARAMS["lambda2"]
    res = c1 * np.exp(-l1 * np.maximum(t, 0.0)) + c2 * np.exp(-l2 * np.maximum(t, 0.0))
    res[t < 0] = 0.0
    return res


def simulate_ground_truth_oral_profile(
    alpha: float,
    beta: float,
    fmax: float,
    tlag: float = 0.0,
    dose_mg: float = 100.0,
    t_sample: np.ndarray = None,
    noise_seed: int = None,
    noise_cv: float = 0.008,
) -> pd.DataFrame:
    """
    Mô phỏng chính xác đường cong nồng độ máu C_plasma(t) từ thông số hòa tan Weibull
    thông qua quy luật IVIVC ẩn (Levy Plot + Level A + Phép chập với UIR).
    """
    if t_sample is None:
        t_sample = np.array([0.0, 0.5, 1.0, 1.5, 2.0, 3.0, 4.0, 6.0, 8.0, 10.0, 12.0, 16.0, 20.0, 24.0, 30.0, 36.0])

    dt = 0.01
    t_max_grid = max(float(np.max(t_sample)), 36.0)
    t_vivo_grid = np.arange(0.0, t_max_grid + dt, dt)

    a = GROUND_TRUTH_IVIVC_LINK["levy_a"]
    b = GROUND_TRUTH_IVIVC_LINK["levy_b"]
    slope = GROUND_TRUTH_IVIVC_LINK["level_a_slope"]
    intercept = GROUND_TRUTH_IVIVC_LINK["level_a_intercept"]
    f_bio = GROUND_TRUTH_IVIVC_LINK["F_bioavail"]

    # Quy đổi ngược t_vivo -> t_vitro = (t_vivo - a) / b
    t_vitro_equiv = np.maximum((t_vivo_grid - a) / b, 0.0)
    f_diss_grid = weibull_dissolution(t_vitro_equiv, alpha=alpha, beta=beta, fmax=fmax, tlag=tlag)

    # Áp dụng phương trình Level A khi t_vivo >= a, chuyển tiếp mượt từ 0 -> a
    f_abs_pct = slope * f_diss_grid + intercept
    mask_pre = t_vivo_grid < a
    if np.any(mask_pre) and a > 0:
        val_at_a = intercept
        f_abs_pct[mask_pre] = val_at_a * (t_vivo_grid[mask_pre] / a) ** 2
    f_abs_pct[0] = 0.0
    f_abs_pct = np.clip(f_abs_pct, 0.0, 100.0)
    f_abs_pct = np.maximum.accumulate(f_abs_pct)

    # Lượng thuốc hấp thu tích lũy A_abs(t) [mg]
    a_abs_mg = dose_mg * f_bio * (f_abs_pct / 100.0)
    r_in = np.gradient(a_abs_mg, dt)
    r_in = np.maximum(r_in, 0.0)

    uir_grid = ground_truth_uir(t_vivo_grid)
    c_conv = np.convolve(r_in, uir_grid)[: len(t_vivo_grid)] * dt
    c_sample = np.interp(t_sample, t_vivo_grid, c_conv)
    c_sample[t_sample <= 0] = 0.0

    if noise_seed is not None and noise_cv > 0:
        rng = np.random.default_rng(noise_seed)
        noise = 1.0 + rng.normal(0.0, noise_cv, size=len(c_sample))
        noise[0] = 1.0
        c_sample = np.maximum(c_sample * noise, 0.0)

    return pd.DataFrame(
        {
            "Thời gian (h)": np.round(t_sample, 2),
            "Nồng độ (mg/L)": np.round(c_sample, 4),
        }
    )


def get_demo_iv_dataframe(route: str = "IV Bolus") -> pd.DataFrame:
    """
    Trả về bảng dữ liệu mẫu cho Tab 1 (Tham chiếu IV Bolus / IV Infusion / Oral Solution).
    Với IV Bolus: Liều 100 mg, mô hình 2 ngăn chuẩn (Vc=10 L, k10=0.25, k12=0.40, k21=0.30)
    cộng nhiễu thực nghiệm rất nhỏ để 2 ngăn đạt AIC thấp nhất tuyệt đối.
    """
    t = np.array([0.25, 0.50, 0.75, 1.0, 1.5, 2.0, 3.0, 4.0, 6.0, 8.0, 12.0, 16.0, 24.0])
    dose = GROUND_TRUTH_IV_PARAMS["dose_mg"]
    rng = np.random.default_rng(42)
    noise = 1.0 + rng.normal(0.0, 0.006, size=len(t))

    if route == "IV Infusion":
        t_inf = 1.0
        c1 = GROUND_TRUTH_IV_PARAMS["c1_unit"]
        c2 = GROUND_TRUTH_IV_PARAMS["c2_unit"]
        l1 = GROUND_TRUTH_IV_PARAMS["lambda1"]
        l2 = GROUND_TRUTH_IV_PARAMS["lambda2"]
        r0 = dose / t_inf
        c_exact = np.zeros_like(t)
        for i, ti in enumerate(t):
            if ti <= t_inf:
                c_exact[i] = r0 * ((c1 / l1) * (1.0 - np.exp(-l1 * ti)) + (c2 / l2) * (1.0 - np.exp(-l2 * ti)))
            else:
                c_exact[i] = r0 * (
                    (c1 / l1) * (1.0 - np.exp(-l1 * t_inf)) * np.exp(-l1 * (ti - t_inf))
                    + (c2 / l2) * (1.0 - np.exp(-l2 * t_inf)) * np.exp(-l2 * (ti - t_inf))
                )
        c_obs = c_exact * noise
    elif route == "Oral Solution":
        t = np.array([0.15, 0.30, 0.50, 0.75, 1.0, 1.5, 2.0, 3.0, 4.0, 6.0, 8.0, 12.0, 16.0, 24.0])
        ka = 3.2
        c1 = GROUND_TRUTH_IV_PARAMS["c1_unit"] * dose
        c2 = GROUND_TRUTH_IV_PARAMS["c2_unit"] * dose
        l1 = GROUND_TRUTH_IV_PARAMS["lambda1"]
        l2 = GROUND_TRUTH_IV_PARAMS["lambda2"]
        c_exact = (
            c1 * (ka / (ka - l1)) * (np.exp(-l1 * t) - np.exp(-ka * t))
            + c2 * (ka / (ka - l2)) * (np.exp(-l2 * t) - np.exp(-ka * t))
        )
        rng_sol = np.random.default_rng(43)
        c_obs = np.maximum(c_exact * (1.0 + rng_sol.normal(0.0, 0.006, size=len(t))), 0.0)
    else:
        c_exact = dose * ground_truth_uir(t)
        c_obs = c_exact * noise

    return pd.DataFrame(
        {
            "Thời gian (h)": np.round(t, 2),
            "Nồng độ (mg/L)": np.round(c_obs, 4),
        }
    )


def get_demo_dissolution_dict() -> Dict[str, pd.DataFrame]:
    """
    Trả về từ điển 3 bảng dữ liệu hòa tan In Vitro cho Tab 3:
    Công thức A (Chậm), Công thức B (Trung bình), Công thức C (Nhanh).
    """
    t_vitro = np.array([0.0, 0.5, 1.0, 2.0, 3.0, 4.0, 6.0, 8.0, 10.0, 12.0, 16.0, 20.0, 24.0])
    out: Dict[str, pd.DataFrame] = {}
    seeds = {"Công thức A (Chậm)": 101, "Công thức B (Trung bình)": 102, "Công thức C (Nhanh)": 103}

    for name, spec in FORMULATION_SPECS.items():
        rng = np.random.default_rng(seeds[name])
        f_exact = weibull_dissolution(t_vitro, alpha=spec["alpha"], beta=spec["beta"], fmax=spec["Fmax"], tlag=spec["Tlag"])
        noise = rng.normal(0.0, 0.25, size=len(t_vitro))
        noise[0] = 0.0
        f_obs = np.clip(f_exact + noise, 0.0, 100.0)
        f_obs[0] = 0.0
        f_obs = np.maximum.accumulate(f_obs)
        out[name] = pd.DataFrame(
            {
                "Thời gian (h)": np.round(t_vitro, 2),
                "% Hòa tan": np.round(f_obs, 2),
            }
        )
    return out


def get_demo_oral_dict() -> Dict[str, pd.DataFrame]:
    """
    Trả về từ điển 3 bảng nồng độ huyết tương đường uống C_plasma(t) cho Tab 2,
    nhất quán toán học với dữ liệu hòa tan Tab 3 và hàm UIR của Tab 1.
    """
    t_oral = np.array([0.0, 0.5, 1.0, 1.5, 2.0, 3.0, 4.0, 6.0, 8.0, 10.0, 12.0, 16.0, 20.0, 24.0, 30.0, 36.0])
    out: Dict[str, pd.DataFrame] = {}
    seeds = {"Công thức A (Chậm)": 201, "Công thức B (Trung bình)": 202, "Công thức C (Nhanh)": 203}

    for name, spec in FORMULATION_SPECS.items():
        out[name] = simulate_ground_truth_oral_profile(
            alpha=spec["alpha"],
            beta=spec["beta"],
            fmax=spec["Fmax"],
            tlag=spec["Tlag"],
            dose_mg=GROUND_TRUTH_IVIVC_LINK["oral_dose_mg"],
            t_sample=t_oral,
            noise_seed=seeds[name],
            noise_cv=0.008,
        )
    return out


def get_demo_external_validation_data() -> Dict[str, Any]:
    """
    Trả về từ điển dữ liệu Hòa tan và C_plasma thực nghiệm của nhiều Công thức / Lô Kiểm định Ngoại độc lập
    (mặc định gồm 2 công thức kiểm định ngoại độc lập: Lô Ngoại 1 và Lô Ngoại 2) cho Phần 5.2 (Tab 5).
    """
    t_vitro = np.array([0.0, 0.5, 1.0, 2.0, 3.0, 4.0, 6.0, 8.0, 10.0, 12.0, 16.0, 20.0, 24.0])
    t_oral = np.array([0.0, 0.5, 1.0, 1.5, 2.0, 3.0, 4.0, 6.0, 8.0, 10.0, 12.0, 16.0, 20.0, 24.0, 30.0, 36.0])

    df_ext_diss_dict: Dict[str, pd.DataFrame] = {}
    df_ext_plasma_dict: Dict[str, pd.DataFrame] = {}
    ext_val_doses_dict: Dict[str, float] = {}

    for b_name, spec in EXTERNAL_VAL_SPECS.items():
        f_diss = weibull_dissolution(
            t_vitro,
            alpha=spec["alpha"],
            beta=spec["beta"],
            fmax=spec["Fmax"],
            tlag=spec["Tlag"],
        )
        df_ext_diss_dict[b_name] = pd.DataFrame(
            {
                "Thời gian (h)": np.round(t_vitro, 2),
                "% Hòa tan": np.round(f_diss, 2),
            }
        )
        df_ext_plasma_dict[b_name] = simulate_ground_truth_oral_profile(
            alpha=spec["alpha"],
            beta=spec["beta"],
            fmax=spec["Fmax"],
            tlag=spec["Tlag"],
            dose_mg=spec["dose_mg"],
            t_sample=t_oral,
            noise_seed=spec["seed"],
            noise_cv=0.008,
        )
        ext_val_doses_dict[b_name] = float(spec["dose_mg"])

    first_key = list(EXTERNAL_VAL_SPECS.keys())[0]
    return {
        "df_ext_diss_dict": df_ext_diss_dict,
        "df_ext_plasma_dict": df_ext_plasma_dict,
        "ext_val_doses_dict": ext_val_doses_dict,
        "df_ext_diss": df_ext_diss_dict[first_key].copy(),
        "df_ext_plasma": df_ext_plasma_dict[first_key].copy(),
    }


def get_demo_tab6_data() -> Dict[str, pd.DataFrame]:
    """
    Trả về dữ liệu mẫu cho Tab 6:
    - Đường hòa tan Thuốc thử nghiệm (Test Formulation - tương đương sinh học với Công thức B Trung bình)
    - Bảng tiêu chuẩn hòa tan Không gian An toàn (Safe Space: Giới hạn Dưới - Chuẩn - Giới hạn Trên).
    """
    t_vitro = np.array([0.0, 0.5, 1.0, 2.0, 3.0, 4.0, 6.0, 8.0, 10.0, 12.0, 16.0, 20.0, 24.0])
    # Thuốc thử nghiệm mới có tốc độ hòa tan rất gần Công thức B (alpha=8.1, beta=1.19, Fmax=99.0)
    f_test = weibull_dissolution(t_vitro, alpha=8.1, beta=1.19, fmax=99.0, tlag=0.0)
    df_pred_diss = pd.DataFrame(
        {
            "Thời gian (h)": np.round(t_vitro, 2),
            "% Hòa tan (Test)": np.round(f_test, 2),
        }
    )

    # Giới hạn tiêu chuẩn hòa tan xoay quanh Công thức B (Trung bình) ±8%
    f_target = weibull_dissolution(t_vitro, alpha=8.5, beta=1.20, fmax=99.0, tlag=0.0)
    f_lower = weibull_dissolution(t_vitro, alpha=10.2, beta=1.21, fmax=96.0, tlag=0.0)
    f_upper = weibull_dissolution(t_vitro, alpha=7.1, beta=1.18, fmax=100.0, tlag=0.0)

    df_spec_limits = pd.DataFrame(
        {
            "Thời gian (h)": np.round(t_vitro, 2),
            "Giới hạn Dưới (%)": np.round(f_lower, 2),
            "Hòa tan Đích (%)": np.round(f_target, 2),
            "Giới hạn Trên (%)": np.round(f_upper, 2),
        }
    )

    return {
        "df_pred_diss": df_pred_diss,
        "df_spec_limits": df_spec_limits,
    }


def get_demo_vbe_dissolution_df() -> pd.DataFrame:
    """
    Trả về bảng dữ liệu hòa tan mẫu cho Tab 7 (Virtual Bioequivalence - VBE)
    gồm 2 sản phẩm: Thuốc Đối chiếu (Reference - R) và Thuốc Thử nghiệm (Test - T)
    với đầy đủ cột: Time, R Mean (%), R CV (%), R n, T Mean (%), T CV (%), T n.
    """
    t_vitro = np.array([0.0, 0.5, 1.0, 2.0, 3.0, 4.0, 6.0, 8.0, 10.0, 12.0, 16.0, 20.0, 24.0])
    r_mean = weibull_dissolution(t_vitro, alpha=8.5, beta=1.20, fmax=99.0, tlag=0.0)
    t_mean = weibull_dissolution(t_vitro, alpha=8.1, beta=1.18, fmax=98.5, tlag=0.0)

    r_cv = np.array([0.0, 11.5, 9.2, 7.5, 6.4, 5.5, 4.6, 3.9, 3.4, 2.9, 2.4, 2.1, 1.8])
    t_cv = np.array([0.0, 12.0, 9.6, 7.8, 6.8, 5.8, 4.8, 4.1, 3.5, 3.1, 2.5, 2.2, 1.9])
    n_units = np.full(len(t_vitro), 12, dtype=int)

    return pd.DataFrame(
        {
            "Time": np.round(t_vitro, 2),
            "R Mean (%)": np.round(r_mean, 2),
            "R CV (%)": np.round(r_cv, 2),
            "R n": n_units,
            "T Mean (%)": np.round(t_mean, 2),
            "T CV (%)": np.round(t_cv, 2),
            "T n": n_units,
        }
    )
