# -*- coding: utf-8 -*-
r"""
Trung tâm Trợ giúp & Học tập Khoa học theo Ngữ cảnh – Phân hệ 7 (Context-Aware Scientific Help & Learning Center).
Nguồn dữ liệu tập trung duy nhất (Single Source of Truth) phục vụ đồng thời:
1. Hệ thống Trợ giúp Tập trung (Centralized Help Pane: 6 mục chuẩn hóa cho Phân hệ 7).
2. Hệ thống Trợ giúp & Học tập theo Ngữ cảnh ngay tại 5 Bước của Phân hệ 7 (tabs/tab7_virtual_be.py).

Nội dung được chuẩn hóa nghiêm ngặt theo mã nguồn thực tế của ứng dụng:
- tabs/tab7_virtual_be.py (Bước 1–5 End-to-End Virtual BE, Multi-Trial vs Trial 1, Sensitivity Grid)
- core/vbe_engine.py (f1/f2 + Bootstrap 5000, 6 mô hình hòa tan, Variance Segregation, NCA, TOST/ABEL/RSABE/NTI, P(BE) Wilson/MCSE)
- core/be_planning.py (plan_be_sample_size)
"""

from typing import Any, Dict, List, Optional
import streamlit as st

from components.math_display import (
    format_canvas_column_label,
    format_help_markdown,
    normalize_math_for_search,
)
from components.svg_diagrams import (
    get_tab7_crossover_vs_replicate_svg,
    get_tab7_f2_bootstrap_decision_svg,
    get_tab7_tost_abe_rsabe_nti_svg,
    get_tab7_trial1_vs_multitrial_pbe_svg,
    get_tab7_variance_segregation_svg,
    get_tab7_workflow_svg,
)


def navigate_to_tab7_help(
    section_code: str = "1. Hướng dẫn Thao tác (Operational Guide & Practical SOP)",
    sub_item_id: Optional[str] = None,
) -> None:
    """
    Liên kết hai chiều từ Phân hệ 7 sang Trung tâm Trợ giúp Tập trung.
    Mở bảng trợ giúp bên phải và nhảy tới đúng mục chuyên môn hoặc bài tự học.
    """
    st.session_state["show_help_pane"] = True
    st.session_state["_sync_help_toggle_pending"] = True
    st.session_state["_help_browse_chapter"] = "Phân hệ 7"
    st.session_state["tab7_help_sub_section"] = section_code
    st.session_state["tab7_help_target_item"] = sub_item_id or ""


# ==============================================================================
# 1. THAM SỐ & DỮ LIỆU ĐẦU VÀO THỰC TẾ PHÂN HỆ 7 (KHỚP TABS/TAB7 & VBE_ENGINE)
# ==============================================================================

TAB7_INPUT_PARAMETERS_HELP: Dict[str, Dict[str, str]] = {
    "df_vbe_diss": {
        "id": "param_t7_diss_data",
        "name_vi": "Dữ liệu Hòa tan In Vitro Đối chiếu (R) & Thử nghiệm (T) (Tóm tắt / Từng viên)",
        "name_en": "In Vitro Dissolution Data for Reference (R) and Test (T)",
        "state_key": "df_vbe_diss / df_vbe_indiv_units",
        "widget_key": "vbe_diss_editor (Step 1.1)",
        "unit": "Time (h/phút), Mean (%), CV (%), n (đơn vị)",
        "valid_range": ">= 3 mốc thời gian (t > 0), khuyến nghị n >= 12 viên/mốc.",
        "definition": (
            "Bảng hồ sơ hòa tan và độ phân tán (%CV) tại từng thời điểm của hai sản phẩm R và T; "
            "có thể nhập bảng tóm tắt (Mean, CV, n) hoặc dữ liệu từng viên (12 viên/mốc) để hệ thống tự tính %CV và chạy Bootstrap."
        ),
        "scientific_meaning": (
            "Đây là nguồn dữ liệu sơ cấp cho cả phân tích tương đồng in vitro (f1/f2 + Bootstrap), khớp 6 mô hình động học "
            "và cung cấp độ biến thiên giữa các viên thuốc (`CV_diss`) cho mô phỏng cá thể Monte Carlo ở Bước 3."
        ),
        "role_in_code": (
            "Qua `validate_and_prepare_vbe_dissolution()`, rồi đưa vào `evaluate_regulatory_f1_f2()` và `fit_vbe_dissolution_models()`."
        ),
        "impact_when_changed": (
            "Chênh lệch R và T quyết định f1/f2, GMR kỳ vọng; `CV_diss` quyết định phần phương sai hòa tan trong mô phỏng và phép khấu trừ ở Bước 2."
        ),
        "conditions_and_warnings": (
            "Chú ý chọn đúng đơn vị thời gian (`vbe_diss_time_unit`: Giờ vs Phút) trước khi phân tích để không bị sai 60 lần khi ghép với Levy Plot (Giờ)."
        ),
    },
    "f1f2_regulatory_and_85_rule": {
        "id": "param_t7_f1f2_reg",
        "name_vi": "Chế độ Pháp quy (US FDA vs EMA) & Quy tắc Cắt Mốc >= 85% cho f2",
        "name_en": "Regulatory Mode & >=85% Dissolution Cutoff Rule for f2",
        "state_key": "vbe_regulatory_mode / vbe_f2_apply_85_rule",
        "widget_key": "vbe_reg_mode_s2, vbe_85_rule (Step 1.2) / vbe_reg_mode_s7 (Step 5)",
        "unit": "Lựa chọn pháp quy & Boolean",
        "valid_range": "US FDA (ICH M13A / FDA Guidance) hoặc EMA / EU; apply_85_rule ∈ {True, False}.",
        "definition": (
            "Cơ quan quản lý tham chiếu quy định cách kiểm tra tính hợp lệ của f2 (tổng hợp theo ngưỡng CV <= 20% đầu và <= 10% sau; "
            "EMA giới hạn tối đa 1 mốc >= 85% cho R và T), đồng thời quy định logic HVD ở Bước 5 (FDA RSABE vs EMA ABEL)."
        ),
        "scientific_meaning": (
            "Khi CV của R hoặc T vượt ngưỡng hợp lệ của f2 (ví dụ > 20% ở pha đầu, > 10% ở pha sau), f2 điểm ước lượng mất giá trị pháp lý "
            "và phải chuyển sang **Bootstrap f2 (5.000 mẫu)** lấy cận dưới 90% CI `CI90_low >= 50.0`."
        ),
        "role_in_code": (
            "Truyền vào `evaluate_regulatory_f1_f2(..., n_boot=5000)` tại Bước 1.2 và `evaluate_regulatory_be_statistics()` tại Bước 5."
        ),
        "impact_when_changed": (
            "Chuyển FDA <-> EMA làm thay đổi số mốc đưa vào tính f2 (theo quy tắc 85%) ở Bước 1.2 và chuyển đổi công thức RSABE <-> ABEL ở Bước 5."
        ),
        "conditions_and_warnings": (
            "Lưu ý f2 >= 50 là thử nghiệm tiền sàng lọc in vitro; KHÔNG bắt buộc f2 >= 50 mới được chạy mô phỏng VBE ở Bước 3–5!"
        ),
    },
    "diss_models_R_T": {
        "id": "param_t7_diss_models",
        "name_vi": "Mô hình Động học Hòa tan (R & T), Lag-time & Trọng số (OLS / 1/SD²)",
        "name_en": "Dissolution Kinetics Models for R & T (6 Models) & Weighting",
        "state_key": "vbe_selected_model_R / vbe_selected_model_T / vbe_fit_allow_lag / vbe_fit_weighting",
        "widget_key": "vbe_sel_mr, vbe_sel_mt, vbe_fit_lag, vbe_fit_wm",
        "unit": "6 mô hình chuẩn (AICc Ranking)",
        "valid_range": "Weibull, Hill, Wagner, Korsmeyer-Peppas, Higuchi, Makoid-Banakar.",
        "definition": (
            "Cặp mô hình động học đại diện cho R và T tại Bước 1.3 (tự động xếp hạng theo AICc), tùy chọn ước lượng thời gian trễ (`Tlag`) "
            "và trọng số hồi quy (`Uniform OLS` hoặc `1/SD²`)."
        ),
        "scientific_meaning": (
            "Chuyển chuỗi điểm hòa tan rời rạc thành hàm giải phóng liên tục có sai số chuẩn tham số (`SE`), giúp tái tạo đường cong hòa tan "
            "từng cá thể ngẫu nhiên trên lưới tích chập mịn 0.05 giờ tại Bước 3."
        ),
        "role_in_code": (
            "Gọi `fit_vbe_dissolution_models()` sinh bảng chẩn đoán AICc, RMSE, R² cho tất cả 6 mô hình rồi trích R/T model truyền sang `simulate_vbe_trials_with_ivivc()`."
        ),
        "impact_when_changed": (
            "Chọn mô hình khớp kém (R² thấp) sẽ làm lệch hình dạng R_in(t) tại Bước 3 và gây sai số Cmax_T / Cmax_R nhân tạo."
        ),
        "conditions_and_warnings": (
            "Thuật toán Makoid-Banakar tự động kích hoạt chặn đơn điệu sau điểm cực đại `t_peak = n / c_decay` để tránh tốc độ hấp thu âm."
        ),
    },
    "study_design_and_sample_size": {
        "id": "param_t7_design",
        "name_vi": "Thiết kế Nghiên cứu VBE, Cỡ mẫu N, Số Trial & Washout",
        "name_en": "VBE Study Design, Sample Size N, Number of Trials & Washout",
        "state_key": "vbe_study_design / vbe_n_subjects / vbe_n_trials / vbe_washout_days / vbe_dropout_pct",
        "widget_key": "vbe_design, vbe_nsub, vbe_ntrials, vbe_washout, vbe_dropout",
        "unit": "N (người), Trials (số nguyên), Washout (ngày), Dropout (%)",
        "valid_range": "4 thiết kế chuẩn; N >= 12 (khuyến nghị từ Calculator 2.1); Trials >= 10 (khuyên 50–100 cho P(BE) ổn định).",
        "definition": (
            "Cấu trúc thử nghiệm lâm sàng ảo gồm 4 thiết kế: `2x2 Crossover`, `Parallel`, `4-Period Full Replicate` và `3-Period Partial Replicate`, "
            "cùng công cụ Live Sample Size Calculator 2.1 (`plan_be_sample_size`) ước tính N cần đạt Power 80–90%."
        ),
        "scientific_meaning": (
            "Thiết kế quyết định bậc tự do `df`, công thức sai số chuẩn `SE_diff` và quyền áp dụng RSABE/ABEL/NTI (yêu cầu Replicate để ước tính `s_wR`)."
        ),
        "role_in_code": (
            "Gọi `plan_be_sample_size()` cho 2.1; `generate_study_design_schedule()` tạo bảng ngẫu nhiên TR/RT/TRTR/RRT; "
            "truyền số thử nghiệm vào `simulate_vbe_trials_with_ivivc()`."
        ),
        "impact_when_changed": (
            "Tăng `vbe_n_subjects` thu hẹp 90% CI (tăng P(BE)); tăng `vbe_n_trials` làm giảm sai số chuẩn Monte Carlo (MCSE) của ước lượng P(BE)."
        ),
        "conditions_and_warnings": (
            "FDA RSABE dùng partial hoặc full replicate. FDA NTI dùng full replicate (`TRTR/RTRT`) để ước lượng độ lệch chuẩn nội cá thể cho cả T và R."
        ),
    },
    "variance_segregation_params": {
        "id": "param_t7_variance",
        "name_vi": "Ba Nguồn Biến thiên & Công tắc Khấu trừ Phương sai Hòa tan (Variance Segregation)",
        "name_en": "BSV (CV_inter), WSV (CV_intra), Dissolution CV Multiplier & Residual Error",
        "state_key": "vbe_cv_inter_pct / vbe_cv_intra_pct / vbe_use_separate_intra_cv / vbe_diss_cv_multiplier / vbe_deduct_diss_var / vbe_residual_error_cv",
        "widget_key": "vbe_cv_inter, vbe_cv_intra, vbe_sep_cv, vbe_diss_mult, vbe_deduct, vbe_res_err",
        "unit": "%CV (Lognormal sigma)",
        "valid_range": "CV_inter 0–80%; CV_intra 2–80%; diss_cv_multiplier >= 0 (mặc định 1.0); residual 0–20%.",
        "definition": (
            "Phân tách tường minh 3 tầng biến thiên độc lập trong mô phỏng: (1) Hòa tan viên thuốc (`CV_diss × multiplier`), "
            "(2) Sinh lý nội/liên cá thể (`CV_intra`, tùy chọn tách riêng R/T, và `CV_inter`), và (3) Nhiễu phân tích nồng độ (`residual_error_cv`)."
        ),
        "scientific_meaning": (
            "Khi công tắc `vbe_deduct_diss_var = True`, hệ thống khấu trừ phần đóng góp biến thiên từ viên thuốc ra khỏi `CV_intra` tổng cộng "
            "để tránh tính trùng lặp hai lần (double-counting variance) khi đã mô phỏng ngẫu nhiên tốc độ hòa tan ở tầng 1!"
        ),
        "role_in_code": (
            "Tính $\\sigma_{WSV,\\mathrm{sys}} = \\sqrt{\\max(\\sigma_{WSV,\\mathrm{tot}}^2 - \\sigma_{\\mathrm{diss,contrib}}^2,\\, 0.01^2)}$ bên trong `simulate_vbe_trials_with_ivivc()`."
        ),
        "impact_when_changed": (
            "Tắt khấu trừ (`False`) làm tổng phương sai thực tế lớn hơn mục tiêu, dẫn tới 90% CI rộng giả tạo và hạ thấp P(BE)."
        ),
        "conditions_and_warnings": (
            "Khi sử dụng bảng `2.3` nhập `CV_intra` trực tiếp từ thử nghiệm lâm sàng pilot đã bao gồm cả biến thiên thuốc, NÊN bật `deduct_diss_var = True`."
        ),
    },
    "dose_and_pk_sampling_grid": {
        "id": "param_t7_dose_pk",
        "name_vi": "Liều Dùng R & T, Lưới Thời điểm Lấy mẫu PK & Giới hạn Định lượng LLOQ",
        "name_en": "R/T Doses, PK Sampling Schedule & LLOQ",
        "state_key": "vbe_dose_mg / vbe_pk_sampling_str / vbe_lloq",
        "widget_key": "vbe_dose, vbe_pk_sched, vbe_lloq",
        "unit": "mg, chuỗi giờ h (phân cách dấu phẩy), mg/L",
        "valid_range": "Dose > 0 mg; >= 3 mốc thời gian không âm tăng dần; LLOQ >= 0 mg/L.",
        "definition": (
            "Cấu hình liều dùng (cùng chuẩn hóa theo tỷ lệ đơn vị UIR), chuỗi thời điểm trích rút mẫu máu thực nghiệm mô phỏng "
            "và ngưỡng định lượng dưới (`LLOQ`) dùng trong Bước 3 & 4."
        ),
        "scientific_meaning": (
            "Độ dày của lưới lấy mẫu quanh $T_{\\max}$ quyết định độ chính xác khi bắt đỉnh `Cmax` và giá trị `Tmax` cá thể; "
            "`LLOQ` làm các điểm nồng độ thấp ở pha đuôi về `0` giống thực tế xét nghiệm LC-MS/MS."
        ),
        "role_in_code": (
            "Cắt trích từ lưới tích chập 0.05h sang `t_sample` trong `simulate_vbe_trials_with_ivivc()`, rồi đưa vào `compute_vbe_individual_nca(..., lloq=...)`."
        ),
        "impact_when_changed": (
            "Lấy mẫu quá thưa quanh đỉnh làm giảm Cmax và làm lệch phân tích phi tham số `Tmax`; đặt LLOQ quá cao cắt mất phần đuôi AUC0-inf."
        ),
        "conditions_and_warnings": (
            "Đảm bảo thời điểm cuối của lưới PK phủ ít nhất đến khi hòa tan + hấp thu hoàn toàn (~3–5 lần bán thải biểu kiến) để %AUC ngoại suy <= 20%."
        ),
    },
    "nca_method_and_smart_lambdaz": {
        "id": "param_t7_nca",
        "name_vi": "Phương pháp Tích phân NCA & Thuật toán Xác định Pha Cuối λz",
        "name_en": "NCA Integration Method & Smart Terminal Slope (lambda_z) Selection",
        "state_key": "vbe_nca_method",
        "widget_key": "vbe_nca_method (Step 4)",
        "unit": "Linear-Up / Log-Down hoặc Linear Trapezoidal",
        "valid_range": "Linear-Up / Log-Down (Chuẩn FDA/EMA khuyến nghị) hoặc Linear Trapezoidal.",
        "definition": (
            "Phương pháp tính `AUC0-t`, `AUC0-inf` cho toàn bộ các đường cong cá thể across all trials ở Bước 4, "
            "kết hợp hồi quy log-tuyến tính tự động chọn cửa sổ pha cuối có Adjusted $R^2$ tối ưu để ước tính `λz` và `t1/2`."
        ),
        "scientific_meaning": (
            "`Linear-Up / Log-Down` tích phân hình thang thẳng ở pha nồng độ tăng và hình thang logarit ở pha suy giảm hàm mũ, "
            "loại bỏ sai số ước lượng thừa AUC của hình thang thẳng thuần túy ở pha thải trừ."
        ),
        "role_in_code": (
            "Gọi `compute_vbe_individual_nca()` trên `full_cplasma_df` ở Bước 4 để tính `Cmax, Tmax, AUC0_t, AUC0_inf, t_half, pct_extrap`."
        ),
        "impact_when_changed": (
            "Đổi sang `Linear Trapezoidal` có thể làm tăng nhẹ giá trị `AUC0-t` cá thể nhưng hầu như giữ nguyên tỷ số GMR giữa T và R."
        ),
        "conditions_and_warnings": (
            "Theo dõi cột `%AUC_extrap`: nếu > 20% ở nhiều cá thể, cần kéo dài thời điểm lấy mẫu PK ở Bước 2."
        ),
    },
    "be_criteria_and_hvd_nti": {
        "id": "param_t7_be_criteria",
        "name_vi": "Tiêu chí BE theo cơ quan quản lý (ABE, HVD, NTI hoặc giới hạn tùy chỉnh)",
        "name_en": "BE Acceptance Limits, NTI Criteria & HVD Scaled BE Switch",
        "state_key": "vbe_be_criteria_mode / vbe_theta_low / vbe_theta_high / vbe_is_nti_drug / vbe_enable_rsabe_hvd",
        "widget_key": "ui_vbe_be_mode / ui_vbe_ema_nti_cmax (Bước 2)",
        "unit": "% Giới hạn (ví dụ 80–125%, 90–111.11%) & Boolean",
        "valid_range": "ABE [80, 125]%; EMA NTI [90, 111.11]% theo chỉ tiêu; FDA NTI full replicate với UCB95, ABE và cận trên CI90 của tỷ số SD.",
        "definition": (
            "Bộ quy tắc thống kê quyết định mỗi thử nghiệm ảo đạt hay rớt BE trong Bước 5, hỗ trợ đầy đủ 4 chế độ pháp quy "
            "(Standard TOST, Narrow Therapeutic Index, EMA ABEL và US FDA RSABE)."
        ),
        "scientific_meaning": (
            "Cho phép áp dụng đúng tiêu chuẩn cho thuốc biến thiên cao (`HVD` khi $CV_{wR} > 30\\%$) mà không ép oan công thức tốt vào khung cố định 80–125%, "
            "cũng như siết chuẩn an toàn chặt chẽ cho thuốc cửa sổ trị liệu hẹp (`NTI`)."
        ),
        "role_in_code": (
            "Dùng chung giữa `plan_be_sample_size()` và `evaluate_regulatory_be_statistics()` theo cơ quan, thiết kế và chỉ tiêu PK."
        ),
        "impact_when_changed": (
            "Bật `RSABE / ABEL` với thiết kế Replicate cho thuốc có `CV_intra >= 30%` thường nâng mạnh xác suất `P(BE)` cho `Cmax`."
        ),
        "conditions_and_warnings": (
            "Chú ý: EMA ABEL chỉ mở rộng biên cho `Cmax` (AUC vẫn khóa 80–125% và trần tối đa CV_wR=50%); FDA RSABE mở rộng cả Cmax và AUC qua chuẩn UCB95 <= 0 + GMR [80–125]%."
        ),
    },
}


# ==============================================================================
# 2. CÁC PHƯƠNG PHÁP KHOA HỌC & CÔNG THỨC (5 PHƯƠNG PHÁP KHỚP 5 BƯỚC GIAO DIỆN)
# ==============================================================================

TAB7_SCIENTIFIC_METHODS: List[Dict[str, Any]] = [
    {
        "id": "method_7_1_step1_dissolution_f1f2_kinetics",
        "title": "Bước 1 (Tiểu mục 1.1 – 1.3): Kiểm định Dữ liệu Hòa tan, Hệ số Tương đồng f1/f2 (Bootstrap 5.000 Mẫu) & Khớp 6 Mô hình Động học (AICc)",
        "overview": (
            "**Mục đích (Bước 1 — Tiểu mục 1.1, 1.2 & 1.3):** Kiểm tra chất lượng bảng hòa tan R và T, định lượng độ tương đồng *in vitro* "
            "theo tiêu chuẩn US FDA / EMA (`f1/f2` và `Bootstrap f2`), sau đó tham số hóa độc lập đường cong R và T bằng 6 mô hình động học "
            "(xếp hạng `AICc`) để sẵn sàng sinh ngẫu nhiên từng viên thuốc cá thể ở Bước 3."
        ),
        "theory": (
            "- **Tiểu mục 1.1 & 1.2 — Điều kiện hợp lệ bắt buộc của $f_2$ chuẩn & Bootstrap $f_2$ (`n_boot = 5000`):**\n"
            "  - Cần $\\ge 3$ mốc thời gian ($t > 0$), cỡ mẫu $n \\ge 12$ đơn vị, tối đa **1 mốc vượt ngưỡng 85%** "
            "(EMA ngưng ngay sau mốc đầu tiên một trong hai sản phẩm đạt $\\ge 85\\%$; FDA ngưng sau khi cả hai cùng đạt $\\ge 85\\%$), "
            "và độ biến thiên %CV đạt $\\mathrm{CV} \\le 20\\%$ ở mốc đầu tiên, $\\mathrm{CV} \\le 10\\%$ ở các mốc tiếp theo.\n"
            "  - Khi %CV vượt ngưỡng làm $f_2$ điểm vô hiệu, `evaluate_regulatory_f1_f2()` tái lấy mẫu (resampling) **5.000 cặp đường cong R–T** "
            "để tính **Cận dưới 90% khoảng tin cậy Bootstrap (`CI90_low`)**; hai hồ sơ được công nhận tương đồng nếu `CI90_low >= 50.0`.\n"
            "- **Tiểu mục 1.3 — Khớp 6 Mô hình Động học Hòa tan trong `core/vbe_engine.py`:** `Weibull`, `Hill`, `Wagner` (bậc 1), "
            "`Korsmeyer-Peppas`, `Higuchi` (khuếch tán ma trận), và `Makoid-Banakar`.\n"
            "  - Các mô hình đều hỗ trợ ước lượng thời gian trễ `Tlag` tùy chọn và chặn đầu ra trong $[0, 105]\\%$; riêng `Makoid-Banakar` "
            "cài đặt khóa đơn điệu `dt_eff = min(dt, n_exp / c_decay)` sau điểm đỉnh `t_peak` để đạo hàm tốc độ hấp thu không bao giờ âm.\n"
            "  - Tiêu chuẩn `AICc` cân bằng giữa độ khớp (RSS) và số tham số $k$ khi số mốc đo $n$ nhỏ."
        ),
        "equations": r"""
- **Hệ số khác biệt $f_1$, tương đồng $f_2$ (Moore & Flanner) & Bootstrap 90%:** $$f_1 = \frac{\sum_{t=1}^{n} |R_t - T_t|}{\sum_{t=1}^{n} R_t} \times 100 \quad ; \quad f_2 = 50 \cdot \log_{10}\!\left[\left(1 + \frac{1}{n}\sum_{t=1}^{n}(R_t - T_t)^2\right)^{-0.5} \times 100\right] \quad ; \quad f_{2,\text{Boot,5\%}} \ge 50$$
- **Weibull & Hill:** $$D_W(t) = D_{\max}\!\left[1 - e^{-\left(\frac{t-t_{\mathrm{lag}}}{\tau}\right)^{\beta}}\right] \qquad ; \qquad D_H(t) = D_{\max}\,\frac{(t-t_{\mathrm{lag}})^h}{t_{50}^h + (t-t_{\mathrm{lag}})^h}$$
- **Wagner (Bậc 1) & Higuchi:** $$D_{\mathrm{Wag}}(t) = D_{\max}\!\left[1 - e^{-k_d (t-t_{\mathrm{lag}})}\right] \qquad ; \qquad D_{\mathrm{Hig}}(t) = \min\!\big(k_H \sqrt{t - t_{\mathrm{lag}}},\, D_{\max}\big)$$
- **Korsmeyer-Peppas & Makoid-Banakar:** $$D_{KP}(t) = \min\!\big(k_{KP}(t - t_{\mathrm{lag}})^n,\, D_{\max}\big) \qquad ; \qquad D_{MB}(t) = \min\!\big(k_{MB}\, t_{\mathrm{eff}}^n\, e^{-c\, t_{\mathrm{eff}}},\, D_{\max}\big)$$
- **Tiêu chuẩn xếp hạng mẫu nhỏ (`AICc`):** $$\mathrm{AIC}_c = n \ln\!\left(\frac{\mathrm{RSS}}{n}\right) + 2k + \frac{2k(k+1)}{n - k - 1}$$
""",
        "usage_guide": (
            "1. **Bước 1.1:** Kiểm đúng đơn vị thời gian (`Giờ` vs `Phút`), nhập bảng tóm tắt hoặc dữ liệu từng viên cho R và T (`n >= 12`).\n"
            "2. **Bước 1.2:** Chọn chế độ pháp quy (`US FDA` hay `EMA`) và quy tắc cắt mốc >= 85%; kiểm tra `f2` hoặc `Bootstrap f2 CI90_low`.\n"
            "3. **Bước 1.3:** Bật `Allow Lag Time` nếu có lớp bao trễ, chọn trọng số (`OLS` hoặc `1/SD²`) và giữ mô hình hạng #1 `AICc` có `R² > 0.97`."
        ),
        "example": (
            "**Ví dụ kiểm chứng f2 & AICc:** Với 5 mốc có $|R_t - T_t| = 5\\%$, $f_2 = 50\\cdot \\log_{10}[(1+25)^{-0.5}\\times 100] = 64.6 \\ge 50$. "
            "Khi mốc 1h có `CV_T = 24% > 20%`, $f_2$ điểm vô hiệu nhưng nếu `Bootstrap f2 CI90_low = 56.2 >= 50` vẫn ĐẠT Bootstrap. "
            "Ở 1.3, với $n=8$ mốc, `Weibull` (3 tham số) thường thắng `Makoid-Banakar + lag` (4 tham số) trên thang $AIC_c$ nhờ số hạng phạt $\\frac{2k(k+1)}{n-k-1}$."
        ),
    },
    {
        "id": "method_7_2_step2_design_and_variance",
        "title": "Bước 2 (Tiểu mục 2.1 – 2.3): Hoạch định Cỡ mẫu và Power, 4 Thiết kế Lâm sàng & Phân tách 3 Nguồn Phương sai (Variance Segregation)",
        "overview": (
            "**Mục đích (Bước 2 — Tiểu mục 2.1, 2.2 & 2.3):** Xác định cỡ mẫu $N$ đạt lực thống kê mục tiêu (80–90%), thiết lập lịch phân bổ ngẫu nhiên "
            "theo 1 trong 4 thiết kế lâm sàng chuẩn, kiểm tra tính khả dụng/washout và cấu hình phân tách 3 nguồn biến thiên (chống tính trùng lặp phương sai hòa tan) trước khi chạy pipeline mô phỏng."
        ),
        "theory": (
            "- **Tiểu mục 2.1 (`plan_be_sample_size`):** Tính power theo chỉ tiêu PK từ GMR dự kiến và CV của R/T. Tích phân TOST áp dụng khi mô hình giới hạn cố định cho phép. Mô phỏng Monte Carlo áp dụng cho EMA ABEL, FDA RSABE và FDA NTI. Bù tuyển dựa trên số hoàn tất kỳ vọng.\n"
            "- **Tiểu mục 2.2 — 4 Cấu trúc Thiết kế trong `STUDY_DESIGN_OPTIONS`:**\n"
            "  1. `2x2 Crossover (TR / RT)`: Thiết kế chuẩn tách được $CV_{\\mathrm{intra}}$ với cỡ mẫu nhỏ nhất, nhưng không ước tính riêng được $s_{wR}$ và $s_{wT}$.\n"
            "  2. `Parallel (T / R)`: Dùng cho thuốc $t_{1/2}$ rất dài; sai số chuẩn gộp cả $BSV + WSV$ nên cần $N$ rất lớn.\n"
            "  3. `3-Period Partial Replicate (TRR / RTR / RRT)`: Lặp R 2 lần để ước lượng $s_{wR}$ cho EMA ABEL hoặc US FDA RSABE.\n"
            "  4. `4-Period Full Replicate (TRTR / RTRT)`: Lặp cả R và T 2 lần — bắt buộc cho US FDA NTI toàn phần (`UCB95 <= 0` và tỷ số độ lệch chuẩn $\\le 2.5$).\n"
            "- **Tiểu mục 2.3 — Phân tách 3 Nguồn Biến thiên & Khấu trừ Phương sai Hòa tan (`deduct_diss_var = True`):**\n"
            "  - `CV_intra` từ nghiên cứu pilot *in vivo* vốn đã bao gồm cả dao động sinh lý VÀ dao động hòa tan từng viên thuốc. "
            "Nếu không khấu trừ phần đóng góp hòa tan (`sigma_diss_contrib`), tổng phương sai mô phỏng sẽ bị đội lên (**Double-Counting of Variability**).\n"
            "  - Hệ thống quy đổi `sigma_diss_contrib` từ `(mean_cv_diss * diss_cv_multiplier * 0.45)`, rồi khấu trừ bậc hai khỏi `sigma_wsv_tot` "
            "để thu được biến thiên sinh lý nội cá thể thuần túy `sigma_wsv_sys` (sàn an toàn `0.01`)."
        ),
        "equations": r"""
- **Cỡ mẫu TOST $2\times 2$ & Hiệu chỉnh bỏ cuộc (`Dropout %`):** $$N_{\text{total}} \approx \frac{2\,\sigma_w^2\,\big(t_{\alpha,\,\nu} + t_{\beta/2,\,\nu}\big)^2}{\big(\ln\Delta - |\ln \mathrm{GMR}|\big)^2} \quad ; \quad N_{\mathrm{enroll}} = \left\lceil \frac{N_{\mathrm{evaluable}}}{1 - \text{Dropout}/100} \right\rceil$$
- **Quy đổi log-chuẩn & Khấu trừ phương sai hòa tan (`deduct_diss_var`):** $$\sigma = \sqrt{\ln\!\left(1 + (\mathrm{CV}/100)^2\right)} \quad ; \quad \sigma_{WSV,\mathrm{sys}} = \sqrt{\max\!\left(\sigma_{WSV,\mathrm{tot}}^2 - \sigma_{\mathrm{diss,contrib}}^2,\; 0.01^2\right)}$$
""",
        "usage_guide": (
            "1. Dùng Bảng `2.1` tìm cỡ mẫu $N$ đạt `Power >= 80%` rồi nhấn đồng bộ sang thiết kế `2.2`.\n"
            "2. Chọn thiết kế và tiêu chí ở `2.1`, kiểm tra lịch phân bổ và cảnh báo `Washout >= 5×t1/2`.\n"
            "3. Ở `2.3`, giữ bật `Khấu trừ phần biến thiên hòa tan (deduct_diss_var)` trừ khi `CV_intra` nhập vào đo từ dung dịch uống/IV; đọc bảng tóm tắt `sigma_wsv_sys` rồi nhấn chạy mô phỏng."
        ),
        "example": (
            "**Ví dụ cỡ mẫu & khấu trừ phương sai:** Với `CV_intra = 22%`, `GMR = 0.95`, `Power = 80%` (chuẩn `80–125%`), cần `N ≈ 24` người. "
            "Khi `CV_intra` tổng = 20% ($\\sigma_{\\mathrm{tot}} = 0.198$) và phần hòa tan đóng góp 9% ($\\sigma_{\\mathrm{diss}} = 0.0898$), "
            "khấu trừ cho $\\sigma_{WSV,\\mathrm{sys}} = \\sqrt{0.198^2 - 0.0898^2} = 0.176$ ($CV_{\\mathrm{sys}} \\approx 17.7\\%$), bảo toàn đúng tổng biến thiên thực địa 20%."
        ),
    },
    {
        "id": "method_7_3_step3_individual_convolution",
        "title": "Bước 3: Mô phỏng Nồng độ Huyết tương Cá thể C_plasma(t) qua Chuỗi Tích chập IVIVC Mức A (Monte Carlo Quần thể)",
        "overview": (
            "**Mục đích (Bước 3):** Chuyển đổi các tham số hòa tan và thiết kế thử nghiệm từ Bước 1–2 thành hàng loạt đường cong nồng độ huyết tương cá thể "
            "$C_{\\mathrm{plasma}}(t)$ xuyên suốt mọi đối tượng, giai đoạn và toàn bộ $N_{\\mathrm{trials}}$ thử nghiệm lâm sàng ảo."
        ),
        "theory": (
            "- **Nguyên tắc Bất biến Mô hình (No Refitting Rule):** Bước 3 giữ **cố định tuyệt đối** hàm đáp ứng xung đơn vị UIR (từ Phân hệ 1) "
            "và bộ ánh xạ thời gian Levy + Level A IVIVC (từ Phân hệ 4), chỉ truyền biến thiên ngẫu nhiên thực tế qua `simulate_vbe_trials_with_ivivc()`.\n"
            "- **Chuỗi tạo từng hồ sơ cá thể $(i, k)$:**\n"
            "  1. Rút ngẫu nhiên bộ tham số động học hòa tan viên thuốc $\\theta_{\\mathrm{diss},i,k}$ (từ cặp mô hình R/T ở Bước 1.3 + độ biến thiên `CV_diss × multiplier`).\n"
            "  2. Sinh đường cong hòa tan cá thể trên lưới mịn $0.05\\,\\mathrm{h}$ $\\to$ ánh xạ qua Levy Plot sang thời gian *in vivo* $\\to$ quy đổi $\\%F_{\\mathrm{abs}}(t)$ qua mô hình Level A $\\to$ "
            "lấy tốc độ nhập $R_{\\mathrm{in}}(t)$ và tích chập thể tích hữu hạn với UIR để ra đường cong nền tất định theo viên thuốc $C_{\\mathrm{IVIVC}}(t \\mid \\theta_{\\mathrm{diss},i,k})$.\n"
            "  3. Nhân hiệu ứng ngẫu nhiên sinh lý log-chuẩn của cá thể $\\eta_{i,\\mathrm{BSV}}$ (giữa các người tình nguyện) và giai đoạn $\\kappa_{i,k,\\mathrm{WSV\\_sys}}$ "
            "(đã khấu trừ biến thiên hòa tan từ Bước 2.3), cộng nhiễu đo phân tích $\\varepsilon_{i,k,t}$, rồi cắt trích đúng theo lưới lấy mẫu PK và giới hạn định lượng `LLOQ`.\n"
            "- **Phân định hiển thị ở Bước 3:** Biểu đồ Spaghetti trên giao diện mặc định vẽ chi tiết **Trial 1** (cho phép tùy chọn xem gộp một vài Trial đầu) để kiểm tra hình thái, "
            "trong khi toàn bộ dữ liệu $N_{\\mathrm{trials}}$ đầy đủ vẫn được lưu trong RAM để chuyển sang Bước 4."
        ),
        "equations": r"""
- **Mô hình tổng hợp nồng độ huyết tương cá thể $i$, giai đoạn $k$ tại thời điểm $t$:** $$C_{i,k}(t) = C_{\mathrm{IVIVC}}\!\left(t \mid \theta_{\mathrm{diss},i,k}\right) \cdot \exp\!\left(\eta_{i,\mathrm{BSV}} + \kappa_{i,k,\mathrm{WSV\_sys}}\right) \cdot \left(1 + \varepsilon_{i,k,t}\right)$$
- **Phân phối các thành phần ngẫu nhiên:** $$\eta_{i,\mathrm{BSV}} \sim \mathcal{N}\!\left(0,\, \sigma_{BSV}^2\right) \quad ; \quad \kappa_{i,k,\mathrm{WSV\_sys}} \sim \mathcal{N}\!\left(0,\, \sigma_{WSV,\mathrm{sys}}^2\right) \quad ; \quad \varepsilon_{i,k,t} \sim \mathcal{N}\!\left(0,\, \sigma_{\mathrm{res}}^2\right)$$
""",
        "usage_guide": (
            "1. Kiểm tra thanh cảnh báo đầu Bước 3 để biết chế độ chạy hiện tại là **Validated VBE** (khi Phân hệ 5 đã đạt) hay **Exploratory VBE**.\n"
            "2. Quan sát 3 biểu đồ của Trial 1: đường hòa tan cá thể R/T (từ Bước 1.3), đường cong $C_{\\mathrm{plasma}}(t)$ Spaghetti của các cá thể và trung bình hình học.\n"
            "3. Xác nhận đường cong không có giá trị âm bất thường, đỉnh $C_{\\max}$ và pha đuôi nằm trong khoảng lấy mẫu trước khi đọc NCA ở Bước 4."
        ),
        "example": (
            "**Ví dụ minh họa quy mô mô phỏng:** Khi chạy thiết kế `2x2 Crossover` với `N = 24` người tình nguyện và `N_trials = 50`, "
            "Bước 3 thực hiện mô phỏng $50 \\times 24 \\times 2 = 2.400$ hồ sơ huyết tương cá thể độc lập (tương đương $1.200$ cặp so sánh R–T), "
            "nhưng đồ thị Spaghetti chỉ vẽ 24 cặp của Trial #1 (48 đường cong) nhằm tránh quá tải trình duyệt."
        ),
    },
    {
        "id": "method_7_4_step4_individual_nca_lambdaz",
        "title": "Bước 4: Phân tích Dược động học Không ngăn (NCA) Cá thể & Chọn Cửa sổ Pha Cuối Thông minh Smart λz",
        "overview": (
            "**Mục đích (Bước 4):** Rút trích bộ chỉ số dược động học chuẩn quy định (`Cmax`, `AUC0-t`, `AUC0-inf`, `Tmax`, `t1/2`, `%AUC_extrap`) "
            "cho từng đường cong huyết tương cá thể trên toàn bộ các Trials từ Bước 3."
        ),
        "theory": (
            "- **Tích phân `Linear-Up / Log-Down`:** Ở đoạn tăng ($C_{j+1} \\ge C_j$) dùng công thức hình thang tuyến tính; "
            "ở đoạn giảm log-hàm mũ ($C_{j+1} < C_j$ và đều dương) dùng công thức hình thang logarit nhằm tránh ước lượng quá mức diện tích giữa hai điểm thưa.\n"
            "- **Thuật toán Smart $\\lambda_z$:** Quét các cửa sổ $\\ge 3$ điểm cuối cùng sau $T_{\\max}$ (chỉ lấy các điểm $> \\mathrm{LLOQ}$), chọn cửa sổ có $R^2_{\\mathrm{adj}}$ lớn nhất "
            "(với dung sai ưu tiên thêm điểm khi chênh lệch nhỏ) để tính $t_{1/2} = \\ln 2 / \\lambda_z$ và phần ngoại suy $AUC_{\\mathrm{extrap}} = C_{\\mathrm{last}}/\\lambda_z$."
        ),
        "equations": r"""
- **Quy tắc Log-Down ($C_j > C_{j+1} > 0$):** $$\Delta AUC_{\mathrm{log}} = \frac{C_j - C_{j+1}}{\ln(C_j / C_{j+1})} \cdot (t_{j+1} - t_j)$$
- **Ngoại suy $AUC_{0-\infty}$ & Phần trăm ngoại suy:** $$AUC_{0-\infty} = AUC_{0-t} + \frac{C_{\mathrm{last}}}{\lambda_z} \quad ; \quad \%\mathrm{AUC}_{\mathrm{extrap}} = \frac{AUC_{0-\infty} - AUC_{0-t}}{AUC_{0-\infty}} \times 100\%$$
""",
        "usage_guide": (
            "1. Mặc định chọn `Linear-Up / Log-Down` theo khuyến nghị chung FDA/EMA/ICH M13A.\n"
            "2. Nhập `vbe_lloq` sát độ nhạy phương pháp LC-MS/MS thực tế của hoạt chất.\n"
            "3. Ở Bước 4, rà soát cột `%AUC_extrap`: đảm bảo đại đa số cá thể dưới ngưỡng `20%` để `AUC0-inf` đủ độ tin cậy."
        ),
        "example": (
            "**Ví dụ so sánh Trapezoidal:** Tại đoạn giảm từ `C(12h) = 4.0 mg/L` xuống `C(24h) = 1.0 mg/L`: Hình thang thẳng cho $12\\times(4+1)/2 = 30.0$, "
            "trong khi Log-Down cho $12\\times(4-1)/\\ln(4) = 25.97\\,\\mathrm{mg\\cdot h/L}$ — chính xác với động học thải trừ bậc 1."
        ),
    },
    {
        "id": "method_7_5_step5_regulatory_be_and_pbe",
        "title": "Bước 5 (Phần I, II & III): Kiểm định Thống kê BE Pháp quy (TOST / EMA ABEL / US FDA RSABE / NTI), Xác suất P(BE) Đa Trial & Ma trận Độ nhạy",
        "overview": (
            "**Mục đích (Bước 5):** Tổng hợp kết quả tương đương sinh học theo chuẩn pháp quy qua **3 phần rõ ràng**: "
            "**Phần I** (Xác suất thành công đa Trial $P(\\mathrm{BE})$, Wilson 95% CI, MCSE & Forest Plot), "
            "**Phần II** (Báo cáo thống kê chi tiết của riêng `Trial 1`: TOST/RSABE/ABEL/NTI, ANOVA, Phillips Power, Wilcoxon/Hodges-Lehmann `Tmax`, Ngoại lai), và "
            "**Phần III** (Ma trận phân tích độ nhạy đa kịch bản)."
        ),
        "theory": (
            "- **Phần II (Chẩn đoán trên từng Trial & Chi tiết Trial 1):**\n"
            "  - **1. Standard ABE (TOST — Schuirmann 1987):** Chuyển log tự nhiên $\\ln(C_{\\max}), \\ln(AUC)$, khớp ANOVA/GLM (Sequence, Subject(Sequence), Period, Treatment) và kiểm tra 90% CI của $\\mathrm{GMR}_{T/R} \\subseteq [80.00\\%, 125.00\\%]$.\n"
            "  - **2. EMA ABEL (HVD):** Áp dụng riêng cho **`Cmax`** trên Replicate khi $CV_{wR} > 30\\%$ ($s_{wR} > 0.29356$, trần $CV_{wR} = 50\\%$), mở rộng biên theo $\\exp(\\pm 0.760\\, s_{wR,\\mathrm{capped}})$ kèm $\\mathrm{GMR} \\in [80\\%, 125\\%]$; **AUC luôn giữ biên cố định 80–125%**.\n"
            "  - **3. US FDA RSABE (HVD):** Áp dụng cho **cả `Cmax` và `AUC`** trên Replicate khi $s_{wR} \\ge 0.294$: kiểm đồng thời **Cận trên 95% Howe I (`scaled_upper_95 <= 0`)** và $\\mathrm{GMR} \\in [80\\%, 125\\%]$.\n"
            "  - **4. FDA NTI:** Trên Full Replicate kiểm đồng thời `UCB95 <= 0` (với $\\theta_{\\mathrm{NTI}}$ chặt), cận `[80, 125]%` và **tỷ số độ lệch chuẩn nội cá thể $s_{wT}/s_{wR}$ cận trên 90% $\\le 2.5$**.\n"
            "  - **5. Bổ trợ Trial 1:** Hiển thị power TOST hậu nghiệm cho tiêu chí giới hạn cố định, kiểm định phi tham số **`Tmax` (Wilcoxon + Hodges–Lehmann 90% CI)** và sàng lọc ngoại lai **Studentized Residuals ($|r| > 3.0$) & Tukey ($3\\times\\mathrm{IQR}$)**.\n"
            "- **Phần I (Đa Trial $P(\\mathrm{BE})$) & Phần III (Ma trận Độ nhạy):** Tính tỷ lệ đạt BE trên toàn bộ trial yêu cầu để đối chiếu mục tiêu kèm **Wilson Score 95% CI** và sai số chuẩn Monte Carlo **MCSE** để loại trừ may rủi của 1 thử nghiệm đơn lẻ; đồng thời chạy 6 kịch bản căng thẳng ở Phần III."
        ),
        "equations": r"""
- **Standard TOST 90% CI & EMA ABEL (`Cmax`, $30\% < CV_{wR} \le 50\%$):** $$\mathrm{CI}_{90\%} = 100 \cdot \exp\!\left((\bar{Y}_T - \bar{Y}_R) \pm t_{0.05,\,\nu}\cdot \mathrm{SE}_{\mathrm{diff}}\right) \quad ; \quad \text{Limits}_{\mathrm{ABEL}} = 100 \cdot \exp\!\left(\pm 0.760 \cdot \min(s_{wR},\, 0.47238)\right)$$
- **US FDA RSABE Criterion (Howe I 95% UCB):** $$\theta_s = \left(\frac{\ln 1.25}{0.25}\right)^2 \approx 0.7966 \quad ; \quad H_{0,\mathrm{RSABE}} \text{ rejected iff } \mathrm{UCB}_{95\%}\!\left[(\bar{Y}_T - \bar{Y}_R)^2 - \theta_s\, s_{wR}^2\right] \le 0 \;\land\; \mathrm{GMR} \in [80\%,\, 125\%]$$
- **Xác suất thành công $P(\mathrm{BE})$, MCSE & Wilson Score 95% CI:** $$\hat{P}(\mathrm{BE}) = \frac{N_{\mathrm{passing}}}{N_{\mathrm{requested}}} \times 100\% \quad ; \quad \mathrm{MCSE}_{\mathrm{pct}} = 100 \times \sqrt{\frac{\hat{p}\,(1 - \hat{p})}{N_{\mathrm{requested}}}} \quad ; \quad \mathrm{CI}_{95\%,\mathrm{Wilson}} = \frac{\hat{p} + \frac{z^2}{2n} \pm z\sqrt{\frac{\hat{p}(1-\hat{p})}{n} + \frac{z^2}{4n^2}}}{1 + \frac{z^2}{n}} \times 100\%$$
""",
        "usage_guide": (
            "1. Xem **Phần I** trước tiên: dùng `vbe_n_trials >= 50` khi chốt báo cáo để `MCSE` nhỏ và quan sát Forest Plot toàn cục.\n"
            "2. Đọc **Phần II (`Trial 1`)** để kiểm tra chi tiết bảng `II.1` (TOST/RSABE), `II.2` (ANOVA & Phillips Power), `II.3` (Tmax Hodges-Lehmann), `II.4` (Outliers).\n"
            "3. Chạy **Phần III (Ma trận Độ nhạy)** để đánh giá độ bền vững khi `CV_intra × 1.3` hoặc lệch hòa tan."
        ),
        "example": (
            "**Ví dụ tổng hợp Step 5:** Với HVD có `CV_wR(Cmax) = 38%` (`s_wR = 0.367`), EMA ABEL chỉ mở biên `Cmax` ra `[75.6% – 132.2%]` (AUC khóa `80–125%`), "
            "còn FDA RSABE áp dụng cho cả `Cmax` và `AUC`. Nếu chạy `50` Trials và có `42` Trials đạt BE: "
            "$\\hat{P}(\\mathrm{BE}) = 84.0\\%$, $\\mathrm{MCSE} = 5.18\\%$ và 95% CI Wilson = `[71.5%, 91.7%]`."
        ),
    },
]


# ==============================================================================
# 3. BẢNG THUẬT NGỮ CHUYÊN NGÀNH SONG NGỮ (30 THUẬT NGỮ, 6 NHÓM)
# ==============================================================================

TAB7_GLOSSARY_CATEGORIES: List[str] = [
    "1. Tương đồng Hòa tan & Mô hình Động học",
    "2. Thiết kế Thử nghiệm & Cỡ mẫu",
    "3. Phân tách Phương sai & Mô phỏng Cá thể",
    "4. Phân tích NCA & Tiền xử lý PK",
    "5. Thống kê BE (TOST / RSABE / ABEL / NTI)",
    "6. Đa thử nghiệm P(BE) & Chẩn đoán Trial 1",
]

TAB7_GLOSSARY_ENTRIES: List[Dict[str, str]] = [
    # Nhóm 1
    {
        "term_vi": "Hệ số Tương đồng f2 & Hệ số Khác biệt f1",
        "term_en": "Similarity Factor f2 & Difference Factor f1",
        "abbr": "f1 / f2",
        "category": "1. Tương đồng Hòa tan & Mô hình Động học",
        "definition": "Hai chỉ số so sánh phi mô hình đánh giá khoảng cách điểm-đối-điểm giữa đường cong hòa tan trung bình của T và R.",
        "role_in_tab7": "Tính tự động tại Bước 1.2 theo chế độ US FDA hoặc EMA (tiêu chuẩn f2 >= 50, f1 <= 15).",
        "formula_unit": "f2 ∈ [0, 100]; f1 ≥ 0",
        "example": "f2 = 64.2 và f1 = 7.8 đạt chuẩn tương đồng hòa tan in vitro.",
        "related_topics": "Bootstrap f2; Quy tắc 85%",
    },
    {
        "term_vi": "Bootstrap f2 (Cận dưới 90% CI)",
        "term_en": "Bootstrap Similarity Factor f2 (90% Lower Bound)",
        "abbr": "Boot f2 CI90_low",
        "category": "1. Tương đồng Hòa tan & Mô hình Động học",
        "definition": "Kỹ thuật tái lấy mẫu (resampling) 5.000 lần từ phân bố hòa tan viên thuốc để ước lượng cận dưới 90% khoảng tin cậy của f2 khi %CV vượt giới hạn hợp lệ của f2 thông thường.",
        "role_in_tab7": "Tự động kích hoạt ở Bước 1.2 khi CV > 20% ở mốc đầu hoặc CV > 10% ở các mốc sau.",
        "formula_unit": "CI90_low >= 50.0 (5.000 lần lặp)",
        "example": "Dù CV_T(1h) = 23%, CI90_low của Bootstrap f2 đạt 54.1 >= 50 -> kết luận tương đồng.",
        "related_topics": "Hệ số f2; EMA Guideline",
    },
    {
        "term_vi": "Quy tắc Cắt Mốc >= 85% trong f2",
        "term_en": "85% Dissolution Cutoff Rule for f2",
        "abbr": "85% Rule",
        "category": "1. Tương đồng Hòa tan & Mô hình Động học",
        "definition": "Quy tắc loại bớt các mốc hòa tan dư thừa ở pha bình nguyên trên 85% để tránh làm thổi phồng giả tạo giá trị f2.",
        "role_in_tab7": "Công tắc `vbe_f2_apply_85_rule`: EMA lấy tới mốc đầu tiên một trong hai đạt >=85%; FDA lấy tới khi cả hai đạt >=85%.",
        "formula_unit": "Mốc thời gian đưa vào tổng Σ",
        "example": "Nếu R và T cùng tan 92% ở 6h, 96% ở 8h, 98% ở 12h, chỉ giữ lại mốc 6h.",
        "related_topics": "US FDA vs EMA f2",
    },
    {
        "term_vi": "Tiêu chí Thông tin Akaike Hiệu chỉnh (AICc)",
        "term_en": "Corrected Akaike Information Criterion",
        "abbr": "AICc",
        "category": "1. Tương đồng Hòa tan & Mô hình Động học",
        "definition": "Chỉ số chọn mô hình tốt nhất bằng cách kết hợp sai số khớp dữ liệu và lượng phạt bổ sung dành riêng cho cỡ mẫu nhỏ n.",
        "role_in_tab7": "Xếp hạng tự động 6 mô hình hòa tan cho R và T tại Bước 1.3 (giá trị nhỏ hơn là tốt hơn).",
        "formula_unit": "Vô thứ nguyên (thấp nhất = tối ưu)",
        "example": "Weibull có AICc = 18.4 thắng Makoid-Banakar AICc = 24.9 khi số điểm đo n=7.",
        "related_topics": "6 Mô hình Hòa tan",
    },
    {
        "term_vi": "Mô hình Makoid-Banakar Đơn điệu",
        "term_en": "Monotonically Clamped Makoid-Banakar Model",
        "abbr": "MB Model",
        "category": "1. Tương đồng Hòa tan & Mô hình Động học",
        "definition": "Hàm hòa tan kinh nghiệm 3–4 tham số D(t) = k·t^n·exp(-c·t), được mã nguồn giữ hằng số sau đỉnh t_peak = n/c để ngăn nồng độ hòa tan suy giảm ngược.",
        "role_in_tab7": "Một trong 6 mô hình tại Bước 1.3 giúp khớp tốt hồ sơ vừa có pha tăng mũ vừa có bình nguyên.",
        "formula_unit": "k_mb, n_exp, c_decay, Dmax, tlag",
        "example": "Chặn đơn điệu sau đỉnh bảo vệ tốc độ R_in không bị âm trong phép tích chập Bước 3.",
        "related_topics": "Tích chập IVIVC",
    },
    # Nhóm 2
    {
        "term_vi": "Thiết kế Chéo 2×2 (2x2 Crossover)",
        "term_en": "Two-Sequence Two-Period Crossover Design",
        "abbr": "2x2 Crossover",
        "category": "2. Thiết kế Thử nghiệm & Cỡ mẫu",
        "definition": "Mỗi đối tượng nhận lần lượt cả T và R qua hai giai đoạn cách nhau thời gian rửa trôi (washout) theo hai trình tự ngẫu nhiên TR và RT.",
        "role_in_tab7": "Thiết kế mặc định trong Bước 2 để chạy TOST 80–125% với cỡ mẫu nhỏ nhất.",
        "formula_unit": "Chuỗi TR / RT; bậc tự do df = N - 2",
        "example": "24 người chia làm 12 người nhóm TR và 12 người nhóm RT.",
        "related_topics": "Washout; Replicate Design",
    },
    {
        "term_vi": "Thiết kế Lặp Lại 3 hoặc 4 Giai đoạn (Replicate Design)",
        "term_en": "Partial (3-Period) and Full (4-Period) Replicate Designs",
        "abbr": "3P / 4P Replicate",
        "category": "2. Thiết kế Thử nghiệm & Cỡ mẫu",
        "definition": "Thiết kế trong đó mỗi đối tượng dùng ít nhất sản phẩm Đối chiếu R từ 2 lần trở lên (`TRR/RTR/RRT`) hoặc lặp cả R và T (`TRTR/RTRT`).",
        "role_in_tab7": "Điều kiện BẮT BUỘC ở Bước 2 & 5 để ước tính độ lệch chuẩn nội cá thể của riêng thuốc đối chứng `s_wR` phục vụ ABEL, RSABE và FDA NTI.",
        "formula_unit": "3 hoặc 4 giai đoạn/người",
        "example": "Dùng 4-Period TRTR/RTRT cho thuốc HVD khi nộp hồ sơ US FDA RSABE hoặc NTI.",
        "related_topics": "s_wR; RSABE; ABEL",
    },
    {
        "term_vi": "Thiết kế Song song (Parallel Design)",
        "term_en": "Two-Arm Parallel Group Design",
        "abbr": "Parallel",
        "category": "2. Thiết kế Thử nghiệm & Cỡ mẫu",
        "definition": "Mỗi nhóm tình nguyện viên chỉ nhận duy nhất R hoặc duy nhất T (không chéo giai đoạn).",
        "role_in_tab7": "Lựa chọn tại Bước 2 cho thuốc có thời gian bán thải cực dài; sai số chuẩn gộp cả BSV + WSV.",
        "formula_unit": "df = N - 2; dùng Welch/t-test độc lập",
        "example": "Cỡ mẫu cần lớn hơn nhiều so với 2x2 Crossover do không loại trừ được BSV.",
        "related_topics": "CV_inter; CV_intra",
    },
    {
        "term_vi": "Thời gian Rửa trôi (Washout Period)",
        "term_en": "Washout Period",
        "abbr": "Washout",
        "category": "2. Thiết kế Thử nghiệm & Cỡ mẫu",
        "definition": "Khoảng thời gian nghỉ giữa hai giai đoạn uống thuốc kế tiếp trong thiết kế chéo để đảm bảo thuốc giai đoạn trước thải trừ hoàn toàn (> 5 lần t1/2 hiệu dụng).",
        "role_in_tab7": "Điều khiển bởi `vbe_washout_days` và kiểm tra tự động so với `t_half_systemic` trong `check_ivivc_applicability()`.",
        "formula_unit": "Ngày (days) hoặc Giờ (h)",
        "example": "Hệ thống cảnh báo nếu Washout < 5×t1/2 vì dễ gây hiệu ứng dư tồn (carryover).",
        "related_topics": "Crossover; Carryover",
    },
    {
        "term_vi": "Hoạch định Cỡ mẫu Sống (Live Sample Size Calculator)",
        "term_en": "TOST Sample Size Planning Calculator",
        "abbr": "Step 2.1 Calc",
        "category": "2. Thiết kế Thử nghiệm & Cỡ mẫu",
        "definition": "Công cụ ước tính số người tối thiểu cần thu nhận (đã hiệu chỉnh tỷ lệ bỏ cuộc Dropout%) để đạt lực thống kê mục tiêu (thường 80% hoặc 90%).",
        "role_in_tab7": "Hàm `plan_be_sample_size()` chạy trực tiếp ở Bước 2.1 hỗ trợ cả Standard 80–125%, NTI và Custom.",
        "formula_unit": "N_evaluable & N_enroll",
        "example": "Với CV_intra = 25%, GMR = 0.95, Power 80% cần khoảng N = 28 người hoàn thành.",
        "related_topics": "Phillips Power; Dropout",
    },
    # Nhóm 3
    {
        "term_vi": "Phân tách & Khấu trừ Phương sai Hòa tan (Variance Segregation)",
        "term_en": "Variance Segregation / Dissolution Variance Deduction",
        "abbr": "Var. Segregation",
        "category": "3. Phân tách Phương sai & Mô phỏng Cá thể",
        "definition": "Cơ chế trừ đi phần đóng góp phương sai từ biến thiên viên thuốc (`CV_diss`) ra khỏi tổng `CV_intra` nhằm tránh tính trùng lặp biến thiên hai lần trong mô phỏng VBE.",
        "role_in_tab7": "Công tắc `vbe_deduct_diss_var` tại Bước 2.3 trong `simulate_vbe_trials_with_ivivc()`.",
        "formula_unit": "sigma_WSV_sys = sqrt(sigma_tot^2 - sigma_diss^2)",
        "example": "Nếu không khấu trừ, CV mô phỏng thực tế bị đội từ 20% lên ~22.5% làm giảm giả tạo P(BE).",
        "related_topics": "CV_intra; CV_diss",
    },
    {
        "term_vi": "Biến thiên Liên cá thể (BSV / CV_inter)",
        "term_en": "Between-Subject Variability",
        "abbr": "BSV / CV_inter",
        "category": "3. Phân tách Phương sai & Mô phỏng Cá thể",
        "definition": "Mức độ khác biệt dược động học cố hữu giữa người này với người khác (do cân nặng, tuổi, kiểu gen enzym gan CYP, lưu lượng máu).",
        "role_in_tab7": "Ô nhập `vbe_cv_inter_pct` ảnh hưởng độ rộng giải biểu đồ Spaghetti (Bước 3) và chi phối thiết kế Song song.",
        "formula_unit": "CV% -> sigma_BSV = sqrt(ln(1 + CV^2))",
        "example": "Trong 2x2 Crossover, hiệu ứng BSV bị triệt tiêu khi trừ paired (Y_T - Y_R) trên cùng một người.",
        "related_topics": "WSV; Parallel Design",
    },
    {
        "term_vi": "Biến thiên Nội cá thể (WSV / CV_intra)",
        "term_en": "Within-Subject Variability",
        "abbr": "WSV / CV_intra",
        "category": "3. Phân tách Phương sai & Mô phỏng Cá thể",
        "definition": "Dao động sinh khả dụng ngẫu nhiên của CÙNG một người khi uống thuốc ở hai thời điểm khác nhau (pH dạ dày ngày hôm nay vs tuần sau, nhu động ruột).",
        "role_in_tab7": "Thông số then chốt quyết định độ rộng 90% CI trong thiết kế chéo và quyết định có kích hoạt RSABE/ABEL (>30%) hay không.",
        "formula_unit": "CV% (hoặc tách riêng CV_intra_R & CV_intra_T)",
        "example": "CV_intra = 35% đưa thuốc vào nhóm Biến thiên Cao (HVD).",
        "related_topics": "s_wR; Variance Segregation",
    },
    {
        "term_vi": "Biểu đồ Spaghetti Đường cong Cá thể",
        "term_en": "Individual Plasma Profile Spaghetti Plot",
        "abbr": "Spaghetti Plot",
        "category": "3. Phân tách Phương sai & Mô phỏng Cá thể",
        "definition": "Biểu đồ chồng hàng chục đường cong C_plasma(t) của từng đối tượng ảo trong Trial 1 cùng đường trung bình quần thể và dải tin cậy 90% PI.",
        "role_in_tab7": "Hiển thị trực tiếp ở Bước 3 (Subplot 2 & 3) để kiểm tra trực quan tính phi âm và độ phân tán R vs T.",
        "formula_unit": "N đường cong C_i(t) (mg/L)",
        "example": "Quan sát xem các đường R và T có chồng lấn đồng đều quanh đường trung bình hay xuất hiện nhóm tách lớp.",
        "related_topics": "Trial 1; Monte Carlo",
    },
    # Nhóm 4
    {
        "term_vi": "Tích phân Hình thang Linear-Up / Log-Down",
        "term_en": "Linear-Up / Logarithmic-Down Trapezoidal Rule",
        "abbr": "Lin-Up/Log-Down",
        "category": "4. Phân tích NCA & Tiền xử lý PK",
        "definition": "Phương pháp tính AUC hỗn hợp: dùng đường thẳng khi nồng độ đang tăng hoặc bằng, và nội suy logarit khi nồng độ đang giảm hàm mũ.",
        "role_in_tab7": "Phương pháp mặc định chuẩn quốc tế ở Bước 4 (`compute_vbe_individual_nca`).",
        "formula_unit": "(mg/L)·h = mg·h/L",
        "example": "Khắc phục sai số thặng dư khi khoảng thời gian lấy mẫu pha thải trừ giãn thưa (ví dụ 12h -> 24h).",
        "related_topics": "AUC0-t; AUC0-inf",
    },
    {
        "term_vi": "Thuật toán Chọn Pha Cuối Thông minh (Smart λz)",
        "term_en": "Automated Smart Terminal Slope Selection",
        "abbr": "Smart λz",
        "category": "4. Phân tích NCA & Tiền xử lý PK",
        "definition": "Thuật toán tự động khảo sát các tập hợp điểm cuối trên thang bán logarit để tìm hằng số tốc độ thải trừ pha cuối `λz` có Adjusted R² tốt nhất.",
        "role_in_tab7": "Tích hợp trong `compute_single_profile_nca()` để tự động tính `t1/2` và `AUC0-inf` cho hàng nghìn cá thể.",
        "formula_unit": "λz (h⁻¹) -> t1/2 = ln(2)/λz (h)",
        "example": "Yêu cầu tối thiểu 3 điểm > LLOQ sau đỉnh Tmax để hồi quy λz.",
        "related_topics": "%AUC_extrap; LLOQ",
    },
    {
        "term_vi": "Giới hạn Định lượng Dưới (LLOQ)",
        "term_en": "Lower Limit of Quantification",
        "abbr": "LLOQ",
        "category": "4. Phân tích NCA & Tiền xử lý PK",
        "definition": "Ngưỡng nồng độ thấp nhất mà phương pháp định lượng (LC-MS/MS) đo được với độ đúng và độ chính xác chấp nhận được; mẫu dưới LLOQ bị đặt về 0/BLQ.",
        "role_in_tab7": "Cấu hình qua `vbe_lloq` ảnh hưởng đến số điểm hợp lệ khi tính λz và AUC0-t ở Bước 4.",
        "formula_unit": "mg/L (cùng đơn vị PK)",
        "example": "Nếu đặt LLOQ quá cao, hàng loạt mẫu giờ 18–24h bị quy về 0 làm giảm giả tạo AUC0-t.",
        "related_topics": "AUC0-t; Smart λz",
    },
    {
        "term_vi": "Phần trăm Ngoại suy AUC (%AUC_extrap)",
        "term_en": "Percentage of Extrapolated Area Under Curve",
        "abbr": "%AUC_extrap",
        "category": "4. Phân tích NCA & Tiền xử lý PK",
        "definition": "Tỷ lệ phần diện tích ngoại suy từ mốc đo cuối `t_last` ra vô cùng so với tổng `AUC0-inf`.",
        "role_in_tab7": "Chỉ số kiểm tra chất lượng lưới lấy mẫu PK tại Bước 4 (khuyến nghị pháp quy <= 20%).",
        "formula_unit": "100 * (C_last / λz) / AUC0-inf (%)",
        "example": "Nếu %AUC_extrap = 28%, cần kéo dài thời điểm lấy mẫu cuối ở Bước 2 từ 24h lên 36h hoặc 48h.",
        "related_topics": "AUC0-inf; Lưới PK",
    },
    # Nhóm 5
    {
        "term_vi": "Kiểm định Hai phía Một bên (TOST — 90% CI)",
        "term_en": "Two One-Sided Tests (Standard Average Bioequivalence)",
        "abbr": "TOST / ABE",
        "category": "5. Thống kê BE (TOST / RSABE / ABEL / NTI)",
        "definition": "Phương pháp thống kê chuẩn kiểm tra xem khoảng tin cậy 90% của tỷ số trung bình nhân T/R (GMR) có lọt trọn vào biên [80.00%, 125.00%] hay không (tương đương 2 test 1 phía mức α = 0.05).",
        "role_in_tab7": "Tiêu chuẩn mặc định ở Bước 5 cho Cmax, AUC0-t và AUC0-inf.",
        "formula_unit": "90% CI ⊆ [80.00%, 125.00%]",
        "example": "GMR = 96.5% (90% CI: 90.2% – 103.2%) -> ĐẠT Standard ABE.",
        "related_topics": "GMR; ANOVA",
    },
    {
        "term_vi": "Tỷ số Trung bình Nhân (GMR T/R)",
        "term_en": "Geometric Mean Ratio (Test / Reference)",
        "abbr": "GMR (%)",
        "category": "5. Thống kê BE (TOST / RSABE / ABEL / NTI)",
        "definition": "Tỷ số giữa trung bình nhân của nhóm Thử nghiệm (T) và Đối chiếu (R), tính bằng exp(Mean_diff_log) × 100%.",
        "role_in_tab7": "Trụ tâm của mọi đánh giá BE từ TOST, Forest Plot, RSABE đến ABEL trong Bước 5.",
        "formula_unit": "Phần trăm (%)",
        "example": "GMR = 100% là lý tưởng; GMR < 80% hoặc > 125% luôn rớt cả RSABE lẫn ABEL.",
        "related_topics": "TOST; Forest Plot",
    },
    {
        "term_vi": "Thuốc Biến thiên Cao (HVD) & Độ lệch chuẩn Tham chiếu s_wR",
        "term_en": "Highly Variable Drug & Reference Within-Subject SD",
        "abbr": "HVD / s_wR",
        "category": "5. Thống kê BE (TOST / RSABE / ABEL / NTI)",
        "definition": "Thuốc có biến thiên nội cá thể của sản phẩm đối chiếu vượt quá 30% (`CV_wR > 30%`, tương ứng `s_wR >= 0.29356`), đòi hỏi áp dụng biên mở rộng có tỷ lệ.",
        "role_in_tab7": "Được `core/vbe_engine.py` đo trực tiếp từ dữ liệu lặp R trong thiết kế Replicate để tự động chuyển giữa TOST và ABEL/RSABE.",
        "formula_unit": "CV_wR (%) = 100·sqrt(exp(s_wR^2) - 1)",
        "example": "Khi s_wR < 0.294, ngay cả khi bật công tắc HVD, hệ thống vẫn áp biên chuẩn 80–125%.",
        "related_topics": "EMA ABEL; FDA RSABE",
    },
    {
        "term_vi": "Mở rộng Biên Trung bình EMA (ABEL)",
        "term_en": "EMA Average Bioequivalence with Expanding Limits",
        "abbr": "EMA ABEL",
        "category": "5. Thống kê BE (TOST / RSABE / ABEL / NTI)",
        "definition": "Quy định của EMA cho phép nới biên 90% CI cho **riêng Cmax** theo hàm mũ `exp(±0.760·s_wR)` (tối đa tại CV_wR=50%: 69.84%–143.19%) kèm điều kiện `GMR ∈ [80, 125]%`; **AUC luôn khóa 80–125%**.",
        "role_in_tab7": "Kích hoạt tại Bước 5 khi chọn chế độ `EMA / EU` + bật `vbe_enable_rsabe_hvd` trên thiết kế Replicate.",
        "formula_unit": "k = 0.760; cap CV_wR = 50%",
        "example": "Với CV_wR(Cmax) = 40%, biên mở rộng EMA thành [74.6% – 134.1%].",
        "related_topics": "FDA RSABE; HVD",
    },
    {
        "term_vi": "Sinh khả dụng Tương đương Chia tỷ lệ FDA (RSABE — Howe UCB95)",
        "term_en": "US FDA Reference-Scaled Average Bioequivalence",
        "abbr": "FDA RSABE",
        "category": "5. Thống kê BE (TOST / RSABE / ABEL / NTI)",
        "definition": "Phương pháp của US FDA cho thuốc HVD (`s_wR >= 0.294`, áp dụng cho cả Cmax và AUC) dùng bất đẳng thức tuyến tính hóa và cận trên 95% theo Howe (`UCB95 <= 0`) kết hợp `GMR ∈ [80, 125]%`.",
        "role_in_tab7": "Kích hoạt tại Bước 5 khi chọn `US FDA` + `vbe_enable_rsabe_hvd` trên thiết kế Replicate.",
        "formula_unit": "UCB95 <= 0 & GMR ∈ [80, 125]%",
        "example": "Khác EMA ABEL, FDA RSABE áp dụng chuẩn tỷ lệ cho cả thông số Cmax lẫn AUC nếu CV_wR >= 30%.",
        "related_topics": "EMA ABEL; Replicate Design",
    },
    {
        "term_vi": "Thuốc Cửa sổ Trị liệu Hẹp (NTI)",
        "term_en": "Narrow Therapeutic Index Drug Criteria",
        "abbr": "NTI",
        "category": "5. Thống kê BE (TOST / RSABE / ABEL / NTI)",
        "definition": "Nhóm thuốc đòi hỏi độ chính xác liều cực cao: dùng tiêu chuẩn chia tỷ lệ NTI chặt chẽ (`UCB95 <= 0`) kèm kiểm tra **tỷ số độ lệch chuẩn nội cá thể (cận trên 90% <= 2.5)** trên Full Replicate.",
        "role_in_tab7": "Chọn NTI ở Bước 2.1. Bước 5 áp dụng cùng cấu hình.",
        "formula_unit": "EMA [90.00%, 111.11%] theo chỉ tiêu. FDA UCB95 ≤ 0, ABE [80, 125]% và UCL90 của s_wT/s_wR ≤ 2.5.",
        "example": "Warfarin, levothyroxine, digoxin cần kiểm soát chặt cả trung bình GMR lẫn độ đồng đều phương sai.",
        "related_topics": "4-Period Full Replicate",
    },
    # Nhóm 6
    {
        "term_vi": "Xác suất Thành công VBE P(BE) & 95% CI Wilson",
        "term_en": "Probability of Bioequivalence & Wilson 95% CI",
        "abbr": "P(BE)",
        "category": "6. Đa thử nghiệm P(BE) & Chẩn đoán Trial 1",
        "definition": "Tỷ lệ phần trăm các thử nghiệm ảo hợp lệ đồng thời đạt mọi tiêu chuẩn BE trên tất cả các endpoint quy định (Cmax & AUC), kèm khoảng tin cậy nhị thức chính xác Wilson.",
        "role_in_tab7": "Chỉ số tổng hợp cao nhất tại Phần I.1 của Bước 5 (`P_BE_pct`, `P_BE_ci95_low..high`).",
        "formula_unit": "Phần trăm (0–100%)",
        "example": "P(BE) = 88.0% (95% CI: 76.2% – 94.4%) trên 50 thử nghiệm ảo.",
        "related_topics": "MCSE; Forest Plot",
    },
    {
        "term_vi": "Sai số Chuẩn Monte Carlo (MCSE)",
        "term_en": "Monte Carlo Standard Error",
        "abbr": "MCSE",
        "category": "6. Đa thử nghiệm P(BE) & Chẩn đoán Trial 1",
        "definition": "Độ bất định thống kê của chính ước lượng xác suất `P(BE)` gây ra do số lần lặp hữu hạn `N_trials` của thuật toán mô phỏng.",
        "role_in_tab7": "Hiển thị tại Phần I.1 (`P_BE_mcse_pct`) giúp đánh giá xem đã chạy đủ số Trials hay chưa.",
        "formula_unit": "Điểm phần trăm (%)",
        "example": "Với 10 Trials, MCSE có thể lên tới ±15%; nâng lên 100 Trials kéo MCSE xuống dưới ±5%.",
        "related_topics": "P(BE); N_trials",
    },
    {
        "term_vi": "Biểu đồ Rừng Đa thử nghiệm (Forest Plot)",
        "term_en": "Multi-Trial GMR & 90% CI Forest Plot",
        "abbr": "Forest Plot",
        "category": "6. Đa thử nghiệm P(BE) & Chẩn đoán Trial 1",
        "definition": "Biểu đồ xếp chồng toàn bộ `N_trials` thử nghiệm ảo, mỗi dòng vẽ điểm GMR và thanh 90% CI đối chiếu trực quan với ranh giới 80%–125%.",
        "role_in_tab7": "Biểu đồ chính ở Phần I.2 giúp nhận diện lý do thất bại BE (lệch tâm GMR hay quá rộng biên do CV).",
        "formula_unit": "GMR & 90% CI (%) theo Trial",
        "example": "Nhìn Forest Plot thấy các thanh CI rất hẹp nhưng đều lệch sang trái 85% -> nguyên nhân là lệch GMR chứ không phải thiếu cỡ mẫu.",
        "related_topics": "P(BE); TOST",
    },
    {
        "term_vi": "Lực Thống kê Hậu kiểm TOST (Phillips Exact Power)",
        "term_en": "Post-hoc TOST Statistical Power (Phillips 1990)",
        "abbr": "Phillips Power",
        "category": "6. Đa thử nghiệm P(BE) & Chẩn đoán Trial 1",
        "definition": "Xác suất bác bỏ đúng giả thuyết không tương đương được tính chính xác dựa trên hàm phân phối $t$ phi tâm theo công thức kinh điển của Phillips tại chính `CV_intra` và `N` quan sát được ở Trial 1.",
        "role_in_tab7": "Hiển thị tại Mục II.2 (Bước 5) cho Trial 1 để chẩn đoán sức mạnh của thử nghiệm đơn lẻ.",
        "formula_unit": "Phần trăm (0–100%)",
        "example": "Nếu Phillips Power chỉ đạt 52%, cỡ mẫu Trial 1 quá thiếu để kết luận tự tin.",
        "related_topics": "ANOVA Trial 1; Cỡ mẫu N",
    },
    {
        "term_vi": "Kiểm định Tmax Phi tham số (Wilcoxon & Hodges–Lehmann)",
        "term_en": "Nonparametric Tmax Analysis (Wilcoxon & Hodges-Lehmann 90% CI)",
        "abbr": "Wilcoxon / HL",
        "category": "6. Đa thử nghiệm P(BE) & Chẩn đoán Trial 1",
        "definition": "Kiểm định phi tham số độ dịch chuyển thời gian đạt đỉnh `Tmax(T) - Tmax(R)` (trên giá trị rời rạc lấy mẫu máu) bằng kiểm định Wilcoxon và ước lượng trung vị hiệu Hodges–Lehmann.",
        "role_in_tab7": "Hiển thị ở Mục II.3 cho Trial 1 nhằm phát hiện công thức hấp thu chậm pha dù AUC và Cmax đạt BE.",
        "formula_unit": "Giờ (h) & p-value",
        "example": "Hiệu Tmax Hodges–Lehmann = +0.25h (p = 0.62) -> tốc độ đạt đỉnh tương đồng tốt.",
        "related_topics": "Tmax; Tlag",
    },
    {
        "term_vi": "Ngoại lai Thống kê (Studentized |r|>3 & Tukey 3×IQR)",
        "term_en": "PK Statistical Outliers (Studentized Residuals & Tukey Fences)",
        "abbr": "Outliers",
        "category": "6. Đa thử nghiệm P(BE) & Chẩn đoán Trial 1",
        "definition": "Hai tiêu chí chuẩn quốc tế nhận diện đối tượng bất thường trong Trial 1: phần dư chuẩn hóa ANOVA $|r| > 3.0$ hoặc nằm ngoài hàng rào cực đoan $Q_1 - 3\\cdot\\mathrm{IQR}, Q_3 + 3\\cdot\\mathrm{IQR}$ trên thang log-ratio.",
        "role_in_tab7": "Hiển thị ở Mục II.4 (Bước 5) kèm bảng đánh giá lại TOST sau khi loại trừ đối tượng ngoại lai (Sensitivity Exclusion).",
        "formula_unit": "|r| > 3.0 hoặc 3×IQR",
        "example": "Theo EMA/FDA, KHÔNG được loại bỏ ngoại lai khỏi phân tích chính nếu không có nguyên nhân lâm sàng rõ ràng (nôn thuốc), chỉ dùng làm phân tích độ nhạy.",
        "related_topics": "ANOVA Trial 1; Sensitivity",
    },
]


# ==============================================================================
# 4. 8 CHỦ ĐỀ TỰ HỌC CÓ TRÌNH TỰ (3 CẤP ĐỘ + BÀI KIỂM TRA)
# ==============================================================================

TAB7_SELF_LEARNING_TOPICS: List[Dict[str, Any]] = [
    {
        "id": "SL7_B1",
        "level": "1. Cơ bản (Basic)",
        "title": "SL7-B1: Tổng quan Chuỗi 5 Bước End-to-End Virtual Bioequivalence (VBE)",
        "objectives": [
            "Tóm tắt được luồng dữ liệu qua 5 bước liên hoàn của quy trình Tương đương Sinh học Ảo (VBE) tại Phân hệ 7.",
            "Phân biệt được vai trò của dữ liệu hòa tan thực nghiệm R, T (Bước 1) với các mô hình UIR và IVIVC Level A đã khóa từ Phân hệ 1 và Phân hệ 4.",
            "Giải thích được lý do vẫn có thể tiến hành mô phỏng VBE ở Bước 3–5 khi f2 < 50 ở Bước 1.2 để đánh giá rủi ro in vivo thực tế đối với chế phẩm giải phóng kéo dài.",
            "Kiểm tra được trạng thái sẵn sàng của chuỗi 5 bước và nhãn cảnh báo `VBE Thăm dò (Chưa đạt Thẩm định nội IVIVC)` trên 4 thẻ chỉ số đầu Phân hệ 7.",
        ],
        "prerequisites": ["Hoàn thành Phân hệ 1, 4 và 5"],
        "theory": (
            "Thay vì chỉ dự đoán 1 đường cong trung bình như Phân hệ 6, Phân hệ 7 mô phỏng toàn bộ một nghiên cứu lâm sàng tương đương sinh học ảo hoàn chỉnh qua 5 chặng:\n"
            "1. **Bước 1:** Đo lường khoảng cách hòa tan in vitro ($f_1/f_2$ + Bootstrap) và mô hình hóa R, T bằng 6 động học để sẵn sàng sinh cá thể.\n"
            "2. **Bước 2:** Chọn thiết kế (`2x2`, `Parallel`, `Replicate`), hoạch định cỡ mẫu `N`, và tách riêng biến thiên hòa tan thuốc vs biến thiên sinh lý người.\n"
            "3. **Bước 3:** Tích chập IVIVC Level A từng cá thể trên từng thử nghiệm.\n"
            "4. **Bước 4:** Chạy NCA tự động rút trích `Cmax, AUC, Tmax, t1/2`.\n"
            "5. **Bước 5:** Kiểm định TOST/RSABE/ABEL/NTI across all trials để rút ra xác suất thành công thực chiến $P(\\mathrm{BE})$."
        ),
        "equations": r"""
$$\text{In Vitro (R, T)} \xrightarrow{\text{Step 1}} \text{Kinetics + } f_2 \xrightarrow{\text{Step 2–3}} C_{i,k}(t) \xrightarrow{\text{Step 4}} \text{NCA}_i \xrightarrow{\text{Step 5}} P(\mathrm{BE}) \text{ \& 90\% CI}$$
""",
        "diagram_type": "workflow",
        "practical_example": "Quan sát thanh 4 thẻ metric cố định ở đầu Phân hệ 7 để nắm tức thì trạng thái 5 bước chỉ trong 5 giây.",
        "key_takeaways": [
            "Phải nhấn chạy lại pipeline (hoặc thay đổi và chạy) để cập nhật bộ nhớ mô phỏng đa trial mỗi khi đổi công thức hoặc thông số thiết kế.",
            "Nếu Phân hệ 5 chưa đạt thẩm định nội, VBE hiển thị nhãn cảnh báo 'VBE Thăm dò (Chưa đạt Thẩm định nội IVIVC)'.",
        ],
        "quiz": {
            "question": "Mối quan hệ chính xác giữa hệ số f2 ở Bước 1.2 và phép chạy VBE ở Bước 3–5 là gì?",
            "options": [
                "Nếu f2 < 50 ở in vitro, chúng ta VẪN CÓ THỂ chạy VBE ở Bước 3–5 để dự đoán liệu sự khác biệt hòa tan đó có thực sự dẫn tới rớt BE in vivo hay không.",
                "Nếu f2 < 50 thì phần mềm khóa vĩnh viễn không cho chạy Bước 3–5.",
                "Nếu f2 >= 50 thì kết luận BE 100% mà không cần chạy Bước 3–5 cho thuốc ER.",
                "f2 dùng để tính trực tiếp giá trị Cmax ở Bước 4.",
            ],
            "answer_idx": 0,
            "explanation": "Với viên phóng thích kéo dài (ER) hoặc công thức thiết kế đặc biệt, ngay cả khi f2 < 50 vẫn thường cần dùng IVIVC + VBE đánh giá nguy cơ thất bại thực tế trên đường cong huyết tương.",
        },
        "references_and_next": "FDA IVIVC Guidance (1997). Tiếp theo: **SL7-B2**.",
    },
    {
        "id": "SL7_B2",
        "level": "1. Cơ bản (Basic)",
        "title": "SL7-B2: Đọc Hiểu Hệ số f1 / f2, Quy tắc 85% (FDA vs EMA) & Khi Nào Dùng Bootstrap f2",
        "objectives": [
            "Giải thích được lý do phải giới hạn số mốc thời gian ≥ 85% khi tính hệ số tương đồng f2 nhằm tránh tăng f2 giả tạo ở vùng bão hòa.",
            "Phân biệt được quy tắc dừng tại mốc ≥ 85% giữa hướng dẫn US FDA (cả R và T cùng vượt 85%) và EMA (một trong hai vượt 85%) tại Bước 1.2.",
            "Xác định được điều kiện cần chuyển sang đánh giá cận dưới 90% CI Bootstrap f2 (`CI90_low ≥ 50.0`) khi `%CV` hòa tan vượt ngưỡng 20% ở mốc đầu hoặc 10% ở các mốc sau.",
            "Thực hiện được thao tác chuyển đổi tiêu chuẩn US FDA / EMA tại Bước 1.2 để quan sát sự thay đổi số mốc tính toán và giá trị f2.",
        ],
        "prerequisites": ["SL7-B1"],
        "theory": (
            "Theo quy chuẩn, `f2 >= 50` và `f1 <= 15` chứng minh hai đường cong hòa tan tương đồng. Tuy nhiên, nếu sản phẩm tan rất nhanh ở pha cuối, thêm nhiều mốc ~95–99% sẽ kéo `f2` lên giả tạo. "
            "Do đó **EMA** chỉ cho phép lấy đến mốc đầu tiên mà **một trong hai** sản phẩm (R hoặc T) đạt $\\ge 85\\%$, trong khi **US FDA** cho phép lấy cho đến khi **cả hai** cùng vượt $85\\%$. "
            "Hơn nữa, khi độ lệch chuẩn tương đối `%CV` lớn hơn $20\\%$ ở mốc đầu hoặc $10\\%$ ở các mốc sau, công thức `f2` cổ điển trở nên không hợp lệ; lúc này phải dựa vào **cận dưới 90% CI Bootstrap (`n_boot = 5000`)**."
        ),
        "equations": r"""
$$f_2 = 50 \cdot \log_{10}\!\left[\left(1 + \frac{1}{n}\sum_{t=1}^{n}(R_t - T_t)^2\right)^{-0.5} \times 100\right] \quad ; \quad \text{Pass}_{\text{Boot}} \iff f_{2,\text{Boot,5\%}} \ge 50.0$$
""",
        "diagram_type": "f2_boot",
        "practical_example": "Tại Bước 1.2, thử đổi `US FDA` <-> `EMA` khi dữ liệu có một mốc T đạt 87% còn R mới đạt 78%: xem số mốc $n$ đưa vào tính f2 và giá trị f2 thay đổi ngay lập tức.",
        "key_takeaways": [
            "Luôn cần tối thiểu 3 mốc thời gian dương (t > 0) sau khi áp quy tắc 85% mới tính được f2 hợp lệ.",
            "Đừng chỉ nhìn `f2 điểm >= 50` nếu cột kiểm tra `%CV` cảnh báo đỏ — phải kiểm `Bootstrap CI90_low >= 50`.",
        ],
        "quiz": {
            "question": "Tại sao quy định bắt buộc giới hạn số mốc >= 85% khi tính f2?",
            "options": [
                "Vì ở vùng gần bình nguyên 85–100%, hiệu số (R_t - T_t)^2 gần 0, thêm nhiều mốc cuối sẽ kéo f2 tăng lên giả tạo dù pha giải phóng sớm lệch nhau.",
                "Vì máy hòa tan không đo được trên 85%.",
                "Để bắt buộc tất cả thuốc tan 100% trong 15 phút.",
                "Để giảm thời gian tính toán trên máy tính.",
            ],
            "answer_idx": 0,
            "explanation": "f2 tính trung bình bình phương hiệu số trên n mốc; thêm nhiều mốc cuối đã bão hòa (~100%) làm loãng sai khác thực tế ở giai đoạn hòa tan chính.",
        },
        "references_and_next": "EMA Guideline on Bioequivalence (2010); US FDA Dissolution Testing Guidance. Tiếp theo: **SL7-B3**.",
    },
    {
        "id": "SL7_B3",
        "level": "1. Cơ bản (Basic)",
        "title": "SL7-B3: Diễn giải Bảng Kết quả TOST 90% CI & Đọc Đúng Biểu đồ Forest Plot",
        "objectives": [
            "Diễn giải được hai thành phần quyết định kết quả kiểm định TOST trên hành lang `[80.00%, 125.00%]`: tâm tỷ số trung bình nhân GMR và độ rộng khoảng tin cậy 90% CI.",
            "Phân tích được Biểu đồ Forest Plot (Phần I.2) để phân biệt nguyên nhân thất bại BE do lệch công thức (tâm GMR xa 100%) với nguyên nhân thiếu cỡ mẫu hoặc biến thiên cao (90% CI quá rộng).",
            "Đề xuất được giải pháp khắc phục phù hợp (điều chỉnh công thức T so với tăng cỡ mẫu N hoặc đổi thiết kế) dựa trên mẫu hình thất bại của Forest Plot.",
            "Kiểm chứng được mức độ co hẹp thanh 90% CI trên Biểu đồ Forest Plot (Phần I.2) khi thay đổi cỡ mẫu N.",
        ],
        "prerequisites": ["SL7-B1"],
        "theory": (
            "Tiêu chuẩn BE thông thường đòi hỏi toàn bộ thanh khoảng tin cậy 90% của cả `Cmax`, `AUC0-t` (và thường cả `AUC0-inf`) phải nằm lọt hoàn toàn bên trong hành lang `[80.00%, 125.00%]`. "
            "Khi nhìn **Biểu đồ Forest Plot (Phần I.2)** qua hàng chục Trials, chuyên gia đọc ngay được nguyên nhân căn bản:\n"
            "- Nếu **tâm GMR dao động quanh 88% hoặc 114%** làm nửa thanh vượt biên $\\to$ **Lỗi công thức (Formulation Offset)**: cần chỉnh lại tốc độ hòa tan ở Tab 6/Bước 1 chứ tăng cỡ mẫu $N$ hầu như vô ích!\n"
            "- Nếu **tâm GMR rất đẹp (~99–101%) nhưng thanh CI quá dài vượt cả hai phía** $\\to$ **Thiếu lực thống kê (Underpowered)**: tăng cỡ mẫu $N$ ở Bước 2 hoặc chuyển sang thiết kế Replicate (nếu là HVD) sẽ cứu được dự án."
        ),
        "equations": r"""
$$80.00\% \le \mathrm{CI}_{90\%,\mathrm{low}} < \mathrm{GMR} < \mathrm{CI}_{90\%,\mathrm{high}} \le 125.00\%$$
""",
        "diagram_type": "tost_hvd",
        "practical_example": "So sánh Forest Plot của Trial #1..#20 ở Phần I.2 giữa `N = 12` vs `N = 36` để quan sát độ co hẹp rõ rệt của các thanh 90% CI.",
        "key_takeaways": [
            "Tâm GMR lệch xa 100% là bài toán bào chế; thanh 90% CI dài là bài toán cỡ mẫu & biến thiên CV.",
            "Biên 80–125% đối xứng trên thang logarit (ln 0.80 = -0.2231, ln 1.25 = +0.2231).",
        ],
        "quiz": {
            "question": "Khi xem Forest Plot của 30 Trials ảo, bạn thấy mọi điểm tâm GMR(Cmax) tập trung quanh 84.0% với 90% CI rất hẹp (khoảng 80.5% – 87.6%) khiến nhiều Trial rớt biên dưới 80%. Giải pháp hiệu quả nhất là gì?",
            "options": [
                "Điều chỉnh lại công thức T (tăng nhẹ tốc độ giải phóng pha đầu để kéo GMR về quanh 95–100%), thay vì chỉ tăng cỡ mẫu N.",
                "Giảm cỡ mẫu N xuống một nửa.",
                "Chuyển phương pháp tính NCA sang Linear Trapezoidal.",
                "Chạy lại thêm 100 Trials với cùng cỡ mẫu.",
            ],
            "answer_idx": 0,
            "explanation": "Vì thanh CI vốn đã rất hẹp nhưng tâm GMR tụt xuống 84% do công thức T tan chậm hơn R; tăng N cũng chỉ thu hẹp quanh 84% nên vẫn có rủi ro chạm biên 80%.",
        },
        "references_and_next": "Schuirmann (1987); ICH M13A (2024). Tiếp theo: **SL7-I1**.",
    },
    {
        "id": "SL7_I1",
        "level": "2. Trung cấp (Intermediate)",
        "title": "SL7-I1: Bẫy Trùng Lặp Phương sai (Double-Counting) & Cơ chế Variance Segregation",
        "objectives": [
            "Phân biệt được 3 nguồn biến thiên trong mô phỏng VBE: biến thiên hòa tan (`CV_diss`), biến thiên nội cá thể hệ thống (`CV_intra sys`) và biến thiên giữa các cá thể (`CV_inter`).",
            "Giải thích được cơ chế trùng lặp phương sai (Double-Counting) và phép trừ phương sai trên thang log-normal σ² trong `core/vbe_engine.py`.",
            "Phân tích được hậu quả đánh giá quá khắt khe lên `CV_intra` và `P(BE)` ở Bước 5 khi nhập `CV_intra` từ nghiên cứu pilot nhưng tắt công tắc khấu trừ biến thiên hòa tan.",
            "Kiểm chứng được sự khớp lại của `CV_intra (ANOVA Trial 1)` ở Bước 5 với giá trị đầu vào khi bật/tắt công tắc `vbe_deduct_diss_var` tại Bước 2.3.",
        ],
        "prerequisites": ["SL7-B1"],
        "theory": (
            "Một thử nghiệm PK thực tế (ví dụ pilot 12 người) đo được `CV_intra = 22%`. Con số 22% này là **hệ quả tổng hợp** của ít nhất 2 tầng ngẫu nhiên vật lý: "
            "(a) viên thuốc T hoặc R uống vào ở Period 1 có tốc độ hòa tan hơi khác viên uống ở Period 2 (`CV_diss`), và (b) sinh lý hấp thu/gan ruột người đó hôm nay hơi khác tuần sau (`WSV_sys`).\n"
            "Trong VBE, vì mô hình đã trực tiếp lấy mẫu ngẫu nhiên tham số hòa tan từng viên theo `CV_diss` ở đầu Bước 3, nếu chúng ta lại nhân thêm đủ 22% ở đầu ra tích chập thì phương sai hòa tan bị tính **2 lần**! "
            "Công thức trong `core/vbe_engine.py` tính phần đóng góp chuẩn `sigma_diss_contrib` từ `(mean_cv * multiplier * 0.45)` và khấu trừ khỏi `sigma_wsv_tot^2` bằng căn bậc hai hiệu bình phương (có sàn bảo vệ `0.01`)."
        ),
        "equations": r"""
$$\sigma_{\mathrm{tot}}^2 = \sigma_{\mathrm{sys}}^2 + \sigma_{\mathrm{diss,contrib}}^2 \implies \sigma_{WSV,\mathrm{sys}} = \sqrt{\max\!\left(\sigma_{WSV,\mathrm{tot}}^2 - \sigma_{\mathrm{diss,contrib}}^2,\; 0.01^2\right)}$$
""",
        "diagram_type": "variance",
        "practical_example": "Tại Bước 2.3, bật/tắt `vbe_deduct_diss_var` khi `CV_diss = 15%` và `CV_intra = 20%`, rồi so sánh cột `CV_intra (ANOVA Trial 1)` ở Bước 5 để kiểm chứng sự khớp với 20% thực nghiệm.",
        "key_takeaways": [
            "Tất cả phép biến đổi trong `vbe_engine` thực hiện chính xác trên thang phương sai log-normal σ² chứ không cộng/trừ tuyến tính %CV.",
            "Cơ chế tách riêng `CV_intra_R` và `CV_intra_T` đặc biệt hữu ích khi mô phỏng thuốc có biến thiên độ rã khác nhau giữa công thức R và T.",
        ],
        "quiz": {
            "question": "Nếu người dùng nhập giá trị biến thiên nội cá thể CV_intra = 18% (lấy từ nghiên cứu BE viên nén thực nghiệm đã bao gồm dao động giữa các viên thuốc) nhưng TẮT tùy chọn khấu trừ phương sai hòa tan ở Bước 2.3, hệ quả nào xảy ra khi mô phỏng VBE?",
            "options": [
                "Biến thiên nội cá thể thực tế quan sát được ở Bước 5 sẽ bị đội lên cao hơn 18% (tính trùng lặp phương sai hòa tan), khiến xác suất đạt BE P(BE) bị đánh giá khắt khe giả tạo.",
                "CV_intra ở Bước 5 sẽ giảm về 0%.",
                "Tỷ số trung bình nhân GMR sẽ tăng gấp đôi.",
                "Thuật toán NCA tự chuyển sang Linear Trapezoidal.",
            ],
            "answer_idx": 0,
            "explanation": "Cộng dồn phương sai hòa tan vào trên một CV_intra vốn đã bao gồm biến thiên hòa tan sẽ làm tổng phương sai thực tế vượt 18%, kéo giảm P(BE).",
        },
        "references_and_next": "Core implementation in `core/vbe_engine.py`; Suarez-Sharp et al. Tiếp theo: **SL7-I2**.",
    },
    {
        "id": "SL7_I2",
        "level": "2. Trung cấp (Intermediate)",
        "title": "SL7-I2: Giải mã Crossover vs Parallel vs Replicate & Sự Phân định Trial 1 vs Multi-Trial",
        "objectives": [
            "So sánh được cấu trúc sai số chuẩn SE_diff và ưu nhược điểm của 4 thiết kế nghiên cứu ở Bước 2 (`2x2 Crossover`, `Parallel`, `3-Period Partial Replicate`, `4-Period Full Replicate`).",
            "Lựa chọn được thiết kế lặp (Replicate) phù hợp khi cần ước lượng phương sai nội cá thể của thuốc đối chiếu s_wR² để áp dụng RSABE, ABEL hoặc NTI.",
            "Phân biệt được phạm vi thống kê và vai trò ra quyết định giữa Phần I (Multi-Trial: P(BE), Wilson 95% CI) với Phần II (minh họa chi tiết Trial 1: ANOVA, Wilcoxon Tmax, ngoại lai).",
            "Kiểm chứng được tác động của biến thiên giữa các cá thể (`CV_inter`) lên xác suất P(BE) bằng cách đối chiếu thiết kế `2x2 Crossover` và `Parallel` trên cùng cỡ mẫu N.",
        ],
        "prerequisites": ["SL7-B3", "SL7-I1"],
        "theory": (
            "1. **Lựa chọn Thiết kế:** Thiết kế `2x2 Crossover` loại bỏ BSV ra khỏi sai số chuẩn (`SE_diff`) nên rất hiệu quả; `Parallel` gộp cả BSV+WSV khiến $N$ tăng vọt. "
            "Tuy nhiên chỉ thiết kế lặp (`3-Period Partial` hoặc `4-Period Full Replicate`) mới ước lượng được riêng phương sai nội cá thể của thuốc đối chứng (`s_wR²`, `df_wR`) để kích hoạt RSABE/ABEL/NTI.\n"
            "2. **Cấu trúc Báo cáo 2 Tầng của Bước 5:** Giao diện Tab 7 tách bạch rạch ròi:\n"
            "   - **Phần I (Multi-Trial):** Tổng hợp toàn bộ `N_trials` (P(BE), Wilson 95% CI, MCSE, Forest Plot).\n"
            "   - **Phần II (Trial 1):** Phân tích sâu như một báo cáo nghiên cứu lâm sàng mẫu duy nhất (ANOVA chi tiết, Phillips Power, Wilcoxon `Tmax`, Outliers `|r|>3`) để minh họa cấu trúc dữ liệu."
        ),
        "equations": r"""
$$\mathrm{SE}_{\mathrm{diff},\,2\times 2} = \sqrt{\frac{2\, s_w^2}{N}} \quad \text{vs} \quad \mathrm{SE}_{\mathrm{diff,Parallel}} = \sqrt{s_{\mathrm{tot}}^2\left(\frac{1}{n_T} + \frac{1}{n_R}\right)}$$
""",
        "diagram_type": "designs",
        "practical_example": "Kiểm chứng ngay: đặt `CV_inter = 45%`, `CV_intra = 14%`, chạy `N = 24` với `2x2 Crossover` (P(BE) rất cao) rồi đổi sang `Parallel` cùng N=24 (P(BE) sụt giảm mạnh).",
        "key_takeaways": [
            "Luôn căn cứ vào `P(BE)` và `Wilson 95% CI` của Phần I để ra quyết định chiến lược, KHÔNG dựa vào kết quả PASS hay FAIL của riêng `Trial 1`.",
            "ANOVA của Trial 1 tách chính xác `CV_intra` và `CV_inter` trong Crossover, nhưng chỉ trả về biến thiên gộp tổng thể trong Parallel.",
        ],
        "quiz": {
            "question": "Trong thiết kế nghiên cứu Tương đương sinh học (BE) ở Bước 2, vì sao thiết kế chéo 2x2 (Crossover) là lựa chọn tiêu chuẩn thay cho thiết kế Song song (Parallel) đối với đa số thuốc, và khi nào bắt buộc phải dùng thiết kế Song song hoặc Thiết kế Lặp (Replicate)?",
            "options": [
                "2x2 Crossover so sánh R và T trên cùng một cá thể nên loại bỏ được biến thiên giữa các cá thể (BSV) khỏi sai số so sánh; dùng Parallel khi thuốc có t1/2 quá dài khó tẩy rửa (washout), và dùng Replicate để ước lượng s_wR cho thuốc biến thiên cao (HVD) hoặc thuốc khoảng trị liệu hẹp (NTI).",
                "Thiết kế Parallel luôn cần ít người tình nguyện hơn thiết kế 2x2 Crossover.",
                "Thiết kế 2x2 Crossover có thể ước lượng riêng độ lệch chuẩn nội cá thể của thuốc đối chứng (s_wR) để chạy RSABE/ABEL.",
                "Thiết kế Replicate chỉ dùng để tính độ hòa tan in vitro f2 ở Bước 1.",
            ],
            "answer_idx": 0,
            "explanation": "Trong thiết kế chéo 2x2, mỗi người tự làm đối chứng cho chính mình nên biến thiên sinh lý giữa các cá thể (BSV) bị triệt tiêu, giúp giảm mạnh cỡ mẫu N. Tuy nhiên với thuốc có thời gian bán thải cực dài cần dùng Parallel để tránh hiệu ứng tồn dư (carryover), còn với HVD/NTI cần thiết kế lặp (3-Period hoặc 4-Period Replicate) để tách riêng biến thiên nội cá thể của thuốc chuẩn s_wR (và s_wT với NTI).",
        },
        "references_and_next": "ICH M13A (2024); `tabs/tab7_virtual_be.py`. Tiếp theo: **SL7-I3**.",
    },
    {
        "id": "SL7_I3",
        "level": "2. Trung cấp (Intermediate)",
        "title": "SL7-I3: Lựa chọn giữa EMA ABEL, US FDA RSABE & Chuẩn NTI cho Thuốc Khó",
        "objectives": [
            "Phân biệt được điều kiện kích hoạt và phạm vi áp dụng của 3 quy chuẩn đặc biệt tại Bước 5: EMA ABEL, US FDA RSABE và FDA NTI.",
            "So sánh được quy định nới rộng biên đối với Cmax và AUC giữa EMA ABEL (chỉ nới Cmax, giữ AUC ở 80–125%) và US FDA RSABE (chia tỷ lệ cả Cmax và AUC qua Howe `UCB95 ≤ 0`).",
            "Giải thích được yêu cầu bổ sung về tỷ số độ lệch chuẩn nội cá thể `s_wT/s_wR` ≤ 2.5 trong chuẩn FDA NTI trên thiết kế `4-Period Full Replicate`.",
            "Thực hiện được thao tác chuyển đổi quy chuẩn `US FDA` và `EMA / EU` ở Bước 5 trên kịch bản thuốc biến thiên cao (HVD) để kiểm tra nhãn `method_label` và sự khác biệt kết quả AUC.",
        ],
        "prerequisites": ["SL7-I2"],
        "theory": (
            "Khi $CV_{\\mathrm{intra}}$ của thuốc Đối chiếu vượt quá `30%`, tiêu chuẩn 80–125% trở nên bất khả thi dù hai thuốc giống hệt nhau (1 công thức so với chính nó cần hàng trăm người!). Tuy nhiên FDA và EMA xử lý khác nhau:\n"
            "- **EMA ABEL:** Chỉ mở rộng biên 90% CI cho **Cmax** ($\\exp(\\pm 0.760\\, s_{wR})$, tối đa ở `CV_wR = 50%` là `69.84%–143.19%`), **AUC vẫn buộc phải đạt 80.00%–125.00%**, và GMR luôn phải lọt `[80, 125]%`.\n"
            "- **US FDA RSABE:** Cho phép chia tỷ lệ **cả Cmax và AUC** (khi `s_wR >= 0.294`) qua phép kiểm định cận trên 95% Howe (`UCB95 <= 0`) + `GMR ∈ [80, 125]%`.\n"
            "- **FDA NTI (Full Replicate):** Kiểm tra UCB95 ≤ 0, ABE 80–125% và **tỷ số độ lệch chuẩn $s_{wT}/s_{wR}$ cận trên 90% <= 2.5** để bảo đảm thuốc thử không dao động thất thường hơn thuốc chuẩn!"
        ),
        "equations": r"""
$$\text{EMA ABEL (Cmax only): } 100\,e^{\pm 0.760\,\min(s_{wR}, 0.47238)} \quad \text{vs} \quad \text{FDA RSABE (Cmax \& AUC): } \mathrm{UCB}_{95\%}\!\big[(\bar{Y}_T-\bar{Y}_R)^2 - \theta_s s_{wR}^2\big] \le 0$$
""",
        "diagram_type": "tost_hvd",
        "practical_example": "Dựng kịch bản `4-Period Full Replicate`, đặt `CV_intra = 38%` (tắt khấu trừ), bật `RSABE/ABEL`, chạy thử rồi chuyển qua lại `US FDA` vs `EMA / EU` ở Bước 5 để xem sự khác biệt rõ rệt của trạng thái Đạt/Rớt trên `AUC`.",
        "key_takeaways": [
            "Nếu `CV_wR(AUC) > 30%`, mô phỏng dưới FDA RSABE thường đạt P(BE) cao hơn EMA ABEL vì EMA giữ AUC chặt ở 80–125%.",
            "Thủ thuật kiểm tra nhanh: luôn kiểm tra cột `method_label` trong bảng kết quả Trial 1 để xác nhận đúng quy tắc toán học vừa kích hoạt.",
        ],
        "quiz": {
            "question": "Giả sử một thuốc biến thiên cao (HVD) chạy thiết kế 4-Period Replicate có `CV_wR(Cmax) = 42%` và `CV_wR(AUC) = 36%`. Dưới quy định EMA ABEL, tiêu chuẩn nào áp dụng cho AUC0-t?",
            "options": [
                "AUC0-t vẫn BẮT BUỘC phải đạt chuẩn cố định 80.00% – 125.00% (EMA ABEL chỉ cho phép mở rộng biên đối với Cmax).",
                "AUC0-t được mở rộng biên lên 69.84% – 143.19% giống hệt Cmax.",
                "AUC0-t được miễn kiểm tra.",
                "AUC0-t phải đạt 90.00% – 111.11%.",
            ],
            "answer_idx": 0,
            "explanation": "Khác biệt pháp quy nổi tiếng nhất giữa EMA và FDA là EMA ABEL giới hạn việc nới biên tỷ lệ chỉ áp dụng cho Cmax (trong khi FDA RSABE áp dụng cho cả Cmax và AUC).",
        },
        "references_and_next": "Davit et al. (2012); EMA BE Guideline; FDA Progesterone Guidance. Tiếp theo: **SL7-A1**.",
    },
    {
        "id": "SL7_A1",
        "level": "3. Nâng cao (Advanced)",
        "title": "SL7-A1: Hoạch định Độ chính xác Monte Carlo (MCSE, Wilson 95% CI) & Quản trị Rủi ro Đa thử nghiệm",
        "objectives": [
            "Tính toán được sai số chuẩn Monte Carlo (MCSE) theo số lượng thử nghiệm ảo `N_trials` để lựa chọn quy mô mô phỏng phù hợp giữa thử nhanh (10 Trials) và báo cáo quyết định (≥ 50 Trials).",
            "Giải thích được ưu điểm của khoảng tin cậy Wilson Score 95% CI so với khoảng Wald tại các giá trị xác suất biên (0% hoặc 100%).",
            "Đánh giá được mức độ rủi ro bảo thủ nhất của dự án thông qua việc đọc cận dưới Wilson 95% CI khi thay đổi `N_trials` ở Phần I Bước 5.",
        ],
        "prerequisites": ["SL7-I2"],
        "theory": (
            "Một câu hỏi thường gặp ở các nhà nghiên cứu mới: *'Tôi nên chạy 10, 50 hay 200 Trials ảo?'*\n"
            "Từ công thức $\\mathrm{MCSE} = \\sqrt{\\hat{p}(1-\\hat{p})/n}$: khi $\\hat{p} = 0.80$ (80%), chạy **10 Trials** cho $\\mathrm{MCSE} = 12.6\\%$ — tức kết quả thực sự dao động từ ~55% đến 95%, quá mơ hồ để quyết định đầu tư triệu đô! "
            "Khi tăng lên **50 Trials**, MCSE giảm còn $5.7\\%$; ở **100 Trials**, MCSE chỉ còn $4.0\\%$. "
            "Hơn nữa, ứng dụng dùng **khoảng tin cậy Wilson Score** thay cho Wald $\\hat{p} \\pm 1.96\\cdot\\mathrm{SE}$ vì Wilson luôn bị chặn hợp lý trong $[0\\%, 100\\%]$ ngay cả khi 10/10 Trials cùng đạt (100% Wald sai lầm báo `[100%, 100%]`, còn Wilson 10/10 trung thực báo `[72.2%, 100%]`)."
        ),
        "equations": r"""
$$\mathrm{MCSE}_{\max\text{ (at }p=50\%)} = \frac{50\%}{\sqrt{N_{\mathrm{trials}}}} \quad ; \quad \text{Wilson 95\% CI (at 10/10 pass)} \approx [72.2\%,\, 100.0\%]$$
""",
        "diagram_type": "multitrial",
        "practical_example": "So sánh độ rộng Wilson 95% CI khi chạy `N_trials = 10` (mặc định thử nhanh) với `N_trials = 60` (chốt phương án) trên cùng thông số đầu vào.",
        "key_takeaways": [
            "Chạy 10 Trials chỉ phù hợp để kiểm tra nhanh giao diện và độ nhạy sơ bộ; báo cáo quyết định cần >= 50 Trials.",
            "Luôn đọc cận dưới của Wilson 95% CI để đánh giá kịch bản bảo thủ nhất của xác suất thành công.",
        ],
        "quiz": {
            "question": "Trong hoạch định một thử nghiệm Tương đương sinh học (BE), ba yếu tố cốt lõi nào trực tiếp chi phối xác suất đạt BE P(BE) (Lực thống kê), và vì sao cần mô phỏng đủ nhiều thử nghiệm lặp lại (ví dụ ≥ 50 Trials) thay vì chỉ dựa vào 1 thử nghiệm đơn lẻ?",
            "options": [
                "Tỷ số trung bình hình học (GMR — mức lệch giữa T và R), biến thiên nội cá thể (CV_intra) và cỡ mẫu (N); mô phỏng nhiều thử nghiệm lặp lại giúp ước lượng lực thống kê thực tế ổn định thay vì bị đánh lừa bởi sự may rủi ngẫu nhiên của 1 thử nghiệm đơn lẻ.",
                "Chỉ cần biết GMR, không cần quan tâm đến CV_intra hay cỡ mẫu N.",
                "Chỉ cần chạy đúng 1 thử nghiệm ảo (Trial 1): nếu Trial 1 đạt thì nghiên cứu lâm sàng chắc chắn đạt 100%.",
                "Cỡ mẫu N càng nhỏ thì độ rộng khoảng tin cậy 90% CI càng hẹp và P(BE) càng cao.",
            ],
            "answer_idx": 0,
            "explanation": "Xác suất đạt BE phụ thuộc đồng thời vào độ lệch tâm GMR (do công thức bào chế T so với R quyết định) và độ rộng khoảng tin cậy 90% CI (tăng theo CV_intra và giảm theo căn bậc hai của N). Một thử nghiệm đơn lẻ có thể đạt hoặc trượt do dao động ngẫu nhiên; chạy nhiều thử nghiệm lặp lại (≥ 50 Trials) cho phép đánh giá chính xác lực thống kê P(BE) để hoạch định cỡ mẫu và tối ưu công thức an toàn.",
        },
        "references_and_next": "Wilson (1927); Agresti & Coull (1998). Tiếp theo: **SL7-A2**.",
    },
    {
        "id": "SL7_A2",
        "level": "3. Nâng cao (Advanced)",
        "title": "SL7-A2: Phân tích Độ nhạy Đa kịch bản, Xử lý Ngoại lai (FDA vs EMA) & Báo cáo Tuân thủ",
        "objectives": [
            "Áp dụng được quy định của FDA, EMA và ICH M13A về tiêu chí phát hiện ngoại lai (`|r| > 3.0`, Tukey `3×IQR`) và điều kiện được phép loại trừ ngoại lai khỏi phân tích BE chính thức.",
            "Sử dụng được Ma trận Độ nhạy 6 Kịch bản (Phần III cuối Bước 5) để kiểm chứng khả năng duy trì P(BE) ≥ 80% của cỡ mẫu N khi `CV_intra` thực tế tăng cao.",
            "Xây dựng được phương án báo cáo kết quả VBE tuân thủ quy chuẩn, bao gồm phân tích độ nhạy song song (có và loại ngoại lai thống kê) cùng tuyên bố giới hạn mô phỏng IVIVC.",
        ],
        "prerequisites": ["SL7-I3", "SL7-A1"],
        "theory": (
            "Thử nghiệm BE thực tế hiếm khi diễn ra trong điều kiện 'màu hồng' như giả định pilot: `CV_intra` thực địa thường cao hơn 20–30% hoặc tỷ lệ nôn thuốc/lệch pH tạo đối tượng ngoại lai.\n"
            "1. **Phần III (Sensitivity Grid 6 Kịch bản):** Hệ thống tự động kiểm tra ứng xử của $P(\\mathrm{BE})$ khi thay đổi đồng bộ mức biến thiên hoặc cỡ mẫu, giúp tìm ra mức $N$ an toàn để ngay cả khi `CV_intra` tăng +30%, $P(\\mathrm{BE})$ vẫn giữ $\\ge 80\\%$.\n"
            "2. **Chính sách Ngoại lai & Tmax:** Khi bảng `II.4` phát hiện đối tượng ngoại lai ($|r| > 3$ hay Tukey $3\\times\\mathrm{IQR}$), quy định ICH M13A / EMA / FDA nhấn mạnh **chỉ loại trừ trong phân tích chính nếu có lý do lâm sàng ghi nhận trước khi mở mù phân tích**, còn mọi ngoại lai thuần túy thống kê đều phải trình bày song song cả phân tích **Có ngoại lai** và **Loại ngoại lai**."
        ),
        "equations": r"""
$$|r_i| = \frac{|e_i|}{s \sqrt{1 - h_{ii}}} > 3.0 \quad \lor \quad y_i \notin \big[Q_1 - 3\,\mathrm{IQR},\; Q_3 + 3\,\mathrm{IQR}\big]$$
""",
        "diagram_type": "variance",
        "practical_example": "Mở Phần III cuối Bước 5, nhấn nút chạy Ma trận Độ nhạy và đọc hàng kịch bản xấu nhất (`Stress Scenario`) để xem ngưỡng an toàn của cỡ mẫu hiện tại.",
        "key_takeaways": [
            "Đừng bao giờ thiết kế cỡ mẫu sát nút `Power = 80%` trên giả định lạc quan nhất; hãy chừa biên an toàn qua Ma trận Độ nhạy.",
            "Báo cáo xuất cuối Bước 5 (Excel/Summary) luôn phải kèm tuyên bố rõ ràng về giới hạn mô phỏng IVIVC.",
        ],
        "quiz": {
            "question": "Trong phân tích dữ liệu nghiên cứu BE (hoặc đối chiếu Trial 1), nếu phát hiện 1 đối tượng có nồng độ bất thường (ngoại lai) khiến kết quả BE chuyển từ KHÔNG ĐẠT sang ĐẠT khi loại bỏ người này, cơ quan quản lý (ICH M13A / FDA / EMA) có cho phép loại khỏi bộ phân tích chính thức chỉ vì lý do thống kê không?",
            "options": [
                "KHÔNG — chỉ được loại trừ đối tượng khỏi phân tích chính khi có bằng chứng sai lệch lâm sàng hoặc quy trình được ghi nhận trước khi mở mù (như nôn thuốc, sai liều, lỗi phân tích mẫu); mọi ngoại lai thuần túy thống kê chỉ được báo cáo thêm dưới dạng phân tích độ nhạy.",
                "CÓ — bất cứ đối tượng nào làm rộng khoảng tin cậy 90% CI đều được phép tự động xóa khỏi báo cáo chính.",
                "CÓ — miễn là sau khi xóa vẫn còn tối thiểu 12 người tình nguyện.",
                "KHÔNG — chỉ được loại trừ nếu sử dụng thiết kế Song song (Parallel).",
            ],
            "answer_idx": 0,
            "explanation": "Nghiêm cấm loại dữ liệu sau mở mù chỉ vì mục đích làm đẹp GMR hay 90% CI; phân tích loại trừ ngoại lai thống kê chỉ đóng vai trò phân tích độ nhạy minh bạch, tương tự vai trò của lưới độ nhạy theo kịch bản CV_intra để bảo đảm cỡ mẫu nghiên cứu đủ an toàn.",
        },
        "references_and_next": "Chúc mừng bạn đã hoàn tất lộ trình 7 Phân hệ Khoa học IVIVC! Hãy sử dụng Từ điển Hợp nhất (Phân hệ 1–7) để tra cứu liên thông.",
    },
]


# ==============================================================================
# 5. 16 CÂU HỎI GỢI Ý (4 NHÓM × CÁC CẤP ĐỘ)
# ==============================================================================

TAB7_GUIDING_QUESTIONS: List[Dict[str, str]] = [
    # 7.1 Khái niệm
    {
        "id": "GQ7_C1",
        "type": "7.1. Câu hỏi hiểu khái niệm",
        "level": "Cơ bản",
        "question": "Sự khác biệt cốt lõi giữa `Ratio Cmax/AUC` ở Phân hệ 6 và xác suất `P(BE)` ở Phân hệ 7 là gì?",
        "hint": "Yếu tố biến thiên cá thể và khoảng tin cậy 90% CI.",
        "explanation": "Phân hệ 6 chạy tích chập tất định không có BSV/WSV nên chỉ ra tỷ số điểm trung bình; Phân hệ 7 mô phỏng quần thể ngẫu nhiên Monte Carlo nhiều thử nghiệm để tính tỷ lệ đạt kiểm định thống kê 90% CI -> P(BE).",
    },
    {
        "id": "GQ7_C2",
        "type": "7.1. Câu hỏi hiểu khái niệm",
        "level": "Cơ bản",
        "question": "Trong Bước 1.2, vì sao `f2 >= 50` điểm ước lượng lại có thể bị hệ thống đánh dấu không hợp lệ dù con số tính ra lớn hơn 60?",
        "hint": "Kiểm tra điều kiện biến thiên %CV giữa các viên thuốc ở từng mốc.",
        "explanation": "Quy định FDA/EMA không cho phép dùng f2 chuẩn khi %CV > 20% ở mốc đầu hoặc > 10% ở các mốc sau; khi đó cần xét cận dưới 90% CI của Bootstrap f2 (5.000 mẫu).",
    },
    {
        "id": "GQ7_C3",
        "type": "7.1. Câu hỏi hiểu khái niệm",
        "level": "Trung cấp",
        "question": "`CV_intra (WSV)` và `CV_inter (BSV)` khác nhau ở điểm nào về mặt sinh học và ý nghĩa trong thiết kế chéo `2x2 Crossover`?",
        "hint": "Một thông số đo sự khác biệt giữa hai người khác nhau, thông số kia đo cùng một người ở 2 ngày uống khác nhau.",
        "explanation": "BSV là khác biệt giữa các cá thể (bị triệt tiêu khi so sánh cặp R–T trong cùng người ở Crossover); WSV là dao động bên trong cùng cá thể qua các giai đoạn, trực tiếp quyết định độ rộng 90% CI trong Crossover.",
    },
    {
        "id": "GQ7_C4",
        "type": "7.1. Câu hỏi hiểu khái niệm",
        "level": "Trung cấp",
        "question": "Thuốc `HVD` (Highly Variable Drug) và `NTI` (Narrow Therapeutic Index) khác nhau như thế nào về yêu cầu thiết kế nghiên cứu trong Phân hệ 7?",
        "hint": "Biên 90% CI mở rộng hay thu hẹp? Cả hai đều cần loại thiết kế nào để ước lượng `s_wR`?",
        "explanation": "HVD (CV_wR > 30%) được nới biên theo tỷ lệ biến thiên (RSABE/ABEL, cần tối thiểu Partial hoặc Full Replicate); EMA NTI dùng biên hẹp theo chỉ tiêu. FDA NTI dùng full replicate và yêu cầu đồng thời UCB95, ABE 80–125% và cận trên CI90 của s_wT/s_wR ≤ 2.5.",
    },
    # 7.2 Phương pháp
    {
        "id": "GQ7_M1",
        "type": "7.2. Câu hỏi hiểu phương pháp",
        "level": "Cơ bản",
        "question": "Khi nào trong Bước 1.3 nên chọn `Makoid-Banakar` hay `Weibull` dựa trên bảng xếp hạng `AICc`?",
        "hint": "AICc phạt các mô hình nhiều tham số khi số điểm đo n nhỏ.",
        "explanation": "Nên ưu tiên mô hình đứng hạng #1 theo AICc với điều kiện đồ thị khớp sát thực nghiệm (R² > 0.97) và tham số không vượt ngưỡng phi thực tế.",
    },
    {
        "id": "GQ7_M2",
        "type": "7.2. Câu hỏi hiểu phương pháp",
        "level": "Trung cấp",
        "question": "Tại sao thuật toán Bước 2.3 cần kích hoạt công tắc `Khấu trừ phương sai hòa tan (deduct_diss_var)`?",
        "hint": "Tránh hiện tượng cộng dồn 2 lần cùng một nguồn dao động.",
        "explanation": "CV_intra lấy từ dữ liệu pilot PK vốn đã chứa sẵn dao động viên thuốc; trừ đi phần đóng góp `sigma_diss` trước khi nhân `WSV_sys` giúp bảo toàn đúng tổng phương sai sinh học thực tế.",
    },
    {
        "id": "GQ7_M3",
        "type": "7.2. Câu hỏi hiểu phương pháp",
        "level": "Trung cấp",
        "question": "Khi nào buộc phải dùng phương pháp `Linear-Up / Log-Down` thay vì `Linear Trapezoidal` ở Bước 4?",
        "hint": "Quan sát đoạn đường cong nồng độ giảm theo hàm mũ ở cuối chu kỳ.",
        "explanation": "Linear-Up/Log-Down là chuẩn khuyến nghị quốc tế vì pha thải trừ thuốc suy giảm theo hàm mũ tuyến tính trên thang log; hình thang thẳng ở đoạn này sẽ ước lượng dư diện tích AUC.",
    },
    {
        "id": "GQ7_M4",
        "type": "7.2. Câu hỏi hiểu phương pháp",
        "level": "Nâng cao",
        "question": "Vì sao tiêu chuẩn EMA ABEL giới hạn trần mở rộng tại `CV_wR = 50%` và chỉ cho phép nới biên đối với `Cmax` (giữ `AUC` ở 80–125%), trong khi US FDA RSABE cho phép mở rộng biên theo độ biến thiên cho cả `Cmax` và `AUC` khi `CV_wR ≥ 30%`?",
        "hint": "Quan điểm thận trọng của EMA đối với tổng phơi nhiễm AUC.",
        "explanation": "EMA coi tổng mức phơi nhiễm (AUC) là thước đo hiệu quả và an toàn cốt lõi nên không nới biên kể cả với thuốc biến thiên cao, đồng thời chặn trần tại CV_wR = 50% (tối đa 69.84%–143.19%) để tránh biên giãn quá rộng; ngược lại, FDA cho phép áp dụng phương pháp chia tỷ lệ theo độ biến thiên của thuốc đối chứng (RSABE) cho cả Cmax và AUC bên cạnh ràng buộc điểm tâm GMR ∈ [80%, 125%].",
    },
    # 7.3 Diễn giải kết quả
    {
        "id": "GQ7_I1",
        "type": "7.3. Câu hỏi diễn giải kết quả",
        "level": "Cơ bản",
        "question": "Nếu ở đầu Bước 5 bạn thấy `Trial 1` báo **ĐẠT BE** nhưng `P(BE)` tổng hợp trên 50 Trials chỉ là **58.0%**, bạn nên báo cáo với hội đồng phát triển thế nào?",
        "hint": "Trial 1 chỉ là 1 trong 50 mẫu ngẫu nhiên.",
        "explanation": "Cảnh báo rủi ro thất bại cao (42% nguy cơ rớt lâm sàng)! Tuyệt đối không lấy kết quả ăn may của Trial 1 để bảo chứng cho dự án, mà cần quay lại tăng cỡ mẫu N hoặc tối ưu công thức T.",
    },
    {
        "id": "GQ7_I2",
        "type": "7.3. Câu hỏi diễn giải kết quả",
        "level": "Trung cấp",
        "question": "Trong bảng NCA Bước 4, nhiều cá thể có `%AUC_extrap = 26% (> 20%)`. Điều này làm giảm độ tin cậy của kết luận nào ở Bước 5?",
        "hint": "So sánh giữa `AUC0-t` và `AUC0-inf`.",
        "explanation": "Làm mất độ tin cậy của chỉ số `AUC0-inf` (do phần ngoại suy chiếm quá 1/5 tổng diện tích và dễ khuếch đại sai số ước tính λz); cần quay lại Bước 2 kéo dài thời điểm lấy mẫu PK.",
    },
    {
        "id": "GQ7_I3",
        "type": "7.3. Câu hỏi diễn giải kết quả",
        "level": "Trung cấp",
        "question": "Trong đánh giá Tương đương sinh học (BE), nếu thuốc Thử (T) có cả Cmax và AUC đạt hoàn toàn hành lang 80–125%, nhưng thời gian đạt đỉnh Tmax bị chậm hơn thuốc Đối chứng (R) khoảng +2.0 giờ, cần diễn giải ý nghĩa PK và lâm sàng như thế nào?",
        "hint": "Xét tốc độ hấp thu khởi phát tác dụng và nhóm thuốc điều trị (thuốc giảm đau/cấp cứu vs thuốc điều trị mạn tính).",
        "explanation": "Công thức T đạt tương đương về tổng mức độ hấp thu (AUC) và nồng độ đỉnh (Cmax), nhưng tốc độ hấp thu pha đầu chậm hơn làm trễ thời điểm đạt đỉnh. Đối với thuốc cần khởi phát tác dụng nhanh (giảm đau cấp, hạ sốt, chống đau thắt ngực), sự trễ Tmax đáng kể có thể không đạt tương đương điều trị về mặt lâm sàng dù Cmax và AUC đạt 80–125%.",
    },
    {
        "id": "GQ7_I4",
        "type": "7.3. Câu hỏi diễn giải kết quả",
        "level": "Nâng cao",
        "question": "Khi mô phỏng VBE qua 50–100 thử nghiệm lặp lại thu được xác suất đạt BE P(BE) = 85.0% (vượt mục tiêu lực thống kê 80%) hoặc chỉ đạt 55.0%, kết quả này được sử dụng như thế nào để quyết định cỡ mẫu N và công thức trước khi thử nghiệm BE lâm sàng?",
        "hint": "Liên hệ giữa lực thống kê (Power ≥ 80%), tâm tỷ số GMR (chất lượng bào chế) và cỡ mẫu N.",
        "explanation": "Mức P(BE) ≥ 80% cho thấy phác đồ nghiên cứu (cỡ mẫu N và thiết kế hiện tại) cùng công thức T có xác suất thành công lâm sàng cao và đáng tin cậy. Nếu P(BE) chỉ đạt ~55% (nguy cơ rớt BE tới 45%), cần kiểm tra Forest Plot: nếu tâm GMR lệch xa 100% thì phải tối ưu lại tốc độ hòa tan công thức T; nếu GMR gần 100% nhưng khoảng tin cậy 90% CI quá rộng thì cần tăng cỡ mẫu N hoặc đổi sang thiết kế Replicate (nếu là HVD).",
    },
    # 7.4 Nâng cao
    {
        "id": "GQ7_A1",
        "type": "7.4. Câu hỏi nâng cao",
        "level": "Nâng cao",
        "question": "Nếu mô hình IVIVC ở Phân hệ 5 bị `FAIL` (`Mean |%PE| Cmax = 14%`) mà người dùng vẫn chạy Phân hệ 7, các con số `P(BE)` hiển thị có ý nghĩa gì?",
        "hint": "Xem thanh cảnh báo 'VBE Thăm dò (Chưa đạt Thẩm định nội IVIVC)' trên giao diện Tab 7.",
        "explanation": "Chỉ mang giá trị mô phỏng thăm dò nội bộ (Exploratory Simulation) mang tính định hướng xu hướng; sai số hệ thống của mô hình IVIVC sẽ làm lệch trực tiếp điểm tâm GMR của VBE và không có giá trị nộp pháp quy.",
    },
    {
        "id": "GQ7_A2",
        "type": "7.4. Câu hỏi nâng cao",
        "level": "Nâng cao",
        "question": "Trong thiết kế `3-Period Partial Replicate (TRR/RTR/RRT)`, vì sao US FDA RSABE chạy được cho HVD nhưng US FDA NTI lại từ chối và đòi `4-Period Full Replicate`?",
        "hint": "FDA NTI đòi hỏi kiểm tra cả thành phần phương sai của sản phẩm nào nữa?",
        "explanation": "Trong 3-Period Partial Replicate chỉ lặp R (tính được s_wR) nhưng mỗi người chỉ uống T đúng 1 lần nên không tính được độ lệch chuẩn nội cá thể của thuốc Thử (`s_wT`) để kiểm tra tỷ số độ lệch chuẩn `s_wT/s_wR <= 2.5` của chuẩn FDA NTI.",
    },
    {
        "id": "GQ7_A3",
        "type": "7.4. Câu hỏi nâng cao",
        "level": "Nâng cao",
        "question": "Tại sao phân tích Ma trận Độ nhạy (Phần III) lại thiết kế kịch bản tăng `CV_intra × 1.3` thay vì chỉ khảo sát quanh giá trị danh nghĩa?",
        "hint": "Khoảng cách giữa nghiên cứu pilot N nhỏ và nghiên cứu pivotal N lớn.",
        "explanation": "Nghiên cứu pilot (N=12) thường ước lượng `CV_intra` kém chính xác; nếu CV thực tế trong nghiên cứu chính tăng thêm 30%, ma trận độ nhạy giúp biết trước cỡ mẫu N hiện tại có còn giữ được `P(BE) >= 80%` hay sẽ sụp đổ.",
    },
    {
        "id": "GQ7_A4",
        "type": "7.4. Câu hỏi nâng cao",
        "level": "Nâng cao",
        "question": "Nếu một lô thử nghiệm T có `CV_diss = 18%` (biến thiên giữa các viên rất lớn) nhưng R rất đồng đều (`CV_diss = 3%`), bạn nên kích hoạt tùy chọn nào ở Bước 2.3 để mô phỏng trung thực?",
        "hint": "Xem tùy chọn tách riêng `CV_intra_R` và `CV_intra_T` và hệ số nhân biến thiên hòa tan.",
        "explanation": "Bật tách riêng `use_separate_intra_cv` (nếu có dữ liệu WSV riêng của R và T) đồng thời giữ nguyên khấu trừ phương sai hòa tan theo từng nhánh R/T giúp phản ánh đúng sự bất cân xứng đồng đều chất lượng lô R và T.",
    },
]


# ==============================================================================
# 6. CẨM NANG DIỄN GIẢI KẾT QUẢ (6 NHÓM CHỈ SỐ ĐẦU RA BƯỚC 1–5)
# ==============================================================================

TAB7_RESULT_METRICS_GUIDE: List[Dict[str, str]] = [
    {
        "metric": "Bước 1 (1.2 & 1.3). Hệ số f1 / f2 (Bootstrap CI90_low) & Xếp hạng 6 Mô hình Hòa tan (AICc)",
        "q1_meaning": "Đo độ tương đồng in vitro giữa R và T (f1/f2), đồng thời chọn hàm hòa tan liên tục tốt nhất (Weibull, Hill, Wagner, KP, Higuchi, Makoid-Banakar) để sinh cá thể ở Bước 3.",
        "q2_good_bad": "Tốt khi f1 <= 15 & f2 >= 50 (hoặc Bootstrap f2 CI90_low >= 50.0 nếu CV vượt ngưỡng) và mô hình hạng #1 AICc có R² >= 0.98, đường khớp sát cả pha đầu lẫn pha bình nguyên.",
        "q3_conclusion": "Xác nhận mức tương đồng lý hóa R–T và cung cấp bộ tham số cơ sở + sai số chuẩn để mô phỏng ngẫu nhiên từng viên thuốc.",
        "q4_NOT_conclude": "KHÔNG đồng nhất f2 >= 50 với chứng minh BE in vivo cho viên ER (cần chạy hết Bước 3–5), cũng KHÔNG suy luận cơ chế vật lý duy nhất chỉ từ xếp hạng AICc.",
        "q5_influence_factors": "Đơn vị thời gian (giờ vs phút), quy tắc cắt mốc >= 85% (FDA vs EMA), bật/tắt Lag-time và trọng số (OLS vs 1/SD²).",
        "q6_cross_check": "Kiểm tra số mốc t > 0 hợp lệ ở bảng 1.2 và soi đồ thị khớp đường cong R & T ngay dưới bảng 1.3.",
    },
    {
        "metric": "Bước 2 (2.1–2.3). Cỡ mẫu Hoạch định, Kiểm tra Áp dụng & Phân tách 3 Nguồn Phương sai",
        "q1_meaning": "Xác định cấu trúc thử nghiệm lâm sàng ảo và tỷ trọng từng nguồn nhiễu (BSV, WSV_sys, CV_diss).",
        "q2_good_bad": "Tốt khi N đủ đạt Power >= 80%, Washout >= 5×t1/2, và `deduct_diss_var = True` không để sigma_wsv_sys sụp xuống sàn 0.01.",
        "q3_conclusion": "Đảm bảo đầu vào thiết kế phản ánh trung thực bối cảnh lâm sàng mà không tính trùng phương sai hòa tan.",
        "q4_NOT_conclude": "KHÔNG đảm bảo Power hoạch định ở 2.1 chắc chắn bằng P(BE) thực tế ở Bước 5 vì VBE còn xét thêm lệch GMR do sai khác hòa tan R vs T.",
        "q5_influence_factors": "Thiết kế (`2x2` vs `Parallel` vs `Replicate`), giả định `CV_intra` và tỷ lệ `Dropout`.",
        "q6_cross_check": "Đọc bảng cảnh báo Washout ở 2.2 và kiểm tra tóm tắt `sigma_wsv_sys` ở đáy Bước 2.3.",
    },
    {
        "metric": "Bước 3. Đồ thị Spaghetti Trial 1 & Dữ liệu Nồng độ Huyết tương Cá thể Đa Trial",
        "q1_meaning": "Kiểm chứng hình thái từng hồ sơ hòa tan cá thể và đường cong huyết tương C_plasma(t) được tích chập qua Level A IVIVC + UIR kèm BSV/WSV_sys.",
        "q2_good_bad": "Tốt khi toàn bộ đường cong phi âm, hình dáng đỉnh Cmax và pha đuôi trơn hợp lý, đường trung bình hình học R và T không bị cắt cụt sớm tại t_end.",
        "q3_conclusion": "Xác nhận chuỗi truyền biến thiên từ viên thuốc -> Level A -> UIR hoạt động ổn định trước khi rút trích NCA ở Bước 4.",
        "q4_NOT_conclude": "KHÔNG đánh giá đạt hay rớt BE chỉ bằng mắt trên đồ thị Spaghetti của Trial 1 và KHÔNG nhầm Trial 1 với toàn bộ N_trials đang lưu trong RAM.",
        "q5_influence_factors": "Mô hình hòa tan R/T ở Bước 1.3, hệ số nhân CV_diss, `CV_inter` / `CV_intra`, lưới lấy mẫu PK và ngưỡng LLOQ.",
        "q6_cross_check": "Đối chiếu đường trung bình R vs T trên Subplot 2–3 và kiểm tra thanh trạng thái số Trial lưu trong RAM ở đầu Bước 3.",
    },
    {
        "metric": "Bước 4. Chỉ số NCA Cá thể (Cmax, AUC0-t, AUC0-inf, Tmax, %AUC_extrap)",
        "q1_meaning": "Các đại lượng dược động học phi ngăn rút trích riêng cho từng đối tượng ở từng giai đoạn qua tất cả các Trials.",
        "q2_good_bad": "Tốt khi `%AUC_extrap <= 20%`, số lượng cá thể tính được `λz` cao (> 95%) và phân bố Cmax/AUC không có giá trị 0/NaN bất thường.",
        "q3_conclusion": "Cung cấp bộ số liệu đầu vào sạch và chuẩn hóa cho kiểm định BE ở Bước 5.",
        "q4_NOT_conclude": "KHÔNG dùng giá trị trung bình cộng số học thô (Arithmetic Mean) của Cmax/AUC để kết luận BE; phải dùng GMR và 90% CI trên thang log tại Bước 5.",
        "q5_influence_factors": "Lưới thời gian lấy mẫu PK (độ dày quanh đỉnh và thời điểm cuối), ngưỡng `LLOQ`, phương pháp tích phân.",
        "q6_cross_check": "Kiểm tra phân vị của `%AUC_extrap` và tỷ lệ cá thể hợp lệ trong bảng tóm tắt Bước 4.",
    },
    {
        "metric": "Bước 5 (Phần I & III). Kết quả Đa Trial P(BE), Wilson 95% CI, MCSE, Forest Plot & Ma trận Độ nhạy",
        "q1_meaning": "Xác suất thành công lâm sàng tổng hợp qua nhiều lần lặp thử nghiệm độc lập, kèm sai số mô phỏng, Forest Plot và 6 kịch bản căng thẳng.",
        "q2_good_bad": "Mạnh khi `P(BE) >= 80–90%` (tốt nhất cận dưới Wilson 95% CI >= 75–80%) và `MCSE <= 5%`.",
        "q3_conclusion": "Là thước đo ra quyết định chiến lược cao nhất của dự án: có nên tiến hành nghiên cứu BE thật với cấu hình N và công thức hiện tại hay không.",
        "q4_NOT_conclude": "KHÔNG coi là bằng chứng thay thế hoàn toàn thử nghiệm BE trên người nếu mô hình IVIVC ở Tab 5 chưa được thẩm định (`Exploratory VBE`).",
        "q5_influence_factors": "Tâm lệch GMR (từ hòa tan T vs R), `CV_intra`, cỡ mẫu `N`, và tiêu chuẩn áp dụng (ABE vs RSABE/ABEL vs NTI).",
        "q6_cross_check": "Chạy thêm Ma trận Độ nhạy Phần III để xem `P(BE)` tụt xuống bao nhiêu trong kịch bản xấu nhất.",
    },
    {
        "metric": "Bước 5 (Phần II). Báo cáo Đơn lẻ Trial 1 (TOST/RSABE, ANOVA, Phillips Power, Tmax, Outliers)",
        "q1_meaning": "Bản mẫu báo cáo thống kê chuẩn quy định (mock CSR statistics) trình bày đầy đủ mọi bảng biểu cho riêng Thử nghiệm #1.",
        "q2_good_bad": "Đạt khi cả Cmax & AUC thỏa điều kiện 90% CI/UCB95/GMR, Phillips Power >= 80%, không lệch Tmax đáng kể và kết luận bền vững khi kiểm tra loại trừ Outliers.",
        "q3_conclusion": "Minh họa chi tiết cấu trúc phân tách phương sai ANOVA (`CV_intra`, `CV_inter`), hành vi ngoại lai và cơ chế quy chuẩn áp dụng.",
        "q4_NOT_conclude": "TUYỆT ĐỐI KHÔNG lấy kết quả riêng của `Trial 1` để khẳng định thắng/thua cho cả dự án khi đang chạy nhiều Trials!",
        "q5_influence_factors": "Hạt giống ngẫu nhiên (`vbe_random_seed`), các công tắc thiết kế và chế độ pháp quy.",
        "q6_cross_check": "Đối chiếu vị trí Trial #1 trên biểu đồ Forest Plot Phần I.2 so với đám đông Trials #2..N.",
    },
]


# ==============================================================================
# 7. TÀI LIỆU THAM KHẢO HỌC THUẬT & PHÁP QUY
# ==============================================================================

TAB7_REFERENCES_LIST: List[Dict[str, str]] = [
    {
        "code": "ICH M13A 2024",
        "citation": "ICH (2024). Harmonised Tripartite Guideline M13A: Bioequivalence for Immediate-Release Solid Oral Dosage Forms.",
        "relevance": "Chuẩn mực quốc tế toàn cầu mới nhất cho TOST, xử lý LLOQ, phân tích NCA (Linear-Up/Log-Down), ngoại lai và cấu trúc thiết kế nghiên cứu.",
    },
    {
        "code": "US FDA Statistical BE",
        "citation": "US FDA (2001). Guidance for Industry: Statistical Approaches to Establishing Bioequivalence (and Draft/Final PSG for HVD & NTI).",
        "relevance": "Cơ sở thống kê ANOVA cho Crossover/Parallel, tiêu chuẩn TOST 80–125%, kiểm định Howe UCB95 cho RSABE và kiểm tra tỷ số độ lệch chuẩn NTI.",
    },
    {
        "code": "US FDA IVIVC 1997",
        "citation": "US FDA (1997). Guidance for Industry: Extended Release Oral Dosage Forms — Development, Evaluation, and Application of In Vitro/In Vivo Correlations.",
        "relevance": "Điều kiện áp dụng mô hình IVIVC đã thẩm định vào mô phỏng tiên lượng in vivo và thiết lập chiến lược tương đương sinh học ảo.",
    },
    {
        "code": "EMA BE Guideline 2010",
        "citation": "European Medicines Agency (2010). Guideline on the Investigation of Bioequivalence (CPMP/EWP/QWP/1401/98 Rev. 1).",
        "relevance": "Quy tắc cắt mốc >= 85% của EMA cho f2, Bootstrap f2 khi %CV cao, chính sách ngoại lai và mở rộng biên ABEL cho riêng Cmax (k = 0.760).",
    },
    {
        "code": "Davit et al. 2012",
        "citation": "Davit B.M., Chen M.L., Conner D.P., et al. (2012). Implementation of a reference-scaled average bioequivalence approach for highly variable generic drug products by the US FDA. AAPS J., 14(4), 915–924.",
        "relevance": "Giải thích chi tiết phương pháp Howe I (95% UCB) trong FDA RSABE trên thiết kế Replicate và đối sánh với EMA ABEL.",
    },
    {
        "code": "Schuirmann 1987",
        "citation": "Schuirmann D.J. (1987). A comparison of the Two One-Sided Tests Procedure and the Power Approach for assessing the equivalence of average bioavailability. J. Pharmacokinet. Biopharm., 15(6), 657–680.",
        "relevance": "Bài báo gốc thiết lập thủ tục kiểm định TOST 90% CI làm chuẩn vàng trong đánh giá tương đương sinh học trung bình (ABE).",
    },
    {
        "code": "Phillips 1990",
        "citation": "Phillips K.F. (1990). Power of the two one-sided tests procedure in bioequivalence. J. Pharmacokinet. Biopharm., 18(2), 137–144.",
        "relevance": "Công thức tích phân phân phối t hai biến chính xác (bivariate noncentral t) được triển khai để tính Post-hoc Power và cỡ mẫu trong Tab 7.",
    },
    {
        "code": "Moore & Flanner 1996",
        "citation": "Moore J.W., Flanner H.H. (1996). Mathematical comparison of dissolution profiles. Pharm. Tech., 20(6), 64–74.",
        "relevance": "Định nghĩa toán học gốc của hai hệ số f1 và f2 dùng trong Bước 1.2.",
    },
    {
        "code": "Costa & Sousa Lobo 2001",
        "citation": "Costa P., Sousa Lobo J.M. (2001). Modeling and comparison of dissolution profiles. Eur. J. Pharm. Sci., 13(2), 123–133.",
        "relevance": "Hệ thống các mô hình động học hòa tan Weibull, Hill, Wagner, Korsmeyer-Peppas, Higuchi và Makoid-Banakar dùng tại Bước 1.3.",
    },
    {
        "code": "Wilson 1927 / Agresti & Coull",
        "citation": "Wilson E.B. (1927). Probable inference, the law of succession, and statistical inference. J. Am. Stat. Assoc., 22, 209–212.",
        "relevance": "Khoảng tin cậy 95% Wilson Score cho xác suất thành công nhị thức P(BE) trong mô phỏng Monte Carlo đa thử nghiệm.",
    },
]


# ==============================================================================
# 8. HÀM RENDER NỘI DUNG, QUIZ & TÌM KIẾM TẬP TRUNG
# ==============================================================================

def _render_tab7_quiz_block(sl_item: Dict[str, Any]) -> None:
    q = sl_item["quiz"]
    q_key = f"t7_sl_radio_{sl_item['id']}"
    a_key = f"t7_sl_chk_{sl_item['id']}"
    cur_choice = st.session_state.get(q_key, q["options"][0])
    choice = st.radio(
        f"📝 **Tự kiểm tra ({sl_item['id']}):** {format_help_markdown(q['question'])}",
        options=q["options"],
        index=q["options"].index(cur_choice) if cur_choice in q["options"] else 0,
        format_func=format_help_markdown,
        key=q_key,
    )
    if st.checkbox("Xem đáp án & giải thích chi tiết", key=a_key):
        correct_opt = q["options"][q["answer_idx"]]
        if choice == correct_opt:
            st.success(f"✅ **Chính xác!** {format_help_markdown(q['explanation'])}")
        else:
            st.warning(
                f"👉 **Đáp án đúng:** {format_help_markdown(correct_opt)}\n\n"
                f"**Giải thích:** {format_help_markdown(q['explanation'])}"
            )


def _render_tab7_guiding_question(q_item: Dict[str, Any], idx: int) -> None:
    with st.container(border=True):
        st.markdown(f"**[{q_item['level']}] {format_help_markdown(q_item['question'])}**")
        if st.checkbox("💡 Xem gợi ý & giải đáp", key=f"t7_gq_chk_{q_item['id']}_{idx}"):
            st.info(
                f"**Gợi ý tư duy:** {format_help_markdown(q_item['hint'])}\n\n"
                f"**Giải thích khoa học:** {format_help_markdown(q_item['explanation'])}"
            )


def get_tab7_full_search_corpus() -> str:
    """Trả về toàn bộ văn bản Phân hệ 7 phục vụ tìm kiếm toàn cục trong Help Pane."""
    chunks: List[str] = [
        "Phân hệ 7 Virtual Bioequivalence VBE TOST RSABE ABEL NTI P(BE) Monte Carlo",
        "f1 f2 Bootstrap 5000 Weibull Hill Wagner Korsmeyer-Peppas Higuchi Makoid-Banakar AICc",
        "Variance Segregation BSV WSV Linear-Up Log-Down Smart lambda_z Phillips Power Wilcoxon Outliers Wilson CI MCSE",
    ]
    for p in TAB7_INPUT_PARAMETERS_HELP.values():
        chunks.append(f"{p['name_vi']} {p['name_en']} {p['state_key']} {p['definition']} {p['scientific_meaning']}")
    for m in TAB7_SCIENTIFIC_METHODS:
        chunks.append(f"{m['title']} {m['overview']} {m['theory']} {m['equations']} {m['usage_guide']}")
    for g in TAB7_GLOSSARY_ENTRIES:
        chunks.append(f"{g['term_vi']} {g['term_en']} {g['abbr']} {g['category']} {g['definition']} {g['role_in_tab7']}")
    for sl in TAB7_SELF_LEARNING_TOPICS:
        chunks.append(f"{sl['title']} {sl['theory']} {' '.join(sl['key_takeaways'])}")
    for gq in TAB7_GUIDING_QUESTIONS:
        chunks.append(f"{gq['question']} {gq['explanation']}")
    return "\n".join(chunks)


def render_tab7_live_diagnostics_banner() -> None:
    """Hiển thị tóm tắt trực tiếp trạng thái phiên VBE hiện hành tại Help Pane."""
    vbe = st.session_state.get("vbe_stage")
    reg_mode = st.session_state.get("vbe_regulatory_mode", "US FDA")
    design = st.session_state.get("vbe_study_design", "2x2 Crossover")
    deduct = st.session_state.get("vbe_deduct_diss_var", True)

    with st.container(border=True):
        st.markdown("📡 **Chẩn đoán Trực tiếp Phiên làm việc (Live Workspace Diagnostics — Phân hệ 7):**")
        st.markdown(
            f"- **Thiết kế & Pháp quy đang chọn:** `{str(design).split('(')[0].strip()}` | "
            f"`{str(reg_mode).split('(')[0].strip()}` | Khấu trừ phương sai hòa tan: `{'BẬT' if deduct else 'TẮT'}`"
        )
        if isinstance(vbe, dict) and vbe.get("is_ready"):
            be_st = vbe.get("step7_be_stats", {})
            f1f2 = vbe.get("step2_f1f2", {})
            reg_ready = "Sẵn sàng (Validated)" if vbe.get("regulatory_ready") else "Thăm dò (Exploratory)"
            st.markdown(
                f"- **Kết quả VBE gần nhất:** $f_2 = {f1f2.get('f2', 0):.2f}$ | "
                f"$P(\\text{{BE}}) = {be_st.get('P_BE_pct', 0):.1f}\\%$ (`{be_st.get('n_passing', 0)}/{be_st.get('n_evaluable', 0)}` Trials) — *{reg_ready}*"
            )
        else:
            st.caption("ℹ️ Chưa có kết quả VBE hoàn chỉnh — hãy thiết lập tại Bước 1–2 và nhấn Chạy Pipeline.")


def render_tab7_navigation_banner() -> None:
    """Thanh tóm tắt cấu trúc chuẩn 6 mục của Trung tâm Trợ giúp Phân hệ 7."""
    target_sec = st.session_state.get("tab7_help_sub_section", "")
    st.markdown(
        """
        <div style="background:#f8fafc; border:1px solid #cbd5e1; border-radius:10px; padding:10px 14px; margin-bottom:12px;">
            <div style="font-weight:700; color:#0f172a; font-size:0.9rem; margin-bottom:4px;">
                🧭 Hệ thống Trợ giúp & Học tập Khoa học theo Ngữ cảnh — Phân hệ 7 (Virtual Bioequivalence — VBE)
            </div>
            <div style="font-size:0.82rem; color:#334155; line-height:1.5;">
                <b>Mục 1:</b> SOP 5 Bước VBE &amp; 8 Tham số Đầu vào &nbsp;|&nbsp;
                <b>Mục 2:</b> Lý thuyết f2/6 Mô hình/Phương sai/RSABE &amp; 6 Sơ đồ SVG &nbsp;|&nbsp;
                <b>Mục 3:</b> Phương trình &amp; Cẩm nang 6 Nhóm Kết quả &nbsp;|&nbsp;
                <b>Mục 4:</b> 30 Thuật ngữ VI–EN &nbsp;|&nbsp;
                <b>Mục 5:</b> 16 Câu hỏi Gợi ý &amp; 8 Bài Tự học &nbsp;|&nbsp;
                <b>Mục 6:</b> ICH M13A/FDA/EMA.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    if target_sec:
        st.caption(f"🎯 *Đang điều hướng tới:* `{target_sec}`")


def render_tab7_section_overview_and_sop() -> None:
    """Mục 1: Tổng quan quy trình VBE 5 bước và từ điển 8 nhóm tham số thực tế Tab 7."""
    st.markdown(
        r"""
### 1.1. Vai trò "Thử nghiệm Lâm sàng Ảo Quần thể" của Phân hệ 7
- Là đích đến tổng hợp toàn bộ hệ sinh thái IVIVC: kết nối **UIR (Phân hệ 1)** + **Level A & Levy (Phân hệ 4)** + **Cờ thẩm định (Phân hệ 5)** với biến thiên thực nghiệm từ lô thuốc **R & T** để mô phỏng hàng loạt thử nghiệm tương đương sinh học ngẫu nhiên, trả lời xác suất thành công thực tế $P(\mathrm{BE})$.

### 1.2. Quy trình Thao tác Chuẩn 5 Bước Theo Đúng Giao Diện (SOP 5 Bước)
1. **Bước 1 — Dữ liệu & Đánh giá Hòa tan *In Vitro* R/T (`1.1`, `1.2`, `1.3`):** Nhập bảng hòa tan R/T (kiểm đúng đơn vị `Giờ` vs `Phút`), chọn chế độ `US FDA` hay `EMA` để kiểm tra $f_1/f_2$ hoặc Bootstrap $f_2$ ($CI_{90,\text{low}}$), rồi chạy khớp 6 mô hình động học và kiểm tra xếp hạng $AIC_c$ cho R và T.
2. **Bước 2 — Thiết kế Nghiên cứu VBE & Phân tách Phương sai (`2.1`, `2.2`, `2.3`):** Dùng bảng `2.1` tính cỡ mẫu $N$, chọn thiết kế ở `2.2` (`2x2 Crossover`, `Parallel`, hay `Replicate` nếu HVD/NTI), nhập BSV/WSV, giữ bật công tắc `Khấu trừ phương sai hòa tan` tại `2.3` và nhấn chạy mô phỏng.
3. **Bước 3 — Mô phỏng $C_{\mathrm{plasma}}(t)$ Cá thể (Spaghetti Trial 1 & Quần thể Đa Trial):** Rà soát đồ thị Spaghetti `Trial 1` (hòa tan cá thể + đường cong huyết tương không có giá trị âm/bất thường) và kiểm tra số liệu đa Trial đã lưu sẵn trong RAM.
4. **Bước 4 — Phân tích Dược động học Không ngăn (NCA) Cá thể:** Chọn phương pháp `Linear-Up / Log-Down`, nhập đúng `LLOQ` và kiểm tra bảng chỉ số cá thể ($C_{\max}$, $AUC_{0-t}$, $AUC_{0-\infty}$, $T_{\max}$, $\%AUC_{\text{extrap}} \le 20\%$).
5. **Bước 5 — Thống kê BE Pháp quy, $P(\mathrm{BE})$ & Báo cáo (`Phần I`, `Phần II`, `Phần III`):** Chọn tiêu chuẩn (`ABE 80–125%`, `NTI` hay bật `RSABE / ABEL` cho HVD), chạy $N_{\text{trials}} \ge 50$ khi chốt phương án để đánh giá **Phần I ($P(\mathrm{BE})$ + Forest Plot)**, đối chiếu minh họa **Phần II (`Trial 1`: TOST/ANOVA/$T_{\max}$/Outliers)** và chạy **Phần III (Ma trận Độ nhạy 6 kịch bản)**.
"""
    )
    st.markdown("---")
    st.markdown("### 1.3. Từ điển 8 Nhóm Tham số & Dữ liệu Đầu vào Thực tế (Map Trực tiếp Mã nguồn)")
    for p in TAB7_INPUT_PARAMETERS_HELP.values():
        with st.expander(
            f"⚙️ {format_help_markdown(p['name_vi'])} ({format_help_markdown(p['name_en'])}) — Key: `{p['widget_key']}`",
            expanded=False,
        ):
            st.markdown(
                f"- **Session State:** `{p['state_key']}` | **Widget Key:** `{p['widget_key']}` | **Miền hợp lệ:** {format_help_markdown(p['valid_range'])}\n"
                f"- **Định nghĩa:** {format_help_markdown(p['definition'])}\n"
                f"- **Ý nghĩa khoa học:** {format_help_markdown(p['scientific_meaning'])}\n"
                f"- **Vai trò trong mã nguồn:** {format_help_markdown(p['role_in_code'])}\n"
                f"- **Tác động khi thay đổi:** {format_help_markdown(p['impact_when_changed'])}\n"
                f"- **Lưu ý & Cảnh báo:** {format_help_markdown(p['conditions_and_warnings'])}"
            )


def render_tab7_section_theory_and_diagrams() -> None:
    """Mục 2: Cơ sở lý thuyết 5 phương pháp khớp Bước 1–5 VBE và 6 sơ đồ SVG."""
    diag_map = {
        0: [get_tab7_f2_bootstrap_decision_svg],
        1: [get_tab7_crossover_vs_replicate_svg, get_tab7_variance_segregation_svg],
        4: [get_tab7_tost_abe_rsabe_nti_svg, get_tab7_trial1_vs_multitrial_pbe_svg],
    }
    st.markdown("### 2.1. Kiến trúc Quy trình VBE 5 Bước (Phân hệ 7)")
    st.markdown(get_tab7_workflow_svg(), unsafe_allow_html=True)
    st.caption(
        "Luồng End-to-End 5 bước trên giao diện: Bước 1 (Hòa tan R/T, $f_1/f_2$ & 6 mô hình) -> "
        "Bước 2 (Thiết kế & Phân tách phương sai) -> Bước 3 (Tích chập $C_{\\text{plasma}}$ cá thể) -> "
        "Bước 4 (NCA cá thể) -> Bước 5 (Thống kê BE, $P(\\text{BE})$ & Độ nhạy)."
    )
    st.markdown("---")
    for idx, m in enumerate(TAB7_SCIENTIFIC_METHODS):
        st.markdown(f"### {format_help_markdown(m['title'])}")
        st.markdown(format_help_markdown(m["overview"]))
        st.markdown("**Cơ sở lý thuyết & Cơ chế Thuật toán:**")
        st.markdown(format_help_markdown(m["theory"]))
        for svg_fn in diag_map.get(idx, []):
            st.markdown(svg_fn(), unsafe_allow_html=True)
        st.markdown("**Hướng dẫn sử dụng & Tình huống ví dụ:**")
        st.markdown(format_help_markdown(m["usage_guide"]))
        st.info(format_help_markdown(m["example"]))
        st.markdown("---")


def render_tab7_section_equations() -> None:
    """Mục 3: Toàn bộ phương trình toán học trong `core/vbe_engine.py` và cẩm nang 6 nhóm kết quả."""
    st.markdown("### 3.1. Hệ thống Phương trình Toán học Triển khai trong `core/vbe_engine.py`")
    for m in TAB7_SCIENTIFIC_METHODS:
        with st.container(border=True):
            st.markdown(f"**{format_help_markdown(m['title'])}**")
            st.markdown(format_help_markdown(m["equations"]))
    st.markdown("---")
    st.markdown("### 3.2. Cẩm nang Diễn giải 6 Nhóm Kết quả Đầu ra Phân hệ 7")
    for item in TAB7_RESULT_METRICS_GUIDE:
        with st.expander(f"📊 {format_help_markdown(item['metric'])}", expanded=False):
            st.markdown(
                f"1. **Ý nghĩa khoa học:** {format_help_markdown(item['q1_meaning'])}\n"
                f"2. **Tiêu chuẩn Tốt / Xấu:** {format_help_markdown(item['q2_good_bad'])}\n"
                f"3. **Kết luận được phép rút ra:** {format_help_markdown(item['q3_conclusion'])}\n"
                f"4. **Kết luận KHÔNG được suy diễn:** {format_help_markdown(item['q4_NOT_conclude'])}\n"
                f"5. **Yếu tố ảnh hưởng mạnh nhất:** {format_help_markdown(item['q5_influence_factors'])}\n"
                f"6. **Kiểm tra chéo khuyến nghị:** {format_help_markdown(item['q6_cross_check'])}"
            )


def render_tab7_section_glossary() -> None:
    """Mục 4: Từ điển 30 thuật ngữ song ngữ Việt–Anh của Phân hệ 7."""
    col1, col2 = st.columns([1.3, 1.0])
    with col1:
        kw = st.text_input("🔎 Lọc nhanh thuật ngữ Phân hệ 7:", key="tab7_help_glossary_search", placeholder="VD: RSABE, ABEL, f2, Bootstrap, NTI, Wilson, Variance...")
    with col2:
        cats = ["Tất cả"] + TAB7_GLOSSARY_CATEGORIES
        cur_cat = st.session_state.get("tab7_help_glossary_cat", "Tất cả")
        sel_cat = st.selectbox(
            "Nhóm chuyên môn:",
            cats,
            index=cats.index(cur_cat) if cur_cat in cats else 0,
            format_func=format_canvas_column_label,
            key="tab7_help_glossary_cat",
        )

    q = normalize_math_for_search(kw)
    filtered = [
        e for e in TAB7_GLOSSARY_ENTRIES
        if (sel_cat == "Tất cả" or e["category"] == sel_cat)
        and (not q or q in normalize_math_for_search(f"{e['term_vi']} {e['term_en']} {e['abbr']} {e['definition']} {e['role_in_tab7']}"))
    ]
    st.caption(f"Hiển thị **{len(filtered)} / {len(TAB7_GLOSSARY_ENTRIES)}** thuật ngữ chuyên ngành của Phân hệ 7.")
    for e in filtered:
        with st.expander(
            f"**{format_help_markdown(e['term_vi'])}** (*{format_help_markdown(e['term_en'])}*) — {format_help_markdown(e['abbr'])}",
            expanded=False,
        ):
            st.markdown(
                f"- **Nhóm:** {format_help_markdown(e['category'])} | **Công thức/Đơn vị:** {format_help_markdown(e['formula_unit'])}\n"
                f"- **Định nghĩa khoa học:** {format_help_markdown(e['definition'])}\n"
                f"- **Vai trò trong Phân hệ 7:** {format_help_markdown(e['role_in_tab7'])}\n"
                f"- **Ví dụ:** {format_help_markdown(e['example'])}\n"
                f"- **Liên kết:** {format_help_markdown(e['related_topics'])}"
            )


def render_tab7_section_questions_and_self_learning() -> None:
    """Mục 5: 8 Chủ đề Tự học (kèm Quiz) và 16 Câu hỏi Gợi ý."""
    st.markdown("### 5.1. Lộ trình 8 Chủ đề Tự học Có Trình tự (Cơ bản → Trung cấp → Nâng cao)")
    lvl_opts = ["Tất cả", "1. Cơ bản (Basic)", "2. Trung cấp (Intermediate)", "3. Nâng cao (Advanced)"]
    cur_lvl = st.session_state.get("tab7_help_sl_level", "Tất cả")
    sel_lvl = st.selectbox("Lọc theo Cấp độ Tự học:", lvl_opts, index=lvl_opts.index(cur_lvl) if cur_lvl in lvl_opts else 0, key="tab7_help_sl_level")

    diag_renderers = {
        "workflow": get_tab7_workflow_svg,
        "f2_boot": get_tab7_f2_bootstrap_decision_svg,
        "variance": get_tab7_variance_segregation_svg,
        "designs": get_tab7_crossover_vs_replicate_svg,
        "tost_hvd": get_tab7_tost_abe_rsabe_nti_svg,
        "multitrial": get_tab7_trial1_vs_multitrial_pbe_svg,
    }
    target_id = st.session_state.get("tab7_help_target_item", "")

    for sl in TAB7_SELF_LEARNING_TOPICS:
        if sel_lvl != "Tất cả" and sl["level"] != sel_lvl:
            continue
        is_target = bool(target_id and target_id == sl["id"])
        with st.expander(f"[{sl['level']}] {format_help_markdown(sl['title'])}", expanded=is_target):
            st.markdown("**🎯 Mục tiêu học tập:**")
            st.markdown("Sau khi hoàn thành bài học này, người học có thể:")
            for obj in sl["objectives"]:
                st.markdown(f"- {format_help_markdown(obj)}")
            st.caption("**Kiến thức tiên quyết:** " + format_help_markdown(", ".join(sl["prerequisites"])))
            st.markdown(format_help_markdown(sl["theory"]))
            st.markdown(format_help_markdown(sl["equations"]))
            if sl["diagram_type"] in diag_renderers:
                st.markdown(diag_renderers[sl["diagram_type"]](), unsafe_allow_html=True)
            st.info(f"🧪 **Thực hành trên ứng dụng:** {format_help_markdown(sl['practical_example'])}")
            st.markdown("**📌 Điểm cốt lõi cần ghi nhớ:**")
            for tk in sl["key_takeaways"]:
                st.markdown(f"- {format_help_markdown(tk)}")
            _render_tab7_quiz_block(sl)
            st.caption(f"📚 **Tham khảo & Bước tiếp theo:** {format_help_markdown(sl['references_and_next'])}")

    st.markdown("---")
    st.markdown("### 5.2. Hệ thống 16 Câu hỏi Gợi ý Theo Tình huống VBE & Pháp quy")
    type_opts = ["Tất cả", "7.1. Câu hỏi hiểu khái niệm", "7.2. Câu hỏi hiểu phương pháp", "7.3. Câu hỏi diễn giải kết quả", "7.4. Câu hỏi nâng cao"]
    cur_t = st.session_state.get("tab7_help_gq_type", "Tất cả")
    sel_t = st.selectbox("Lọc theo Nhóm Câu hỏi:", type_opts, index=type_opts.index(cur_t) if cur_t in type_opts else 0, key="tab7_help_gq_type")
    for idx, q_item in enumerate(TAB7_GUIDING_QUESTIONS):
        if sel_t == "Tất cả" or q_item["type"] == sel_t:
            _render_tab7_guiding_question(q_item, idx)


def render_tab7_section_references() -> None:
    """Mục 6: Tài liệu tham khảo ICH M13A / FDA / EMA / học thuật cho Phân hệ 7."""
    st.markdown("### 6. Tài liệu Tham khảo Học thuật & Pháp quy (Phân hệ 7)")
    for ref in TAB7_REFERENCES_LIST:
        with st.container(border=True):
            st.markdown(f"**[{ref['code']}]** {format_help_markdown(ref['citation'])}")
            st.caption(f"🎯 *Ứng dụng trong Phân hệ 7:* {format_help_markdown(ref['relevance'])}")


# ==============================================================================
# 9. CÁC COMPONENT TRỢ GIÚP THEO NGỮ CẢNH NHÚNG TRỰC TIẾP TRONG 5 BƯỚC TAB 7
# ==============================================================================

def render_tab7_contextual_quick_bar() -> None:
    """Thanh học tập theo ngữ cảnh thu gọn đầu Phân hệ 7."""
    with st.expander(r"🎓 Trợ giúp & Học tập theo Ngữ cảnh Phân hệ 7 ($f_1/f_2$ Bootstrap, Phân tách Phương sai & TOST/RSABE/$P(\text{BE})$)", expanded=False):
        qtabs = st.tabs(["🧭 Luồng 5 Bước", "📐 Công thức BE & Phương sai", "🛡️ Trial 1 vs Nhiều Trial", "❓ Tự kiểm tra nhanh"])
        with qtabs[0]:
            st.markdown(
                r"""
- **Bước 1 (`1.1–1.3`):** Nhập hòa tan R/T, đo $f_1/f_2$ (+ Bootstrap `n_boot=5000` nếu CV cao) và khớp **6 mô hình hòa tan** xếp hạng $AIC_c$.
- **Bước 2 (`2.1–2.3`):** Hoạch định cỡ mẫu (`2.1`), chọn 1 trong 4 thiết kế (`2x2`, `Parallel`, `3P/4P Replicate`), bật **Khấu trừ phương sai hòa tan (`2.3`)** và chạy mô phỏng.
- **Bước 3:** Mô phỏng nồng độ huyết tương cá thể $C_{\mathrm{plasma}}(t)$ qua **Level A IVIVC + UIR** (kiểm tra Spaghetti `Trial 1`).
- **Bước 4:** Phân tích **NCA cá thể** (`Linear-Up / Log-Down`) + thuật toán **Smart $\lambda_z$** + kiểm soát $\%AUC_{\text{extrap}} \le 20\%$.
- **Bước 5 (`Phần I–III`):** Tính xác suất **Nhiều Trial $P(\mathrm{BE})$** (Wilson CI & MCSE) + báo cáo chi tiết **Trial 1** (TOST/RSABE/ABEL/NTI/ANOVA/Outliers) + **Ma trận Độ nhạy**.
"""
            )
            if st.button("📖 Mở Trung tâm Trợ giúp Phân hệ 7 (Đầy đủ 6 mục)", key="ctx_btn_tab7_open_help"):
                navigate_to_tab7_help("1. Hướng dẫn Thao tác (Operational Guide & Practical SOP)")
                st.rerun()
        with qtabs[1]:
            st.markdown(
                r"""
- **Khấu trừ phương sai hòa tan:** $$\sigma_{WSV,\mathrm{sys}} = \sqrt{\max\!\left(\sigma_{WSV,\mathrm{tot}}^2 - \sigma_{\mathrm{diss,contrib}}^2,\; 0.01^2\right)}$$
- **EMA ABEL ($C_{\max}$ HVD):** $$\text{Limits} = 100\cdot e^{\pm 0.760\cdot \min(s_{wR},\, 0.47238)} \qquad ; \qquad \text{FDA RSABE: } \mathrm{UCB}_{95\%} \le 0 \;\land\; \mathrm{GMR} \in [80, 125]\%$$
"""
            )
        with qtabs[2]:
            st.markdown(get_tab7_trial1_vs_multitrial_pbe_svg(), unsafe_allow_html=True)
        with qtabs[3]:
            _render_tab7_guiding_question(TAB7_GUIDING_QUESTIONS[8], 401)


def render_tab7_step1_popover() -> None:
    """Popover hướng dẫn Bước 1 (f1/f2 Bootstrap 5000 & 6 mô hình hòa tan AICc)."""
    with st.popover(r"📖 Hướng dẫn $f_1/f_2$ & 6 Mô hình (Bước 1)", use_container_width=False):
        st.markdown("#### 📥 Phân tích Tương đồng Hòa tan & Động học")
        st.markdown(get_tab7_f2_bootstrap_decision_svg(), unsafe_allow_html=True)
        for idx in (0, 1):
            item = TAB7_RESULT_METRICS_GUIDE[idx]
            st.markdown(f"**• {format_help_markdown(item['metric'])}:** {format_help_markdown(item['q2_good_bad'])}")
        if st.button("📘 Học Bài SL7-B2 ($f_2$ FDA vs EMA & Bootstrap)", key="ctx_btn_tab7_s1_sl"):
            navigate_to_tab7_help("5. Câu hỏi Gợi ý & Chủ đề Tự học (Inquiry-Based Questions & Doctoral Self-Study Topics)", "SL7_B2")
            st.rerun()


def render_tab7_step2_popover() -> None:
    """Popover hướng dẫn Bước 2 (4 Thiết kế, Cỡ mẫu & Khấu trừ Phương sai)."""
    with st.popover("🗂️ Thiết kế & Tách Phương sai (Bước 2)", use_container_width=False):
        st.markdown("#### 🗂️ Thiết kế Nghiên cứu & Variance Segregation")
        st.markdown(get_tab7_crossover_vs_replicate_svg(), unsafe_allow_html=True)
        st.markdown(get_tab7_variance_segregation_svg(), unsafe_allow_html=True)
        p = TAB7_INPUT_PARAMETERS_HELP["variance_segregation_params"]
        st.markdown(f"**• {format_help_markdown(p['name_vi'])}:** {format_help_markdown(p['scientific_meaning'])}")
        if st.button("📘 Học Bài SL7-I1 (Chống Double-Counting)", key="ctx_btn_tab7_s2_sl"):
            navigate_to_tab7_help("5. Câu hỏi Gợi ý & Chủ đề Tự học (Inquiry-Based Questions & Doctoral Self-Study Topics)", "SL7_I1")
            st.rerun()


def render_tab7_step3_popover() -> None:
    """Popover hướng dẫn Bước 3 (Tích chập Cá thể Monte Carlo & Trial 1 Spaghetti)."""
    with st.popover("🧪 Cơ chế Tích chập Cá thể (Bước 3)", use_container_width=False):
        st.markdown("#### 🧪 Mô phỏng Cá thể & Liên kết IVIVC")
        st.markdown(
            r"""
- Mỗi đối tượng ảo nhận tham số hòa tan riêng (từ phân bố ở Bước 1.3), đi qua ánh xạ **Levy/Level A (Tab 4)** và tích chập với **UIR (Tab 1)**.
- Sau đó mới nhân hệ số ngẫu nhiên $\exp(\eta_{\mathrm{BSV}} + \kappa_{\mathrm{WSV,sys}})$ và cộng nhiễu đo $\varepsilon_{\mathrm{res}}$.
- **Biểu đồ Bước 3** trình bày hồ sơ chi tiết của **riêng Trial 1** để bạn kiểm chứng trực quan hình thái cá thể.
"""
        )
        if st.button("📘 Học Bài SL7-B1 (Tổng quan 5 Bước VBE)", key="ctx_btn_tab7_s3_sl"):
            navigate_to_tab7_help("5. Câu hỏi Gợi ý & Chủ đề Tự học (Inquiry-Based Questions & Doctoral Self-Study Topics)", "SL7_B1")
            st.rerun()


def render_tab7_step4_popover() -> None:
    """Popover hướng dẫn Bước 4 (NCA Linear-Up/Log-Down, Smart λz, LLOQ & %AUC_extrap)."""
    with st.popover(r"📐 Thuật toán NCA & Smart $\lambda_z$ (Bước 4)", use_container_width=False):
        st.markdown("#### 📐 Phân tích Dược động học Không ngăn Cá thể")
        item = TAB7_RESULT_METRICS_GUIDE[3]
        st.markdown(
            r"""
- **Linear-Up / Log-Down:** Tuyến tính khi nồng độ tăng, logarit khi nồng độ giảm hàm mũ.
- **Smart $\lambda_z$:** Tự chọn $\ge 3$ điểm cuối $> \mathrm{LLOQ}$ sau đỉnh $T_{\max}$ có Adjusted $R^2$ tối ưu để tính $t_{1/2}$ và $AUC_{0-\infty}$.
"""
        )
        st.info(f"**Khuyến nghị kiểm tra:** {format_help_markdown(item['q2_good_bad'])}")
        if st.button("📘 Tra cứu Phương trình NCA (Mục 3)", key="ctx_btn_tab7_s4_eq"):
            navigate_to_tab7_help("3. Phương trình Toán học & Giải thích Biến số (Mathematical Equations & Variables Guide)")
            st.rerun()


def render_tab7_step5_popover() -> None:
    """Popover hướng dẫn Bước 5 (TOST/RSABE/ABEL/NTI & Phân định Trial 1 vs Multi-Trial)."""
    with st.popover(r"📊 Diễn giải $P(\text{BE})$, RSABE & Trial 1 (Bước 5)", use_container_width=False):
        st.markdown("#### 📊 Tiêu chuẩn Pháp quy & Phân định 2 Tầng Báo cáo")
        st.markdown(get_tab7_tost_abe_rsabe_nti_svg(), unsafe_allow_html=True)
        st.markdown(get_tab7_trial1_vs_multitrial_pbe_svg(), unsafe_allow_html=True)
        for idx in (4, 5):
            item = TAB7_RESULT_METRICS_GUIDE[idx]
            st.markdown(f"**• {format_help_markdown(item['metric'])}:** {format_help_markdown(item['q2_good_bad'])}")
        col_p1, col_p2 = st.columns(2)
        with col_p1:
            if st.button("📘 Học Bài SL7-I3 (RSABE vs ABEL)", key="ctx_btn_tab7_s5_hvd"):
                navigate_to_tab7_help("5. Câu hỏi Gợi ý & Chủ đề Tự học (Inquiry-Based Questions & Doctoral Self-Study Topics)", "SL7_I3")
                st.rerun()
        with col_p2:
            if st.button("📘 Học Bài SL7-A1 (MCSE & Wilson CI)", key="ctx_btn_tab7_s5_mcse"):
                navigate_to_tab7_help("5. Câu hỏi Gợi ý & Chủ đề Tự học (Inquiry-Based Questions & Doctoral Self-Study Topics)", "SL7_A1")
                st.rerun()
