# -*- coding: utf-8 -*-
r"""
Trung tâm Trợ giúp & Học tập Khoa học theo Ngữ cảnh – Phân hệ 3 (Context-Aware Scientific Help & Learning Center).
Nguồn dữ liệu tập trung duy nhất (Single Source of Truth) phục vụ đồng thời:
1. Hệ thống Trợ giúp Tập trung (Centralized Help Pane: Mục A -> H và 6 mục chuẩn).
2. Hệ thống Trợ giúp & Học tập theo Ngữ cảnh (Contextual Help & In-Flow Learning) ngay tại giao diện Phân hệ 3.

Nội dung được chuẩn hóa nghiêm ngặt theo mã nguồn thực tế của ứng dụng:
- tabs/tab3_dissolution.py (render_tab3, ensure_tab3_fitted, DISS_MODEL_CHOICES)
- core/dissolution.py (compute_mdt_vitro, compute_f1_f2_matrix, fit_all_dissolution_models,
  evaluate_dissolution_model, invert_dissolution_model, fn_weibull, fn_hill, fn_wagner,
  fn_korsmeyer_peppas, fn_higuchi, fn_makoid_banakar)
- core/metrics.py (compute_gof_metrics, compute_f1_f2)
- data/sample_datasets.py (FORMULATION_SPECS, get_demo_dissolution_dict)
"""

from typing import Any, Dict, List, Optional
import streamlit as st

from components.math_display import (
    format_canvas_column_label,
    format_help_markdown,
    normalize_math_for_search,
)
from components.svg_diagrams import (
    get_ivivc_pipeline_svg,
    get_tab3_f1_f2_cutoff_svg,
    get_tab3_mdt_abc_svg,
    get_tab3_model_inversion_levy_svg,
    get_tab3_release_mechanisms_svg,
    get_tab3_six_models_comparison_svg,
    get_tab3_workflow_svg,
)


def navigate_to_tab3_help(
    section_code: str = "1. Hướng dẫn Thao tác (Operational Guide & Practical SOP)",
    sub_item_id: Optional[str] = None,
) -> None:
    """
    Liên kết hai chiều từ chức năng phân tích trên Phân hệ 3 sang Hệ thống Trợ giúp Tập trung.
    Mở bảng trợ giúp bên phải (nếu đang tắt) và nhảy tới đúng chuyên mục A-H hoặc bài học/thuật ngữ.
    """
    st.session_state["show_help_pane"] = True
    st.session_state["_sync_help_toggle_pending"] = True
    st.session_state["_help_browse_chapter"] = "Phân hệ 3"
    st.session_state["tab3_help_sub_section"] = section_code
    st.session_state["tab3_help_target_item"] = sub_item_id or ""


# ==============================================================================
# 1. DỮ LIỆU MỤC A & B.2: 6 THAM SỐ & TÙY CHỌN CẤU HÌNH ĐẦU VÀO PHÂN HỆ 3
# ==============================================================================

TAB3_INPUT_PARAMETERS_HELP: Dict[str, Dict[str, str]] = {
    "df_diss_dict": {
        "id": "param_df_diss_dict",
        "name_vi": "Bảng dữ liệu Hòa tan In Vitro theo Công thức (t, % Hòa tan)",
        "name_en": "In Vitro Dissolution Profile Table (Time vs. % Dissolved)",
        "state_key": "df_diss_dict",
        "widget_key": "editor_tab3_diss_<form>",
        "unit": "Thời gian (h), % Hòa tan (%)",
        "valid_range": "Thời gian ≥ 0.0 h; % Hòa tan trong khoảng [0.0, 110.0]% trên trình nhập (cắt giới hạn [0, 100]% khi tính toán); tối thiểu ≥ 3 dòng mỗi công thức.",
        "definition": (
            "Tập dữ liệu thực nghiệm phần trăm dược chất hòa tan lũy tích theo thời gian của từng công thức thuốc, "
            "thường đo trên thiết bị USP 1 (Giỏ quay), USP 2 (Cánh khuấy) hoặc USP 4 (Dòng chảy qua buồng)."
        ),
        "scientific_meaning": (
            "Là nhánh dữ liệu đầu vào In Vitro duy nhất của chuỗi IVIVC. Hàm ensure_tab3_fitted() kiểm tra mọi bảng "
            "trong df_diss_dict phải có ≥ 3 mốc thời gian; hàm compute_mdt_vitro() tự chèn mốc (0, 0) nếu t₀ > 0."
        ),
        "role_in_code": (
            "Truyền vào compute_f1_f2_matrix(df_diss_dict) và fit_all_dissolution_models(df_d) tại core/dissolution.py "
            "để khớp 6 phương trình động học, tạo nội suy PCHIP và tính MDT_vitro."
        ),
        "impact_when_changed": (
            "Thay đổi bảng số liệu và bấm 'Lưu & Áp dụng thay đổi' sẽ làm mới calibration_dissolution_stage và locked_diss_models, "
            "từ đó cập nhật trực tiếp Đồ thị Levy (Phân hệ 4) và dự đoán C_pred(t) (Phân hệ 5–7)."
        ),
        "conditions_and_warnings": (
            "Lưu ý điều kiện tính toán: Nên có tối thiểu 6–12 mốc thời gian trải đều từ pha đầu (F_diss ≤ 60%) đến pha bình nguyên; "
            "nếu đường hòa tan bị sụt giảm (ΔF_diss < 0), MDT_vitro sẽ trả về NaN và không dùng được cho Mức B."
        ),
    },
    "btn_demo_tab3": {
        "id": "param_btn_demo_tab3",
        "name_vi": "Nạp dữ liệu mẫu hòa tan (3 công thức A, B, C)",
        "name_en": "Load Standard Dissolution Demo Dataset",
        "state_key": "df_diss_dict",
        "widget_key": "btn_demo_tab3",
        "unit": "3 công thức chuẩn",
        "valid_range": "Kích hoạt nạp bộ dữ liệu mô phỏng Chậm (α=18), Trung bình (α=8.5), Nhanh (α=3.5) trên lưới 0–24 h.",
        "definition": (
            "Nút khôi phục nhanh bộ dữ liệu hòa tan mô phỏng theo phân phối Weibull có nhiễu chuẩn σ = 0.25% từ hàm get_demo_dissolution_dict()."
        ),
        "scientific_meaning": (
            "Bộ mẫu được thiết kế nhất quán toán học với Phân hệ 1 (2 ngăn IV) và Phân hệ 2 (3 đường uống), bảo đảm cả 3 cặp có f2 < 50 "
            "và mô hình Weibull đạt AIC thấp nhất để người học thực hành đối chiếu lý thuyết."
        ),
        "role_in_code": (
            "Ghi đè df_diss_dict = get_demo_dissolution_dict(), reset calibration_dissolution_stage và locked_diss_models, rồi gọi ensure_tab3_fitted()."
        ),
        "impact_when_changed": (
            "Thay thế toàn bộ dữ liệu hòa tan hiện tại bằng bộ dữ liệu mẫu chuẩn của ứng dụng."
        ),
        "conditions_and_warnings": (
            "Chỉ sử dụng khi muốn thử nghiệm hoặc khôi phục bộ dữ liệu chuẩn; dữ liệu mẫu này là dữ liệu mô phỏng phục vụ đào tạo."
        ),
    },
    "btn_fit_tab3": {
        "id": "param_btn_fit_tab3",
        "name_vi": "Nút Tính MDT & Khớp Mô hình",
        "name_en": "Compute MDT & Fit Dissolution Models Trigger",
        "state_key": "calibration_dissolution_stage",
        "widget_key": "btn_fit_tab3",
        "unit": "Tác vụ đồng bộ",
        "valid_range": "Chạy thành công khi mọi công thức trong df_diss_dict có ≥ 3 điểm hợp lệ.",
        "definition": (
            "Kích hoạt quy trình tính toán đồng thời: Ma trận f1/f2 (có cắt mốc > 85%), MDT_vitro (ABC), "
            "6 mô hình phi tuyến curve_fit và nội suy đơn điệu PCHIP cho mọi công thức."
        ),
        "scientific_meaning": (
            "Đặt lại calibration_dissolution_stage = None và gọi ensure_tab3_fitted() để bảo đảm bảng xếp hạng, đồ thị và hàm đại diện "
            "đồng bộ tuyệt đối với dữ liệu hòa tan mới nhất."
        ),
        "role_in_code": (
            "Gọi ensure_tab3_fitted() trong tabs/tab3_dissolution.py với decorator @calculation('diss', memo=False)."
        ),
        "impact_when_changed": (
            "Cập nhật toàn bộ Bảng MDT, Bảng Xếp hạng 6 mô hình, Bảng Hộp trắng MDT và Ma trận f1/f2."
        ),
        "conditions_and_warnings": (
            "Trong Phân hệ 3, mọi chỉnh sửa bảng số liệu đều yêu cầu commit form ('Lưu & Áp dụng thay đổi') trước khi khớp lại mô hình."
        ),
    },
    "ui_tab3_inspect_form": {
        "id": "param_ui_tab3_inspect_form",
        "name_vi": "Công thức soi chi tiết Bảng Xếp hạng & Hộp trắng MDT",
        "name_en": "Formulation Selector for Detailed Inspection",
        "state_key": "ui_tab3_inspect_form",
        "widget_key": "ui_tab3_inspect_form",
        "unit": "Tên công thức",
        "valid_range": "Một trong các công thức hiện có trong df_diss_dict.",
        "definition": (
            "Hộp chọn công thức mục tiêu để hiển thị Bảng so sánh 6 mô hình, Đồ thị chồng lấp 6 đường cong khớp và Bảng Hộp trắng tính từng bước MDT."
        ),
        "scientific_meaning": (
            "Cho phép đánh giá riêng lẻ từng công thức nhằm kiểm tra xem mô hình tốt nhất về mặt thống kê (AIC nhỏ nhất) "
            "có thực sự hợp lý về mặt hình học (không võng xuống hoặc đụng trần 100% sớm) hay không."
        ),
        "role_in_code": (
            "Đọc form_res = by_form[inspect_form] để render ranking_df, fig_6m và mdt_info['step_df']."
        ),
        "impact_when_changed": (
            "Chỉ thay đổi góc nhìn quan sát ở Mục 2 và Expander Hộp trắng MDT; không làm mất hoặc thay đổi kết quả đã khớp."
        ),
        "conditions_and_warnings": (
            "Nên kiểm tra lần lượt TẤT CẢ các công thức (Chậm, Trung bình, Nhanh) trước khi khóa hàm truyền sang Phân hệ 4."
        ),
    },
    "ui_tab3_lock_model": {
        "id": "param_ui_tab3_lock_model",
        "name_vi": "Chọn Mô hình Hòa tan Đại diện cho từng Công thức (Truyền sang Phân hệ 4)",
        "name_en": "Representative Dissolution Model Selector per Formulation",
        "state_key": "ui_tab3_lock_model_<form>",
        "widget_key": "ui_tab3_lock_model_<form>",
        "unit": "7 lựa chọn (6 mô hình + PCHIP)",
        "valid_range": "Weibull, Hill (Sigmoid Emax), Wagner (Bậc 1), Makoid-Banakar, Korsmeyer-Peppas, Higuchi, Nội suy đơn điệu PCHIP.",
        "definition": (
            "Tùy chọn khóa hàm toán học F_diss(t) đại diện cho từng công thức để lưu vào locked_diss_models[form_name] "
            "và cung cấp cho phép giải ngược t_vitro(p%) ở Đồ thị Levy (Phân hệ 4) cũng như tích chập ở Phân hệ 5–7."
        ),
        "scientific_meaning": (
            "Mặc định hệ thống chọn mô hình có AIC nhỏ nhất. Tuy nhiên, nếu đường cong có hình dạng 2 pha bất thường hoặc "
            "mô hình tham số khớp kém ở vùng đuôi, người dùng có thể chủ động chuyển sang 'Nội suy đơn điệu PCHIP'."
        ),
        "role_in_code": (
            "Ghi st.session_state['locked_diss_models'][f_name] = by_form[f_name]['models'][chosen_m], "
            "được đọc bởi evaluate_dissolution_model() và invert_dissolution_model()."
        ),
        "impact_when_changed": (
            "Cập nhật ngay đường cong liền nét trên đồ thị chính Phân hệ 3 và thay đổi giá trị nội suy/giải ngược truyền sang Phân hệ 4–7."
        ),
        "conditions_and_warnings": (
            "Cảnh báo quan trọng: Tránh khóa Korsmeyer-Peppas hoặc Higuchi làm hàm đại diện toàn đồ thị nếu F_diss(t) thực tế vượt quá 60%, "
            "vì hai mô hình này không có tiệm cận ngang F_max và sẽ tăng vọt đụng trần 100%."
        ),
    },
    "locked_diss_models": {
        "id": "param_locked_diss_models",
        "name_vi": "Bộ Mô hình Hòa tan Đã Khóa (locked_diss_models)",
        "name_en": "Locked Dissolution Model Dictionary",
        "state_key": "locked_diss_models",
        "widget_key": "locked_diss_models",
        "unit": "Từ điển mô hình",
        "valid_range": "Chứa 1 đối tượng mô hình (model_name, params, gof, t_smooth, f_smooth) cho mỗi công thức.",
        "definition": (
            "Cấu trúc lưu trữ trung tâm kết nối Phân hệ 3 với Phân hệ 4, 5, 6 và 7, giữ nguyên bộ tham số đã ước lượng "
            "cùng chuỗi điểm nội suy mượt mà t_smooth, f_smooth."
        ),
        "scientific_meaning": (
            "Bảo đảm tính nhất quán giữa mô tả động học hòa tan (Phân hệ 3), đồng bộ thời gian Levy (Phân hệ 4), "
            "thẩm định %PE (Phân hệ 5) và thiết lập Không gian An toàn Hòa tan Safe Space (Phân hệ 6)."
        ),
        "role_in_code": (
            "Được bảo toàn qua các lần chuyển tab và chỉ làm mới khi người dùng chủ động sửa bảng df_diss_dict hoặc thay đổi selectbox."
        ),
        "impact_when_changed": (
            "Thay đổi hàm F_diss(t) dùng để giải ngược t_vitro(p%) trong Levy Plot và tính tốc độ giải phóng đầu vào trong tích chập xuôi."
        ),
        "conditions_and_warnings": (
            "Đảm bảo mọi công thức dự định dùng ở Phân hệ 4 đều đã có mô hình hợp lệ trong locked_diss_models."
        ),
    },
}


# ==============================================================================
# 2. DỮ LIỆU MỤC C & 3.1-3.5: 6 PHƯƠNG PHÁP KHOA HỌC PHÂN HỆ 3
# ==============================================================================

TAB3_SCIENTIFIC_METHODS: List[Dict[str, str]] = [
    {
        "id": "M3_1",
        "title": "Phương pháp 1: Thời gian Hòa tan Trung bình (MDT_vitro) bằng Diện tích Phần bù ABC (compute_mdt_vitro)",
        "overview": r"""
- **Mục đích:** Định lượng bằng **một con số duy nhất (đơn vị: giờ)** thời gian trung bình một phân tử dược chất lưu giữ trong dạng bào chế trước khi giải phóng hoàn toàn vào môi trường hòa tan *in vitro*, không phụ thuộc giả định phương trình tham số (*Model-Independent*).
- **Vai trò trong chuỗi IVIVC:** Là biến độc lập $X = MDT_{vitro}$ dùng để thiết lập **Tương quan IVIVC Mức B (*Level B Correlation*)** với $MRT_{oral}$ hoặc $MAT_{vivo}$ từ Phân hệ 2 tại Phân hệ 4.
- **Phạm vi áp dụng & trường hợp không phù hợp:** Áp dụng tốt cho mọi đường cong hòa tan đơn điệu không giảm ($\Delta F_{diss} \ge 0$) có $F_{last} > 0$. **Không xác định (`NaN`)** nếu đường cong có đoạn sụt giảm nồng độ tích lũy ($\Delta F_{diss} < 0$) hoặc chưa hòa tan chút nào ($F_{last} = 0$). Không phản ánh đúng $MDT$ lý thuyết nếu thí nghiệm dừng quá sớm khi $F_{last} \ll 80\%$ (chỉ là $MDT$ cắt cụt trong cửa sổ quan sát $[0, t_{last}]$).
""",
        "theory": r"""
- **Nguyên lý thống kê khoảnh khắc (*Statistical Moment Theory*):** Xem phần trăm giải phóng chuẩn hóa $F_{diss}(t) / F_{last}$ như một hàm phân phối tích lũy (*CDF*) của thời gian hòa tan phân tử thuốc. Kỳ vọng (giá trị trung bình) của biến ngẫu nhiên không âm này bằng tích phân của hàm sống còn $[1 - \text{CDF}(t)]$:
  $$MDT_{vitro} = \int_0^{t_{last}} \left(1 - \frac{F_{diss}(t)}{F_{last}}\right) dt = \frac{\int_0^{t_{last}} [F_{last} - F_{diss}(t)]\,dt}{F_{last}} = \frac{ABC}{F_{last}}$$
- **Đẳng thức Tích phân Từng phần giữa Diện tích Phần bù $ABC$ và Mô-men $t_{tb} \cdot \Delta F_{diss}$:** Trong `compute_mdt_vitro()` (`core/dissolution.py` dòng 35–57), bảng Hộp trắng xuất cả hai cột `t_tb · ΔF_diss` và `ΔABC (%·h)`. Khi dùng quy tắc hình thang trên lưới $[t_0=0, t_1, \dots, t_k]$ với $F_0=0$ và $F_k=F_{last}$, tổng cộng dồn hai cột luôn **bằng nhau tuyệt đối về mặt đại số**: $\sum_{i=0}^{k-1} \Delta ABC_i = \sum_{i=0}^{k-1} t_{tb,i}\,\Delta F_{diss,i}$.
- **Xử lý mốc gốc trong mã nguồn:** Nếu thời điểm đo đầu tiên $t_0 > 0$, hàm tự động chèn điểm gốc $(t=0, F_{diss}=0)$ trước khi tính phân đoạn để diện tích đoạn đầu $[0, t_0]$ được tính đầy đủ.
""",
        "equations": r"""
- **Công thức liên tục (Lý thuyết):**
  $$MDT_{vitro} = \frac{\int_0^{t_{last}} t\,dF_{diss}(t)}{\int_0^{t_{last}} dF_{diss}(t)} = \frac{ABC}{F_{last}} \quad \text{với} \quad ABC = \int_0^{t_{last}} \left[F_{last} - F_{diss}(t)\right] dt$$
- **Công thức rời rạc Hình thang thực thi trong `compute_mdt_vitro()` (`core/dissolution.py`):**
  $$t_{tb,i} = \frac{t_i + t_{i+1}}{2}\ [\text{h}] \quad ; \quad \Delta F_{diss,i} = F_{i+1} - F_i\ [\%] \quad ; \quad \Delta t_i = t_{i+1} - t_i\ [\text{h}]$$
  $$\Delta ABC_i = \left(F_{last} - \frac{F_i + F_{i+1}}{2}\right)\Delta t_i\ [\%\cdot\text{h}] \quad \Longrightarrow \quad ABC = \sum_{i} \Delta ABC_i \quad ; \quad MDT_{vitro} = \frac{ABC}{F_{last}}\ [\text{h}]$$
""",
        "usage_guide": r"""
1. Bấm `🚀 Tính MDT & Khớp Mô hình` (hoặc sau khi nạp dữ liệu mẫu).
2. Xem **Bảng 1: Thời gian Hòa tan Trung bình ($MDT_{vitro}$ – Phương pháp Diện tích ABC)** để đối chiếu thứ tự tốc độ giải phóng giữa các công thức (công thức giải phóng càng chậm $\to$ vùng khuyết $ABC$ phía trên đường cong càng lớn $\to MDT_{vitro}$ càng dài).
3. Chọn một công thức ở Mục 2 và mở expander **`🔍 Xem bảng tính chi tiết từng bước: Thời gian Hòa tan Trung bình MDT in vitro`** để tự cộng kiểm tra hai cột `t_tb · ΔF_diss` và `ΔABC (%·h)`.
4. Nếu ứng dụng cảnh báo `"Loại khỏi hồi quy Level B do MDT không xác định"`, kiểm tra xem bảng nhập liệu có hàng nào bị giảm `% Hòa tan` so với hàng trước đó do nhiễu đo phổ quang hay không.
""",
        "example": r"""
- **Kiểm chứng trên Bộ dữ liệu Mẫu (`data/sample_datasets.py`, lưới $0 \to 24\text{ h}$):**
  - **Công thức A (Chậm):** $F_{last} = 92.46\%$, $ABC = 760.26\text{ \%}\cdot\text{h} \implies MDT_{vitro} = 760.26 / 92.46 = \mathbf{8.223\text{ h}}$.
  - **Công thức B (Trung bình):** $F_{last} = 98.45\%$, $ABC = 542.79\text{ \%}\cdot\text{h} \implies MDT_{vitro} = 542.79 / 98.45 = \mathbf{5.513\text{ h}}$.
  - **Công thức C (Nhanh):** $F_{last} = 99.86\%$, $ABC = 289.07\text{ \%}\cdot\text{h} \implies MDT_{vitro} = 289.07 / 99.86 = \mathbf{2.895\text{ h}}$.
  - *Nhận xét:* Thứ tự $MDT_{vitro}$ tách biệt rõ ràng ($\text{Chậm } 8.22\text{ h} > \text{TB } 5.51\text{ h} > \text{Nhanh } 2.90\text{ h}$), sẵn sàng kết nối với $MRT_{oral}$ / $MAT_{vivo}$ ở Phân hệ 4.
""",
    },
    {
        "id": "M3_2",
        "title": "Phương pháp 2: Mô hình Tiệm cận Toàn miền — Weibull, Hill (Sigmoid Emax) & Wagner Bậc 1",
        "overview": r"""
- **Mục đích:** Mô tả chính xác **toàn bộ** đường cong hòa tan từ $t = 0$ đến giai đoạn bình nguyên cuối ($F_{max}$) bằng các hàm giải tích đơn điệu không giảm có hỗ trợ thời gian tiềm tàng ($T_{lag}$).
- **Vai trò trong chuỗi IVIVC:** Là nhóm mô hình **ưu tiên số 1** để khóa vào `locked_diss_models` truyền sang Phân hệ 4–7 vì chúng có tiệm cận ngang $F_{max}$ tự nhiên, luôn khả nghịch giải tích (`invert_dissolution_model`) và cho đạo hàm tốc độ giải phóng $dF_{diss}/dt \ge 0$ trơn tru.
- **Phạm vi áp dụng:**
  - **Weibull ($p=4$):** Linh hoạt nhất; tham số hình dạng $\beta$ bao quát được cả đường cong dốc đầu ($\beta < 1$), bậc 1 ($\beta = 1$) lẫn dạng chữ S có điểm uốn ($\beta > 1$).
  - **Hill / Sigmoid $E_{max}$ ($p=4$):** Phù hợp đặc biệt với viên nén bao phim tan chậm hoặc viên cốt có pha trễ trương nở rõ rệt (độ dốc Sigmoid $\gamma$ lớn), cho trực tiếp tham số $t_{50}$ (thời điểm giải phóng $50\%$ của $F_{max}$).
  - **Wagner Bậc 1 ($p=3$):** Trường hợp đặc biệt tiết kiệm tham số (parsimonious) của Weibull khi $\beta = 1$, phản ánh giải phóng kiểm soát theo định luật khuếch tán bậc 1 ($k_d$).
""",
        "theory": r"""
- **Ý nghĩa Sinh dược học của Tham số Hình dạng Weibull ($\beta$):**
  - Dù là hàm thực nghiệm (Langenbucher 1972), Papadopoulou et al. (2006) chứng minh $\beta$ tương quan chặt chẽ với cơ chế giải phóng: $\beta \le 0.75$ gắn với khuếch tán Fickian chi phối; $0.75 < \beta < 1.0$ kết hợp khuếch tán và cơ chế khác; $\beta = 1$ trùng khớp chính xác với **động học bậc 1 (Wagner)** với $k_d = 1/\alpha$; $\beta > 1$ tạo đường cong **chữ S (Sigmoid)** phản ánh cơ chế phức tạp (trương nở polyme hoặc ăn mòn gia tốc).
- **Giải ngược Giải tích Chính xác phục vụ Đồ thị Levy (`invert_dissolution_model`):** Cả 3 mô hình đều cho phép giải trực tiếp $t_{vitro}(p\%)$ theo công thức đóng khi $p\% < F_{max}$, giúp tránh sai số tìm nghiệm số học ở Phân hệ 4.
- **Ràng buộc biên tối ưu hóa trong `core/dissolution.py`:** `Fmax` bị chặn trong $[40, 105]\%$ và `Tlag` trong $[0, 4.0]\text{ h}$ để tránh nghiệm phi vật lý khi dùng `curve_fit`.
""",
        "equations": r"""
- **1. Weibull (4 tham số: $\alpha, \beta, F_{max}, T_{lag}$):**
  $$F_{diss}(t) = F_{max}\left[1 - \exp\left(-\frac{\max(t - T_{lag}, 0)^\beta}{\alpha}\right)\right] \quad \Longleftrightarrow \quad t_{vitro}(p\%) = T_{lag} + \left[-\alpha \ln\left(1 - \frac{p\%}{F_{max}}\right)\right]^{1/\beta}$$
- **2. Hill / Sigmoid $E_{max}$ (4 tham số: $t_{50}, \gamma, F_{max}, T_{lag}$):**
  $$F_{diss}(t) = F_{max}\,\frac{\max(t - T_{lag}, 0)^\gamma}{t_{50}^\gamma + \max(t - T_{lag}, 0)^\gamma} \quad \Longleftrightarrow \quad t_{vitro}(p\%) = T_{lag} + t_{50}\left(\frac{p\% / F_{max}}{1 - p\% / F_{max}}\right)^{1/\gamma}$$
- **3. Wagner Bậc 1 (3 tham số: $k_d, F_{max}, T_{lag}$):**
  $$F_{diss}(t) = F_{max}\left[1 - \exp\left(-k_d \max(t - T_{lag}, 0)\right)\right] \quad \Longleftrightarrow \quad t_{vitro}(p\%) = T_{lag} - \frac{1}{k_d}\ln\left(1 - \frac{p\%}{F_{max}}\right)$$
""",
        "usage_guide": r"""
1. Quan sát bảng xếp hạng 6 mô hình tại Mục 2 và kiểm tra dòng được tô xanh (có `AIC` nhỏ nhất).
2. Kiểm tra tính hợp lý của tham số ước lượng: `Fmax` nên gần mức hòa tan tối đa thực tế ($85–102\%$); nếu `Fmax` chạm biên trên `105.00` (như có thể thấy ở mô hình Hill khi dữ liệu ít cong đầu cuối), cần xem xét chuyển sang Weibull hoặc Wagner nếu AIC tốt hơn.
3. Đối chiếu đồng thời biểu đồ chồng lấp 6 đường cong bên dưới để bảo đảm đường cong bám sát các điểm đầu và điểm bình nguyên cuối.
""",
        "example": r"""
- **Kết quả khớp thực tế trên `Công thức B (Trung bình)` của bộ mẫu (`get_demo_dissolution_dict()`):**
  - **Weibull ($p=4$):** $\alpha = 8.500$, $\beta = 1.201$ ($>1$, hơi Sigmoid), $F_{max} = 98.99\%$, $T_{lag} = 0.00\text{ h}$ $\implies WSS = 1.420$, $R^2 = 0.99992$, **$AIC = 12.56$ (Xếp hạng #1)**.
  - **Wagner Bậc 1 ($p=3$):** $k_d = 0.1686\text{ h}^{-1}$, $F_{max} = 102.08\%$, $T_{lag} = 0.32\text{ h}$ $\implies WSS = 27.556$, $AIC = 49.11$.
  - **Hill ($p=4$):** $t_{50} = 4.48\text{ h}$, $\gamma = 1.641$, $F_{max} = 105.00\%$ (chạm biên), $WSS = 34.835$, $AIC = 54.16$.
  - *Kết luận kiểm chứng:* Vì dữ liệu mẫu được sinh từ Weibull ($\alpha=8.5, \beta=1.20$), mô hình Weibull tái dựng lại chính xác bộ tham số gốc với $AIC$ vượt trội tuyệt đối.
""",
    },
    {
        "id": "M3_3",
        "title": "Phương pháp 3: Mô hình Cơ chế Sơ kỳ & Thực nghiệm — Korsmeyer-Peppas, Higuchi & Makoid-Banakar",
        "overview": r"""
- **Mục đích:** Định danh **cơ chế vật lý giải phóng dược chất** khỏi khung cốt polyme/cốt trơ (Korsmeyer-Peppas, Higuchi) và mô tả linh hoạt các đường cong có giai đoạn tăng – đạt đỉnh (Makoid-Banakar).
- **Phạm vi áp dụng & cảnh báo quan trọng:**
  - **Korsmeyer-Peppas ($p=2$) & Higuchi ($p=1$):** Chỉ hợp lệ về mặt cơ chế vật lý trong giai đoạn đầu khi **$F_{diss}(t) \le 60\%$**. Vì phương trình $k \cdot t^n$ tăng mãi tới $\infty$ không có tiệm cận ngang, khi áp lên toàn miền $0–24\text{ h}$ đường cong sẽ **đụng trần cứng $100\%$ (`np.minimum(..., 100.0)`)** và cho sai số `WSS` rất lớn. **Không khuyến nghị dùng để khóa làm mô hình IVIVC toàn miền nếu $F_{diss} > 60\%$**.
  - **Makoid-Banakar ($p=3$):** Khớp rất tốt phần đầu và thân đường cong nhờ thừa số suy giảm $e^{-ct}$, nhưng lưu ý toán học: khi $t > t_{peak} = n/c$ (với $c > 0$), hàm số **bị giảm ngược xuống** — trái với bản chất tích lũy không giảm của hòa tan!
""",
        "theory": r"""
- **1. Phương trình Higuchi (1961):** Xuất phát từ định luật khuếch tán Fick 1 chiều từ cốt nền phẳng chứa thuốc phân tán vượt quá độ tan ($C_0 \gg C_s$) vào môi trường điểm chìm (*Sink Condition*), cho tỷ lệ giải phóng tỷ lệ thuận với căn bậc hai thời gian ($\sqrt{t} = t^{0.5}$).
- **2. Quy luật Lũy thừa Korsmeyer-Peppas (1983) / Ritger-Peppas (1987):** Tổng quát hóa từ phương trình Higuchi cho cốt polyme thân nước (như HPMC) với số mũ khuếch tán $n$ phụ thuộc hình học viên nén:
  - *Viên nén hình trụ (Cylinder):* $n \le 0.45$ (Khuếch tán Fickian — Case I); $0.45 < n < 0.89$ (Vận chuyển bất thường *Anomalous / Non-Fickian*: kết hợp khuếch tán + giãn mạch polyme); $n \approx 0.89$ (Case-II bậc 0); $n > 0.89$ (Super Case-II).
  - *Màng phẳng (Slab):* Ngưỡng là $0.50$ và $1.00$. *Hình cầu (Sphere):* Ngưỡng là $0.43$ và $0.85$.
- **Cách mã nguồn xử lý Korsmeyer-Peppas (`core/dissolution.py` dòng 277–292):** Để ước lượng $n$ sát với lý thuyết cơ chế, hàm lọc `mask_60 = (t > 0) & (f <= 65.0)` (nếu có $\ge 3$ điểm) để tối ưu $(k_{KP}, n)$, sau đó mới tính sai số `WSS/AIC` trên toàn bộ các điểm thời gian $t$ để xếp hạng công bằng với các mô hình khác.
- **3. Mô hình Makoid-Banakar (1993):** Thêm thừa số mũ $e^{-c t}$ vào Korsmeyer-Peppas để làm cong xuống khi tiến gần bình nguyên. Đạo hàm bằng 0 tại $t_{peak} = n / c$: nếu $t_{last} > n / c$, đường cong sẽ uốn đi xuống sau đỉnh!
""",
        "equations": r"""
- **4. Korsmeyer-Peppas (2 tham số: $k_{KP}, n$):**
  $$F_{diss}(t) = \min\left(k_{KP} \cdot t^n,\ 100\right) \quad \text{(Chỉ hợp lệ cơ chế khi } F_{diss}(t) \le 60\%\text{)}$$
- **5. Higuchi (1 tham số: $k_H$):**
  $$F_{diss}(t) = \min\left(k_H \sqrt{t},\ 100\right) \quad \text{(Trường hợp đặc biệt với } n = 0.50\text{)}$$
- **6. Makoid-Banakar (3 tham số: $k_{MB}, n, c$):**
  $$F_{diss}(t) = \operatorname{clip}\left(k_{MB} \cdot t^n \cdot e^{-c t},\ 0,\ 105\right) \quad \text{với đỉnh toán học tại } t_{peak} = \frac{n}{c}\ [\text{h}]$$
""",
        "usage_guide": r"""
1. Chỉ dùng **Korsmeyer-Peppas** và **Higuchi** để **biện luận cơ chế giải phóng** (ví dụ đọc giá trị $n$ ở pha đầu $\le 60\%$ xem viên thuộc cơ chế Fickian hay Non-Fickian), **tránh** chọn làm mô hình khóa IVIVC nếu phần đuôi đụng trần 100%.
2. Nếu chọn **Makoid-Banakar**, luôn kiểm tra trên đồ thị 6 mô hình ở góc dưới bên phải xem đuôi đường cong tại $t = 16–24\text{ h}$ có bị chúc xuống hay không (tức là kiểm tra xem $t_{last}$ có vượt quá $t_{peak} = n / c$ không).
""",
        "example": r"""
- **Kiểm chứng trên `Công thức B (Trung bình)` (`fit_all_dissolution_models`):**
  - **Makoid-Banakar:** $k_{MB} = 13.438$, $n = 1.029$, $c = 0.0543\text{ h}^{-1} \implies WSS = 24.08$, $AIC = 47.36$ (xếp #2), nhưng đỉnh toán học nằm tại $t_{peak} = 1.029 / 0.0543 \approx \mathbf{18.95\text{ h}}$, nên từ $19\text{ h}$ đến $24\text{ h}$ đường dự đoán bắt đầu **võng nhẹ đi xuống**!
  - **Korsmeyer-Peppas:** Khớp trên các điểm $F_{diss} \le 65\%$ cho $k_{KP} = 12.471$, $n = 0.914$ (vận chuyển Case-II gần bậc 0), nhưng khi áp lên toàn miền tới $24\text{ h}$ cho $WSS = 487.17$, $AIC = 84.45$ (xếp #5).
  - **Higuchi:** $k_H = 24.407 \implies WSS = 629.47$, $AIC = 85.78$ (xếp #6).
""",
    },
    {
        "id": "M3_4",
        "title": "Phương pháp 4: Nội suy Đơn điệu Từng khúc PCHIP & Hàm Giải ngược t_vitro(p%) cho Đồ thị Levy",
        "overview": r"""
- **Mục đích:** Cung cấp đường nối liên tục trơn tru đi qua các mốc thực nghiệm mà **bảo toàn tuyệt đối tính đơn điệu không giảm** (`PCHIP`) và cung cấp hàm giải ngược **`invert_dissolution_model()`** chuyển từ mức $\%F_{diss}$ sang thời gian $t_{vitro}$ để xây dựng Đồ thị Levy ở Phân hệ 4.
- **Vai trò trong chuỗi IVIVC:**
  - *PCHIP* là cứu cánh phi tham số khi đường cong hòa tan có 2 pha (*biphasic*) hoặc hình dạng bất thường khiến cả 6 mô hình tham số đều cho sai số lớn.
  - *`invert_dissolution_model()`* là cầu nối toán học trực tiếp tạo nên trục hoành $t_{vitro}(p\%)$ trên Đồ thị Levy ($t_{vivo}$ vs $t_{vitro}$) tại Phân hệ 4.
- **Phạm vi áp dụng:** Chỉ nên ưu tiên PCHIP khi cả 6 mô hình tham số khớp kém ($R^2_{adj} < 0.98$) hoặc đường cong có gãy khúc đa pha; với dữ liệu có nhiễu đo lường cao, PCHIP sẽ đi qua chính xác mọi điểm nhiễu nên kém mượt hơn Weibull/Hill.
""",
        "theory": r"""
- **Tại sao dùng PCHIP (*Piecewise Cubic Hermite Interpolating Polynomial*) thay cho Cubic Spline thông thường?**
  - Nội suy Spline bậc ba cổ điển thường tạo ra **dao động vọt lố (*Runge's phenomenon / overshooting*)** vượt quá $100\%$ hoặc võng xuống âm giữa các khoảng lấy mẫu thưa.
  - Ngược lại, **PCHIP** (Fritsch & Carlson, 1980) sử dụng đa thức Hermite bậc ba từng đoạn nhưng ràng buộc đạo hàm tại các nút sao cho giữ nguyên tính đơn điệu cục bộ (**không bao giờ tạo cực trị giả** giữa hai điểm nút). Trước khi nội suy, `core/dissolution.py` (dòng 387–390) áp dụng `np.maximum.accumulate(f[idx_u])` để bảo đảm chuỗi nút luôn không giảm.
- **Lưu ý trong bảng xếp hạng:** Do PCHIP đi qua đúng các nút thực nghiệm ($WSS = 0, R^2 = 1.0$) với $p = N_{nodes}$ bằng đúng số điểm đo, hàm trả về `AIC = NaN, BIC = NaN` để không thắng giả tạo trong cuộc thi xếp hạng mô hình tham số.
- **Cơ chế Giải ngược (`invert_dissolution_model(model_info, target_pct)`):**
  - Với Weibull, Hill, Wagner: Tính thẳng $t_{vitro}$ bằng nghiệm giải tích (nếu $target\_pct \ge F_{max}$ trả về `NaN`).
  - Với Korsmeyer-Peppas, Higuchi, Makoid-Banakar và PCHIP: Giải phương trình $F_{diss}(t) - target\_pct = 0$ bằng thuật toán Brent (`scipy.optimize.brentq`) mở rộng lần lượt trên $[0, 24], [0, 48], [0, 96]\text{ h}$.
""",
        "equations": r"""
- **Nội suy Hermite Bảo toàn Đơn điệu PCHIP:**
  $$F_{PCHIP}(t) = \operatorname{clip}\left(\mathcal{P}_{Hermite}\big(t;\ t_u, \max_{j \le i} F(t_j)\big),\ 0,\ F_{mono,last}\right)$$
- **Bài toán Giải ngược cho Phân vị $p\%$ phục vụ Đồ thị Levy:**
  $$\text{Tìm } t_{vitro}(p\%) \ge 0 \quad \text{sao cho} \quad F_{diss}\big(t_{vitro}(p\%)\big) = p\% \quad \big(\text{bằng công thức đóng hoặc } \operatorname{brentq}\big)$$
""",
        "usage_guide": r"""
1. Trong cột bên trái của Mục 2 (`Chọn Mô hình Đại diện truyền sang Phân hệ 4`), bạn có thể chọn `Nội suy đơn điệu PCHIP` trong 7 lựa chọn `DISS_MODEL_CHOICES` bất cứ khi nào cần khớp chính xác đường thực nghiệm đa pha.
2. Quan sát ngay biểu đồ phía trên bên phải (cập nhật theo đường liền nét của mô hình đang khóa) để xác nhận đường cong PCHIP mượt và đơn điệu trước khi chuyển sang Phân hệ 4.
3. Không chọn PCHIP làm mặc định nếu dữ liệu thực nghiệm bị nhiễu lớn, vì phép lấy đạo hàm $dF_{diss}/dt$ khi chạy tích chập ở Phân hệ 5–7 có thể nhạy với các đoạn đổi độ dốc đột ngột.
""",
        "example": r"""
- **Ví dụ minh họa Giải ngược (Trên `Công thức B`, Weibull $\alpha=8.500, \beta=1.201, F_{max}=98.99\%, T_{lag}=0$):**
  - Muốn tìm $t_{vitro}(50\%)$: Giải công thức ngược Weibull cho $t_{vitro}(50\%) = \left[-8.500 \cdot \ln(1 - 50/98.99)\right]^{1/1.201} = \left[8.500 \times 0.7034\right]^{0.8326} \approx \mathbf{4.43\text{ h}}$.
  - Giá trị này khớp trực tiếp với $t_{50} \approx 4.48\text{ h}$ của mô hình Hill và được ghép cặp với $t_{vivo}(50\%)$ từ Phân hệ 2 để vẽ điểm $50\%$ trên Đồ thị Levy ở Phân hệ 4!
""",
    },
    {
        "id": "M3_5",
        "title": "Phương pháp 5: Tiêu chuẩn Thống kê Đánh giá & Lựa chọn Mô hình Hòa tan (WSS, R², R²_adj, AIC, BIC)",
        "overview": r"""
- **Mục đích:** Đánh giá định lượng độ khớp (*Goodness-of-Fit*) và sự cân bằng giữa **độ chính xác khớp** với **tính tiết kiệm tham số (*Parsimony*)** nhằm xếp hạng khách quan 6 phương trình động học hòa tan.
- **Phân biệt Lý thuyết vs. Thực thi trong Code (`core/metrics.py` dòng 53–77 & `core/dissolution.py` dòng 365–385):**
  - Tài liệu tham khảo chung thường đề cập thêm đến $AIC_c$ (hiệu chỉnh mẫu nhỏ) và $RMSE = \sqrt{WSS/N}$.
  - **Trong mã nguồn thực tế của Phân hệ 3**, `fit_all_dissolution_models()` gọi `compute_gof_metrics(f, f_pred, n_params=p, weighting="1")` (bình phương tối thiểu không trọng số) để xuất 5 cột: `WSS (SSR)`, `R²`, `R² hiệu chỉnh (R²_adj)`, `AIC` và `BIC`; sau đó chọn mô hình tối ưu bằng **`AIC` nhỏ nhất** (`ranking_df["AIC"].idxmin()`).
- **Phạm vi áp dụng:** Chỉ dùng $AIC/BIC$ để so sánh các mô hình khớp trên **cùng một tập dữ liệu $N$ điểm quan sát**. Không dùng $AIC$ để so sánh giữa 2 công thức khác nhau hoặc khi một mô hình không được tính trên cùng thang đo.
""",
        "theory": r"""
- **Tại sao không được chỉ nhìn $R^2$ hay $WSS$ để chọn mô hình hòa tan?**
  - Khi tăng số tham số tự do $p$ (ví dụ từ Higuchi $p=1$ lên Weibull $p=4$), $WSS = \sum (F_{obs} - F_{pred})^2$ gần như luôn giảm và $R^2$ luôn tăng, dễ dẫn đến **quá khớp (*Overfitting*)**.
  - Tiêu chuẩn **$AIC$ (Akaike Information Criterion)** và **$BIC$ (Bayesian Information Criterion)** đều cộng thêm hình phạt tỷ lệ thuận với $p$: $2p$ đối với $AIC$ và $p \ln(N)$ đối với $BIC$. Khi $N \ge 8$, $\ln(N) > 2$ nên $BIC$ phạt các mô hình phức tạp nặng hơn $AIC$.
- **Mối liên hệ với $AIC_c$ và $RMSE$ khi cỡ mẫu $N$ rất nhỏ:**
  - Nếu thử nghiệm hòa tan chỉ lấy rất ít điểm ($N = 5–7$ điểm, tỷ số $N/p < 40$) và sai số $AIC$ giữa mô hình $p=3$ (Wagner) và $p=4$ (Weibull) chênh nhau không đáng kể ($|\Delta AIC| < 2$), nhà nghiên cứu cần tính thêm hiệu chỉnh mẫu nhỏ $AIC_c = AIC + \frac{2p(p+1)}{N-p-1}$ hoặc kiểm tra $BIC$ để tránh chọn mô hình thừa tham số.
""",
        "equations": r"""
- **Các công thức thực tế đang chạy trong `compute_gof_metrics()` (`core/metrics.py`):**
  $$WSS = SSR = \sum_{i=1}^{N}\left(F_{obs,i} - F_{pred,i}\right)^2 \quad ; \quad R^2 = 1 - \frac{SSR}{\sum_{i=1}^{N}(F_{obs,i} - \bar{F}_{obs})^2} \quad ; \quad R^2_{adj} = 1 - \frac{(1 - R^2)(N - 1)}{N - p - 1}$$
  $$AIC = N \ln\left(\max(WSS, 10^{-30})\right) + 2p \quad ; \quad BIC = N \ln\left(\max(WSS, 10^{-30})\right) + p \ln(N)$$
- **Công thức mở rộng kiểm tra thêm cho nghiên cứu cỡ mẫu nhỏ ($N/p < 40$):**
  $$RMSE = \sqrt{\frac{WSS}{N}}\ [\%] \quad ; \quad AIC_c = AIC + \frac{2p(p + 1)}{N - p - 1}$$
""",
        "usage_guide": r"""
1. Nhìn hàng được tô màu xanh lá cây nhạt trong bảng so sánh 6 mô hình — đây là mô hình có `AIC` thấp nhất mà hệ thống đề xuất.
2. Kiểm tra chéo đồng thời cột `R² hiệu chỉnh` ($\ge 0.99$ là rất tốt) và `BIC` (xem mô hình hạng 1 có đồng thời đạt `BIC` nhỏ nhất không).
3. Nếu một mô hình có `AIC` âm sâu hơn khi thử trên một tập ít điểm, luôn kiểm tra lại bằng mắt trên biểu đồ 6 đường cong vì `curve_fit` có thể gặp cực tiểu cục bộ hoặc chạm biên tham số.
""",
        "example": r"""
- **Kiểm chứng định lượng trên `Công thức B (Trung bình)` ($N = 13$ mốc thời gian):**
  - Với $N = 13$: $\ln(13) = 2.565$.
  - **Weibull ($p=4$):** $WSS = 1.4201 \implies AIC = 13 \ln(1.4201) + 2(4) = 4.559 + 8 = \mathbf{12.56}$; $BIC = 4.559 + 4 \times 2.565 = \mathbf{14.82}$.
  - **Makoid-Banakar ($p=3$):** $WSS = 24.0806 \implies AIC = 13 \ln(24.0806) + 6 = 41.358 + 6 = \mathbf{47.36}$.
  - $\Delta AIC = 47.36 - 12.56 = 34.80 \gg 10$: Bằng chứng áp đảo cho thấy Weibull là mô hình tối ưu nhất.
""",
    },
    {
        "id": "M3_6",
        "title": "Phương pháp 6: Ma trận Hệ số Khác biệt f1 & Tương đồng f2 (US FDA / EMA) — Hai Ngữ cảnh Áp dụng",
        "overview": r"""
- **Mục đích:** Định lượng mức độ giống nhau hoặc khác biệt tổng thể giữa từng cặp hồ sơ hòa tan $R(t)$ và $T(t)$ bằng cặp chỉ số phi mô hình $f_1$ (*Difference Factor*) và $f_2$ (*Similarity Factor*, Moore & Flanner 1996).
- **Hai mục đích ĐỐI NGHỊCH bắt buộc phải phân biệt:**
  1. **Trong Phân hệ 3 (Chọn công thức để xây dựng IVIVC):** Hướng dẫn US FDA (1997) yêu cầu 3 công thức (Chậm, Trung bình, Nhanh) phải có tốc độ giải phóng **KHÁC BIỆT RÕ RỆT** để phủ rộng dải động học $\implies$ Tiêu chí **"ĐẠT (Khác biệt rõ rệt cho IVIVC)"** là **$f_2 < 50$** (hoặc chênh lệch trung bình $\Delta\bar{F} \ge 10\%$).
  2. **Trong SUPAC-MR / So sánh tương đồng lô Generic vs. Reference (Phân hệ 7):** Mục tiêu là chứng minh 2 đường cong **GIỐNG NHAU** $\implies$ Tiêu chí **tương đồng** là **$f_2 \ge 50$** ($50–100$) VÀ **$f_1 \le 15\%$** ($0–15\%$).
- **Phạm vi áp dụng:** Quy chế yêu cầu cùng điều kiện thử nghiệm, dùng giá trị trung bình của tối thiểu $n_{viên} \ge 12$ đơn vị, $\ge 3$ mốc thời gian (không tính $t=0$), sai số $CV\% \le 20\%$ tại mốc đầu và $\le 10\%$ ở các mốc sau (nếu vượt $CV\%$, phải dùng *Bootstrap f2* ở Phân hệ 7).
""",
        "theory": r"""
- **Ý nghĩa toán học của $f_1$ và $f_2$:**
  - $f_1$ đo lường **sai số phần trăm tương đối trung bình** giữa hai đường cong tại tất cả các mốc thời gian dương (nằm trong $[0, \infty)$; bằng $0\%$ khi hai đường trùng khít).
  - $f_2$ là phép biến đổi lôgarit đối xứng của căn sai số bình phương trung bình (*RMSE*), nằm trong thang $(0, 100]$. Khi $RMSE = 10\%$ ở mọi mốc thời gian, $f_2 = 50 \log_{10}\left((1 + 100)^{-0.5} \times 100\right) \approx \mathbf{50.0}$. Do đó $f_2 \ge 50$ tương ứng mức sai lệch bình phương trung bình $\le 10\%$.
- **Quy tắc cắt mốc $85\%$ của US FDA & EMA Q&A 3.11 (`apply_fda_85_cutoff=True` trong `core/metrics.py` dòng 312–320):**
  - Nếu cho phép đưa nhiều điểm thời gian ở vùng bình nguyên ($\ge 85\%$) vào tính $f_2$, sự chênh lệch gần bằng $0$ ở vùng bình nguyên sẽ làm `mse` nhỏ giả tạo và thổi phồng $f_2 \ge 50$.
  - Vì vậy, `compute_f1_f2()` loại bỏ mốc $t=0$, tìm chỉ số đầu tiên mà **một trong hai công thức vượt $85\%$** (`(R > 85) | (T > 85)`), chỉ giữ lại **tối đa 1 điểm vượt $85\%$ đó** và cắt bỏ toàn bộ các mốc sau.
- **Xử lý khi 2 công thức khác lưới thời gian:** `compute_f1_f2()` hợp nhất theo giao điểm mốc thời gian dương; nếu không trùng mốc nào, tự động nội suy tuyến tính hồ sơ Test theo lưới thời gian của Reference.
""",
        "equations": r"""
- **Hệ số Khác biệt $f_1$ (*Difference Factor*) & Hệ số Tương đồng $f_2$ (*Similarity Factor*):**
  $$f_1 = \frac{\sum_{t=1}^{n} |R_t - T_t|}{\sum_{t=1}^{n} R_t} \times 100 \quad [\%] \qquad ; \qquad f_2 = 50 \cdot \log_{10}\left\{\left[1 + \frac{1}{n}\sum_{t=1}^{n}(R_t - T_t)^2\right]^{-0.5} \times 100\right\}$$
- **Điều kiện Đánh giá trong `compute_f1_f2_matrix()` (`core/dissolution.py` dòng 96–106):**
  $$\text{Đạt khác biệt IVIVC} \iff (f_2 < 50.0) \;\lor\; \left(\frac{1}{n}\sum_{t=1}^n |R_t - T_t| \ge 10.0\%\right)$$
""",
        "usage_guide": r"""
1. Mở Expander **`📊 3. Ma trận Tương đồng Hòa tan f1 / f2 (So sánh từng cặp công thức theo US FDA & EMA)`** ở cuối Phân hệ 3.
2. Quan sát cột `Số mốc thời gian (n)` (chỉ tính các mốc dương đến tối đa 1 mốc $> 85\%$) để xác nhận $n \ge 3$.
3. Kiểm tra cột `Đánh giá khác biệt cho IVIVC (FDA)`: nếu mọi cặp đều báo `ĐẠT (Khác biệt rõ rệt: f2 < 50)`, bộ 3 công thức đủ độ phân giải tốc độ giải phóng để thiết lập IVIVC Mức A có độ tin cậy cao ở Phân hệ 4.
4. Nếu thấy `CẢNH BÁO (Quá giống nhau: f2 ≥ 50)`, cân nhắc điều chỉnh môi trường hòa tan (tăng tính phân biệt như giảm chất diện hoạt/thay pH/đổi tốc độ khuấy) hoặc cải biến tỷ lệ polyme tá dược kiểm soát giải phóng.
""",
        "example": r"""
- **Kiểm chứng trên Bộ dữ liệu Mẫu (`compute_f1_f2_matrix(get_demo_dissolution_dict())`):**
  - **Công thức A (Chậm) vs. B (Trung bình):** Cắt 85% còn **$n = 9$** mốc; Chênh lệch TB $= 15.94\%$, $f_1 = 49.66$, **$f_2 = 37.92 < 50 \implies \text{ĐẠT}$**.
  - **Công thức A (Chậm) vs. C (Nhanh):** Cắt 85% còn **$n = 6$** mốc (vì C vượt 85% ở mốc 6 h); Chênh lệch TB $= 34.35\%$, $f_1 = 195.33$, **$f_2 = 21.32 < 50 \implies \text{ĐẠT}$**.
  - **Công thức B (Trung bình) vs. C (Nhanh):** Cắt 85% còn **$n = 6$** mốc; Chênh lệch TB $= 21.29\%$, $f_1 = 69.46$, **$f_2 = 31.98 < 50 \implies \text{ĐẠT}$**.
""",
    },
]


# ==============================================================================
# 3. DỮ LIỆU MỤC E: 28 THUẬT NGỮ CHUYÊN NGÀNH SONG NGỮ TRONG 6 NHÓM
# ==============================================================================

TAB3_GLOSSARY_CATEGORIES: List[str] = [
    "1. Thời gian Hòa tan Trung bình (MDT & ABC)",
    "2. Mô hình Tiệm cận (Weibull, Hill, Wagner)",
    "3. Cơ chế Giải phóng (Peppas, Higuchi, Makoid-Banakar)",
    "4. Nội suy & Hàm ngược (PCHIP & Levy)",
    "5. So sánh Tương đồng Hòa tan (f1, f2 & Pháp quy)",
    "6. Thống kê Khớp & Kiểm soát Chất lượng",
]

TAB3_GLOSSARY_ENTRIES: List[Dict[str, str]] = [
    # --- Nhóm 1: MDT & ABC ---
    {
        "term_vi": "Thời gian Hòa tan Trung bình In Vitro",
        "term_en": "Mean Dissolution Time (In Vitro)",
        "abbr": "MDT_vitro",
        "category": "1. Thời gian Hòa tan Trung bình (MDT & ABC)",
        "definition": "Thời gian trung bình một phân tử dược chất lưu giữ trong dạng bào chế trước khi giải phóng vào môi trường hòa tan; tính không phụ thuộc mô hình bằng ABC / F_last.",
        "role_in_tab3": "Tính bởi compute_mdt_vitro(), hiển thị ở Bảng 1 và truyền sang Phân hệ 4 làm biến X của IVIVC Mức B.",
        "formula_unit": "MDT_vitro = ABC / F_last [h]",
        "example": "Bộ mẫu: CT A = 8.223 h > CT B = 5.513 h > CT C = 2.895 h.",
        "related_topics": "SL3_B1, M3_1",
    },
    {
        "term_vi": "Diện tích Phần bù Giữa Các Đường cong",
        "term_en": "Area Between Curves",
        "abbr": "ABC",
        "category": "1. Thời gian Hòa tan Trung bình (MDT & ABC)",
        "definition": "Phần diện tích hình học nằm phía trên đường cong hòa tan F_diss(t) và bên dưới đường nằm ngang F_last trong khoảng [0, t_last].",
        "role_in_tab3": "Tử số của công thức MDT_vitro trong compute_mdt_vitro() và bảng Hộp trắng MDT.",
        "formula_unit": "ABC = ∫₀^{t_last} [F_last − F_diss(t)] dt [%·h]",
        "example": "Công thức B có F_last = 98.45%, ABC = 542.79 %·h → MDT = 5.513 h.",
        "related_topics": "SL3_B1, M3_1",
    },
    {
        "term_vi": "Độ Hòa tan tại Mẫu Cuối",
        "term_en": "Final Observed Dissolution Extent",
        "abbr": "F_last, F_∞",
        "category": "1. Thời gian Hòa tan Trung bình (MDT & ABC)",
        "definition": "Phần trăm hoạt chất hòa tan quan sát được tại thời điểm lấy mẫu cuối cùng t_last (cắt giới hạn [0, 100%]).",
        "role_in_tab3": "Đóng vai trò mẫu số F_inf trong compute_mdt_vitro() để chuẩn hóa ABC thành MDT_vitro.",
        "formula_unit": "F_last = F_diss(t_last) [%]",
        "example": "Công thức A đạt 92.46% tại t = 24 h; Công thức C đạt 99.86% tại t = 24 h.",
        "related_topics": "SL3_B1, M3_1",
    },
    {
        "term_vi": "Mô-men Hòa tan Bậc nhất Phân đoạn",
        "term_en": "Incremental Dissolution First Moment",
        "abbr": "t_tb · ΔF_diss",
        "category": "1. Thời gian Hòa tan Trung bình (MDT & ABC)",
        "definition": "Tích số giữa trung điểm thời gian khoảng lấy mẫu t_tb = 0.5(t_i + t_{i+1}) và phần trăm giải phóng tăng thêm ΔF_diss trong đoạn đó.",
        "role_in_tab3": "Xuất hiện trong bảng Hộp trắng MDT; tổng cột này luôn bằng tổng cột ΔABC.",
        "formula_unit": "t_tb · ΔF_diss [%·h]",
        "example": "Kiểm tra đối chiếu hai cách tính tích phân trong Expander Hộp trắng.",
        "related_topics": "M3_1",
    },
    {
        "term_vi": "Diện tích Dưới Đường cong Hòa tan",
        "term_en": "Area Under the Dissolution Curve",
        "abbr": "AUC_diss",
        "category": "1. Thời gian Hòa tan Trung bình (MDT & ABC)",
        "definition": "Tích phân hình thang diện tích nằm bên dưới đường cong phần trăm hòa tan F_diss(t) từ 0 đến t_last.",
        "role_in_tab3": "Liên hệ trực tiếp với ABC qua đẳng thức hình chữ nhật: ABC + AUC_diss = F_last · t_last.",
        "formula_unit": "AUC_diss = ∫₀^{t_last} F_diss(t) dt [%·h]",
        "example": "Thường dùng tính Hiệu suất Hòa tan DE% = AUC_diss / (100 · t_last) × 100%.",
        "related_topics": "SL3_B1",
    },
    # --- Nhóm 2: Weibull, Hill, Wagner ---
    {
        "term_vi": "Mô hình Động học Weibull",
        "term_en": "Weibull Dissolution Model (Langenbucher 1972)",
        "abbr": "Weibull",
        "category": "2. Mô hình Tiệm cận (Weibull, Hill, Wagner)",
        "definition": "Hàm phân phối lũy tích mũ kéo giãn 4 tham số (α, β, F_max, T_lag) có tính linh hoạt cao nhất để mô tả gần như mọi dạng đường cong hòa tan.",
        "role_in_tab3": "Mô hình mặc định đứng đầu trên dữ liệu mẫu A/B/C; hỗ trợ giải ngược giải tích sang Đồ thị Levy.",
        "formula_unit": "F(t) = F_max·[1 − exp(−(t − T_lag)^β / α)]",
        "example": "Công thức B đạt Weibull với α=8.50, β=1.20, Fmax=98.99%, AIC=12.56.",
        "related_topics": "SL3_B2, M3_2",
    },
    {
        "term_vi": "Tham số Hình dạng Weibull",
        "term_en": "Weibull Shape Parameter",
        "abbr": "β (Beta)",
        "category": "2. Mô hình Tiệm cận (Weibull, Hill, Wagner)",
        "definition": "Tham số không thứ nguyên quyết định độ cong của đường cong Weibull: β = 1 là bậc 1; β < 1 là dốc đầu parabolic; β > 1 là dạng Sigmoid chữ S.",
        "role_in_tab3": "Hiển thị trong cột 'Tham số ước lượng' của Weibull tại Bảng 2 và liên hệ trực tiếp với cơ chế giải phóng.",
        "formula_unit": "Không thứ nguyên (bounds: 0.1 – 5.0)",
        "example": "β ≈ 1.15–1.25 ở bộ mẫu thể hiện đường cong hơi chữ S có pha trương nở nhẹ.",
        "related_topics": "SL3_B2, SL3_I1",
    },
    {
        "term_vi": "Tham số Tỷ lệ Thời gian Weibull",
        "term_en": "Weibull Scale Parameter",
        "abbr": "α (Alpha)",
        "category": "2. Mô hình Tiệm cận (Weibull, Hill, Wagner)",
        "definition": "Tham số điều chỉnh tốc độ giải phóng theo thời gian trong fn_weibull(); lưu ý α khác với T_d = α^(1/β) (thời điểm đạt 63.2% của F_max).",
        "role_in_tab3": "Ước lượng bởi curve_fit trong biên [0.05, 500.0]; α càng lớn thì thuốc giải phóng càng chậm.",
        "formula_unit": "h^β",
        "example": "CT A (Chậm) α ≈ 17.13 > CT B (TB) α ≈ 8.50 > CT C (Nhanh) α ≈ 3.42.",
        "related_topics": "SL3_B2, M3_2",
    },
    {
        "term_vi": "Mô hình Hill / Sigmoid E_max",
        "term_en": "Hill (Sigmoid Emax) Dissolution Model",
        "abbr": "Hill",
        "category": "2. Mô hình Tiệm cận (Weibull, Hill, Wagner)",
        "definition": "Hàm logistic hyperbol 4 tham số (t₅₀, γ, F_max, T_lag) đặc trưng cho các đường cong hòa tan dạng chữ S đối xứng hoặc viên có vỏ bao tan chậm.",
        "role_in_tab3": "Một trong 6 mô hình tham số trong fit_all_dissolution_models(); giải ngược giải tích được cho Levy.",
        "formula_unit": "F(t) = F_max·(t − T_lag)^γ / [t₅₀^γ + (t − T_lag)^γ]",
        "example": "t₅₀ ≈ 4.48 h biểu thị thời điểm đạt 50% mức hòa tan tối đa F_max.",
        "related_topics": "M3_2, SL3_I1",
    },
    {
        "term_vi": "Mô hình Wagner Bậc 1",
        "term_en": "First-Order Dissolution Model (Wagner)",
        "abbr": "Wagner",
        "category": "2. Mô hình Tiệm cận (Weibull, Hill, Wagner)",
        "definition": "Mô hình giải phóng theo động học bậc 1 với tốc độ giải phóng tỷ lệ thuận với lượng thuốc còn lại chưa tan trong dạng bào chế, đặc trưng bởi hằng số kd.",
        "role_in_tab3": "Mô hình 3 tham số (kd, F_max, T_lag) trong Bảng 2; tương đương Weibull khi β = 1 (α = 1/kd).",
        "formula_unit": "F(t) = F_max·[1 − exp(−kd·(t − T_lag))], kd [h⁻¹]",
        "example": "CT B có kd = 0.1686 h⁻¹, t1/2 hòa tan ≈ ln(2)/0.1686 ≈ 4.11 h.",
        "related_topics": "M3_2, SL3_B2",
    },
    {
        "term_vi": "Thời gian Tiềm tàng Hòa tan & Độ Hòa tan Tối đa",
        "term_en": "Dissolution Lag Time & Asymptotic Maximum",
        "abbr": "T_lag, F_max",
        "category": "2. Mô hình Tiệm cận (Weibull, Hill, Wagner)",
        "definition": "T_lag là khoảng trễ trước khi dược chất bắt đầu giải phóng (tan lớp bao bảo vệ/thấm ướt cốt); F_max là phần trăm hòa tan tiệm cận khi t → ∞.",
        "role_in_tab3": "Có mặt trong Weibull, Hill và Wagner; lưu ý trong code F_max giới hạn ở [40, 105]% và T_lag ở [0, 4.0] h.",
        "formula_unit": "T_lag [h], F_max [%]",
        "example": "Viên bao tan trong ruột có T_lag ≈ 1–2 h trong môi trường pH acid.",
        "related_topics": "M3_2, SL3_I1",
    },
    # --- Nhóm 3: Cơ chế giải phóng ---
    {
        "term_vi": "Mô hình Korsmeyer-Peppas (Luật Lũy thừa)",
        "term_en": "Korsmeyer-Peppas Power Law Model",
        "abbr": "Peppas, K-P",
        "category": "3. Cơ chế Giải phóng (Peppas, Higuchi, Makoid-Banakar)",
        "definition": "Phương trình bán thực nghiệm F = k_KP · t^n mô tả động học giải phóng từ cốt polyme ở giai đoạn đầu (F_diss ≤ 60%) nhằm xác định cơ chế khuếch tán hay trương nở.",
        "role_in_tab3": "Code ưu tiên lọc điểm t>0 và F≤65% để ước lượng n; hiển thị cảnh báo giới hạn ≤ 60% ngay dưới Bảng 2.",
        "formula_unit": "F(t) = min(k_KP · t^n, 100)",
        "example": "Số mũ n = 0.914 ở CT B phản ánh vận chuyển bậc 0 gần Case-II.",
        "related_topics": "SL3_I1, M3_3",
    },
    {
        "term_vi": "Số mũ Khuếch tán Peppas",
        "term_en": "Diffusional Release Exponent",
        "abbr": "n",
        "category": "3. Cơ chế Giải phóng (Peppas, Higuchi, Makoid-Banakar)",
        "definition": "Hệ số mũ thời gian trong Korsmeyer-Peppas chỉ thị cơ chế vật lý chi phối giải phóng thuốc (với viên trụ: 0.45 Fickian, 0.45–0.89 Non-Fickian, 0.89 Case-II).",
        "role_in_tab3": "Chỉ có giá trị chẩn đoán cơ chế khi được khớp trên phần dữ liệu ≤ 60%.",
        "formula_unit": "Không thứ nguyên (bounds: 0.05 – 2.5)",
        "example": "Viên cốt HPMC thường có n ∈ (0.50, 0.85) — cơ chế phối hợp Fickian + trương nở.",
        "related_topics": "SL3_I1, M3_3",
    },
    {
        "term_vi": "Mô hình Khuếch tán Higuchi",
        "term_en": "Higuchi Matrix Diffusion Model (1961)",
        "abbr": "Higuchi",
        "category": "3. Cơ chế Giải phóng (Peppas, Higuchi, Makoid-Banakar)",
        "definition": "Phương trình cơ chế cổ điển 1 tham số mô tả lượng thuốc giải phóng từ cốt trơ không tan/không trương nở tỷ lệ thuận với căn bậc hai thời gian (√t).",
        "role_in_tab3": "Mô hình có ít tham số nhất (p = 1: k_H) trong 6 mô hình; dùng làm chuẩn đối chứng khuếch tán Fickian thuần túy.",
        "formula_unit": "F(t) = min(k_H · √t, 100), k_H [%·h^(-0.5)]",
        "example": "Viên nén khung cốt sáp hoặc ethylcellulose không rã tuân theo Higuchi khi F ≤ 60%.",
        "related_topics": "SL3_I1, M3_3",
    },
    {
        "term_vi": "Mô hình Makoid-Banakar",
        "term_en": "Makoid-Banakar Empirical Model",
        "abbr": "M-B",
        "category": "3. Cơ chế Giải phóng (Peppas, Higuchi, Makoid-Banakar)",
        "definition": "Mô hình 3 tham số mở rộng từ Korsmeyer-Peppas bằng cách nhân thêm thừa số suy giảm mũ e^(−ct) giúp đường cong uốn cong tốt hơn ở giai đoạn giữa.",
        "role_in_tab3": "Khớp rất tốt nếu c nhỏ, nhưng nếu t > t_peak = n/c đường cong có nguy cơ bị giảm xuống ở pha muộn.",
        "formula_unit": "F(t) = clip(k_MB · t^n · e^(−c·t), 0, 105)",
        "example": "Nếu n = 1.03 và c = 0.054 h⁻¹, hàm đạt cực đại ở 19 h rồi đi xuống sau 19 h.",
        "related_topics": "SL3_I2, M3_3",
    },
    {
        "term_vi": "Khuếch tán Fickian & Vận chuyển Case-II",
        "term_en": "Fickian Diffusion vs. Case-II Relaxation Transport",
        "abbr": "Case-I / Case-II",
        "category": "3. Cơ chế Giải phóng (Peppas, Higuchi, Makoid-Banakar)",
        "definition": "Fickian (Case-I) là quá trình khuếch tán bị chi phối bởi tốc độ di chuyển phân tử theo gradien nồng độ; Case-II bị chi phối bởi tốc độ giãn mạch/trương nở mặt phân cách thủy tinh–cao su của polyme.",
        "role_in_tab3": "Cơ sở lý thuyết để giải thích sự khác biệt độ dốc giữa CT A (nhiều polyme) và CT C (ít polyme).",
        "formula_unit": "Trụ: Fickian n≈0.45; Case-II n≈0.89 (bậc 0)",
        "example": "Tăng độ nhớt và hàm lượng HPMC làm dịch chuyển cơ chế từ khuếch tán nhanh sang kiểm soát lớp gel.",
        "related_topics": "SL3_I1",
    },
    # --- Nhóm 4: PCHIP & Levy ---
    {
        "term_vi": "Nội suy Đơn điệu Từng khúc PCHIP",
        "term_en": "Piecewise Cubic Hermite Interpolating Polynomial",
        "abbr": "PCHIP",
        "category": "4. Nội suy & Hàm ngược (PCHIP & Levy)",
        "definition": "Thuật toán nội suy đa thức bậc ba từng đoạn bảo toàn tính đơn điệu tại mỗi khoảng nút, không bao giờ gây vọt lố (overshooting) hay dao động giả như Cubic Spline.",
        "role_in_tab3": "Lựa chọn thứ 7 trong DISS_MODEL_CHOICES; hữu ích làm phương án dự phòng phi tham số cho đường hòa tan 2 pha.",
        "formula_unit": "WSS = 0, R² = 1.0 (AIC = NaN vì p = N_nodes)",
        "example": "Khi viên nén giải phóng 2 pha (IR + ER) khiến Weibull/Hill không khớp được.",
        "related_topics": "SL3_I3, M3_4",
    },
    {
        "term_vi": "Hàm Giải ngược Thời gian Hòa tan",
        "term_en": "Inverse Dissolution Time Function (brentq / Closed-form)",
        "abbr": "t_vitro(p%)",
        "category": "4. Nội suy & Hàm ngược (PCHIP & Levy)",
        "definition": "Phép ánh xạ ngược từ phần trăm hòa tan mục tiêu p% trả về thời điểm t_vitro mà công thức đạt đúng mức hòa tan đó.",
        "role_in_tab3": "Triển khai bởi invert_dissolution_model() tại core/dissolution.py để cung cấp trục X cho Đồ thị Levy ở Phân hệ 4.",
        "formula_unit": "t_vitro(p%) = F_diss⁻¹(p%) [h]",
        "example": "Với Weibull, t_vitro(50%) được tính chính xác bằng công thức giải tích.",
        "related_topics": "M3_4, SL3_A2",
    },
    {
        "term_vi": "Đồ thị Levy (Kết nối Phân hệ 3 → Phân hệ 4)",
        "term_en": "Levy Time-Scaling Plot",
        "abbr": "Levy Plot",
        "category": "4. Nội suy & Hàm ngược (PCHIP & Levy)",
        "definition": "Biểu đồ đối chiếu cặp thời gian t_vivo(p%) từ Giải chập (Phân hệ 2) theo t_vitro(p%) từ Giải ngược Mô hình Hòa tan (Phân hệ 3) ở cùng phân vị p%.",
        "role_in_tab3": "Là lý do sống còn khiến Phân hệ 3 phải khóa một hàm F_diss(t) mượt, đơn điệu và khả nghịch cho từng công thức.",
        "formula_unit": "t_vivo(p%) = a + b · t_vitro(p%)",
        "example": "Nếu mô hình khóa ở Phân hệ 3 bị võng xuống, Đồ thị Levy ở Phân hệ 4 có thể lỗi/mất điểm.",
        "related_topics": "SL3_A2, M3_4",
    },
    # --- Nhóm 5: f1, f2 & Pháp quy ---
    {
        "term_vi": "Hệ số Tương đồng Hòa tan f2",
        "term_en": "Similarity Factor f2 (Moore & Flanner 1996)",
        "abbr": "f2",
        "category": "5. So sánh Tương đồng Hòa tan (f1, f2 & Pháp quy)",
        "definition": "Thước đo biến đổi lôgarit của sai số bình phương trung bình giữa hai đường cong hòa tan, nằm trong thang (0, 100]; giá trị bằng 100 khi hai đường trùng nhau hoàn toàn.",
        "role_in_tab3": "Hiển thị trong Bảng Ma trận f1/f2 (Mục 3); trong IVIVC, yêu cầu f2 < 50 giữa các công thức Chậm/TB/Nhanh.",
        "formula_unit": "f2 = 50·log₁₀{[1 + (1/n)∑(Rt−Tt)²]^−0.5 × 100}",
        "example": "Bộ mẫu IVIVC có f2 = 37.92 (A-B), 21.32 (A-C), 31.98 (B-C) — khác biệt rõ rệt.",
        "related_topics": "SL3_B3, M3_6",
    },
    {
        "term_vi": "Hệ số Khác biệt Hòa tan f1",
        "term_en": "Difference Factor f1",
        "abbr": "f1",
        "category": "5. So sánh Tương đồng Hòa tan (f1, f2 & Pháp quy)",
        "definition": "Tổng giá trị tuyệt đối sai khác giữa Test và Reference chia cho tổng giá trị Reference, nhân 100%; biểu thị sai số phần trăm tương đối trung bình.",
        "role_in_tab3": "Tính song song với f2 trong compute_f1_f2(); tiêu chuẩn tương đồng là 0–15%.",
        "formula_unit": "f1 = [∑|Rt − Tt| / ∑Rt] × 100 [%]",
        "example": "f1 không đối xứng (phụ thuộc việc chọn sản phẩm nào làm mẫu số R_t).",
        "related_topics": "SL3_B3, M3_6",
    },
    {
        "term_vi": "Quy tắc Cắt Mốc 85% (FDA / EMA)",
        "term_en": "85% Dissolution Cutoff Rule (EMA Q&A 3.11)",
        "abbr": "85% Cutoff",
        "category": "5. So sánh Tương đồng Hòa tan (f1, f2 & Pháp quy)",
        "definition": "Quy tắc bắt buộc loại bỏ t = 0 và chỉ giữ lại tối đa 1 mốc thời gian đầu tiên sau khi một trong hai đường cong vượt ngưỡng hòa tan 85% khi tính f1/f2.",
        "role_in_tab3": "Triển khai trực tiếp qua apply_fda_85_cutoff=True trong compute_f1_f2() (core/metrics.py dòng 312–320).",
        "formula_unit": "Ngừng tại index đầu tiên có (R > 85%) hoặc (T > 85%)",
        "example": "So sánh CT A vs CT C chỉ lấy n=6 mốc (vì CT C vượt 85% ở mốc 6 h), không lấy đến 24 h.",
        "related_topics": "SL3_B3, M3_6",
    },
    {
        "term_vi": "Điều kiện Điểm chìm (Sink Condition)",
        "term_en": "Sink Condition",
        "abbr": "Sink",
        "category": "5. So sánh Tương đồng Hòa tan (f1, f2 & Pháp quy)",
        "definition": "Điều kiện thử nghiệm trong cốc hòa tan sao cho thể tích môi trường lớn gấp tối thiểu 3–10 lần thể tích cần thiết để hòa tan bão hòa toàn bộ liều thuốc.",
        "role_in_tab3": "Giả định tiên quyết để tốc độ hòa tan chỉ phản ánh bản chất dạng bào chế chứ không bị nghẽn bởi độ tan bão hòa C_s.",
        "formula_unit": "C_cốc < 10% – 30% độ tan bão hòa C_s",
        "example": "Với thuốc BCS Nhóm II ít tan, cần bổ sung chất diện hoạt (SLS, Tween 80) hoặc dùng USP 4.",
        "related_topics": "SL3_A1",
    },
    {
        "term_vi": "Môi trường Hòa tan Có Ý nghĩa Sinh học",
        "term_en": "Biorelevant & Discriminative Dissolution Media",
        "abbr": "FaSSIF / FeSSIF",
        "category": "5. So sánh Tương đồng Hòa tan (f1, f2 & Pháp quy)",
        "definition": "Môi trường thử hòa tan mô phỏng thành phần muối mật, lecithin, pH và áp suất thẩm thấu dịch tiêu hóa lúc đói (FaSSIF) hoặc lúc no (FeSSIF), có khả năng phân biệt sai khác công thức.",
        "role_in_tab3": "Quyết định chất lượng dữ liệu đầu vào cho Phân hệ 3 và khả năng đạt f2 < 50 giữa các công thức IVIVC.",
        "formula_unit": "pH 1.2 / 4.5 / 6.8 + muối mật sinh lý",
        "example": "Dùng FaSSIF giúp tốc độ hòa tan in vitro của thuốc BCS II phản ánh đúng khả năng hấp thu ở ruột non.",
        "related_topics": "SL3_A1, SL3_A2",
    },
    # --- Nhóm 6: Thống kê khớp ---
    {
        "term_vi": "Tổng Bình phương Phần dư",
        "term_en": "Weighted / Residual Sum of Squares",
        "abbr": "WSS, SSR",
        "category": "6. Thống kê Khớp & Kiểm soát Chất lượng",
        "definition": "Tổng bình phương độ lệch giữa % hòa tan thực nghiệm và dự đoán mô hình trên N điểm đo; trong Phân hệ 3 dùng trọng số đều w=1 nên WSS ≡ SSR.",
        "role_in_tab3": "Hiển thị tại cột 'WSS (SSR)' trong bảng xếp hạng 6 mô hình; đầu vào tính AIC và BIC.",
        "formula_unit": "WSS = SSR = ∑(F_obs,i − F_pred,i)² [%²]",
        "example": "Weibull đạt WSS = 1.42 %², nhỏ hơn ~17 lần so với Makoid-Banakar (24.08 %²) trên CT B.",
        "related_topics": "SL3_I2, M3_5",
    },
    {
        "term_vi": "Tiêu chuẩn Thông tin Akaike & Bayesian",
        "term_en": "Akaike & Bayesian Information Criteria",
        "abbr": "AIC, BIC",
        "category": "6. Thống kê Khớp & Kiểm soát Chất lượng",
        "definition": "Thước đo đánh đổi giữa sai số khớp N·ln(WSS) và hình phạt độ phức tạp tham số (2p cho AIC; p·ln(N) cho BIC); giá trị càng nhỏ mô hình càng tối ưu.",
        "role_in_tab3": "AIC là tiêu chí chính để fit_all_dissolution_models() tự động chọn mô hình tối ưu ('AIC nhỏ nhất').",
        "formula_unit": "AIC = N·ln(WSS) + 2p ; BIC = N·ln(WSS) + p·ln(N)",
        "example": "Cần đọc song song AIC_c = AIC + 2p(p+1)/(N−p−1) khi số mốc lấy mẫu N ≤ 8.",
        "related_topics": "SL3_I2, M3_5",
    },
    {
        "term_vi": "Hệ số Xác định Hiệu chỉnh",
        "term_en": "Adjusted Coefficient of Determination",
        "abbr": "R²_adj",
        "category": "6. Thống kê Khớp & Kiểm soát Chất lượng",
        "definition": "Hệ số xác định R² đã hiệu chỉnh theo bậc tự do (N − p − 1) để tránh việc thêm tham số vô ích vẫn làm R² tăng giả tạo.",
        "role_in_tab3": "Hiển thị dưới tên cột 'R² hiệu chỉnh' trong Bảng Xếp hạng 6 mô hình.",
        "formula_unit": "R²_adj = 1 − [(1 − R²)(N − 1)/(N − p − 1)]",
        "example": "Weibull đạt R²_adj = 0.99987; các mô hình phù hợp tốt thường có R²_adj > 0.99.",
        "related_topics": "SL3_I2, M3_5",
    },
    {
        "term_vi": "Hội tụ Không Đạt / Chạm Biên Tham số",
        "term_en": "Optimization Bound Saturation",
        "abbr": "Bound Hit",
        "category": "6. Thống kê Khớp & Kiểm soát Chất lượng",
        "definition": "Hiện tượng tham số ước lượng bởi scipy.optimize.curve_fit bị dính cứng vào giới hạn trên hoặc giới hạn dưới đã cài đặt trước (như Fmax = 105.00% hoặc Tlag = 4.00 h).",
        "role_in_tab3": "Dấu hiệu cảnh báo cấu trúc mô hình chưa tương thích tự nhiên với dữ liệu thực nghiệm, cần soi đồ thị và cân nhắc mô hình khác.",
        "formula_unit": "Ví dụ: Fmax = 105.00% (Hill trên CT B)",
        "example": "Trong CT B mẫu, Hill ép Fmax chạm trần 105% còn Weibull giữ Fmax tự nhiên ở 98.99%.",
        "related_topics": "SL3_I2, M3_2",
    },
]


# ==============================================================================
# 4. DỮ LIỆU MỤC F: 8 CHỦ ĐỀ TỰ HỌC (CƠ BẢN -> TRUNG CẤP -> NÂNG CAO)
# ==============================================================================

TAB3_SELF_LEARNING_TOPICS: List[Dict[str, Any]] = [
    {
        "id": "SL3_B1",
        "level": "1. Cơ bản (Basic)",
        "title": "Bài B1: Thời gian Hòa tan Trung bình (MDT_vitro) & Ý nghĩa Hình học của Diện tích Phần bù ABC",
        "objectives": [
            "Giải thích được ý nghĩa của Thời gian Hòa tan Trung bình (MDT_vitro) như một thông số tóm tắt tốc độ giải phóng không phụ thuộc mô hình.",
            "Diễn giải được ý nghĩa hình học của Diện tích Phần bù ABC trên đồ thị % Hòa tan – Thời gian và mối quan hệ nghịch với tốc độ giải phóng.",
            "Tính toán được MDT_vitro từ ABC và độ hòa tan cuối kỳ F_last theo công thức tích phân hình thang.",
            "Kiểm chứng được sự tương đương giữa tổng mô-men t_tb·ΔF_diss và tổng diện tích phần bù ΔABC trên bảng Hộp trắng MDT tại Phân hệ 3.",
        ],
        "prerequisites": "Kiến thức cơ bản về tích phân hình thang (đã học ở Phân hệ 2 với AUC/MRT).",
        "theory": r"""
- Khi đánh giá dạng bào chế giải phóng kéo dài, chỉ nhìn vào điểm phần trăm hòa tan tại một giờ cụ thể (ví dụ `%F tại 4 h`) không phản ánh được toàn bộ tiến trình giải phóng. **$MDT_{vitro}$** là kỳ vọng thống kê của thời gian hòa tan, tương tự vai trò của $MRT$ trong dược động học.
- Về mặt hình học: Trên hình chữ nhật có chiều cao $F_{last}$ (độ hòa tan ở mẫu cuối) và chiều rộng $t_{last}$, phần diện tích nằm **bên dưới** đường cong hòa tan là $AUC_{diss}$, còn phần diện tích **khuyết nằm phía trên** đường cong tới đường $F_{last}$ chính là **$ABC$ (*Area Between Curves*)**.
- Thuốc giải phóng càng chậm, đường cong nằm càng thấp $\implies$ phần khuyết $ABC$ phía trên càng lớn $\implies MDT_{vitro} = ABC / F_{last}$ càng dài.
""",
        "equations": r"""
$$ABC = \int_0^{t_{last}} \left[F_{last} - F_{diss}(t)\right] dt = \sum_{i} \left(F_{last} - \frac{F_i + F_{i+1}}{2}\right)\Delta t_i \quad \Big| \quad MDT_{vitro} = \frac{ABC}{F_{last}}\ [\text{h}]$$
""",
        "diagram_type": "tab3_mdt_abc",
        "practical_example": r"""
- **Quan sát Bảng 1 của Phân hệ 3 trên 3 công thức mẫu:**
  - `Công thức A (Chậm)`: $ABC = 760.26\text{ \%}\cdot\text{h}$, $F_{last} = 92.46\% \implies MDT_{vitro} = \mathbf{8.223\text{ h}}$.
  - `Công thức B (Trung bình)`: $ABC = 542.79\text{ \%}\cdot\text{h}$, $F_{last} = 98.45\% \implies MDT_{vitro} = \mathbf{5.513\text{ h}}$.
  - `Công thức C (Nhanh)`: $ABC = 289.07\text{ \%}\cdot\text{h}$, $F_{last} = 99.86\% \implies MDT_{vitro} = \mathbf{2.895\text{ h}}$.
- Mở Expander Hộp trắng MDT của `Công thức B` để thấy mọi giá trị `ΔF_diss (%) ≥ 0` và tổng `t_tb · ΔF_diss` bằng chính xác tổng `ΔABC (%·h)`.
""",
        "key_takeaways": [
            "Đường hòa tan càng nằm thấp (giải phóng chậm) thì ABC càng lớn và MDT_vitro càng lớn.",
            "MDT_vitro = ABC / F_last hoàn toàn không phụ thuộc mô hình (Model-Independent), trừ khi đường cong bị giảm ngược (ΔF_diss < 0).",
            "Giá trị MDT_vitro của Phân hệ 3 sẽ nối thẳng với MRT_oral / MAT_vivo ở Phân hệ 4 để lập IVIVC Mức B.",
        ],
        "quiz": {
            "question": "Giả sử hai công thức X và Y đều đạt 100% hòa tan tại t = 24 h. Công thức X giải phóng chậm hơn nên đường cong X luôn nằm thấp hơn đường cong Y trong khoảng 0–24 h. Nhận định nào đúng?",
            "options": [
                "A. Công thức X có ABC nhỏ hơn và MDT_vitro nhỏ hơn Y.",
                "B. Công thức X có phần diện tích trống phía trên (ABC) lớn hơn và MDT_vitro lớn hơn Y.",
                "C. Hai công thức có cùng MDT_vitro vì đều đạt 100% tại 24 h.",
                "D. MDT_vitro của X không xác định vì X giải phóng chậm.",
            ],
            "correct_idx": 1,
            "explanation": "Chính xác! Vì đường cong X nằm thấp hơn nên khoảng trống bên dưới đường ngang 100% (ABC) lớn hơn, dẫn tới MDT_vitro = ABC / F_last của X lớn hơn Y.",
        },
        "references_and_next": {
            "refs": "Podczeck (1993); Costa & Sousa Lobo (2001); core/dissolution.py::compute_mdt_vitro.",
            "next_topic_id": "SL3_B2",
            "next_topic_title": "Bài B2: Ba Mô hình Tiệm cận Cốt lõi — Weibull, Hill & Wagner Bậc 1",
        },
    },
    {
        "id": "SL3_B2",
        "level": "1. Cơ bản (Basic)",
        "title": "Bài B2: Ba Mô hình Tiệm cận Toàn miền — Weibull, Hill (Sigmoid) & Wagner Bậc 1",
        "objectives": [
            "Xác định được cấu trúc chung gồm tiệm cận ngang F_max và thời gian tiềm tàng T_lag của 3 mô hình toàn miền: Weibull, Hill và Wagner Bậc 1.",
            "Phân biệt được vai trò toán học và hình thái đường cong của các cặp tham số (α, β) ở Weibull, (t50, γ) ở Hill và k_d ở Wagner Bậc 1.",
            "Chứng minh được sự suy biến của phương trình Weibull về động học bậc 1 Wagner khi tham số hình dạng β = 1.",
            "Đánh giá được độ phù hợp của các mô hình tiệm cận trên Bảng Xếp hạng Phân hệ 3 thông qua chỉ số AIC và dấu hiệu chạm biên tham số (như F_max = 105%).",
        ],
        "prerequisites": "Bài B1 và kiến thức hàm mũ – hàm Sigmoid cơ bản.",
        "theory": r"""
- Trong 6 phương trình của Phân hệ 3, chỉ có **3 phương trình sở hữu tiệm cận ngang $F_{max}$** phản ánh việc viên thuốc giải phóng bão hòa ở cuối quá trình: **Weibull**, **Hill** và **Wagner Bậc 1**.
- **Wagner Bậc 1** mô tả sự suy giảm tốc độ giải phóng tỷ lệ bậc 1 với lượng thuốc còn lại ($F_{max}[1 - e^{-k_d (t-T_{lag})}]$). Độ dốc luôn lớn nhất ngay sau $T_{lag}$ và giảm dần đơn điệu — **không tạo được hình chữ S**.
- **Hill ($E_{max}$ Sigmoid)** có độ dốc đối xứng quanh điểm $t_{50}$ (thời điểm giải phóng $50\%$ của $F_{max}$) với độ dốc điều chỉnh bởi $\gamma > 1$.
- **Weibull** là hàm tổng quát bao trùm Wagner: khi $\beta = 1$, Weibull trùng hệt Wagner với $k_d = 1/\alpha$; khi $\beta < 1$ đường cong vọt rất nhanh ở pha đầu; khi $\beta > 1$ đường cong uốn mềm dạng chữ S có điểm uốn bất đối xứng.
""",
        "equations": r"""
$$\text{Weibull: } F_{max}\left[1 - e^{-(t-T_{lag})^\beta / \alpha}\right] \quad \Big| \quad \text{Hill: } F_{max}\frac{(t-T_{lag})^\gamma}{t_{50}^\gamma + (t-T_{lag})^\gamma} \quad \Big| \quad \text{Wagner: } F_{max}\left[1 - e^{-k_d(t-T_{lag})}\right]$$
""",
        "diagram_type": "tab3_six_models",
        "practical_example": r"""
- **So sánh trực tiếp trên `Công thức B` của ứng dụng:**
  - Đường thực nghiệm hơi có dạng S nhẹ ($\beta = 1.20$), nên **Wagner Bậc 1** (bị ép $\beta=1$) hơi lệch ở pha đầu và pha giữa ($AIC = 49.11$).
  - **Hill** bị đối xứng quá mức quanh $t_{50}$, làm `Fmax` phải kéo vọt lên chạm trần biên `105.00%` ($AIC = 54.16$).
  - **Weibull** với $\beta = 1.201$ khớp vừa vặn toàn miền với `Fmax = 98.99%` và đạt **$AIC = 12.56$**.
""",
        "key_takeaways": [
            "Weibull, Hill và Wagner là 3 mô hình có tiệm cận ngang F_max tự nhiên và giải ngược được bằng công thức đóng.",
            "Khi β = 1, mô hình Weibull thu gọn chính xác về mô hình Wagner bậc 1.",
            "Luôn kiểm tra xem Fmax hoặc Tlag có bị dính chặt vào giới hạn biên (105% hoặc 4.0 h) trong bảng xếp hạng hay không.",
        ],
        "quiz": {
            "question": "Khi giá trị tham số hình dạng β của mô hình Weibull bằng đúng 1.0 (β = 1), phương trình Weibull trở thành mô hình nào sau đây?",
            "options": [
                "A. Mô hình Higuchi (√t).",
                "B. Mô hình Wagner Bậc 1 với kd = 1 / α.",
                "C. Mô hình Korsmeyer-Peppas bậc 0.",
                "D. Nội suy PCHIP.",
            ],
            "correct_idx": 1,
            "explanation": "Đúng! Thay β = 1 vào exp(-(t - T_lag)^β / α) ta thu được exp(-(t - T_lag)/α) — chính xác là động học bậc 1 Wagner với hằng số tốc độ kd = 1/α.",
        },
        "references_and_next": {
            "refs": "Langenbucher (1972); Costa & Sousa Lobo (2001).",
            "next_topic_id": "SL3_B3",
            "next_topic_title": "Bài B3: Hệ số f1, f2 & Điểm Khác biệt Sinh tử giữa Tương đồng Lô và Thiết lập IVIVC",
        },
    },
    {
        "id": "SL3_B3",
        "level": "1. Cơ bản (Basic)",
        "title": "Bài B3: Ma trận Hệ số f1, f2, Quy tắc Cắt 85% & Hai Ngữ cảnh Pháp quy Trái ngược",
        "objectives": [
            "Giải thích được ý nghĩa định lượng của hệ số khác biệt f1 và hệ số tương đồng f2 trong so sánh hai đường cong hòa tan.",
            "Áp dụng được quy tắc loại mốc t = 0 và cắt tại tối đa 1 điểm vượt ngưỡng 85% khi tính f1, f2 nhằm tránh tăng f2 giả tạo ở vùng bão hòa.",
            "Phân biệt được hai mục tiêu pháp quy đối nghịch của chỉ số f2: chứng minh tương đồng lô/generic (f2 ≥ 50) với chứng minh khả năng phân biệt công thức để lập IVIVC (f2 < 50).",
            "Đánh giá được trạng thái đạt chuẩn phân biệt công thức trên Ma trận f1/f2 tại Phân hệ 3 cho bộ 3 công thức mẫu.",
        ],
        "prerequisites": "Bài B1.",
        "theory": r"""
- Hai chỉ số kinh điển của Moore & Flanner (1996) — được US FDA & EMA chuẩn hóa:
  - **$f_1$ (*Difference Factor*):** Đo sai số tương đối tuyệt đối trung bình (%) so với đường chuẩn $R_t$.
  - **$f_2$ (*Similarity Factor*):** Đo độ tương đồng đối xứng trên thang $0–100$. Khi độ lệch $RMSE$ bình quân giữa $R$ và $T$ đúng bằng $10\%$, $f_2 \approx \mathbf{50}$.
- **Tại sao không được tính các mốc $> 85\%$ vào $f_2$?** Khi hai viên đều giải phóng gần hết ($95–100\%$), khoảng cách $|R_t - T_t|$ gần $0$. Đưa thêm nhiều mốc ở vùng bão hòa sẽ kéo giảm $RMSE$ giả tạo và đẩy $f_2 \ge 50$ ngay cả khi tốc độ giải phóng ban đầu khác nhau! Do đó mã nguồn chỉ giữ **tối đa 1 điểm đầu tiên khi một trong hai đường vượt $85\%$** (bỏ $t=0$).
- **Phân biệt hai mục tiêu đối nghịch:** Trong Phân hệ 3 để xây dựng **IVIVC Mức A**, ta cần các công thức Chậm, Trung bình, Nhanh **khác biệt rõ rệt tốc độ giải phóng** $\implies$ cột đánh giá tại Phân hệ 3 chấm **ĐẠT khi $f_2 < 50$** (ngược với bài toán Generic vs. Innovator cần $f_2 \ge 50$).
""",
        "equations": r"""
$$f_1 = \frac{\sum_{t=1}^n |R_t - T_t|}{\sum_{t=1}^n R_t} \times 100 \quad ; \quad f_2 = 50\log_{10}\left\{\left[1 + \frac{1}{n}\sum_{t=1}^n(R_t - T_t)^2\right]^{-0.5} \times 100\right\}$$
""",
        "diagram_type": "tab3_f1_f2",
        "practical_example": r"""
- **Kiểm tra Ma trận f1/f2 trong Phân hệ 3 (bộ mẫu A, B, C):**
  - Cặp `A vs. B` dùng $n=9$ mốc ($f_2 = 37.92 < 50$); cặp `A vs. C` và `B vs. C` tự động cắt còn **$n=6$** mốc (vì CT C vượt 85% tại mốc $6\text{ h}$), cho $f_2 = 21.32$ và $31.98$. Cả 3 cặp đều **ĐẠT khác biệt rõ rệt cho IVIVC**.
""",
        "key_takeaways": [
            "Luôn loại bỏ mốc t = 0 và chỉ lấy tối đa 1 mốc vượt 85% khi tính f1, f2.",
            "So sánh tương đồng 2 lô/generic: Cần f2 ≥ 50 và f1 ≤ 15%.",
            "Chọn bộ 3 công thức Chậm–TB–Nhanh để xây dựng IVIVC (Phân hệ 3): Cần f2 < 50 (hoặc ΔTB ≥ 10%).",
        ],
        "quiz": {
            "question": "Trong bảng Ma trận f1/f2 của Phân hệ 3, khi so sánh Công thức A (Chậm) với Công thức C (Nhanh) để chọn làm bộ công thức xây dựng IVIVC, kết quả nào là MONG MUỐN theo khuyến nghị US FDA (1997)?",
            "options": [
                "A. f2 = 85 (≥ 50) để chứng tỏ hai công thức giống nhau hoàn toàn.",
                "B. f2 = 21.32 (< 50), chứng tỏ tốc độ giải phóng phân tách rõ rệt giữa Chậm và Nhanh.",
                "C. Phải lấy đủ cả 12 mốc đến tận 24 h kể cả khi C đã tan 99% từ giờ thứ 8.",
                "D. Chỉ số f1 phải bằng đúng 0%.",
            ],
            "correct_idx": 1,
            "explanation": "Chính xác! Để xây dựng tương quan IVIVC có ý nghĩa dự đoán trên dải tốc độ rộng, các công thức Chậm/TB/Nhanh bắt buộc phải khác biệt nhau (f2 < 50), trái ngược với bài toán tương đương in vitro của thuốc generic (f2 ≥ 50).",
        },
        "references_and_next": {
            "refs": "Moore & Flanner (1996); US FDA SUPAC-MR / IVIVC Guidance (1997); EMA (2010).",
            "next_topic_id": "SL3_I1",
            "next_topic_title": "Bài I1: Chẩn đoán Cơ chế Giải phóng Vật lý bằng Korsmeyer-Peppas, Higuchi & Số mũ n",
        },
    },
    {
        "id": "SL3_I1",
        "level": "2. Trung cấp (Intermediate)",
        "title": "Bài I1: Chẩn đoán Cơ chế Giải phóng Dược chất — Higuchi, Korsmeyer-Peppas & Ý nghĩa Số mũ n",
        "objectives": [
            "Phân loại được 3 cơ chế giải phóng vật lý (khuếch tán Fickian, vận chuyển bất thường Non-Fickian và Case-II bậc 0) dựa trên giá trị số mũ n của mô hình Korsmeyer–Peppas.",
            "Giải thích được cơ sở vật lý giới hạn phạm vi nghiệm đúng của mô hình Higuchi và Korsmeyer–Peppas trong vùng F_diss ≤ 60%.",
            "Diễn giải được cách Phân hệ 3 tách tập điểm ≤ 65% để ước lượng tham số nhưng vẫn chấm điểm WSS/AIC trên toàn miền nhằm tránh chọn nhầm mô hình không có tiệm cận.",
            "Sử dụng được kết quả số mũ n trên Bảng Xếp hạng Phân hệ 3 để giải thích cơ chế giải phóng của Công thức B mà không dùng hàm lũy thừa để khóa toàn miền.",
        ],
        "prerequisites": "Bài B2 và kiến thức bào chế viên nén giải phóng kéo dài (cốt trơ, cốt thân nước).",
        "theory": r"""
- Hai mô hình cơ chế kinh điển có lịch sử lâu đời trong công nghệ bào chế:
  1. **Higuchi (1961):** Xuất phát từ định luật Fick I cho cốt trơ không rã; giả định mặt ranh giới giải phóng di chuyển vào sâu bên trong và nồng độ môi trường là điểm chìm. Đường cong tỷ lệ với $\sqrt{t}$.
  2. **Korsmeyer-Peppas (1983):** Là dạng tổng quát hóa $F_{diss}(t) = k_{KP}\,t^n$, dùng số mũ $n$ để định lượng mức độ đóng góp giữa **khuếch tán Fickian** và **trương nở/ăn mòn polyme**.
- **Giới hạn nghiệm đúng $F_{diss}(t) \le 60\%$:** Các nghiệm chuỗi vô hạn của phương trình vi phân Fick trong hình học trụ/phẳng chỉ có thể xấp xỉ bằng đơn thức $k \cdot t^n$ ở $60\%$ lượng thuốc đầu tiên. Do $t^n$ tiến ra $+\infty$, trong `fit_all_dissolution_models()`, thuật toán chỉ dùng các điểm có `f <= 65%` (nếu có $\ge 3$ điểm) để ước lượng $(k_{KP}, n)$, nhưng khi đánh giá `WSS/AIC` toàn đường cong thì hàm đụng trần cứng $100\%$.
""",
        "equations": r"""
$$\text{Higuchi: } F_{diss}(t) = k_H \sqrt{t} \quad \Big| \quad \text{Korsmeyer-Peppas: } F_{diss}(t) = k_{KP} \cdot t^n \quad \left(F_{diss} \le 60\%\right)$$
$$\text{Viên nén trụ: } n \le 0.45\ \text{(Fickian)} \quad ; \quad 0.45 < n < 0.89\ \text{(Anomalous)} \quad ; \quad n \approx 0.89\ \text{(Case-II bậc 0)}$$
""",
        "diagram_type": "tab3_mechanisms",
        "practical_example": r"""
- **Kiểm chứng trên `Công thức B` của Phân hệ 3:**
  - Khi nhìn bảng xếp hạng, **Korsmeyer-Peppas** chỉ đứng hạng #5 ($AIC = 84.45, WSS = 487.17$) và **Higuchi** đứng hạng #6 ($AIC = 85.78, WSS = 629.47$), nhưng giá trị $n = 0.914$ của Korsmeyer-Peppas lại cho thông tin cực giá trị: công thức B giải phóng gần với **động học bậc 0 / Case-II**, lý giải vì sao tham số Weibull đạt $\beta = 1.20 > 1$.
""",
        "key_takeaways": [
            "Dùng Korsmeyer-Peppas và Higuchi để giải thích CƠ CHẾ giải phóng ở giai đoạn đầu ≤ 60%, không dùng để dự đoán toàn đồ thị IVIVC.",
            "Ngưỡng số mũ n phụ thuộc vào hình học dạng bào chế (Trụ: 0.45–0.89; Màng phẳng: 0.50–1.00; Hình cầu: 0.43–0.85).",
            "Bảng xếp hạng toàn đồ thị tất yếu phạt nặng Peppas/Higuchi vì chúng không có tiệm cận ngang F_max.",
        ],
        "quiz": {
            "question": "Một viên nén cốt HPMC hình trụ có kết quả khớp Korsmeyer-Peppas ở đoạn F_diss ≤ 60% thu được n = 0.65. Cơ chế giải phóng chi phối là gì và có nên chọn Korsmeyer-Peppas truyền sang Phân hệ 4 làm hàm toàn miền không?",
            "options": [
                "A. Khuếch tán Fickian thuần túy; rất nên chọn truyền sang Phân hệ 4.",
                "B. Vận chuyển bất thường (Non-Fickian: phối hợp khuếch tán qua gel & trương nở/ăn mòn polyme); KHÔNG nên chọn làm hàm toàn miền vì không có tiệm cận ngang ở pha cuối.",
                "C. Giải phóng bùng phát tức thời; nên chọn thay cho Weibull.",
                "D. Không có ý nghĩa vật lý nào.",
            ],
            "correct_idx": 1,
            "explanation": "Đúng! 0.45 < n = 0.65 < 0.89 là vận chuyển Non-Fickian điển hình của viên nén cốt HPMC, nhưng để truyền sang Phân hệ 4 toàn miền 0–24 h cần chọn mô hình có tiệm cận như Weibull/Hill/Wagner hoặc PCHIP.",
        },
        "references_and_next": {
            "refs": "Higuchi (1961); Korsmeyer et al. (1983); Ritger & Peppas (1987); tabs/tab3_dissolution.py.",
            "next_topic_id": "SL3_I2",
            "next_topic_title": "Bài I2: Makoid-Banakar & Bộ Chỉ số Chọn Mô hình (WSS, R²_adj, AIC, BIC, AICc)",
        },
    },
    {
        "id": "SL3_I2",
        "level": "2. Trung cấp (Intermediate)",
        "title": "Bài I2: Phân tích Rủi ro Mô hình Makoid-Banakar & Tiêu chuẩn Lựa chọn AIC / BIC / AICc",
        "objectives": [
            "Tính toán được thời điểm cực đại t_peak = n/c của mô hình Makoid–Banakar để phát hiện nguy cơ đường cong võng xuống ở pha cuối.",
            "So sánh được mức phạt độ phức tạp tham số giữa các tiêu chuẩn AIC, BIC và AICc để lý giải vì sao không chọn mô hình chỉ dựa trên R².",
            "Đánh giá được chất lượng khớp mô hình trên Bảng Xếp hạng Phân hệ 3 thông qua AIC/BIC và kiểm tra hiện tượng tham số chạm giới hạn biên.",
            "Quyết định được việc loại bỏ mô hình Makoid–Banakar khỏi lựa chọn khóa sang Phân hệ 4 khi t_peak < t_last.",
        ],
        "prerequisites": "Bài B2 và Bài I1.",
        "theory": r"""
- **1. Đặc tính hai mặt của Makoid-Banakar ($k_{MB} t^n e^{-c t}$):** Khi nhân thêm thừa số suy giảm $e^{-ct}$ ($c > 0$) vào phương trình lũy thừa, đường cong uốn cong tự nhiên và khớp rất tốt ở giai đoạn đầu – giữa. Tuy nhiên, đạo hàm $\frac{dF}{dt} = k_{MB} t^{n-1} e^{-ct}(n - c t)$ đổi dấu từ dương sang âm tại **$t_{peak} = n / c$**. Nếu $t_{last} > n/c$, đường mô hình **chúc đầu đi xuống**! Vì vậy khi $c = 0$, Makoid-Banakar suy biến về Korsmeyer-Peppas.
- **2. Chọn mô hình theo $AIC$ vs. $BIC$ vs. $AIC_c$:**
  - Mã nguồn `compute_gof_metrics()` dùng `AIC = N·ln(WSS) + 2p` và `BIC = N·ln(WSS) + p·ln(N)`.
  - Với $N \ge 8$, $BIC$ phạt thêm tham số nặng hơn $AIC$. Nếu chỉ có $N = 6–8$ mốc hòa tan, tiêu chuẩn $AIC_c = AIC + \frac{2p(p+1)}{N-p-1}$ đặc biệt hữu ích để tránh mô hình 4 tham số (Weibull, Hill) thắng giả tạo mô hình 3 tham số (Wagner) do ít điểm.
""",
        "equations": r"""
$$\text{Cực đại Makoid-Banakar: } \frac{d}{dt}\left(k_{MB} t^n e^{-c t}\right) = 0 \implies t_{peak} = \frac{n}{c}\ [\text{h}]$$
$$AIC = N \ln(WSS) + 2p \quad ; \quad BIC = N \ln(WSS) + p \ln(N) \quad ; \quad AIC_c = AIC + \frac{2p(p+1)}{N - p - 1}$$
""",
        "diagram_type": "tab3_six_models",
        "practical_example": r"""
- **Kiểm chứng trên `Công thức B` ($N = 13$):**
  - `Makoid-Banakar`: $n = 1.029$, $c = 0.0543\text{ h}^{-1} \implies t_{peak} = 1.029 / 0.0543 = 18.95\text{ h} < 24\text{ h}$, dẫn tới sai số $WSS = 24.08$ tăng lên ở vùng $20–24\text{ h}$, xếp sau `Weibull` ($AIC = 12.56$ vs. $47.36$).
  - Đồng thời để ý `Hill` trên `CT B` có `Fmax = 105.000` (dính đúng cận trên `105.0` của `bounds`), chứng tỏ `Hill` không khớp tự nhiên bằng `Weibull`.
""",
        "key_takeaways": [
            "Luôn tính nhẩm t_peak = n/c trước khi chấp nhận mô hình Makoid-Banakar cho vùng thời gian dài.",
            "AIC ưu tiên mô hình có sai số WSS thấp và ít tham số; BIC phạt tham số nặng hơn AIC khi N ≥ 8.",
            "Không bao giờ chọn mô hình chỉ dựa vào R² vì R² không phạt việc tăng số tham số p.",
        ],
        "quiz": {
            "question": "Trên bảng kết quả một công thức thử đến t = 24 h, mô hình Makoid-Banakar cho n = 0.90 và c = 0.06 h⁻¹. Hiện tượng gì xảy ra ở đồ thị mô hình từ giờ thứ 15 đến giờ thứ 24?",
            "options": [
                "A. Đường cong tiến thẳng lên 100% ở giờ 15.",
                "B. Vì t_peak = n / c = 0.90 / 0.06 = 15.0 h, từ 15 h đến 24 h đường cong Makoid-Banakar bị võng đi xuống (đạo hàm âm), không phù hợp để giải ngược cho Levy.",
                "C. Mô hình trở thành đường thẳng bậc 0.",
                "D. Không có hiện tượng gì bất thường.",
            ],
            "correct_idx": 1,
            "explanation": "Chính xác! Khi t > n/c = 15 h, thừa số suy giảm exp(-ct) lấn át t^n khiến đường hòa tan dự đoán bị giảm ngược phi vật lý và mất tính đơn điệu.",
        },
        "references_and_next": {
            "refs": "Burnham & Anderson (2002); Costa & Sousa Lobo (2001); core/metrics.py.",
            "next_topic_id": "SL3_I3",
            "next_topic_title": "Bài I3: Nội suy Đơn điệu PCHIP vs. Cubic Spline & Khóa Mô hình Hòa tan Đa pha",
        },
    },
    {
        "id": "SL3_I3",
        "level": "2. Trung cấp (Intermediate)",
        "title": "Bài I3: Nội suy Đơn điệu Từng khúc PCHIP — Khi nào Cần Khóa PCHIP Thay Mô hình Tham số?",
        "objectives": [
            "Giải thích được ưu thế bảo toàn tính đơn điệu và không vọt lố của nội suy PCHIP so với Cubic Spline giữa các mốc thời gian thưa.",
            "Diễn giải được bước chiếu đơn điệu `cummax` và cắt ngưỡng `[0, f_mono,last]` khi dữ liệu hòa tan thực nghiệm có dao động sụt lún nhẹ.",
            "Phân biệt được trường hợp nên chuyển sang khóa Nội suy đơn điệu PCHIP (đường cong đa pha có R²_adj của 6 mô hình tham số kém) với trường hợp nên giữ mô hình tham số trơn.",
            "Thực hiện được thao tác chuyển đổi Mô hình cho công thức sang Nội suy đơn điệu PCHIP tại Phân hệ 3 để bảo toàn tính đơn điệu cho Đồ thị Levy.",
        ],
        "prerequisites": "Bài B2 và Bài I2.",
        "theory": r"""
- Với viên nén **giải phóng hai pha (*Biphasic Release*: 1 lớp giải phóng nhanh ban đầu + 1 pha trễ hoặc giải phóng kéo dài thứ hai)**, đường cong thực nghiệm có hai bậc thang/hai độ dốc khác biệt nên mọi phương trình đơn điệu đơn pha như Weibull, Hill hay Wagner đều khớp kém.
- Khi đó lựa chọn thứ 7 — **`Nội suy đơn điệu PCHIP`** — cung cấp một hàm liên tục $C^1$ (trơn đạo hàm bậc nhất) đi qua đúng các điểm nút $(t_u, f_{mono})$ với tính chất **không bao giờ vọt lố (*no overshooting*)** giữa hai mốc đo.
- Tuy nhiên, nếu dữ liệu đầu vào có nhiễu thực nghiệm đáng kể (CV lớn), PCHIP ép đường cong đi sát mọi điểm nhiễu nên đạo hàm $dF_{diss}/dt$ (tốc độ giải phóng tức thời truyền sang tích chập Phân hệ 5–7) sẽ gồ ghề hơn so với mô hình tham số trơn.
""",
        "equations": r"""
$$f_{mono,i} = \max_{0 \le j \le i} F_{obs}(t_j) \quad ; \quad F_{PCHIP}(t) = \operatorname{clip}\left(\mathcal{P}_{PCHIP}(t;\ t_u, f_{mono}),\ 0,\ f_{mono,last}\right)$$
""",
        "diagram_type": "tab3_inversion",
        "practical_example": r"""
- **Tình huống thực hành:** Nếu một công thức thử nghiệm của bạn có 2 pha giải phóng khiến $R^2_{adj}$ của cả Weibull và Hill đều tụt xuống $< 0.96$, hãy mở danh sách chọn `Mô hình cho [công thức]` và chuyển sang **`Nội suy đơn điệu PCHIP`**; ngay lập tức đường cong liền nét trên biểu đồ chính sẽ bám khít thực nghiệm mà vẫn giữ tính đơn điệu cho Đồ thị Levy.
""",
        "key_takeaways": [
            "PCHIP bảo toàn tính đơn điệu tuyệt đối và không bao giờ vọt lố qua 100% như Cubic Spline.",
            "Trong Ranking Table, PCHIP có WSS=0, R²=1, AIC=NaN để không cạnh tranh với mô hình tham số.",
            "Chỉ chọn PCHIP khi 6 mô hình tham số thất bại (ví dụ đường cong giải phóng đa pha) và dữ liệu ít nhiễu.",
        ],
        "quiz": {
            "question": "Đối với viên nén giải phóng hai pha (Biphasic / Pulsatile Release) khiến cả 6 mô hình tham số đơn pha (Weibull, Hill, Wagner...) đều khớp kém, khi nào nên chọn nội suy đơn điệu từng khúc (PCHIP) và vì sao tính chất đơn điệu không giảm, không vọt lố qua 100% của PCHIP lại quan trọng với IVIVC?",
            "options": [
                "A. Chọn PCHIP khi 6 mô hình tham số không mô tả được đường cong đa pha và dữ liệu ít nhiễu; tính đơn điệu và không vọt lố bảo đảm giải ngược đơn trị trên Đồ thị Levy (Phân hệ 4) và tốc độ giải phóng không âm khi tích chập (Phân hệ 5–7).",
                "B. Chọn PCHIP cho mọi bộ dữ liệu ngay cả khi nhiễu đo rất lớn vì PCHIP luôn có AIC nhỏ nhất.",
                "C. Không cần bảo toàn tính đơn điệu vì đường hòa tan tích lũy có thể tự giảm về 0% giữa các mốc.",
                "D. Chỉ dùng PCHIP để tính số mũ khuếch tán n của Korsmeyer-Peppas.",
            ],
            "correct_idx": 0,
            "explanation": "Chính xác! PCHIP tạo đường cong trơn bảo toàn tính đơn điệu không giảm và không dao động vọt lố qua 100% giữa các mốc lấy mẫu thưa, giúp phép giải ngược tìm t_vitro(p%) cho Đồ thị Levy cho nghiệm duy nhất và giữ đạo hàm tốc độ hòa tan hợp lý về mặt vật lý.",
        },
        "references_and_next": {
            "refs": "Fritsch & Carlson (1980); scipy.interpolate.PchipInterpolator; core/dissolution.py.",
            "next_topic_id": "SL3_A1",
            "next_topic_title": "Bài A1: Thiết kế Phương pháp Hòa tan Có Tính Phân biệt Sinh học & Giới hạn Ngoại suy",
        },
    },
    {
        "id": "SL3_A1",
        "level": "3. Nâng cao (Advanced)",
        "title": "Bài A1: Phương pháp Hòa tan Phân biệt Sinh học (Biorelevant/Discriminative) & Cạm bẫy Điều kiện Thử",
        "objectives": [
            "Phân biệt được mục tiêu thiết kế của phương pháp hòa tan kiểm soát chất lượng thường quy (QC) và phương pháp hòa tan có tính phân biệt phục vụ IVIVC.",
            "Phân tích được tác động của 3 cạm bẫy thực nghiệm (lạm dụng chất diện hoạt hoặc khuấy quá mạnh, vi phạm điều kiện điểm chìm, hiệu ứng hình nón) lên hệ số f2 và kết quả giải ngược Levy.",
            "Kiểm chứng được điều kiện điểm chìm (C_max,cốc ≤ 1/3 C_s,bão hòa) và tính phân biệt (f2 < 50) trước khi đưa dữ liệu hòa tan vào Phân hệ 3.",
            "Đề xuất được hướng điều chỉnh môi trường hòa tan (như bổ sung FaSSIF hoặc SLS ở nồng độ phù hợp) cho dược chất BCS II bị bão hòa sớm.",
        ],
        "prerequisites": "Các bài cơ bản và trung cấp Phân hệ 3.",
        "theory": r"""
- Một mô hình toán học Weibull đẹp ($R^2 = 0.9999$) tại Phân hệ 3 **hoàn toàn vô nghĩa cho IVIVC** nếu phương pháp thử hòa tan trong phòng thí nghiệm không phân biệt được sai khác tốc độ giải phóng thực tế của sản phẩm hoặc không phản ánh điều kiện sinh lý đường tiêu hóa!
- **Các nguồn sai số hệ thống thường gặp ở bước thu thập dữ liệu Phân hệ 3:**
  1. *Quá lạm dụng chất diện hoạt (Excess Surfactant) hoặc tốc độ khuấy quá cao (75–100 rpm cánh khuấy):* Đẩy tốc độ hòa tan cả 3 công thức Chậm–TB–Nhanh tăng vọt giống nhau ($f_2 \ge 50$), đánh mất khả năng phân tách và làm sụp đổ hồi quy IVIVC ở Phân hệ 4.
  2. *Vi phạm Điều kiện Điểm chìm (Non-Sink Condition) cho thuốc BCS II:* Khi dùng môi trường nước/đệm thông thường với thuốc ít tan, đường cong $F_{diss}(t)$ bị bão hòa dừng sớm ở $F_{last} \approx 30–50\%$, làm `invert_dissolution_model()` trả về `NaN` tại các phân vị $60–90\%$ trên Đồ thị Levy!
  3. *Hiệu ứng hình nón (Coning Effect) dưới đáy cốc USP 2:* Bột thuốc đọng dưới cánh khuấy ở tốc độ quay thấp ($50\text{ rpm}$) làm $F_{last} < 85\%$ giả tạo.
""",
        "equations": r"""
$$\text{Điểm chìm: } C_{max,\text{cốc}} = \frac{\text{Liều}}{V_{\text{môi trường}}} \le \frac{1}{3} C_{s,\text{bão hòa}} \qquad \Big| \qquad \text{Khả năng phân biệt IVIVC: } f_2(\text{Chậm vs TB}),\ f_2(\text{TB vs Nhanh}) < 50$$
""",
        "diagram_type": "tab3_workflow",
        "practical_example": r"""
- **Tình huống thực tế BCS Nhóm II:** Nếu dùng đệm pH 6.8 không chất diện hoạt, viên nén đạt $F_{max} = 42\%$. Khi chạy Phân hệ 3, hệ thống vẫn khớp được Weibull với $F_{max} = 42\%$, nhưng sang Phân hệ 4 toàn bộ các phân vị $50\% \to 90\%$ của Đồ thị Levy sẽ mất nghiệm (`NaN`). Giải pháp khoa học là bổ sung muối mật (FaSSIF) hoặc $0.5–1\%$ SLS sao cho vừa đạt điều kiện điểm chìm ($F_{last} \ge 85\%$) vừa giữ được $f_2 < 50$ giữa các công thức.
""",
        "key_takeaways": [
            "Thẩm định phương pháp hòa tan phân biệt là tiền đề sống còn: phải giữ f2 < 50 giữa các lô thay đổi thông số bào chế chủ chốt (CQA).",
            "Nếu F_max bị kẹt < 80% do thiếu điểm chìm, hàm giải ngược t_vitro(p%) ở p ≥ 80% sẽ trả về NaN và làm hỏng Đồ thị Levy.",
            "Không được áp dụng máy móc một môi trường QC hòa tan quá nhanh (như 0.1N HCl hòa tan hết trong 15 phút) vào bài toán IVIVC viên kéo dài.",
        ],
        "quiz": {
            "question": "Vì sao một phương pháp hòa tan có điều kiện khuấy quá mạnh (làm cả công thức Chậm, Trung bình, Nhanh đều tan >85% sau 2 giờ với f2 = 68) lại gây thất bại khi xây dựng IVIVC?",
            "options": [
                "A. Vì làm f2 ≥ 50 (mất khả năng phân biệt tốc độ giữa các công thức), không trải rộng được dải tương quan trên Đồ thị Levy và Level A.",
                "B. Vì f2 = 68 lớn hơn ngưỡng 50 nên vi phạm toán học tính MDT.",
                "C. Vì Weibull không khớp được với đường tan nhanh.",
                "D. Vì phần mềm chỉ cho phép tối đa 1 công thức.",
            ],
            "correct_idx": 0,
            "explanation": "Đúng! FDA (1997) nhấn mạnh môi trường hòa tan cho IVIVC phải có tính phân biệt (discriminative) để tái hiện sự khác biệt công thức giữa các mức giải phóng Chậm–TB–Nhanh (f2 < 50).",
        },
        "references_and_next": {
            "refs": "FDA Guidance for Industry: IVIVC (1997); Gray (2018); Fotaki & Vertzoni (2010).",
            "next_topic_id": "SL3_A2",
            "next_topic_title": "Bài A2: Lan truyền Sai số Giải ngược t_vitro(p%) & Đạo hàm Hòa tan sang Phân hệ 4–7",
        },
    },
    {
        "id": "SL3_A2",
        "level": "3. Nâng cao (Advanced)",
        "title": "Bài A2: Lan truyền Sai số Từ Hàm Khóa Phân hệ 3 sang Đồ thị Levy (Phân hệ 4) & Tích chập (Phân hệ 5–7)",
        "objectives": [
            "Giải thích được cơ chế truyền hàm liên tục `locked_diss_models` từ Phân hệ 3 sang phép giải ngược t_vitro(p%) ở Phân hệ 4 và phép lấy đạo hàm tích chập ở Phân hệ 5–7.",
            "Phân tích được hậu quả lan truyền sai số lên Đồ thị Levy và %PE(Cmax) khi khóa nhầm mô hình có F_max < 90%, đuôi võng xuống hoặc đụng trần 100% sớm.",
            "Đánh giá được tính hợp lệ tổng thể của kết quả Phân hệ 3 trước khi chuyển sang Phân hệ 4 dựa trên 3 tiêu chí: f2 < 50, thứ tự MDT_vitro hợp lý và hàm khóa trơn đơn điệu.",
        ],
        "prerequisites": "Bài I2, I3 và A1.",
        "theory": r"""
- Kết quả cuối cùng rời khỏi Phân hệ 3 không phải là một con số tĩnh, mà là **một hàm số liên tục khả vi từng khúc `locked_diss_models[form_name]`** đóng hai vai trò:
  1. **Ở Phân hệ 4 (Đồ thị Levy):** Hàm `invert_dissolution_model(model_info, target_pct)` tìm $t_{vitro}(p\%)$ tại các phân vị chuẩn ($10\%, 20\%, \dots, 90\%$) để ghép cặp với $t_{vivo}(p\%)$. Nếu mô hình khóa có `Fmax < 90%`, các điểm phân vị $\ge 90\%$ bị loại (`NaN`), làm giảm số điểm dựng đường Levy!
  2. **Ở Phân hệ 5, 6, 7 (Tích chập Xuôi dự đoán $C_{pred}(t)$):** Hàm `evaluate_dissolution_model()` lấy giá trị $\%F_{diss}(t)$ trên lưới mịn và tính đạo hàm số $\frac{dF_{diss}}{dt}$ để đưa vào hàm chuyển IVIVC nhân chập với $c_\delta(t)$.
- **Tác động của chọn sai mô hình ở Phân hệ 3:** Nếu khóa `Makoid-Banakar` khi đuôi đi xuống $\implies$ đạo hàm hòa tan trở nên **âm**, tốc độ đầu vào dự đoán $C_{pred}(t)$ ở Phân hệ 5 bị sai lệch nghiêm trọng hoặc phải cắt âm phi tuyến! Nếu khóa `Korsmeyer-Peppas` khi đụng trần 100% sớm ở $t = 8\text{ h}$ $\implies$ tốc độ hòa tan sau $8\text{ h}$ nhảy vọt về $0$ đột ngột, làm $T_{max}$ dự đoán ở Phân hệ 5 lệch khỏi thực tế và đẩy $\%PE\ C_{max} > 15\%$!
""",
        "equations": r"""
$$\text{Levy Plot: } t_{vitro}(p\%) = F_{\text{locked}}^{-1}(p\%) \qquad ; \qquad \text{Tích chập Phân hệ 5–7: } R_{in,pred}(t) = F \cdot D_{oral} \cdot \frac{d}{dt}\left[\Phi_{\text{Level A}}\big(F_{\text{locked}}(\tau_{vitro}(t))\big)\right]$$
""",
        "diagram_type": "tab3_inversion",
        "practical_example": r"""
- **Bài kiểm tra tổng thể trước khi sang Phân hệ 4:**
  1. Cả 3 cặp công thức trong Ma trận $f_1/f_2$ đều đạt `f2 < 50`.
  2. Mọi công thức đều có `MDT_vitro` xác định (không `NaN`) và xếp đúng thứ tự Chậm > Trung bình > Nhanh.
  3. Các mô hình khóa trong `locked_diss_models` đều là mô hình trơn đơn điệu (Weibull / Hill / Wagner / PCHIP sạch nhiễu) có `Fmax ≥ 85–90%` và không chạm trần cứng hay tụt đuôi.
""",
        "key_takeaways": [
            "Khóa mô hình hòa tan ở Phân hệ 3 quyết định trực tiếp chất lượng Đồ thị Levy (Phân hệ 4) và %PE dự đoán (Phân hệ 5).",
            "Tránh khóa Korsmeyer-Peppas / Higuchi khi hòa tan vượt 60%, và tránh Makoid-Banakar nếu đường cong tụt sau đỉnh t_peak = n/c.",
            "Kiểm tra 3 điều kiện vàng (f2 < 50, MDT đơn điệu hợp lý, hàm khóa mượt với Fmax ≥ 90%) trước khi rời Phân hệ 3.",
        ],
        "quiz": {
            "question": "Nếu ở Phân hệ 3 người dùng chọn khóa mô hình Korsmeyer-Peppas cho Công thức C (khi mô hình này tăng vọt đụng trần 100% ở t = 10 h trong khi thực tế vẫn giải phóng đến 24 h), điều gì sẽ xảy ra ở Phân hệ 5 (Thẩm định %PE)?",
            "options": [
                "A. Không có ảnh hưởng gì vì Phân hệ 5 không dùng mô hình khóa từ Phân hệ 3.",
                "B. Đạo hàm tốc độ hòa tan kết thúc đột ngột ở t = 10 h, dồn lượng thuốc giải phóng quá sớm làm sai lệch Tmax, Cmax_pred và tăng vọt %PE.",
                "C. Hệ thống tự động đổi sang Weibull ở Phân hệ 5.",
                "D. Làm tăng giá trị f2 lên trên 90.",
            ],
            "correct_idx": 1,
            "explanation": "Chính xác! Phân hệ 5 dùng chính mô hình đã khóa trong `locked_diss_models` để tính tốc độ hòa tan đầu vào cho tích chập xuôi, nên sai lệch hình dạng hoặc đụng trần 100% sớm ở Phân hệ 3 sẽ lan truyền thẳng thành sai số %PE Cmax/AUC.",
        },
        "references_and_next": {
            "refs": "FDA IVIVC Guidance (1997); tabs/tab3_dissolution.py; core/dissolution.py.",
            "next_topic_id": "SL3_B1",
            "next_topic_title": "Ôn tập lại Bài B1 hoặc chuyển tiếp sang Trợ giúp Phân hệ 4 (IVIVC Mức A, B, C, D)",
        },
    },
]


# ==============================================================================
# 5. DỮ LIỆU MỤC G (16 CÂU HỎI GỢI Ý) & MỤC 8 (DIỄN GIẢI) & H (TÀI LIỆU THAM KHẢO)
# ==============================================================================

TAB3_GUIDING_QUESTIONS: List[Dict[str, Any]] = [
    # --- 7.1. CÂU HỎI HIỂU KHÁI NIỆM ---
    {
        "id": "GQ3_01",
        "q_type": "7.1. Câu hỏi hiểu khái niệm",
        "level": "1. Cơ bản",
        "format": "Trắc nghiệm 4 lựa chọn",
        "question": "Giá trị Thời gian Hòa tan Trung bình (MDT_vitro) đại diện cho điều gì và được tính bằng công thức nào trong Phân hệ 3?",
        "options": [
            "A. Thời điểm đạt đúng 50% hòa tan (t50).",
            "B. Thời gian trung bình phân tử thuốc lưu trong dạng bào chế trước khi giải phóng, tính không phụ thuộc mô hình bằng tỷ số Diện tích Phần bù ABC chia cho F_last.",
            "C. Thời gian lấy mẫu cuối cùng t_last.",
            "D. Tích số của Fmax và tham số α của Weibull.",
        ],
        "correct_idx": 1,
        "hint": "Xem công thức trong compute_mdt_vitro() ở core/dissolution.py.",
        "explanation": "Đúng! MDT_vitro = ABC / F_last, tương tự đại lượng thống kê thời gian lưu trung bình MRT trong PK và không phụ thuộc vào phương trình Weibull hay Hill.",
    },
    {
        "id": "GQ3_02",
        "q_type": "7.1. Câu hỏi hiểu khái niệm",
        "level": "1. Cơ bản",
        "format": "Trắc nghiệm 4 lựa chọn",
        "question": "Tham số hình dạng β trong phương trình Weibull phản ánh đặc điểm hình dạng đường cong hòa tan như thế nào?",
        "options": [
            "A. β = 1 cho đường cong bậc 1 (Wagner); β < 1 cho giải phóng dốc ban đầu (parabolic); β > 1 tạo đường cong chữ S (Sigmoid).",
            "B. β càng lớn thì thuốc tan càng nhanh ở giờ đầu tiên.",
            "C. β chỉ là thời gian tiềm tàng T_lag.",
            "D. β luôn phải bằng đúng 0.5.",
        ],
        "correct_idx": 0,
        "hint": "Quan sát biểu thức exp(-(t - Tlag)^β / α) khi β = 1, < 1 và > 1.",
        "explanation": "Đúng! β = 1 rút gọn về exp(-kd·t) của động học bậc 1; β > 1 tạo độ trễ ban đầu và điểm uốn Sigmoid; β < 1 tạo độ dốc tức thời cực lớn tại t → 0.",
    },
    {
        "id": "GQ3_03",
        "q_type": "7.1. Câu hỏi hiểu khái niệm",
        "level": "1. Cơ bản",
        "format": "Tình huống mở / Tự luận suy ngẫm",
        "question": "Thông số Thời gian hòa tan trung bình (MDT_vitro) ở Phân hệ 3 kết nối với Thời gian lưu trung bình (MRT_oral, MRT_IV) và Thời gian hấp thu trung bình (MAT_vivo) như thế nào khi thiết lập tương quan IVIVC Mức B?",
        "options": [],
        "correct_idx": None,
        "hint": "Liên hệ định nghĩa thời gian lưu trung bình trong ống nghiệm (MDT_vitro) với lý thuyết mô-men thống kê trong cơ thể: MAT_vivo = MRT_oral − MRT_IV.",
        "explanation": "**Kết nối PK – IVIVC Mức B:** $MDT_{\\text{vitro}}$ là thời gian trung bình phân tử thuốc lưu trong viên trước khi giải phóng *in vitro*, tương ứng với $MAT_{\\text{vivo}} = MRT_{\\text{oral}} - MRT_{\\text{IV}}$ (thời gian lưu trung bình tại đường tiêu hóa trước khi vào tuần hoàn chung). Trong **IVIVC Mức B (Phân hệ 4)**, hai đại lượng mô-men này được hồi quy với nhau giữa các công thức Chậm – Trung bình – Nhanh; tuy nhiên Mức B không xác định được hình dạng đường cong $C(t)$ nên không dùng để xin Biowaiver.",
    },
    {
        "id": "GQ3_04",
        "q_type": "7.1. Câu hỏi hiểu khái niệm",
        "level": "1. Cơ bản",
        "format": "Trắc nghiệm 4 lựa chọn",
        "question": "Trong tính toán hệ số khác biệt f1 và hệ số tương đồng f2, quy tắc cắt mốc 85% của FDA/EMA xử lý các mốc thời gian như thế nào?",
        "options": [
            "A. Chỉ lấy các mốc có % hòa tan > 85%.",
            "B. Loại bỏ mốc t = 0 và chỉ giữ lại tối đa 1 mốc thời gian đầu tiên sau khi một trong hai công thức vượt quá 85%.",
            "C. Luôn giữ lại toàn bộ mọi mốc thời gian đến 72 giờ.",
            "D. Chỉ giữ lại 2 mốc thời gian ở đầu và cuối.",
        ],
        "correct_idx": 1,
        "hint": "Tham khảo quy định của US FDA và EMA Q&A 3.11 về việc giới hạn số điểm lấy mẫu sau khi đạt 85% hòa tan.",
        "explanation": "Đúng! Theo quy chế US FDA & EMA Q&A 3.11, giữ nhiều mốc ở vùng bình nguyên > 85% sẽ làm trung bình bình phương sai số giảm giả tạo và thổi phồng f2.",
    },
    # --- 7.2. CÂU HỎI HIỂU PHƯƠNG PHÁP ---
    {
        "id": "GQ3_05",
        "q_type": "7.2. Câu hỏi hiểu phương pháp",
        "level": "2. Trung cấp",
        "format": "Trắc nghiệm 4 lựa chọn",
        "question": "Khi nào phương trình Korsmeyer-Peppas (k_KP · t^n) và Higuchi (k_H · √t) KHÔNG còn hợp lệ về mặt lý thuyết cơ chế giải phóng?",
        "options": [
            "A. Khi % hòa tan F_diss(t) < 20%.",
            "B. Khi % hòa tan F_diss(t) vượt quá ngưỡng 60% (vì giả định khuếch tán bán vô hạn không còn nghiệm đúng và mô hình không có tiệm cận ngang).",
            "C. Khi dùng thiết bị cánh khuấy USP 2.",
            "D. Khi thử nghiệm kéo dài hơn 1 giờ.",
        ],
        "correct_idx": 1,
        "hint": "Đọc thông báo cảnh báo màu vàng ngay dưới Bảng 2 của Phân hệ 3.",
        "explanation": "Đúng! Phương trình Korsmeyer-Peppas chỉ nghiệm đúng cơ chế ở đoạn F_diss(t) ≤ 60%. Đó là lý do fit_all_dissolution_models() lọc phần f ≤ 65% để ước lượng n.",
    },
    {
        "id": "GQ3_06",
        "q_type": "7.2. Câu hỏi hiểu phương pháp",
        "level": "2. Trung cấp",
        "format": "Trắc nghiệm 4 lựa chọn",
        "question": "Tại sao trong Bảng xếp hạng 6 mô hình, ứng dụng dùng AIC nhỏ nhất (hoặc kiểm tra thêm BIC / AIC_c) thay vì chọn mô hình có R² lớn nhất hoặc WSS nhỏ nhất?",
        "options": [
            "A. Vì R² càng lớn càng xấu.",
            "B. Vì AIC = N·ln(WSS) + 2p có cộng thêm hình phạt 2p cho số lượng tham số p, giúp cân bằng độ khớp và tính tiết kiệm tham số, chống quá khớp (Overfitting).",
            "C. Vì AIC không phụ thuộc vào sai số WSS.",
            "D. Vì phần mềm không tính được R².",
        ],
        "correct_idx": 1,
        "hint": "So sánh p = 1 (Higuchi), p = 3 (Wagner) và p = 4 (Weibull, Hill).",
        "explanation": "Đúng! Mô hình càng nhiều tham số thì WSS càng giảm và R² càng tăng; hình phạt 2p của AIC (và p·ln(N) của BIC) giúp tránh chọn mô hình rườm rà không cần thiết.",
    },
    {
        "id": "GQ3_07",
        "q_type": "7.2. Câu hỏi hiểu phương pháp",
        "level": "2. Trung cấp",
        "format": "Trắc nghiệm 4 lựa chọn",
        "question": "Khi nào người nghiên cứu nên chuyển selectbox 'Chọn Mô hình Đại diện truyền sang Phân hệ 4' sang 'Nội suy đơn điệu PCHIP'?",
        "options": [
            "A. Luôn luôn dùng PCHIP cho mọi dữ liệu.",
            "B. Khi đường cong hòa tan có hình dạng đa pha (biphasic / pulsatile) khiến tất cả 6 mô hình tham số khớp kém, và dữ liệu thực nghiệm đủ sạch ít nhiễu.",
            "C. Khi muốn biết giá trị số mũ khuếch tán n.",
            "D. Khi dữ liệu bị thiếu dưới 2 điểm.",
        ],
        "correct_idx": 1,
        "hint": "Nhớ rằng PCHIP có WSS=0 nhưng dễ bám theo nhiễu đo lường nếu dữ liệu dao động mạnh.",
        "explanation": "Đúng! PCHIP bảo toàn tính đơn điệu và không vọt lố qua 100%, là phương án dự phòng lý tưởng cho cấu hình giải phóng đa pha mà 6 mô hình đơn pha không mô tả được.",
    },
    {
        "id": "GQ3_08",
        "q_type": "7.2. Câu hỏi hiểu phương pháp",
        "level": "2. Trung cấp",
        "format": "Tình huống mở / Tự luận suy ngẫm",
        "question": "Phân tích sự khác biệt giữa quy chuẩn đánh giá hệ số f2 ở Phân hệ 3 ('Đánh giá khác biệt cho IVIVC') với quy chuẩn đánh giá f2 ở bài toán tương đồng lô thuốc Generic.",
        "options": [],
        "correct_idx": None,
        "hint": "Đối chiếu điều kiện `distinct_ok = (f2_val < 50.0) or (mean_diff >= 10.0)` trong compute_f1_f2_matrix() với tiêu chuẩn Generic f2 ≥ 50.",
        "explanation": "**Hai mục đích đối nghịch:** (1) Khi **xây dựng IVIVC** tại Phân hệ 3, ta cần 3 công thức (Chậm, Trung bình, Nhanh) có tốc độ hòa tan tách biệt rõ rệt nên bắt buộc **$f_2 < 50$** (hoặc chênh lệch TB $\\ge 10\\%$); (2) Khi **chứng minh 2 lô tương đồng sinh học *in vitro*** (SUPAC-MR hoặc Generic Biowaiver ở Phân hệ 7), hai đường cong phải gần trùng nhau nên yêu cầu **$f_2 \\ge 50$** và **$f_1 \\le 15\\%$**.",
    },
    # --- 7.3. CÂU HỎI DIỄN GIẢI KẾT QUẢ ---
    {
        "id": "GQ3_09",
        "q_type": "7.3. Câu hỏi diễn giải kết quả",
        "level": "2. Trung cấp",
        "format": "Trắc nghiệm 4 lựa chọn",
        "question": "Trên đồ thị và bảng xếp hạng Công thức B của bộ dữ liệu mẫu, Weibull đạt AIC = 12.56 (Fmax = 98.99%, β = 1.201), trong khi Hill có AIC = 54.16 và tham số Fmax = 105.000. Chi tiết Fmax = 105.000 ở Hill báo hiệu điều gì?",
        "options": [
            "A. Viên nén tự sinh thêm 5% hoạt chất.",
            "B. Tham số Fmax của Hill đã bị chạm trần giới hạn trên của tối ưu hóa curve_fit ([40, 105]%), chứng tỏ hàm Hill ép dạng đường cong không tự nhiên bằng Weibull.",
            "C. Dữ liệu hòa tan bị lỗi hoàn toàn.",
            "D. Công thức B phải loại bỏ khỏi IVIVC.",
        ],
        "correct_idx": 1,
        "hint": "Xem bounds của fn_hill trong core/dissolution.py dòng 217: bounds=([0.05, 0.2, 40.0, 0.0], [100.0, 8.0, 105.0, 4.0]).",
        "explanation": "Đúng! Khi một tham số ước lượng dừng đúng tại biên trên/dưới của thuật toán tối ưu (105.000), đó là tín hiệu hình dạng đường cong không phù hợp tự nhiên với phương trình đó.",
    },
    {
        "id": "GQ3_10",
        "q_type": "7.3. Câu hỏi diễn giải kết quả",
        "level": "2. Trung cấp",
        "format": "Trắc nghiệm 4 lựa chọn",
        "question": "Khi xem bảng tính chi tiết MDT_vitro của một công thức tự nhập, vì sao hệ thống cảnh báo 'MDT không xác định' và loại khỏi hồi quy Level B?",
        "options": [
            "A. Có ít nhất một khoảng thời gian có % hòa tan bị giảm xuống so với mốc trước đó (ΔF_diss < 0) hoặc độ hòa tan cuối kỳ F_last = 0.",
            "B. Vì giá trị MDT_vitro vượt quá 5 giờ.",
            "C. Vì mô hình Weibull có chỉ số AIC thấp.",
            "D. Vì chưa thực hiện hồi quy ở Phân hệ 4.",
        ],
        "correct_idx": 0,
        "hint": "Độ hòa tan tích lũy theo nguyên tắc vật lý phải đơn điệu không giảm theo thời gian (ΔF_diss ≥ 0).",
        "explanation": "Đúng! Hòa tan lũy tích về nguyên tắc vật lý phải không giảm (ΔF_diss ≥ 0). Nếu dữ liệu nhập vào bị sụt giảm giữa 2 mốc liên tiếp do nhiễu phân tích hoặc lỗi nhập số, giá trị MDT_vitro không còn hợp lệ để đưa vào tương quan Level B.",
    },
    {
        "id": "GQ3_11",
        "q_type": "7.3. Câu hỏi diễn giải kết quả",
        "level": "3. Nâng cao",
        "format": "Tình huống mở / Tự luận suy ngẫm",
        "question": "Một bộ 3 công thức có f2 giữa các cặp lần lượt là f2(A,B) = 37.9, f2(A,C) = 21.3, f2(B,C) = 32.0, và Weibull khớp trên cả 3 công thức đều đạt R²_adj > 0.999. Chỉ từ kết quả Phân hệ 3, ta CÓ THỂ và KHÔNG THỂ kết luận điều gì về IVIVC?",
        "options": [],
        "correct_idx": None,
        "hint": "Nhớ lại bản chất In Vitro của Phân hệ 3 so với mối liên kết In Vitro–In Vivo ở Phân hệ 4 và 5.",
        "explanation": "**Kết luận được:** Bộ dữ liệu *in vitro* có chất lượng phân biệt tốc độ rất tốt ($f_2 < 50$), hàm động học đại diện khớp mượt để tính $MDT_{vitro}$ và $t_{vitro}(p\\%)$ chính xác.\n\n**KHÔNG THỂ kết luận:** Chưa thể kết luận mô hình có đạt tương quan IVIVC Mức A hay không và **chưa thể** khẳng định môi trường hòa tan này dự đoán đúng nồng độ máu *in vivo* nếu chưa đối chiếu với kết quả Giải chập Phân hệ 2 qua Phân hệ 4 và kiểm định $\\%PE$ ở Phân hệ 5!",
    },
    {
        "id": "GQ3_12",
        "q_type": "7.3. Câu hỏi diễn giải kết quả",
        "level": "2. Trung cấp",
        "format": "Trắc nghiệm 4 lựa chọn",
        "question": "Ở một công thức thử nghiệm, Korsmeyer-Peppas ước lượng n = 0.46 nhưng R² toàn đồ thị chỉ đạt 0.88. Làm sao diễn giải kết quả này đúng khoa học?",
        "options": [
            "A. Bỏ qua toàn bộ mô hình Korsmeyer-Peppas vì R² thấp.",
            "B. Chấp nhận thông tin cơ chế từ n = 0.46 (khuếch tán Fickian chi phối ở giai đoạn đầu F_diss ≤ 60%), đồng thời chọn Weibull/Hill/Wagner có R²_adj > 0.99 để truyền toàn miền sang Phân hệ 4.",
            "C. Bắt buộc sửa lại số liệu thô sao cho Korsmeyer-Peppas có R² = 0.99.",
            "D. Kết luận thuốc không tan được.",
        ],
        "correct_idx": 1,
        "hint": "Tách biệt vai trò 'chẩn đoán cơ chế đầu kỳ (F ≤ 60%)' với vai trò 'mô hình toàn miền phục vụ IVIVC'.",
        "explanation": "Đúng! Đây là lỗi phổ biến của người mới làm: Korsmeyer-Peppas sinh ra cho giai đoạn F ≤ 60%, nên việc nó đạt R² thấp khi ép tính trên toàn miền 0–24 h là điều hoàn toàn tự nhiên, không làm mất giá trị của tham số n ở pha đầu.",
    },
    # --- 7.4. CÂU HỎI NÂNG CAO ---
    {
        "id": "GQ3_13",
        "q_type": "7.4. Câu hỏi nâng cao",
        "level": "3. Nâng cao",
        "format": "Trắc nghiệm 4 lựa chọn",
        "question": "Nếu một thử nghiệm hòa tan chỉ lấy được ít mốc thời gian (ví dụ N = 6 mốc) và mô hình 4 tham số (Weibull) chỉ nhỉnh hơn mô hình 3 tham số (Wagner bậc 1) rất ít về độ khớp, nguyên tắc lựa chọn mô hình nào giúp tránh quá khớp (Overfitting)?",
        "options": [
            "A. Luôn chọn mô hình nhiều tham số nhất bất chấp số lượng mốc đo.",
            "B. Áp dụng nguyên tắc tiết kiệm tham số qua tiêu chuẩn hiệu chỉnh mẫu nhỏ AICc (hoặc BIC): khi số mốc N ít, mô hình 4 tham số bị phạt nặng hơn mô hình 3 tham số để ưu tiên mô hình gọn nhẹ, ổn định hơn.",
            "C. Dùng mô hình Higuchi (1 tham số) cho toàn bộ 24 giờ bất kể dạng đường cong.",
            "D. Tăng giới hạn Fmax lên 150%.",
        ],
        "correct_idx": 1,
        "hint": "So sánh mức phạt số tham số khi cỡ mẫu N nhỏ và nguyên tắc tiết kiệm tham số (Parsimony).",
        "explanation": "Đúng! Khi số mốc lấy mẫu ít (ví dụ N = 6), mô hình nhiều tham số dễ khớp theo nhiễu đo lường. Dùng AICc hiệu chỉnh cỡ mẫu nhỏ hoặc BIC giúp ưu tiên mô hình đơn giản hơn (như Wagner 3 tham số) nếu sự cải thiện sai số của mô hình 4 tham số không đáng kể.",
    },
    {
        "id": "GQ3_14",
        "q_type": "7.4. Câu hỏi nâng cao",
        "level": "3. Nâng cao",
        "format": "Trắc nghiệm 4 lựa chọn",
        "question": "Điều gì xảy ra khi dựng Đồ thị Levy ở Phân hệ 4 nếu mô hình hòa tan bạn khóa ở Phân hệ 3 chỉ đạt tiệm cận Fmax = 78% (ví dụ do thiếu điều kiện điểm chìm - Sink Condition)?",
        "options": [
            "A. Hệ thống tự động nhân tỷ lệ phần trăm hòa tan lên 100%.",
            "B. Tại các phân vị giải phóng cao như 80% hay 90% trên Đồ thị Levy, không tìm được nghiệm thời gian t_vitro(p%) tương ứng vì đường cong hòa tan không bao giờ chạm tới ngưỡng 80%.",
            "C. Giá trị MDT_vitro tự động tăng gấp đôi.",
            "D. Mô hình tự động chuyển thành nội suy đa pha.",
        ],
        "correct_idx": 1,
        "hint": "Xem điều kiện cần đạt mức hòa tan p% trên đường cong F_diss(t) để xác định t_vitro(p%) khi lập Đồ thị Levy.",
        "explanation": "Đúng! Nếu thuốc không đạt ít nhất 85–90% hòa tan (do vi phạm điều kiện điểm chìm Sink Condition hoặc dừng thử nghiệm quá sớm), các phân vị cao trên Đồ thị Levy bị mất nghiệm, làm hẹp dải tương quan IVIVC ở Phân hệ 4.",
    },
    {
        "id": "GQ3_15",
        "q_type": "7.4. Câu hỏi nâng cao",
        "level": "3. Nâng cao",
        "format": "Tình huống mở / Tự luận suy ngẫm",
        "question": "Khi thử hòa tan 2 công thức trên hai lịch lấy mẫu khác nhau (ví dụ R đo ở 1, 2, 4, 8, 12 h; T đo ở 0.5, 1.5, 3, 6, 12 h), việc tính hệ số tương đồng f2 gặp vấn đề gì và yêu cầu pháp quy của US FDA/EMA là gì?",
        "options": [],
        "correct_idx": None,
        "hint": "Công thức f2 so sánh |R_t - T_t| theo từng cặp tại CÙNG mốc thời gian t.",
        "explanation": "**Vấn đề kỹ thuật:** Nếu hai hồ sơ không trùng các mốc thời gian (chỉ giao nhau tại 12 h), không thể ghép cặp trực tiếp từng điểm |R_t - T_t| mà phải nội suy tuyến tính hoặc dùng mô hình động học. **Yêu cầu pháp quy:** US FDA & EMA quy định để tính f1/f2 hợp lệ, hai lô R và T **bắt buộc phải lấy mẫu tại cùng các mốc thời gian giống nhau** (tối thiểu 3 mốc); trường hợp khác lưới thời gian cần đo lại đồng bộ hoặc so sánh dựa trên mô hình động học có khoảng tin cậy.",
    },
    {
        "id": "GQ3_16",
        "q_type": "7.4. Câu hỏi nâng cao",
        "level": "3. Nâng cao",
        "format": "Tình huống mở / Tự luận suy ngẫm",
        "question": "Có thể sử dụng mô hình **Peppas-Sahlin** ($F = k_1 t^m + k_2 t^{2m}$) ngay trong ứng dụng Phân hệ 3 hiện tại không, và làm thế nào nếu cần phân tích sâu hơn?",
        "options": [],
        "correct_idx": None,
        "hint": "Kiểm tra danh sách DISS_MODEL_CHOICES trong tabs/tab3_dissolution.py.",
        "explanation": "**Thực tế triển khai:** Danh sách 6 mô hình tham số trong `core/dissolution.py` gồm Weibull, Hill, Wagner, Korsmeyer-Peppas, Higuchi, Makoid-Banakar (cùng nội suy PCHIP), **chưa triển khai tự động Peppas-Sahlin** trong bảng khớp. Tuy nhiên, giá trị số mũ $n$ từ Korsmeyer-Peppas ($0.45 < n < 0.89$) đã cho phép nhận diện sự kết hợp khuếch tán – giãn mạch và làm tiền đề định hướng nếu nghiên cứu sinh muốn mô hình hóa tỷ lệ $F_{diffusion}/F_{relaxation}$ chuyên sâu bên ngoài.",
    },
]

TAB3_RESULT_METRICS_GUIDE: List[Dict[str, str]] = [
    {
        "metric": "1. Thời gian Hòa tan Trung bình (MDT_vitro) & Diện tích ABC",
        "q1_meaning": "Thời gian trung bình dược chất lưu giữ trong dạng bào chế trước khi giải phóng, tính bằng ABC / F_last.",
        "q2_good_bad": "TỐT: Xếp đúng thứ tự lý thuyết (Chậm > TB > Nhanh) và F_last ≥ 85%. CẢNH BÁO: MDT = NaN (do đường cong bị sụt giảm) hoặc F_last quá thấp (< 70%).",
        "q3_conclusion": "Tóm tắt tốc độ giải phóng tổng thể bằng 1 chỉ số không phụ thuộc mô hình và cấp trực tiếp sang IVIVC Mức B ở Phân hệ 4.",
        "q4_NOT_conclude": "Hai công thức có MDT_vitro gần bằng nhau KHÔNG đồng nghĩa hai đường cong hòa tan trùng nhau (cần kiểm tra hình dạng đồ thị và f2).",
        "q5_influence_factors": "Khoảng thời gian lấy mẫu cuối t_last, F_last đạt được, và độ mượt/đơn điệu của dữ liệu đầu vào.",
        "q6_cross_check": "Mở Bảng Hộp trắng MDT để kiểm tra cột ΔF_diss ≥ 0 và đối chiếu ∑ΔABC = ∑(t_tb · ΔF_diss).",
    },
    {
        "metric": "2. Bảng Xếp hạng 6 Mô hình (WSS, R², R²_adj, AIC, BIC)",
        "q1_meaning": "Định lượng độ khớp và mức độ tiết kiệm tham số của 6 phương trình động học hòa tan so với dữ liệu thực nghiệm.",
        "q2_good_bad": "TỐT: AIC nhỏ nhất, R²_adj ≥ 0.99, tham số ước lượng không dính biên (bounds). CẢNH BÁO: Fmax chạm 105%, Tlag chạm 4.0 h hoặc R²_adj < 0.95.",
        "q3_conclusion": "Xác định mô hình tối ưu nhất để mô tả đường cong hòa tan liên tục và đại diện công thức ở Phân hệ 4.",
        "q4_NOT_conclude": "KHÔNG chọn mô hình chỉ vì R² cao, và KHÔNG dùng kết quả Korsmeyer-Peppas toàn miền (0–24 h) để bác bỏ ý nghĩa cơ chế số mũ n ở pha đầu ≤ 60%.",
        "q5_influence_factors": "Số điểm đo N, độ nhiễu của mẫu hòa tan, pha trễ ban đầu và dạng hình học đường cong (Sigmoid vs Bậc 1).",
        "q6_cross_check": "Quan sát đồng thời biểu đồ chồng lấp 6 đường cong bên dưới để bảo đảm đường cong tối ưu không võng đuôi.",
    },
    {
        "metric": "3. Tham số Cơ chế Giải phóng (Weibull β & Peppas n)",
        "q1_meaning": "Nhận diện cơ chế vật lý kiểm soát giải phóng thuốc từ dạng bào chế (Khuếch tán Fickian vs Trương nở/Ăn mòn Polyme).",
        "q2_good_bad": "Đọc chính xác số mũ n khi được khớp trên phần đầu F_diss ≤ 60% (và kiểm tra hình học viên nén).",
        "q3_conclusion": "Gợi ý hướng tối ưu hóa tá dược (ví dụ điều chỉnh tỷ lệ HPMC hoặc lớp màng bao kiểm soát giải phóng).",
        "q4_NOT_conclude": "Weibull là mô hình toán học thống kê nên mọi suy diễn cơ chế từ β hay n đều là gợi ý định hướng, cần đối chiếu bằng thực nghiệm bào chế.",
        "q5_influence_factors": "Tỷ lệ polyme tạo gel, cơ chế thấm ướt, pH và lực khuấy môi trường hòa tan.",
        "q6_cross_check": "Đối chiếu nhất quán giữa β của Weibull (β=1 ↔ bậc 1; β>1 ↔ Sigmoid) với n của Korsmeyer-Peppas.",
    },
    {
        "metric": "4. Mô hình Khóa (locked_diss_models) truyền sang Phân hệ 4",
        "q1_meaning": "Hàm giải tích hoặc nội suy PCHIP được chọn chính thức cho từng công thức để chạy giải ngược Levy và tích chập.",
        "q2_good_bad": "TỐT: Mô hình đơn điệu không giảm (Weibull/Hill/Wagner hoặc PCHIP khi đa pha), Fmax ≥ 85–90%. CẢNH BÁO: Khóa Higuchi/Peppas khi hòa tan > 60% hoặc Makoid-Banakar có đuôi võng.",
        "q3_conclusion": "Bảo đảm đường cong truyền sang Phân hệ 4–7 có hàm ngược t_vitro(p%) đơn trị và đạo hàm không âm.",
        "q4_NOT_conclude": "Khóa mô hình đẹp ở Phân hệ 3 chưa bảo đảm IVIVC sẽ đạt %PE ≤ 10% ở Phân hệ 5.",
        "q5_influence_factors": "Lựa chọn selectbox cho từng công thức và phạm vi Fmax ước lượng.",
        "q6_cross_check": "Xem đường liền nét trên đồ thị chính góc trên bên phải Phân hệ 3 và kiểm tra các phân vị Levy sau khi chuyển sang Phân hệ 4.",
    },
    {
        "metric": "5. Ma trận Hệ số Khác biệt f1 & Tương đồng f2",
        "q1_meaning": "Định lượng khoảng cách giữa từng cặp hồ sơ hòa tan (sau cắt 85%) để kiểm tra độ phân tách tốc độ cho IVIVC.",
        "q2_good_bad": "Cho IVIVC: TỐT khi f2 < 50 (hoặc ΔTB ≥ 10%) và số mốc n ≥ 3. Cho Tương đồng lô: TỐT khi f2 ≥ 50 và f1 ≤ 15%.",
        "q3_conclusion": "Xác nhận bộ công thức Chậm – Trung bình – Nhanh có tốc độ giải phóng phân biệt rõ rệt theo đúng khuyến nghị US FDA (1997).",
        "q4_NOT_conclude": "KHÔNG áp dụng ngược f2 ≥ 50 của bài toán tương đồng lô để đòi hỏi 3 công thức IVIVC phải giống nhau!",
        "q5_influence_factors": "Quy tắc cắt 85%, tính đồng nhất các mốc thời gian đo giữa các công thức và thành phần môi trường hòa tan.",
        "q6_cross_check": "Kiểm tra cột 'Số mốc thời gian (n)' ≥ 3 và xác nhận không phải nội suy chéo do lệch toàn bộ lịch lấy mẫu.",
    },
]

TAB3_REFERENCES_LIST: List[Dict[str, str]] = [
    {
        "code": "FDA (1997) IVIVC",
        "citation": "U.S. Food and Drug Administration (CDER). *Guidance for Industry: Extended Release Oral Dosage Forms: Development, Evaluation, and Application of In Vitro/In Vivo Correlations*. Rockville, MD, 1997.",
        "relevance": "Quy định yêu cầu chọn tối thiểu 3 công thức khác biệt tốc độ giải phóng (f2 < 50) và phương pháp hòa tan có khả năng phân biệt sinh học cho IVIVC.",
    },
    {
        "code": "FDA (1997) Dissolution & SUPAC-MR",
        "citation": "U.S. FDA (CDER). *Guidance for Industry: Dissolution Testing of Immediate Release Solid Oral Dosage Forms* (1997) & *SUPAC-MR Modified Release Solid Oral Dosage Forms* (1997).",
        "relevance": "Chuẩn hóa công thức f1 (0–15%), f2 (50–100), quy tắc lấy mẫu (n ≥ 12 viên) và quy tắc cắt tối đa 1 điểm > 85%.",
    },
    {
        "code": "EMA (2010) Bioequivalence & Q&A 3.11",
        "citation": "European Medicines Agency (CHMP). *Guideline on the Investigation of Bioequivalence* (CPMP/EWP/QWP/1401/98 Rev. 1/ Corr**) & Q&A on dissolution profile similarity.",
        "relevance": "Làm rõ quy tắc cắt sau điểm đầu tiên vượt 85% của một trong hai chế phẩm — đúng với điều kiện `either_over_85` trong `core/metrics.py`.",
    },
    {
        "code": "Moore & Flanner (1996)",
        "citation": "Moore, J. W., & Flanner, H. H. Mathematical comparison of dissolution profiles. *Pharmaceutical Technology*, 1996, 20(6), 64–74.",
        "relevance": "Công trình gốc đề xuất hệ số khác biệt f1 và hệ số tương đồng f2.",
    },
    {
        "code": "Costa & Sousa Lobo (2001)",
        "citation": "Costa, P., & Sousa Lobo, J. M. Modeling and comparison of dissolution profiles. *European Journal of Pharmaceutical Sciences*, 2001, 13(2), 123–133.",
        "relevance": "Tài liệu tổng quan kinh điển hệ thống hóa đầy đủ Weibull, Hill, Wagner bậc 1, Higuchi, Korsmeyer-Peppas, Makoid-Banakar và so sánh thống kê.",
    },
    {
        "code": "Langenbucher (1972) & Papadopoulou (2006)",
        "citation": "Langenbucher, F. *J. Pharm. Pharmacol.*, 1972, 24(12), 979–981; Papadopoulou, V., et al. On the use of the Weibull function for the discernment of drug release mechanisms. *Int. J. Pharm.*, 2006, 309, 44–50.",
        "relevance": "Cơ sở toán học của phương trình Weibull trong hòa tan và mối liên hệ giữa tham số hình dạng β với cơ chế giải phóng.",
    },
    {
        "code": "Korsmeyer et al. (1983) & Ritger-Peppas (1987)",
        "citation": "Korsmeyer, R. W., et al. *Int. J. Pharm.*, 1983, 15(1), 25–35; Ritger, P. L., & Peppas, N. A. *J. Controlled Release*, 1987, 5(1), 23–36.",
        "relevance": "Thiết lập luật lũy thừa F = k·t^n, giới hạn nghiệm đúng F_diss ≤ 60% và bảng phân loại số mũ n theo hình học viên nén.",
    },
    {
        "code": "Higuchi (1961) & Makoid-Banakar (1993)",
        "citation": "Higuchi, T. *J. Pharm. Sci.*, 1961, 50(10), 874–875; Makoid, M. C., Dufour, A., & Banakar, U. V. *Pharm. Res.*, 1993, 10.",
        "relevance": "Nền tảng phương trình khuếch tán cốt trơ √t và mô hình thực nghiệm k_MB·t^n·e^(−ct).",
    },
    {
        "code": "Fritsch & Carlson (1980) — PCHIP",
        "citation": "Fritsch, F. N., & Carlson, R. E. Monotone piecewise cubic interpolation. *SIAM Journal on Numerical Analysis*, 1980, 17(2), 238–246.",
        "relevance": "Thuật toán gốc của `PchipInterpolator` dùng làm phương án nội suy đơn điệu từng khúc trong `core/dissolution.py`.",
    },
]


# ==============================================================================
# 6. CÁC HÀM TIỆN ÍCH CHUNG HIỂN THỊ SƠ ĐỒ, CÂU HỎI & SEARCH CORPUS
# ==============================================================================

def render_tab3_diagram_by_type(diagram_type: str) -> None:
    """Hiển thị sơ đồ SVG Phân hệ 3 tương ứng với mã `diagram_type`."""
    mapping = {
        "tab3_workflow": get_tab3_workflow_svg,
        "tab3_mdt_abc": get_tab3_mdt_abc_svg,
        "tab3_mechanisms": get_tab3_release_mechanisms_svg,
        "tab3_six_models": get_tab3_six_models_comparison_svg,
        "tab3_f1_f2": get_tab3_f1_f2_cutoff_svg,
        "tab3_inversion": get_tab3_model_inversion_levy_svg,
        "ivivc_pipeline": get_ivivc_pipeline_svg,
    }
    if diagram_type in mapping:
        st.markdown(mapping[diagram_type](), unsafe_allow_html=True)
    else:
        st.markdown(get_tab3_workflow_svg(), unsafe_allow_html=True)


def _render_question_widget(q: Dict[str, Any], widget_key: str) -> None:
    """Helper dùng chung hiển thị 1 câu hỏi trắc nghiệm hoặc mở có giải thích khoa học."""
    st.markdown(f"❓ **{format_help_markdown(q['question'])}**")
    if q.get("options"):
        user_pick = st.radio(
            "Chọn phương án trả lời để kiểm tra ngay:",
            options=q["options"],
            index=None,
            format_func=format_help_markdown,
            key=widget_key,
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
        with st.expander("💡 Xem gợi ý & lời giải khoa học"):
            st.markdown(f"- **Gợi ý:** {format_help_markdown(q['hint'])}")
            st.markdown(format_help_markdown(q["explanation"]))


def get_tab3_full_search_corpus() -> str:
    """Gom toàn bộ văn bản từ các cấu trúc dữ liệu Phân hệ 3 phục vụ tìm kiếm toàn văn."""
    chunks: List[str] = []
    for p in TAB3_INPUT_PARAMETERS_HELP.values():
        chunks.extend([p["name_vi"], p["name_en"], p["definition"], p["scientific_meaning"], p["conditions_and_warnings"]])
    for m in TAB3_SCIENTIFIC_METHODS:
        chunks.extend([m["title"], m["overview"], m["theory"], m["equations"], m["usage_guide"], m["example"]])
    for g in TAB3_GLOSSARY_ENTRIES:
        chunks.extend([g["term_vi"], g["term_en"], g["abbr"], g["definition"], g["role_in_tab3"], g["formula_unit"]])
    for sl in TAB3_SELF_LEARNING_TOPICS:
        chunks.extend([sl["title"], sl["level"], sl["theory"], sl["equations"], sl["practical_example"]])
        chunks.extend(sl["objectives"])
        chunks.extend(sl["key_takeaways"])
        chunks.append(sl["quiz"]["question"])
        chunks.append(sl["quiz"]["explanation"])
    for q in TAB3_GUIDING_QUESTIONS:
        chunks.extend([q["q_type"], q["level"], q["question"], q["hint"], q["explanation"]])
    for r in TAB3_RESULT_METRICS_GUIDE:
        chunks.extend(r.values())
    for ref in TAB3_REFERENCES_LIST:
        chunks.extend(ref.values())
    return " ".join(chunks)


# ==============================================================================
# 7. CÁC HÀM RENDER HỆ THỐNG TRỢ GIÚP TẬP TRUNG (6 EXPANDER CHUẨN CỦA help_pane.py)
# ==============================================================================

def render_tab3_live_diagnostics_banner() -> None:
    """Banner chẩn đoán trực tiếp trạng thái thực hành hiện tại của Phân hệ 3."""
    inspect_form = st.session_state.get("ui_tab3_inspect_form", "Chưa chọn")
    locked_diss = st.session_state.get("locked_diss_models", {})
    diss_dict = st.session_state.get("df_diss_dict", {})
    diss_stage = st.session_state.get("calibration_dissolution_stage")
    n_diss = len(diss_dict) if isinstance(diss_dict, dict) else 0

    with st.container(border=True):
        st.markdown("🎯 **Trạng thái Ngữ cảnh Thực hành Phân hệ 3 (Live Workspace Diagnostics):**")
        st.markdown(
            f"- **Số hồ sơ hòa tan *In Vitro* đang nạp:** `{n_diss} công thức` | **Công thức đang soi chi tiết:** `{inspect_form}`"
        )
        if isinstance(locked_diss, dict) and locked_diss:
            locked_summary = ", ".join(
                f"**{k}**: `{v.get('model_name', v) if isinstance(v, dict) else v}`"
                for k, v in locked_diss.items()
            )
            st.markdown(f"- **Mô hình Hòa tan đã khóa truyền sang Phân hệ 4:** {locked_summary}")
            has_kors_hig = any(
                isinstance(v, dict) and v.get("model_name") in ("Korsmeyer-Peppas", "Higuchi")
                for v in locked_diss.values()
            )
            if has_kors_hig:
                st.warning(
                    "⚠️ **Cảnh báo Khoa học:** Bạn đang khóa mô hình **Korsmeyer-Peppas** hoặc **Higuchi**. "
                    "Hai mô hình này chỉ nghiệm đúng cơ chế khi $F_{\\text{diss}}(t) \\le 60\\%$ và sẽ đụng trần $100\\%$ sớm ở pha muộn. "
                    "Nên ưu tiên khóa **Weibull / Hill / Wagner** hoặc **PCHIP** khi truyền sang Phân hệ 4."
                )
            elif isinstance(diss_stage, dict) and "pair_df" in diss_stage and not diss_stage["pair_df"].empty:
                pair_df = diss_stage["pair_df"]
                all_distinct = all("ĐẠT" in str(x) for x in pair_df["Đánh giá khác biệt cho IVIVC (FDA)"])
                if all_distinct:
                    st.caption("✅ **Trạng thái tốt:** Mọi cặp công thức đều đạt tiêu chuẩn khác biệt tốc độ hòa tan cho IVIVC ($f_2 < 50$ hoặc $\\Delta\\bar{F} \\ge 10\\%$).")
                else:
                    st.caption("⚠️ **Lưu ý ma trận $f_1/f_2$:** Có cặp công thức có $f_2 \\ge 50$ (quá giống nhau); hãy kiểm tra Expander 3 bên dưới Phân hệ 3.")
        else:
            st.caption(
                "⏳ **Chưa khóa mô hình hòa tan:** Hãy nhập liệu, bấm `🚀 Tính MDT & Khớp Mô hình` "
                "để tính $MDT_{\\text{vitro}}$ (ABC), khớp 6 phương trình động học và chọn mô hình tối ưu theo $AIC$."
            )


def render_tab3_navigation_banner() -> None:
    """Mục lục điều hướng nhanh giữa các mục A–H và quay về trang phân tích."""
    target_sub = st.session_state.get("tab3_help_sub_section", "")
    if target_sub:
        st.info(f"📍 **Đang mở chuyên mục:** `{target_sub}` (liên kết đồng bộ từ giao diện Phân hệ 3).")
    c1, c2, c3 = st.columns(3)
    with c1:
        st.button(
            "📋 SOP & Đầu vào",
            key="t3_nav_sop",
            width="stretch",
            on_click=navigate_to_tab3_help,
            args=("1. Hướng dẫn Thao tác (Operational Guide & Practical SOP)",),
        )
    with c2:
        st.button(
            "📐 Phương trình & Mã nguồn",
            key="t3_nav_eq",
            width="stretch",
            on_click=navigate_to_tab3_help,
            args=("3. Phương trình Toán học & Giải thích Biến số (Mathematical Formulations & Parameter Nomenclature)",),
        )
    with c3:
        st.button(
            "🎓 Tự học & Quiz",
            key="t3_nav_sl",
            width="stretch",
            on_click=navigate_to_tab3_help,
            args=("5. Câu hỏi Gợi ý & Chủ đề Tự học (Inquiry-Based Questions & Doctoral Self-Study Topics)",),
        )


def render_tab3_section_overview_and_sop() -> None:
    """Mục A & B: Tổng quan Phân hệ 3, Quy trình thao tác 5 bước & Bảng 6 Tham số Đầu vào."""
    st.markdown(
        r"""
### A. Tổng quan Khoa học Phân hệ 3
- **Mục tiêu:** Phân tích định lượng dữ liệu hòa tan *in vitro* ($t, \%F_{\text{diss}}$) của các công thức thuốc để tạo lập đầu vào phía *in vitro* chuẩn xác cho mô hình tương quan IVIVC:
  1. Tính **Thời gian Hòa tan Trung bình ($MDT_{\text{vitro}}$)** không phụ thuộc mô hình bằng phương pháp diện tích phần bù $ABC$ (`compute_mdt_vitro`).
  2. Khớp đồng thời **6 mô hình động học hòa tan** (*Weibull, Hill, Wagner, Korsmeyer-Peppas, Higuchi, Makoid-Banakar*) kết hợp **Nội suy đơn điệu PCHIP** (`fit_all_dissolution_models`).
  3. Tính **Ma trận Hệ số Khác biệt $f_1$ và Tương đồng $f_2$** theo quy chuẩn cắt mốc $85\%$ của US FDA & EMA (`compute_f1_f2_matrix`).
  4. Khóa **mô hình đại diện (`locked_diss_models`)** có khả năng giải ngược thời gian $t_{\text{vitro}}(p\%)$ sang Phân hệ 4 (Levy Plot) và tính tốc độ giải phóng sang Phân hệ 5–7.
- **Điều kiện áp dụng:** Mỗi công thức cần tối thiểu $3$ điểm thời gian hợp lệ (khuyến nghị $6–12$ mốc), đường hòa tan đơn điệu không giảm và nên có ít nhất $3$ công thức khác biệt tốc độ giải phóng ($f_2 < 50$).

### B. Quy trình Thao tác Thực tế trên Giao diện (SOP 5 Bước)
1. **Bước 1 — Nhập hoặc Nạp Bảng Dữ liệu Hòa tan *In Vitro*:** Nhập cột `Thời gian (h)` và `% Hòa tan (%)` cho từng công thức trong các tab bên trái (hoặc upload CSV/Excel, hoặc nhấn `🔄 Nạp dữ liệu mẫu hòa tan`). Luôn bấm **`💾 Lưu & Áp dụng thay đổi`** trong bảng editor nếu sửa trực tiếp.
2. **Bước 2 — Tính MDT & Khớp Mô hình:** Nhấn nút chính **`🚀 Tính MDT & Khớp Mô hình`** để tính đồng thời $MDT_{\text{vitro}}$, 6 mô hình động học, đường PCHIP và Ma trận $f_1/f_2$.
3. **Bước 3 — Kiểm tra Bảng $MDT_{\text{vitro}}$ & Hộp trắng Toán học:** Kiểm tra thứ tự $MDT_{\text{vitro}}$ tại Mục 1 và mở Expander Hộp trắng bên dưới Mục 2 để đối chiếu từng phân đoạn $\Delta ABC_i$ và $\Delta F_{\text{diss},i}$.
4. **Bước 4 — Đánh giá Xếp hạng 6 Mô hình & Khóa Hàm Đại diện:** Chọn công thức soi chi tiết ở Mục 2, kiểm tra $AIC$, $BIC$, $R^2_{\text{adj}}$, đồ thị chồng lấp 6 đường cong và kiểm tra/điều chỉnh hộp chọn `Mô hình cho [công thức]` truyền sang Phân hệ 4.
5. **Bước 5 — Thẩm định Phân tách Tốc độ Giải phóng qua Ma trận $f_1 / f_2$:** Mở Expander Mục 3 ở cuối trang để xác nhận mọi cặp công thức đều đạt $f_2 < 50$ (hoặc chênh lệch TB $\ge 10\%$) theo tiêu chuẩn xây dựng IVIVC của US FDA (1997).
"""
    )
    with st.expander("📋 Chi tiết 6 Tham số & Tùy chọn Điều khiển Đầu vào Phân hệ 3 (Theo Mã nguồn)", expanded=False):
        for p in TAB3_INPUT_PARAMETERS_HELP.values():
            st.markdown(f"**🔹 {format_help_markdown(p['name_vi'])} (*{format_help_markdown(p['name_en'])}*)**")
            st.markdown(
                f"- **Đơn vị & Miền hợp lệ:** {format_help_markdown(p['unit'])} | {format_help_markdown(p['valid_range'])}\n"
                f"- **Định nghĩa & Vai trò trong code:** {format_help_markdown(p['definition'])} ({format_help_markdown(p['role_in_code'])})\n"
                f"- **Ảnh hưởng & Cảnh báo:** {format_help_markdown(p['impact_when_changed'])} — *{format_help_markdown(p['conditions_and_warnings'])}*"
            )
            st.markdown("---")


def render_tab3_section_theory_and_diagrams() -> None:
    """Mục C & D: Cơ sở khoa học chi tiết (3.1–3.5) + 6 Sơ đồ SVG minh họa + 5 Bảng Cẩm nang Diễn giải."""
    st.markdown("### C. Cơ sở Khoa học & Minh họa Trực quan 6 Phương pháp Phân hệ 3")
    st.markdown("**Sơ đồ Tổng quan Luồng Xử lý Dữ liệu Phân hệ 3 (`core/dissolution.py` → Phân hệ 4–7):**")
    st.markdown(get_tab3_workflow_svg(), unsafe_allow_html=True)

    method_titles = [m["title"] for m in TAB3_SCIENTIFIC_METHODS]
    sel_m_title = st.selectbox(
        "Chọn phương pháp / chức năng để đọc phân tích chuẩn hóa 5 mục (3.1 Tổng quan → 3.5 Ví dụ kiểm chứng):",
        options=method_titles,
        format_func=format_canvas_column_label,
        key="tab3_help_method_selector",
    )
    m_obj = next(m for m in TAB3_SCIENTIFIC_METHODS if m["title"] == sel_m_title)

    with st.container(border=True):
        st.markdown(f"#### {format_help_markdown(m_obj['title'])}")
        sub_tabs = st.tabs(["3.1 Tổng quan", "3.2 Lý thuyết", "3.3 Công thức", "3.4 Hướng dẫn", "3.5 Ví dụ & Hình ảnh"])
        with sub_tabs[0]:
            st.markdown(format_help_markdown(m_obj["overview"]))
        with sub_tabs[1]:
            st.markdown(format_help_markdown(m_obj["theory"]))
        with sub_tabs[2]:
            st.markdown(format_help_markdown(m_obj["equations"]))
        with sub_tabs[3]:
            st.markdown(format_help_markdown(m_obj["usage_guide"]))
        with sub_tabs[4]:
            st.markdown(format_help_markdown(m_obj["example"]))

    st.markdown("### D. Bộ Sơ đồ Trực quan Khoa học Phân hệ 3 (Gallery 6 Sơ đồ)")
    d_tab_titles = [
        "1. Diện tích ABC & MDT",
        "2. Cơ chế Giải phóng ($\\beta$ & $n$)",
        "3. So sánh 6 Mô hình & PCHIP",
        "4. Ma trận $f_1/f_2$ & Cắt 85%",
        "5. Giải ngược cho Levy",
        "6. Chuỗi Pipeline IVIVC",
    ]
    d_tabs = st.tabs(d_tab_titles)
    with d_tabs[0]:
        st.markdown(get_tab3_mdt_abc_svg(), unsafe_allow_html=True)
    with d_tabs[1]:
        st.markdown(get_tab3_release_mechanisms_svg(), unsafe_allow_html=True)
    with d_tabs[2]:
        st.markdown(get_tab3_six_models_comparison_svg(), unsafe_allow_html=True)
    with d_tabs[3]:
        st.markdown(get_tab3_f1_f2_cutoff_svg(), unsafe_allow_html=True)
    with d_tabs[4]:
        st.markdown(get_tab3_model_inversion_levy_svg(), unsafe_allow_html=True)
    with d_tabs[5]:
        st.markdown(get_ivivc_pipeline_svg(), unsafe_allow_html=True)

    st.markdown("### 🔎 Cẩm nang Diễn giải Kết quả, Sai sót & Giới hạn Phương pháp")
    for guide in TAB3_RESULT_METRICS_GUIDE:
        with st.expander(f"📌 {format_help_markdown(guide['metric'])}", expanded=False):
            st.markdown(
                f"- **1. Ý nghĩa & Công thức:** {format_help_markdown(guide['q1_meaning'])}\n"
                f"- **2. Ngưỡng Đánh giá Tốt / Cảnh báo:** {format_help_markdown(guide['q2_good_bad'])}\n"
                f"- **3. Kết luận Khoa học Được phép:** {format_help_markdown(guide['q3_conclusion'])}\n"
                f"- **4. KHÔNG Được phép Kết luận:** {format_help_markdown(guide['q4_NOT_conclude'])}\n"
                f"- **5. Yếu tố Ảnh hưởng Chính:** {format_help_markdown(guide['q5_influence_factors'])}\n"
                f"- **6. Kiểm tra Chéo Độc lập:** {format_help_markdown(guide['q6_cross_check'])}"
            )


def render_tab3_section_equations() -> None:
    """Mục 3: Toàn bộ Hệ phương trình Toán học & Đối chiếu Lý thuyết vs Thực thi Code Phân hệ 3."""
    st.markdown(
        r"""
### 1. Thời gian Hòa tan Trung bình ($MDT_{\text{vitro}}$) — `compute_mdt_vitro()` (`core/dissolution.py`)
- **Công thức Hình thang Rời rạc thực thi trong mã nguồn (chèn $(0,0)$ nếu $t_0 > 0$, cắt giới hạn $[0, 100\%]$):**
  $$t_{\text{tb},i} = \frac{t_i + t_{i+1}}{2}\ [\text{h}] \quad ; \quad \Delta t_i = t_{i+1} - t_i\ [\text{h}] \quad ; \quad \Delta F_{\text{diss},i} = F_{i+1} - F_i\ [\%]$$
  $$\Delta ABC_i = \left(F_{\text{last}} - \frac{F_i + F_{i+1}}{2}\right)\Delta t_i\ [\%\cdot\text{h}] \quad \Longrightarrow \quad ABC = \sum_{i} \Delta ABC_i = \sum_{i} t_{\text{tb},i}\,\Delta F_{\text{diss},i} \quad ; \quad MDT_{\text{vitro}} = \frac{ABC}{F_{\text{last}}}\ [\text{h}]$$
- **Điều kiện hợp lệ trong code:** Trả về giá trị hữu hạn khi $F_{\text{last}} > 0$ và mọi phân đoạn thỏa $\Delta F_{\text{diss},i} \ge 0$; nếu có phân đoạn âm, hàm trả về `NaN` để loại khỏi IVIVC Mức B.

### 2. Sáu Phương trình Động học Hòa tan & Công thức Giải ngược (`core/dissolution.py`)
- **1. Weibull ($p=4$: $\alpha, \beta, F_{\text{max}}, T_{\text{lag}}$):**
  $$F_{\text{diss}}(t) = F_{\text{max}}\left[1 - \exp\left(-\frac{\max(t - T_{\text{lag}}, 0)^\beta}{\alpha}\right)\right] \quad \Big| \quad t_{\text{vitro}}(p\%) = T_{\text{lag}} + \left[-\alpha\ln\left(1 - \frac{p\%}{F_{\text{max}}}\right)\right]^{1/\beta}$$
- **2. Hill / Sigmoid $E_{\text{max}}$ ($p=4$: $t_{50}, \gamma, F_{\text{max}}, T_{\text{lag}}$):**
  $$F_{\text{diss}}(t) = F_{\text{max}}\frac{\max(t - T_{\text{lag}}, 0)^\gamma}{t_{50}^\gamma + \max(t - T_{\text{lag}}, 0)^\gamma} \quad \Big| \quad t_{\text{vitro}}(p\%) = T_{\text{lag}} + t_{50}\left(\frac{p\% / F_{\text{max}}}{1 - p\% / F_{\text{max}}}\right)^{1/\gamma}$$
- **3. Wagner Bậc 1 ($p=3$: $k_d, F_{\text{max}}, T_{\text{lag}}$):**
  $$F_{\text{diss}}(t) = F_{\text{max}}\left[1 - \exp\left(-k_d \max(t - T_{\text{lag}}, 0)\right)\right] \quad \Big| \quad t_{\text{vitro}}(p\%) = T_{\text{lag}} - \frac{1}{k_d}\ln\left(1 - \frac{p\%}{F_{\text{max}}}\right)$$
- **4. Korsmeyer-Peppas ($p=2$: $k_{KP}, n$, ưu tiên khớp ở $F \le 65\%$ nếu $\ge 3$ điểm):**
  $$F_{\text{diss}}(t) = \min\left(k_{KP} \cdot t^n,\ 100\right) \quad \text{(Chỉ nghiệm đúng cơ chế khi } F_{\text{diss}}(t) \le 60\%\text{)}$$
- **5. Higuchi ($p=1$: $k_H$):**
  $$F_{\text{diss}}(t) = \min\left(k_H \sqrt{t},\ 100\right)$$
- **6. Makoid-Banakar ($p=3$: $k_{MB}, n, c$):**
  $$F_{\text{diss}}(t) = \operatorname{clip}\left(k_{MB} \cdot t^n \cdot e^{-c t},\ 0,\ 105\right) \quad \text{với đỉnh toán học tại } t_{\text{peak}} = \frac{n}{c}$$

### 3. Chỉ số Lựa chọn Mô hình (`compute_gof_metrics` với $w = 1$) & Hệ số $f_1 / f_2$ (`compute_f1_f2`)
- **Các chỉ số hiển thị trong Bảng 2 (`ranking_df`):**
  $$WSS = SSR = \sum_{i=1}^{N}\left(F_{\text{obs},i} - F_{\text{pred},i}\right)^2 \quad ; \quad R^2_{\text{adj}} = 1 - \frac{(1 - R^2)(N - 1)}{N - p - 1} \quad ; \quad AIC = N\ln(WSS) + 2p \quad ; \quad BIC = N\ln(WSS) + p\ln(N)$$
- **Công thức mở rộng kiểm tra cỡ mẫu nhỏ ($N/p < 40$) & $RMSE$:**
  $$AIC_c = AIC + \frac{2p(p + 1)}{N - p - 1} \quad ; \quad RMSE = \sqrt{\frac{WSS}{N}}$$
- **Ma trận Tương đồng Hòa tan (loại $t=0$, cắt sau tối đa 1 điểm $> 85\%$):**
  $$f_1 = \frac{\sum_{t=1}^{n} |R_t - T_t|}{\sum_{t=1}^{n} R_t} \times 100\ [\%] \quad ; \quad f_2 = 50\log_{10}\left\{\left[1 + \frac{1}{n}\sum_{t=1}^{n}(R_t - T_t)^2\right]^{-0.5} \times 100\right\}$$

| Ký hiệu / Cột trên UI | Đơn vị | Vai trò Thực tế trong Phân hệ 3 |
| :--- | :--- | :--- |
| $MDT_{\text{vitro}}, ABC, F_{\text{last}}$ | $\text{h}, \%\cdot\text{h}, \%$ | Thời gian hòa tan trung bình không phụ thuộc mô hình ($ABC / F_{\text{last}}$) gửi sang IVIVC Mức B |
| $\alpha, \beta, F_{\text{max}}, T_{\text{lag}}$ | $\text{h}^\beta, -, \%, \text{h}$ | Bộ 4 tham số mô hình Weibull ($\beta = 1$: bậc 1; $\beta > 1$: Sigmoid) |
| $t_{50}, \gamma$ | $\text{h}, -$ | Thời điểm hòa tan 50% của $F_{\text{max}}$ và độ dốc Sigmoid trong mô hình Hill |
| $k_d$ | $\text{h}^{-1}$ | Hằng số tốc độ hòa tan bậc 1 trong mô hình Wagner |
| $k_{KP}, n, k_H$ | $\%\cdot\text{h}^{-n}, -, \%\cdot\text{h}^{-0.5}$ | Hệ số tốc độ và số mũ khuếch tán (chỉ giải thích cơ chế khi $F_{\text{diss}} \le 60\%$) |
| $k_{MB}, n, c$ | — | Tham số Makoid-Banakar; cần kiểm tra $t_{\text{last}} \le n/c$ tránh đuôi đi xuống |
| $WSS, R^2_{\text{adj}}, AIC, BIC$ | $\%^2, -, -, -$ | Thước đo khớp phi tuyến không trọng số ($AIC$ nhỏ nhất chọn mô hình tối ưu) |
| $f_1, f_2$ | $\%, [0–100]$ | Hệ số khác biệt và tương đồng (IVIVC cần $f_2 < 50$; tương đồng lô cần $f_2 \ge 50, f_1 \le 15\%$) |
"""
    )


def render_tab3_section_glossary() -> None:
    """Mục E: Hệ thống tra cứu 28 Thuật ngữ Chuyên ngành Phân hệ 3 theo Nhóm & Từ khóa."""
    st.markdown("Tra cứu nhanh **28 thuật ngữ cốt lõi** của Phân hệ 3 (hỗ trợ tìm theo Tiếng Việt, Tiếng Anh, ký hiệu/viết tắt):")
    c_f1, c_f2 = st.columns([1.0, 1.2])
    with c_f1:
        sel_cat = st.selectbox(
            "Lọc theo nhóm lĩnh vực:",
            options=["Tất cả (28 thuật ngữ)"] + TAB3_GLOSSARY_CATEGORIES,
            format_func=format_canvas_column_label,
            key="tab3_glossary_cat_filter",
        )
    with c_f2:
        kw = st.text_input("Tìm thuật ngữ (Việt / Anh / Ký hiệu):", key="tab3_glossary_search")

    kw_norm = normalize_math_for_search(kw)
    filtered = []
    for g in TAB3_GLOSSARY_ENTRIES:
        if sel_cat != "Tất cả (28 thuật ngữ)" and g["category"] != sel_cat:
            continue
        if kw_norm:
            hay = normalize_math_for_search(
                f"{g['term_vi']} {g['term_en']} {g['abbr']} {g['definition']} {g['role_in_tab3']}"
            )
            if kw_norm not in hay:
                continue
        filtered.append(g)

    st.caption(f"Đang hiển thị **{len(filtered)} / {len(TAB3_GLOSSARY_ENTRIES)}** thuật ngữ.")
    for g in filtered:
        with st.container(border=True):
            st.markdown(f"**{format_help_markdown(g['term_vi'])}** (*{format_help_markdown(g['term_en'])}*) — Ký hiệu: {format_help_markdown(g['abbr'])}")
            st.markdown(
                f"- **Định nghĩa:** {format_help_markdown(g['definition'])}\n"
                f"- **Vai trò tại Phân hệ 3:** {format_help_markdown(g['role_in_tab3'])}\n"
                f"- **Công thức / Đơn vị:** {format_help_markdown(g['formula_unit'])} | **Ví dụ:** {format_help_markdown(g['example'])}\n"
                f"- **Chủ đề liên quan:** {format_help_markdown(g['related_topics'])}"
            )


def render_tab3_section_questions_and_self_learning() -> None:
    """Mục F & G: 8 Chủ đề Tự học (3 cấp độ) + Ngân hàng 16 Câu hỏi Gợi ý & Tự kiểm tra."""
    mode_tabs = st.tabs(["🎓 8 Chủ đề Tự học (3 Cấp độ)", "❓ 16 Câu hỏi Gợi ý & Kiểm tra (Quiz)"])

    with mode_tabs[0]:
        st.markdown("Lựa chọn cấp độ và bài học theo cấu trúc 10 phần chuẩn (kèm sơ đồ minh họa và Quiz tự kiểm tra):")
        lvl = st.radio(
            "Lọc theo cấp độ đào tạo:",
            options=["Tất cả (8 bài)", "1. Cơ bản (Basic)", "2. Trung cấp (Intermediate)", "3. Nâng cao (Advanced)"],
            horizontal=True,
            key="tab3_sl_level_filter",
        )
        topics = [t for t in TAB3_SELF_LEARNING_TOPICS if lvl == "Tất cả (8 bài)" or t["level"] == lvl]
        sel_t_title = st.selectbox(
            "Chọn bài học:",
            options=[t["title"] for t in topics],
            format_func=format_canvas_column_label,
            key="tab3_sl_topic_select",
        )
        sl = next(t for t in topics if t["title"] == sel_t_title)

        st.markdown(f"#### {format_help_markdown(sl['title'])}")
        st.caption(f"Cấp độ: `{sl['level']}` | Kiến thức nền tảng cần có: *{format_help_markdown(sl['prerequisites'])}*")
        st.markdown("**🎯 Mục tiêu học tập:**")
        st.markdown("Sau khi hoàn thành bài học này, người học có thể:")
        for obj in sl["objectives"]:
            st.markdown(f"- {format_help_markdown(obj)}")
        st.markdown("**📖 Nội dung Lý thuyết:**")
        st.markdown(format_help_markdown(sl["theory"]))
        st.markdown("**📐 Phương trình & Công thức Trọng tâm:**")
        st.markdown(format_help_markdown(sl["equations"]))
        st.markdown("**🖼️ Sơ đồ Minh họa Trực quan:**")
        render_tab3_diagram_by_type(sl["diagram_type"])
        st.markdown("**🧪 Ví dụ Thực hành & Đối chiếu trên Ứng dụng:**")
        st.markdown(format_help_markdown(sl["practical_example"]))
        st.markdown("**📌 Điểm Cốt lõi Cần Ghi nhớ:**")
        for tk in sl["key_takeaways"]:
            st.markdown(f"- {format_help_markdown(tk)}")
        st.markdown("---")
        qz = sl["quiz"]
        _render_question_widget(
            {
                "question": qz["question"],
                "options": qz["options"],
                "correct_idx": qz["correct_idx"],
                "hint": "Xem lại phần Lý thuyết và Phương trình ngay phía trên bài học.",
                "explanation": qz["explanation"],
            },
            widget_key=f"tab3_sl_quiz_{sl['id']}",
        )
        ref_n = sl["references_and_next"]
        st.info(
            f"📚 **Tham khảo:** {format_help_markdown(ref_n['refs'])} | "
            f"➡️ **Bài học tiếp theo:** *{format_help_markdown(ref_n['next_topic_title'])}*"
        )

    with mode_tabs[1]:
        st.markdown("Hệ thống **16 câu hỏi gợi ý** chia theo 4 mục tiêu tư duy và 3 cấp độ:")
        q_types = [
            "Tất cả (16 câu)",
            "7.1. Câu hỏi hiểu khái niệm",
            "7.2. Câu hỏi hiểu phương pháp",
            "7.3. Câu hỏi diễn giải kết quả",
            "7.4. Câu hỏi nâng cao",
        ]
        sel_qt = st.selectbox("Lọc theo nhóm câu hỏi:", options=q_types, key="tab3_gq_type_filter")
        qs = [q for q in TAB3_GUIDING_QUESTIONS if sel_qt == "Tất cả (16 câu)" or q["q_type"] == sel_qt]
        for q in qs:
            with st.container(border=True):
                st.caption(f"`{q['id']}` • {q['q_type']} • Cấp độ: **{q['level']}** • Hình thức: *{q['format']}*")
                _render_question_widget(q, widget_key=f"tab3_gq_widget_{q['id']}")


def render_tab3_section_references() -> None:
    """Mục H: Danh mục 9 Tài liệu Tham khảo Học thuật & Hướng dẫn Pháp quy Phân hệ 3."""
    st.markdown("Tài liệu học thuật và hướng dẫn cơ quan quản lý làm cơ sở cho các thuật toán trong Phân hệ 3:")
    for idx, ref in enumerate(TAB3_REFERENCES_LIST, start=1):
        st.markdown(f"{idx}. **[{ref['code']}]** {format_help_markdown(ref['citation'])}")
        st.caption(f"↳ *Vai trò đối chiếu:* {format_help_markdown(ref['relevance'])}")


# ==============================================================================
# 8. CÁC HÀM RENDER TRỢ GIÚP THEO NGỮ CẢNH (CONTEXTUAL LEARNING TRÊN tab3_dissolution.py)
# ==============================================================================

def render_tab3_contextual_quick_bar() -> None:
    """Thanh truy cập nhanh & Learning Drawer ngay đầu giao diện Phân hệ 3."""
    with st.container(border=True):
        c_title, b1, b2, b3, b4 = st.columns([2.2, 1.0, 1.0, 1.0, 1.0], vertical_alignment="center")
        with c_title:
            st.markdown("🧭 **Trung tâm Học tập Ngữ cảnh Phân hệ 3** *(Học & đối chiếu ngay trên màn hình làm việc)*")
        with b1:
            if st.button("🖼️ Sơ đồ ABC & $f_2$", key="ctx_btn_open_theory_tab3", width="stretch"):
                navigate_to_tab3_help("2. Tóm tắt Lý thuyết (Sơ đồ Minh họa) & Tiêu chuẩn Pháp quy (Theory, Diagrams & Regulatory Standards)")
                st.rerun()
        with b2:
            if st.button("📖 Từ điển (28 từ)", key="ctx_btn_open_glossary_tab3", width="stretch"):
                navigate_to_tab3_help("4. Thuật ngữ (UI-Mapped Bilingual Technical Glossary)")
                st.rerun()
        with b3:
            if st.button("🎓 8 Bài Tự học", key="ctx_btn_open_sl_tab3", width="stretch"):
                navigate_to_tab3_help("5. Câu hỏi Gợi ý & Chủ đề Tự học (Inquiry-Based Questions & Doctoral Self-Study Topics)")
                st.rerun()
        with b4:
            if st.button("📐 Công thức Code", key="ctx_btn_open_eq_tab3", width="stretch"):
                navigate_to_tab3_help("3. Phương trình Toán học & Giải thích Biến số (Mathematical Formulations & Parameter Nomenclature)")
                st.rerun()

    with st.expander("💡 Góc Học nhanh theo Ngữ cảnh: Chuỗi xử lý Hòa tan In Vitro → Levy Plot & IVIVC (Bấm để mở/đóng)", expanded=False):
        ctx_tabs = st.tabs(["A. Tóm tắt Quy trình", "B. Công thức Trọng tâm", "C. Sơ đồ Trực quan", "D. Lộ trình Tự học", "E. Tự kiểm tra (Quiz)"])
        with ctx_tabs[0]:
            st.markdown(
                r"""
- **3 nguyên tắc vàng khi thao tác tại Phân hệ 3:**
  1. Đảm bảo bảng `(Thời gian, % Hòa tan)` có tối thiểu $3$ mốc, đơn điệu không giảm ($\Delta F_{\text{diss}} \ge 0$) và bấm **`💾 Lưu & Áp dụng thay đổi`** rồi **`🚀 Tính MDT & Khớp Mô hình`**.
  2. Kiểm tra **Ma trận $f_1 / f_2$** ở Mục 3: Khác với tương đồng lô ($f_2 \ge 50$), bộ công thức xây dựng IVIVC (Chậm – TB – Nhanh) bắt buộc phải **phân tách tốc độ rõ rệt ($f_2 < 50$)**.
  3. Khóa mô hình có **$AIC$ nhỏ nhất** và dạng đường cong tự nhiên (**Weibull, Hill, Wagner** hoặc **PCHIP** nếu 2 pha). **Tránh khóa Korsmeyer-Peppas / Higuchi** khi $F_{\text{diss}} > 60\%$.
"""
            )
        with ctx_tabs[1]:
            st.markdown(
                r"""
- **Thời gian Hòa tan Trung bình ($MDT_{\text{vitro}}$):**
  $$MDT_{\text{vitro}} = \frac{ABC}{F_{\text{last}}} = \frac{\sum_i \left(F_{\text{last}} - \frac{F_i + F_{i+1}}{2}\right)\Delta t_i}{F_{\text{last}}}\ [\text{h}]$$
- **Mô hình Weibull (Mặc định tối ưu trên bộ mẫu) & Tiêu chuẩn $AIC$:**
  $$F_{\text{diss}}(t) = F_{\text{max}}\left[1 - \exp\left(-\frac{(t - T_{\text{lag}})^\beta}{\alpha}\right)\right] \quad ; \quad AIC = N\ln(WSS) + 2p$$
"""
            )
        with ctx_tabs[2]:
            d1, d2 = st.columns(2)
            with d1:
                st.markdown(get_tab3_mdt_abc_svg(), unsafe_allow_html=True)
            with d2:
                st.markdown(get_tab3_f1_f2_cutoff_svg(), unsafe_allow_html=True)
        with ctx_tabs[3]:
            st.markdown(
                r"""
- **Lộ trình tự học gắn liền với Phân hệ 3:**
  - 🟢 **Cơ bản:** *Bài B1 ($MDT_{\text{vitro}}$ & $ABC$)* • *Bài B2 (Weibull, Hill, Wagner)* • *Bài B3 (Ma trận $f_1/f_2$ & Quy tắc cắt 85%)*.
  - 🔵 **Trung cấp:** *Bài I1 (Cơ chế giải phóng Peppas $n \le 60\%$)* • *Bài I2 (Makoid-Banakar & $AIC/BIC/AIC_c$)* • *Bài I3 (Nội suy đơn điệu PCHIP)*.
  - 🟣 **Nâng cao:** *Bài A1 (Môi trường Biorelevant & Sink Condition)* • *Bài A2 (Lan truyền sai số giải ngược sang Phân hệ 4–7)*.
"""
            )
        with ctx_tabs[4]:
            _render_question_widget(TAB3_GUIDING_QUESTIONS[0], "tab3_ctx_pre_quiz")


def render_tab3_input_contextual_popover() -> None:
    """Popover trợ giúp theo ngữ cảnh ngay tại khu vực nhập Bảng dữ liệu Hòa tan In Vitro."""
    with st.popover("❓ Yêu cầu Dữ liệu Hòa tan, Sink Condition & Lưu ý Nhập liệu", width="stretch"):
        st.markdown("#### ⚙️ Hướng dẫn Đầu vào Phân hệ 3")
        for key_name in ("df_diss_dict", "btn_fit_tab3"):
            p = TAB3_INPUT_PARAMETERS_HELP[key_name]
            st.markdown(f"**• {format_help_markdown(p['name_vi'])} ({format_help_markdown(p['unit'])}):** {format_help_markdown(p['definition'])}")
            st.caption(f"👉 *Ảnh hưởng:* {format_help_markdown(p['impact_when_changed'])} | {format_help_markdown(p['conditions_and_warnings'])}")
        st.markdown("---")
        _render_question_widget(TAB3_GUIDING_QUESTIONS[9], "tab3_ctx_input_quiz")
        if st.button("📖 Xem SOP & Toàn bộ 6 Tham số Phân hệ 3", key="ctx_btn_tab3_in_to_help"):
            navigate_to_tab3_help("1. Hướng dẫn Thao tác (Operational Guide & Practical SOP)")
            st.rerun()


def render_tab3_mdt_contextual_popover() -> None:
    """Popover hướng dẫn diễn giải MDT_vitro và Diện tích Phần bù ABC tại Mục 1."""
    with st.popover(r"🔬 Diễn giải $MDT_{\text{vitro}}$ & $ABC$", width="content"):
        st.markdown(r"#### ⏱️ Cẩm nang Đọc Bảng Thời gian Hòa tan Trung bình ($MDT_{\text{vitro}}$)")
        st.markdown(get_tab3_mdt_abc_svg(), unsafe_allow_html=True)
        guide_mdt = TAB3_RESULT_METRICS_GUIDE[0]
        st.markdown(f"**• Ý nghĩa:** {format_help_markdown(guide_mdt['q1_meaning'])}")
        st.markdown(f"**• Đánh giá:** {format_help_markdown(guide_mdt['q2_good_bad'])}")
        st.markdown(f"**• Lưu ý giới hạn:** {format_help_markdown(guide_mdt['q4_NOT_conclude'])}")
        st.markdown("---")
        _render_question_widget(TAB3_GUIDING_QUESTIONS[2], "tab3_ctx_mdt_quiz")
        if st.button("📘 Học chi tiết Bài B1 ($MDT$ & $ABC$)", key="ctx_btn_tab3_mdt_to_sl"):
            navigate_to_tab3_help("5. Câu hỏi Gợi ý & Chủ đề Tự học (Inquiry-Based Questions & Doctoral Self-Study Topics)", "SL3_B1")
            st.rerun()


def render_tab3_models_contextual_popover() -> None:
    """Popover hướng dẫn chọn Mô hình Hòa tan Tối ưu, Cơ chế Giải phóng & Giải ngược Levy tại Mục 2."""
    with st.popover(r"🧭 Chọn Mô hình Tối ưu, Cơ chế ($\beta, n$) & Khóa Hàm cho Phân hệ 4", width="content"):
        st.markdown("#### 🏆 Hướng dẫn So sánh 6 Mô hình Động học & Nội suy PCHIP")
        st.markdown(get_tab3_release_mechanisms_svg(), unsafe_allow_html=True)
        st.markdown(get_tab3_six_models_comparison_svg(), unsafe_allow_html=True)
        p_lock = TAB3_INPUT_PARAMETERS_HELP["ui_tab3_lock_model"]
        st.markdown(f"**• Nguyên tắc Khóa Mô hình:** {format_help_markdown(p_lock['scientific_meaning'])}")
        st.caption(f"⚠️ {format_help_markdown(p_lock['conditions_and_warnings'])}")
        st.markdown("---")
        _render_question_widget(TAB3_GUIDING_QUESTIONS[4], "tab3_ctx_models_quiz")
        if st.button("📐 Xem đầy đủ Phương trình & Bẫy Mô hình (Mục 3)", key="ctx_btn_tab3_mod_to_eq"):
            navigate_to_tab3_help("3. Phương trình Toán học & Giải thích Biến số (Mathematical Formulations & Parameter Nomenclature)")
            st.rerun()


def render_tab3_whitebox_mdt_guide() -> None:
    """Hướng dẫn đối chiếu tính tay ngay bên trong Expander Hộp trắng MDT."""
    with st.container(border=True):
        st.markdown(r"##### 🧮 Hướng dẫn Kiểm chứng Hộp trắng Tính $MDT_{\text{vitro}}$")
        st.markdown(
            r"""
- **Kiểm tra 1 (Bảo toàn đơn điệu):** Cột $\Delta F_{\text{diss}}$ (%) bắt buộc phải $\ge 0$ ở mọi hàng; chỉ cần 1 khoảng bị âm do nhiễu đo phổ quang, hàm `compute_mdt_vitro()` sẽ trả về `NaN`.
- **Kiểm tra 2 (Đẳng thức Tích phân từng phần):** Cộng tất cả giá trị trong cột $t_{\text{tb}} \cdot \Delta F_{\text{diss}}$ và đối chiếu với tổng cột $\Delta ABC$ (%·h) — hai tổng này **luôn bằng nhau tuyệt đối ($= ABC$)**!
- **Kiểm tra 3 (Phép chia cuối):** Lấy tổng $ABC$ (%·h) chia cho `% Hòa tan tại mẫu cuối` ($F_{\text{last}}$) để kiểm tra lại con số $MDT_{\text{vitro}}\ (\text{h})$.
"""
        )
        c_wb1, c_wb2 = st.columns([1.4, 1.0])
        with c_wb1:
            st.caption(f"💡 **Câu hỏi tự kiểm tra:** *{format_help_markdown(TAB3_GUIDING_QUESTIONS[9]['question'])}*")
        with c_wb2:
            if st.button("🎓 Học Bài I3 & Bài A2 trong Trung tâm Trợ giúp", key="ctx_btn_tab3_wb_to_sl"):
                navigate_to_tab3_help("5. Câu hỏi Gợi ý & Chủ đề Tự học (Inquiry-Based Questions & Doctoral Self-Study Topics)", "SL3_A2")
                st.rerun()


def render_tab3_f1f2_contextual_popover() -> None:
    """Popover hướng dẫn đọc Ma trận f1 / f2 và Quy tắc cắt mốc 85% tại Mục 3."""
    with st.popover(r"🔬 Giải thích Quy tắc 85% & Ngưỡng $f_2$ cho IVIVC", width="stretch"):
        st.markdown("#### 📊 Cẩm nang Đọc Ma trận Tương đồng Hòa tan $f_1 / f_2$")
        st.markdown(get_tab3_f1_f2_cutoff_svg(), unsafe_allow_html=True)
        guide_f = TAB3_RESULT_METRICS_GUIDE[4]
        st.markdown(f"**• Đánh giá đúng ngữ cảnh:** {format_help_markdown(guide_f['q2_good_bad'])}")
        st.markdown(f"**• Sai lầm cần tránh:** {format_help_markdown(guide_f['q4_NOT_conclude'])}")
        st.markdown("---")
        _render_question_widget(TAB3_GUIDING_QUESTIONS[7], "tab3_ctx_f1f2_quiz")
        if st.button("📘 Học chi tiết Bài B3 ($f_1/f_2$ & Quy tắc 85%)", key="ctx_btn_tab3_f1f2_to_sl"):
            navigate_to_tab3_help("5. Câu hỏi Gợi ý & Chủ đề Tự học (Inquiry-Based Questions & Doctoral Self-Study Topics)", "SL3_B3")
            st.rerun()
