# -*- coding: utf-8 -*-
r"""
Trung tâm Trợ giúp & Học tập Khoa học theo Ngữ cảnh – Phân hệ 5 (Context-Aware Scientific Help & Learning Center).
Nguồn dữ liệu tập trung duy nhất (Single Source of Truth) phục vụ đồng thời:
1. Hệ thống Trợ giúp Tập trung (Centralized Help Pane: 6 mục chuẩn hóa cho Phân hệ 5).
2. Hệ thống Trợ giúp & Học tập theo Ngữ cảnh ngay tại giao diện Phân hệ 5.

Nội dung được chuẩn hóa nghiêm ngặt theo mã nguồn thực tế của ứng dụng:
- tabs/tab5_validation.py (ensure_tab5_validated, render_tab5, _render_internal_results)
- core/convolution.py (predict_plasma_from_dissolution, run_internal_validation, run_external_validation)
"""

from typing import Any, Dict, List, Optional
import streamlit as st

from components.math_display import (
    format_canvas_column_label,
    format_help_markdown,
    normalize_math_for_search,
)
from components.svg_diagrams import (
    get_tab5_bias_vs_mape_svg,
    get_tab5_cmax_vs_auc_sensitivity_svg,
    get_tab5_finite_volume_convolution_svg,
    get_tab5_internal_vs_external_criteria_svg,
    get_tab5_lofocv_validation_svg,
    get_tab5_workflow_svg,
)


def navigate_to_tab5_help(
    section_code: str = "1. Hướng dẫn Thao tác (Operational Guide & Practical SOP)",
    sub_item_id: Optional[str] = None,
) -> None:
    """
    Liên kết hai chiều từ Phân hệ 5 sang Trung tâm Trợ giúp Tập trung.
    Mở bảng trợ giúp bên phải và nhảy tới đúng mục chuyên môn hoặc bài tự học.
    """
    st.session_state["show_help_pane"] = True
    st.session_state["_sync_help_toggle_pending"] = True
    st.session_state["_help_browse_chapter"] = "Phân hệ 5"
    st.session_state["tab5_help_sub_section"] = section_code
    st.session_state["tab5_help_target_item"] = sub_item_id or ""


# ==============================================================================
# 1. THAM SỐ & DỮ LIỆU ĐẦU VÀO THỰC TẾ PHÂN HỆ 5 (KHỚP TABS/TAB5 & CONVOLUTION)
# ==============================================================================

TAB5_INPUT_PARAMETERS_HELP: Dict[str, Dict[str, str]] = {
    "locked_models_upstream": {
        "id": "param_t5_locked_upstream",
        "name_vi": "Mô hình IVIVC Level A (Tab 4) & Hàm UIR (Tab 1) Đã khóa",
        "name_en": "Locked Level A IVIVC & Unit Impulse Response (UIR)",
        "state_key": "locked_ivivc_model / locked_uir_model",
        "widget_key": "Chỉ đọc từ Phân hệ 4 & Phân hệ 1",
        "unit": "Mô hình truyền từ thượng lưu",
        "valid_range": "Bắt buộc cả locked_ivivc_model và locked_uir_model phải khác None.",
        "definition": (
            "Cặp mô hình cố định gồm hàm co giãn thời gian Levy, phương trình tương quan Level A "
            "và hàm đáp ứng xung đơn vị đa hàm mũ c_δ(t) dùng để thực hiện phép tích chập tiến."
        ),
        "scientific_meaning": (
            "Thẩm định IVIVC theo FDA (1997) yêu cầu kiểm chứng năng lực dự đoán của chính mô hình đã khóa mà "
            "không được hiệu chỉnh thêm bất kỳ tham số nào khi đi từ tập nội bộ sang công thức ngoại bộ."
        ),
        "role_in_code": (
            "Truyền vào `run_internal_validation()` và `run_external_validation()` bên trong `ensure_tab5_validated()`."
        ),
        "impact_when_changed": (
            "Khi quay lại Tab 1 hoặc Tab 4 khóa lại mô hình khác, `validation_internal_stage` và `validation_external_stage` sẽ được cập nhật đồng bộ."
        ),
        "conditions_and_warnings": (
            "Nếu thông báo 'Giá trị hòa tan quy đổi tại t=0 lớn hơn 1%', cần quay lại kiểm tra độ phù hợp của hàm Levy ở vùng thời gian đầu."
        ),
    },
    "ext_selected_formulations": {
        "id": "param_t5_ext_sel",
        "name_vi": "Các Công thức / Lô Kiểm định Ngoại được Chọn",
        "name_en": "Selected External Validation Formulations",
        "state_key": "ext_selected_formulations",
        "widget_key": "ui_tab5_multiselect_ext",
        "unit": "Danh sách lô kiểm định ngoại",
        "valid_range": "≥ 1 công thức độc lập không nằm trong tập huấn luyện IVIVC ở Phân hệ 4.",
        "definition": (
            "Tập hợp các công thức hoặc lô thử nghiệm độc lập được đưa vào đánh giá năng lực dự đoán ngoài mẫu tại Phần 5.2."
        ),
        "scientific_meaning": (
            "Thẩm định ngoại bộ đánh giá mô hình trên công thức hoàn toàn chưa nhìn thấy (như lô thay đổi quy trình sản xuất hoặc hàm lượng khác) "
            "để loại trừ hiện tượng khớp quá mức (overfitting) ở bước hồi quy."
        ),
        "role_in_code": (
            "Lọc danh sách `selected_formulations` truyền cho `run_external_validation()` trong `core/convolution.py`."
        ),
        "impact_when_changed": (
            "Bổ sung hoặc bỏ bớt lô kiểm định ngoại sẽ tính lại sai số `%PE` trung bình ngoại kiểm và các đường cong đối chiếu Phần 5.2."
        ),
        "conditions_and_warnings": (
            "Nên sử dụng công thức có mức hòa tan nằm trong hoặc sát dải `calibration_range` của Phân hệ 4 để đánh giá ngoại kiểm hợp lệ."
        ),
    },
    "ext_val_doses_dict": {
        "id": "param_t5_ext_dose",
        "name_vi": "Liều Dùng Đường uống của Từng Lô Kiểm định Ngoại",
        "name_en": "External Validation Formulation Oral Dose",
        "state_key": "ext_val_doses_dict",
        "widget_key": "ui_tab5_ext_dose_<ext_name>",
        "unit": "mg",
        "valid_range": "Số thực dương > 0 mg cho từng lô ngoại kiểm.",
        "definition": (
            "Khối lượng hoạt chất trong một đơn vị liều của công thức kiểm định ngoại dùng để nhân với sinh khả dụng `F_tb` và `%F_abs,pred(t)` nhằm tạo ra lượng hấp thu thực `A_abs,pred(t)` và tốc độ nhập lượng `R_in,pred(t)` (mg/h)."
        ),
        "scientific_meaning": (
            "Do giả định tuyến tính thể tích phân bố và thanh thải (`UIR`), `C_pred(t)` tỷ lệ thuận với `Dose`. "
            "Nhập sai liều sẽ làm `C_pred` lệch đúng theo hệ số tỷ lệ và gây `%PE` cực lớn dù hình dạng đường cong khớp hoàn hảo."
        ),
        "role_in_code": (
            "Truyền vào `predict_plasma_from_dissolution(..., dose_mg=ext_dose)` trong `run_external_validation()`."
        ),
        "impact_when_changed": (
            "Tăng gấp đôi `Dose` làm tăng gấp đôi `Cmax,pred` và `AUC,pred`, trực tiếp thay đổi `%PE` của lô ngoại đó."
        ),
        "conditions_and_warnings": (
            "Kiểm tra kỹ đơn vị mg khớp với đơn vị liều đã dùng khi xác định `UIR` ở Phân hệ 1."
        ),
    },
    "df_ext_diss_dict": {
        "id": "param_t5_ext_diss",
        "name_vi": "Hồ sơ Hòa tan In Vitro của Công thức Kiểm định Ngoại",
        "name_en": "External Formulation In Vitro Dissolution Profile",
        "state_key": "df_ext_diss_dict",
        "widget_key": "editor_tab5_ext_diss_<ext_name>",
        "unit": "Thời gian (h) & % Hòa tan (%)",
        "valid_range": "Tối thiểu ≥ 3 điểm hữu hạn, % Hòa tan trong khoảng [0, 110]%.",
        "definition": (
            "Dữ liệu thực nghiệm hòa tan theo thời gian của lô kiểm định ngoại, cung cấp trục đầu vào cho chuỗi biến đổi Levy → Level A → Tích chập."
        ),
        "scientific_meaning": (
            "Chất lượng dự đoán `C_pred(t)` phụ thuộc mạnh vào mật độ lấy mẫu hòa tan vùng tăng tốc (1–6h) và độ chính xác đo lường."
        ),
        "role_in_code": (
            "Nội suy và áp dụng quy trình 6 bước trong `predict_plasma_from_dissolution()`."
        ),
        "impact_when_changed": (
            "Cập nhật bảng hòa tan kích hoạt callback `_on_ext_commit()` để chạy lại thẩm định ngoại."
        ),
        "conditions_and_warnings": (
            "Thử nghiệm hòa tan cho lô ngoại kiểm bắt buộc phải tiến hành trên đúng cùng phương pháp/điều kiện thử hòa tan đã dùng ở Phân hệ 3."
        ),
    },
    "df_ext_plasma_dict": {
        "id": "param_t5_ext_plasma",
        "name_vi": "Nồng độ Huyết tương Thực nghiệm Công thức Ngoại",
        "name_en": "External Formulation Observed Plasma Concentration",
        "state_key": "df_ext_plasma_dict",
        "widget_key": "editor_tab5_ext_plasma_<ext_name>",
        "unit": "Thời gian (h) & Nồng độ (mg/L)",
        "valid_range": "Tối thiểu ≥ 3 điểm quan sát hữu hạn; nồng độ ≥ 0 mg/L.",
        "definition": (
            "Dữ liệu nồng độ thuốc trong huyết tương đo được trên người của lô kiểm định ngoại dùng làm chuẩn đối chiếu tính `Cmax,obs`, `AUC,obs` và `%PE`."
        ),
        "scientific_meaning": (
            "Mọi sai số `%PE = [(Obs - Pred) / Obs] × 100%` đều dùng mẫu số là giá trị thực nghiệm tính từ bảng này qua quy tắc hình thang tuyến tính."
        ),
        "role_in_code": (
            "Tính `Cmax,obs` và `AUC0-t,obs` thực nghiệm trong `run_external_validation()` (có áp dụng `oral_lloq`)."
        ),
        "impact_when_changed": (
            "Thay đổi một điểm gần đỉnh `Tmax` làm đổi `Cmax,obs` và trực tiếp dịch chuyển `%PE(Cmax)`."
        ),
        "conditions_and_warnings": (
            "Đảm bảo thời điểm kết thúc lấy mẫu `t_last` giữa dự đoán và quan sát đồng bộ hoặc so sánh đúng `AUC_0-t` tại `t_last` chung."
        ),
    },
    "oral_lloq_inherited": {
        "id": "param_t5_lloq",
        "name_vi": "Ngưỡng Định lượng Dưới LLOQ (Kế thừa Phân hệ 2)",
        "name_en": "Inherited Plasma LLOQ Threshold",
        "state_key": "oral_lloq",
        "widget_key": "Cấu hình tại Phân hệ 2",
        "unit": "mg/L",
        "valid_range": "Số thực ≥ 0 mg/L (đồng nhất đơn vị với nồng độ huyết tương).",
        "definition": (
            "Ngưỡng lọc dưới của phương pháp phân tích sinh học áp dụng khi xử lý các mẫu BLQ trong chuỗi `C_obs(t)` ở cả thẩm định nội và ngoại."
        ),
        "scientific_meaning": (
            "Giữ đồng bộ chuẩn xử lý NCA giữa Phân hệ 2 và Phân hệ 5 để giá trị `AUC_obs` đối chiếu không bị sai lệch do cách xử lý đuôi BLQ."
        ),
        "role_in_code": (
            "Truyền `lloq=st.session_state.get('oral_lloq', 0.0)` vào cả `run_internal_validation()` và `run_external_validation()`."
        ),
        "impact_when_changed": (
            "Thay đổi LLOQ ở Tab 2 sẽ ảnh hưởng tới `AUC_obs` tính lại ở Tab 5 khi đường cong có các điểm cuối thấp gần giới hạn định lượng."
        ),
        "conditions_and_warnings": (
            "Không chỉnh trực tiếp tại Tab 5; cần cập nhật tại Phân hệ 2 nếu đổi ngưỡng thẩm định phân tích."
        ),
    },
}


# ==============================================================================
# 2. CƠ SỞ KHOA HỌC & PHƯƠNG PHÁP TÍNH TOÁN (CÁC MỤC 3.1 – 3.5)
# ==============================================================================

TAB5_SCIENTIFIC_METHODS: List[Dict[str, str]] = [
    {
        "id": "method_t5_finite_volume_conv",
        "title": "1. Tích chập Thể tích Hữu hạn Gốc 0 (`zero_origin_finite_volume_v1`)",
        "overview": (
            "- **Mục đích:** Dự đoán đường cong nồng độ huyết tương theo thời gian $C_{pred}(t)$ trực tiếp từ hồ sơ hòa tan *in vitro*, thông qua mô hình Level A và hàm đáp ứng xung đơn vị UIR đã khóa.\n"
            "- **Vai trò trong chuỗi IVIVC:** Là phép toán trung tâm biến mô hình tương quan tĩnh tại Phân hệ 4 thành bộ máy tiên lượng dược động học động học cho Phân hệ 5, 6 và 7."
        ),
        "theory": (
            "- **Tính chất hệ tuyến tính bất biến theo thời gian (LTI):** Nếu đáp ứng của cơ thể với 1 mg thuốc vào thẳng tuần hoàn tức thời tại $t=0$ là hàm đa mũ $c_\\delta(t) = \\sum A_i e^{-\\alpha_i t}$, thì đáp ứng với một tốc độ nhập liên tục $R_{in}(t)$ là tích phân chập (Duhamel integral).\n"
            "- **Cơ chế gốc 0 & Thể tích hữu hạn (`core/convolution.py`):** Hệ chia trục thời gian thành lưới mịn bước $\\Delta t = 0.01\\text{ h}$. Thay vì lấy sai phân thô làm mất xung lượng tại $t=0$ hoặc tạo đỉnh giả khi `Level A intercept > 0`, thuật toán ép `F_abs(0) = 0`, giữ đơn điệu tăng, nhân sinh khả dụng trung bình `F_tb` (`A_abs,pred[k] = Dose * F_tb * %F_abs,pred[k] / 100`) và tính `R_in,pred[k] = (A_abs,pred[k] - A_abs,pred[k-1]) / dt` cho từng khoảng thể tích hữu hạn $(t_{k-1}, t_k]$, bảo toàn chính xác tổng khối lượng hấp thu thực tế."
        ),
        "equations": (
            r"- **Tích phân chập liên tục:** $$C_{pred}(t) = \int_{0}^{t} R_{in}(\tau) \cdot c_{\delta}(t - \tau)\,d\tau \quad \text{với } c_{\delta}(t) = \sum_{i=1}^{m} A_i e^{-\alpha_i t}$$" + "\n"
            r"- **Rời rạc hóa thể tích hữu hạn trên lưới mịn ($\Delta t = 0.01\text{ h}$):**" + "\n"
            r"$$A_{abs,pred}[k] = \frac{\text{Dose} \cdot F_{tb}}{100} \cdot \%F_{abs,pred}[k] \quad ; \quad R_{in}[k] = \frac{A_{abs,pred}[k] - A_{abs,pred}[k-1]}{\Delta t} \ge 0 \quad ; \quad C_{pred}[n] = \sum_{k=1}^{n} R_{in}[k] \cdot c_{\delta}\!\left((n - k)\Delta t\right)\Delta t$$"
        ),
        "usage_guide": (
            "1. Mở Phân hệ 5: hệ thống tự chạy `ensure_tab5_validated()` đồng thời hiển thị biểu đồ `C_obs vs C_pred` và tốc độ hấp thu dự đoán `R_in,pred(t)`.\n"
            "2. Quan sát cảnh báo đầu trang nếu `initial_dissolution_pct > 1%`: cho biết hàm Levy có thể ngoại suy nhẹ về vùng âm gần $t=0$."
        ),
        "example": (
            "**Ví dụ kiểm chứng bảo toàn khối lượng:** Với `Dose = 100 mg`, sinh khả dụng tuyệt đối trung bình `F_tb = 0.85` (`85%`) và mô hình Level A cho hấp thu chuẩn hóa cuối đạt `%F_abs,pred(24h) = 90%`, "
            "lượng hấp thu thực tế là `A_abs,pred(24h) = 100 × 0.85 × 90/100 = 76.5 mg`, nên tổng diện tích dưới đường cong `R_in,pred(t)` (vùng tô màu ở đồ thị bên phải) thỏa mãn $\\sum R_{in}[k]\\Delta t = 76.5\\text{ mg}$. "
            "Sau tích chập với $c_\\delta(t)$ có $CL = 10\\text{ L/h}$, giá trị $AUC_{0-\\infty,pred} = 76.5 / 10 = 7.65\\text{ mg}\\cdot\\text{h/L}$."
        ),
    },
    {
        "id": "method_t5_internal_fda",
        "title": "2. Thẩm định Nội bộ theo FDA 1997 (Internal Predictability — Mục 5.1)",
        "overview": (
            "- **Mục đích:** Kiểm tra khả năng mô hình Level A tái tạo chính xác $C_{max}$ và $AUC_{0-t}$ của **chính các công thức đã dùng để xây dựng mô hình** (Slow, Medium, Fast).\n"
            "- **Ý nghĩa pháp quy:** Nếu Thẩm định Nội bộ không đạt (Mean `|%PE| > 10%` hoặc cá biệt `> 15%`), mô hình chưa đủ độ tin cậy để xin Biowaiver hoặc thiết lập Safe Space ở Phân hệ 6."
        ),
        "theory": (
            "- **Định nghĩa Sai số Dự đoán Có dấu (`Signed %PE`):** Phản ánh chiều lệch (dự đoán thấp hơn hay cao hơn thực nghiệm), dùng đánh giá **Độ chệch hệ thống (Bias / MPE)**.\n"
            "- **Định nghĩa Sai số Tuyệt đối (`|%PE|`):** Đo độ lớn sai số bất kể dấu dương hay âm, tránh hiện tượng lệch dương và lệch âm giữa các công thức tự triệt tiêu khi lấy trung bình.\n"
            "- **Hai điều kiện ĐỒNG THỜI để đạt `PASS` nội bộ (FDA 1997):**\n"
            "  1. Sai số tuyệt đối trung bình **Mean `|%PE| ≤ 10%`** cho cả $C_{max}$ lẫn $AUC$ (và trên giao diện kiểm tra `overall_mean_PE ≤ 10%`).\n"
            "  2. Không có bất kỳ công thức đơn lẻ nào có **`|%PE| > 15%`**."
        ),
        "equations": (
            r"- **Sai số Dự đoán (%PE Có dấu & Tuyệt đối):**" + "\n"
            r"$$\%PE_{\text{signed}} = \frac{\text{Observed} - \text{Predicted}}{\text{Observed}} \times 100\% \quad ; \quad |\%PE| = \left|\frac{\text{Observed} - \text{Predicted}}{\text{Observed}}\right| \times 100\%$$" + "\n"
            r"- **Tiêu chuẩn FDA Nội bộ (`overall_pass`):**" + "\n"
            r"$$\text{Mean}(|\%PE|_{C_{max}}) \le 10\% \;\wedge\; \text{Mean}(|\%PE|_{AUC}) \le 10\% \;\wedge\; \max_i |\%PE_i| \le 15\%$$"
        ),
        "usage_guide": (
            "1. Xem 5 thẻ chỉ số đầu Mục 5.1 (`Mean %PE Cmax`, `Mean %PE AUC`, `Sai số TB Chung`, `Max %PE Cá biệt`, `Kết luận FDA`).\n"
            "2. Đối chiếu cột `Bias (MPE)` để biết mô hình có bị lệch một chiều hay không, và kiểm tra từng hàng trong Bảng Tổng hợp %PE xem công thức nào lệch lớn nhất."
        ),
        "example": (
            "**Ví dụ kiểm chứng:** 3 công thức có `%PE(Cmax)` có dấu lần lượt là `+4.0%`, `-5.0%`, `+6.0%`. "
            "Khi đó `Bias (MPE) = (+4 - 5 + 6)/3 = +1.67%`, còn `Mean |%PE| = (4 + 5 + 6)/3 = 5.00% ≤ 10%` và `Max cá biệt = 6.00% ≤ 15%` → **ĐẠT (PASS)**."
        ),
    },
    {
        "id": "method_t5_external_fda",
        "title": "3. Thẩm định Ngoại bộ trên Công thức Độc lập (External Predictability — Mục 5.2)",
        "overview": (
            "- **Mục đích:** Kiểm chứng năng lực tổng quát hóa và ngoại suy của mô hình Level A trên một hoặc nhiều công thức/lô độc lập **không tham gia huấn luyện** ở Phân hệ 4.\n"
            "- **Vai trò quyết định:** Thẩm định ngoại bộ đặc biệt bắt buộc theo FDA (1997) khi sai số nội bộ nằm trong vùng xám (10–20%) hoặc khi dùng mô hình mở rộng cho công thức có thay đổi đáng kể thành phần/quy trình."
        ),
        "theory": (
            "- **3 vùng quyết định của FDA (1997) cho Thẩm định Ngoại bộ (`run_external_validation`):**\n"
            "  - **`|%PE| ≤ 10%`** (cho cả $C_{max}$ và $AUC$): Mô hình có năng lực dự đoán ngoại suy tin cậy (**PASS**).\n"
            "  - **`10% < |%PE| ≤ 20%`**: Không đủ căn cứ kết luận (**INCONCLUSIVE**), cần thêm dữ liệu công thức ngoại kiểm hoặc tinh chỉnh phương pháp hòa tan.\n"
            "  - **`|%PE| > 20%`**: Không đạt khả năng dự đoán ngoại suy (**FAIL**), không được phép áp dụng sang dự đoán hay Biowaiver cho nhóm công thức này."
        ),
        "equations": (
            r"- **Tiêu chuẩn đánh giá cho từng công thức ngoại kiểm $j$:**" + "\n"
            r"$$\%PE_{j} = \frac{PK_{obs,j} - PK_{pred,j}}{PK_{obs,j}} \times 100\% \quad \left(|\%PE_{Cmax,j}| \le 10\% \;\wedge\; |\%PE_{AUC,j}| \le 10\% \implies \text{PASS}\right)$$"
        ),
        "usage_guide": (
            "1. Dùng mục `⚙️ Quản lý Danh sách Công thức Kiểm định Ngoại` hoặc nhấn `🔄 Nạp Demo (2 Lô Ngoại Chuẩn)` để thử nghiệm.\n"
            "2. Nhập liều (mg), bảng hòa tan và bảng nồng độ huyết tương của từng lô, chọn lô cần đánh giá trong `ui_tab5_multiselect_ext` rồi nhấn `🚀 Chạy Thẩm định Ngoại`.\n"
            "3. Quan sát đồ thị `C_obs vs C_pred` và tốc độ hấp thu `R_in,pred(t)` kèm bảng kết luận từng lô."
        ),
        "example": (
            "**Ví dụ kiểm chứng:** Một lô kiểm định ngoại đạt `Cmax,obs = 18.0 mg/L`, tích chập dự đoán `Cmax,pred = 16.9 mg/L` → `%PE = (18.0 - 16.9)/18.0 × 100% = +6.11% ≤ 10%`; "
            "và `AUC_obs = 180`, `AUC_pred = 171` → `%PE = +5.00% ≤ 10%` → Lô ngoại này đạt chuẩn FDA **PASS**."
        ),
    },
    {
        "id": "method_t5_cmax_auc_sensitivity",
        "title": "4. Độ nhạy Khác biệt giữa $C_{max}$ và $AUC$ & Ảnh hưởng Điểm Gốc $t=0$",
        "overview": (
            "- **Mục đích:** Giải thích cơ chế sinh dược học khiến sai số `%PE(Cmax)` gần như luôn lớn hơn `%PE(AUC)` và cách xử lý khi phương trình Level A có tung độ gốc khác 0.\n"
            "- **Giá trị chẩn đoán:** Giúp xác định đúng nguyên nhân thất bại (lỗi tốc độ giải phóng pha đầu vs lỗi tổng sinh khả dụng toàn phần) để sửa tận gốc."
        ),
        "theory": (
            "- **$AUC$ là tích phân, $C_{max}$ phụ thuộc vi phân:** Nếu tổng lượng thuốc hấp thu cuối pha đúng (đúng `mean_F_bioavail`), mọi sai lệch ngắn hạn về tốc độ hòa tan ở 1–3 giờ đầu sẽ tự bù trừ dần trong quá trình tích phân diện tích $AUC_{0-t}$, nhưng lại đập thẳng vào độ cao đỉnh $C_{max}$ thông qua hàm $R_{in}(t) = dF_{abs}/dt$.\n"
            "- **Xử lý tung độ gốc tại $t=0$:** Nếu hồi quy Level A có hệ số chặn $\\beta_0 = +8\\%$ hoặc Levy có $t_{vitro}^*(0) > 0$, việc cho hấp thu vọt ngay tức thời tại $t=0$ tương đương tiêm tĩnh mạch 8% liều, làm đỉnh $C_{max}$ vọt giả. Mô hình `zero_origin_finite_volume_v1` tự neo `%F_abs(0) = 0` và cảnh báo nếu hòa tan quy đổi tại $t=0$ vượt 1%."
        ),
        "equations": (
            r"- **Độ nhạy đỉnh theo tốc độ nhập cực đại:** $$C_{max} \propto \max_{t}\!\left[\int_0^t \frac{dF_{abs}}{d\tau}\,c_{\delta}(t-\tau)\,d\tau\right] \quad \text{vs} \quad AUC_{0-\infty} = \frac{F_{\text{total}}\cdot\text{Dose}}{CL}$$"
        ),
        "usage_guide": (
            "1. So sánh đường `C_pred(t)` và `C_obs(t)` ở vùng quanh `Tmax`: nếu `C_pred` thấp hơn và dịch sang phải (đỉnh tù muộn hơn `Tmax,obs`), cần xem lại độ dốc Levy `b` hoặc phương pháp giải chập pha đầu ở Phân hệ 2.\n"
            "2. Nếu `C_pred` luôn cao/thấp đều toàn đường cong kéo theo sai lệch cả `AUC`, cần kiểm tra lại `Dose`, `Vc` (Phân hệ 1) hoặc `calibration_range`."
        ),
        "example": (
            "**Ví dụ minh họa:** Một công thức có `%PE(AUC) = +2.1%` rất tốt nhưng `%PE(Cmax) = +17.5%` (vượt 15%). Kiểm tra đồ thị cho thấy đỉnh dự đoán thấp và muộn 1.5h — nguyên nhân do dùng hệ số Tikhonov $\\lambda$ quá lớn ở Phân hệ 2 làm tù đỉnh hấp thu `R_in(t)` trước khi dựng Level A."
        ),
    },
    {
        "id": "method_t5_whitebox_audit",
        "title": "5. Kiểm chứng Bảng Tích chập Hộp trắng (`step_df`) Theo Từng Thời điểm",
        "overview": (
            "- **Mục đích:** Mở toàn bộ dữ liệu trung gian tại từng mốc thời điểm lấy mẫu (`ui_tab5_wb_int` cho nội bộ và `ui_tab5_wb_ext` cho ngoại bộ) để người dùng tự kiểm tra từng phép tính.\n"
            "- **Tính minh bạch học thuật:** Phù hợp yêu cầu kiểm toán dữ liệu nghiên cứu sinh và báo cáo hồ sơ thẩm định IVIVC."
        ),
        "theory": (
            "- Tại mỗi mốc thời gian $t_{vivo}$, bảng hộp trắng hiển thị chuỗi biến đổi nối tiếp:\n"
            "  1. Quy đổi thời gian qua Levy: $t_{vivo} \\rightarrow t_{vitro}^*$.\n"
            "  2. Nội suy hòa tan: `%F_diss(t_vitro*)`.\n"
            "  3. Áp dụng hàm Level A: `%F_abs,pred(t_vivo)`.\n"
            "  4. Tốc độ hấp thu: `R_in,pred(t)` (mg/h).\n"
            "  5. Nồng độ tích chập `C_pred(t)` đối chiếu `C_obs(t)` và sai số tức thời từng điểm."
        ),
        "equations": (
            r"- **Kiểm tra chéo từng dòng trong bảng `step_df`:**" + "\n"
            r"$$\Delta t = t_k - t_{k-1} \quad ; \quad R_{in,avg}(t_k) \approx \frac{A_{abs,pred}(t_k) - A_{abs,pred}(t_{k-1})}{t_k - t_{k-1}}$$"
        ),
        "usage_guide": (
            "1. Mở expander `🔍 Xem bảng tính chi tiết từng bước` ở cuối Mục 5.1 hoặc Mục 5.2.\n"
            "2. Chọn công thức ở `ui_tab5_wb_int` / `ui_tab5_wb_ext`.\n"
            "3. Đối chiếu tại mốc gần `Tmax` xem `C_pred(t)` lệch vào lúc tăng tốc, lúc đạt đỉnh hay lúc pha thải trừ cuối."
        ),
        "example": (
            "**Ví dụ đối chiếu:** Khi kiểm bảng `step_df` của công thức Medium tại $t = 2.0\\text{ h}$, thấy `t_vitro* = 1.0 h`, `%F_diss = 35%`, `%F_abs,pred = 34%`, `C_obs = 12.1 mg/L` và `C_pred = 11.7 mg/L`. Nếu điểm `t = 0.5h` đã có `%F_abs` rất cao bất thường, kiểm tra lại hệ số chặn Levy `a`."
        ),
    },
    {
        "id": "method_t5_crossval_troubleshooting",
        "title": "6. Phân biệt Internal / External / LOFOCV & Chiến lược Xử lý khi Không đạt %PE",
        "overview": (
            "- **Mục đích:** Trang bị tư duy xử lý sự cố có hệ thống khi kết quả `%PE` vượt ngưỡng 10%/15% và hiểu đúng vị trí của thẩm định chéo **LOFOCV** (*Leave-One-Formulation-Out Cross-Validation*) so với thẩm định nội/ngoại của FDA.\n"
            "- **Phạm vi cài đặt thực tế:** Ứng dụng hiện triển khai đầy đủ **Thẩm định Nội bộ (5.1)** và **Thẩm định Ngoại bộ (5.2)** chuẩn FDA; LOFOCV được giải thích ở mức khái niệm nâng cao để tránh ngộ nhận trên tập chỉ có 3 công thức."
        ),
        "theory": (
            "- **Khái niệm LOFOCV:** Tái huấn luyện mô hình trên $N-1$ công thức và dự đoán công thức thứ $N$ bị giữ lại. Tuy nhiên, nếu chỉ có 3 công thức (Slow, Medium, Fast), việc bỏ Slow hoặc Fast biến phép kiểm tra thành **ngoại suy hoàn toàn** ra ngoài dải hiệu chuẩn — chỉ vòng lặp giữ Medium nằm ở giữa mới phản ánh nội suy thực thụ; LOFOCV phát huy tốt nhất khi có $\\ge 4$ công thức.\n"
            "- **Thứ tự rà soát chuẩn khi `%PE > 10%` (từ gốc đến ngọn):**\n"
            "  1. **Kiểm tra Phân hệ 1:** Mô hình 1 ngăn hay 2/3 ngăn? Giá trị $V_c$ và $CL$ từ IV có bị sai đơn vị hoặc quá khớp?\n"
            "  2. **Kiểm tra Phân hệ 2:** Chọn phương pháp giải chập khớp với số ngăn UIR chưa? Với Volterra, $\\lambda$ có quá lớn làm tù đỉnh `Cmax` không?\n"
            "  3. **Kiểm tra Phân hệ 3 & 4:** Đã bật Levy Scaling chưa? Đổi từ Tuyến tính sang Michaelis–Menten / Hill nếu có bão hòa hấp thu? Kiểm tra sinh khả dụng tương đối giữa Slow và Fast."
        ),
        "equations": (
            r"- **Nguyên tắc truy nguyên sai số (Error Attribution):**" + "\n"
            r"$$\text{Sai lệch cả } AUC \implies \text{Xem lại Dose / } F_{\text{bioavail}} \text{ / CL} \quad | \quad \text{Chỉ sai lệch } C_{max} \implies \text{Xem lại Levy } (a,b) \text{ / Điều chuẩn } \lambda$$"
        ),
        "usage_guide": (
            "1. Khi `overall_pass = False`, đọc cột `Bias (MPE)` và so sánh `%PE(Cmax)` vs `%PE(AUC)`.\n"
            "2. Quay ngược từ Phân hệ 4 → Phân hệ 2 → Phân hệ 1 để chỉnh từng khâu một, sau đó quay lại Tab 5 kiểm chứng ngay."
        ),
        "example": (
            "**Ví dụ chẩn đoán lỗi:** Nếu công thức Fast có `%PE(Cmax) = +19%` (dự đoán thấp hơn thực nghiệm) trong khi công thức Slow có `%PE(Cmax) = -16%` (dự đoán cao hơn thực nghiệm) và `Mean %PE(AUC) = 4%`: "
            "đây là dấu hiệu điển hình của chọn điều chuẩn Tikhonov $\\lambda$ quá cao hoặc tắt Levy Scaling khi ống nghiệm và cơ thể khác hẳn tốc độ."
        ),
    },
]


# ==============================================================================
# 3. BẢNG THUẬT NGỮ CHUYÊN NGÀNH PHÂN HỆ 5 (28 THUẬT NGỮ - 6 NHÓM)
# ==============================================================================

TAB5_GLOSSARY_CATEGORIES: List[str] = [
    "1. Sai số Dự đoán & Thống kê %PE",
    "2. Thẩm định Nội & Ngoại (FDA 1997)",
    "3. Tích chập Số học & Biên Vật lý",
    "4. Dược động học & Đáp ứng Đầu ra",
    "5. Chẩn đoán & Tái kiểm định",
    "6. Chuẩn hóa Dữ liệu Ngoại kiểm",
]

TAB5_GLOSSARY_ENTRIES: List[Dict[str, str]] = [
    {
        "term_vi": "Sai số Dự đoán Phần trăm Tuyệt đối (|%PE|)",
        "term_en": "Absolute Percent Prediction Error",
        "abbr": "|%PE|",
        "category": "1. Sai số Dự đoán & Thống kê %PE",
        "definition": "Giá trị tuyệt đối của chênh lệch tương đối giữa thông số PK quan sát thực nghiệm và giá trị tích chập dự đoán, chia cho giá trị quan sát.",
        "role_in_tab5": "Chỉ số quyết định trực tiếp kết luận PASS/FAIL theo FDA 1997 tại Mục 5.1 và 5.2.",
        "formula_unit": "|(Obs - Pred) / Obs| × 100%",
        "example": "Obs = 20, Pred = 18.4 → |%PE| = |1.6/20| × 100% = 8.0% ≤ 10%.",
        "related_topics": "Mean |%PE|; Max |%PE| cá biệt",
    },
    {
        "term_vi": "Sai số Dự đoán Có dấu (Bias / Signed %PE)",
        "term_en": "Signed Percent Prediction Error (MPE / Bias)",
        "abbr": "Bias / Signed %PE",
        "category": "1. Sai số Dự đoán & Thống kê %PE",
        "definition": "Sai số phần trăm giữ nguyên dấu (+ khi Obs > Pred tức mô hình dự đoán thấp hơn thực tế; - khi Obs < Pred tức mô hình dự đoán cao hơn thực tế).",
        "role_in_tab5": "Hiển thị tại thẻ thứ 3 (Bias MPE) và cột %PE có dấu để phát hiện độ chệch hệ thống một chiều.",
        "formula_unit": "(Obs - Pred) / Obs × 100%",
        "example": "Bias = -8.5% trên cả 3 công thức báo hiệu mô hình đang phóng đại nồng độ dự đoán toàn diện.",
        "related_topics": "MAPE vs Bias",
    },
    {
        "term_vi": "Sai số Tuyệt đối Trung bình Chung (Overall Mean %PE)",
        "term_en": "Overall Mean Absolute Prediction Error",
        "abbr": "Overall Mean %PE",
        "category": "1. Sai số Dự đoán & Thống kê %PE",
        "definition": "Trung bình cộng các giá trị |%PE| gộp cho các thông số chính (Cmax và AUC) trên toàn bộ tập công thức thẩm định nội bộ.",
        "role_in_tab5": "Hiển thị nổi bật tại thẻ chỉ số thứ 3 (`Sai số TB Chung [≤ 10%]`) trong `_render_internal_results()`.",
        "formula_unit": "Phần trăm (%)",
        "example": "Mean %PE Cmax = 6.2% và Mean %PE AUC = 4.0% → Overall Mean %PE = 5.1%.",
        "related_topics": "Ngưỡng 10% FDA",
    },
    {
        "term_vi": "Sai số Cá biệt Cực đại (Max Indiv |%PE|)",
        "term_en": "Maximum Individual Formulation |%PE|",
        "abbr": "Max Indiv |%PE|",
        "category": "1. Sai số Dự đoán & Thống kê %PE",
        "definition": "Giá trị |%PE| lớn nhất quan sát được trong bất kỳ công thức đơn lẻ nào thuộc tập thẩm định nội bộ.",
        "role_in_tab5": "Hiển thị tại thẻ chỉ số thứ 4; FDA yêu cầu không công thức nào vượt quá 15%.",
        "formula_unit": "max_i(|%PE_i|) (%)",
        "example": "Dù Mean |%PE| = 7% (≤ 10%), nếu riêng công thức Slow đạt 16.5% (> 15%), kết luận vẫn FAIL.",
        "related_topics": "Internal Predictability",
    },
    {
        "term_vi": "MAPE (Mean Absolute Percentage Error)",
        "term_en": "Mean Absolute Percentage Error",
        "abbr": "MAPE",
        "category": "1. Sai số Dự đoán & Thống kê %PE",
        "definition": "Trung bình cộng của các sai số tuyệt đối phần trăm trên một chỉ tiêu (Cmax hoặc AUC) qua nhiều công thức.",
        "role_in_tab5": "Ghi nhãn trên thẻ chỉ số 1 (`%MAPE / Mean %PE Cmax`) và thẻ 2 (`%MAPE / Mean %PE AUC`).",
        "formula_unit": "(1/n) Σ |%PE_i| (%)",
        "example": "MAPE(Cmax) = 5.4% ≤ 10% đạt chuẩn FDA.",
        "related_topics": "Overall Mean %PE",
    },
    {
        "term_vi": "Thẩm định Nội bộ (Internal Predictability)",
        "term_en": "Internal Predictability Validation",
        "abbr": "Internal Val",
        "category": "2. Thẩm định Nội & Ngoại (FDA 1997)",
        "definition": "Đánh giá độ chính xác khi dùng mô hình IVIVC đã khóa để tích chập dự đoán lại đường cong huyết tương của chính các công thức đã tham gia xây dựng mô hình.",
        "role_in_tab5": "Thực hiện tự động tại Mục 5.1 qua `run_internal_validation()` và lưu tại `validation_internal_stage`.",
        "formula_unit": "Mean ≤ 10% & Indiv ≤ 15%",
        "example": "Dự đoán lại Slow, Medium, Fast rồi so sánh Cmax, AUC với thực nghiệm Tab 2.",
        "related_topics": "External Predictability",
    },
    {
        "term_vi": "Thẩm định Ngoại bộ (External Predictability)",
        "term_en": "External Predictability Validation",
        "abbr": "External Val",
        "category": "2. Thẩm định Nội & Ngoại (FDA 1997)",
        "definition": "Đánh giá năng lực dự đoán của mô hình IVIVC trên một hoặc nhiều công thức/lô độc lập hoàn toàn không dùng trong bước khớp phương trình ở Phân hệ 4.",
        "role_in_tab5": "Quản lý và đánh giá tại Mục 5.2 qua `run_external_validation()` và lưu tại `validation_external_stage`.",
        "formula_unit": "|%PE| ≤ 10% PASS; 10–20% Inconclusive; > 20% FAIL",
        "example": "Thẩm định trên Lô Ngoại 1 và Lô Ngoại 2 thử nghiệm độc lập.",
        "related_topics": "SUPAC-MR Biowaiver",
    },
    {
        "term_vi": "Vùng Không kết luận (Inconclusive Zone 10–20%)",
        "term_en": "FDA Inconclusive External Validation Zone",
        "abbr": "10–20% Zone",
        "category": "2. Thẩm định Nội & Ngoại (FDA 1997)",
        "definition": "Khoảng sai số ngoại kiểm 10% < |%PE| ≤ 20% mà theo hướng dẫn FDA (1997) chưa đủ căn cứ để kết luận chắc chắn mô hình đạt hay không đạt.",
        "role_in_tab5": "Gán mã `status_code = 'INCONCLUSIVE'` kèm cảnh báo màu vàng ở Mục 5.2.",
        "formula_unit": "10% < |%PE| ≤ 20%",
        "example": "Khuyến nghị bổ sung thêm lô ngoại kiểm hoặc kiểm tra lại phương pháp hòa tan.",
        "related_topics": "External Predictability",
    },
    {
        "term_vi": "Ngưỡng 10% / 15% / 20% theo FDA 1997",
        "term_en": "FDA 1997 IVIVC Predictability Cutoffs",
        "abbr": "10/15/20%",
        "category": "2. Thẩm định Nội & Ngoại (FDA 1997)",
        "definition": "Bộ ngưỡng chuẩn mực của FDA cho sai số %PE: ≤ 10% trung bình và ≤ 15% cá thể (nội bộ); ≤ 10% (ngoại bộ đạt), > 20% (loại bỏ).",
        "role_in_tab5": "Khung logic quyết định trực tiếp `overall_pass` (5.1) và `status_code` (5.2).",
        "formula_unit": "Phần trăm (%)",
        "example": "Nếu Mean nội bộ = 11%, chưa kết luận đạt Biowaiver từ nội bộ mà bắt buộc phải kiểm tra ngoại bộ.",
        "related_topics": "FDA 1997",
    },
    {
        "term_vi": "Cổng Điều kiện Sang Phân hệ 6 (`validated`)",
        "term_en": "Downstream Validation Gate for Tab 6 Safe Space",
        "abbr": "overall_pass Gate",
        "category": "2. Thẩm định Nội & Ngoại (FDA 1997)",
        "definition": "Trạng thái đạt thẩm định từ `validation_internal_stage['overall_pass']` làm điều kiện tiên quyết để chứng nhận Safe Space (Tab 6.3) hợp lệ về mặt pháp quy.",
        "role_in_tab5": "Đóng vai trò cầu nối thẩm định giữa thiết lập mô hình (Tab 4) và ứng dụng thiết kế (Tab 6–7).",
        "formula_unit": "Boolean (True/False)",
        "example": "Nếu Internal FAIL, Tab 6.3 sẽ khóa cờ chứng nhận Safe Space (`fda_pass = False`).",
        "related_topics": "Safe Space (Tab 6)",
    },
    {
        "term_vi": "Tích chập Số học (Numerical Convolution)",
        "term_en": "Numerical Linear Convolution",
        "abbr": "Convolution",
        "category": "3. Tích chập Số học & Biên Vật lý",
        "definition": "Phép toán tích phân chồng chất đáp ứng xung đơn vị UIR(t - τ) với tốc độ hấp thu R_in(τ) trên toàn bộ trục thời gian để tái tạo C_pred(t).",
        "role_in_tab5": "Cài đặt trong hàm `predict_plasma_from_dissolution()` của `core/convolution.py`.",
        "formula_unit": "C(t) = ∫ R_in(τ)·c_δ(t−τ) dτ (mg/L)",
        "example": "Hoạt động ngược chiều hoàn toàn với phép giải chập (Deconvolution) ở Phân hệ 2.",
        "related_topics": "R_in,pred(t); UIR",
    },
    {
        "term_vi": "Cơ chế Thể tích Hữu hạn Gốc 0",
        "term_en": "Zero-Origin Finite-Volume Absorption Scheme",
        "abbr": "zero_origin_fv_v1",
        "category": "3. Tích chập Số học & Biên Vật lý",
        "definition": "Phương pháp rời rạc hóa bảo toàn khối lượng với điều kiện biên F_abs(0) = 0, tính tốc độ nhập thực tế trung bình ΔA_abs/Δt = (Dose · F_tb / 100) · Δ(%F_abs)/Δt trên mỗi bước Δt = 0.01 h.",
        "role_in_tab5": "Kiểm tra phiên bản qua khóa `absorption_scheme == 'zero_origin_finite_volume_v1'` trong `ensure_tab5_validated()`.",
        "formula_unit": "Δt = 0.01 h (36 giây)",
        "example": "Ngăn hiện tượng phóng xung Dirac giả tạo tại t=0 khi phương trình Level A có hệ số chặn > 0.",
        "related_topics": "Initial Dissolution Pct",
    },
    {
        "term_vi": "Tốc độ Hấp thu Dự đoán (R_in,pred)",
        "term_en": "Predicted In Vivo Input Rate Profile",
        "abbr": "R_in,pred(t)",
        "category": "3. Tích chập Số học & Biên Vật lý",
        "definition": "Lượng hoạt chất thực tế dự đoán đi vào tuần hoàn chung trong một đơn vị thời gian: R_in,pred(t) = dA_abs,pred/dt = (Dose · F_tb / 100) · d(%F_abs,pred)/dt.",
        "role_in_tab5": "Vẽ thành Subplot 2 ở cả Mục 5.1 và 5.2, đồng thời in trong bảng hộp trắng `step_df`.",
        "formula_unit": "mg/h",
        "example": "Diện tích dưới đường cong R_in,pred(t) bằng tổng liều thực sự đi vào tuần hoàn chung.",
        "related_topics": "Tích chập Số học",
    },
    {
        "term_vi": "Giá trị Hòa tan Quy đổi tại t = 0",
        "term_en": "Scaled Initial Dissolution at t = 0",
        "abbr": "initial_diss_pct",
        "category": "3. Tích chập Số học & Biên Vật lý",
        "definition": "Phần trăm hòa tan ước tính tại mốc t_vivo = 0 sau khi áp dụng hàm nghịch đảo Levy (nếu Levy có tung độ gốc a < 0 làm t_vitro*(0) > 0).",
        "role_in_tab5": "Nếu > 1.0%, hệ thống tự đặt lại gốc về 0 và hiện cảnh báo vàng để người dùng kiểm tra hàm Levy pha đầu.",
        "formula_unit": "Phần trăm (%)",
        "example": "initial_diss_pct = 5% gợi ý hàm Levy cắt trục hoành sai lệch ở pha đầu.",
        "related_topics": "Levy Plot; Zero-Origin",
    },
    {
        "term_vi": "Hàm Đáp ứng Xung Đơn vị (UIR)",
        "term_en": "Unit Impulse Response Function",
        "abbr": "UIR / c_δ(t)",
        "category": "3. Tích chập Số học & Biên Vật lý",
        "definition": "Hàm suy giảm nồng độ huyết tương theo thời gian tương ứng với một đơn vị liều (1 mg) đưa tức thời vào tuần hoàn hệ thống.",
        "role_in_tab5": "Lấy nguyên từ `locked_uir_model` (Phân hệ 1) làm nhân (kernel) cho phép tích chập Tab 5.",
        "formula_unit": "(mg/L) / mg = L⁻¹",
        "example": "UIR 1 ngăn c_δ(t) = (1/Vc)·exp(-k10·t).",
        "related_topics": "Phân hệ 1; Tích chập",
    },
    {
        "term_vi": "Nồng độ Đỉnh Dự đoán vs Quan sát",
        "term_en": "Predicted vs Observed Peak Concentration",
        "abbr": "Cmax,pred / Cmax,obs",
        "category": "4. Dược động học & Đáp ứng Đầu ra",
        "definition": "Cmax,obs là nồng độ cực đại thực nghiệm (sau lọc LLOQ); Cmax,pred là cực đại trên đường cong C_pred(t) tích chập.",
        "role_in_tab5": "Cặp đại lượng nhạy nhất với sai số tốc độ giải phóng pha đầu và cấu trúc Levy.",
        "formula_unit": "mg/L",
        "example": "Nếu Cmax,pred thấp hơn hẳn Cmax,obs trên cả 3 công thức, cần xem lại độ trễ Levy hoặc λ Tikhonov.",
        "related_topics": "Tmax; Độ nhạy Cmax vs AUC",
    },
    {
        "term_vi": "Diện tích Dưới Đường cong C(t) (AUC_0-t)",
        "term_en": "Area Under the Plasma Concentration-Time Curve (0 to t_last)",
        "abbr": "AUC0-t",
        "category": "4. Dược động học & Đáp ứng Đầu ra",
        "definition": "Tích phân hình thang nồng độ theo thời gian từ t=0 đến điểm quan sát cuối cùng t_last, phản ánh tổng mức độ tiếp xúc thuốc hệ thống.",
        "role_in_tab5": "Một trong hai thông số bắt buộc (cùng Cmax) phải đạt |%PE| ≤ 10% theo quy chuẩn FDA 1997.",
        "formula_unit": "mg·h/L",
        "example": "So sánh AUC0-t dự đoán và quan sát trên cùng khoảng thời gian kết thúc chung.",
        "related_topics": "Quy tắc Hình thang",
    },
    {
        "term_vi": "Thời gian Đạt Đỉnh (Tmax)",
        "term_en": "Time to Peak Plasma Concentration",
        "abbr": "Tmax",
        "category": "4. Dược động học & Đáp ứng Đầu ra",
        "definition": "Thời điểm đường cong huyết tương đạt Cmax; giúp đánh giá trực quan độ khớp pha trên đồ thị C_obs vs C_pred.",
        "role_in_tab5": "So sánh Tmax,pred và Tmax,obs giúp nhận diện sai lệch thời gian trễ Levy (a) hay hệ số dốc (b).",
        "formula_unit": "Giờ (h)",
        "example": "Nếu Tmax,pred luôn chậm hơn Tmax,obs 1.5h, tung độ gốc Levy `a` đang ước lượng quá lớn.",
        "related_topics": "Levy Intercept a",
    },
    {
        "term_vi": "Cụm Cân bằng Hình học vs Sai số Tỷ lệ",
        "term_en": "Dose Linearity Assumption in Convolution",
        "abbr": "Dose Linearity",
        "category": "4. Dược động học & Đáp ứng Đầu ra",
        "definition": "Giả thiết thanh thải CL và phân bố của thuốc không phụ thuộc vào liều dùng và tốc độ hấp thu trong khoảng khảo sát.",
        "role_in_tab5": "Là tiền đề để tích chập dùng chung một hàm UIR cho mọi công thức nội/ngoại ở mọi liều.",
        "formula_unit": "Tỷ lệ tuyến tính C(t) ∝ Dose",
        "example": "Nếu thuốc có động học phi tuyến Michaelis–Menten ở gan bước một, %PE sẽ lệch mạnh ở liều cao.",
        "related_topics": "Giới hạn Tuyến tính LTI",
    },
    {
        "term_vi": "Bảng Tính Hộp trắng Tích chập (`step_df`)",
        "term_en": "White-Box Step-by-Step Convolution Table",
        "abbr": "step_df",
        "category": "5. Chẩn đoán & Tái kiểm định",
        "definition": "Bảng chi tiết từng thời điểm lấy mẫu ghi lại t_vivo, t_vitro*, %F_diss, %F_abs,pred, R_in, C_pred, C_obs.",
        "role_in_tab5": "Mở tại expander đáy Mục 5.1 (`ui_tab5_wb_int`) và Mục 5.2 (`ui_tab5_wb_ext`).",
        "formula_unit": "Bảng đối chiếu từng điểm",
        "example": "Dùng kiểm chứng tính tay từng bước tích chập trong báo cáo chuyên môn.",
        "related_topics": "Hộp trắng Toán học",
    },
    {
        "term_vi": "Thẩm định Chéo Bỏ-Một-Công-Thức (LOFOCV)",
        "term_en": "Leave-One-Formulation-Out Cross-Validation",
        "abbr": "LOFOCV",
        "category": "5. Chẩn đoán & Tái kiểm định",
        "definition": "Kỹ thuật đánh giá ngoài mẫu xoay vòng giữ lại 1 công thức làm tập kiểm thử và huấn luyện lại IVIVC trên N-1 công thức còn lại.",
        "role_in_tab5": "Khái niệm nâng cao giúp hiểu khác biệt với thẩm định in-sample; lưu ý hiện ứng dụng chạy trực tiếp Internal (5.1) và External (5.2).",
        "formula_unit": "Vòng lặp N lần (khuyên N ≥ 4)",
        "example": "Khi N=3, chỉ vòng bỏ công thức Medium là nội suy thực sự; bỏ Slow/Fast trở thành ngoại suy biên.",
        "related_topics": "Internal vs External",
    },
    {
        "term_vi": "Quá khớp (Overfitting) trong IVIVC",
        "term_en": "Model Overfitting to Calibration Formulations",
        "abbr": "Overfitting",
        "category": "5. Chẩn đoán & Tái kiểm định",
        "definition": "Hiện tượng mô hình (ví dụ Đa thức Bậc 3) bám sát nhiễu của tập huấn luyện cho Nội bộ %PE rất thấp nhưng sụp đổ với %PE > 20% ở Thẩm định Ngoại.",
        "role_in_tab5": "Phát hiện rõ nhất khi so sánh chênh lệch lớn giữa %PE Mục 5.1 (thấp) và %PE Mục 5.2 (rất cao).",
        "formula_unit": "%PE_ext >> %PE_int",
        "example": "Giải pháp: quay lại Tab 4 chọn phương trình ít tham số hơn (Linear hoặc M–M).",
        "related_topics": "External Validation",
    },
    {
        "term_vi": "Truy nguyên Lỗi Lan truyền Thượng lưu",
        "term_en": "Upstream Error Attribution (Tab 1–4)",
        "abbr": "Error Attribution",
        "category": "5. Chẩn đoán & Tái kiểm định",
        "definition": "Quy trình xác định sai số %PE đến từ UIR (Tab 1), giải chập/LLOQ (Tab 2), khớp hòa tan (Tab 3) hay Levy/Level A (Tab 4).",
        "role_in_tab5": "Hướng dẫn bước xử lý khi `overall_pass = False` hoặc `status_code = FAIL`.",
        "formula_unit": "Chẩn đoán 4 tầng",
        "example": "Nếu %PE(AUC) đồng loạt âm ở cả Slow/Med/Fast, kiểm tra lại AUC_IV / Vc ở Tab 1 hoặc Liều.",
        "related_topics": "Nhất quán Liên phân hệ",
    },
    {
        "term_vi": "Đường cong Thời gian Tác dụng Chung (t_last chung)",
        "term_en": "Common Terminal Time Alignment",
        "abbr": "t_last",
        "category": "5. Chẩn đoán & Tái kiểm định",
        "definition": "Thời điểm lấy mẫu định lượng cuối cùng có nồng độ ≥ LLOQ được dùng làm cận trên tích phân AUC0-t cho cả dự đoán lẫn quan sát.",
        "role_in_tab5": "Đảm bảo so sánh công bằng giữa `AUC0-t,obs` và `AUC0-t,pred` trong `run_internal_validation` / `run_external_validation`.",
        "formula_unit": "Giờ (h)",
        "example": "Cả C_obs và C_pred đều tích phân đến t = 24 h trước khi tính %PE(AUC).",
        "related_topics": "AUC0-t; LLOQ",
    },
    {
        "term_vi": "Lô Kiểm định Ngoại Độc lập (External Lot/Formulation)",
        "term_en": "Independent External Validation Formulation",
        "abbr": "External Lot",
        "category": "6. Chuẩn hóa Dữ liệu Ngoại kiểm",
        "definition": "Công thức bào chế bổ sung hoặc lô sản xuất thay đổi biến số thiết yếu (nhưng vẫn thuộc phạm vi phát triển IVIVC) dùng kiểm định ngoài mẫu.",
        "role_in_tab5": "Quản lý bởi expander Thêm/Sửa/Xóa lô ngoại kiểm tại Mục 5.2.",
        "formula_unit": "Cặp (Hòa tan + Huyết tương + Liều)",
        "example": "Lô Trung gian B hoặc Lô sản xuất pilot quy mô công nghiệp.",
        "related_topics": "SUPAC-MR",
    },
    {
        "term_vi": "Độ chính xác Nội suy Ngoại kiểm (In-Domain External)",
        "term_en": "In-Domain vs Out-of-Domain External Validation",
        "abbr": "In-Domain",
        "category": "6. Chuẩn hóa Dữ liệu Ngoại kiểm",
        "definition": "Lô ngoại kiểm có tốc độ giải phóng nằm trong dải từ công thức Chậm nhất đến Nhanh nhất của tập xây dựng mô hình (in-domain) hay vượt ra ngoài (out-of-domain).",
        "role_in_tab5": "Giải thích vì sao lô ngoại kiểm quá nhanh/chậm vượt ngoài Slow–Fast thường có %PE cao hơn.",
        "formula_unit": "Nằm trong [F_min, F_max]",
        "example": "Lô có tốc độ giữa Slow và Medium thường dự đoán ổn định với |%PE| < 5%.",
        "related_topics": "calibration_range",
    },
    {
        "term_vi": "Thao tác Tái cập nhật Tự động (`_needs_new_absorption_calculation`)",
        "term_en": "Automatic Scheme Version Check",
        "abbr": "Auto-Sync Stage",
        "category": "6. Chuẩn hóa Dữ liệu Ngoại kiểm",
        "definition": "Cơ chế phát hiện khi dự án lưu cũ dùng phiên bản giải tích khác hoặc stage chưa có để chạy bù `zero_origin_finite_volume_v1`, đồng thời không xóa stage hợp lệ khi chỉ chuyển tab.",
        "role_in_tab5": "Thực thi tại `ensure_tab5_validated()` giữ đúng chuẩn bảo toàn trạng thái fit.",
        "formula_unit": "absorption_scheme tag",
        "example": "Chuyển từ Tab 4 sang Tab 5 rồi quay lại vẫn bảo toàn `validation_internal_stage`.",
        "related_topics": "Tính nhất quán State",
    },
    {
        "term_vi": "Quy tắc Hình thang Tính AUC Thực nghiệm",
        "term_en": "Linear Trapezoidal Rule for Observed AUC",
        "abbr": "Trapezoidal AUC",
        "category": "6. Chuẩn hóa Dữ liệu Ngoại kiểm",
        "definition": "Phương pháp chia nhỏ diện tích dưới đường cong C_obs(t) thành tổng các hình thang nối các điểm đo kế tiếp sau lọc LLOQ.",
        "role_in_tab5": "Dùng để tính mẫu số AUC_obs cho cả thẩm định nội bộ và ngoại bộ.",
        "formula_unit": "Σ 0.5·(C_{i-1} + C_i)·(t_i - t_{i-1})",
        "example": "Mẫu thưa quanh đỉnh có thể làm đánh giá hơi thấp AUC_obs thực tế nếu đỉnh nhọn.",
        "related_topics": "AUC0-t",
    },
]


# ==============================================================================
# 4. CHỦ ĐỀ TỰ HỌC 3 CẤP ĐỘ (8 CHỦ ĐỀ CHUẨN HÓA CÓ QUIZ TƯƠNG TÁC)
# ==============================================================================

TAB5_SELF_LEARNING_TOPICS: List[Dict[str, Any]] = [
    {
        "id": "SL5_B1",
        "level": "1. Cơ bản (Basic)",
        "title": "Bài B1: Nguyên lý Tích chập Tiến & Sự đối xứng với Phân hệ 2",
        "objectives": [
            "Phân biệt được chiều suy luận ngược của Giải chập (Phân hệ 2) với chiều suy luận xuôi của Tích chập (Phân hệ 5) trong chu trình IVIVC.",
            "Liệt kê được 3 thành phần đầu vào bắt buộc để thực hiện phép tích chập dự đoán nồng độ huyết tương C_pred(t) mà không khớp lại tham số.",
            "Đối chiếu được đồ thị tốc độ nhập dự đoán R_in,pred(t) với đường cong nồng độ tái tạo C_pred(t) và các điểm thực nghiệm C_obs(t) tại Mục 5.1.",
        ],
        "prerequisites": ["Hoàn thành Phân hệ 1, 2 và 4."],
        "theory": (
            "Ở **Phân hệ 2**, chúng ta biết nồng độ máu thực nghiệm $C_{obs}(t)$ và hàm đáp ứng xung $c_\\delta(t)$ (từ Phân hệ 1) rồi giải ngược để tìm hàm hấp thu `%F_abs(t)`.\n"
            "Ở **Phân hệ 5**, quá trình đảo ngược hoàn toàn: ta lấy đường cong hòa tan *in vitro* `%F_diss(t_vitro)`, đi qua **hàm Levy** và **phương trình Level A** đã khóa (ở Phân hệ 4) để có `%F_abs,pred(t_vivo)`, sau đó lấy đạo hàm thành tốc độ nhập `R_in,pred(t)` và **tích chập** với chính hàm $c_\\delta(t)$ để tái tạo $C_{pred}(t)$."
        ),
        "equations": r"$$\%F_{diss}(t_{vitro}) \xrightarrow{\text{Levy}^{-1}} \%F_{diss}(t_{vivo}) \xrightarrow{\text{Level A}} R_{in,pred}(t) \xrightarrow{*\;c_{\delta}(t)} C_{pred}(t)$$",
        "diagram_type": "workflow",
        "practical_example": "Quan sát biểu đồ đôi tại Mục 5.1: bên phải là đường cong `R_in,pred(t)` (mg/h), bên trái là kết quả sau khi lấy tích chập đường đó với `UIR(t)` tạo thành `C_pred(t)` chồng lên các chấm tròn `C_obs(t)`.",
        "key_takeaways": [
            "Phân hệ 5 dùng chính mô hình đã khóa — tuyệt đối không fit lại trên dữ liệu kiểm định.",
            "Tích chập là phép toán làm trơn (smoothing), ổn định hơn rất nhiều so với phép giải chập ngược ở Tab 2.",
        ],
        "quiz": {
            "question": "Ba đầu vào tối thiểu cần thiết để phép tích chập (Convolution) dự đoán được đường cong nồng độ huyết tương $C_{pred}(t)$ của một công thức đường uống là gì?",
            "options": [
                "A. Chỉ cần %F_diss(t) và chỉ số f2",
                "B. Hồ sơ hòa tan %F_diss(t) + Liều dùng, Mô hình Level A/Levy đã khóa (Tab 4), và Hàm UIR đã khóa (Tab 1)",
                "C. Chỉ cần bảng nồng độ C_obs(t) và LLOQ",
                "D. Kết quả Level B (MDT, MAT) và Level D",
            ],
            "answer_idx": 1,
            "explanation": "Cần (1) %F_diss(t) & Dose để xác định nguồn giải phóng, (2) Levy + Level A để chuyển sang lượng hấp thu R_in(t), và (3) UIR(t) để chuyển tốc độ nhập thành nồng độ huyết tương.",
        },
        "references_and_next": "Tiếp theo → Bài B2: Công thức %PE & Quy chuẩn 10%/15% của FDA.",
    },
    {
        "id": "SL5_B2",
        "level": "1. Cơ bản (Basic)",
        "title": "Bài B2: Định nghĩa %PE và Phân biệt Ngưỡng Thẩm định Nội vs Ngoại FDA 1997",
        "objectives": [
            "Tính toán được chỉ số sai số dự đoán phần trăm %PE cho Cmax và AUC từ cặp giá trị Observed và Predicted.",
            "Diễn giải được ý nghĩa dấu âm hoặc dương của %PE (dự đoán cao hơn hay thấp hơn thực nghiệm) với mẫu số chuẩn là Observed.",
            "Phân biệt được bộ tiêu chuẩn thẩm định nội bộ (trung bình ≤ 10% và từng công thức ≤ 15%) với 3 vùng phân loại của thẩm định ngoại bộ (≤ 10% PASS, 10–20% INCONCLUSIVE, > 20% FAIL) theo FDA 1997.",
            "Đánh giá được trạng thái ĐẠT hay KHÔNG ĐẠT thẩm định FDA dựa trên bảng các giá trị |%PE| đơn lẻ và trung bình tại Phân hệ 5.",
        ],
        "prerequisites": ["Bài B1."],
        "theory": (
            "Sai số dự đoán phần trăm chuẩn hóa luôn lấy giá trị **thực nghiệm (`Observed`) làm mẫu số**:\n"
            "- **Thẩm định Nội bộ (Mục 5.1):** Đạt khi Trung bình `|%PE|` $\\le 10\\%$ đồng thời trên $C_{max}$ và $AUC$ VÀ không có công thức đơn lẻ nào vượt quá `15%`.\n"
            "- **Thẩm định Ngoại bộ (Mục 5.2):** Nghiêm ngặt hơn trên lô mới chưa huấn luyện: `|%PE| ≤ 10%` xác nhận đạt (PASS), `10–20%` là vùng chưa kết luận (Inconclusive), và `> 20%` là thất bại (FAIL)."
        ),
        "equations": r"$$\%PE = \frac{\text{Observed} - \text{Predicted}}{\text{Observed}} \times 100\%$$",
        "diagram_type": "criteria",
        "practical_example": "Nếu `Cmax,obs = 25.0 mg/L` và `Cmax,pred = 22.0 mg/L`, `%PE = (25 - 22)/25 × 100% = +12.0%`. Với công thức nội bộ đơn lẻ, `+12% ≤ 15%` là chấp nhận được miễn là trung bình 3 công thức `≤ 10%`; nhưng nếu là công thức ngoại kiểm duy nhất thì `+12%` rơi vào vùng `10–20%` (Chưa kết luận).",
        "key_takeaways": [
            "Mẫu số luôn là Observed (thực nghiệm), không phải Predicted.",
            "Dấu `+` nghĩa là mô hình dự đoán thấp hơn thực tế; dấu `-` là dự đoán cao hơn thực tế.",
        ],
        "quiz": {
            "question": "Một bộ 3 công thức nội bộ có `|%PE(Cmax)|` lần lượt là 4%, 5%, 17%. Trung bình `Mean |%PE|` = 8.67%. Theo FDA 1997, Thẩm định Nội có đạt không?",
            "options": [
                "A. ĐẠT vì Mean |%PE| = 8.67% ≤ 10%",
                "B. KHÔNG ĐẠT vì công thức thứ ba có |%PE| = 17% vượt ngưỡng cá biệt ≤ 15%",
                "C. ĐẠT nếu Bias trung bình gần 0%",
                "D. Chuyển thẳng sang Phase III mà không cần sửa",
            ],
            "answer_idx": 1,
            "explanation": "FDA (1997) yêu cầu ĐỒNG THỜI Mean |%PE| ≤ 10% VÀ không có công thức đơn lẻ nào > 15%. Vì 17% > 15%, Thẩm định Nội KHÔNG ĐẠT.",
        },
        "references_and_next": "FDA IVIVC Guidance (1997). Tiếp theo → Bài B3: Bias vs MAPE.",
    },
    {
        "id": "SL5_B3",
        "level": "1. Cơ bản (Basic)",
        "title": "Bài B3: Phân biệt Độ chệch Có dấu (`Signed %PE`) và Sai số Tuyệt đối (`|%PE|`)",
        "objectives": [
            "Phân biệt được công thức và vai trò sử dụng giữa độ chệch có dấu Bias (MPE) và sai số tuyệt đối trung bình Mean |%PE| (MAPE) tại Mục 5.1.",
            "Giải thích được nguyên nhân Bias (MPE) có thể xấp xỉ 0% do triệt tiêu trái dấu trong khi mô hình vẫn không đạt ngưỡng thẩm định FDA vì Mean |%PE| > 10%.",
            "Chẩn đoán được hướng nguyên nhân sai số (lệch hệ thống một chiều về Liều/UIR/F so với lệch độ dốc giữa công thức Chậm–Nhanh) bằng cách đối chiếu thẻ `Bias (MPE)` và `Sai số TB Chung`.",
        ],
        "prerequisites": ["Bài B2."],
        "theory": (
            "Giả sử Slow dự đoán lệch `-18%` (dự đoán quá cao) và Fast lệch `+18%` (dự đoán quá thấp), còn Medium khớp `0%`. Nếu chỉ cộng đại số có dấu (`Bias`), trung bình sẽ là `(-18 + 0 + 18)/3 = 0.0%` — tạo ảo giác mô hình không có sai số!\n"
            "Do đó, giao diện Mục 5.1 tách bạch hai thẻ riêng: **`Mean |%PE|` (MAPE)** dùng lấy trị tuyệt đối để quyết định PASS/FAIL (`(18+0+18)/3 = 12% > 10%` → FAIL), còn **`Bias (MPE)`** dùng chẩn đoán hướng lệch hệ thống của mô hình."
        ),
        "equations": r"$$\text{MPE (Bias)} = \frac{1}{N}\sum_{i=1}^{N} \%PE_{\text{signed},i} \quad \text{vs} \quad \text{MAPE} = \frac{1}{N}\sum_{i=1}^{N} |\%PE_i|$$",
        "diagram_type": "bias_mape",
        "practical_example": "Quan sát thẻ chỉ số 3 ở Mục 5.1: so sánh số lớn (`Sai số TB Chung` là trị tuyệt đối) với dòng phụ bên dưới (`Bias (MPE)` là số có dấu). Nếu `|Bias|` gần bằng `Mean |%PE|`, mọi công thức đều đang bị lệch về cùng một phía!",
        "key_takeaways": [
            "|Bias| ≈ Mean |%PE| báo hiệu lỗi hệ thống một chiều (Liều, Vc, CL hoặc F_bioavail).",
            "Bias ≈ 0 nhưng Mean |%PE| lớn báo hiệu sai khác độ dốc giữa Slow và Fast (xem lại Levy/Nonlinear Level A).",
        ],
        "quiz": {
            "question": "Trong chẩn đoán mô hình IVIVC tại Mục 5.1, khi thấy sai số dự đoán của Slow, Medium và Fast cùng lệch một chiều (cả 3 đều âm hoặc cả 3 đều dương, nên |Bias| ≈ Mean |%PE|), nguyên nhân khả dĩ nhất khác gì so với trường hợp Bias ≈ 0% nhưng Slow và Fast lệch ngược dấu nhau?",
            "options": [
                "A. Lệch cùng chiều thường do sai lệch thông số dùng chung (hệ số sinh khả dụng F, liều dùng hoặc Vc/CL của hàm UIR); lệch ngược dấu giữa Slow và Fast thường do sai lệch độ dốc Levy hoặc dạng hàm Level A.",
                "B. Cả hai trường hợp đều do sai số làm tròn của đồ thị.",
                "C. Lệch ngược dấu chứng tỏ mô hình đã đạt chuẩn FDA bất kể Mean |%PE| bằng bao nhiêu.",
                "D. Lệch cùng chiều chỉ xảy ra khi phân tích công thức độc lập ở Mục 5.2.",
            ],
            "answer_idx": 0,
            "explanation": "Đúng! Đối chiếu Bias có dấu (MPE) và Mean |%PE| giúp định vị nhanh nguồn lỗi PK/IVIVC: lệch cùng một phía trên mọi công thức báo hiệu tham số tỷ lệ chung (F, Liều, UIR), còn lệch ngược chiều giữa Chậm và Nhanh báo hiệu sai lệch quan hệ thời gian (Levy) hoặc độ cong Level A.",
        },
        "references_and_next": "Tiếp theo (Trung cấp) → Bài I1: Tích chập Thể tích Hữu hạn Gốc 0.",
    },
    {
        "id": "SL5_I1",
        "level": "2. Trung cấp (Intermediate)",
        "title": "Bài I1: Giải phẫu Thuật toán Tích chập Thể tích Hữu hạn Gốc 0 (`zero_origin_finite_volume_v1`)",
        "objectives": [
            "Giải thích được nguyên nhân hệ số chặn dương tại t = 0 của hồi quy Level A gây ra xung hấp thu tức thời giả tạo làm sai lệch đỉnh Cmax,pred.",
            "Tóm tắt được quy trình 5 bước của thuật toán `zero_origin_finite_volume_v1` trong `core/convolution.py` trên lưới thời gian Δt = 0.01 h nhằm bảo toàn khối lượng và neo gốc 0.",
            "Diễn giải được ý nghĩa của các cột trung gian trong bảng Hộp trắng `step_df` tại Mục 5.1 và 5.2 (t_vitro*, %F_diss, %F_abs,pred, R_in, C_pred).",
            "Nhận diện được cảnh báo `initial_dissolution_pct > 1%` để phát hiện hiện tượng ngoại suy âm ở vùng đầu của hàm Levy.",
        ],
        "prerequisites": ["Bài B1–B3."],
        "theory": (
            "Một lỗi số học thường gặp trong phần mềm IVIVC sơ khai là: khi đường hồi quy Level A có hệ số chặn $\\beta_0 > 0$ hoặc Levy Plot cắt trục hoành tạo `t_vitro*(0) > 0`, đường `%F_abs(t)` bắt đầu ngay bằng giá trị dương tại $t = 0$. Nếu lấy đạo hàm trực tiếp, bước đầu tiên sẽ tạo xung lực khổng lồ (tương đương một liều Bolus phụ ở $t=0$) làm đỉnh $C_{max,pred}$ vọt cao giả tạo.\n"
            "Cơ chế `zero_origin_finite_volume_v1` giải quyết triệt để vấn đề bằng 6 bước rõ ràng:\n"
            "1. Ánh xạ `t_vivo` sang `t_vitro*` (kẹp trong `[0, t_vitro,max]`).\n"
            "2. Nội suy `%F_diss` và đi qua phương trình Level A.\n"
            "3. Neo `%F_abs(0) = 0` (chỉ tích lũy phần hấp thu phát sinh từ hòa tan) và ép đơn điệu.\n"
            "4. Nhân sinh khả dụng tuyệt đối trung bình `F_tb` để ra lượng hấp thu thực `A_abs,pred[k] = (Dose * F_tb / 100) * %F_abs,pred[k]`, rồi tính tốc độ nhập `R_in[k] = (A_abs,pred[k] - A_abs,pred[k-1]) / dt` bảo toàn khối lượng.\n"
            "5. Tích chập `np.convolve(R_in, UIR) * dt`."
        ),
        "equations": r"$$\sum_{k=1}^{K} R_{in}[k] \cdot \Delta t = \frac{\text{Dose} \cdot F_{tb}}{100} \cdot \left(\%F_{abs}[K] - 0\right)$$",
        "diagram_type": "fvc",
        "practical_example": "Mở expander `🔍 Xem bảng tính chi tiết từng bước (Hộp trắng Toán học)` tại Mục 5.1 hoặc 5.2, quan sát giá trị ở dòng $t=0.0$ h: `R_in` khởi phát mượt theo đoạn bước đầu mà không bị vọt xung Dirac giả.",
        "key_takeaways": [
            "Bảo toàn khối lượng và gốc 0 loại bỏ nhiễu số học ở t=0.",
            "Cảnh báo `initial_dissolution_pct > 1%` giúp phát hiện hàm Levy đang ngoại suy âm ở vùng đầu.",
        ],
        "quiz": {
            "question": "Tại sao khi thực hiện tích chập dự đoán nồng độ máu đường uống từ phương trình Level A, lượng thuốc hấp thu tại thời điểm $t=0$ phải được neo về gốc $0\\%$ thay vì giữ nguyên tung độ gốc dương?",
            "options": [
                "A. Để tăng tốc độ vẽ biểu đồ Plotly",
                "B. Vì hệ số chặn dương tại t=0 tương đương hấp thu tức thời như tiêm IV Bolus, gây sai lệch đỉnh Cmax giả tạo",
                "C. Vì LLOQ không áp dụng tại t=0",
                "D. Để ép AUC bằng đúng liều dùng",
            ],
            "answer_idx": 1,
            "explanation": "Trên đường uống thực tế, lượng thuốc đã vào máu tại t=0 bằng 0. Neo gốc 0 giúp tốc độ nhập R_in(t) phát sinh đúng từ tiến trình hòa tan liên tục.",
        },
        "references_and_next": "core/convolution.py (predict_plasma_from_dissolution). Tiếp theo → Bài I2.",
    },
    {
        "id": "SL5_I2",
        "level": "2. Trung cấp (Intermediate)",
        "title": "Bài I2: Giải mã Sự chênh lệch Độ nhạy giữa `%PE(Cmax)` và `%PE(AUC)`",
        "objectives": [
            "Giải thích được về mặt giải tích lý do %PE(Cmax) nhạy hơn %PE(AUC) đối với sai lệch tốc độ giải phóng – hấp thu pha đầu.",
            "Phân tích được tác động của việc làm mượt giải chập quá mức (λ Tikhonov lớn ở Phân hệ 2) hoặc ước lượng lệch độ dốc Levy b lên sự gia tăng %PE(Cmax) trong khi %PE(AUC) ít thay đổi.",
            "Chẩn đoán được nhóm nguyên nhân lỗi mô hình (lỗi tốc độ động học so với lỗi liều, UIR hoặc sinh khả dụng) dựa trên cặp giá trị %PE(Cmax) và %PE(AUC).",
        ],
        "prerequisites": ["Bài I1."],
        "theory": (
            "$AUC_{0-\\infty}$ phụ thuộc chủ yếu vào tổng lượng hấp thu $F \\cdot \\text{Dose}$ và độ thanh thải $CL$: miễn là đường cong `%F_abs(t)` cuối pha đạt đúng mức tổng sinh khả dụng, những sai sót về tốc độ giải phóng nhanh một chút ở giờ thứ 2 rồi chậm bù ở giờ thứ 6 sẽ triệt tiêu lẫn nhau khi lấy tích phân diện tích.\n"
            "Ngược lại, $C_{max}$ phụ thuộc trực tiếp vào **tốc độ nhập cực đại** $\\max R_{in}(t)$ đối chiếu với tốc độ thải trừ $k_{10}$. Mọi lỗi làm mịn quá tay ở Phân hệ 2 (Tikhonov $\\lambda$ quá lớn), độ dốc Levy $b$ ước lượng lệch, hay bùng phát hòa tan giai đoạn đầu đều khuếch đại thành `%PE(Cmax)` rất lớn."
        ),
        "equations": r"$$AUC_{0-\infty,pred} = \frac{F_{\text{end}}\cdot \text{Dose}}{CL} \quad \text{vs} \quad C_{max,pred} \text{ phụ thuộc cực đại } \frac{d\%F_{abs}}{dt}$$",
        "diagram_type": "cmax_auc",
        "practical_example": "Thử đặt ở Phân hệ 2 giá trị điều chuẩn Tikhonov rất cao (ví dụ $\\lambda = 0.50$), bạn sẽ thấy ở Tab 5 `%PE(AUC)` gần như giữ nguyên < 5% nhưng `%PE(Cmax)` tăng vọt dương (+15%..+25%) vì đỉnh $R_{in}$ bị san phẳng quá mức.",
        "key_takeaways": [
            "%PE(AUC) tốt + %PE(Cmax) xấu → Lỗi nằm ở tốc độ động học (Levy b, T_lag, hoặc làm mịn giải chập).",
            "Cả %PE(AUC) và %PE(Cmax) cùng lệch theo một tỷ lệ → Kiểm tra Liều dùng, UIR (Vc/CL) hoặc sai lệch sinh khả dụng giữa các công thức.",
        ],
        "quiz": {
            "question": "Khi `%PE(AUC) = +2%` đạt xuất sắc nhưng `%PE(Cmax) = +18%` (dự đoán thấp hơn đỉnh thật trên mọi công thức), nguyên nhân khả dĩ nhất là gì?",
            "options": [
                "A. Sai liều dùng của tất cả công thức",
                "B. Đường cong tốc độ hấp thu R_in,pred(t) bị san phẳng / làm trễ pha đầu (như λ Tikhonov quá cao hoặc Levy b quá lớn)",
                "C. Lỗi tính tích phân hình thang ở mẫu cuối cùng 24h",
                "D. Công thức thiếu dữ liệu Level D",
            ],
            "answer_idx": 1,
            "explanation": "Tổng lượng thuốc vào cơ thể đúng (%PE AUC nhỏ) nhưng đỉnh bị thấp đi chứng tỏ tốc độ hấp thu pha đầu bị kéo dãn/làm tù quá mức.",
        },
        "references_and_next": "Tiếp theo → Bài I3: Thiết kế & Đọc kết quả Thẩm định Ngoại bộ.",
    },
    {
        "id": "SL5_I3",
        "level": "2. Trung cấp (Intermediate)",
        "title": "Bài I3: Thiết kế & Diễn giải Thẩm định Ngoại bộ (Phần 5.2) Chuẩn FDA",
        "objectives": [
            "Xác định được các điều kiện hợp lệ của công thức dùng cho thẩm định ngoại bộ tại Mục 5.2 (không thuộc tập huấn luyện `ui_tab4_sel_forms`, cùng phương pháp hòa tan và đồng nhất đơn vị).",
            "Phân loại được kết quả thẩm định ngoại bộ của từng lô độc lập theo 3 ngưỡng FDA (PASS ≤ 10%, INCONCLUSIVE 10–20%, FAIL > 20%).",
            "Giải thích được quy định của FDA về việc đánh giá độc lập từng lô ngoại kiểm và yêu cầu bổ sung lô mới khi kết quả rơi vào vùng INCONCLUSIVE.",
            "Thực hiện được quy trình nạp và đối chiếu đồ thị C_obs vs C_pred cùng tốc độ R_in,pred(t) cho các lô ngoại kiểm tại Mục 5.2.",
        ],
        "prerequisites": ["Bài B2, I2."],
        "theory": (
            "Thẩm định Ngoại bộ (External Validation) là thử thách chân thực nhất của mô hình IVIVC trước khi dùng vào quyết định phát triển thuốc (như thay đổi công thức hoặc xin Biowaiver SUPAC-MR).\n"
            "Lưu ý quan trọng: công thức ngoại kiểm **bắt buộc không nằm trong danh sách `ui_tab4_sel_forms`**, được đo trên **cùng phương pháp thử hòa tan** (cùng pH, tốc độ khuấy, thiết bị) và phải đồng nhất đơn vị nồng độ/liều với bộ huấn luyện. Ngoài ra, theo hướng dẫn FDA, nếu kết quả rơi vào vùng `10–20%` (`INCONCLUSIVE`), cơ quan quản lý yêu cầu bổ sung thêm lô ngoại kiểm độc lập thay vì bỏ qua."
        ),
        "equations": r"$$|\%PE_{ext}| \le 10\% \;\text{(PASS)} \quad | \quad 10\% < |\%PE_{ext}| \le 20\% \;\text{(INCONCLUSIVE)} \quad | \quad |\%PE_{ext}| > 20\% \;\text{(FAIL)}$$",
        "diagram_type": "criteria",
        "practical_example": "Trong Mục 5.2, thử nhấn `🔄 Nạp Demo (2 Lô Ngoại Chuẩn)` để xem bảng đối chiếu 2 lô ngoại kiểm độc lập, quan sát cả đồ thị `C_obs vs C_pred` và tốc độ `R_in,pred(t)`.",
        "key_takeaways": [
            "Thẩm định ngoại bộ đánh giá từng lô độc lập (không lấy trung bình bù trừ giữa lô ngoại tốt và lô ngoại tệ).",
            "Chỉ khi |%PE| ≤ 10% cho cả Cmax và AUC ở lô ngoại mới đủ tin cậy cho ứng dụng mở rộng.",
        ],
        "quiz": {
            "question": "Khi đánh giá 1 công thức kiểm định ngoại độc lập thu được `|%PE(AUC)| = 4.5%` và `|%PE(Cmax)| = 14.2%`, kết luận theo chuẩn FDA (1997) ở Mục 5.2 là gì?",
            "options": [
                "A. PASS vì trung bình hai chỉ số bằng (4.5 + 14.2)/2 = 9.35% ≤ 10%",
                "B. INCONCLUSIVE (Chưa kết luận được) vì Cmax nằm trong khoảng 10% < |%PE| ≤ 20%",
                "C. PASS vì AUC đã đạt ≤ 10%",
                "D. Tự động mở khóa Biowaiver ngay lập tức",
            ],
            "answer_idx": 1,
            "explanation": "Trong thẩm định ngoại bộ, cả Cmax và AUC phải đều đạt ≤ 10%. Nếu chỉ một thông số rơi vào 10–20%, FDA xếp loại INCONCLUSIVE (chưa đủ kết luận).",
        },
        "references_and_next": "Tiếp theo (Nâng cao) → Bài A1: LOFOCV & Bẫy Ngoại suy.",
    },
    {
        "id": "SL5_A1",
        "level": "3. Nâng cao (Advanced)",
        "title": "Bài A1: Thẩm định Chéo Bỏ-Một-Công-Thức (LOFOCV) & Ranh giới In-Sample vs Out-of-Sample",
        "objectives": [
            "Phân biệt được phép nội suy (bỏ công thức ở giữa) với phép ngoại suy biên (bỏ công thức Chậm hoặc Nhanh) khi thực hiện LOFOCV trên bộ 3 công thức.",
            "Đánh giá được điều kiện cỡ mẫu công thức (N ≥ 4 so với N = 3) để phương pháp LOFOCV phản ánh trung thực năng lực dự đoán ngoài mẫu.",
            "Thực hiện được quy trình mô phỏng kiểm định ngoài mẫu cho bộ ≥ 4 công thức bằng cách tách công thức trung gian khỏi `ui_tab4_sel_forms` ở Phân hệ 4 và kiểm định tại Mục 5.2.",
        ],
        "prerequisites": ["Bài I3."],
        "theory": (
            "Khi nhà nghiên cứu không có sẵn lô độc lập thứ 4 để làm External Validation, câu hỏi thường đặt ra là liệu có thể dùng **LOFOCV** (*Leave-One-Formulation-Out Cross-Validation*) bằng cách lần lượt bỏ 1 công thức ra khỏi 3 công thức (Slow, Med, Fast)?\n"
            "Về mặt toán học, LOFOCV trên bộ đúng 3 công thức có một giới hạn nghiêm trọng:\n"
            "- Vòng bỏ **Medium**: huấn luyện trên `{Slow, Fast}` để dự đoán Medium → đây thực sự là **nội suy hợp lệ**.\n"
            "- Vòng bỏ **Slow** hoặc **Fast**: huấn luyện trên `{Medium, Fast}` hoặc `{Slow, Medium}` → lúc này phần mềm chỉ còn 2 đường cong nằm cùng một phía và phải **ngoại suy biên** sang công thức bị bỏ, dẫn đến sai số khuếch đại giả tạo, đặc biệt nếu dùng phương trình phi tuyến.\n"
            "Vì vậy trong thiết kế hiện tại của ứng dụng, **Mục 5.1** giữ nguyên thẩm định nội bộ chuẩn FDA và **Mục 5.2** cho phép tách bất kỳ công thức nào ra làm **External Validation thực thụ** (hỗ trợ cả quy mô $N \\ge 4$)."
        ),
        "equations": r"$$\text{Khi } N_{\text{cal}} = 3: \quad \text{Leave-Medium-Out} \implies \text{Nội suy} \quad | \quad \text{Leave-Slow/Fast-Out} \implies \text{Ngoại suy biên}$$",
        "diagram_type": "lofocv",
        "practical_example": "Nếu bạn có 4 công thức (Rất Chậm, Chậm, Trung bình, Nhanh), bạn có thể mô phỏng thủ công vòng nội suy bằng cách vào Tab 4 bỏ chọn công thức 'Trung bình' trong `ui_tab4_sel_forms`, rồi nhập công thức 'Trung bình' đó sang Mục 5.2 của Tab 5 để kiểm chứng %PE ngoài mẫu!",
        "key_takeaways": [
            "LOFOCV phát huy sức mạnh rõ rệt khi bộ phát triển có ≥ 4 công thức.",
            "Việc tách công thức ngoại kiểm ở Tab 4 sang Mục 5.2 luôn phản ánh trung thực độ bền mô hình hơn Internal %PE thuần túy.",
        ],
        "quiz": {
            "question": "Tại sao LOFOCV thường cho sai số dự đoán lớn khi thực hiện trên một mô hình IVIVC Level A phi tuyến chỉ gồm 3 công thức (Slow, Medium, Fast)?",
            "options": [
                "A. Vì 2 trong 3 vòng lặp (bỏ Slow hoặc bỏ Fast) bắt mô hình chỉ có 2 công thức phải ngoại suy ra ngoài miền hiệu chuẩn",
                "B. Vì phép tích chập không chạy được khi chỉ có 2 công thức",
                "C. Vì bảng bước step_df bị xóa",
                "D. Vì LLOQ tự động tăng gấp đôi",
            ],
            "answer_idx": 0,
            "explanation": "Chỉ vòng lặp bỏ công thức ở giữa (Medium) mới là nội suy; hai vòng biên trở thành ngoại suy trên chỉ 2 đường cong, khiến mô hình phi tuyến dễ lệch mạnh ở biên.",
        },
        "references_and_next": "Tiếp theo → Bài A2: Truy nguyên Lỗi & Bảo toàn Chuyển tiếp sang Tab 6–7.",
    },
    {
        "id": "SL5_A2",
        "level": "3. Nâng cao (Advanced)",
        "title": "Bài A2: Truy nguyên Lỗi Hệ thống từ Phân hệ 1–4 & Tác động tới Phân hệ 6–7",
        "objectives": [
            "Phân tích được cơ chế lan truyền sai số hệ thống từ kết quả thẩm định KHÔNG ĐẠT ở Phân hệ 5 sang đánh giá Safe Space tại Phân hệ 6.3 (cờ `validated = False`) và mô phỏng GMR, P(BE) tại Phân hệ 7.",
            "Xây dựng được quy trình truy nguyên lỗi theo chiều ngược từ Phân hệ 4 (Levy, Level A) đến Phân hệ 2 (Giải chập, LLOQ) và Phân hệ 1 (số ngăn UIR, liều IV) khi mô hình không đạt %PE.",
            "Kiểm chứng được trạng thái ĐẠT chuẩn thẩm định nội bộ và ngoại bộ tại Phân hệ 5 như chốt chặn chất lượng bắt buộc trước khi chuyển sang Phân hệ 6 và Phân hệ 7.",
        ],
        "prerequisites": ["Bài A1."],
        "theory": (
            "Một quy tắc vàng trong mô hình hóa IVIVC là **không có phép tích chập nào ở Phân hệ 5 sửa được lỗi sinh học hay lỗi khớp mô hình từ Phân hệ 1–4**:\n"
            "- Nếu `validation_internal_stage['overall_pass'] == False`, mọi dự đoán nồng độ $C_{pred}(t)$ ở Phân hệ 6.1/6.2 đều mang theo đúng độ chệch `%PE` đó, đồng thời Tab 6.3 khóa chứng nhận Safe Space (`validated = False`).\n"
            "- Tương tự, **Phân hệ 7 (Virtual BE)** dùng nguyên vẹn `locked_ivivc_model` và `locked_uir_model`: nếu mô hình Level A có sai số dự đoán hệ thống +15% trên $C_{max}$ đối với lô hơi nhanh hơn, kết quả Tỷ lệ Trung bình Hình học $GMR$ và xác suất $P(\\text{BE})$ ảo cũng sẽ bị thiên lệch theo!"
        ),
        "equations": r"$$\text{Độ tin cậy Tab 6 \& 7} \propto \text{Đạt chuẩn } |\%PE|_{Cmax, AUC} \le 10\% \text{ tại Phân hệ 5}$$",
        "diagram_type": "cmax_auc",
        "practical_example": "Trước khi bước sang Phân hệ 6 (thiết lập Safe Space) hoặc Phân hệ 7 (chạy 50–100 thử nghiệm VBE), luôn đảm bảo thẻ `Kết luận Thẩm định Nội (FDA)` ở Mục 5.1 hiển thị **ĐẠT (PASS)** và lô ngoại (nếu có) ở Mục 5.2 đạt **≤ 10%**.",
        "key_takeaways": [
            "Thẩm định ở Phân hệ 5 là 'chốt chặn chất lượng' bắt buộc trước khi dự đoán và mô phỏng BE.",
            "Rà soát sai số ngược từ Tab 4 (Levy, Level A) → Tab 2 (Giải chập, LLOQ) → Tab 1 (Số ngăn UIR, Liều IV).",
        ],
        "quiz": {
            "question": "Nếu Thẩm định Nội ở Phân hệ 5 đang `KHÔNG ĐẠT (FAIL)` vì Mean %PE(Cmax) = 16%, điều gì xảy ra nếu người dùng vẫn tiếp tục chạy Không gian An toàn (Tab 6.3) hoặc VBE (Tab 7)?",
            "options": [
                "A. Tab 6.3 và Tab 7 tự động chỉnh lại tham số Level A cho đúng",
                "B. Tab 6.3 không thể chứng nhận Safe Space hợp lệ (`validated = False`) và các dự đoán GMR/Cmax ở Tab 6–7 mang theo sai số hệ thống của mô hình chưa đạt thẩm định",
                "C. Toàn bộ số liệu Tab 1 bị xóa",
                "D. VBE tự động đổi từ TOST sang RSABE",
            ],
            "answer_idx": 1,
            "explanation": "Tab 6.3 kiểm tra `validated` từ kết quả Tab 5 để gác cổng pháp quy, còn Tab 7 dùng nguyên xi mô hình đã khóa nên sai số dự đoán chưa được khắc phục sẽ lan truyền vào VBE.",
        },
        "references_and_next": "Hoàn thành Phân hệ 5 → Sẵn sàng chuyển sang Phân hệ 6 (Dự đoán PK & Safe Space)!",
    },
]


# ==============================================================================
# 5. HỆ THỐNG 16 CÂU HỎI GỢI Ý & TỰ KIỂM TRA (4 NHÓM × 3 CẤP ĐỘ)
# ==============================================================================

TAB5_GUIDING_QUESTIONS: List[Dict[str, Any]] = [
    # 7.1 Hiểu khái niệm
    {
        "id": "GQ5_C1",
        "type": "7.1. Câu hỏi hiểu khái niệm",
        "level": "Cơ bản",
        "question": "Tại sao gọi bước tính ở Phân hệ 5 là 'Tích chập (Convolution)' trong khi Phân hệ 2 là 'Giải chập (Deconvolution)'?",
        "hint": "Xem xét chiều đi của mũi tên giữa Hồ sơ hấp thu/hòa tan và Nồng độ huyết tương.",
        "explanation": "Phân hệ 2 đi ngược từ C_obs(t) đo được để giải tìm %F_abs(t) (Giải chập). Phân hệ 5 đi xuôi từ %F_diss(t) qua Level A thành R_in(t), rồi tích chập với UIR(t) để dự đoán C_pred(t).",
    },
    {
        "id": "GQ5_C2",
        "type": "7.1. Câu hỏi hiểu khái niệm",
        "level": "Cơ bản",
        "question": "Khác biệt cơ bản về mục tiêu khoa học giữa Thẩm định Nội bộ (5.1) và Thẩm định Ngoại bộ (5.2) là gì?",
        "hint": "Nghĩ đến khái niệm dữ liệu huấn luyện (in-sample) vs dữ liệu mới hoàn toàn (out-of-sample).",
        "explanation": "Thẩm định Nội kiểm chứng khả năng mô hình tái tạo lại chính các công thức đã dựng nó (Slow, Med, Fast); Thẩm định Ngoại kiểm chứng năng lực dự đoán tổng quát trên công thức/lô độc lập mô hình chưa từng nhìn thấy.",
    },
    {
        "id": "GQ5_C3",
        "type": "7.1. Câu hỏi hiểu khái niệm",
        "level": "Cơ bản",
        "question": "Giá trị `Bias (MPE)` mang dấu âm (-6.5%) trên một công thức có nghĩa mô hình đang dự đoán CAO hơn hay THẤP hơn thực tế?",
        "hint": "Xem mẫu số và tử số trong công thức %PE = (Obs - Pred) / Obs × 100%.",
        "explanation": "Vì %PE = (Obs - Pred) / Obs × 100%, dấu âm có nghĩa Pred > Obs — tức mô hình đang DỰ ĐOÁN CAO HƠN nồng độ/AUC thực nghiệm quan sát được.",
    },
    {
        "id": "GQ5_C4",
        "type": "7.1. Câu hỏi hiểu khái niệm",
        "level": "Trung cấp",
        "question": "Vì sao trong công thức tính `%PE`, cơ quan quản lý chọn `Observed` làm mẫu số thay vì `Predicted`?",
        "hint": "Cái nào là dữ liệu gốc thực nghiệm lâm sàng làm chuẩn đối chiếu?",
        "explanation": "Dữ liệu lâm sàng đo được trên người (`Observed`) là chuẩn thực tế (ground truth) duy nhất, không thay đổi theo lựa chọn mô hình; dùng Observed làm mẫu số giúp so sánh công bằng % sai số giữa nhiều mô hình khác nhau.",
    },
    # 7.2 Hiểu phương pháp
    {
        "id": "GQ5_M1",
        "type": "7.2. Câu hỏi hiểu phương pháp",
        "level": "Cơ bản",
        "question": "Tại sao hướng dẫn FDA lại đặt ngưỡng chặt chẽ hơn cho trung bình nhiều công thức (≤ 10%) so với một công thức đơn lẻ (≤ 15%) ở Thẩm định Nội bộ?",
        "hint": "Nhiễu ngẫu nhiên sinh học ở từng lô/công thức so với độ chệch hệ thống toàn mô hình.",
        "explanation": "Một công thức đơn lẻ có thể chịu sai số lấy mẫu ngẫu nhiên (cho phép biên độ tới 15%), nhưng bình quân trên toàn bộ ≥ 3 công thức phải hội tụ chặt chẽ hơn (≤ 10%) để chứng minh mô hình không bị sai lệch cấu trúc.",
    },
    {
        "id": "GQ5_M2",
        "type": "7.2. Câu hỏi hiểu phương pháp",
        "level": "Trung cấp",
        "question": "Ý nghĩa dược động học và mô hình hóa của việc neo điểm bắt đầu hấp thu %F_abs(0) = 0 trước khi tính tốc độ nhập R_in(t) và tích chập là gì?",
        "hint": "Liên hệ với hệ số chặn khác 0 của phương trình Level A.",
        "explanation": "Nếu giữ nguyên tung độ gốc dương β0 > 0 (như +5%) của phương trình Level A tại t = 0, phép tích chập xem như 5% liều đi thẳng vào máu ngay lập tức (như tiêm IV Bolus phụ), làm sai đỉnh Cmax. Việc neo gốc 0 và tích phân từng đoạn theo Δt loại bỏ xung giả này và bảo toàn đúng tổng lượng thuốc hấp thu từ quá trình hòa tan.",
    },
    {
        "id": "GQ5_M3",
        "type": "7.2. Câu hỏi hiểu phương pháp",
        "level": "Trung cấp",
        "question": "Điều gì xảy ra nếu đưa dữ liệu hòa tan của lô kiểm định ngoại từ một môi trường thử pH khác với môi trường ở Phân hệ 3 vào Mục 5.2?",
        "hint": "Tính nhất quán thang đo giữa %F_diss ở Tab 3–4 và Tab 5.",
        "explanation": "Hàm Levy và phương trình Level A ở Tab 4 được hiệu chuẩn gắn chặt với phương pháp thử hòa tan ở Tab 3. Nếu thay đổi pH/rpm làm thay đổi tốc độ tan ống nghiệm nhưng giữ nguyên hàm Levy cũ, kết quả `C_pred` sẽ sai lệch hoàn toàn và làm `%PE` mất giá trị đánh giá.",
    },
    {
        "id": "GQ5_M4",
        "type": "7.2. Câu hỏi hiểu phương pháp",
        "level": "Trung cấp",
        "question": "Khi nào buộc phải thực hiện Thẩm định Ngoại bộ (5.2) dù đã hoàn tất Thẩm định Nội bộ (5.1)?",
        "hint": "Nhớ lại điều kiện vùng 10–20% hoặc ứng dụng mở rộng phạm vi công thức.",
        "explanation": "Theo FDA (1997), Thẩm định Ngoại bộ là bắt buộc khi: (1) Sai số Nội bộ nằm trong vùng 10% < |%PE| ≤ 20%, (2) Thuốc có khoảng trị liệu hẹp (NTI), hoặc (3) Xin áp dụng mô hình cho công thức có thay đổi lớn về quy trình/tá dược ngoài bộ huấn luyện ban đầu.",
    },
    # 7.3 Diễn giải kết quả
    {
        "id": "GQ5_R1",
        "type": "7.3. Câu hỏi diễn giải kết quả",
        "level": "Cơ bản",
        "question": "Trên biểu đồ `C_obs vs C_pred`, nếu đường dự đoán `C_pred(t)` bám sát đỉnh và đuôi nhưng hơi thấp hơn khoảng 12% trên tất cả các công thức (cùng dấu `+`), nên nghi ngờ lỗi ở bước nào?",
        "hint": "Lỗi xuất hiện đồng loạt theo tỷ lệ trên mọi công thức thường không phải lỗi từng viên hòa tan.",
        "explanation": "Sai số dịch chuyển đồng loạt cùng tỷ lệ thường bắt nguồn từ tham số dùng chung: `Dose`, thông số `Vc` / `CL` của hàm UIR từ Phân hệ 1, hoặc sinh khả dụng tương đối trung bình `mean_F_bioavail`.",
    },
    {
        "id": "GQ5_R2",
        "type": "7.3. Câu hỏi diễn giải kết quả",
        "level": "Trung cấp",
        "question": "Làm sao diễn giải khi một mô hình đạt `Mean %PE(AUC) = 3.2%` nhưng lại thất bại ở `Mean %PE(Cmax) = 14.8%`?",
        "hint": "AUC đo tổng lượng, Cmax đo cực đại của tốc độ hấp thu R_in.",
        "explanation": "Tổng lượng thuốc vào máu đã chính xác (3.2%), nhưng hình dạng tốc độ hấp thu theo thời gian (`R_in,pred`) chưa khớp với thực tế pha tăng tốc ban đầu (quá nhanh hoặc quá chậm quanh vùng Tmax). Cần rà lại tham số Levy (a, b), dạng Level A phi tuyến pha đầu hoặc độ mịn λ của Volterra ở Tab 2.",
    },
    {
        "id": "GQ5_R3",
        "type": "7.3. Câu hỏi diễn giải kết quả",
        "level": "Trung cấp",
        "question": "Nếu Thẩm định Ngoại tại Mục 5.2 thu được `|%PE(Cmax)| = 13.5%` và hệ thống báo `INCONCLUSIVE`, có được phép công bố mô hình đạt chuẩn xin Biowaiver không?",
        "hint": "Đọc kỹ quy định vùng 10–20% của FDA 1997.",
        "explanation": "Không được phép. Vùng 10% < |%PE| ≤ 20% được FDA phân loại là chưa kết luận được (inconclusive); muốn đạt chuẩn pháp quy cần có thêm bằng chứng từ lô ngoại kiểm bổ sung hoặc tinh chỉnh lại phương pháp hòa tan phân biệt hơn.",
    },
    {
        "id": "GQ5_R4",
        "type": "7.3. Câu hỏi diễn giải kết quả",
        "level": "Nâng cao",
        "question": "Khi xem cảnh báo `'Giá trị hòa tan quy đổi tại t=0 lớn hơn 1%'`, bạn cần kiểm tra lại thông số nào ở Phân hệ 4?",
        "hint": "Hệ số gốc `a` của hàm Levy tuyến tính (t_vivo = a + b·t_vitro).",
        "explanation": "Cần kiểm tra lại tung độ gốc `a` của Đồ thị Levy. Nếu `a < 0` (ví dụ `a = -0.8 h`) thì tại `t_vivo = 0`, công thức nghịch đảo trả về `t_vitro*(0) = (0 - (-0.8))/b > 0`, dẫn đến lượng hòa tan quy đổi ngay tại `t=0` đã > 1%. Có thể chuyển sang hàm Levy Lũy thừa (`t_vivo = α·t_vitro^β`, luôn qua gốc 0) hoặc kiểm tra thời gian trễ ở Phân hệ 2–3.",
    },
    # 7.4 Câu hỏi nâng cao
    {
        "id": "GQ5_A1",
        "type": "7.4. Câu hỏi nâng cao",
        "level": "Nâng cao",
        "question": "Vì sao trong một số trường hợp R² của Level A ở Phân hệ 4 đạt > 0.98 rất đẹp, nhưng sang Phân hệ 5 tính `%PE(Cmax)` vẫn vượt 15%?",
        "hint": "R² phản ánh mức tích lũy %F_abs, còn Cmax lại nhạy với đạo hàm R_in(t) và khuếch đại qua hằng số thải trừ UIR.",
        "explanation": "Thứ nhất, chỉ một sai lệch nhỏ 3–4% về độ dốc của `%F_abs` ở vùng tăng tốc mạnh có thể tương ứng sai lệch 20–30% về đạo hàm tức thời `dF_abs/dt` tạo ra đỉnh Cmax. Thứ hai, nếu hệ số `k10` (thải trừ nhanh) lớn, Cmax càng nhạy với bất kỳ sai sót tốc độ hấp thu đầu nào. Thứ ba, có thể đường cong Level A bị làm mịn quá mức từ Phân hệ 2.",
    },
    {
        "id": "GQ5_A2",
        "type": "7.4. Câu hỏi nâng cao",
        "level": "Nâng cao",
        "question": "Giải thích sự khác biệt giữa LOFOCV (Leave-One-Formulation-Out) và External Validation thực thụ khi đánh giá khả năng tổng quát hóa mô hình IVIVC.",
        "hint": "Số lượng công thức dùng huấn luyện và vị trí tương đối trong dải giải phóng.",
        "explanation": "External Validation thực thụ dùng dữ liệu hoàn toàn độc lập không bao giờ đụng tới khi chọn mô hình/tham số (giữ tập Calibration nguyên vẹn). LOFOCV là tái sử dụng chính tập Calibration theo vòng lặp N-1; khi chỉ có 3 công thức, bỏ công thức biên Slow/Fast ép mô hình phải ngoại suy ra ngoài tập huấn luyện còn lại gồm 2 công thức.",
    },
    {
        "id": "GQ5_A3",
        "type": "7.4. Câu hỏi nâng cao",
        "level": "Nâng cao",
        "question": "Độ nhạy của kết quả `%PE(Cmax)` đối với bước lưới tích phân `dt = 0.01 h` và khoảng lấy mẫu huyết tương thực nghiệm `t_obs` khác nhau như thế nào?",
        "hint": "Cmax,pred tính trên lưới mịn 0.01 h, còn Cmax,obs lấy từ các điểm rút máu rời rạc.",
        "explanation": "Lưới mịn 0.01 h (0.6 phút / 36 giây) giúp sai số rời rạc hóa tích chập gần như bằng 0. Tuy nhiên, `Cmax,obs` thực tế chỉ là giá trị lớn nhất trong các mốc lấy máu thưa (ví dụ 0.5, 1, 2, 4 h); nếu đỉnh thật nằm giữa 2h và 4h không có điểm lấy mẫu, `Cmax,obs` thực nghiệm có thể bị đánh giá thấp hơn đỉnh liên tục khiến `%PE` xuất hiện độ lệch có hệ thống.",
    },
    {
        "id": "GQ5_A4",
        "type": "7.4. Câu hỏi nâng cao",
        "level": "Nâng cao",
        "question": "Làm thế nào để đánh giá độ bền vững của kết luận Thẩm định Ngoại bộ khi kết quả `|%PE|` trên Lô Ngoại 1 rất sát ngưỡng (ví dụ 9.6%)?",
        "hint": "Kiểm tra ảnh hưởng của LLOQ, độ biến thiên hòa tan thực nghiệm và xem xét thêm một lô ngoại độc lập thứ hai.",
        "explanation": "Khi `|%PE|` mấp mé 9.6%, chỉ một thay đổi nhỏ trong bước lọc LLOQ, cách khớp đường cong hòa tan (Tab 3) hoặc lựa chọn nguồn giải chập (Tab 2) có thể đẩy sai số vượt ngưỡng 10%. Cần kiểm tra độ ổn định qua phép thử độ nhạy nguồn giải chập/mô hình hòa tan và bổ sung Lô Ngoại 2 để kiểm chứng nhất quán.",
    },
]


# ==============================================================================
# 6. HƯỚNG DẪN DIỄN GIẢI KẾT QUẢ & NHẬN DIỆN GIỚI HẠN (TAB5_RESULT_METRICS_GUIDE)
# ==============================================================================

TAB5_RESULT_METRICS_GUIDE: List[Dict[str, str]] = [
    {
        "metric": "Mean |%PE| (Cmax & AUC) & Overall Mean %PE (Mục 5.1)",
        "q1_meaning": "Trung bình sai số dự đoán phần trăm tuyệt đối giữa Cmax/AUC quan sát và tích chập trên tập công thức huấn luyện.",
        "q2_good_bad": "ĐẠT chuẩn FDA khi đồng thời Mean |%PE| ≤ 10% cho cả Cmax, AUC và Overall Mean.",
        "q3_conclusion": "Mô hình tái tạo nhất quán nồng độ đỉnh và tổng phơi nhiễm trên các tốc độ giải phóng đã khảo sát.",
        "q4_NOT_conclude": "Không khẳng định được mô hình sẽ đúng nếu đem áp dụng cho dạng bào chế hoàn toàn khác hoặc vùng ngoài dải hiệu chuẩn.",
        "q5_influence_factors": "Chất lượng UIR (Tab 1), nguồn giải chập (Tab 2), đồng bộ Levy và dạng phương trình Level A (Tab 4).",
        "q6_cross_check": "Xem đồng thời thẻ `Max %PE Cá biệt` và `Bias (MPE)` để chắc chắn không có công thức biên vượt 15%.",
    },
    {
        "metric": "Max %PE Cá biệt (Maximum Individual |%PE|)",
        "q1_meaning": "Công thức đơn lẻ có sai số dự đoán lớn nhất trong tập nội bộ.",
        "q2_good_bad": "ĐẠT khi ≤ 15.0% cho mọi công thức; > 15.0% làm toàn bộ Thẩm định Nội chuyển thành FAIL.",
        "q3_conclusion": "Xác nhận mô hình không bỏ rơi riêng bất kỳ công thức biên Chậm hay Nhanh nào.",
        "q4_NOT_conclude": "Không được bỏ qua một công thức > 15% chỉ vì trung bình chung ≤ 10%.",
        "q5_influence_factors": "Hiện tượng cửa sổ hấp thu ở công thức Slow hoặc bão hòa hấp thu ở công thức Fast.",
        "q6_cross_check": "Kiểm tra bảng chi tiết Mục 5.1 xem công thức nào đạt Max và sai khác tại Cmax hay AUC.",
    },
    {
        "metric": "Bias Có dấu (Signed Mean %PE / MPE)",
        "q1_meaning": "Hướng lệch trung bình có dấu (+ là Obs > Pred tức dự đoán thấp; - là Pred > Obs tức dự đoán cao).",
        "q2_good_bad": "Lý tưởng nằm gần 0% (trong khoảng ±5%); |Bias| lớn đồng nghĩa sai số hệ thống một chiều.",
        "q3_conclusion": "Giúp chẩn đoán mô hình đang dự đoán hụt hay vọt so với thực nghiệm.",
        "q4_NOT_conclude": "Bias = 0% KHÔNG chứng minh được mô hình chính xác nếu các công thức lệch ngược dấu nặng (+18% và -18%).",
        "q5_influence_factors": "Sai lệch `mean_F_bioavail`, thông số thanh thải CL/Vc của UIR hoặc lỗi nhập liều dùng.",
        "q6_cross_check": "Luôn đọc song hành `Bias (MPE)` cùng `Mean |%PE|` tuyệt đối.",
    },
    {
        "metric": "Sai số Thẩm định Ngoại bộ (`status_code` Mục 5.2)",
        "q1_meaning": "Đo trực tiếp `|%PE|` cho Cmax và AUC trên công thức/lô độc lập hoàn toàn với bước hồi quy Tab 4.",
        "q2_good_bad": "PASS (≤ 10%); INCONCLUSIVE (10% < |%PE| ≤ 20%); FAIL (> 20%).",
        "q3_conclusion": "Chứng cứ mạnh nhất về khả năng ngoại suy/tổng quát hóa cho phát triển công thức mới và hồ sơ pháp quy.",
        "q4_NOT_conclude": "Nếu chỉ một chỉ tiêu (ví dụ Cmax) là 13% (Inconclusive), không được tự ý bỏ qua để kết luận PASS.",
        "q5_influence_factors": "Độ phủ của `calibration_range`, tính đồng nhất phương pháp hòa tan của lô ngoại, độ chính xác mẫu máu người.",
        "q6_cross_check": "Kiểm tra đồ thị `R_in,pred(t)` và bảng Hộp trắng `step_df` của lô ngoại đó.",
    },
    {
        "metric": "Biểu đồ Tốc độ Hấp thu `R_in,pred(t)` & Hộp trắng `step_df`",
        "q1_meaning": "Hiển thị tốc độ đi vào máu dự đoán (mg/h) và giá trị từng bước biến đổi Levy → Level A → Tích chập.",
        "q2_good_bad": "Đường `R_in,pred(t)` dương, trơn hợp lý với đỉnh nằm đúng vùng hấp thu chính và `initial_diss_pct ≤ 1%`.",
        "q3_conclusion": "Xác minh tính hợp lý sinh lý học và bảo toàn khối lượng tích phân trước khi đưa sang Tab 6–7.",
        "q4_NOT_conclude": "R_in trơn đẹp chưa bảo đảm %PE đạt nếu tổng diện tích hoặc thời gian đỉnh lệch pha so với C_obs.",
        "q5_influence_factors": "Hàm hồi quy hòa tan Tab 3 (Weibull/Hill), độ dốc Level A và hàm Levy ngược.",
        "q6_cross_check": "Kiểm tra cảnh báo `initial_dissolution_pct > 1%` đầu giao diện Tab 5.",
    },
]


# ==============================================================================
# 7. TÀI LIỆU THAM KHẢO KHOA HỌC & PHÁP QUY (TAB5_REFERENCES_LIST)
# ==============================================================================

TAB5_REFERENCES_LIST: List[Dict[str, str]] = [
    {
        "code": "FDA 1997 (Sec. IV — Validation)",
        "citation": "US FDA (1997). Guidance for Industry: Extended Release Oral Dosage Forms: Development, Evaluation, and Application of In Vitro/In Vivo Correlations — Section IV (Evaluation of Predictability).",
        "relevance": "Quy định chuẩn mực các ngưỡng %PE cho Thẩm định Nội bộ (Mean ≤ 10%, Indiv ≤ 15%) và Thẩm định Ngoại bộ (≤ 10% PASS, 10–20% Inconclusive, > 20% FAIL).",
    },
    {
        "code": "EMA 2014 (MR PK Sec. 6)",
        "citation": "EMA (2014). Guideline on the Pharmacokinetic and Clinical Evaluation of Modified Release Dosage Forms (EMA/CPMP/EWP/280/96 Corr1).",
        "relevance": "Hướng dẫn Châu Âu về phương pháp tích chập dự đoán nồng độ huyết tương, kiểm chứng nội/ngoại bộ và đánh giá sai số dự đoán.",
    },
    {
        "code": "FDA SUPAC-MR 1997",
        "citation": "US FDA (1997). SUPAC-MR: Modified Release Solid Oral Dosage Forms — Scale-Up and Postapproval Changes: Chemistry, Manufacturing, and Controls, In Vitro Dissolution Testing, and In Vivo Bioequivalence Documentation.",
        "relevance": "Điều kiện áp dụng một mô hình IVIVC đã thẩm định để xin miễn thử BE sau thay đổi sau cấp phép.",
    },
    {
        "code": "Cutler 1978 / Gillespie 1997",
        "citation": "Gillespie W.R. (1997). Convolution-based approaches for in vivo–in vitro correlation modeling. Adv. Exp. Med. Biol., 423, 53–65.",
        "relevance": "Cơ sở toán học tích chập rời rạc thể tích hữu hạn kết hợp hàm đáp ứng xung đa mũ UIR trong dự đoán nồng độ huyết tương.",
    },
    {
        "code": "O'Hara et al. 2001",
        "citation": "O'Hara T., Hayes S., Davis J., Devane J., Smart T., Dunne A. (2001). In vivo–in vitro correlation (IVIVC) modeling incorporating a convolution step. J. Pharmacokinet. Pharmacodyn., 28(3), 277–298.",
        "relevance": "Phân tích mối liên hệ sai số lan truyền từ giải chập sang tích chập và thẩm định dự đoán Cmax, AUC.",
    },
    {
        "code": "Cardot & Davit 2012",
        "citation": "Cardot J.M., Davit B.M. (2012). In vitro–in vivo correlations: tricks and traps. AAPS J., 14(3), 491–499.",
        "relevance": "Tổng hợp các cạm bẫy kinh điển khiến R² cao nhưng %PE(Cmax) thất bại (chênh lệch t=0, chọn sai số ngăn UIR, cửa sổ hấp thu).",
    },
    {
        "code": "Gibaldi & Perrier 1982",
        "citation": "Gibaldi M., Perrier D. (1982). Pharmacokinetics (2nd ed.). Marcel Dekker, New York.",
        "relevance": "Chuẩn mực tích phân hình thang tuyến tính và phân tích NCA đối chiếu thông số Cmax, AUC0-t.",
    },
    {
        "code": "Dunne et al. 1997",
        "citation": "Dunne A., O'Hara T., Devane J. (1997). Level A in vitro–in vivo correlation: nonlinear models and statistical methodology. J. Pharm. Sci., 86(11), 1245–1249.",
        "relevance": "Đánh giá năng lực dự đoán ngoài mẫu giữa mô hình tuyến tính và phi tuyến khi thẩm định IVIVC.",
    },
    {
        "code": "ICH M13A",
        "citation": "ICH (2024). M13A: Bioequivalence for Immediate-Release Solid Oral Dosage Forms.",
        "relevance": "Tham chiếu nền tảng xử lý dữ liệu PK thực nghiệm (LLOQ, Cmax, AUC0-t) đối chiếu trong các nghiên cứu BE và IVIVC.",
    },
]


# ==============================================================================
# 8. HÀM RENDER NỘI DUNG, QUIZ & TÌM KIẾM TẬP TRUNG
# ==============================================================================

def _render_tab5_quiz_block(sl_item: Dict[str, Any]) -> None:
    q = sl_item["quiz"]
    q_key = f"t5_sl_radio_{sl_item['id']}"
    a_key = f"t5_sl_chk_{sl_item['id']}"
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


def _render_tab5_guiding_question(q_item: Dict[str, Any], idx: int) -> None:
    with st.container(border=True):
        st.markdown(f"**[{q_item['level']}] {format_help_markdown(q_item['question'])}**")
        if st.checkbox("💡 Xem gợi ý & giải đáp", key=f"t5_gq_chk_{q_item['id']}_{idx}"):
            st.info(
                f"**Gợi ý tư duy:** {format_help_markdown(q_item['hint'])}\n\n"
                f"**Giải thích khoa học:** {format_help_markdown(q_item['explanation'])}"
            )


def get_tab5_full_search_corpus() -> str:
    """Trả về toàn bộ văn bản Phân hệ 5 phục vụ tìm kiếm toàn cục trong Help Pane."""
    chunks: List[str] = [
        "Phân hệ 5 Thẩm định Nội Ngoại Internal External Validation Convolution",
        "%PE Mean PE MAPE Bias MPE FDA 1997 10% 15% 20% Inconclusive",
        "zero_origin_finite_volume_v1 R_in LOFOCV White-Box step_df initial_dissolution_pct",
    ]
    for p in TAB5_INPUT_PARAMETERS_HELP.values():
        chunks.append(f"{p['name_vi']} {p['name_en']} {p['state_key']} {p['definition']} {p['scientific_meaning']}")
    for m in TAB5_SCIENTIFIC_METHODS:
        chunks.append(f"{m['title']} {m['overview']} {m['theory']} {m['equations']} {m['usage_guide']}")
    for g in TAB5_GLOSSARY_ENTRIES:
        chunks.append(f"{g['term_vi']} {g['term_en']} {g['abbr']} {g['category']} {g['definition']} {g['role_in_tab5']}")
    for sl in TAB5_SELF_LEARNING_TOPICS:
        chunks.append(f"{sl['title']} {sl['theory']} {' '.join(sl['key_takeaways'])}")
    for gq in TAB5_GUIDING_QUESTIONS:
        chunks.append(f"{gq['question']} {gq['explanation']}")
    return "\n".join(chunks)


def render_tab5_live_diagnostics_banner() -> None:
    """Hiển thị tóm tắt trực tiếp trạng thái Thẩm định Nội và Ngoại tại Help Pane."""
    int_res = st.session_state.get("validation_internal_stage")
    ext_res = st.session_state.get("validation_external_stage")
    locked_ivivc = st.session_state.get("locked_ivivc_model")

    with st.container(border=True):
        st.markdown("📡 **Chẩn đoán Trực tiếp Phiên làm việc (Live Workspace Diagnostics — Phân hệ 5):**")
        if isinstance(locked_ivivc, dict):
            la_m = str(locked_ivivc.get("selected_level_a_model", "")).split("(")[0].strip()
            st.markdown(f"- **Mô hình Level A đang kiểm định:** `{la_m}` ($R^2 = {locked_ivivc.get('level_a_R2', 0):.4f}$)")
        if isinstance(int_res, dict) and int_res.get("by_formulation"):
            status_int = "ĐẠT (PASS)" if int_res.get("overall_pass") else "KHÔNG ĐẠT (FAIL)"
            st.markdown(
                f"- **Thẩm định Nội (5.1):** Mean $|\\text{{\\%PE}}|$ $C_{{\\max}}$ = `{int_res.get('mean_PE_Cmax', 0):.2f}%` | "
                f"$AUC$ = `{int_res.get('mean_PE_AUC', 0):.2f}%` → **`{status_int}`**"
            )
        else:
            st.markdown("- **Thẩm định Nội (5.1):** Chưa có kết quả hợp lệ.")
        if isinstance(ext_res, dict) and ext_res.get("by_formulation"):
            st.markdown(
                f"- **Thẩm định Ngoại (5.2):** Trạng thái = `{ext_res.get('status_code', 'N/A')}` "
                f"({len(ext_res.get('by_formulation', {}))} lô ngoại kiểm)."
            )
        else:
            st.caption("ℹ️ Mục 5.2 chưa nạp lô ngoại kiểm có đủ số liệu — có thể nạp demo ở tab chính để kiểm chứng.")


def render_tab5_navigation_banner() -> None:
    """Thanh tóm tắt cấu trúc chuẩn 6 mục của Trung tâm Trợ giúp Phân hệ 5."""
    target_sec = st.session_state.get("tab5_help_sub_section", "")
    st.markdown(
        """
        <div style="background:#f8fafc; border:1px solid #cbd5e1; border-radius:10px; padding:10px 14px; margin-bottom:12px;">
            <div style="font-weight:700; color:#0f172a; font-size:0.9rem; margin-bottom:4px;">
                🧭 Hệ thống Trợ giúp & Học tập Khoa học theo Ngữ cảnh — Phân hệ 5 (Thẩm định Nội & Ngoại %PE)
            </div>
            <div style="font-size:0.82rem; color:#334155; line-height:1.5;">
                <b>Mục 1:</b> SOP Thẩm định &amp; 6 Tham số Đầu vào &nbsp;|&nbsp;
                <b>Mục 2:</b> Cơ sở Tích chập Thể tích Hữu hạn &amp; 6 Sơ đồ SVG &nbsp;|&nbsp;
                <b>Mục 3:</b> Phương trình %PE &amp; Diễn giải Kết quả &nbsp;|&nbsp;
                <b>Mục 4:</b> 28 Thuật ngữ VI–EN &nbsp;|&nbsp;
                <b>Mục 5:</b> 16 Câu hỏi Gợi ý &amp; 8 Bài Tự học &nbsp;|&nbsp;
                <b>Mục 6:</b> Hướng dẫn FDA/EMA.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    if target_sec:
        st.caption(f"🎯 *Đang điều hướng tới:* `{target_sec}`")


def render_tab5_section_overview_and_sop() -> None:
    """Mục 1: Tổng quan, SOP thẩm định nội/ngoại 6 bước và 6 tham số thực tế."""
    st.markdown(
        r"""
### 1.1. Vai trò "Cổng Chất lượng" của Phân hệ 5
- **Liên thông thượng – hạ lưu:** Nhận trực tiếp `locked_ivivc_model` (Phân hệ 4) và `locked_uir_model` (Phân hệ 1), chuyển từ không gian `% hấp thu` sang không gian **nồng độ huyết tương thực nghiệm $C(t)$, $C_{\max}$, $AUC_{0-t}$** và quyết định quyền chứng nhận **Safe Space (Phân hệ 6)** cũng như độ tin cậy của **Virtual BE (Phân hệ 7)**.

### 1.2. Quy trình Thao tác Chuẩn (SOP 6 Bước)
1. **Kiểm tra mô hình đầu vào:** Đọc hộp thông tin màu xanh đầu Tab 5 xác nhận đúng phương trình Levy, Level A và hàm UIR vừa khóa.
2. **Đánh giá Mục 5.1 (Thẩm định Nội bộ):** Kiểm tra 5 thẻ KPI — đảm bảo **Mean $|\%PE| \le 10\%$** cho cả $C_{\max}$, $AUC_{0-t}$, **Overall Mean $\le 10\%$** và **Max cá biệt $\le 15\%$**.
3. **Soi Bias ($MPE$) và đồ thị $C_{\text{obs}}$ vs $C_{\text{pred}}$:** Nhận diện xem có độ lệch một chiều hay sai lệch riêng công thức Chậm/Nhanh hay không.
4. **Thực hiện Mục 5.2 (Thẩm định Ngoại bộ):** Nạp dữ liệu hòa tan, nồng độ huyết tương và liều của công thức độc lập (hoặc nhấn `🔄 Nạp Demo (2 Lô Ngoại Chuẩn)`), chọn trong `ui_tab5_multiselect_ext` rồi nhấn `🚀 Chạy Thẩm định Ngoại`.
5. **Đối chiếu 3 vùng FDA ngoại kiểm:** Kiểm tra xem tất cả lô ngoại có đạt **$|\%PE| \le 10\%$** không ($10\text{–}20\%$ là chưa kết luận; $> 20\%$ là không đạt).
6. **Kiểm toán bảng Hộp trắng (`step_df`):** Nếu cần truy nguyên sai số hoặc lập báo cáo chi tiết, mở hai expander `Hộp trắng Toán học` ở cuối Mục 5.1/5.2.
"""
    )
    st.markdown("---")
    st.markdown("### 1.3. Từ điển 6 Tham số & Dữ liệu Đầu vào Thực tế (Map Trực tiếp Mã nguồn)")
    for p in TAB5_INPUT_PARAMETERS_HELP.values():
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


def render_tab5_section_theory_and_diagrams() -> None:
    """Mục 2: Cơ sở lý thuyết 6 chủ đề phương pháp và 6 sơ đồ SVG."""
    diag_map = {
        0: get_tab5_finite_volume_convolution_svg,
        1: get_tab5_internal_vs_external_criteria_svg,
        2: get_tab5_bias_vs_mape_svg,
        3: get_tab5_cmax_vs_auc_sensitivity_svg,
        4: get_tab5_workflow_svg,
        5: get_tab5_lofocv_validation_svg,
    }
    st.markdown("### 2.1. Lưu đồ Quy trình Tổng thể Thẩm định Phân hệ 5")
    st.markdown(get_tab5_workflow_svg(), unsafe_allow_html=True)
    st.caption("Quy trình kiểm định từ khóa thượng lưu qua tích chập đến thẩm định nội/ngoại và gác cổng sang Tab 6–7.")
    st.markdown("---")
    for idx, m in enumerate(TAB5_SCIENTIFIC_METHODS):
        st.markdown(f"### {format_help_markdown(m['title'])}")
        st.markdown(format_help_markdown(m["overview"]))
        st.markdown("**Cơ sở lý thuyết & Cơ chế Thuật toán:**")
        st.markdown(format_help_markdown(m["theory"]))
        if idx in diag_map and idx != 4:
            st.markdown(diag_map[idx](), unsafe_allow_html=True)
        st.markdown("**Hướng dẫn sử dụng & Tình huống ví dụ:**")
        st.markdown(format_help_markdown(m["usage_guide"]))
        st.info(format_help_markdown(m["example"]))
        st.markdown("---")


def render_tab5_section_equations() -> None:
    """Mục 3: Toàn bộ phương trình toán học và cẩm nang diễn giải 5 nhóm kết quả."""
    st.markdown(r"### 3.1. Phương trình Tích chập & Tiêu chuẩn $\%PE$ Triển khai trong `core/convolution.py`")
    for m in TAB5_SCIENTIFIC_METHODS:
        with st.container(border=True):
            st.markdown(f"**{format_help_markdown(m['title'])}**")
            st.markdown(format_help_markdown(m["equations"]))
    st.markdown("---")
    st.markdown("### 3.2. Cẩm nang Diễn giải 5 Nhóm Chỉ số Thẩm định")
    for item in TAB5_RESULT_METRICS_GUIDE:
        with st.expander(f"📊 {format_help_markdown(item['metric'])}", expanded=False):
            st.markdown(
                f"1. **Ý nghĩa khoa học:** {format_help_markdown(item['q1_meaning'])}\n"
                f"2. **Tiêu chuẩn Tốt / Xấu:** {format_help_markdown(item['q2_good_bad'])}\n"
                f"3. **Kết luận được phép rút ra:** {format_help_markdown(item['q3_conclusion'])}\n"
                f"4. **Kết luận KHÔNG được suy diễn:** {format_help_markdown(item['q4_NOT_conclude'])}\n"
                f"5. **Yếu tố ảnh hưởng mạnh nhất:** {format_help_markdown(item['q5_influence_factors'])}\n"
                f"6. **Kiểm tra chéo khuyến nghị:** {format_help_markdown(item['q6_cross_check'])}"
            )


def render_tab5_section_glossary() -> None:
    """Mục 4: Từ điển 28 thuật ngữ song ngữ Việt–Anh của Phân hệ 5."""
    col1, col2 = st.columns([1.3, 1.0])
    with col1:
        kw = st.text_input("🔎 Lọc nhanh thuật ngữ Phân hệ 5:", key="tab5_help_glossary_search", placeholder="VD: %PE, Bias, MAPE, Convolution, LOFOCV...")
    with col2:
        cats = ["Tất cả"] + TAB5_GLOSSARY_CATEGORIES
        cur_cat = st.session_state.get("tab5_help_glossary_cat", "Tất cả")
        sel_cat = st.selectbox(
            "Nhóm chuyên môn:",
            cats,
            index=cats.index(cur_cat) if cur_cat in cats else 0,
            format_func=format_canvas_column_label,
            key="tab5_help_glossary_cat",
        )

    q = normalize_math_for_search(kw)
    filtered = [
        e for e in TAB5_GLOSSARY_ENTRIES
        if (sel_cat == "Tất cả" or e["category"] == sel_cat)
        and (not q or q in normalize_math_for_search(f"{e['term_vi']} {e['term_en']} {e['abbr']} {e['definition']} {e['role_in_tab5']}"))
    ]
    st.caption(f"Hiển thị **{len(filtered)} / {len(TAB5_GLOSSARY_ENTRIES)}** thuật ngữ chuyên ngành của Phân hệ 5.")
    for e in filtered:
        with st.expander(
            f"**{format_help_markdown(e['term_vi'])}** (*{format_help_markdown(e['term_en'])}*) — {format_help_markdown(e['abbr'])}",
            expanded=False,
        ):
            st.markdown(
                f"- **Nhóm:** {format_help_markdown(e['category'])} | **Công thức/Đơn vị:** {format_help_markdown(e['formula_unit'])}\n"
                f"- **Định nghĩa khoa học:** {format_help_markdown(e['definition'])}\n"
                f"- **Vai trò trong Phân hệ 5:** {format_help_markdown(e['role_in_tab5'])}\n"
                f"- **Ví dụ:** {format_help_markdown(e['example'])}\n"
                f"- **Liên kết:** {format_help_markdown(e['related_topics'])}"
            )


def render_tab5_section_questions_and_self_learning() -> None:
    """Mục 5: 8 Chủ đề Tự học (kèm Quiz) và 16 Câu hỏi Gợi ý."""
    st.markdown("### 5.1. Lộ trình 8 Chủ đề Tự học Có Trình tự (Cơ bản → Trung cấp → Nâng cao)")
    lvl_opts = ["Tất cả", "1. Cơ bản (Basic)", "2. Trung cấp (Intermediate)", "3. Nâng cao (Advanced)"]
    cur_lvl = st.session_state.get("tab5_help_sl_level", "Tất cả")
    sel_lvl = st.selectbox("Lọc theo Cấp độ Tự học:", lvl_opts, index=lvl_opts.index(cur_lvl) if cur_lvl in lvl_opts else 0, key="tab5_help_sl_level")

    diag_renderers = {
        "workflow": get_tab5_workflow_svg,
        "criteria": get_tab5_internal_vs_external_criteria_svg,
        "bias_mape": get_tab5_bias_vs_mape_svg,
        "fvc": get_tab5_finite_volume_convolution_svg,
        "cmax_auc": get_tab5_cmax_vs_auc_sensitivity_svg,
        "lofocv": get_tab5_lofocv_validation_svg,
    }
    target_id = st.session_state.get("tab5_help_target_item", "")

    for sl in TAB5_SELF_LEARNING_TOPICS:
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
            _render_tab5_quiz_block(sl)
            st.caption(f"📚 **Tham khảo & Bước tiếp theo:** {format_help_markdown(sl['references_and_next'])}")

    st.markdown("---")
    st.markdown("### 5.2. Hệ thống 16 Câu hỏi Gợi ý Theo Tình huống Thẩm định")
    type_opts = ["Tất cả", "7.1. Câu hỏi hiểu khái niệm", "7.2. Câu hỏi hiểu phương pháp", "7.3. Câu hỏi diễn giải kết quả", "7.4. Câu hỏi nâng cao"]
    cur_t = st.session_state.get("tab5_help_gq_type", "Tất cả")
    sel_t = st.selectbox("Lọc theo Nhóm Câu hỏi:", type_opts, index=type_opts.index(cur_t) if cur_t in type_opts else 0, key="tab5_help_gq_type")
    for idx, q_item in enumerate(TAB5_GUIDING_QUESTIONS):
        if sel_t == "Tất cả" or q_item["type"] == sel_t:
            _render_tab5_guiding_question(q_item, idx)


def render_tab5_section_references() -> None:
    """Mục 6: Tài liệu tham khảo FDA / EMA / học thuật cho Phân hệ 5."""
    st.markdown("### 6. Tài liệu Tham khảo Học thuật & Pháp quy (Phân hệ 5)")
    for ref in TAB5_REFERENCES_LIST:
        with st.container(border=True):
            st.markdown(f"**[{ref['code']}]** {format_help_markdown(ref['citation'])}")
            st.caption(f"🎯 *Ứng dụng trong Phân hệ 5:* {format_help_markdown(ref['relevance'])}")


# ==============================================================================
# 9. CÁC COMPONENT TRỢ GIÚP THEO NGỮ CẢNH NHÚNG TRỰC TIẾP TRONG TABS/TAB5
# ==============================================================================

def render_tab5_contextual_quick_bar() -> None:
    """Thanh học tập theo ngữ cảnh thu gọn đầu Phân hệ 5."""
    with st.expander(r"🎓 Trợ giúp & Học tập theo Ngữ cảnh Phân hệ 5 (Cơ chế Tích chập, Chuẩn $\%PE$ FDA & Xử lý lỗi)", expanded=False):
        qtabs = st.tabs(["🧭 Tóm tắt SOP", r"📐 Công thức $\%PE$ & Tích chập", "🗺️ Vùng Chuẩn FDA", "❓ Tự kiểm tra nhanh"])
        with qtabs[0]:
            st.markdown(
                r"""
- **Cơ chế bất biến:** Phân hệ 5 sử dụng nguyên mô hình đã khóa từ Tab 1 & Tab 4 để tích chập dự đoán nồng độ máu ($C_{\text{pred}}$).
- **3 điểm kiểm tra nhanh:** (1) Mục 5.1 đạt Mean $|\%PE| \le 10\%$ và Cá biệt $\le 15\%$; (2) Mục 5.2 lô ngoại đạt $|\%PE| \le 10\%$; (3) Xem bảng Hộp trắng nếu $C_{\max}$ bị lệch.
"""
            )
            if st.button("📖 Mở Trung tâm Trợ giúp Phân hệ 5 (Đầy đủ 6 mục)", key="ctx_btn_tab5_open_help"):
                navigate_to_tab5_help("1. Hướng dẫn Thao tác (Operational Guide & Practical SOP)")
                st.rerun()
        with qtabs[1]:
            st.markdown(
                r"""
- **Sai số dự đoán $\%PE$:** $$\%PE = \frac{\text{Observed} - \text{Predicted}}{\text{Observed}} \times 100\%$$
- **Tích chập gốc 0:** $$R_{\text{in}}[k] = \frac{\text{Dose} \cdot F_{\text{tb}}}{100} \cdot \frac{\%F_{\text{abs,pred}}[k] - \%F_{\text{abs,pred}}[k-1]}{\Delta t} \quad ; \quad C_{\text{pred}}[n] = \sum_{k=1}^n R_{\text{in}}[k]\,c_{\delta}((n-k)\Delta t)\,\Delta t$$
"""
            )
        with qtabs[2]:
            st.markdown(get_tab5_internal_vs_external_criteria_svg(), unsafe_allow_html=True)
        with qtabs[3]:
            _render_tab5_guiding_question(TAB5_GUIDING_QUESTIONS[4], 201)


def render_tab5_internal_contextual_popover() -> None:
    """Popover diễn giải Thẩm định Nội bộ 5.1 ngay cạnh tiêu đề."""
    with st.popover(r"🔬 Diễn giải $\%PE$ Nội bộ & Bias", use_container_width=False):
        st.markdown("#### 📊 Tiêu chuẩn Thẩm định Nội bộ (FDA 1997)")
        st.markdown(get_tab5_bias_vs_mape_svg(), unsafe_allow_html=True)
        st.markdown(get_tab5_cmax_vs_auc_sensitivity_svg(), unsafe_allow_html=True)
        for item in TAB5_RESULT_METRICS_GUIDE[:3]:
            st.markdown(f"**• {format_help_markdown(item['metric'])}:** {format_help_markdown(item['q2_good_bad'])}")
        if st.button("📘 Học Bài I2: Tại sao $C_{\\max}$ nhạy hơn $AUC$?", key="ctx_btn_tab5_int_sl"):
            navigate_to_tab5_help("5. Câu hỏi Gợi ý & Chủ đề Tự học (Inquiry-Based Questions & Doctoral Self-Study Topics)", "SL5_I2")
            st.rerun()


def render_tab5_external_contextual_popover() -> None:
    """Popover hướng dẫn Thẩm định Ngoại bộ 5.2 và quản lý lô ngoại."""
    with st.popover("🧪 Hướng dẫn Thẩm định Ngoại (5.2)", use_container_width=False):
        st.markdown("#### 🛡️ Quy trình Đánh giá Công thức Độc lập")
        st.markdown(get_tab5_internal_vs_external_criteria_svg(), unsafe_allow_html=True)
        for k in ("ext_selected_formulations", "ext_val_doses_dict", "df_ext_diss_dict"):
            p = TAB5_INPUT_PARAMETERS_HELP[k]
            st.markdown(f"**• {format_help_markdown(p['name_vi'])}:** {format_help_markdown(p['definition'])}")
            st.caption(f"⚠️ {format_help_markdown(p['conditions_and_warnings'])}")
        if st.button("📘 Học Bài A1: External vs LOFOCV", key="ctx_btn_tab5_ext_sl"):
            navigate_to_tab5_help("5. Câu hỏi Gợi ý & Chủ đề Tự học (Inquiry-Based Questions & Doctoral Self-Study Topics)", "SL5_A1")
            st.rerun()


def render_tab5_whitebox_contextual_guide(scope: str = "internal") -> None:
    """Hướng dẫn đối chiếu bảng chi tiết tích chập bên trong expander Hộp trắng Tab 5."""
    with st.container(border=True):
        st.markdown(f"##### 🧮 Hướng dẫn Kiểm chứng Hộp trắng Tích chập ({'Thẩm định Nội 5.1' if scope == 'internal' else 'Thẩm định Ngoại 5.2'})")
        st.markdown(
            r"""
- **Kiểm tra đồng bộ Levy ($t_{\text{vivo}} \to t_{\text{vitro}}^*$):** Xác nhận tại $t_{\text{vivo}} = 0$, giá trị $\%F_{\text{diss}}$ quy đổi không bị nhảy vọt bất thường ($> 1\%$).
- **Kiểm tra bảo toàn lượng nhập & phân biệt `%F_abs,pred` vs `A_abs,pred`:** Ở chế độ mặc định (`%F_abs` chuẩn hóa), cột `%F_abs,pred(t_vivo) (%)` tiệm cận `100%` và `A_abs,pred(t) (mg)` nhân thêm sinh khả dụng trung bình $F_{\text{tb}}$: $A_{\text{abs,pred}}(t) = \text{Dose} \times F_{\text{tb}} \times \%F_{\text{abs,pred}}(t) / 100$. Nếu Phân hệ 4 đang bật chế độ **`%F(t) (% Liều) + T_cutoff`**, cột này biểu diễn trực tiếp `%F,pred(t)` (% Liều), $A_{\text{abs,pred}}(t) = \text{Dose} \times \%F_{\text{pred}}(t)/100$ (không nhân lặp $F_{\text{tb}}$) và tốc độ hấp thu $R_{\text{in,pred}}(t) = 0$ khi $t > T_{\text{cutoff}}$.
- **Đối chiếu từng điểm $C_{\text{pred}}$ vs $C_{\text{obs}}$:** Nếu sai lệch tập trung quanh $T_{\max}$, kiểm tra lại Levy $(a, b)$ hoặc độ mịn $\lambda$ ở Phân hệ 2.
"""
        )
        wb1, wb2 = st.columns([1.5, 1.0])
        with wb1:
            st.caption(f"💡 **Gợi ý kiểm toán:** *{format_help_markdown(TAB5_GUIDING_QUESTIONS[12]['question'])}*")
        with wb2:
            if st.button("🎓 Mở Bài I1 (Tích chập Gốc 0)", key=f"ctx_btn_tab5_wb_{scope}"):
                navigate_to_tab5_help("5. Câu hỏi Gợi ý & Chủ đề Tự học (Inquiry-Based Questions & Doctoral Self-Study Topics)", "SL5_I1")
                st.rerun()
