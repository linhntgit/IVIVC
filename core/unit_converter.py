"""
Bộ Kiểm tra và Quy đổi Đồng nhất Đơn vị Tự động (Automatic Dimensional & Unit Resolver).
Chuẩn hóa mọi phép tính nội bộ về hệ đơn vị cơ sở:
- Khối lượng (Liều dùng): mg
- Thể tích: L
- Nồng độ chuẩn nội bộ: mg/L (tương đương ug/mL)
- Thời gian: h
"""

from typing import Dict, Any

DOSE_TO_MG: Dict[str, float] = {
    "mg": 1.0,
    "g": 1000.0,
    "µg (mcg)": 0.001,
    "ng": 1e-6,
}

# Quy đổi từ đơn vị nồng độ người dùng nhập sang đơn vị chuẩn mg/L
CONC_TO_MG_PER_L: Dict[str, float] = {
    "mg/L": 1.0,
    "µg/mL": 1.0,
    "ng/mL": 0.001,
    "µg/L": 0.001,
    "pg/mL": 1e-6,
    "mg/dL": 10.0,
}

TIME_TO_HOURS: Dict[str, float] = {
    "h": 1.0,
    "min (phút)": 1.0 / 60.0,
    "day": 24.0,
}


def get_unit_conversion_info(
    dose_unit: str = "mg",
    conc_unit: str = "mg/L",
    time_unit: str = "h",
) -> Dict[str, Any]:
    """
    Trả về hệ số quy đổi và chuỗi giải thích toán học phục vụ giảng dạy
    để quy đổi về hệ chuẩn (mg, L, h, mg/L).
    """
    f_dose = DOSE_TO_MG.get(dose_unit, 1.0)
    f_conc = CONC_TO_MG_PER_L.get(conc_unit, 1.0)
    f_time = TIME_TO_HOURS.get(time_unit, 1.0)

    # Khi C tính bằng conc_unit và Dose tính bằng dose_unit:
    # C_std (mg/L) = C_input * f_conc
    # Dose_std (mg) = Dose_input * f_dose
    # Vd (L) = Dose_std (mg) / C_std (mg/L) = (Dose_input / C_input) * (f_dose / f_conc)
    vd_factor = f_dose / f_conc

    explanation_vi = (
        f"Hệ chuẩn nội bộ: Liều [mg], Nồng độ [mg/L], Thời gian [h], Thể tích [L], Độ thanh thải [L/h]. "
        f"Hệ số quy đổi: 1 {dose_unit} = {f_dose:g} mg | 1 {conc_unit} = {f_conc:g} mg/L | "
        f"Hệ số nhân cho Vd (Dose/C) = {vd_factor:g} [L]."
    )

    latex_formula = (
        rf"C_{{\text{{chuẩn}}}}\,[\text{{mg/L}}] = C_{{\text{{nhập}}}}\,[\text{{{conc_unit}}}] \times {f_conc:g} "
        rf"\quad;\quad D_{{\text{{chuẩn}}}}\,[\text{{mg}}] = D_{{\text{{nhập}}}}\,[\text{{{dose_unit}}}] \times {f_dose:g} "
        rf"\quad\Rightarrow\quad V_d\,[\text{{L}}] = \frac{{D_{{\text{{chuẩn}}}}}}{{C_0\,\text{{chuẩn}}}}"
    )

    return {
        "dose_unit": dose_unit,
        "conc_unit": conc_unit,
        "time_unit": time_unit,
        "f_dose_to_mg": f_dose,
        "f_conc_to_mg_L": f_conc,
        "f_time_to_h": f_time,
        "vd_multiplier": vd_factor,
        "explanation_vi": explanation_vi,
        "latex_formula": latex_formula,
    }
