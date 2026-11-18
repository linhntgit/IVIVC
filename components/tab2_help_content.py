# -*- coding: utf-8 -*-
r"""
Trung tâm Trợ giúp & Học tập Khoa học theo Ngữ cảnh – Phân hệ 2 (Context-Aware Scientific Help & Learning Center).
Nguồn dữ liệu tập trung duy nhất (Single Source of Truth) phục vụ đồng thời:
1. Hệ thống Trợ giúp Tập trung (Centralized Help Pane: Mục A -> H và 6 mục chuẩn).
2. Hệ thống Trợ giúp & Học tập theo Ngữ cảnh (Contextual Help & In-Flow Learning) ngay tại giao diện Phân hệ 2.

Nội dung được chuẩn hóa nghiêm ngặt theo mã nguồn thực tế của ứng dụng:
- tabs/tab2_oral_deconv.py
- core/deconvolution.py (wagner_nelson_deconvolution, modified_wagner_nelson_deconvolution,
  loo_riegelman_deconvolution, numerical_deconvolution, run_all_deconvolutions_for_formulation)
- core/metrics.py (compute_nca_parameters)
- core/pk_models.py (fit_oral_compartmental_model, eval_polyexp_oral_solution)
- data/sample_datasets.py (GROUND_TRUTH_IV_PARAMS, GROUND_TRUTH_IVIVC_LINK, FORMULATION_SPECS)
"""

from typing import Any, Dict, List, Optional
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
    get_lti_deconvolution_svg,
    get_tab2_deconv_comparison_svg,
    get_tab2_f_vs_fabs_svg,
    get_tab2_flip_flop_kinetics_svg,
    get_tab2_nca_trapezoidal_svg,
    get_tab2_tikhonov_lcurve_svg,
    get_tab2_workflow_svg,
)


def navigate_to_tab2_help(
    section_code: str = "1. Hướng dẫn Thao tác (Operational Guide & Practical SOP)",
    sub_item_id: Optional[str] = None,
) -> None:
    """
    Liên kết hai chiều từ chức năng phân tích trên Phân hệ 2 sang Hệ thống Trợ giúp Tập trung.
    Mở bảng trợ giúp bên phải (nếu đang tắt) và nhảy tới đúng chuyên mục A-H hoặc bài học/thuật ngữ.
    """
    st.session_state["show_help_pane"] = True
    st.session_state["_sync_help_toggle_pending"] = True
    st.session_state["_help_browse_chapter"] = "Phân hệ 2"
    st.session_state["tab2_help_sub_section"] = section_code
    st.session_state["tab2_help_target_item"] = sub_item_id or ""


# ==============================================================================
# 1. DỮ LIỆU MỤC A & B.2: 7 THAM SỐ & TÙY CHỌN CẤU HÌNH ĐẦU VÀO PHÂN HỆ 2
# ==============================================================================

TAB2_INPUT_PARAMETERS_HELP: Dict[str, Dict[str, str]] = {
    "oral_lloq": {
        "id": "param_oral_lloq",
        "name_vi": "Ngưỡng định lượng dưới LLOQ huyết tương",
        "name_en": "Lower Limit of Quantitation (Plasma LLOQ)",
        "state_key": "oral_lloq",
        "widget_key": "oral_lloq",
        "unit": "mg/L",
        "valid_range": "Số thực không âm ≥ 0.000000 mg/L (0.0 nghĩa là không cắt lọc theo ngưỡng LLOQ).",
        "definition": (
            "Nồng độ thuốc thấp nhất trong huyết tương mà phương pháp phân tích sinh học (HPLC / LC-MS/MS) "
            "còn định lượng được với độ chính xác và độ chụm đạt tiêu chuẩn thẩm định."
        ),
        "scientific_meaning": (
            "Trong compute_nca_parameters(), mọi mẫu dưới ngưỡng LLOQ (C < LLOQ hoặc C = 0) được xem là BLQ "
            "và gán bằng 0; toàn bộ chuỗi BLQ ở cuối đường cong sau thời điểm định lượng cuối cùng (t_last) bị cắt bỏ."
        ),
        "role_in_code": (
            "Truyền vào compute_nca_parameters(..., lloq=oral_lloq) ở core/metrics.py để lọc chuỗi (t_calc, c_calc) "
            "trước khi tính AUC, AUMC, lambda_z và truyền tiếp sang run_all_deconvolutions_for_formulation()."
        ),
        "impact_when_changed": (
            "Tăng LLOQ quá cao có thể cắt mất các điểm pha thải trừ cuối, làm giảm số điểm sau Tmax (k < 3 khiến không ước lượng được lambda_z), "
            "tăng %AUC_extrap vượt 20% và làm sai lệch mẫu số A_abs,∞ của phép giải chập."
        ),
        "conditions_and_warnings": (
            "Lưu ý pháp quy (FDA / EMA Bioanalytical Method Validation): Nhập đúng LLOQ từ báo cáo thẩm định phương pháp phân tích; "
            "nếu số liệu đã quy đổi sang mg/L thì LLOQ cũng phải quy đổi đồng bộ sang mg/L."
        ),
        "related_glossary": "LLOQ",
        "related_learning": "SL2_A2",
    },
    "oral_doses_dict": {
        "id": "param_oral_doses",
        "name_vi": "Liều dùng đường uống D_oral của từng công thức",
        "name_en": "Oral Formulation Dose (D_oral)",
        "state_key": "oral_doses_dict",
        "widget_key": "ui_tab2_dose_<f_name>",
        "unit": "mg",
        "valid_range": "Số thực dương ≥ 0.1 mg cho từng công thức trong df_oral_dict.",
        "definition": "Tổng khối lượng hoạt chất nguyên vẹn trong một đơn vị liều của mỗi công thức thử nghiệm đường uống.",
        "scientific_meaning": (
            "Dùng để chuẩn hóa diện tích dưới đường cong khi tính Sinh khả dụng tuyệt đối F = (AUC_oral · D_ref) / (AUC_IV · D_oral) "
            "và tính %F(t) = [A_abs(t) / D_oral] × 100%."
        ),
        "role_in_code": (
            "Truyền vào compute_nca_parameters(..., dose=d_oral) và run_all_deconvolutions_for_formulation(..., dose_oral=d_oral). "
            "Lưu ý: %F_abs(t) được chuẩn hóa theo A_abs,∞ nên không phụ thuộc tuyến tính vào D_oral, nhưng %F(t) và F phụ thuộc trực tiếp vào D_oral."
        ),
        "impact_when_changed": (
            "Nếu nhập sai D_oral (ví dụ sai lệch 2 lần), giá trị F và %F(t) sẽ bị sai lệch đúng theo tỷ lệ nghịch, "
            "dẫn đến sai hoàn toàn biên độ nồng độ dự đoán C_pred(t) khi tích chập ở Phân hệ 5, 6, 7."
        ),
        "conditions_and_warnings": (
            "Cảnh báo: Đảm bảo D_oral được nhập theo đơn vị mg đồng bộ với hệ đơn vị chuẩn nội bộ của Phân hệ 1."
        ),
        "related_glossary": "F",
        "related_learning": "SL2_B2",
    },
    "oral_comp_model": {
        "id": "param_oral_comp",
        "name_vi": "Cấu hình Khớp Mô hình Ngăn Đường uống (1–3 ngăn ± T_lag)",
        "name_en": "Oral Compartmental Model Selection (1-3 Comp & T_lag)",
        "state_key": "oral_comp_fit_stage",
        "widget_key": "ui_tab2_oral_ncomp / ui_tab2_oral_tlag",
        "unit": "1, 2 hoặc 3 ngăn; Bật/Tắt T_lag",
        "valid_range": "Số ngăn ∈ {1, 2, 3}; T_lag ∈ [0.0, 5.0] h (khi bật tùy chọn Có thời gian trễ hấp thu).",
        "definition": (
            "Tùy chọn cấu trúc ngăn động học và pha tiềm tàng T_lag dùng để khớp đường cong nồng độ đường uống C_oral(t) "
            "nhằm ước lượng hằng số tốc độ hấp thu bậc 1 (ka) và thời gian trễ (T_lag)."
        ),
        "scientific_meaning": (
            "Cho phép đối chiếu tốc độ hấp thu ka của dạng bào chế với hằng số thải trừ k10 từ Phân hệ 1 để nhận diện "
            "hiện tượng động học đảo pha (Flip-Flop: ka < k10) đặc trưng của viên giải phóng kéo dài (ER)."
        ),
        "role_in_code": (
            "Truyền vào fit_oral_compartmental_model(t, c, n_comp, use_tlag) trong core/pk_models.py. "
            "Lưu ý: Bước này phục vụ chẩn đoán PK đường uống ở Phần 2.1, không làm thay đổi phép giải chập phi mô hình ở Phần 2.2."
        ),
        "impact_when_changed": (
            "Bật T_lag giúp đường cong khớp sát các điểm đầu kỳ nếu viên thuốc có lớp bao tan ở ruột hoặc thời gian rã chậm; "
            "tăng từ 1 lên 3 ngăn khi cỡ mẫu nhỏ có thể làm AIC tăng hoặc gây bất định tham số."
        ),
        "conditions_and_warnings": (
            "Yêu cầu tối thiểu 4 điểm dữ liệu hợp lệ (cần nhiều điểm hơn khi chọn 2 hoặc 3 ngăn để tránh quá khớp)."
        ),
        "related_glossary": "Flip-Flop",
        "related_learning": "SL2_B3",
    },
    "selected_deconv_method": {
        "id": "param_deconv_method",
        "name_vi": "Phương pháp Giải chập chính thức truyền sang Phân hệ 4",
        "name_en": "Official Deconvolution Method for IVIVC",
        "state_key": "selected_deconv_method",
        "widget_key": "ui_tab2_deconv_method",
        "unit": "4 lựa chọn thuật toán",
        "valid_range": (
            "1. Loo-Riegelman (2 ngăn - Proost 1985) | 2. Giải chập Số học (Volterra - Tikhonov) | "
            "3. Wagner-Nelson (1 ngăn) | 4. Wagner-Nelson hiệu chỉnh (Modified W-N)"
        ),
        "definition": (
            "Thuật toán giải chập được chọn làm nguồn cung cấp bộ đôi [t, %F_abs(t), R_in(t), F] "
            "sang Phân hệ 4 để hồi quy tương quan IVIVC Mức A."
        ),
        "scientific_meaning": (
            "Quyết định giả định cấu trúc cơ thể khi bóc tách quá trình hấp thu: Wagner-Nelson giả định 1 ngăn; "
            "Loo-Riegelman xét đúng 2 ngăn (Proost 1985); Volterra-Tikhonov giải tổng quát cho mọi UIR 1, 2, 3 ngăn."
        ),
        "role_in_code": (
            "Cập nhật đồng thời selected_deconv_method và ivivc_deconv_source để Phân hệ 4 truy xuất "
            "deconv_stage[form][selected_deconv_method]['pct_F_abs']."
        ),
        "impact_when_changed": (
            "Nếu thuốc có 2 ngăn rõ rệt (như bộ mẫu Vc=10 L, k12=0.40, k21=0.30), chọn nhầm Wagner-Nelson 1 ngăn "
            "sẽ làm %F_abs(t) tăng vọt giả tạo ở 0–4 h và làm cong sai lệch đường hồi quy Level A ở Phân hệ 4."
        ),
        "conditions_and_warnings": (
            "Khuyến nghị khoa học: Nếu Phân hệ 1 khóa 1 ngăn → 4 phương pháp gần tương đương; "
            "nếu 2 ngăn → ưu tiên Loo-Riegelman (Proost 1985) hoặc Volterra-Tikhonov; nếu 3 ngăn → bắt buộc dùng Volterra-Tikhonov."
        ),
        "related_glossary": "Loo-Riegelman",
        "related_learning": "SL2_I1",
    },
    "deconv_tikhonov_lambda": {
        "id": "param_tikhonov_lambda",
        "name_vi": "Hệ số làm mượt Tikhonov (λ — Giải chập Số học)",
        "name_en": "Tikhonov Regularization Parameter (λ)",
        "state_key": "deconv_tikhonov_lambda",
        "widget_key": "ui_tab2_tikhonov",
        "unit": "không thứ nguyên",
        "valid_range": "Thanh trượt liên tục trong khoảng [0.00, 0.20], bước nhảy 0.01 (mặc định 0.02).",
        "definition": (
            "Tham số điều chuẩn kiểm soát trọng số phạt sự biến thiên đột ngột giữa các bậc tốc độ hấp thu liên tiếp "
            "trong giải chập số học Volterra – NNLS."
        ),
        "scientific_meaning": (
            "Giải chập ngược phương trình Volterra là bài toán đặt không chỉnh (ill-posed): λ = 0 khuếch đại nhiễu đo lường thành răng cưa; "
            "λ > 0 phạt chuẩn sai phân bậc 1 ||D·r||₂² giúp cân bằng độ sát dữ liệu C_obs và độ trơn sinh lý của R_in(t)."
        ),
        "role_in_code": (
            "Trong numerical_deconvolution() (core/deconvolution.py), hệ số nhân thực tế cho ma trận sai phân bậc 1 D "
            "được chuẩn hóa theo scale = λ · (||K||_F / max(||D||_F, 1.0)) trước khi gọi scipy.optimize.nnls()."
        ),
        "impact_when_changed": (
            "Tăng λ làm đường R_in(t) mượt dần và loại bỏ gai nhọn giả tạo; nhưng nếu tăng quá lớn (> 0.10) "
            "sẽ gây làm mượt quá mức (over-smoothing), bẹt đỉnh R_in(t) và làm C_tái tạo(t) lệch khỏi C_obs(t)."
        ),
        "conditions_and_warnings": (
            "Thực hành tốt nhất: Đối chiếu cột C_tái tạo(t) và C_obs(t) trong Bảng Hộp trắng Volterra để chọn λ nhỏ nhất "
            "vừa đủ triệt tiêu dao động răng cưa mà vẫn giữ độ lệch tái tạo nồng độ thấp."
        ),
        "related_glossary": "Tikhonov",
        "related_learning": "SL2_A1",
    },
    "mod_wn_mode": {
        "id": "param_mod_wn_mode",
        "name_vi": "Cơ chế Hiệu chỉnh Wagner-Nelson (Modified W-N)",
        "name_en": "Modified Wagner-Nelson Mode",
        "state_key": "mod_wn_mode",
        "widget_key": "ui_mod_wn_mode",
        "unit": "3 chế độ phân tích",
        "valid_range": (
            "1. plateau_fat (F.A.T. & Bình nguyên) | "
            "2. two_compartment_feathering (2 ngăn Wagner 1974) | "
            "3. michaelis_menten (Bão hòa Michaelis-Menten Hayashi 2001)"
        ),
        "definition": (
            "Ba hướng mở rộng toán học của phương pháp Wagner-Nelson nhằm khắc phục ba điểm yếu kinh điển: "
            "sai số ngoại suy đuôi, bỏ sót ngăn ngoại vi và thải trừ bão hòa phi tuyến."
        ),
        "scientific_meaning": (
            "plateau_fat tìm thời điểm kết thúc hấp thu thực sự t_cutoff theo lý thuyết Thời gian Hấp thu Hữu hạn (F.A.T.) để khóa bình nguyên 100%; "
            "two_compartment_feathering bù thêm thành phần Xp(t)/Vc theo Proost 1985; michaelis_menten tích phân tốc độ thải trừ bão hòa."
        ),
        "role_in_code": (
            "Điều hướng 3 nhánh xử lý riêng biệt bên trong hàm modified_wagner_nelson_deconvolution() tại core/deconvolution.py."
        ),
        "impact_when_changed": (
            "Thay đổi chế độ sẽ thay đổi trực tiếp công thức tính A_abs(t), %F_abs(t) và cấu trúc các cột trong bảng Hộp trắng tương ứng."
        ),
        "conditions_and_warnings": (
            "Lưu ý học thuật: Chế độ F.A.T. sử dụng ngưỡng tốc độ cắt mặc định fat_threshold = 0.02 (2% tốc độ hấp thu cực đại); "
            "chế độ Michaelis-Menten là bước đánh giá nhạy độ chuyên sâu vì Phân hệ 1 khóa UIR tuyến tính."
        ),
        "related_glossary": "F.A.T.",
        "related_learning": "SL2_I2",
    },
    "mod_wn_mm_params": {
        "id": "param_mod_wn_mm",
        "name_vi": "Tham số Bão hòa Enzym V_max và K_m (Michaelis-Menten)",
        "name_en": "Michaelis-Menten Parameters (V_max, K_m)",
        "state_key": "mod_wn_vmax / mod_wn_km",
        "widget_key": "ui_mod_wn_vmax / ui_mod_wn_km",
        "unit": "V_max: mg/h | K_m: mg/L",
        "valid_range": "V_max ≥ 0.1 mg/h (mặc định 15.0); K_m ≥ 0.01 mg/L (mặc định 2.0).",
        "definition": (
            "Hai hằng số động học enzym đặc trưng cho quá trình thải trừ bão hòa: V_max là tốc độ thải trừ cực đại khi bão hòa hoàn toàn, "
            "còn K_m là nồng độ huyết tương tại đó tốc độ thải trừ đạt 50% V_max."
        ),
        "scientific_meaning": (
            "Khi nồng độ C << K_m, thải trừ xấp xỉ tuyến tính bậc 1 với độ thanh thải CL ≈ V_max / K_m; "
            "khi C ≥ K_m, đường thải trừ chuyển sang bậc 0 bão hòa (như phenytoin, ethanol, liều cao salicylat)."
        ),
        "role_in_code": (
            "Chỉ hiển thị và tham gia tính toán khi chọn cơ chế '3. Thải trừ phi tuyến bão hòa Michaelis-Menten': "
            "v_elim(t) = (V_max · C(t)) / (K_m + C(t)), tích phân hình thang ra lượng thải trừ tích lũy."
        ),
        "impact_when_changed": (
            "Giảm K_m hoặc tăng V_max làm tăng tốc độ thải trừ ước lượng ở nồng độ thấp, kéo dài giai đoạn tích lũy A_abs(t) và làm thay đổi hình dạng %F_abs(t)."
        ),
        "conditions_and_warnings": (
            "Không sử dụng tùy tiện các giá trị mặc định nếu không có bằng chứng động học phi tuyến thực nghiệm cho hoạt chất nghiên cứu."
        ),
        "related_glossary": "Michaelis-Menten",
        "related_learning": "SL2_I2",
    },
}


# ==============================================================================
# 2. DỮ LIỆU MỤC C: 6 PHƯƠNG PHÁP KHOA HỌC (CẤU TRÚC 3.1 -> 3.5 ĐỐI CHIẾU MÃ NGUỒN)
# ==============================================================================

TAB2_SCIENTIFIC_METHODS: List[Dict[str, str]] = [
    {
        "id": "M2_1",
        "title": "Phương pháp 1: Phân tích Không ngăn (NCA), Lọc Ngưỡng LLOQ & Chọn Điểm Cuối Thông minh (Smart λz)",
        "overview": r"""
- **Mục đích:** Định lượng khách quan mức độ phơi nhiễm ($C_{max}, T_{max}, AUC_{0-t}, AUC_{0-\infty}, AUMC_{0-\infty}$), thời gian lưu trung bình ($MRT_{oral}$), hằng số thải trừ biểu kiến pha cuối ($\lambda_z$) và Sinh khả dụng tuyệt đối ($F$) của từng công thức đường uống mà không áp đặt giả định số ngăn.
- **Vai trò trong chuỗi IVIVC:**
  1. Cung cấp giá trị **$AUC_{0-\infty,oral}$** và **$F$** làm mẫu số chuẩn hóa cho Wagner-Nelson / Loo-Riegelman và hệ số quy đổi liều sinh khả dụng sang Phân hệ 5, 6, 7.
  2. Cung cấp **$MRT_{oral}$** để tính Thời gian hấp thu trung bình $MAT = MRT_{oral} - MRT_{IV}$ cho tương quan **IVIVC Mức B** tại Phân hệ 4.
  3. Cung cấp **$C_{max}, AUC_{0-t}, AUC_{0-\infty}$** làm tiêu chí đối chiếu cho **IVIVC Mức C/D** và làm giá trị thực nghiệm chuẩn (**Obs**) cho thẩm định `%PE` ở Phân hệ 5.
- **Phạm vi áp dụng:** Mọi hồ sơ nồng độ đường uống có tối thiểu $3$ điểm hợp lệ và có pha suy giảm cuối rõ rệt sau $T_{max}$. Không tin cậy khi $\%AUC_{extrap} > 20\%$ hoặc thiếu mẫu pha cuối.
""",
        "theory": r"""
- **Nguyên lý Tiền xử lý LLOQ (`compute_nca_parameters` tại `core/metrics.py`):**
  1. Sắp xếp dữ liệu theo chiều tăng dần của $t$, cắt âm nếu có nhiễu $< 0$.
  2. Đánh dấu mọi điểm có $C < \text{LLOQ}$ hoặc $C = 0$ là **BLQ** (*Below Limit of Quantitation*) và gán giá trị $0$; tìm điểm cuối cùng có $C \ge \text{LLOQ}$ (gọi là $t_{last}$) và cắt bỏ toàn bộ các điểm BLQ nằm sau $t_{last}$.
  3. Với dữ liệu đường uống (`is_iv=False`), nếu thời điểm đo đầu tiên $t_0 > 0$, hàm tự động chèn mốc gốc $(t=0, C=0)$ để diện tích hình thang đoạn đầu $[0, t_0]$ không bị thiếu hụt.
- **Thuật toán Chọn điểm pha cuối Thông minh (`auto_lambda_z=True`):**
  - Lọc các điểm có $t > T_{max}$ và $C > 0$. Với mỗi kích thước tập con $k \in \{3, 4, \dots, n_{after}\}$ lấy từ cuối trở lại, thực hiện hồi quy tuyến tính $\ln C(t) = b_0 + b_1 t$.
  - Chỉ giữ lại các ứng viên có độ dốc âm thực sự ($\lambda_z = -b_1 > 10^{-5}\text{ h}^{-1}$).
  - So sánh các tập điểm ứng viên theo hai tiêu chí chuẩn: ưu tiên **$R^2_{adj}$ cao nhất**; nếu hai tập có $R^2_{adj}$ chênh lệch $\le 10^{-4}$, chọn tập có **$AIC$ nhỏ hơn** (ưu tiên bao phủ nhiều điểm pha cuối hơn khi độ thẳng tương đương).
- **Giới hạn quan trọng:** Trên dạng thuốc giải phóng kéo dài (ER), độ dốc $\lambda_z$ của đường uống có thể phản ánh hằng số giải phóng $k_a$ thay vì thải trừ thực $k_{10}$ nếu xảy ra **Động học Đảo pha (*Flip-Flop*)**.
""",
        "equations": r"""
- **Quy tắc Tích phân Hình thang Tuyến tính triển khai thực tế trong `core/metrics.py` (dòng 145–155):**
  - Diện tích phân đoạn $i$: $$\Delta AUC_i = \frac{C_{i-1} + C_i}{2}\,(t_i - t_{i-1}) \quad \left[\text{mg}\cdot\text{h/L}\right] \quad \Longrightarrow \quad AUC_{0-t} = \sum_{i=1}^{n-1} \Delta AUC_i$$
  - Diện tích mô-men bậc nhất: $$\Delta AUMC_i = \frac{t_{i-1}C_{i-1} + t_i C_i}{2}\,(t_i - t_{i-1}) \quad \left[\text{mg}\cdot\text{h}^2/\text{L}\right] \quad \Longrightarrow \quad AUMC_{0-t} = \sum_{i=1}^{n-1} \Delta AUMC_i$$
  - *Lưu ý phân biệt giữa lý thuyết giáo trình và mã nguồn:* Một số giáo trình dùng quy tắc *Linear-Up / Log-Down (LULO)* cho pha giảm hàm mũ; **phiên bản hiện tại trong `core/metrics.py` sử dụng Hình thang Tuyến tính thống nhất cho cả pha tăng và pha giảm**, cho độ chính xác rất cao khi lưới lấy mẫu hợp lý và minh bạch hoàn toàn trên bảng Hộp trắng NCA.
- **Ngoại suy vùng đuôi tới $\infty$ ($t_{last} \to \infty$) & Các chỉ số dẫn xuất:**
  $$AUC_{0-\infty} = AUC_{0-t} + \frac{C_{last}}{\lambda_z} \quad ; \quad \%AUC_{extrap} = \frac{C_{last}/\lambda_z}{AUC_{0-\infty}} \times 100\% \quad (\text{Chuẩn FDA/EMA: }\le 20\%)$$
  $$AUMC_{0-\infty} = AUMC_{0-t} + \frac{t_{last}C_{last}}{\lambda_z} + \frac{C_{last}}{\lambda_z^2} \quad ; \quad MRT_{oral} = \frac{AUMC_{0-\infty}}{AUC_{0-\infty}}\ [\text{h}]$$
  $$F = \frac{AUC_{0-\infty,\text{oral}} \cdot D_{ref}}{AUC_{0-\infty,IV} \cdot D_{oral}} \quad ; \quad \frac{CL}{F} = \frac{D_{oral}}{AUC_{0-\infty,\text{oral}}}\ [\text{L/h}] \quad ; \quad \frac{V_z}{F} = \frac{CL/F}{\lambda_z}\ [\text{L}]$$
""",
        "usage_guide": r"""
1. Nhập `LLOQ huyết tương` tại thanh trên cùng (nếu muốn kiểm tra nhạy độ cắt ngưỡng LLOQ, thử đổi từ `0.0` lên ngưỡng thực nghiệm).
2. Kiểm tra cột `%AUC ngoại suy (%)` trong `Bảng Tổng hợp NCA`: mọi công thức đạt chuẩn phải có `%AUC ngoại suy ≤ 20%`.
3. Kiểm tra cột `Sinh khả dụng tuyệt đối F`: ví dụ với 3 công thức mẫu (Chậm/Trung bình/Nhanh), $F$ xấp xỉ $0.85$ ($85\%$).
4. Mở bảng Hộp trắng `Bảng Diện tích Hình thang NCA` ở cuối trang để đối chiếu từng phân đoạn $\Delta AUC_i$ và $\Delta AUMC_i$ bằng tay.
""",
        "example": r"""
- **Ví dụ kiểm chứng trên Bộ dữ liệu Mẫu (`data/sample_datasets.py`):**
  - Với tham chiếu IV Phân hệ 1: $D_{ref} = 100\text{ mg}$, $CL = 2.50\text{ L/h} \implies AUC_{0-\infty,IV} = 40.00\text{ mg}\cdot\text{h/L}$.
  - Công thức B (Trung bình) có $D_{oral} = 100\text{ mg}$ và $F_{ground-truth} = 0.85$. Theo bảo toàn khối lượng tuyến tính, $AUC_{0-\infty,\text{oral}}$ kỳ vọng $\approx 0.85 \times 40.00 = 34.00\text{ mg}\cdot\text{h/L}$ (nếu lịch lấy mẫu kéo dài $36\text{ h}$ đủ bao phủ đuôi).
  - Nếu dừng lấy mẫu sớm ở $16\text{ h}$ khi nồng độ vẫn còn cao, `%AUC ngoại suy` sẽ vượt quá $20\%$ và $F$ ước lượng có thể lệch đáng kể.
""",
    },
    {
        "id": "M2_2",
        "title": "Phương pháp 2: Mô hình Hóa Ngăn Đường uống (1, 2, 3 Ngăn Hấp thu Bậc 1 ± T_lag) & Chẩn đoán Đảo pha (Flip-Flop)",
        "overview": r"""
- **Mục đích:** Khớp đường cong nồng độ huyết tương đường uống $C_{oral}(t)$ vào phương trình đa mũ hấp thu bậc $1$ ($1, 2$ hoặc $3$ ngăn, có hoặc không có thời gian tiềm tàng $T_{lag}$) để ước lượng hằng số tốc độ hấp thu $k_a$ ($\text{h}^{-1}$) và độ trễ $T_{lag}$ ($\text{h}$).
- **Vai trò trong Phân hệ 2 & IVIVC:** Giúp đặc trưng hóa tốc độ hấp thu trung bình biểu kiến của từng công thức và **phát hiện sớm hiện tượng Động học Đảo pha (*Flip-Flop Kinetics*)** — nguyên nhân khiến việc dùng $\lambda_z$ đường uống làm $k_{10}$ bị sai lệch nghiêm trọng.
- **Phạm vi áp dụng:** Áp dụng tốt khi quá trình giải phóng/hấp thu xấp xỉ động học bậc 1 đơn giản. Với viên bơm thẩm thấu bậc 0 hoặc giải phóng đa pha phức tạp, mô hình giải chập phi tham số (Loo-Riegelman / Volterra) sẽ chính xác hơn.
""",
        "theory": r"""
- **Cơ sở Toán học (`fit_oral_compartmental_model` tại `core/pk_models.py` dòng 750–823):**
  - Dùng lại hàm `eval_polyexp_oral_solution()` với biến thời gian dịch chuyển $t' = \max(t - T_{lag}, 0)$ và ép $C(t) = 0$ khi $t \le T_{lag}$.
  - Ước lượng đồng thời vector tham số $\boldsymbol{\theta} = (A_1, \lambda_1, \dots, A_n, \lambda_n, k_a, [T_{lag}])$ bằng thuật toán bình phương tối thiểu phi tuyến có chặn biên (`curve_fit`, trọng số $w = 1$).
  - Tính bộ chỉ số $R^2, R^2_{adj}, AIC$ để so sánh độ phù hợp giữa $1, 2$ và $3$ ngăn.
- **Hiện tượng Động học Đảo pha (*Flip-Flop Kinetics*):**
  - Khi dạng bào chế là viên **giải phóng kéo dài (ER)**, tốc độ giải phóng/hấp thu có thể chậm hơn tốc độ thải trừ hệ thống ($k_a < k_{10}$ hoặc $k_a < \lambda_2$).
  - Khi đó hàm mũ chậm nhất quyết định độ dốc pha cuối trên thang Bán lôgarit là $e^{-k_a t}$ chứ không phải $e^{-k_{10} t}$! Đây là lý do **bắt buộc phải lấy $k_{10}, c_{\delta}(t)$ từ Phân hệ 1 (đường tiêm tĩnh mạch/dung dịch tham chiếu)** để giải chập cho viên ER tại Phân hệ 2.
""",
        "equations": r"""
- **Mô hình 1 Ngăn Hấp thu Bậc 1 (Phương trình Bateman có pha trễ $T_{lag}$, $t > T_{lag}$):**
  $$C(t) = A_1 \frac{k_a}{k_a - \lambda_1}\left(e^{-\lambda_1(t - T_{lag})} - e^{-k_a(t - T_{lag})}\right) \quad \text{với } t' = t - T_{lag} > 0$$
- **Mô hình 2 và 3 Ngăn Hấp thu Bậc 1 ($n \in \{2, 3\}$, triển khai trong `eval_polyexp_oral_solution`):**
  $$C(t) = \sum_{i=1}^{n} A_i \frac{k_a}{k_a - \lambda_i}\left(e^{-\lambda_i (t - T_{lag})} - e^{-k_a (t - T_{lag})}\right) \quad \left(C(t) = 0 \text{ khi } t \le T_{lag}\right)$$
- **Nghiệm đóng cho Thời điểm đạt đỉnh ($T_{max}$) & Nồng độ đỉnh ($C_{max}$) trong trường hợp 1 ngăn:**
  $$T_{max} = T_{lag} + \frac{\ln(k_a / \lambda_1)}{k_a - \lambda_1} \quad ; \quad t_{1/2,\text{biểu kiến}} = \frac{\ln 2}{\min(k_a, \lambda_n)}$$
""",
        "usage_guide": r"""
1. Mở expander `🧪 Khớp Mô hình Dược động học Ngăn Đường uống` ở Phần 2.1.
2. Chọn công thức cần khảo sát, chọn số ngăn (thử từ $1 \to 2 \to 3$ ngăn) và bật/tắt `Có thời gian trễ hấp thu (T_lag)`.
3. Nhấn `Khớp Mô hình Ngăn` và so sánh giá trị **Tiêu chuẩn AIC** và **$R^2_{adj}$** giữa các cấu hình: mô hình có AIC thấp nhất là tối ưu.
4. Đối chiếu giá trị $k_a$ thu được với $k_{10}$ và $\lambda_z$ ở Phân hệ 1: nếu $k_a < k_{10}$ (công thức giải phóng chậm), xác nhận có hiện tượng **Flip-Flop**.
""",
        "example": r"""
- **Ví dụ định lượng trên 3 công thức mẫu (dựa trên thông số tham chiếu Phân hệ 1 $\lambda_2 = 0.15\text{ h}^{-1}, k_{10} = 0.25\text{ h}^{-1}$):**
  - **Công thức C (Nhanh):** Hấp thu nhanh, nồng độ đạt đỉnh sớm ($T_{max} \approx 2 - 4\text{ h}$), pha cuối chủ yếu phản ánh thải trừ hệ thống ($\lambda_z \approx 0.15\text{ h}^{-1}$).
  - **Công thức A (Chậm, Weibull $\alpha = 18$):** Giải phóng rất kéo dài; $T_{max}$ dời muộn và pha cuối thoải hơn hẳn so với đường IV ($\lambda_{z,\text{oral}} < \lambda_{2,IV}$) $\implies$ biểu hiện điển hình của **Flip-Flop kinetics**.
""",
    },
    {
        "id": "M2_3",
        "title": "Phương pháp 3: Giải chập Wagner-Nelson Cổ điển (Mô hình 1 Ngăn, 1963)",
        "overview": r"""
- **Mục đích:** Ước lượng lượng thuốc hấp thu tích lũy $A_{abs}(t)$ và phần trăm hấp thu chuẩn hóa $\%F_{abs}(t)$ dựa trên định luật bảo toàn khối lượng cho cơ thể giả định **1 ngăn đồng nhất**.
- **Vai trò trong Phân hệ 2:** Là cột mốc lịch sử nền tảng để đối chiếu trực tiếp với Loo-Riegelman và Volterra-Tikhonov trên đồ thị so sánh đa phương pháp.
- **Phạm vi áp dụng:** Chỉ chính xác khi dược chất thực sự tuân theo **mô hình 1 ngăn** ($k_{12} = 0$). **Không phù hợp** làm phương pháp chính thức nếu Phân hệ 1 đã chứng minh thuốc là mô hình $2$ hoặc $3$ ngăn.
""",
        "theory": r"""
- **Nguyên lý Cân bằng Khối lượng 1 Ngăn (`wagner_nelson_deconvolution` tại `core/deconvolution.py` dòng 33–99):**
  - Tại mọi thời điểm $t$, tổng lượng thuốc đã đi qua thành ruột vào tuần hoàn chung $A_{abs}(t)$ bằng tổng lượng thuốc **hiện đang còn lại trong cơ thể** $X(t) = V_c C(t)$ cộng với **tổng lượng thuốc đã thải trừ** $E(t) = CL \int_0^t C(\tau)\,d\tau = V_c k_{10} AUC_{0-t}$.
  - Phiên bản trong ứng dụng sử dụng $k_{10}$ và $V_c$ lấy từ `locked_uir_model` của Phân hệ 1, tính tích phân $AUC_{0-t}$ bằng quy tắc hình thang, rồi áp dụng `np.maximum.accumulate()` để ép $A_{abs}(t)$ đơn điệu không giảm.
- **Giới hạn & Sai lệch khi dùng cho thuốc 2 ngăn:**
  - Khi dược chất phân bố vào mô ngoại vi $X_p(t)$, phương trình Wagner-Nelson bỏ sót số hạng $+X_p(t)/V_c$. Vì ở giai đoạn đầu lượng thuốc đi vào mô tương đối lớn so với lượng đã thải trừ qua $k_{10}AUC_{0-t}$, mẫu số chuẩn hóa $k_{10}AUC_{0-\infty}$ làm tỷ số $\%F_{abs}(t)$ **vọt cao giả tạo** so với thực tế trong khoảng $0 - 4\text{ h}$.
""",
        "equations": r"""
- **Phương trình Cân bằng Khối lượng 1 Ngăn:**
  $$\frac{A_{abs}(t)}{V_c} = C(t) + k_{10}\int_0^t C(\tau)\,d\tau = C(t) + k_{10}AUC_{0-t} \quad \left[\text{mg/L}\right]$$
- **Chuẩn hóa Phân suất Hấp thu & Tốc độ Hấp thu (`core/deconvolution.py` dòng 58–70):**
  $$A_{abs,\infty} = \max\left(A_{abs,\text{mono}}(t_{last}),\; V_c \cdot k_{10} \cdot AUC_{0-\infty,\text{oral}}\right) \quad \left[\text{mg}\right]$$
  $$\%F(t) = \frac{A_{abs,\text{mono}}(t)}{D_{oral}} \times 100\% \quad ; \quad \%F_{abs}(t) = \min\left(100\%,\; \frac{A_{abs,\text{mono}}(t)}{A_{abs,\infty}} \times 100\%\right)$$
  $$R_{in}(t) = \max\left(\frac{dA_{abs,\text{mono}}(t)}{dt},\; 0\right) \quad \left[\text{mg/h, tính bằng sai phân gradient rời rạc}\right]$$
""",
        "usage_guide": r"""
1. Chọn `Wagner-Nelson (1 ngăn)` tại mục `Phương pháp Giải chập chính thức` hoặc xem đường nét chấm màu cam trên đồ thị `🔬 So sánh trực tiếp các Phương pháp Giải chập`.
2. Quan sát vùng đầu kỳ ($0 - 4\text{ h}$): nếu thấy đường Wagner-Nelson nằm vọt lên phía trên hai đường Loo-Riegelman (xanh dương) và Volterra (xanh lá), đó là dấu hiệu thuốc có phân bố đa ngăn.
3. Mở Bảng Hộp trắng `Bảng Giải chập Wagner-Nelson` để xem cột `Điều chỉnh đơn điệu (mg)`: nếu cột này khác $0$ nhiều ở pha cuối, dữ liệu cuối đang bị sụt nhiễu hoặc ngoại suy $k_{10} AUC_{0-\infty}$ chưa cân bằng.
""",
        "example": r"""
- **Ví dụ kiểm chứng (So sánh trực tiếp với bộ mẫu 2 ngăn của ứng dụng):**
  - Bộ dữ liệu mẫu có $V_c = 10\text{ L}, k_{10} = 0.25\text{ h}^{-1}, k_{12} = 0.40\text{ h}^{-1}, k_{21} = 0.30\text{ h}^{-1}$.
  - Tại giờ thứ $2\text{ h}$ trên Công thức B (Trung bình), nếu giả định 1 ngăn theo Wagner-Nelson, bỏ sót lượng thuốc đáng kể đã khuếch tán sang ngăn ngoại vi $V_{p1} = 13.33\text{ L}$ khiến $\%F_{abs}(2\text{ h})$ bị **ước lượng cao giả tạo** so với giá trị giải tích của Loo-Riegelman và Volterra.
""",
    },
    {
        "id": "M2_4",
        "title": "Phương pháp 4: Wagner-Nelson Hiệu chỉnh (Modified W-N: Bình nguyên F.A.T., 2 Ngăn Wagner 1974 & Michaelis-Menten)",
        "overview": r"""
- **Mục đích:** Cung cấp 3 biến thể cải tiến chuyên sâu của Wagner-Nelson (`modified_wagner_nelson_deconvolution` tại `core/deconvolution.py` dòng 102–328) nhằm xử lý 3 bài toán thực tế: (1) nhiễu trôi dạt bình nguyên cuối kỳ, (2) bù phân bố mô ngoại vi 2 ngăn, và (3) thải trừ enzym bão hòa phi tuyến.
- **Vai trò trong Phân hệ 2:** Giúp nghiên cứu sinh khảo sát ảnh hưởng của giả định *Thời gian hấp thu hữu hạn (F.A.T.)* hoặc *Động học phi tuyến* lên đường cong $\%F_{abs}(t)$.
- **Phạm vi áp dụng:** Chọn chế độ phù hợp với đặc tính dược chất; với thuốc chuyển hóa bão hòa không tuyến tính, lưu ý rằng các Phân hệ 5–7 phía sau vẫn giả định tích chập tuyến tính LTI.
""",
        "theory": r"""
- **Cơ chế 1 (`plateau_fat` — Mặc định): Thời gian Hấp thu Hữu hạn (F.A.T., Macheras & Chryssafidis 2020):**
  - Trong sinh lý học tiêu hóa, thuốc chỉ được hấp thu trong khoảng thời gian hữu hạn (thời gian lưu chuyển qua ruột non/đại tràng). Khi tốc độ tăng khối lượng hấp thu $\Delta A / \Delta t$ giảm xuống và duy trì $\le 2\%$ tốc độ cực đại (`fat_threshold = 0.02`) từ điểm $k_{cutoff}$ sau $T_{max}$ trở đi, thuật toán xác định hấp thu đã kết thúc, khóa $A_{abs}(t) = A_{plat}$ và ép $R_{in}(t) = 0$ cho $t \ge t_{cutoff}$, loại bỏ hoàn toàn phụ thuộc vào ngoại suy đuôi $C_{last}/k_{10}$.
- **Cơ chế 2 (`two_compartment_feathering` — Wagner 1974):**
  - Bổ sung lượng thuốc trong ngăn ngoại vi $X_p(t)/V_c$ (tính bằng công thức giải tích từng bước Proost 1985) vào phương trình cân bằng khối lượng để triệt tiêu sai lệch pha phân bố.
- **Cơ chế 3 (`michaelis_menten` — Hayashi et al. 2001):**
  - Thay thế hạng tử thải trừ tuyến tính $k_{10} AUC_{0-t}$ bằng tích phân hình thang của tốc độ thải trừ bão hòa $v_{elim}(t) = \frac{V_{max} C(t)}{K_m + C(t)}$.
""",
        "equations": r"""
- **Chế độ F.A.T. (`plateau_fat`):**
  $$r_i = \max\left(\frac{A_{raw,i} - A_{raw,i-1}}{t_i - t_{i-1}}, 0\right) \le 0.02 \cdot \max_j(r_j) \;\forall i \ge k_{cutoff} \implies A_{abs}(t \ge t_{cutoff}) = A_{plat}$$
- **Chế độ 2 Ngăn Wagner (1974):**
  $$\frac{A_{abs}(t)}{V_c} = C(t) + \frac{X_p(t)}{V_c} + k_{10}AUC_{0-t} \quad \left[\text{với } \frac{X_p(t)}{V_c} \text{ tính theo Proost 1985}\right]$$
- **Chế độ Phi tuyến Michaelis-Menten (Hayashi 2001):**
  $$v_{elim}(t) = \frac{V_{max} \cdot C(t)}{K_m + C(t)}\ [\text{mg/h}] \quad \Longrightarrow \quad A_{abs}(t) = V_c C(t) + \int_0^t \frac{V_{max}\,C(\tau)}{K_m + C(\tau)}\,d\tau$$
""",
        "usage_guide": r"""
1. Chọn `Wagner-Nelson hiệu chỉnh (Modified W-N)` hoặc mở expander `⚙️ Cấu hình Tham số cho Phương pháp Wagner-Nelson Hiệu chỉnh`.
2. Chọn 1 trong 3 cơ chế tại hộp chọn:
   - **Chế độ 1 (F.A.T.):** Quan sát đường cong $\%F_{abs}(t)$ đạt chuẩn $100\%$ phẳng mượt ở cuối kỳ mà không bị trôi dạt.
   - **Chế độ 2 (2 ngăn Wagner 1974):** Thử nghiệm kiểm tra khi biết thuốc có pha phân bố mô rõ rệt.
   - **Chế độ 3 (Michaelis-Menten):** Chỉ dùng khi có thông số $(V_{max}, K_m)$ thực nghiệm từ tài liệu hoặc tiền lâm sàng.
3. Mở Bảng Hộp trắng `Bảng Giải chập Wagner-Nelson hiệu chỉnh` để xem cột `Hiệu chỉnh bình nguyên (mg)`, `Hiệu chỉnh phân bố Xp (mg)` hoặc `Tốc độ thải trừ v_elim (mg/h)`.
""",
        "example": r"""
- **Ví dụ minh họa Chế độ Michaelis-Menten vs Tuyến tính:**
  - Giả sử một thuốc có $K_m = 2.0\text{ mg/L}$ và nồng độ đỉnh đường uống $C_{max} = 4.0\text{ mg/L} > K_m$. Tại đỉnh nồng độ, enzym thải trừ đạt mức $66.7\%$ tốc độ bão hòa ($v_{elim} = \frac{4}{2+4}V_{max}$), không tăng tuyến tính theo nồng độ nữa.
  - Nếu dùng công thức tuyến tính $k_{10}AUC$, lượng đã thải trừ ở vùng nồng độ cao bị ước lượng quá mức, làm méo đường $\%F_{abs}(t)$; cơ chế Michaelis-Menten khắc phục chính xác sự bão hòa này trong phép tính cân bằng khối lượng.
""",
    },
    {
        "id": "M2_5",
        "title": "Phương pháp 5: Giải chập Loo-Riegelman (Mô hình 2 Ngăn, 1968 — Công thức Chính xác Proost 1985)",
        "overview": r"""
- **Mục đích:** Thực hiện cân bằng khối lượng chính xác cho **dược chất phân bố 2 ngăn**, tính đúng cả ba thành phần: thuốc ở ngăn trung tâm, thuốc đang lưu giữ tại ngăn ngoại vi $X_p(t)$, và thuốc đã thải trừ.
- **Vai trò trong Phân hệ 2:** Là một trong hai phương pháp giải chập chính xác hàng đầu (mặc định ban đầu của `DECONV_METHODS[0]`) khi Phân hệ 1 khóa mô hình 2 ngăn.
- **Phạm vi áp dụng:** **Bắt buộc** phải có bộ hằng số vi mô $(V_c, k_{10}, k_{12}, k_{21})$ chính xác từ Phân hệ 1. Lưu ý giới hạn: nếu Phân hệ 1 khóa mô hình **3 ngăn**, công thức Loo-Riegelman 2 ngăn chỉ dùng được $k_{12}, k_{21}$ (bỏ sót ngăn sâu thứ 3 $k_{13}, k_{31}$), khi đó nên chuyển sang **Giải chập Số học Volterra – Tikhonov**.
""",
        "theory": r"""
- **Cơ sở Toán học (`loo_riegelman_deconvolution` tại `core/deconvolution.py` dòng 331–419):**
  - Xuất phát từ phương trình vi phân trao đổi với ngăn ngoại vi: $\frac{d(X_p/V_c)}{dt} = k_{12}C(t) - k_{21}\frac{X_p(t)}{V_c}$.
  - Khác với bài báo gốc Loo-Riegelman (1968) dùng xấp xỉ Taylor bậc nhất dễ sai số khi $\Delta t$ lớn, mã nguồn triển khai **Công thức Giải tích Đoạn Tuyến tính Chính xác của Proost (1985)**: giả sử $C(t)$ biến thiên tuyến tính trên đoạn $[t_{i-1}, t_i]$ rồi tích phân giải tích chính xác phương trình vi phân bậc 1 để cập nhật $(X_p/V_c)_{t_i}$.
  - Sau đó tính $A_{abs}(t) = V_c [C(t) + X_p(t)/V_c + k_{10}AUC_{0-t}]$, chuẩn hóa đơn điệu không giảm và xuất ra `%F(t)`, `%F_abs(t)`, `R_in(t)`.
""",
        "equations": r"""
- **Phương trình Cân bằng Khối lượng 2 Ngăn:**
  $$\frac{A_{abs}(t)}{V_c} = C(t) + \frac{X_p(t)}{V_c} + k_{10}\int_0^t C(\tau)\,d\tau \quad \left[\text{mg/L}\right]$$
- **Công thức Truy hồi Chính xác của Proost (1985) triển khai trong `core/deconvolution.py` (dòng 365–372):**
  $$\left(\frac{X_p}{V_c}\right)_{t_i} = \left(\frac{X_p}{V_c}\right)_{t_{i-1}} e^{-k_{21}\Delta t_i} + \frac{k_{12}}{k_{21}} C_{i-1}\left(1 - e^{-k_{21}\Delta t_i}\right) + \frac{k_{12}}{k_{21}} \frac{\Delta C_i}{\Delta t_i} \left(\Delta t_i - \frac{1 - e^{-k_{21}\Delta t_i}}{k_{21}}\right)$$
  - Trong đó $\Delta t_i = t_i - t_{i-1}\ [\text{h}]$, $\Delta C_i = C_i - C_{i-1}\ [\text{mg/L}]$, và $(X_p/V_c)_0 = 0$.
- **Chuẩn hóa Tiệm cận Vô cùng (`core/deconvolution.py` dòng 379–385):**
  $$A_{abs,\infty} = \max\left(A_{abs,\text{mono}}(t_{last}),\; V_c \cdot k_{10} \cdot AUC_{0-\infty,\text{oral}}\right) \implies \%F_{abs}(t) = \min\left(100\%, \frac{A_{abs,\text{mono}}(t)}{A_{abs,\infty}}\times 100\%\right)$$
""",
        "usage_guide": r"""
1. Đảm bảo Phân hệ 1 đã khóa mô hình **2 ngăn** (có đủ $V_c, k_{10}, k_{12}, k_{21}$ khác $0$).
2. Chọn `Loo-Riegelman (2 ngăn - Proost 1985)` tại ô chọn phương pháp giải chập chính thức.
3. Mở Bảng Hộp trắng `Bảng Giải chập Loo-Riegelman` để theo dõi cột `Xp(t) / Vc (mg/L)`: quan sát cách lượng thuốc ở ngăn ngoại vi tăng lên đạt đỉnh muộn hơn $C(t)$ một chút rồi giảm dần về $0$ ở pha thải trừ cuối.
4. So sánh hai đường `Loo-Riegelman` và `Volterra - Tikhonov` trên đồ thị so sánh: trên dữ liệu 2 ngăn chuẩn, hai đường phải gần như trùng khít nhau.
""",
        "example": r"""
- **Ví dụ Tính tay 1 bước Công thức Proost (1985) để đối chiếu với Bảng Hộp trắng:**
  - Giả sử bộ tham số Phân hệ 1 là $k_{12} = 0.40\text{ h}^{-1}, k_{21} = 0.30\text{ h}^{-1}$, tại $t_0 = 0$: $C_0 = 0, (X_p/V_c)_0 = 0$; tại $t_1 = 1.0\text{ h}$ ($\Delta t_1 = 1.0\text{ h}$): $C_1 = 1.50\text{ mg/L}$.
  - Ta có $\frac{k_{12}}{k_{21}} = \frac{0.40}{0.30} = 1.3333$, $e^{-0.30 \times 1.0} = 0.74082$, $\frac{\Delta C_1}{\Delta t_1} = 1.50$.
  - Số hạng thứ nhất và thứ hai bằng $0$ (vì $t_0=0, C_0=0$). Số hạng thứ ba là:
    $$\left(\frac{X_p}{V_c}\right)_{1.0} = 1.3333 \times 1.50 \times \left(1.0 - \frac{1 - 0.74082}{0.30}\right) = 2.00 \times (1.0 - 0.86394) = 0.2721\text{ mg/L}$$
  - Nhân với $V_c = 10\text{ L}$ có ngay $2.721\text{ mg}$ thuốc đang nằm ở mô ngoại vi tại thời điểm $1.0\text{ h}$ mà Wagner-Nelson 1 ngăn đã bỏ qua!
""",
    },
    {
        "id": "M2_6",
        "title": "Phương pháp 6: Giải chập Số học (Volterra Loại 1) — Điều chuẩn Tikhonov Bậc 1 & Tối ưu NNLS",
        "overview": r"""
- **Mục đích:** Giải ngược trực tiếp phương trình tích phân chập Volterra bậc thang cho **mọi mô hình UIR bất kỳ (1, 2 hoặc 3 ngăn)** nhằm khôi phục đồng thời tốc độ hấp thu không âm $R_{in}(t)$ và hồ sơ $\%F_{abs}(t)$.
- **Vai trò trong IVIVC:** Là **phương pháp tổng quát nhất được US FDA (1997) và EMA khuyến nghị** vì không phụ thuộc cấu trúc 1 hay 2 ngăn, tương thích đồng bộ tuyệt đối với phép tích chập tiến ở Phân hệ 5, 6, 7.
- **Phạm vi áp dụng:** Bắt buộc phải có hàm $c_{\delta}(t)$ tuyến tính bất biến theo thời gian (LTI) từ Phân hệ 1. Không dùng khi động học thải trừ là phi tuyến bão hòa theo liều.
""",
        "theory": r"""
- **Rời rạc hóa Bậc thang & Tích phân Giải tích Chính xác (`numerical_deconvolution` tại `core/deconvolution.py` dòng 422–526):**
  - Chia trục thời gian thành $M = n - 1$ phân đoạn $[t_{j-1}, t_j]$ và giả sử tốc độ hấp thu không đổi $R_j \ge 0$ trên từng đoạn.
  - Đóng góp của đoạn $j$ vào nồng độ tại thời điểm $t_i$ ($i \ge j$) tạo nên **ma trận nhân chập tam giác dưới $\mathbf{K}$** ($M \times M$) tính bằng **tích phân giải tích chính xác** của từng số hạng mũ $c_m e^{-\lambda_m t}$.
- **Bản chất Đặt không chỉnh & Điều chuẩn Tikhonov Bậc 1 (First-Order Difference Tikhonov + NNLS):**
  - Do ma trận $\mathbf{K}$ có các giá trị suy biến nhỏ (*ill-conditioned*), bài toán bình phương tối thiểu không điều chuẩn ($\lambda = 0$) khuếch đại nhiễu đo nồng độ thành dao động răng cưa lớn trên $R_{in}(t)$.
  - **Triển khai thực tế trong mã nguồn (`core/deconvolution.py` dòng 475–489):** Dùng **ma trận sai phân bậc nhất $\mathbf{D}$** kích thước $(M-1) \times M$ ($D_{j,j} = -1, D_{j,j+1} = +1$), nhân với tỷ lệ chuẩn hóa Frobenius $\text{scale} = \lambda \cdot \frac{\|\mathbf{K}\|_F}{\max(\|\mathbf{D}\|_F, 1.0)}$, ghép thành ma trận mở rộng $[\mathbf{K};\; \text{scale}\cdot \mathbf{D}]$ rồi giải chính xác bằng thuật toán **Non-Negative Least Squares (`scipy.optimize.nnls`)** để bảo đảm $R_j \ge 0$.
""",
        "equations": r"""
- **Phương trình Tích phân Chập Volterra Loại 1 & Phần tử Ma trận Hạt nhân $K_{i,j}$:**
  $$C_{oral}(t_i) = \int_0^{t_i} R_{in}(\tau)\,c_{\delta}(t_i - \tau)\,d\tau \approx \sum_{j=1}^{i} K_{i,j} R_j \quad \text{với } c_{\delta}(t) = \sum_{m=1}^{n_{\text{comp}}} c_m e^{-\lambda_m t}\ \left[\text{L}^{-1}\right]$$
  $$K_{i,j} = \int_{t_{j-1}}^{t_j} c_{\delta}(t_i - \tau)\,d\tau = \sum_{m=1}^{n_{\text{comp}}} \frac{c_m}{\lambda_m}\left(e^{-\lambda_m(t_i - t_j)} - e^{-\lambda_m(t_i - t_{j-1})}\right) \quad (i \ge j,\ \text{bằng } 0 \text{ khi } i < j)$$
- **Bài toán Tối ưu NNLS Có Điều chuẩn Tikhonov Bậc 1 (Mã nguồn thực tế):**
  $$\hat{\mathbf{r}} = \arg\min_{\mathbf{r} \ge 0} \left\{ \|\mathbf{C}_{obs} - \mathbf{K}\mathbf{r}\|_2^2 + \left(\lambda \frac{\|\mathbf{K}\|_F}{\max(\|\mathbf{D}\|_F, 1)}\right)^2 \|\mathbf{D}\mathbf{r}\|_2^2 \right\} \quad \text{với } (\mathbf{D}\mathbf{r})_j = r_{j+1} - r_j$$
- **Tái tạo Nồng độ & Tích lũy Hấp thu:**
  $$\mathbf{C}_{\text{tái tạo}} = \mathbf{K}\hat{\mathbf{r}} \quad ; \quad \Delta A_j = \hat{r}_j (t_j - t_{j-1})\ [\text{mg}] \quad ; \quad A_{abs}(t_i) = \sum_{j=1}^{i} \Delta A_j \quad ; \quad \%F_{abs}(t_i) = \frac{A_{abs}(t_i)}{A_{abs}(t_{last})} \times 100\%$$
""",
        "usage_guide": r"""
1. Chọn `Giải chập Số học (Volterra - Tikhonov)` tại ô chọn phương pháp giải chập chính thức.
2. Quan sát đồ thị thứ 3 (`3. Tốc độ Hấp thu R_in(t) [mg/h]`) trong khi điều chỉnh thanh trượt `Hệ số làm mượt Tikhonov (λ)`:
   - Nếu thấy đường $R_{in}(t)$ có gai nhọn lên xuống bất thường (răng cưa), tăng $\lambda$ dần từ `0.00` lên `0.01 – 0.04`.
   - Không kéo $\lambda$ lên quá cao (`0.15 – 0.20`) làm đỉnh tốc độ hấp thu bị bẹt xuống.
3. Mở Bảng Hộp trắng `Bảng Giải chập Số học Volterra` để kiểm chứng cột `C_tái tạo(t) (mg/L)` so với `C_obs(t) (mg/L)`: hai cột phải khớp sát nhau (độ lệch nhỏ hơn CV định lượng sinh học).
""",
        "example": r"""
- **Ví dụ kiểm chứng Ảnh hưởng của $\lambda$ trên Bộ dữ liệu Mẫu (Công thức B - Trung bình):**
  - Với $\lambda = 0.00$: `C_tái tạo(t)` khớp gần như tuyệt đối với `C_obs(t)`, nhưng nhiễu mô phỏng `noise_cv = 0.8%` trên $C_{obs}$ tạo ra gợn sóng nhẹ trên `R_in(t)`.
  - Với $\lambda = 0.02$ (mặc định): đường `R_in(t)` mượt thành một đỉnh chuông lệch sinh lý rõ rệt đạt cực đại trước $T_{max}$, trong khi `C_tái tạo(t)` vẫn giữ độ lệch $\le 1 - 2\%$ so với `C_obs(t)`.
  - Với $\lambda = 0.20$: đường `R_in(t)` bị kéo phẳng, đánh giá thấp đỉnh tốc độ hấp thu và làm `C_tái tạo(t)` lệch rõ rệt tại vùng quanh $C_{max}$.
""",
    },
]


# ==============================================================================
# 3. DỮ LIỆU MỤC E: BẢNG THUẬT NGỮ CHUYÊN NGÀNH PHÂN HỆ 2 (28 THUẬT NGỮ × 6 LĨNH VỰC)
# ==============================================================================

TAB2_GLOSSARY_CATEGORIES: List[str] = [
    "1. Phân tích Không ngăn (NCA)",
    "2. Mô hình Ngăn & Hấp thu Đường uống",
    "3. Giải chập Cân bằng Khối lượng (W-N & L-R)",
    "4. Giải chập Số học (Volterra & Tikhonov)",
    "5. Sinh khả dụng & Đầu ra IVIVC",
    "6. Kiểm soát Chất lượng Dữ liệu & Giới hạn",
]

TAB2_GLOSSARY_ENTRIES: List[Dict[str, str]] = [
    # --- Nhóm 1: Phân tích Không ngăn (NCA) ---
    {
        "term_vi": "Phân tích Không ngăn",
        "term_en": "Noncompartmental Analysis",
        "abbr": "NCA",
        "category": "1. Phân tích Không ngăn (NCA)",
        "definition": "Phương pháp đánh giá các chỉ số phơi nhiễm và thải trừ dược động học trực tiếp từ số liệu nồng độ thực nghiệm bằng tích phân diện tích hình thang và hồi quy pha cuối, không giả định số ngăn.",
        "role_in_tab2": "Thực thi qua hàm compute_nca_parameters() tại Phần 2.1 để xuất Cmax, Tmax, λz, AUC, AUMC, MRT_oral và Sinh khả dụng tuyệt đối F.",
        "formula_unit": "ΔAUC_i = 0.5·(C_{i-1}+C_i)·Δt_i [mg·h/L]",
        "example": "Bảng Tổng hợp NCA ở Phần 2.1 tính đồng thời cho toàn bộ công thức đường uống.",
        "related_topics": "SL2_B1, M2_1",
    },
    {
        "term_vi": "Nồng độ đỉnh & Thời điểm đạt đỉnh",
        "term_en": "Maximum Plasma Concentration & Time to Peak",
        "abbr": "Cmax, Tmax",
        "category": "1. Phân tích Không ngăn (NCA)",
        "definition": "Giá trị nồng độ huyết tương cao nhất quan sát được trực tiếp từ dữ liệu thực nghiệm (Cmax) và thời điểm tương ứng xuất hiện đỉnh đó (Tmax).",
        "role_in_tab2": "Tiêu chí cốt lõi để chọn vùng thời gian sau đỉnh (t > Tmax) ước lượng λz và đánh giá tốc độ hấp thu ban đầu của từng công thức.",
        "formula_unit": "Cmax [mg/L]; Tmax [h]",
        "example": "Công thức Nhanh có Tmax ngắn hơn và Cmax cao hơn Công thức Chậm ở cùng liều 100 mg.",
        "related_topics": "SL2_B1, M2_1",
    },
    {
        "term_vi": "Diện tích dưới đường cong nồng độ – thời gian",
        "term_en": "Area Under the Plasma Concentration-Time Curve",
        "abbr": "AUC_0-t, AUC_0-∞",
        "category": "1. Phân tích Không ngăn (NCA)",
        "definition": "Tích phân nồng độ thuốc trong huyết tương theo thời gian từ t = 0 đến điểm định lượng cuối t_last (AUC_0-t) và ngoại suy đến vô cùng (AUC_0-∞).",
        "role_in_tab2": "Đo tổng mức độ phơi nhiễm toàn thân; AUC_0-∞ dùng để tính Sinh khả dụng F và mẫu số chuẩn hóa trong Wagner-Nelson / Loo-Riegelman.",
        "formula_unit": "AUC_0-∞ = AUC_0-t + C_last / λz [mg·h/L]",
        "example": "Nếu AUC_0-t = 31.5 và C_last/λz = 2.5 mg·h/L thì AUC_0-∞ = 34.0 mg·h/L.",
        "related_topics": "SL2_B1, M2_1",
    },
    {
        "term_vi": "Diện tích mô-men bậc nhất",
        "term_en": "Area Under the First Moment Curve",
        "abbr": "AUMC_0-∞",
        "category": "1. Phân tích Không ngăn (NCA)",
        "definition": "Tích phân từ 0 đến vô cùng của tích số giữa thời gian và nồng độ huyết tương t·C(t).",
        "role_in_tab2": "Dùng trực tiếp để tính Thời gian lưu trung bình đường uống MRT_oral = AUMC_0-∞ / AUC_0-∞.",
        "formula_unit": "AUMC_0-∞ = AUMC_0-t + (t_last·C_last)/λz + C_last/λz² [mg·h²/L]",
        "example": "Cột ΔAUMC và AUMC tích lũy trong Bảng Hộp trắng NCA.",
        "related_topics": "SL2_B1, M2_1",
    },
    {
        "term_vi": "Thời gian lưu trung bình đường uống",
        "term_en": "Oral Mean Residence Time",
        "abbr": "MRT_oral",
        "category": "1. Phân tích Không ngăn (NCA)",
        "definition": "Thời gian trung bình một phân tử thuốc lưu lại trong hệ thống tính từ lúc uống (bao gồm thời gian hòa tan, đi qua thành ruột và phân bố/thải trừ toàn thân).",
        "role_in_tab2": "Truyền sang Phân hệ 4 để tính Thời gian hấp thu trung bình MAT = MRT_oral − MRT_IV phục vụ tương quan IVIVC Mức B.",
        "formula_unit": "MRT_oral = AUMC_0-∞ / AUC_0-∞ [h]",
        "example": "Viên giải phóng chậm có MRT_oral lớn hơn hẳn viên giải phóng nhanh.",
        "related_topics": "SL2_B1, M2_1",
    },
    {
        "term_vi": "Hằng số tốc độ thải trừ biểu kiến pha cuối",
        "term_en": "Apparent Terminal Elimination Rate Constant",
        "abbr": "λz",
        "category": "1. Phân tích Không ngăn (NCA)",
        "definition": "Độ dốc âm của đường hồi quy tuyến tính ln C(t) theo t trên các điểm cuối cùng sau Tmax phản ánh tốc độ suy giảm nồng độ ở pha cuối.",
        "role_in_tab2": "Được ước lượng tự động bằng thuật toán Smart λz Selection (tối đa hóa R²_adj trên k ≥ 3 điểm) để tính t1/2, AUC_extrap và AUMC_extrap.",
        "formula_unit": "λz = −slope(ln C vs t) [h⁻¹]; t1/2 = ln(2)/λz [h]",
        "example": "Cảnh báo: Với viên ER có Flip-Flop kinetics, λz đường uống có thể phản ánh ka chứ không phải k10.",
        "related_topics": "SL2_B3, SL2_A2, M2_1",
    },
    # --- Nhóm 2: Mô hình Ngăn & Hấp thu Đường uống ---
    {
        "term_vi": "Hằng số tốc độ hấp thu bậc 1",
        "term_en": "First-Order Absorption Rate Constant",
        "abbr": "ka",
        "category": "2. Mô hình Ngăn & Hấp thu Đường uống",
        "definition": "Tham số đặc trưng cho tốc độ chuyển thuốc theo động học bậc 1 từ ống tiêu hóa (ngăn hấp thu) vào ngăn trung tâm.",
        "role_in_tab2": "Ước lượng trong expander Khớp Mô hình Ngăn Đường uống ở Phần 2.1 (1, 2 hoặc 3 ngăn).",
        "formula_unit": "dA_GI/dt = −ka · A_GI [h⁻¹]",
        "example": "ka lớn cho đỉnh nồng độ cao và Tmax sớm; ka nhỏ làm phẳng đường cong nồng độ.",
        "related_topics": "SL2_B3, M2_2",
    },
    {
        "term_vi": "Thời gian tiềm tàng hấp thu",
        "term_en": "Absorption Lag Time",
        "abbr": "T_lag",
        "category": "2. Mô hình Ngăn & Hấp thu Đường uống",
        "definition": "Khoảng thời gian trễ từ khi uống thuốc (t = 0) đến khi dược chất bắt đầu xuất hiện trong tuần hoàn chung (do thấm ướt, rã viên, tháo rỗng dạ dày hoặc màng bao tan trong ruột).",
        "role_in_tab2": "Tùy chọn bật/tắt trong Khớp Mô hình Ngăn Đường uống tại Phần 2.1.",
        "formula_unit": "t' = max(t − T_lag, 0) [h]; C(t ≤ T_lag) = 0",
        "example": "T_lag = 0.25 h nghĩa là trong 15 phút đầu sau uống nồng độ huyết tương xấp xỉ 0.",
        "related_topics": "M2_2",
    },
    {
        "term_vi": "Động học Đảo pha",
        "term_en": "Flip-Flop Kinetics",
        "abbr": "Flip-Flop",
        "category": "2. Mô hình Ngăn & Hấp thu Đường uống",
        "definition": "Hiện tượng xảy ra khi tốc độ hấp thu/giải phóng chậm hơn tốc độ thải trừ thực của dược chất (ka < k10), khiến độ dốc pha cuối của đường cong uống phản ánh ka thay vì thải trừ hệ thống.",
        "role_in_tab2": "Giải thích tại sao Phân hệ 2 BẮT BUỘC nhận k10 và UIR c_δ(t) từ Phân hệ 1 chứ không được lấy λz của chính đường uống làm k10 khi giải chập viên ER.",
        "formula_unit": "ka < k10 (hoặc ka < λ_z,IV) ⇒ λ_z,oral ≈ ka",
        "example": "Viên ER có t1/2 biểu kiến 10 h trong khi thuốc tiêm IV có t1/2 thật chỉ 3 h.",
        "related_topics": "SL2_B3, M2_2",
    },
    {
        "term_vi": "Phương trình Bateman",
        "term_en": "Bateman Equation (1-Compartment Oral PK)",
        "abbr": "Bateman",
        "category": "2. Mô hình Ngăn & Hấp thu Đường uống",
        "definition": "Nghiệm giải tích mô tả nồng độ huyết tương theo thời gian của mô hình 1 ngăn với hấp thu bậc 1 (ka) và thải trừ bậc 1 (k10).",
        "role_in_tab2": "Nền tảng phương trình khớp 1 ngăn đường uống trong fit_oral_compartmental_model().",
        "formula_unit": "C(t) = [F·D·ka / (Vc·(ka − k10))]·(e^{-k10·t} − e^{-ka·t})",
        "example": "Chọn 'Mô hình 1 ngăn hấp thu bậc 1' ở Phần 2.1.",
        "related_topics": "SL2_B3, M2_2",
    },
    {
        "term_vi": "Thời gian hấp thu trung bình",
        "term_en": "Mean Absorption Time",
        "abbr": "MAT",
        "category": "2. Mô hình Ngăn & Hấp thu Đường uống",
        "definition": "Thời gian lưu trung bình của phân tử thuốc tại vị trí hấp thu (ống tiêu hóa) trước khi đi vào tuần hoàn chung.",
        "role_in_tab2": "Tính bằng hiệu số giữa MRT_oral (Phân hệ 2) và MRT_IV (Phân hệ 1) để dùng cho tương quan IVIVC Mức B ở Phân hệ 4.",
        "formula_unit": "MAT = MRT_oral − MRT_IV [h]; với hấp thu bậc 1: MAT = 1/ka",
        "example": "Nếu MRT_oral = 12.5 h và MRT_IV = 5.5 h thì MAT = 7.0 h.",
        "related_topics": "SL2_B1, M2_1",
    },
    # --- Nhóm 3: Giải chập Cân bằng Khối lượng (W-N & L-R) ---
    {
        "term_vi": "Phương pháp Giải chập Wagner-Nelson",
        "term_en": "Wagner-Nelson Method (1-Compartment)",
        "abbr": "W-N (1963)",
        "category": "3. Giải chập Cân bằng Khối lượng (W-N & L-R)",
        "definition": "Thuật toán giải chập dựa trên bảo toàn khối lượng cho mô hình 1 ngăn: lượng thuốc đã hấp thu bằng tổng lượng trong ngăn trung tâm cộng lượng đã thải trừ.",
        "role_in_tab2": "Được tính tự động và vẽ so sánh; chỉ chính xác cho thuốc 1 ngăn, thường ước lượng vọt ở pha đầu nếu thuốc có 2 ngăn.",
        "formula_unit": "A_abs(t)/Vc = C(t) + k10·AUC_{0-t} [mg/L]",
        "example": "Đường nét chấm màu cam trong đồ thị so sánh 4 phương pháp.",
        "related_topics": "SL2_I1, M2_3",
    },
    {
        "term_vi": "Phương pháp Giải chập Loo-Riegelman",
        "term_en": "Loo-Riegelman Method (2-Compartment)",
        "abbr": "L-R (1968)",
        "category": "3. Giải chập Cân bằng Khối lượng (W-N & L-R)",
        "definition": "Thuật toán giải chập cân bằng khối lượng mở rộng cho mô hình 2 ngăn bằng cách bổ sung chính xác lượng thuốc phân bố vào ngăn ngoại vi Xp(t)/Vc.",
        "role_in_tab2": "Là một trong hai phương pháp chuẩn của Phân hệ 2 khi Phân hệ 1 khóa mô hình 2 ngăn (cần k10, k12, k21).",
        "formula_unit": "A_abs(t)/Vc = C(t) + Xp(t)/Vc + k10·AUC_{0-t} [mg/L]",
        "example": "Bảng Giải chập Loo-Riegelman trong Hộp trắng hiển thị rõ cột Xp(t)/Vc.",
        "related_topics": "SL2_I1, M2_5",
    },
    {
        "term_vi": "Công thức Hình thang Chính xác Proost",
        "term_en": "Proost Exact Trapezoidal Integration for Xp/Vc",
        "abbr": "Proost (1985)",
        "category": "3. Giải chập Cân bằng Khối lượng (W-N & L-R)",
        "definition": "Biểu thức tích phân giải tích chính xác của phương trình vi phân ngăn ngoại vi với giả định nồng độ C(t) tuyến tính trên từng đoạn [t_{i-1}, t_i].",
        "role_in_tab2": "Được triển khai trực tiếp trong loo_riegelman_deconvolution() và modified_wagner_nelson_deconvolution(two_compartment_feathering) để loại bỏ sai số xấp xỉ Taylor khi Δt lớn.",
        "formula_unit": "(Xp/Vc)_i = (Xp/Vc)_{i-1}·e^{-k21·Δt} + (k12/k21)·C_{i-1}·(1−e^{-k21·Δt}) + ...",
        "example": "Xem Bước tính tay 1 bước trong Phương pháp 5.",
        "related_topics": "SL2_I1, M2_5",
    },
    {
        "term_vi": "Thời gian Hấp thu Hữu hạn & Bộ lọc Bình nguyên",
        "term_en": "Finite Absorption Time & Asymptotic Plateau Filter",
        "abbr": "F.A.T.",
        "category": "3. Giải chập Cân bằng Khối lượng (W-N & L-R)",
        "definition": "Khái niệm sinh dược học do Macheras & Chryssafidis (2020) đề xuất: quá trình hấp thu thuốc trong ống tiêu hóa kết thúc tại một thời điểm hữu hạn t_cutoff, sau đó lượng hấp thu tích lũy giữ bình nguyên không đổi.",
        "role_in_tab2": "Chế độ mặc định (plateau_fat) của Wagner-Nelson hiệu chỉnh, cắt bỏ sai số trôi dạt ở đuôi nồng độ thấp.",
        "formula_unit": "R_in(t ≥ t_cutoff) = 0 khi ΔA/Δt ≤ 0.02·max(R_in)",
        "example": "Khi F.A.T. kích hoạt, cột Hiệu chỉnh bình nguyên giữ %F_abs(t) ổn định ở 100%.",
        "related_topics": "SL2_I2, M2_4",
    },
    {
        "term_vi": "Động học Thải trừ Bão hòa Michaelis-Menten",
        "term_en": "Michaelis-Menten Saturable Elimination Kinetics",
        "abbr": "M-M (Vmax, Km)",
        "category": "3. Giải chập Cân bằng Khối lượng (W-N & L-R)",
        "definition": "Mô hình thải trừ phi tuyến phụ thuộc nồng độ khi hệ enzym chuyển hóa hoặc chất vận chuyển bị bão hòa ở liều cao.",
        "role_in_tab2": "Chế độ thứ 3 của Modified W-N (Hayashi 2001) cho phép tích phân đúng lượng thuốc thải trừ phi tuyến v_elim = Vmax·C/(Km+C).",
        "formula_unit": "v_elim = (V_max · C) / (K_m + C) [mg/h]",
        "example": "Dược chất phenytoin có K_m nằm ngay trong vùng nồng độ điều trị.",
        "related_topics": "SL2_I2, M2_4",
    },
    # --- Nhóm 4: Giải chập Số học (Volterra & Tikhonov) ---
    {
        "term_vi": "Phương trình Tích phân Volterra Loại 1",
        "term_en": "Volterra Integral Equation of the First Kind",
        "abbr": "Volterra Eq.",
        "category": "4. Giải chập Số học (Volterra & Tikhonov)",
        "definition": "Phương trình tích phân tuyến tính biểu diễn nồng độ đầu ra C_oral(t) là tích chập giữa tốc độ hấp thu chưa biết R_in(τ) và hạt nhân đáp ứng xung c_δ(t − τ).",
        "role_in_tab2": "Cơ sở toán học của Giải chập Số học cho mọi số ngăn (1, 2, 3 ngăn); rời rạc hóa thành hệ phương trình ma trận tam giác dưới K·r ≈ C_obs.",
        "formula_unit": "C_oral(t) = ∫₀^t R_in(τ)·c_δ(t−τ) dτ",
        "example": "Hỗ trợ hoàn hảo cả khi Phân hệ 1 khóa mô hình 3 ngăn.",
        "related_topics": "SL2_I3, M2_6",
    },
    {
        "term_vi": "Bài toán Ngược Đặt Không Chỉnh",
        "term_en": "Hadamard Ill-Posed Inverse Problem",
        "abbr": "Ill-Posed",
        "category": "4. Giải chập Số học (Volterra & Tikhonov)",
        "definition": "Bài toán ngược mà nghiệm không tồn tại duy nhất hoặc không ổn định (nhiễu rất nhỏ ở dữ liệu đầu ra C_obs gây dao động khổng lồ ở đầu vào R_in).",
        "role_in_tab2": "Giải thích tại sao giải chập số học Volterra nếu đặt λ = 0 sẽ xuất hiện gai răng cưa giả tạo trên R_in(t).",
        "formula_unit": "cond(K) >> 1 ⇒ δr / ||r|| ≤ cond(K) · (δC / ||C||)",
        "example": "Nhiễu định lượng ±2% làm tốc độ R_in dao động âm-dương nếu không điều chuẩn.",
        "related_topics": "SL2_A1, M2_6",
    },
    {
        "term_vi": "Điều chuẩn Tikhonov Bậc 1",
        "term_en": "First-Order Difference Tikhonov Regularization",
        "abbr": "Tikhonov (λ)",
        "category": "4. Giải chập Số học (Volterra & Tikhonov)",
        "definition": "Kỹ thuật ổn định nghiệm bài toán ngược bằng cách cộng thêm số hạng phạt chuẩn L2 của sai phân tốc độ hấp thu bậc thang λ_scale² ||D·r||₂² vào hàm mục tiêu.",
        "role_in_tab2": "Điều khiển trực tiếp qua thanh trượt Hệ số làm mượt Tikhonov λ ∈ [0.00, 0.20] ở Phần 2.2.",
        "formula_unit": "min_{r≥0} ||C_obs − K·r||₂² + scale²·||D·r||₂²",
        "example": "Giá trị λ = 0.02 làm trơn đẹp R_in(t) mà vẫn giữ C_tái tạo bám sát C_obs.",
        "related_topics": "SL2_I3, SL2_A1, M2_6",
    },
    {
        "term_vi": "Bình phương Tối thiểu Không âm",
        "term_en": "Non-Negative Least Squares",
        "abbr": "NNLS",
        "category": "4. Giải chập Số học (Volterra & Tikhonov)",
        "definition": "Thuật toán tối ưu lồi giải min ||A·r − b||₂² với ràng buộc chặt mọi phần tử nghiệm r_j ≥ 0 (Lawson & Hanson).",
        "role_in_tab2": "Triển khai qua scipy.optimize.nnls() trong numerical_deconvolution() để đảm bảo tốc độ hấp thu bậc thang R_in không bao giờ mang giá trị âm phi vật lý.",
        "formula_unit": "r_j ≥ 0 ∀ j = 1..M [mg/h]",
        "example": "Nhờ NNLS, ngay cả khi dữ liệu cuối sụt nhẹ, R_in vẫn được ghim ≥ 0.",
        "related_topics": "SL2_I3, M2_6",
    },
    {
        "term_vi": "Tốc độ Hấp thu Bậc thang Từng đoạn",
        "term_en": "Piecewise-Constant Staircase Input Rate",
        "abbr": "Staircase R_in",
        "category": "4. Giải chập Số học (Volterra & Tikhonov)",
        "definition": "Cách tham số hóa hàm tốc độ hấp thu R_in(τ) bằng các hằng số R_j trên từng khoảng lấy mẫu [t_{j-1}, t_j], cho phép tính giải tích chính xác ma trận chập K.",
        "role_in_tab2": "Biểu diễn trực tiếp trong cột 'Tốc độ bậc thang R_in (mg/h)' của Bảng Hộp trắng Volterra.",
        "formula_unit": "ΔA_j = R_j · (t_j − t_{j-1}) [mg]",
        "example": "Tổng cộng dồn các hình chữ nhật R_j·Δt_j tạo thành A_abs(t).",
        "related_topics": "SL2_I3, M2_6",
    },
    # --- Nhóm 5: Sinh khả dụng & Đầu ra IVIVC ---
    {
        "term_vi": "Sinh khả dụng Tuyệt đối",
        "term_en": "Absolute Bioavailability",
        "abbr": "F, F%",
        "category": "5. Sinh khả dụng & Đầu ra IVIVC",
        "definition": "Tỷ lệ tổng lượng dược chất nguyên vẹn đi vào được tuần hoàn hệ thống từ dạng uống so với liều tiêm tĩnh mạch tham chiếu (đã hiệu chỉnh khác biệt liều).",
        "role_in_tab2": "Tính trong NCA và lưu truyền sang Phân hệ 5, 6, 7 làm hệ số nhân liều hấp thu hiệu dụng (F · D_oral) khi tích chập tiến.",
        "formula_unit": "F = (AUC_0-∞,oral · D_ref) / (AUC_0-∞,IV · D_oral) [0–1]",
        "example": "Trên 3 công thức mẫu, F ≈ 0.85 (85%) do chuyển hóa bước một hoặc hấp thu chưa hoàn toàn.",
        "related_topics": "SL2_B2, M2_1",
    },
    {
        "term_vi": "Phần trăm Liều Uống Đã hấp thu",
        "term_en": "Percent of Oral Dose Absorbed",
        "abbr": "%F(t)",
        "category": "5. Sinh khả dụng & Đầu ra IVIVC",
        "definition": "Lượng thuốc tích lũy đã vào tuần hoàn chung tại thời điểm t tính theo phần trăm của tổng liều uống D_oral; đường cong này tiệm cận về sinh khả dụng tuyệt đối F × 100%.",
        "role_in_tab2": "Hiển thị tại Đồ thị 1 của Phần 2.2 và cột '%F(t) (% Liều)' trong các bảng giải chập; giúp so sánh trực quan lượng thuốc thực tế vào máu.",
        "formula_unit": "%F(t) = [A_abs(t) / D_oral] × 100% [tiệm cận F%]",
        "example": "Nếu F = 85%, đường %F(t) dừng ổn định ở mức ~85% chứ không lên tới 100%.",
        "related_topics": "SL2_B2",
    },
    {
        "term_vi": "Phân suất Hấp thu Chuẩn hóa",
        "term_en": "Normalized Fraction of Absorbed Dose",
        "abbr": "%F_abs(t)",
        "category": "5. Sinh khả dụng & Đầu ra IVIVC",
        "definition": "Lượng thuốc tích lũy đã hấp thu tại thời điểm t chia cho tổng lượng thuốc có thể hấp thu cuối cùng A_abs,∞; luôn nằm trong đoạn [0%, 100%].",
        "role_in_tab2": "Là đầu ra quan trọng nhất của Phân hệ 2 (Đồ thị 2) được truyền sang làm biến phụ thuộc Y trong hồi quy IVIVC Mức A ở Phân hệ 4.",
        "formula_unit": "%F_abs(t) = [A_abs(t) / A_abs,∞] × 100% [0–100%]",
        "example": "Kể cả khi F = 0.85, %F_abs(t) vẫn chuẩn hóa đạt 100% để đồng thang đo với %F_diss(t).",
        "related_topics": "SL2_B2, SL2_A2",
    },
    {
        "term_vi": "Tốc độ Hấp thu In Vivo Tức thời",
        "term_en": "In Vivo Instantaneous Input Rate",
        "abbr": "R_in(t)",
        "category": "5. Sinh khả dụng & Đầu ra IVIVC",
        "definition": "Lượng hoạt chất đi vào tuần hoàn hệ thống trong một đơn vị thời gian tại thời điểm t (đạo hàm bậc 1 của A_abs(t) theo thời gian).",
        "role_in_tab2": "Hiển thị ở Đồ thị 3 của Phần 2.2; dùng để phát hiện hấp thu bùng phát (burst), đa pha (pulsatile) hay nhiễu dao động răng cưa do λ quá nhỏ.",
        "formula_unit": "R_in(t) = dA_abs(t)/dt [mg/h]",
        "example": "Đỉnh của R_in(t) luôn xuất hiện sớm hơn đỉnh nồng độ huyết tương Tmax.",
        "related_topics": "SL2_B2, SL2_I3",
    },
    # --- Nhóm 6: Kiểm soát Chất lượng Dữ liệu & Giới hạn ---
    {
        "term_vi": "Ngưỡng Định lượng Dưới",
        "term_en": "Lower Limit of Quantitation",
        "abbr": "LLOQ",
        "category": "6. Kiểm soát Chất lượng Dữ liệu & Giới hạn",
        "definition": "Nồng độ thấp nhất của chất phân tích trong mẫu sinh học có thể được định lượng một cách đáng tin cậy với độ chính xác và độ chụm chấp nhận được.",
        "role_in_tab2": "Cấu hình tại ô 'LLOQ huyết tương cho NCA và thẩm định' ở đầu Phân hệ 2 để tự động lọc các điểm BLQ.",
        "formula_unit": "LLOQ ≥ 0 [mg/L]",
        "example": "Các mẫu C < LLOQ ở cuối kỳ bị cắt khỏi phép tính tích phân hình thang NCA.",
        "related_topics": "SL2_A2, M2_1",
    },
    {
        "term_vi": "Phần trăm Diện tích Ngoại suy",
        "term_en": "Percentage of Extrapolated AUC",
        "abbr": "%AUC_extrap",
        "category": "6. Kiểm soát Chất lượng Dữ liệu & Giới hạn",
        "definition": "Tỷ lệ phần trăm của phần diện tích ngoại suy từ t_last đến vô cùng (C_last/λz) so với tổng diện tích AUC_0-∞.",
        "role_in_tab2": "Chỉ báo kiểm soát chất lượng lịch lấy mẫu máu trong NCA; chuẩn FDA/EMA yêu cầu ≤ 20%.",
        "formula_unit": "%AUC_extrap = [(C_last/λz) / AUC_0-∞] × 100% [≤ 20%]",
        "example": "Nếu %AUC_extrap = 32% (> 20%), lịch lấy mẫu kết thúc quá sớm và cần kéo dài thời gian lấy mẫu.",
        "related_topics": "SL2_B1, SL2_A2, M2_1",
    },
    {
        "term_vi": "Ràng buộc Đơn điệu Không giảm",
        "term_en": "Monotonic Non-Decreasing Accumulation Constraint",
        "abbr": "Mono Acc.",
        "category": "6. Kiểm soát Chất lượng Dữ liệu & Giới hạn",
        "definition": "Điều kiện toán học bắt buộc lượng thuốc đã hấp thu tích lũy A_abs(t) không thể sụt giảm theo thời gian (vì thuốc đã vào máu không quay ngược lại ống tiêu hóa để biến mất khỏi tổng lượng hấp thu).",
        "role_in_tab2": "Thực thi bằng np.maximum.accumulate(a_abs) trong W-N và L-R, hoặc r ≥ 0 trong NNLS của Volterra; chênh lệch được ghi ở cột 'Điều chỉnh đơn điệu (mg)'.",
        "formula_unit": "A_abs(t_i) = max(A_abs(t_{i-1}), A_raw(t_i)) [mg]",
        "example": "Giúp khắc phục các nhịp tụt nhẹ do sai số định lượng sinh học ở vùng bình nguyên.",
        "related_topics": "M2_3, M2_5",
    },
]


# ==============================================================================
# 4. DỮ LIỆU MỤC F: HỆ THỐNG 8 CHỦ ĐỀ TỰ HỌC TỪ CƠ BẢN -> TRUNG CẤP -> NÂNG CAO
# ==============================================================================

TAB2_SELF_LEARNING_TOPICS: List[Dict[str, Any]] = [
    {
        "id": "SL2_B1",
        "level": "1. Cơ bản (Basic)",
        "title": "Bài B1: Từ Đường cong Nồng độ Đường uống C_oral(t) đến NCA (AUC, AUMC, MRT_oral & F)",
        "objectives": [
            "Giải thích được quy trình tiền xử lý ngưỡng LLOQ, chèn điểm gốc (0, 0) và thuật toán chọn pha cuối Smart λz trong tính toán NCA tại Phân hệ 2.",
            "Tính toán được các thông số AUC_0-t, AUC_0-∞, %AUC_extrap, MRT_oral, MAT và sinh khả dụng tuyệt đối F theo quy tắc hình thang tuyến tính.",
            "Đánh giá được độ tin cậy của kết quả AUC_0-∞ và F dựa trên tiêu chí %AUC_extrap ≤ 20% trên Bảng Diện tích Hình thang NCA.",
            "Sử dụng được bảng Hộp trắng NCA tại Phân hệ 2 để đối chiếu từng phân đoạn diện tích của các công thức thử nghiệm.",
        ],
        "prerequisites": "Đã hoàn thành Phân hệ 1 (khóa mô hình UIR và có AUC_0-∞,IV, MRT_IV).",
        "theory": r"""
- Phân tích Không ngăn (**NCA**) là bước chẩn đoán đầu tiên ngay khi nạp dữ liệu nồng độ đường uống $C_{oral}(t)$ tại Phân hệ 2. Thay vì áp đặt ngay một cấu trúc ngăn cứng nhắc, NCA sử dụng tích phân số học trực tiếp trên các điểm đo thực nghiệm để đánh giá mức độ phơi nhiễm thuốc toàn phần.
- **Tiền xử lý chuẩn trong `compute_nca_parameters()`:**
  1. Mọi điểm dưới ngưỡng định lượng (`C < LLOQ` hoặc `C = 0`) được gán bằng `0`, và phần đuôi dưới LLOQ sau $t_{last}$ bị cắt bỏ.
  2. Vì thuốc uống chưa thể xuất hiện tức thời trong máu tại $t = 0$, nếu mốc thời gian đầu tiên $t_0 > 0$, ứng dụng tự động chèn $(t = 0, C = 0)$ để đảm bảo diện tích hình thang đầu tiên $[0, t_0]$ được tính đủ.
- **Thuật toán Smart $\lambda_z$ Selection:** Tự động thử tất cả các tập gồm $k \ge 3$ điểm cuối nằm sau $T_{max}$, chọn đoạn thẳng bán lôgarit đạt $R^2_{adj}$ cao nhất (ưu tiên $AIC$ nhỏ nhất khi hòa) để ngoại suy phần đuôi $C_{last}/\lambda_z$.
""",
        "equations": r"""
$$\Delta AUC_i = \frac{C_{i-1} + C_i}{2}(t_i - t_{i-1}) \quad ; \quad AUC_{0-\infty} = AUC_{0-t} + \frac{C_{last}}{\lambda_z} \quad ; \quad \%AUC_{extrap} = \frac{C_{last}/\lambda_z}{AUC_{0-\infty}} \times 100\%$$
$$MRT_{oral} = \frac{AUMC_{0-\infty}}{AUC_{0-\infty}} \quad ; \quad MAT = MRT_{oral} - MRT_{IV} \quad ; \quad F = \frac{AUC_{0-\infty,oral} \cdot D_{ref}}{AUC_{0-\infty,IV} \cdot D_{oral}}$$
""",
        "diagram_type": "tab2_nca",
        "practical_example": r"""
- **Tình huống thực hành trên 3 Công thức Mẫu (Liều 100 mg):**
  - Với Công thức C (Nhanh), đỉnh $C_{max}$ đạt cao và sớm, diện tích tập trung nhiều ở $0 - 12\text{ h}$, phần ngoại suy sau $36\text{ h}$ rất nhỏ (`%AUC ngoại suy < 5%`).
  - Với Công thức A (Chậm), đỉnh thấp hơn và dải nồng độ kéo dài; nhưng nhờ giữ đường cong đủ dài ($36\text{ h}$) nên tổng $AUC_{0-\infty}$ vẫn đạt $\approx 34.0\text{ mg}\cdot\text{h/L}$ và tỷ lệ $F \approx 0.85$ ($85\%$) tương đương Công thức B và C.
""",
        "key_takeaways": [
            "Luôn kiểm tra `%AUC ngoại suy ≤ 20%` trước khi tin cậy giá trị AUC_0-∞ và Sinh khả dụng tuyệt đối F.",
            "Thời gian lưu trung bình MRT_oral kết hợp với MRT_IV (Phân hệ 1) tạo ra MAT = MRT_oral − MRT_IV dùng cho IVIVC Mức B.",
            "Mọi phân đoạn tính toán có thể đối chiếu từng dòng tại Bảng Diện tích Hình thang NCA.",
        ],
        "quiz": {
            "question": "Nếu một công thức thử nghiệm đường uống dừng lấy mẫu máu quá sớm khiến %AUC ngoại suy lên tới 34% (> 20%), hệ quả trực tiếp nhất đối với Phân hệ 2 là gì?",
            "options": [
                "A. Giá trị Cmax tăng gấp đôi.",
                "B. Giá trị AUC_0-∞, Sinh khả dụng F và mẫu số chuẩn hóa giải chập A_abs,∞ bị phụ thuộc nặng vào sai số ngoại suy vùng đuôi, làm sai lệch %F_abs(t).",
                "C. Thuật toán tự động chuyển sang mô hình 3 ngăn.",
                "D. Không ảnh hưởng gì đến phép giải chập.",
            ],
            "correct_idx": 1,
            "explanation": "Chính xác! Khi %AUC_extrap > 20%, hơn một phần năm tổng phơi nhiễm là con số ngoại suy chứ không phải đo đạc thực tế, khiến cả F lẫn mẫu số A_abs,∞ của giải chập mất độ tin cậy.",
        },
        "references_and_next": {
            "refs": "Gibaldi & Perrier (1982); US FDA Bioanalytical & BA/BE Guidance.",
            "next_topic_id": "SL2_B2",
            "next_topic_title": "Bài B2: Bản chất Phép Giải chập & Phân biệt %F(t), %F_abs(t), R_in(t)",
        },
    },
    {
        "id": "SL2_B2",
        "level": "1. Cơ bản (Basic)",
        "title": "Bài B2: Bản chất Phép Giải chập (Deconvolution) & Sự Khác biệt giữa %F(t), %F_abs(t) và R_in(t)",
        "objectives": [
            "Giải thích được bản chất bài toán ngược giải chập trong việc bóc tách quá trình hấp thu in vivo khỏi hàm đáp ứng xung đơn vị c_δ(t) của cơ thể.",
            "Phân biệt được định nghĩa, thứ nguyên và giá trị tiệm cận cuối kỳ của 3 đại lượng đầu ra tại Phần 2.2: %F(t), %F_abs(t) và R_in(t).",
            "Giải thích được cơ sở chuẩn hóa %F_abs(t) về thang [0%, 100%] để lập tương quan Level A tại Phân hệ 4 và lý do phải nhân lại hệ số F khi tích chập tại Phân hệ 5–7.",
            "Đối chiếu được hai đường cong %F(t) và %F_abs(t) trên bộ dữ liệu mẫu có F = 0.85 tại giao diện Phần 2.2 của Phân hệ 2.",
        ],
        "prerequisites": "Bài B1 và kiến thức về Hàm đáp ứng xung đơn vị UIR c_δ(t) từ Phân hệ 1.",
        "theory": r"""
- Đường cong nồng độ huyết tương sau khi uống $C_{oral}(t)$ là **kết quả trộn lẫn (tích chập)** của hai quá trình độc lập: (1) viên thuốc giải phóng và hấp thu vào máu với tốc độ $R_{in}(t)$, và (2) cơ thể phân bố và thải trừ thuốc theo hàm đáp ứng xung $c_{\delta}(t)$.
- **Phép Giải chập (*Deconvolution*)** dùng $c_{\delta}(t)$ đã khóa ở Phân hệ 1 để "gỡ bỏ" ảnh hưởng của cơ thể, trả lại đúng hồ sơ hấp thu thực sự tại ruột.
- **Ba đại lượng đầu ra cốt lõi tại Phần 2.2:**
  1. **$\%F(t)$ (% Liều uống vào máu):** So sánh lượng hấp thu tích lũy $A_{abs}(t)$ với tổng liều uống $D_{oral}$. Nếu sinh khả dụng tuyệt đối của thuốc là $F = 85\%$, đường này sẽ tiến tới $85\%$.
  2. **$\%F_{abs}(t)$ (Phân suất hấp thu chuẩn hóa):** So sánh $A_{abs}(t)$ với tổng lượng tối đa thực sự vào được tuần hoàn $A_{abs,\infty}$. Đường này **luôn tiến tới $100\%$**, giúp đưa về cùng thang đo $[0\%, 100\%]$ với độ hòa tan *in vitro* $\%F_{diss}(t)$ tại Phân hệ 4.
  3. **$R_{in}(t)$ ($\text{mg/h}$):** Tốc độ tức thời đưa thuốc vào máu tại mỗi thời điểm ($R_{in} = dA_{abs}/dt$).
""",
        "equations": r"""
$$C_{oral}(t) = \int_0^t R_{in}(\tau)\,c_{\delta}(t - \tau)\,d\tau \quad ; \quad \%F(t) = \frac{A_{abs}(t)}{D_{oral}} \times 100\% \quad \xrightarrow{t \to \infty} \quad F \times 100\%$$
$$\%F_{abs}(t) = \frac{A_{abs}(t)}{A_{abs,\infty}} \times 100\% = \frac{\%F(t)}{F\%} \times 100\% \quad \xrightarrow{t \to \infty} \quad 100\%$$
""",
        "diagram_type": "tab2_f_vs_fabs",
        "practical_example": r"""
- **Kiểm chứng trên Bộ dữ liệu Mẫu (`data/sample_datasets.py`):**
  - Với $D_{oral} = 100\text{ mg}$ và $F = 0.85$ (do chuyển hóa bước 1 qua gan mất $15\text{ mg}$), tại $t = 36\text{ h}$ lượng thuốc tích lũy vào tuần hoàn chung đạt $A_{abs,\infty} \approx 85\text{ mg}$.
  - Khi đó trên Đồ thị 1, `%F(36 h)` tiệm cận $\approx 85\%$; còn trên Đồ thị 2, `%F_abs(36 h)` chuẩn hóa đạt $100\%$ đúng bằng ngưỡng tối đa của đường hòa tan *in vitro* $100\%$.
""",
        "key_takeaways": [
            "%F(t) phản ánh sinh khả dụng tuyệt đối (tiệm cận F×100%), còn %F_abs(t) luôn chuẩn hóa về 100%.",
            "Phân hệ 4 (IVIVC Mức A) hồi quy %F_abs(t) theo %F_diss(t); Phân hệ 5–7 nhân lại với F·D_oral để bảo toàn nồng độ C_pred(t).",
            "Nếu nhầm lẫn dùng %F(t) = 85% hồi quy 1:1 với %F_diss(t) = 100% mà không tách F, mô hình sẽ mất tính vật lý.",
        ],
        "quiz": {
            "question": "Một viên giải phóng kéo dài (liều 100 mg) có độ hòa tan in vitro cuối kỳ đạt 100%, nhưng sinh khả dụng tuyệt đối chỉ đạt F = 0.70 (70%) do chuyển hóa bước một qua gan. Trên Phần 2.2, đại lượng nào sẽ tiệm cận 100% ở cuối kỳ để truyền sang Phân hệ 4 lập tương quan IVIVC Mức A?",
            "options": [
                "A. %F(t) (% Liều uống)",
                "B. %F_abs(t) (Phân suất hấp thu chuẩn hóa)",
                "C. Tốc độ hấp thu R_in(t)",
                "D. Cả hai %F(t) và %F_abs(t) đều tiệm cận 70%.",
            ],
            "correct_idx": 1,
            "explanation": "Chính xác! %F(t) sẽ dừng ở 70% (= F×100%), trong khi %F_abs(t) chia cho tổng lượng hấp thu được (70 mg) nên tiệm cận 100%, tương thích đồng thang đo với %F_diss(t) trong IVIVC Mức A.",
        },
        "references_and_next": {
            "refs": "FDA Guidance (1997); core/deconvolution.py.",
            "next_topic_id": "SL2_B3",
            "next_topic_title": "Bài B3: Động học Đảo pha (Flip-Flop Kinetics) & Vai trò của Tham chiếu Phân hệ 1",
        },
    },
    {
        "id": "SL2_B3",
        "level": "1. Cơ bản (Basic)",
        "title": "Bài B3: Động học Đảo pha (Flip-Flop Kinetics) trên Viên Giải phóng Kéo dài & Vai trò của Phân hệ 1",
        "objectives": [
            "Giải thích được cơ chế toán học từ phương trình Bateman khiến độ dốc pha cuối trên đồ thị Bán lôgarit bị chi phối bởi hằng số tốc độ nhỏ hơn giữa k_a và k10.",
            "Phân biệt được động học thuận chiều (k_a > k10) và động học đảo pha Flip-Flop (k_a < k10) trên dữ liệu viên giải phóng kéo dài.",
            "Giải thích được nguyên nhân không thể tự ý dùng λz của đường uống thay thế cho k10 từ Phân hệ 1 trong phép giải chập.",
            "Sử dụng được công cụ Khớp Mô hình Ngăn Đường uống tại Phần 2.1 để nhận diện hiện tượng đảo pha trên Công thức A (Chậm).",
        ],
        "prerequisites": "Bài B1 và kiến thức về phương trình Bateman / hằng số vi mô tại Phân hệ 1.",
        "theory": r"""
- Trong phương trình hấp thu bậc 1 một ngăn (Bateman), nồng độ huyết tương tỷ lệ với hiệu hai hàm mũ $e^{-\lambda_1 t} - e^{-k_a t}$. Khi thời gian kéo dài ra pha cuối, **số hạng có tốc độ nhỏ hơn (giảm chậm hơn) sẽ tồn tại lâu hơn và thống trị độ dốc pha cuối** trên đồ thị bán lôgarit!
- **Hai tình huống trái ngược:**
  1. **Dạng giải phóng ngay (IR) hoặc dung dịch:** $k_a \gg k_{10}$. Pha cuối có độ dốc $-k_{10}$, song song với đường tiêm tĩnh mạch (IV).
  2. **Viên giải phóng kéo dài (ER) — Động học Đảo pha (*Flip-Flop*):** Do viên thuốc chủ ý nhả thuốc rất chậm ($k_a < k_{10}$), tốc độ hấp thu từ ống tiêu hóa trở thành **bước giới hạn tốc độ (*rate-limiting step*)**. Khi đó, $\lambda_{z,\text{oral}}$ đo được thực chất lại bằng **$k_a$**, còn $t_{1/2}$ biểu kiến kéo dài gấp nhiều lần $t_{1/2}$ thật!
""",
        "equations": r"""
$$C_{1\text{-comp}}(t) = \frac{F \cdot D_{oral} \cdot k_a}{V_c (k_a - k_{10})}\left(e^{-k_{10}(t - T_{lag})} - e^{-k_a(t - T_{lag})}\right)$$
$$\text{Pha cuối } (t \gg T_{max}): \quad \text{slope}\left[\ln C(t)\right] = -\min(k_a,\; k_{10}) \quad \Longrightarrow \quad \text{Flip-Flop khi } k_a < k_{10}$$
""",
        "diagram_type": "tab2_flip_flop",
        "practical_example": r"""
- **Kiểm chứng thực hành ngay tại Phân hệ 2:**
  - Ở Phân hệ 1 (bộ mẫu IV), $\lambda_2 = 0.15\text{ h}^{-1}$ ($t_{1/2} = 4.62\text{ h}$), $k_{10} = 0.25\text{ h}^{-1}$.
  - Khi sang Phần 2.1, bật `Khớp Mô hình Ngăn Đường uống` cho **Công thức A (Chậm)**: ta thấy đường cong suy giảm chậm hơn hẳn đường IV do tốc độ giải phóng Weibull ($\alpha = 18.0\text{ h}^\beta$) chậm hơn pha thải trừ thật.
  - Nếu một nhà nghiên cứu không có dữ liệu IV ở Phân hệ 1 mà lấy nhầm $\lambda_{z,\text{oral}}$ làm $k_{10}$ để chạy Wagner-Nelson, giá trị $k_{10}AUC_{0-t}$ sẽ bị đánh giá sai hoàn toàn!
""",
        "key_takeaways": [
            "Ở viên ER, độ dốc pha cuối trên đồ thị Bán lôgarit thường phản ánh tốc độ giải phóng/hấp thu (ka), không phải thải trừ thực (k10).",
            "Do tính đối xứng của phương trình Bateman khi đổi chỗ ka và k10, cần dữ liệu IV tham chiếu ở Phân hệ 1 để phân biệt đúng.",
            "Cơ chế giải chập tại Phần 2.2 luôn lấy k10, k12, k21 và c_δ(t) từ Phân hệ 1 nhằm miễn nhiễm với sai lệch Flip-Flop.",
        ],
        "quiz": {
            "question": "Một dược chất tiêm tĩnh mạch có thời gian bán thải thật t1/2 = 2.5 giờ (k10 = 0.277 h⁻¹). Khi bào chế thành viên giải phóng kéo dài (ER) đường uống, t1/2 pha cuối quan sát được là 11 giờ. Giải thích khoa học đúng nhất là gì?",
            "options": [
                "A. Viên ER đã làm tổn thương chức năng thận của người tình nguyện.",
                "B. Đang xảy ra Động học Đảo pha (Flip-Flop kinetics): tốc độ giải phóng/hấp thu từ viên ER chậm hơn tốc độ thải trừ của thuốc (ka < k10), nên độ dốc pha cuối phản ánh ka.",
                "C. Thể tích phân bố Vc của thuốc đã tăng lên 4.4 lần.",
                "D. Sai số do quy tắc hình thang tuyến tính gây ra.",
            ],
            "correct_idx": 1,
            "explanation": "Chính xác! Mục đích thiết kế viên giải phóng kéo dài là kéo dài thời gian giải phóng để tốc độ hấp thu ka trở thành bước giới hạn tốc độ (Flip-Flop: ka < k10).",
        },
        "references_and_next": {
            "refs": "Rowland & Tozer (2011); Gibaldi & Perrier (1982).",
            "next_topic_id": "SL2_I1",
            "next_topic_title": "Bài I1: So sánh Wagner-Nelson (1 Ngăn) vs Loo-Riegelman / Proost 1985 (2 Ngăn)",
        },
    },
    {
        "id": "SL2_I1",
        "level": "2. Trung cấp (Intermediate)",
        "title": "Bài I1: So sánh Wagner-Nelson (1 Ngăn) vs Loo-Riegelman / Proost 1985 (2 Ngăn)",
        "objectives": [
            "Diễn giải được phương trình cân bằng khối lượng của phương pháp Wagner-Nelson (1 ngăn) và Loo-Riegelman (2 ngăn).",
            "Giải thích được ưu điểm của tích phân giải tích tuyến tính từng đoạn Proost (1985) so với công thức xấp xỉ Taylor gốc khi khoảng lấy mẫu Δt lớn.",
            "Phân tích được quy luật sai lệch vọt cao pha đầu khi áp dụng nhầm phương pháp Wagner-Nelson lên dược chất có động học 2 ngăn.",
            "Đối chiếu được sự sai khác giữa Wagner-Nelson, Loo-Riegelman và Volterra tại mục So sánh trực tiếp các Phương pháp Giải chập ở Phần 2.2.",
        ],
        "prerequisites": "Bài B2 và bộ tham số vi mô (Vc, k10, k12, k21) từ Phân hệ 1.",
        "theory": r"""
- **Sự khác biệt cấu trúc:** Wagner-Nelson giả định thuốc chỉ ở trong 1 ngăn đồng nhất $V_c$ và thải trừ trực tiếp qua $k_{10}$. Ngược lại, **Loo-Riegelman (1968)** thừa nhận một phần lớn thuốc vừa hấp thu sẽ nhanh chóng khuếch tán sang ngăn ngoại vi $X_p(t)$ với tốc độ $k_{12}C(t)$ và quay lại ngăn trung tâm với tốc độ $k_{21}(X_p/V_c)$.
- **Tại sao dùng Công thức Proost (1985)?** Bài báo gốc năm 1968 của Loo & Riegelman dùng khai triển Taylor giữ 2 số hạng $\Delta t$, gây sai số tích lũy khi khoảng lấy mẫu giữa các giờ máu muộn khá thưa ($\Delta t = 4\text{ h}$ hoặc $6\text{ h}$). **Proost (1985)** giải tích chính xác hàm $C(t)$ tuyến tính từng đoạn để cho ra hệ thức truy hồi khép kín chính xác tuyệt đối với lưới lấy mẫu bất kỳ.
- **Hướng sai lệch của Wagner-Nelson trên thuốc 2 ngăn:** Vì bỏ sót số hạng $+X_p(t)/V_c$ ở pha đầu (khi $X_p$ đang tăng nhanh) trong khi vẫn chia cho mẫu số $k_{10}AUC_{0-\infty}$, Wagner-Nelson thường **ước lượng vọt lên cao hơn thực tế** ở vùng $0 - 4\text{ h}$ (so với $X_p \to 0$ ở cuối kỳ).
""",
        "equations": r"""
$$\text{Wagner-Nelson: } \frac{A_{abs}(t)}{V_c} = C(t) + k_{10}AUC_{0-t} \quad \text{vs} \quad \text{Loo-Riegelman: } \frac{A_{abs}(t)}{V_c} = C(t) + \frac{X_p(t)}{V_c} + k_{10}AUC_{0-t}$$
$$\left(\frac{X_p}{V_c}\right)_i = \left(\frac{X_p}{V_c}\right)_{i-1} e^{-k_{21}\Delta t_i} + \frac{k_{12}}{k_{21}}C_{i-1}(1 - e^{-k_{21}\Delta t_i}) + \frac{k_{12}}{k_{21}}\frac{\Delta C_i}{\Delta t_i}\left(\Delta t_i - \frac{1 - e^{-k_{21}\Delta t_i}}{k_{21}}\right)$$
""",
        "diagram_type": "tab2_deconv_cmp",
        "practical_example": r"""
- **Thực hành đối chiếu trực tiếp ngay trên Phần 2.2:**
  - Nạp dữ liệu mẫu (Phân hệ 1 đang khóa mô hình 2 ngăn: $V_c=10, k_{10}=0.25, k_{12}=0.40, k_{21}=0.30$).
  - Mở expander `🔬 So sánh trực tiếp các Phương pháp Giải chập` cho Công thức C (Nhanh): quan sát **đường xanh dương (Loo-Riegelman)** và **đường xanh lá đứt nét (Volterra)** bám sát nhau rất chặt, trong khi **đường cam chấm (Wagner-Nelson)** vọt cao tách hẳn lên ở $t = 0.5 - 3\text{ h}$.
""",
        "key_takeaways": [
            "Loo-Riegelman (Proost 1985) khắc phục triệt để sai số bỏ sót mô ngoại vi Xp(t)/Vc cho dược chất 2 ngăn.",
            "Trên thuốc 1 ngăn (k12 = 0), phương trình Proost cho Xp/Vc = 0 và Loo-Riegelman thu về chính xác Wagner-Nelson.",
            "Nếu Phân hệ 1 khóa mô hình 3 ngăn, Loo-Riegelman 2 ngăn vẫn thiếu ngăn ngoại vi sâu; khi đó Volterra-Tikhonov chính xác hơn.",
        ],
        "quiz": {
            "question": "Đối với một dược chất có động học 2 ngăn rõ rệt (phân bố vào mô ngoại vi với k12, k21 > 0), vì sao phương pháp giải chập Wagner-Nelson (1 ngăn) thường ước lượng quá cao %F_abs(t) ở giai đoạn đầu kỳ so với phương pháp Loo-Riegelman (2 ngăn)?",
            "options": [
                "A. Vì Wagner-Nelson bỏ qua lượng thuốc đang tạm thời phân bố sang ngăn ngoại vi X_p(t)/V_c ở pha đầu, làm tỷ số hấp thu tích lũy bị đẩy lên cao giả tạo; Loo-Riegelman khắc phục bằng cách cộng thêm thành phần X_p(t)/V_c từ k12, k21.",
                "B. Vì Wagner-Nelson không dùng giá trị AUC của đường cong nồng độ đường uống.",
                "C. Vì Loo-Riegelman không cần thông số thải trừ k10 và dữ liệu IV tham chiếu.",
                "D. Vì Wagner-Nelson luôn tính sinh khả dụng F lớn hơn 100%.",
            ],
            "correct_idx": 0,
            "explanation": r"Chính xác! Ở giai đoạn đầu sau khi uống, thuốc vào máu vừa bị thải trừ vừa khuếch tán mạnh sang mô ngoại vi ($X_p(t)$). Phương trình Wagner-Nelson bỏ qua số hạng $+X_p(t)/V_c$ nhưng vẫn chia cho tổng lượng hấp thu cuối kỳ (khi $X_p \to 0$), nên $\%F_{abs}(t)$ đầu kỳ bị vọt cao. Loo-Riegelman (hiệu chỉnh Proost 1985) dùng $k_{10}, k_{12}, k_{21}$ từ Phân hệ 1 để tính chính xác phần phân bố mô này.",
        },
        "references_and_next": {
            "refs": "Wagner & Nelson (1963); Loo & Riegelman (1968); Proost (1985).",
            "next_topic_id": "SL2_I2",
            "next_topic_title": "Bài I2: Ba Cơ chế Wagner-Nelson Hiệu chỉnh (F.A.T., 2 Ngăn Wagner 1974 & Michaelis-Menten)",
        },
    },
    {
        "id": "SL2_I2",
        "level": "2. Trung cấp (Intermediate)",
        "title": "Bài I2: Ba Cơ chế Wagner-Nelson Hiệu chỉnh (F.A.T., 2 Ngăn Wagner 1974 & Michaelis-Menten)",
        "objectives": [
            "Giải thích được khái niệm thời gian hấp thu hữu hạn (F.A.T.) và cơ chế khóa bình nguyên chống trôi dạt ở pha cuối của chế độ `plateau_fat`.",
            "Phân biệt được 3 chế độ trong `modified_wagner_nelson_deconvolution()` (`plateau_fat`, `two_compartment_feathering`, `michaelis_menten`) về giả định và tính tương thích LTI sang Phân hệ 5–7.",
            "Áp dụng được phương trình hiệu chỉnh thải trừ bão hòa (V_max, K_m) khi dược chất không tuân theo động học thải trừ bậc 1.",
            "Thực hiện được thao tác chuyển đổi chế độ trong khung Cấu hình Tham số cho Phương pháp Wagner-Nelson Hiệu chỉnh trên giao diện Phân hệ 2.",
        ],
        "prerequisites": "Bài I1.",
        "theory": r"""
- Tại `core/deconvolution.py` (dòng 102–328), tùy chọn **Wagner-Nelson hiệu chỉnh (Modified W-N)** mở rộng phương pháp 1 ngăn theo 3 hướng tiếp cận trong y văn:
  1. **`plateau_fat` (F.A.T. & Bình nguyên — Macheras & Chryssafidis 2020):** Nhận định rằng hấp thu trong đường tiêu hóa dừng ở $t_{cutoff} < \infty$. Sau $T_{max}$, ứng dụng dò tìm điểm đầu tiên mà từ đó trở đi mọi tốc độ hấp thu đều $\le 2\%$ tốc độ cực đại ($\text{fat\_threshold} = 0.02$). Toàn bộ lượng tích lũy sau $t_{cutoff}$ được khóa phẳng ở $A_{plat}$ và $R_{in} = 0$, loại bỏ nhiễu đuôi và sai số ngoại suy $C_{last}/k_{10}$.
  2. **`two_compartment_feathering` (Wagner 1974):** Bù thêm lượng thuốc phân bố vào ngăn ngoại vi $X_p(t)/V_c$ bằng tích phân giải tích Proost (1985).
  3. **`michaelis_menten` (Hayashi et al. 2001):** Thay tốc độ thải trừ tuyến tính $k_{10}V_c C$ bằng tốc độ bão hòa enzym $\frac{V_{max}C}{K_m + C}$, rất hữu ích khi phân tích hồi cứu thuốc chuyển hóa bão hòa ở gan.
""",
        "equations": r"""
$$\text{F.A.T.: } \%F_{abs}(t) = \min\left(100\%, \frac{A_{abs,\text{mono}}(t)}{A_{plat}}\times 100\%\right) \quad \text{với } A_{plat} = A_{abs,\text{mono}}(t_{cutoff})$$
$$\text{Michaelis-Menten: } v_{elim}(t) = \frac{V_{max}\cdot C(t)}{K_m + C(t)} \implies A_{abs}(t) = V_c C(t) + \int_0^t v_{elim}(\tau)\,d\tau$$
""",
        "diagram_type": "tab2_workflow",
        "practical_example": r"""
- **Thực hành chuyển đổi 3 chế độ trên Giao diện:**
  - Chọn `Wagner-Nelson hiệu chỉnh (Modified W-N)` để mở tự động khung `⚙️ Cấu hình Tham số cho Phương pháp Wagner-Nelson Hiệu chỉnh`.
  - Chọn chế độ 1 (`plateau_fat`), mở Bảng Hộp trắng và xem cột `Hiệu chỉnh bình nguyên (mg)`: các điểm cuối sau khi đạt $99 - 100\%$ được khóa mượt thay vì trôi dạt lên xuống.
""",
        "key_takeaways": [
            "F.A.T. (Macheras 2020) phản ánh thực tế sinh lý thời gian lưu chuyển tiêu hóa hữu hạn và chống drift ở cuối đường cong.",
            "Chế độ Michaelis-Menten cần tham số V_max (mg/h) và K_m (mg/L) đáng tin cậy mới cho kết quả có giá trị khoa học.",
            "Nếu chuyển sang Phân hệ 5–7 (tích chập tuyến tính LTI), chỉ các kết quả giải chập tuyến tính (Loo-Riegelman / Volterra / W-N tuyến tính) mới đồng nhất toán học với UIR c_δ(t).",
        ],
        "quiz": {
            "question": "Nguyên lý cốt lõi của chế độ '1. Ổn định bình nguyên & Thời gian hấp thu hữu hạn (F.A.T.)' trong Wagner-Nelson hiệu chỉnh là gì?",
            "options": [
                "A. Giả định quá trình hấp thu kéo dài tới vô cùng (t → ∞).",
                "B. Xác định thời điểm dừng hấp thu sinh học thực tế t_cutoff khi tốc độ hấp thu giảm dưới 2% mức cực đại, từ đó khóa bình nguyên 100% và loại bỏ sai số ngoại suy đuôi.",
                "C. Tăng liều dùng đường uống lên gấp đôi.",
                "D. Chuyển mô hình 2 ngăn thành 3 ngăn.",
            ],
            "correct_idx": 1,
            "explanation": "Chính xác! Khi đường tiêu hóa không còn hấp thu thêm thuốc (sau t_cutoff), lượng hấp thu tích lũy phải giữ bình nguyên không đổi.",
        },
        "references_and_next": {
            "refs": "Macheras & Chryssafidis (2020); Wagner (1974); Hayashi et al. (2001).",
            "next_topic_id": "SL2_I3",
            "next_topic_title": "Bài I3: Giải chập Số học Volterra Bậc thang, Điều chuẩn Tikhonov & NNLS",
        },
    },
    {
        "id": "SL2_I3",
        "level": "2. Trung cấp (Intermediate)",
        "title": "Bài I3: Giải chập Số học Volterra Bậc thang, Điều chuẩn Sai phân Tikhonov & Ràng buộc NNLS",
        "objectives": [
            "Giải thích được cách xây dựng ma trận nhân chập tam giác dưới K từ hàm đáp ứng xung đơn vị c_δ(t) cho cả mô hình 1, 2 và 3 ngăn.",
            "Diễn giải được vai trò của toán tử điều chuẩn sai phân bậc nhất D·r và ràng buộc không âm NNLS trong giải thuật giải chập số học.",
            "Sử dụng được thanh trượt hệ số λ trên Phân hệ 2 để điều chỉnh độ trơn của đường tốc độ hấp thu R_in(t).",
            "Kiểm chứng được độ khớp tái tạo nghiệm bằng cách đối chiếu cột C_obs(t) và C_tái tạo(t) trong Bảng Giải chập Số học Volterra.",
        ],
        "prerequisites": "Kiến thức về hàm c_δ(t) tại Phân hệ 1 và phép tích phân chập LTI.",
        "theory": r"""
- **Tại sao là Chuẩn vàng FDA/EMA?** Giải chập số học (*Numerical Deconvolution*) không hề bị giới hạn bởi số ngăn $1$ hay $2$: chỉ cần Phân hệ 1 trả về tập các cặp hệ số đơn vị $[(c_1, \lambda_1), \dots, (c_n, \lambda_n)]$ (với $n = 1, 2$ hoặc $3$), ta tích phân giải tích chính xác trên từng đoạn $[t_{j-1}, t_j]$ để dựng ma trận $\mathbf{K}$.
- **Giải bằng NNLS có Điều chuẩn:** Để tránh tốc độ hấp thu $R_{in}(t)$ bị âm do nhiễu (vô nghĩa về mặt vật lý vì thuốc không tự chui ngược từ máu vào viên thuốc rồi thoát ra ngoài theo mô hình này), ứng dụng giải hệ phương trình mở rộng bằng `scipy.optimize.nnls` đảm bảo $r_j \ge 0$ trên mọi phân đoạn.
- **Công thức Điều chuẩn Bậc 1 thực tế (`core/deconvolution.py` dòng 476–488):** Ma trận $\mathbf{D}$ có $D_{j,j} = -1, D_{j,j+1} = +1$, phạt trực tiếp độ chênh lệch $|r_{j+1} - r_j|$ giữa hai khoảng thời gian liên tiếp với hệ số chuẩn hóa $\lambda \cdot \|\mathbf{K}\|_F / \|\mathbf{D}\|_F$.
""",
        "equations": r"""
$$K_{i,j} = \sum_{m=1}^{n} \frac{c_m}{\lambda_m}\left(e^{-\lambda_m(t_i - t_j)} - e^{-\lambda_m(t_i - t_{j-1})}\right) \quad (1 \le j \le i \le M)$$
$$\min_{\mathbf{r} \ge 0} \left\| \begin{bmatrix} \mathbf{K} \\ \text{scale}\cdot\mathbf{D} \end{bmatrix}\mathbf{r} - \begin{bmatrix} \mathbf{C}_{obs} \\ \mathbf{0} \end{bmatrix} \right\|_2^2 \quad \text{với } \text{scale} = \lambda \cdot \frac{\|\mathbf{K}\|_F}{\max(\|\mathbf{D}\|_F, 1.0)}$$
""",
        "diagram_type": "tab2_tikhonov",
        "practical_example": r"""
- **Thực hành tinh chỉnh $\lambda$ và kiểm tra Hộp trắng:**
  1. Kéo thanh trượt $\lambda$ về `0.00` và quan sát Đồ thị 3 ($R_{in}(t)$): các gợn sóng nhỏ do nhiễu nồng độ hiện rõ.
  2. Tăng lên $\lambda = 0.02$ (mặc định): đường $R_{in}(t)$ trở nên trơn tru, đơn đỉnh hợp lý.
  3. Mở Bảng Hộp trắng `Bảng Giải chập Số học Volterra`: so sánh cột `C_obs(t)` và `C_tái tạo(t)` — sự sai khác bình phương trung bình rất nhỏ chứng tỏ giải chập đạt cân bằng tối ưu.
""",
        "key_takeaways": [
            "Giải chập Số học Volterra tương thích hoàn hảo với cả mô hình 1, 2 và 3 ngăn từ Phân hệ 1.",
            "Điều chuẩn Tikhonov bậc 1 trong mã nguồn phạt độ nhảy |r_{j+1} − r_j| và tự động quy đổi tỷ lệ theo chuẩn Frobenius của ma trận K.",
            "Luôn đối chiếu cột C_tái tạo(t) với C_obs(t) trong Hộp trắng để đảm bảo điều chuẩn không làm bóp méo nồng độ dự đoán.",
        ],
        "quiz": {
            "question": "Ưu điểm mô hình hóa cốt lõi của phương pháp Giải chập Số học (Volterra - Tikhonov) khi xây dựng IVIVC Level A so với Wagner-Nelson hay Loo-Riegelman là gì, và vì sao thuật toán luôn ràng buộc tốc độ hấp thu R_in(t) ≥ 0 kèm làm mượt vừa phải?",
            "options": [
                "A. Áp dụng tổng quát cho cả mô hình 1, 2 và 3 ngăn trực tiếp từ hàm UIR c_δ(t); ràng buộc R_in(t) ≥ 0 bảo đảm tính hợp lý sinh lý (thuốc hấp thu một chiều vào máu) và làm mượt vừa phải giúp chống khuếch đại nhiễu đo nồng độ máu.",
                "B. Không cần hàm đáp ứng xung đơn vị c_δ(t) từ Phân hệ 1.",
                "C. Luôn ép %F_abs(t) phải trùng 1:1 với đường cong hòa tan in vitro.",
                "D. Chỉ dùng để tính ngưỡng định lượng LLOQ của máy sắc ký.",
            ],
            "correct_idx": 0,
            "explanation": r"Chính xác! Giải chập số học Volterra sử dụng trực tiếp hàm $c_{\delta}(t)$ cho bất kỳ số ngăn nào (1, 2 hay 3 ngăn). Ràng buộc không âm $R_{in}(t) \ge 0$ phản ánh bản chất vật lý hấp thu một chiều từ ống tiêu hóa vào tuần hoàn, còn điều chuẩn làm mượt $\lambda$ giúp tốc độ hấp thu không bị răng cưa do nhiễu phân tích máu.",
        },
        "references_and_next": {
            "refs": "Verotta (1996); Cutler (1978); Lawson & Hanson (NNLS); FDA Guidance (1997).",
            "next_topic_id": "SL2_A1",
            "next_topic_title": "Bài A1: Bản chất Đặt Không chỉnh (Ill-Posedness) & Sự Đánh đổi Bias–Variance khi Chọn λ",
        },
    },
    {
        "id": "SL2_A1",
        "level": "3. Nâng cao (Advanced)",
        "title": "Bài A1: Bản chất Đặt Không chỉnh (Hadamard Ill-Posedness) & Đánh đổi Bias–Variance khi Chọn λ",
        "objectives": [
            "Giải thích được 3 tiêu chuẩn đặt chỉnh Hadamard và nguyên nhân tích phân chập tạo ra bài toán ngược đặt không chỉnh do suy giảm phổ giá trị suy biến.",
            "Phân tích được sự đánh đổi giữa phương sai nhiễu (Variance khi λ nhỏ) và độ chệch làm phẳng đỉnh (Bias khi λ lớn) trong lựa chọn tham số điều chuẩn λ.",
            "Áp dụng được nguyên lý cân bằng sai số tái tạo theo mức CV phân tích (1%–5%) để định hướng chọn vùng λ hợp lý trên Phân hệ 2.",
            "Nhận diện được hiện tượng làm mượt quá mức (Over-smoothing) qua dấu hiệu bẹt đỉnh và phình đuôi trên bảng so sánh C_tái tạo(t) với C_obs(t).",
        ],
        "prerequisites": "Bài I3 và kiến thức đại số tuyến tính về chuẩn ma trận / giá trị suy biến.",
        "theory": r"""
- Theo định nghĩa của Hadamard, một bài toán là **đặt chỉnh (*well-posed*)** khi nghiệm (1) tồn tại, (2) duy nhất, và (3) liên tục theo dữ liệu đầu vào. Phép chập tiến $\mathbf{C} = \mathbf{K}\mathbf{r}$ có phổ giá trị suy biến $\sigma_k$ tắt nhanh về $0$, tức là một **bộ lọc thông thấp** làm mượt mọi gai nhọn của $R_{in}(t)$.
- Do đó khi giải ngược (nhân với $\sigma_k^{-1}$), thành phần nhiễu tần số cao $\delta \mathbf{C}$ trên nồng độ máu bị nhân với các hệ số $\sigma_k^{-1}$ rất lớn!
- **Sự Đánh đổi Bias – Variance qua $\lambda$:**
  - $\lambda \to 0$: **Bias thấp** ($C_{\text{tái tạo}} \approx C_{obs}$), nhưng **Variance cực lớn** ($R_{in}(t)$ dao động mạnh, dễ cắt mất ý nghĩa đỉnh hấp thu sinh lý).
  - $\lambda$ quá lớn ($\ge 0.15$): **Variance $\approx 0$** (đường $R_{in}$ rất phẳng), nhưng **Bias lớn** — đường $C_{\text{tái tạo}}(t)$ bị kéo trễ xuống dưới đỉnh $C_{max}$ thực nghiệm, làm sai lệch tương quan IVIVC Mức A và Level C!
- **Nguyên tắc lựa chọn ($\text{Morozov Discrepancy Principle / L-Curve}$):** Chọn $\lambda$ sao cho sai số giữa $C_{\text{tái tạo}}$ và $C_{obs}$ tương đương mức nhiễu phân tích sinh học kỳ vọng (thường CV phân tích $\approx 2 - 5\%$), tương ứng $\lambda \approx 0.01 - 0.04$ trong ứng dụng.
""",
        "equations": r"""
$$\|\mathbf{C}_{obs} - \mathbf{K}\hat{\mathbf{r}}(\lambda)\|_2 \quad \text{(Chuẩn phần dư tái tạo tăng theo }\lambda\text{)} \quad \text{vs} \quad \|\mathbf{D}\hat{\mathbf{r}}(\lambda)\|_2 \quad \text{(Chuẩn độ nhám tốc độ hấp thu giảm theo }\lambda\text{)}$$
$$\text{Tiêu chuẩn cân bằng: } \frac{\|\mathbf{C}_{obs} - \mathbf{C}_{\text{tái tạo}}(\lambda)\|_2}{\|\mathbf{C}_{obs}\|_2} \approx \text{CV}_{\text{phân tích}} \in [1\%,\ 5\%]$$
""",
        "diagram_type": "tab2_tikhonov",
        "practical_example": r"""
- **Thí nghiệm Nhạy độ thực tế trên Phân hệ 2:**
  - Dùng Công thức B (Trung bình), lần lượt thử $\lambda = 0.00$, $\lambda = 0.02$ và $\lambda = 0.20$.
  - Kiểm tra giá trị trên Bảng Hộp trắng Volterra ở giờ thứ $3 - 6\text{ h}$ (quanh vùng đỉnh $C_{max}$): ở $\lambda = 0.02$, `C_tái tạo(t)` chỉ lệch $< 1\%$ so với `C_obs(t)` trong khi `R_in(t)` rất sạch; ở $\lambda = 0.20$, `C_tái tạo` bị sụt rõ dưới `C_obs` ở đỉnh và đẩy vọt lên ở pha muộn (làm trễ giả tạo $T_{max}$).
""",
        "key_takeaways": [
            "Không tồn tại một giá trị λ duy nhất đúng cho mọi bộ dữ liệu; λ = 0.02 là điểm khởi đầu hợp lý nhưng luôn cần kiểm chứng lại trên C_tái tạo vs C_obs.",
            "C_tái tạo(t) lệch có hệ thống dưới Cmax của C_obs(t) là dấu hiệu chắc chắn của làm mượt quá mức (Over-smoothing).",
            "Khi dữ liệu nồng độ lấy mẫu quá thưa (Δt lớn), cả ma trận bậc thang lẫn bất kỳ điều chuẩn nào đều không thể khôi phục chính xác cấu trúc hấp thu đa đỉnh nhanh.",
        ],
        "quiz": {
            "question": "Khi xem Bảng Giải chập Số học Volterra với λ = 0.18, bạn phát hiện C_tái tạo(t) ở quanh Tmax thấp hơn hẳn C_obs(t) tới 15%, còn phần đuôi lại cao hơn C_obs(t). Kết luận chẩn đoán nào đúng nhất?",
            "options": [
                "A. Mô hình bị thiếu làm mượt (Under-regularized), cần tăng λ lên 0.50.",
                "B. Mô hình đang bị làm mượt quá mức (Over-smoothing): hình phạt λ quá lớn làm bẹt đỉnh R_in(t), cần giảm λ xuống vùng 0.01–0.05.",
                "C. Phải đổi sang đường tiêm truyền tĩnh mạch ở Phân hệ 1.",
                "D. Lỗi do LLOQ quá nhỏ.",
            ],
            "correct_idx": 1,
            "explanation": "Chính xác! Khi λ quá lớn, hình phạt ||D·r||₂² ép R_in(t) dàn phẳng theo thời gian thay vì tạo đỉnh hấp thu sắc nét, dẫn tới C_tái tạo bị bẹt đỉnh và phình đuôi.",
        },
        "references_and_next": {
            "refs": "Hansen, P. C. (Rank-Deficient and Discrete Ill-Posed Problems); Verotta (1996).",
            "next_topic_id": "SL2_A2",
            "next_topic_title": "Bài A2: Lan truyền Sai số từ Phân hệ 2 sang Mô hình IVIVC (Phân hệ 4) & Thẩm định %PE (Phân hệ 5)",
        },
    },
    {
        "id": "SL2_A2",
        "level": "3. Nâng cao (Advanced)",
        "title": "Bài A2: Lan truyền Sai số từ LLOQ, Ngoại suy Đuôi & Phương pháp Giải chập sang Phân hệ 4–7",
        "objectives": [
            "Xác định được các biến đầu ra cốt lõi từ Phân hệ 2 (%F_abs(t), F, MRT_oral, Cmax, AUC) truyền sang Phân hệ 4 và Phân hệ 5–7.",
            "Phân tích được nguyên nhân sai số %PE(Cmax) gia tăng ở Phân hệ 5 khi bất tương xứng cấu trúc ngăn giữa phép giải chập (Phân hệ 2) và phép tích chập (Phân hệ 5).",
            "Đánh giá được tác động của việc cắt LLOQ quá cao hoặc ngoại suy %AUC_extrap > 20% đến sinh khả dụng F và mẫu số chuẩn hóa A_abs,∞.",
            "Thực hiện được quy trình kiểm tra nghiệm thu Phân hệ 2 (%AUC_extrap ≤ 20%, R²_λz ≥ 0.85, thứ hạng %F_abs và phương pháp giải chập đồng nhất) trước khi chuyển sang Phân hệ 4.",
        ],
        "prerequisites": "Hoàn thành các bài B1–B3 và I1–I3.",
        "theory": r"""
- Mọi kết quả của Phân hệ 2 không dừng lại tại chỗ mà trực tiếp nuôi sống các phân hệ sau:
  - **`deconv_stage[form][selected_deconv_method]['pct_F_abs']`** $\longrightarrow$ biến mục tiêu $Y$ của tương quan **IVIVC Mức A** tại Phân hệ 4.
  - **`oral_nca_stage['by_formulation'][form]['F']`** $\longrightarrow$ hệ số sinh khả dụng $F$ dùng để quy đổi liều hấp thu hiệu dụng trong phép tích chập tiến tại **Phân hệ 5, 6, 7**.
  - **`MRT` & `Cmax, AUC_0_t, AUC_0_inf`** $\longrightarrow$ dùng cho **Mức B, Mức C/D** tại Phân hệ 4 và làm giá trị thực nghiệm (**Obs**) tính `%PE` tại Phân hệ 5.
- **Hiện tượng tự hủy lẫn nhau nếu chọn sai phương pháp giải chập:**
  - Nếu dùng Wagner-Nelson 1 ngăn cho thuốc 2 ngăn ở Phân hệ 2, đường $\%F_{abs}(t)$ sẽ bị cong lồi sớm; khi đem hồi quy tuyến tính với $\%F_{diss}(t)$ ở Phân hệ 4 rồi lại chạy tích chập tiến với hàm UIR 2 ngăn ở Phân hệ 5, sự **bất tương xứng toán học giữa giải chập (1 ngăn) và tích chập (2 ngăn)** sẽ đẩy sai số dự đoán `%PE` của $C_{max}$ vượt ngưỡng $10 - 15\%$ của FDA!
""",
        "equations": r"""
$$\text{Giải chập (Phân hệ 2): } R_{in} \approx \mathcal{K}_{deconv}^{-1}(C_{obs}) \quad \longrightarrow \quad \text{IVIVC (Phân hệ 4)} \quad \longrightarrow \quad \text{Tích chập (Phân hệ 5): } C_{pred} = \mathcal{K}_{2\text{-comp}} * R_{in,pred}$$
$$\text{Điều kiện nhất quán toán học: } \mathcal{K}_{deconv} \equiv \mathcal{K}_{2\text{-comp}} \quad \Longleftrightarrow \quad \text{Ưu tiên Loo-Riegelman / Volterra-Tikhonov!}$$
""",
        "diagram_type": "tab2_workflow",
        "practical_example": r"""
- **Checklist Nghiệm thu Phân hệ 2 trước khi sang Phân hệ 3 & 4:**
  1. Kiểm tra Bảng NCA: Mọi công thức đều có `%AUC ngoại suy ≤ 20%`, $R^2_{\lambda_z} \ge 0.85$, và giá trị $F$ giữa các công thức hợp lý về mặt sinh dược học.
  2. Kiểm tra thứ tự giải phóng – hấp thu trên Đồ thị 2 (`%F_abs(t)`): công thức Nhanh > Trung bình > Chậm (điều kiện cần để có IVIVC xếp hạng tốt).
  3. Kiểm tra sự khớp giữa `Loo-Riegelman` và `Volterra - Tikhonov` ($\lambda \approx 0.02$), chọn một trong hai phương pháp này làm `Phương pháp Giải chập chính thức` trước khi chuyển sang Phân hệ 4.
""",
        "key_takeaways": [
            "Bắt buộc phải đồng nhất giả định số ngăn giữa Giải chập (Phân hệ 2) và Tích chập (Phân hệ 5–7); dùng W-N 1 ngăn cho thuốc 2 ngăn làm tăng giả tạo %PE của Cmax.",
            "Thứ hạng tốc độ %F_abs(t) phải phản ánh đúng thứ tự Nhanh > Trung bình > Chậm trước khi xây dựng tương quan IVIVC.",
            "Cắt LLOQ quá cao làm mất pha cuối sẽ méo cả F lẫn mẫu số A_abs,∞ của toàn bộ chuỗi mô phỏng phía sau.",
        ],
        "quiz": {
            "question": "Tại sao FDA (1997) và thiết kế ứng dụng khuyến cáo chọn Loo-Riegelman (khi 2 ngăn) hoặc Giải chập Số học Volterra-Tikhonov làm phương pháp chính thức truyền sang Phân hệ 4 thay vì Wagner-Nelson 1 ngăn nếu thuốc có pha phân bố 2 ngăn?",
            "options": [
                "A. Vì tính toán lâu hơn.",
                "B. Để đảm bảo phép giải chập ngược (Phân hệ 2) sử dụng cùng cấu trúc hạt nhân đa ngăn c_δ(t) với phép tích chập tiến (Phân hệ 5, 6, 7), tránh sai lệch hệ thống %PE Cmax khi thẩm định.",
                "C. Vì Wagner-Nelson không tính được F.",
                "D. Vì Volterra luôn cho R² = 1.0.",
            ],
            "correct_idx": 1,
            "explanation": "Chính xác! Tính nhất quán toán học giữa toán tử giải chập ngược ở Phân hệ 2 và toán tử tích chập tiến ở Phân hệ 5 (dựa trên cùng hàm UIR c_δ(t)) là chìa khóa để đạt %PE ≤ 10%.",
        },
        "references_and_next": {
            "refs": "FDA (1997); EMA (2014); Cardot & Davit (2012) AAPS J.",
            "next_topic_id": "SL2_B1",
            "next_topic_title": "Ôn tập lại Lộ trình Từ đầu (Bài B1: NCA & LLOQ) hoặc chuyển sang Phân hệ 3 (Động học Hòa tan In Vitro)",
        },
    },
]


# ==============================================================================
# 5. DỮ LIỆU MỤC G: NGÂN HÀNG 16 CÂU HỎI GỢI Ý (4 NHÓM TƯ DUY × 3 CẤP ĐỘ)
# ==============================================================================

TAB2_GUIDING_QUESTIONS: List[Dict[str, Any]] = [
    # --- 7.1. CÂU HỎI HIỂU KHÁI NIỆM ---
    {
        "id": "GQ2_01",
        "q_type": "7.1. Câu hỏi hiểu khái niệm",
        "level": "1. Cơ bản",
        "format": "Trắc nghiệm 4 lựa chọn",
        "question": "Trong Phân hệ 2, đại lượng %F_abs(t) khác với %F(t) ở điểm cơ bản nào?",
        "options": [
            "A. %F(t) là phần trăm liều uống đã vào máu (tiệm cận về sinh khả dụng F×100%), còn %F_abs(t) chuẩn hóa trên tổng lượng hấp thu được A_abs,∞ nên luôn tiệm cận 100%.",
            "B. Không có sự khác nhau, hai đại lượng luôn bằng nhau ở mọi thuốc.",
            "C. %F_abs(t) luôn nhỏ hơn %F(t).",
            "D. %F(t) dùng để vẽ ở Phân hệ 4, còn %F_abs(t) không dùng.",
        ],
        "correct_idx": 0,
        "hint": "Xét trường hợp thuốc có sinh khả dụng tuyệt đối F = 85% (0.85) như bộ dữ liệu mẫu.",
        "explanation": "Đúng! %F(t) = A_abs(t)/D_oral × 100% dừng ở mức F% (ví dụ 85%), còn %F_abs(t) = A_abs(t)/A_abs,∞ × 100% luôn đạt 100% để đồng thang đo với %F_diss(t) ở Phân hệ 4.",
    },
    {
        "id": "GQ2_02",
        "q_type": "7.1. Câu hỏi hiểu khái niệm",
        "level": "1. Cơ bản",
        "format": "Trắc nghiệm 4 lựa chọn",
        "question": "Phép Giải chập (Deconvolution) sử dụng hai thành phần đầu vào nào để truy hồi tốc độ hấp thu R_in(t)?",
        "options": [
            "A. Độ cứng viên thuốc và độ hòa tan in vitro.",
            "B. Đường cong nồng độ huyết tương đường uống C_oral(t) (Phân hệ 2) và Hàm đáp ứng xung đơn vị UIR c_δ(t) (từ Phân hệ 1).",
            "C. Chỉ cần LLOQ và cân nặng người tình nguyện.",
            "D. Chỉ cần giá trị Cmax và Tmax.",
        ],
        "correct_idx": 1,
        "hint": "Xem Sơ đồ Hệ thống LTI Deconvolution.",
        "explanation": "Đúng! Vì C_oral(t) = R_in(t) * c_δ(t), phép giải chập cần biết đầu ra C_oral(t) và đặc tính đáp ứng hệ thống c_δ(t) đã khóa ở Phân hệ 1.",
    },
    {
        "id": "GQ2_03",
        "q_type": "7.1. Câu hỏi hiểu khái niệm",
        "level": "1. Cơ bản",
        "format": "Trắc nghiệm 4 lựa chọn",
        "question": "Thời gian hấp thu trung bình MAT trong dược động học có ý nghĩa là gì và được tính như thế nào?",
        "options": [
            "A. Thời gian đạt nồng độ đỉnh Tmax.",
            "B. Thời gian trung bình phân tử thuốc lưu tại vị trí hấp thu trước khi vào tuần hoàn chung: MAT = MRT_oral − MRT_IV.",
            "C. Tổng của MRT_oral và MRT_IV.",
            "D. Thời gian bán thải pha cuối t1/2.",
        ],
        "correct_idx": 1,
        "hint": "Áp dụng tính chất cộng tính của Thời gian lưu trung bình (MRT) trong hệ thống tuyến tính mắc nối tiếp.",
        "explanation": "Đúng! Theo lý thuyết mô-men thống kê, MRT_oral bằng thời gian lưu tại ống tiêu hóa (MAT) cộng với thời gian lưu trong tuần hoàn chung (MRT_IV), suy ra MAT = MRT_oral − MRT_IV.",
    },
    {
        "id": "GQ2_04",
        "q_type": "7.1. Câu hỏi hiểu khái niệm",
        "level": "2. Trung cấp",
        "format": "Trắc nghiệm 4 lựa chọn",
        "question": "Trong phân tích phi ngăn (NCA) cho dữ liệu đường uống, vì sao cần tự động chèn thêm điểm gốc (t = 0, C = 0) khi mốc lấy mẫu đầu tiên bắt đầu ở t₀ > 0 (ví dụ t₀ = 0.5 h)?",
        "options": [
            "A. Để tăng giá trị Cmax.",
            "B. Vì ngay tại thời điểm vừa nuốt thuốc đường uống (t = 0), nồng độ thuốc trong máu chắc chắn bằng 0; việc chèn (0, 0) giúp hình thang đầu tiên [0, t₀] không bị bỏ sót.",
            "C. Vì thuật toán Python báo lỗi nếu không có số 0.",
            "D. Cả tiêm tĩnh mạch Bolus cũng được chèn (0, 0).",
        ],
        "correct_idx": 1,
        "hint": "Lưu ý: Với tiêm tĩnh mạch Bolus (is_iv=True), C(0) > 0 nên tuyệt đối không chèn (0, 0).",
        "explanation": "Đúng! Ở đường uống (is_iv=False), trước thời điểm uống nồng độ là 0; thiếu gốc (0, 0) sẽ làm mất phần diện tích hình tam giác 0.5·t₀·C₀ trong AUC_0-t.",
    },
    # --- 7.2. CÂU HỎI HIỂU PHƯƠNG PHÁP ---
    {
        "id": "GQ2_05",
        "q_type": "7.2. Câu hỏi hiểu phương pháp",
        "level": "2. Trung cấp",
        "format": "Trắc nghiệm 4 lựa chọn",
        "question": "Khi nào nên ưu tiên chọn 'Loo-Riegelman (2 ngăn - Proost 1985)' hoặc 'Volterra - Tikhonov' thay cho 'Wagner-Nelson (1 ngăn)'?",
        "options": [
            "A. Khi mô hình tham chiếu đã khóa ở Phân hệ 1 là mô hình 2 ngăn hoặc 3 ngăn (k12 > 0).",
            "B. Khi chỉ có 2 điểm lấy mẫu máu.",
            "C. Khi dữ liệu không có nồng độ đường uống.",
            "D. Khi muốn giá trị %F_abs(t) ở giờ đầu tiên cao hơn thực tế.",
        ],
        "correct_idx": 0,
        "hint": "Wagner-Nelson giả định k12 = k21 = 0 (không có ngăn ngoại vi).",
        "explanation": "Đúng! Khi Phân hệ 1 xác định thuốc phân bố 2 hoặc 3 ngăn, Wagner-Nelson 1 ngăn bỏ qua thành phần X_p(t)/V_c nên ước lượng sai lệch pha hấp thu đầu kỳ.",
    },
    {
        "id": "GQ2_06",
        "q_type": "7.2. Câu hỏi hiểu phương pháp",
        "level": "2. Trung cấp",
        "format": "Trắc nghiệm 4 lựa chọn",
        "question": "Trong thanh trượt 'Hệ số làm mượt Tikhonov (λ)', điều gì xảy ra nếu ta kéo λ từ 0.02 lên mức quá cao (0.20)?",
        "options": [
            "A. Tốc độ hấp thu R_in(t) bị dao động răng cưa mạnh hơn.",
            "B. Xảy ra làm mượt quá mức (Over-smoothing): đỉnh R_in(t) bị bẹt xuống và C_tái tạo(t) bị lệch khỏi C_obs(t).",
            "C. Giá trị AUC_0-∞ trong bảng NCA tự động thay đổi.",
            "D. Thời gian truyền T_inf của Phân hệ 1 bị thay đổi.",
        ],
        "correct_idx": 1,
        "hint": "Xem Sơ đồ Điều chuẩn Tikhonov λ.",
        "explanation": "Đúng! Hệ số phạt sai phân ||D·r||₂² quá lớn sẽ ép tốc độ hấp thu r_j san phẳng quá mức, hy sinh độ bám sát dữ liệu thực nghiệm C_obs(t).",
    },
    {
        "id": "GQ2_07",
        "q_type": "7.2. Câu hỏi hiểu phương pháp",
        "level": "2. Trung cấp",
        "format": "Trắc nghiệm 4 lựa chọn",
        "question": "Ưu điểm toán học chính của Công thức Proost (1985) so với công thức Loo-Riegelman gốc (1968) là gì?",
        "options": [
            "A. Không cần dữ liệu tiêm tĩnh mạch.",
            "B. Thay thế xấp xỉ Taylor bậc nhất bằng tích phân giải tích chính xác của C(t) tuyến tính từng đoạn, loại bỏ sai số tích lũy khi khoảng cách lấy mẫu Δt lớn.",
            "C. Tự động tính V_max và K_m.",
            "D. Tính được trực tiếp cho mô hình 5 ngăn.",
        ],
        "correct_idx": 1,
        "hint": "Xem phương trình Loo-Riegelman cải tiến theo Proost (1985) trong Mục 3.",
        "explanation": "Đúng! Ở pha thải trừ cuối, khoảng cách lấy mẫu máu thường dãn rộng ra 4–8 giờ; công thức Proost (1985) bảo toàn độ chính xác toán học trên các khoảng Δt rộng này.",
    },
    {
        "id": "GQ2_08",
        "q_type": "7.2. Câu hỏi hiểu phương pháp",
        "level": "2. Trung cấp",
        "format": "Tình huống mở / Tự luận suy ngẫm",
        "question": "Khi Phân hệ 1 khóa mô hình 3 ngăn, trong 4 lựa chọn giải chập của Phân hệ 2, lựa chọn nào là chính xác nhất về mặt lý thuyết? Giải thích vì sao.",
        "options": [],
        "correct_idx": None,
        "hint": "So sánh số pha phân bố mà Loo-Riegelman sử dụng với hàm đáp ứng xung đầy đủ của Volterra-Tikhonov.",
        "explanation": r"**Phân tích:** Phải chọn **Giải chập Số học (Volterra - Tikhonov)**. Lý do: phương pháp Loo-Riegelman chỉ sử dụng các tham số vi mô của mô hình 2 ngăn ($k_{10}, k_{12}, k_{21}$), bỏ qua ngăn ngoại vi sâu thứ 3 ($k_{13}, k_{31}$). Trong khi đó, giải chập số học Volterra dùng trực tiếp toàn bộ các cặp số hạng mũ $[(c_1,\lambda_1), (c_2,\lambda_2), (c_3,\lambda_3)]$ của hàm $c_\delta(t)$ nên mô tả chính xác cả mô hình 3 ngăn.",
    },
    # --- 7.3. CÂU HỎI DIỄN GIẢI KẾT QUẢ ---
    {
        "id": "GQ2_09",
        "q_type": "7.3. Câu hỏi diễn giải kết quả",
        "level": "2. Trung cấp",
        "format": "Trắc nghiệm 4 lựa chọn",
        "question": "Khi xem Bảng Tổng hợp NCA, bạn thấy Công thức B có %AUC ngoại suy = 26.5% và F = 1.12 (112%). Nhận định nào chính xác nhất?",
        "options": [
            "A. Công thức B có sinh khả dụng vượt 100% là hoàn toàn bình thường.",
            "B. Dữ liệu có nguy cơ dừng lấy mẫu quá sớm (%AUC_extrap > 20%), khiến phần diện tích ngoại suy C_last/λz bị phình to bất thường và thổi phồng giá trị F.",
            "C. Phải kéo thanh trượt Tikhonov λ lên 0.20 để sửa bảng NCA.",
            "D. Có thể kết luận ngay thuốc đạt tương đương sinh học.",
        ],
        "correct_idx": 1,
        "hint": "Kiểm tra tiêu chuẩn FDA/EMA cho %AUC_extrap và nguyên nhân làm phình C_last/λz.",
        "explanation": "Đúng! Một công thức đường uống không thể có F > 100% nếu không có sai số dữ liệu, thay đổi độ thanh thải giữa 2 kỳ hoặc ngoại suy đuôi quá mức (%AUC_extrap > 20%).",
    },
    {
        "id": "GQ2_10",
        "q_type": "7.3. Câu hỏi diễn giải kết quả",
        "level": "2. Trung cấp",
        "format": "Trắc nghiệm 4 lựa chọn",
        "question": "Trong Expander So sánh các phương pháp giải chập cho dữ liệu 2 ngăn, nếu đường Wagner-Nelson (cam) luôn nằm cao hơn Loo-Riegelman (xanh dương) ở giai đoạn 0–4 h, hiện tượng này phản ánh điều gì?",
        "options": [
            "A. Wagner-Nelson đã bỏ qua lượng thuốc đang phân bố tạm thời sang ngăn ngoại vi X_p(t)/V_c, làm ước lượng cao giả tạo %F_abs(t) ở pha đầu.",
            "B. Thuốc không hề được hấp thu.",
            "C. Dữ liệu bị nhập sai đơn vị.",
            "D. Thuật toán Loo-Riegelman bị lỗi tràn bộ nhớ.",
        ],
        "correct_idx": 0,
        "hint": "Xem tỷ lệ (C + k10·AUC_0-t) / (k10·AUC_0-∞) so với (C + Xp/Vc + k10·AUC_0-t) / (k10·AUC_0-∞).",
        "explanation": "Đúng! Ở pha phân bố đầu, lượng thuốc từ máu chạy vào mô ngoại vi Xp khá lớn; vì mô hình 1 ngăn không tính số hạng phân bố này nhưng lại dùng cùng tổng chuẩn hóa cuối kỳ nên %F_abs đầu kỳ bị đội lên.",
    },
    {
        "id": "GQ2_11",
        "q_type": "7.3. Câu hỏi diễn giải kết quả",
        "level": "3. Nâng cao",
        "format": "Tình huống mở / Tự luận suy ngẫm",
        "question": "Nếu đồ thị Tốc độ Hấp thu R_in(t) của một viên nén giải phóng kéo dài xuất hiện hai đỉnh rõ rệt (ví dụ tại 1.5 h và 6.0 h), những nguyên nhân sinh dược học hoặc số học nào có thể gây ra hiện tượng này?",
        "options": [],
        "correct_idx": None,
        "hint": "Phân biệt 2 nhóm nguyên nhân: (1) nhiễu số học khi λ = 0 và (2) cơ chế sinh lý/bào chế thực sự.",
        "explanation": "**3 nguyên nhân cần phân biệt:**\n1. **Nhiễu số học (Artifact):** Nếu hai đỉnh biến mất khi tăng $\\lambda$ từ `0.00` lên `0.02 - 0.03` và biên độ dao động gần sát sai số định lượng, đó chỉ là dao động răng cưa do bài toán ngược không chỉnh.\n2. **Bào chế giải phóng hai pha (*Biphasic / Pulsatile Release*):** Viên nén gồm 1 lớp IR giải phóng tức thời ở dạ dày và 1 nhân ER giải phóng muộn ở ruột.\n3. **Sinh lý đường tiêu hóa:** Cửa sổ hấp thu vùng (Absorption Window), tháo rỗng dạ dày 2 nhịp hoặc Chu trình Gan – Ruột (*Enterohepatic Recirculation*).",
    },
    {
        "id": "GQ2_12",
        "q_type": "7.3. Câu hỏi diễn giải kết quả",
        "level": "3. Nâng cao",
        "format": "Trắc nghiệm 4 lựa chọn",
        "question": "Chỉ từ các kết quả đầu ra của Phân hệ 2 (NCA + Khớp ngăn đường uống + Giải chập), nhà nghiên cứu CÓ THỂ kết luận điều gì và KHÔNG THỂ kết luận điều gì?",
        "options": [
            "A. Có thể kết luận ngay mô hình IVIVC Mức A đã đạt chuẩn FDA.",
            "B. Có thể kết luận về phơi nhiễm in vivo (Cmax, Tmax, AUC, MRT_oral, F), thứ tự tốc độ hấp thu %F_abs(t) giữa các công thức và dấu hiệu Flip-Flop; nhưng CHƯA THỂ kết luận về mối tương quan IVIVC hay khả năng dự đoán %PE nếu chưa đối chiếu với hòa tan in vitro ở Phân hệ 3–5.",
            "C. Có thể kết luận lô sản xuất đạt tiêu chuẩn Safe Space.",
            "D. Không thể rút ra bất kỳ thông số hấp thu nào.",
        ],
        "correct_idx": 1,
        "hint": "Phân hệ 2 chỉ xử lý nhánh Dữ liệu In Vivo đường uống.",
        "explanation": "Đúng! Phân hệ 2 hoàn thiện bức tranh hấp thu in vivo, nhưng mọi khẳng định về tương quan In Vitro–In Vivo (IVIVC) bắt buộc phải qua Phân hệ 3, 4 và thẩm định %PE tại Phân hệ 5.",
    },
    # --- 7.4. CÂU HỎI NÂNG CAO ---
    {
        "id": "GQ2_13",
        "q_type": "7.4. Câu hỏi nâng cao",
        "level": "3. Nâng cao",
        "format": "Trắc nghiệm 4 lựa chọn",
        "question": "Điều gì xảy ra với độ dốc pha cuối λz ước lượng bằng NCA nếu nhà nghiên cứu tăng thông số LLOQ lên mức quá cao (ví dụ 0.50 mg/L đối với thuốc có C_last = 0.25 mg/L)?",
        "options": [
            "A. Số điểm định lượng sau Tmax bị cắt cụt, khiến các điểm còn lại vẫn còn chịu ảnh hưởng của pha phân bố/hấp thu, làm ước lượng λz sai lệch và %AUC_extrap tăng vọt.",
            "B. Lịch lấy mẫu tự động kéo dài ra.",
            "C. Kết quả Cmax tăng mạnh.",
            "D. Không có bất kỳ thay đổi nào trên AUC_0-t.",
        ],
        "correct_idx": 0,
        "hint": "Xem quy tắc cắt các điểm dưới ngưỡng định lượng (BLQ) sau điểm đo hợp lệ cuối cùng đạt LLOQ trong phân tích NCA.",
        "explanation": "Đúng! Cắt bỏ các điểm nồng độ thấp hợp lệ ở pha cuối sẽ rút ngắn khoảng quan sát, đẩy %AUC_extrap vượt 20% và làm sai lệch tốc độ pha cuối.",
    },
    {
        "id": "GQ2_14",
        "q_type": "7.4. Câu hỏi nâng cao",
        "level": "3. Nâng cao",
        "format": "Trắc nghiệm 4 lựa chọn",
        "question": "Có thể kiểm tra chéo (cross-check) độ tin cậy của kết quả Giải chập Số học Volterra–Tikhonov tại Phân hệ 2 bằng cách nào ngay trên ứng dụng?",
        "options": [
            "A. So sánh cột C_tái tạo(t) = K·r với C_obs(t) trong Bảng Hộp trắng Volterra, đồng thời đối chiếu đường %F_abs(t) với Loo-Riegelman (Proost 1985) trên thuốc 2 ngăn.",
            "B. Chỉ cần nhìn giá trị R² của mô hình 1 ngăn.",
            "C. Đổi đơn vị liều từ mg sang kg.",
            "D. Bỏ qua hàm UIR ở Phân hệ 1.",
        ],
        "correct_idx": 0,
        "hint": "Hai kiểm tra chéo kinh điển: Forward-reconstruction check (C_tái tạo vs C_obs) và Inter-method comparison (Volterra vs Proost 1985).",
        "explanation": "Đúng! Tái tạo lại C_pred từ tốc độ R_in giải chập được giúp kiểm soát trực tiếp sai lệch do λ, còn đối chiếu với Proost (1985) giúp khẳng định sự hội tụ giữa hai phương pháp độc lập.",
    },
    {
        "id": "GQ2_15",
        "q_type": "7.4. Câu hỏi nâng cao",
        "level": "3. Nâng cao",
        "format": "Tình huống mở / Tự luận suy ngẫm",
        "question": "Khi dùng dữ liệu tham chiếu ở Phân hệ 1 là 'Dung dịch uống (Oral Solution)' (thay vì IV Bolus), giá trị 'Sinh khả dụng tuyệt đối F' hiển thị ở Bảng Tổng hợp NCA của Phân hệ 2 thực chất có ý nghĩa gì?",
        "options": [],
        "correct_idx": None,
        "hint": "Nhớ lại rằng AUC_0-∞ của Dung dịch uống ở Phân hệ 1 tỷ lệ với F_sol · D_ref.",
        "explanation": r"**Giải thích chính xác:** Vì Phân hệ 1 lúc này cung cấp $AUC_{0-\infty,\text{Sol}}$ (chỉ bằng $AUC_{0-\infty,IV}$ nếu sinh khả dụng tuyệt đối của dung dịch uống $F_{sol} = 100\%$), nên tỷ số $\frac{AUC_{0-\infty,\text{ER}} \cdot D_{\text{ref}}}{AUC_{0-\infty,\text{Sol}} \cdot D_{\text{oral}}}$ ở Phân hệ 2 thực chất là **Sinh khả dụng Tương đối so với Dung dịch uống ($F_{\text{rel, vs Sol}} = F_{\text{ER}} / F_{\text{sol}}$)** chứ không phải sinh khả dụng tuyệt đối so với đường tiêm tĩnh mạch.",
    },
    {
        "id": "GQ2_16",
        "q_type": "7.4. Câu hỏi nâng cao",
        "level": "3. Nâng cao",
        "format": "Tình huống mở / Tự luận suy ngẫm",
        "question": "Hạn chế cốt lõi của việc dùng Giải chập Tuyến tính (Volterra / Loo-Riegelman) khi dược chất có chuyển hóa bước một qua gan phụ thuộc tốc độ hấp thu (First-pass Saturation) là gì?",
        "options": [],
        "correct_idx": None,
        "hint": "So sánh chuyển hóa bước một ở tốc độ giải phóng nhanh (công thức Fast) và chậm (công thức Slow).",
        "explanation": "**Phân tích giới hạn LTI:** Giải chập tuyến tính giả định tỷ lệ thoát chuyển hóa bước một qua gan ($1 - F$) là **hằng số độc lập với tốc độ giải phóng**. Với một số thuốc bị bão hòa CYP3A4/P-gp ở thành ruột hoặc gan (ví dụ propranolol, verapamil), công thức **Nhanh** đưa lượng thuốc lớn tới gan trong thời gian ngắn làm bão hòa enzym nên $F_{\\text{Fast}}$ cao hơn hẳn $F_{\\text{Slow}}$! Khi đó giả định bất biến $F$ chung cho mọi công thức sẽ bị vi phạm và cần hiệu chỉnh sinh khả dụng riêng cho từng công thức.",
    },
]


# ==============================================================================
# 6. DỮ LIỆU MỤC 8 (CẨM NANG DIỄN GIẢI KẾT QUẢ) & MỤC H (TÀI LIỆU THAM KHẢO)
# ==============================================================================

TAB2_RESULT_METRICS_GUIDE: List[Dict[str, str]] = [
    {
        "metric": "1. Tỷ lệ ngoại suy %AUC_extrap & Chỉ số AUC_0-∞ (Bảng NCA)",
        "q1_meaning": "Đo lường phần đóng góp của đoạn ngoại suy từ thời điểm đo cuối cùng t_last đến vô cùng (C_last / λz) vào tổng phơi nhiễm AUC_0-∞.",
        "q2_good_bad": "TỐT: %AUC_extrap ≤ 20% (lý tưởng ≤ 10%). CẢNH BÁO: > 20% cho thấy lịch lấy mẫu kết thúc quá sớm hoặc LLOQ đặt quá cao.",
        "q3_conclusion": "Xác nhận độ tin cậy của AUC_0-∞, AUMC_0-∞, MRT_oral và Sinh khả dụng F trước khi dùng làm tham số đầu vào giải chập.",
        "q4_NOT_conclude": "KHÔNG thể kết luận rằng %AUC_extrap nhỏ đồng nghĩa mật độ lấy mẫu ở vùng đỉnh quanh Cmax và Tmax đã đủ dày.",
        "q5_influence_factors": "Thời điểm kết thúc lấy mẫu t_last, ngưỡng lọc LLOQ, giá trị λz do thuật toán Smart λz lựa chọn.",
        "q6_cross_check": "Kiểm tra cột số điểm dùng tính λz (n_points ≥ 3) và độ tuyến tính trên đồ thị Bán lôgarit ở Phần đầu Phân hệ 2.",
    },
    {
        "metric": "2. Sinh khả dụng Tuyệt đối F & Đường cong %F(t) vs %F_abs(t)",
        "q1_meaning": "F đo tổng tỷ lệ thuốc vào tuần hoàn chung so với tham chiếu Phân hệ 1; %F(t) biểu diễn theo liều (tiệm cận F%); %F_abs(t) chuẩn hóa về 100% quá trình hấp thu.",
        "q2_good_bad": "Ở viên ER đạt chất lượng sinh dược học: các công thức có tốc độ giải phóng khác nhau nhưng giữ thứ tự nhất quán Chậm < Trung bình < Nhanh và %F_abs(t) tăng đơn điệu tới 100%.",
        "q3_conclusion": "Xác nhận mức độ giải phóng – hấp thu hoàn toàn của thuốc và chuẩn bị trục tung Y (%F_abs) cho Phân hệ 4.",
        "q4_NOT_conclude": "Nếu tham chiếu ở Phân hệ 1 là Dung dịch uống chứ không phải IV, giá trị F này là F tương đối (vs Sol), KHÔNG phải sinh khả dụng tuyệt đối.",
        "q5_influence_factors": "Liều D_oral nhập vào, độ chính xác AUC_0-∞,IV từ Phân hệ 1, chuyển hóa bước một qua gan/ruột.",
        "q6_cross_check": "Kiểm tra F = A_abs,∞ / D_oral có nhất quán với (AUC_0-∞,oral · D_ref)/(AUC_0-∞,IV · D_oral) hay không.",
    },
    {
        "metric": "3. Đồ thị So sánh 4 Phương pháp Giải chập (%F_abs & R_in)",
        "q1_meaning": "Đặt chồng trực tiếp đường cong %F_abs(t) và R_in(t) của 4 thuật toán (Loo-Riegelman, Volterra-Tikhonov, Wagner-Nelson, Modified W-N) trên cùng 1 công thức.",
        "q2_good_bad": "TỐT: Loo-Riegelman (2 ngăn) và Volterra-Tikhonov bám sát nhau; R_in(t) trơn tru không có gai răng cưa hay vọt âm. CẢNH BÁO: Chênh lệch lớn ở 0–4 h giữa W-N và L-R.",
        "q3_conclusion": "Chẩn đoán tác động của ngăn phân bố ngoại vi Xp(t)/Vc và lựa chọn phương pháp giải chập chính thức nhất quán với số ngăn Phân hệ 1.",
        "q4_NOT_conclude": "Không thể kết luận Wagner-Nelson sai cho mọi thuốc; nếu Phân hệ 1 là 1 ngăn (k12 = 0), W-N cho kết quả chính xác tương đương L-R.",
        "q5_influence_factors": "Số ngăn đã khóa ở Phân hệ 1 (1, 2 hay 3 ngăn), hệ số làm mượt λ, chế độ Modified W-N (F.A.T./2 ngăn/MM).",
        "q6_cross_check": "Mở Bảng Hộp trắng kiểm tra cột Xp(t)/Vc (nếu bằng 0 nghĩa là Phân hệ 1 đang khóa 1 ngăn).",
    },
    {
        "metric": "4. Tốc độ Hấp thu Tức thời R_in(t) & C_tái tạo(t) (Volterra – Tikhonov)",
        "q1_meaning": "R_in(t) mô tả động học tốc độ thuốc đi vào tuần hoàn [mg/h]; C_tái tạo(t) là kết quả tích chập ngược K·r để kiểm chứng độ khớp với C_obs(t).",
        "q2_good_bad": "TỐT: R_in(t) mượt, có đỉnh rõ trước Tmax và tắt dần về 0 ở cuối kỳ, đồng thời C_tái tạo(t) bám sát C_obs(t). XẤU: Răng cưa mạnh (λ ≈ 0) hoặc C_tái tạo sụt đỉnh (λ quá lớn).",
        "q3_conclusion": "Xác định hình thái động học hấp thu thực tế (đơn pha, bậc 0 hay đa đỉnh) và kiểm chứng λ đã chọn ở mức tối ưu.",
        "q4_NOT_conclude": "Một dao động nhỏ trên R_in(t) khi λ = 0 không chứng minh viên thuốc có giải phóng đa nhịp nếu dao động đó biến mất ngay ở λ = 0.02.",
        "q5_influence_factors": "Hệ số Tikhonov λ, độ nhiễu định lượng trên C_obs(t), mật độ lấy mẫu Δt ở pha hấp thu.",
        "q6_cross_check": "So sánh cột C_obs(t) và C_tái tạo(t) trong Bảng Hộp trắng Volterra để đảm bảo độ lệch nhỏ hơn sai số phân tích.",
    },
    {
        "metric": "5. Hằng số Hấp thu ka, T_lag & Tiêu chuẩn AIC (Khớp Ngăn Đường uống)",
        "q1_meaning": "Ước lượng tốc độ hấp thu biểu kiến ka và pha trễ T_lag khi xấp xỉ hồ sơ uống bằng mô hình 1, 2 hoặc 3 ngăn hấp thu bậc 1.",
        "q2_good_bad": "TỐT: AIC thấp nhất, R²_adj cao (≥ 0.97), T_lag phù hợp với điểm đầu C(t). CẢNH BÁO: Chọn 3 ngăn khi cỡ mẫu ít gây quá khớp.",
        "q3_conclusion": "Cung cấp chỉ số định lượng tốc độ hấp thu ka và đối chiếu với k10 Phân hệ 1 để phát hiện Động học Đảo pha (Flip-Flop: ka < k10).",
        "q4_NOT_conclude": "Mô hình ngăn đường uống dùng để đặc trưng hóa ka ở Phần 2.1, KHÔNG phải phép giải chập phi mô hình thay thế cho Phần 2.2.",
        "q5_influence_factors": "Số ngăn chọn (1, 2, 3), tùy chọn bật/tắt T_lag, số lượng điểm ở pha lên trước Tmax.",
        "q6_cross_check": "So sánh giá trị λz từ NCA với k10 (Phân hệ 1) và ka thu được để xác nhận thuận chiều hay Flip-Flop.",
    },
]

TAB2_REFERENCES_LIST: List[Dict[str, str]] = [
    {
        "code": "FDA (1997)",
        "citation": "U.S. Food and Drug Administration (CDER). *Guidance for Industry: Extended Release Oral Dosage Forms: Development, Evaluation, and Application of In Vitro/In Vivo Correlations (IVIVC)*. Rockville, MD, September 1997.",
        "relevance": "Khuyến nghị giải chập số học (Numerical Deconvolution) làm chuẩn vàng trong phát triển IVIVC Mức A và quy định ngưỡng %AUC_extrap ≤ 20%.",
    },
    {
        "code": "EMA (2014)",
        "citation": "European Medicines Agency (CHMP). *Guideline on quality of oral modified release products* (EMA/CHMP/QWP/428693/2013). London, 2014.",
        "relevance": "Hướng dẫn thực hành phân tích PK đường uống, đánh giá độ tin cậy của %AUC ngoại suy và lựa chọn phương pháp giải chập cho thuốc giải phóng biến đổi.",
    },
    {
        "code": "Wagner & Nelson (1963)",
        "citation": "Wagner, J. G., & Nelson, E. Per cent absorbed time plots derived from blood level and/or urinary excretion data. *Journal of Pharmaceutical Sciences*, 1963, 52(6), 610–611.",
        "relevance": "Công trình gốc thiết lập phương pháp giải chập cân bằng khối lượng 1 ngăn đang được triển khai trong `wagner_nelson_deconvolution()`.",
    },
    {
        "code": "Loo & Riegelman (1968)",
        "citation": "Loo, J. C. K., & Riegelman, S. New method for calculating the intrinsic absorption rate of drugs. *Journal of Pharmaceutical Sciences*, 1968, 57(6), 918–928.",
        "relevance": "Thiết lập phương trình cân bằng khối lượng 2 ngăn bổ sung ngăn ngoại vi X_p(t)/V_c nhằm khắc phục sai lệch đầu kỳ của Wagner-Nelson.",
    },
    {
        "code": "Proost (1985)",
        "citation": "Proost, J. H. Wagner's exact Loo-Riegelman equation: the need for a criterion to choose between the linear and logarithmic trapezoidal rule. *Journal of Pharmaceutical Sciences*, 1985, 74(7), 793–794.",
        "relevance": "Cung cấp công thức tích phân giải tích chính xác cho X_p(t)/V_c trên khoảng thời gian tuyến tính Δt — phương trình cốt lõi đang chạy trong `core/deconvolution.py`.",
    },
    {
        "code": "Wagner (1974)",
        "citation": "Wagner, J. G. Application of the Wagner-Nelson absorption method to the two-compartment open model. *Journal of Pharmacokinetics and Biopharmaceutics*, 1974, 2(6), 469–486.",
        "relevance": "Cơ sở lý thuyết cho chế độ 2 ngăn mở rộng (`two_compartment_feathering`) trong Wagner-Nelson hiệu chỉnh.",
    },
    {
        "code": "Macheras & Chryssafidis (2020)",
        "citation": "Macheras, P., & Chryssafidis, P. Revising Pharmacokinetics of Oral Drug Absorption: I Models Based on Biopharmaceutical/Physiological Considerations. *Pharmaceutical Research*, 2020, 37, 187.",
        "relevance": "Lý thuyết Thời gian Hấp thu Hữu hạn (Finite Absorption Time — F.A.T.), nền tảng cho chế độ `plateau_fat` trong Modified Wagner-Nelson.",
    },
    {
        "code": "Hayashi et al. (2001)",
        "citation": "Hayashi, Y., et al. Modified Wagner-Nelson method for drugs exhibiting Michaelis-Menten elimination kinetics. *Biological & Pharmaceutical Bulletin*, 2001.",
        "relevance": "Tham khảo cho cơ chế tích phân cân bằng khối lượng khi thải trừ tuân theo động học bão hòa Michaelis-Menten.",
    },
    {
        "code": "Verotta (1996) & Cutler (1978)",
        "citation": "Verotta, D. Concepts, properties, and applications of linear systems to describe distribution, identify input... *Crit. Rev. Biomed. Eng.*, 1996, 24, 73–139; Cutler, D. J. *J. Pharmacokinet. Biopharm.*, 1978, 6(3), 227–241.",
        "relevance": "Nền tảng toán học về bài toán ngược đặt không chỉnh Volterra, giải chập bậc thang và điều chuẩn Tikhonov kết hợp ràng buộc không âm.",
    },
]


# ==============================================================================
# 7. CÁC HÀM TIỆN ÍCH CHUNG HIỂN THỊ SƠ ĐỒ, CÂU HỎI & SEARCH CORPUS
# ==============================================================================

def render_tab2_diagram_by_type(diagram_type: str) -> None:
    """Hiển thị sơ đồ SVG Phân hệ 2 tương ứng với mã `diagram_type`."""
    mapping = {
        "tab2_workflow": get_tab2_workflow_svg,
        "tab2_nca": get_tab2_nca_trapezoidal_svg,
        "tab2_f_vs_fabs": get_tab2_f_vs_fabs_svg,
        "tab2_flip_flop": get_tab2_flip_flop_kinetics_svg,
        "tab2_deconv_cmp": get_tab2_deconv_comparison_svg,
        "tab2_tikhonov": get_tab2_tikhonov_lcurve_svg,
        "lti_deconv": get_lti_deconvolution_svg,
    }
    if diagram_type in mapping:
        st.markdown(mapping[diagram_type](), unsafe_allow_html=True)
    else:
        st.markdown(get_tab2_workflow_svg(), unsafe_allow_html=True)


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
        show_sol = st.toggle(
            "👁️ Hiển thị gợi ý & lời giải phân tích chuyên sâu",
            value=False,
            key=widget_key,
        )
        if show_sol:
            st.info(
                f"💡 **Gợi ý suy ngẫm:** {format_help_markdown(q['hint'])}\n\n"
                f"{format_help_markdown(q['explanation'])}"
            )


def get_tab2_full_search_corpus() -> str:
    """Trả về toàn bộ văn bản của Hệ thống Trợ giúp Phân hệ 2 để phục vụ tìm kiếm toàn cục."""
    chunks: List[str] = [
        "Phân hệ 2 PK Đường uống NCA Giải chập Deconvolution",
        "Wagner-Nelson Loo-Riegelman Proost 1985 Volterra Tikhonov NNLS Modified W-N FAT Michaelis-Menten",
        "AUC AUMC MRT_oral MAT Cmax Tmax lambda_z t1/2 F F_abs R_in LLOQ BLQ Flip-Flop Bateman",
    ]
    for p in TAB2_INPUT_PARAMETERS_HELP.values():
        chunks.append(
            f"{p['name_vi']} {p['name_en']} {p['state_key']} "
            f"{p['definition']} {p['scientific_meaning']} {p['impact_when_changed']}"
        )
    for m in TAB2_SCIENTIFIC_METHODS:
        chunks.append(
            f"{m['title']} {m['overview']} {m['theory']} "
            f"{m['equations']} {m['usage_guide']} {m['example']}"
        )
    for g in TAB2_GLOSSARY_ENTRIES:
        chunks.append(
            f"{g['term_vi']} {g['term_en']} {g['abbr']} {g['category']} "
            f"{g['definition']} {g['role_in_tab2']} {g['example']}"
        )
    for sl in TAB2_SELF_LEARNING_TOPICS:
        chunks.append(f"{sl['title']} {sl['theory']} {' '.join(sl['key_takeaways'])}")
    for gq in TAB2_GUIDING_QUESTIONS:
        chunks.append(f"{gq['question']} {gq['explanation']}")
    return "\n".join(chunks)


# ==============================================================================
# 8. CÁC HÀM RENDER CHO TRUNG TÂM TRỢ GIÚP TẬP TRUNG (CENTRALIZED HELP A–H)
# ==============================================================================

def render_tab2_live_diagnostics_banner() -> None:
    """Hiển thị bảng chẩn đoán trực tiếp phiên làm việc hiện tại của Phân hệ 2."""
    deconv_m = st.session_state.get("selected_deconv_method", "Loo-Riegelman (2 ngăn - Proost 1985)")
    tik_lambda = float(st.session_state.get("deconv_tikhonov_lambda", 0.02))
    cmp_form = st.session_state.get("ui_tab2_compare_form", "Công thức đang soi")
    n_comp_oral = st.session_state.get("ui_tab2_oral_ncomp", st.session_state.get("sel_n_comp_oral", 2))
    use_tlag = st.session_state.get("ui_tab2_oral_tlag", st.session_state.get("use_tlag_oral", True))
    oral_lloq = float(st.session_state.get("oral_lloq", 0.0))
    oral_dict = st.session_state.get("df_oral_dict", {})
    n_forms = len(oral_dict) if isinstance(oral_dict, dict) else 0
    locked_uir = st.session_state.get("locked_uir_model")
    uir_badge = (
        f"Mô hình {locked_uir.get('n_comp', '?')} ngăn ($V_c = {locked_uir.get('pk_params', {}).get('Vc', 0):.2f}$ L)"
        if isinstance(locked_uir, dict)
        else "Chưa khóa mô hình Phân hệ 1"
    )

    with st.container(border=True):
        st.markdown("📡 **Chẩn đoán Trực tiếp Phiên làm việc (Live Workspace Diagnostics — Phân hệ 2):**")
        lam_info = f" (Điều chuẩn Tikhonov $\\lambda = {tik_lambda:.2f}$)" if "Volterra" in str(deconv_m) or "Tikhonov" in str(deconv_m) else ""
        tlag_str = r"Có $T_{\text{lag}}$" if use_tlag else r"Không dùng $T_{\text{lag}}$"
        st.markdown(
            f"- **Tham chiếu từ Phân hệ 1:** {uir_badge} | **Ngưỡng LLOQ:** `{oral_lloq:.4f} mg/L`\n"
            f"- **Số công thức đường uống đang nạp:** `{n_forms} công thức` | **Đang soi chi tiết:** `{cmp_form}`\n"
            f"- **Phương pháp Giải chập chính thức:** `{deconv_m}`{lam_info}\n"
            f"- **Cấu hình Khớp Ngăn Đường uống:** {n_comp_oral} ngăn hấp thu bậc 1 ({tlag_str})"
        )
        if "Wagner-Nelson hiệu chỉnh" in str(deconv_m):
            mod_mode = st.session_state.get("mod_wn_mode", "plateau_fat")
            st.caption(f"ℹ️ **Cơ chế Modified W-N đang bật:** `{mod_mode}` — Hãy đối chiếu trực tiếp với Loo-Riegelman & Volterra trên đồ thị so sánh.")
        elif "Wagner-Nelson" in str(deconv_m):
            st.caption("ℹ️ **Lưu ý học thuật:** Bạn đang chọn *Wagner-Nelson (1 ngăn)*. Nếu Phân hệ 1 khóa mô hình 2 hoặc 3 ngăn, phương pháp này bỏ qua mô ngoại vi $X_p(t)/V_c$ và dễ ước lượng vọt pha đầu.")
        elif "Loo-Riegelman" in str(deconv_m):
            st.caption("ℹ️ **Lưu ý học thuật:** *Loo-Riegelman (2 ngăn - Proost 1985)* sử dụng chính xác $k_{10}, k_{12}, k_{21}$ từ Phân hệ 1. Nếu Phân hệ 1 khóa 3 ngăn, hãy ưu tiên chuyển sang Volterra - Tikhonov.")
        else:
            st.caption("ℹ️ **Lưu ý học thuật:** *Giải chập Số học Volterra - Tikhonov* là chuẩn vàng tổng quát của FDA, dùng đúng toàn bộ các số hạng mũ của hàm $c_\\delta(t)$ cho cả 1, 2 và 3 ngăn.")


def render_tab2_navigation_banner() -> None:
    """Hiển thị thanh thông báo điều hướng hai chiều và cấu trúc A–H của Trung tâm Trợ giúp Phân hệ 2."""
    target_sec = st.session_state.get("tab2_help_sub_section", "")
    target_item = st.session_state.get("tab2_help_target_item", "")

    st.markdown(
        """
        <div style="background:#f8fafc; border:1px solid #cbd5e1; border-radius:10px; padding:10px 14px; margin-bottom:12px;">
            <div style="font-weight:700; color:#0f172a; font-size:0.9rem; margin-bottom:4px;">
                🧭 Cấu trúc Chuẩn hóa Hệ thống Trợ giúp & Đào tạo Khoa học — Phân hệ 2 (Mục A → H)
            </div>
            <div style="font-size:0.82rem; color:#334155; line-height:1.5;">
                <b>Mục 1 (A & B):</b> Tổng quan Phân hệ 2 & Hướng dẫn Sử dụng Thực tế (LLOQ, Liều, 7 tham số cấu hình, SOP 6 bước) &nbsp;|&nbsp;
                <b>Mục 2 (C & D):</b> Cơ sở Khoa học 6 Phương pháp (3.1 → 3.5) & Hệ thống 7 Sơ đồ Minh họa Trực quan &nbsp;|&nbsp;
                <b>Mục 3 (C.3 & Mục 8):</b> Toàn bộ Phương trình Toán học (NCA, Proost 1985, Volterra–NNLS) & Cẩm nang Diễn giải Kết quả &nbsp;|&nbsp;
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
            f"🎯 **Đã điều hướng từ Phân hệ 2 đến:** `{target_sec}`{item_note}. "
            "Mọi kết quả NCA và Giải chập đang mở trên màn hình chính được bảo toàn 100%."
        )


def render_tab2_section_overview_and_sop() -> None:
    """Render Mục 1: A. Tổng quan Phân hệ 2 + B. Hướng dẫn Sử dụng & Bảng Tham số Đầu vào."""
    st.markdown("### A. Tổng quan Khoa học & Kiến trúc Phân hệ 2")
    st.markdown(
        r"""
- **Tên phân hệ trong ứng dụng:** **Phân hệ 2: Dược động học Đường uống (NCA, Mô hình Ngăn) & Giải chập (Deconvolution)** (`tabs/tab2_oral_deconv.py`, `core/deconvolution.py`, `core/metrics.py`).
- **Mục tiêu khoa học cốt lõi:**
  1. Xử lý đồng thời danh mục nhiều công thức thử nghiệm đường uống (tối thiểu $2 - 3$ công thức khác biệt tốc độ giải phóng như Chậm, Trung bình, Nhanh), áp dụng lọc ngưỡng định lượng `oral_lloq`.
  2. Thực hiện **Phân tích Không ngăn (NCA)** bằng tích phân hình thang tuyến tính và thuật toán **$\text{Smart }\lambda_z$** để định lượng $C_{\max}, T_{\max}, AUC_{0-t}, AUC_{0-\infty}, \%AUC_{\text{extrap}}, AUMC_{0-\infty}, MRT_{\text{oral}}$ và Sinh khả dụng tuyệt đối $F$.
  3. Khớp độc lập **Mô hình Ngăn Đường uống ($1, 2, 3$ ngăn hấp thu bậc 1 $\pm T_{\text{lag}}$)** nhằm ước lượng $k_a, T_{\text{lag}}$ và chẩn đoán **Động học Đảo pha (*Flip-Flop*)**.
  4. Thực thi đồng thời **4 thuật toán Giải chập** (`Loo-Riegelman Proost 1985`, `Volterra - Tikhonov`, `Wagner-Nelson`, `Modified Wagner-Nelson`) dựa trên `locked_uir_model` từ Phân hệ 1 để tách riêng hồ sơ hấp thu chuẩn hóa **$\%F_{\text{abs}}(t)$** và tốc độ hấp thu **$R_{\text{in}}(t)$**, truyền tiếp sang **Phân hệ 4 (IVIVC Mức A/B/C/D)** và **Phân hệ 5, 6, 7**.
"""
    )
    st.markdown(get_tab2_workflow_svg(), unsafe_allow_html=True)

    st.markdown("---")
    st.markdown("### B.1. Yêu cầu Dữ liệu Đầu vào & Cơ chế Kiểm tra Hợp lệ Tự động")
    st.markdown(
        r"""
- **Điều kiện tiên quyết từ Phân hệ 1:** Phải có sẵn mô hình tham chiếu `locked_uir_model` (nếu chưa có, Phân hệ 2 sẽ tự gọi `ensure_tab1_fitted()` hoặc hiển thị cảnh báo yêu cầu hoàn tất Phân hệ 1).
- **Bảng dữ liệu đầu vào từng công thức (`df_oral_dict[f_name]`):** Gồm 2 cột bắt buộc `Thời gian (h)` ($\ge 0$) và `Nồng độ (mg/L)` ($\ge 0$).
- **Quy tắc tiền xử lý & lọc hợp lệ trong `ensure_tab2_calculated()` và `compute_nca_parameters()`:**
  - Mỗi công thức cần tối thiểu **$N \ge 3$ điểm hợp lệ** (hữu hạn, không âm, các mốc thời gian phân biệt) để chạy NCA và Giải chập; riêng khớp Mô hình Ngăn Đường uống cần tối thiểu **$N \ge 4$ điểm**.
  - Các giá trị dưới `oral_lloq` bị gán về $0$; đuôi BLQ sau $t_{\text{last}}$ bị cắt bỏ; nếu $t_0 > 0$, mốc $(0, 0)$ được tự động chèn để bảo toàn hình thang đầu kỳ.
"""
    )

    st.markdown("### B.2. Ý nghĩa Chi tiết 7 Tham số & Tùy chọn Cấu hình Đầu vào")
    for p in TAB2_INPUT_PARAMETERS_HELP.values():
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
1. **Bước 1 — Thiết lập LLOQ & Quản lý Danh mục Công thức:** Nhập `LLOQ huyết tương (mg/L)` ở thanh trên cùng; dùng expander `⚙️ Quản lý Danh sách Công thức Thuốc` để thêm/xóa công thức hoặc nạp lại bộ 3 công thức mẫu (`Chậm`, `Trung bình`, `Nhanh`).
2. **Bước 2 — Khai báo Liều $D_{\text{oral}}$ & Nhập Dữ liệu $C_{\text{plasma}}(t)$:** Chuyển qua từng tab công thức ở cột trái, nhập liều dùng $D_{\text{oral}}$ ($\text{mg}$), sửa/dán hoặc tải CSV/Excel rồi nhấn `💾 Lưu thay đổi Bảng` và bấm **`🚀 Cập nhật NCA & Giải chập`**.
3. **Bước 3 — Kiểm tra Đạt chuẩn NCA (Phần 2.1):** Đối chiếu `Bảng Tổng hợp NCA`, bảo đảm mọi công thức có $\%AUC$ ngoại suy $\le 20\%$, $F$ hợp lý và kiểm tra dấu hiệu Flip-Flop qua khung `🧪 Khớp Mô hình Dược động học Ngăn Đường uống`.
4. **Bước 4 — Lựa chọn Phương pháp Giải chập Chính thức (Phần 2.2):** Chọn `Loo-Riegelman (2 ngăn - Proost 1985)` (nếu thuốc 2 ngăn) hoặc `Giải chập Số học (Volterra - Tikhonov)` (tổng quát cho 1, 2, 3 ngăn); tinh chỉnh thanh trượt $\lambda$ nếu cần để đường $R_{\text{in}}(t)$ mượt.
5. **Bước 5 — Đối chiếu Chéo 4 Phương pháp:** Chọn từng công thức tại hộp `Chọn công thức để so sánh các phương pháp` và kiểm tra độ hội tụ giữa `Loo-Riegelman` và `Volterra` trên đồ thị 2 hình.
6. **Bước 6 — Nghiệm thu Bảng Hộp trắng Toán học:** Mở expander `🔍 Xem chi tiết các bước tính trung gian` để kiểm tra từng cột $X_p(t)/V_c$, `C_tái tạo(t)`, `Điều chỉnh đơn điệu (mg)` hoặc $\Delta AUC_i$ trước khi chuyển sang Phân hệ 3 và 4.
"""
    )


def render_tab2_section_theory_and_diagrams() -> None:
    """Render Mục 2: C. Cơ sở Khoa học (6 phương pháp) + D. Bộ 7 Sơ đồ Minh họa Trực quan."""
    st.markdown("### D. Hệ thống Sơ đồ Nguyên lý & Hình Minh họa Khoa học Trực quan (Phân hệ 2)")
    diag_tabs = st.tabs([
        "D1. Lưu đồ Phân hệ 2",
        "D2. Hệ thống LTI Giải chập",
        "D3. Tích phân NCA & LLOQ",
        r"D4. $\%F(t)$ vs $\%F_{\text{abs}}(t)$",
        "D5. Đảo pha Flip-Flop",
        "D6. So sánh 4 Giải chập",
        r"D7. Điều chuẩn Tikhonov $\lambda$",
    ])
    with diag_tabs[0]:
        st.markdown(get_tab2_workflow_svg(), unsafe_allow_html=True)
    with diag_tabs[1]:
        st.markdown(get_lti_deconvolution_svg(), unsafe_allow_html=True)
    with diag_tabs[2]:
        st.markdown(get_tab2_nca_trapezoidal_svg(), unsafe_allow_html=True)
    with diag_tabs[3]:
        st.markdown(get_tab2_f_vs_fabs_svg(), unsafe_allow_html=True)
    with diag_tabs[4]:
        st.markdown(get_tab2_flip_flop_kinetics_svg(), unsafe_allow_html=True)
    with diag_tabs[5]:
        st.markdown(get_tab2_deconv_comparison_svg(), unsafe_allow_html=True)
    with diag_tabs[6]:
        st.markdown(get_tab2_tikhonov_lcurve_svg(), unsafe_allow_html=True)

    n_comp_oral = st.session_state.get("ui_tab2_oral_ncomp", 2)
    with st.expander(f"🧬 Sơ đồ Mô hình Ngăn Đường uống Đang chọn ({n_comp_oral} ngăn)", expanded=False):
        st.markdown(
            get_compartment_svg(
                n_comp=int(n_comp_oral) if str(n_comp_oral).isdigit() else 2,
                is_oral=True,
                route="oral",
            ),
            unsafe_allow_html=True,
        )

    st.markdown("---")
    st.markdown("### C. Chuẩn hóa Nội dung Lý thuyết Khoa học cho 6 Phương pháp của Phân hệ 2 (Cấu trúc 3.1 → 3.5)")
    method_titles = [m["title"] for m in TAB2_SCIENTIFIC_METHODS]
    selected_m_title = st.selectbox(
        "📌 Chọn phương pháp khoa học để xem đầy đủ 5 mục (3.1 Tổng quan → 3.5 Ví dụ kiểm chứng):",
        options=method_titles,
        format_func=format_canvas_column_label,
        key="tab2_help_method_selector",
    )
    for m in TAB2_SCIENTIFIC_METHODS:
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


def render_tab2_section_equations() -> None:
    """Render Mục 3: Toàn bộ Phương trình Toán học (3.3) & Cẩm nang Diễn giải Kết quả (6 câu hỏi)."""
    st.markdown("### C.3. Hệ thống Công thức, Phương trình Toán học & Đối chiếu Mã nguồn Thực tế")
    st.caption(
        "Mọi phương trình dưới đây quy định rõ đơn vị và đối chiếu chính xác với mã nguồn thực tế trong "
        "`core/metrics.py`, `core/pk_models.py` và `core/deconvolution.py`."
    )
    for m in TAB2_SCIENTIFIC_METHODS:
        with st.container(border=True):
            st.markdown(f"#### 📐 {format_help_markdown(m['title'])}")
            st.markdown(format_help_markdown(m["equations"]))

    st.markdown("---")
    st.markdown("### 📊 Cẩm nang Diễn giải Kết quả, Nhận diện Sai sót & Giới hạn Phương pháp (6 Câu hỏi Cốt lõi / Chỉ số)")
    for item in TAB2_RESULT_METRICS_GUIDE:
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


def render_tab2_section_glossary() -> None:
    """Render Mục 4: Hệ thống Thuật ngữ Chuyên ngành Phân hệ 2 (Tìm kiếm & Lọc theo 6 Lĩnh vực)."""
    st.markdown("### E. Hệ thống Thuật ngữ Chuyên ngành Phân hệ 2 (Glossary — 28 Thuật ngữ × 6 Lĩnh vực)")
    col_f1, col_f2 = st.columns([1.2, 1.3])
    with col_f1:
        search_kw = st.text_input(
            "🔍 Tìm kiếm nhanh thuật ngữ (Tiếng Việt, Tiếng Anh hoặc Tên viết tắt):",
            value="",
            placeholder="Ví dụ: Loo-Riegelman, Proost, Tikhonov, Flip-Flop, %F_abs, LLOQ...",
            key="tab2_glossary_search_input",
        ).strip()
    with col_f2:
        cat_options = ["Tất cả 6 lĩnh vực (28 thuật ngữ)"] + TAB2_GLOSSARY_CATEGORIES
        selected_cat = st.selectbox(
            "📂 Lọc theo phân nhóm lĩnh vực:",
            options=cat_options,
            key="tab2_glossary_cat_select",
        )

    search_terms = normalize_math_for_search(search_kw).split()
    filtered_entries = []
    for e in TAB2_GLOSSARY_ENTRIES:
        if selected_cat != "Tất cả 6 lĩnh vực (28 thuật ngữ)" and e["category"] != selected_cat:
            continue
        if search_terms:
            haystack = normalize_math_for_search(
                f"{e['term_vi']} {e['term_en']} {e['abbr']} {e['definition']} {e['role_in_tab2']} {e['example']}"
            )
            if not all(t in haystack for t in search_terms):
                continue
        filtered_entries.append(e)

    st.caption(f"Đang hiển thị **{len(filtered_entries)} / {len(TAB2_GLOSSARY_ENTRIES)}** thuật ngữ chuyên ngành của Phân hệ 2.")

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
            st.markdown(f"- **Vai trò trong Phân hệ 2:** {format_help_markdown(entry['role_in_tab2'])}")
            st.markdown(f"- **Công thức & Đơn vị:** {format_help_markdown(entry['formula_unit'])}")
            st.markdown(
                f"- **Ví dụ minh họa:** {format_help_markdown(entry['example'])} &nbsp; "
                f"*(Chủ đề liên quan: {format_help_markdown(entry['related_topics'])})*"
            )


def render_tab2_section_questions_and_self_learning() -> None:
    """Render Mục 5: F. Hệ thống 8 Chủ đề Tự học + G. Ngân hàng 16 Câu hỏi Gợi ý Tương tác."""
    mode_tab_sl, mode_tab_gq = st.tabs([
        "🎓 Mục F: Hệ thống 8 Chủ đề Tự học (Cơ bản → Trung cấp → Nâng cao)",
        "🧠 Mục G: Ngân hàng 16 Câu hỏi Gợi ý & Tự kiểm tra Tương tác",
    ])

    with mode_tab_sl:
        st.markdown("#### 🎓 Lộ trình Tự học Khoa học Phân hệ 2 (Đầy đủ 10 Thành phần Chuẩn / Bài học)")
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
                key="tab2_sl_level_filter",
            )
        available_topics = [
            t for t in TAB2_SELF_LEARNING_TOPICS
            if level_filter == "Tất cả cấp độ (8 bài)" or t["level"] == level_filter
        ]
        topic_labels = [f"[{t['id']}] {t['title']}" for t in available_topics]

        default_idx = 0
        target_item = st.session_state.get("tab2_help_target_item", "")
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
                key="tab2_sl_topic_selector",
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
            render_tab2_diagram_by_type(chosen_topic["diagram_type"])
            st.markdown("**7. Ví dụ thực hành / Tình huống phân tích trên Phân hệ 2:**")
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
                key=f"tab2_sl_quiz_{chosen_topic['id']}",
            )
            if ans_choice is not None:
                if quiz["options"].index(ans_choice) == quiz["correct_idx"]:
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
                key="tab2_gq_type_filter",
            )
        with col_gl:
            q_lvl_filter = st.selectbox(
                "Lọc theo cấp độ:",
                options=["Tất cả cấp độ", "1. Cơ bản", "2. Trung cấp", "3. Nâng cao"],
                key="tab2_gq_level_filter",
            )

        filtered_gqs = [
            q for q in TAB2_GUIDING_QUESTIONS
            if (q_type_filter == "Tất cả 4 loại câu hỏi (16 câu)" or q["q_type"] == q_type_filter)
            and (q_lvl_filter == "Tất cả cấp độ" or q["level"] == q_lvl_filter)
        ]
        st.caption(f"Đang hiển thị **{len(filtered_gqs)} / {len(TAB2_GUIDING_QUESTIONS)}** câu hỏi gợi ý.")

        for q in filtered_gqs:
            with st.container(border=True):
                st.markdown(f"**[{q['id']}] ({q['q_type']} — Cấp độ: {q['level']} — Định dạng: {q['format']})**")
                _render_question_widget(q, f"tab2_central_gq_{q['id']}")


def render_tab2_section_references() -> None:
    """Render Mục 6: H. Tài liệu Tham khảo Pháp quy & Học thuật Phân hệ 2."""
    st.markdown("### H. Danh mục Tài liệu Tham khảo Khoa học & Hướng dẫn Pháp quy (Phân hệ 2)")
    for ref in TAB2_REFERENCES_LIST:
        st.markdown(
            f"- **[{ref['code']}]** {format_help_markdown(ref['citation'])}\n"
            f"  - *Vai trò trong Phân hệ 2:* {format_help_markdown(ref['relevance'])}"
        )


# ==============================================================================
# 9. CÁC HÀM RENDER TRỢ GIÚP THEO NGỮ CẢNH (CONTEXTUAL HELP TRỰC TIẾP TRÊN TAB 2)
# ==============================================================================

def render_tab2_contextual_quick_bar() -> None:
    """Thanh Trợ giúp & Học tập Theo Ngữ cảnh (5 chế độ + Liên kết 2 chiều) đặt ở đầu Phân hệ 2."""
    with st.expander(
        "🎓 Trung tâm Trợ giúp & Học tập Theo Ngữ cảnh (Contextual Help, Sơ đồ Nguyên lý, Tự học & Câu hỏi Gợi ý — Phân hệ 2)",
        expanded=False,
    ):
        c_top1, c_top2, c_top3, c_top4 = st.columns(4)
        with c_top1:
            if st.button("📖 Mở Lý thuyết & 7 Sơ đồ Giải chập", key="ctx_btn_open_theory_tab2", width="stretch"):
                navigate_to_tab2_help("2. Tóm tắt Lý thuyết (Sơ đồ Minh họa) & Tiêu chuẩn Pháp quy (Theory, Diagrams & Regulatory Standards)")
                st.rerun()
        with c_top2:
            if st.button("📕 Mở Từ điển 28 Thuật ngữ NCA/Giải chập", key="ctx_btn_open_glossary_tab2", width="stretch"):
                navigate_to_tab2_help("4. Thuật ngữ (UI-Mapped Bilingual Technical Glossary)")
                st.rerun()
        with c_top3:
            if st.button("🎓 Mở 8 Bài Tự học (Cơ bản → Nâng cao)", key="ctx_btn_open_sl_tab2", width="stretch"):
                navigate_to_tab2_help("5. Câu hỏi Gợi ý & Chủ đề Tự học (Inquiry-Based Questions & Doctoral Self-Study Topics)", "SL2_B1")
                st.rerun()
        with c_top4:
            if st.button("🧠 Mở 16 Câu hỏi Tự kiểm tra", key="ctx_btn_open_gq_tab2", width="stretch"):
                navigate_to_tab2_help("5. Câu hỏi Gợi ý & Chủ đề Tự học (Inquiry-Based Questions & Doctoral Self-Study Topics)")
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
- **Phân hệ 2 làm nhiệm vụ gì?** Tính các thông số không ngăn **NCA** ($C_{\max}, T_{\max}, AUC, AUMC, MRT_{\text{oral}}, F$), khớp **mô hình ngăn đường uống ($k_a, T_{\text{lag}}$)** và thực thi đồng thời **4 phương pháp Giải chập** để truy hồi **$\%F_{\text{abs}}(t)$** và **$R_{\text{in}}(t)$** truyền sang **Phân hệ 4**.
- **3 thao tác cốt lõi:**
  1. Kiểm tra LLOQ, nhập **Liều $D_{\text{oral}}$ (mg)** và dữ liệu **Thời gian – Nồng độ** cho từng công thức $\to$ nhấn **`🚀 Cập nhật NCA & Giải chập`**.
  2. Kiểm tra **$\%AUC$ ngoại suy $\le 20\%$** và đối chiếu **$k_a$ vs $k_{10}$** để phát hiện **Flip-Flop kinetics**.
  3. Chọn **`Loo-Riegelman (Proost 1985)`** (nếu 2 ngăn) hoặc **`Volterra - Tikhonov`** (1, 2, 3 ngăn) làm phương pháp chính thức sang Phân hệ 4.
"""
            )
        with ctx_tabs[1]:
            st.markdown(
                r"""
- **Cân bằng khối lượng 2 ngăn (Loo-Riegelman / Proost 1985):**
  $$\frac{A_{\text{abs}}(t)}{V_c} = C(t) + \frac{X_p(t)}{V_c} + k_{10}AUC_{0-t} \quad ; \quad \%F_{\text{abs}}(t) = \frac{A_{\text{abs}}(t)}{A_{\text{abs},\infty}} \times 100\%$$
- **Giải chập Số học Volterra – NNLS Điều chuẩn Bậc 1:**
  $$\hat{\mathbf{r}} = \arg\min_{\mathbf{r} \ge 0} \left\{\|\mathbf{C}_{\text{obs}} - \mathbf{K}\mathbf{r}\|_2^2 + \text{scale}^2\|\mathbf{D}\mathbf{r}\|_2^2\right\} \quad \text{với } \text{scale} = \lambda\frac{\|\mathbf{K}\|_F}{\max(\|\mathbf{D}\|_F, 1)}$$
"""
            )
        with ctx_tabs[2]:
            d1, d2 = st.columns(2)
            with d1:
                st.markdown(get_tab2_deconv_comparison_svg(), unsafe_allow_html=True)
            with d2:
                st.markdown(get_tab2_f_vs_fabs_svg(), unsafe_allow_html=True)
        with ctx_tabs[3]:
            st.markdown(
                r"""
- **Lộ trình tự học gắn liền với Phân hệ 2:**
  - 🟢 **Cơ bản:** *Bài B1 (NCA, LLOQ & Smart $\lambda_z$)* • *Bài B2 ($\%F(t)$ vs $\%F_{\text{abs}}(t)$ & $R_{\text{in}}$)* • *Bài B3 (Đảo pha Flip-Flop)*.
  - 🔵 **Trung cấp:** *Bài I1 (W-N vs L-R / Proost 1985)* • *Bài I2 (Modified W-N: F.A.T., 2 ngăn, M-M)* • *Bài I3 (Volterra – Tikhonov & NNLS)*.
  - 🟣 **Nâng cao:** *Bài A1 (Đặt không chỉnh & Bias–Variance của $\lambda$)* • *Bài A2 (Lan truyền sai số sang Phân hệ 4–7)*.
"""
            )
        with ctx_tabs[4]:
            _render_question_widget(TAB2_GUIDING_QUESTIONS[0], "tab2_ctx_pre_quiz")


def render_tab2_input_contextual_popover() -> None:
    """Popover trợ giúp theo ngữ cảnh ngay tại khu vực nhập LLOQ, Liều D_oral & Bảng C_plasma(t)."""
    with st.popover(r"❓ Giải thích LLOQ, Liều $D_{\text{oral}}$ & Yêu cầu Dữ liệu Đầu vào", use_container_width=True):
        st.markdown("#### ⚙️ Hướng dẫn Tham số Đầu vào Phân hệ 2")
        for key_name in ("oral_lloq", "oral_doses_dict", "oral_comp_model"):
            p = TAB2_INPUT_PARAMETERS_HELP[key_name]
            st.markdown(f"**• {format_help_markdown(p['name_vi'])} ({format_help_markdown(p['unit'])}):** {format_help_markdown(p['definition'])}")
            st.caption(f"👉 *Ảnh hưởng:* {format_help_markdown(p['impact_when_changed'])} | {format_help_markdown(p['conditions_and_warnings'])}")
        st.markdown("---")
        _render_question_widget(TAB2_GUIDING_QUESTIONS[3], "tab2_ctx_input_quiz")
        if st.button("📖 Xem SOP & Toàn bộ 7 Tham số Đầu vào", key="ctx_btn_tab2_in_to_help"):
            navigate_to_tab2_help("1. Hướng dẫn Thao tác (Operational Guide & Practical SOP)")
            st.rerun()


def render_tab2_nca_contextual_popover() -> None:
    """Popover hướng dẫn diễn giải NCA, %AUC_extrap, F và Flip-Flop tại Phần 2.1."""
    with st.popover(r"🔬 Diễn giải NCA, $\%AUC_{\text{extrap}}$ & Đảo pha Flip-Flop", use_container_width=False):
        st.markdown("#### 📊 Cẩm nang Đọc Kết quả Phần 2.1 (NCA & Ngăn Đường uống)")
        st.markdown(get_tab2_nca_trapezoidal_svg(), unsafe_allow_html=True)
        st.markdown(get_tab2_flip_flop_kinetics_svg(), unsafe_allow_html=True)
        for item in TAB2_RESULT_METRICS_GUIDE[:2]:
            st.markdown(f"**🔹 {format_help_markdown(item['metric'])}**")
            st.markdown(f"- *Tiêu chí:* {format_help_markdown(item['q2_good_bad'])}\n- *Giới hạn:* {format_help_markdown(item['q4_NOT_conclude'])}")
        st.markdown("---")
        _render_question_widget(TAB2_GUIDING_QUESTIONS[8], "tab2_ctx_nca_quiz")
        if st.button("📘 Học chi tiết Bài B1 & Bài B3 (Flip-Flop)", key="ctx_btn_tab2_nca_to_sl"):
            navigate_to_tab2_help("5. Câu hỏi Gợi ý & Chủ đề Tự học (Inquiry-Based Questions & Doctoral Self-Study Topics)", "SL2_B3")
            st.rerun()


def render_tab2_deconv_contextual_popover() -> None:
    """Popover hướng dẫn chọn phương pháp Giải chập, tinh chỉnh λ và đọc %F_abs(t) tại Phần 2.2."""
    with st.popover(r"🧭 Hướng dẫn Chọn Giải chập, Tinh chỉnh $\lambda$ & Đọc $\%F(t)/\%F_{\text{abs}}(t)/R_{\text{in}}(t)$", use_container_width=False):
        st.markdown("#### 🔄 So sánh 4 Thuật toán Giải chập & Tinh chỉnh Điều chuẩn Tikhonov")
        st.markdown(get_tab2_deconv_comparison_svg(), unsafe_allow_html=True)
        st.markdown(get_tab2_tikhonov_lcurve_svg(), unsafe_allow_html=True)
        for key_name in ("selected_deconv_method", "deconv_tikhonov_lambda", "mod_wn_mode"):
            p = TAB2_INPUT_PARAMETERS_HELP[key_name]
            st.markdown(f"**• {format_help_markdown(p['name_vi'])}:** {format_help_markdown(p['scientific_meaning'])}")
            st.caption(f"⚠️ {format_help_markdown(p['conditions_and_warnings'])}")
        st.markdown("---")
        _render_question_widget(TAB2_GUIDING_QUESTIONS[5], "tab2_ctx_deconv_quiz")
        if st.button("📐 Mở Phương trình Toán học Proost (1985) & Volterra–NNLS", key="ctx_btn_tab2_dec_to_eq"):
            navigate_to_tab2_help("3. Phương trình Toán học & Giải thích Biến số (Mathematical Formulations & Parameter Nomenclature)")
            st.rerun()


def render_tab2_whitebox_contextual_guide() -> None:
    """Hướng dẫn đối chiếu tính tay và kiểm tra chéo ngay bên trong Expander Hộp trắng Phần 2."""
    with st.container(border=True):
        st.markdown("##### 🧮 Hướng dẫn Kiểm chứng Bảng Tính Trung gian (Hộp trắng Toán học — Phân hệ 2)")
        st.markdown(
            r"""
- **Bảng Loo-Riegelman (Proost 1985):** Kiểm tra cột `$X_p(t)/V_c$ (mg/L)` $\to$ `Xp(t) / Vc (mg/L)` (nếu mọi giá trị đều $= 0$ thì Phân hệ 1 đang khóa mô hình **1 ngăn** $k_{12}=0$), và kiểm tra cột `Điều chỉnh đơn điệu (mg)`.
- **Bảng Volterra – Tikhonov:** Đối chiếu trực tiếp cột $C_{\text{tái tạo}}(t)$ (mg/L) với $C_{\text{obs}}(t)$ (mg/L): nếu hai cột lệch nhau có hệ thống quanh $T_{\max}$, hệ số $\lambda$ đang quá lớn (**Over-smoothing**).
- **Bảng Wagner-Nelson Hiệu chỉnh:** Quan sát cột `Hiệu chỉnh bình nguyên (mg)` (chế độ F.A.T.), `Hiệu chỉnh phân bố Xp (mg)` (2 ngăn), hoặc $v_{\text{elim}}$ (`Tốc độ thải trừ v_elim (mg/h)`) (Michaelis-Menten).
- **Bảng Hình thang NCA:** Đối chiếu từng đoạn $\Delta AUC_i = 0.5(C_{i-1}+C_i)\Delta t_i$ và $\Delta AUMC_i = 0.5(t_{i-1}C_{i-1}+t_i C_i)\Delta t_i$.
- **Phân biệt 3 cột kết quả cuối (`A_abs(t) (mg)` vs `%F(t) (% Liều)` vs `%F_abs(t) (Chuẩn hóa %)`):** `A_abs(t)` là lượng thuốc thực tế (mg) đã vào tuần hoàn chung (tiệm cận $A_{\text{abs},\infty} = F \cdot D_{\text{oral}}$); `%F(t)` chia cho liều uống $D_{\text{oral}}$ (tiệm cận Sinh khả dụng tuyệt đối $F\%$); còn `%F_abs(t)` chuẩn hóa về 100% theo lượng hấp thu tối đa ($100 \times A_{\text{abs}}(t) / A_{\text{abs},\infty}$) để lập tương quan Level A.
"""
        )
        c_wb1, c_wb2 = st.columns([1.4, 1.0])
        with c_wb1:
            st.caption(f"💡 **Câu hỏi kiểm tra chéo:** *{format_help_markdown(TAB2_GUIDING_QUESTIONS[13]['question'])}*")
        with c_wb2:
            if st.button("🎓 Học Bài I1–I3 trong Trung tâm Trợ giúp", key="ctx_btn_tab2_wb_to_sl"):
                navigate_to_tab2_help("5. Câu hỏi Gợi ý & Chủ đề Tự học (Inquiry-Based Questions & Doctoral Self-Study Topics)", "SL2_I1")
                st.rerun()
