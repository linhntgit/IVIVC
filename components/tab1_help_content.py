# -*- coding: utf-8 -*-
"""
Trung tâm Trợ giúp & Học tập Khoa học theo Ngữ cảnh – Phân hệ 1 (Context-Aware Scientific Help & Learning Center).
Nguồn dữ liệu tập trung duy nhất (Single Source of Truth) phục vụ đồng thời:
1. Hệ thống Trợ giúp Tập trung (Centralized Help Pane: Mục A -> H và 6 mục chuẩn).
2. Hệ thống Trợ giúp & Học tập theo Ngữ cảnh (Contextual Help & In-Flow Learning) ngay tại giao diện Phân hệ 1.

Nội dung được chuẩn hóa nghiêm ngặt theo mã nguồn thực tế của ứng dụng:
- tabs/tab1_iv_reference.py
- core/pk_models.py (feathering_initial_guess, eval_polyexp_iv_bolus, eval_polyexp_iv_infusion,
  eval_polyexp_oral_solution, convert_macro_to_micro, fit_single_reference_model, fit_all_reference_models)
- core/metrics.py (compute_gof_metrics, compute_weighted_residuals)
- core/unit_converter.py (get_unit_conversion_info)
- data/sample_datasets.py (GROUND_TRUTH_IV_PARAMS)
"""

from typing import Dict, Any, List, Optional
import html
import streamlit as st

from components.math_display import (
    format_canvas_column_label,
    format_help_markdown,
    format_html_math_symbols,
    normalize_math_for_search,
)

from components.svg_diagrams import (
    get_compartment_svg,
    get_pk_curve_svg,
    get_lti_deconvolution_svg,
    get_ivivc_pipeline_svg,
    get_tab1_workflow_svg,
    get_feathering_method_svg,
    get_wres_diagnostic_svg,
    get_route_uir_normalization_svg,
    get_volumes_clearance_diagram_svg,
    get_model_selection_parsimony_svg,
)


def _norm_search(text: str) -> str:
    return normalize_math_for_search(text)


def navigate_to_tab1_help(
    section_code: str = "1. Hướng dẫn Thao tác & Quy trình Thực hành",
    sub_item_id: Optional[str] = None,
) -> None:
    """
    Liên kết hai chiều từ chức năng phân tích trên Phân hệ 1 sang Hệ thống Trợ giúp Tập trung.
    Mở bảng trợ giúp bên phải (nếu đang tắt) và nhảy tới đúng chuyên mục A-H hoặc bài học/thuật ngữ.
    """
    st.session_state["show_help_pane"] = True
    st.session_state["_sync_help_toggle_pending"] = True
    st.session_state["_help_browse_chapter"] = "Phân hệ 1"
    st.session_state["tab1_help_sub_section"] = section_code
    st.session_state["tab1_help_target_item"] = sub_item_id or ""


# ==============================================================================
# 1. DỮ LIỆU MỤC A (TỔNG QUAN) & MỤC B (HƯỚNG DẪN SỬ DỤNG & THÔNG SỐ ĐẦU VÀO)
# ==============================================================================

TAB1_INPUT_PARAMETERS_HELP: Dict[str, Dict[str, str]] = {
    "iv_route": {
        "id": "param_iv_route",
        "name_vi": "Đường dùng tham chiếu",
        "name_en": "Reference Route of Administration",
        "state_key": "iv_route",
        "widget_key": "ui_tab1_route",
        "unit": "Phân loại (3 tùy chọn)",
        "valid_range": (
            "1. Tiêm tĩnh mạch nhanh (IV Bolus) | "
            "2. Truyền tĩnh mạch (IV Infusion) | "
            "3. Dung dịch uống / Giải phóng ngay (Oral Solution / IR)"
        ),
        "definition": (
            "Đường đưa thuốc vào cơ thể của bộ dữ liệu tham chiếu dùng để xác định đặc tính phân bố – thải trừ hệ thống "
            "và trích xuất hàm đáp ứng xung đơn vị UIR c_δ(t)."
        ),
        "scientific_meaning": (
            "Theo lý thuyết hệ thống tuyến tính bất biến theo thời gian (LTI), hàm đáp ứng xung đơn vị c_δ(t) là đáp ứng nồng độ "
            "huyết tương đối với một xung Dirac tức thời 1 mg đưa thẳng vào ngăn trung tâm (IV Bolus). Khi dữ liệu thực tế là "
            "Truyền tĩnh mạch (IV Infusion) hoặc Dung dịch uống (Oral Solution), ứng dụng sẽ khớp phương trình tương ứng "
            "rồi khử toán học thời gian truyền T_inf hoặc hằng số hấp thu k_a để thu hồi các cặp tham số (A_i, λ_i) của đáp ứng xung."
        ),
        "role_in_code": (
            "Truyền vào hàm fit_single_reference_model() trong core/pk_models.py để chọn hàm mục tiêu: "
            "eval_polyexp_iv_bolus (p = 2n), eval_polyexp_iv_infusion (p = 2n, sử dụng t_inf), hoặc "
            "eval_polyexp_oral_solution (p = 2n + 1 khi cố định T_lag = 0, hoặc p = 2n + 2 khi bật tùy chọn ước lượng T_lag)."
        ),
        "impact_when_changed": (
            "Thay đổi đường dùng sẽ thay đổi trực tiếp phương trình hồi quy C(t) và cách giải thích biên độ A_i. "
            "Nếu dữ liệu là truyền tĩnh mạch nhưng chọn nhầm IV Bolus, pha tăng nồng độ trong lúc truyền sẽ làm sai lệch "
            "hoàn toàn việc ước lượng pha phân bố α và thể tích Vc."
        ),
        "conditions_and_warnings": (
            "⚠️ Cảnh báo khoa học & pháp quy (FDA 1997): Với Dung dịch uống (Oral Solution), hệ số A_i thu được thực chất tỷ lệ với "
            "F_sol · D_ref (trong đó F_sol là sinh khả dụng tuyệt đối của dung dịch uống). Do mã nguồn chuẩn hóa c_i = A_i / D_ref, "
            "hàm UIR thu được là hàm đáp ứng xung tương đối (giả định F_sol = 100%), chỉ dùng để tính phân suất hấp thu tương đối "
            "so với dung dịch uống."
        ),
        "related_glossary": "UIR",
        "related_learning": "SL_B3",
    },
    "iv_dose": {
        "id": "param_iv_dose",
        "name_vi": "Liều tham chiếu D_ref",
        "name_en": "Reference Dose (D_ref / D_0)",
        "state_key": "iv_dose",
        "widget_key": "ui_tab1_dose",
        "unit": "mg (hoặc g, µg, ng theo cấu hình Sidebar)",
        "valid_range": "Số thực dương ≥ 0.01 (theo đơn vị liều đang chọn; quy đổi nội bộ sang mg).",
        "definition": "Tổng lượng dược chất nguyên vẹn đưa vào cơ thể trong chế độ dùng thuốc tham chiếu.",
        "scientific_meaning": (
            "Là hệ số chuẩn hóa bắt buộc để chuyển đổi từ nồng độ tuyệt đối C(t) [mg/L] sang hàm đáp ứng xung đơn vị "
            "c_δ(t) = C_bolus(t) / D_ref [(mg/L)/mg = L⁻¹], đồng thời là tử số để tính Thể tích phân bố ngăn trung tâm "
            "Vc = D_ref / C(0) và Độ thanh thải toàn thân CL = D_ref / AUC_0-∞."
        ),
        "role_in_code": (
            "Được nhân với hệ số f_dose_to_mg (core/unit_converter.py) để đưa về mg chuẩn trước khi truyền vào "
            "convert_macro_to_micro() và evaluate_uir_from_locked_model()."
        ),
        "impact_when_changed": (
            "Không làm thay đổi hình dạng đường cong khớp C_pred(t), các hằng số tốc độ (λ_i, k_10, k_12, k_21), t_1/2, MRT_IV hay AIC/BIC, "
            "nhưng làm thay đổi tỷ lệ thuận trực tiếp đối với Vc, Vdss, CL và làm thay đổi tỷ lệ nghịch biên độ hàm UIR c_i = A_i / D_ref."
        ),
        "conditions_and_warnings": (
            "⚠️ Nếu dùng muối dược dụng (ví dụ: dạng HCl, mesylat), cần nhập liều quy đổi theo dạng base/acid tự do đồng nhất "
            "với dạng được định lượng trong huyết tương và đồng nhất với liều đường uống ở Phân hệ 2."
        ),
        "related_glossary": "Vc (L)",
        "related_learning": "SL_B1",
    },
    "iv_t_inf": {
        "id": "param_iv_tinf",
        "name_vi": "Thời gian truyền tĩnh mạch T_inf",
        "name_en": "Infusion Duration (T_inf)",
        "state_key": "iv_t_inf",
        "widget_key": "ui_tab1_tinf",
        "unit": "h (giờ)",
        "valid_range": "Số thực dương ≥ 0.05 h (chỉ kích hoạt khi chọn đường dùng Truyền tĩnh mạch; bằng 0 h với IV Bolus).",
        "definition": "Khoảng thời gian thuốc được bơm/truyền vào tĩnh mạch với tốc độ hằng định bậc 0 (R_0 = D_ref / T_inf).",
        "scientific_meaning": (
            "Trong suốt khoảng 0 ≤ t ≤ T_inf, thuốc vừa đi vào tuần hoàn với tốc độ R_0 vừa bị phân bố và thải trừ. "
            "Đỉnh nồng độ C_max đạt được đúng tại thời điểm ngắt truyền t = T_inf. Sau t > T_inf, nồng độ suy giảm theo quy luật đa mũ."
        ),
        "role_in_code": (
            "Trong hàm eval_polyexp_iv_infusion(t, params, t_inf), hệ số mỗi pha được nhân với thừa số khử truyền "
            "(1 - exp(-λ_i · min(t, T_inf))) / (λ_i · T_inf), cho phép ước lượng trực tiếp biên độ Bolus tương đương A_i."
        ),
        "impact_when_changed": (
            "Thay đổi T_inf làm dịch chuyển thời điểm đạt đỉnh của đường cong mô hình và thay đổi hệ số quy đổi từ nồng độ quan sát "
            "về biên độ xung Dirac A_i."
        ),
        "conditions_and_warnings": (
            "⚠️ Đơn vị của T_inf trên giao diện luôn tính bằng giờ (h). Nếu truyền trong 30 phút, hãy nhập 0.50 h."
        ),
        "related_glossary": "Thời gian (h)",
        "related_learning": "SL_I3",
    },
    "iv_weighting": {
        "id": "param_iv_weighting",
        "name_vi": "Trọng số hồi quy phi tuyến (w_i)",
        "name_en": "Nonlinear Regression Weighting Scheme (w_i)",
        "state_key": "iv_weighting",
        "widget_key": "ui_tab1_weight",
        "unit": "Không thứ nguyên (1, 1/Y_obs, 1/Y_obs²)",
        "valid_range": "Đồng nhất (w = 1) | Tỷ lệ nghịch nồng độ (w = 1/Y_obs) | Bình phương nghịch đảo (w = 1/Y_obs^2)",
        "definition": (
            "Hệ số trọng số w_i gắn cho bình phương phần dư tại mỗi điểm lấy mẫu i trong hàm mục tiêu "
            "WSS = ∑ w_i · (C_obs,i - C_pred,i)²."
        ),
        "scientific_meaning": (
            "- w_i = 1 (OLS - Đồng nhất): Giả định sai số tuyệt đối có phương sai không đổi (homoscedastic). Các điểm nồng độ cao "
            "ở đầu kỳ (C_0) chi phối hàm mục tiêu, dễ làm lệch pha thải trừ cuối λ_z.\n"
            "- w_i = 1 / Y_obs (Tỷ lệ nghịch): Giả định phương sai sai số tỷ lệ bậc 1 với nồng độ (Poisson-like).\n"
            "- w_i = 1 / Y_obs² (Bình phương nghịch đảo): Giả định hệ số biến thiên CV% của phương pháp phân tích sinh học (HPLC/LC-MS/MS) "
            "là không đổi (proportional error model), tối thiểu hóa tổng bình phương sai số tương đối."
        ),
        "role_in_code": (
            "Chuyển đổi thành vector độ lệch chuẩn tương đối sigma truyền vào scipy.optimize.curve_fit(..., sigma=sigma) "
            "trong core/pk_models.py (sigma = 1 cho w=1; sigma = sqrt(C_obs) cho w=1/Y_obs; sigma = C_obs cho w=1/Y_obs^2) "
            "và tính WSS, AIC, BIC, WRES đồng bộ trong core/metrics.py."
        ),
        "impact_when_changed": (
            "Ảnh hưởng mạnh đến độ chính xác của hằng số tốc độ pha cuối (λ_z, β, γ), thời gian bán thải t_1/2,λz, AUC_0-∞ và Vdss, "
            "đồng thời làm thay đổi thang đo tuyệt đối của WSS, AIC và BIC."
        ),
        "conditions_and_warnings": (
            "⚠️ Tuyệt đối KHÔNG so sánh trực tiếp giá trị AIC hoặc WSS giữa hai lần chạy có trọng số w_i khác nhau "
            "(ví dụ AIC khi w=1 so với AIC khi w=1/Y), vì thang đo của WSS đã thay đổi. Chỉ dùng AIC để so sánh giữa "
            "mô hình 1, 2 và 3 ngăn trong CÙNG một chế độ trọng số."
        ),
        "related_glossary": "WSS",
        "related_learning": "SL_I2",
    },
    "unit_system": {
        "id": "param_unit_system",
        "name_vi": "Hệ đơn vị nhập liệu tham chiếu (Sidebar)",
        "name_en": "Input Dimensional & Unit Configuration",
        "state_key": "dose_unit / conc_unit / time_unit",
        "widget_key": "ui_du / ui_cu / ui_tu",
        "unit": "Liều: mg, g, µg, ng | Nồng độ: mg/L, µg/mL, ng/mL, µg/L, pg/mL, mg/dL | Thời gian: h, min",
        "valid_range": "Tự động quy đổi nội bộ về hệ chuẩn [mg, mg/L, h, L, L/h].",
        "definition": "Cấu hình đơn vị đo của bảng dữ liệu nồng độ – thời gian và liều dùng nhập ở Phân hệ 1.",
        "scientific_meaning": (
            "Đảm bảo tính đồng nhất thứ nguyên (Dimensional Homogeneity): mọi thông số xuất ra ở bảng kết quả "
            "(Vc [L], Vdss [L], CL [L/h], k_ij [h⁻¹], AUC [mg·h/L], c_δ(t) [L⁻¹]) đều được chuẩn hóa về hệ SI/dược động học chuẩn."
        ),
        "role_in_code": (
            "Hàm ensure_tab1_fitted() nhân cột thời gian với f_time_to_h, cột nồng độ với f_conc_to_mg_L và liều với f_dose_to_mg "
            "trước khi gọi fit_all_reference_models()."
        ),
        "impact_when_changed": (
            "Nếu đổi đơn vị ở Sidebar (ví dụ từ mg/L sang ng/mL với hệ số 0.001), ứng dụng sẽ đánh dấu kết quả cần cập nhật "
            "và quy đổi lại nồng độ chuẩn, dẫn đến Vc và CL tăng gấp 1000 lần nếu số liệu gốc trong bảng giữ nguyên."
        ),
        "conditions_and_warnings": (
            "💡 Lưu ý: 1 mg/L hoàn toàn tương đương với 1 µg/mL. Các bảng ở Phân hệ 2–6 dùng cố định đơn vị chuẩn mg, mg/L và h."
        ),
        "related_glossary": "Nồng độ (mg/L)",
        "related_learning": "SL_B1",
    },
}


# ==============================================================================
# 2. DỮ LIỆU MỤC C: CƠ SỞ KHOA HỌC (5 PHƯƠNG PHÁP CHUẨN HÓA 3.1 -> 3.5)
# ==============================================================================

TAB1_SCIENTIFIC_METHODS: List[Dict[str, Any]] = [
    {
        "id": "M1_LTI_UIR",
        "title": "Phương pháp 1: Lý thuyết Hệ thống Tuyến tính (LTI) & Thiết lập Hàm Đáp ứng Xung Đơn vị UIR c_δ(t)",
        "short_title": "1. Hệ thống LTI & Hàm UIR c_δ(t)",
        "overview": r"""
- **Mục đích của phương pháp:** Xác định **Hàm đáp ứng xung đơn vị (*Unit Impulse Response — UIR*, ký hiệu $c_{\delta}(t)$)** từ dữ liệu nồng độ – thời gian của thuốc tham chiếu (Tiêm tĩnh mạch nhanh IV Bolus, Truyền tĩnh mạch IV Infusion, hoặc Dung dịch uống Oral Solution).
- **Vai trò cốt lõi trong chuỗi phân tích IVIVC:**
  - Trong toàn bộ kiến trúc IVIVC Mức A (US FDA 1997), cơ thể con người được mô hình hóa như một hệ thống xử lý tín hiệu: **Đầu vào** là tốc độ hấp thu *in vivo* $R_{in}(t)$ từ dạng bào chế giải phóng kéo dài (ER/MR); **Đặc trưng hệ thống** là hàm $c_{\delta}(t)$ xác định tại Phân hệ 1; và **Đầu ra** là nồng độ huyết tương $C_{oral}(t)$.
  - Nếu không có hàm $c_{\delta}(t)$ (hoặc bộ tham số vi mô $V_c, k_{10}, k_{12}, k_{21}$ suy ra từ nó), ta **không thể thực hiện Giải chập Loo-Riegelman / Volterra-Tikhonov ở Phân hệ 2** để tìm đường cong hấp thu $\%F_{abs}(t)$, và **không thể thực hiện Tích chập dự đoán nồng độ $C_{pred}(t)$ ở Phân hệ 5, 6, 7**.
- **Phạm vi áp dụng & Các trường hợp không phù hợp:**
  - *Phạm vi áp dụng:* Các dược chất có dược động học phân bố và thải trừ **tuyến tính (bậc 1)** trong khoảng nồng độ điều trị; sử dụng dữ liệu trung bình hoặc dữ liệu cá thể đại diện từ nghiên cứu tham chiếu IV Bolus, IV Infusion hoặc Oral Solution / IR.
  - *Trường hợp KHÔNG phù hợp:*
    1. Dược chất có thải trừ bão hòa phi tuyến (động học Michaelis-Menten với $C_{max} \gtrsim K_m$, ví dụ phenytoin, ethanol, salicylat liều cao) hoặc gắn kết protein huyết tương bão hòa mạnh làm $V_c, CL$ biến thiên theo nồng độ.
    2. Dùng dạng viên nén giải phóng kéo dài (ER) hoặc hỗn dịch hấp thu chậm làm dữ liệu tham chiếu ở Phân hệ 1 (vì khi $k_a$ nhỏ hoặc giải phóng kéo dài, không thể bóc tách riêng đặc tính thải trừ hệ thống khỏi quá trình giải phóng).
""",
        "theory": r"""
- **Nguyên lý khoa học (Hệ thống Tuyến tính Bất biến theo Thời gian — LTI System):**
  - Một hệ thống dược động học được gọi là **Tuyến tính (*Linear*)** và **Bất biến theo thời gian (*Time-Invariant*)** khi thỏa mãn hai tiên đề:
    1. **Nguyên lý tỉ lệ & chồng chất (*Superposition & Homogeneity*):** Đáp ứng nồng độ với tổng nhiều liều hoặc tốc độ đầu vào bằng tổng các đáp ứng riêng lẻ: $C(t) = \int_0^t R_{in}(\tau) \cdot c_{\delta}(t - \tau)\,d\tau$.
    2. **Tính bất biến theo thời gian (*Stationarity*):** Các thông số sinh lý của cơ thể ($CL, V_c, k_{ij}$) không thay đổi theo thời điểm dùng thuốc (không có hiện tượng tự cảm ứng hay ức chế enzym phụ thuộc thời gian trong kỳ thử nghiệm).
- **Các giả định của mô hình:**
  - Mọi quá trình vận chuyển giữa các ngăn và đào thải thuốc ra khỏi ngăn trung tâm đều tuân theo động học bậc 1 tuyến tính.
  - Thuốc đào thải hoàn toàn qua ngăn trung tâm ($k_{10}$).
  - Với đường Truyền tĩnh mạch: tốc độ truyền $R_0 = D_{ref}/T_{inf}$ là hằng định (bậc 0) trong suốt khoảng $[0, T_{inf}]$.
  - Với Dung dịch uống: quá trình hấp thu tuân theo bậc 1 với hằng số tốc độ $k_a$ nhanh hơn hằng số thải trừ ($k_a > \lambda_i$) và thời gian trễ $T_{lag} = 0$.
- **Điều kiện áp dụng và giới hạn:**
  - Khi sử dụng **Dung dịch uống (Oral Solution)** làm tham chiếu thay cho IV (được FDA 1997 chấp nhận khi không có chế phẩm tiêm tĩnh mạch an toàn trên người), hàm $c_{\delta}(t)$ thu được thực chất đã nhân gộp với sinh khả dụng tuyệt đối của dung dịch uống ($F_{sol}$). Khi đó mọi phép giải chập ở Phân hệ 2 sẽ cho **phân suất hấp thu tương đối** so với dung dịch uống.
""",
        "equations": r"""
- **1. Phương trình định nghĩa Hàm Đáp ứng Xung Đơn vị $\text{UIR}(t) = c_{\delta}(t)$:**
  $$c_{\delta}(t) = \text{UIR}(t) = \sum_{i=1}^{n} c_i e^{-\lambda_i t} = \sum_{i=1}^{n} \frac{A_i}{D_{ref}} e^{-\lambda_i t} \quad (t \ge 0)$$
  - Trong đó:
    - $c_{\delta}(t)$: Hàm đáp ứng xung đơn vị, biểu thị nồng độ thuốc trong huyết tương tạo ra bởi $1\text{ mg}$ thuốc đưa tức thời vào ngăn trung tâm tại $t=0$. **Đơn vị chuẩn:** $\text{L}^{-1}$ (tương đương $(\text{mg/L})/\text{mg}$).
    - $n \in \{1, 2, 3\}$: Số ngăn của mô hình dược động học.
    - $A_i$: Hệ số biên độ vĩ mô (*macro-constant amplitude*) của pha thứ $i$ quy về trạng thái Bolus tương đương cùng liều $D_{ref}$ ($\text{mg/L}$).
    - $c_i = A_i / D_{ref}$: Hệ số biên độ chuẩn hóa theo đơn vị liều ($\text{L}^{-1}$).
    - $\lambda_i$: Hằng số tốc độ lai (*hybrid rate constant*) của pha thứ $i$ ($\text{h}^{-1}$), được sắp xếp giảm dần $\lambda_1 > \lambda_2 > \dots > \lambda_n > 0$ (tương ứng $\alpha > \beta > \gamma$).
    - $D_{ref}$: Liều tham chiếu đã quy đổi về đơn vị chuẩn ($\text{mg}$).

- **2. Phương trình nồng độ $C(t)$ theo từng đường dùng tham chiếu (Khử động học đầu vào):**
  - **Đường Tiêm tĩnh mạch nhanh (IV Bolus — Hàm `eval_polyexp_iv_bolus`):**
    $$C(t) = \sum_{i=1}^{n} A_i e^{-\lambda_i t}$$
  - **Đường Truyền tĩnh mạch (IV Infusion trong thời gian $T_{inf}$ — Hàm `eval_polyexp_iv_infusion`):**
    - *Trong giai đoạn đang truyền ($0 \le t \le T_{inf}$):*
      $$C(t) = \sum_{i=1}^{n} \frac{A_i}{\lambda_i T_{inf}} \left(1 - e^{-\lambda_i t}\right)$$
    - *Trong giai đoạn sau khi ngắt truyền ($t > T_{inf}$):*
      $$C(t) = \sum_{i=1}^{n} \frac{A_i}{\lambda_i T_{inf}} \left(1 - e^{-\lambda_i T_{inf}}\right) e^{-\lambda_i (t - T_{inf})}$$
    - *Dạng gộp tổng quát cho mọi $t \ge 0$:*
      $$C(t) = \sum_{i=1}^{n} \frac{A_i}{\lambda_i T_{inf}} \left(1 - e^{-\lambda_i \min(t,\, T_{inf})}\right) e^{-\lambda_i \max(0,\, t - T_{inf})}$$
    *(Ý nghĩa khoa học: Do tham số $A_i$ trong phương trình đã được đặt là biên độ Bolus tương đương $A_i = D_{ref} \cdot c_i$, khi khớp hàm này với dữ liệu truyền tĩnh mạch, thuật toán tự động tách bỏ ảnh hưởng của $T_{inf}$ để trả về đúng $A_i$ của xung Dirac!)*
  - **Đường Dung dịch uống (Oral Solution hấp thu bậc 1 với $k_a$ — Hàm `eval_polyexp_oral_solution`):**
    $$C(t) = \sum_{i=1}^{n} A_i \frac{k_a}{k_a - \lambda_i} \left(e^{-\lambda_i t} - e^{-k_a t}\right) \quad (t > 0)$$

- **3. Phân biệt Phương trình Lý thuyết và Công thức Triển khai Thực tế trong Ứng dụng:**
  | Khía cạnh | Phương trình Lý thuyết Chuẩn | Triển khai Thực tế trong `core/pk_models.py` |
  | :--- | :--- | :--- |
  | **Xử lý điểm suy biến $k_a = \lambda_i$ (Oral Solution)** | Lấy giới hạn L'Hôpital: $\lim_{k_a \to \lambda_i} \frac{k_a}{k_a - \lambda_i}(e^{-\lambda_i t} - e^{-k_a t}) = \lambda_i t e^{-\lambda_i t}$. | Khi $|k_a - \lambda_i| < 10^{-4}$, mã nguồn dịch nhẹ $\lambda_i \leftarrow k_a - 10^{-4}$ để tránh chia cho $0$ và giữ tính liên tục số học. |
  | **Thời gian trễ $T_{lag}$ cho Oral Solution** | Lý thuyết có thể có $T_{lag} \ge 0$ với dịch thời gian hiệu dụng $\Delta t = \max(t - T_{lag}, 0)$. | Khi chọn đường dùng Dung dịch uống / IR ở Phân hệ 1, giao diện cung cấp nút gạt `Có thời gian trễ T_lag` (`iv_use_tlag`): mặc định tắt ($T_{lag} = 0$, $p = 2n + 1$), khi bật sẽ ước lượng đồng thời $k_a$ và $T_{lag}$ ($p = 2n + 2$) rồi khử cả hai để trích xuất hàm $c_{\delta}(t)$. |
  | **Sinh khả dụng $F_{sol}$ của Dung dịch uống** | $A_i = F_{sol} \cdot D_{ref} \cdot c_i \implies c_i = \frac{A_i}{F_{sol} D_{ref}}$. | Mã nguồn tính $c_i = A_i / D_{ref}$ (tương đương quy ước $F_{sol} = 1.0$, thiết lập thang chuẩn sinh khả dụng tương đối). |
""",
        "usage_guide": r"""
- **Khi nào chọn từng đường dùng trên giao diện Phân hệ 1:**
  1. Chọn `Tiêm tĩnh mạch nhanh (IV Bolus)` khi dữ liệu lấy từ nghiên cứu tiêm tĩnh mạch trực tiếp trong thời gian rất ngắn ($< 1 - 2$ phút).
  2. Chọn `Truyền tĩnh mạch (IV Infusion)` khi thuốc được truyền qua bơm tiêm điện hoặc dịch truyền trong khoảng thời gian xác định $T_{inf}$ (ví dụ $0.5\text{ h}, 1.0\text{ h}, 2.0\text{ h}$), đồng thời nhập chính xác giá trị `Thời gian truyền T_inf (h)`.
  3. Chọn `Dung dịch uống / Giải phóng ngay (Oral Solution / IR)` khi chỉ có dữ liệu dung dịch uống hoặc viên IR hấp thu nhanh.
- **Thao tác khóa mô hình:** Sau khi kiểm tra bảng xếp hạng 3 mô hình ngăn và đồ thị, chọn số ngăn tại nút radio và nhấn `🔒 Khóa Mô hình Đang chọn làm Hàm Tham chiếu UIR(t)`. Công thức $c_{\delta}(t)$ cụ thể sẽ hiển thị ngay trong khung màu xanh lá bên phải.
""",
        "example": r"""
- **Ví dụ minh họa kiểm chứng được (Bộ dữ liệu mẫu chuẩn Ground-Truth IV Bolus trong `data/sample_datasets.py`):**
  - *Giả định mô phỏng:* Thuốc tiêm tĩnh mạch nhanh (IV Bolus) liều $D_{ref} = 100\text{ mg}$ tuân theo mô hình 2 ngăn tuyến tính có thông số gốc:
    $$V_c = 10.0\text{ L}, \quad k_{10} = 0.25\text{ h}^{-1}, \quad k_{12} = 0.40\text{ h}^{-1}, \quad k_{21} = 0.30\text{ h}^{-1}$$
  - *Tính toán kiểm chứng:*
    - Tổng và tích hằng số tốc độ lai: $\lambda_1 + \lambda_2 = 0.25 + 0.40 + 0.30 = 0.95\text{ h}^{-1}$; $\lambda_1 \lambda_2 = 0.25 \times 0.30 = 0.075\text{ h}^{-2}$.
    - Giải phương trình bậc hai $s^2 - 0.95s + 0.075 = 0$:
      $$\lambda_1 = \alpha = 0.8623\text{ h}^{-1}, \quad \lambda_2 = \beta = 0.0870\text{ h}^{-1}$$
    - Biên độ chuẩn hóa đơn vị liều:
      $$c_1 = \frac{\lambda_1 - k_{21}}{V_c(\lambda_1 - \lambda_2)} = \frac{0.8623 - 0.30}{10 \times (0.8623 - 0.0870)} = 0.07253\text{ L}^{-1} \implies A_1 = 7.253\text{ mg/L}$$
      $$c_2 = \frac{k_{21} - \lambda_2}{V_c(\lambda_1 - \lambda_2)} = \frac{0.30 - 0.0870}{10 \times (0.8623 - 0.0870)} = 0.02747\text{ L}^{-1} \implies A_2 = 2.747\text{ mg/L}$$
    - Hàm đáp ứng xung đơn vị khóa tại Phân hệ 1:
      $$c_{\delta}(t) = 0.0725\,e^{-0.8623 t} + 0.0275\,e^{-0.0870 t}\ \left(\text{L}^{-1}\right)$$
    - Kiểm tra tổng biên độ tại $t = 0$: $c_{\delta}(0) = 0.07253 + 0.02747 = 0.1000\text{ L}^{-1} = 1 / V_c$, hoàn toàn khớp với $V_c = 10.0\text{ L}$!
""",
        "diagram_fn": "route_uir",
    },
    {
        "id": "M2_COMPARTMENT_VIETE",
        "title": "Phương pháp 2: Mô hình Dược động học Đa Ngăn (1, 2, 3 Ngăn Hình sao) & Quy đổi Vĩ mô – Vi mô theo Định lý Viète",
        "short_title": "2. Mô hình 1–3 Ngăn & Quy đổi Viète",
        "overview": r"""
- **Mục đích của phương pháp:** Biểu diễn cơ thể thành hệ thống gồm 1, 2 hoặc 3 ngăn động học nối tiếp hình sao (*Mammillary Compartmental System*), từ đó quy đổi các tham số thực nghiệm đọc từ đường cong nồng độ – thời gian (tham số vĩ mô / *Macro-constants*: $A_i, \lambda_i$) sang các thông số đặc trưng cho quá trình sinh lý (tham số vi mô / *Micro-constants*: $k_{10}, k_{12}, k_{21}, k_{13}, k_{31}$, thể tích $V_c, V_{p1}, V_{p2}, V_{dss}$ và độ thanh thải $CL$).
- **Vai trò trong IVIVC:**
  - Phương pháp giải chập **Wagner-Nelson** (Phân hệ 2) cần hằng số thải trừ $k_{10}$ của mô hình 1 ngăn.
  - Phương pháp giải chập **Loo-Riegelman / Proost (1985)** (Phân hệ 2) bắt buộc phải có bộ 3 hằng số vi mô $(k_{10}, k_{12}, k_{21})$ và $V_c$ của mô hình 2 ngăn để tính lượng thuốc phân bố vào ngăn ngoại vi $X_p(t)/V_c$.
  - Phương pháp **Giải chập số học Volterra – Tikhonov** (Phân hệ 2) và **Tích chập** (Phân hệ 5, 6, 7) sử dụng trực tiếp các cặp $(A_i, \lambda_i)$ cho cả 1, 2 hoặc 3 ngăn.
- **Phạm vi áp dụng & Trường hợp không phù hợp:**
  - Áp dụng cho hệ thống ngăn hình sao tuyến tính với thải trừ duy nhất từ ngăn trung tâm.
  - Không áp dụng cho mô hình chuỗi (*catenary model* — các ngăn nối tiếp dạng chuỗi thẳng) hoặc khi thuốc bị chuyển hóa/thải trừ trực tiếp đáng kể tại mô ngoại vi mà không quay về ngăn trung tâm.
""",
        "theory": r"""
- **Nguyên lý khoa học & Ý nghĩa sinh lý của các ngăn:**
  - **Mô hình 1 ngăn ($n=1$):** Toàn bộ cơ thể được coi là một ngăn trung tâm đồng nhất ($V_c$). Thuốc phân bố tức thời khắp cơ thể; nồng độ giảm theo một pha hàm mũ duy nhất ($\lambda_1 = k_{10}$).
  - **Mô hình 2 ngăn ($n=2$):** Gồm **Ngăn trung tâm ($V_c$)** (máu và các tạng tưới máu dồi dào: tim, gan, thận, phổi, não) và **Ngăn ngoại vi nông ($V_{p1}$)** (cơ vân, da, mô liên kết). Quá trình phân bố diễn ra qua cặp hằng số tốc độ $k_{12}$ (ra mô) và $k_{21}$ (về máu). Tạo ra 2 pha: pha phân bố nhanh ($\alpha = \lambda_1$) và pha thải trừ cuối ($\beta = \lambda_2$).
  - **Mô hình 3 ngăn ($n=3$):** Bổ sung thêm **Ngăn ngoại vi sâu ($V_{p2}$)** (mô mỡ, xương, hoặc nơi thuốc gắn kết nội bào rất chặt chẽ) trao đổi với ngăn trung tâm qua cặp $k_{13}, k_{31}$. Tạo ra 3 pha: phân bố nhanh ($\alpha = \lambda_1$), phân bố trung gian ($\beta = \lambda_2$), và thải trừ cuối chậm ($\gamma = \lambda_3$).
- **Cơ sở toán học (Biến đổi Laplace & Định lý Viète):**
  - Giải hệ phương trình vi phân tuyến tính cấp $n$ bằng phép biến đổi Laplace dẫn đến hàm truyền đạt dạng phân thức hữu tỷ có mẫu số là đa thức đặc trưng bậc $n$: $P(s) = \prod_{i=1}^n (s + \lambda_i) = 0$.
  - Khai triển đa thức đặc trưng và đồng nhất hệ số theo Định lý Viète kết hợp phân tích phân thức tối giản (*Heaviside partial fraction expansion*) cho phép thiết lập hệ phương trình đại số tường minh để tính ngược $(k_{ij})$ từ $(A_i, \lambda_i)$.
""",
        "equations": r"""
- **1. Các thông số hệ thống tổng quát cho mọi số ngăn $n \in \{1, 2, 3\}$ (Hàm `convert_macro_to_micro`):**
  $$C_0 = \sum_{i=1}^{n} A_i \ (\text{mg/L}) \quad \Longrightarrow \quad V_c = \frac{D_{ref}}{C_0} \ (\text{L})$$
  $$AUC_{0-\infty} = \int_0^\infty C(t)\,dt = \sum_{i=1}^{n} \frac{A_i}{\lambda_i} \ (\text{mg}\cdot\text{h/L}) \quad \Longrightarrow \quad CL = \frac{D_{ref}}{AUC_{0-\infty}} \ (\text{L/h})$$
  $$AUMC_{0-\infty} = \int_0^\infty t\cdot C(t)\,dt = \sum_{i=1}^{n} \frac{A_i}{\lambda_i^2} \ (\text{mg}\cdot\text{h}^2/\text{L}) \quad \Longrightarrow \quad MRT_{IV} = \frac{AUMC_{0-\infty}}{AUC_{0-\infty}} \ (\text{h})$$
  $$V_{dss} = CL \times MRT_{IV} = V_c + \sum_{j=1}^{n-1} V_{pj} \ (\text{L}) \quad ; \quad t_{1/2,\lambda_z} = \frac{\ln 2}{\lambda_n} \approx \frac{0.69315}{\lambda_n} \ (\text{h})$$

- **2. Công thức quy đổi sang Hằng số Vi mô ($k_{ij}$) theo từng mô hình ngăn:**
  - **Mô hình 1 Ngăn ($n = 1$, $p = 2$ tham số: $A_1, \lambda_1$):**
    $$k_{10} = \frac{CL}{V_c} = \lambda_1 \quad ; \quad k_{12} = k_{21} = k_{13} = k_{31} = 0 \quad ; \quad V_{dss} = V_c$$
  - **Mô hình 2 Ngăn ($n = 2$, $p = 4$ tham số: $A_1, \lambda_1, A_2, \lambda_2$ với $\lambda_1 > \lambda_2$):**
    $$k_{21} = \frac{A_1 \lambda_2 + A_2 \lambda_1}{A_1 + A_2} \quad ; \quad k_{10} = \frac{\lambda_1 \lambda_2}{k_{21}} \quad ; \quad k_{12} = (\lambda_1 + \lambda_2) - k_{21} - k_{10}$$
    $$V_{p1} = V_c \frac{k_{12}}{k_{21}} \quad ; \quad V_{dss} = V_c + V_{p1} = V_c \left(1 + \frac{k_{12}}{k_{21}}\right)$$
  - **Mô hình 3 Ngăn ($n = 3$, $p = 6$ tham số: $A_1, \lambda_1, A_2, \lambda_2, A_3, \lambda_3$ với $\lambda_1 > \lambda_2 > \lambda_3$):**
    - Đặt biên độ chuẩn hóa $f_i = \frac{A_i}{C_0}$ ($\sum_{i=1}^3 f_i = 1$). Tính hai tổng đối xứng:
      $$b_{\text{sum}} = f_1(\lambda_2 + \lambda_3) + f_2(\lambda_1 + \lambda_3) + f_3(\lambda_1 + \lambda_2)$$
      $$c_{\text{prod}} = f_1 \lambda_2 \lambda_3 + f_2 \lambda_1 \lambda_3 + f_3 \lambda_1 \lambda_2$$
    - Hai hằng số tái phân bố từ ngăn ngoại vi về ngăn trung tâm ($k_{21} \ge k_{31}$) là hai nghiệm của phương trình bậc hai $k^2 - b_{\text{sum}} k + c_{\text{prod}} = 0$:
      $$k_{21} = \frac{1}{2}\left(b_{\text{sum}} + \sqrt{\max(b_{\text{sum}}^2 - 4c_{\text{prod}},\, 0)}\right) \quad ; \quad k_{31} = \frac{1}{2}\left(b_{\text{sum}} - \sqrt{\max(b_{\text{sum}}^2 - 4c_{\text{prod}},\, 0)}\right)$$
    - Từ đó suy ra $k_{10}, k_{12}, k_{13}$ và thể tích 2 ngăn ngoại vi:
      $$k_{10} = \frac{\lambda_1 \lambda_2 \lambda_3}{k_{21} k_{31}} \quad ; \quad k_{12} = \frac{k_{21}^2 - k_{21}(S_1 - k_{10} - k_{31}) + (S_2 - k_{10}(k_{21}+k_{31}) - k_{21}k_{31})}{k_{31} - k_{21}}$$
      $$k_{13} = S_1 - k_{10} - k_{21} - k_{31} - k_{12} \quad (\text{với } S_1 = \sum \lambda_i,\ S_2 = \lambda_1\lambda_2 + \lambda_1\lambda_3 + \lambda_2\lambda_3)$$
      $$V_{p1} = V_c \frac{k_{12}}{k_{21}} \quad ; \quad V_{p2} = V_c \frac{k_{13}}{k_{31}} \quad ; \quad V_{dss} = V_c + V_{p1} + V_{p2}$$

- **3. Phân biệt Phương trình Lý thuyết và Triển khai trong Mã nguồn:**
  - Trong `core/pk_models.py`, các biểu thức căn bậc hai và hiệu số khi tính $k_{31}, k_{12}, k_{13}$ đều được bảo vệ bằng hàm `max(..., 0.0)` hoặc `max(..., 1e-5)` để tránh căn số âm do sai số làm tròn số học dấu chấm động khi 2 pha gần trùng nhau ($\lambda_2 \approx \lambda_3$).
  - Bảng tóm tắt trên giao diện hiển thị đại diện $k_{10}, k_{12}, k_{21}$ để giữ bảng gọn gàng; toàn bộ $k_{13}, k_{31}, V_{p1}, V_{p2}$ vẫn được lưu đầy đủ trong `locked_uir_model["pk_params"]`.
""",
        "usage_guide": r"""
- **Cách kiểm tra tính hợp lý sinh lý của kết quả quy đổi:**
  1. Kiểm tra bất đẳng thức thứ bậc bắt buộc của mô hình 2 ngăn: $\lambda_1 (\alpha) > k_{12} + k_{21} > k_{10} > \lambda_2 (\beta) > 0$ và $V_c < V_{dss} < V_{d,\beta}$.
  2. Nếu ở mô hình 3 ngăn bạn thấy $k_{12} \approx 0$ hoặc $\lambda_2 \approx \lambda_3$, đó là dấu hiệu rõ ràng cho thấy dữ liệu thực chất chỉ có 2 ngăn và mô hình 3 ngăn đang bị dư thừa tham số (*over-parameterized*).
""",
        "example": r"""
- **Ví dụ minh họa kiểm chứng được (Quy đổi ngược từ Macro sang Micro trên dữ liệu 2 ngăn):**
  - Giả sử khớp mô hình 2 ngăn với liều $D_{ref} = 100\text{ mg}$ thu được:
    $$A_1 = 7.253\text{ mg/L},\ \lambda_1 = 0.8623\text{ h}^{-1} \quad ; \quad A_2 = 2.747\text{ mg/L},\ \lambda_2 = 0.0870\text{ h}^{-1}$$
  - Áp dụng công thức Viète trong `convert_macro_to_micro`:
    - $C_0 = 7.253 + 2.747 = 10.00\text{ mg/L} \implies V_c = 100 / 10.00 = 10.00\text{ L}$.
    - $k_{21} = \frac{7.253(0.0870) + 2.747(0.8623)}{10.00} = \frac{0.6310 + 2.3687}{10.00} = 0.3000\text{ h}^{-1}$.
    - $k_{10} = \frac{0.8623 \times 0.0870}{0.3000} = \frac{0.07502}{0.3000} = 0.2500\text{ h}^{-1}$.
    - $k_{12} = (0.8623 + 0.0870) - 0.3000 - 0.2500 = 0.9493 - 0.5500 = 0.4000\text{ h}^{-1}$.
    - $V_{p1} = 10.00 \times \frac{0.4000}{0.3000} = 13.33\text{ L} \implies V_{dss} = 10.00 + 13.33 = 23.33\text{ L}$.
    - $CL = k_{10} \times V_c = 0.2500 \times 10.00 = 2.500\text{ L/h}$.
    - $AUC_{0-\infty} = \frac{7.253}{0.8623} + \frac{2.747}{0.0870} = 8.411 + 31.575 = 40.00\text{ mg}\cdot\text{h/L}$ (khớp chính xác $D_{ref}/CL = 100/2.5 = 40.00$).
""",
        "diagram_fn": "volumes_clearance",
    },
    {
        "id": "M3_FEATHERING",
        "title": "Phương pháp 3: Tách phần dư (Method of Residuals / Feathering) – Hộp trắng Toán học Khởi tạo Tham số",
        "short_title": "3. Tách phần dư (Feathering)",
        "overview": r"""
- **Mục đích của phương pháp:** Bóc tách tuần tự đường cong đa mũ $C(t) = \sum_{i=1}^n A_i e^{-\lambda_i t}$ thành từng đường thẳng riêng biệt trên thang bán lôgarit ($\ln C$ theo $t$), bắt đầu từ pha thải trừ cuối chậm nhất ($\lambda_z$) ngược về các pha phân bố nhanh hơn ($\lambda_1$).
- **Vai trò trong Phân hệ 1:**
  1. **Cung cấp vector tham số khởi tạo thông minh ($p_0$)** cho thuật toán tối ưu hóa phi tuyến (`scipy.optimize.curve_fit`), giúp thuật toán hội tụ nhanh vào cực tiểu toàn cục và tránh bị kẹt tại các cực tiểu địa phương vô nghĩa sinh lý.
  2. **Đóng vai trò "Hộp trắng Toán học" (*Mathematical White-Box*)** thông qua bảng tính chi tiết từng bước để người học hiểu rõ cơ chế bóc tách các pha động học.
- **Phạm vi áp dụng & Giới hạn:**
  - Đạt độ chính xác cao khi các hằng số tốc độ cách biệt rõ rệt (quy tắc thực nghiệm: $\lambda_1 / \lambda_2 \ge 3$) và có ít nhất 3–4 điểm mẫu ở pha thải trừ cuối.
  - Khi dữ liệu có pha hấp thu (Oral Solution) hoặc pha truyền (IV Infusion), các điểm đầu kỳ có nồng độ thấp hơn đường ngoại suy pha cuối ($R_1 \le 0$); do đó chỉ dùng Feathering làm giá trị khởi tạo $p_0$, còn nghiệm cuối cùng phải do thuật toán hồi quy phi tuyến WNLS quyết định.
""",
        "theory": r"""
- **Nguyên lý khoa học:**
  - Giả sử nồng độ tuân theo mô hình 2 ngăn: $C(t) = A_1 e^{-\lambda_1 t} + A_z e^{-\lambda_z t}$ với $\lambda_1 \gg \lambda_z > 0$.
  - Khi thời gian $t$ đủ lớn (ở pha thải trừ cuối), thành phần phân bố nhanh $A_1 e^{-\lambda_1 t} \to 0$ nhanh hơn rất nhiều so với $A_z e^{-\lambda_z t}$. Do đó ở vùng đuôi đường cong:
    $$C(t) \approx C_{\text{cuối}}(t) = A_z e^{-\lambda_z t} \Longleftrightarrow \ln C(t) \approx \ln A_z - \lambda_z t$$
  - Hồi quy tuyến tính $\ln C(t)$ theo $t$ trên các điểm cuối cho phép xác định độ dốc $-\lambda_z$ và tung độ gốc $\ln A_z$.
  - Phóng chiếu ngược (*back-extrapolate*) hàm $C_{\text{cuối}}(t) = A_z e^{-\lambda_z t}$ về các thời điểm sớm ở đầu kỳ và lấy hiệu số:
    $$R_1(t) = C_{obs}(t) - C_{\text{cuối}}(t) \approx A_1 e^{-\lambda_1 t}$$
  - Lấy lôgarit tự nhiên $\ln R_1(t) = \ln A_1 - \lambda_1 t$ trên các điểm đầu có $R_1(t) > 0$ và hồi quy tuyến tính lần thứ hai để tìm $(\lambda_1, A_1)$.
""",
        "equations": r"""
- **Hệ phương trình thực hiện trong `feathering_initial_guess` (`core/pk_models.py`):**
  1. **Lọc dữ liệu dương:** Chỉ giữ các điểm có $t > 0$ và $C_{obs} > 0$ (số điểm $N_{pos} \ge 3$).
  2. **Bước 1 — Bóc tách pha cuối ($\lambda_z, A_z$):**
     - Số điểm cuối được chọn tự động: $n_{\text{tail}} = \min\!\left(\max(3,\, \lfloor N_{pos}/3 \rfloor),\, N_{pos}\right)$.
     - Hồi quy bình phương tối thiểu thông thường (OLS) trên $n_{\text{tail}}$ điểm cuối:
       $$\ln C_{obs}(t_k) = \text{intercept}_z + \text{slope}_z \cdot t_k \implies \lambda_z = \max(-\text{slope}_z,\, 0.02)\ (\text{h}^{-1}), \quad A_z = e^{\text{intercept}_z}\ (\text{mg/L})$$
     - Tính nồng độ ngoại suy pha cuối và Phần dư bậc 1 trên toàn bộ các mốc $t > 0$:
       $$C_{\text{ngoại suy pha cuối}}(t) = A_z e^{-\lambda_z t} \quad ; \quad R_1(t) = C_{obs}(t) - C_{\text{ngoại suy pha cuối}}(t)$$
  3. **Bước 2 — Bóc tách pha phân bố ($\lambda_1, A_1$) cho mô hình 2 và 3 ngăn:**
     - Lọc các điểm đầu kỳ thỏa mãn $t < t_{\text{tail}}[0]$ và $R_1(t) > 10^{-4}\text{ mg/L}$.
     - Nếu có từ 2 điểm trở lên, hồi quy tuyến tính $\ln R_1(t)$ theo $t$:
       $$\lambda_1 = \max(-\text{slope}_1,\, 2.2\lambda_z), \quad A_1 = e^{\text{intercept}_1}, \quad R_{1,\text{ngoại suy}}(t) = A_1 e^{-\lambda_1 t}$$
     - Nếu có ít hơn 2 điểm dương (ví dụ khi truyền tĩnh mạch dài), dùng công thức dự phòng: $\lambda_1 = 4.5\lambda_z$ và $A_1 = \max(C_{obs}(t_1) - A_z,\, 0.5 A_z)$.
  4. **Bước 3 — Phần dư bậc 2 ($R_2$) và Khởi tạo mô hình 3 ngăn:**
     - Tính cột phần dư bậc 2: $R_2(t) = R_1(t) - R_{1,\text{ngoại suy}}(t)$.
     - Để đảm bảo tính ổn định số học không bị nhiễu bởi sai số tích lũy khi lấy log lần 3, ứng dụng khởi tạo bộ 3 ngăn bằng quy tắc tách tỷ lệ từ $(A_1, \lambda_1)$:
       $$A_{\text{fast}} = 0.65 A_1,\ \lambda_{\text{fast}} = 2.2 \lambda_1 \quad ; \quad A_{\text{mid}} = 0.35 A_1,\ \lambda_{\text{mid}} = \max(0.65 \lambda_1,\, 2.0 \lambda_z)$$
""",
        "usage_guide": r"""
- **Cách đọc Bảng Tách phần dư Feathering ở cuối Phân hệ 1:**
  - Mở mục `🔍 Xem bảng tính chi tiết từng bước: Tách phần dư (Feathering / Method of Residuals - Hộp trắng Toán học)`.
  - Quan sát cột `Phần dư bậc 1 (R1 = C_obs - C_cuối)`:
    - Ở các thời điểm đầu ($t = 0.25, 0.5, 1, 2\text{ h}$): $R_1(t)$ có giá trị dương lớn và giảm dần nhanh chóng về $0$ — đây chính là lượng nồng độ thuộc về pha phân bố mô.
    - Ở các thời điểm cuối ($t \ge 8\text{ h}$): $R_1(t) \approx 0$ vì lúc này quá trình phân bố đã đạt cân bằng giả định và nồng độ thực nghiệm nằm ngay trên đường ngoại suy pha cuối.
""",
        "example": r"""
- **Ví dụ minh họa kiểm chứng được trên Bảng Feathering của dữ liệu mẫu IV Bolus:**
  - Tại $t = 0.25\text{ h}$: $C_{obs} = 8.4810\text{ mg/L}$, $\ln(C_{obs}) = 2.1378$.
  - Ngoại suy từ các điểm cuối thu được $C_{\text{ngoại suy pha cuối}}(0.25) \approx 2.688\text{ mg/L}$.
  - Phần dư bậc 1 tại $t = 0.25\text{ h}$: $R_1(0.25) = 8.4810 - 2.688 = 5.793\text{ mg/L}$ (phản ánh nồng độ ở pha phân bố nhanh $\alpha$).
  - Trong khi đó tại $t = 24.0\text{ h}$: $C_{obs} = 0.3400\text{ mg/L}$ và $C_{\text{ngoại suy pha cuối}}(24.0) \approx 0.340\text{ mg/L} \implies R_1(24.0) \approx 0.000\text{ mg/L}$.
""",
        "diagram_fn": "feathering",
    },
    {
        "id": "M4_WNLS_GOF",
        "title": "Phương pháp 4: Tối ưu hóa Bình phương Tối thiểu Phi tuyến có Trọng số (WNLS) & Tiêu chuẩn Đánh giá Mô hình (GOF)",
        "short_title": "4. Tối ưu WNLS, Trọng số & AIC/BIC",
        "overview": r"""
- **Mục đích của phương pháp:** Tinh chỉnh đồng thời toàn bộ vector tham số $\boldsymbol{\theta}$ của mô hình 1, 2 và 3 ngăn sao cho tổng bình phương sai số có trọng số ($WSS$) đạt giá trị nhỏ nhất trên miền ràng buộc vật lý ($\boldsymbol{\theta} > \mathbf{0}$), sau đó sử dụng các chỉ số thống kê ($WSS, R^2, R^2_{adj}, AIC, BIC$) và đồ thị phần dư có trọng số ($WRES$) để chọn mô hình tối ưu.
- **Vai trò trong Phân hệ 1:**
  - Khắc phục sai số tích lũy từng bước của phương pháp đồ thị Feathering.
  - Tự động đề xuất cấu trúc ngăn tối ưu (`best_n_comp`) có chỉ số $AIC$ nhỏ nhất theo **Nguyên lý Tiết kiệm Tham số (*Principle of Parsimony*)**.
""",
        "theory": r"""
- **Nguyên lý thuật toán tối ưu hóa (`scipy.optimize.curve_fit` với `bounds`):**
  - Do tất cả biên độ $A_i$ và hằng số tốc độ $\lambda_i, k_a$ đều có giới hạn dưới dương ($10^{-5}$) và giới hạn trên hữu hạn, `scipy.optimize.curve_fit` sử dụng thuật toán **Trust-Region Reflective (`trf`)** với tối đa `maxfev = 25000` bước lặp, xuất phát từ vector khởi tạo $p_0$ của bước Feathering.
- **Cơ sở lý thuyết của Trọng số Hồi quy ($w_i$) và Phương sai Sai số Sinh học:**
  - Nồng độ thuốc trong huyết tương sau tiêm tĩnh mạch thường giảm qua 2–3 bậc độ lớn (ví dụ từ $10\text{ mg/L}$ xuống $0.05\text{ mg/L}$).
  - Các phương pháp phân tích sinh học (HPLC, LC-MS/MS) có sai số tương đối ($\%CV$) xấp xỉ không đổi, nghĩa là độ lệch chuẩn tuyệt đối của phép đo tỷ lệ thuận với nồng độ: $\sigma_i \propto C_i \implies \text{Var}(\varepsilon_i) = \sigma_i^2 \propto C_i^2$.
  - Theo định lý Gauss-Markov mở rộng cho hồi quy phi tuyến, ước lượng có phương sai tối thiểu đạt được khi trọng số $w_i$ tỷ lệ nghịch với phương sai sai số: $w_i \propto 1/\sigma_i^2$.
""",
        "equations": r"""
- **1. Hàm mục tiêu Tổng bình phương sai số có trọng số ($WSS$) và Phần dư có trọng số ($WRES$):**
  $$WSS(\boldsymbol{\theta}) = \sum_{i=1}^{N} w_i \left(C_{obs,i} - C_{pred}(t_i, \boldsymbol{\theta})\right)^2 \longrightarrow \min_{\boldsymbol{\theta}}$$
  $$WRES_i = \sqrt{w_i} \left(C_{obs,i} - C_{pred,i}\right)$$
  - Trong đó:
    - Với trọng số đồng nhất: $w_i = 1 \implies WRES_i = C_{obs,i} - C_{pred,i}$ (đơn vị: $\text{mg/L}$).
    - Với trọng số tỷ lệ nghịch nồng độ: $w_i = \frac{1}{\max(|C_{obs,i}|, \varepsilon)} \implies WRES_i = \frac{C_{obs,i} - C_{pred,i}}{\sqrt{C_{obs,i}}}$.
    - Với trọng số bình phương nghịch đảo: $w_i = \frac{1}{\max(|C_{obs,i}|, \varepsilon)^2} \implies WRES_i = \frac{C_{obs,i} - C_{pred,i}}{C_{obs,i}}$ (sai số tương đối không thứ nguyên).

- **2. Hệ số xác định ($R^2$) và Hệ số xác định hiệu chỉnh ($R^2_{adj}$) trong `core/metrics.py`:**
  $$SSR = \sum_{i=1}^{N} \left(C_{obs,i} - C_{pred,i}\right)^2 \quad ; \quad SST = \sum_{i=1}^{N} \left(C_{obs,i} - \bar{C}_{obs}\right)^2$$
  $$R^2 = 1 - \frac{SSR}{SST} \quad ; \quad R^2_{adj} = 1 - \frac{(1 - R^2)(N - 1)}{N - p - 1} \quad (\text{khi } N > p + 1)$$

- **3. Tiêu chuẩn Thông tin Akaike ($AIC$) và Tiêu chuẩn Thông tin Bayes ($BIC / \text{Schwarz}$):**
  $$AIC = N \ln(WSS) + 2p \quad ; \quad BIC = N \ln(WSS) + p \ln(N)$$
  - Trong đó $N$ là số điểm dữ liệu hợp lệ ($t \ge 0, C > 0$) và $p$ là số tham số tự do của mô hình ($p = 2, 4, 6$ cho IV Bolus/Infusion 1, 2, 3 ngăn; $p = 3, 5, 7$ hoặc $4, 6, 8$ cho Oral Solution 1, 2, 3 ngăn).

- **4. Sai số Chuẩn Tiệm cận ($\text{SE}$), Hệ số Biến thiên Tương đối ($\%CV / \%RSE$), Khoảng Tin cậy 95% và Phương pháp Delta Đa biến:**
  - Từ ma trận hiệp phương sai tiệm cận $\mathbf{\Sigma}_{\hat{\boldsymbol{\theta}}} = \text{pcov}$ của thuật toán `scipy.optimize.curve_fit`, sai số chuẩn và $\%CV$ của tham số vĩ mô $\hat{\theta}_j \in \{A_i, \lambda_i, k_a, T_{lag}\}$ được tính bởi:
    $$\text{SE}(\hat{\theta}_j) = \sqrt{(\text{pcov})_{jj}}, \quad \%CV(\hat{\theta}_j) = \%RSE(\hat{\theta}_j) = \frac{\text{SE}(\hat{\theta}_j)}{|\hat{\theta}_j|} \times 100\%, \quad 95\%\text{ CI} = \hat{\theta}_j \pm t_{0.975,\, N-p} \cdot \text{SE}(\hat{\theta}_j)$$
  - Đối với vector thông số vi mô và sơ cấp suy dẫn $\mathbf{g}(\boldsymbol{\theta}) = [V_c, V_{dss}, CL, k_{10}, k_{12}, k_{21}, k_{13}, k_{31}, t_{1/2,\lambda_z}, AUC_{0-\infty}, MRT_{IV}]^T$, ma trận hiệp phương sai tiệm cận được truyền sai số qua **Phương pháp Delta Đa biến (*Multivariate Delta Method*)** với ma trận Jacobian sai phân trung tâm $\mathbf{J}_g = \frac{\partial \mathbf{g}}{\partial \boldsymbol{\theta}}$:
    $$\text{Cov}(\mathbf{g}(\hat{\boldsymbol{\theta}})) = \mathbf{J}_g \, \mathbf{\Sigma}_{\hat{\boldsymbol{\theta}}} \, \mathbf{J}_g^T \implies \text{SE}(g_k) = \sqrt{\left(\mathbf{J}_g \, \mathbf{\Sigma}_{\hat{\boldsymbol{\theta}}} \, \mathbf{J}_g^T\right)_{kk}}$$
  - Ma trận tương quan tham số $\mathbf{R}$ có phần tử $r_{ij} = \frac{\text{pcov}_{ij}}{\text{SE}(\hat{\theta}_i)\text{SE}(\hat{\theta}_j)}$ và số điều kiện $\kappa(\mathbf{R}) = \sqrt{\lambda_{\max}(\mathbf{R})/\lambda_{\min}(\mathbf{R})}$. Khi $\max \%CV > 50\%$ hoặc $\max_{i \ne j}|r_{ij}| > 0.99$, hệ thống tự động gắn nhãn **`Suy biến / Quá khớp (CV > 50%)`**.

- **5. Phân biệt Phương trình Lý thuyết và Triển khai Thực tế trong Mã nguồn (`core/metrics.py` & `core/pk_models.py`):**
  | Chỉ tiêu / Thuật toán | Lý thuyết Thống kê Tổng quát | Triển khai Thực tế trong Ứng dụng |
  | :--- | :--- | :--- |
  | **Công thức $AIC$** | Theo hợp lý cực đại (MLE): $AIC_{\text{MLE}} = N\ln(WSS/N) + 2p + \text{const}$. | Theo quy ước dược động học **Yamaoka et al. (1978)**: $AIC = N\ln(WSS) + 2p$. Vì $N\ln N$ là hằng số trên cùng bộ dữ liệu, hiệu số $\Delta AIC = AIC_A - AIC_B$ giữa hai mô hình **bằng nhau tuyệt đối** theo cả hai công thức! |
  | **Bậc tự do của $R^2_{adj}$** | Trong mô hình không có hằng số chặn riêng, một số tài liệu dùng mẫu số $N - p$. | Hàm `compute_gof_metrics` dùng mẫu số $N - p - 1$ (khi $N > p + 1$). |
  | **So sánh $AIC$ giữa các trọng số $w_i$** | Cần cộng thêm số hạng Jacobian $-\sum \ln w_i$ nếu muốn so sánh khác trọng số. | Không cộng $-\sum \ln w_i$; do đó $AIC, BIC$ **chỉ dùng để so sánh giữa 1, 2, 3 ngăn trong cùng một trọng số $w_i$**. |
  | **Đồng bộ trọng số trong `core/pk_models.py` & `core/metrics.py`** | Phân biệt 3 mức $w = 1$, $w = 1/Y_{obs}$ và $w = 1/Y_{obs}^2$. | Trong `fit_single_reference_model` (`core/pk_models.py`), chuỗi `"Bình phương nghịch đảo (w = 1/Y_obs^2)"` được ánh xạ chính xác sang `w_code = "1/Y^2"` với `sigma = np.maximum(c_fit, eps)`, đồng bộ tuyệt đối với `WSS`, `AIC`, `BIC` và `WRES` trong `core/metrics.py`. |
""",
        "usage_guide": r"""
- **Quy trình 3 bước chọn mô hình tối ưu chuẩn khoa học:**
  1. **Bước 1 (So sánh $AIC$ và $BIC$):** Nhìn vào Bảng Xếp hạng 3 Mô hình Ngăn; dòng được tô màu xanh lá là mô hình có **$AIC$ nhỏ nhất**. Kiểm tra xem $BIC$ có đồng thời nhỏ nhất ở mô hình đó không.
  2. **Bước 2 (Kiểm tra đồ thị $WRES$ và Semi-log):** Chuyển sang tab đồ thị 2 (`🔬 2. Phần dư có Trọng số (WRES) & Hàm Đáp ứng Xung Đơn vị UIR(t)`). Mô hình tốt phải có các điểm $WRES$ dao động ngẫu nhiên quanh đường ngang $0$, không tạo hình chữ U như mô hình 1 ngăn.
  3. **Bước 3 (Kiểm tra tính khả định danh tham số):** Đảm bảo các thông số $V_c, V_{dss}, CL, k_{10}, k_{12}, k_{21}$ dương và có độ lớn hợp lý sinh lý trước khi nhấn nút Khóa mô hình.
""",
        "example": r"""
- **Ví dụ minh họa kiểm chứng được (So sánh 1, 2, 3 ngăn trên dữ liệu mẫu IV Bolus $N = 12$ điểm, $w = 1$):**
  - **Mô hình 1 ngăn ($p = 2$):** Bỏ sót hoàn toàn pha phân bố nhanh đầu kỳ ($0.25 - 2\text{ h}$), dẫn đến $WSS = 9.0273$, $R^2 = 0.8965$, $AIC = 12\ln(9.0273) + 4 = 30.40$, $BIC = 31.37$.
  - **Mô hình 2 ngăn ($p = 4$):** Khớp chính xác cả hai pha $\alpha$ và $\beta$, $WSS$ giảm đột ngột xuống $0.00297$, $R^2 = 0.99997$, **$AIC = 12\ln(0.00297) + 8 = -61.87$** (nhỏ nhất ★), **$BIC = -59.93$**.
  - **Mô hình 3 ngăn ($p = 6$):** $WSS = 0.00297$ (không giảm thêm so với 2 ngăn vì dữ liệu gốc chỉ có 2 ngăn), nhưng bị phạt thêm $+2\times 2 = +4$ điểm tham số nên $AIC = -57.87 > -61.87$ và $BIC = -54.96$. Do đó hệ thống tự động chọn **Mô hình 2 ngăn** là tối ưu!
""",
        "diagram_fn": "parsimony_wres",
    },
    {
        "id": "M5_DIMENSIONAL_UNITS",
        "title": "Phương pháp 5: Phân tích Đồng nhất Thứ nguyên & Quy đổi Hệ Đơn vị Chuẩn Nội bộ",
        "short_title": "5. Đồng nhất Thứ nguyên & Đơn vị",
        "overview": r"""
- **Mục đích của phương pháp:** Tự động quy đổi mọi số liệu đầu vào của người dùng (Liều dùng, Nồng độ huyết tương, Thời gian lấy mẫu) về **Hệ đơn vị chuẩn nội bộ duy nhất** trước khi thực hiện khớp mô hình, giải chập và tích chập.
- **Vai trò trong Phân hệ 1 và toàn ứng dụng:**
  - Trong thực tế nghiên cứu dược động học, liều thuốc thường tính bằng $\text{mg}$ (hoặc $\mu\text{g}$), trong khi nồng độ huyết tương đo bằng LC-MS/MS thường báo cáo ở đơn vị $\text{ng/mL}$ (hoặc $\mu\text{g/L}, \text{pg/mL}$) và thời gian lấy mẫu có thể ghi bằng phút ($\text{min}$) hoặc giờ ($\text{h}$).
  - Nếu lấy trực tiếp $D / C_0$ mà không quy đổi đồng nhất thứ nguyên khối lượng, thể tích phân bố $V_c$ và độ thanh thải $CL$ sẽ bị sai lệch gấp $1\,000$ hoặc $1\,000\,000$ lần!
""",
        "theory": r"""
- **Nguyên lý Bảo toàn Thứ nguyên (*Principle of Dimensional Homogeneity*):**
  - Mọi phương trình vật lý và dược động học chỉ đúng khi hai vế và các số hạng cộng trừ có cùng thứ nguyên cơ sở: Khối lượng $[M]$, Thể tích $[L]^3$, Thời gian $[T]$.
  - Hệ chuẩn nội bộ của ứng dụng IVIVC được cố định là:
    - **Khối lượng (Liều):** $\text{mg}$
    - **Thể tích:** $\text{L}$
    - **Nồng độ huyết tương:** $\text{mg/L}$ (chú ý: $1\text{ mg/L} \equiv 1\ \mu\text{g/mL} \equiv 1\,000\text{ ng/mL}$)
    - **Thời gian:** $\text{h}$ (giờ)
""",
        "equations": r"""
- **Công thức quy đổi tự động triển khai trong `core/unit_converter.py` và `tabs/tab1_iv_reference.py`:**
  $$t_{\mathrm{std}}\,[\text{h}] = t_{\mathrm{in}} \times f_{t\to\text{h}} \quad \text{với } f_{t\to\text{h}} \in \{1.0\ (\text{h}),\ 1/60\ (\text{min})\}$$
  $$C_{\mathrm{std}}\,[\text{mg/L}] = C_{\mathrm{in}} \times f_{C\to\text{mg/L}} \quad \text{với } f_{C\to\text{mg/L}} \in \{1.0\ (\text{mg/L, }\mu\text{g/mL}),\ 10^{-3}\ (\text{ng/mL, }\mu\text{g/L}),\ 10^{-6}\ (\text{pg/mL}),\ 10.0\ (\text{mg/dL})\}$$
  $$D_{\mathrm{std}}\,[\text{mg}] = D_{\mathrm{in}} \times f_{D\to\text{mg}} \quad \text{với } f_{D\to\text{mg}} \in \{1.0\ (\text{mg}),\ 1000.0\ (\text{g}),\ 10^{-3}\ (\mu\text{g}),\ 10^{-6}\ (\text{ng})\}$$
- **Hệ số nhân tổng hợp cho Thể tích phân bố ($V_d$) và Độ thanh thải ($CL$):**
  $$V_d\,[\text{L}] = \frac{D_{\mathrm{std}}\,[\text{mg}]}{C_{0,\mathrm{std}}\,[\text{mg/L}]} = \left(\frac{D_{\mathrm{in}}}{C_{0,\mathrm{in}}}\right) \times \frac{f_{D\to\text{mg}}}{f_{C\to\text{mg/L}}}$$
  $$c_{\delta}(t)\,[\text{L}^{-1}] = \frac{C_{\mathrm{bolus,std}}(t)\,[\text{mg/L}]}{D_{\mathrm{std}}\,[\text{mg}]}$$
""",
        "usage_guide": r"""
- **Hướng dẫn cấu hình đơn vị:**
  - Mở mục `📐 Đơn vị nhập liệu tham chiếu (Phân hệ 1)` ở thanh bên trái (Sidebar) để chọn đúng đơn vị của bộ dữ liệu bạn đang nhập vào bảng Phân hệ 1.
  - Tiêu đề hai cột của bảng nhập liệu ở Phân hệ 1 sẽ tự động cập nhật theo đơn vị bạn chọn (ví dụ: `Thời gian (min (phút))`, `Nồng độ (ng/mL)`), trong khi toàn bộ bảng thông số đầu ra và hàm $c_{\delta}(t)$ luôn được xuất ở đơn vị chuẩn (`L`, `L/h`, `h⁻¹`, `mg·h/L`, `L⁻¹`) để truyền an toàn sang Phân hệ 2–7.
""",
        "example": r"""
- **Ví dụ minh họa kiểm chứng được:**
  - Giả sử tiêm tĩnh mạch liều $D_{\text{nhập}} = 100\text{ mg}$, nồng độ đo tại $t=0$ bằng LC-MS/MS là $C_{0,\text{nhập}} = 10\,000\text{ ng/mL}$.
  - Nếu chọn `Đơn vị Liều = mg` ($f_D = 1$) và `Đơn vị Nồng độ = ng/mL` ($f_C = 0.001$):
    - Hệ thống tự động quy đổi $C_{0,\text{chuẩn}} = 10\,000 \times 0.001 = 10.0\text{ mg/L}$.
    - Thể tích ngăn trung tâm tính được: $V_c = 100\text{ mg} / 10.0\text{ mg/L} = 10.0\text{ L}$ (chính xác!).
""",
        "diagram_fn": "workflow",
    },
]


# ==============================================================================
# 3. DỮ LIỆU MỤC E: BẢNG THUẬT NGỮ CHUYÊN NGÀNH (GLOSSARY - 6 LĨNH VỰC)
# ==============================================================================

TAB1_GLOSSARY_CATEGORIES = [
    "1. Dược động học (Pharmacokinetics)",
    "2. Hòa tan & Sinh dược học Tham chiếu (Dissolution & Biopharmaceutics)",
    "3. IVIVC & Hệ thống Tuyến tính (IVIVC & LTI System)",
    "4. Mô hình hóa & Phân tích Dữ liệu (Modeling & Parameter Estimation)",
    "5. Thống kê & Đánh giá Mô hình (Statistics & Goodness-of-Fit)",
    "6. Thuật ngữ Chuyên biệt Phân hệ 1 (Subsystem 1 Specific Terms)",
]

TAB1_GLOSSARY_ENTRIES: List[Dict[str, str]] = [
    # --- NHÓM 1: DƯỢC ĐỘNG HỌC (PHARMACOKINETICS) ---
    {
        "term_vi": "Thể tích phân bố ngăn trung tâm",
        "term_en": "Central Volume of Distribution",
        "abbr": "Vc",
        "category": "1. Dược động học (Pharmacokinetics)",
        "definition": "Thể tích biểu kiến của ngăn trung tâm (máu/huyết tương và các cơ quan tưới máu giàu như tim, gan, thận, phổi, não) nơi thuốc phân bố đồng nhất gần như tức thời sau khi vào tuần hoàn.",
        "role_in_tab1": "Tính từ liều tham chiếu và tổng biên độ nồng độ tại t = 0; dùng để chuyển đổi giữa lượng thuốc X_c(t) và nồng độ C(t) = X_c(t)/Vc.",
        "formula_unit": r"$V_c = \frac{D_{ref}}{C_0} = \frac{D_{ref}}{\sum_{i=1}^n A_i}$ | Đơn vị: $\text{L}$",
        "example": "Với D_ref = 100 mg và C_0 = A_1 + A_2 = 7.253 + 2.747 = 10.0 mg/L, ta có Vc = 100 / 10.0 = 10.0 L.",
        "related_topics": "SL_B1 | M2_COMPARTMENT_VIETE",
    },
    {
        "term_vi": "Thể tích phân bố ở trạng thái cân bằng động",
        "term_en": "Steady-State Volume of Distribution",
        "abbr": "Vdss",
        "category": "1. Dược động học (Pharmacokinetics)",
        "definition": "Tổng thể tích phân bố biểu kiến của toàn bộ cơ thể (ngăn trung tâm cộng tất cả các ngăn ngoại vi) khi tốc độ vận chuyển thuốc từ máu vào mô bằng tốc độ từ mô trở lại máu.",
        "role_in_tab1": "Đánh giá mức độ gắn kết mô ngoại vi của dược chất độc lập với tốc độ thải trừ k10. Trong mô hình đa ngăn luôn có Vdss > Vc.",
        "formula_unit": r"$V_{dss} = CL \times MRT_{IV} = V_c + V_{p1} + V_{p2}$ | Đơn vị: $\text{L}$",
        "example": "Mô hình 2 ngăn có Vc = 10 L, k12 = 0.40 h⁻¹, k21 = 0.30 h⁻¹ → Vp1 = 10 × (0.40/0.30) = 13.33 L → Vdss = 23.33 L.",
        "related_topics": "SL_B1 | M2_COMPARTMENT_VIETE",
    },
    {
        "term_vi": "Thể tích phân bố ngăn ngoại vi (nông và sâu)",
        "term_en": "Peripheral Volumes of Distribution (Shallow & Deep)",
        "abbr": "Vp1, Vp2",
        "category": "1. Dược động học (Pharmacokinetics)",
        "definition": "Thể tích biểu kiến của các mô trao đổi thuốc chậm hơn với ngăn trung tâm: ngăn ngoại vi 1 (nông - cơ, da) và ngăn ngoại vi 2 (sâu - mô mỡ, xương).",
        "role_in_tab1": "Được tính trong convert_macro_to_micro() từ tỷ số hằng số tốc độ phân bố k1i / ki1.",
        "formula_unit": r"$V_{p1} = V_c \frac{k_{12}}{k_{21}} \quad ; \quad V_{p2} = V_c \frac{k_{13}}{k_{31}}$ | Đơn vị: $\text{L}$",
        "example": "Nếu k12 = 0.60 h⁻¹ và k21 = 0.30 h⁻¹ thì Vp1 gấp đôi Vc (Vp1 = 2·Vc).",
        "related_topics": "SL_B1 | M2_COMPARTMENT_VIETE",
    },
    {
        "term_vi": "Độ thanh thải toàn thân",
        "term_en": "Total Systemic Clearance",
        "abbr": "CL",
        "category": "1. Dược động học (Pharmacokinetics)",
        "definition": "Thể tích huyết tương được các cơ quan đào thải (chủ yếu là gan và thận) lọc sạch hoàn toàn dược chất trong một đơn vị thời gian.",
        "role_in_tab1": "Tham số hệ thống quyết định diện tích dưới đường cong AUC_0-∞ và liên hệ trực tiếp với hằng số thải trừ vi mô qua CL = k10 · Vc.",
        "formula_unit": r"$CL = \frac{D_{ref}}{AUC_{0-\infty}} = k_{10} \cdot V_c$ | Đơn vị: $\text{L/h}$",
        "example": "Liều IV 100 mg tạo ra AUC_0-∞ = 40.0 mg·h/L → CL = 100 / 40.0 = 2.50 L/h.",
        "related_topics": "SL_B1 | M2_COMPARTMENT_VIETE",
    },
    {
        "term_vi": "Độ thanh thải phân bố liên ngăn",
        "term_en": "Inter-compartmental (Distribution) Clearance",
        "abbr": "Q, CLd",
        "category": "1. Dược động học (Pharmacokinetics)",
        "definition": "Thể tích huyết tương trao đổi thuốc thuận nghịch giữa ngăn trung tâm và ngăn ngoại vi trong một đơn vị thời gian.",
        "role_in_tab1": "Phản ánh tốc độ tưới máu mô và tính thấm qua mao mạch mô ngoại vi.",
        "formula_unit": r"$Q_1 = k_{12} V_c = k_{21} V_{p1} \quad ; \quad Q_2 = k_{13} V_c = k_{31} V_{p2}$ | Đơn vị: $\text{L/h}$",
        "example": "Với Vc = 10 L và k12 = 0.40 h⁻¹, độ thanh thải liên ngăn là Q1 = 4.0 L/h.",
        "related_topics": "SL_B1 | M2_COMPARTMENT_VIETE",
    },
    {
        "term_vi": "Thời gian bán thải pha cuối",
        "term_en": "Terminal Elimination Half-life",
        "abbr": "t1/2,λz (t1/2,β / t1/2,γ)",
        "category": "1. Dược động học (Pharmacokinetics)",
        "definition": "Khoảng thời gian cần thiết để nồng độ thuốc trong huyết tương giảm đi một nửa (50%) sau khi đã đạt trạng thái cân bằng phân bố giả định ở pha cuối cùng.",
        "role_in_tab1": "Xác định từ hằng số tốc độ nhỏ nhất λz (k10 ở 1 ngăn, β ở 2 ngăn, γ ở 3 ngăn). Dùng để đánh giá thời gian lấy mẫu máu đã đủ dài (≥ 3–5 lần t1/2) hay chưa.",
        "formula_unit": r"$t_{1/2,\lambda_z} = \frac{\ln 2}{\lambda_z} \approx \frac{0.69315}{\lambda_z}$ | Đơn vị: $\text{h}$",
        "example": "Khi λz = β = 0.0870 h⁻¹, thời gian bán thải pha cuối là t1/2,λz = 0.69315 / 0.0870 = 7.97 h.",
        "related_topics": "SL_B2 | M2_COMPARTMENT_VIETE",
    },
    {
        "term_vi": "Tổng diện tích dưới đường cong nồng độ – thời gian",
        "term_en": "Total Area Under the Plasma Concentration-Time Curve",
        "abbr": "AUC_0-∞",
        "category": "1. Dược động học (Pharmacokinetics)",
        "definition": "Tích phân nồng độ thuốc trong huyết tương từ thời điểm t = 0 đến vô cùng, phản ánh tổng mức độ phơi nhiễm toàn thân (total systemic exposure) của cơ thể với thuốc.",
        "role_in_tab1": "Tính giải tích từ tổng các thương số A_i / λ_i. Được truyền sang Phân hệ 2 làm mẫu số chuẩn để tính Sinh khả dụng tuyệt đối F của các công thức đường uống.",
        "formula_unit": r"$AUC_{0-\infty} = \int_0^\infty C(t)\,dt = \sum_{i=1}^n \frac{A_i}{\lambda_i}$ | Đơn vị: $\text{mg}\cdot\text{h/L}$",
        "example": "Với A1 = 7.253, λ1 = 0.8623 và A2 = 2.747, λ2 = 0.0870 → AUC_0-∞ = 8.41 + 31.59 = 40.00 mg·h/L.",
        "related_topics": "SL_B1 | M2_COMPARTMENT_VIETE",
    },
    {
        "term_vi": "Thời gian lưu trung bình (Đường tĩnh mạch / Tham chiếu)",
        "term_en": "Mean Residence Time (IV / Reference)",
        "abbr": "MRT_IV",
        "category": "1. Dược động học (Pharmacokinetics)",
        "definition": "Thời gian trung bình mà một phân tử thuốc lưu lại trong cơ thể kể từ lúc được đưa tức thời vào tuần hoàn chung cho đến khi bị đào thải hoàn toàn.",
        "role_in_tab1": "Tính từ tỷ số AUMC_0-∞ / AUC_0-∞. Dùng để tính Vdss = CL · MRT_IV tại Phân hệ 1 và tính Thời gian hấp thu trung bình MAT = MRT_oral - MRT_IV cho IVIVC Mức B ở Phân hệ 4.",
        "formula_unit": r"$MRT_{IV} = \frac{AUMC_{0-\infty}}{AUC_{0-\infty}} = \frac{\sum (A_i / \lambda_i^2)}{\sum (A_i / \lambda_i)}$ | Đơn vị: $\text{h}$",
        "example": "Dữ liệu mẫu 2 ngăn có AUC_0-∞ = 40.0 mg·h/L và AUMC_0-∞ = 373.3 mg·h²/L → MRT_IV = 9.33 h.",
        "related_topics": "SL_B1 | M2_COMPARTMENT_VIETE",
    },

    # --- NHÓM 2: HÒA TAN & SINH DƯỢC HỌC THAM CHIẾU ---
    {
        "term_vi": "Dung dịch uống / Dạng giải phóng ngay tham chiếu",
        "term_en": "Reference Oral Solution / Immediate-Release (IR) Reference",
        "abbr": "Oral Sol / IR",
        "category": "2. Hòa tan & Sinh dược học Tham chiếu (Dissolution & Biopharmaceutics)",
        "definition": "Chế phẩm đường uống trong đó dược chất đã hòa tan hoàn toàn (dung dịch) hoặc giải phóng cực nhanh, không bị giới hạn bởi tốc độ hòa tan của dạng bào chế.",
        "role_in_tab1": "Theo hướng dẫn US FDA (1997), khi dược chất không thể tiêm tĩnh mạch cho người tình nguyện, dung dịch uống hoặc dạng IR được dùng tại Phân hệ 1 để ước lượng hàm UIR tương đối sau khi khử hằng số hấp thu k_a.",
        "formula_unit": r"$C(t) = \sum_{i=1}^n A_i \frac{k_a}{k_a - \lambda_i}\left(e^{-\lambda_i t} - e^{-k_a t}\right)$ | Đơn vị: $\text{mg/L}$",
        "example": "Chọn 'Dung dịch uống / Giải phóng ngay (Oral Solution / IR)' ở ô Đường dùng tham chiếu khi nghiên cứu thuốc BCS nhóm I/II không có dạng tiêm.",
        "related_topics": "SL_I3 | M1_LTI_UIR",
    },
    {
        "term_vi": "Hằng số tốc độ hấp thu bậc 1 tham chiếu",
        "term_en": "Reference First-Order Absorption Rate Constant",
        "abbr": "ka (ka_ref)",
        "category": "2. Hòa tan & Sinh dược học Tham chiếu (Dissolution & Biopharmaceutics)",
        "definition": "Hằng số tốc độ đặc trưng cho quá trình vận chuyển dược chất bậc 1 từ ống tiêu hóa qua màng sinh học vào tuần hoàn chung khi uống dung dịch tham chiếu.",
        "role_in_tab1": "Được ước lượng như tham số cuối cùng (params[-1]) trong eval_polyexp_oral_solution() và được tách bỏ khi lập hàm c_δ(t).",
        "formula_unit": r"$t_{1/2,a} = \frac{\ln 2}{k_a}$ | Đơn vị: $\text{h}^{-1}$",
        "example": "Dung dịch uống có k_a = 2.5 h⁻¹ (thời gian bán hấp thu ~ 16.6 phút), nhanh hơn nhiều so với λz = 0.15 h⁻¹.",
        "related_topics": "SL_I3 | M1_LTI_UIR",
    },
    {
        "term_vi": "Động học đảo pha (Hấp thu giới hạn tốc độ thải trừ)",
        "term_en": "Flip-Flop Kinetics",
        "abbr": "Flip-Flop",
        "category": "2. Hòa tan & Sinh dược học Tham chiếu (Dissolution & Biopharmaceutics)",
        "definition": "Hiện tượng xảy ra khi hằng số tốc độ hấp thu nhỏ hơn hằng số tốc độ thải trừ thực sự (k_a < k10), làm cho độ dốc pha cuối trên đồ thị bán lôgarit của thuốc đường uống phản ánh k_a thay vì k10.",
        "role_in_tab1": "Giải thích lý do tại sao cần phải xác định k10 và λz thật từ dữ liệu tĩnh mạch / dung dịch uống ở Phân hệ 1 trước khi phân tích viên giải phóng kéo dài (ER) ở Phân hệ 2.",
        "formula_unit": r"$\text{Slope}_{\text{cuối, oral}} = -\min(k_a, \lambda_z)$ | Điều kiện đảo pha: $k_a < \lambda_z$",
        "example": "Thuốc có k10 = 0.50 h⁻¹ (khi tiêm IV), nhưng bào chế dạng ER có k_a = 0.08 h⁻¹ → độ dốc cuối đường uống là -0.08 h⁻¹.",
        "related_topics": "SL_A2 | M1_LTI_UIR",
    },

    # --- NHÓM 3: IVIVC & HỆ THỐNG TUYẾN TÍNH (LTI) ---
    {
        "term_vi": "Hàm đáp ứng xung đơn vị",
        "term_en": "Unit Impulse Response Function",
        "abbr": "UIR, c_δ(t)",
        "category": "3. IVIVC & Hệ thống Tuyến tính (IVIVC & LTI System)",
        "definition": "Đáp ứng nồng độ huyết tương theo thời gian khi đưa tức thời một đơn vị liều (1 mg, xung Dirac δ(t)) dược chất vào ngăn trung tâm.",
        "role_in_tab1": "Là đầu ra quan trọng nhất của Phân hệ 1 (lưu tại st.session_state['locked_uir_model']), đóng vai trò hạt nhân toán học cho phép giải chập ở Phân hệ 2 và phép tích chập ở Phân hệ 5, 6, 7.",
        "formula_unit": r"$c_{\delta}(t) = \sum_{i=1}^n \frac{A_i}{D_{ref}} e^{-\lambda_i t}$ | Đơn vị: $\text{L}^{-1}$ (tức $(\text{mg/L})/\text{mg}$)",
        "example": "c_δ(t) = 0.0725·exp(-0.8623·t) + 0.0275·exp(-0.0870·t) [L⁻¹].",
        "related_topics": "SL_B3 | M1_LTI_UIR",
    },
    {
        "term_vi": "Hệ thống tuyến tính bất biến theo thời gian",
        "term_en": "Linear Time-Invariant System",
        "abbr": "LTI",
        "category": "3. IVIVC & Hệ thống Tuyến tính (IVIVC & LTI System)",
        "definition": "Hệ thống động học thỏa mãn nguyên lý chồng chất tuyến tính (Superposition) và có các tham số cấu trúc không thay đổi theo thời gian.",
        "role_in_tab1": "Là giả định nền tảng cho phép mô tả nồng độ đường uống dưới dạng tích phân chập Volterra giữa tốc độ hấp thu R_in(t) và hàm đáp ứng xung c_δ(t).",
        "formula_unit": r"$C_{oral}(t) = (R_{in} * c_{\delta})(t) = \int_0^t R_{in}(\tau)\,c_{\delta}(t - \tau)\,d\tau$",
        "example": "Khi tăng gấp đôi tốc độ hấp thu R_in(t) trong hệ LTI, nồng độ huyết tương C(t) tại mọi thời điểm cũng tăng gấp đôi.",
        "related_topics": "SL_B3 | SL_A2 | M1_LTI_UIR",
    },
    {
        "term_vi": "Thời gian truyền tĩnh mạch & Tốc độ truyền bậc 0",
        "term_en": "Infusion Duration & Zero-Order Infusion Rate",
        "abbr": "T_inf, R_0",
        "category": "3. IVIVC & Hệ thống Tuyến tính (IVIVC & LTI System)",
        "definition": "Khoảng thời gian T_inf (h) mà liều thuốc D_ref được bơm đều vào tĩnh mạch với tốc độ hằng định R_0 = D_ref / T_inf (mg/h).",
        "role_in_tab1": "Cho phép xác định hàm UIR ngay cả khi thuốc không thể tiêm Bolus nhanh mà phải truyền tĩnh mạch chậm.",
        "formula_unit": r"$R_0 = \frac{D_{ref}}{T_{inf}}$ ($\text{mg/h}$); thừa số khử truyền: $\frac{1 - e^{-\lambda_i T_{inf}}}{\lambda_i T_{inf}}$",
        "example": "Truyền D_ref = 100 mg trong T_inf = 1.0 h → tốc độ truyền R_0 = 100 mg/h.",
        "related_topics": "SL_I3 | M1_LTI_UIR",
    },

    # --- NHÓM 4: MÔ HÌNH HÓA & PHÂN TÍCH DỮ LIỆU ---
    {
        "term_vi": "Tham số vĩ mô (Biên độ & Hằng số tốc độ lai)",
        "term_en": "Macro-constants (Amplitudes & Hybrid Rate Constants)",
        "abbr": "A_i, λ_i (α, β, γ)",
        "category": "4. Mô hình hóa & Phân tích Dữ liệu (Modeling & Parameter Estimation)",
        "definition": "Các hệ số biên độ (A_1, A_2, A_3) và số mũ phân rã (λ_1 = α, λ_2 = β, λ_3 = γ) xuất hiện trực tiếp trong hàm tổng các số hạng mũ biểu diễn nồng độ C(t).",
        "role_in_tab1": "Được ước lượng trực tiếp bởi thuật toán tối ưu hóa phi tuyến curve_fit, sau đó sắp xếp theo thứ tự λ_1 > λ_2 > λ_3.",
        "formula_unit": r"$A_i$: $\text{mg/L}$ ; $\lambda_i$: $\text{h}^{-1}$",
        "example": "Trong C(t) = 15·e^(-1.2t) + 5·e^(-0.1t), các tham số vĩ mô là A1 = 15 mg/L, α = 1.2 h⁻¹, B = 5 mg/L, β = 0.1 h⁻¹.",
        "related_topics": "SL_I1 | M2_COMPARTMENT_VIETE",
    },
    {
        "term_vi": "Tham số vi mô (Hằng số tốc độ chuyển ngăn & thải trừ)",
        "term_en": "Micro-constants (Inter-compartmental & Elimination Rate Constants)",
        "abbr": "k10, k12, k21, k13, k31",
        "category": "4. Mô hình hóa & Phân tích Dữ liệu (Modeling & Parameter Estimation)",
        "definition": "Các hằng số tốc độ bậc 1 xuất hiện trong hệ phương trình vi phân mô tả tốc độ vận chuyển khối lượng thuốc giữa các ngăn giải phẫu động học.",
        "role_in_tab1": "Được tính từ các tham số vĩ mô qua hệ thức Viète trong convert_macro_to_micro(). Bộ (k10, k12, k21) là đầu vào trực tiếp cho giải chập Loo-Riegelman ở Phân hệ 2.",
        "formula_unit": r"$k_{10} = \frac{\alpha\beta}{k_{21}},\ k_{21} = \frac{A\beta + B\alpha}{A+B},\ k_{12} = \alpha + \beta - k_{10} - k_{21}$ | Đơn vị: $\text{h}^{-1}$",
        "example": "Với A1=7.253, λ1=0.8623, A2=2.747, λ2=0.0870 → k10 = 0.25 h⁻¹, k12 = 0.40 h⁻¹, k21 = 0.30 h⁻¹.",
        "related_topics": "SL_I1 | M2_COMPARTMENT_VIETE",
    },
    {
        "term_vi": "Phương pháp tách phần dư (Bóc tách đường cong)",
        "term_en": "Method of Residuals / Feathering / Curve Stripping",
        "abbr": "Feathering",
        "category": "4. Mô hình hóa & Phân tích Dữ liệu (Modeling & Parameter Estimation)",
        "definition": "Kỹ thuật đại số – đồ thị tách dần từng pha hàm mũ từ chậm nhất (pha cuối λz) đến nhanh nhất bằng cách lấy lôgarit và trừ đi phần nồng độ ngoại suy ngược.",
        "role_in_tab1": "Triển khai trong hàm feathering_initial_guess() để tạo vector khởi tạo p_0 cho hồi quy phi tuyến và xuất Bảng Hộp trắng Toán học ở cuối Phân hệ 1.",
        "formula_unit": r"$R_1(t) = C_{obs}(t) - A_z e^{-\lambda_z t} \quad ; \quad R_2(t) = R_1(t) - A_1 e^{-\lambda_1 t}$ | Đơn vị: $\text{mg/L}$",
        "example": "Ngoại suy 4 điểm cuối tìm được A_z, λ_z; trừ C_cuối(t) khỏi C_obs(t) ở các điểm đầu để tìm R1(t) của pha phân bố.",
        "related_topics": "SL_I1 | M3_FEATHERING",
    },
    {
        "term_vi": "Hồi quy bình phương tối thiểu phi tuyến có trọng số",
        "term_en": "Weighted Nonlinear Least Squares",
        "abbr": "WNLS / WLS",
        "category": "4. Mô hình hóa & Phân tích Dữ liệu (Modeling & Parameter Estimation)",
        "definition": "Phương pháp ước lượng tham số mô hình phi tuyến bằng cách cực tiểu hóa tổng bình phương phần dư được nhân với trọng số w_i phản ánh độ tin cậy của từng điểm đo.",
        "role_in_tab1": "Thực hiện qua scipy.optimize.curve_fit (thuật toán Trust-Region Reflective có ràng buộc biên dương) cho cả 3 mô hình 1, 2, 3 ngăn.",
        "formula_unit": r"$\hat{\boldsymbol{\theta}} = \arg\min_{\boldsymbol{\theta} > \mathbf{0}} \sum_{i=1}^N w_i \left(C_{obs,i} - C_{pred}(t_i, \boldsymbol{\theta})\right)^2$",
        "example": "Khi nồng độ giảm từ 10 mg/L xuống 0.1 mg/L, dùng trọng số nghịch đảo giúp các điểm nồng độ thấp ở pha cuối không bị bỏ qua.",
        "related_topics": "SL_I2 | M4_WNLS_GOF",
    },
    {
        "term_vi": "Tính khả định danh tham số & Đa cộng tuyến",
        "term_en": "Parameter Identifiability & Collinearity",
        "abbr": "Identifiability",
        "category": "4. Mô hình hóa & Phân tích Dữ liệu (Modeling & Parameter Estimation)",
        "definition": "Khả năng xác định duy nhất và ổn định bộ tham số mô hình từ dữ liệu quan sát. Khi mô hình có quá nhiều ngăn so với số điểm dữ liệu, các số mũ λ_i sẽ suy biến trùng nhau (đa cộng tuyến).",
        "role_in_tab1": "Cảnh báo người dùng không chọn mô hình 3 ngăn khi dữ liệu chỉ có 2 pha thực sự (biểu hiện qua AIC tăng lên và λ2 ≈ λ3).",
        "formula_unit": r"Suy biến khi $\lambda_2 / \lambda_3 \to 1$ hoặc số điều kiện $\kappa(\mathbf{J}^T\mathbf{W}\mathbf{J}) \gg 10^6$",
        "example": "Khớp mô hình 3 ngăn trên dữ liệu 2 ngăn làm tách 1 pha thành 2 pha trùng tốc độ, khiến k13 và k31 mất ý nghĩa sinh lý.",
        "related_topics": "SL_A1 | M4_WNLS_GOF",
    },

    # --- NHÓM 5: THỐNG KÊ & ĐÁNH GIÁ MÔ HÌNH ---
    {
        "term_vi": "Tổng bình phương sai số có trọng số",
        "term_en": "Weighted Sum of Squares",
        "abbr": "WSS",
        "category": "5. Thống kê & Đánh giá Mô hình (Statistics & Goodness-of-Fit)",
        "definition": "Tổng các bình phương độ lệch giữa nồng độ thực nghiệm và nồng độ dự đoán sau khi nhân với trọng số w_i tại từng điểm lấy mẫu.",
        "role_in_tab1": "Đo lường độ lệch tổng thể của mô hình và là đầu vào trực tiếp để tính AIC, BIC trong core/metrics.py.",
        "formula_unit": r"$WSS = \sum_{i=1}^N w_i (C_{obs,i} - C_{pred,i})^2$",
        "example": "Trên bộ dữ liệu mẫu IV Bolus (w = 1), WSS giảm mạnh từ 9.027 (1 ngăn) xuống 0.00297 (2 ngăn).",
        "related_topics": "SL_I2 | SL_I3 | M4_WNLS_GOF",
    },
    {
        "term_vi": "Hệ số xác định & Hệ số xác định hiệu chỉnh",
        "term_en": "Coefficient of Determination & Adjusted R-squared",
        "abbr": "R², R²_adj",
        "category": "5. Thống kê & Đánh giá Mô hình (Statistics & Goodness-of-Fit)",
        "definition": "R² đo tỷ lệ biến thiên của dữ liệu được mô hình giải thích; R²_adj hiệu chỉnh phạt theo số lượng tham số p và cỡ mẫu N.",
        "role_in_tab1": "Giúp đánh giá trực quan độ sát của đường cong khớp và phát hiện khi việc thêm ngăn mới không mang lại cải thiện thực chất.",
        "formula_unit": r"$R^2 = 1 - \frac{SSR}{SST} \quad ; \quad R^2_{adj} = 1 - \frac{(1-R^2)(N-1)}{N-p-1}$ | Không thứ nguyên ($\le 1$)",
        "example": "Mô hình 2 ngăn đạt R² = 0.99997 và R²_adj = 0.99995, cao hơn mô hình 3 ngăn (R²_adj = 0.99993 do giảm bậc tự do).",
        "related_topics": "SL_I3 | M4_WNLS_GOF",
    },
    {
        "term_vi": "Tiêu chuẩn thông tin Akaike",
        "term_en": "Akaike Information Criterion",
        "abbr": "AIC",
        "category": "5. Thống kê & Đánh giá Mô hình (Statistics & Goodness-of-Fit)",
        "definition": "Chỉ số thống kê lựa chọn mô hình tối ưu dựa trên lý thuyết thông tin Kullback-Leibler, cân bằng giữa độ khớp (N·ln WSS) và hình phạt độ phức tạp (+2p).",
        "role_in_tab1": "Là tiêu chí chính để Phân hệ 1 tự động xếp hạng và tô màu xanh lá mô hình tối ưu (best_n_comp = argmin AIC).",
        "formula_unit": r"$AIC = N \ln(WSS) + 2p$ (Quy ước Yamaoka 1978 trong `core/metrics.py`)",
        "example": "AIC(1 ngăn) = +30.40; AIC(2 ngăn) = -61.87 (nhỏ nhất ★); AIC(3 ngăn) = -57.87 → Chọn mô hình 2 ngăn.",
        "related_topics": "SL_I3 | M4_WNLS_GOF",
    },
    {
        "term_vi": "Tiêu chuẩn thông tin Bayes (Schwarz)",
        "term_en": "Bayesian Information Criterion",
        "abbr": "BIC",
        "category": "5. Thống kê & Đánh giá Mô hình (Statistics & Goodness-of-Fit)",
        "definition": "Tiêu chuẩn lựa chọn mô hình tương tự AIC nhưng phạt số lượng tham số p theo hệ số ln(N), giúp ưu tiên mô hình gọn nhẹ hơn khi cỡ mẫu N lớn.",
        "role_in_tab1": "Hiển thị bên cạnh cột AIC trong Bảng Xếp hạng 3 Mô hình Ngăn để kiểm chứng chéo quyết định chọn số ngăn.",
        "formula_unit": r"$BIC = N \ln(WSS) + p \ln(N)$",
        "example": "Với N = 12 điểm (ln 12 ≈ 2.485 > 2), mỗi tham số thêm vào bị BIC phạt 2.485 điểm (nặng hơn mức phạt 2 điểm của AIC).",
        "related_topics": "SL_I3 | M4_WNLS_GOF",
    },
    {
        "term_vi": "Phần dư có trọng số",
        "term_en": "Weighted Residual",
        "abbr": "WRES",
        "category": "5. Thống kê & Đánh giá Mô hình (Statistics & Goodness-of-Fit)",
        "definition": "Độ lệch giữa nồng độ thực nghiệm và nồng độ dự đoán đã được chuẩn hóa theo căn bậc hai của trọng số tại mỗi điểm thời gian.",
        "role_in_tab1": "Vẽ trên đồ thị chẩn đoán thứ 2 của Phân hệ 1 để phát hiện sai lệch cấu trúc mô hình (hình chữ U) hoặc sai lệch trọng số (hình cái phễu).",
        "formula_unit": r"$WRES_i = \sqrt{w_i}\left(C_{obs,i} - C_{pred,i}\right)$",
        "example": "Đồ thị WRES của mô hình 1 ngăn có dạng chữ U rõ rệt (dương lớn ở đầu và cuối, âm ở giữa), trong khi mô hình 2 ngăn dao động sát trục 0.",
        "related_topics": "SL_I2 | M4_WNLS_GOF",
    },

    # --- NHÓM 6: THUẬT NGỮ CHUYÊN BIỆT PHÂN HỆ 1 (BẢNG & TRẠNG THÁI) ---
    {
        "term_vi": "Nồng độ pha cuối ngoại suy ngược",
        "term_en": "Back-Extrapolated Terminal Concentration",
        "abbr": "C_ngoại suy pha cuối",
        "category": "6. Thuật ngữ Chuyên biệt Phân hệ 1 (Subsystem 1 Specific Terms)",
        "definition": "Giá trị nồng độ tính từ hàm mũ của riêng pha thải trừ cuối cùng khi thay các mốc thời gian t từ đầu đến cuối kỳ vào phương trình A_z·exp(-λ_z·t).",
        "role_in_tab1": "Cột số 4 trong Bảng Hộp trắng Tách phần dư Feathering, dùng làm số trừ để tách Phần dư bậc 1 (R1).",
        "formula_unit": r"$C_{\text{cuối}}(t) = A_z e^{-\lambda_z t}$ | Đơn vị: $\text{mg/L}$",
        "example": "Tại t = 0.5 h, C_obs = 6.99 mg/L nhưng C_ngoại suy pha cuối chỉ bằng 2.63 mg/L; phần chênh lệch 4.36 mg/L thuộc về pha phân bố.",
        "related_topics": "SL_I1 | M3_FEATHERING",
    },
    {
        "term_vi": "Phần dư bậc 1 và Phần dư bậc 2 (Feathering)",
        "term_en": "First-Order & Second-Order Feathering Residuals",
        "abbr": "R1(t), R2(t)",
        "category": "6. Thuật ngữ Chuyên biệt Phân hệ 1 (Subsystem 1 Specific Terms)",
        "definition": "Các đại lượng hiệu số nồng độ thu được sau lần lượt bước trừ pha thải trừ cuối (R1) và bước trừ tiếp pha phân bố trung gian (R2) trong thuật toán Feathering.",
        "role_in_tab1": "Hiển thị trong Bảng Tách phần dư ở cuối Phân hệ 1 để minh bạch hóa cách tìm thông số khởi tạo cho mô hình 2 và 3 ngăn.",
        "formula_unit": r"$R_1(t) = C_{obs}(t) - C_{\text{cuối}}(t) \quad ; \quad R_2(t) = R_1(t) - R_{1,\text{ngoại suy}}(t)$ | Đơn vị: $\text{mg/L}$",
        "example": "Các điểm đầu có R1(t) > 0 được lấy ln(R1) để hồi quy tìm tốc độ phân bố λ1.",
        "related_topics": "SL_I1 | M3_FEATHERING",
    },
    {
        "term_vi": "Mô hình UIR đã khóa",
        "term_en": "Locked UIR Reference Model",
        "abbr": "locked_uir_model",
        "category": "6. Thuật ngữ Chuyên biệt Phân hệ 1 (Subsystem 1 Specific Terms)",
        "definition": "Đối tượng dữ liệu trạng thái phiên làm việc lưu giữ toàn bộ thông số vĩ mô (macro_pairs), thông số vi mô (pk_params) và chỉ số GOF của mô hình ngăn đã được người dùng chọn khóa tại Phân hệ 1.",
        "role_in_tab1": "Bảo toàn trạng thái mô hình tham chiếu xuyên suốt phiên làm việc và tệp dự án (.json / .vbeproject.zip), cung cấp đầu vào bắt buộc cho Phân hệ 2, 4, 5, 6, 7.",
        "formula_unit": "Khóa lưu trong `st.session_state['locked_uir_model']`",
        "example": "Khi nhấn nút '🔒 Khóa Mô hình Đang chọn làm Hàm Tham chiếu UIR(t)', hệ thống cập nhật locked_uir_model và đồng bộ chuỗi tính toán.",
        "related_topics": "SL_B3 | M1_LTI_UIR",
    },
    {
        "term_vi": "Hệ số quy đổi đồng nhất thứ nguyên",
        "term_en": "Dimensional Conversion Factors",
        "abbr": "f_dose, f_conc, f_time",
        "category": "6. Thuật ngữ Chuyên biệt Phân hệ 1 (Subsystem 1 Specific Terms)",
        "definition": "Bộ 3 thừa số nhân dùng để chuyển đổi dữ liệu người dùng nhập ở đơn vị tùy chọn sang hệ đơn vị cơ sở nội bộ [mg, mg/L, h].",
        "role_in_tab1": "Tính bởi hàm get_unit_conversion_info() trong core/unit_converter.py và áp dụng trong ensure_tab1_fitted().",
        "formula_unit": r"$V_d\text{ multiplier} = \frac{f_{\text{dose}\to\text{mg}}}{f_{\text{conc}\to\text{mg/L}}}$ | Đơn vị đích: $\text{L}$",
        "example": "Nhập Liều theo mg (f_dose = 1) và Nồng độ theo ng/mL (f_conc = 0.001) → hệ số nhân thể tích Vd là 1 / 0.001 = 1000.",
        "related_topics": "SL_B1 | M5_DIMENSIONAL_UNITS",
    },
]


# ==============================================================================
# 4. DỮ LIỆU MỤC F: HỆ THỐNG CHỦ ĐỀ TỰ HỌC (8 CHỦ ĐỀ THEO 3 CẤP ĐỘ, 10 MỤC/BÀI)
# ==============================================================================

TAB1_SELF_LEARNING_TOPICS: List[Dict[str, Any]] = [
    # --- CẤP ĐỘ 1: CƠ BẢN (BASIC) ---
    {
        "id": "SL_B1",
        "level": "1. Cơ bản (Basic)",
        "title": "Bài B1: Bản chất Mô hình Ngăn Dược động học (1, 2, 3 Ngăn) & Ý nghĩa Sinh lý của Vc, Vdss, CL, t1/2",
        "objectives": [
            "Giải thích được khái niệm ngăn dược động học và vai trò của ngăn trung tâm (Vc) với các ngăn ngoại vi (Vp1, Vp2) trong mô hình 1, 2 và 3 ngăn.",
            "Diễn giải được ý nghĩa sinh lý và thứ nguyên của các thông số Vc, Vdss, CL và t1/2,λz trên Bảng Xếp hạng của Phân hệ 1.",
            "Tính toán được các thông số Vdss, CL và AUC_0-∞ từ liều dùng D_ref, Vc và các hằng số tốc độ vi mô k10, k12, k21.",
            "Đối chiếu được mối quan hệ thứ tự giữa Vc, Vdss và giữa hằng số thải trừ k10 với λz trong mô hình đa ngăn trên dữ liệu thực hành.",
        ],
        "prerequisites": "Kiến thức cơ bản về nồng độ dung dịch (C = Khối lượng / Thể tích) và khái niệm đạo hàm tốc độ biến thiên.",
        "theory": r"""
- **Ngăn dược động học là gì?**
  - Trong dược động học, một **ngăn (*compartment*)** không nhất thiết là một cơ quan giải phẫu đơn lẻ mà là một tập hợp các dịch cơ thể hoặc mô có **tốc độ trao đổi và ái lực gắn kết thuốc tương đồng nhau**, khiến động học nồng độ trong tập hợp đó vận hành như một bình trộn đồng nhất (*well-stirred tank*).
  - **Mô hình 1 ngăn:** Xem toàn bộ cơ thể là một bình trộn duy nhất ($V_c$). Phù hợp khi thuốc phân bố vào mô cực nhanh ngay sau tiêm.
  - **Mô hình 2 ngăn:** Tách cơ thể thành **Ngăn trung tâm ($V_c$)** (máu, tim, gan, thận, phổi) và **Ngăn ngoại vi nông ($V_{p1}$)** (cơ vân, da). Ngay sau tiêm Bolus, nồng độ máu sụt giảm rất nhanh không chỉ vì thải trừ ($k_{10}$) mà chủ yếu vì thuốc đang khuếch tán sang ngăn ngoại vi ($k_{12}$).
  - **Mô hình 3 ngăn:** Bổ sung **Ngăn ngoại vi sâu ($V_{p2}$)** (mô mỡ, xương) nơi thuốc thấm vào rất chậm và giải phóng ra lại máu cực kỳ chậm ($k_{31} \ll k_{21}$), tạo nên cái đuôi nồng độ kéo dài ở pha cuối ($\gamma$).
- **Sự khác biệt cốt lõi giữa Thể tích phân bố ($V_c, V_{dss}$) và Độ thanh thải ($CL$):**
  - $V_c$ quyết định **nồng độ đỉnh tức thời sau tiêm Bolus** ($C_0 = D_{ref}/V_c$).
  - $V_{dss}$ quyết định **tổng mức độ phân bố thuốc vào mô ở trạng thái cân bằng** ($V_{dss} = V_c + V_{p1} + V_{p2}$).
  - $CL$ quyết định **tổng diện tích phơi nhiễm $AUC_{0-\infty}$** ($AUC_{0-\infty} = D_{ref}/CL$). Hai thuốc có cùng $CL$ sẽ có cùng $AUC_{0-\infty}$ với cùng một liều IV, bất kể chúng có 1, 2 hay 3 ngăn!
""",
        "equations": r"""
$$C_0 = \frac{D_{ref}}{V_c} \implies V_c = \frac{D_{ref}}{\sum_{i=1}^n A_i}\ (\text{L})$$
$$CL = \frac{D_{ref}}{AUC_{0-\infty}} = k_{10} \cdot V_c\ (\text{L/h})$$
$$V_{dss} = CL \times MRT_{IV} = V_c \left(1 + \frac{k_{12}}{k_{21}} + \frac{k_{13}}{k_{31}}\right)\ (\text{L})$$
$$t_{1/2,\lambda_z} = \frac{\ln 2}{\lambda_z} \approx \frac{0.69315}{\lambda_z}\ (\text{h})$$
""",
        "diagram_type": "volumes_clearance",
        "practical_example": r"""
- **Thực hành ngay trên Phân hệ 1:**
  1. Nhấn nút `🔄 Nạp dữ liệu mẫu` (với Đường dùng `Tiêm tĩnh mạch nhanh (IV Bolus)` và Liều `100 mg`).
  2. Quan sát dòng **Mô hình 2 ngăn** (tô màu xanh lá) trong Bảng Xếp hạng:
     - $V_c \approx 10.00\text{ L}$ (nhỏ hơn nhiều so với $V_{dss} \approx 23.33\text{ L}$, chứng tỏ có hơn một nửa lượng thuốc ở trạng thái cân bằng nằm tại ngăn mô ngoại vi $V_{p1} \approx 13.33\text{ L}$).
     - $CL \approx 2.500\text{ L/h}$, $AUC_{0-\infty} \approx 40.00\text{ mg}\cdot\text{h/L}$ ($100 / 2.500 = 40.00$).
     - Hằng số thải trừ từ ngăn trung tâm $k_{10} = CL / V_c = 2.500 / 10.00 = 0.2500\text{ h}^{-1}$, nhưng thời gian bán thải pha cuối là $t_{1/2,\lambda_z} \approx 7.97\text{ h}$ (ứng với $\lambda_z = \beta = 0.0870\text{ h}^{-1} < k_{10}$).
""",
        "key_takeaways": [
            "Vc luôn nhỏ hơn hoặc bằng Vdss (dấu bằng chỉ xảy ra ở mô hình 1 ngăn).",
            "Độ thanh thải toàn thân CL và thể tích phân bố Vdss là hai thông số sinh lý độc lập nhau; thời gian bán thải t1/2 là thông số phụ thuộc (tăng khi Vd tăng hoặc khi CL giảm).",
            "Trong mô hình 2–3 ngăn, hằng số thải trừ vi mô k10 luôn lớn hơn hằng số tốc độ pha cuối λz (β hoặc γ) vì ở pha cuối tốc độ thải trừ bị kìm hãm bởi tốc độ thuốc quay về từ mô ngoại vi (k21, k31).",
        ],
        "quiz": {
            "question": "Trong mô hình 2 ngăn tiêm tĩnh mạch nhanh (IV Bolus), nếu một dược chất có Vc = 10 L, k12 = 0.40 h⁻¹, k21 = 0.20 h⁻¹ và k10 = 0.30 h⁻¹, thì thể tích phân bố ở trạng thái cân bằng Vdss và độ thanh thải toàn thân CL có giá trị bằng bao nhiêu?",
            "options": [
                "A. Vdss = 20 L và CL = 2.0 L/h",
                "B. Vdss = 30 L và CL = 3.0 L/h",
                "C. Vdss = 15 L và CL = 3.0 L/h",
                "D. Vdss = 30 L và CL = 6.0 L/h",
            ],
            "correct_idx": 1,
            "explanation": (
                r"**Đáp án đúng là B.** Thể tích ngăn ngoại vi là $V_{p1} = V_c \cdot (k_{12}/k_{21}) = 10 \times (0.40/0.20) = 20\text{ L}$. "
                r"Do đó $V_{dss} = V_c + V_{p1} = 10 + 20 = 30\text{ L}$. Độ thanh thải toàn thân chỉ tính từ ngăn trung tâm: "
                r"$CL = k_{10} \cdot V_c = 0.30 \times 10 = 3.0\text{ L/h}$ (không nhân với $V_{dss}$!)."
            ),
        },
        "references_and_next": {
            "refs": "Gibaldi & Perrier (1982), Chương 1–2; Rowland & Tozer (2011), Chương 3–4.",
            "next_topic_id": "SL_B2",
            "next_topic_title": "Bài B2: Đọc hiểu Đồ thị Nồng độ – Thời gian trên Thang Tuyến tính và Bán Lôgarit",
        },
    },
    {
        "id": "SL_B2",
        "level": "1. Cơ bản (Basic)",
        "title": "Bài B2: Đọc hiểu Đồ thị Nồng độ – Thời gian trên Thang Tuyến tính (Linear) và Bán Lôgarit (Semi-log)",
        "objectives": [
            "Giải thích được ưu điểm bổ trợ của đồ thị Thang Tuyến tính (Linear) và đồ thị Thang Bán lôgarit (Semi-log) khi đánh giá đường cong nồng độ – thời gian.",
            "Xác định được tung độ gốc, vùng chuyển tiếp pha phân bố và độ dốc pha thải trừ cuối (-λz) trên đồ thị Bán lôgarit.",
            "Phân biệt được động học 1 ngăn với đa ngăn dựa trên độ cong và độ dốc pha cuối của dữ liệu trên tab Đường cong Khớp tại Phân hệ 1.",
        ],
        "prerequisites": "Bài B1 và tính chất hàm lôgarit: ln(A · e^(-λt)) = ln(A) - λ·t.",
        "theory": r"""
- **Tại sao Đồ thị Tuyến tính (Linear Scale) không đủ để chọn số ngăn?**
  - Trên thang đo tuyến tính ($C$ theo $t$), cả hàm đơn mũ $C(t) = 10 e^{-0.25t}$ (1 ngăn) và hàm nhị mũ $C(t) = 7.25 e^{-0.86t} + 2.75 e^{-0.087t}$ (2 ngăn) đều là những đường cong lõm suy giảm tiệm cận trục hoành. Mắt thường rất khó phân biệt đâu là đường 1 ngăn, đâu là đường 2 hay 3 ngăn, đặc biệt ở vùng nồng độ thấp cuối kỳ.
- **Sức mạnh Chẩn đoán của Thang Bán Lôgarit (Semi-log Scale):**
  - Khi lấy lôgarit trục tung ($\ln C$ hoặc $\log_{10} C$ theo $t$):
    - **Mô hình 1 ngăn (IV Bolus):** $\ln C(t) = \ln C_0 - k_{10} t$ biến thành **một đường thẳng duy nhất** từ đầu đến cuối!
    - **Mô hình 2 ngăn (IV Bolus):** Đường biểu diễn gồm **2 đoạn thẳng nối nhau bởi một vùng cong chuyển tiếp**: đoạn đầu rất dốc (pha phân bố nhanh $\alpha$), đoạn sau thoải dần và tiến tới một đường thẳng ổn định (pha thải trừ cuối $\beta$).
    - **Mô hình 3 ngăn (IV Bolus):** Đường biểu diễn có **2 vùng cong chuyển tiếp nối 3 đoạn độ dốc** ($\alpha \to \beta \to \gamma$).
""",
        "equations": r"""
$$\text{Mô hình 1 ngăn: } \ln C(t) = \ln C_0 - k_{10} t \quad (\text{Độ dốc } = -k_{10} = -\text{const})$$
$$\text{Mô hình } n \text{ ngăn (khi } t \text{ đủ lớn): } \ln C(t) \underset{t \to \infty}{\approx} \ln A_n - \lambda_n t \quad (\text{Tiệm cận đường thẳng pha cuối } -\lambda_z)$$
""",
        "diagram_type": "pk_curves_compare",
        "practical_example": r"""
- **Thực hành quan sát trên Phân hệ 1:**
  1. Nhìn vào khung đồ thị bên phải, tab `📊 1. Đường cong Khớp (Thang Tuyến tính & Bán Lôgarit)`:
     - Ở hình bên trái (**Thang Tuyến tính**): Bạn thấy rõ độ cao nồng độ đỉnh đầu kỳ và diện tích dưới đường cong.
     - Ở hình bên phải (**Thang Bán Lôgarit**): Bạn thấy ngay đường chấm cam (**1 ngăn**) là một đường thẳng cứng nhắc bị lệch hoàn toàn khỏi các chấm đen thực nghiệm ở $0.25 - 2\text{ h}$ và $16 - 24\text{ h}$, trong khi đường liền xanh dương (**2 ngăn**) uốn theo đúng độ cong phân bố đầu kỳ và thẳng tắp theo các điểm cuối kỳ!
""",
        "key_takeaways": [
            "Thang Tuyến tính (Linear) tốt nhất để đánh giá Cmax, Tmax và diện tích phơi nhiễm AUC vùng nồng độ cao.",
            "Thang Bán lôgarit (Semi-log) bắt buộc dùng để xác định số pha hàm mũ (số ngăn), kiểm tra chất lượng khớp ở vùng nồng độ thấp cuối kỳ và ước lượng λz, t1/2.",
            "Nếu các điểm thực nghiệm trên thang Bán lôgarit tạo thành đường cong lõm lên rõ rệt sau tiêm Bolus, thuốc chắc chắn có từ 2 ngăn trở lên (hoặc thải trừ phụ thuộc nồng độ).",
        ],
        "quiz": {
            "question": "Khi vẽ dữ liệu nồng độ huyết tương sau tiêm tĩnh mạch nhanh (IV Bolus) lên đồ thị Bán lôgarit (trục tung log nồng độ, trục hoành thời gian tuyến tính), nếu các điểm thực nghiệm tạo thành một đường cong dốc mạnh ở 2 giờ đầu rồi chuyển thành một đường thẳng thoải đều từ giờ thứ 4 đến giờ thứ 24, kết luận nào sau đây là chính xác nhất?",
            "options": [
                "A. Thuốc tuân theo mô hình 1 ngăn vì có đoạn thẳng từ giờ thứ 4 đến giờ thứ 24.",
                "B. Thuốc biểu hiện động học ít nhất 2 ngăn gồm pha phân bố nhanh ban đầu (α) và pha thải trừ cuối (β).",
                "C. Thuốc đang có pha hấp thu kéo dài từ ống tiêu hóa.",
                "D. Phép đo nồng độ ở 2 giờ đầu bị lỗi phân tích nên cần xóa bỏ các điểm đầu.",
            ],
            "correct_idx": 1,
            "explanation": (
                r"**Đáp án đúng là B.** Trong tiêm IV Bolus không có pha hấp thu. Nếu là 1 ngăn thì toàn bộ đồ thị từ $t=0$ đến $24\text{ h}$ "
                r"phải nằm trên một đường thẳng duy nhất. Sự xuất hiện của đoạn dốc ban đầu chuyển tiếp sang đoạn thẳng thoải về sau là "
                r"dấu hiệu đặc trưng kinh điển của mô hình 2 ngăn (pha phân bố $\alpha$ + pha thải trừ $\beta$)."
            ),
        },
        "references_and_next": {
            "refs": "Rowland & Tozer (2011), Chương 3; Gabrielsson & Weiner (2016).",
            "next_topic_id": "SL_B3",
            "next_topic_title": "Bài B3: Hàm Đáp ứng Xung Đơn vị UIR(t) = c_δ(t) và Vai trò Trụ cột trong IVIVC",
        },
    },
    {
        "id": "SL_B3",
        "level": "1. Cơ bản (Basic)",
        "title": "Bài B3: Hàm Đáp ứng Xung Đơn vị UIR(t) = c_δ(t): Bản chất và Vai trò Trụ cột trong IVIVC",
        "objectives": [
            "Giải thích được định nghĩa vật lý và thứ nguyên L⁻¹ của hàm đáp ứng xung đơn vị UIR c_δ(t) chuẩn hóa theo liều tham chiếu D_ref.",
            "Tính toán được thể tích phân bố ngăn trung tâm Vc từ tổng các hệ số biên độ c_i của hàm c_δ(t) tại thời điểm t = 0.",
            "Minh họa được vai trò liên kết của hàm c_δ(t) đã khóa tại Phân hệ 1 đối với phép giải chập ở Phân hệ 2 và phép tích chập ở Phân hệ 5, 6, 7.",
            "Thực hiện được thao tác kiểm tra công thức c_δ(t) và khóa mô hình UIR trên Phân hệ 1 để làm hàm truyền đạt chuẩn cho các phân hệ tiếp theo.",
        ],
        "prerequisites": "Bài B1 và B2.",
        "theory": r"""
- **Hình dung trực quan về Hàm Đáp ứng Xung Đơn vị $\text{UIR}(t) = c_{\delta}(t)$:**
  - Hãy tưởng tượng tại thời điểm $t = 0$, ta tiêm tức thời đúng **$1\text{ mg}$** dược chất vào máu. Đường cong nồng độ huyết tương đo được theo thời gian sau mũi tiêm $1\text{ mg}$ đó chính là **Hàm đáp ứng xung đơn vị $c_{\delta}(t)$**!
  - Nếu trong thí nghiệm thực tế ta tiêm liều $D_{ref} = 100\text{ mg}$ (hoặc $250\text{ mg}$), vì cơ thể là hệ thống tuyến tính, ta chỉ cần **chia nồng độ của mũi Bolus đó cho liều $D_{ref}$**:
    $$c_{\delta}(t) = \frac{C_{\text{bolus}}(t)}{D_{ref}} = \sum_{i=1}^{n} \frac{A_i}{D_{ref}} e^{-\lambda_i t}$$
  - **Tại sao thứ nguyên của $c_{\delta}(t)$ là $\text{L}^{-1}$?** Vì $C(t)$ có đơn vị $\text{mg/L}$ chia cho $D_{ref}$ có đơn vị $\text{mg}$, triệt tiêu $\text{mg}$ ở tử và mẫu còn lại $\text{L}^{-1}$.
- **Tại sao mọi viên thuốc giải phóng kéo dài (ER) của cùng một dược chất lại dùng chung một hàm $c_{\delta}(t)$?**
  - Khi viên thuốc ER giải phóng dược chất trong ruột và phân tử thuốc đã đi qua thành ruột vào máu, cơ thể **không phân biệt** phân tử đó đến từ Công thức Chậm, Trung bình hay Nhanh — nó đều được phân bố và thải trừ theo cùng một quy luật nội tại $c_{\delta}(t)$.
  - Do đó:
    - **Tại Phân hệ 2 (Giải chập):** Biết nồng độ máu khi uống viên ER $C_{oral}(t)$ và biết $c_{\delta}(t)$ (từ Phân hệ 1) $\implies$ Tìm ngược lại tốc độ thuốc đi vào máu $R_{in}(t)$ và $\%F_{abs}(t)$.
    - **Tại Phân hệ 5, 6, 7 (Tích chập):** Biết tốc độ giải phóng *in vitro* $\implies$ Quy đổi qua phương trình IVIVC thành tốc độ hấp thu dự đoán $R_{in,pred}(t) \implies$ Nhân chập với $c_{\delta}(t)$ (từ Phân hệ 1) để dự đoán đường cong nồng độ máu $C_{pred}(t)$!
""",
        "equations": r"""
$$\text{Khóa tại Phân hệ 1: } c_{\delta}(t) = \sum_{i=1}^{n} c_i e^{-\lambda_i t} \quad \text{với } c_i = \frac{A_i}{D_{ref}}\ \left(\text{L}^{-1}\right)$$
$$\text{Tích chập (Convolution): } C_{oral}(t) = \int_0^t R_{in}(\tau) \cdot c_{\delta}(t - \tau)\,d\tau$$
""",
        "diagram_type": "lti_pipeline",
        "practical_example": r"""
- **Kiểm chứng trên giao diện Phân hệ 1:**
  - Nhìn vào khung màu xanh lá ở góc dưới bên phải Phân hệ 1:
    $$c_{\delta}(t) = 0.0725\,e^{-0.8623 t} + 0.0275\,e^{-0.0870 t}\ \left(\text{L}^{-1}\right)$$
  - Nếu một viên thuốc giải phóng tức thời $10\text{ mg}$ vào máu tại $t = 0$, nồng độ tạo ra sẽ là $10 \times c_{\delta}(t)$. Nếu nó giải phóng liên tục từng lượng nhỏ $R_{in}(\tau)d\tau$ tại mỗi thời điểm $\tau$, nồng độ huyết tương tại thời điểm $t$ là tổng tích phân của tất cả các xung nhỏ đó!
""",
        "key_takeaways": [
            "c_δ(t) là 'dấu vân tay dược động học hệ thống' của hoạt chất, độc lập với công thức bào chế đường uống.",
            "Phải nhấn khóa mô hình UIR ở Phân hệ 1 (biến trạng thái locked_uir_model) để đảm bảo Phân hệ 2, 5, 6, 7 có hàm truyền đạt hợp lệ.",
            "Tổng các hệ số biên độ của hàm UIR tại t = 0 chính là nghịch đảo của thể tích ngăn trung tâm: c_δ(0) = ∑ c_i = 1 / Vc.",
        ],
        "quiz": {
            "question": "Giả sử hàm đáp ứng xung đơn vị đã khóa ở Phân hệ 1 là c_δ(t) = 0.06·e^(-0.8t) + 0.02·e^(-0.1t) (L⁻¹). Thể tích phân bố ngăn trung tâm Vc của dược chất này bằng bao nhiêu?",
            "options": [
                "A. Vc = 8.0 L",
                "B. Vc = 12.5 L",
                "C. Vc = 16.67 L",
                "D. Vc = 50.0 L",
            ],
            "correct_idx": 1,
            "explanation": (
                r"**Đáp án đúng là B.** Tại $t = 0$, $c_{\delta}(0) = c_1 + c_2 = 0.06 + 0.02 = 0.08\text{ L}^{-1}$. "
                r"Vì $c_{\delta}(0) = C_0 / D_{ref} = 1 / V_c$, suy ra $V_c = 1 / 0.08 = 12.5\text{ L}$."
            ),
        },
        "references_and_next": {
            "refs": "US FDA (1997) IVIVC Guidance; Wagner (1976).",
            "next_topic_id": "SL_I1",
            "next_topic_title": "Bài I1: Thuật toán Tách phần dư (Feathering) & Quy đổi Tham số Vĩ mô – Vi mô",
        },
    },

    # --- CẤP ĐỘ 2: TRUNG CẤP (INTERMEDIATE) ---
    {
        "id": "SL_I1",
        "level": "2. Trung cấp (Intermediate)",
        "title": "Bài I1: Thuật toán Tách phần dư (Feathering) & Quy đổi Tham số Vĩ mô (A_i, λ_i) ↔ Vi mô (k_ij)",
        "objectives": [
            "Thực hiện được các bước tính toán của thuật toán Tách phần dư (Feathering) từ pha thải trừ cuối về pha nhanh ban đầu trên bảng số liệu.",
            "Áp dụng được hệ thức Viète cho mô hình 2 ngăn để quy đổi giữa các tham số vĩ mô (A1, λ1, A2, λ2) và các hằng số vi mô (Vc, k10, k12, k21).",
            "Giải thích được lý do thuật toán Tách phần dư chỉ đóng vai trò điểm khởi tạo p_0 cho tối ưu hóa phi tuyến toàn cục và điều kiện R1 > 0 khi lấy lôgarit.",
            "Kiểm chứng được từng bước tính phần dư R1 trên bảng Hộp trắng Tách phần dư (Feathering) trong Phân hệ 1.",
        ],
        "prerequisites": "Bài B1, B2, B3 và giải phương trình bậc hai.",
        "theory": r"""
- **Cơ chế toán học của Phương pháp Tách phần dư (Feathering):**
  - Với hàm đa mũ $C(t) = A_1 e^{-\lambda_1 t} + A_z e^{-\lambda_z t}$ ($\lambda_1 \gg \lambda_z$), ta không thể lấy lôgarit trực tiếp một tổng $\ln(A_1 e^{-\lambda_1 t} + A_z e^{-\lambda_z t})$.
  - Tuy nhiên, tại các điểm thời gian muộn ($t \ge t_{\text{tail}}$), số hạng $A_1 e^{-\lambda_1 t} \approx 0$, nên $\ln C(t) \approx \ln A_z - \lambda_z t$.
  - Sau khi tìm được $(A_z, \lambda_z)$ bằng hồi quy tuyến tính vùng đuôi, ta trừ đi phần đóng góp của pha cuối tại các mốc thời gian đầu kỳ để cô lập pha nhanh: $R_1(t) = C_{obs}(t) - A_z e^{-\lambda_z t} \approx A_1 e^{-\lambda_1 t}$, rồi hồi quy tuyến tính $\ln R_1(t)$ theo $t$.
- **Hạn chế của Feathering đơn thuần và Vai trò của WNLS:**
  - Trong Feathering, mọi sai số ước lượng ở bước 1 ($\lambda_z, A_z$) sẽ truyền trực tiếp sang bước 2 ($R_1$) và bước 3 ($R_2$). Do đó ứng dụng chỉ dùng nghiệm của Feathering làm **điểm xuất phát thông minh $p_0$**, sau đó giao cho thuật toán **Trust-Region Reflective (`curve_fit`)** tối ưu hóa đồng thời toàn bộ các tham số!
""",
        "equations": r"""
$$\text{Phần dư bậc 1: } R_1(t) = C_{obs}(t) - A_z e^{-\lambda_z t} \quad \xrightarrow{\ln R_1(t) \text{ vs } t} \quad (A_1, \lambda_1)$$
$$\text{Quy đổi Viète 2 ngăn: } k_{21} = \frac{A_1 \lambda_2 + A_2 \lambda_1}{A_1 + A_2}, \quad k_{10} = \frac{\lambda_1 \lambda_2}{k_{21}}, \quad k_{12} = \lambda_1 + \lambda_2 - k_{10} - k_{21}$$
""",
        "diagram_type": "feathering",
        "practical_example": r"""
- **Bài tập kiểm tra trên Bảng Hộp trắng Tách phần dư của Phân hệ 1:**
  - Mở expander `🔍 Xem bảng tính chi tiết từng bước: Tách phần dư (Feathering / Method of Residuals - Hộp trắng Toán học)`.
  - Kiểm tra dòng đầu tiên ($t = 0.25\text{ h}$): Lấy giá trị cột `C_obs (mg/L)` trừ đi giá trị cột `C_ngoại suy pha cuối`, bạn sẽ thu được chính xác giá trị ở cột `Phần dư bậc 1 (R1 = C_obs - C_cuối)`!
""",
        "key_takeaways": [
            "Feathering hoạt động từ phải sang trái trên đồ thị thời gian: tách pha chậm nhất (λz) trước, pha nhanh (λ1) sau.",
            "Chỉ lấy lôgarit ln(R1) tại các điểm đầu kỳ có R1 > 0.",
            "Định lý Viète cho phép khôi phục duy nhất bộ hằng số vi mô (k10, k12, k21) đối với mô hình 2 ngăn hình sao.",
        ],
        "quiz": {
            "question": "Trong thuật toán Tách phần dư (Feathering) cho mô hình 2 ngăn tiêm tĩnh mạch nhanh (IV Bolus), vì sao bước đầu tiên bắt buộc phải hồi quy pha thải trừ cuối (λ_z) từ các điểm thời gian muộn rồi mới lấy phần dư R1(t) = C_obs(t) - A_z·e^(-λ_z·t) ở đầu kỳ?",
            "options": [
                "A. Vì ở các thời điểm muộn, pha phân bố nhanh (α) đã tắt hẳn nên nồng độ chỉ còn phản ánh pha thải trừ cuối (λ_z), giúp cô lập chính xác phần đóng góp của pha phân bố nhanh ở đầu kỳ.",
                "B. Vì pha phân bố nhanh (α) luôn có giá trị nhỏ hơn pha thải trừ cuối (λ_z).",
                "C. Vì không thể tính độ thanh thải CL nếu chưa tính phần dư ở đầu kỳ trước.",
                "D. Vì ở đầu kỳ thuốc chưa phân bố vào máu nên nồng độ bằng 0.",
            ],
            "correct_idx": 0,
            "explanation": (
                r"**Đáp án đúng là A.** Do $\alpha \gg \lambda_z$, số hạng $A_1 e^{-\alpha t}$ suy giảm rất nhanh về $0$ ở giai đoạn muộn, "
                r"chỉ còn lại pha thải trừ cuối $A_z e^{-\lambda_z t}$ tạo thành đường thẳng trên đồ thị bán lôgarit. "
                r"Khi đã xác định được $(A_z, \lambda_z)$ và trừ phần ngoại suy này khỏi $C_{obs}(t)$ ở đầu kỳ, "
                r"ta bóc tách được pha phân bố nhanh để khởi tạo bộ tham số $(A_i, \lambda_i)$ và quy đổi Viète sang $(k_{10}, k_{12}, k_{21})$."
            ),
        },
        "references_and_next": {
            "refs": "Gibaldi & Perrier (1982), Phụ lục Method of Residuals; Wagner (1976).",
            "next_topic_id": "SL_I2",
            "next_topic_title": "Bài I2: Hồi quy Phi tuyến có Trọng số (WNLS) & Chẩn đoán Phần dư WRES",
        },
    },
    {
        "id": "SL_I2",
        "level": "2. Trung cấp (Intermediate)",
        "title": "Bài I2: Hồi quy Phi tuyến có Trọng số (WNLS) và Chẩn đoán Đồ thị Phần dư Có Trọng số (WRES)",
        "objectives": [
            "Giải thích được nguyên nhân hiện tượng phương sai sai số không đồng nhất (Heteroscedasticity) khiến hồi quy không trọng số (w_i = 1) dễ làm sai lệch pha thải trừ cuối.",
            "So sánh được tác động của 3 chế độ trọng số (w = 1, w = 1/Y_obs, w = 1/Y_obs²) lên hàm mục tiêu WSS và ước lượng tham số pha cuối.",
            "Phân tích được đồ thị phần dư có trọng số WRES theo thời gian tại Phân hệ 1 để nhận diện lỗi thiếu ngăn (dạng chữ U) hoặc chọn sai trọng số (dạng hình phễu).",
            "Áp dụng được quy tắc không so sánh trực tiếp WSS hay AIC giữa các chế độ trọng số khác nhau khi lựa chọn mô hình.",
        ],
        "prerequisites": "Bài I1 và khái niệm phương sai, độ lệch chuẩn trong thống kê.",
        "theory": r"""
- **Tại sao Bình phương tối thiểu thông thường ($w_i = 1$, OLS) thường thất bại ở pha thải trừ cuối?**
  - Giả sử tại $t = 0.25\text{ h}$, $C_{obs} = 10.0\text{ mg/L}$ (sai số đo $5\%$ là $\pm 0.5\text{ mg/L} \implies e_1^2 = 0.25$).
  - Tại $t = 24\text{ h}$, $C_{obs} = 0.10\text{ mg/L}$ (sai số đo $5\%$ là $\pm 0.005\text{ mg/L} \implies e_{12}^2 = 0.000025$).
  - Khi dùng $w_i = 1$, bình phương sai số ở điểm đầu lớn gấp **$10\,000$ lần** điểm cuối! Thuật toán tối ưu hóa sẽ dồn toàn bộ nỗ lực để khớp các điểm đầu kỳ và gần như phớt lờ việc đường cong bị lệch $30 - 50\%$ ở các điểm cuối kỳ, làm sai lệch nghiêm trọng $\lambda_z$, $t_{1/2,\lambda_z}$ và $AUC_{0-\infty}$.
- **Cách khắc phục bằng Trọng số Nghịch đảo ($w_i = 1/Y_{obs}$ hoặc $1/Y_{obs}^2$):**
  - Nhân bình phương phần dư với $w_i = 1/C_{obs,i}^2$ (hoặc $1/C_{obs,i}$) giúp bình đẳng hóa tầm quan trọng tương đối của các điểm dữ liệu ở pha cuối với các điểm ở pha đầu.
- **Đọc hiểu Đồ thị Phần dư Có Trọng số ($WRES$):**
  - Nếu mô hình đúng cấu trúc ngăn và đúng trọng số: $WRES_i = \sqrt{w_i}(C_{obs,i} - C_{pred,i})$ sẽ phân bố ngẫu nhiên trên và dưới đường $0$.
  - Nếu $WRES$ tạo thành **hình chữ U hoặc vòm cong hệ thống**: Mô hình đang **thiếu ngăn** (ví dụ dùng 1 ngăn cho dữ liệu 2 ngăn).
""",
        "equations": r"""
$$WSS = \sum_{i=1}^{N} w_i \left(C_{obs,i} - C_{pred,i}\right)^2 \quad ; \quad WRES_i = \sqrt{w_i}\left(C_{obs,i} - C_{pred,i}\right)$$
""",
        "diagram_type": "wres_diagnostic",
        "practical_example": r"""
- **Thực hành chẩn đoán trên Phân hệ 1:**
  1. Bấm sang tab đồ thị thứ hai: `🔬 2. Phần dư có Trọng số (WRES) & Hàm Đáp ứng Xung Đơn vị UIR(t)`.
  2. Quan sát đường màu cam đứt nét (`WRES (1 ngăn)`):Tại $t = 0.25\text{ h}$, $WRES > +2.0$; từ $t = 2\text{ h}$ đến $12\text{ h}$, $WRES$ tụt sâu xuống vùng âm ($-1.2$); đến $t = 24\text{ h}$ lại vọt lên dương. Đây chính là **mẫu hình chữ U kinh điển** báo hiệu mô hình 1 ngăn bị sai cấu trúc!
  3. Ngược lại, đường màu xanh dương (`WRES (2 ngăn)`) nằm sát đường ngang $0.0$ trong suốt $24\text{ h}$.
""",
        "key_takeaways": [
            "Luôn kiểm tra đồ thị WRES bên cạnh bảng chỉ số AIC/BIC trước khi khóa mô hình.",
            "Hình chữ U trên đồ thị WRES = Thiếu ngăn (Under-parameterized); Hình cái phễu trên đồ thị WRES = Chọn sai trọng số w_i.",
            "Không bao giờ so sánh giá trị tuyệt đối của WSS hay AIC giữa hai chế độ trọng số khác nhau.",
        ],
        "quiz": {
            "question": "Khi kiểm tra đồ thị Phần dư có trọng số (WRES theo thời gian) của Mô hình 1 ngăn, bạn thấy các điểm WRES dương lớn ở thời điểm đầu (0.25 - 0.5 h), âm liên tiếp ở khoảng giữa (2 - 10 h) và lại dương ở thời điểm cuối (16 - 24 h). Hiện tượng này chứng tỏ điều gì?",
            "options": [
                "A. Mô hình 1 ngăn đã khớp tối ưu vì tổng các phần dư âm và dương tự triệt tiêu nhau.",
                "B. Dữ liệu có sai lệch hệ thống về cấu trúc mô hình (Underfitting): thuốc có pha phân bố đa ngăn mà mô hình 1 ngăn không biểu diễn được.",
                "C. Liều dùng D_ref nhập vào bị sai.",
                "D. Thời gian lấy mẫu quá dày.",
            ],
            "correct_idx": 1,
            "explanation": (
                "**Đáp án đúng là B.** Phần dư có quy luật hình chữ U (dương – âm – dương) là bằng chứng cổ điển của *structural model misspecification* "
                "(thiếu số hạng hàm mũ). Một đường thẳng trên thang semi-log (1 ngăn) khi cắt ngang một đường cong lõm (2 ngăn) sẽ luôn nằm thấp hơn "
                "dữ liệu ở hai đầu và cao hơn dữ liệu ở khúc giữa, tạo ra dấu phần dư (+, -, +)."
            ),
        },
        "references_and_next": {
            "refs": "Gabrielsson & Weiner (2016), Chương 3 (Weighting & Residual Analysis).",
            "next_topic_id": "SL_I3",
            "next_topic_title": "Bài I3: Tiêu chuẩn Thông tin (AIC, BIC, R²_adj) & Giải tích Khử T_inf / k_a",
        },
    },
    {
        "id": "SL_I3",
        "level": "2. Trung cấp (Intermediate)",
        "title": "Bài I3: Tiêu chuẩn Thông tin (AIC, BIC, R²_adj) & Kỹ thuật Khử Động học Đầu vào cho Truyền Tĩnh mạch (T_inf) và Dung dịch Uống (k_a)",
        "objectives": [
            "Giải thích được nguyên lý tiết kiệm tham số (Parsimony) và cơ chế phạt độ phức tạp của các chỉ số AIC, BIC và R²_adj.",
            "Tính toán được mức chênh lệch ΔAIC để lựa chọn số ngăn mô hình tối ưu theo tiêu chuẩn AIC nhỏ nhất.",
            "Diễn giải được nguyên lý khử động học đầu vào (T_inf của truyền tĩnh mạch và k_a của dung dịch uống) để trích xuất hàm đáp ứng xung đơn vị c_δ(t).",
            "Xác định được giới hạn sinh dược học về hệ số sinh khả dụng F_sol khi sử dụng dung dịch uống làm tham chiếu thay cho đường tiêm tĩnh mạch trên Phân hệ 1.",
        ],
        "prerequisites": "Bài I1 và I2.",
        "theory": r"""
- **Tại sao không chọn mô hình có $WSS$ nhỏ nhất hoặc $R^2$ lớn nhất?**
  - Mô hình 1 ngăn ($p=2$) là trường hợp suy biến con của mô hình 2 ngăn ($p=4$), và mô hình 2 ngăn là trường hợp con của mô hình 3 ngăn ($p=6$). Về mặt toán học, khi tăng số tham số tự do $p$, $WSS$ chỉ có thể giảm hoặc giữ nguyên chứ không bao giờ tăng.
  - Nếu chọn mô hình chỉ vì $WSS$ nhỏ nhất, ta sẽ luôn chọn mô hình phức tạp nhất (3 ngăn) và rơi vào bẫy **quá khớp (*Overfitting*)** — khớp vào cả nhiễu ngẫu nhiên của phép đo!
  - Tiêu chuẩn **AIC ($N\ln WSS + 2p$)** và **BIC ($N\ln WSS + p\ln N$)** cộng thêm một khoản "thuế độ phức tạp" ($2p$ hoặc $p\ln N$). Một ngăn mới chỉ được chấp nhận khi mức giảm của $N\ln(WSS)$ lớn hơn mức phạt tăng tham số!
- **Nguyên lý Khử Động học Đầu vào (*Input De-embedding*) cho IV Infusion & Oral Solution:**
  - Khi truyền tĩnh mạch trong thời gian $T_{inf}$, nồng độ quan sát được là tích chập của xung chữ nhật biên độ $R_0 = D_{ref}/T_{inf}$ với hàm $c_{\delta}(t)$. Bằng cách khớp trực tiếp nghiệm tích phân $C(t) = \sum \frac{A_i}{\lambda_i T_{inf}}(1 - e^{-\lambda_i \min(t, T_{inf})})e^{-\lambda_i \max(0, t-T_{inf})}$, tham số $A_i$ thu được đã được **khử hoàn toàn $T_{inf}$** và bằng đúng biên độ Bolus!
""",
        "equations": r"""
$$\Delta AIC = AIC_{n+1} - AIC_n = N \ln\!\left(\frac{WSS_{n+1}}{WSS_n}\right) + 2(p_{n+1} - p_n)$$
$$\text{Mô hình } (n+1) \text{ ngăn chỉ tốt hơn } n \text{ ngăn khi: } N \ln\!\left(\frac{WSS_n}{WSS_{n+1}}\right) > 4 \quad (\text{vì } p_{n+1} - p_n = 2)$$
""",
        "diagram_type": "parsimony",
        "practical_example": r"""
- **Thực hành so sánh 3 đường dùng ngay trên Phân hệ 1:**
  1. Đổi `Đường dùng tham chiếu` sang `Truyền tĩnh mạch (IV Infusion)` rồi nhấn `🔄 Nạp dữ liệu mẫu`.
  2. Bạn sẽ thấy đường cong nồng độ tăng dần từ $t = 0$ đến đỉnh tại $T_{inf} = 1.0\text{ h}$ rồi mới giảm xuống.
  3. Mặc dù hình dạng đồ thị $C(t)$ khác hẳn tiêm Bolus, hãy nhìn vào khung màu xanh lá: **Hàm $c_{\delta}(t)$ thu được vẫn là hàm suy giảm đa mũ xuất phát từ $t=0$**, vì thuật toán đã tự động khử thời gian truyền $T_{inf} = 1.0\text{ h}$!
""",
        "key_takeaways": [
            "Để mô hình tăng thêm 1 ngăn (thêm 2 tham số A_i, λ_i) có AIC thấp hơn mô hình cũ, đại lượng N·ln(WSS) phải giảm ít nhất hơn 4 đơn vị.",
            "Khi dùng Truyền tĩnh mạch, phải nhập chính xác thời gian truyền T_inf (h) đã thực hiện trên lâm sàng.",
            "Khi dùng Dung dịch uống làm tham chiếu, hàm UIR thu được phản ánh F_sol · c_δ,IV(t).",
        ],
        "quiz": {
            "question": "Khi sử dụng dữ liệu Truyền tĩnh mạch (IV Infusion, trong thời gian T_inf) hoặc Dung dịch uống (Oral Solution, tốc độ hấp thu k_a) tại Phân hệ 1, vì sao thuật toán phải 'khử động học đầu vào' khi khớp mô hình thay vì dùng thẳng đường cong C(t) đo được làm hàm UIR c_δ(t)?",
            "options": [
                "A. Để loại bỏ ảnh hưởng của thời gian truyền T_inf hoặc tốc độ hấp thu k_a ra khỏi C(t), khôi phục đúng đáp ứng xung tức thời c_δ(t) của cơ thể, đồng thời chọn số ngăn tối ưu có AIC nhỏ nhất tránh quá khớp.",
                "B. Để làm tăng giá trị AUC và giảm độ thanh thải CL đi một nửa.",
                "C. Vì đường truyền tĩnh mạch không thể vẽ trên thang bán lôgarit.",
                "D. Để bắt buộc mô hình luôn chọn 3 ngăn bất kể chỉ số AIC.",
            ],
            "correct_idx": 0,
            "explanation": (
                r"**Đáp án đúng là A.** Hàm $c_{\delta}(t)$ là đáp ứng của cơ thể với $1\text{ mg}$ thuốc đưa **tức thời** vào tuần hoàn. "
                r"Nếu không khử $T_{\text{inf}}$ (ở IV Infusion) hoặc $k_a$ (ở Oral Solution), hàm UIR sẽ bị kéo dẹt và trễ pha, gây sai lệch toàn bộ phép giải chập (Phân hệ 2) "
                r"và tích chập (Phân hệ 5–7). Đồng thời, chỉ số $AIC = N\ln(WSS) + 2p$ giúp chọn số ngăn nhỏ nhất mô tả đủ cấu trúc phân bố – thải trừ mà không khớp vào nhiễu."
            ),
        },
        "references_and_next": {
            "refs": "Yamaoka et al. (1978), J. Pharmacokinet. Biopharm.; US FDA (1997).",
            "next_topic_id": "SL_A1",
            "next_topic_title": "Bài A1: Định danh Tham số (Identifiability), Đa cộng tuyến & Suy biến Jacobian",
        },
    },

    # --- CẤP ĐỘ 3: NÂNG CAO (ADVANCED) ---
    {
        "id": "SL_A1",
        "level": "3. Nâng cao (Advanced)",
        "title": "Bài A1: Định danh Tham số (Structural & Practical Identifiability), Đa cộng tuyến (Collinearity) và Nguy cơ Quá khớp trong Mô hình Đa Ngăn",
        "objectives": [
            "Phân biệt được khái niệm định danh cấu trúc (Structural Identifiability) và định danh thực nghiệm (Practical Identifiability) trong mô hình ngăn tuyến tính.",
            "Giải thích được cơ chế suy biến ma trận thông tin Fisher (F = Jᵀ W J) dẫn đến hiện tượng tách pha giả tạo và pha ma khi khớp tổng các hàm mũ.",
            "Nhận diện được dấu hiệu đa cộng tuyến trên bảng kết quả Mô hình 3 ngăn của Phân hệ 1 thông qua tỷ số λ_i/λ_{i+1} < 2, biên độ tiến về 0 và sự gia tăng AIC.",
            "Đề xuất được nguyên tắc phân bố số lượng điểm lấy mẫu máu tối thiểu cho mỗi pha hàm mũ nhằm bảo đảm khả năng định danh tham số.",
        ],
        "prerequisites": "Bài I1, I2, I3 và đại số tuyến tính cơ bản.",
        "theory": r"""
- **Nghịch lý nổi tiếng của Lanczos (1956) về Khớp Tổng Hàm Mũ (*Ill-Conditioning of Exponential Sums*):**
  - Các hàm mũ $e^{-\lambda_1 t}, e^{-\lambda_2 t}, e^{-\lambda_3 t}$ trên miền $t \ge 0$ không trực giao với nhau mà có độ tương quan rất cao.
  - **Định danh cấu trúc (*Structural Identifiability*):** Với mô hình 2 hoặc 3 ngăn hình sao (tiêm vào ngăn 1, đo nồng độ ở ngăn 1, thải trừ từ ngăn 1), nếu biết chính xác tuyệt đối các cặp $(A_i, \lambda_i)$ thì bộ tham số $(V_c, k_{10}, k_{12}, k_{21}, \dots)$ là **định danh duy nhất** (sau khi sắp xếp thứ tự ngăn ngoại vi nông/sâu theo $k_{21} > k_{31}$).
  - **Định danh thực nghiệm (*Practical Identifiability*):** Trong thực tế, dữ liệu chỉ có hữu hạn $N$ điểm rời rạc và có nhiễu đo lường. Nếu dữ liệu thực chất chỉ có 2 ngăn nhưng ta ép khớp mô hình 3 ngăn ($p=6$), thuật toán tối ưu hóa sẽ rơi vào một trong hai trạng thái suy biến:
    1. **Tách pha giả tạo (*Phase Splitting / Collinearity*):** Hai hằng số tốc độ hội tụ về cùng một giá trị ($\lambda_2 \approx \lambda_3$), biên độ $A_2 + A_3 = B_{\text{thật}}$. Khi đó mọi tổ hợp $A_2, A_3$ có tổng không đổi đều cho cùng một đường cong $C(t)$, làm ma trận thông tin Fisher $\mathbf{F} = \mathbf{J}^T \mathbf{W} \mathbf{J}$ gần suy biến ($\det \mathbf{F} \to 0$).
    2. **Pha ma (*Ghost Phase*):** Một biên độ $A_i \to 0$ hoặc một hằng số tốc độ $\lambda_1$ vọt lên sát biên trên ($30\text{ h}^{-1}$) chỉ để đi qua duy nhất 1 điểm nhiễu đầu kỳ!
""",
        "equations": r"""
$$\text{Ma trận độ nhạy (Jacobian): } J_{ij} = \frac{\partial C(t_i, \boldsymbol{\theta})}{\partial \theta_j} \quad ; \quad \text{Ma trận thông tin Fisher: } \mathbf{F} = \mathbf{J}^T \mathbf{W} \mathbf{J}$$
$$\text{Khi } \lambda_2 \to \lambda_3: \quad \frac{\partial C(t)}{\partial A_2} = e^{-\lambda_2 t} \approx e^{-\lambda_3 t} = \frac{\partial C(t)}{\partial A_3} \implies \text{Hai cột của } \mathbf{J} \text{ phụ thuộc tuyến tính!}$$
""",
        "diagram_type": "parsimony",
        "practical_example": r"""
- **Kiểm chứng trực tiếp hiện tượng Đa cộng tuyến trên Phân hệ 1:**
  1. Trên bộ dữ liệu mẫu IV Bolus (vốn được sinh từ Ground-Truth 2 ngăn với $V_c = 10\text{ L}, V_{dss} = 23.33\text{ L}$), hãy nhìn vào Bảng Xếp hạng 3 Mô hình Ngăn:
     - Dòng **Mô hình 2 ngăn** và dòng **Mô hình 3 ngăn** có cùng $WSS = 0.00297$, cùng $V_c = 10.00\text{ L}$, cùng $V_{dss} = 23.35\text{ L}$, cùng $CL = 2.500\text{ L/h}$.
     - Tuy nhiên, nếu bạn chọn nút radio `Mô hình 3 ngăn`, bạn sẽ thấy trong công thức $c_{\delta}(t)$ có hai số hạng mũ với số mũ gần sát nhau hoặc tách đôi từ pha phân bố! Đó chính là lý do $AIC$ và $BIC$ phạt mô hình 3 ngăn và bảo vệ người dùng khỏi việc chọn mô hình dư thừa tham số.
""",
        "key_takeaways": [
            "Luôn cần tối thiểu 3–4 điểm lấy mẫu cho MỖI pha hàm mũ (tức ít nhất 8–10 điểm cho 2 ngăn và 12–15 điểm cho 3 ngăn).",
            "Nếu hai số mũ λ_i và λ_{i+1} trong công thức c_δ(t) có tỷ số nhỏ hơn 2.0 (λ_i / λ_{i+1} < 2), mô hình đang bị đa cộng tuyến và cần hạ xuống số ngăn thấp hơn.",
            "Thiết kế lịch lấy mẫu máu (Sampling Schedule) theo cấp số nhân (dày ở 0–2 h đầu, thưa dần về cuối) là yếu tố quyết định để định danh chính xác cả pha α và pha β.",
        ],
        "quiz": {
            "question": "Trong thiết kế nghiên cứu PK và chọn số ngăn cho hàm UIR tại Phân hệ 1, dấu hiệu nào cảnh báo mô hình 3 ngăn đang bị quá khớp (Overfitting) trên dữ liệu thực chất chỉ có 2 ngăn, và lịch lấy mẫu máu cần đáp ứng nguyên tắc gì để định danh đúng các pha?",
            "options": [
                "A. Giá trị R² giảm về 0 và CL bằng 0; lịch lấy mẫu chỉ cần 3 điểm đầu.",
                "B. Hai hằng số tốc độ λ_i xấp xỉ nhau (tách pha giả) hoặc một biên độ tiến gần 0 kèm AIC tăng so với 2 ngăn; lịch lấy mẫu cần đủ dày ở pha phân bố sớm và kéo dài tối thiểu 3–5 lần t1/2 ở pha cuối.",
                "C. Thời gian bán thải t1/2 luôn bằng đúng thời gian lấy mẫu cuối cùng.",
                "D. Luôn ưu tiên chọn mô hình 3 ngăn vì càng nhiều ngăn thì WSS càng nhỏ.",
            ],
            "correct_idx": 1,
            "explanation": (
                r"**Đáp án đúng là B.** Khi ép mô hình 3 ngăn vào dữ liệu 2 ngăn, thuật toán dễ tạo pha tách đôi ($\lambda_2 \approx \lambda_3$) "
                r"hoặc pha ma ($c_i \to 0$), không làm giảm sai số thực chất nhưng làm $AIC$ tăng lên vì dư tham số. "
                r"Về thiết kế thí nghiệm PK, cần lấy mẫu dày theo cấp số nhân ở $0\text{–}2\text{ h}$ đầu (định danh pha phân bố $\alpha$) và kéo dài tối thiểu $3\text{–}5\,t_{1/2,\lambda_z}$ để xác định chính xác pha cuối $\lambda_z$ và $V_{dss}$."
            ),
        },
        "references_and_next": {
            "refs": "Gabrielsson & Weiner (2016); Cobelli & DiStefano (1980), Parameter and structural identifiability concepts in biomedical modeling.",
            "next_topic_id": "SL_A2",
            "next_topic_title": "Bài A2: Giới hạn Hệ thống LTI, Động học Bão hòa & Sai số Lan truyền sang IVIVC",
        },
    },
    {
        "id": "SL_A2",
        "level": "3. Nâng cao (Advanced)",
        "title": "Bài A2: Giới hạn của Giả định Hệ thống Tuyến tính (LTI): Động học Bão hòa, Đảo pha (Flip-Flop) và Sự Lan truyền Sai số sang Giải chập – Tích chập",
        "objectives": [
            "Phân loại được các tình huống sinh dược học làm vi phạm giả định hệ thống tuyến tính bất biến (LTI), gồm thải trừ bão hòa Michaelis–Menten và chuyển hóa bước một bão hòa.",
            "Phân tích được cơ chế lan truyền sai số khi ước lượng sai số ngăn hoặc độ thanh thải CL tại Phân hệ 1 sang hồ sơ hấp thu giải chập ở Phân hệ 2 và sai số %PE ở Phân hệ 5.",
            "Kiểm chứng được tác động của việc khóa sai cấu trúc ngăn đối với hàm UIR(t) trên Phân hệ 1 lên kết quả giải chập tại Phân hệ 2 và thẩm định %PE tại Phân hệ 5.",
            "Lựa chọn được các thông số và biểu đồ chẩn đoán bắt buộc (đường dùng tham chiếu, trọng số w_i, AIC/BIC, WRES) để báo cáo và kiểm soát chất lượng hàm UIR(t).",
        ],
        "prerequisites": "Toàn bộ các bài B1–B3, I1–I3 và A1.",
        "theory": r"""
- **1. Khi nào Giả định Hệ thống LTI bị vi phạm?**
  - **Thải trừ bão hòa Michaelis-Menten:** Khi nồng độ thuốc vượt quá hằng số ái lực enzym $K_m$, tốc độ thải trừ tuân theo $v_{\text{elim}} = \frac{V_{max} C}{K_m + C}$ thay vì $k_{10} V_c C$. Lúc này độ thanh thải biểu kiến $CL(C) = \frac{V_{max}}{K_m + C}$ giảm khi nồng độ tăng, làm đường cong trên thang bán lôgarit có hình **lõm xuống (hình cây gậy khúc côn cầu — *hockey-stick shape*)** và không thể mô tả bằng hàm đa mũ tuyến tính $c_{\delta}(t)$.
  - **Chuyển hóa bước một qua gan/ruột bão hòa (*Saturable First-Pass Effect*):** Với một số thuốc (như propranolol, verapamil), công thức giải phóng nhanh tạo nồng độ tại tĩnh mạch cửa cao làm bão hòa enzym gan ($F$ cao), trong khi công thức giải phóng chậm có $F$ thấp hơn. Khi đó hệ thống không còn tuyến tính đồng nhất giữa các công thức.
- **2. Cơ chế Lan truyền Sai số từ Phân hệ 1 sang Phân hệ 2 và Phân hệ 5:**
  - **Ảnh hưởng lên Giải chập (Phân hệ 2):**
    - Nếu ở Phân hệ 1 bạn khóa nhầm **Mô hình 1 ngăn** cho một thuốc thực chất có **2 ngăn** (bỏ sót pha phân bố $\alpha$), hoặc dùng phương pháp Wagner-Nelson thay vì Loo-Riegelman / Volterra: lượng thuốc thực tế đang đi vào mô ngoại vi $X_p(t)$ sẽ bị quy nhầm thành thuốc đã thải trừ, dẫn đến **ước lượng vọt giả tạo (*overshoot*) tốc độ hấp thu đầu kỳ $R_{in}(t)$**!
    - Nếu ở Phân hệ 1 ước lượng sai $CL$ (do cắt cụt mẫu sớm làm thiếu $AUC_{0-\infty}$): Sinh khả dụng tuyệt đối $F = \frac{AUC_{oral}/D_{oral}}{AUC_{IV}/D_{IV}}$ sẽ bị lệch hệ thống.
  - **Tính chất tự bù trừ một phần trong chu trình khép kín Giải chập $\to$ Tích chập:**
    - Đáng chú ý, nếu cùng một hàm $c_{\delta}(t)$ được dùng nhất quán cho cả Giải chập (Phân hệ 2) để xây dựng IVIVC Mức A (Phân hệ 4) rồi dùng lại chính hàm $c_{\delta}(t)$ đó để Tích chập (Phân hệ 5), sai số tỷ lệ về thể tích $V_c$ có thể tự triệt tiêu một phần trong nội kiểm (*Internal Validation*), nhưng sai số về hình dạng pha ($\lambda_i$) vẫn sẽ làm tăng sai số dự đoán $\%PE_{C_{max}}$!
""",
        "equations": r"""
$$\text{Sai số Loo-Riegelman khi bỏ qua ngăn ngoại vi: } \Delta\!\left(\frac{X_A(t)}{V_c}\right) = \frac{X_p(t)}{V_c} = k_{12} e^{-k_{21} t} \int_0^t C(\tau) e^{k_{21} \tau}\,d\tau > 0$$
$$\text{Điều kiện thẩm định FDA (Phân hệ 5): } \overline{\%PE} \le 10\% \text{ và mọi } \%PE_{\text{đơn lẻ}} \le 15\% \text{ cho cả } C_{max} \text{ và } AUC$$
""",
        "diagram_type": "ivivc_pipeline",
        "practical_example": r"""
- **Thí nghiệm tư duy kiểm chứng ngay trên ứng dụng:**
  1. Tại Phân hệ 1, thử chọn khóa **Mô hình 1 ngăn** (thay vì Mô hình 2 ngăn tối ưu) rồi bấm `🔒 Khóa Mô hình Đang chọn làm Hàm Tham chiếu UIR(t)`.
  2. Chuyển sang **Phân hệ 2** và **Phân hệ 5** (nhấn nút đồng bộ cập nhật kết quả nếu được nhắc): Bạn sẽ thấy đường cong giải chập và sai số dự đoán $\%PE_{C_{max}}$ bị biến dạng rõ rệt so với khi khóa đúng Mô hình 2 ngăn!
  3. Quay lại Phân hệ 1, chọn lại **Mô hình 2 ngăn (Tối ưu AIC ★)** và nhấn Khóa lại để khôi phục độ chính xác chuẩn.
""",
        "key_takeaways": [
            "Một mô hình IVIVC Mức A vững chắc luôn bắt đầu từ một hàm đáp ứng xung đơn vị c_δ(t) được xác định chính xác và không bị lệch cấu trúc ngăn ở Phân hệ 1.",
            "Nếu thuốc có thải trừ bão hòa Michaelis-Menten, không được dùng tích chập tuyến tính mà phải dùng phương pháp giải chập hiệu chỉnh phi tuyến (như nhánh Michaelis-Menten ở Phân hệ 2).",
            "Khi sử dụng kết quả của Phân hệ 1 cho báo cáo nghiên cứu, luôn phải báo cáo kèm theo đường dùng tham chiếu, trọng số hồi quy w_i, chỉ số AIC/BIC và biểu đồ chẩn đoán WRES.",
        ],
        "quiz": {
            "question": "Điều gì sẽ xảy ra ở Phân hệ 2 (Giải chập) nếu dược chất thực sự tuân theo dược động học 2 ngăn có pha phân bố mô rất mạnh (k12 lớn), nhưng người phân tích lại chọn khóa Mô hình 1 ngăn tại Phân hệ 1?",
            "options": [
                "A. Không có ảnh hưởng gì vì số ngăn chỉ mang tính hình thức.",
                "B. Quá trình phân bố thuốc từ máu vào mô ngoại vi bị bỏ qua, làm đường cong hấp thu giải chập bị biến dạng và sai lệch tốc độ hấp thu đầu kỳ.",
                "C. Độ hòa tan in vitro ở Phân hệ 3 sẽ bị thay đổi.",
                "D. Liều dùng đường uống tự động giảm đi một nửa.",
            ],
            "correct_idx": 1,
            "explanation": (
                r"**Đáp án đúng là B.** Khi khóa Mô hình 1 ngăn ($k_{12} = k_{21} = 0$), hàm $c_{\delta}(t)$ mất đi pha phân bố nhanh $\alpha$. "
                r"Khi đưa sang Phân hệ 2 để giải chập Volterra hoặc Loo-Riegelman, thuật toán không biết rằng sự sụt giảm nồng độ nhanh sau đỉnh "
                r"là do phân bố vào mô, dẫn đến biến dạng hồ sơ tốc độ hấp thu $R_{in}(t)$ và giảm chất lượng tương quan IVIVC ở Phân hệ 4–5."
            ),
        },
        "references_and_next": {
            "refs": "US FDA (1997); Loo & Riegelman (1968); Proost (1985); Macheras & Chryssafidis (2020).",
            "next_topic_id": "SL_B1",
            "next_topic_title": "Quay lại Bài B1: Ôn tập từ đầu lộ trình",
        },
    },
]


# ==============================================================================
# 5. DỮ LIỆU MỤC G: HỆ THỐNG CÂU HỎI GỢI Ý & TỰ KIỂM TRA (16 CÂU × 4 LOẠI × 3 CẤP ĐỘ)
# ==============================================================================

TAB1_GUIDING_QUESTIONS: List[Dict[str, Any]] = [
    # --- 7.1. CÂU HỎI HIỂU KHÁI NIỆM (CONCEPTUAL UNDERSTANDING) ---
    {
        "id": "GQ_01",
        "q_type": "7.1. Câu hỏi hiểu khái niệm",
        "level": "1. Cơ bản",
        "context_target": "header_workflow",
        "format": "Trắc nghiệm 4 lựa chọn",
        "question": "Hàm đáp ứng xung đơn vị UIR c_δ(t) được thiết lập tại Phân hệ 1 có ý nghĩa khoa học cốt lõi là gì trong mô hình IVIVC?",
        "options": [
            "A. Biểu diễn tốc độ hòa tan của viên thuốc trong môi trường đệm pH 6.8.",
            "B. Biểu diễn đáp ứng nồng độ huyết tương theo thời gian khi đưa tức thời 1 đơn vị liều (1 mg) dược chất vào tuần hoàn chung, đặc trưng cho quá trình phân bố và thải trừ nội tại.",
            "C. Biểu diễn nồng độ thuốc tối đa cho phép trong máu để không gây độc tính.",
            "D. Biểu diễn tỷ lệ phần trăm thuốc bị phân hủy trong dạ dày.",
        ],
        "correct_idx": 1,
        "hint": "Hãy chú ý đến chữ 'Unit Impulse' (Xung đơn vị = 1 đơn vị liều tức thời) và thứ nguyên L⁻¹ của hàm c_δ(t).",
        "explanation": (
            "**Đáp án đúng là B.** Hàm $c_{\\delta}(t) = \\sum (A_i / D_{ref}) e^{-\\lambda_i t}$ có thứ nguyên $\\text{L}^{-1}$ "
            "(tức $(\\text{mg/L})/\\text{mg}$), mô tả đáp ứng nồng độ của cơ thể với $1\\text{ mg}$ thuốc đưa tức thời vào ngăn trung tâm. "
            "Đây là hàm truyền đạt hệ thống dùng để tách quá trình hấp thu ra khỏi quá trình phân bố – thải trừ."
        ),
    },
    {
        "id": "GQ_02",
        "q_type": "7.1. Câu hỏi hiểu khái niệm",
        "level": "1. Cơ bản",
        "context_target": "results_table",
        "format": "Trắc nghiệm 4 lựa chọn",
        "question": "Vì sao trong mô hình dược động học 2 ngăn và 3 ngăn, thể tích phân bố ở trạng thái cân bằng (Vdss) luôn lớn hơn thể tích phân bố ngăn trung tâm (Vc)?",
        "options": [
            "A. Vì Vdss bao gồm cả thể tích ngăn trung tâm Vc cộng với thể tích biểu kiến của các ngăn mô ngoại vi (Vp1 + Vp2) nơi thuốc khuếch tán vào.",
            "B. Vì Vc chỉ tính thể tích hồng cầu còn Vdss tính thể tích huyết tương.",
            "C. Vì thuốc bị mất đi qua nước tiểu nên thể tích tăng lên.",
            "D. Đó là sai số làm tròn của máy tính, về lý thuyết Vc luôn bằng Vdss.",
        ],
        "correct_idx": 0,
        "hint": "Xem công thức Vdss = Vc · (1 + k12/k21 + k13/k31).",
        "explanation": (
            "**Đáp án đúng là A.** Ngay tại $t=0$ sau tiêm Bolus, thuốc mới chỉ phân bố trong ngăn trung tâm nên $V_c = D_{ref}/C_0$. "
            "Khi đạt trạng thái cân bằng phân bố giữa máu và mô, lượng thuốc trong mô ngoại vi đạt tỷ lệ $k_{12}/k_{21}$ và $k_{13}/k_{31}$ "
            "so với ngăn trung tâm, làm tổng thể tích phân bố biểu kiến tăng lên thành $V_{dss} = V_c + V_{p1} + V_{p2} > V_c$."
        ),
    },
    {
        "id": "GQ_03",
        "q_type": "7.1. Câu hỏi hiểu khái niệm",
        "level": "2. Trung cấp",
        "context_target": "header_workflow",
        "format": "Tình huống mở / Tự luận suy ngẫm",
        "question": "Phương pháp thiết lập hàm UIR tại Phân hệ 1 dựa trên những giả định nền tảng nào của lý thuyết hệ thống? Tại sao giả định 'Tuyến tính và Bất biến theo thời gian (LTI)' lại bắt buộc để kết nối Phân hệ 1 với Phân hệ 2 và Phân hệ 5?",
        "options": [],
        "correct_idx": None,
        "hint": "Hãy nghĩ xem điều gì xảy ra với tích phân chập Volterra C(t) = ∫ R_in(τ)·c_δ(t-τ)dτ nếu k10 thay đổi theo nồng độ C hoặc theo thời điểm trong ngày.",
        "explanation": (
            "**Lời giải & Phân tích chuyên sâu:**\n"
            "1. **Giả định Tuyến tính (Superposition & Homogeneity):** Tốc độ vận chuyển giữa các ngăn và tốc độ thải trừ phải tuân theo động học bậc 1 tuyến tính ($dX/dt = -k X$). Nhờ đó đáp ứng với một quá trình hấp thu liên tục $R_{in}(t)$ bằng tổng tích phân (tích chập) của các đáp ứng xung vi phân $R_{in}(\\tau)d\\tau \\cdot c_{\\delta}(t-\\tau)$.\n"
            "2. **Giả định Bất biến theo thời gian (Time-Invariance / Stationarity):** Bộ thông số $(V_c, CL, k_{10}, k_{12}, k_{21})$ của dược chất không thay đổi giữa đợt thử nghiệm đường tham chiếu (IV/IR) và đợt thử nghiệm viên giải phóng kéo dài (ER), cũng như không thay đổi từ giờ đầu đến giờ thứ 24 (không bị cảm ứng/ức chế enzym cấp tính hay nhịp sinh học lớn)."
        ),
    },
    {
        "id": "GQ_04",
        "q_type": "7.1. Câu hỏi hiểu khái niệm",
        "level": "2. Trung cấp",
        "context_target": "input_params",
        "format": "Trắc nghiệm 4 lựa chọn",
        "question": "Vì sao khi chọn đường dùng tham chiếu là 'Truyền tĩnh mạch (IV Infusion)', ta bắt buộc phải cung cấp chính xác tham số 'Thời gian truyền T_inf (h)'?",
        "options": [
            "A. Để phần mềm đổi màu đồ thị cho đẹp hơn.",
            "B. Để khử thừa số tích phân truyền tĩnh mạch (1 - e^(-λ_i·T_inf))/(λ_i·T_inf) ra khỏi nồng độ đo được, từ đó khôi phục đúng hệ số biên độ đáp ứng xung tức thời c_i = A_i / D_ref.",
            "C. Vì truyền tĩnh mạch không có quá trình thải trừ thuốc trong lúc truyền.",
            "D. Để tính độ hòa tan in vitro của dung dịch tiêm truyền.",
        ],
        "correct_idx": 1,
        "hint": "Xem phương trình nồng độ truyền tĩnh mạch với yếu tố hiệu chỉnh thời gian truyền T_inf trong Mục 3.",
        "explanation": (
            "**Đáp án đúng là B.** Trong suốt thời gian truyền $T_{inf}$, thuốc vừa đi vào máu với tốc độ $R_0 = D_{ref}/T_{inf}$ vừa đồng thời "
            "phân bố và thải trừ. Nồng độ tại đỉnh kết thúc truyền thấp hơn nồng độ tiêm Bolus tức thời một thừa số $\\frac{1 - e^{-\\lambda_i T_{inf}}}{\\lambda_i T_{inf}}$. "
            "Cung cấp đúng $T_{inf}$ giúp phương trình khớp khử chính xác thừa số này để trả về biên độ $A_i$ tương đương Bolus."
        ),
    },

    # --- 7.2. CÂU HỎI HIỂU PHƯƠNG PHÁP (METHODOLOGICAL UNDERSTANDING) ---
    {
        "id": "GQ_05",
        "q_type": "7.2. Câu hỏi hiểu phương pháp",
        "level": "1. Cơ bản",
        "context_target": "input_params",
        "format": "Trắc nghiệm 4 lựa chọn",
        "question": "Khi nào người nghiên cứu nên sử dụng tùy chọn 'Dung dịch uống / Giải phóng ngay (Oral Solution / IR)' tại Phân hệ 1 thay vì đường tiêm tĩnh mạch?",
        "options": [
            "A. Bất cứ lúc nào vì dung dịch uống luôn chính xác hơn tiêm tĩnh mạch.",
            "B. Khi dược chất không có chế phẩm tiêm tĩnh mạch được cấp phép hoặc không thể tiêm tĩnh mạch cho người tình nguyện vì lý do độ tan/an toàn đạo đức (theo hướng dẫn US FDA 1997).",
            "C. Khi muốn bỏ qua việc nhập liều dùng D_ref.",
            "D. Khi viên giải phóng kéo dài (ER) không tan trong nước.",
        ],
        "correct_idx": 1,
        "hint": "Tham khảo hướng dẫn FDA (1997) Guidance for Industry: Extended Release Oral Dosage Forms.",
        "explanation": (
            "**Đáp án đúng là B.** Đường tiêm tĩnh mạch (IV Bolus / IV Infusion) luôn là tiêu chuẩn vàng để xác định UIR tuyệt đối. "
            "Tuy nhiên, trong thực tế phát triển thuốc, nhiều hoạt chất mới hoặc thuốc nhóm BCS I/II chỉ có dạng uống. Khi đó FDA cho phép "
            "dùng Dung dịch uống hoặc viên IR làm tham chiếu ở Phân hệ 1 để khử $k_a$ và xác định hàm UIR tương đối phục vụ giải chập."
        ),
    },
    {
        "id": "GQ_06",
        "q_type": "7.2. Câu hỏi hiểu phương pháp",
        "level": "2. Trung cấp",
        "context_target": "input_params",
        "format": "Trắc nghiệm 4 lựa chọn",
        "question": "Nếu dữ liệu nồng độ huyết tương trải rộng trên 3 bậc độ lớn (ví dụ từ 50 mg/L ở 0.25 h xuống 0.05 mg/L ở 24 h) và có sai số phân tích tỷ lệ thuận với nồng độ (CV% không đổi), việc giữ nguyên trọng số 'Đồng nhất (w = 1)' sẽ gây ra hậu quả gì?",
        "options": [
            "A. Đường cong khớp sẽ bám rất sát các điểm nồng độ thấp ở 24 h nhưng lệch ở 0.25 h.",
            "B. Các điểm nồng độ cao đầu kỳ (50 mg/L) chi phối toàn bộ hàm mục tiêu WSS, khiến đường cong khớp bị lệch ở vùng đuôi nồng độ thấp (12–24 h) và ước lượng sai hằng số thải trừ cuối λz.",
            "C. Không có ảnh hưởng gì vì kết quả hồi quy không phụ thuộc trọng số.",
            "D. Phần mềm sẽ tự động xóa các điểm nồng độ dưới 1 mg/L.",
        ],
        "correct_idx": 1,
        "hint": "So sánh bình phương sai số (5% của 50 mg/L)² = 6.25 với (5% của 0.05 mg/L)² = 0.00000625.",
        "explanation": (
            "**Đáp án đúng là B.** Với $w_i = 1$, bình phương phần dư ở $50\\text{ mg/L}$ lớn gấp $10^6$ lần ở $0.05\\text{ mg/L}$. "
            "Thuật toán tối ưu sẽ hy sinh độ chính xác ở pha cuối để giảm một lượng cực nhỏ sai số ở pha đầu. Trong trường hợp này, "
            "cần chuyển sang trọng số nghịch đảo (`w = 1/Y_obs` hoặc `1/Y_obs^2`) để bảo vệ độ chính xác của $\\lambda_z$ và $t_{1/2}$."
        ),
    },
    {
        "id": "GQ_07",
        "q_type": "7.2. Câu hỏi hiểu phương pháp",
        "level": "2. Trung cấp",
        "context_target": "input_params",
        "format": "Tình huống mở / Tự luận suy ngẫm",
        "question": "Nếu bạn giữ nguyên bảng dữ liệu nồng độ - thời gian nhưng tăng gấp đôi giá trị 'Liều dùng tham chiếu (D_ref)' từ 100 mg lên 200 mg, thì các thông số nào trên bảng kết quả Phân hệ 1 sẽ thay đổi và các thông số nào sẽ giữ nguyên không đổi? Vì sao?",
        "options": [],
        "correct_idx": None,
        "hint": "Phân biệt các thông số phụ thuộc liều (Vc, Vdss, CL, c_i) và các thông số chỉ phụ thuộc hình dạng đường cong nồng độ (A_i, λ_i, k10, k12, k21, AUC, t1/2, AIC, R²).",
        "explanation": (
            "**Lời giải kiểm chứng toán học:**\n"
            "- **Các thông số GIỮ NGUYÊN KHÔNG ĐỔI:**\n"
            "  - Biên độ nồng độ $A_i$ ($\\text{mg/L}$), hằng số tốc độ vĩ mô $\\lambda_i$ ($\\text{h}^{-1}$), thời gian bán thải $t_{1/2,\\lambda_z}$ ($\\text{h}$).\n"
            "  - Các hằng số tốc độ vi mô $k_{10}, k_{12}, k_{21}$ ($\\text{h}^{-1}$), diện tích $AUC_{0-\\infty}$ ($\\text{mg}\\cdot\\text{h/L}$) và $MRT_{IV}$ ($\\text{h}$).\n"
            "  - Toàn bộ các chỉ số thống kê $WSS, R^2, R^2_{adj}, AIC, BIC$ và đồ thị $WRES$.\n"
            "- **Các thông số THAY ĐỔI TỶ LỆ THUẬN / NGHỊCH VỚI $D_{ref}$:**\n"
            "  - Thể tích phân bố $V_c = D_{ref}/C_0$ và $V_{dss}$ **tăng gấp đôi**.\n"
            "  - Độ thanh thải $CL = D_{ref}/AUC_{0-\\infty}$ **tăng gấp đôi**.\n"
            "  - Hệ số biên độ hàm đáp ứng xung đơn vị $c_i = A_i / D_{ref}$ **giảm đi một nửa**!"
        ),
    },
    {
        "id": "GQ_08",
        "q_type": "7.2. Câu hỏi hiểu phương pháp",
        "level": "3. Nâng cao",
        "context_target": "feathering_table",
        "format": "Trắc nghiệm 4 lựa chọn",
        "question": "Vì sao trong mô hình hóa PK tại Phân hệ 1, phương pháp Tách phần dư (Feathering) chỉ nên dùng làm bước khởi tạo tham số ban đầu trước khi tối ưu hóa phi tuyến có trọng số (WNLS) toàn bộ đường cong?",
        "options": [
            "A. Vì Feathering không tính được cho mô hình 2 ngăn.",
            "B. Vì Feathering hồi quy tuần tự từng pha trên thang log nên sai số từ pha cuối dễ truyền cộng dồn sang các pha trước và chưa tối ưu đồng thời toàn bộ tham số theo trọng số w_i đã chọn.",
            "C. Vì Feathering luôn cho giá trị âm.",
            "D. Vì Feathering chỉ áp dụng được khi nồng độ đo bằng đơn vị µg/L.",
        ],
        "correct_idx": 1,
        "hint": "Xem mục 3.2 và 3.3 của Phương pháp M3 (Feathering).",
        "explanation": (
            r"**Đáp án đúng là B.** Feathering tách tuần tự từ pha chậm đến pha nhanh nên chịu hiệu ứng tích lũy sai số (*error propagation*) "
            r"và đòi hỏi các pha tách biệt rất xa ($\lambda_1 \gg \lambda_2$). Ngược lại, nếu tối ưu hóa phi tuyến mà khởi tạo mù "
            r"thì dễ kẹt ở cực tiểu địa phương. Sự kết hợp **Feathering (tạo nghiệm khởi tạo hợp lý) + WNLS (tối ưu đồng thời toàn bộ tham số theo trọng số)** "
            r"mang lại cả độ hội tụ ổn định lẫn ước lượng thông số PK ($V_c, V_{dss}, CL, \lambda_i$) chính xác nhất."
        ),
    },

    # --- 7.3. CÂU HỎI DIỄN GIẢI KẾT QUẢ (RESULT INTERPRETATION) ---
    {
        "id": "GQ_09",
        "q_type": "7.3. Câu hỏi diễn giải kết quả",
        "level": "1. Cơ bản",
        "context_target": "results_table",
        "format": "Trắc nghiệm 4 lựa chọn",
        "question": "Trên Bảng Xếp hạng 3 Mô hình Ngăn của bộ dữ liệu mẫu IV Bolus, ta có: Mô hình 1 ngăn (AIC = +30.40, R²_adj = 0.8926), Mô hình 2 ngăn (AIC = -61.87 ★, R²_adj = 0.99995), Mô hình 3 ngăn (AIC = -57.87, R²_adj = 0.99993). Kết luận nào sau đây là đúng?",
        "options": [
            "A. Chọn Mô hình 1 ngăn vì có AIC dương lớn nhất.",
            "B. Chọn Mô hình 3 ngăn vì càng nhiều ngăn thì mô hình càng hiện đại.",
            "C. Chọn Mô hình 2 ngăn vì đạt AIC nhỏ nhất (-61.87) và R²_adj cao nhất; việc chuyển từ 2 ngăn lên 3 ngăn không làm giảm thêm sai số WSS mà chỉ làm tăng AIC thêm +4.0 đơn vị do dư thừa 2 tham số.",
            "D. Cả 3 mô hình đều không sử dụng được vì AIC mang dấu âm.",
        ],
        "correct_idx": 2,
        "hint": "Theo tiêu chuẩn Akaike, giá trị AIC càng nhỏ (càng âm) thì mô hình càng tối ưu.",
        "explanation": (
            "**Đáp án đúng là C.** Giá trị $AIC$ có thể dương hoặc âm (vì khi $WSS < 1$ thì $\\ln(WSS) < 0$). Quy tắc bất di bất dịch là "
            "**chọn mô hình có $AIC$ đại số nhỏ nhất** ($-61.87 < -57.87 < +30.40$). Sự giảm $92.27$ điểm $AIC$ từ 1 ngăn xuống 2 ngăn chứng tỏ "
            "pha phân bố ngoại vi là có thật và rất mạnh; trong khi sự tăng $+4.0$ điểm $AIC$ từ 2 ngăn lên 3 ngăn chứng tỏ ngăn thứ 3 là dư thừa."
        ),
    },
    {
        "id": "GQ_10",
        "q_type": "7.3. Câu hỏi diễn giải kết quả",
        "level": "2. Trung cấp",
        "context_target": "charts_wres",
        "format": "Trắc nghiệm 4 lựa chọn",
        "question": "Khi quan sát đồ thị 'Phần dư có Trọng số (WRES)' theo thời gian, nếu các điểm WRES của một mô hình không dao động ngẫu nhiên quanh đường 0 mà xếp thành hình chữ U rõ rệt (dương ở đầu, âm sâu ở giữa, dương ở cuối), điều đó phản ánh đặc điểm gì của mô hình?",
        "options": [
            "A. Mô hình đã khớp hoàn hảo với dữ liệu thực nghiệm.",
            "B. Mô hình đang thiếu số hạng hàm mũ (thiếu ngăn, ví dụ dùng mô hình 1 ngăn cho dữ liệu thực tế có 2–3 ngăn), dẫn đến sai lệch hệ thống (structural bias).",
            "C. Đơn vị nồng độ nhập vào bị sai.",
            "D. Thuốc không được hấp thu vào máu.",
        ],
        "correct_idx": 1,
        "hint": "Hãy xem Sơ đồ D3 (Chẩn đoán Phần dư WRES) hoặc đối chiếu đường WRES cam (1 ngăn) với đường xanh (2 ngăn).",
        "explanation": (
            "**Đáp án đúng là B.** Khi một đường thẳng đơn mũ (1 ngăn trên semi-log) cố gắng cắt qua một đường cong lõm đa mũ (2 ngăn), "
            "nó bắt buộc phải đi thấp hơn dữ liệu ở đầu kỳ ($C_{obs} > C_{pred} \\implies WRES > 0$), đi cao hơn dữ liệu ở giữa kỳ ($WRES < 0$) "
            "và lại đi thấp hơn dữ liệu ở cuối kỳ ($WRES > 0$). Mẫu hình chữ U trên đồ thị WRES là bằng chứng trực quan rõ nhất để bác bỏ mô hình ít ngăn."
        ),
    },
    {
        "id": "GQ_11",
        "q_type": "7.3. Câu hỏi diễn giải kết quả",
        "level": "2. Trung cấp",
        "context_target": "results_table",
        "format": "Tình huống mở / Tự luận suy ngẫm",
        "question": "Giả sử sau khi chạy Phân hệ 1 cho một thuốc tiêm tĩnh mạch (Liều 100 mg), bạn thu được kết quả: Vc = 5000 L, Vdss = 12000 L và CL = 1500 L/h (trong khi thể tích huyết tương người chỉ khoảng 3 L và tổng lượng nước cơ thể khoảng 42 L). Những nguyên nhân nào có thể gây ra kết quả bất thường này và bạn cần kiểm tra lại điều gì?",
        "options": [],
        "correct_idx": None,
        "hint": "Hãy kiểm tra mối liên hệ giữa đơn vị Liều (mg) và đơn vị Nồng độ (ng/mL = µg/L so với mg/L)!",
        "explanation": (
            "**Phân tích nguyên nhân & Cách khắc phục:**\n"
            "1. **Nguyên nhân phổ biến nhất (90% trường hợp): Lệch đơn vị Nồng độ – Liều dùng ( gấp 1000 lần)!**\n"
            "   - Nồng độ trong phiếu phân tích thực tế có đơn vị là **$(\\text{ng/mL} = \\mu\\text{g/L})$**, nhưng người dùng lại để mặc định ô `Đơn vị Nồng độ` là `$\\text{mg/L}$`.\n"
            "   - Khi đó phần mềm hiểu nồng độ cao hơn thực tế $1000$ lần, hoặc ngược lại khi nồng độ nhập vào là số nhỏ mà liều để lớn làm $V_c = D_{ref}/C_0$ bị nhân/chia sai hệ số $1000$ (ví dụ thực tế $V_c = 5\\text{ L}, V_{dss} = 12\\text{ L}, CL = 1.5\\text{ L/h}$ bị phóng đại thành $5000\\text{ L}, 12000\\text{ L}, 1500\\text{ L/h}$).\n"
            "2. **Nguyên nhân sinh dược học thực tế (nếu đơn vị đã hoàn toàn đúng):**\n"
            "   - Một số thuốc thân dầu mạnh (như amiodarone, chloroquine) gắn kết cực mạnh vào mô mỡ/mô cơ có thể có $V_{dss}$ biểu kiến hàng nghìn Lít, hoặc thuốc bị phân hủy nhanh ngay trong máu làm $CL$ biểu kiến vượt lưu lượng máu gan."
        ),
    },
    {
        "id": "GQ_12",
        "q_type": "7.3. Câu hỏi diễn giải kết quả",
        "level": "3. Nâng cao",
        "context_target": "results_table",
        "format": "Trắc nghiệm 4 lựa chọn",
        "question": "Từ các kết quả của riêng Phân hệ 1 (với dữ liệu tiêm tĩnh mạch tham chiếu), ta CÓ THỂ kết luận điều gì và KHÔNG THỂ kết luận điều gì?",
        "options": [
            "A. Có thể kết luận đầy đủ về cả động học thải trừ lẫn tốc độ giải phóng của viên nén giải phóng kéo dài (ER).",
            "B. Có thể kết luận chính xác về động học phân bố – thải trừ hệ thống (Vc, Vdss, CL, k10, k12, k21, t1/2,λz) và hàm đáp ứng xung c_δ(t) của dược chất; nhưng CHƯA THỂ kết luận bất kỳ điều gì về tốc độ/mức độ hấp thu hay tương quan IVIVC của các viên thử nghiệm đường uống nếu chưa chạy Phân hệ 2, 3, 4.",
            "C. Không thể rút ra bất kỳ thông số dược động học nào.",
            "D. Có thể kết luận ngay thuốc đạt tương đương sinh học (BE).",
        ],
        "correct_idx": 1,
        "hint": "Phân hệ 1 chỉ xử lý dữ liệu đường dùng tham chiếu (IV Bolus / IV Infusion / Oral Solution).",
        "explanation": (
            "**Đáp án đúng là B.** Phân hệ 1 chỉ đặc trưng hóa **hệ thống cơ thể đối với hoạt chất** (thông qua đường tham chiếu IV/IR) "
            "để tạo ra công cụ toán học $c_{\\delta}(t)$. Mọi kết luận về động học hấp thu của viên ER, mô hình hòa tan *in vitro* hay "
            "mối tương quan IVIVC Mức A/B/C đều phải chờ kết quả giải chập ở Phân hệ 2 và hồi quy ở Phân hệ 4–5."
        ),
    },

    # --- 7.4. CÂU HỎI NÂNG CAO (ADVANCED & CRITICAL THINKING) ---
    {
        "id": "GQ_13",
        "q_type": "7.4. Câu hỏi nâng cao",
        "level": "3. Nâng cao",
        "context_target": "header_workflow",
        "format": "Trắc nghiệm 4 lựa chọn",
        "question": "Điều gì sẽ xảy ra nếu dược chất có động học thải trừ bão hòa Michaelis-Menten (phi tuyến theo nồng độ) ở liều điều trị, nhưng người dùng vẫn áp dụng mô hình đa ngăn tuyến tính tại Phân hệ 1 để khóa hàm UIR?",
        "options": [
            "A. Đường cong bán lôgarit sẽ thẳng hoàn toàn và R² luôn bằng 1.0.",
            "B. Đồ thị bán lôgarit bị cong lồi dạng 'gậy khúc côn cầu' (hockey-stick), các thông số CL và t1/2 ước lượng được bị phụ thuộc vào liều dùng, và phép giải chập/tích chập tuyến tính ở các phân hệ sau sẽ bị sai lệch hệ thống (cần dùng hiệu chỉnh Michaelis-Menten ở Phân hệ 2).",
            "C. Thể tích phân bố Vc sẽ giảm xuống bằng 0.",
            "D. Thời gian truyền T_inf sẽ tự động tăng lên.",
        ],
        "correct_idx": 1,
        "hint": "Xem Bài tự học nâng cao SL_A2 về giới hạn của giả định hệ thống tuyến tính LTI.",
        "explanation": (
            "**Đáp án đúng là B.** Khi thải trừ tuân theo động học bão hòa Michaelis-Menten ($v = V_{max}C/(K_m + C)$), nguyên lý chồng chất "
            "tuyến tính không còn hiệu lực. Khớp hàm đa mũ tuyến tính sẽ tạo ra phần dư hệ thống lớn và hàm $c_{\\delta}(t)$ thu được "
            "không thể dùng để ngoại suy cho các công thức có tốc độ giải phóng hay liều lượng khác nhau."
        ),
    },
    {
        "id": "GQ_14",
        "q_type": "7.4. Câu hỏi nâng cao",
        "level": "3. Nâng cao",
        "context_target": "results_table",
        "format": "Trắc nghiệm 4 lựa chọn",
        "question": "Có thể sử dụng phương pháp độc lập nào để kiểm tra chéo (cross-check) độ tin cậy của giá trị AUC_0-∞ và CL vừa được ước lượng bằng mô hình ngăn tại Phân hệ 1?",
        "options": [
            "A. So sánh với diện tích dưới đường cong tính bằng phương pháp hình thang phi ngăn (Non-Compartmental Analysis - NCA: Linear/Log Trapezoidal Rule + C_last/λ_z).",
            "B. So sánh với độ cứng của viên thuốc.",
            "C. So sánh với tốc độ khuấy cánh khuấy USP Apparatus 2.",
            "D. Không có phương pháp nào khác ngoài mô hình ngăn.",
        ],
        "correct_idx": 0,
        "hint": "Trong dược động học, phương pháp nào không cần giả định số ngăn mà vẫn tính được AUC và CL?",
        "explanation": (
            "**Đáp án đúng là A.** Phân tích phi ngăn (**NCA** — quy tắc hình thang tuyến tính/lôgarit kết hợp ngoại suy $C_{\\text{last}}/\\lambda_z$) "
            "là phương pháp chuẩn mực để kiểm tra chéo mô hình ngăn. Nếu mô hình ngăn được chọn đúng cấu trúc và đúng trọng số, giá trị "
            "$AUC_{0-\\infty} = \\sum (A_i/\\lambda_i)$ và $CL = D_{ref}/AUC_{0-\\infty}$ của Phân hệ 1 phải khớp với kết quả NCA trong phạm vi $\\pm 5\\%$."
        ),
    },
    {
        "id": "GQ_15",
        "q_type": "7.4. Câu hỏi nâng cao",
        "level": "3. Nâng cao",
        "context_target": "input_params",
        "format": "Tình huống mở / Tự luận suy ngẫm",
        "question": "Khi sử dụng 'Dung dịch uống (Oral Solution)' làm dữ liệu tham chiếu ở Phân hệ 1 (do không có dạng tiêm IV), hạn chế sinh dược học lớn nhất cần xem xét trước khi áp dụng hàm UIR này vào Phân hệ 2 (Giải chập viên ER) là gì?",
        "options": [],
        "correct_idx": None,
        "hint": "Hãy xét công thức c_δ,app(t) = F_sol · c_δ,IV(t) và giả định T_lag = 0 trong hàm eval_polyexp_oral_solution().",
        "explanation": (
            "**Phân tích 3 hạn chế cốt lõi cần lưu ý trong hồ sơ thẩm định:**\n"
            "1. **Tính tương đối theo Sinh khả dụng của dung dịch ($F_{sol}$):** Hàm UIR thu được từ dung dịch uống thực chất là $c_{\\delta,\\text{app}}(t) = F_{sol} \\cdot c_{\\delta,IV}(t)$. Do đó tại Phân hệ 2, giá trị $\\%F_{abs}(t)$ thu được là **sinh khả dụng tương đối so với dung dịch uống** ($F_{\\text{rel, vs Sol}}$), chỉ bằng sinh khả dụng tuyệt đối khi $F_{sol} \\approx 100\\%$.\n"
            "2. **Khả năng có thời gian trễ ($T_{lag} > 0$):** Nếu dữ liệu lâm sàng thực tế của dung dịch uống có $T_{lag} > 0$ do làm rỗng dạ dày chậm, hãy bật tùy chọn `Ước lượng thời gian trễ hấp thu T_lag (h)` ở Khung 1 để tránh sai lệch phần dư ở điểm đầu.\n"
            "3. **Nguy cơ nhầm lẫn thứ tự nghiệm (Flip-Flop / Identifiability giữa $k_a$ và $\\lambda_i$):** Nếu dung dịch uống có tốc độ hấp thu không đủ nhanh so với tốc độ phân bố $\\alpha$ ($k_a \\approx \\alpha$), việc tách riêng $k_a$ ra khỏi $\\alpha$ có độ bất định cao hơn nhiều so với đường tiêm IV."
        ),
    },
    {
        "id": "GQ_16",
        "q_type": "7.4. Câu hỏi nâng cao",
        "level": "3. Nâng cao",
        "context_target": "feathering_table",
        "format": "Tình huống mở / Tự luận suy ngẫm",
        "question": "Tại sao khi lịch lấy mẫu máu kết thúc quá sớm (ví dụ dừng lấy mẫu ở 8 h đối với một thuốc có thời gian bán thải pha cuối thực sự là 12 h), cả phương pháp Tách phần dư (Feathering) lẫn Hồi quy WNLS ở Phân hệ 1 đều sẽ ước lượng sai lệch nghiêm trọng hàm UIR? Sai lệch đó đi theo chiều hướng nào?",
        "options": [],
        "correct_idx": None,
        "hint": "Khi cắt cụt đường cong sớm, đoạn đang chuyển tiếp từ pha phân bố sang pha thải trừ sẽ bị nhận nhầm thành pha thải trừ cuối cùng.",
        "explanation": (
            "**Phân tích chiều hướng sai lệch khi cắt cụt mẫu sớm (Truncated Sampling Schedule):**\n"
            "1. **Ước lượng quá cao $\\lambda_z$ (Quá thấp $t_{1/2,\\lambda_z}$):** Đoạn cuối của lịch lấy mẫu ngắn ($4 - 8\\text{ h}$) vẫn còn chứa thành phần suy giảm của pha phân bố trung gian, nên độ dốc lớn hơn pha cuối thực sự $\\implies \\hat{\\lambda}_z > \\lambda_{z,\\text{thật}}$ và $\\hat{t}_{1/2} < t_{1/2,\\text{thật}}$.\n"
            "2. **Đánh giá thấp $AUC_{0-\\infty}$ và đánh giá quá cao $CL$:** Vì đuôi hàm mũ bị cắt dốc xuống quá nhanh, phần diện tích ngoại suy từ $t_{\\text{last}}$ đến $\\infty$ bị thiếu hụt $\\implies \\widehat{AUC}_{0-\\infty}$ thấp hơn thực tế $\\implies \\widehat{CL} = D_{ref}/\\widehat{AUC}_{0-\\infty}$ bị thổi phồng giả tạo.\n"
            "3. **Khuyến cáo thực hành:** Lịch lấy mẫu cho đường tham chiếu ở Phân hệ 1 phải kéo dài tối thiểu **$3$ đến $5$ lần $t_{1/2,\\lambda_z}$** (hoặc đến khi nồng độ giảm xuống $\\le 1/10 - 1/20$ nồng độ đỉnh $C_{max}$)."
        ),
    },
]


# ==============================================================================
# 6. DỮ LIỆU MỤC 8: HƯỚNG DẪN DIỄN GIẢI CHUYÊN SÂU TỪNG CHỈ SỐ & ĐỒ THỊ ĐẦU RA
# ==============================================================================

TAB1_RESULT_METRICS_GUIDE: List[Dict[str, str]] = [
    {
        "metric": "1. Chỉ số AIC (Akaike Information Criterion) & BIC (Bayesian Information Criterion)",
        "q1_meaning": "Đo lường chất lượng tương đối của mô hình thống kê dựa trên lý thuyết thông tin, cân bằng giữa độ khớp dữ liệu (N·ln WSS) và hình phạt số lượng tham số tự do (+2p với AIC hoặc +p·ln N với BIC).",
        "q2_good_bad": "Giá trị đại số CÀNG NHỎ (hoặc càng âm sâu) thì mô hình CÀNG TỐI ƯU. Một mô hình có AIC thấp hơn mô hình kia từ 2–4 đơn vị trở lên (ΔAIC ≤ -2 đến -4) được xem là vượt trội có ý nghĩa thống kê.",
        "q3_conclusion": "Xác định khách quan số ngăn dược động học tối ưu (1, 2 hay 3 ngăn) mà dữ liệu thực nghiệm thực sự hỗ trợ, ngăn chặn việc chọn mô hình quá phức tạp gây quá khớp (Overfitting).",
        "q4_NOT_conclude": "KHÔNG THỂ dùng giá trị tuyệt đối của AIC/BIC để nói rằng mô hình đã khớp tốt (vì nếu cả 3 mô hình đều tệ thì vẫn có 1 mô hình có AIC nhỏ nhất), và TUYỆT ĐỐI KHÔNG so sánh AIC giữa hai lần chạy có chế độ Trọng số (w_i) khác nhau hoặc đơn vị nồng độ khác nhau.",
        "q5_influence_factors": "Cỡ mẫu N, tổng bình phương sai số có trọng số WSS, số tham số p, chế độ trọng số w_i và hệ số quy đổi đơn vị nồng độ.",
        "q6_cross_check": "Kiểm tra đồng thời R²_adj (phải cao, thường > 0.98), đồ thị WRES (không có hình chữ U) và tỷ số giữa các hằng số tốc độ λ_i (không bị suy biến trùng nhau λ_2 ≈ λ_3).",
    },
    {
        "metric": "2. Hệ số xác định R² và R² hiệu chỉnh (R²_adj) & Tổng bình phương sai số có trọng số (WSS)",
        "q1_meaning": "WSS đo tổng bình phương độ lệch có trọng số; R² đo tỷ lệ phương sai của nồng độ thực nghiệm được giải thích bởi mô hình; R²_adj hiệu chỉnh R² theo bậc tự do (N - p - 1).",
        "q2_good_bad": "WSS càng nhỏ càng tốt (tiến về 0); R² và R²_adj càng gần 1.0 càng tốt (trong nghiên cứu PK tham chiếu chuẩn, R²_adj thường đạt ≥ 0.980 – 0.995). Nếu R² tăng nhưng R²_adj lại giảm khi thêm ngăn mới, ngăn mới đó là dư thừa.",
        "q3_conclusion": "Đánh giá mức độ sát thực tổng thể của đường cong dự đoán C_pred(t) so với các điểm đo C_obs(t).",
        "q4_NOT_conclude": "R² = 0.99 trên thang tuyến tính KHÔNG đảm bảo mô hình đã dự đoán đúng pha thải trừ cuối (vùng nồng độ thấp cuối kỳ có thể vẫn lệch 50% mà R² không nhận ra do bị vùng nồng độ cao đầu kỳ lấn át).",
        "q5_influence_factors": "Độ nhiễu sinh học/phân tích của dữ liệu, số lượng điểm lấy mẫu N so với số tham số p (nếu N ≤ p + 1 thì R²_adj không xác định/bằng R²).",
        "q6_cross_check": "Bắt buộc kiểm tra đường cong trên thang Bán lôgarit (Semi-log) ở các điểm cuối kỳ (12–24 h) và biểu đồ phần dư WRES.",
    },
    {
        "metric": "3. Đồ thị Phần dư có Trọng số (WRES) theo Thời gian",
        "q1_meaning": "Biểu diễn độ lệch chuẩn hóa theo trọng số WRES_i = √w_i · (C_obs,i - C_pred,i) tại từng thời điểm lấy mẫu t_i.",
        "q2_good_bad": "TỐT: Các điểm WRES phân bố ngẫu nhiên âm/dương quanh trục ngang y = 0 với biên độ nhỏ đồng đều. XẤU: Các điểm xếp thành quy luật hệ thống (hình chữ U, chữ S) hoặc biên độ loe rộng/thu hẹp dần (hình cái phễu).",
        "q3_conclusion": "Chẩn đoán chính xác bản chất lỗi của mô hình: Hình chữ U = thiếu ngăn động học (Under-parameterized); Hình cái phễu = chọn sai hàm trọng số phương sai w_i.",
        "q4_NOT_conclude": "Một điểm WRES đơn lẻ vọt cao bất thường (Outlier) tại 1 thời điểm duy nhất thường là sai số lấy mẫu/định lượng tại điểm đó chứ không phải do sai cấu trúc số ngăn của toàn hệ thống.",
        "q5_influence_factors": "Cấu trúc số ngăn (1, 2, 3 ngăn), lựa chọn hàm trọng số (1, 1/Y_obs, 1/Y_obs²) và các điểm dữ liệu ngoại lai (Outliers).",
        "q6_cross_check": "Đối chiếu trực tiếp vị trí thời gian có WRES lớn với độ lệch trên đồ thị Bán lôgarit (Semi-log).",
    },
    {
        "metric": "4. Các Thể tích Phân bố (Vc, Vdss) và Độ thanh thải Toàn thân (CL)",
        "q1_meaning": "Vc là thể tích ngăn trung tâm (máu + mô tưới máu nhanh); Vdss là tổng thể tích phân bố biểu kiến ở trạng thái cân bằng (Vc + Vp1 + Vp2); CL là thể tích huyết tương được lọc sạch thuốc hoàn toàn trong 1 giờ.",
        "q2_good_bad": "Phải mang giá trị dương hợp lý về mặt sinh lý (ở người trưởng thành 70 kg, Vc thường từ 3 – 50 L, Vdss luôn ≥ Vc; tỷ số Vdss / Vc phản ánh mức độ gắn kết mô ngoại vi).",
        "q3_conclusion": "Đánh giá mức độ phân bố thuốc ra mô ngoại vi và năng lực thải trừ nội tại của cơ thể; CL và AUC_0-∞ dùng làm mốc chuẩn tính sinh khả dụng tuyệt đối F ở Phân hệ 2.",
        "q4_NOT_conclude": "Khi dùng đường 'Dung dịch uống (Oral Solution)', các thông số tính được thực chất là thông số biểu kiến chia cho sinh khả dụng (Vc/F_sol, Vdss/F_sol, CL/F_sol) chứ không phải giá trị tĩnh mạch tuyệt đối nếu F_sol < 100%.",
        "q5_influence_factors": "Liều dùng tham chiếu D_ref, hệ số quy đổi đơn vị (f_dose / f_conc), sinh khả dụng F_sol (nếu uống) và độ chính xác ngoại suy diện tích vùng đuôi AUC.",
        "q6_cross_check": "Kiểm tra đẳng thức bất biến: CL × MRT_IV = Vdss và D_ref / AUC_0-∞ = CL; đối chiếu với phương pháp phi ngăn (NCA).",
    },
    {
        "metric": "5. Hằng số tốc độ vi mô (k10, k12, k21, k13, k31) & Phương trình Hàm UIR c_δ(t)",
        "q1_meaning": "k10 là hằng số tốc độ thải trừ từ ngăn trung tâm; k12, k21, k13, k31 là các hằng số tốc độ trao đổi chất bậc 1 giữa ngăn trung tâm và các ngăn ngoại vi; c_δ(t) là phương trình đáp ứng xung đơn vị.",
        "q2_good_bad": "Mọi hằng số k_ij và λ_i phải dương (> 0) và phân tách rõ rệt (λ1 > 2·λ2 > 4·λ3). Nếu λ2 ≈ λ3 hoặc k13, k31 quá nhỏ/quá lớn bất thường, mô hình 3 ngăn đang bị suy biến đa cộng tuyến.",
        "q3_conclusion": "Cung cấp bộ thông số cấu trúc bắt buộc để chạy giải chập Loo-Riegelman / Volterra ở Phân hệ 2 và tích chập dự đoán ở Phân hệ 5, 6, 7.",
        "q4_NOT_conclude": "Các hằng số k12, k21 mô tả động học trao đổi biểu kiến giữa các nhóm mô chứ không chỉ định đích danh tốc độ tưới máu của một cơ quan giải phẫu cụ thể (như mô hình PBPK).",
        "q5_influence_factors": "Mật độ lấy mẫu máu ở giai đoạn đầu (0.08 – 2 h quyết định α, k12) và độ dài thời gian lấy mẫu cuối kỳ (quyết định β, γ, k21, k10).",
        "q6_cross_check": "Kiểm tra tích và tổng theo Định lý Viète: ở 2 ngăn, k10 · k21 phải bằng đúng α · β và k10 + k12 + k21 phải bằng đúng α + β.",
    },
]


# ==============================================================================
# 7. DỮ LIỆU MỤC H: TÀI LIỆU THAM KHẢO KHOA HỌC & PHÁP QUY CHUẨN
# ==============================================================================

TAB1_REFERENCES_LIST: List[Dict[str, str]] = [
    {
        "code": "FDA (1997)",
        "citation": "U.S. Food and Drug Administration (CDER). *Guidance for Industry: Extended Release Oral Dosage Forms: Development, Evaluation, and Application of In Vitro/In Vivo Correlations (IVIVC)*. Rockville, MD, September 1997.",
        "relevance": "Quy định pháp quy gốc về việc sử dụng đường tiêm tĩnh mạch (IV Bolus/Infusion) hoặc dung dịch uống (Oral Solution / IR) để thiết lập hàm đáp ứng xung đơn vị (UIR) phục vụ giải chập và tích chập IVIVC.",
    },
    {
        "code": "EMA (2014)",
        "citation": "European Medicines Agency (CHMP). *Guideline on quality of oral modified release products* (EMA/CHMP/QWP/428693/2013). London, 2014.",
        "relevance": "Hướng dẫn tiêu chuẩn châu Âu về thiết kế nghiên cứu sinh khả dụng tham chiếu và thẩm định mô hình IVIVC cho thuốc giải phóng biến đổi.",
    },
    {
        "code": "Gibaldi & Perrier (1982)",
        "citation": "Gibaldi, M., & Perrier, D. *Pharmacokinetics* (2nd Edition). Marcel Dekker, Inc., New York, 1982.",
        "relevance": "Giáo trình kinh điển trình bày toàn bộ hệ phương trình vi phân mô hình 1, 2, 3 ngăn, công thức Định lý Viète quy đổi tham số vĩ mô – vi mô và Phương pháp Tách phần dư (Method of Residuals / Feathering).",
    },
    {
        "code": "Gabrielsson & Weiner (2016)",
        "citation": "Gabrielsson, J., & Weiner, D. *Pharmacokinetic and Pharmacodynamic Data Analysis: Concepts and Applications* (5th Edition). Swedish Pharmaceutical Press, Stockholm, 2016.",
        "relevance": "Tài liệu tham chiếu chuẩn về Hồi quy bình phương tối thiểu phi tuyến có trọng số (WNLS), lựa chọn trọng số (1, 1/Y, 1/Y²), phân tích phần dư có trọng số (WRES) và tính khả định danh tham số.",
    },
    {
        "code": "Yamaoka et al. (1978)",
        "citation": "Yamaoka, K., Nakagawa, T., & Uno, T. Application of Akaike's Information Criterion (AIC) in the evaluation of linear pharmacokinetic equations. *Journal of Pharmacokinetics and Biopharmaceutics*, 1978, 6(2), 165–175.",
        "relevance": "Công trình gốc thiết lập công thức AIC = N·ln(WSS) + 2p trong dược động học để lựa chọn số lượng ngăn (số hạng hàm mũ) tối ưu — công thức đang được triển khai trong `core/metrics.py`.",
    },
    {
        "code": "Loo & Riegelman (1968)",
        "citation": "Loo, J. C. K., & Riegelman, S. New method for calculating the intrinsic absorption rate of drugs. *Journal of Pharmaceutical Sciences*, 1968, 57(6), 918–928.",
        "relevance": "Chứng minh sự cần thiết phải xác định bộ hằng số tốc độ vi mô (k10, k12, k21) từ dữ liệu tiêm tĩnh mạch trước khi tính phần trăm hấp thu của thuốc đa ngăn.",
    },
    {
        "code": "Wagner (1976)",
        "citation": "Wagner, J. G. Linear pharmacokinetic equations allowing direct calculation of many needed pharmacokinetic parameters from the coefficients and exponents of polyexponential equations which have been fitted to the data. *Journal of Pharmacokinetics and Biopharmaceutics*, 1976, 4(5), 443–467.",
        "relevance": "Tổng hợp hệ thống phương trình đại số giải tích tính Vc, Vdss, CL, AUC, AUMC, MRT và hằng số vi mô cho mô hình n ngăn bất kỳ từ các cặp (A_i, λ_i).",
    },
    {
        "code": "Rowland & Tozer (2011)",
        "citation": "Rowland, M., & Tozer, T. N. *Clinical Pharmacokinetics and Pharmacodynamics: Concepts and Applications* (4th Edition). Lippincott Williams & Wilkins, Philadelphia, 2011.",
        "relevance": "Giải thích trực quan ý nghĩa sinh lý học của thể tích phân bố (Vc, Vdss), độ thanh thải (CL), thời gian bán thải (t1/2) và hiện tượng động học đảo pha (Flip-Flop).",
    },
]


# ==============================================================================
# 8. CÁC HÀM HIỂN THỊ SƠ ĐỒ TRỰC QUAN & HỖ TRỢ TRA CỨU (SINGLE SOURCE OF TRUTH)
# ==============================================================================

def render_diagram_by_type(diagram_type: str) -> None:
    """Hiển thị sơ đồ SVG tương ứng với mã `diagram_type`."""
    if diagram_type == "tab1_workflow":
        st.markdown(get_tab1_workflow_svg(), unsafe_allow_html=True)
    elif diagram_type == "lti_pipeline":
        st.markdown(get_route_uir_normalization_svg(), unsafe_allow_html=True)
    elif diagram_type == "volumes_clearance":
        st.markdown(get_volumes_clearance_diagram_svg(), unsafe_allow_html=True)
    elif diagram_type == "feathering":
        st.markdown(get_feathering_method_svg(), unsafe_allow_html=True)
    elif diagram_type == "wres_diagnostic":
        st.markdown(get_wres_diagnostic_svg(), unsafe_allow_html=True)
    elif diagram_type == "parsimony":
        st.markdown(get_model_selection_parsimony_svg(), unsafe_allow_html=True)
    elif diagram_type == "ivivc_pipeline":
        st.markdown(get_ivivc_pipeline_svg(), unsafe_allow_html=True)
    elif diagram_type == "pk_curves_compare":
        col_c1, col_c2, col_c3 = st.columns(3)
        with col_c1:
            st.markdown(get_pk_curve_svg("1_comp"), unsafe_allow_html=True)
        with col_c2:
            st.markdown(get_pk_curve_svg("2_comp"), unsafe_allow_html=True)
        with col_c3:
            st.markdown(get_pk_curve_svg("3_comp"), unsafe_allow_html=True)


def get_tab1_full_search_corpus() -> str:
    """Trả về toàn bộ văn bản của Hệ thống Trợ giúp Phân hệ 1 để phục vụ tìm kiếm toàn cục."""
    chunks: List[str] = [
        "Phân hệ 1 PK Tĩnh mạch Tham chiếu Thiết lập Hàm Đáp ứng Xung Đơn vị UIR",
        "IV Bolus IV Infusion Oral Solution Feathering Method of Residuals Viète",
        "Vc Vdss CL k10 k12 k21 k13 k31 AUC AUMC MRT t1/2 AIC BIC WSS WRES R2_adj",
    ]
    for p in TAB1_INPUT_PARAMETERS_HELP.values():
        chunks.append(
            f"{p['name_vi']} {p['name_en']} {p['state_key']} "
            f"{p['definition']} {p['scientific_meaning']} {p['impact_when_changed']}"
        )
    for m in TAB1_SCIENTIFIC_METHODS:
        chunks.append(
            f"{m['title']} {m['overview']} {m['theory']} "
            f"{m['equations']} {m['usage_guide']} {m['example']}"
        )
    for g in TAB1_GLOSSARY_ENTRIES:
        chunks.append(
            f"{g['term_vi']} {g['term_en']} {g['abbr']} {g['category']} "
            f"{g['definition']} {g['role_in_tab1']} {g['example']}"
        )
    for sl in TAB1_SELF_LEARNING_TOPICS:
        chunks.append(f"{sl['title']} {sl['theory']} {' '.join(sl['key_takeaways'])}")
    for gq in TAB1_GUIDING_QUESTIONS:
        chunks.append(f"{gq['question']} {gq['explanation']}")
    return "\n".join(chunks)


# ==============================================================================
# 9. CÁC HÀM RENDER CHO TRUNG TÂM TRỢ GIÚP TẬP TRUNG (CENTRALIZED HELP A–H)
# ==============================================================================

def render_tab1_live_diagnostics_banner() -> None:
    """Hiển thị bảng chẩn đoán trực tiếp trạng thái khóa mô hình UIR hiện tại của Phân hệ 1."""
    locked_uir = st.session_state.get("locked_uir_model")
    if locked_uir and isinstance(locked_uir, dict):
        n_c = locked_uir.get("n_comp", 2)
        pk_p = locked_uir.get("pk_params", {}) if isinstance(locked_uir.get("pk_params"), dict) else {}
        gof_p = locked_uir.get("gof", {}) if isinstance(locked_uir.get("gof"), dict) else {}

        vc_val = pk_p.get("Vc", locked_uir.get("Vc", 0.0))
        vdss_val = pk_p.get("Vdss", locked_uir.get("Vdss", 0.0))
        cl_val = pk_p.get("CL", locked_uir.get("CL", 0.0))
        k10_val = pk_p.get("k10", locked_uir.get("k10", 0.0))
        t12_val = pk_p.get("t12_term", locked_uir.get("t12_term", 0.0))
        aic_val = gof_p.get("AIC", locked_uir.get("AIC", 0.0))
        r2_adj_val = gof_p.get("R2_adj", locked_uir.get("R2_adj", 0.0))

        macro_pairs = locked_uir.get("macro_pairs", [])
        uir_terms = [f"{a:.4f}&middot;e<sup>-{l:.4f}&middot;t</sup>" for a, l in macro_pairs]
        uir_str = " + ".join(uir_terms) if uir_terms else "N/A"

        st.markdown(
            f"""
            <div style="background:linear-gradient(90deg, #eff6ff 0%, #f0fdf4 100%); border:1px solid #93c5fd; border-left:5px solid #2563eb; padding:12px 16px; border-radius:10px; margin-bottom:14px;">
                <div style="font-size:0.82rem; font-weight:700; color:#1e40af; text-transform:uppercase; letter-spacing:0.04em;">
                    📡 Chẩn đoán Trực tiếp Phiên làm việc (Live Workspace Diagnostics — Phân hệ 1)
                </div>
                <div style="font-size:0.9rem; color:#0f172a; margin-top:4px;">
                    • <b>Mô hình UIR đang khóa:</b> <span style="background:#dcfce7; color:#166534; padding:2px 8px; border-radius:99px; font-weight:700;">Mô hình {n_c} ngăn</span>
                    &nbsp;|&nbsp; <b>V<sub>c</sub>:</b> <code>{vc_val:.2f} L</code>
                    &nbsp;|&nbsp; <b>V<sub>dss</sub>:</b> <code>{vdss_val:.2f} L</code>
                    &nbsp;|&nbsp; <b>CL:</b> <code>{cl_val:.3f} L/h</code>
                    &nbsp;|&nbsp; <b>k<sub>10</sub>:</b> <code>{k10_val:.4f} h<sup>-1</sup></code>
                    &nbsp;|&nbsp; <b>t<sub>1/2,&lambda;<sub>z</sub></sub>:</b> <code>{t12_val:.2f} h</code>
                    &nbsp;|&nbsp; <b>AIC:</b> <code>{aic_val:.2f}</code>
                    &nbsp;|&nbsp; <b>R<sup>2</sup><sub>adj</sub>:</b> <code>{r2_adj_val:.5f}</code>
                </div>
                <div style="font-size:0.84rem; color:#1e3a8a; margin-top:4px;">
                    • <b>Phương trình đáp ứng xung đơn vị đang truyền sang Phân hệ 2–7:</b> <code>c<sub>&delta;</sub>(t) = {uir_str} [L<sup>-1</sup>]</code>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    else:
        st.info(
            "💡 **Trạng thái Phân hệ 1:** Hiện chưa có mô hình UIR nào được khóa trong phiên làm việc. "
            "Hãy nạp dữ liệu tại Phân hệ 1 và nhấn **🔒 Khóa Mô hình Đang chọn làm Hàm Tham chiếu UIR(t)**."
        )


def render_tab1_navigation_banner() -> None:
    """Hiển thị thanh thông báo điều hướng hai chiều và cấu trúc A–H của Trung tâm Trợ giúp Phân hệ 1."""
    target_sec = st.session_state.get("tab1_help_sub_section", "")
    target_item = st.session_state.get("tab1_help_target_item", "")

    st.markdown(
        """
        <div style="background:#f8fafc; border:1px solid #cbd5e1; border-radius:10px; padding:10px 14px; margin-bottom:12px;">
            <div style="font-weight:700; color:#0f172a; font-size:0.9rem; margin-bottom:4px;">
                🧭 Cấu trúc Chuẩn hóa Hệ thống Trợ giúp & Đào tạo Khoa học — Phân hệ 1 (Mục A → H)
            </div>
            <div style="font-size:0.82rem; color:#334155; line-height:1.5;">
                <b>Mục 1 (A & B):</b> Tổng quan Phân hệ 1 & Hướng dẫn Sử dụng Thực tế (Dữ liệu đầu vào, 5 tham số cấu hình, SOP 6 bước, Xử lý lỗi) &nbsp;|&nbsp;
                <b>Mục 2 (C & D):</b> Cơ sở Khoa học 5 Phương pháp (3.1 → 3.5) & Hệ thống 8 Sơ đồ Minh họa Trực quan &nbsp;|&nbsp;
                <b>Mục 3 (C.3 & Mục 8):</b> Toàn bộ Phương trình Toán học (Lý thuyết vs Thực tế Code) & Cẩm nang Diễn giải Kết quả &nbsp;|&nbsp;
                <b>Mục 4 (E):</b> Từ điển Thuật ngữ Chuyên ngành (28 thuật ngữ × 6 lĩnh vực, tra cứu Việt/Anh/Viết tắt) &nbsp;|&nbsp;
                <b>Mục 5 (F & G):</b> Hệ thống 8 Bài Tự học (Cơ bản → Trung cấp → Nâng cao) & 16 Câu hỏi Gợi ý Tương tác &nbsp;|&nbsp;
                <b>Mục 6 (H):</b> Tài liệu Tham khảo Pháp quy & Học thuật
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    if target_sec:
        item_note = f" (Chủ đề đích: `{target_item}`)" if target_item else ""
        st.success(
            f"🎯 **Đã điều hướng từ Phân hệ 1 đến:** `{target_sec}`{item_note}. "
            "Bạn có thể xem chi tiết ở các mục mở rộng bên dưới hoặc đóng cửa sổ này để quay lại màn hình tính toán (mọi kết quả đã khớp được bảo toàn 100%)."
        )


def render_tab1_section_overview_and_sop() -> None:
    """Render Mục 1 trong Trung tâm Trợ giúp: A. Tổng quan Phân hệ 1 + B. Hướng dẫn Sử dụng & Bảng Tham số."""
    st.markdown("### A. Tổng quan Khoa học & Kiến trúc Phân hệ 1")
    st.markdown(
        r"""
- **Tên phân hệ trong ứng dụng:** **Phân hệ 1: PK Tĩnh mạch / Tham chiếu & Thiết lập Hàm UIR** (`tabs/tab1_iv_reference.py` & `core/pk_models.py`).
- **Mục tiêu khoa học cốt lõi:**
  1. Khớp đồng thời **3 mô hình dược động học ngăn tuyến tính ($1, 2, 3\text{ ngăn}$)** trên dữ liệu nồng độ huyết tương theo thời gian của đường dùng tham chiếu (**Tiêm tĩnh mạch nhanh IV Bolus**, **Truyền tĩnh mạch IV Infusion**, hoặc **Dung dịch uống / Giải phóng ngay Oral Solution / IR**).
  2. Tách bỏ động học quá trình đưa thuốc vào (thời gian truyền $T_{\text{inf}}$ hoặc hằng số hấp thu $k_a$) và chuẩn hóa theo liều tham chiếu $D_{\text{ref}}$ để xác định **Hàm đáp ứng xung đơn vị ($\text{UIR}$, $c_{\delta}(t)$)**.
  3. Giải hệ phương trình đại số phi tuyến (**Định lý Viète**) để quy đổi các tham số vĩ mô $(A_i, \lambda_i)$ sang các tham số vi mô & sinh lý học ($V_c, V_{p1}, V_{p2}, V_{dss}, CL, k_{10}, k_{12}, k_{21}, k_{13}, k_{31}, AUC_{0-\infty}, AUMC_{0-\infty}, MRT_{\text{IV}}, t_{1/2,\lambda_z}$).
  4. Lựa chọn mô hình tối ưu theo **Tiêu chuẩn Thông tin Akaike ($AIC$)**, chẩn đoán phần dư có trọng số ($WRES$), và **Khóa mô hình (`locked_uir_model`)** làm nền tảng toán học cho:
     - **Phân hệ 2:** Giải chập *In Vivo* (Wagner-Nelson cần $k_{10}$; Loo-Riegelman cần $k_{10}, k_{12}, k_{21}$; Tích phân Volterra cần toàn bộ các cặp $(c_i, \lambda_i)$ của $c_{\delta}(t)$; tính Sinh khả dụng tuyệt đối $F$ cần $AUC_{0-\infty}/D_{\text{ref}}$).
     - **Phân hệ 4:** Tính Thời gian hấp thu trung bình $MAT = MRT_{\text{oral}} - MRT_{\text{IV}}$ cho tương quan IVIVC Mức B.
     - **Phân hệ 5, 6, 7:** Thực hiện phép tích chập tiến $C_{\text{pred}}(t) = R_{\text{in,pred}}(t) * c_{\delta}(t)$ để dự đoán đường cong nồng độ, thẩm định sai số dự đoán $\%PE$ và mô phỏng Tương đương sinh học ảo (VBE).
"""
    )

    st.markdown(get_tab1_workflow_svg(), unsafe_allow_html=True)

    st.markdown("---")
    st.markdown("### B.1. Yêu cầu Dữ liệu Đầu vào & Cơ chế Kiểm tra Hợp lệ Tự động")
    st.markdown(
        r"""
- **Bảng dữ liệu đầu vào (`tab1_iv_df`):** Gồm 2 cột bắt buộc:
  1. `Time`: Thời điểm lấy mẫu máu sau khi dùng thuốc (số thực $\ge 0$).
  2. `Conc`: Nồng độ dược chất đo được trong huyết tương tại thời điểm tương ứng (số thực $\ge 0$).
- **Quy tắc tiền xử lý & lọc dữ liệu tự động trong mã nguồn (`ensure_tab1_fitted` & `fit_all_iv_models`):**
  - Tự động loại bỏ các dòng trống (`NaN`) hoặc không phải số (`pd.to_numeric(..., errors='coerce')`).
  - Tự động cộng dịch chuyển gốc thời gian $+10^{-5}\text{ h}$ nếu điểm đầu tiên có $t = 0$ trong đường Truyền tĩnh mạch hoặc Dung dịch uống để tránh chia cho $0$.
  - Tự động lọc giữ lại các điểm có nồng độ thực sự dương (`Conc > 0`) khi khớp hàm mũ và lấy lôgarit.
  - **Số điểm dữ liệu dương tối thiểu bắt buộc:** Phải có ít nhất **$N \ge 4$ điểm có `Conc > 0`** (nếu $N < 4$, ứng dụng sẽ dừng tính toán và hiển thị thông báo cảnh báo). Để ước lượng tin cậy mô hình 2 ngăn cần $N \ge 8-10$ điểm; mô hình 3 ngăn cần $N \ge 12-15$ điểm kéo dài tối thiểu $3 - 5\text{ lần } t_{1/2,\lambda_z}$.
"""
    )

    st.markdown("### B.2. Ý nghĩa Chi tiết của 5 Tham số & Tùy chọn Cấu hình Đầu vào")
    for p in TAB1_INPUT_PARAMETERS_HELP.values():
        with st.container(border=True):
            st.markdown(
                f"**🔹 {format_help_markdown(p['name_vi'])} — *{format_help_markdown(p['name_en'])}*** "
                f"(`{p['state_key']}` | Đơn vị: {format_help_markdown(p['unit'])})"
            )
            st.markdown(f"- **Tùy chọn / Khoảng hợp lệ:** {format_help_markdown(p['valid_range'])}")
            st.markdown(
                f"- **Định nghĩa & Ý nghĩa khoa học:** {format_help_markdown(p['definition'])}\n\n"
                f"  {format_help_markdown(p['scientific_meaning'])}"
            )
            st.markdown(f"- **Vai trò trong mã nguồn:** {format_help_markdown(p['role_in_code'])}")
            st.markdown(f"- **Ảnh hưởng đến kết quả khi thay đổi:** {format_help_markdown(p['impact_when_changed'])}")
            st.caption(f"{format_help_markdown(p['conditions_and_warnings'])}")

    st.markdown("### B.3. Quy trình Thao tác Chuẩn Từng Bước (SOP 6 Bước Thực hành)")
    st.markdown(
        r"""
1. **Bước 1 — Thiết lập Đường dùng & Liều tham chiếu:** Chọn `Đường dùng tham chiếu` (IV Bolus / IV Infusion / Oral Solution), nhập **Liều dùng tham chiếu ($D_{\text{ref}}$)** (và **Thời gian truyền $T_{\text{inf}}$** nếu chọn IV Infusion), sau đó chọn bộ `Đơn vị Thời gian / Nồng độ / Liều dùng` đúng với phiếu kiểm nghiệm lâm sàng.
2. **Bước 2 — Nhập hoặc Nạp Dữ liệu Nồng độ – Thời gian:**
   - Nhấn `🔄 Nạp dữ liệu mẫu` để nạp bộ dữ liệu chuẩn theo đường dùng đang chọn, **hoặc** nhập trực tiếp/dán từ Excel vào bảng `1. Bảng Dữ liệu Nồng độ - Thời gian` rồi nhấn nút **`💾 Lưu thay đổi Bảng`** (hoặc tải file CSV/Excel qua mục `📂 Tải lên file CSV / Excel`).
3. **Bước 3 — Chọn Trọng số & Thực thi Khớp Đồng thời 3 Mô hình:** Chọn `Trọng số hồi quy` phù hợp với dải nồng độ, sau đó nhấn nút chính **`🚀 Chạy Khớp Đồng thời 3 Mô hình & Thiết lập Hàm UIR`**.
4. **Bước 4 — Kiểm tra Trực quan trên 2 Tab Đồ thị Chẩn đoán:**
   - Tại tab `📊 1. Đường cong Khớp (Thang Tuyến tính & Bán Lôgarit)`: Đối chiếu độ bám sát của đường 1 ngăn (cam), 2 ngăn (xanh dương) và 3 ngăn (tím) trên cả thang thường và thang log.
   - Tại tab `🔬 2. Phần dư có Trọng số (WRES) & Hàm Đáp ứng Xung Đơn vị UIR(t)`: Kiểm tra xem mô hình nào có phần dư WRES phân bố ngẫu nhiên sát trục $0$ nhất (không bị uốn hình chữ U).
5. **Bước 5 — Đọc Bảng Xếp hạng, Kiểm tra Hộp trắng Feathering & Khóa Mô hình UIR:**
   - Đối chiếu dòng được tô màu xanh lá (`Tối ưu AIC ★`) trên `Bảng Xếp hạng 3 Mô hình Ngăn`.
   - Chọn mô hình tại nút radio `Chọn mô hình ngăn để xuất sang Phân hệ 2 (Giải chập):` và nhấn **`🔒 Khóa Mô hình Đang chọn làm Hàm Tham chiếu UIR(t)`**.
   - *(Tùy chọn)* Mở mục `🔍 Xem bảng tính chi tiết từng bước: Tách phần dư (Feathering)` để kiểm tra các bước trung gian tính tay.
6. **Bước 6 — Xuất Báo cáo / Chuyển sang Phân hệ 2:** Sử dụng các nút tải xuống CSV/PNG để lưu hồ sơ hoặc chuyển sang **Phân hệ 2** để bắt đầu giải chập dữ liệu đường uống.
"""
    )


def render_tab1_section_theory_and_diagrams() -> None:
    """Render Mục 2 trong Trung tâm Trợ giúp: C. Cơ sở Khoa học (5 phương pháp) + D. Bộ Sơ đồ Trực quan."""
    st.markdown("### D. Hệ thống Sơ đồ Nguyên lý & Hình Minh họa Khoa học Trực quan")
    diag_tabs = st.tabs([
        "D1. Lưu đồ Thuật toán",
        r"D2. Khử $T_{\text{inf}}$ & $k_a$ → UIR",
        r"D3. Sinh lý $V_c$, $V_{dss}$ & $CL$",
        "D4. Tách phần dư Feathering",
        "D5. Chẩn đoán Phần dư WRES",
        "D6. Tiết kiệm Tham số AIC",
    ])
    with diag_tabs[0]:
        st.markdown(get_tab1_workflow_svg(), unsafe_allow_html=True)
    with diag_tabs[1]:
        st.markdown(get_route_uir_normalization_svg(), unsafe_allow_html=True)
    with diag_tabs[2]:
        st.markdown(get_volumes_clearance_diagram_svg(), unsafe_allow_html=True)
    with diag_tabs[3]:
        st.markdown(get_feathering_method_svg(), unsafe_allow_html=True)
    with diag_tabs[4]:
        st.markdown(get_wres_diagnostic_svg(), unsafe_allow_html=True)
    with diag_tabs[5]:
        st.markdown(get_model_selection_parsimony_svg(), unsafe_allow_html=True)

    st.markdown("---")
    st.markdown("### C. Chuẩn hóa Nội dung Lý thuyết Khoa học cho 5 Phương pháp của Phân hệ 1 (Cấu trúc 3.1 → 3.5)")
    method_titles = [m["title"] for m in TAB1_SCIENTIFIC_METHODS]
    selected_m_title = st.selectbox(
        "📌 Chọn phương pháp khoa học để xem đầy đủ 5 mục (3.1 Tổng quan → 3.5 Ví dụ kiểm chứng):",
        options=method_titles,
        format_func=format_canvas_column_label,
        key="tab1_help_method_selector",
    )
    for m in TAB1_SCIENTIFIC_METHODS:
        if m["title"] == selected_m_title:
            st.markdown(f"#### {format_help_markdown(m['title'])}")
            st.markdown("##### 3.1. Tổng quan (Mục đích, Vai trò trong IVIVC & Phạm vi áp dụng)")
            st.markdown(format_help_markdown(m["overview"]))
            st.markdown("##### 3.2. Cơ sở lý thuyết (Nguyên lý, Giả định, Cơ sở Toán – Dược động học & Giới hạn)")
            st.markdown(format_help_markdown(m["theory"]))
            st.markdown("##### 3.4. Hướng dẫn sử dụng, Đọc kết quả & Xử lý lỗi thực tế")
            st.markdown(format_help_markdown(m["usage_guide"]))
            st.markdown("##### 3.5. Ví dụ minh họa kiểm chứng được")
            st.markdown(format_help_markdown(m["example"]))
            break


def render_tab1_section_equations() -> None:
    """Render Mục 3 trong Trung tâm Trợ giúp: Toàn bộ Phương trình Toán học (3.3) & Hướng dẫn Diễn giải Kết quả (Mục 8)."""
    st.markdown("### C.3. Hệ thống Công thức, Phương trình Toán học & Đối chiếu Mã nguồn Thực tế")
    st.caption(
        "Mọi công thức dưới đây đều quy định rõ biến số, đơn vị thứ nguyên và phân biệt minh bạch giữa "
        "**Phương trình lý thuyết chuẩn** với **Công thức thực tế triển khai trong mã nguồn** (`core/pk_models.py`, `core/metrics.py`, `core/unit_converter.py`)."
    )
    for m in TAB1_SCIENTIFIC_METHODS:
        with st.container(border=True):
            st.markdown(f"#### 📐 {format_help_markdown(m['title'])}")
            st.markdown(format_help_markdown(m["equations"]))

    st.markdown("---")
    st.markdown("### 📊 Cẩm nang Diễn giải Kết quả, Nhận diện Sai sót & Giới hạn Phương pháp (6 Câu hỏi Cốt lõi / Chỉ số)")
    for item in TAB1_RESULT_METRICS_GUIDE:
        with st.container(border=True):
            st.markdown(f"#### 🎯 {format_help_markdown(item['metric'])}")
            col_q1, col_q2 = st.columns(2)
            with col_q1:
                st.markdown(f"- **1. Đại lượng này phản ánh điều gì?**\n  {format_help_markdown(item['q1_meaning'])}")
                st.markdown(f"- **2. Giá trị như thế nào là tốt / bất thường?**\n  {format_help_markdown(item['q2_good_bad'])}")
                st.markdown(f"- **3. Có thể rút ra kết luận khoa học gì?**\n  {format_help_markdown(item['q3_conclusion'])}")
            with col_q2:
                st.markdown(f"- **4. KHÔNG THỂ kết luận điều gì chỉ từ kết quả này?**\n  {format_help_markdown(item['q4_NOT_conclude'])}")
                st.markdown(f"- **5. Các yếu tố ảnh hưởng đến kết quả:**\n  {format_help_markdown(item['q5_influence_factors'])}")
                st.markdown(f"- **6. Cách kiểm tra chéo (Cross-check) độ tin cậy:**\n  {format_help_markdown(item['q6_cross_check'])}")


def render_tab1_section_glossary() -> None:
    """Render Mục 4 trong Trung tâm Trợ giúp: Bảng Thuật ngữ Chuyên ngành Phân hệ 1 (Tìm kiếm & Lọc theo 6 Lĩnh vực)."""
    st.markdown("### E. Hệ thống Thuật ngữ Chuyên ngành Phân hệ 1 (Glossary — 28 Thuật ngữ × 6 Lĩnh vực)")
    col_f1, col_f2 = st.columns([1.2, 1.3])
    with col_f1:
        search_kw = st.text_input(
            "🔍 Tìm kiếm nhanh thuật ngữ (Tiếng Việt, Tiếng Anh hoặc Tên viết tắt):",
            value="",
            placeholder="Ví dụ: UIR, Vdss, Viète, Feathering, WRES, AIC, Flip-Flop...",
            key="tab1_glossary_search_input",
        ).strip().lower()
    with col_f2:
        cat_options = ["Tất cả 6 lĩnh vực (28 thuật ngữ)"] + TAB1_GLOSSARY_CATEGORIES
        selected_cat = st.selectbox(
            "📂 Lọc theo phân nhóm lĩnh vực:",
            options=cat_options,
            key="tab1_glossary_cat_select",
        )

    search_terms = _norm_search(search_kw).split()
    filtered_entries = []
    for entry in TAB1_GLOSSARY_ENTRIES:
        if selected_cat != "Tất cả 6 lĩnh vực (28 thuật ngữ)" and entry["category"] != selected_cat:
            continue
        if search_terms:
            haystack = _norm_search(
                f"{entry['term_vi']} {entry['term_en']} {entry['abbr']} "
                f"{entry['definition']} {entry['role_in_tab1']} {entry['example']}"
            )
            if not all(t in haystack for t in search_terms):
                continue
        filtered_entries.append(entry)

    st.caption(f"Đang hiển thị **{len(filtered_entries)} / {len(TAB1_GLOSSARY_ENTRIES)}** thuật ngữ chuyên ngành của Phân hệ 1.")

    for entry in filtered_entries:
        with st.container(border=True):
            vi_h = format_html_math_symbols(html.escape(str(entry["term_vi"])))
            en_h = format_html_math_symbols(html.escape(str(entry["term_en"])))
            abbr_h = format_html_math_symbols(html.escape(str(entry["abbr"])))
            cat_h = html.escape(str(entry["category"]))
            st.markdown(
                f"<div style='margin-bottom:4px;'><b>📘 {vi_h}</b> — <i>{en_h}</i> &nbsp;|&nbsp; "
                f"Viết tắt / Ký hiệu: <b>{abbr_h}</b> &nbsp;|&nbsp; "
                f"<span style='font-size:0.8rem; color:#475569;'>[{cat_h}]</span></div>",
                unsafe_allow_html=True,
            )
            st.markdown(f"- **Định nghĩa khoa học:** {format_help_markdown(entry['definition'])}")
            st.markdown(f"- **Vai trò trong Phân hệ 1:** {format_help_markdown(entry['role_in_tab1'])}")
            st.markdown(f"- **Công thức & Đơn vị:** {format_help_markdown(entry['formula_unit'])}")
            st.markdown(
                f"- **Ví dụ minh họa:** {format_help_markdown(entry['example'])} &nbsp; "
                f"*(Chủ đề liên quan: {format_help_markdown(entry['related_topics'])})*"
            )


def render_tab1_section_questions_and_self_learning() -> None:
    """Render Mục 5 trong Trung tâm Trợ giúp: F. Hệ thống 8 Chủ đề Tự học (3 cấp độ) + G. 16 Câu hỏi Gợi ý & Tự kiểm tra."""
    mode_tab_sl, mode_tab_gq = st.tabs([
        "🎓 Mục F: Hệ thống 8 Chủ đề Tự học (Cơ bản → Trung cấp → Nâng cao)",
        "🧠 Mục G: Ngân hàng 16 Câu hỏi Gợi ý & Tự kiểm tra Tương tác",
    ])

    with mode_tab_sl:
        st.markdown("#### 🎓 Lộ trình Tự học Khoa học Phân hệ 1 (Đầy đủ 10 Thành phần Chuẩn / Bài học)")
        col_lvl, col_topic = st.columns([1.0, 2.0])
        with col_lvl:
            level_filter = st.radio(
                "Chọn cấp độ học tập:",
                options=[
                    "Tất cả cấp độ (8 bài)",
                    "1. Cơ bản (Basic)",
                    "2. Trung cấp (Intermediate)",
                    "3. Nâng cao (Advanced)",
                ],
                key="tab1_sl_level_filter",
            )
        available_topics = [
            t for t in TAB1_SELF_LEARNING_TOPICS
            if level_filter == "Tất cả cấp độ (8 bài)" or t["level"] == level_filter
        ]
        topic_labels = [f"[{t['id']}] {t['title']}" for t in available_topics]

        # Nếu có điều hướng từ Contextual Help tới một bài học cụ thể
        default_idx = 0
        target_item = st.session_state.get("tab1_help_target_item", "")
        for idx, t in enumerate(available_topics):
            if t["id"] == target_item:
                default_idx = idx
                break

        with col_topic:
            chosen_label = st.selectbox(
                "Chọn bài tự học:",
                options=topic_labels,
                index=default_idx,
                format_func=format_canvas_column_label,
                key="tab1_sl_topic_selector",
            )

        chosen_topic = available_topics[topic_labels.index(chosen_label)]
        with st.container(border=True):
            st.markdown(f"### 📖 {format_help_markdown(chosen_topic['title'])}")
            st.caption(f"**Cấp độ:** `{chosen_topic['level']}` &nbsp;|&nbsp; **Mã chủ đề:** `{chosen_topic['id']}`")

            st.markdown("**1 & 2. Mục tiêu học tập (Learning Objectives):**")
            st.markdown("Sau khi hoàn thành bài học này, người học có thể:")
            for obj in chosen_topic["objectives"]:
                st.markdown(f"- 🎯 {format_help_markdown(obj)}")

            st.markdown(f"**3. Kiến thức cần có trước khi học (Prerequisites):** {format_help_markdown(chosen_topic['prerequisites'])}")

            st.markdown("**4. Nội dung lý thuyết cốt lõi:**")
            st.markdown(format_help_markdown(chosen_topic["theory"]))

            st.markdown("**5. Phương trình toán học & Giải thích:**")
            st.markdown(format_help_markdown(chosen_topic["equations"]))

            st.markdown("**6. Sơ đồ / Hình minh họa trực quan:**")
            render_diagram_by_type(chosen_topic["diagram_type"])

            st.markdown("**7. Ví dụ thực hành / Tình huống phân tích trên Phân hệ 1:**")
            st.markdown(format_help_markdown(chosen_topic["practical_example"]))

            st.markdown("**8. Những điểm quan trọng cần ghi nhớ (Key Takeaways):**")
            for kw in chosen_topic["key_takeaways"]:
                st.markdown(f"- 💡 **{format_help_markdown(kw)}**")

            st.markdown("---")
            st.markdown("**9. Câu hỏi tự kiểm tra cuối bài (Self-Check Quiz):**")
            quiz = chosen_topic["quiz"]
            st.markdown(f"❓ **{format_help_markdown(quiz['question'])}**")
            ans_choice = st.radio(
                "Chọn câu trả lời của bạn:",
                options=quiz["options"],
                index=None,
                format_func=format_help_markdown,
                key=f"tab1_sl_quiz_{chosen_topic['id']}",
            )
            if ans_choice is not None:
                chosen_idx = quiz["options"].index(ans_choice)
                if chosen_idx == quiz["correct_idx"]:
                    st.success(f"✅ **Chính xác!** {format_help_markdown(quiz['explanation'])}")
                else:
                    st.error(f"❌ **Chưa chính xác.** Hãy xem giải thích khoa học: {format_help_markdown(quiz['explanation'])}")

            ref_next = chosen_topic["references_and_next"]
            st.markdown(
                f"**10. Tài liệu tham khảo & Chủ đề học tiếp theo:**\n"
                f"- 📚 *Tài liệu:* {format_help_markdown(ref_next['refs'])}\n"
                f"- ➡️ *Bài học tiếp theo được khuyến nghị:* **{format_help_markdown(ref_next['next_topic_title'])}** (`{ref_next['next_topic_id']}`)"
            )

    with mode_tab_gq:
        st.markdown("#### 🧠 Hệ thống Câu hỏi Gợi ý & Tự kiểm tra theo 4 Nhóm Tư duy & 3 Cấp độ")
        col_gt, col_gl = st.columns(2)
        with col_gt:
            q_type_filter = st.selectbox(
                "Lọc theo loại câu hỏi:",
                options=[
                    "Tất cả 4 loại câu hỏi (16 câu)",
                    "7.1. Câu hỏi hiểu khái niệm",
                    "7.2. Câu hỏi hiểu phương pháp",
                    "7.3. Câu hỏi diễn giải kết quả",
                    "7.4. Câu hỏi nâng cao",
                ],
                key="tab1_gq_type_filter",
            )
        with col_gl:
            q_lvl_filter = st.selectbox(
                "Lọc theo cấp độ:",
                options=["Tất cả cấp độ", "1. Cơ bản", "2. Trung cấp", "3. Nâng cao"],
                key="tab1_gq_level_filter",
            )

        filtered_gqs = [
            q for q in TAB1_GUIDING_QUESTIONS
            if (q_type_filter == "Tất cả 4 loại câu hỏi (16 câu)" or q["q_type"] == q_type_filter)
            and (q_lvl_filter == "Tất cả cấp độ" or q["level"] == q_lvl_filter)
        ]
        st.caption(f"Đang hiển thị **{len(filtered_gqs)} / {len(TAB1_GUIDING_QUESTIONS)}** câu hỏi gợi ý.")

        for q in filtered_gqs:
            with st.container(border=True):
                st.markdown(
                    f"**[{q['id']}] ({q['q_type']} — Cấp độ: {q['level']} — Định dạng: {q['format']})**\n\n"
                    f"❓ **{format_help_markdown(q['question'])}**"
                )
                if q["options"]:
                    user_pick = st.radio(
                        "Chọn phương án trả lời để kiểm tra ngay:",
                        options=q["options"],
                        index=None,
                        format_func=format_help_markdown,
                        key=f"tab1_central_gq_radio_{q['id']}",
                    )
                    if user_pick is not None:
                        if q["options"].index(user_pick) == q["correct_idx"]:
                            st.success(f"✅ **Đúng!** {format_help_markdown(q['explanation'])}")
                        else:
                            st.warning(
                                f"💡 **Gợi ý:** {format_help_markdown(q['hint'])}\n\n"
                                f"**Giải thích đáp án đúng:** {format_help_markdown(q['explanation'])}"
                            )
                else:
                    show_sol = st.toggle(
                        "👁️ Hiển thị gợi ý & lời giải phân tích chuyên sâu",
                        value=False,
                        key=f"tab1_central_gq_toggle_{q['id']}",
                    )
                    if show_sol:
                        st.info(
                            f"💡 **Gợi ý suy ngẫm:** {format_help_markdown(q['hint'])}\n\n"
                            f"{format_help_markdown(q['explanation'])}"
                        )


def render_tab1_section_references() -> None:
    """Render Mục 6 trong Trung tâm Trợ giúp: H. Tài liệu Tham khảo Pháp quy & Học thuật."""
    st.markdown("### H. Danh mục Tài liệu Tham khảo Khoa học & Hướng dẫn Pháp quy")
    for ref in TAB1_REFERENCES_LIST:
        st.markdown(
            f"- **[{ref['code']}]** {format_help_markdown(ref['citation'])}\n"
            f"  - *Vai trò trong Phân hệ 1:* {format_help_markdown(ref['relevance'])}"
        )


# ==============================================================================
# 10. CÁC HÀM RENDER TRỢ GIÚP THEO NGỮ CẢNH (CONTEXTUAL HELP & LEARNING TRONG TAB 1)
# ==============================================================================

def render_tab1_contextual_quick_bar() -> None:
    """
    Thanh Trợ giúp & Học tập Theo Ngữ cảnh (Contextual Help & Learning Bar) đặt ở đầu Phân hệ 1.
    Bao gồm 5 chế độ:
      1. Quick Help (Hướng dẫn nhanh)
      2. Scientific Background (Lý thuyết & Công thức)
      3. Visual Explanation (Sơ đồ trực quan)
      4. Related Learning (Bài tự học liên quan)
      5. Guiding Questions (Câu hỏi tự kiểm tra trước khi chạy phân tích)
    Và nút liên kết mở Trung tâm Trợ giúp Tập trung Phân hệ 1.
    """
    with st.expander(
        "🎓 Trung tâm Trợ giúp & Học tập Theo Ngữ cảnh (Contextual Help, Sơ đồ Nguyên lý, Tự học & Câu hỏi Gợi ý — Phân hệ 1)",
        expanded=False,
    ):
        c_top1, c_top2, c_top3, c_top4 = st.columns(4)
        with c_top1:
            if st.button(
                "📖 Mở Toàn bộ Lý thuyết & Công thức",
                key="ctx_btn_open_theory_tab1",
                use_container_width=True,
            ):
                navigate_to_tab1_help("2. Tóm tắt Lý thuyết & Sơ đồ Minh họa")
                st.rerun()
        with c_top2:
            if st.button(
                "📕 Mở Từ điển 28 Thuật ngữ PK/UIR",
                key="ctx_btn_open_glossary_tab1",
                use_container_width=True,
            ):
                navigate_to_tab1_help("4. Thuật ngữ Chuyên ngành")
                st.rerun()
        with c_top3:
            if st.button(
                "🎓 Mở 8 Bài Tự học (Cơ bản → Nâng cao)",
                key="ctx_btn_open_sl_tab1",
                use_container_width=True,
            ):
                navigate_to_tab1_help("5. Câu hỏi Gợi ý & Chủ đề Tự học", "SL_B1")
                st.rerun()
        with c_top4:
            if st.button(
                "🧠 Mở Ngân hàng 16 Câu hỏi Tự kiểm tra",
                key="ctx_btn_open_gq_tab1",
                use_container_width=True,
            ):
                navigate_to_tab1_help("5. Câu hỏi Gợi ý & Chủ đề Tự học")
                st.rerun()

        ctx_tabs = st.tabs([
            "⚡ 1. Hướng dẫn Nhanh (Quick Help)",
            "🧬 2. Cơ sở Khoa học & Phương trình",
            "🖼️ 3. Sơ đồ Minh họa Trực quan",
            "📚 4. Chủ đề Tự học Liên quan",
            "❓ 5. Câu hỏi Gợi ý Trước khi Phân tích",
        ])

        with ctx_tabs[0]:
            st.markdown(
                r"""
- **Phân hệ 1 làm nhiệm vụ gì?** Khớp dữ liệu nồng độ – thời gian của đường dùng tham chiếu (**IV Bolus**, **IV Infusion**, hoặc **Oral Solution**) vào 3 mô hình $1, 2, 3\text{ ngăn}$ để trích xuất **Hàm đáp ứng xung đơn vị $c_{\delta}(t)$** và các thông số **$(V_c, V_{dss}, CL, k_{10}, k_{12}, k_{21})$**.
- **3 bước thao tác cốt lõi:**
  1. Chọn **Đường dùng**, nhập **Liều $D_{\text{ref}}$** (và **$T_{\text{inf}}$** nếu truyền tĩnh mạch), chọn **Đơn vị** và **Trọng số $w_i$** ở khung bên trái.
  2. Chỉnh sửa/dán số liệu vào bảng rồi nhấn **`💾 Lưu thay đổi Bảng`** $\to$ nhấn **`🚀 Chạy Khớp Đồng thời 3 Mô hình & Thiết lập Hàm UIR`**.
  3. Kiểm tra đồ thị **Bán lôgarit + WRES**, chọn mô hình có **AIC nhỏ nhất (`Tối ưu AIC ★`)** và nhấn **`🔒 Khóa Mô hình Đang chọn làm Hàm Tham chiếu UIR(t)`**.
"""
            )

        with ctx_tabs[1]:
            st.markdown(
                r"""
- **Phương trình Hàm Đáp ứng Xung Đơn vị $\text{UIR}(t) = c_{\delta}(t)$:**
  $$c_{\delta}(t) = \sum_{i=1}^{n} c_i e^{-\lambda_i t} \quad \text{với } c_i = \frac{A_i}{D_{\text{ref}}}\ \left(\text{Đơn vị: }\text{L}^{-1}\right)$$
- **Vai trò kết nối toàn ứng dụng:**
  $$C_{\text{oral}}(t) = \int_0^t R_{\text{in}}(\tau)\,c_{\delta}(t - \tau)\,d\tau \quad \Longleftrightarrow \quad \text{Phân hệ 2 (Giải chập tìm } R_{\text{in}}\text{) và Phân hệ 5, 6, 7 (Tích chập tìm } C_{\text{pred}}\text{)}$$
"""
            )

        with ctx_tabs[2]:
            sub_d1, sub_d2 = st.columns(2)
            with sub_d1:
                st.markdown(get_route_uir_normalization_svg(), unsafe_allow_html=True)
            with sub_d2:
                st.markdown(get_volumes_clearance_diagram_svg(), unsafe_allow_html=True)

        with ctx_tabs[3]:
            st.markdown(
                r"""
- **Lộ trình tự học gắn liền với Phân hệ 1:**
  - 🟢 **Cơ bản:** *Bài B1 (Mô hình 1, 2, 3 ngăn & $V_c, V_{dss}, CL$)* • *Bài B2 (Đồ thị Tuyến tính vs Bán lôgarit)* • *Bài B3 (Bản chất hàm UIR $c_{\delta}(t)$)*.
  - 🔵 **Trung cấp:** *Bài I1 (Tách phần dư Feathering & Định lý Viète)* • *Bài I2 (Trọng số WNLS & Chẩn đoán WRES)* • *Bài I3 (Tiêu chuẩn AIC/BIC & Khử $T_{\text{inf}}, k_a$)*.
  - 🟣 **Nâng cao:** *Bài A1 (Định danh tham số & Đa cộng tuyến)* • *Bài A2 (Giới hạn hệ thống LTI & Lan truyền sai số sang IVIVC)*.
"""
            )

        with ctx_tabs[4]:
            st.markdown("**Tự kiểm tra nhanh trước khi chạy phân tích (Pre-Analysis Self-Check):**")
            q_pre = TAB1_GUIDING_QUESTIONS[0]
            st.markdown(f"❓ **{format_help_markdown(q_pre['question'])}**")
            pick_pre = st.radio(
                "Chọn đáp án của bạn:",
                options=q_pre["options"],
                index=None,
                format_func=format_help_markdown,
                key="tab1_ctx_pre_quiz",
            )
            if pick_pre is not None:
                if q_pre["options"].index(pick_pre) == q_pre["correct_idx"]:
                    st.success(f"✅ {format_help_markdown(q_pre['explanation'])}")
                else:
                    st.warning(f"💡 {format_help_markdown(q_pre['explanation'])}")


def render_tab1_input_contextual_popover() -> None:
    """Popover trợ giúp theo ngữ cảnh ngay tại khu vực Tham số Cấu hình Đầu vào của Phân hệ 1."""
    with st.popover("❓ Giải thích Tham số Đầu vào, Đơn vị & Trọng số (Kèm Câu hỏi Gợi ý)", use_container_width=True):
        st.markdown("#### ⚙️ Hướng dẫn Chọn Tham số Đầu vào Phân hệ 1")
        for p in TAB1_INPUT_PARAMETERS_HELP.values():
            st.markdown(
                f"**• {format_help_markdown(p['name_vi'])} ({format_help_markdown(p['name_en'])}):** "
                f"{format_help_markdown(p['definition'])}"
            )
            st.caption(
                f"👉 *Ảnh hưởng:* {format_help_markdown(p['impact_when_changed'])} | "
                f"{format_help_markdown(p['conditions_and_warnings'])}"
            )
        st.markdown("---")
        q_in = TAB1_GUIDING_QUESTIONS[5]  # GQ_06 về trọng số
        st.markdown(f"🧠 **Câu hỏi tình huống:** *{format_help_markdown(q_in['question'])}*")
        ans_in = st.radio(
            "Trả lời nhanh:",
            options=q_in["options"],
            index=None,
            format_func=format_help_markdown,
            key="tab1_ctx_input_quiz",
        )
        if ans_in is not None:
            if q_in["options"].index(ans_in) == q_in["correct_idx"]:
                st.success(f"✅ {format_help_markdown(q_in['explanation'])}")
            else:
                st.info(f"💡 {format_help_markdown(q_in['explanation'])}")
        if st.button("📖 Xem chi tiết trong Trung tâm Trợ giúp", key="ctx_btn_input_to_help"):
            navigate_to_tab1_help("1. Hướng dẫn Thao tác & Quy trình Thực hành")
            st.rerun()


def render_tab1_charts_contextual_popover() -> None:
    """Popover trợ giúp cách đọc đồ thị Tuyến tính, Bán lôgarit và chẩn đoán phần dư WRES."""
    with st.popover("🔬 Hướng dẫn Đọc Đồ thị Bán Lôgarit & Chẩn đoán Phần dư WRES", use_container_width=True):
        st.markdown("#### 📈 Cách Đọc 2 Tab Đồ thị Chẩn đoán tại Phân hệ 1")
        st.markdown(
            r"""
1. **Đồ thị Tuyến tính (`Linear Scale`):** Quan sát độ khớp ở vùng nồng độ đỉnh đầu kỳ ($C_0 / C_{\max}$) và diện tích dưới đường cong.
2. **Đồ thị Bán Lôgarit (`Semi-log Scale`):**
   - Nếu các chấm thực nghiệm tạo thành **1 đường thẳng duy nhất**: Thuốc theo mô hình **1 ngăn**.
   - Nếu các chấm thực nghiệm **dốc mạnh ở đầu rồi thoải dần thành đường thẳng ở cuối**: Thuốc theo mô hình **2 hoặc 3 ngăn** (pha phân bố $\alpha$ + pha thải trừ $\beta$).
3. **Đồ thị Phần dư Có Trọng số (`WRES`):**
   - **Phân bố ngẫu nhiên sát đường $0$:** Mô hình đạt yêu cầu.
   - **Uốn cong hình chữ U (dương ở đầu – âm ở giữa – dương ở cuối):** Mô hình đang **thiếu ngăn** (Under-parameterized).
"""
        )
        st.markdown(get_wres_diagnostic_svg(), unsafe_allow_html=True)
        q_chart = TAB1_GUIDING_QUESTIONS[9]  # GQ_10 về WRES chữ U
        st.markdown(f"🧠 **Câu hỏi chẩn đoán đồ thị:** *{format_help_markdown(q_chart['question'])}*")
        ans_ch = st.radio(
            "Chọn chẩn đoán đúng:",
            options=q_chart["options"],
            index=None,
            format_func=format_help_markdown,
            key="tab1_ctx_chart_quiz",
        )
        if ans_ch is not None:
            if q_chart["options"].index(ans_ch) == q_chart["correct_idx"]:
                st.success(f"✅ {format_help_markdown(q_chart['explanation'])}")
            else:
                st.info(f"💡 {format_help_markdown(q_chart['explanation'])}")


def render_tab1_results_contextual_popover() -> None:
    """Popover hướng dẫn diễn giải Bảng Xếp hạng 3 Mô hình Ngăn, AIC/BIC, Vc/Vdss/CL và Giới hạn phương pháp."""
    with st.popover(r"🏆 Hướng dẫn Diễn giải Bảng Kết quả, Chọn Số Ngăn (AIC/BIC) & Nhận diện Sai sót", use_container_width=True):
        st.markdown("#### 🏆 Cẩm nang Đọc Bảng Xếp hạng 3 Mô hình & Kiểm tra Tính Hợp lý Sinh lý")
        st.markdown(get_model_selection_parsimony_svg(), unsafe_allow_html=True)
        for item in TAB1_RESULT_METRICS_GUIDE[:4]:
            st.markdown(f"**🔹 {format_help_markdown(item['metric'])}**")
            st.markdown(
                f"- *Tiêu chí tốt/xấu:* {format_help_markdown(item['q2_good_bad'])}\n"
                f"- *Cảnh báo giới hạn (Không thể kết luận):* {format_help_markdown(item['q4_NOT_conclude'])}\n"
                f"- *Kiểm tra chéo:* {format_help_markdown(item['q6_cross_check'])}"
            )
        st.markdown("---")
        q_res = TAB1_GUIDING_QUESTIONS[8]  # GQ_09 về AIC
        st.markdown(f"🧠 **Câu hỏi diễn giải kết quả:** *{format_help_markdown(q_res['question'])}*")
        ans_res = st.radio(
            "Chọn kết luận đúng:",
            options=q_res["options"],
            index=None,
            format_func=format_help_markdown,
            key="tab1_ctx_res_quiz",
        )
        if ans_res is not None:
            if q_res["options"].index(ans_res) == q_res["correct_idx"]:
                st.success(f"✅ {format_help_markdown(q_res['explanation'])}")
            else:
                st.info(f"💡 {format_help_markdown(q_res['explanation'])}")
        if st.button("📐 Mở Bảng Công thức Viète & Cẩm nang Diễn giải Đầy đủ", key="ctx_btn_res_to_help"):
            navigate_to_tab1_help("3. Phương trình Toán học & Giải thích Biến số")
            st.rerun()


def render_tab1_feathering_contextual_guide() -> None:
    """Hiển thị sơ đồ minh họa và giải thích từng cột ngay bên trong Expander Bảng Tách phần dư (Feathering)."""
    with st.container(border=True):
        c_f1, c_f2 = st.columns([1.35, 1.0])
        with c_f1:
            st.markdown(get_feathering_method_svg(), unsafe_allow_html=True)
        with c_f2:
            st.markdown("##### 🧮 Cách Đọc & Kiểm chứng Bảng Hộp trắng Feathering")
            st.markdown(
                r"""
1. **Bước 1 (4 điểm cuối):** Hồi quy tuyến tính $\ln(C_{\text{obs}})$ theo $t$ ở vùng đuôi để tìm $\lambda_z$ và $A_z$.
2. **Bước 2 (Cột `C_ngoại suy pha cuối`):** Tính $C_{\text{cuối}}(t) = A_z e^{-\lambda_z t}$ tại mọi điểm thời gian.
3. **Bước 3 (Cột `Phần dư bậc 1 (R1)`):** Lấy $R_1(t) = C_{\text{obs}}(t) - C_{\text{cuối}}(t)$ tại các điểm đầu kỳ. Hồi quy $\ln(R_1)$ theo $t$ để tìm tốc độ pha phân bố $\lambda_1$ và biên độ $A_1$.
4. **Bước 4 (Cột `Phần dư bậc 2 (R2)`):** Lấy $R_2(t) = R_1(t) - A_1 e^{-\lambda_1 t}$ để tìm pha phân bố cực nhanh cho mô hình 3 ngăn.
5. **Ý nghĩa:** Bộ $(A_i, \lambda_i)$ từ bảng này là **vector khởi tạo $p_0$** giúp thuật toán `scipy.optimize.curve_fit` hội tụ chính xác về nghiệm toàn cục!
"""
            )
            q_f = TAB1_GUIDING_QUESTIONS[7]  # GQ_08
            st.caption(f"💡 **Câu hỏi suy ngẫm:** *{format_help_markdown(q_f['question'])}*")
            if st.button("📘 Học chi tiết Bài I1: Thuật toán Feathering & Định lý Viète", key="ctx_btn_feather_to_sl"):
                navigate_to_tab1_help("5. Câu hỏi Gợi ý & Chủ đề Tự học", "SL_I1")
                st.rerun()


def render_tab1_uncertainty_contextual_guide() -> None:
    """Hiển thị hướng dẫn đọc Sai số chuẩn (SE), %CV (%RSE), Khoảng tin cậy 95% và Ma trận tương quan ngay trong Expander Độ chụm & Khả định danh."""
    with st.container(border=True):
        st.markdown("##### 🎯 Cơ sở Khoa học: Phương pháp Delta Đa biến, %CV Tiệm cận & Chẩn đoán Đa cộng tuyến")
        st.markdown(
            r"""
- **Sai số chuẩn tiệm cận ($\text{SE}$) & Sai số chuẩn tương đối ($\%CV / \%RSE$):**
  - Với các tham số vĩ mô $(A_i, \lambda_i, k_a, T_{\text{lag}})$, $\text{SE}(\hat{\theta}_j) = \sqrt{(\text{pcov})_{jj}}$ được trích xuất trực tiếp từ ma trận hiệp phương sai của thuật toán Trust-Region Reflective.
  - Với các thông số vi mô và sơ cấp $(V_c, V_{dss}, CL, k_{10}, k_{12}, k_{21}, t_{1/2,\lambda_z}, AUC_{0-\infty}, MRT_{\text{IV}})$, độ bất định được lan truyền chính xác qua **Phương pháp Delta Đa biến**: $\text{Cov}(\mathbf{g}) = \mathbf{J}_g \, \text{pcov} \, \mathbf{J}_g^T$.
- **Tiêu chuẩn đánh giá độ chụm tham số theo thực hành dược động học (FDA / Gabrielsson & Weiner):**
  - **`Tốt (CV ≤ 25%)`**: Tham số được định danh sắc nét từ dữ liệu, khoảng tin cậy 95% hẹp.
  - **`Chấp nhận được (25–50%)`**: Độ chụm trung bình (thường gặp ở các hằng số trao đổi ngăn sâu hoặc khi số điểm lấy mẫu ít).
  - **`Kém / Quá khớp (CV > 50%)`**: Dấu hiệu của **Đa cộng tuyến (*Collinearity*)** và **Không khả định danh thực nghiệm (*Practical Non-identifiability*)** — tuyệt đối không khóa mô hình này dù $R^2$ rất cao!
"""
        )
        if st.button("📕 Học chuyên sâu Bài A1: Khả định danh Tham số, Đa cộng tuyến & Hiện tượng Quá khớp", key="ctx_btn_unc_to_sl"):
            navigate_to_tab1_help("5. Câu hỏi Gợi ý & Chủ đề Tự học", "SL_A1")
            st.rerun()
