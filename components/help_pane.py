"""
Bảng Trợ giúp Ngữ cảnh Bên phải (Context-Aware Right Side Pane).
Tự động thay đổi nội dung theo Phân hệ (Tab 1 -> Tab 6) và Mô hình/Phương pháp người dùng đang chọn.
Bao gồm 4 thẻ gập chuẩn:
1. Sơ đồ Minh họa (Visual Diagrams)
2. Phương trình Toán học & Giải thích Biến số (Equations & Nomenclature)
3. Tóm tắt Lý thuyết & Tiêu chuẩn FDA (Theory & Regulatory Criteria)
4. Từ điển Thuật ngữ Nhanh (Quick Glossary)
"""

import streamlit as st
from components.svg_diagrams import (
    get_compartment_svg,
    get_lti_deconvolution_svg,
    get_ivivc_pipeline_svg,
)
from core.unit_converter import get_unit_conversion_info


def render_help_pane() -> None:
    """Hiển thị toàn bộ nội dung Bảng Trợ giúp Ngữ cảnh bên phải."""
    active_tab = st.session_state.get("active_tab", "Tab 1: PK Tĩnh mạch / Tham chiếu (UIR)")
    dose_u = st.session_state.get("dose_unit", "mg")
    conc_u = st.session_state.get("conc_unit", "mg/L")
    time_u = st.session_state.get("time_unit", "h")
    unit_info = get_unit_conversion_info(dose_u, conc_u, time_u)

    with st.container(border=True):
        st.markdown("### 📘 Bảng Trợ giúp Lý thuyết & Pháp quy FDA")
        st.caption(f"Ngữ cảnh đang mở: **{active_tab}**")

        # Khung kiểm tra đồng nhất đơn vị tự động luôn hiển thị ngắn gọn ở đầu
        with st.expander("📐 Bộ Kiểm tra Đồng nhất Đơn vị Tự động", expanded=False):
            st.markdown(unit_info["explanation_vi"])
            st.latex(unit_info["latex_formula"])

        if active_tab.startswith("Tab 1"):
            _render_tab1_help()
        elif active_tab.startswith("Tab 2"):
            _render_tab2_help()
        elif active_tab.startswith("Tab 3"):
            _render_tab3_help()
        elif active_tab.startswith("Tab 4"):
            _render_tab4_help()
        elif active_tab.startswith("Tab 5"):
            _render_tab5_help()
        elif active_tab.startswith("Tab 6"):
            _render_tab6_help()
        else:
            _render_tab7_help()


def _render_tab1_help() -> None:
    n_comp = int(st.session_state.get("selected_uir_comp", 2))
    route = st.session_state.get("iv_route", "Tiêm tĩnh mạch nhanh (IV Bolus)")
    is_oral = "Oral" in route or "uống" in route

    with st.expander("1. Sơ đồ Minh họa (Visual Diagrams)", expanded=True):
        st.markdown(f"**Sơ đồ Mô hình Dược động học {n_comp} Ngăn ({route}):**")
        st.markdown(get_compartment_svg(n_comp=n_comp, is_oral=is_oral), unsafe_allow_html=True)
        st.caption(
            "Mũi tên xanh dương: phân bố thuận nghịch giữa ngăn trung tâm và ngăn ngoại vi; "
            "Mũi tên đỏ: thải trừ không thuận nghịch khỏi ngăn trung tâm ($k_{10}$)."
        )

    with st.expander("2. Phương trình Toán học & Giải thích Biến số", expanded=True):
        st.markdown("**Hàm đa mũ tổng quát (Polyexponential Function) & Hàm đáp ứng xung đơn vị (UIR):**")
        st.latex(r"C_{IV}(t) = \sum_{i=1}^{n} A_i e^{-\lambda_i t}")
        st.latex(r"c_{\delta}(t) = \text{UIR}(t) = \frac{1}{D_{IV}}\sum_{i=1}^{n} A_i e^{-\lambda_i t}")
        if n_comp == 1:
            st.latex(r"\frac{dX_c}{dt} = -k_{10} X_c \quad ; \quad C(t) = \frac{D}{V_c} e^{-k_{10} t}")
        elif n_comp == 2:
            st.latex(r"\begin{cases} \frac{dX_c}{dt} = -(k_{10} + k_{12})X_c + k_{21}X_p \\ \frac{dX_p}{dt} = k_{12}X_c - k_{21}X_p \end{cases}")
            st.latex(r"\lambda_1 + \lambda_2 = k_{10} + k_{12} + k_{21} \quad ; \quad \lambda_1 \lambda_2 = k_{10} k_{21}")
        else:
            st.latex(r"C(t) = A_1 e^{-\lambda_1 t} + A_2 e^{-\lambda_2 t} + A_3 e^{-\lambda_3 t}")

        st.markdown(
            """
| Ký hiệu | Đơn vị chuẩn | Ý nghĩa Dược động học |
| :--- | :--- | :--- |
| $c_{\\delta}(t)$ ($UIR$) | $\\text{L}^{-1}$ (hoặc $\\text{mg/L}$ trên $1\\text{ mg}$) | Hàm đáp ứng xung đơn vị (nồng độ khi tiêm tĩnh mạch nhanh $1\\text{ đơn vị liều}$) |
| $V_c$ | $\\text{L}$ | Thể tích phân bố biểu kiến của ngăn trung tâm ($V_c = D_{IV} / \\sum A_i$) |
| $V_{dss}$ | $\\text{L}$ | Thể tích phân bố ở trạng thái cân bằng ($V_{dss} = CL \\times MRT_{IV}$) |
| $k_{10}$ | $\\text{h}^{-1}$ | Hằng số tốc độ thải trừ bậc 1 khỏi ngăn trung tâm ($k_{10} = CL / V_c$) |
| $k_{12}, k_{21}$ | $\\text{h}^{-1}$ | Hằng số tốc độ phân bố giữa ngăn trung tâm và ngăn ngoại vi 1 |
| $CL$ | $\\text{L/h}$ | Độ thanh thải toàn phần ($CL = D_{IV} / AUC_{0-\\infty}$) |
"""
        )

    with st.expander("3. Tóm tắt Lý thuyết & Tiêu chuẩn FDA", expanded=False):
        st.markdown(
            """
- **Tiêu chuẩn Thông tin Akaike ($AIC$) & Bayes ($BIC$):**
  $$AIC = N \\ln(WSS) + 2p \\quad ; \\quad BIC = N \\ln(WSS) + p \\ln(N)$$
  Mô hình có **$AIC$ nhỏ nhất** cân bằng tối ưu giữa độ chính xác ($WSS$ nhỏ) và nguyên lý tiết kiệm tham số (tránh khớp quá mức - *overfitting*).
- **Cách chọn Trọng số ($w_i$):**
  - $w_i = 1$: Khi phương sai sai số đồng nhất ở mọi mức nồng độ.
  - $w_i = 1/Y_{obs}$ hoặc $1/Y_{obs}^2$: Khi nồng độ trải rộng nhiều bậc độ lớn (pha thải trừ cuối có nồng độ nhỏ), giúp đường cong khớp chính xác ở cả pha phân bố và pha thải trừ cuối.
- **Hướng dẫn FDA (1997):** Hàm $UIR(t)$ có thể xác định từ đường tiêm tĩnh mạch (IV Bolus), truyền tĩnh mạch (IV Infusion), hoặc dung dịch uống giải phóng tức thời (Oral Solution).
"""
        )

    with st.expander("4. Từ điển Thuật ngữ Nhanh (Quick Glossary)", expanded=False):
        st.markdown(
            """
- **Phương pháp Tách phần dư (Feathering / Method of Residuals):** Kỹ thuật bóc tách tuần tự pha thải trừ cuối trên đồ thị bán lôgarit để tìm giá trị khởi tạo $(A_i, \\lambda_i)$ trước khi tối ưu hóa phi tuyến.
- **Thông số vĩ mô (Macro-constants $A_i, \\lambda_i$):** Các hệ số thu được trực tiếp từ phương trình đa mũ.
- **Thông số vi mô (Micro-constants $k_{10}, k_{12}, k_{21}$):** Hằng số tốc độ vận chuyển thực sự giữa các ngăn giải phẫu/sinh lý.
"""
        )


def _render_tab2_help() -> None:
    with st.expander("1. Sơ đồ Minh họa (Visual Diagrams)", expanded=True):
        st.markdown("**Sơ đồ Hệ thống Tuyến tính Bất biến theo Thời gian (LTI System - Giải chập):**")
        st.markdown(get_lti_deconvolution_svg(), unsafe_allow_html=True)
        st.markdown("**Sơ đồ Hấp thu Đường uống vào Ngăn Trung tâm & Ngoại vi:**")
        st.markdown(get_compartment_svg(n_comp=2, is_oral=True), unsafe_allow_html=True)

    with st.expander("2. Phương trình Toán học & Giải thích Biến số", expanded=True):
        st.markdown("**1. Phương pháp Wagner-Nelson (Mô hình 1 ngăn):**")
        st.latex(r"\%F_{abs}(t) = \frac{C(t) + k_{10} \int_{0}^{t} C(\tau)\,d\tau}{k_{10} \int_{0}^{\infty} C(\tau)\,d\tau} \times 100\%")
        st.markdown("**2. Phương pháp Loo-Riegelman (Mô hình 2 ngăn - Xấp xỉ Proost 1985):**")
        st.latex(r"\%F_{abs}(t) = \frac{C(t) + \frac{X_p(t)}{V_c} + k_{10} \int_{0}^{t} C(\tau)\,d\tau}{k_{10} \int_{0}^{\infty} C(\tau)\,d\tau} \times 100\%")
        st.latex(r"\left(\frac{X_p}{V_c}\right)_{t_i} \approx \left(\frac{X_p}{V_c}\right)_{t_{i-1}} e^{-k_{21}\Delta t} + \frac{k_{12}}{k_{21}} C_{i-1}(1 - e^{-k_{21}\Delta t}) + \Delta X_p")
        st.markdown("**3. Giải chập Số học (Numerical Deconvolution - Tích phân Volterra):**")
        st.latex(r"C_{oral}(t) = \int_{0}^{t} R_{in}(\tau) \cdot c_{\delta}(t - \tau)\,d\tau")

    with st.expander("3. Tóm tắt Lý thuyết & Tiêu chuẩn FDA", expanded=False):
        st.markdown(
            """
- **Khi nào dùng Wagner-Nelson so với Loo-Riegelman?**
  - **Wagner-Nelson** giả định cơ thể là 1 ngăn đồng nhất (không cần dữ liệu IV nếu lấy $k_{10} \\approx \\lambda_z$). Tuy nhiên, nếu thuốc có dược động học 2 ngăn rõ rệt, Wagner-Nelson sẽ làm biến dạng tốc độ hấp thu giai đoạn đầu.
  - **Loo-Riegelman** bắt buộc phải có $k_{10}, k_{12}, k_{21}$ từ dữ liệu tĩnh mạch (Tab 1) để hiệu chỉnh lượng thuốc đang nằm trong ngăn ngoại vi ($X_p/V_c$).
  - **Giải chập số học (Numerical Deconvolution)** không phụ thuộc cấu trúc ngăn cụ thể mà làm việc trực tiếp với hàm $c_{\\delta}(t)$, là phương pháp chuẩn vàng theo hướng dẫn FDA (1997).
"""
        )

    with st.expander("4. Từ điển Thuật ngữ Nhanh (Quick Glossary)", expanded=False):
        st.markdown(
            """
- **Sự khác biệt giữa $\\%F(t)$ và $\\%F_{abs}(t)$:**
  - $\\%F(t) = \\frac{A_{abs}(t)}{D_{oral}} \\times 100\\%$: Phần trăm liều uống đi vào tuần hoàn chung (tiệm cận về Sinh khả dụng tuyệt đối $F \\times 100\\%$, ví dụ $85\\%$).
  - $\\%F_{abs}(t) = \\frac{A_{abs}(t)}{A_{abs,\\infty}} \\times 100\\%$: Phân suất liều hấp thu đã chuẩn hóa theo tổng lượng hấp thu (luôn tiệm cận về $100\\%$, dùng để lập tương quan với $\\%F_{diss}$ ở Tab 4).
"""
        )


def _render_tab3_help() -> None:
    with st.expander("1. Sơ đồ Minh họa (Visual Diagrams)", expanded=True):
        st.markdown(get_ivivc_pipeline_svg(), unsafe_allow_html=True)
        st.caption("Bước 1 trong chuỗi IVIVC: Đặc trưng hóa động học hòa tan In Vitro và đánh giá sự khác biệt giữa các công thức.")

    with st.expander("2. Phương trình Toán học & Giải thích Biến số", expanded=True):
        st.markdown("**1. Hệ số Khác biệt (f1) và Hệ số Tương đồng (f2):**")
        st.latex(r"f_1 = \left( \frac{\sum_{t=1}^{n} |R_t - T_t|}{\sum_{t=1}^{n} R_t} \right) \times 100")
        st.latex(r"f_2 = 50 \cdot \log_{10} \left\{ \left[ 1 + \frac{1}{n}\sum_{t=1}^{n} (R_t - T_t)^2 \right]^{-0.5} \times 100 \right\}")
        st.markdown("**2. Sáu Mô hình Động học Hòa tan chuẩn:**")
        st.latex(r"\text{Weibull: } F_{diss}(t) = F_{max} \left[ 1 - \exp\left( -\frac{(t - T_{lag})^\beta}{\alpha} \right) \right]")
        st.latex(r"\text{Hill (Sigmoid): } F_{diss}(t) = F_{max} \frac{(t - T_{lag})^\gamma}{t_{50}^\gamma + (t - T_{lag})^\gamma}")
        st.latex(r"\text{Wagner (Bậc 1): } F_{diss}(t) = F_{max} \left[ 1 - \exp\left( -k_d (t - T_{lag}) \right) \right]")
        st.latex(r"\text{Korsmeyer-Peppas: } F_{diss}(t) = k_{KP} \cdot t^n \quad (F_{diss} \le 60\%)")
        st.latex(r"\text{Higuchi: } F_{diss}(t) = k_H \sqrt{t} \quad ; \quad \text{Makoid: } k_{MB} t^n e^{-c t}")

    with st.expander("3. Tóm tắt Lý thuyết & Tiêu chuẩn FDA", expanded=False):
        st.markdown(
            """
- **Yêu cầu của FDA đối với các công thức xây dựng IVIVC:**
  - Cần tối thiểu $2$ (khuyến cáo $\\ge 3$) công thức có tốc độ giải phóng khác nhau: Chậm (*Slow*), Trung bình (*Medium*), Nhanh (*Fast*).
  - Tốc độ hòa tan giữa các công thức phải khác biệt có ý nghĩa: **$f_2 < 50$** (hoặc chênh lệch trung bình độ hòa tan $\\ge 10\\%$).
- **Thời gian Hòa tan Trung bình ($MDT_{vitro}$):**
  $$MDT_{vitro} = \\frac{\\int_0^\\infty t \\cdot dF_{diss}(t)}{F_{\\infty}} = \\frac{ABC}{F_{\\infty}}$$
  Trong đó $ABC$ là diện tích nằm giữa đường tiệm cận $F_{\\infty}$ và đường cong hòa tan $F_{diss}(t)$.
"""
        )

    with st.expander("4. Từ điển Thuật ngữ Nhanh (Quick Glossary)", expanded=False):
        st.markdown(
            """
- **Hệ số hình dạng Weibull ($\\beta$):** Nếu $\\beta = 1$, hàm Weibull suy biến về động học bậc 1; nếu $\\beta > 1$, đường cong có dạng chữ S (có pha trễ nội tại); nếu $\\beta < 1$, đường cong có độ dốc ban đầu rất lớn (giải phóng bùng phát - *burst release*).
- **Số mũ khuếch tán Korsmeyer-Peppas ($n$):** Với viên hình trụ, $n \\approx 0.45$ biểu thị khuếch tán Fick (Higuchi); $0.45 < n < 0.89$ là vận chuyển bất thường (kết hợp khuếch tán và ăn mòn khung); $n \\ge 0.89$ là giải phóng bậc 0 (Case-II transport).
"""
        )


def _render_tab4_help() -> None:
    with st.expander("1. Sơ đồ Minh họa (Visual Diagrams)", expanded=True):
        st.markdown(get_ivivc_pipeline_svg(), unsafe_allow_html=True)

    with st.expander("2. Phương trình Toán học & Giải thích Biến số", expanded=True):
        st.markdown("**1. Đồ thị Levy (Levy Plot - Tuyến tính & Phi tuyến):**")
        st.latex(r"t_{vivo} = a + b \cdot t_{vitro}")
        st.latex(r"t_{vivo} = a + b_1 t_{vitro} + b_2 t_{vitro}^2 \;\;|\;\; t_{vivo} = a + b \cdot t_{vitro}^c")
        st.markdown("**2. Các Phương trình Tương quan Level A:**")
        st.latex(r"\text{Tuyến tính: } Y = \beta_0 + \beta_1 X")
        st.latex(r"\text{Đa thức: } Y = \beta_0 + \beta_1 X + \beta_2 X^2 (+ \beta_3 X^3)")
        st.latex(r"\text{Lũy thừa (Dunne 1997): } Y = \alpha X^\beta + \gamma")
        st.latex(r"\text{Michaelis-Menten: } Y = \frac{V_{max} X}{K_m + X}")
        st.latex(r"\text{Tiệm cận Mũ: } Y = Y_{max}(1 - e^{-k X}) + Y_0")
        st.latex(r"\text{Sigmoid / Hill (Polli 1996): } Y = \frac{Y_{max} X^\gamma}{X_{50}^\gamma + X^\gamma}")
        st.markdown("**3. Các Phương trình Tương quan Level B & Level C:**")
        st.latex(r"Y = \beta_0 + \beta_1 X \;\;|\;\; Y = \alpha X^\beta \;\;|\;\; Y = \beta_0 + \beta_1 \ln(X)")
        st.latex(r"Y = \alpha e^{\beta X} \;\;|\;\; Y = \frac{Y_{max} X}{K_m + X}")

    with st.expander("3. Tóm tắt Lý thuyết & Tiêu chuẩn FDA", expanded=False):
        st.markdown(
            """
- **Phân loại 4 Mức Tương quan của FDA (1997):**
  1. **Mức A (Level A):** Tương quan điểm - điểm (*point-to-point*) giữa toàn bộ đường cong hòa tan *in vitro* và đường cong hấp thu *in vivo*. Đây là mức cao nhất, cho phép dự đoán nguyên vẹn đường cong nồng độ máu $C_{plasma}(t)$ và xin miễn thử BE (*Biowaiver*).
  2. **Mức B (Level B):** So sánh $MDT_{vitro}$ với $MRT_{oral}$ hoặc $MAT$. **Hạn chế pháp quy:** Nhiều đường cong nồng độ máu khác nhau có thể có cùng một giá trị $MRT$, nên Level B không thể dùng để xin miễn thử BE hay chứng minh biên tiêu chuẩn hòa tan.
  3. **Mức C (Level C - Đơn điểm & Đa điểm):**
     - *Single Level C:* Liên hệ 1 thời điểm hòa tan với 1 thông số PK ($C_{max}$ hoặc $AUC$). Chỉ hỗ trợ phát triển công thức.
     - *Multiple Level C:* Liên hệ $\\ge 3$ thời điểm hòa tan (đầu, giữa, cuối: ví dụ $25\\%, 50\\%, 80\\%$) với cả $C_{max}$ và $AUC$. Nếu đạt tiêu chuẩn ở ít nhất 3 thời điểm, FDA cho phép dùng để thiết lập tiêu chuẩn hòa tan và xin Biowaiver.
  4. **Mức D (Level D):** Tương quan thứ bậc (*Rank-order*) bán định lượng, chỉ dùng định hướng bào chế.
- **Quy tắc Bất biến Co giãn Thời gian của FDA:** Hệ số $a$ (*time-shift*) và $b$ (*time-scale*) từ Levy Plot **bắt buộc phải giống nhau cho tất cả các công thức** đưa vào mô hình Level A.
"""
        )

    with st.expander("4. Từ điển Thuật ngữ Nhanh (Quick Glossary)", expanded=False):
        st.markdown(
            """
- **Levy Plot:** Đồ thị biểu diễn thời gian cần thiết để đạt cùng một phần trăm hấp thu *in vivo* ($t_{vivo}$) theo thời gian cần thiết để đạt phần trăm hòa tan tương ứng *in vitro* ($t_{vitro}$).
- **Nội suy PCHIP:** Nội suy đa thức bậc ba bảo toàn tính đơn điệu từng khúc (*Piecewise Cubic Hermite Interpolating Polynomial*), ngăn chặn hiện tượng dao động giả tạo (Runge's phenomenon) khi nội suy đường cong hấp thu.
"""
        )


def _render_tab5_help() -> None:
    with st.expander("1. Sơ đồ Minh họa (Visual Diagrams)", expanded=True):
        st.markdown(get_ivivc_pipeline_svg(), unsafe_allow_html=True)

    with st.expander("2. Phương trình Toán học & Giải thích Biến số", expanded=True):
        st.markdown("**1. Chuỗi Phép chập Dự đoán Ngược (Reverse Convolution Pipeline):**")
        st.latex(r"A_{abs,pred}(t) = D_{oral} \cdot F \cdot \frac{\%F_{abs,pred}(t)}{100}")
        st.latex(r"R_{in,pred}(t) = \frac{d A_{abs,pred}(t)}{dt}")
        st.latex(r"C_{pred}(t) = \int_{0}^{t} R_{in,pred}(\tau) \cdot c_{\delta}(t - \tau)\,d\tau")
        st.markdown("**2. Công thức Sai số Dự đoán Phần trăm (%PE):**")
        st.latex(r"\%PE_{\theta} = \frac{|\theta_{obs} - \theta_{pred}|}{\theta_{obs}} \times 100\%")

    with st.expander("3. Tóm tắt Lý thuyết & Tiêu chuẩn FDA", expanded=False):
        st.markdown(
            """
- **Tiêu chuẩn Thẩm định Nội (Internal Predictability - FDA 1997):**
  - Đánh giá trên chính các công thức đã dùng để xây dựng mô hình IVIVC (tối thiểu 2 - 3 công thức).
  - **ĐẠT (PASS)** khi đồng thời thỏa mãn 2 điều kiện cho cả $C_{max}$ và $AUC$:
    1. Sai số dự đoán trung bình qua các công thức: **$\\text{Mean }\\%PE \\le 10\\%$**
    2. Không có bất kỳ công thức đơn lẻ nào có: **$\\%PE > 15\\%$**
- **Tiêu chuẩn Thẩm định Ngoại (External Predictability - FDA 1997):**
  - Đánh giá trên một lô công thức độc lập không tham gia vào quá trình xây dựng IVIVC.
  - **$\\%PE \\le 10\\%$**: **ĐẠT (PASS)** — Xác lập thành công khả năng dự đoán ngoại.
  - **$10\\% < \\%PE \\le 20\\%$**: **KHÔNG KẾT LUẬN ĐƯỢC (INCONCLUSIVE)** — Cần thẩm định bổ sung trên các lô khác.
  - **$\\%PE > 20\\%$**: **KHÔNG ĐẠT (FAIL)** — Mô hình không đạt khả năng dự đoán ngoại.
"""
        )

    with st.expander("4. Từ điển Thuật ngữ Nhanh (Quick Glossary)", expanded=False):
        st.markdown(
            """
- **Khi nào bắt buộc phải Thẩm định Ngoại?** Theo FDA (1997), nếu thuốc có khoảng trị liệu hẹp (*Narrow Therapeutic Index - NTI*) hoặc nếu Thẩm định nội không đạt đầy đủ tiêu chuẩn, việc thẩm định ngoại là bắt buộc.
"""
        )


def _render_tab6_help() -> None:
    with st.expander("1. Sơ đồ Minh họa (Visual Diagrams)", expanded=True):
        st.markdown(get_ivivc_pipeline_svg(), unsafe_allow_html=True)

    with st.expander("2. Phương trình Toán học & Giải thích Biến số", expanded=True):
        st.markdown("**1. Nguyên lý Chồng chất cho Đa liều (Principle of Superposition):**")
        st.latex(r"C_{multi}(t) = \frac{D_{load}}{D_{1}} C_{1}(t) + \sum_{k=1}^{N-1} \frac{D_m}{D_{1}} C_{1}(t - k\tau)")
        st.markdown("**2. Các Thông số ở Trạng thái Cân bằng (Steady-State):**")
        st.latex(r"C_{avg,ss} = \frac{AUC_{0-\tau,ss}}{\tau}")
        st.latex(r"\%Fluctuation = \frac{C_{max,ss} - C_{min,ss}}{C_{avg,ss}} \times 100\%")
        st.latex(r"R_{ac} = \frac{AUC_{0-\tau,ss}}{AUC_{0-\tau,\text{liều 1}}}")

    with st.expander("3. Tóm tắt Lý thuyết & Tiêu chuẩn FDA", expanded=False):
        st.markdown(
            """
- **Thiết lập Biên Tiêu chuẩn Hòa tan (Dissolution Specification Limits - FDA 1997):**
  - Dùng mô hình IVIVC Level A để dự đoán $C_{max}$ và $AUC$ tại **Biên trên (Upper Limit)** và **Biên dưới (Lower Limit)** của dải tiêu chuẩn hòa tan dự kiến.
  - Theo hướng dẫn FDA (1997): **Chênh lệch $C_{max}$ và $AUC$ dự đoán giữa biên trên và biên dưới không được vượt quá $20\\%$**.
"""
        )

    with st.expander("4. Từ điển Thuật ngữ Nhanh (Quick Glossary)", expanded=False):
        st.markdown(
            """
- **Dải Tiêu chuẩn Hòa tan (Dissolution Specification Window):** Vùng giới hạn của đường cong hòa tan *in vitro* ($Q \\pm \\Delta Q\\%$) dùng kiểm soát chất lượng xuất xưởng lô thuốc.
- **Cửa sổ Trị liệu (Therapeutic Window):** Khoảng nồng độ nằm giữa Nồng độ tối thiểu có hiệu quả ($MEC$) và Nồng độ tối thiểu gây độc ($MTC$). Dạng bào chế giải phóng kéo dài giúp giảm $\\%Fluctuation$, duy trì nồng độ thuốc ổn định trong cửa sổ trị liệu.
"""
        )


def _render_tab7_help() -> None:
    with st.expander("1. Sơ đồ Minh họa (Visual Diagrams)", expanded=True):
        st.markdown(get_ivivc_pipeline_svg(), unsafe_allow_html=True)
        st.caption(
            "Chuỗi mô phỏng Thử nghiệm Tương đương Sinh học Ảo (VBE): "
            "Động học hòa tan R & T (Weibull/Hill) → IVIVC Level A → Phép chập cá thể (BSV + WSV) → NCA → Thống kê TOST 90% CI."
        )

    with st.expander("2. Phương trình Toán học & Giải thích Biến số", expanded=True):
        st.markdown("**1. Hệ số Khác biệt ($f_1$) và Hệ số Tương đồng ($f_2$):**")
        st.latex(r"f_1 = 100 \times \frac{\sum_{t=1}^{n} |R_t - T_t|}{\sum_{t=1}^{n} R_t} \quad ; \quad f_2 = 50 \cdot \log_{10} \left\{ \frac{100}{\sqrt{1 + \frac{1}{n}\sum_{t=1}^{n}(R_t - T_t)^2}} \right\}")
        st.markdown("**2. Chuyển đổi Phương sai Lôgarit Tự nhiên (Lognormal Variance):**")
        st.latex(r"\sigma^2 = \ln\left(1 + \left(\frac{CV\%}{100}\right)^2\right) \quad ; \quad \theta_{i,p} = \theta_{pop} \cdot \exp(\eta_i + \kappa_{i,p})")
        st.markdown("**3. Kiểm định Hai Một Phía (TOST 90% CI) trên Thang Lôgarit:**")
        st.latex(r"90\%\text{ CI}_{\ln} = (\bar{Y}_T - \bar{Y}_R) \pm t_{0.05, df} \cdot SE_{\Delta} \quad ; \quad GMR = 100 \times \exp(\bar{Y}_T - \bar{Y}_R)")

    with st.expander("3. Tóm tắt Lý thuyết & Tiêu chuẩn Pháp quy (US FDA / EMA / ICH M13A)", expanded=False):
        st.markdown(
            """
- **So sánh Hòa tan $f_1 / f_2$ (Bước 2):**
  - Tối thiểu $3$ thời điểm lấy mẫu ($t > 0$); ít nhất $12$ đơn vị/lô; chỉ lấy tối đa **một thời điểm sau khi thuốc tham chiếu (R) hoặc cả R & T đạt $>85\\%$**.
  - $CV \\le 20\\%$ tại thời điểm sớm và $CV \\le 10\\%$ tại các thời điểm sau. Nếu vi phạm giới hạn $CV$, EMA khuyến cáo đánh giá **Bootstrap $f_2$ kỳ vọng** từ dữ liệu từng viên thực nghiệm.
  - **Lưu ý quan trọng:** $f_2 \\ge 50$ chỉ xác nhận tương đồng hòa tan *in vitro*, **không đồng nghĩa** với tương đương sinh học *in vivo*.
- **Tiêu chuẩn Chấp nhận Tương đương Sinh học Trung bình (Average BE - Bước 7):**
  - Khoảng tin cậy $90\\%$ của tỷ số trung bình hình học ($GMR$) cho cả **$C_{max}$** và **$AUC_{0-t}$** (và **$AUC_{0-\\infty}$** theo US FDA) phải nằm trọn trong khoảng **$80.00\\% - 125.00\\%$** ($90.00\\% - 111.11\\%$ đối với thuốc có khoảng trị liệu hẹp - NTI).
- **Thuốc Biến thiên Cao (HVD, $CV_{WR} > 30\\%$ trên thiết kế Lặp lại):**
  - **EMA (ABEL):** Mở rộng giới hạn chấp nhận của $C_{max}$ theo $\\exp(\\pm 0.760 \\cdot s_{WR})$ (tối đa $69.84\\% - 143.19\\%$ khi $CV_{WR} \\ge 50\\%$), kèm điều kiện ràng buộc $GMR \\in [80.00\\%, 125.00\\%]$.
  - **US FDA (RSABE):** Đánh giá tiêu chuẩn quy chiếu theo phương sai thuốc tham chiếu ($s_{WR} \\ge 0.294$) kèm ràng buộc $GMR \\in [80.00\\%, 125.00\\%]$.
"""
        )

    with st.expander("4. Từ điển Thuật ngữ Nhanh (Quick Glossary)", expanded=False):
        st.markdown(
            """
- **BSV (Between-Subject Variability, $\\eta_i$):** Biến thiên dược động học giữa các người tình nguyện ($CL, V_c$).
- **WSV (Within-Subject Variability, $\\kappa_{i,p}$):** Biến thiên nội cá thể giữa các giai đoạn dùng thuốc, quyết định trực tiếp độ rộng của khoảng tin cậy $90\\%\text{ CI}$ trong thiết kế chéo.
- **LULO (Linear-Up / Log-Down Trapezoidal):** Quy tắc tính diện tích hình thang tuyến tính ở pha nồng độ tăng và hình thang lôgarit ở pha nồng độ giảm.
"""
        )
