# -*- coding: utf-8 -*-
r"""
Trung tâm Trợ giúp & Học tập Khoa học theo Ngữ cảnh – Phân hệ 4 (Context-Aware Scientific Help & Learning Center).
Nguồn dữ liệu tập trung duy nhất (Single Source of Truth) phục vụ đồng thời:
1. Hệ thống Trợ giúp Tập trung (Centralized Help Pane: 6 mục chuẩn hóa cho Phân hệ 4).
2. Hệ thống Trợ giúp & Học tập theo Ngữ cảnh (Contextual Quick Bar, Popovers cho Cấu hình & Levels A–D).

Nội dung được chuẩn hóa nghiêm ngặt theo mã nguồn thực tế của ứng dụng:
- tabs/tab4_ivivc_levels.py (compute_all_ivivc_levels, render_tab4, LEVEL_A/LEVY/LEVEL_BC sub-tabs)
- core/ivivc.py (LEVEL_A_MODEL_NAMES, LEVY_MODEL_NAMES, LEVEL_BC_MODEL_NAMES,
  physical_absorption_fraction, build_levy_plot_and_level_a, build_level_b_correlation,
  build_level_c_correlations, build_level_d_correlation)
"""

from typing import Any, Dict, List, Optional
import streamlit as st

from components.math_display import (
    format_canvas_column_label,
    format_help_markdown,
    normalize_math_for_search,
)
from components.svg_diagrams import (
    get_tab4_bcs_ivivc_matrix_svg,
    get_tab4_four_levels_comparison_svg,
    get_tab4_levy_time_scaling_svg,
    get_tab4_nonlinear_level_a_svg,
    get_tab4_physical_boundary_correction_svg,
    get_tab4_workflow_svg,
)


def navigate_to_tab4_help(
    section_code: str = "1. Hướng dẫn Thao tác (Operational Guide & Practical SOP)",
    sub_item_id: Optional[str] = None,
) -> None:
    """
    Liên kết hai chiều từ giao diện Phân hệ 4 sang Trung tâm Trợ giúp Tập trung.
    Mở bảng trợ giúp bên phải và điều hướng tới đúng mục chuyên môn.
    """
    st.session_state["show_help_pane"] = True
    st.session_state["_sync_help_toggle_pending"] = True
    st.session_state["_help_browse_chapter"] = "Phân hệ 4"
    st.session_state["tab4_help_sub_section"] = section_code
    st.session_state["tab4_help_target_item"] = sub_item_id or ""


# ==============================================================================
# 1. THAM SỐ & TÙY CHỌN CẤU HÌNH ĐẦU VÀO PHÂN HỆ 4 (KHỚP TABS/TAB4 & CORE/IVIVC)
# ==============================================================================

TAB4_INPUT_PARAMETERS_HELP: Dict[str, Dict[str, str]] = {
    "ivivc_selected_formulations": {
        "id": "param_t4_sel_forms",
        "name_vi": "Danh sách Công thức Thiết lập IVIVC",
        "name_en": "Formulations Selected for IVIVC Modeling",
        "state_key": "ivivc_selected_formulations",
        "widget_key": "ui_tab4_sel_forms",
        "unit": "Danh sách công thức",
        "valid_range": "Mã nguồn cho phép ≥ 1 công thức để thiết lập Mức A thăm dò; Mức B/C/D cần ≥ 2 công thức; FDA (1997) khuyến nghị ≥ 3 công thức (Chậm – Trung bình – Nhanh).",
        "definition": (
            "Tập hợp các công thức thuốc dùng để ghép cặp hồ sơ hòa tan in vitro (Phân hệ 3) "
            "và hồ sơ hấp thu in vivo (Phân hệ 2) nhằm hồi quy phương trình IVIVC."
        ),
        "scientific_meaning": (
            "Các công thức huấn luyện cần có sự khác biệt rõ rệt về tốc độ giải phóng (chênh lệch > 10% tại các mốc chính) "
            "để tạo miền phủ dữ liệu rộng cho cả phương trình Level A và dải Safe Space ở Phân hệ 6."
        ),
        "role_in_code": (
            "Lọc cặp `deconv_by_form` và `diss_models_by_form` trong `compute_all_ivivc_levels()`, "
            "đồng thời ghi nhận `calibration_range = (0.0, calibration.max())` (neo tại gốc vật lý 0%) vào `locked_ivivc_model`."
        ),
        "impact_when_changed": (
            "Loại bớt một công thức khỏi danh sách (ví dụ giữ lại công thức Test làm thẩm định ngoại bộ cho Phân hệ 5) "
            "sẽ làm thay đổi phương trình hồi quy Level A/B/C/D và phạm vi hiệu chuẩn `calibration_range`."
        ),
        "conditions_and_warnings": (
            "Mỗi công thức được chọn bắt buộc phải có sẵn kết quả giải chập ở Phân hệ 2 và mô hình hòa tan đã khóa ở Phân hệ 3."
        ),
    },
    "ivivc_deconv_source": {
        "id": "param_t4_deconv_src",
        "name_vi": "Nguồn % Hấp thu In Vivo (%F_abs từ Phân hệ 2)",
        "name_en": "In Vivo Deconvolution Source Method",
        "state_key": "ivivc_deconv_source",
        "widget_key": "ui_tab4_deconv_src",
        "unit": "Phương pháp giải chập",
        "valid_range": "4 phương pháp trong DECONV_METHODS: Loo-Riegelman (Proost 1985), Volterra-Tikhonov, Wagner-Nelson cổ điển, Wagner-Nelson hiệu chỉnh.",
        "definition": (
            "Chỉ định hồ sơ phần trăm tích lũy hấp thu theo thời gian `%F_abs(t)` từ thuật toán giải chập nào "
            "ở Phân hệ 2 được đưa vào ghép cặp với `%F_diss(t)`."
        ),
        "scientific_meaning": (
            "Lựa chọn nguồn giải chập quyết định hình dạng đường cong `%F_abs(t)` đầu vào: nếu dược động học là 2 hoặc 3 ngăn "
            "nhưng dùng Wagner-Nelson 1 ngăn, thành phần phân bố ngoại vi bị gộp vào hấp thu gây lệch pha đầu của Level A."
        ),
        "role_in_code": (
            "Đọc từ `st.session_state['deconv_stage'][f][deconv_src]` bên trong `compute_all_ivivc_levels()`."
        ),
        "impact_when_changed": (
            "Thay đổi trực tiếp dữ liệu trục tung (`%F_abs`) của Level A và các phân vị thời gian `t_vivo` trên Đồ thị Levy."
        ),
        "conditions_and_warnings": (
            "Nên chọn nhất quán với số ngăn UIR đã khóa ở Phân hệ 1 (Volterra–Tikhonov cho mọi 1–3 ngăn; Loo-Riegelman cho 2 ngăn)."
        ),
    },
    "ivivc_use_levy_scaling": {
        "id": "param_t4_use_levy",
        "name_vi": "Bật/Tắt Đồng bộ Thang thời gian qua Đồ thị Levy",
        "name_en": "Enable Levy Plot Time-Scaling",
        "state_key": "ivivc_use_levy_scaling",
        "widget_key": "ui_tab4_use_levy",
        "unit": "Boolean (Bật/Tắt)",
        "valid_range": "True (khuyến nghị khi tốc độ ống nghiệm khác cơ thể) hoặc False (ghép trực tiếp t_vitro = t_vivo).",
        "definition": (
            "Cơ chế thiết lập hàm quan hệ `t_vivo = f(t_vitro)` tại các phân vị hấp thu/hòa tan 10%–90% "
            "nhằm nội suy `%F_diss` tại thời điểm tương ứng `t_vitro* = f⁻¹(t_vivo)`."
        ),
        "scientific_meaning": (
            "Môi trường hòa tan in vitro (pH, khuấy trộn 50–100 rpm) thường giải phóng nhanh hơn hoặc có độ trễ khác biệt so với ống tiêu hóa. "
            "Levy Plot khắc phục sai lệch thang thời gian (time-scale shift) trước khi kiểm tra tương quan điểm–điểm."
        ),
        "role_in_code": (
            "Truyền biến `use_levy_scaling` vào `build_levy_plot_and_level_a()` trong `core/ivivc.py` và lưu cờ tương ứng trong `locked_ivivc_model` để Phân hệ 5–7 áp dụng nghịch đảo giống hệt lúc tích chập."
        ),
        "impact_when_changed": (
            "Khi tắt Levy Scaling, hệ thống quy định `t_vivo = t_vitro` (hệ số dốc `b = 1, a = 0`); nếu hai thang thời gian vốn lệch nhau, đồ thị Level A sẽ cong hình chuối giả tạo dù giải phóng đồng biến."
        ),
        "conditions_and_warnings": (
            "FDA cho phép dùng hàm co giãn thời gian miễn là hàm này giống nhau cho tất cả các công thức trong mô hình (formula-independent time scaling)."
        ),
    },
    "ivivc_response_mode": {
        "id": "param_t4_response_mode",
        "name_vi": "Chế độ Biến đáp ứng In Vivo (%F_abs chuẩn hóa vs. %F(t) theo liều)",
        "name_en": "In Vivo Response Mode (%F_abs vs %F Dose Fraction)",
        "state_key": "ivivc_response_mode",
        "widget_key": "ui_tab4_response_mode",
        "unit": "Chế độ tính toán",
        "valid_range": "normalized_f_abs (mặc định khi F tương đương) hoặc dose_fraction_tcutoff (khi F thay đổi theo tốc độ nhả).",
        "definition": (
            "Lựa chọn trục tung Y cho mô hình Level A giữa phần trăm hấp thu đã chuẩn hóa `%F_abs(t)` (0–100%, "
            "nhân chung `mean_F_bioavail` ở Phân hệ 5–7) và phần trăm liều uống hấp thu thực tế `%F(t)` (% Liều, tiệm cận `100·F_i`)."
        ),
        "scientific_meaning": (
            "Nếu mọi công thức hiệu chuẩn đều đạt cùng sinh khả dụng F (chỉ khác tốc độ), chuẩn hóa `%F_abs(t)` loại bỏ nhiễu F "
            "cá thể và là chuẩn mặc định. Ngược lại, khi công thức giải phóng chậm bị giảm F có quy luật do hết cửa sổ hấp thu "
            "ở ruột, việc chuẩn hóa ép mẫu về 100% sẽ phá vỡ tỷ lệ AUC ở Phân hệ 5–7; dùng `%F(t)` giúp phản ánh trực tiếp sự sụt giảm F theo tốc độ nhả."
        ),
        "role_in_code": (
            "Truyền vào `build_levy_plot_and_level_a(response_mode=...)` và lưu trong `locked_ivivc_model['ivivc_response_mode']`; "
            "tại `predict_plasma_from_dissolution()` và VBE Tab 7, khi ở chế độ `%F(t)` sẽ bỏ qua phép nhân lặp `mean_F_bioavail` (`effective_f_bio = 1.0`)."
        ),
        "impact_when_changed": (
            "Thay đổi trục tung Level A, phương trình hồi quy Level A và làm mới kết quả Phân hệ 5–6 để bảo toàn tính nhất quán toán học."
        ),
        "conditions_and_warnings": (
            "Hệ thống tự cảnh báo nếu chênh lệch ΔF giữa các công thức hiệu chuẩn ≥ 12%. Chỉ chuyển sang `%F(t) + T_cutoff` khi F khác biệt có quy luật theo tốc độ giải phóng."
        ),
    },
    "ivivc_tcutoff_h": {
        "id": "param_t4_tcutoff_h",
        "name_vi": "Giới hạn Thời gian Hấp thu Tiêu hóa T_cutoff (h)",
        "name_en": "GI Transit / Absorption Window Cut-off Time",
        "state_key": "ivivc_use_tcutoff / ivivc_auto_tcutoff / ivivc_tcutoff_h",
        "widget_key": "ui_tab4_use_tcutoff / ui_tab4_auto_tcutoff / ui_tab4_tcutoff_h",
        "unit": "Giờ (h)",
        "valid_range": "1.0 – 36.0 h (tìm kiếm tự động trong khoảng 3.0 – 24.0 h).",
        "definition": (
            "Mốc thời gian sinh lý tại đó dạng thuốc đi qua đoạn ống tiêu hóa còn khả năng hấp thu hiệu quả (cửa sổ hấp thu). "
            "Với mọi `t_vivo > T_cutoff`, thời gian quy đổi được kẹp tại `min(t_vivo, T_cutoff)` khiến lượng hấp thu dừng ở plateau và `R_in,pred(t) = 0`."
        ),
        "scientific_meaning": (
            "Mô phỏng cơ chế sinh dược học thực tế đối với thuốc có cửa sổ hấp thu vùng ruột trên hoặc hấp thu kém tại đại tràng: "
            "phần hoạt chất chưa kịp giải phóng trước `T_cutoff` sẽ không thể hấp thu thêm, giải thích tại sao viên giải phóng càng chậm thì F càng giảm."
        ),
        "role_in_code": (
            "Khi `ivivc_auto_tcutoff=True`, hàm `estimate_optimal_tcutoff()` quét lưới tìm `T_cutoff` tối thiểu hóa tổng sai số Level A; "
            "giá trị hiệu lực được lưu vào `locked_ivivc_model['tcutoff_h']` và kẹp đồng nhất ở `core/ivivc.py`, `core/convolution.py` và `core/vbe_engine.py`."
        ),
        "impact_when_changed": (
            "Điều chỉnh thời điểm ngắt hấp thu trên Đồ thị Levy, vị trí điểm cuối công thức chậm trên đồ thị Level A và độ cao đường `AUC` dự đoán."
        ),
        "conditions_and_warnings": (
            "Kiểm tra xem `T_cutoff` ước lượng có hợp lý với sinh lý thời gian chuyển vận ruột non/manh tràng (~4–14 h tùy dạng bào chế) hay không."
        ),
    },
    "levy_scaling_model": {
        "id": "param_t4_levy_model",
        "name_vi": "Dạng Hàm Co giãn Thời gian Levy Plot",
        "name_en": "Levy Time-Scaling Functional Form",
        "state_key": "levy_scaling_model",
        "widget_key": "ui_tab4_levy_model",
        "unit": "Mô hình toán học",
        "valid_range": "3 dạng trong LEVY_MODEL_NAMES: Tuyến tính (Linear), Đa thức Bậc 2 (Quadratic), Lũy thừa (Power).",
        "definition": (
            "Dạng hàm toán học biểu diễn mối liên hệ giữa thời gian đạt cùng phần trăm hấp thu `t_vivo` "
            "và thời gian hòa tan `t_vitro`."
        ),
        "scientific_meaning": (
            "Hàm tuyến tính `t_vivo = a + b·t_vitro` biểu thị thời gian trễ sinh lý `a` (h) và tỷ lệ tốc độ `b` không đổi; "
            "dạng Đa thức Bậc 2 hoặc Lũy thừa mô tả tình huống tốc độ tiêu hóa thay đổi theo đoạn ruột."
        ),
        "role_in_code": (
            "Khớp các cặp phân vị (10%–90%) trong `build_levy_plot_and_level_a()`; đường nghịch đảo `t_vitro*` được dùng chung ở Tab 4 và `predict_plasma_from_dissolution()` ở Tab 5–7."
        ),
        "impact_when_changed": (
            "Chọn hàm Levy quá phức tạp (Bậc 2) khi dữ liệu ít có thể gây ngoại suy phi tuyến bất thường ở đuôi thời gian dài (> 12–24 h)."
        ),
        "conditions_and_warnings": (
            "Luôn kiểm tra dấu đơn điệu tăng và `R²` của Đồ thị Levy; hàm Levy tuyến tính có độ ổn định ngoại suy cao nhất."
        ),
    },
    "level_a_corr_model": {
        "id": "param_t4_la_model",
        "name_vi": "Dạng Phương trình Tương quan Level A",
        "name_en": "Level A Correlation Model Equation",
        "state_key": "level_a_corr_model",
        "widget_key": "ui_tab4_la_corr_model",
        "unit": "7 dạng phương trình",
        "valid_range": "LEVEL_A_MODEL_NAMES: Tuyến tính, Đa thức Bậc 2, Đa thức Bậc 3, Lũy thừa dịch chuyển (α·X^β+γ), Michaelis–Menten, Tiệm cận Mũ, Sigmoid Hill.",
        "definition": (
            "Phương trình hồi quy ánh xạ từ phần trăm hòa tan in vitro đã quy đổi thời gian (`X = %F_diss`) "
            "sang phần trăm hấp thu in vivo (`Y = %F_abs`)."
        ),
        "scientific_meaning": (
            "Nếu hấp thu tỷ lệ 1:1 với giải phóng, phương trình Tuyến tính là tối ưu; khi có bão hòa chất mang, "
            "cửa sổ hấp thu hạn chế hoặc chuyển hóa bước một bão hòa, các mô hình phi tuyến (Polli 1996) mô tả đường cong chính xác hơn."
        ),
        "role_in_code": (
            "Khớp đồng thời cả 7 dạng bằng OLS hoặc `scipy.optimize.curve_fit` (trong `_build_nonlinear_model_result()`), "
            "tính `R², R²_adj, RMSE, AIC, AICc, p-value` và khóa phương trình được chọn vào `locked_ivivc_model['level_a_reg']`."
        ),
        "impact_when_changed": (
            "Thay đổi hàm Level A sẽ làm mất hiệu lực các kết quả Thẩm định Tab 5 và Dự đoán Tab 6 trước đó (`validation_* = None`, `tab6_* = None`) để bảo đảm đồng bộ."
        ),
        "conditions_and_warnings": (
            "Dù AICc đề xuất mô hình phi tuyến tốt nhất, hướng dẫn FDA (1997) luôn ưu tiên phương trình đơn giản nhất (Tuyến tính hoặc Ít tham số) đạt chuẩn %PE."
        ),
    },
    "level_bc_corr_models": {
        "id": "param_t4_lbc_models",
        "name_vi": "Dạng Phương trình Tương quan Mức B & Mức C",
        "name_en": "Level B & Level C Regression Model Form",
        "state_key": "level_b_corr_model / level_c_corr_model",
        "widget_key": "ui_tab4_lb_corr_model / ui_tab4_lc_corr_model",
        "unit": "6 dạng phương trình",
        "valid_range": "LEVEL_BC_MODEL_NAMES: Tuyến tính, Lũy thừa, Lôgarit, Hàm Mũ, Michaelis–Menten, Đa thức Bậc 2.",
        "definition": (
            "Phương trình tương quan cho thống kê mô-men (`MAT_vivo, MRT_oral` theo `MDT_vitro` ở Mức B) "
            "và tương quan thông số PK (`Cmax, AUC` theo `%F_diss(t)` ở Mức C)."
        ),
        "scientific_meaning": (
            "Giúp nhận diện xem thông số phơi nhiễm (`Cmax`, `AUC`) có tăng phi tuyến do bão hòa hấp thu hoặc độ hòa tan giới hạn hay không."
        ),
        "role_in_code": (
            "Gọi qua `build_level_b_correlation()` và `build_level_c_correlations()` trong `core/ivivc.py`."
        ),
        "impact_when_changed": (
            "Thay đổi bảng xếp hạng `models_mrt_df` ở Mức B hoặc đường cong Single/Multiple Level C (không làm thay đổi mô hình Level A đang khóa)."
        ),
        "conditions_and_warnings": (
            "Với ít công thức (ví dụ $N = 3$ công thức), các mô hình 3 tham số (như Đa thức Bậc 2) có bậc tự do dư bằng 0 nên dễ bị overfitting hoàn toàn ($R^2 = 1$ giả tạo)."
        ),
    },
    "level_c_times_and_pk": {
        "id": "param_t4_lc_cfg",
        "name_vi": "Cấu hình Mốc thời gian & Thông số PK Mức C",
        "name_en": "Level C Dissolution Timepoints & PK Endpoint",
        "state_key": "level_c_single_time / level_c_single_pk / level_c_multi_times",
        "widget_key": "ui_tab4_lc_single_t / ui_tab4_lc_single_pk / ui_tab4_lc_multi_t",
        "unit": "Giờ (h) & Chỉ số PK",
        "valid_range": "Mốc đơn: 0.5–24.0 h; PK: Cmax, AUC_0-t, AUC_0-∞; Đa điểm: ≥ 3 mốc (đầu, giữa, cuối).",
        "definition": (
            "Lựa chọn thời điểm lấy mẫu hòa tan đặc trưng (Single Level C) hoặc bộ ≥ 3 thời điểm đại diện "
            "(Multiple Level C) để đối chiếu với thông số dược động học."
        ),
        "scientific_meaning": (
            "Theo FDA (1997), nếu chứng minh được tương quan chặt tại ≥ 3 mốc bao phủ toàn bộ pha giải phóng (~25%, ~50%, ≥80%) "
            "cho cả `Cmax` và `AUC`, Multiple Level C đủ giá trị để đề xuất giới hạn tiêu chuẩn hòa tan."
        ),
        "role_in_code": (
            "Truyền vào `build_level_c_correlations()` để nội suy `%F_diss(t_i)` từ các đường cong đã khớp ở Phân hệ 3."
        ),
        "impact_when_changed": (
            "Nếu chọn mốc thời gian quá sớm hoặc khi mọi công thức đã đạt bão hòa 100% hòa tan, biến `X` không còn độ phân giải phân biệt và tương quan sẽ sụp đổ."
        ),
        "conditions_and_warnings": (
            "Chọn các mốc nằm trong vùng đường cong còn đang phân tách rõ giữa công thức Chậm, Trung bình và Nhanh."
        ),
    },
}


# ==============================================================================
# 2. CƠ SỞ KHOA HỌC & PHƯƠNG PHÁP TÍNH TOÁN (CÁC MỤC 3.1 – 3.5 CHO TỪNG PHƯƠNG PHÁP)
# ==============================================================================

TAB4_SCIENTIFIC_METHODS: List[Dict[str, str]] = [
    {
        "id": "method_t4_levy_and_boundary",
        "title": "1. Tiền xử lý Vật lý (%F_abs) & Đồng bộ Thang thời gian Levy Plot",
        "overview": (
            "- **Mục đích:** Chuẩn hóa dữ liệu hấp thu từ giải chập (Phân hệ 2) về miền vật lý hợp lệ `[0%, 100%]` "
            "và đồng bộ hóa độ chênh lệch thời gian giữa môi trường *in vitro* và sinh lý *in vivo* trước khi ghép điểm Level A.\n"
            "- **Vai trò trong IVIVC:** Đảm bảo đường cong input sạch nhiễu âm/dao động giả khi vi phân sang tốc độ hấp thu ở bước tích chập, "
            "đồng thời giải quyết hiện tượng thiết bị thử hòa tan giải phóng nhanh hơn hoặc chậm hơn thực tế trong ống tiêu hóa."
        ),
        "theory": (
            "- **Hàm `physical_absorption_fraction` trong `core/ivivc.py`:**\n"
            "  1. Neo gốc 0: dịch chuyển `F(t) - F(t_0)` nếu chuỗi không bắt đầu tại 0.\n"
            "  2. Hai chế độ biến đáp ứng: **chuẩn hóa `%F_abs(t)` (0–100%) + dùng chung `F_tb`** (mặc định khi F tương đương) hoặc **`%F(t)` (% Liều hấp thu) + giới hạn thời gian hấp thu `T_cutoff`** (khi F giảm dần theo tốc độ nhả).\n"
            "  3. Ép đơn điệu không giảm bằng `np.maximum.accumulate` kết hợp cắt `[0, 100]%` để triệt tiêu các đoạn lùi âm do nhiễu số học.\n"
            "- **Đồ thị Levy (Levy, 1961) & Cửa sổ `T_cutoff`:** Thời gian đạt cùng phân vị giữa hai đường cong thỏa mãn hàm `t_vivo = f(t_vitro)`. Khi kích hoạt `T_cutoff`, thời gian in vivo quy đổi được kẹp tại `t_eff = min(t_vivo, T_cutoff)`, khiến phần thuốc hòa tan muộn sau `T_cutoff` không đóng góp thêm vào hấp thu (`R_in = 0`)."
        ),
        "equations": (
            r"- **Chuẩn hóa vật lý chuỗi hấp thu:**" + "\n"
            r"$$\%F_{abs}^{\text{phys}}(t_k) = \min\!\left(100,\;\max_{j \le k}\!\left[\max\!\left(0,\; \%F_{abs}(t_j) - \%F_{abs}(t_0)\right)\right]\right)$$" + "\n"
            r"- **Chế độ `%F(t) + T_cutoff` (khi $F$ phụ thuộc tốc độ nhả):**" + "\n"
            r"$$t_{\text{vivo}}^{\text{eff}} = \min\!\left(t_{\text{vivo}},\, T_{\text{cutoff}}\right) \implies R_{\text{in,pred}}(t) = 0 \;\; \forall t > T_{\text{cutoff}}$$" + "\n"
            r"- **Ba dạng hàm Đồ thị Levy (`LEVY_MODEL_NAMES`):**" + "\n"
            r"  - *Tuyến tính:* $$t_{vivo}(p) = a + b \cdot t_{vitro}(p) \implies t_{vitro}^* = \frac{t_{vivo} - a}{b}$$" + "\n"
            r"  - *Đa thức Bậc 2:* $$t_{vivo}(p) = c_0 + c_1 t_{vitro} + c_2 t_{vitro}^2$$" + "\n"
            r"  - *Lũy thừa:* $$t_{vivo}(p) = \alpha \cdot t_{vitro}^{\beta} \quad (\alpha > 0, \beta > 0)$$" + "\n"
            r"- **Ý nghĩa:** $a$ (giờ) là thời gian trễ sinh lý / làm rỗng dạ dày tương đối; hệ số góc $b > 1$ nghĩa là quá trình *in vivo* diễn ra chậm hơn $b$ lần so với thử nghiệm *in vitro*."
        ),
        "usage_guide": (
            "1. Kiểm tra hộp chọn **Đồng bộ thang thời gian qua Đồ thị Levy** (`ui_tab4_use_levy`).\n"
            "2. Quan sát Subplot 1 (Đồ thị Levy): các điểm của công thức Slow, Medium, Fast nên cùng nằm gần một đường xu hướng chung.\n"
            "3. Nếu các điểm xếp thành đường thẳng chụm ($R^2 > 0.90$), chọn **Tuyến tính**; nếu có độ cong đều giữa 3 công thức ở pha muộn, cân nhắc **Lũy thừa** hoặc **Bậc 2**."
        ),
        "example": (
            "**Ví dụ minh họa giả định:** Công thức Slow đạt 50% hòa tan tại $t_{vitro} = 4.0\\text{ h}$ và đạt 50% hấp thu tại $t_{vivo} = 8.5\\text{ h}$. "
            "Công thức Fast đạt 50% tại $t_{vitro} = 1.5\\text{ h}$ và $t_{vivo} = 3.5\\text{ h}$. Đường Levy tuyến tính cho $a = 0.5\\text{ h}$, $b = 2.0$, "
            "nên tại $t_{vivo} = 6.5\\text{ h}$, giá trị hòa tan được nội suy tại $t_{vitro}^* = (6.5 - 0.5) / 2.0 = 3.0\\text{ h}$."
        ),
    },
    {
        "id": "method_t4_level_a_7_models",
        "title": "2. Tương quan Điểm–Điểm Level A (7 Mô hình Tuyến tính & Phi tuyến)",
        "overview": (
            "- **Mục đích:** Thiết lập mối liên hệ toán học trực tiếp giữa đường cong `%F_diss` và toàn bộ đường cong `%F_abs` trên tất cả các mốc thời gian.\n"
            "- **Vai trò pháp quy:** Là cấp độ duy nhất có giá trị dự đoán trọn vẹn hồ sơ nồng độ huyết tương $C(t)$ và có thể dùng thay thế thử nghiệm tương đương sinh học *in vivo* (**Biowaiver** theo FDA 1997 / SUPAC-MR) khi đạt thẩm định ở Phân hệ 5."
        ),
        "theory": (
            "- **Hồi quy Tuyến tính (FDA ưu tiên):** Mô hình 1:1 lý tưởng ($\\beta_1 \\approx 1, \\beta_0 \\approx 0$) hoặc tuyến tính tổng quát ($\\beta_0 + \\beta_1 X$) chứng tỏ tốc độ giải phóng từ dạng bào chế là yếu tố kiểm soát tốc độ hấp thu duy nhất.\n"
            "- **6 Mô hình Phi tuyến (Polli et al., 1996; Dunne et al., 1997):** Trong thực tế sinh dược học, độ cong xuất hiện khi có (i) cửa sổ hấp thu hữu hạn tại ruột non, (ii) bão hòa chất vận chuyển (Michaelis–Menten), hoặc (iii) thời gian tiềm ẩn hòa tan (Sigmoid Hill). "
            "Mã nguồn `_build_nonlinear_model_result()` tối ưu tham số phi tuyến trên tập điểm gộp từ các công thức đã chọn và tính đồng bộ $R^2, R^2_{adj}, \\text{RMSE}, \\text{AIC}, \\text{AICc}$."
        ),
        "equations": (
            r"- **1. Tuyến tính:** $$\%F_{abs} = \beta_0 + \beta_1 \cdot \%F_{diss}$$" + "\n"
            r"- **2. Đa thức Bậc 2 / 3:** $$\%F_{abs} = c_0 + c_1 X + c_2 X^2 \quad (\text{+ } c_3 X^3)$$" + "\n"
            r"- **3. Lũy thừa dịch chuyển (`power_shifted`):** $$\%F_{abs} = \alpha \cdot X^{\beta} + \gamma$$" + "\n"
            r"- **4. Michaelis–Menten (Bão hòa):** $$\%F_{abs} = \frac{V_{max} \cdot X}{K_m + X}$$" + "\n"
            r"- **5. Tiệm cận Mũ (`exp_saturation`):** $$\%F_{abs} = A \cdot \left(1 - e^{-k \cdot X}\right)$$" + "\n"
            r"- **6. Sigmoid / Hill:** $$\%F_{abs} = \frac{E_{max} \cdot X^n}{EC_{50}^n + X^n}$$" + "\n"
            r"- **Tiêu chí chọn mô hình hiệu chỉnh cỡ mẫu nhỏ (`AICc`):**" + "\n"
            r"$$\text{AIC} = N\ln\!\left(\frac{\text{SSE}}{N}\right) + 2p \quad ; \quad \text{AICc} = \text{AIC} + \frac{2p(p+1)}{N - p - 1}$$"
        ),
        "usage_guide": (
            "1. Mở sub-tab **1. Tương quan Mức A**, bật `Hiển thị đối chiếu cả 7 mô hình` để quan sát độ bám trên Subplot 2.\n"
            "2. Quan sát **Bảng Xếp hạng 7 Mô hình**: kiểm tra dòng xếp hạng AICc thấp nhất và độ lệch phần dư trên Subplot 3.\n"
            "3. Chọn mô hình ở `ui_tab4_la_corr_model` (ưu tiên **Tuyến tính** trước; chỉ chuyển sang phi tuyến nếu đồ thị phần dư có dạng vòng cung rõ rệt và AICc giảm mạnh), sau đó kiểm chứng %PE tại Phân hệ 5."
        ),
        "example": (
            "**Ví dụ kiểm chứng:** Giả sử hồi quy tuyến tính thu được $\\%F_{abs} = 0.94 \\cdot \\%F_{diss} + 2.1\\%$ ($R^2 = 0.985$, $p=2$ tham số). "
            "Tại thời điểm một công thức hòa tan $60\\%$, mô hình dự đoán lượng hấp thu đạt $0.94 \\times 60 + 2.1 = 58.5\\%$. "
            "Nếu dùng Michaelis–Menten tăng số tham số lên $p=2$ và $\\text{AICc}$ giảm $>4$ đơn vị do pha cuối bão hòa ở $85\\%$, phương trình phi tuyến cải thiện rõ độ lệch đuôi."
        ),
    },
    {
        "id": "method_t4_level_b_moments",
        "title": "3. Tương quan Mức B: Lý thuyết Mô-men Thống kê (MDT – MRT – MAT)",
        "overview": (
            "- **Mục đích:** So sánh đặc trưng thời gian trung bình *in vitro* ($MDT_{vitro}$) với thời gian lưu trung bình *in vivo* ($MRT_{oral}$) "
            "hoặc thời gian hấp thu trung bình ($MAT_{vivo}$) giữa các công thức.\n"
            "- **Giới hạn pháp quy:** Level B **không** mô tả duy nhất một đường cong nồng độ $C(t)$ vì vô số đường cong có hình dạng khác nhau vẫn có thể có cùng diện tích và mô-men bậc 1 ($MRT$). Không dùng cho Biowaiver độc lập."
        ),
        "theory": (
            "- **Nguyên lý mô-men tuyến tính:** Với một hệ dược động học tuyến tính nối tiếp (giải phóng + hấp thu nối tiếp với phân bố/thải trừ toàn thân $IV$), tính chất cộng của kỳ vọng (thời gian lưu trung bình) bảo toàn hoàn toàn:\n"
            "  $$MRT_{oral} = MAT_{vivo} + MRT_{IV}$$\n"
            "- Trong đó $MRT_{IV}$ lấy trực tiếp từ `locked_uir_model['pk_params']['MRT']` (cũng có khóa dự phòng `'MRT_iv'`) ở Phân hệ 1 và $MRT_{oral} = \\frac{AUMC_{0-\\infty}}{AUC_{0-\\infty}}$ từ NCA Phân hệ 2."
        ),
        "equations": (
            r"- **Thời gian Hòa tan Trung bình ($MDT_{vitro}$, h):**" + "\n"
            r"$$MDT_{vitro} = \frac{\int_0^{\infty} t \cdot dF_{diss}(t)}{\int_0^{\infty} dF_{diss}(t)} = \frac{\int_0^{t_{end}} (F_{\infty} - F(t))\,dt}{F_{\infty}}$$" + "\n"
            r"- **Thời gian Lưu & Hấp thu Trung bình *in vivo* (h):**" + "\n"
            r"$$MRT_{oral} = \frac{AUMC_{0-\infty}}{AUC_{0-\infty}} \quad ; \quad MAT_{vivo} = MRT_{oral} - MRT_{IV}$$" + "\n"
            r"- **Hồi quy Mức B (`LEVEL_BC_MODEL_NAMES`):** $MRT_{oral}$ và $MAT_{vivo}$ hồi quy theo $MDT_{vitro}$ qua 6 dạng hàm (Tuyến tính, Lũy thừa, Lôgarit, Mũ, Michaelis–Menten, Bậc 2)."
        ),
        "usage_guide": (
            "1. Mở sub-tab **2. Tương quan Mức B**.\n"
            "2. Kiểm tra cột `MAT_vivo = MRT_oral - MRT_iv`: giá trị âm hoặc giảm bất thường báo hiệu lỗi ước lượng pha cuối (`%AUC_extrap > 20%`) hoặc sai lệch $MRT_{IV}$ từ Phân hệ 1.\n"
            "3. Chọn phương trình hồi quy ở `ui_tab4_lb_corr_model` và đối chiếu $R^2$ giữa cặp $MAT$ vs $MDT$."
        ),
        "example": (
            "**Ví dụ kiểm chứng:** Nếu Phân hệ 1 khóa $MRT_{IV} = 6.0\\text{ h}$, công thức Fast và Slow có $MRT_{oral}$ lần lượt là $8.2\\text{ h}$ và $14.5\\text{ h}$, "
            "khi đó $MAT_{vivo}$ tương ứng bằng $2.2\\text{ h}$ và $8.5\\text{ h}$. Nếu $MDT_{vitro}$ là $1.8\\text{ h}$ và $7.6\\text{ h}$, hệ số góc $MAT / MDT \\approx 1.09$ phản ánh sự đồng bộ gần như 1:1 ở cấp độ mô-men."
        ),
    },
    {
        "id": "method_t4_level_c_single_multi",
        "title": "4. Tương quan Mức C Đơn điểm & Đa điểm (Single & Multiple Level C)",
        "overview": (
            "- **Mục đích:** Liên hệ trực tiếp từng thông số dược động học thực tế (`Cmax`, `AUC_0-t`, `AUC_0-∞`) với phần trăm thuốc hòa tan tại một thời điểm đặc trưng (`Q_t`, Single Level C) hoặc nhiều thời điểm (Multiple Level C).\n"
            "- **Giá trị ứng dụng:** Dù Single Level C chỉ có ích khi sàng lọc công thức sơ bộ, **Multiple Level C** (với ≥ 3 mốc thời điểm bao phủ toàn đường cong và cho cả `Cmax` lẫn `AUC`) có thể dùng thiết lập tiêu chuẩn chất lượng hòa tan (Dissolution Specifications) khi không đạt được Level A."
        ),
        "theory": (
            "- **Yêu cầu FDA (1997) cho Multiple Level C:** Cần liên hệ một hoặc nhiều thông số PK chính (`Cmax`, `AUC`) tại ít nhất **3 thời điểm hòa tan** đại diện cho các pha giải phóng đầu (~20–30%), giữa (~50%), và cuối (≥80%).\n"
            "- **Khả năng phát hiện phi tuyến:** Nếu `AUC` đạt bình nguyên sớm trong khi `%F_diss(4h)` vẫn tăng từ 40% lên 90%, hồi quy tuyến tính có $R^2$ giảm và mô hình Lôgarit hoặc Michaelis–Menten sẽ phát hiện giới hạn hấp thu sinh lý."
        ),
        "equations": (
            r"- **Mức C Đơn điểm (`build_level_c_correlations`):**" + "\n"
            r"$$PK_i = g\!\left(\%F_{diss}(t_{\text{single}})\right) \quad \text{với } PK \in \{C_{max},\; AUC_{0-t},\; AUC_{0-\infty}\}$$" + "\n"
            r"- **Mức C Đa điểm (Multiple Level C):** Thực hiện hồi quy riêng rẽ tại từng mốc $t_j \in \{t_1, t_2, \dots, t_m\}$ ($m \ge 3$) đối chiếu đồng thời xu hướng của $C_{max}$ và $AUC$ theo mức giải phóng từng pha."
        ),
        "usage_guide": (
            "1. Trong sub-tab **3. Tương quan Mức C**, đặt mốc đơn điểm `ui_tab4_lc_single_t` ở thời điểm phân tách tốt giữa các công thức (ví dụ `4.0 h`).\n"
            "2. Chọn tối thiểu 3 mốc đầu–giữa–cuối ở `ui_tab4_lc_multi_t` (mặc định `2h, 6h, 12h`).\n"
            "3. Đối chiếu độ phù hợp $R^2$ ở cả hai biểu đồ Single và Multiple Level C trước khi kết luận ngưỡng hòa tan phân biệt."
        ),
        "example": (
            r"**Ví dụ minh họa:** Khi chọn 3 mốc `2h, 6h, 12h`, nếu công thức Slow, Med, Fast hòa tan tại `6h` là 38%, 62%, 88% và đạt $C_{max}$ tương ứng 12.1, 18.4, 24.5 mg/L, đường hồi quy tuyến tính $C_{max} = 0.248 \cdot Q_{6h} + 2.75$ đạt $R^2 > 0.99$, cho thấy mốc `6h` nhạy với biến đổi công thức để đặt chỉ tiêu QC."
        ),
    },
    {
        "id": "method_t4_level_d_rank",
        "title": "5. Tương quan Thứ bậc Định tính Level D (Spearman & Kendall)",
        "overview": (
            "- **Mục đích:** Kiểm tra xem thứ tự xếp hạng tốc độ hòa tan *in vitro* (ví dụ Slow < Medium < Fast) có bảo toàn nguyên vẹn thứ tự xếp hạng *in vivo* (`Cmax`, tốc độ hấp thu) hay không.\n"
            "- **Giới hạn nghiêm ngặt:** Hoàn toàn chỉ mang tính định tính/sàng lọc bước đầu; **tuyệt đối không** dùng thay thế thử nghiệm BE hoặc biện giải SUPAC-MR."
        ),
        "theory": (
            "- **Hai hệ số tương quan phi tham số được tính trong `build_level_d_correlation()`:**\n"
            "  - **Hệ số hạng Spearman ($\\rho_s$):** Đánh giá tính đơn điệu dựa trên chênh lệch hạng $d_i$ của hai biến mà không giả định quan hệ tuyến tính.\n"
            "  - **Hệ số Kendall ($\\tau_k$):** Đếm tỷ lệ cặp đồng thuận ($P$) so với cặp nghịch đảo ($Q$) giữa các công thức; bền vững hơn khi số công thức $N$ rất nhỏ ($N=3$–$4$)."
        ),
        "equations": (
            r"- **Hệ số tương quan hạng Spearman:** $$\rho_s = 1 - \frac{6 \sum_{i=1}^{N} d_i^2}{N(N^2 - 1)}$$" + "\n"
            r"- **Hệ số tương quan hạng Kendall:** $$\tau_k = \frac{P - Q}{\frac{1}{2}N(N - 1)}$$" + "\n"
            r"- Trong đó $d_i = \text{rank}(Q_{4h,i}) - \text{rank}(C_{max,i})$, $\rho_s = +1.0$ và $\tau_k = +1.0$ khi thứ tự xếp hạng trùng khớp hoàn toàn 100%."
        ),
        "usage_guide": (
            "1. Mở sub-tab **4. Tương quan Mức D** để xem bảng xếp hạng tại mốc 4h và biểu đồ cột-đường kép.\n"
            "2. Nếu $\\rho_s < 1.0$ (đảo hạng giữa hai công thức), cần quay lại kiểm tra lỗi nhập liệu liều `D_oral`, đơn vị hoặc điều kiện khuấy trộn/pH của môi trường hòa tan ở Phân hệ 3."
        ),
        "example": (
            "**Ví dụ kiểm chứng:** Với 3 công thức Slow, Medium, Fast có `%F_diss(4h)` là 32%, 58%, 85% và `Cmax` là 8.4, 14.2, 21.0 mg/L, thứ hạng đều là `(1, 2, 3)`. Khi đó $\\rho_s = +1.000$ và $\\tau_k = +1.000$. Lưu ý thống kê: với $N=3$, giá trị $p$-value tối thiểu có thể đạt của xếp hạng thuận là $p \\approx 0.333$ (Kendall) hoặc $p = 0.0$ (Spearman xấp xỉ) nên cần cân nhắc số lượng công thức."
        ),
    },
    {
        "id": "method_t4_bcs_and_locking",
        "title": "6. Chiến lược Sinh dược học theo BCS & Khóa Mô hình (`locked_ivivc_model`)",
        "overview": (
            "- **Mục đích:** Định hướng khả năng thành công khi xây dựng IVIVC theo phân loại BCS I–IV và quản trị phạm vi hiệu chuẩn khi khóa mô hình chuyển sang Phân hệ 5, 6, 7.\n"
            "- **Vai trò an toàn dữ liệu:** Biến `st.session_state['locked_ivivc_model']` bảo toàn đồng nhất hệ số Levy, phương trình Level A và ngưỡng hiệu chuẩn `(F_min, F_max)` suốt chuỗi phân tích hạ lưu."
        ),
        "theory": (
            "- **Hệ thống Phân loại Sinh dược học (BCS — Amidon et al., 1995 & FDA 1997):**\n"
            "  - **BCS Nhóm I (Độ tan cao, Thấm cao):** Với thuốc giải phóng kéo dài (ER/MR), tốc độ phóng thích là bước kiểm soát tốc độ → khả năng lập Level A cao.\n"
            "  - **BCS Nhóm II (Độ tan thấp, Thấm cao):** Hòa tan giới hạn hấp thu cả dạng IR và ER → cực kỳ phù hợp lập Level A nếu môi trường hòa tan mô phỏng được điều kiện *sink* sinh lý.\n"
            "  - **BCS Nhóm III/IV (Thấm thấp):** Tính thấm qua màng ruột chi phối hấp thu nên tương quan Level A khó thiết lập hơn (trừ dạng ER có tốc độ giải phóng chậm hơn rõ rệt so với tốc độ thấm)."
        ),
        "equations": (
            r"- **Cấu trúc khóa hạ lưu `locked_ivivc_model`:**" + "\n"
            r"$$\text{Miền hiệu chuẩn: } \left[F_{\min},\; F_{\max}\right] = \left[\min(\%F_{diss,\text{cal}}),\; \max(\%F_{diss,\text{cal}})\right]$$" + "\n"
            r"- **Cơ chế nhất quán trạng thái:** Theo quy tắc bảo toàn trạng thái Fit & State, việc xem hoặc duyệt kết quả ở Tab 4–7 KHÔNG tự xóa `locked_ivivc_model`; kết quả Tab 5–6 chỉ bị đánh dấu cần cập nhật khi người dùng chủ động nhấn `🔄 Tính toán & Khóa IVIVC` hoặc đổi phương trình Level A / Levy."
        ),
        "usage_guide": (
            "1. Xác định công thức nghiên cứu thuộc nhóm BCS nào (đặc biệt độ tan theo pH và điều kiện *sink*).\n"
            "2. Đảm bảo `calibration_range` phủ từ gần 0% đến >85% hòa tan.\n"
            "3. Nhấn `🔄 Tính toán & Khóa IVIVC` để ghi nhận chính thức trước khi mở **Phân hệ 5 (Thẩm định)**."
        ),
        "example": (
            "**Ví dụ thực tiễn:** Một viên nén giải phóng kéo dài BCS nhóm II có 3 lô công thức đạt hòa tan tối đa lần lượt 68% (Slow), 86% (Med), 97% (Fast) ở 12 h. "
            "`locked_ivivc_model` khóa dải hiệu chuẩn `[0%, 97%]`. Khi sang Phân hệ 6 thiết lập Safe Space cho công thức Target ± 10%, biên trên không nên vượt quá 100% và các mốc phân biệt nằm trọn trong dải `[0%, 97%]` đã hiệu chuẩn."
        ),
    },
]


# ==============================================================================
# 3. BẢNG THUẬT NGỮ CHUYÊN NGÀNH PHÂN HỆ 4 (28 THUẬT NGỮ - 6 NHÓM)
# ==============================================================================

TAB4_GLOSSARY_CATEGORIES: List[str] = [
    "1. Cấp độ IVIVC & Pháp quy",
    "2. Đồng bộ Thời gian & Tiền xử lý",
    "3. Mô hình Toán học Level A",
    "4. Mô-men & Mức B / C / D",
    "5. Thống kê Đánh giá & Chẩn đoán",
    "6. Sinh dược học & Khóa Mô hình",
]

TAB4_GLOSSARY_ENTRIES: List[Dict[str, str]] = [
    {
        "term_vi": "Tương quan In Vitro – In Vivo (IVIVC)",
        "term_en": "In Vitro–In Vivo Correlation",
        "abbr": "IVIVC",
        "category": "1. Cấp độ IVIVC & Pháp quy",
        "definition": "Mô hình toán học dự đoán thiết lập mối liên hệ giữa tính chất lý hóa/hòa tan in vitro của dạng bào chế với đáp ứng dược động học in vivo.",
        "role_in_tab4": "Là đầu ra trung tâm của Phân hệ 4 sau khi ghép nối Phân hệ 2 (%F_abs) và Phân hệ 3 (%F_diss).",
        "formula_unit": "Không đơn vị / Phương trình hàm số",
        "example": "Level A liên hệ trực tiếp %F_abs(t) theo %F_diss(t).",
        "related_topics": "Tương quan Điểm–Điểm Level A; FDA 1997",
    },
    {
        "term_vi": "Tương quan Mức A (Điểm–Điểm)",
        "term_en": "Level A IVIVC (Point-to-Point Correlation)",
        "abbr": "Level A",
        "category": "1. Cấp độ IVIVC & Pháp quy",
        "definition": "Mức tương quan cao nhất thiết lập hàm liên hệ trực tiếp điểm–điểm giữa đường cong hòa tan in vitro và đường cong hấp thu in vivo tại toàn bộ các mốc thời gian.",
        "role_in_tab4": "Tính tại Sub-tab 1 với 7 mô hình tuyến tính/phi tuyến và truyền trực tiếp vào locked_ivivc_model.",
        "formula_unit": "%F_abs = g(%F_diss) (%)",
        "example": "Biowaiver theo SUPAC-MR yêu cầu Level A đã thẩm định %PE ≤ 10%.",
        "related_topics": "7 Mô hình Level A; Phân hệ 5",
    },
    {
        "term_vi": "Tương quan Mức B (Mô-men Thống kê)",
        "term_en": "Level B IVIVC (Statistical Moments)",
        "abbr": "Level B",
        "category": "1. Cấp độ IVIVC & Pháp quy",
        "definition": "So sánh Thời gian Hòa tan Trung bình in vitro (MDT) với Thời gian Lưu Trung bình (MRT) hoặc Hấp thu Trung bình (MAT) in vivo.",
        "role_in_tab4": "Phân tích tại Sub-tab 2 qua hàm build_level_b_correlation().",
        "formula_unit": "h vs h",
        "example": "MAT_vivo tăng tuyến tính theo MDT_vitro qua 3 công thức Slow, Med, Fast.",
        "related_topics": "MDT; MRT; MAT",
    },
    {
        "term_vi": "Tương quan Mức C Đơn điểm",
        "term_en": "Single-Point Level C Correlation",
        "abbr": "Level C",
        "category": "1. Cấp độ IVIVC & Pháp quy",
        "definition": "Liên hệ một thông số dược động học (Cmax hoặc AUC) với phần trăm thuốc hòa tan tại một thời điểm duy nhất (Q_t).",
        "role_in_tab4": "Tính tại Sub-tab 3 theo lựa chọn ui_tab4_lc_single_t và ui_tab4_lc_single_pk.",
        "formula_unit": "mg/L hoặc mg·h/L vs %",
        "example": "Cmax tương quan tuyến tính với % hòa tan tại t = 4 giờ.",
        "related_topics": "Multiple Level C",
    },
    {
        "term_vi": "Tương quan Mức C Đa điểm",
        "term_en": "Multiple Level C Correlation",
        "abbr": "Multiple Level C",
        "category": "1. Cấp độ IVIVC & Pháp quy",
        "definition": "Mở rộng Level C liên hệ đồng thời các thông số PK chính (Cmax, AUC) với % hòa tan tại ≥ 3 thời điểm đại diện giai đoạn đầu, giữa và cuối.",
        "role_in_tab4": "Cấu hình qua ui_tab4_lc_multi_t tại Sub-tab 3 nhằm kiểm tra tiêu chuẩn hòa tan QC.",
        "formula_unit": "Đa mốc (≥ 3 thời điểm)",
        "example": "Hồi quy Cmax và AUC theo Q_2h (~25%), Q_6h (~55%), Q_12h (~88%).",
        "related_topics": "Dissolution Specifications",
    },
    {
        "term_vi": "Tương quan Mức D (Xếp hạng Thứ bậc)",
        "term_en": "Level D IVIVC (Rank-Order Correlation)",
        "abbr": "Level D",
        "category": "1. Cấp độ IVIVC & Pháp quy",
        "definition": "Tương quan bán định lượng/định tính so sánh thứ tự xếp hạng giữa tốc độ hòa tan in vitro và đáp ứng PK in vivo.",
        "role_in_tab4": "Tính hệ số Spearman và Kendall ở Sub-tab 4; chỉ dùng sàng lọc bào chế.",
        "formula_unit": "Không đơn vị (-1 đến +1)",
        "example": "Thứ tự Slow < Med < Fast trùng khớp cả ở %F_diss(4h) và Cmax.",
        "related_topics": "Spearman ρ_s; Kendall τ_k",
    },
    {
        "term_vi": "Miễn thử Tương đương Sinh học (Biowaiver)",
        "term_en": "IVIVC-Based Biowaiver (SUPAC-MR)",
        "abbr": "Biowaiver",
        "category": "1. Cấp độ IVIVC & Pháp quy",
        "definition": "Quy chế cho phép dùng dữ liệu thử nghiệm hòa tan in vitro thay thế thử nghiệm BE lâm sàng trên người khi thay đổi công thức/quy trình trong phạm vi mô hình IVIVC đã thẩm định.",
        "role_in_tab4": "Chỉ Level A (hoặc hiếm khi Multiple Level C rất chặt cho tiêu chuẩn hòa tan) mới hỗ trợ hồ sơ xin Biowaiver.",
        "formula_unit": "Hồ sơ pháp quy FDA/EMA",
        "example": "Thay đổi tá dược kiểm soát giải phóng mức độ 3 theo SUPAC-MR với IVIVC Level A đạt chuẩn.",
        "related_topics": "Level A; Safe Space (Tab 6)",
    },
    {
        "term_vi": "Đồ thị Levy (Co giãn Thang thời gian)",
        "term_en": "Levy Plot (In Vitro–In Vivo Time-Scaling)",
        "abbr": "Levy Plot",
        "category": "2. Đồng bộ Thời gian & Tiền xử lý",
        "definition": "Đồ thị biểu diễn thời gian đạt cùng một mức phần trăm hấp thu in vivo (t_vivo) theo thời gian đạt phần trăm hòa tan tương ứng in vitro (t_vitro) tại các phân vị 10%–90%.",
        "role_in_tab4": "Tùy chọn bật bởi ui_tab4_use_levy tại Subplot 1 Sub-tab 1.",
        "formula_unit": "t_vivo (h) vs t_vitro (h)",
        "example": "Nếu t_vivo = 0.4 + 1.8·t_vitro thì quá trình hấp thu chậm hơn 1.8 lần so với ống nghiệm.",
        "related_topics": "Hệ số tỷ lệ b; Thời gian trễ Levy a",
    },
    {
        "term_vi": "Hệ số Tỷ lệ Thời gian Levy (b)",
        "term_en": "Levy Time-Scaling Slope",
        "abbr": "b (Levy)",
        "category": "2. Đồng bộ Thời gian & Tiền xử lý",
        "definition": "Độ dốc của hàm hồi quy tuyến tính Levy t_vivo = a + b·t_vitro phản ánh tỷ lệ giãn/nén tốc độ giữa cơ thể sống và thiết bị hòa tan.",
        "role_in_tab4": "Lưu trong locked_ivivc_model['levy_a'/'levy_b'] và hiển thị ở thẻ metric đầu tiên của Sub-tab 1.",
        "formula_unit": "Không đơn vị (h_vivo / h_vitro)",
        "example": "b = 2.0 cho thấy cần 2 giờ trong cơ thể để đạt tiến trình tương đương 1 giờ thử hòa tan.",
        "related_topics": "Levy Plot",
    },
    {
        "term_vi": "Độ lệch Gốc Thời gian Levy (a)",
        "term_en": "Levy Plot Intercept / Physiological Time Offset",
        "abbr": "a (Levy)",
        "category": "2. Đồng bộ Thời gian & Tiền xử lý",
        "definition": "Tung độ gốc của đường hồi quy Levy biểu thị chênh lệch thời gian khởi phát hấp thu in vivo so với t = 0 của thử nghiệm hòa tan (như thời gian làm rỗng dạ dày hoặc rã ban đầu).",
        "role_in_tab4": "Tham số raw intercept của hàm Levy tuyến tính; cần cẩn trọng nếu a < 0 quá lớn vì hàm nghịch đảo có thể cắt trục.",
        "formula_unit": "Giờ (h)",
        "example": "a = +0.5 h phản ánh viên bao tan ở ruột cần ~30 phút qua dạ dày trước khi bắt đầu hấp thu.",
        "related_topics": "Levy Plot; T_lag",
    },
    {
        "term_vi": "Chuẩn hóa Ranh giới Vật lý %F_abs",
        "term_en": "Physical Absorption Fraction Boundary Correction",
        "abbr": "physical_abs",
        "category": "2. Đồng bộ Thời gian & Tiền xử lý",
        "definition": "Quy trình neo gốc 0, chuẩn hóa dải giá trị và áp đặt tính đơn điệu không giảm cho chuỗi phần trăm hấp thu trước khi khớp IVIVC.",
        "role_in_tab4": "Thực hiện tự động trong hàm physical_absorption_fraction() của core/ivivc.py.",
        "formula_unit": "% [0, 100]",
        "example": "Triệt tiêu các bước giật lùi -1.5% do nhiễu giải chập Volterra/Loo-Riegelman để đạo hàm R_in(t) ≥ 0.",
        "related_topics": "Tính đơn điệu; Tích chập (Tab 5)",
    },
    {
        "term_vi": "Ràng buộc Đơn điệu Không giảm",
        "term_en": "Monotonic Non-Decreasing Constraint (Cummax)",
        "abbr": "cummax",
        "category": "2. Đồng bộ Thời gian & Tiền xử lý",
        "definition": "Ép giá trị phần trăm tích lũy giải phóng/hấp thu tại thời điểm sau không được nhỏ hơn giá trị cực đại trước đó.",
        "role_in_tab4": "Áp dụng qua np.maximum.accumulate trong physical_absorption_fraction().",
        "formula_unit": "F(t_k) ≥ F(t_{k-1})",
        "example": "Đảm bảo tốc độ hấp thu R_in(t) = (Dose · F_tb / 100) · d(%F_abs)/dt không mang dấu âm phi vật lý.",
        "related_topics": "Chuẩn hóa Ranh giới Vật lý",
    },
    {
        "term_vi": "Nguồn Dữ liệu Giải chập",
        "term_en": "Deconvolution Source Method",
        "abbr": "deconv_src",
        "category": "2. Đồng bộ Thời gian & Tiền xử lý",
        "definition": "Lựa chọn thuật toán giải chập từ Phân hệ 2 cung cấp chuỗi %F_abs(t) cho Phân hệ 4.",
        "role_in_tab4": "Điều khiển bởi selectbox ui_tab4_deconv_src.",
        "formula_unit": "Tên phương pháp",
        "example": "Dùng Volterra–Tikhonov khi UIR từ Phân hệ 1 là mô hình 2 hoặc 3 ngăn.",
        "related_topics": "Phân hệ 2; Tích chập ngược",
    },
    {
        "term_vi": "Mô hình Level A Tuyến tính",
        "term_en": "Linear Level A Correlation Model",
        "abbr": "Linear",
        "category": "3. Mô hình Toán học Level A",
        "definition": "Hồi quy bình phương tối thiểu dạng %F_abs = β0 + β1·%F_diss giữa phần trăm hấp thu và phần trăm hòa tan.",
        "role_in_tab4": "Lựa chọn mặc định đầu tiên trong LEVEL_A_MODEL_NAMES và là dạng mô hình được cơ quan quản lý ưu tiên nhất.",
        "formula_unit": "%F_abs = β0 + β1·%F_diss",
        "example": "Lý tưởng khi độ dốc β1 gần 1.0 và tung độ gốc β0 gần 0%.",
        "related_topics": "Đường đồng nhất 1:1",
    },
    {
        "term_vi": "Tương quan Level A Phi tuyến",
        "term_en": "Nonlinear Level A IVIVC (Polli 1996)",
        "abbr": "Nonlinear IVIVC",
        "category": "3. Mô hình Toán học Level A",
        "definition": "Sử dụng các hàm phi tuyến (Đa thức bậc 2/3, Lũy thừa dịch chuyển, Michaelis–Menten, Tiệm cận Mũ, Sigmoid/Hill) để mô tả quan hệ cong giữa %F_abs và %F_diss.",
        "role_in_tab4": "6 mô hình phi tuyến cài đặt song song với tuyến tính trong core/ivivc.py.",
        "formula_unit": "%F_abs = g(%F_diss; θ)",
        "example": "Khi thuốc bị bão hòa vận chuyển hoặc giảm thấm đoạn cuối ruột non làm đường cong đi ngang ở cuối.",
        "related_topics": "Michaelis–Menten; Sigmoid Hill",
    },
    {
        "term_vi": "Mô hình Bão hòa Michaelis–Menten",
        "term_en": "Michaelis–Menten Saturation Model",
        "abbr": "M–M",
        "category": "3. Mô hình Toán học Level A",
        "definition": "Hàm phi tuyến dạng hyperbol tăng dốc ban đầu và tiệm cận trần V_max khi lượng thuốc hòa tan vượt ngưỡng nửa bão hòa K_m.",
        "role_in_tab4": "Một trong 7 phương trình của LEVEL_A_MODEL_NAMES và 6 phương trình của Mức B/C.",
        "formula_unit": "Y = V_max·X / (K_m + X)",
        "example": "Phù hợp thuốc hấp thu qua chất mang tích cực (active transporter) bị bão hòa ở liều cao hoặc công thức giải phóng nhanh.",
        "related_topics": "Tương quan Level A Phi tuyến",
    },
    {
        "term_vi": "Mô hình Sigmoid / Hill",
        "term_en": "Sigmoid / Hill Correlation Model",
        "abbr": "Hill",
        "category": "3. Mô hình Toán học Level A",
        "definition": "Hàm chữ S 3 tham số (E_max, EC_50, hệ số Hill n) mô tả pha khởi phát trễ ở phần trăm hòa tan thấp và bão hòa ở vùng cao.",
        "role_in_tab4": "Thành viên thứ 7 trong LEVEL_A_MODEL_NAMES, thích hợp khi đường cong %F_abs vs %F_diss có điểm uốn.",
        "formula_unit": "Y = E_max·X^n / (EC50^n + X^n)",
        "example": "Khi n > 1, đường cong có dạng chữ S rõ; khi n = 1, thu về dạng Michaelis–Menten.",
        "related_topics": "Michaelis–Menten",
    },
    {
        "term_vi": "Mô hình Lũy thừa Dịch chuyển",
        "term_en": "Shifted Power Model (α·X^β + γ)",
        "abbr": "Power_Shifted",
        "category": "3. Mô hình Toán học Level A",
        "definition": "Hàm lũy thừa có thêm hệ số bù gốc γ giúp nắm bắt độ cong lồi (β < 1) hoặc lõm (β > 1) mà không bị ép cứng đi qua điểm (0, 0).",
        "role_in_tab4": "Cài đặt trong _build_nonlinear_model_result() của LEVEL_A_MODEL_NAMES.",
        "formula_unit": "Y = α·X^β + γ",
        "example": "Xử lý hiện tượng độ nhạy hấp thu tăng nhanh ở pha đầu giải phóng rồi chậm dần.",
        "related_topics": "Tương quan Level A Phi tuyến",
    },
    {
        "term_vi": "Thời gian Hòa tan Trung bình (MDT)",
        "term_en": "Mean Dissolution Time",
        "abbr": "MDT_vitro",
        "category": "4. Mô-men & Mức B / C / D",
        "definition": "Thời gian cư trú trung bình của một phân tử dược chất trong dạng bào chế trước khi tan hoàn toàn vào môi trường hòa tan.",
        "role_in_tab4": "Trục hoành (X) của phân tích tương quan Mức B tại Sub-tab 2.",
        "formula_unit": "Giờ (h)",
        "example": "Công thức Slow thường có MDT_vitro 6–10 h, cao gấp nhiều lần công thức Fast (1–2 h).",
        "related_topics": "MRT_oral; MAT_vivo",
    },
    {
        "term_vi": "Thời gian Lưu Trung bình Đường uống (MRT)",
        "term_en": "Oral Mean Residence Time",
        "abbr": "MRT_oral",
        "category": "4. Mô-men & Mức B / C / D",
        "definition": "Thời gian trung bình một phân tử thuốc lưu lại trong toàn cơ thể kể từ lúc uống (tính bằng AUMC_0-∞ / AUC_0-∞).",
        "role_in_tab4": "Biến phản ứng ở Mức B dùng đối chiếu với MDT_vitro và trừ đi MRT_IV để suy ra MAT_vivo.",
        "formula_unit": "Giờ (h)",
        "example": "MRT_oral = 12.5 h trong khi MRT_IV = 5.0 h suy ra MAT_vivo = 7.5 h.",
        "related_topics": "MAT_vivo; Lý thuyết Mô-men",
    },
    {
        "term_vi": "Thời gian Hấp thu Trung bình (MAT)",
        "term_en": "Mean Absorption Time",
        "abbr": "MAT_vivo",
        "category": "4. Mô-men & Mức B / C / D",
        "definition": "Hiệu giữa MRT đường uống và MRT tiêm tĩnh mạch (MAT_vivo = MRT_oral - MRT_IV), đại diện cho thời gian trung bình thuốc giải phóng và qua màng hấp thu.",
        "role_in_tab4": "Biến mục tiêu chính xác hơn MRT_oral trong Mức B vì đã tách bỏ phần thời gian lưu trong tuần hoàn chung.",
        "formula_unit": "Giờ (h)",
        "example": "Nếu hệ hấp thu 1:1 theo hòa tan, MAT_vivo xấp xỉ tuyến tính với MDT_vitro.",
        "related_topics": "MDT_vitro; MRT_oral",
    },
    {
        "term_vi": "Hệ số Hạng Spearman & Kendall",
        "term_en": "Spearman's Rho & Kendall's Tau",
        "abbr": "ρ_s / τ_k",
        "category": "4. Mô-men & Mức B / C / D",
        "definition": "Hai chỉ số tương quan phi tham số đánh giá sự đồng thuận về thứ bậc giữa hai biến số bất kể quan hệ có tuyến tính hay không.",
        "role_in_tab4": "Tính trong build_level_d_correlation() tại Sub-tab 4 giữa % hòa tan tại 4h và Cmax.",
        "formula_unit": "Không đơn vị [-1, +1]",
        "example": "ρ_s = +1.0 chứng tỏ thứ tự tăng/giảm tốc độ hòa tan bảo toàn tuyệt đối thứ tự Cmax.",
        "related_topics": "Level D",
    },
    {
        "term_vi": "Hệ số Xác định Hiệu chỉnh (R²_adj)",
        "term_en": "Adjusted Coefficient of Determination",
        "abbr": "R²_adj",
        "category": "5. Thống kê Đánh giá & Chẩn đoán",
        "definition": "Phiên bản R² có phạt theo số lượng tham số mô hình (p) và số điểm quan sát (N) để so sánh công bằng các phương trình khác bậc tự do.",
        "role_in_tab4": "Hiển thị ở thẻ metric thứ 3 và Bảng Xếp hạng 7 mô hình Level A.",
        "formula_unit": "1 - (1 - R²)(N - 1)/(N - p - 1)",
        "example": "Thêm bậc 3 vào đường vốn tuyến tính có thể nhích R² thêm 0.001 nhưng lại làm giảm R²_adj.",
        "related_topics": "AIC / AICc",
    },
    {
        "term_vi": "Tiêu chuẩn Thông tin Akaike Hiệu chỉnh (AICc)",
        "term_en": "Corrected Akaike Information Criterion",
        "abbr": "AICc",
        "category": "5. Thống kê Đánh giá & Chẩn đoán",
        "definition": "Chỉ số cân bằng giữa độ khớp sai số (SSE) và độ phức tạp mô hình (p), bổ sung hiệu chỉnh mẫu nhỏ quan trọng khi số công thức/điểm ghép cặp hữu hạn.",
        "role_in_tab4": "Dùng xếp hạng mô hình tối ưu trong Bảng 7 Mô hình Level A (`best_level_a_model`).",
        "formula_unit": "Không đơn vị (nhỏ hơn là tốt hơn)",
        "example": "Chênh lệch ΔAICc < 2 cho thấy hai mô hình có chất lượng thống kê tương đương; nên chọn mô hình ít tham số hơn.",
        "related_topics": "R²_adj; Overfitting",
    },
    {
        "term_vi": "Đồ thị Phần dư (Residuals)",
        "term_en": "Regression Residual Plot",
        "abbr": "Residuals",
        "category": "5. Thống kê Đánh giá & Chẩn đoán",
        "definition": "Đồ thị biểu diễn hiệu giữa giá trị hấp thu thực nghiệm và giá trị hồi quy (%F_abs,obs - %F_abs,fit) theo mức hòa tan.",
        "role_in_tab4": "Subplot 3 của Sub-tab 1 giúp phát hiện độ cong hệ thống hoặc sai lệch từng công thức.",
        "formula_unit": "Phần trăm (%)",
        "example": "Phần dư phân bố ngẫu nhiên đều quanh đường 0 là dấu hiệu phương trình chọn đã phù hợp.",
        "related_topics": "Level A",
    },
    {
        "term_vi": "Khoảng Tin cậy Hồi quy 95% (95% CI)",
        "term_en": "95% Regression Confidence Band",
        "abbr": "95% CI Band",
        "category": "5. Thống kê Đánh giá & Chẩn đoán",
        "definition": "Dải bất định thống kê của đường hồi quy kỳ vọng ở mức tin cậy 95%, thu hẹp tại vùng giữa dữ liệu và loe rộng ở hai đầu.",
        "role_in_tab4": "Vẽ thành vùng xanh nhạt quanh đường hồi quy Level A trên Subplot 2.",
        "formula_unit": "%F_abs (%)",
        "example": "Dải CI rất hẹp phản ánh sự đồng thuận cao giữa các công thức Slow, Medium, Fast.",
        "related_topics": "Level A",
    },
    {
        "term_vi": "Hệ thống Phân loại Sinh dược học (BCS)",
        "term_en": "Biopharmaceutics Classification System",
        "abbr": "BCS",
        "category": "6. Sinh dược học & Khóa Mô hình",
        "definition": "Phân chia dược chất thành 4 nhóm I–IV dựa trên Độ tan (Solubility) và Tính thấm (Permeability) nhằm tiên lượng bước kiểm soát hấp thu và khả năng lập IVIVC.",
        "role_in_tab4": "Cơ sở đánh giá xem có kỳ vọng lập được Level A hay nên tập trung tối ưu điều kiện hòa tan.",
        "formula_unit": "Nhóm I, II, III, IV",
        "example": "Dạng ER của thuốc BCS I và các chế phẩm BCS II là ứng viên sáng giá nhất cho Level A.",
        "related_topics": "Điều kiện Sink; Cửa sổ Hấp thu",
    },
    {
        "term_vi": "Mô hình IVIVC Đã khóa & Dải Hiệu chuẩn",
        "term_en": "Locked IVIVC Model & Calibration Range",
        "abbr": "locked_ivivc_model",
        "category": "6. Sinh dược học & Khóa Mô hình",
        "definition": "Từ điển trạng thái lưu cố định phương trình Level A, phương trình Levy, nguồn giải chập và miền `[F_diss,min, F_diss,max]` truyền sang Phân hệ 5, 6, 7.",
        "role_in_tab4": "Ghi nhận tự động khi chạy `compute_all_ivivc_levels()`, quyết định cổng miền hiệu lực `evaluable` ở Tab 6.3 và bất biến trong VBE Tab 7.",
        "formula_unit": "State Dict (%)",
        "example": "Nếu dải hiệu chuẩn là [0%, 96%], không nên ngoại suy Safe Space với biên kéo vượt ra ngoài quá xa vùng dữ liệu.",
        "related_topics": "Phân hệ 5; Safe Space (Tab 6); VBE (Tab 7)",
    },
]


# ==============================================================================
# 4. CHỦ ĐỀ TỰ HỌC 3 CẤP ĐỘ (8 CHỦ ĐỀ CHUẨN HÓA CÓ QUIZ TƯƠNG TÁC)
# ==============================================================================

TAB4_SELF_LEARNING_TOPICS: List[Dict[str, Any]] = [
    {
        "id": "SL4_B1",
        "level": "1. Cơ bản (Basic)",
        "title": "Bài B1: Tổng quan 4 Mức IVIVC (Level A, B, C, D) và Giá trị Pháp quy",
        "objectives": [
            "Phân biệt được bản chất toán học và dữ liệu đầu vào của 4 mức tương quan IVIVC (Level A, Level B, Single/Multiple Level C và Level D).",
            "Giải thích được lý do chỉ mô hình Level A có khả năng tái tạo toàn bộ đường cong nồng độ huyết tương C(t) qua phép tích chập và đủ giá trị pháp quy để xin Biowaiver.",
            "Xác định được vai trò ứng dụng của Level B (so sánh mô-men thời gian trung bình) và Multiple Level C (thiết lập giới hạn hòa tan QC tại tối thiểu 3 mốc).",
            "Đối chiếu được 4 sub-tab trong Phân hệ 4 để nhận diện mô hình Level A tại Sub-tab 1 là nguồn đóng gói vào `locked_ivivc_model` cho Phân hệ 5, 6, 7.",
        ],
        "prerequisites": ["Hoàn thành Phân hệ 1–3; nắm khái niệm %F_abs(t) và %F_diss(t)."],
        "theory": (
            "Hướng dẫn FDA (1997) phân chia IVIVC thành các cấp độ theo khả năng phản ánh **toàn bộ** đường cong nồng độ huyết tương:\n"
            "- **Level A (Điểm–điểm):** Liên hệ trực tiếp toàn bộ quá trình `%F_diss(t)` với `%F_abs(t)`, duy nhất đủ năng lực tích chập tái tạo C(t) và phục vụ Biowaiver.\n"
            "- **Level B (Mô-men):** Chỉ so sánh một đại lượng tóm tắt thời gian trung bình ($MDT$ với $MRT$ hay $MAT$), nhiều đường cong khác nhau có cùng mô-men nên không dự đoán được hình dạng $C(t)$.\n"
            "- **Level C / Multiple Level C:** Liên hệ $C_{max}, AUC$ với phần trăm hòa tan tại 1 hoặc $\\ge 3$ thời điểm; Multiple Level C hữu ích để đặt tiêu chuẩn hòa tan QC.\n"
            "- **Level D (Thứ bậc):** So sánh xếp hạng định tính, không có giá trị pháp quy."
        ),
        "equations": r"$$\text{Level A: } \%F_{abs}(t) = g(\%F_{diss}(t^*)) \quad | \quad \text{Level B: } MAT_{vivo} = MRT_{oral} - MRT_{IV} \approx h(MDT_{vitro})$$",
        "diagram_type": "levels",
        "practical_example": "Thử đối chiếu 4 sub-tab trong Phân hệ 4: chỉ mô hình ở Sub-tab 1 (Level A) được đóng gói vào `locked_ivivc_model` để tích chập sang Phân hệ 5, 6, 7.",
        "key_takeaways": [
            "Chỉ Level A tái tạo được C(t) qua phép tích chập.",
            "Level B không bao giờ được dùng thay thế thử nghiệm BE.",
            "Multiple Level C cần tối thiểu 3 mốc đầu–giữa–cuối theo FDA.",
        ],
        "quiz": {
            "question": "Mức tương quan nào có thể dùng dự đoán trực tiếp toàn bộ đường cong C_plasma(t) và xin miễn thử BE (Biowaiver) theo SUPAC-MR?",
            "options": [
                "A. Level B vì sử dụng lý thuyết mô-men toàn phần",
                "B. Level A (tương quan điểm–điểm) đã thẩm định %PE",
                "C. Single Level C tại mốc 4 giờ",
                "D. Level D khi Spearman ρ_s = 1.0",
            ],
            "answer_idx": 1,
            "explanation": "Chỉ Level A mô tả ánh xạ điểm–điểm trên toàn miền thời gian để đạo hàm thành tốc độ nhập R_in(t) và tích chập tái tạo C_plasma(t).",
        },
        "references_and_next": "FDA IVIVC Guidance (1997). Tiếp theo → Bài B2: Tiền xử lý %F_abs và Ràng buộc Vật lý.",
    },
    {
        "id": "SL4_B2",
        "level": "1. Cơ bản (Basic)",
        "title": "Bài B2: Chuẩn bị Dữ liệu %F_abs(t) & Vai trò của `physical_absorption_fraction`",
        "objectives": [
            "Giải thích được nguyên nhân đường cong giải chập thô %F_abs(t) từ Phân hệ 2 có thể xuất hiện giá trị âm ở đầu kỳ, vượt quá 100% hoặc thụt lùi ở pha cuối.",
            "Diễn giải được 3 bước chuẩn hóa vật lý của hàm `physical_absorption_fraction()` gồm neo gốc tại t_0, chiếu đơn điệu không giảm (`cummax`) và cắt ngưỡng `[0, 100]%`.",
            "Phân tích được lý do ràng buộc đơn điệu không giảm là điều kiện bắt buộc để đạo hàm tốc độ hấp thu R_in(t) = dF_abs/dt không âm khi thực hiện tích chập.",
        ],
        "prerequisites": ["Bài B1 và kiến thức giải chập Phân hệ 2."],
        "theory": (
            "Phép giải chập (đặc biệt trên dữ liệu có sai số định lượng mẫu máu hoặc nội suy hình thang) có thể sinh ra giá trị `%F_abs(0) < 0` nhẹ, vượt trên `100%`, hoặc thụt lùi cục bộ ở pha cuối.\n"
            "Nếu đưa thẳng chuỗi dao động này vào tích chập, đạo hàm $dF_{abs}/dt$ sẽ mang giá trị **âm**, tương ứng thuốc chảy ngược từ máu trở lại ống tiêu hóa — điều phi vật lý.\n"
            "Hàm `physical_absorption_fraction()` trong `core/ivivc.py` neo mốc 0, tùy chọn chuẩn hóa terminal và áp dụng `np.maximum.accumulate` + cắt ngưỡng `[0, 100]%` để bảo đảm đường hấp thu tăng đơn điệu."
        ),
        "equations": r"$$\%F_{abs}^{\text{phys}}(t_k) = \min\!\left(100,\; \max_{0 \le j \le k}\!\left[\max\left(0,\; \%F_{abs}(t_j) - \%F_{abs}(t_0)\right)\right]\right)$$",
        "diagram_type": "boundary",
        "practical_example": "Nếu điểm 10h giải chập ra 94.2% và điểm 12h nhiễu xuống 92.8%, `cummax` giữ điểm 12h ở mức 94.2% để tốc độ hấp thu không âm.",
        "key_takeaways": [
            "Tích lũy hấp thu vật lý luôn không giảm theo thời gian.",
            "Nguồn giải chập `ivivc_deconv_source` quyết định độ sạch của đường %F_abs đầu vào.",
        ],
        "quiz": {
            "question": "Về mặt sinh dược học và mô hình hóa IVIVC, vì sao đường cong phân suất hấp thu tích lũy %F_abs(t) từ giải chập cần được chuẩn hóa bảo đảm tính đơn điệu không giảm theo thời gian (và nằm trong [0%, 100%]) trước khi lập tương quan Level A?",
            "options": [
                "A. Để bắt buộc mô hình Level A luôn là đường thẳng tuyến tính",
                "B. Để đảm bảo tốc độ hấp thu tức thời vào máu R_in(t) = dA_abs/dt luôn không âm (R_in ≥ 0) khi thực hiện tích chập dự đoán nồng độ huyết tương",
                "C. Để tăng giả tạo giá trị R² của tương quan Level B",
                "D. Để bỏ qua bước đồng bộ thời gian Levy Plot",
            ],
            "answer_idx": 1,
            "explanation": "Vì hấp thu tích lũy là tổng lượng thuốc đã đi từ ống tiêu hóa vào tuần hoàn chung nên không thể giảm ngược theo thời gian. Ràng buộc đơn điệu không giảm bảo đảm tốc độ hấp thu tức thời R_in(t) ≥ 0 (tránh thuốc 'chảy ngược' phi vật lý khi tích chập ở Phân hệ 5–7).",
        },
        "references_and_next": "core/ivivc.py (physical_absorption_fraction). Tiếp theo → Bài B3.",
    },
    {
        "id": "SL4_B3",
        "level": "1. Cơ bản (Basic)",
        "title": "Bài B3: Cách Đọc Bộ 3 Đồ thị Sub-tab 1 (Levy – Level A 1:1 – Residuals)",
        "objectives": [
            "Diễn giải được thông tin chẩn đoán riêng biệt của 3 biểu đồ đặt cạnh nhau tại Sub-tab 1: Levy Plot, Level A Point-to-Point và Residual Plot.",
            "Phân tích được vị trí đường hồi quy Level A so với đường đồng nhất 1:1 (`Y = X`) và sự hội tụ của các công thức Slow, Medium, Fast trên cùng một quy luật chung.",
            "Phát hiện được dấu hiệu thiếu tính phi tuyến hoặc chưa đồng bộ thang thời gian thông qua mẫu hình có quy luật (chữ U, chữ U ngược, chữ S) trên Đồ thị Phần dư.",
        ],
        "prerequisites": ["Bài B1–B2."],
        "theory": (
            "Bộ 3 đồ thị Sub-tab 1 kiểm tra 3 tầng thông tin khác nhau:\n"
            "- **Subplot 1 (Levy):** Kiểm tra tính nhất quán cơ chế giữa 3 công thức (Slow, Med, Fast). Nếu 3 công thức tạo 3 đường tách rời song song, hệ số co giãn thời gian không đồng nhất giữa các công thức!\n"
            "- **Subplot 2 (Level A + 95% CI):** Đường xanh đậm so với đường đồng nhất 1:1 nét chấm (`Y = X`). Gần `Y = X` chứng tỏ tốc độ hấp thu và hòa tan gần bằng nhau về phần trăm.\n"
            "- **Subplot 3 (Residuals):** Phải phân tán ngẫu nhiên quanh đường `y = 0`. Nếu phần dư tạo hình chữ U (âm ở giữa, dương hai đầu) hoặc chữ S, mô hình tuyến tính không nắm bắt được độ cong thực tế."
        ),
        "equations": r"$$e_i = \%F_{abs,obs,i} - \%F_{abs,fit,i} \quad ; \quad R^2 = 1 - \frac{\sum e_i^2}{\sum (Y_i - \bar{Y})^2}$$",
        "diagram_type": "workflow",
        "practical_example": "Quan sát đường nét chấm `Y = X` trong Subplot 2: một đường Level A tốt vẫn có thể dốc khác 1:1 miễn là phần dư bám sát đường hồi quy và 3 công thức gộp chung một quy luật.",
        "key_takeaways": [
            "Không cần đường Level A trùng khít Y=X, điều cốt yếu là mọi công thức nằm chung trên một đường cong duy nhất.",
            "Đồ thị phần dư là công cụ chẩn đoán nhạy hơn chỉ số R² đơn thuần.",
        ],
        "quiz": {
            "question": "Dấu hiệu nào trên Đồ thị Phần dư (Subplot 3) cảnh báo mô hình Level A Tuyến tính đang bỏ sót độ cong sinh dược học?",
            "options": [
                "A. Phần dư dao động ngẫu nhiên nhỏ trong khoảng ±2% quanh 0",
                "B. Phần dư xếp thành hình chữ U ngược rõ rệt (âm ở hai đầu, dương ở giữa)",
                "C. Tất cả phần dư đều xấp xỉ 0",
                "D. Khoảng tin cậy 95% CI thu hẹp ở vùng trung tâm",
            ],
            "answer_idx": 1,
            "explanation": "Phần dư có quy luật hình cung (U hoặc U ngược) chứng tỏ dạng hàm tuyến tính bỏ sót tính phi tuyến hoặc chưa bật Levy scaling.",
        },
        "references_and_next": "Tiếp theo (Trung cấp) → Bài I1: Đồng bộ Thang thời gian Levy Plot.",
    },
    {
        "id": "SL4_I1",
        "level": "2. Trung cấp (Intermediate)",
        "title": "Bài I1: Cơ chế Đồng bộ Thang thời gian Levy Plot & Bất biến Công thức",
        "objectives": [
            "Giải thích được cơ sở sinh dược học của phép đồng bộ thang thời gian Levy khi tốc độ giải phóng in vitro và hấp thu in vivo diễn ra trên hai tỷ lệ thời gian khác nhau.",
            "Áp dụng được phương trình Levy tuyến tính `t_vivo = a + b·t_vitro` để diễn giải ý nghĩa vật lý của độ trễ khởi phát a, hệ số co giãn b và phép nghịch đảo `t_vitro*(t_vivo)`.",
            "Đánh giá được điều kiện bất biến công thức (áp dụng chung một hàm Levy duy nhất cho mọi công thức) để nhận diện dấu hiệu phân tách cơ chế khi R² của Levy < 0.85.",
            "Thực hiện được thao tác bật/tắt tùy chọn Levy scaling (`ui_tab4_use_levy`) tại Sub-tab 1 để so sánh sự cải thiện R² và độ hội tụ của các công thức.",
        ],
        "prerequisites": ["Bài B3."],
        "theory": (
            "Đồ thị Levy (Levy, 1961) xuất phát từ thực tế thiết bị hòa tan (ví dụ USP II ở 50–75 rpm) thường giải phóng hoạt chất ở tốc độ khác với nhu động đường tiêu hóa. "
            "Nếu hai công thức giải phóng với cùng cơ chế nhưng *in vivo* chậm gấp đôi *in vitro*, việc ghép thẳng `%F_abs(t)` vs `%F_diss(t)` tại cùng mốc `t` sẽ so sánh lúc thuốc đã tan 80% trong cốc với lúc mới hấp thu 40% trong ruột, tạo độ cong lệch mạnh.\n"
            "**Điều kiện bất biến công thức:** Một mô hình Levy hợp lệ phải áp dụng **chung một hàm `f(t_vitro)` duy nhất** cho cả Slow, Medium, Fast (và công thức Test ở Phân hệ 5–7), tuyệt đối không dùng hệ số riêng từng viên."
        ),
        "equations": r"$$t_{vivo} = a + b \cdot t_{vitro} \iff t_{vitro}^*(t_{vivo}) = \max\!\left(0,\; \frac{t_{vivo} - a}{b}\right)$$",
        "diagram_type": "levy",
        "practical_example": "Trong Tab 4, thử bỏ chọn `ui_tab4_use_levy` và quan sát sự thay đổi của $R^2$ ở Bảng 7 Mô hình: thông thường bật Levy scaling giúp $R^2$ tăng mạnh và giảm hiện tượng công thức Slow/Fast tách nhánh.",
        "key_takeaways": [
            "Levy Plot không phải 'bẻ cong dữ liệu' mà là đồng bộ thang đo thời gian giữa hai môi trường vật lý khác nhau.",
            "Nếu $R^2$ của Levy thấp (< 0.85) hoặc các công thức tách hẳn thành hai đường song song, có thể mỗi công thức có cơ chế giải phóng hoặc cửa sổ hấp thu khác nhau.",
        ],
        "quiz": {
            "question": "Ý nghĩa vật lý của hệ số góc $b = 2.2$ và tung độ gốc $a = 0.3$ h trong phương trình Levy tuyến tính $t_{vivo} = 0.3 + 2.2 \\cdot t_{vitro}$ là gì?",
            "options": [
                "A. Quá trình hấp thu in vivo diễn ra nhanh gấp 2.2 lần hòa tan in vitro",
                "B. In vivo có độ trễ khởi phát ~0.3 h và tốc độ tiến triển chậm hơn in vitro khoảng 2.2 lần",
                "C. Sinh khả dụng tuyệt đối của thuốc bằng 22%",
                "D. Công thức bị loại khỏi tính toán Level A",
            ],
            "answer_idx": 1,
            "explanation": "b = dt_vivo / dt_vitro = 2.2 > 1 nghĩa là cần 2.2 giờ trong cơ thể để đạt tiến độ tương ứng 1 giờ trong ống nghiệm, cộng thêm trễ gốc 0.3 h.",
        },
        "references_and_next": "Levy (1961); FDA (1997). Tiếp theo → Bài I2: Hồi quy Level A Phi tuyến.",
    },
    {
        "id": "SL4_I2",
        "level": "2. Trung cấp (Intermediate)",
        "title": "Bài I2: Hồi quy Level A Phi tuyến (Polli 1996) & So sánh 7 Phương trình",
        "objectives": [
            "Phân loại được 7 phương trình hồi quy Level A trong Phân hệ 4 theo nhóm cơ chế sinh dược học (Linear, Michaelis–Menten, Tiệm cận Mũ, Sigmoid/Hill) và nhóm đa thức/lũy thừa thực nghiệm.",
            "Lựa chọn được dạng mô hình phi tuyến phù hợp dựa trên cơ chế sinh lý (bão hòa chất mang chủ động hoặc độ trễ/cửa sổ hấp thu).",
            "Phân tích được rủi ro dao động bất thường khi ngoại suy của các mô hình đa thức bậc 2, bậc 3 ở vùng cận 100%.",
            "Sử dụng được chế độ `Hiển thị đối chiếu cả 7 mô hình` tại Sub-tab 1 để so sánh hình thái đường cong và độ ổn định tiệm cận trước khi khóa mô hình.",
        ],
        "prerequisites": ["Bài I1."],
        "theory": (
            "Theo **Polli et al. (1996)** và **Dunne et al. (1997)**, ngay cả khi đã đồng bộ thang thời gian Levy, mối quan hệ `%F_abs` theo `%F_diss` vẫn có thể phi tuyến do các nguyên nhân sinh học thực sự:\n"
            "- **Bão hòa vận chuyển chủ động / Hấp thu có trần (`Michaelis–Menten`, `Exp Saturation`):** Ở mức giải phóng nhanh/nồng độ cao trong lòng ruột, chất mang bị bão hòa nên tốc độ hấp thu không tăng tỷ lệ kịp tốc độ tan.\n"
            "- **Độ trễ ban đầu hoặc cửa sổ hấp thu (`Sigmoid / Hill`):** Khi viên thuốc đi qua dạ dày chưa thấm nhưng sau đó thấm nhanh ở tá tràng-hỗng tràng rồi chậm ở hồi/đại tràng.\n"
            "- **Đa thức (`Quadratic / Cubic`) & `Power Shifted`:** Linh hoạt về hình dạng toán học nhưng kém an toàn khi ngoại suy ngoài miền `[F_min, F_max]`."
        ),
        "equations": r"$$\text{M-M: } Y = \frac{V_{max}X}{K_m+X} \quad ; \quad \text{Exp: } Y = A(1-e^{-kX}) \quad ; \quad \text{Hill: } Y = \frac{E_{max}X^n}{EC_{50}^n+X^n}$$",
        "diagram_type": "nonlinear",
        "practical_example": "Bật `Hiển thị đối chiếu cả 7 mô hình` trên đồ thị Level A để quan sát đường đa thức bậc 3 có xu hướng uốn bất thường ở vùng gần 100%, trong khi Michaelis–Menten và Exp Saturation cho đường tiệm cận trơn và ổn định hơn.",
        "key_takeaways": [
            "Ưu tiên mô hình có ý nghĩa sinh dược học (Linear, M–M, Hill) hơn đa thức bậc cao khi độ khớp tương đương.",
            "Đa thức bậc 2/3 dễ dao động mạnh nếu ngoại suy.",
        ],
        "quiz": {
            "question": "Khi tốc độ hấp thu qua thành ruột bị giới hạn bởi bão hòa chất mang chủ động ở mức hòa tan cao, dạng mô hình phi tuyến nào có cơ sở sinh lý chặt chẽ nhất?",
            "options": [
                "A. Đa thức Bậc 3 không giới hạn",
                "B. Michaelis–Menten hoặc Tiệm cận Mũ bão hòa",
                "C. Level D Spearman",
                "D. Hồi quy đi qua gốc âm",
            ],
            "answer_idx": 1,
            "explanation": "Michaelis–Menten và hàm tiệm cận mũ phản ánh tự nhiên hiện tượng tiệm cận bão hòa (V_max / A) khi nồng độ cơ chất/lượng thuốc hòa tan tăng cao.",
        },
        "references_and_next": "Polli et al. (1996). Tiếp theo → Bài I3: Level B & Multiple Level C.",
    },
    {
        "id": "SL4_I3",
        "level": "2. Trung cấp (Intermediate)",
        "title": "Bài I3: Lý thuyết Mô-men (Level B) & Chiến lược Hòa tan Multiple Level C",
        "objectives": [
            "Tính toán được bộ ba đại lượng mô-men thời gian MDT_vitro, MRT_oral và MAT_vivo để thiết lập tương quan Level B.",
            "Kiểm chứng được điều kiện tin cậy của MAT_vivo thông qua ngưỡng %AUC_extrap ≤ 20% từ Phân hệ 2.",
            "Giải thích được yêu cầu của FDA về việc chọn tối thiểu 3 mốc thời điểm đại diện đầu–giữa–cuối trong Multiple Level C để kiểm soát đồng thời hiện tượng bùng phát liều và độ tan hoàn toàn.",
            "Phân biệt được khả năng phản ánh Cmax so với AUC trên các mốc thời gian khác nhau khi áp dụng Multiple Level C để thiết lập tiêu chuẩn hòa tan QC.",
        ],
        "prerequisites": ["Bài B1."],
        "theory": (
            "**Level B (Statisitical Moments):** Không giải tích từng điểm mà nén toàn bộ đường cong thành giá trị thời gian trung bình. "
            "Nhờ định lý tuyến tính cộng mô-men của Yamaoka (1978), $MAT_{vivo} = MRT_{oral} - MRT_{IV}$ loại bỏ được ảnh hưởng của quá trình thải trừ phân bố toàn thân ($MRT_{IV}$), cho phép so sánh trực tiếp với $MDT_{vitro}$.\n"
            "**Multiple Level C:** Nếu không thiết lập được Level A (ví dụ dữ liệu lấy mẫu máu thưa không giải chập được), FDA (1997) cho phép dùng Multiple Level C khi chứng minh được tương quan có ý nghĩa giữa `Cmax` và `AUC` với `%F_diss` tại **tối thiểu 3 mốc thời gian** phủ pha đầu, pha giữa và pha cuối."
        ),
        "equations": r"$$MAT_{vivo} = \frac{AUMC_{0-\infty,oral}}{AUC_{0-\infty,oral}} - MRT_{IV} \quad ; \quad Q(t_1), Q(t_2), Q(t_3) \longleftrightarrow (C_{max}, AUC)$$",
        "diagram_type": "levels",
        "practical_example": "Nếu dùng 3 công thức có $AUC_{0-t}$ gần như bằng nhau nhưng $C_{max}$ khác rõ, Multiple Level C có thể tương quan chặt với $C_{max}$ ở mốc 2h và 6h nhưng đường $AUC$ đi ngang.",
        "key_takeaways": [
            "Luôn kiểm tra %AUC_extrap ≤ 20% trước khi tin cậy giá trị MRT_oral và MAT_vivo.",
            "Multiple Level C yêu cầu mốc đầu, giữa và cuối — tránh chọn 3 mốc đều nằm ở vùng bão hòa >85%.",
        ],
        "quiz": {
            "question": "Tại sao FDA yêu cầu Multiple Level C phải đánh giá tại ít nhất 3 mốc thời điểm đại diện đầu (~25%), giữa (~50%) và cuối (≥80%)?",
            "options": [
                "A. Để tăng số tham số hồi quy bậc 3",
                "B. Để kiểm soát hình thái toàn đường cong giải phóng khi thiết lập giới hạn hòa tan QC, tránh sai lệch pha đầu hoặc không tan hết pha cuối",
                "C. Để thay thế hoàn toàn nhu cầu dữ liệu PK của thuốc tiêm tĩnh mạch",
                "D. Để tính hệ số Spearman ρ_s",
            ],
            "answer_idx": 1,
            "explanation": "Đặt giới hạn tại 3 điểm đầu–giữa–cuối giúp khống chế cả hiện tượng bùng phát liều (dose dumping) ban đầu lẫn độ giải phóng hoàn toàn cuối pha.",
        },
        "references_and_next": "Tiếp theo (Nâng cao) → Bài A1: AICc & Nguy cơ Quá khớp.",
    },
    {
        "id": "SL4_A1",
        "level": "3. Nâng cao (Advanced)",
        "title": "Bài A1: Đánh giá Mô hình bằng AICc & Cạm bẫy Overfitting khi Số Công thức Hạn chế",
        "objectives": [
            "Tính toán được bậc tự do dư (`df = N - p`) và giải thích được vai trò hiệu chỉnh cỡ mẫu nhỏ của tiêu chuẩn AICc trong hồi quy IVIVC.",
            "Phân tích được nguyên nhân xuất hiện R² = 1.000 giả tạo khi khớp mô hình 3 tham số (như Đa thức Bậc 2) trên bộ chỉ có 3 công thức ở Level B hoặc Level C.",
            "Giải thích được lý do chỉ số R² cao ở Phân hệ 4 chỉ là điều kiện cần và phải được kiểm chứng bằng sai số dự đoán %PE tại Phân hệ 5.",
            "Nhận diện được cảnh báo thiếu bậc tự do dư trên giao diện Bảng Mức C Đơn điểm tại Phân hệ 4 để loại bỏ các mô hình quá khớp.",
        ],
        "prerequisites": ["Bài I2, I3."],
        "theory": (
            "Một cạm bẫy kinh điển trong IVIVC là đánh giá chất lượng mô hình chỉ bằng $R^2$:\n"
            "- Ở **Level B và Level C**, mỗi công thức chỉ đóng góp đúng **1 điểm dữ liệu** (ví dụ $N=3$ điểm cho 3 công thức Slow, Medium, Fast). Khi đó bất kỳ đa thức bậc 2 nào ($p=3$ tham số: $c_0 + c_1 x + c_2 x^2$) đều đi qua hoàn hảo cả 3 điểm ($R^2 = 1.000$, bậc tự do dư $df = N - p = 0$)! Tương ứng ở giao diện `tab4_ivivc_levels.py`, dòng trạng thái sẽ ghi `N-p = 0 bậc tự do dư` và cảnh báo *Chưa đủ dữ liệu đánh giá sai số hồi quy*.\n"
            "- Ở **Level A**, số điểm gộp lớn hơn (ví dụ 3 công thức × 10 mốc thời gian = 30 điểm), nhưng các điểm trên cùng một công thức có tương quan chuỗi (autocorrelation). Do đó tiêu chuẩn thẩm định thực sự không nằm ở $R^2$ tại Phân hệ 4 mà nằm ở **sai số dự đoán `%PE` tại Phân hệ 5**."
        ),
        "equations": r"$$\text{Bậc tự do dư: } df = N - p \quad ; \quad \text{AICc} = N\ln(\text{SSE}/N) + 2p + \frac{2p(p+1)}{N - p - 1}$$",
        "diagram_type": "nonlinear",
        "practical_example": "Quan sát thẻ thông báo dưới Bảng Mức C Đơn điểm trong `tab4_ivivc_levels.py`: với 3 công thức, mô hình Tuyến tính ($p=2$) còn $df = 1$, trong khi Đa thức bậc 2 ($p=3$) có $df = 0$ (vô nghĩa về mặt thống kê suy diễn).",
        "key_takeaways": [
            "Không bao giờ chọn mô hình 3 tham số ở Level B/C chỉ vì R² = 1.000 khi chỉ có 3 công thức.",
            "R² cao tại Phân hệ 4 là điều kiện cần, %PE tại Phân hệ 5 mới là điều kiện đủ.",
        ],
        "quiz": {
            "question": "Vì sao hệ số xác định R² rất cao (ví dụ R² > 0.98) khi khớp đa thức phức tạp tại Phân hệ 4 vẫn chưa đủ để kết luận mô hình IVIVC hợp lệ, mà bắt buộc phải kiểm định qua sai số dự đoán nồng độ máu %PE (C_max và AUC) tại Phân hệ 5?",
            "options": [
                "A. Vì R² cao ở Phân hệ 4 chỉ phản ánh độ khớp trong không gian % hấp thu trên tập huấn luyện (dễ bị quá khớp nếu dùng đa thức nhiều tham số), chưa chứng minh khả năng tái tạo đúng C_max và AUC khi tích chập sang nồng độ huyết tương",
                "B. Vì R² không tính được cho đường cong hồi quy tuyến tính",
                "C. Vì Phân hệ 5 dùng để tính lại hệ số tương quan thứ bậc Spearman",
                "D. Vì cơ quan quản lý yêu cầu R² phải nhỏ hơn 0.50 mới đạt Biowaiver",
            ],
            "answer_idx": 0,
            "explanation": "Theo hướng dẫn FDA (1997), R² tại Phân hệ 4 chỉ là điều kiện cần để đánh giá xu hướng tương quan %F_abs vs %F_diss. Nếu dùng mô hình phức tạp (như đa thức bậc cao trên ít công thức), đường cong có thể khớp đẹp trên mẫu huấn luyện (overfitting) nhưng gây sai lệch tốc độ nhập R_in(t) và đẩy %PE của C_max, AUC vượt ngưỡng 10–15% khi tích chập tại Phân hệ 5.",
        },
        "references_and_next": "Dunne et al. (1997). Tiếp theo → Bài A2: BCS & Lan truyền Miền Hiệu chuẩn.",
    },
    {
        "id": "SL4_A2",
        "level": "3. Nâng cao (Advanced)",
        "title": "Bài A2: BCS, Cửa sổ Hấp thu và Phạm vi Hiệu chuẩn (`calibration_range`) sang Phân hệ 5–7",
        "objectives": [
            "Phân tích được tác động của phân loại BCS (I, II) và hiệu ứng cửa sổ hấp thu đường tiêu hóa lên tính khả thi và độ tuyến tính của mô hình IVIVC Level A.",
            "Xác định được dấu hiệu cửa sổ hấp thu hẹp hoặc phân hủy ở đại tràng thông qua sự suy giảm sinh khả dụng tương đối (AUC) của công thức giải phóng chậm.",
            "Đánh giá được phạm vi hiệu chuẩn (`calibration_range`) từ bộ công thức huấn luyện ở Phân hệ 4 nhằm bảo đảm điều kiện nội suy an toàn cho Safe Space (Phân hệ 6) và VBE (Phân hệ 7).",
        ],
        "prerequisites": ["Bài A1."],
        "theory": (
            "Không phải hoạt chất nào cũng thiết lập được IVIVC tuyến tính:\n"
            "- **BCS I (ER) & BCS II:** Giải phóng thuốc khỏi dạng bào chế hoặc độ tan trong lòng ruột là bước giới hạn tốc độ (rate-limiting step) → kỳ vọng Level A cao.\n"
            "- **Hiệu ứng Cửa sổ Hấp thu (Absorption Window):** Nếu thuốc chỉ hấp thu tại ruột non (khoảng 3–5 h đầu) và không thấm ở đại tràng, công thức giải phóng quá chậm (> 8–12 h) sẽ bị tụt sinh khả dụng tương đối khiến công thức Slow rơi xuống thấp trên đường Level A và tách khỏi công thức Fast — đây là giới hạn sinh lý không thể sửa bằng thuật toán hồi quy.\n"
            "- **Lan truyền `calibration_range`:** Mọi biên hòa tan ở Phân hệ 6 và phân bố mô phỏng Monte Carlo ở Phân hệ 7 chỉ giữ được hiệu lực chứng cứ khi nằm trong miền `[F_min, F_max]` của các công thức đã đưa vào huấn luyện ở Phân hệ 4."
        ),
        "equations": r"$$\text{Điều kiện nội suy an toàn: } F_{diss,\min}^{\text{cal}} \le F_{diss,\text{new}}(t) \le F_{diss,\max}^{\text{cal}} \quad \text{và} \quad F_{rel,\text{Slow}} \approx F_{rel,\text{Fast}}$$",
        "diagram_type": "bcs",
        "practical_example": "Nếu Phân hệ 4 chỉ đưa vào 2 công thức rất gần nhau (ví dụ hòa tan 75% và 85% tại 6h), dải hiệu chuẩn hẹp sẽ làm sai số ngoại suy tăng vọt khi Phân hệ 6 mở rộng biên Target ± 10% hoặc Phân hệ 7 lấy mẫu biến thiên ngẫu nhiên.",
        "key_takeaways": [
            "Đảm bảo bộ công thức huấn luyện phủ rộng toàn bộ vùng thiết kế dự kiến (Slow – Medium – Fast).",
            "Kiểm tra sự ổn định của sinh khả dụng tương đối giữa Slow và Fast để phát hiện cửa sổ hấp thu.",
        ],
        "quiz": {
            "question": "Hiện tượng nào xảy ra nếu công thức giải phóng Chậm (Slow, 16h) bị rơi mất một nửa sinh khả dụng AUC so với công thức Nhanh (Fast, 4h)?",
            "options": [
                "A. Thuốc có thể có cửa sổ hấp thu hẹp tại ruột non trên; IVIVC đơn giản có nguy cơ không dự đoán đúng công thức chậm",
                "B. Cần chuyển sang Level D để xin Biowaiver",
                "C. Phép giải chập Phân hệ 2 đã bị đảo ngược thời gian",
                "D. Thiết bị hòa tan quay quá nhanh",
            ],
            "answer_idx": 0,
            "explanation": "Giảm mạnh AUC ở công thức giải phóng kéo dài là dấu hiệu kinh điển của cửa sổ hấp thu vùng ruột trên hoặc phân hủy thuốc ở đại tràng, vi phạm tính bất biến hấp thu theo thời gian.",
        },
        "references_and_next": "Amidon et al. (1995); FDA (1997). Tiếp tục sang Phân hệ 5 (Thẩm định IVIVC)!",
    },
]


# ==============================================================================
# 5. HỆ THỐNG 16 CÂU HỎI GỢI Ý & TỰ KIỂM TRA (4 NHÓM × 3 CẤP ĐỘ)
# ==============================================================================

TAB4_GUIDING_QUESTIONS: List[Dict[str, Any]] = [
    # 7.1 Câu hỏi hiểu khái niệm
    {
        "id": "GQ4_C1",
        "type": "7.1. Câu hỏi hiểu khái niệm",
        "level": "Cơ bản",
        "question": "Sự khác biệt bản chất nhất giữa Tương quan Level A và Level B là gì?",
        "hint": "Hãy xem xét chiều dữ liệu đầu vào (toàn bộ chuỗi thời gian vs 1 giá trị tóm tắt duy nhất).",
        "explanation": "Level A ghép nối từng điểm trên toàn bộ đường cong %F_abs(t) và %F_diss(t) nên tái tạo được đầy đủ hình dạng đường cong C(t); Level B chỉ đối chiếu 1 trị số thời gian trung bình (MAT vs MDT) nên nhiều đường cong C(t) khác nhau vẫn cho cùng kết quả Level B.",
    },
    {
        "id": "GQ4_C2",
        "type": "7.1. Câu hỏi hiểu khái niệm",
        "level": "Cơ bản",
        "question": "Trong Phân hệ 4, biến `MAT_vivo` được tính từ hai phân hệ nào và biểu thị ý nghĩa gì?",
        "hint": "Nhớ lại công thức cộng mô-men giữa Phân hệ 2 (MRT_oral) và Phân hệ 1 (MRT_IV).",
        "explanation": "MAT_vivo = MRT_oral (từ NCA Phân hệ 2) − MRT_IV (từ UIR Phân hệ 1). Nó đại diện cho thời gian trung bình để thuốc giải phóng khỏi viên và thấm qua niêm mạc tiêu hóa vào vòng tuần hoàn chung.",
    },
    {
        "id": "GQ4_C3",
        "type": "7.1. Câu hỏi hiểu khái niệm",
        "level": "Cơ bản",
        "question": "Ý nghĩa của `Đường đồng nhất 1:1 (Y = X)` trên Subplot 2 của Level A là gì? Mô hình IVIVC có bắt buộc phải nằm trùng khít đường 1:1 mới hợp lệ không?",
        "hint": "Nghĩ đến trường hợp %F_abs đã chuẩn hóa 0–100% hoặc độ dốc hồi quy khác 1.",
        "explanation": "Đường Y = X biểu thị trường hợp lý tưởng %F_abs = %F_diss ở mọi mức sau đồng bộ thời gian (lưu ý %F_abs đã chuẩn hóa về 0–100%, nên có thể trùng đường 1:1 ngay cả khi sinh khả dụng tuyệt đối F_tb < 100%). Theo FDA, đường Level A KHÔNG bắt buộc trùng khít 1:1 (có thể có độ dốc và tung độ gốc khác 0/1 hay dạng phi tuyến ổn định), miễn là MỌI công thức cùng tuân theo một phương trình duy nhất và đạt chuẩn %PE ở Phân hệ 5.",
    },
    {
        "id": "GQ4_C4",
        "type": "7.1. Câu hỏi hiểu khái niệm",
        "level": "Trung cấp",
        "question": "Vì sao Đồ thị Levy lấy cặp thời gian theo các phân vị phần trăm (10%, 20%,..., 90%) mà không so sánh thẳng trục thời gian?",
        "hint": "Ở cùng mốc t = 2 giờ, % hòa tan và % hấp thu thường khác nhau.",
        "explanation": "Bằng cách cố định cùng một 'tiến độ công việc' (ví dụ cùng đạt 50% giải phóng/hấp thu), Levy Plot đo trực tiếp sự co giãn thời gian giữa thiết bị in vitro và sinh lý cơ thể để xây dựng hàm ánh xạ t_vivo = f(t_vitro).",
    },
    # 7.2 Câu hỏi hiểu phương pháp
    {
        "id": "GQ4_M1",
        "type": "7.2. Câu hỏi hiểu phương pháp",
        "level": "Cơ bản",
        "question": "Tại sao hướng dẫn FDA khuyến nghị sử dụng tối thiểu 3 công thức có tốc độ giải phóng khác nhau (Chậm, Trung bình, Nhanh) để xây dựng IVIVC?",
        "hint": "Điều gì xảy ra nếu chỉ dùng 2 công thức có tốc độ giống hệt nhau?",
        "explanation": "Cần ≥ 3 công thức phân tách rõ tốc độ giải phóng để chứng minh tính tổng quát của phương trình trên dải động học rộng, tránh tình trạng nối thẳng 2 điểm tầm thường và giúp kiểm tra tính bất biến theo công thức của Đồ thị Levy.",
    },
    {
        "id": "GQ4_M2",
        "type": "7.2. Câu hỏi hiểu phương pháp",
        "level": "Trung cấp",
        "question": "Khi nào nên ưu tiên chọn mô hình Level A phi tuyến (Michaelis–Menten hoặc Sigmoid Hill) thay cho Tuyến tính?",
        "hint": "Kiểm tra Subplot 3 (Residuals), bảng AICc và cơ chế sinh lý hấp thu.",
        "explanation": "Chỉ cân nhắc chuyển sang mô hình phi tuyến khi: (1) Đồ thị phần dư của hàm Tuyến tính có dạng uốn cong hệ thống rõ rệt trên cả 3 công thức, (2) AICc giảm đáng kể, và (3) có lý giải sinh dược học hợp lý như bão hòa chất mang hoặc trễ khởi phát. Sau đó vẫn phải kiểm chứng %PE ở Phân hệ 5.",
    },
    {
        "id": "GQ4_M3",
        "type": "7.2. Câu hỏi hiểu phương pháp",
        "level": "Trung cấp",
        "question": "Nếu thay đổi nguồn dữ liệu giải chập đầu vào từ Wagner-Nelson (1 ngăn) sang Loo-Riegelman (2 ngăn) cho một dược chất có pha phân bố mô rõ rệt, đường cong tương quan Level A sẽ thay đổi như thế nào?",
        "hint": "Wagner-Nelson bỏ qua thành phần phân bố mô ngoại vi Xp(t).",
        "explanation": "Với thuốc 2 ngăn, Wagner-Nelson 1 ngăn thường đánh giá quá cao %F_abs ở pha đầu (do gộp tốc độ phân bố sang ngăn ngoại vi vào tốc độ hấp thu), khiến đường Level A bị vồng lên ở đầu; dùng Loo-Riegelman hoặc Volterra–Tikhonov sẽ khắc phục độ cong giả này.",
    },
    {
        "id": "GQ4_M4",
        "type": "7.2. Câu hỏi hiểu phương pháp",
        "level": "Trung cấp",
        "question": "Vì sao khi nhấn 'Tính toán & Khóa IVIVC' với phương trình Level A hoặc mô hình Levy mới tại Phân hệ 4, hệ thống lại yêu cầu cập nhật lại kết quả thẩm định ở Phân hệ 5 và dự đoán ở Phân hệ 6, nhưng việc chỉ chuyển tab xem lại mà không đổi cấu hình thì vẫn giữ nguyên mọi kết quả đã tính?",
        "hint": "Liên hệ tới tính nhất quán dữ liệu giữa các phân hệ trong chuỗi IVIVC.",
        "explanation": "Phân hệ 5 và 6 dùng trực tiếp phương trình IVIVC vừa khóa tại Phân hệ 4. Nếu giữ kết quả thẩm định %PE hay dự đoán PK cũ sau khi đã đổi phương trình Level A ở Tab 4 sẽ tạo ra trạng thái sai lệch giữa mô hình và kết quả thẩm định. Tuy nhiên, việc chỉ chuyển tab xem lại mà KHÔNG đổi cấu hình Tab 4 sẽ bảo toàn nguyên vẹn mọi trạng thái đã fit.",
    },
    # 7.3 Câu hỏi diễn giải kết quả
    {
        "id": "GQ4_R1",
        "type": "7.3. Câu hỏi diễn giải kết quả",
        "level": "Cơ bản",
        "question": "Chỉ số $R^2 = 0.99$ ở Tương quan Level A tại Phân hệ 4 đã đủ để khẳng định mô hình dùng được cho Biowaiver hay chưa?",
        "hint": "R² đo độ khớp %F_abs, chưa đo sai số C_max và AUC trên đường cong nồng độ máu.",
        "explanation": "Chưa đủ. R² cao chỉ phản ánh tương quan ở tầng phân suất hấp thu; muốn khẳng định năng lực dự đoán sinh học và giá trị pháp quy bắt buộc phải chuyển sang Phân hệ 5 để thẩm định %PE (≤ 10% trung bình, ≤ 15% từng công thức) cho C_max và AUC.",
    },
    {
        "id": "GQ4_R2",
        "type": "7.3. Câu hỏi diễn giải kết quả",
        "level": "Trung cấp",
        "question": "Trong Bảng Mức B, nếu thấy `MAT_vivo` có giá trị âm (ví dụ -0.4 h), bạn nên kiểm tra lỗi ở đâu trước tiên?",
        "hint": "Công thức MAT_vivo = MRT_oral - MRT_iv.",
        "explanation": "MAT_vivo âm là phi vật lý, thường xuất phát từ (1) ước lượng %AUC_extrap quá lớn hoặc sai pha thải trừ cuối khi tính MRT_oral ở Phân hệ 2, (2) khóa nhầm MRT_IV ở Phân hệ 1 từ đường dùng/số ngăn không khớp, hoặc (3) thiếu thời gian trễ / thời điểm lấy mẫu ban đầu ở đường uống.",
    },
    {
        "id": "GQ4_R3",
        "type": "7.3. Câu hỏi diễn giải kết quả",
        "level": "Trung cấp",
        "question": "Trên biểu đồ tương quan Level D (xếp hạng thứ bậc theo tốc độ giải phóng Chậm – Trung bình – Nhanh), dù thứ tự xếp hạng in vitro và in vivo trùng khớp hoàn toàn 100%, kết luận nào bị CẤM rút ra về mặt dược động học và pháp quy?",
        "hint": "Nhớ lại bản chất định tính của xếp hạng thứ bậc.",
        "explanation": "Tuyệt đối không được kết luận mô hình dự đoán được độ lớn định lượng của Cmax, AUC hay đủ điều kiện xin miễn thử tương đương sinh học (Biowaiver). Level D chỉ phản ánh tương quan thứ bậc định tính ('nhanh hơn / chậm hơn'), không xây dựng được phương trình dự đoán đường cong nồng độ máu.",
    },
    {
        "id": "GQ4_R4",
        "type": "7.3. Câu hỏi diễn giải kết quả",
        "level": "Nâng cao",
        "question": "Làm thế nào diễn giải một kết quả Multiple Level C có R² = 0.98 cho `Cmax` tại 2h và 6h, nhưng R² chỉ đạt 0.35 cho `AUC_0-inf`?",
        "hint": "Tất cả các công thức đều phóng thích hoàn toàn vào cuối ngày dù tốc độ nhanh chậm khác nhau.",
        "explanation": "Điều này rất phổ biến và hoàn toàn hợp lý ở các thuốc tan tốt/hấp thu rộng: tổng lượng thuốc vào tuần hoàn (AUC) gần như không đổi giữa các công thức (chỉ dao động ngẫu nhiên nên R² thấp), trong khi tốc độ hấp thu quyết định đỉnh Cmax nên Cmax tương quan cực chặt với tốc độ hòa tan ở pha đầu và giữa.",
    },
    # 7.4 Câu hỏi nâng cao
    {
        "id": "GQ4_A1",
        "type": "7.4. Câu hỏi nâng cao",
        "level": "Nâng cao",
        "question": "Điều gì xảy ra nếu dữ liệu in vitro và in vivo đều đúng, nhưng các công thức Slow, Med, Fast trên Đồ thị Levy Plot tạo thành 3 đường rời rạc không hội tụ?",
        "hint": "Kiểm tra điều kiện công thức độc lập (formulation-independent time scaling).",
        "explanation": "Điều này chỉ ra tỷ lệ tốc độ giữa trong ống nghiệm và trong cơ thể phụ thuộc vào chính công thức bào chế (ví dụ môi trường hòa tan hiện tại nhạy quá mức với tá dược thân nước ở lô Slow nhưng không tương ứng trong ruột, hoặc thuốc có cửa sổ hấp thu). Giải pháp gốc là cải tiến phương pháp thử hòa tan (đổi pH, surfactant, tốc độ khuấy) ở Phân hệ 3 chứ không cố gò ép phương trình bậc cao ở Phân hệ 4.",
    },
    {
        "id": "GQ4_A2",
        "type": "7.4. Câu hỏi nâng cao",
        "level": "Nâng cao",
        "question": "Nếu dùng Đa thức Bậc 3 để tăng R² Level A từ 0.96 lên 0.99 trên 3 công thức, rủi ro lớn nhất đối với Phân hệ 5 (External) và Phân hệ 6 (Safe Space) là gì?",
        "hint": "Nhớ tới hiện tượng dao động Runge ở hai biên của đa thức bậc cao.",
        "explanation": "Đa thức bậc 3 (4 tham số) có thể bám nhiễu địa phương trong tập huấn luyện nhưng dễ uốn ngược chiều (phi đơn điệu hoặc vọt quá mạnh) ở hai biên gần 0% và 100%, làm sai số %PE của công thức ngoại bộ tăng vọt và làm méo đường biên Safe Space ở Tab 6.",
    },
    {
        "id": "GQ4_A3",
        "type": "7.4. Câu hỏi nâng cao",
        "level": "Nâng cao",
        "question": "Vì sao tiêu chuẩn đánh giá `R²` trong IVIVC vẫn bị chi phối bởi sai số lan truyền từ bước tiền xử lý Phân hệ 1–3?",
        "hint": "Phép khớp IVIVC ở Tab 4 dùng %F_abs và %F_diss ước lượng chứ không đo trực tiếp.",
        "explanation": "Cả trục X (%F_diss khớp Weibull/Hill ở Tab 3) lẫn trục Y (%F_abs giải chập qua UIR từ Tab 1–2) đều là kết quả mô hình hóa. Nếu UIR ở Tab 1 chọn sai số ngăn hoặc điều chuẩn Tikhonov ở Tab 2 quá mịn (over-smoothing), sai lệch này lan truyền trực tiếp làm nghiêng độ dốc Levy và Level A.",
    },
    {
        "id": "GQ4_A4",
        "type": "7.4. Câu hỏi nâng cao",
        "level": "Nâng cao",
        "question": "Khi trong nghiên cứu phát triển có 4 công thức giải phóng khác nhau (ví dụ Slow, Medium, Fast và một công thức Test độc lập), chiến lược phân chia công thức nào đúng chuẩn FDA để vừa xây dựng IVIVC tại Phân hệ 4 vừa thẩm định ngoại bộ tại Phân hệ 5?",
        "hint": "Phân chia tập huấn luyện (Internal Calibration) và tập kiểm chứng độc lập (External Validation).",
        "explanation": "Nên chọn 3 công thức phủ rộng phổ tốc độ giải phóng (Slow, Medium, Fast) vào tập hiệu chuẩn (Calibration) để dựng mô hình IVIVC tại Phân hệ 4 và chạy Thẩm định Nội bộ ở Mục 5.1; giữ lại công thức thứ 4 hoàn toàn độc lập ngoài tập huấn luyện để kiểm chứng Thẩm định Ngoại bộ tại Mục 5.2.",
    },
]


# ==============================================================================
# 6. HƯỚNG DẪN DIỄN GIẢI KẾT QUẢ & NHẬN DIỆN GIỚI HẠN (TAB4_RESULT_METRICS_GUIDE)
# ==============================================================================

TAB4_RESULT_METRICS_GUIDE: List[Dict[str, str]] = [
    {
        "metric": "Độ phù hợp Level A (R², R²_adj, AICc & Residuals)",
        "q1_meaning": "Đo tỷ lệ phương sai của %F_abs được giải thích bởi phương trình %F_diss sau đồng bộ thời gian; AICc cân bằng giữa độ khớp và số tham số.",
        "q2_good_bad": "Tốt khi R² ≥ 0.95 (nhất là ≥ 0.98), R²_adj gần R², phần dư ngẫu nhiên quanh 0 không có hình vòng cung.",
        "q3_conclusion": "Có thể tin tưởng khóa mô hình này chuyển sang Phân hệ 5 để thẩm định %PE trên đường cong nồng độ huyết tương.",
        "q4_NOT_conclude": "Không được dùng riêng R² cao ở Tab 4 để kết luận đạt tiêu chuẩn Biowaiver trước khi chạy xong Phân hệ 5.",
        "q5_influence_factors": "Nguồn giải chập Tab 2, độ khớp hòa tan Tab 3, tùy chọn Levy scaling, sự chênh lệch sinh khả dụng giữa các công thức.",
        "q6_cross_check": "Đối chiếu bảng xếp hạng 7 mô hình và kiểm tra độ ổn định ở Phân hệ 5 Mục 5.1/5.2.",
    },
    {
        "metric": "Hệ số Đồ thị Levy (a, b, R²_levy)",
        "q1_meaning": "Xác định độ lệch gốc (a, giờ) và tỷ lệ co giãn thời gian (b = dt_vivo / dt_vitro) giữa cơ thể và thiết bị thử hòa tan.",
        "q2_good_bad": "R²_levy ≥ 0.90 và b > 0 ổn định, các công thức xếp chụm thành một xu hướng đơn điệu chung.",
        "q3_conclusion": "Có sự đồng bộ tỷ lệ nhất quán giữa môi trường thử nghiệm và quá trình giải phóng in vivo (độc lập công thức).",
        "q4_NOT_conclude": "Nếu các công thức tách rời nhau trên Levy Plot, không được ép chạy hàm Levy bậc 2 để tăng R² giả tạo.",
        "q5_influence_factors": "Cửa sổ hấp thu, thời gian trễ dạ dày ruột, tốc độ khuấy và pH môi trường hòa tan Tab 3.",
        "q6_cross_check": "Bật/tắt thử `ui_tab4_use_levy` xem cải thiện phần dư Level A và %PE ở Tab 5 như thế nào.",
    },
    {
        "metric": "Cặp Mô-men Mức B (MDT_vitro, MRT_oral, MAT_vivo)",
        "q1_meaning": "Thời gian trung bình tương ứng cho hòa tan (MDT), lưu giữ toàn cơ thể (MRT) và hấp thu thuần túy (MAT = MRT_oral - MRT_iv).",
        "q2_good_bad": "MAT_vivo > 0, tăng đơn điệu theo MDT_vitro với R² ≥ 0.90.",
        "q3_conclusion": "Xác nhận xu hướng kéo dài hấp thu theo thời gian hòa tan trung bình ở mức mô-men thống kê.",
        "q4_NOT_conclude": "Tuyệt đối không dùng Level B để suy diễn hình dạng đường cong C(t) hoặc thay thế thử nghiệm BE.",
        "q5_influence_factors": "Sai số ngoại suy AUMC_0-∞ ở Tab 2 và độ chính xác của MRT_iv ở Tab 1.",
        "q6_cross_check": "Đối chiếu tỷ lệ %AUC_extrap trong Phân hệ 2 (phải ≤ 20%) cho từng công thức.",
    },
    {
        "metric": "Tương quan Mức C Đơn điểm & Đa điểm (Multiple Level C)",
        "q1_meaning": "Kiểm tra độ nhạy của thông số PK thực tế (Cmax, AUC) đối với % hòa tan tại từng thời điểm đơn lẻ hoặc ≥ 3 mốc thời điểm.",
        "q2_good_bad": "Multiple Level C tốt khi ≥ 3 mốc (đầu–giữa–cuối) đều cho tương quan chặt và nhất quán cho Cmax.",
        "q3_conclusion": "Hỗ trợ chọn thời điểm lấy mẫu QC nhạy nhất (discriminating timepoint) và đặt khoảng tiêu chuẩn hòa tan nếu thiếu Level A.",
        "q4_NOT_conclude": "Tránh kết luận dựa trên mô hình 3 tham số (Đa thức Bậc 2) khi chỉ có 3 công thức (df = 0).",
        "q5_influence_factors": "Việc chọn mốc thời gian có nằm ở vùng công thức đang phân tách hay đã bão hòa 100%.",
        "q6_cross_check": "Xem `N - p bậc tự do dư` được hiển thị ngay dưới kết quả Single Level C.",
    },
    {
        "metric": "Tương quan Thứ bậc Level D (Spearman ρ_s, Kendall τ_k)",
        "q1_meaning": "Đo sự trùng khớp thứ tự xếp hạng tốc độ giải phóng giữa ống nghiệm (%F_diss tại 4h) và Cmax in vivo.",
        "q2_good_bad": "Đạt kỳ vọng định tính khi ρ_s = +1.0 và τ_k = +1.0 (không đảo hạng giữa các công thức).",
        "q3_conclusion": "Xác nhận phương pháp thử hòa tan phân biệt đúng chiều nhanh–chậm của sinh khả dụng tốc độ.",
        "q4_NOT_conclude": "Không có bất kỳ giá trị định lượng, dự đoán PK hoặc pháp quy nào.",
        "q5_influence_factors": "Số lượng công thức ít (N=3 làm p-value khó < 0.05) hoặc nhầm nhãn Slow/Fast khi nhập liệu.",
        "q6_cross_check": "Kiểm tra biểu đồ cột–đường đối chiếu trong Sub-tab 4 và rà lại bảng nhập liệu Tab 2–3.",
    },
]


# ==============================================================================
# 7. TÀI LIỆU THAM KHẢO KHOA HỌC & QUY ĐỊNH PHÁP QUY (TAB4_REFERENCES_LIST)
# ==============================================================================

TAB4_REFERENCES_LIST: List[Dict[str, str]] = [
    {
        "code": "FDA 1997 (IVIVC)",
        "citation": "US FDA (1997). Guidance for Industry: Extended Release Oral Dosage Forms: Development, Evaluation, and Application of In Vitro/In Vivo Correlations.",
        "relevance": "Tài liệu chuẩn mực gốc định nghĩa 4 cấp độ IVIVC (Level A, B, C, Multiple Level C, D), yêu cầu ≥ 3 công thức, Time Scaling và điều kiện Biowaiver.",
    },
    {
        "code": "FDA SUPAC-MR 1997",
        "citation": "US FDA (1997). Guidance for Industry: SUPAC-MR: Modified Release Solid Oral Dosage Forms — Scale-Up and Postapproval Changes.",
        "relevance": "Quy định phạm vi sử dụng IVIVC Level A và tiêu chuẩn hòa tan để miễn thử BE sau thay đổi quy mô/thành phần.",
    },
    {
        "code": "EMA 2014 (MR PK)",
        "citation": "EMA (2014). Guideline on the Pharmacokinetic and Clinical Evaluation of Modified Release Dosage Forms (EMA/CPMP/EWP/280/96 Corr1).",
        "relevance": "Hướng dẫn Châu Âu về thiết lập, đánh giá tương quan IVIVC, tiêu chuẩn chấp nhận và ý nghĩa lâm sàng.",
    },
    {
        "code": "ICH M13A",
        "citation": "ICH (2024). M13A: Bioequivalence for Immediate-Release Solid Oral Dosage Forms (bối cảnh hài hòa tiêu chuẩn hòa tan & BE).",
        "relevance": "Tham chiếu nền tảng hòa tan – sinh khả dụng và quy chuẩn hài hòa quốc tế liên thông từ Phân hệ 3 sang Phân hệ 7.",
    },
    {
        "code": "Levy 1961",
        "citation": "Levy G. (1961). Comparison of dissolution and absorption rates of different commercial aspirin tablets. J. Pharm. Sci., 50(5), 388–392.",
        "relevance": "Cơ sở kinh điển của Đồ thị Levy (t_vivo vs t_vitro tại các phân vị phần trăm tương ứng).",
    },
    {
        "code": "Polli et al. 1996",
        "citation": "Polli J.E., Crison J.R., Amidon G.L. (1996). Novel approach to the analysis of in vitro–in vivo relationships. J. Pharm. Sci., 85(7), 753–760.",
        "relevance": "Nền tảng khoa học cho 6 mô hình IVIVC Level A phi tuyến (Michaelis–Menten, Sigmoid Hill, Tiệm cận Mũ...) trong core/ivivc.py.",
    },
    {
        "code": "Dunne et al. 1997",
        "citation": "Dunne A., O'Hara T., Devane J. (1997). Level A in vitro–in vivo correlation: nonlinear models and statistical methodology. J. Pharm. Sci., 86(11), 1245–1249.",
        "relevance": "Phương pháp thống kê đánh giá, lựa chọn mô hình IVIVC phi tuyến và so sánh độ phù hợp AIC/AICc.",
    },
    {
        "code": "Yamaoka et al. 1978",
        "citation": "Yamaoka K., Nakagawa T., Uno T. (1978). Statistical moments in pharmacokinetics. J. Pharmacokinet. Biopharm., 6(6), 547–558.",
        "relevance": "Cơ sở toán học của Lý thuyết Mô-men (MDT, MRT, MAT) dùng trong Tương quan Mức B.",
    },
    {
        "code": "Amidon et al. 1995",
        "citation": "Amidon G.L., Lennernäs H., Shah V.P., Crison J.R. (1995). A theoretical basis for a biopharmaceutic drug classification. Pharm. Res., 12(3), 413–420.",
        "relevance": "Cơ sở lý thuyết Hệ thống Phân loại Sinh dược học (BCS I–IV) dự báo khả năng thiết lập IVIVC.",
    },
]


# ==============================================================================
# 8. HÀM RENDER NỘI DUNG TƯƠNG TÁC, QUIZ & TÌM KIẾM TẬP TRUNG
# ==============================================================================

def _render_tab4_quiz_block(sl_item: Dict[str, Any]) -> None:
    q = sl_item["quiz"]
    q_key = f"t4_sl_radio_{sl_item['id']}"
    a_key = f"t4_sl_chk_{sl_item['id']}"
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


def _render_tab4_guiding_question(q_item: Dict[str, Any], idx: int) -> None:
    with st.container(border=True):
        st.markdown(f"**[{q_item['level']}] {format_help_markdown(q_item['question'])}**")
        if st.checkbox("💡 Xem gợi ý & giải đáp", key=f"t4_gq_chk_{q_item['id']}_{idx}"):
            st.info(
                f"**Gợi ý tư duy:** {format_help_markdown(q_item['hint'])}\n\n"
                f"**Giải thích khoa học:** {format_help_markdown(q_item['explanation'])}"
            )


def get_tab4_full_search_corpus() -> str:
    """Trả về toàn bộ văn bản Phân hệ 4 để phục vụ bộ máy tìm kiếm toàn cục trong Help Pane."""
    chunks: List[str] = [
        "Phân hệ 4 IVIVC Level A Level B Level C Multiple Level C Level D Levy Plot",
        "Michaelis-Menten Sigmoid Hill Power Shifted Quadratic Cubic Exp Saturation",
        "MDT MRT MAT Spearman Kendall AICc R2_adj BCS Biowaiver SUPAC-MR calibration_range physical_absorption_fraction",
    ]
    for p in TAB4_INPUT_PARAMETERS_HELP.values():
        chunks.append(f"{p['name_vi']} {p['name_en']} {p['state_key']} {p['definition']} {p['scientific_meaning']}")
    for m in TAB4_SCIENTIFIC_METHODS:
        chunks.append(f"{m['title']} {m['overview']} {m['theory']} {m['equations']} {m['usage_guide']}")
    for g in TAB4_GLOSSARY_ENTRIES:
        chunks.append(f"{g['term_vi']} {g['term_en']} {g['abbr']} {g['category']} {g['definition']} {g['role_in_tab4']}")
    for sl in TAB4_SELF_LEARNING_TOPICS:
        chunks.append(f"{sl['title']} {sl['theory']} {' '.join(sl['key_takeaways'])}")
    for gq in TAB4_GUIDING_QUESTIONS:
        chunks.append(f"{gq['question']} {gq['explanation']}")
    return "\n".join(chunks)


def render_tab4_live_diagnostics_banner() -> None:
    """Hiển thị tóm tắt chẩn đoán trực tiếp trạng thái Phân hệ 4 mà không reset state."""
    sel_forms = st.session_state.get("ivivc_selected_formulations", [])
    deconv_src = st.session_state.get("ivivc_deconv_source", "Chưa chọn")
    use_levy = bool(st.session_state.get("ivivc_use_levy_scaling", True))
    la_m = st.session_state.get("level_a_corr_model", "Chưa chọn")
    levy_m = st.session_state.get("levy_scaling_model", "Chưa chọn")
    resp_mode = str(st.session_state.get("ivivc_response_mode", "normalized_f_abs"))
    use_tc = bool(st.session_state.get("ivivc_use_tcutoff", False))
    locked = st.session_state.get("locked_ivivc_model")
    tc_val = float(
        locked.get("tcutoff_h", st.session_state.get("ivivc_tcutoff_h", 12.0))
        if isinstance(locked, dict)
        else st.session_state.get("ivivc_tcutoff_h", 12.0)
    )
    tc_active = bool(locked.get("use_tcutoff", use_tc)) if isinstance(locked, dict) else use_tc
    mode_lbl = (
        f"%F(t) (% Liều) + T_cutoff={tc_val:.2f}h"
        if (resp_mode == "dose_fraction_tcutoff" and tc_active)
        else ("%F(t) (% Liều)" if resp_mode == "dose_fraction_tcutoff" else "Chuẩn hóa %F_abs(t) (0–100%) + F_tb")
    )

    with st.container(border=True):
        st.markdown("📡 **Chẩn đoán Trực tiếp Phiên làm việc (Live Workspace Diagnostics — Phân hệ 4):**")
        st.markdown(
            f"- **Công thức huấn luyện:** `{', '.join(sel_forms) if sel_forms else 'Chưa có'}` ({len(sel_forms)} công thức) | "
            f"**Nguồn giải chập:** `{deconv_src}`\n"
            f"- **Đồng bộ Levy Plot:** `{'Bật (' + str(levy_m).split('(')[0].strip() + ')' if use_levy else 'Tắt'}` | "
            f"**Mô hình Level A:** `{str(la_m).split('(')[0].strip()}`\n"
            f"- **Biến đáp ứng In Vivo:** `{mode_lbl}`"
        )
        if isinstance(locked, dict):
            cal = locked.get("calibration_range", (0.0, 100.0))
            st.caption(
                f"✅ `locked_ivivc_model` đang khóa: $R^2 = {locked.get('level_a_R2', 0):.4f}$ | "
                f"Dải hiệu chuẩn hòa tan: $[{float(cal[0]):.1f}\\%, {float(cal[1]):.1f}\\%]$."
            )
        else:
            st.caption("ℹ️ Chưa có mô hình IVIVC được khóa — hãy cấu hình công thức ở Tab 4 và chạy `Tính toán & Khóa IVIVC`.")


def render_tab4_navigation_banner() -> None:
    """Thanh tóm tắt cấu trúc chuẩn 6 mục của Trung tâm Trợ giúp Phân hệ 4."""
    target_sec = st.session_state.get("tab4_help_sub_section", "")
    st.markdown(
        """
        <div style="background:#f8fafc; border:1px solid #cbd5e1; border-radius:10px; padding:10px 14px; margin-bottom:12px;">
            <div style="font-weight:700; color:#0f172a; font-size:0.9rem; margin-bottom:4px;">
                🧭 Hệ thống Trợ giúp & Học tập Khoa học theo Ngữ cảnh — Phân hệ 4 (IVIVC Mức A, B, C, D)
            </div>
            <div style="font-size:0.82rem; color:#334155; line-height:1.5;">
                <b>Mục 1:</b> Quy trình SOP &amp; 9 Tham số cấu hình &nbsp;|&nbsp;
                <b>Mục 2:</b> Cơ sở Lý thuyết 6 Phương pháp &amp; 6 Sơ đồ SVG &nbsp;|&nbsp;
                <b>Mục 3:</b> Phương trình Toán học &amp; Diễn giải Chỉ số &nbsp;|&nbsp;
                <b>Mục 4:</b> 28 Thuật ngữ VI–EN &nbsp;|&nbsp;
                <b>Mục 5:</b> 16 Câu hỏi Gợi ý &amp; 8 Bài Tự học &nbsp;|&nbsp;
                <b>Mục 6:</b> Tài liệu FDA/EMA &amp; Học thuật.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    if target_sec:
        st.caption(f"🎯 *Đang điều hướng tới:* `{target_sec}`")


def render_tab4_section_overview_and_sop() -> None:
    """Mục 1: Tổng quan chức năng, SOP 6 bước và toàn bộ 9 tham số đầu vào thực tế."""
    st.markdown(
        r"""
### 1.1. Mục tiêu Khoa học & Mối liên hệ Liên phân hệ
- **Nhiệm vụ cốt lõi:** Kết nối hồ sơ hấp thu *in vivo* ($\%F_{\text{abs}}(t)$ hoặc $\%F(t)$ theo liều từ **Phân hệ 2**) với hồ sơ hòa tan *in vitro* ($\%F_{\text{diss}}(t)$ từ **Phân hệ 3**) để thiết lập định lượng cả 4 cấp độ tương quan theo **FDA IVIVC Guidance (1997)** (Level A, B, C/Multiple C, D).
- **Đầu ra khóa sang hạ lưu:** Lưu `st.session_state['locked_ivivc_model']` gồm hàm Levy, phương trình Level A đã chọn, chế độ biến đáp ứng (`normalized_f_abs` hoặc `dose_fraction_tcutoff` + `T_cutoff`) và dải hiệu chuẩn $[F_{\text{min}}, F_{\text{max}}]$ chuyển tiếp sang **Phân hệ 5 (Thẩm định $\%PE$)**, **Phân hệ 6 (Dự đoán PK & Safe Space)** và **Phân hệ 7 (Virtual BE)**.

### 1.2. Quy trình Thao tác Chuẩn (SOP 6 Bước)
1. **Kiểm tra dữ liệu nguồn:** Xác nhận Phân hệ 1 (`UIR`), Phân hệ 2 (`deconv_stage`) và Phân hệ 3 (`locked_diss_models`) đã sẵn sàng cho ít nhất 3 công thức (Chậm – Trung bình – Nhanh).
2. **Chọn tập huấn luyện (`ui_tab4_sel_forms`):** Giữ lại 3 công thức phủ rộng phổ cho tập Calibration; nếu có công thức thứ 4, có thể tách khỏi danh sách để dùng làm công thức kiểm chứng ngoại bộ ở Phân hệ 5.
3. **Chọn nguồn giải chập & Chế độ biến đáp ứng (`ui_tab4_deconv_src` & `ui_tab4_response_mode`):** Ưu tiên `Volterra - Tikhonov` hoặc `Loo-Riegelman (Proost 1985)`. Nếu sinh khả dụng $F_i$ tương đương giữa các công thức, giữ mặc định chuẩn hóa `%F_abs(t) + F_tb`; nếu $F_i$ giảm dần theo tốc độ nhả (cảnh báo $\Delta F \ge 12\%$), chuyển sang **`%F(t) (% Liều) + Giới hạn hấp thu T_cutoff`**.
4. **Cấu hình đồng bộ thời gian Levy (`ui_tab4_use_levy` & `ui_tab4_levy_model`):** Bật đồng bộ thời gian khi tốc độ ống nghiệm lệch rõ rệt so với cơ thể; khởi đầu với hàm Levy Tuyến tính.
5. **Đối chiếu 7 mô hình Level A (`ui_tab4_la_corr_model`):** Quan sát Subplot 2, Subplot 3 (phần dư) và Bảng xếp hạng $AIC_c$; chọn mô hình đơn giản nhất có phần dư không lệch hệ thống.
6. **Khóa & Kiểm chứng các mức bổ trợ:** Xem thêm Level B ($MDT$–$MAT$), Level C (đơn/đa điểm QC), Level D (thứ bậc), nhấn **`🔄 Tính toán & Khóa IVIVC`** và chuyển sang **Phân hệ 5**.
"""
    )
    st.markdown("---")
    st.markdown("### 1.3. Từ điển 9 Tham số & Tùy chọn Cấu hình Đầu vào (Map Trực tiếp Mã nguồn)")
    for p in TAB4_INPUT_PARAMETERS_HELP.values():
        with st.expander(
            f"⚙️ {format_help_markdown(p['name_vi'])} ({format_help_markdown(p['name_en'])}) — Key: `{p['widget_key']}`",
            expanded=False,
        ):
            st.markdown(
                f"- **Session State:** `{p['state_key']}` | **Widget Key:** `{p['widget_key']}` | **Đơn vị/Miền:** {format_help_markdown(p['valid_range'])}\n"
                f"- **Định nghĩa:** {format_help_markdown(p['definition'])}\n"
                f"- **Ý nghĩa khoa học:** {format_help_markdown(p['scientific_meaning'])}\n"
                f"- **Vai trò trong mã nguồn:** {format_help_markdown(p['role_in_code'])}\n"
                f"- **Tác động khi thay đổi:** {format_help_markdown(p['impact_when_changed'])}\n"
                f"- **Lưu ý & Cảnh báo:** {format_help_markdown(p['conditions_and_warnings'])}"
            )


def render_tab4_section_theory_and_diagrams() -> None:
    """Mục 2: Cơ sở lý thuyết chi tiết 6 phương pháp (3.1–3.5) và 6 sơ đồ SVG."""
    diagram_map = {
        0: get_tab4_physical_boundary_correction_svg,
        1: get_tab4_nonlinear_level_a_svg,
        2: get_tab4_levy_time_scaling_svg,
        3: get_tab4_four_levels_comparison_svg,
        4: get_tab4_workflow_svg,
        5: get_tab4_bcs_ivivc_matrix_svg,
    }
    st.markdown("### 2.1. Sơ đồ Tổng thể Luồng Xử lý Phân hệ 4")
    st.markdown(get_tab4_workflow_svg(), unsafe_allow_html=True)
    st.caption("Luồng đồng bộ dữ liệu Phân hệ 2–3, xử lý Levy Plot, 4 cấp độ IVIVC và khóa mô hình sang Phân hệ 5–7.")
    st.markdown("---")
    for idx, m in enumerate(TAB4_SCIENTIFIC_METHODS):
        st.markdown(f"### {format_help_markdown(m['title'])}")
        st.markdown(format_help_markdown(m["overview"]))
        st.markdown("**Cơ sở lý thuyết & Giả định:**")
        st.markdown(format_help_markdown(m["theory"]))
        if idx in diagram_map and idx != 4:
            st.markdown(diagram_map[idx](), unsafe_allow_html=True)
        if idx == 0:
            st.markdown(get_tab4_levy_time_scaling_svg(), unsafe_allow_html=True)
        st.markdown("**Hướng dẫn sử dụng & Tình huống ví dụ:**")
        st.markdown(format_help_markdown(m["usage_guide"]))
        st.info(format_help_markdown(m["example"]))
        st.markdown("---")


def render_tab4_section_equations() -> None:
    """Mục 3: Toàn bộ phương trình toán học và cẩm nang diễn giải 5 nhóm kết quả."""
    st.markdown("### 3.1. Phương trình Toán học Triển khai Thực tế trong `core/ivivc.py`")
    for m in TAB4_SCIENTIFIC_METHODS:
        with st.container(border=True):
            st.markdown(f"**{format_help_markdown(m['title'])}**")
            st.markdown(format_help_markdown(m["equations"]))
    st.markdown("---")
    st.markdown("### 3.2. Cẩm nang Diễn giải 5 Nhóm Kết quả & Nhận diện Giới hạn")
    for item in TAB4_RESULT_METRICS_GUIDE:
        with st.expander(f"📊 {format_help_markdown(item['metric'])}", expanded=False):
            st.markdown(
                f"1. **Ý nghĩa khoa học:** {format_help_markdown(item['q1_meaning'])}\n"
                f"2. **Tiêu chuẩn Tốt / Xấu:** {format_help_markdown(item['q2_good_bad'])}\n"
                f"3. **Kết luận được phép rút ra:** {format_help_markdown(item['q3_conclusion'])}\n"
                f"4. **Kết luận KHÔNG được suy diễn:** {format_help_markdown(item['q4_NOT_conclude'])}\n"
                f"5. **Yếu tố ảnh hưởng mạnh nhất:** {format_help_markdown(item['q5_influence_factors'])}\n"
                f"6. **Kiểm tra chéo khuyến nghị:** {format_help_markdown(item['q6_cross_check'])}"
            )


def render_tab4_section_glossary() -> None:
    """Mục 4: Từ điển 28 thuật ngữ song ngữ Việt–Anh tìm kiếm & lọc nhóm."""
    col1, col2 = st.columns([1.3, 1.0])
    with col1:
        kw = st.text_input("🔎 Lọc nhanh thuật ngữ Phân hệ 4:", key="tab4_help_glossary_search", placeholder="VD: Levy, Hill, MDT, BCS, AICc...")
    with col2:
        cats = ["Tất cả"] + TAB4_GLOSSARY_CATEGORIES
        cur_cat = st.session_state.get("tab4_help_glossary_cat", "Tất cả")
        sel_cat = st.selectbox(
            "Nhóm chuyên môn:",
            cats,
            index=cats.index(cur_cat) if cur_cat in cats else 0,
            format_func=format_canvas_column_label,
            key="tab4_help_glossary_cat",
        )

    q = normalize_math_for_search(kw)
    filtered = [
        e for e in TAB4_GLOSSARY_ENTRIES
        if (sel_cat == "Tất cả" or e["category"] == sel_cat)
        and (not q or q in normalize_math_for_search(f"{e['term_vi']} {e['term_en']} {e['abbr']} {e['definition']} {e['role_in_tab4']}"))
    ]
    st.caption(f"Hiển thị **{len(filtered)} / {len(TAB4_GLOSSARY_ENTRIES)}** thuật ngữ chuyên ngành của Phân hệ 4.")
    for e in filtered:
        with st.expander(
            f"**{format_help_markdown(e['term_vi'])}** (*{format_help_markdown(e['term_en'])}*) — {format_help_markdown(e['abbr'])}",
            expanded=False,
        ):
            st.markdown(
                f"- **Nhóm:** {format_help_markdown(e['category'])} | **Công thức/Đơn vị:** {format_help_markdown(e['formula_unit'])}\n"
                f"- **Định nghĩa khoa học:** {format_help_markdown(e['definition'])}\n"
                f"- **Vai trò trong Phân hệ 4:** {format_help_markdown(e['role_in_tab4'])}\n"
                f"- **Ví dụ:** {format_help_markdown(e['example'])}\n"
                f"- **Liên kết:** {format_help_markdown(e['related_topics'])}"
            )


def render_tab4_section_questions_and_self_learning() -> None:
    """Mục 5: 8 Chủ đề Tự học 3 cấp độ (kèm Quiz) và 16 Câu hỏi Gợi ý 4 nhóm."""
    st.markdown("### 5.1. Lộ trình 8 Chủ đề Tự học Có Trình tự (Cơ bản → Trung cấp → Nâng cao)")
    lvl_opts = ["Tất cả", "1. Cơ bản (Basic)", "2. Trung cấp (Intermediate)", "3. Nâng cao (Advanced)"]
    cur_lvl = st.session_state.get("tab4_help_sl_level", "Tất cả")
    sel_lvl = st.selectbox("Lọc theo Cấp độ Tự học:", lvl_opts, index=lvl_opts.index(cur_lvl) if cur_lvl in lvl_opts else 0, key="tab4_help_sl_level")

    diag_renderers = {
        "levels": get_tab4_four_levels_comparison_svg,
        "boundary": get_tab4_physical_boundary_correction_svg,
        "workflow": get_tab4_workflow_svg,
        "levy": get_tab4_levy_time_scaling_svg,
        "nonlinear": get_tab4_nonlinear_level_a_svg,
        "bcs": get_tab4_bcs_ivivc_matrix_svg,
    }
    target_id = st.session_state.get("tab4_help_target_item", "")

    for sl in TAB4_SELF_LEARNING_TOPICS:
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
            _render_tab4_quiz_block(sl)
            st.caption(f"📚 **Tham khảo & Bước tiếp theo:** {format_help_markdown(sl['references_and_next'])}")

    st.markdown("---")
    st.markdown("### 5.2. Hệ thống 16 Câu hỏi Gợi ý Theo Tình huống Khoa học")
    type_opts = ["Tất cả", "7.1. Câu hỏi hiểu khái niệm", "7.2. Câu hỏi hiểu phương pháp", "7.3. Câu hỏi diễn giải kết quả", "7.4. Câu hỏi nâng cao"]
    cur_t = st.session_state.get("tab4_help_gq_type", "Tất cả")
    sel_t = st.selectbox("Lọc theo Nhóm Câu hỏi:", type_opts, index=type_opts.index(cur_t) if cur_t in type_opts else 0, key="tab4_help_gq_type")
    for idx, q_item in enumerate(TAB4_GUIDING_QUESTIONS):
        if sel_t == "Tất cả" or q_item["type"] == sel_t:
            _render_tab4_guiding_question(q_item, idx)


def render_tab4_section_references() -> None:
    """Mục 6: Tài liệu tham khảo khoa học và hướng dẫn quản lý FDA / EMA / ICH."""
    st.markdown("### 6. Tài liệu Tham khảo Học thuật & Pháp quy (Phân hệ 4)")
    for ref in TAB4_REFERENCES_LIST:
        with st.container(border=True):
            st.markdown(f"**[{ref['code']}]** {format_help_markdown(ref['citation'])}")
            st.caption(f"🎯 *Ứng dụng trong Phân hệ 4:* {format_help_markdown(ref['relevance'])}")


# ==============================================================================
# 9. CÁC COMPONENT TRỢ GIÚP THEO NGỮ CẢNH NHÚNG TRỰC TIẾP TRONG TABS/TAB4
# ==============================================================================

def render_tab4_contextual_quick_bar() -> None:
    """Thanh học tập theo ngữ cảnh thu gọn đặt tại đầu Phân hệ 4 (không ảnh hưởng state tính toán)."""
    with st.expander("🎓 Trợ giúp & Học tập theo Ngữ cảnh Phân hệ 4 (SOP, 4 Mức IVIVC, Levy Plot & Quiz)", expanded=False):
        qtabs = st.tabs(["🧭 Tóm tắt SOP", "📐 Công thức Level A & Levy", "🗺️ Sơ đồ 4 Cấp độ", "❓ Tự kiểm tra nhanh"])
        with qtabs[0]:
            st.markdown(
                """
- **Mục tiêu:** Thiết lập tương quan điểm–điểm **Level A** để khóa `locked_ivivc_model` sang **Phân hệ 5–7**, đồng thời kiểm tra **Level B, C, D**.
- **3 thao tác chính:** (1) Chọn ≥ 3 công thức, nguồn giải chập & chế độ `%F_abs` (chuẩn hóa) hoặc `%F(t) + T_cutoff` (khi $F$ giảm theo tốc độ nhả) → (2) Bật/tắt **Levy Scaling** và đối chiếu bảng 7 mô hình Level A → (3) Nhấn **`🔄 Tính toán & Khóa IVIVC`**.
"""
            )
            if st.button("📖 Mở Trung tâm Trợ giúp Phân hệ 4 (Đầy đủ 6 mục)", key="ctx_btn_tab4_open_help"):
                navigate_to_tab4_help("1. Hướng dẫn Thao tác (Operational Guide & Practical SOP)")
                st.rerun()
        with qtabs[1]:
            st.markdown(
                r"""
- **Levy Time-Scaling (tuyến tính):** $$t_{\text{vivo}} = a + b \cdot t_{\text{vitro}} \implies t_{\text{vitro}}^* = \frac{\min(t_{\text{vivo}}, T_{\text{cutoff}}) - a}{b}$$
- **Level A Tuyến tính & Bão hòa:** $$\%F_{\text{abs}} = \beta_0 + \beta_1 \%F_{\text{diss}} \quad ; \quad \%F_{\text{abs}} = \frac{V_{\text{max}}\%F_{\text{diss}}}{K_m + \%F_{\text{diss}}}$$
"""
            )
        with qtabs[2]:
            st.markdown(get_tab4_four_levels_comparison_svg(), unsafe_allow_html=True)
        with qtabs[3]:
            _render_tab4_guiding_question(TAB4_GUIDING_QUESTIONS[0], 101)


def render_tab4_config_contextual_popover() -> None:
    """Popover giải thích cấu hình công thức, nguồn giải chập, chế độ %F(t)/T_cutoff và Levy scaling."""
    with st.popover("ℹ️ Hướng dẫn Cấu hình IVIVC", use_container_width=False):
        st.markdown("#### ⚙️ Tham số Cấu hình Phân hệ 4")
        for k in (
            "ivivc_selected_formulations",
            "ivivc_deconv_source",
            "ivivc_use_levy_scaling",
            "ivivc_response_mode",
            "ivivc_tcutoff_h",
        ):
            p = TAB4_INPUT_PARAMETERS_HELP[k]
            st.markdown(f"**• {format_help_markdown(p['name_vi'])}:** {format_help_markdown(p['definition'])}")
            st.caption(f"⚠️ {format_help_markdown(p['conditions_and_warnings'])}")
        if st.button("📘 Học Bài I1: Levy Time-Scaling", key="ctx_btn_tab4_cfg_sl"):
            navigate_to_tab4_help("5. Câu hỏi Gợi ý & Chủ đề Tự học (Inquiry-Based Questions & Doctoral Self-Study Topics)", "SL4_I1")
            st.rerun()


def render_tab4_level_a_contextual_popover() -> None:
    """Popover hỗ trợ đọc Level A, 7 mô hình, Levy & Residuals tại Sub-tab 1."""
    with st.popover("🎓 Giải thích 7 Mô hình Level A & Đồ thị Levy", use_container_width=False):
        st.markdown("#### 🎯 Diễn giải Sub-tab 1 (Level A & Levy Plot)")
        st.markdown(get_tab4_levy_time_scaling_svg(), unsafe_allow_html=True)
        st.markdown(get_tab4_nonlinear_level_a_svg(), unsafe_allow_html=True)
        for item in TAB4_RESULT_METRICS_GUIDE[:2]:
            st.markdown(f"**🔹 {format_help_markdown(item['metric'])}:** {format_help_markdown(item['q2_good_bad'])}")
        _render_tab4_guiding_question(TAB4_GUIDING_QUESTIONS[5], 102)
        if st.button("📐 Xem Toàn bộ 7 Phương trình & BCS Matrix", key="ctx_btn_tab4_la_eq"):
            navigate_to_tab4_help("3. Phương trình Toán học & Giải thích Biến số (Mathematical Formulations & Parameter Nomenclature)")
            st.rerun()


def render_tab4_level_bcd_contextual_popover(level_label: str = "B/C/D") -> None:
    """Popover diễn giải ý nghĩa và giới hạn pháp quy cho Level B, C hoặc D."""
    with st.popover(f"ℹ️ Ý nghĩa & Giới hạn Mức {level_label}", use_container_width=False):
        st.markdown(f"#### 📊 Hướng dẫn Diễn giải Tương quan Mức {level_label}")
        idx_map = {"B": [2], "C": [3], "D": [4]}
        for i in idx_map.get(level_label, [2, 3, 4]):
            item = TAB4_RESULT_METRICS_GUIDE[i]
            st.markdown(f"**• {format_help_markdown(item['metric'])}**")
            st.markdown(
                f"  - *Kết luận được phép:* {format_help_markdown(item['q3_conclusion'])}\n"
                f"  - *Cấm suy diễn:* {format_help_markdown(item['q4_NOT_conclude'])}"
            )
        if st.button("📖 So sánh 4 Cấp độ IVIVC (Bài B1)", key=f"ctx_btn_tab4_{level_label}_sl"):
            navigate_to_tab4_help("5. Câu hỏi Gợi ý & Chủ đề Tự học (Inquiry-Based Questions & Doctoral Self-Study Topics)", "SL4_B1")
            st.rerun()
