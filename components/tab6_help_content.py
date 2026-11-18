# -*- coding: utf-8 -*-
r"""
Trung tâm Trợ giúp & Học tập Khoa học theo Ngữ cảnh – Phân hệ 6 (Context-Aware Scientific Help & Learning Center).
Nguồn dữ liệu tập trung duy nhất (Single Source of Truth) phục vụ đồng thời:
1. Hệ thống Trợ giúp Tập trung (Centralized Help Pane: 6 mục chuẩn hóa cho Phân hệ 6).
2. Hệ thống Trợ giúp & Học tập theo Ngữ cảnh ngay tại giao diện Phân hệ 6 (tabs/tab6_prediction_be.py).

Nội dung được chuẩn hóa nghiêm ngặt theo mã nguồn thực tế của ứng dụng:
- tabs/tab6_prediction_be.py (Chức năng 6.1 Dự đoán Đơn liều, 6.2 Mô phỏng Đa liều, 6.3 Biên Tiêu chuẩn Hòa tan Safe Space)
- core/convolution.py (predict_plasma_from_dissolution, simulate_multiple_dose_superposition, evaluate_dissolution_spec_limits)
"""

from typing import Any, Dict, List, Optional
import streamlit as st

from components.math_display import (
    format_canvas_column_label,
    format_help_markdown,
    normalize_math_for_search,
)
from components.svg_diagrams import (
    get_tab6_domain_gating_svg,
    get_tab6_safe_space_limits_svg,
    get_tab6_superposition_steadystate_svg,
    get_tab6_therapeutic_window_ptf_svg,
    get_tab6_weibull_design_space_svg,
    get_tab6_workflow_svg,
)


def navigate_to_tab6_help(
    section_code: str = "1. Hướng dẫn Thao tác (Operational Guide & Practical SOP)",
    sub_item_id: Optional[str] = None,
) -> None:
    """
    Liên kết hai chiều từ Phân hệ 6 sang Trung tâm Trợ giúp Tập trung.
    Mở bảng trợ giúp bên phải và nhảy tới đúng mục chuyên môn hoặc bài tự học.
    """
    st.session_state["show_help_pane"] = True
    st.session_state["_sync_help_toggle_pending"] = True
    st.session_state["_help_browse_chapter"] = "Phân hệ 6"
    st.session_state["tab6_help_sub_section"] = section_code
    st.session_state["tab6_help_target_item"] = sub_item_id or ""


# ==============================================================================
# 1. THAM SỐ & DỮ LIỆU ĐẦU VÀO THỰC TẾ PHÂN HỆ 6 (KHỚP TABS/TAB6 & CORE)
# ==============================================================================

TAB6_INPUT_PARAMETERS_HELP: Dict[str, Dict[str, str]] = {
    "locked_upstream_gates": {
        "id": "param_t6_upstream",
        "name_vi": "Mô hình IVIVC Level A (Tab 4), UIR (Tab 1) & Cờ Thẩm định Nội (Tab 5)",
        "name_en": "Locked IVIVC Level A, UIR Kernel & Internal Validation Gate",
        "state_key": "locked_ivivc_model / locked_uir_model / validation_internal_stage",
        "widget_key": "Chỉ đọc từ Phân hệ 1, 4 & 5",
        "unit": "Trạng thái liên thông thượng lưu",
        "valid_range": "Bắt buộc khóa UIR & IVIVC Level A; Khuyến nghị validation_internal_stage['overall_pass'] == True.",
        "definition": (
            "Bộ mô hình cơ sở khóa từ Phân hệ 1 & 4 dùng để tích chập tiến trong 6.1–6.3, kèm cờ kiểm định "
            "thẩm định nội bộ (`validated`) từ Phân hệ 5 để cấp phép kết luận biên Safe Space."
        ),
        "scientific_meaning": (
            "Dự đoán PK và thiết lập tiêu chuẩn hòa tan chỉ có giá trị pháp lý theo FDA (1997) khi mô hình IVIVC "
            "đã chứng minh sai số nội kiểm trung bình |%PE| <= 10% tại Phân hệ 5."
        ),
        "role_in_code": (
            "Kiểm tra điều kiện khóa tại đầu `render_tab6()`; biến `validated` được truyền vào `evaluate_dissolution_spec_limits()` ở 6.3."
        ),
        "impact_when_changed": (
            "Mọi thay đổi ở UIR (Tab 1) hoặc Level A (Tab 4) sẽ làm thay đổi trực tiếp đường cong C(t) đơn liều, trạng thái ổn định 6.2 và biên 20% ở 6.3."
        ),
        "conditions_and_warnings": (
            "Nếu cờ `validated = False`, Phân hệ 6 vẫn cho phép mô phỏng thăm dò nhưng Mục 6.3 sẽ khóa chứng nhận Safe Space (NOT VALIDATED)."
        ),
    },
    "weibull_alpha_beta_fmax_tlag": {
        "id": "param_t6_weibull",
        "name_vi": "Bộ 4 Tham số Mô phỏng Hòa tan Weibull (α, β, Fmax, Tlag)",
        "name_en": "Weibull Dissolution Simulator Parameters (alpha, beta, Fmax, Tlag)",
        "state_key": "tab6_weibull_alpha / beta / fmax / tlag",
        "widget_key": "tab6_weibull_alpha, tab6_weibull_beta, tab6_weibull_fmax, tab6_weibull_tlag",
        "unit": "α (h^β), β (vô thứ nguyên), Fmax (%), Tlag (h)",
        "valid_range": "α > 0; β > 0; 0 < Fmax <= 100%; Tlag >= 0 h.",
        "definition": r"Tham số điều khiển hàm hòa tan Weibull giả định trong Chức năng 6.1: $F_{diss}(t) = F_{max}[1 - \exp(-(t - T_{lag})^\beta / \alpha)]$.",
        "scientific_meaning": (
            "Cho phép thử nghiệm 'In Silico Formulation Screening' — đánh giá tức thời tác động của tốc độ giải phóng (α), "
            "hình thái S-curve/bùng nổ (β), độ trễ bao tan ruột (Tlag) và mức phóng thích tối đa (Fmax) lên Cmax và AUC."
        ),
        "role_in_code": (
            "Tạo chuỗi hòa tan mô phỏng tại `t_eval` ở `sub1` trước khi đưa vào `predict_plasma_from_dissolution()`."
        ),
        "impact_when_changed": (
            "Giảm α hoặc giảm Tlag làm giải phóng nhanh hơn -> tăng Cmax và rút ngắn Tmax; giảm β dưới 1 tạo hiệu ứng giải phóng bùng nổ pha đầu (burst)."
        ),
        "conditions_and_warnings": (
            "Lưu ý ứng dụng dùng dạng tham số tỷ lệ `alpha` trực tiếp ở mẫu số `(t - Tlag)^beta / alpha` (không phải Td^beta). Kiểm tra vùng xám ngoại suy khi đường Weibull chạy ra ngoài dải huấn luyện Tab 4."
        ),
    },
    "df_pred_diss_and_dose": {
        "id": "param_t6_dose_table",
        "name_vi": "Bảng Hòa tan Thực nghiệm & Liều Công thức Thử (Dose_test) / Đối chiếu (Ref)",
        "name_en": "Experimental Dissolution Table, Test Dose & Reference Comparator",
        "state_key": "df_pred_diss / tab6_test_dose / tab6_ref_formulation",
        "widget_key": "tab6_pred_diss_editor, tab6_test_dose, tab6_ref_formulation",
        "unit": "Thời gian (h), %Hòa tan (%), Liều (mg)",
        "valid_range": "Thời gian tăng dần từ 0; %Hòa tan không âm <= 100%; Liều > 0 mg.",
        "definition": (
            "Dữ liệu hòa tan thực tế của một lô thử nghiệm (khi chọn chế độ nhập bảng thay cho Weibull), liều dùng `Dose_test` (mg) "
            "và công thức đối chiếu `Ref` (lấy từ tập công thức Tab 3/4) để tính tỷ số Cmax_pred / Cmax_ref và AUC_pred / AUC_ref."
        ),
        "scientific_meaning": (
            "Đóng vai trò cầu nối dự đoán sơ bộ khả năng tương đồng PK (tỷ số 0.80–1.25 tham khảo) trước khi thiết lập nghiên cứu VBE ngẫu nhiên ở Phân hệ 7."
        ),
        "role_in_code": (
            "Truyền vào `predict_plasma_from_dissolution()` để sinh `pred_t['C_pred']`, `pred_t['Cmax_pred']`, `pred_t['AUC_pred']` và bảng chi tiết `pred_t['step_df']`."
        ),
        "impact_when_changed": (
            "Vì hệ thống LTI tuyến tính theo liều, tăng gấp đôi `tab6_test_dose` khi giữ nguyên hồ sơ % hòa tan sẽ nhân đôi `Cmax_pred` và `AUC_pred`."
        ),
        "conditions_and_warnings": (
            "Nếu mục tiêu là đánh giá BE có xét biến thiên cá thể (BSV/WSV) và khoảng tin cậy 90% GMR, cần chuyển sang Phân hệ 7 (VBE)."
        ),
    },
    "md_dosing_regimen": {
        "id": "param_t6_multidose",
        "name_vi": "Thông số Phác đồ Đa liều (D_m, D_load, τ, N_doses)",
        "name_en": "Multiple-Dose Superposition Regimen Parameters",
        "state_key": "tab6_md_maint_dose / tab6_md_load_dose / tab6_md_tau / tab6_md_n_doses",
        "widget_key": "tab6_md_maint_dose, tab6_md_load_dose, tab6_md_tau, tab6_md_n_doses",
        "unit": "D_m & D_load (mg), τ (h), N_doses (số nguyên >= 1)",
        "valid_range": "D_m > 0; D_load >= 0 (thường >= D_m nếu cần nạp); τ > 0 h; N_doses >= 1.",
        "definition": (
            "Bộ tham số xác định phác đồ lặp lại liều dùng đường uống trong Chức năng 6.2 gồm liều nạp đầu tiên (`D_load`), "
            "liều duy trì các lần tiếp theo (`D_m`), khoảng cách đưa liều (`τ`) và tổng số lần dùng (`N_doses`)."
        ),
        "scientific_meaning": (
            "Phản ánh thực tế lâm sàng dùng thuốc mãn tính: các liều sau chồng lên phần thuốc còn tồn dư của liều trước "
            "cho đến khi lượng thải trừ trong một chu kỳ τ cân bằng với lượng hấp thu -> đạt Trạng thái Ổn định (Steady State)."
        ),
        "role_in_code": (
            "Truyền trực tiếp vào `simulate_multiple_dose_superposition()` trong `core/convolution.py` sử dụng đường cong đơn liều chuẩn hóa `C_pred / Dose_test` từ 6.1."
        ),
        "impact_when_changed": (
            "Rút ngắn τ làm tăng Cavg,ss, tăng hệ số tích lũy Rac và giảm biên độ dao động %PTF; tăng D_load giúp đạt dải trị liệu ngay từ liều đầu mà không đợi 5 t1/2."
        ),
        "conditions_and_warnings": (
            "Chức năng 6.2 phụ thuộc vào kết quả đơn liều đang kích hoạt ở 6.1; nếu 6.1 thay đổi công thức hòa tan, 6.2 sẽ cập nhật theo ngay."
        ),
    },
    "therapeutic_window_mec_mtc": {
        "id": "param_t6_window",
        "name_vi": "Cửa sổ Trị liệu: Nồng độ Hiệu quả Tối thiểu (MEC) & Độc Tối thiểu (MTC)",
        "name_en": "Therapeutic Window Thresholds (MEC & MTC)",
        "state_key": "tab6_mec / tab6_mtc",
        "widget_key": "tab6_mec, tab6_mtc",
        "unit": "mg/L (khớp đơn vị C_plasma của hệ thống)",
        "valid_range": "0 <= MEC < MTC.",
        "definition": (
            "Ngưỡng nồng độ huyết tương dưới (`MEC`) bảo đảm hiệu lực điều trị và ngưỡng trên (`MTC`) giới hạn độc tính "
            "dùng để đối chiếu trực quan đường cong đa liều và các đỉnh/đáy ở trạng thái ổn định."
        ),
        "scientific_meaning": (
            "Giúp tối ưu hóa công thức ER và khoảng chia liều τ sao cho tại trạng thái ổn định `Cmin,ss >= MEC` và `Cmax,ss <= MTC` "
            "với dao động đỉnh–đáy `Fluctuation_pct` (%PTF) nhỏ nhất có thể."
        ),
        "role_in_code": (
            "Vẽ hai đường tham chiếu ngang trên biểu đồ Chức năng 6.2 và đánh dấu cảnh báo nếu đỉnh vượt MTC hoặc đáy tụt dưới MEC."
        ),
        "impact_when_changed": (
            "Không làm thay đổi mô phỏng PK nhưng thay đổi ngưỡng đánh giá an toàn/hiệu lực lâm sàng của phác đồ đa liều."
        ),
        "conditions_and_warnings": (
            "MEC/MTC phải nhập cùng đơn vị nồng độ với dữ liệu PK đầu vào ở Phân hệ 1 & 3 (ví dụ mg/L hoặc ng/mL quy đổi)."
        ),
    },
    "spec_delta_pct": {
        "id": "param_t6_delta_spec",
        "name_vi": "Biên Dung sai Hòa tan Dự kiến (±Δ%) cho Chuẩn Safe Space",
        "name_en": "Symmetric Dissolution Specification Tolerance (±Delta%)",
        "state_key": "tab6_spec_delta_pct",
        "widget_key": "tab6_spec_delta_pct",
        "unit": "Điểm phần trăm hòa tan (%)",
        "valid_range": "Thường 5% – 25% (FDA SUPAC-MR tham khảo ±10% tổng dải 20% tại mỗi mốc hoặc tùy biến).",
        "definition": (
            "Độ mở nửa biên ±Δ% cộng/trừ quanh hồ sơ hòa tan Target để khởi tạo tự động dải giới hạn trên (`Upper Spec Limit`) "
            "và giới hạn dưới (`Lower Spec Limit`) trước khi tinh chỉnh trong bảng `df_spec_limits`."
        ),
        "scientific_meaning": (
            "Trong thiết lập tiêu chuẩn kiểm nghiệm chất lượng (Clinically Relevant Dissolution Specifications - CRDS), "
            "biên rộng hơn ±10% đòi hỏi bằng chứng IVIVC chứng minh chênh lệch PK giữa cận trên và cận dưới không vượt 20%."
        ),
        "role_in_code": (
            "Cập nhật `df_spec_limits` khi nhấn nút tạo/tính lại biên trong Mục 6.3, rồi đưa vào `evaluate_dissolution_spec_limits()`."
        ),
        "impact_when_changed": (
            "Tăng Δ% làm nới rộng chuẩn QC cho sản xuất nhưng làm `diff_Cmax_pct` và `diff_AUC_pct` tăng lên, có nguy cơ vượt ngưỡng 20% FDA."
        ),
        "conditions_and_warnings": (
            "Đảm bảo Upper luôn bị chặn <= 100% và Lower >= 0%, đồng thời tránh để biên vượt quá dải hòa tan đã hiệu chuẩn tại Tab 4 (`calibration_range`)."
        ),
    },
    "df_spec_limits_table": {
        "id": "param_t6_spec_table",
        "name_vi": "Bảng Biên Giới hạn Hòa tan (Target, Lower, Upper)",
        "name_en": "Dissolution Specification Limits DataFrame (Lower / Target / Upper)",
        "state_key": "df_spec_limits",
        "widget_key": "tab6_spec_limits_editor",
        "unit": "Time (h), Target (%), Lower (%), Upper (%)",
        "valid_range": "0 <= Lower <= Target <= Upper <= 100% tại mọi thời điểm; đơn điệu không giảm.",
        "definition": (
            "Bảng tiêu chuẩn đa mốc thời gian xác định chính xác 'hành lang hòa tan' cho phép của sản phẩm thương mại hoặc lô SUPAC."
        ),
        "scientific_meaning": (
            "Mọi lô sản xuất có hồ sơ hòa tan nằm lọt giữa `Lower` và `Upper` được đảm bảo có Cmax và AUC trong phạm vi cho phép ±20% so với nhau (Safe Space)."
        ),
        "role_in_code": (
            "Là đầu vào trực tiếp của `evaluate_dissolution_spec_limits()`, tính tích chập độc lập hai đường biên Lower/Upper và kiểm tra miền `evaluable`."
        ),
        "impact_when_changed": (
            "Cho phép siết hẹp biên riêng tại các thời điểm nhạy cảm nhất với Cmax (thường là 1–4 giờ đầu) trong khi giữ rộng ở pha đuôi."
        ),
        "conditions_and_warnings": (
            "Nếu cận Lower xuống thấp hơn công thức Slow nhất hoặc Upper cao hơn Fast nhất của tập huấn luyện, biến `evaluable` có thể cảnh báo ngoài miền hiệu chuẩn."
        ),
    },
}


# ==============================================================================
# 2. CÁC PHƯƠNG PHÁP KHOA HỌC & CÔNG THỨC (3.1 - 3.5 ĐẦY ĐỦ)
# ==============================================================================

TAB6_SCIENTIFIC_METHODS: List[Dict[str, Any]] = [
    {
        "id": "method_6_1_single_dose_prediction",
        "title": "6.1. Dự đoán Đường cong Huyết tương Đơn liều (Single-Dose Forward Prediction)",
        "overview": (
            "**Mục đích:** Áp dụng mô hình IVIVC Level A và UIR đã khóa để mô phỏng nhanh đường cong nồng độ huyết tương đơn liều "
            "$C_{\\mathrm{plasma}}(t)$ cho bất kỳ hồ sơ hòa tan mới nào (mô phỏng Weibull hoặc thực nghiệm) mà chưa cần thử nghiệm trên người."
        ),
        "theory": (
            "- **Cơ chế bất biến:** Sử dụng cùng hàm tích chập thể tích hữu hạn gốc 0 (`zero_origin_finite_volume_v1`) như Phân hệ 5, "
            "biến đổi thời gian theo hàm Levy ($t_{\\mathrm{vitro}}^*$), quy đổi `%F_abs,pred(t)` qua mô hình Level A, lấy tốc độ nhập $R_{\\mathrm{in,pred}}(t)$ "
            "và tích chập với hàm xung đơn vị $c_\\delta(t)$ từ Phân hệ 1.\n"
            "- **Tỷ số so sánh với công thức đối chiếu (`Ref`):** Tính tỷ số điểm ước lượng $C_{\\mathrm{max,pred}} / C_{\\mathrm{max,ref}}$ và "
            "$AUC_{\\mathrm{pred}} / AUC_{\\mathrm{ref}}$ nhằm sàng lọc nhanh công thức ứng viên trước khi chạy VBE ngẫu nhiên tại Phân hệ 7.\n"
            "- **Giới hạn phương pháp:** Giá trị dự đoán tại 6.1 mang tính tất định (deterministic, trên quần thể trung bình đại diện cho UIR đã khóa), "
            "chưa bao gồm biến thiên sinh học BSV/WSV hay khoảng tin cậy 90% GMR."
        ),
        "equations": r"""
- **Ánh xạ thời gian & hấp thu dự đoán:** $$t_{\mathrm{vitro}}^*(t) = \max\!\big(0,\, g_{\mathrm{Levy}}(t)\big) \quad ; \quad \%F_{\mathrm{abs,pred}}(t) = f_{\mathrm{Level\,A}}\!\left(\%F_{\mathrm{diss}}(t_{\mathrm{vitro}}^*(t))\right)$$
- **Lượng hấp thu thực tế & Tốc độ nhập thể tích hữu hạn:** $$A_{\mathrm{abs,pred}}(t) = \frac{\mathrm{Dose}_{\mathrm{test}} \cdot F_{\mathrm{tb}}}{100} \cdot \%F_{\mathrm{abs,pred}}(t) \quad ; \quad R_{\mathrm{in,pred}}[k] = \frac{\Delta A_{\mathrm{abs,pred}}[k]}{\Delta t} \quad ; \quad C_{\mathrm{pred}}[n] = \sum_{k=1}^{n} R_{\mathrm{in,pred}}[k]\, c_{\delta}\!\big((n-k)\Delta t\big)\, \Delta t$$
- **Tỷ số sàng lọc sơ bộ với đối chiếu:** $$\mathrm{Ratio}_{C_{\max}} = \frac{C_{\max,\mathrm{pred}}}{C_{\max,\mathrm{ref}}} \quad ; \quad \mathrm{Ratio}_{AUC} = \frac{AUC_{0-t,\mathrm{pred}}}{AUC_{0-t,\mathrm{ref}}}$$
""",
        "usage_guide": (
            "1. Chọn nguồn hồ sơ hòa tan tại 6.1: thanh trượt **Weibull** (cho sàng lọc *in silico*) hoặc **Bảng thực nghiệm** (`df_pred_diss`).\n"
            "2. Nhập `Dose_test` (mg) và chọn `Ref Formulation` để đối chiếu.\n"
            "3. Quan sát đồ thị $C_{\\mathrm{pred}}(t)$ so với $C_{\\mathrm{ref}}(t)$ và mở bảng **White-Box (`step_df`)** để kiểm tra từng bước $R_{\\mathrm{in}}$ và $C_{\\mathrm{pred}}$."
        ),
        "example": (
            "**Ví dụ minh họa (Dữ liệu mô phỏng Weibull):** Với `Dose = 100 mg`, công thức đối chiếu `Medium` cho $C_{\\mathrm{max,ref}} = 2.40\\,\\mathrm{mg/L}$, "
            "$AUC_{\\mathrm{ref}} = 28.5\\,\\mathrm{mg\\cdot h/L}$. Nếu thử nghiệm công thức mới làm chậm nhẹ pha đầu khiến $C_{\\mathrm{max,pred}} = 2.21\\,\\mathrm{mg/L}$ "
            "và $AUC_{\\mathrm{pred}} = 27.9\\,\\mathrm{mg\\cdot h/L}$, tỷ số sơ bộ là $0.921$ và $0.979$ — ứng viên rất triển vọng để chuyển sang Phân hệ 7."
        ),
    },
    {
        "id": "method_6_2_weibull_design_space",
        "title": "6.2. Tham số hóa Đường cong Hòa tan Weibull (α, β, Fmax, Tlag) trong Sàng lọc Công thức",
        "overview": (
            "**Mục đích:** Tạo ra các hồ sơ hòa tan liên tục, trơn và có ý nghĩa vật lý chỉ bằng 4 tham số điều khiển $(\\alpha, \\beta, F_{\\max}, T_{\\mathrm{lag}})$ "
            "để khám phá Không gian Thiết kế (Formulation Design Space) của tá dược kiểm soát giải phóng."
        ),
        "theory": (
            "- **Dạng tham số hóa chuẩn xác trong mã nguồn Tab 6:** Ứng dụng triển khai phương trình Weibull với tham số tỷ lệ $\\alpha$ nằm trực tiếp ở mẫu số "
            "(lưu ý phân biệt với dạng $\\left(\\frac{t - T_{lag}}{T_d}\\right)^\\beta$ có $T_d^\\beta = \\alpha$).\n"
            "- **Vai trò hình học từng tham số:**\n"
            "  - $\\beta$ (Hình dạng / Shape): $\\beta < 1$ tạo đường parabol giải phóng bùng nổ ban đầu (burst effect); $\\beta = 1$ tương đương bậc 1 thuần túy; "
            "$\\beta > 1$ tạo đường cong chữ S (sigmoidal) điển hình cho viên nén khung cốt trương nở.\n"
            "  - $\\alpha$ (Tỷ lệ / Scale): $\\alpha$ càng lớn, giải phóng càng chậm. Thời điểm đạt $63.2\\%$ của $F_{\\max}$ (khi $T_{\\mathrm{lag}}=0$) bằng $t_{63.2\\%} = \\alpha^{1/\\beta}$.\n"
            "  - $T_{\\mathrm{lag}}$: Thời gian trễ (h) trước khi giải phóng khởi phát (do lớp bao phim bảo vệ hoặc độ trễ thấm ướt).\n"
            "  - $F_{\\max}$: Mức phóng thích tiệm cận tối đa (%)."
        ),
        "equations": r"""
- **Phương trình Weibull chính xác trong `tabs/tab6_prediction_be.py`:** $$F_{\mathrm{diss}}(t) = 0 \;\;\text{khi } t \le T_{\mathrm{lag}} \quad ; \quad F_{\mathrm{diss}}(t) = F_{\max}\!\left[1 - \exp\!\left(-\frac{(t - T_{\mathrm{lag}})^{\beta}}{\alpha}\right)\right] \;\;\text{khi } t > T_{\mathrm{lag}}$$
- **Quy đổi mốc $t_{63.2\%}$ (thời gian đạt 63.2\% của $F_{\max}$):** $$t_{63.2\%} = T_{\mathrm{lag}} + \alpha^{1/\beta}$$
""",
        "usage_guide": (
            "1. Giữ cố định `β` theo cơ chế viên (ví dụ `1.2–1.6` cho khung cốt HPMC) và quét `α` để tìm dải tốc độ giải phóng giữ `Ratio_Cmax` quanh `1.00`.\n"
            "2. Tăng `Tlag` khi mô phỏng viên bao tan trong ruột (Delayed-Release) để thấy tác động lên thời gian đạt đỉnh $T_{\\max}$."
        ),
        "example": (
            "**Ví dụ tính toán kiểm chứng:** Cho $\\alpha = 10.0$, $\\beta = 1.5$, $F_{\\max} = 98\\%$, $T_{\\mathrm{lag}} = 0.5\\,\\mathrm{h}$. "
            "Tại $t = 4.5\\,\\mathrm{h}$: $t - T_{\\mathrm{lag}} = 4.0$, $(4.0)^{1.5} = 8.0$, $8.0 / 10.0 = 0.8$, "
            "$F_{\\mathrm{diss}}(4.5) = 98 \\times (1 - e^{-0.8}) = 98 \\times 0.5507 = 53.97\\%$."
        ),
    },
    {
        "id": "method_6_3_multiple_dose_superposition",
        "title": "6.3. Nguyên lý Chồng chất Đa liều & Đạt Trạng thái Ổn định (Multiple-Dose Superposition)",
        "overview": (
            "**Mục đích:** Ngoại suy từ đường cong đơn liều $C_{\\mathrm{single}}(t)$ sang chuỗi nồng độ huyết tương khi dùng thuốc lặp lại nhiều lần "
            "theo chu kỳ $\\tau$ (ví dụ 12 giờ hoặc 24 giờ/lần) với tùy chọn Liều nạp đầu tiên $D_{\\mathrm{load}}$."
        ),
        "theory": (
            "- **Nguyên lý Chồng chất (Principle of Superposition — Gibaldi & Perrier):** Trong một hệ dược động học tuyến tính và bất biến theo thời gian (LTI), "
            "nồng độ huyết tương tại thời điểm $t$ khi dùng nhiều liều bằng đúng tổng đại số nồng độ tồn dư của từng liều thành phần được tịnh tiến theo thời gian dùng liều $i\\tau$.\n"
            "- **Phần dư đuôi đơn liều:** Khi tổng thời gian đa liều vượt quá $t_{\\mathrm{end}}$ của lưới đơn liều, hàm `simulate_multiple_dose_superposition()` "
            "sử dụng tốc độ thải trừ pha cuối $k_{\\mathrm{tail}}$ từ UIR hoặc đuôi $C_{\\mathrm{single}}(t)$ để nối dài phần tồn dư theo hàm mũ.\n"
            "- **Động học Flip-Flop trong ER:** Với dạng phóng thích kéo dài, tốc độ giải phóng/hấp thu ($k_a$ hoặc tốc độ giải phóng) thường chậm hơn $k_{10}$ của UIR; "
            "do đó thời gian đạt trạng thái ổn định (~4–5 lần bán thải biểu kiến) bị chi phối bởi quá trình giải phóng chứ không chỉ bởi $t_{1/2}$ đường tiêm tĩnh mạch."
        ),
        "equations": r"""
- **Tổng chồng chất tuyến tính (với $D_0 = D_{\mathrm{load}}$ tại $i=0$ và $D_i = D_m$ tại $i \ge 1$):** $$C_{\mathrm{multi}}(t) = \sum_{i=0}^{N_{\mathrm{doses}}-1} D_i \cdot C_{\mathrm{norm}}(t - i\tau) \cdot u(t - i\tau) \qquad (D_0 = D_{\mathrm{load}};\; D_{i \ge 1} = D_m)$$
- **Đường cong chuẩn hóa đơn vị liều & chỉ số tích lũy lý thuyết tại Steady State:** $$C_{\mathrm{norm}}(t) = \frac{C_{\mathrm{pred}}(t)}{\mathrm{Dose}_{\mathrm{test}}} \quad ; \quad R_{\mathrm{ac}} = \frac{AUC_{\tau,\mathrm{ss}}}{AUC_{\tau,1}} = \frac{C_{\mathrm{avg,ss}} \cdot \tau}{AUC_{\tau,1}}$$
""",
        "usage_guide": (
            "1. Nhập `D_m` (ví dụ 100 mg), `tau` (ví dụ 12 h hoặc 24 h) và `N_doses` đủ lớn (ví dụ 7–10 liều) để quan sát rõ vùng bão hòa Steady State.\n"
            "2. Nếu chu kỳ đầu nồng độ thấp hơn `MEC`, thử tăng `D_load` (thường $1.2\\times - 2.0\\times D_m$) để kéo chu kỳ 1 lên vùng trị liệu tức thì."
        ),
        "example": (
            "**Ví dụ minh họa (LTI 24h vs 12h):** Một công thức ER liều duy trì `D_m = 100 mg` có thời gian phóng thích 16h và $t_{1/2}$ thải trừ hệ thống 6h. "
            "Nếu dùng `tau = 24 h`, phần dư ở cuối chu kỳ rất nhỏ ($R_{\\mathrm{ac}} \\approx 1.07$). Nếu chuyển sang `tau = 12 h`, "
            "nồng độ đáy tăng vọt làm $R_{\\mathrm{ac}} \\approx 1.55$ và biên độ dao động giảm rõ rệt."
        ),
    },
    {
        "id": "method_6_4_therapeutic_window_ptf",
        "title": "6.4. Phân tích Cửa sổ Trị liệu (MEC / MTC) & Biên độ Dao động Đỉnh–Đáy (%PTF)",
        "overview": (
            "**Mục đích:** Đánh giá chất lượng lâm sàng của công thức phóng thích kéo dài ở trạng thái ổn định thông qua chỉ số nồng độ trung bình `Cavg_last` "
            "và phần trăm dao động `Fluctuation_pct` (%PTF) so với ngưỡng hiệu lực tối thiểu `MEC` và độc tính `MTC`."
        ),
        "theory": (
            "- **Tiêu chuẩn thiết kế thuốc ER tối ưu:** Công thức phóng thích tức thời (IR) thường có đỉnh cao vượt $MTC$ (gây tác dụng phụ đỉnh liều) và đáy tụt dưới $MEC$ "
            "(mất hiệu quả cuối liều). Viên ER thiết kế tốt thu hẹp khoảng $(C_{\\max,\\mathrm{ss}} - C_{\\min,\\mathrm{ss}})$ để nằm trọn giữa $[MEC, MTC]$.\n"
            "- **Định nghĩa trong mã nguồn Tab 6:** Trên chu kỳ liều cuối cùng $[t_{N-1}, t_{N-1}+\\tau]$, `core/convolution.py` tính $AUC_{\\tau,\\mathrm{last}}$ bằng quy tắc hình thang, "
            "từ đó suy ra $C_{\\mathrm{avg,last}} = AUC_{\\tau,\\mathrm{last}}/\\tau$ và `Fluctuation_pct`."
        ),
        "equations": r"""
- **Nồng độ trung bình chu kỳ cuối (`Cavg_last`):** $$C_{\mathrm{avg,last}} = \frac{1}{\tau} \int_{(N-1)\tau}^{N\tau} C_{\mathrm{multi}}(t)\,dt$$
- **Phần trăm dao động Đỉnh–Đáy (%PTF — `Fluctuation_pct`):** $$\mathrm{\%PTF} = \frac{C_{\max,\mathrm{last}} - C_{\min,\mathrm{last}}}{C_{\mathrm{avg,last}}} \times 100\%$$
- **Điều kiện an toàn cửa sổ trị liệu (Steady State):** $$MEC \le C_{\min,\mathrm{last}} \le C_{\max,\mathrm{last}} \le MTC$$
""",
        "usage_guide": (
            "1. Nhập đúng `tab6_mec` và `tab6_mtc` (cùng đơn vị nồng độ PK của hệ thống).\n"
            "2. Kiểm tra trên đồ thị 6.2 xem đáy từ chu kỳ 1 trở đi có nằm trên đường `MEC` và đỉnh có nằm dưới đường `MTC` hay không.\n"
            "3. Nếu `%PTF` còn quá cao (> 100%), giảm tốc độ giải phóng ở 6.1 (tăng $\\alpha$) hoặc chia nhỏ khoảng dùng $\\tau$."
        ),
        "example": (
            "**Ví dụ tính toán:** Tại chu kỳ liều thứ 7 (`tau = 12 h`), đo được $C_{\\max,\\mathrm{last}} = 3.20\\,\\mathrm{mg/L}$, $C_{\\min,\\mathrm{last}} = 1.80\\,\\mathrm{mg/L}$, "
            "$AUC_{\\tau,\\mathrm{last}} = 30.0\\,\\mathrm{mg\\cdot h/L}$. Khi đó $C_{\\mathrm{avg,last}} = 30.0 / 12 = 2.50\\,\\mathrm{mg/L}$ và "
            "$\\%PTF = (3.20 - 1.80)/2.50 \\times 100\\% = 56.0\\%$. Với $MEC = 1.50\\,\\mathrm{mg/L}$ và $MTC = 4.00\\,\\mathrm{mg/L}$, phác đồ đạt an toàn trị liệu hoàn hảo."
        ),
    },
    {
        "id": "method_6_5_safe_space_limits",
        "title": "6.5. Thiết lập Biên Tiêu chuẩn Kiểm nghiệm Hòa tan (Safe Space / Dissolution Specifications)",
        "overview": (
            "**Mục đích:** Xác định 'hành lang giải phóng' (`Lower Limit` – `Upper Limit`) xung quanh lô đạt chuẩn sinh học (Bio-batch / Target) "
            "sao cho mọi lô thương mại hoặc lô sau thay đổi SUPAC-MR nằm trong biên này đều đảm bảo chênh lệch PK dự đoán trong chuẩn cho phép của FDA."
        ),
        "theory": (
            "- **Quy tắc 20% của FDA (1997 IVIVC Guidance):** Với công thức giải phóng kéo dài đã có IVIVC Level A được thẩm định, "
            "biên giới hạn hòa tan trên (`Upper`) và dưới (`Lower`) thường đặt tối đa cách nhau $\\pm 10\\%$ quanh giá trị trung bình ($\\le 20\\%$ tổng độ rộng) "
            "HOẶC rộng hơn nếu dùng IVIVC tích chập chứng minh được sự khác biệt về $C_{\\max}$ dự đoán và $AUC$ dự đoán giữa hai đường biên `Upper` và `Lower` "
            "cùng không vượt quá **20%** so với giá trị `Target` (một số trường hợp đối chiếu trực tiếp hai cận tương ứng $\\le 20\\%$).\n"
            "- **Triển khai chính xác trong `evaluate_dissolution_spec_limits()`:** Hệ thống chạy tích chập tiến 3 lần riêng biệt cho `Target`, `Lower` và `Upper` "
            "trên cùng UIR và mô hình Level A đã khóa, rồi tính phần trăm chênh lệch chuẩn hóa theo `Target`."
        ),
        "equations": r"""
- **Chênh lệch $C_{\max}$ & $AUC$ giữa Biên Trên (`Upper`) và Biên Dưới (`Lower`):** $$\mathrm{Diff}_{C_{\max}}(\%) = \frac{\left| C_{\max,\mathrm{Upper}} - C_{\max,\mathrm{Lower}} \right|}{C_{\max,\mathrm{Target}}} \times 100\% \quad ; \quad \mathrm{Diff}_{AUC}(\%) = \frac{\left| AUC_{\mathrm{Upper}} - AUC_{\mathrm{Lower}} \right|}{AUC_{\mathrm{Target}}} \times 100\%$$
- **Điều kiện Đạt chuẩn Biên FDA (`fda_pass`):** $$\mathrm{fda\_pass} = \Big( \mathrm{Diff}_{C_{\max}} \le 20\% \Big) \;\land\; \Big( \mathrm{Diff}_{AUC} \le 20\% \Big) \;\land\; \mathrm{validated} \;\land\; \mathrm{evaluable}$$
""",
        "usage_guide": (
            "1. Chọn biên đối xứng gợi ý `tab6_spec_delta_pct` (bắt đầu từ `10%`) để điền nhanh bảng `df_spec_limits`.\n"
            "2. Quan sát 3 thẻ KPI ở 6.3 (`Diff Cmax`, `Diff AUC`, `Trạng thái Safe Space`) và điều chỉnh từng mốc thời gian trong bảng nếu cần mở rộng hoặc siết chặt cục bộ.\n"
            "3. Nếu `Diff Cmax` vượt 20% dù `Diff AUC` đạt, nguyên nhân thường là biên hòa tan mở quá rộng tại pha hấp thu sớm (1–3 giờ đầu)."
        ),
        "example": (
            "**Ví dụ kiểm chứng (Dữ liệu minh họa SUPAC):** Biến thiên quy trình khiến biên hòa tan mở $\\pm 12\\%$ ở mọi thời điểm; tích chập thu được "
            "$C_{\\max,\\mathrm{Target}} = 2.50$, $C_{\\max,\\mathrm{Upper}} = 2.74$, $C_{\\max,\\mathrm{Lower}} = 2.28\\,\\mathrm{mg/L}$ $\\Rightarrow "
            "\\mathrm{Diff}_{C_{\\max}} = |2.74 - 2.28|/2.50 \\times 100\\% = 18.4\\% \\le 20\\%$. Với $AUC$, $\\mathrm{Diff}_{AUC} = 14.2\\% \\le 20\\%$. "
            "Nếu đã đạt `validated` và `evaluable`, dải $\\pm 12\\%$ được công nhận làm **Safe Space (CRDS)**."
        ),
    },
    {
        "id": "method_6_6_domain_gating",
        "title": "6.6. Hệ thống Cổng Bảo vệ Miền Hiệu lực (`validated` & `evaluable`) và Cảnh báo Ngoại suy",
        "overview": (
            "**Mục đích:** Ngăn chặn hai sai lầm nghiêm trọng nhất khi ứng dụng IVIVC thực tế: (1) dùng mô hình chưa đạt thẩm định nội để xin miễn thử BE, "
            "và (2) ngoại suy biên tiêu chuẩn hòa tan vượt ra ngoài vùng dữ liệu hòa tan đã dùng để huấn luyện mô hình tại Phân hệ 4."
        ),
        "theory": (
            "- **Cổng 1 — `validated` (Từ Phân hệ 5):** Kiểm tra `validation_internal_stage.get('overall_pass') == True` (tức Mean `|%PE| <= 10%` và Cá biệt `<= 15%`). "
            "Nếu mô hình nội bộ dự đoán còn sai lệch trên chính tập huấn luyện thì mọi con số dự đoán biên Safe Space ở 6.3 không có hiệu lực pháp lý.\n"
            "- **Cổng 2 — `evaluable` (Từ dải `calibration_range` Phân hệ 4):** Đối chiếu đường `Upper` và `Lower` với đường bao cực tiểu–cực đại của các công thức "
            "huấn luyện (Slow–Medium–Fast) đã lưu trong `locked_ivivc_model['calibration_range']`. Nếu tại một mốc thời gian, biên vượt quá tốc độ của công thức Fast nhất "
            "hoặc chậm hơn công thức Slow nhất, độ tin cậy của ánh xạ Level A tại vùng đó giảm mạnh.\n"
            "- **Lưu ý thực nghiệm:** Trong Mục 6.1 & 6.3, vùng ngoài miền hiệu chuẩn được đánh dấu cảnh báo để chuyên gia nhận biết biên giới nội suy vs ngoại suy."
        ),
        "equations": r"""
- **Điều kiện nằm trong miền hiệu chuẩn từng mốc thời gian ($t \in \mathcal{T}_{\mathrm{cal}}$):** $$\mathrm{cal\_min}(t) \le \mathrm{Lower}(t) \le \mathrm{Target}(t) \le \mathrm{Upper}(t) \le \mathrm{cal\_max}(t)$$
- **Logic Cổng Phán quyết Safe Space 3 lớp:** $$\mathrm{Safe\_Space\_Certified} = \big(\mathrm{Internal\_\%PE\_Pass}\big) \;\land\; \big(\mathrm{In\_Calibration\_Domain}\big) \;\land\; \big(\mathrm{Diff}_{C_{\max},AUC} \le 20\%\big)$$
""",
        "usage_guide": (
            "1. Trước khi xuất báo cáo Safe Space ở 6.3, kiểm tra cả hai huy hiệu `validated` và `evaluable` phải đều xanh/đạt.\n"
            "2. Nếu `evaluable` báo cảnh báo ngoại suy ở mốc 1h do `Upper` quá nhanh so với công thức Fast nhất, hãy thu hẹp `Upper(1h)` xuống trong dải huấn luyện hoặc bổ sung công thức Fast hơn ở Phân hệ 3–4."
        ),
        "example": (
            "**Ví dụ tình huống:** Tập huấn luyện chỉ có Slow (hòa tan 18% tại 2h) và Fast (62% tại 2h). Nếu người dùng đặt biên `Lower(2h) = 10%` "
            "hoặc `Upper(2h) = 78%`, hệ thống sẽ cảnh báo vượt ngoài `calibration_range` (`[18%, 62%]`), nhắc nhở không được tự ý mở rộng biên vượt khung thực nghiệm đã thẩm định."
        ),
    },
]


# ==============================================================================
# 3. BẢNG THUẬT NGỮ CHUYÊN NGÀNH SONG NGỮ (28 THUẬT NGỮ, 6 NHÓM)
# ==============================================================================

TAB6_GLOSSARY_CATEGORIES: List[str] = [
    "1. Dự đoán Đơn liều & Tham số Weibull",
    "2. Nguyên lý Chồng chất & Đa liều",
    "3. Cửa sổ Trị liệu & An toàn Lâm sàng",
    "4. Biên Tiêu chuẩn Hòa tan & Safe Space",
    "5. Cổng Thẩm định & Miền Hiệu lực",
    "6. Ứng dụng Pháp quy & SUPAC-MR",
]

TAB6_GLOSSARY_ENTRIES: List[Dict[str, str]] = [
    # Nhóm 1
    {
        "term_vi": "Tích chập Tiến (Forward Convolution Prediction)",
        "term_en": "Forward Convolution Prediction",
        "abbr": "Forward Conv.",
        "category": "1. Dự đoán Đơn liều & Tham số Weibull",
        "definition": "Quá trình tính toán dự đoán đường cong nồng độ huyết tương C(t) từ hồ sơ hòa tan in vitro bằng cách kết hợp ánh xạ Levy/Level A với hàm đáp ứng xung đơn vị UIR.",
        "role_in_tab6": "Thuật toán cốt lõi trong `predict_plasma_from_dissolution()` vận hành cả Mục 6.1 và 6.3.",
        "formula_unit": "C_pred(t) [mg/L]",
        "example": "Từ đường cong hòa tan Weibull mới, dự đoán C_pred(t) mà chưa cần thử nghiệm trên người.",
        "related_topics": "Mục 6.1; Phân hệ 5",
    },
    {
        "term_vi": "Hàm Hòa tan Weibull",
        "term_en": "Weibull Dissolution Function",
        "abbr": "Weibull",
        "category": "1. Dự đoán Đơn liều & Tham số Weibull",
        "definition": "Mô hình toán học linh hoạt mô tả phần trăm thuốc giải phóng theo thời gian dựa trên 4 tham số alpha, beta, Fmax và Tlag.",
        "role_in_tab6": "Công cụ mô phỏng in silico trong Mục 6.1 giúp quét nhanh hình thái giải phóng ứng viên.",
        "formula_unit": "Fmax·[1 - exp(-(t - Tlag)^β / α)] (%)",
        "example": "β > 1 tạo đường cong sigmoidal có pha khởi đầu chậm và tăng tốc giữa chu kỳ.",
        "related_topics": "Tham số α, β, Fmax, Tlag",
    },
    {
        "term_vi": "Tham số Tỷ lệ Weibull (α)",
        "term_en": "Weibull Scale Parameter (alpha)",
        "abbr": "α (alpha)",
        "category": "1. Dự đoán Đơn liều & Tham số Weibull",
        "definition": "Tham số điều khiển thang thời gian của hàm Weibull trong Tab 6 (nằm ở mẫu số của số mũ); α càng lớn, tốc độ giải phóng càng chậm.",
        "role_in_tab6": "Thanh trượt `tab6_weibull_alpha` tại Mục 6.1 (chú ý phân biệt với Td = α^(1/β)).",
        "formula_unit": "h^β",
        "example": "Khi β=1, α chính là hằng số thời gian t_63.2% (thời gian đạt 63.2% của Fmax).",
        "related_topics": "Tham số hình dạng β",
    },
    {
        "term_vi": "Tham số Hình dạng Weibull (β)",
        "term_en": "Weibull Shape Parameter (beta)",
        "abbr": "β (beta)",
        "category": "1. Dự đoán Đơn liều & Tham số Weibull",
        "definition": "Tham số xác định độ dốc và hình thái cong của hồ sơ giải phóng thuốc (bùng nổ pha đầu khi β < 1, bậc một khi β = 1, chữ S khi β > 1).",
        "role_in_tab6": "Thanh trượt `tab6_weibull_beta` ảnh hưởng mạnh tới Cmax_pred và Tmax_pred.",
        "formula_unit": "Vô thứ nguyên",
        "example": "Viên phóng thích kéo dài HPMC thường có β từ 1.1 đến 1.8.",
        "related_topics": "Weibull; Burst Effect",
    },
    {
        "term_vi": "Thời gian Trễ Giải phóng (Tlag)",
        "term_en": "Dissolution Lag Time",
        "abbr": "Tlag",
        "category": "1. Dự đoán Đơn liều & Tham số Weibull",
        "definition": "Khoảng thời gian từ lúc viên thuốc tiếp xúc môi trường thử đến khi quá trình hòa tan bắt đầu diễn ra (F_diss > 0).",
        "role_in_tab6": "Thanh trượt `tab6_weibull_tlag` giúp mô phỏng viên bao phim hoặc viên bao tan trong ruột.",
        "formula_unit": "Giờ (h)",
        "example": "Tlag = 1.5 h làm toàn bộ đường cong C_pred(t) tịnh tiến trễ 1.5 giờ.",
        "related_topics": "Tmax; Delayed Release",
    },
    {
        "term_vi": "Mức Giải phóng Tối đa Tiệm cận (Fmax)",
        "term_en": "Asymptotic Maximum Dissolution Extent",
        "abbr": "Fmax",
        "category": "1. Dự đoán Đơn liều & Tham số Weibull",
        "definition": "Phần trăm hoạt chất cực đại có thể giải phóng ra môi trường hòa tan khi thời gian tiến ra vô cùng.",
        "role_in_tab6": "Thanh trượt `tab6_weibull_fmax` (0–100%) quy định trần sinh khả dụng hòa tan.",
        "formula_unit": "% (0–100)",
        "example": "Nếu tá dược giữ lại 10% hoạt chất không tan hết, đặt Fmax = 90%.",
        "related_topics": "AUC; Độ hòa tan hoàn toàn",
    },
    {
        "term_vi": "Tỷ số So sánh Dự đoán vs Đối chiếu",
        "term_en": "Predicted-to-Reference PK Ratio",
        "abbr": "Ratio (Cmax, AUC)",
        "category": "1. Dự đoán Đơn liều & Tham số Weibull",
        "definition": "Tỷ số giữa thông số PK đơn liều dự đoán của công thức thử và giá trị thực tế/dự đoán của công thức đối chiếu được chọn.",
        "role_in_tab6": "Hiển thị tại thẻ KPI của Mục 6.1 để đánh giá nhanh mức tương đồng sơ bộ quanh 1.00 (tham khảo 0.80–1.25).",
        "formula_unit": "Tỷ số vô thứ nguyên",
        "example": "Ratio Cmax = 1.03, Ratio AUC = 0.98 cho thấy ứng viên rất gần với thuốc đối chứng.",
        "related_topics": "Mục 6.1; Phân hệ 7 GMR",
    },
    # Nhóm 2
    {
        "term_vi": "Nguyên lý Chồng chất (Superposition)",
        "term_en": "Principle of Superposition",
        "abbr": "Superposition",
        "category": "2. Nguyên lý Chồng chất & Đa liều",
        "definition": "Nguyên lý khẳng định đáp ứng nồng độ huyết tương của một chuỗi liều liên tiếp bằng tổng các đường cong nồng độ đơn liều thành phần dịch chuyển theo thời gian.",
        "role_in_tab6": "Cơ sở toán học duy nhất của hàm `simulate_multiple_dose_superposition()` tại Mục 6.2.",
        "formula_unit": "mg/L",
        "example": "Nồng độ ở giờ thứ 25 là tổng phần thuốc còn sót của liều 0h, 12h và phần mới hấp thu của liều 24h.",
        "related_topics": "Động học tuyến tính LTI",
    },
    {
        "term_vi": "Trạng thái Ổn định (Steady State)",
        "term_en": "Steady State",
        "abbr": "SS",
        "category": "2. Nguyên lý Chồng chất & Đa liều",
        "definition": "Trạng thái cân bằng động trong phác đồ đa liều khi lượng thuốc hấp thu vào cơ thể trong một chu kỳ τ bằng đúng lượng thuốc thải trừ trong chu kỳ đó.",
        "role_in_tab6": "Đánh giá trên đồ thị 6.2 ở các chu kỳ cuối (nhận diện khi đỉnh và đáy hai liều liên tiếp trùng nhau).",
        "formula_unit": "Đạt sau ~4–5 t1/2 biểu kiến",
        "example": "Tại SS, Cmax_last và Cmin_last lặp lại không đổi giữa các ngày điều trị.",
        "related_topics": "Rac; Cavg,ss",
    },
    {
        "term_vi": "Khoảng Cách Đưa Liều (τ)",
        "term_en": "Dosing Interval",
        "abbr": "τ (tau)",
        "category": "2. Nguyên lý Chồng chất & Đa liều",
        "definition": "Khoảng thời gian cố định giữa hai lần uống thuốc liên tiếp trong phác đồ đa liều (ví dụ 8h, 12h hoặc 24h).",
        "role_in_tab6": "Ô nhập `tab6_md_tau` điều khiển nhịp chồng chất và mẫu số tính `Cavg_last = AUC_tau / τ`.",
        "formula_unit": "Giờ (h)",
        "example": "Công thức uống 2 lần/ngày có τ = 12 h; 1 lần/ngày có τ = 24 h.",
        "related_topics": "Cavg_last; Rac",
    },
    {
        "term_vi": "Liều Duy trì (D_m) & Liều Nạp (D_load)",
        "term_en": "Maintenance Dose & Loading Dose",
        "abbr": "D_m / D_load",
        "category": "2. Nguyên lý Chồng chất & Đa liều",
        "definition": "D_m là liều lặp lại định kỳ để duy trì nồng độ ở trạng thái ổn định; D_load là liều đầu tiên (thường lớn hơn D_m) nhằm đưa nồng độ vào cửa sổ trị liệu ngay lập tức.",
        "role_in_tab6": "Điều khiển bởi `tab6_md_maint_dose` và `tab6_md_load_dose` ở đầu Mục 6.2.",
        "formula_unit": "mg",
        "example": "D_load = 200 mg ở t=0, sau đó duy trì D_m = 100 mg mỗi 12 giờ.",
        "related_topics": "Tích lũy thuốc; MEC",
    },
    {
        "term_vi": "Chỉ số Tích lũy Thuốc (Rac)",
        "term_en": "Accumulation Index / Ratio",
        "abbr": "Rac",
        "category": "2. Nguyên lý Chồng chất & Đa liều",
        "definition": "Tỷ lệ cho biết mức độ nồng độ huyết tương ở trạng thái ổn định tăng lên bao nhiêu lần so với sau khi dùng liều đầu tiên duy nhất.",
        "role_in_tab6": "Giúp đánh giá nguy cơ tích lũy độc tính khi rút ngắn khoảng cách liều τ cho công thức ER có t1/2 dài.",
        "formula_unit": "AUC_τ,ss / AUC_τ,1 (Vô thứ nguyên)",
        "example": "Rac = 1.8 nghĩa là nồng độ trung bình ở trạng thái ổn định cao gấp 1.8 lần chu kỳ đầu tiên.",
        "related_topics": "τ; Động học Flip-Flop",
    },
    {
        "term_vi": "Động học Flip-Flop",
        "term_en": "Flip-Flop Pharmacokinetics",
        "abbr": "Flip-Flop",
        "category": "2. Nguyên lý Chồng chất & Đa liều",
        "definition": "Hiện tượng thường gặp ở chế phẩm ER khi tốc độ giải phóng/hấp thu chậm hơn tốc độ thải trừ hệ thống, làm độ dốc pha cuối đường cong huyết tương bị chi phối bởi tốc độ giải phóng.",
        "role_in_tab6": "Giải thích tại sao viên ER cần nhiều liều hơn dự kiến theo t1/2 IV để đạt trạng thái ổn định ở Mục 6.2.",
        "formula_unit": "k_release < k_10",
        "example": "Thuốc IV có t1/2 = 2h nhưng viên ER 24h vẫn tiếp tục giải phóng đến giờ thứ 20.",
        "related_topics": "Steady State; IVIVC ER",
    },
    # Nhóm 3
    {
        "term_vi": "Nồng độ Hiệu quả Tối thiểu (MEC)",
        "term_en": "Minimum Effective Concentration",
        "abbr": "MEC",
        "category": "3. Cửa sổ Trị liệu & An toàn Lâm sàng",
        "definition": "Ngưỡng nồng độ thuốc thấp nhất trong huyết tương cần thiết để tạo ra đáp ứng điều trị có ý nghĩa lâm sàng.",
        "role_in_tab6": "Đường giới hạn dưới (`tab6_mec`) hiển thị trên đồ thị Mục 6.2 để kiểm tra nồng độ đáy `Cmin,ss`.",
        "formula_unit": "mg/L",
        "example": "Nếu Cmin,ss < MEC trước giờ uống kế tiếp, bệnh nhân có nguy cơ tái phát triệu chứng cuối liều.",
        "related_topics": "MTC; Thời gian trên MEC",
    },
    {
        "term_vi": "Nồng độ Độc Tối thiểu (MTC)",
        "term_en": "Minimum Toxic Concentration",
        "abbr": "MTC",
        "category": "3. Cửa sổ Trị liệu & An toàn Lâm sàng",
        "definition": "Ngưỡng nồng độ huyết tương cao nhất mà khi vượt qua, tỷ lệ gặp tác dụng không mong muốn hoặc độc tính tăng đáng kể.",
        "role_in_tab6": "Đường giới hạn trên (`tab6_mtc`) trên đồ thị 6.2 giúp phát hiện đỉnh liều không an toàn (`Cmax > MTC`).",
        "formula_unit": "mg/L",
        "example": "Thuốc có MTC = 5 mg/L, nếu dùng liều nạp quá lớn khiến Cmax_1 = 5.8 mg/L sẽ vượt trần an toàn.",
        "related_topics": "MEC; Cửa sổ Trị liệu",
    },
    {
        "term_vi": "Cửa sổ Trị liệu (Therapeutic Window)",
        "term_en": "Therapeutic Window",
        "abbr": "MEC – MTC",
        "category": "3. Cửa sổ Trị liệu & An toàn Lâm sàng",
        "definition": "Khoảng nồng độ huyết tương nằm giữa MEC và MTC nơi thuốc đạt hiệu quả lâm sàng tối ưu với độc tính chấp nhận được.",
        "role_in_tab6": "Mục tiêu thiết kế kết hợp giữa tối ưu hòa tan 6.1 và chỉnh phác đồ đa liều 6.2.",
        "formula_unit": "Khoảng [MEC, MTC]",
        "example": "Công thức NTI có cửa sổ trị liệu rất hẹp (tỷ lệ MTC/MEC < 2), đòi hỏi %PTF cực nhỏ.",
        "related_topics": "Fluctuation %PTF",
    },
    {
        "term_vi": "Nồng độ Trung bình Chu kỳ Cuối (Cavg_last)",
        "term_en": "Average Plasma Concentration at Last Interval",
        "abbr": "Cavg_last",
        "category": "3. Cửa sổ Trị liệu & An toàn Lâm sàng",
        "definition": "Nồng độ trung bình tích phân trên toàn bộ khoảng cách liều cuối cùng τ, được tính bằng tỷ số AUC_τ,last / τ.",
        "role_in_tab6": "Thẻ chỉ số đầu ra chính của Mục 6.2 (`Cavg_last`), dùng làm mẫu số chuẩn hóa khi tính dao động `%PTF`.",
        "formula_unit": "mg/L",
        "example": "Cùng tổng liều ngày 200 mg, phác đồ 100 mg mỗi 12h và 200 mg mỗi 24h cho cùng Cavg,ss nhưng khác biệt %PTF.",
        "related_topics": "Fluctuation_pct",
    },
    {
        "term_vi": "Phần trăm Dao động Đỉnh–Đáy (%PTF / Fluctuation)",
        "term_en": "Peak-Trough Fluctuation Percentage",
        "abbr": "%PTF / Fluctuation_pct",
        "category": "3. Cửa sổ Trị liệu & An toàn Lâm sàng",
        "definition": "Thước đo biên độ dao động nồng độ giữa đỉnh và đáy trong một chu kỳ liều ở trạng thái ổn định chuẩn hóa theo Cavg_last.",
        "role_in_tab6": "Thẻ chỉ số `Fluctuation_pct` ở Mục 6.2: `%PTF = 100 * (Cmax,last - Cmin,last) / Cavg_last`.",
        "formula_unit": "Phần trăm (%)",
        "example": "Một công thức ER tốt thường có %PTF thấp hơn nhiều so với viên phóng thích tức thời IR.",
        "related_topics": "Cavg_last; Cửa sổ Trị liệu",
    },
    # Nhóm 4
    {
        "term_vi": "Không gian An toàn Hòa tan (Safe Space)",
        "term_en": "Dissolution Safe Space",
        "abbr": "Safe Space",
        "category": "4. Biên Tiêu chuẩn Hòa tan & Safe Space",
        "definition": "Miền giới hạn trên–dưới của hồ sơ hòa tan trong đó mọi lô sản xuất đều được đảm bảo tương đương lâm sàng/PK với lô chuẩn sinh học.",
        "role_in_tab6": "Đích cuối cùng của Mục 6.3 nhằm đề xuất biên QC khoa học dựa trên IVIVC.",
        "formula_unit": "Miền [Lower(t), Upper(t)] (%)",
        "example": "Mọi lô hòa tan lọt giữa hai đường biên đỏ/xanh ở Mục 6.3 có Diff PK <= 20%.",
        "related_topics": "CRDS; FDA Quy tắc 20%",
    },
    {
        "term_vi": "Tiêu chuẩn Hòa tan Gắn với Lâm sàng (CRDS)",
        "term_en": "Clinically Relevant Dissolution Specifications",
        "abbr": "CRDS",
        "category": "4. Biên Tiêu chuẩn Hòa tan & Safe Space",
        "definition": "Tiêu chuẩn kiểm nghiệm hòa tan được thiết lập dựa trên mô hình liên kết tác động của biến thiên hòa tan lên phơi nhiễm thuốc in vivo (Cmax, AUC).",
        "role_in_tab6": "Thay vì đặt biên ±10% cơ học, Mục 6.3 cho phép tinh chỉnh biên từng mốc thời gian dựa trên tỷ lệ Diff Cmax & Diff AUC.",
        "formula_unit": "Bảng `df_spec_limits`",
        "example": "Có thể siết ±7% ở mốc 2h nhạy với Cmax và mở ±15% ở mốc 8h để giảm phế phẩm không cần thiết.",
        "related_topics": "Safe Space; SUPAC-MR",
    },
    {
        "term_vi": "Chênh lệch Tối đa PK Giữa Hai Biên (Diff Cmax / Diff AUC)",
        "term_en": "Predicted PK Spread Between Upper and Lower Spec Limits",
        "abbr": "diff_Cmax_pct / diff_AUC_pct",
        "category": "4. Biên Tiêu chuẩn Hòa tan & Safe Space",
        "definition": "Phần trăm sai khác tuyệt đối giữa đường dự đoán cận trên (`Upper`) và đường dự đoán cận dưới (`Lower`) chia cho thông số của đường `Target`.",
        "role_in_tab6": "Chỉ số phán quyết `fda_pass` ở Mục 6.3: cả hai chỉ số bắt buộc phải `<= 20.0%`.",
        "formula_unit": "100 * |Upper - Lower| / Target (%)",
        "example": "Nếu Diff_Cmax = 16.5% và Diff_AUC = 12.1%, biên hòa tan đạt tiêu chuẩn FDA.",
        "related_topics": "fda_pass; Quy tắc 20%",
    },
    {
        "term_vi": "Biên Giới hạn Trên / Dưới (Upper & Lower Spec Limits)",
        "term_en": "Upper and Lower Dissolution Specification Limits",
        "abbr": "USL / LSL",
        "category": "4. Biên Tiêu chuẩn Hòa tan & Safe Space",
        "definition": "Hai đường bao hòa tan nhanh nhất cho phép (`Upper`) và chậm nhất cho phép (`Lower`) xung quanh hồ sơ mục tiêu `Target` tại các mốc lấy mẫu.",
        "role_in_tab6": "Hai cột có thể chỉnh sửa trực tiếp trong bảng `df_spec_limits` ở Mục 6.3.",
        "formula_unit": "Phần trăm (%) theo mốc giờ",
        "example": "Tại t = 4h: Target 55%, Lower 45%, Upper 65%.",
        "related_topics": "tab6_spec_delta_pct; Safe Space",
    },
    {
        "term_vi": "Biên Dung sai Đối xứng Ban đầu (±Δ%)",
        "term_en": "Symmetric Specification Half-Width (±Delta%)",
        "abbr": "±Δ%",
        "category": "4. Biên Tiêu chuẩn Hòa tan & Safe Space",
        "definition": "Khoảng cộng/trừ đồng đều quanh đường Target dùng để sinh nhanh bộ giới hạn Upper = min(100, Target + Δ) và Lower = max(0, Target - Δ).",
        "role_in_tab6": "Điều khiển bởi `tab6_spec_delta_pct` giúp thử nghiệm nhanh các độ rộng biên khác nhau.",
        "formula_unit": "Điểm phần trăm (%)",
        "example": "Đặt Δ = 10% tương ứng độ rộng dải hòa tan tổng cộng 20 điểm phần trăm.",
        "related_topics": "USL / LSL",
    },
    # Nhóm 5
    {
        "term_vi": "Cổng Chứng nhận Thẩm định (`validated`)",
        "term_en": "Internal Validation Gate Flag",
        "abbr": "validated",
        "category": "5. Cổng Thẩm định & Miền Hiệu lực",
        "definition": "Biến logic kiểm tra xem mô hình IVIVC hiện hành có vượt qua toàn bộ tiêu chí %PE nội kiểm của FDA tại Phân hệ 5 hay không.",
        "role_in_tab6": "Là điều kiện cần đầu tiên để hệ thống Mục 6.3 gắn nhãn Safe Space hợp lệ.",
        "formula_unit": "Boolean (True / False)",
        "example": "validated = False nếu Mean |%PE| Cmax nội bộ là 12.4% (> 10%).",
        "related_topics": "Phân hệ 5; fda_pass",
    },
    {
        "term_vi": "Cổng Nằm trong Miền Hiệu chuẩn (`evaluable`)",
        "term_en": "Calibration Domain Evaluability Flag",
        "abbr": "evaluable",
        "category": "5. Cổng Thẩm định & Miền Hiệu lực",
        "definition": "Biến logic kiểm tra xem các biên `Lower` và `Upper` có nằm gọn trong vùng hòa tan đã được hiệu chuẩn ở Phân hệ 4 hay đang ngoại suy.",
        "role_in_tab6": "Bảo vệ chống sử dụng phương trình Levy/Level A ở tốc độ cực đoan chưa từng thực nghiệm.",
        "formula_unit": "Boolean (True / False)",
        "example": "Nếu Upper nhanh hơn công thức Fast nhất 15%, `evaluable` cảnh báo vượt vùng tin cậy.",
        "related_topics": "calibration_range; Ngoại suy",
    },
    {
        "term_vi": "Miền Hiệu chuẩn IVIVC (`calibration_range`)",
        "term_en": "IVIVC Calibration Domain Envelope",
        "abbr": "cal_range",
        "category": "5. Cổng Thẩm định & Miền Hiệu lực",
        "definition": "Vùng bao bọc bởi công thức giải phóng chậm nhất (Slow) và nhanh nhất (Fast) đã dùng để dựng đường hồi quy Level A tại Phân hệ 4.",
        "role_in_tab6": "Lưu trong `locked_ivivc_model` để Phân hệ 6 đối chiếu giới hạn nội suy an toàn.",
        "formula_unit": "[Min, Max] theo từng thời điểm (%)",
        "example": "Thiết kế tập Slow/Medium/Fast càng trải rộng thì Safe Space khả thi ở Phân hệ 6 càng rộng.",
        "related_topics": "evaluable; Nội suy",
    },
    # Nhóm 6
    {
        "term_vi": "Thay đổi Sau Cấp phép SUPAC-MR",
        "term_en": "Scale-Up and Postapproval Changes — Modified Release",
        "abbr": "SUPAC-MR",
        "category": "6. Ứng dụng Pháp quy & SUPAC-MR",
        "definition": "Hướng dẫn của US FDA quy định các mức thay đổi công thức, thiết bị, quy mô lô sau khi thuốc giải phóng kéo dài đã được cấp số đăng ký.",
        "role_in_tab6": "Là bối cảnh ứng dụng thực tiễn chính của Mục 6.1 và 6.3 để xin miễn thử BE (biowaiver) cho thay đổi mức 2/3 khi nằm trong Safe Space.",
        "formula_unit": "Quy định FDA 1997",
        "example": "Thay đổi tỷ lệ tá dược tạo màng nhưng hồ sơ hòa tan vẫn lọt vào Safe Space 6.3 -> đủ cơ sở khoa học miễn thử in vivo mới.",
        "related_topics": "Safe Space; fda_pass",
    },
    {
        "term_vi": "Sàng lọc Công thức In Silico",
        "term_en": "In Silico Formulation Screening",
        "abbr": "In Silico Screen",
        "category": "6. Ứng dụng Pháp quy & SUPAC-MR",
        "definition": "Quá trình giả lập trên máy tính tác động của biến đổi thông số bào chế (thông qua các tham số hòa tan Weibull) lên đặc tính PK lâm sàng trước khi dập viên thử nghiệm.",
        "role_in_tab6": "Tận dụng tổ hợp Mục 6.1 (Weibull) + 6.2 (Đa liều MEC/MTC) nhằm tiết kiệm chi phí nghiên cứu pha đầu.",
        "formula_unit": "Mô phỏng tất định",
        "example": "Xác định dải mục tiêu α từ 8 đến 14 giờ giúp giữ %PTF < 60% trước khi làm thử nghiệm thực tế.",
        "related_topics": "Weibull; Design Space",
    },
]


# ==============================================================================
# 4. 8 CHỦ ĐỀ TỰ HỌC CÓ TRÌNH TỰ (3 CẤP ĐỘ + BÀI KIỂM TRA)
# ==============================================================================

TAB6_SELF_LEARNING_TOPICS: List[Dict[str, Any]] = [
    {
        "id": "SL6_B1",
        "level": "1. Cơ bản (Basic)",
        "title": "SL6-B1: Kiến trúc 3 Tầng Dự đoán Lâm sàng của Phân hệ 6 (Đơn liều → Đa liều → Safe Space)",
        "objectives": [
            "Phân biệt được mục đích phân tích và câu hỏi lâm sàng – sản xuất của 3 chức năng con trong Phân hệ 6 (6.1 Đơn liều, 6.2 Đa liều và 6.3 Safe Space).",
            "So sánh được bản chất dự đoán tất định trên hàm UIR khóa tại Phân hệ 6 với mô phỏng quần thể ngẫu nhiên xét BSV/WSV tại Phân hệ 7.",
            "Thực hiện được thao tác điều chỉnh hồ sơ hòa tan ở Mục 6.1 để quan sát sự cập nhật liên thông sang nồng độ đa liều `Cavg_last` và `%PTF` ở Mục 6.2.",
        ],
        "prerequisites": ["Hoàn thành khóa UIR (Tab 1) và IVIVC Level A (Tab 4)"],
        "theory": (
            "Sau khi kiểm định mô hình ở Phân hệ 5, Phân hệ 6 khai thác giá trị ứng dụng của IVIVC theo ba lớp tiến dần ra thực tế sản xuất:\n"
            "1. **6.1 (Đơn liều):** Trả lời câu hỏi *'Nếu tôi thay đổi tá dược làm hồ sơ hòa tan đổi thành X%, đường cong nồng độ máu một liều sẽ ra sao?'*\n"
            "2. **6.2 (Đa liều):** Trả lời câu hỏi *'Khi bệnh nhân uống thuốc nhiều ngày liên tục mỗi τ giờ, thuốc có tích lũy vượt độc tính MTC hay tụt dưới MEC không?'*\n"
            "3. **6.3 (Safe Space):** Trả lời câu hỏi *'Nhà máy được phép dao động chất lượng hòa tan quanh chuẩn bao nhiêu % mà vẫn đảm bảo an toàn theo quy định FDA 20%?'*"
        ),
        "equations": r"""
$$\text{Dissolution}(t) \xrightarrow{\text{6.1 Conv}} C_{\mathrm{single}}(t) \xrightarrow{\text{6.2 Superposition}} C_{\mathrm{multi,ss}}(t) \quad ; \quad [\text{Lower},\,\text{Upper}] \xrightarrow{\text{6.3 FDA 20\%}} \text{Safe Space}$$
""",
        "diagram_type": "workflow",
        "practical_example": "Quan sát luồng từ `sub1` -> `sub2`: ngay khi bạn kéo thanh trượt α ở 6.1, đường cong đa liều và các chỉ số `Cavg_last`, `%PTF` ở 6.2 tự động cập nhật theo.",
        "key_takeaways": [
            "Tab 6 mô phỏng nhanh trên cá thể/quần thể trung bình tất định (UIR khóa).",
            "Thẩm định BE có xét biến thiên giữa các cá thể (BSV/WSV) được chuyển sang Phân hệ 7.",
        ],
        "quiz": {
            "question": "Sự khác biệt cơ bản nhất giữa dự đoán trong Phân hệ 6 và thử nghiệm VBE ở Phân hệ 7 là gì?",
            "options": [
                "Phân hệ 6 dùng phép tích chập tất định trên UIR khóa (chưa mô phỏng biến thiên cá thể); Phân hệ 7 dùng Monte Carlo mô phỏng quần thể ngẫu nhiên và tính 90% CI GMR.",
                "Phân hệ 6 chỉ dùng cho thuốc tiêm tĩnh mạch còn Phân hệ 7 dùng cho thuốc uống.",
                "Phân hệ 6 không sử dụng hàm UIR của Phân hệ 1.",
                "Phân hệ 6 chỉ chạy được khi có sẵn dữ liệu nồng độ máu thực nghiệm trên bệnh nhân.",
            ],
            "answer_idx": 0,
            "explanation": "Tab 6 sử dụng tích chập tất định để sàng lọc công thức, mô phỏng đa liều và lập biên Safe Space 20%; Tab 7 bổ sung biến thiên BSV/WSV để chạy thử nghiệm BE thống kê.",
        },
        "references_and_next": "FDA IVIVC Guidance (1997). Tiếp theo: **SL6-B2**.",
    },
    {
        "id": "SL6_B2",
        "level": "1. Cơ bản (Basic)",
        "title": "SL6-B2: Làm chủ 4 Thanh trượt Weibull (α, β, Fmax, Tlag) Trong Thiết kế Công thức",
        "objectives": [
            "Nhận diện được quy ước tham số hóa Weibull trong Phân hệ 6 với tham số tỷ lệ α nằm trực tiếp dưới mẫu số và công thức t_63.2% = T_lag + α^(1/β).",
            "Tính toán được thời điểm giải phóng đạt 63.2% của Fmax từ các giá trị α, β và T_lag cho trước.",
            "Phân tích được ảnh hưởng riêng rẽ của các tham số α, β và T_lag lên hình thái đường cong hòa tan (bùng nổ pha đầu so với chữ S), Cmax,pred và Tmax,pred.",
            "Sử dụng được các thanh trượt Weibull tại Mục 6.1 để thiết kế và quan sát sự chuyển dịch đường cong từ dạng bùng nổ (β < 1) sang dạng chữ S (β > 1).",
        ],
        "prerequisites": ["SL6-B1"],
        "theory": (
            "Nhiều phần mềm viết Weibull dạng $\\exp[-((t-T_{lag})/T_d)^\\beta]$, nhưng mã nguồn `tabs/tab6_prediction_be.py` sử dụng tham số tỷ lệ $\\alpha$ đặt trực tiếp dưới mẫu số: "
            "$F_{\\mathrm{diss}}(t) = F_{\\max}[1 - \\exp(-(t - T_{\\mathrm{lag}})^\\beta / \\alpha)]$. "
            "Điều này có nghĩa: thời điểm đạt $63.2\\%$ hòa tan bằng $T_{\\mathrm{lag}} + \\alpha^{1/\\beta}$. "
            "Nếu giữ $\\alpha = 16$ và nâng $\\beta$ từ 1 lên 2, căn bậc hai $\\sqrt{16} = 4\\,\\mathrm{h}$ khiến thuốc giải phóng nhanh hơn ở vùng sau dù cùng giá trị $\\alpha$!"
        ),
        "equations": r"""
$$F_{\mathrm{diss}}(t) = F_{\max}\!\left[1 - \exp\!\left(-\frac{(t - T_{\mathrm{lag}})^{\beta}}{\alpha}\right)\right] \quad ; \quad t_{63.2\%} = T_{\mathrm{lag}} + \alpha^{1/\beta}$$
""",
        "diagram_type": "weibull",
        "practical_example": "Thử đặt `tab6_weibull_alpha = 8.0`, chuyển `tab6_weibull_beta` từ `0.7` sang `1.8`: quan sát đường cong đổi từ dạng bùng nổ sớm (burst) sang chữ S.",
        "key_takeaways": [
            "β < 1: Giải phóng bùng nổ pha đầu (dễ làm vọt Cmax); β > 1: Chữ S kiểm soát tốt đỉnh.",
            "Tlag > 0 chỉ tịnh tiến toàn bộ đường cong sang phải theo trục thời gian mà không làm thay đổi AUC nếu thuốc kịp tan hết.",
        ],
        "quiz": {
            "question": "Khi thiết kế công thức viên giải phóng kéo dài bằng mô hình hòa tan Weibull tại Mục 6.1 (giữ nguyên liều dùng và F_max = 100%), việc tăng hệ số tỷ lệ α (kéo dài giải phóng) hoặc chuyển hệ số hình dạng β từ < 1 (bùng nổ đầu kỳ) sang > 1 (chữ S kiểm soát) sẽ làm hồ sơ PK dự đoán thay đổi theo chiều hướng nào?",
            "options": [
                "Giảm đỉnh nồng độ Cmax, kéo dài thời điểm đạt đỉnh Tmax và làm đường cong huyết tương êm hơn, trong khi tổng AUC gần như giữ nguyên nếu thuốc tan hoàn toàn trong thời gian hấp thu.",
                "Làm tăng vọt đỉnh Cmax và rút ngắn Tmax xuống gần 0 giờ.",
                "Làm tăng gấp đôi sinh khả dụng tuyệt đối F của thuốc.",
                "Làm độ thanh thải CL của cơ thể giảm đi một nửa.",
            ],
            "answer_idx": 0,
            "explanation": "Làm chậm tốc độ giải phóng pha đầu (tăng α hoặc chọn β > 1 dạng chữ S) làm giảm tốc độ hấp thu cực đại max R_in(t), từ đó hạ Cmax và kéo dài Tmax nhằm hạn chế độc tính đỉnh liều (MTC), trong khi AUC vẫn bảo toàn nếu tổng lượng tan F_max không đổi.",
        },
        "references_and_next": "Costa & Sousa Lobo (2001). Tiếp theo: **SL6-B3**.",
    },
    {
        "id": "SL6_B3",
        "level": "1. Cơ bản (Basic)",
        "title": "SL6-B3: Đọc Hiểu Chỉ số Đa liều (Cavg_last, %PTF) & Cửa sổ Trị liệu (MEC / MTC)",
        "objectives": [
            "Giải thích được ý nghĩa lâm sàng và công thức tính nồng độ trung bình chu kỳ cuối C_avg,last và biên độ dao động đỉnh–đáy %PTF trong mô phỏng đa liều.",
            "Đánh giá được tính an toàn và hiệu quả của chế độ liều (D_m, τ) bằng cách đối chiếu đường cong nồng độ đa liều với ngưỡng MEC và MTC tại Mục 6.2.",
            "Phân tích được tác động của liều nạp D_load lên các chu kỳ đầu so với sự bất biến của trạng thái ổn định về sau (phụ thuộc D_m và τ).",
            "Thực hiện được thao tác điều chỉnh liều nạp D_load tại Mục 6.2 để đưa nồng độ chu kỳ đầu tiệm cận vùng trạng thái ổn định.",
        ],
        "prerequisites": ["SL6-B1"],
        "theory": (
            "Một thuốc phóng thích kéo dài dù đạt chuẩn BE đơn liều vẫn có thể thất bại lâm sàng nếu chia liều sai làm đáy tụt dưới `MEC` hoặc đỉnh vọt quá `MTC`. "
            "Ở trạng thái ổn định (Steady State), chỉ số `Cavg_last` phản ánh mức phơi nhiễm trung bình tổng thể, còn `Fluctuation_pct` (%PTF) đo biên độ trồi sụt trong một nhịp dùng thuốc. "
            "Thuốc ER lý tưởng có `%PTF` thấp hơn hẳn thuốc IR để bệnh nhân không gặp độc tính đỉnh liều và không hết tác dụng trước giờ uống tiếp theo."
        ),
        "equations": r"""
$$C_{\mathrm{avg,last}} = \frac{AUC_{\tau,\mathrm{last}}}{\tau} \quad ; \quad \%\mathrm{PTF} = \frac{C_{\max,\mathrm{last}} - C_{\min,\mathrm{last}}}{C_{\mathrm{avg,last}}} \times 100\%$$
""",
        "diagram_type": "window",
        "practical_example": "Trong Mục 6.2, tăng `D_load` lên gấp 1.5 lần `D_m` giúp nồng độ liều đầu đạt ngang vùng Steady State ngay lập tức, trong khi những liều sau vẫn giữ nguyên `D_m`.",
        "key_takeaways": [
            "Cavg,ss tỷ lệ thuận với D_m / τ (đổi liều hoặc đổi τ làm dịch chuyển Cavg,ss).",
            "Liều nạp D_load chỉ ảnh hưởng các chu kỳ đầu, KHÔNG làm thay đổi mức nồng độ Steady State về sau.",
        ],
        "quiz": {
            "question": "Nếu bác sĩ giữ nguyên công thức viên ER và tăng Liều nạp đầu tiên (D_load = 2 × D_m) nhưng giữ nguyên liều duy trì D_m từ liều thứ 2 trở đi, điều gì xảy ra ở liều thứ 10?",
            "options": [
                "Nồng độ ở trạng thái ổn định (Steady State) tại liều thứ 10 không thay đổi so với khi không dùng D_load.",
                "Nồng độ ở liều thứ 10 tăng gấp đôi vĩnh viễn.",
                "%PTF ở trạng thái ổn định tăng gấp đôi.",
                "Thời gian thải trừ của thuốc thay đổi.",
            ],
            "answer_idx": 0,
            "explanation": "Theo nguyên lý chồng chất, liều nạp D_load tại t=0 đã thải trừ gần hết sau nhiều chu kỳ nên trạng thái ổn định cuối cùng hoàn toàn phụ thuộc vào D_m và τ.",
        },
        "references_and_next": "Gibaldi & Perrier (1982). Tiếp theo: **SL6-I1**.",
    },
    {
        "id": "SL6_I1",
        "level": "2. Trung cấp (Intermediate)",
        "title": "SL6-I1: Cơ chế Toán học Nguyên lý Chồng chất & Động học Flip-Flop trong ER",
        "objectives": [
            "Diễn giải được công thức toán học của nguyên lý chồng chất đa liều, tỷ số tích lũy R_ac và các điều kiện tuyến tính bất biến theo thời gian (LTI) bắt buộc.",
            "Giải thích được lý do thời gian đạt trạng thái ổn định của viên giải phóng kéo dài (ER) bị chi phối bởi tốc độ giải phóng kéo dài thay vì t_1/2 đường tiêm IV.",
            "Xác định được các tình huống dược động học phi tuyến làm nguyên lý chồng chất tại Mục 6.2 mất hiệu lực.",
            "So sánh được tốc độ hội tụ đến trạng thái ổn định trên đồ thị Mục 6.2 khi thay đổi khoảng đưa liều τ.",
        ],
        "prerequisites": ["SL6-B3"],
        "theory": (
            "Nguyên lý chồng chất chỉ đúng khi toàn bộ quá trình hòa tan, hấp thu và thải trừ tuân theo động học tuyến tính và bất biến theo thời gian (không bão hòa enzym gan/vận chuyển ruột, "
            "không tự cảm ứng enzym theo ngày). Trong hệ thống ER, tốc độ giải phóng chậm trở thành bước giới hạn tốc độ (rate-limiting step): "
            "ngay cả khi thuốc có $t_{1/2}$ đường tiêm ngắn (ví dụ 2 giờ), đường cong đơn liều viên ER vẫn kéo dài 16–24 giờ. Do đó theo chồng chất, phần đuôi kéo dài này quyết định số chu kỳ cần thiết để đạt cân bằng."
        ),
        "equations": r"""
$$C_{\mathrm{multi}}(t) = \sum_{i=0}^{N-1} D_i \, C_{\mathrm{norm}}(t - i\tau)\, u(t - i\tau) \quad ; \quad R_{\mathrm{ac}} = \frac{AUC_{\tau,\mathrm{ss}}}{AUC_{\tau,1}}$$
""",
        "diagram_type": "superposition",
        "practical_example": "So sánh tốc độ hội tụ Steady State khi chỉnh `tau = 8h` so với `tau = 24h` trên cùng hồ sơ hòa tan 12 giờ.",
        "key_takeaways": [
            "Chồng chất sai lệch nghiêm trọng nếu thuốc có dược động học phi tuyến (như Michaelis–Menten hoặc hấp thu bão hòa).",
            "Với ER, τ không nhất thiết phải nhỏ hơn t1/2 IV, mà phải tương thích với thời gian giải phóng + lưu trú ruột.",
        ],
        "quiz": {
            "question": "Khi nào Nguyên lý Chồng chất tại Chức năng 6.2 KHÔNG còn đúng về mặt sinh dược học?",
            "options": [
                "Khi thuốc có hiện tượng bão hòa chuyển hóa bước một ở gan hoặc bão hòa chất vận chuyển hấp thu ở liều dùng cao (động học phi tuyến).",
                "Khi bệnh nhân uống thuốc đúng 12 giờ một lần.",
                "Khi dùng viên giải phóng kéo dài có lớp bao phim.",
                "Khi tăng số liều N_doses từ 5 lên 10.",
            ],
            "answer_idx": 0,
            "explanation": "Động học phi tuyến làm C(t) không tỷ lệ thuận với liều (phá vỡ tính tuyến tính LTI), dẫn đến tổng đại số các liều đơn sai lệch so với thực tế.",
        },
        "references_and_next": "Gibaldi & Perrier (1982). Tiếp theo: **SL6-I2**.",
    },
    {
        "id": "SL6_I2",
        "level": "2. Trung cấp (Intermediate)",
        "title": "SL6-I2: Phương pháp Thiết lập Safe Space (Biên 20% FDA 1997) & Tối ưu CRDS Không Đối xứng",
        "objectives": [
            "Giải thích được quy tắc xác định Không gian An toàn (Safe Space) theo ngưỡng chênh lệch tối đa 20% giữa biên Upper và biên Lower về Cmax và AUC theo FDA 1997.",
            "Tính toán được các chỉ số Diff_Cmax(%) và Diff_AUC(%) từ giá trị dự đoán của Target, Upper và Lower tại Mục 6.3.",
            "Phân tích được độ nhạy khác nhau của Cmax (chi phối bởi pha giải phóng đầu) và AUC (chi phối bởi tổng giải phóng cuối chu kỳ) đối với độ rộng biên hòa tan.",
            "Thiết kế được bảng biên hòa tan không đối xứng trên `df_spec_limits` (siết hẹp mốc pha đầu, giữ rộng mốc pha đuôi) nhằm đưa cả Diff_Cmax và Diff_AUC về ≤ 20%.",
        ],
        "prerequisites": ["SL6-B1"],
        "theory": (
            "Nếu không có IVIVC, FDA thường giới hạn tổng độ rộng biên hòa tan tối đa ±10% (dải 20%). "
            "Khi có IVIVC Level A đã thẩm định (`validated`), nhà sản xuất có quyền chứng minh bằng tích chập rằng một biên rộng hơn (hoặc biên hẹp ở đầu – rộng ở cuối) "
            "vẫn bảo đảm hai công thức ở biên đối nghịch (`Upper` vs `Lower`) chỉ lệch nhau không quá 20% về $C_{\\max}$ và $AUC$. "
            "Chiến lược vàng là: **kiểm tra độ nhạy từng mốc giờ** — thông thường 1–3 giờ đầu chi phối `Diff Cmax`, còn tổng diện tích cuối chu kỳ chi phối `Diff AUC`."
        ),
        "equations": r"""
$$\mathrm{Diff}_{C_{\max}}(\%) = \frac{\left| C_{\max,\mathrm{Upper}} - C_{\max,\mathrm{Lower}} \right|}{C_{\max,\mathrm{Target}}} \times 100\% \le 20\% \quad ; \quad \mathrm{Diff}_{AUC}(\%) = \frac{\left| AUC_{\mathrm{Upper}} - AUC_{\mathrm{Lower}} \right|}{AUC_{\mathrm{Target}}} \times 100\% \le 20\%$$
""",
        "diagram_type": "safespace",
        "practical_example": "Đặt `tab6_spec_delta_pct = 12%`. Nếu `Diff Cmax = 22.5%` (FAIL) nhưng `Diff AUC = 14%` (PASS), hãy sửa trực tiếp bảng `df_spec_limits` ở các mốc `1h–2h` về ±8% và giữ mốc `6h–12h` ở ±12% -> `Diff Cmax` giảm về < 18% (PASS).",
        "key_takeaways": [
            "Biên kiểm nghiệm không bắt buộc phải đối xứng ±Δ% giống nhau ở mọi thời điểm.",
            "Cmax nhạy cảm mạnh với độ rộng biên tại pha hấp thu nhanh ban đầu.",
        ],
        "quiz": {
            "question": "Khi biên đối xứng ±12% cho kết quả `Diff_AUC = 13.5%` (Đạt) nhưng `Diff_Cmax = 23.0%` (Không đạt), giải pháp CRDS khoa học nhất trên bảng `df_spec_limits` là gì?",
            "options": [
                "Thu hẹp biên hòa tan tại các thời điểm pha đầu (nơi tốc độ hấp thu R_in đạt đỉnh) xuống ±8%, đồng thời có thể giữ nguyên ±12% ở pha cuối.",
                "Giữ nguyên bảng và bỏ qua kết quả Diff_Cmax vì Diff_AUC đã đạt.",
                "Quay lại Phân hệ 1 tắt bỏ ngăn thải trừ để giảm Cmax.",
                "Mở rộng thêm biên ở mốc 1h lên ±20%.",
            ],
            "answer_idx": 0,
            "explanation": "Cmax bị chi phối chủ yếu bởi độ dốc giải phóng pha đầu; thu hẹp cục bộ biên ở pha đầu sẽ hạ Diff_Cmax xuống dưới 20% mà không làm khó sản xuất ở pha sau.",
        },
        "references_and_next": "Suarez-Sharp et al. (2016); FDA SUPAC-MR (1997). Tiếp theo: **SL6-I3**.",
    },
    {
        "id": "SL6_I3",
        "level": "2. Trung cấp (Intermediate)",
        "title": "SL6-I3: Kiểm soát Miền Hiệu chuẩn (`calibration_range`) & Nhận diện Nguy cơ Ngoại suy",
        "objectives": [
            "Phân biệt được hai cổng kiểm soát độc lập trong Mục 6.3: cờ `validated` (kiểm định %PE từ Phân hệ 5) và cờ `evaluable` (kiểm soát miền hiệu chuẩn từ Phân hệ 4).",
            "Giải thích được nguy cơ sai số ẩn và bỏ sót hiện tượng bùng phát liều (Dose Dumping) khi đường biên Upper/Lower hoặc hồ sơ Weibull vượt ra ngoài dải Slow–Fast.",
            "Xác định được các mốc thời gian vi phạm phạm vi hiệu chuẩn trên thẻ cảnh báo của Mục 6.3 khi cờ `evaluable = False`.",
        ],
        "prerequisites": ["SL6-I2"],
        "theory": (
            "Một mô hình IVIVC có $R^2 = 0.99$ trong đoạn hòa tan từ 20% đến 85% hoàn toàn có thể bị gãy hoặc phi tuyến mạnh ở ngoài vùng đó (ví dụ < 10% hoặc > 95% khi kết thúc cửa sổ hấp thu đại tràng). "
            "Do đó `core/convolution.py` kiểm tra cổng kép: `validated` (mô hình có đáng tin trong tập chuẩn không?) và `evaluable` (giới hạn `Lower/Upper` có nằm trong vùng hiệu chuẩn Slow–Fast không?). "
            "Ngoại suy biên `Upper` vượt quá công thức `Fast` nhất dễ che giấu rủi ro không dự đoán được hiện tượng 'Dose Dumping' thực tế."
        ),
        "equations": r"""
$$\forall t \in \mathcal{T}_{\mathrm{spec}}:\quad \min_j F_{\mathrm{diss},j}^{\mathrm{train}}(t) \le \mathrm{Lower}(t) \le \mathrm{Upper}(t) \le \max_j F_{\mathrm{diss},j}^{\mathrm{train}}(t)$$
""",
        "diagram_type": "gating",
        "practical_example": "Xem thẻ thông báo ở Mục 6.3: nếu `evaluable = False`, bảng cảnh báo rõ những mốc thời gian nào của `Upper` hoặc `Lower` đang nằm ngoài dải Slow–Fast.",
        "key_takeaways": [
            "Nội suy trong khoảng Slow–Fast đáng tin cậy; ngoại suy ra ngoài Slow–Fast có sai số ẩn cao.",
            "Cả `validated == True` và `evaluable == True` đều là điều kiện cần để kết luận Safe Space vững chắc.",
        ],
        "quiz": {
            "question": "Cờ `evaluable = False` trong kết quả Mục 6.3 cảnh báo điều gì?",
            "options": [
                "Một phần đường biên Lower hoặc Upper trong `df_spec_limits` đang nằm ngoài dải hòa tan huấn luyện (Slow–Fast) của Phân hệ 4 (nguy cơ ngoại suy).",
                "Phân hệ 5 chưa chạy thẩm định nội bộ.",
                "Hệ điều hành không tính được quy tắc hình thang.",
                "Liều dùng nhập vào lớn hơn 1000 mg.",
            ],
            "answer_idx": 0,
            "explanation": "`evaluable` kiểm chứng miền hòa tan hợp lệ so với `calibration_range` từ Phân hệ 4; `validated` mới là cờ kiểm tra %PE từ Phân hệ 5.",
        },
        "references_and_next": "Hermans et al. (2017); EMA MR Guideline (2014). Tiếp theo: **SL6-A1**.",
    },
    {
        "id": "SL6_A1",
        "level": "3. Nâng cao (Advanced)",
        "title": "SL6-A1: Khoảng Cách Giữa Biên 20% Tất định (Safe Space) và Xác suất Đạt BE Quần thể (80–125%)",
        "objectives": [
            "So sánh được bản chất tất định của tiêu chuẩn Safe Space 20% (Phân hệ 6) với tiêu chuẩn khoảng tin cậy 90% [80%–125%] phụ thuộc CV_intra và cỡ mẫu N trong thử nghiệm BE (Phân hệ 7).",
            "Phân tích được lý do một biên hòa tan đạt Diff ≤ 20% ở Phân hệ 6 vẫn có thể không đạt tiêu chuẩn BE quần thể khi thuốc có biến thiên nội cá thể CV_intra cao hoặc cửa sổ trị liệu hẹp (NTI).",
            "Kiểm chứng được mức độ an toàn lâm sàng thực tế của đường biên Upper/Lower từ Phân hệ 6 bằng cách đưa sang mô phỏng VBE tại Phân hệ 7 dưới các kịch bản CV_intra khác nhau.",
        ],
        "prerequisites": ["SL6-I2", "SL6-I3"],
        "theory": (
            "Tiêu chuẩn FDA 1997 quy định độ chênh lệch Cmax và AUC dự đoán giữa hai biên Upper và Lower không vượt quá 20% là một **quy tắc tất định (deterministic)** quanh giá trị Target: "
            "giả định Target nằm giữa, mỗi biên lệch khoảng $\\pm 10\\%$ quanh Target, rất gần với biên sinh khả dụng $0.90\\text{--}1.11$. "
            "Tuy nhiên, trên lâm sàng thực tế khi chạy nghiên cứu Tương đương Sinh học (BE), giá trị tỷ số trung bình nhân (GMR) giữa hai lô biên còn chịu tác động của biến thiên nội cá thể ($CV_{\\mathrm{intra}}$) và cỡ mẫu $N$. "
            "Nếu $CV_{\\mathrm{intra}}$ lớn (ví dụ 28%), một cặp lô lệch nhau 18% ở Phân hệ 6 vẫn có nguy cơ rớt khoảng tin cậy 90% [80%–125%] trong Phân hệ 7!"
        ),
        "equations": r"""
$$\text{Tab 6 (All-mean): } \left|\frac{\theta_U - \theta_L}{\theta_T}\right| \le 0.20 \quad \text{vs} \quad \text{Tab 7 (Population 90\% CI): } 0.80 \le \mathrm{GMR} \cdot \exp\!\left(\pm t_{0.05,\nu}\sqrt{\frac{2\sigma_w^2}{N}}\right) \le 1.25$$
""",
        "diagram_type": "safespace",
        "practical_example": "Lấy chính đường biên `Upper` hoặc `Lower` vừa đạt 18% ở Phân hệ 6 đưa sang làm hồ sơ `Test` tại Phân hệ 7 (với $CV_{\\mathrm{intra}} = 15\\%$ vs $28\\%$) để đánh giá rủi ro rớt BE lâm sàng thực tế.",
        "key_takeaways": [
            "Quy tắc 20% ở Phân hệ 6 là điều kiện cần pháp quy cho IVIVC tất định, chưa xét nhiễu WSV/BSV.",
            "Với thuốc biến thiên cao hoặc cửa sổ trị liệu hẹp (NTI), cần kiểm tra bổ sung bằng VBE Monte Carlo ở Phân hệ 7.",
        ],
        "quiz": {
            "question": "Vì sao một cặp biên hòa tan (Upper và Lower) đạt `Diff_Cmax = 18%` (<= 20%) ở Phân hệ 6 vẫn có thể không đạt tiêu chuẩn BE 80–125% ở Phân hệ 7 khi đem so sánh trực tiếp một lô ở biên Upper với lô Target?",
            "options": [
                "Vì Phân hệ 6 chỉ xét chênh lệch điểm trung bình tất định, còn Phân hệ 7 xét thêm khoảng tin cậy 90% CI chịu chi phối bởi biến thiên nội cá thể CV_intra và cỡ mẫu N.",
                "Vì Phân hệ 7 dùng đơn vị nồng độ khác Phân hệ 6.",
                "Vì quy tắc FDA 1997 luôn sai đối với mọi thuốc ER.",
                "Vì Phân hệ 6 không sử dụng mô hình Level A.",
            ],
            "answer_idx": 0,
            "explanation": "Độ rộng 90% CI trong thử nghiệm BE bị nới rộng theo CV_intra/sqrt(N), do đó biên hòa tan an toàn thực tế cho lô thương mại có thể cần hẹp hơn biên 20% tất định nếu thuốc có CV lớn.",
        },
        "references_and_next": "Suarez-Sharp et al. (2016); EMA (2014). Tiếp theo: **SL6-A2**.",
    },
    {
        "id": "SL6_A2",
        "level": "3. Nâng cao (Advanced)",
        "title": "SL6-A2: Sai số Cắt Đuôi & Ngoại suy Thời gian Khi Mô phỏng Đa liều Chu kỳ Dài",
        "objectives": [
            "Giải thích được cơ chế nối đuôi hàm mũ với tốc độ k_tail trong hàm `simulate_multiple_dose_superposition()` khi thời gian mô phỏng đa liều vượt quá `t_end` của đơn liều.",
            "Phân tích được sai lệch đánh giá thấp nồng độ trạng thái ổn định và tỷ số tích lũy R_ac nếu cắt cụt phần đuôi nồng độ về 0 sau `t_end`.",
            "Đánh giá được mức độ hoàn tất hòa tan %F_diss(t_end) ở Mục 6.1 (khuyến nghị ≥ 85–90%) nhằm hạn chế phụ thuộc vào phép nối đuôi trước khi kết luận mô phỏng đa liều ở Mục 6.2.",
        ],
        "prerequisites": ["SL6-I1"],
        "theory": (
            "Nếu hồ sơ hòa tan đơn liều chỉ đo đến 12 giờ (khi nồng độ máu còn chưa về gần 0) nhưng bạn mô phỏng đa liều dùng mỗi 12 giờ trong 10 ngày (120 giờ), "
            "câu hỏi toán học đặt ra là: *phần thuốc của liều thứ nhất tại giờ thứ 24, 36, 48... suy giảm theo quy luật nào?* "
            "Hàm `simulate_multiple_dose_superposition()` không chặt cụt về 0 (sẽ làm mất phần tích lũy gây đánh giá thấp nồng độ Steady State!), mà tự động nối dài phần đuôi đơn liều bằng hàm suy giảm mũ với tốc độ $k_{\\mathrm{tail}}$ suy từ UIR/đuôi đường cong đơn liều. "
            "Tuy nhiên, nếu thuốc vẫn đang giải phóng mạnh tại thời điểm kết thúc hòa tan $t_{\\mathrm{end}}$, giả định nối đuôi mũ đơn thuần có thể hơi lệch so với phần giải phóng tiếp theo."
        ),
        "equations": r"""
$$C_{\mathrm{single}}(t) = C_{\mathrm{single}}(t_{\mathrm{end}})\cdot \exp\!\left(-k_{\mathrm{tail}}\,(t - t_{\mathrm{end}})\right) \quad \forall t > t_{\mathrm{end}}$$
""",
        "diagram_type": "superposition",
        "practical_example": "Quan sát bảng 6.1 xem `%F_diss(t_end)` đã đạt >= 85–90% chưa trước khi tin tưởng tuyệt đối vào nồng độ tích lũy chu kỳ dài của 6.2.",
        "key_takeaways": [
            "Luôn thiết kế lưới thời gian đơn liều đủ dài (hòa tan gần đạt Fmax) để phép chồng chất đa liều hạn chế phụ thuộc phần nối đuôi.",
            "Phân tích độ nhạy theo τ và k_tail giúp phát hiện sớm rủi ro tích lũy ẩn.",
        ],
        "quiz": {
            "question": "Điều gì sẽ xảy ra với nồng độ Steady State dự đoán ở Mục 6.2 nếu thuật toán chặt cụt phần đuôi `C_single(t > t_end) = 0` thay vì nối đuôi mũ khi `t_end = 12 h` và `tau = 12 h`?",
            "options": [
                "Nồng độ Steady State và chỉ số tích lũy Rac sẽ bị đánh giá thấp giả tạo (gần như không thấy tích lũy giữa các liều).",
                "Nồng độ Steady State sẽ tiến tới vô cùng.",
                "Phần trăm %PTF giảm về 0%.",
                "Không có ảnh hưởng gì đến Cmin,ss.",
            ],
            "answer_idx": 0,
            "explanation": "Nếu chặt cụt t > 12h về 0, liều 0h hoàn toàn biến mất khi dùng liều 12h nên mất sạch hiện tượng chồng chất tồn dư từ các liều trước.",
        },
        "references_and_next": "Chúc mừng bạn đã hoàn tất lộ trình Phân hệ 6! Tiếp tục chuyển sang **Phân hệ 7 (Virtual Bioequivalence)**.",
    },
]


# ==============================================================================
# 5. 16 CÂU HỎI GỢI Ý (4 NHÓM × CÁC CẤP ĐỘ)
# ==============================================================================

TAB6_GUIDING_QUESTIONS: List[Dict[str, str]] = [
    # 7.1 Khái niệm
    {
        "id": "GQ6_C1",
        "type": "7.1. Câu hỏi hiểu khái niệm",
        "level": "Cơ bản",
        "question": "Tại sao Phân hệ 6 cần cả mô hình Level A (Phân hệ 4) và hàm UIR (Phân hệ 1) mới dự đoán được đường cong huyết tương?",
        "hint": "Level A chỉ cho biết % thuốc hấp thu, còn cơ thể xử lý thuốc sau khi vào máu phụ thuộc yếu tố nào?",
        "explanation": "Level A biến đổi hòa tan thành đầu vào `%F_abs(t)`, nhưng nồng độ máu `C(t)` chỉ hình thành khi đầu vào đó đi qua phép tích chập với đáp ứng phân bố–thải trừ đặc trưng của thuốc (UIR).",
    },
    {
        "id": "GQ6_C2",
        "type": "7.1. Câu hỏi hiểu khái niệm",
        "level": "Cơ bản",
        "question": "Trong phương trình Weibull của Tab 6, tham số `α` và `β` khác nhau như thế nào về vai trò hình học?",
        "hint": "Một tham số dịch chuyển thời gian giải phóng, tham số kia đổi hình dạng từ bùng nổ sang chữ S.",
        "explanation": "`α` là tham số tỷ lệ (scale: tăng α làm kéo chậm tốc độ phóng thích); `β` là tham số hình dạng (shape: β < 1 giải phóng dồn dập pha đầu, β = 1 bậc nhất, β > 1 hình chữ S).",
    },
    {
        "id": "GQ6_C3",
        "type": "7.1. Câu hỏi hiểu khái niệm",
        "level": "Trung cấp",
        "question": "Ý nghĩa lâm sàng của hai ngưỡng `MEC` và `MTC` trong Chức năng 6.2 là gì?",
        "hint": "Đặt tên tiếng Anh đầy đủ của hai chữ viết tắt này.",
        "explanation": "MEC (Minimum Effective Concentration) là ngưỡng nồng độ tối thiểu phát huy tác dụng; MTC (Minimum Toxic Concentration) là trần an toàn bắt đầu xuất hiện độc tính.",
    },
    {
        "id": "GQ6_C4",
        "type": "7.1. Câu hỏi hiểu khái niệm",
        "level": "Trung cấp",
        "question": "`Safe Space` (CRDS) khác gì với khoảng tiêu chuẩn hòa tan quy ước ±10% cố định?",
        "hint": "Nối biến thiên hòa tan trực tiếp với tác động trên Cmax và AUC.",
        "explanation": "Thay vì cố định cơ học ±10%, Safe Space dựa trên IVIVC tích chập để xác định dải hòa tan rộng nhất (hoặc tùy biến theo từng giờ) mà hai biên vẫn bảo đảm Diff Cmax và Diff AUC <= 20%.",
    },
    # 7.2 Phương pháp
    {
        "id": "GQ6_M1",
        "type": "7.2. Câu hỏi hiểu phương pháp",
        "level": "Cơ bản",
        "question": "Khi nào nên dùng hồ sơ hòa tan mô phỏng theo phương trình Weibull và khi nào nên nhập bảng số liệu hòa tan thực nghiệm tại Mục 6.1?",
        "hint": "Phân biệt giai đoạn thiết kế thử nghiệm giả lập vs đánh giá một lô sản xuất cụ thể.",
        "explanation": "Dùng Weibull khi đang sàng lọc *in silico* tìm hồ sơ mục tiêu tối ưu; dùng bảng thực nghiệm khi đã có số liệu máy đo hòa tan của một lô thử nghiệm thực sự.",
    },
    {
        "id": "GQ6_M2",
        "type": "7.2. Câu hỏi hiểu phương pháp",
        "level": "Trung cấp",
        "question": "Làm thế nào để xác định Liều nạp (`D_load`) phù hợp trong Chức năng 6.2?",
        "hint": "So sánh đỉnh chu kỳ 1 với đỉnh Steady State.",
        "explanation": "Tăng dần `D_load` sao cho nồng độ đỉnh và đáy của chu kỳ đầu tiên đạt tương đương ngay với mặt bằng ở trạng thái ổn định mà không vượt ngưỡng `MTC`.",
    },
    {
        "id": "GQ6_M3",
        "type": "7.2. Câu hỏi hiểu phương pháp",
        "level": "Trung cấp",
        "question": "Tại sao hệ thống Mục 6.3 lại chạy tích chập riêng cho cả 3 đường `Target`, `Lower` và `Upper`?",
        "hint": "Xem mẫu số và tử số trong công thức `diff_Cmax_pct`.",
        "explanation": "Để đo chính xác khoảng chênh lệch PK tuyệt đối `|Upper - Lower|` sinh ra bởi dải dung sai hòa tan và chuẩn hóa tỷ lệ phần trăm theo công thức chuẩn `Target`.",
    },
    {
        "id": "GQ6_M4",
        "type": "7.2. Câu hỏi hiểu phương pháp",
        "level": "Nâng cao",
        "question": "Nếu mô hình Levy ở Phân hệ 4 là phi tuyến (ví dụ Power-Law hoặc Piecewise), phép chồng chất đa liều ở 6.2 có còn tuyến tính theo liều dùng không?",
        "hint": "Phân biệt phi tuyến theo *thời gian hòa tan* vs phi tuyến theo *liều dùng hệ thống*.",
        "explanation": "Vẫn giữ tuyến tính theo liều miễn là cùng một công thức hòa tan % theo thời gian và quá trình hấp thu–thải trừ PK hệ thống (UIR) tuân theo tỷ lệ liều LTI.",
    },
    # 7.3 Diễn giải kết quả
    {
        "id": "GQ6_I1",
        "type": "7.3. Câu hỏi diễn giải kết quả",
        "level": "Cơ bản",
        "question": "Nếu tại Mục 6.1 bạn thấy `Ratio Cmax = 1.01` và `Ratio AUC = 0.99`, có thể kết luận ngay thuốc đã đạt Tương đương Sinh học (BE) mà bỏ qua Phân hệ 7 không?",
        "hint": "Phân hệ 6 có xét biến thiên BSV/WSV và khoảng tin cậy 90% của GMR không?",
        "explanation": "Không! Ratio ~ 1.00 ở 6.1 chỉ là dự đoán điểm trung bình tốt, chưa phản ánh khoảng tin cậy 90% CI dưới tác động của CV_intra và cỡ mẫu N — bắt buộc phải chạy Phân hệ 7 (VBE) để đánh giá xác suất P(BE).",
    },
    {
        "id": "GQ6_I2",
        "type": "7.3. Câu hỏi diễn giải kết quả",
        "level": "Trung cấp",
        "question": "Trong bảng kết quả 6.2, `Fluctuation_pct` giảm từ 110% xuống 42% khi tăng `α` (giải phóng chậm hơn). Điều này có lợi ích lâm sàng gì?",
        "hint": "Quan sát khoảng cách giữa Cmax,ss và Cmin,ss so với cặp đường MEC–MTC.",
        "explanation": "Dao động đỉnh–đáy nhỏ hơn giúp đường cong PK 'êm' hơn, giảm nguy cơ đỉnh liều vượt trần độc tính MTC mà đáy vẫn giữ trên ngưỡng hiệu quả MEC suốt cả ngày.",
    },
    {
        "id": "GQ6_I3",
        "type": "7.3. Câu hỏi diễn giải kết quả",
        "level": "Trung cấp",
        "question": "Mục 6.3 báo độ chênh lệch giữa hai biên `Diff_Cmax = 17.5%`, `Diff_AUC = 14.0%` (đạt ngưỡng ≤ 20%), nhưng trạng thái thẩm định IVIVC từ Phân hệ 5 vẫn là `Chưa đạt thẩm định`. Giá trị pháp lý của bảng biên này thế nào?",
        "hint": "FDA 1997 yêu cầu điều kiện gì ở Phân hệ 5 trước khi áp dụng Safe Space?",
        "explanation": "Bảng biên đó chỉ mang tính tham khảo nội bộ phòng thí nghiệm; về pháp quy không có hiệu lực chứng nhận Safe Space/SUPAC-MR chừng nào Phân hệ 5 chưa đạt Mean `|%PE| <= 10%`.",
    },
    {
        "id": "GQ6_I4",
        "type": "7.3. Câu hỏi diễn giải kết quả",
        "level": "Nâng cao",
        "question": "Tại sao một biến đổi nhỏ `±5%` ở giờ thứ 1 có thể gây chênh lệch `Cmax` lớn hơn nhiều so với biến đổi `±15%` ở giờ thứ 12?",
        "hint": "Liên hệ tới giá trị tốc độ nhập `R_in` và hàm UIR tại thời điểm sớm.",
        "explanation": "Đỉnh Cmax được hình thành ngay trong giai đoạn tốc độ hấp thu R_in cao nhất ở các giờ đầu, nơi xung lượng UIR tích tụ mạnh nhất trước khi bị thải trừ bớt.",
    },
    # 7.4 Nâng cao
    {
        "id": "GQ6_A1",
        "type": "7.4. Câu hỏi nâng cao",
        "level": "Nâng cao",
        "question": "Điều gì xảy ra nếu đặt `Fmax = 75%` ở Mục 6.1 rồi đưa sang mô phỏng đa liều ở 6.2?",
        "hint": "Phần trăm thuốc không tan có đi vào máu không?",
        "explanation": "Cả Cmax và AUC đơn liều giảm tương ứng khoảng 25%, dẫn đến `Cavg_last` ở 6.2 cũng giảm tỷ lệ thuận — phản ánh đúng tác động của hòa tan không hoàn toàn lên phơi nhiễm lâm sàng.",
    },
    {
        "id": "GQ6_A2",
        "type": "7.4. Câu hỏi nâng cao",
        "level": "Nâng cao",
        "question": "Nếu phát hiện biên trên (Upper) của tiêu chuẩn hòa tan ở cuối chu kỳ (ví dụ giờ 12) vượt ra ngoài dải công thức đã dùng để hiệu chuẩn IVIVC (từ Chậm đến Nhanh), độ tin cậy của `Diff_AUC` bị ảnh hưởng thế nào?",
        "hint": "Xem mô hình Level A có còn đảm bảo độ chính xác khi ngoại suy vượt công thức Fast không.",
        "explanation": "Phần chênh lệch ở vùng ngoại suy phụ thuộc vào dạng hàm ngoại suy Level A (như cắt đỉnh tại 100% hay tuyến tính kéo dài), tiềm ẩn sai lệch ước tính `AUC_Upper` nếu hấp thu đại tràng bị bão hòa thực tế.",
    },
    {
        "id": "GQ6_A3",
        "type": "7.4. Câu hỏi nâng cao",
        "level": "Nâng cao",
        "question": "Đối với thuốc có `Tlag` (Delayed-Release) được mô phỏng đa liều mỗi `τ = 12h`, đỉnh nồng độ của liều thứ 2 có thể xuất hiện trễ ở chu kỳ sau không?",
        "hint": "Cộng thời gian dùng liều `12h` với `Tlag + Tmax_đơn_liều`.",
        "explanation": "Có thể xảy ra hiện tượng chồng pha nếu `Tlag` lớn gần bằng `τ`, khiến sóng hấp thu của liều trước dội sang chu kỳ liều kế tiếp và làm thay đổi bất thường hình dạng đường cong đa liều.",
    },
    {
        "id": "GQ6_A4",
        "type": "7.4. Câu hỏi nâng cao",
        "level": "Nâng cao",
        "question": "Vì sao khi xây dựng hồ sơ Target để lập Safe Space ở 6.3, lô Target thường được chọn chính là lô lâm sàng Bio-batch đã chứng minh hiệu quả/an toàn?",
        "hint": "Biên Safe Space có nghĩa là tương đương sinh học so với cái gì?",
        "explanation": "Mục tiêu pháp quy là chứng minh mọi lô thương mại dao động trong giới hạn vẫn giữ hiệu lực và an toàn như chính lô Bio-batch gốc đã thử nghiệm lâm sàng.",
    },
]


# ==============================================================================
# 6. CẨM NANG DIỄN GIẢI KẾT QUẢ (5 NHÓM CHỈ SỐ ĐẦU RA)
# ==============================================================================

TAB6_RESULT_METRICS_GUIDE: List[Dict[str, str]] = [
    {
        "metric": "6.1. Đường cong Đơn liều C_pred(t) & Tỷ số Cmax/AUC so với Ref",
        "q1_meaning": "Ước lượng điểm nồng độ huyết tương trung bình khi dùng một liều đơn công thức thử mới, cùng tỷ lệ đối chiếu với công thức Reference.",
        "q2_good_bad": "Tham khảo sàng lọc: Ratio trong khoảng 0.90–1.11 (rất triển vọng), 0.80–1.25 (khả thi tùy CV), ngoài [0.80, 1.25] (rủi ro cao rớt BE).",
        "q3_conclusion": "Giúp chọn ứng viên Weibull/bào chế tối ưu nhất để sản xuất thử hoặc chuyển sang mô phỏng quần thể VBE tại Tab 7.",
        "q4_NOT_conclude": "KHÔNG được kết luận công thức đạt Bioequivalence chính thức chỉ từ tỷ số tất định ở 6.1.",
        "q5_influence_factors": "Cmax nhạy với tốc độ hòa tan sớm (α, β, Tlag); AUC nhạy với Fmax và thời gian lưu trú hấp thu hiệu dụng.",
        "q6_cross_check": "Mở bảng White-Box Convolution Table ngay dưới đồ thị 6.1 để kiểm tra R_in và t_vitro*.",
    },
    {
        "metric": "6.2. Trạng thái Ổn định Đa liều: Cavg_last & Fluctuation_pct (%PTF)",
        "q1_meaning": "Cavg_last đo mức phơi nhiễm trung bình một chu kỳ tại trạng thái ổn định; %PTF đo biên độ trồi sụt giữa đỉnh và đáy.",
        "q2_good_bad": "Tốt khi đáy nằm trên MEC, đỉnh dưới MTC và %PTF nhỏ nhất đáp ứng mục tiêu viên phóng thích kéo dài.",
        "q3_conclusion": "Giúp hiệu chỉnh khoảng chia liều τ (12h vs 24h), đánh giá mức tích lũy Rac và quyết định có cần liều nạp D_load hay không.",
        "q4_NOT_conclude": "KHÔNG áp dụng nếu hoạt chất có dược động học phi tuyến rõ rệt (thanh thải phụ thuộc liều hoặc tự cảm ứng enzym).",
        "q5_influence_factors": "Khoảng cách liều τ, tốc độ giải phóng (α/β) và hằng số thải trừ đuôi UIR.",
        "q6_cross_check": "Kiểm tra số chu kỳ `N_doses` đã đủ lớn (≥ 5× thời gian bán thải hiệu dụng) để đảm bảo chu kỳ cuối thực sự đã bình ổn chưa.",
    },
    {
        "metric": "6.2. Đánh giá Cửa sổ Trị liệu (MEC / MTC Overlay)",
        "q1_meaning": "Đối chiếu trực quan đường cong nồng độ đa liều theo thời gian thực với hai ngưỡng điều trị tối thiểu và độc tính tối thiểu.",
        "q2_good_bad": "Đạt lý tưởng khi toàn bộ pha Steady State nằm trọn trong dải [MEC, MTC]; xuất hiện cảnh báo nếu đỉnh vượt MTC hoặc đáy rơi dưới MEC.",
        "q3_conclusion": "Định hướng điều chỉnh đồng thời công thức (giảm burst pha đầu, kéo dài thời gian giải phóng) và liều/nhịp dùng lâm sàng.",
        "q4_NOT_conclude": "KHÔNG thay thế ngưỡng an toàn trên từng phân nhóm bệnh nhân suy gan/thận nếu không có UIR chuyên biệt cho nhóm đó.",
        "q5_influence_factors": "Tỷ lệ `D_load / D_m`, `τ`, `Tlag` và giá trị sinh khả dụng hòa tan `Fmax`.",
        "q6_cross_check": "Kiểm chứng lại đơn vị nhập MEC/MTC trùng khớp tuyệt đối với đơn vị nồng độ UIR tại Tab 1.",
    },
    {
        "metric": "6.3. Safe Space: diff_Cmax_pct, diff_AUC_pct & fda_pass",
        "q1_meaning": "Phần trăm chênh lệch dự đoán giữa cận trên (`Upper Spec`) và cận dưới (`Lower Spec`) chuẩn hóa theo giá trị `Target`, đối chiếu chuẩn 20% FDA.",
        "q2_good_bad": "ĐẠT (`fda_pass = True`) khi `diff_Cmax_pct <= 20%`, `diff_AUC_pct <= 20%`, đồng thời `validated = True` và `evaluable = True`.",
        "q3_conclusion": "Thiết lập hành lang tiêu chuẩn hòa tan QC gắn với lâm sàng (CRDS) hoặc bảo vệ hồ sơ miễn thử BE cho thay đổi SUPAC-MR Level 2/3.",
        "q4_NOT_conclude": "KHÔNG đảm bảo mọi lô ở sát hai biên đối nghịch chắc chắn đậu BE thống kê nếu CV_intra quần thể quá cao mà không kiểm tra Tab 7.",
        "q5_influence_factors": "Độ rộng biên `Upper - Lower` đặc biệt tại những giờ có tốc độ hấp thu cao nhất.",
        "q6_cross_check": "Mở rộng bảng `df_spec_limits` chỉnh biên từng mốc giờ (siết đầu, giữ đuôi) nếu đang suýt soát ngưỡng 20%.",
    },
    {
        "metric": "6.3. Cờ Bảo vệ Miền Hiệu lực (`validated` & `evaluable`)",
        "q1_meaning": "Hai lớp gác cổng chứng nhận: tính hợp lệ của mô hình IVIVC (từ Tab 5) và phạm vi nội suy của biên hòa tan (so với Tab 4 `calibration_range`).",
        "q2_good_bad": "Chỉ khi cả `validated` và `evaluable` đều Đạt thì nhãn chứng nhận Safe Space mới mang giá trị pháp quy đầy đủ.",
        "q3_conclusion": "Bảo vệ báo cáo khoa học khỏi lỗi công bố tiêu chuẩn bằng mô hình chưa thẩm định hoặc ngoại suy quá xa thực nghiệm.",
        "q4_NOT_conclude": "KHÔNG cắt bỏ cảnh báo ngoại suy trong hồ sơ trình duyệt nếu `evaluable = False`.",
        "q5_influence_factors": "Kết quả Mean `%PE` ở Tab 5 và khoảng phủ giữa Slow – Fast ở Tab 3–4.",
        "q6_cross_check": "Quay lại Tab 5 nếu `validated = False`, hoặc thu hẹp `Upper/Lower` tại các giờ vượt biên nếu `evaluable = False`.",
    },
]


# ==============================================================================
# 7. TÀI LIỆU THAM KHẢO HỌC THUẬT & PHÁP QUY
# ==============================================================================

TAB6_REFERENCES_LIST: List[Dict[str, str]] = [
    {
        "code": "FDA IVIVC 1997",
        "citation": "US FDA (1997). Guidance for Industry: Extended Release Oral Dosage Forms — Development, Evaluation, and Application of In Vitro/In Vivo Correlations.",
        "relevance": "Quy định gốc cho tiêu chuẩn dự đoán đơn liều và quy tắc chênh lệch <= 20% Cmax/AUC khi thiết lập biên tiêu chuẩn hòa tan (Section V: Dissolution Specifications).",
    },
    {
        "code": "FDA SUPAC-MR 1997",
        "citation": "US FDA (1997). Guidance for Industry: SUPAC-MR: Modified Release Solid Oral Dosage Forms — Scale-Up and Postapproval Changes.",
        "relevance": "Cơ sở pháp quy áp dụng mô hình IVIVC và biên Safe Space trong xin miễn thử BE sau thay đổi quy trình sản xuất hoặc quy mô lô.",
    },
    {
        "code": "EMA MR Guideline 2014",
        "citation": "European Medicines Agency (2014). Guideline on the Pharmacokinetic and Clinical Evaluation of Modified Release Dosage Forms (EMA/CPMP/EWP/280/96 Corr1).",
        "relevance": "Hướng dẫn đánh giá tích lũy đa liều (Steady State, %PTF, Cavg,ss), thiết lập tiêu chuẩn hòa tan gắn với lâm sàng và miền xác thực dữ liệu.",
    },
    {
        "code": "Suarez-Sharp et al. 2016",
        "citation": "Suarez-Sharp S., Li M., Duan J., Shah H., Seo P. (2016). Regulatory experience with in vivo–in vitro correlations (IVIVC) in new drug applications. AAPS J., 18(6), 1379–1390.",
        "relevance": "Khái niệm Clinically Relevant Dissolution Specifications (CRDS) và Safe Space dựa trên tương quan IVIVC.",
    },
    {
        "code": "Hermans et al. 2017",
        "citation": "Hermans A., Abend A.M., Kesisoglou F., et al. (2017). Approaches for establishing clinically relevant dissolution specifications for immediate release and modified release solid oral dosage forms. AAPS J., 19(6), 1537–1549.",
        "relevance": "Phương pháp tinh chỉnh biên giới hạn không đối xứng theo độ nhạy PK từng mốc thời gian và kiểm soát rủi ro ngoại suy.",
    },
    {
        "code": "Costa & Sousa Lobo 2001",
        "citation": "Costa P., Sousa Lobo J.M. (2001). Modeling and comparison of dissolution profiles. Eur. J. Pharm. Sci., 13(2), 123–133.",
        "relevance": "Chuẩn hóa toán học mô hình động học hòa tan Weibull với các tham số tỷ lệ, hình dạng và độ trễ giải phóng.",
    },
    {
        "code": "Gibaldi & Perrier 1982",
        "citation": "Gibaldi M., Perrier D. (1982). Pharmacokinetics (2nd ed.). Marcel Dekker, New York.",
        "relevance": "Cơ sở lý thuyết Nguyên lý Chồng chất Đa liều (Principle of Superposition), Liều nạp, Chỉ số tích lũy Rac và công thức %PTF.",
    },
    {
        "code": "USP <1088>",
        "citation": "United States Pharmacopeia (USP <1088>). In Vitro and In Vivo Evaluation of Dosage Forms.",
        "relevance": "Hướng dẫn thực hành liên kết phép đo hòa tan in vitro, thiết kế thử nghiệm đơn/đa liều và đánh giá Safe Space.",
    },
    {
        "code": "Dickinson et al. 2008",
        "citation": "Dickinson P.A., Lee W.W., Stott P.W., et al. (2008). Clinical relevance of dissolution testing in quality by design. AAPS J., 10(2), 380–390.",
        "relevance": "Liên kết không gian thiết kế QbD (Design Space), mô phỏng in silico và đánh giá rủi ro thay đổi lô trong sản xuất dược phẩm.",
    },
]


# ==============================================================================
# 8. HÀM RENDER NỘI DUNG, QUIZ & TÌM KIẾM TẬP TRUNG
# ==============================================================================

def _render_tab6_quiz_block(sl_item: Dict[str, Any]) -> None:
    q = sl_item["quiz"]
    q_key = f"t6_sl_radio_{sl_item['id']}"
    a_key = f"t6_sl_chk_{sl_item['id']}"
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


def _render_tab6_guiding_question(q_item: Dict[str, Any], idx: int) -> None:
    with st.container(border=True):
        st.markdown(f"**[{q_item['level']}] {format_help_markdown(q_item['question'])}**")
        if st.checkbox("💡 Xem gợi ý & giải đáp", key=f"t6_gq_chk_{q_item['id']}_{idx}"):
            st.info(
                f"**Gợi ý tư duy:** {format_help_markdown(q_item['hint'])}\n\n"
                f"**Giải thích khoa học:** {format_help_markdown(q_item['explanation'])}"
            )


def get_tab6_full_search_corpus() -> str:
    """Trả về toàn bộ văn bản Phân hệ 6 phục vụ tìm kiếm toàn cục trong Help Pane."""
    chunks: List[str] = [
        "Phân hệ 6 Dự đoán Đơn liều Đa liều Superposition Safe Space CRDS SUPAC-MR",
        "Weibull alpha beta Fmax Tlag MEC MTC Cavg_last Fluctuation_pct PTF",
        "diff_Cmax_pct diff_AUC_pct fda_pass validated evaluable calibration_range",
    ]
    for p in TAB6_INPUT_PARAMETERS_HELP.values():
        chunks.append(f"{p['name_vi']} {p['name_en']} {p['state_key']} {p['definition']} {p['scientific_meaning']}")
    for m in TAB6_SCIENTIFIC_METHODS:
        chunks.append(f"{m['title']} {m['overview']} {m['theory']} {m['equations']} {m['usage_guide']}")
    for g in TAB6_GLOSSARY_ENTRIES:
        chunks.append(f"{g['term_vi']} {g['term_en']} {g['abbr']} {g['category']} {g['definition']} {g['role_in_tab6']}")
    for sl in TAB6_SELF_LEARNING_TOPICS:
        chunks.append(f"{sl['title']} {sl['theory']} {' '.join(sl['key_takeaways'])}")
    for gq in TAB6_GUIDING_QUESTIONS:
        chunks.append(f"{gq['question']} {gq['explanation']}")
    return "\n".join(chunks)


def render_tab6_live_diagnostics_banner() -> None:
    """Hiển thị tóm tắt trực tiếp trạng thái cổng khóa và thông số Tab 6 tại Help Pane."""
    locked_ivivc = st.session_state.get("locked_ivivc_model")
    int_res = st.session_state.get("validation_internal_stage")
    md_maint = st.session_state.get("tab6_md_maint_dose")
    md_tau = st.session_state.get("tab6_md_tau")
    spec_delta = st.session_state.get("tab6_spec_delta_pct")

    with st.container(border=True):
        st.markdown("📡 **Chẩn đoán Trực tiếp Phiên làm việc (Live Workspace Diagnostics — Phân hệ 6):**")
        if isinstance(locked_ivivc, dict):
            la_m = str(locked_ivivc.get("selected_level_a_model", "")).split("(")[0].strip()
            st.markdown(f"- **Mô hình Level A đang áp dụng:** `{la_m}` ($R^2 = {locked_ivivc.get('level_a_R2', 0):.4f}$)")
        if isinstance(int_res, dict) and int_res.get("by_formulation"):
            gate_txt = "ĐẠT CỔNG THẨM ĐỊNH (`validated = True`)" if int_res.get("overall_pass") else "CHƯA ĐẠT CỔNG (`validated = False`)"
            st.markdown(f"- **Trạng thái Gác cổng Phân hệ 5:** **`{gate_txt}`**")
        else:
            st.markdown("- **Trạng thái Gác cổng Phân hệ 5:** Chưa có thẩm định nội hoàn tất.")
        info_parts = []
        if md_maint is not None and md_tau is not None:
            info_parts.append(f"Phác đồ đa liều: $D_m = {md_maint}$ mg / $\\tau = {md_tau}$ h")
        if spec_delta is not None:
            info_parts.append(f"Biên Safe Space khởi tạo: $\\pm{spec_delta}\\%$")
        if info_parts:
            st.caption("ℹ️ " + " | ".join(info_parts))


def render_tab6_navigation_banner() -> None:
    """Thanh tóm tắt cấu trúc chuẩn 6 mục của Trung tâm Trợ giúp Phân hệ 6."""
    target_sec = st.session_state.get("tab6_help_sub_section", "")
    st.markdown(
        """
        <div style="background:#f8fafc; border:1px solid #cbd5e1; border-radius:10px; padding:10px 14px; margin-bottom:12px;">
            <div style="font-weight:700; color:#0f172a; font-size:0.9rem; margin-bottom:4px;">
                🧭 Hệ thống Trợ giúp & Học tập Khoa học theo Ngữ cảnh — Phân hệ 6 (Dự đoán, Đa liều & Safe Space)
            </div>
            <div style="font-size:0.82rem; color:#334155; line-height:1.5;">
                <b>Mục 1:</b> SOP 6 Bước &amp; 7 Tham số Đầu vào &nbsp;|&nbsp;
                <b>Mục 2:</b> Lý thuyết Weibull, Chồng chất, Safe Space &amp; 6 Sơ đồ SVG &nbsp;|&nbsp;
                <b>Mục 3:</b> Phương trình &amp; Cẩm nang Kết quả &nbsp;|&nbsp;
                <b>Mục 4:</b> 28 Thuật ngữ VI–EN &nbsp;|&nbsp;
                <b>Mục 5:</b> 16 Câu hỏi Gợi ý &amp; 8 Bài Tự học &nbsp;|&nbsp;
                <b>Mục 6:</b> Tài liệu FDA/EMA/USP.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    if target_sec:
        st.caption(f"🎯 *Đang điều hướng tới:* `{target_sec}`")


def render_tab6_section_overview_and_sop() -> None:
    """Mục 1: Tổng quan, SOP 6 bước và từ điển 7 tham số thực tế Tab 6."""
    st.markdown(
        r"""
### 1.1. Vai trò "Ứng dụng Lâm sàng & Pháp quy" của Phân hệ 6
- Chuyển mô hình IVIVC Level A đã khóa (Tab 4) và UIR (Tab 1) thành công cụ dự đoán thực chiến gồm 3 trụ cột: **6.1 Sàng lọc công thức đơn liều** (Weibull hoặc bảng đo), **6.2 Mô phỏng phác đồ đa liều & cửa sổ trị liệu ($MEC$/$MTC$)**, và **6.3 Thiết lập Biên Tiêu chuẩn Hòa tan (Safe Space / CRDS)** theo quy tắc $20\%$ của FDA (1997).
- *(Phân tách phạm vi: Phân hệ 6 chạy tích chập tất định trên quần thể đại diện; Thử nghiệm BE quần thể ngẫu nhiên 2 chiều thực hiện tại **Phân hệ 7**).*

### 1.2. Quy trình Thao tác Chuẩn (SOP 6 Bước)
1. **Kiểm tra hai cổng đầu vào (`locked_ivivc_model` & `validated`):** Đảm bảo Phân hệ 5 đã đạt Mean $|\%PE| \le 10\%$ trước khi lập báo cáo pháp quy.
2. **Tại Sub-tab 6.1 (Đơn liều):** Chọn nguồn dữ liệu (`Weibull` cho thiết kế công thức mới hoặc `Bảng thực nghiệm` cho lô thực), nhập $\text{Dose}_{\text{test}}$ và chọn `Ref Formulation` để soi tỷ số $C_{\max} / AUC$.
3. **Kiểm tra bảng Hộp trắng (`step_df`):** Soi tốc độ nhập $R_{\text{in}}$ và đồng bộ $t_{\text{vitro}}^*$ nếu đỉnh $C_{\max}$ biến đổi bất thường.
4. **Tại Sub-tab 6.2 (Đa liều):** Nhập $D_m$, $D_{\text{load}}$, $\tau$, $N_{\text{doses}}$ cùng ngưỡng $MEC$/$MTC$; kiểm tra $C_{\text{avg,last}}$ và $\%\text{PTF}$ (`Fluctuation_pct`) ở chu kỳ cuối.
5. **Tại Sub-tab 6.3 (Safe Space):** Khởi tạo dải dung sai $\pm\Delta\%$ rồi tinh chỉnh `Lower` và `Upper` trong `df_spec_limits`.
6. **Xác nhận bộ đôi cờ `validated` & `evaluable` + `fda_pass`:** Đảm bảo `diff_Cmax_pct` ($\le 20\%$), `diff_AUC_pct` ($\le 20\%$) và biên nằm gọn trong `calibration_range`.
"""
    )
    st.markdown("---")
    st.markdown("### 1.3. Từ điển 7 Nhóm Tham số & Dữ liệu Đầu vào Thực tế (Map Trực tiếp Mã nguồn)")
    for p in TAB6_INPUT_PARAMETERS_HELP.values():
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


def render_tab6_section_theory_and_diagrams() -> None:
    """Mục 2: Cơ sở lý thuyết 6 phương pháp và 6 sơ đồ SVG."""
    diag_map = {
        0: get_tab6_workflow_svg,
        1: get_tab6_weibull_design_space_svg,
        2: get_tab6_superposition_steadystate_svg,
        3: get_tab6_therapeutic_window_ptf_svg,
        4: get_tab6_safe_space_limits_svg,
        5: get_tab6_domain_gating_svg,
    }
    st.markdown("### 2.1. Sơ đồ Kiến trúc Chuyển đổi Lâm sàng & Pháp quy (Phân hệ 6)")
    st.markdown(get_tab6_workflow_svg(), unsafe_allow_html=True)
    st.caption("Chuỗi 3 tầng 6.1 (Đơn liều) -> 6.2 (Đa liều Superposition) -> 6.3 (Biên Safe Space 20% & Cổng Gating).")
    st.markdown("---")
    for idx, m in enumerate(TAB6_SCIENTIFIC_METHODS):
        st.markdown(f"### {format_help_markdown(m['title'])}")
        st.markdown(format_help_markdown(m["overview"]))
        st.markdown("**Cơ sở lý thuyết & Giả định:**")
        st.markdown(format_help_markdown(m["theory"]))
        if idx in diag_map and idx != 0:
            st.markdown(diag_map[idx](), unsafe_allow_html=True)
        st.markdown("**Hướng dẫn sử dụng & Tình huống ví dụ:**")
        st.markdown(format_help_markdown(m["usage_guide"]))
        st.info(format_help_markdown(m["example"]))
        st.markdown("---")


def render_tab6_section_equations() -> None:
    """Mục 3: Toàn bộ phương trình toán học và cẩm nang diễn giải 5 nhóm chỉ số."""
    st.markdown("### 3.1. Hệ thống Phương trình Tính toán Trong `core/convolution.py` & `tabs/tab6_prediction_be.py`")
    for m in TAB6_SCIENTIFIC_METHODS:
        with st.container(border=True):
            st.markdown(f"**{format_help_markdown(m['title'])}**")
            st.markdown(format_help_markdown(m["equations"]))
    st.markdown("---")
    st.markdown("### 3.2. Cẩm nang Diễn giải 5 Nhóm Chỉ số Đầu ra Phân hệ 6")
    for item in TAB6_RESULT_METRICS_GUIDE:
        with st.expander(f"📊 {format_help_markdown(item['metric'])}", expanded=False):
            st.markdown(
                f"1. **Ý nghĩa khoa học:** {format_help_markdown(item['q1_meaning'])}\n"
                f"2. **Tiêu chuẩn Tốt / Xấu:** {format_help_markdown(item['q2_good_bad'])}\n"
                f"3. **Kết luận được phép rút ra:** {format_help_markdown(item['q3_conclusion'])}\n"
                f"4. **Kết luận KHÔNG được suy diễn:** {format_help_markdown(item['q4_NOT_conclude'])}\n"
                f"5. **Yếu tố ảnh hưởng mạnh nhất:** {format_help_markdown(item['q5_influence_factors'])}\n"
                f"6. **Kiểm tra chéo khuyến nghị:** {format_help_markdown(item['q6_cross_check'])}"
            )


def render_tab6_section_glossary() -> None:
    """Mục 4: Từ điển 28 thuật ngữ song ngữ Việt–Anh của Phân hệ 6."""
    col1, col2 = st.columns([1.3, 1.0])
    with col1:
        kw = st.text_input("🔎 Lọc nhanh thuật ngữ Phân hệ 6:", key="tab6_help_glossary_search", placeholder="VD: Weibull, Superposition, Safe Space, %PTF, MEC...")
    with col2:
        cats = ["Tất cả"] + TAB6_GLOSSARY_CATEGORIES
        cur_cat = st.session_state.get("tab6_help_glossary_cat", "Tất cả")
        sel_cat = st.selectbox(
            "Nhóm chuyên môn:",
            cats,
            index=cats.index(cur_cat) if cur_cat in cats else 0,
            format_func=format_canvas_column_label,
            key="tab6_help_glossary_cat",
        )

    q = normalize_math_for_search(kw)
    filtered = [
        e for e in TAB6_GLOSSARY_ENTRIES
        if (sel_cat == "Tất cả" or e["category"] == sel_cat)
        and (not q or q in normalize_math_for_search(f"{e['term_vi']} {e['term_en']} {e['abbr']} {e['definition']} {e['role_in_tab6']}"))
    ]
    st.caption(f"Hiển thị **{len(filtered)} / {len(TAB6_GLOSSARY_ENTRIES)}** thuật ngữ chuyên ngành của Phân hệ 6.")
    for e in filtered:
        with st.expander(
            f"**{format_help_markdown(e['term_vi'])}** (*{format_help_markdown(e['term_en'])}*) — {format_help_markdown(e['abbr'])}",
            expanded=False,
        ):
            st.markdown(
                f"- **Nhóm:** {format_help_markdown(e['category'])} | **Công thức/Đơn vị:** {format_help_markdown(e['formula_unit'])}\n"
                f"- **Định nghĩa khoa học:** {format_help_markdown(e['definition'])}\n"
                f"- **Vai trò trong Phân hệ 6:** {format_help_markdown(e['role_in_tab6'])}\n"
                f"- **Ví dụ:** {format_help_markdown(e['example'])}\n"
                f"- **Liên kết:** {format_help_markdown(e['related_topics'])}"
            )


def render_tab6_section_questions_and_self_learning() -> None:
    """Mục 5: 8 Chủ đề Tự học (kèm Quiz) và 16 Câu hỏi Gợi ý."""
    st.markdown("### 5.1. Lộ trình 8 Chủ đề Tự học Có Trình tự (Cơ bản → Trung cấp → Nâng cao)")
    lvl_opts = ["Tất cả", "1. Cơ bản (Basic)", "2. Trung cấp (Intermediate)", "3. Nâng cao (Advanced)"]
    cur_lvl = st.session_state.get("tab6_help_sl_level", "Tất cả")
    sel_lvl = st.selectbox("Lọc theo Cấp độ Tự học:", lvl_opts, index=lvl_opts.index(cur_lvl) if cur_lvl in lvl_opts else 0, key="tab6_help_sl_level")

    diag_renderers = {
        "workflow": get_tab6_workflow_svg,
        "weibull": get_tab6_weibull_design_space_svg,
        "superposition": get_tab6_superposition_steadystate_svg,
        "window": get_tab6_therapeutic_window_ptf_svg,
        "safespace": get_tab6_safe_space_limits_svg,
        "gating": get_tab6_domain_gating_svg,
    }
    target_id = st.session_state.get("tab6_help_target_item", "")

    for sl in TAB6_SELF_LEARNING_TOPICS:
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
            _render_tab6_quiz_block(sl)
            st.caption(f"📚 **Tham khảo & Bước tiếp theo:** {format_help_markdown(sl['references_and_next'])}")

    st.markdown("---")
    st.markdown("### 5.2. Hệ thống 16 Câu hỏi Gợi ý Theo Tình huống Lâm sàng & Pháp quy")
    type_opts = ["Tất cả", "7.1. Câu hỏi hiểu khái niệm", "7.2. Câu hỏi hiểu phương pháp", "7.3. Câu hỏi diễn giải kết quả", "7.4. Câu hỏi nâng cao"]
    cur_t = st.session_state.get("tab6_help_gq_type", "Tất cả")
    sel_t = st.selectbox("Lọc theo Nhóm Câu hỏi:", type_opts, index=type_opts.index(cur_t) if cur_t in type_opts else 0, key="tab6_help_gq_type")
    for idx, q_item in enumerate(TAB6_GUIDING_QUESTIONS):
        if sel_t == "Tất cả" or q_item["type"] == sel_t:
            _render_tab6_guiding_question(q_item, idx)


def render_tab6_section_references() -> None:
    """Mục 6: Tài liệu tham khảo FDA / EMA / USP / học thuật cho Phân hệ 6."""
    st.markdown("### 6. Tài liệu Tham khảo Học thuật & Pháp quy (Phân hệ 6)")
    for ref in TAB6_REFERENCES_LIST:
        with st.container(border=True):
            st.markdown(f"**[{ref['code']}]** {format_help_markdown(ref['citation'])}")
            st.caption(f"🎯 *Ứng dụng trong Phân hệ 6:* {format_help_markdown(ref['relevance'])}")


# ==============================================================================
# 9. CÁC COMPONENT TRỢ GIÚP THEO NGỮ CẢNH NHÚNG TRỰC TIẾP TRONG TABS/TAB6
# ==============================================================================

def render_tab6_contextual_quick_bar() -> None:
    """Thanh học tập theo ngữ cảnh thu gọn đầu Phân hệ 6."""
    with st.expander("🎓 Trợ giúp & Học tập theo Ngữ cảnh Phân hệ 6 (Weibull, Đa liều Superposition & Safe Space 20%)", expanded=False):
        qtabs = st.tabs(["🧭 Tóm tắt 3 Tầng", r"📐 Công thức Weibull & $\%PTF$", "🛡️ Nguyên lý Safe Space", "❓ Tự kiểm tra nhanh"])
        with qtabs[0]:
            st.markdown(
                r"""
- **6.1 Đơn liều:** Mô phỏng nhanh hồ sơ Weibull ($\alpha, \beta, F_{\max}, T_{\mathrm{lag}}$) hoặc nhập bảng đo để đối chiếu $C_{\max}, AUC$ với đối chứng.
- **6.2 Đa liều:** Chồng chất tuyến tính tìm $C_{\mathrm{avg,last}}$ và $\%\mathrm{PTF}$ nằm gọn trong cửa sổ $[MEC, MTC]$.
- **6.3 Safe Space:** Thiết lập biên hòa tan (`Lower–Upper`) bảo đảm $\mathrm{Diff}_{C_{\max}}, \mathrm{Diff}_{AUC} \le 20\%$ và vượt qua hai cổng `validated` & `evaluable`.
"""
            )
            if st.button("📖 Mở Trung tâm Trợ giúp Phân hệ 6 (Đầy đủ 6 mục)", key="ctx_btn_tab6_open_help"):
                navigate_to_tab6_help("1. Hướng dẫn Thao tác (Operational Guide & Practical SOP)")
                st.rerun()
        with qtabs[1]:
            st.markdown(
                r"""
- **Weibull trong Tab 6:** $$F_{\mathrm{diss}}(t) = F_{\max}\!\left[1 - \exp\!\left(-\frac{(t - T_{\mathrm{lag}})^{\beta}}{\alpha}\right)\right] \quad \left(t_{63.2\%} = T_{\mathrm{lag}} + \alpha^{1/\beta}\right)$$
- **Dao động Đỉnh–Đáy Đa liều:** $$C_{\mathrm{avg,last}} = \frac{AUC_{\tau,\mathrm{last}}}{\tau} \quad ; \quad \%\mathrm{PTF} = \frac{C_{\max,\mathrm{last}} - C_{\min,\mathrm{last}}}{C_{\mathrm{avg,last}}} \times 100\%$$
"""
            )
        with qtabs[2]:
            st.markdown(get_tab6_safe_space_limits_svg(), unsafe_allow_html=True)
        with qtabs[3]:
            _render_tab6_guiding_question(TAB6_GUIDING_QUESTIONS[8], 301)


def render_tab6_sub1_popover() -> None:
    """Popover hướng dẫn Weibull & dự đoán đơn liều ngay tại Chức năng 6.1."""
    with st.popover(r"📖 Giải thích Weibull ($\alpha, \beta, F_{\max}, T_{\text{lag}}$)", use_container_width=False):
        st.markdown("#### 🧪 Tham số hóa Weibull & Không gian Thiết kế 6.1")
        st.markdown(get_tab6_weibull_design_space_svg(), unsafe_allow_html=True)
        p = TAB6_INPUT_PARAMETERS_HELP["weibull_alpha_beta_fmax_tlag"]
        st.markdown(format_help_markdown(p["definition"]))
        st.caption(f"⚠️ {format_help_markdown(p['conditions_and_warnings'])}")
        if st.button("📘 Học Bài SL6-B2 (Weibull Design Space)", key="ctx_btn_tab6_sub1_sl"):
            navigate_to_tab6_help("5. Câu hỏi Gợi ý & Chủ đề Tự học (Inquiry-Based Questions & Doctoral Self-Study Topics)", "SL6_B2")
            st.rerun()


def render_tab6_sub2_popover() -> None:
    """Popover hướng dẫn Chồng chất Đa liều & Cửa sổ Trị liệu tại Chức năng 6.2."""
    with st.popover("🔁 Lý thuyết Chồng chất & Cửa sổ Trị liệu", use_container_width=False):
        st.markdown(r"#### 🔁 Nguyên lý Chồng chất & Dao động $\%PTF$")
        st.markdown(get_tab6_superposition_steadystate_svg(), unsafe_allow_html=True)
        st.markdown(get_tab6_therapeutic_window_ptf_svg(), unsafe_allow_html=True)
        for idx in (1, 2):
            item = TAB6_RESULT_METRICS_GUIDE[idx]
            st.markdown(f"**• {format_help_markdown(item['metric'])}:** {format_help_markdown(item['q2_good_bad'])}")
        if st.button("📘 Học Bài SL6-I1 (Chồng chất & Flip-Flop)", key="ctx_btn_tab6_sub2_sl"):
            navigate_to_tab6_help("5. Câu hỏi Gợi ý & Chủ đề Tự học (Inquiry-Based Questions & Doctoral Self-Study Topics)", "SL6_I1")
            st.rerun()


def render_tab6_sub3_popover() -> None:
    """Popover hướng dẫn thiết lập Safe Space 20% & kiểm tra miền hiệu chuẩn tại 6.3."""
    with st.popover("🛡️ Hướng dẫn Safe Space 20% & Cổng Hiệu lực", use_container_width=False):
        st.markdown("#### 🛡️ Quy chuẩn Safe Space (FDA 1997 / CRDS)")
        st.markdown(get_tab6_domain_gating_svg(), unsafe_allow_html=True)
        for idx in (3, 4):
            item = TAB6_RESULT_METRICS_GUIDE[idx]
            st.markdown(f"**• {format_help_markdown(item['metric'])}:** {format_help_markdown(item['q2_good_bad'])}")
        if st.button("📘 Học Bài SL6-I2 (Tinh chỉnh Biên Safe Space)", key="ctx_btn_tab6_sub3_sl"):
            navigate_to_tab6_help("5. Câu hỏi Gợi ý & Chủ đề Tự học (Inquiry-Based Questions & Doctoral Self-Study Topics)", "SL6_I2")
            st.rerun()


def render_tab6_whitebox_guide() -> None:
    """Hướng dẫn đối chiếu bảng chi tiết tích chập đơn liều bên trong expander Hộp trắng Tab 6."""
    with st.container(border=True):
        st.markdown("##### 🧮 Hướng dẫn Kiểm chứng Hộp trắng Dự đoán Đơn liều (Sub-tab 6.1)")
        st.markdown(
            r"""
- **Kiểm tra bước chuyển đổi Levy ($t_{\text{vivo}} \to t_{\text{vitro}}^*$):** Xác nhận xem công thức mô phỏng/thực nghiệm mới có làm $t_{\text{vitro}}^*$ vượt quá mốc đo thực nghiệm hay gây nhảy vọt ở $t=0$ không.
- **Kiểm tra tổng lượng thuốc vào tuần hoàn:** Tích phân $R_{\text{in,pred}}(t)$ theo thời gian xấp xỉ $A_{\mathrm{abs,pred},\infty} = \mathrm{Dose}_{\mathrm{test}} \times F_{\mathrm{tb}} \times \%F_{\mathrm{abs,end}}/100$.
- **Xác định vùng nhạy cảm $C_{\max}$:** Các thời điểm $R_{\text{in}}$ đạt cực đại là các mốc thời gian cần ưu tiên siết dung sai nhất khi lập Safe Space ở Mục 6.3.
"""
        )
        wb1, wb2 = st.columns([1.5, 1.0])
        with wb1:
            st.caption(f"💡 **Gợi ý kiểm toán:** *{format_help_markdown(TAB6_GUIDING_QUESTIONS[8]['question'])}*")
        with wb2:
            if st.button("🎓 Mở Bài SL6-A1 (Safe Space vs VBE)", key="ctx_btn_tab6_wb_sl"):
                navigate_to_tab6_help("5. Câu hỏi Gợi ý & Chủ đề Tự học (Inquiry-Based Questions & Doctoral Self-Study Topics)", "SL6_A1")
                st.rerun()
