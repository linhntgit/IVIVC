"""
Bảng Trợ giúp Ngữ cảnh Bên phải (Context-Aware Right Side Pane).
Tự động thay đổi nội dung theo Phân hệ (Phân hệ 1 -> Phân hệ 7) và Mô hình/Phương pháp người dùng đang chọn.
Được thiết kế như một Cẩm nang Tự học Chuyên sâu (Interactive Academic & Regulatory Compendium)
với hệ thống thuật ngữ song ngữ Việt - Anh chuẩn quốc tế, bao gồm 4 thẻ gập chuẩn ở mỗi phân hệ:
1. Sơ đồ Minh họa & Bản chất Hệ thống (Visual Diagrams & Physical/Physiological Meaning)
2. Phương trình Toán học & Giải thích Biến số (Mathematical Equations & Nomenclature)
3. Tóm tắt Lý thuyết & Tiêu chuẩn Pháp quy (Biopharmaceutics Theory & Regulatory Guidance)
4. Từ điển Thuật ngữ & Tài liệu Tham khảo Tự học (Bilingual Glossary & Key References)
"""

import ast
from functools import lru_cache
from pathlib import Path
import unicodedata

import streamlit as st
from components.svg_diagrams import (
    get_compartment_svg,
    get_lti_deconvolution_svg,
    get_ivivc_pipeline_svg,
)
from core.unit_converter import get_unit_conversion_info


HELP_TOPICS = (
    ("Phân hệ 1", "PK tĩnh mạch, mô hình ngăn, UIR, IV bolus, infusion", "liều, truyền tĩnh mạch, clearance, thể tích phân bố, k10, k12, k21"),
    ("Phân hệ 2", "PK đường uống, NCA, giải chập (deconvolution)", "AUC, Cmax, Tmax, tikhonov, hấp thu, đường uống"),
    ("Phân hệ 3", "Hòa tan in vitro, f1, f2, Weibull, Hill", "dissolution, similarity, fitting, đường cong hòa tan"),
    ("Phân hệ 4", "IVIVC mức A, B, C, D, Levy scaling", "tương quan, hiệu chỉnh, fraction absorbed, correlation"),
    ("Phân hệ 5", "Thẩm định nội/ngoại, sai số dự đoán %PE", "validation, internal, external, prediction error"),
    ("Phân hệ 6", "Dự đoán nồng độ, đa liều, biên hòa tan", "prediction, concentration, safe space, multiple dose"),
    ("Phân hệ 7", "Virtual BE, thiết kế nghiên cứu, CV, thống kê BE", "VBE, bioequivalence, crossover, replicate, parallel, ANOVA, GMR, CI90"),
)


def _search_normalize(value: str) -> str:
    value = unicodedata.normalize("NFD", value.casefold().replace("đ", "d"))
    return "".join(ch for ch in value if not unicodedata.combining(ch))


@lru_cache(maxsize=1)
def _help_search_corpus() -> dict[str, str]:
    """Index actual help copy once, without executing help renderers or rerunning calculations."""
    tree = ast.parse(Path(__file__).read_text(encoding="utf-8"))
    corpus = {}
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name.startswith("_render_tab") and node.name.endswith("_help"):
            chapter = "Phân hệ " + node.name.split("_tab", 1)[1].split("_", 1)[0]
            corpus[chapter] = " ".join(
                child.value for child in ast.walk(node)
                if isinstance(child, ast.Constant) and isinstance(child.value, str)
            )
    return corpus


def search_help_topics(query: str) -> list[tuple[str, str]]:
    """Search the help content and titles, including Vietnamese without accents."""
    terms = _search_normalize(query).split()
    if not terms:
        return []
    corpus = _help_search_corpus()
    return [(chapter, title) for chapter, title, keywords in HELP_TOPICS
            if all(term in _search_normalize(f"{chapter} {title} {keywords} {corpus.get(chapter, '')}") for term in terms)]


def _set_help_chapter(chapter: str) -> None:
    st.session_state["_help_browse_chapter"] = chapter
    st.session_state["_help_browse_selector"] = chapter


def _on_help_chapter_select() -> None:
    st.session_state["_help_browse_chapter"] = st.session_state["_help_browse_selector"]


def _help_navigation(active_tab: str, *, key_prefix: str) -> str:
    """Keep free browsing separate from the workspace's active calculation tab."""
    chapters = [name for name, _, _ in HELP_TOPICS]
    current = next((name for name in chapters if active_tab.startswith(name)), chapters[0])
    if st.session_state.get("_help_context_chapter") != current:
        st.session_state["_help_context_chapter"] = current
        _set_help_chapter(current)

    chosen = st.session_state.get("_help_browse_chapter", current)
    if chosen not in chapters:
        chosen = current
    if st.session_state.get("_help_browse_selector") != chosen:
        _set_help_chapter(chosen)

    st.caption(f"📍 Ngữ cảnh làm việc: **{active_tab}**")
    st.selectbox(
        "📚 Xem chủ đề trợ giúp",
        chapters,
        format_func=lambda name: next(title for chapter, title, _ in HELP_TOPICS if chapter == name),
        key="_help_browse_selector",
        on_change=_on_help_chapter_select,
    )
    chosen = st.session_state["_help_browse_chapter"]
    if chosen != current:
        st.button("↩ Quay lại ngữ cảnh đang mở", key=f"{key_prefix}_back_context",
                  use_container_width=True, on_click=_set_help_chapter, args=(current,))

    query = st.text_input("🔎 Tìm trong trợ giúp", key=f"{key_prefix}_search", placeholder="VD: AUC, hòa tan, replicate…")
    if query.strip():
        matches = search_help_topics(query)
        if not matches:
            st.caption("Không tìm thấy chủ đề phù hợp. Thử từ khóa khác hoặc ngắn hơn.")
        else:
            st.caption(f"Tìm thấy {len(matches)} chủ đề:")
            for chapter, title in matches:
                st.button(f"🔍 {title}", key=f"{key_prefix}_result_{chapter}",
                          use_container_width=True, on_click=_set_help_chapter, args=(chapter,))
    return next((name for name, _, _ in HELP_TOPICS if name == chosen), current)


if hasattr(st, "dialog"):
    @st.dialog("📘 Cẩm nang Lý thuyết, Toán học & Pháp quy (FDA / EMA / ICH)", width="large")
    def _show_help_modal_dialog(active_tab: str, unit_info: dict) -> None:
        viewed_chapter = _help_navigation(active_tab, key_prefix="dialog_help")
        _render_help_body(viewed_chapter, unit_info, is_fullscreen=True)
        st.markdown("---")
        if st.button("✖ Đóng cửa sổ nổi", key="btn_close_help_dialog", use_container_width=True):
            st.rerun()


def render_help_pane(mode: str = "side") -> None:
    """Hiển thị toàn bộ nội dung Bảng Trợ giúp Ngữ cảnh theo từng Phân hệ (Phân hệ 1 -> Phân hệ 7).

    Hỗ trợ 2 chế độ hiển thị:
    - 'side' (mặc định): Nằm ở cột 32% bên phải màn hình, có nút mở rộng toàn màn hình và cửa sổ nổi.
    - 'fullscreen': Chiếm trọn 100% bề rộng màn hình với thanh điều hướng và nút thu nhỏ lại (co lại).
    """
    active_tab = st.session_state.get("active_tab", "Phân hệ 1: PK Tĩnh mạch / Tham chiếu (UIR)")
    dose_u = st.session_state.get("dose_unit", "mg")
    conc_u = st.session_state.get("conc_unit", "mg/L")
    time_u = st.session_state.get("time_unit", "h")
    unit_info = get_unit_conversion_info(dose_u, conc_u, time_u)

    if mode == "fullscreen":
        with st.container(border=True):
            bar_c1, bar_c2, bar_c3 = st.columns([0.62, 0.23, 0.15], vertical_alignment="center")
            with bar_c1:
                st.markdown("## 📘 Cẩm nang Lý thuyết, Toán học & Pháp quy (Toàn màn hình)")
                st.caption(f"📍 Phân hệ hiện tại: **{active_tab}** | Hệ đơn vị chuẩn: **{dose_u}**, **{conc_u}**, **{time_u}**")
            with bar_c2:
                if st.button("🗗 Thu nhỏ lại (32%)", key="btn_help_collapse_top", type="primary", use_container_width=True, help="Thu cẩm nang về lại thanh bên phải 32% để tiếp tục thực hành tính toán"):
                    st.session_state["help_view_mode"] = "side"
                    st.rerun()
            with bar_c3:
                if st.button("✖ Đóng trợ giúp", key="btn_help_close_top", use_container_width=True, help="Đóng cẩm nang trợ giúp"):
                    st.session_state["show_help_pane"] = False
                    st.session_state['_sync_help_toggle_pending'] = True
                    st.session_state["help_view_mode"] = "side"
                    st.rerun()

            st.info(
                "💡 **Chế độ Đọc Toàn màn hình (Full-Screen Reading Mode):** "
                "Toàn bộ chiều rộng màn hình được mở rộng tối đa giúp các sơ đồ SVG, phương trình vi phân / đa mũ KaTeX và các bảng đối chiếu pháp quy (3–14 cột) hiển thị rõ ràng, không bị co kéo. "
                "Khi đọc xong, bạn có thể nhấn nút **'Thu nhỏ lại (32%)'** ở trên hoặc cuối trang để quay lại bảng tính toán song song."
            )

            viewed_chapter = _help_navigation(active_tab, key_prefix="full_help")
            _render_help_body(viewed_chapter, unit_info, is_fullscreen=True)

            st.markdown("---")
            bot_c1, bot_c2 = st.columns([0.72, 0.28], vertical_alignment="center")
            with bot_c1:
                st.caption(f"Đã xem xong cẩm nang **{active_tab}**. Nhấn nút bên cạnh để quay lại màn hình thực hành.")
            with bot_c2:
                if st.button("🗗 Thu nhỏ lại (32% bên phải)", key="btn_help_collapse_bottom", type="primary", use_container_width=True):
                    st.session_state["help_view_mode"] = "side"
                    st.rerun()
    else:
        with st.container(border=True):
            col_h1, col_h2, col_h3 = st.columns([0.42, 0.32, 0.26], vertical_alignment="center")
            with col_h1:
                st.markdown("### 📘 Cẩm nang")
            with col_h2:
                if st.button("⛶ Toàn màn hình", key="btn_help_popout_side", help="Mở rộng cẩm nang ra toàn màn hình", use_container_width=True):
                    st.session_state["help_view_mode"] = "fullscreen"
                    st.rerun()
            with col_h3:
                if hasattr(st, "dialog") and st.button("↗️ Cửa sổ nổi", key="btn_help_modal_side", help="Mở cẩm nang dưới dạng cửa sổ nổi", use_container_width=True):
                    _show_help_modal_dialog(active_tab, unit_info)

            viewed_chapter = _help_navigation(active_tab, key_prefix="side_help")
            _render_help_body(viewed_chapter, unit_info, is_fullscreen=False)


def _render_help_body(active_tab: str, unit_info: dict, is_fullscreen: bool = False) -> None:
    """Hiển thị chi tiết nội dung cẩm nang gồm bộ kiểm tra đơn vị và 4 thẻ gập chuyên sâu."""
    with st.expander("📐 Bộ Kiểm tra Đồng nhất Thứ nguyên & Đơn vị Tự động (Dimensional Analysis)", expanded=is_fullscreen):
        st.markdown(unit_info["explanation_vi"])
        st.latex(unit_info["latex_formula"])
        st.caption(
            "💡 **Nguyên tắc bảo toàn thứ nguyên (*Dimensional Homogeneity*):** Mọi phép tính tích chập (*Convolution*) "
            "và giải chập (*Deconvolution*) trong hệ thống đều tự động quy đổi nội bộ về hệ đơn vị chuẩn "
            "(mg, mg/L, h, L) trước khi giải hệ phương trình."
        )

    if active_tab.startswith(("Phân hệ 1", "Tab 1")):
        _render_tab1_help(is_fullscreen=is_fullscreen)
    elif active_tab.startswith(("Phân hệ 2", "Tab 2")):
        _render_tab2_help(is_fullscreen=is_fullscreen)
    elif active_tab.startswith(("Phân hệ 3", "Tab 3")):
        _render_tab3_help(is_fullscreen=is_fullscreen)
    elif active_tab.startswith(("Phân hệ 4", "Tab 4")):
        _render_tab4_help(is_fullscreen=is_fullscreen)
    elif active_tab.startswith(("Phân hệ 5", "Tab 5")):
        _render_tab5_help(is_fullscreen=is_fullscreen)
    elif active_tab.startswith(("Phân hệ 6", "Tab 6")):
        _render_tab6_help(is_fullscreen=is_fullscreen)
    else:
        _render_tab7_help(is_fullscreen=is_fullscreen)


# ==============================================================================
# PHÂN HỆ 1: DƯỢC ĐỘNG HỌC TĨNH MẠCH / THAM CHIẾU & HÀM ĐÁP ỨNG XUNG ĐƠN VỊ UIR(t)
# ==============================================================================
def _render_tab1_help(is_fullscreen: bool = False) -> None:
    n_comp = int(st.session_state.get("selected_uir_comp", 2))
    route = st.session_state.get("iv_route", "Tiêm tĩnh mạch nhanh (IV Bolus)")
    is_oral = "Oral" in route or "uống" in route

    with st.expander("1. Sơ đồ Minh họa & Bản chất Sinh lý (Visual Diagrams)", expanded=True):
        st.markdown(f"**Sơ đồ Mô hình Dược động học {n_comp} Ngăn (*{n_comp}-Compartment PK Model* — {route}):**")
        st.markdown(get_compartment_svg(n_comp=n_comp, is_oral=is_oral), unsafe_allow_html=True)
        st.markdown(
            """
- **Ngăn trung tâm (*Central Compartment*, $X_c, V_c$):** Đại diện cho huyết tương và các cơ quan tưới máu dồi dào (tim, gan, thận, phổi, não), nơi thuốc đạt cân bằng phân bố gần như tức thời sau khi vào tuần hoàn chung (*Systemic Circulation*).
- **Ngăn ngoại vi nông (*Shallow Peripheral Compartment*, $X_{p1}, V_{p1}$):** Các mô tưới máu trung bình (cơ vân, da), trao đổi thuốc thuận nghịch với ngăn trung tâm qua cặp hằng số tốc độ phân bố $k_{12}, k_{21}$.
- **Ngăn ngoại vi sâu (*Deep Peripheral Compartment*, $X_{p2}, V_{p2}$):** Các mô tưới máu kém hoặc gắn kết thuốc mạnh (mô mỡ, xương), tạo ra pha thải trừ cuối rất chậm trên đồ thị bán lôgarit (*Semi-log Plot*).
"""
        )

    with st.expander("2. Phương trình Toán học & Giải thích Biến số (Equations & Nomenclature)", expanded=True):
        st.markdown("**1. Hàm Đa Mũ (*Polyexponential Function*) & Hàm Đáp ứng Xung Đơn vị (*Unit Impulse Response — UIR*):**")
        st.latex(r"C_{IV}(t) = \sum_{i=1}^{n} A_i e^{-\lambda_i t} \quad ; \quad c_{\delta}(t) = \text{UIR}(t) = \frac{1}{D_{ref}}\sum_{i=1}^{n} A_i e^{-\lambda_i t}")
        st.markdown("**2. Hệ Phương trình Vi phân Mô hình Ngăn Tuyến tính (*Linear Mammillary Model*):**")
        if n_comp == 1:
            st.latex(r"\frac{dX_c}{dt} = -k_{10} X_c \implies C(t) = \frac{D}{V_c} e^{-k_{10} t}")
        elif n_comp == 2:
            st.latex(r"\begin{cases} \frac{dX_c}{dt} = -(k_{10} + k_{12})X_c + k_{21}X_{p1} \\ \frac{dX_{p1}}{dt} = k_{12}X_c - k_{21}X_{p1} \end{cases}")
            st.latex(r"\lambda_1 + \lambda_2 = k_{10} + k_{12} + k_{21} \quad ; \quad \lambda_1 \lambda_2 = k_{10} k_{21}")
            st.latex(r"k_{21} = \frac{A_1 \lambda_2 + A_2 \lambda_1}{A_1 + A_2} \quad ; \quad k_{10} = \frac{\lambda_1 \lambda_2}{k_{21}} \quad ; \quad k_{12} = (\lambda_1 + \lambda_2) - k_{10} - k_{21}")
        else:
            st.latex(r"C(t) = A_1 e^{-\lambda_1 t} + A_2 e^{-\lambda_2 t} + A_3 e^{-\lambda_3 t} \quad (\lambda_1 > \lambda_2 > \lambda_3 > 0)")

        st.markdown("**3. Hiệu chỉnh khi Truyền Tĩnh mạch Hằng tốc (*Constant-Rate IV Infusion*, thời gian truyền $T_{inf}$):**")
        st.latex(r"C_{inf}(t) = \sum_{i=1}^{n} \frac{A_i}{\lambda_i T_{inf}} \left(1 - e^{-\lambda_i \min(t, T_{inf})}\right) e^{-\lambda_i \max(0, t - T_{inf})}")

        st.markdown(
            """
| Thông số & Thuật ngữ (*Parameter*) | Đơn vị | Công thức & Ý nghĩa Sinh dược học |
| :--- | :--- | :--- |
| $c_{\\delta}(t)$ — *Unit Impulse Response (UIR)* | $\\text{L}^{-1}$ | Đáp ứng nồng độ của cơ thể với $1$ đơn vị liều nhập vào tức thời (hạt nhân của phép tích chập/giải chập) |
| $A_i, \\lambda_i$ — *Macro-constants (Slopes & Intercepts)* | $\\text{mg/L}, \\text{h}^{-1}$ | Hệ số biên độ và hằng số tốc độ lai (*hybrid rate constants*) của từng pha mũ ($i = 1..n$) |
| $k_{10}$ — *Elimination Micro-constant* | $\\text{h}^{-1}$ | Hằng số tốc độ thải trừ bậc 1 không thuận nghịch khỏi ngăn trung tâm ($k_{10} = CL / V_c$) |
| $k_{12}, k_{21}$ — *Distribution Micro-constants* | $\\text{h}^{-1}$ | Hằng số tốc độ vận chuyển thuận nghịch giữa ngăn trung tâm và ngăn ngoại vi |
| $V_c$ — *Central Volume of Distribution* | $\\text{L}$ | Thể tích phân bố biểu kiến của ngăn trung tâm ($V_c = D_{IV} / \\sum A_i$) |
| $V_{dss}$ — *Steady-State Distribution Volume* | $\\text{L}$ | Thể tích phân bố ở trạng thái cân bằng ($V_{dss} = CL \\times MRT_{IV} = V_c [1 + k_{12}/k_{21} + \\dots]$) |
| $CL$ — *Total Systemic Clearance* | $\\text{L/h}$ | Độ thanh thải toàn phần của cơ thể ($CL = D_{IV} / AUC_{0-\\infty}$), phản ánh năng lực thải trừ của gan/thận |
| $t_{1/2,\\lambda_z}$ — *Terminal Half-life* | $\\text{h}$ | Thời gian bán thải pha cuối ($t_{1/2,\\lambda_z} = \\ln(2) / \\lambda_z \\approx 0.693 / \\lambda_n$) |
"""
        )

    with st.expander("3. Tóm tắt Lý thuyết & Tiêu chuẩn Pháp quy (Theory & Regulatory Criteria)", expanded=is_fullscreen):
        st.markdown(
            """
- **Lý thuyết Hệ thống Tuyến tính Bất biến theo Thời gian (*Linear Time-Invariant System — LTI*):**
  - Trong dược động học tuyến tính (khi các quá trình phân bố, chuyển hóa, thải trừ không bị bão hòa enzyme hay protein vận chuyển), cơ thể hoạt động như một hệ thống LTI.
  - Hàm $c_{\\delta}(t) = \\text{UIR}(t)$ đóng vai trò là **đặc trưng truyền đạt nội tại (*System Transfer Characteristic*)** của riêng dược chất đó trong cơ thể, hoàn toàn độc lập với dạng bào chế.
- **Nguyên lý Tiết kiệm Tham số (*Principle of Parsimony*) & Lựa chọn Số Ngăn Tối ưu:**
  $$AIC = N \\ln(WSS) + 2p \\quad ; \\quad BIC = N \\ln(WSS) + p \\ln(N) \\quad ; \\quad WSS = \\sum_{i=1}^{N} w_i \\left(C_{obs,i} - C_{pred,i}\\right)^2$$
  - Thêm ngăn mới luôn làm giảm tổng bình phương sai số có trọng số ($WSS$), nhưng nếu giảm không đáng kể thì hình phạt $2p$ sẽ làm tăng $AIC$. **Mô hình có $AIC$ nhỏ nhất** tránh được hiện tượng khớp quá mức (*overfitting*) và bất định tham số (*parameter ill-conditioning*).
- **Chiến lược Chọn Trọng số Hồi quy Phi tuyến (*Nonlinear Regression Weighting Schemes*):**
  - **Đồng nhất ($w_i = 1$, *Uniform / OLS*):** Phù hợp khi sai số phép đo đồng nhất (*homoscedastic*) và nồng độ chỉ biến thiên trong khoảng hẹp ($< 1$ bậc độ lớn).
  - **Tỷ lệ nghịch nồng độ ($w_i = 1/Y_{obs}$, *Poisson Weighting*)** hoặc **Bình phương nghịch đảo ($w_i = 1/Y_{obs}^2$, *Constant CV% Weighting*):** Bắt buộc sử dụng khi nồng độ huyết tương giảm qua $2 - 3$ bậc độ lớn. Nếu dùng $w_i = 1$, thuật toán tối ưu sẽ chỉ cố khớp các điểm nồng độ đỉnh đầu tiên và bỏ qua hoàn toàn pha thải trừ cuối (*terminal phase*), dẫn đến sai lệch nghiêm trọng $\\lambda_z$ và $AUC_{0-\\infty}$.
- **Hướng dẫn của US FDA (1997) về Dữ liệu Tham chiếu xây dựng UIR:**
  - Hàm $\\text{UIR}(t)$ lý tưởng nhất được xác định từ **tiêm tĩnh mạch nhanh (*IV Bolus*)** hoặc **truyền tĩnh mạch (*IV Infusion*)**. Khi dược chất không có dạng tiêm tĩnh mạch trên người vì lý do an toàn/độ tan, FDA cho phép dùng **dung dịch uống (*Oral Solution*)** hoặc **dạng giải phóng ngay (*Immediate-Release — IR*)** hấp thu rất nhanh ($k_a \\gg \\lambda_z$) để ước lượng hàm đáp ứng đơn vị tương đối.
"""
        )

    with st.expander("4. Từ điển Thuật ngữ & Tài liệu Tham khảo Tự học (Glossary & References)", expanded=is_fullscreen):
        st.markdown(
            """
- **Phương pháp Tách phần dư (*Method of Residuals / Feathering / Stripping*):** Kỹ thuật đồ thị cổ điển bóc tách tuần tự từ pha chậm nhất (pha thải trừ cuối $\\lambda_n$) ngược về các pha phân bố nhanh hơn bằng cách lấy phần dư $R_1(t) = C_{obs}(t) - A_n e^{-\\lambda_n t}$ trên thang bán lôgarit. Hệ thống sử dụng thuật toán này làm bộ khởi tạo thông minh (*Smart Initial Guesses*) trước khi chạy tối ưu hóa Levenberg-Marquardt / Trust-Region.
- **Hiện tượng Đảo pha (*Flip-Flop Kinetics*):** Xảy ra ở đường uống khi hằng số tốc độ hấp thu nhỏ hơn hằng số tốc độ thải trừ ($k_a < k_{10}$); lúc này độ dốc pha cuối trên đồ thị bán lôgarit phản ánh tốc độ hấp thu ($k_a$) chứ không phải tốc độ thải trừ thực sự ($k_{10}$). Cần đối chiếu với đường tiêm tĩnh mạch để nhận diện.
- **📚 Tài liệu Tham khảo Tự học:**
  1. Gibaldi, M., & Perrier, D. (1982). *Pharmacokinetics* (2nd ed.). Marcel Dekker, New York.
  2. Gabrielsson, J., & Weiner, D. (2016). *Pharmacokinetic and Pharmacodynamic Data Analysis: Concepts and Applications* (5th ed.). Swedish Pharmaceutical Press.
  3. US FDA (1997). *Guidance for Industry: Extended Release Oral Dosage Forms: Development, Evaluation, and Application of In Vitro/In Vivo Correlations*.
"""
        )


# ==============================================================================
# PHÂN HỆ 2: DƯỢC ĐỘNG HỌC ĐƯỜNG UỐNG (NCA, MÔ HÌNH NGĂN) & GIẢI CHẬP (DECONVOLUTION)
# ==============================================================================
def _render_tab2_help(is_fullscreen: bool = False) -> None:
    with st.expander("1. Sơ đồ Minh họa & Nguyên lý Giải chập (Visual Diagrams)", expanded=True):
        st.markdown("**1. Sơ đồ Hệ thống Tuyến tính Bất biến theo Thời gian (*LTI System — Deconvolution*):**")
        st.markdown(get_lti_deconvolution_svg(), unsafe_allow_html=True)
        st.markdown("**2. Sơ đồ Hấp thu Đường uống vào Mô hình 2 Ngăn (*Oral 2-Compartment Model*):**")
        st.markdown(get_compartment_svg(n_comp=2, is_oral=True), unsafe_allow_html=True)
        st.caption(
            "Giải chập (*Deconvolution*) là phép toán ngược dùng để khôi phục **Tốc độ hấp thu thực tế vào tuần hoàn $R_{in}(t)$** "
            "và **Phân suất liều đã hấp thu $\\%F_{abs}(t)$** bằng cách loại bỏ ảnh hưởng của quá trình phân bố và thải trừ hệ thống $c_{\\delta}(t)$."
        )

    with st.expander("2. Phương trình Toán học & Giải thích Biến số (Equations & Nomenclature)", expanded=True):
        st.markdown("**1. Phân tích Không Ngăn (*Noncompartmental Analysis — NCA*, Quy tắc Hình thang *Linear-Up / Log-Down*):**")
        st.latex(r"\Delta AUC_{i} = \begin{cases} \frac{C_{i-1} + C_i}{2}(t_i - t_{i-1}) & \text{khi } C_i \ge C_{i-1} \text{ (Pha tăng — Linear-Up)} \\ \frac{C_{i-1} - C_i}{\ln(C_{i-1}/C_i)}(t_i - t_{i-1}) & \text{khi } C_i < C_{i-1} \text{ (Pha giảm — Log-Down)} \end{cases}")
        st.latex(r"AUC_{0-\infty} = AUC_{0-t} + \frac{C_{last}}{\lambda_z} \quad ; \quad MRT_{oral} = \frac{AUMC_{0-\infty}}{AUC_{0-\infty}} \quad ; \quad F = \frac{AUC_{0-\infty,oral} \cdot D_{IV}}{AUC_{0-\infty,IV} \cdot D_{oral}}")

        st.markdown("**2. Phương pháp Giải chập Wagner-Nelson (*1-Compartment Mass Balance*, 1963):**")
        st.latex(r"\frac{A_{abs}(t)}{V_c} = C(t) + k_{10}\int_{0}^{t} C(\tau)\,d\tau \implies \%F_{abs}(t) = \frac{C(t) + k_{10} AUC_{0-t}}{k_{10} AUC_{0-\infty}} \times 100\%")

        st.markdown("**3. Phương pháp Giải chập Loo-Riegelman (*2-Compartment Mass Balance*, 1968 — Công thức Chính xác Proost 1985):**")
        st.latex(r"\frac{A_{abs}(t)}{V_c} = C(t) + \frac{X_p(t)}{V_c} + k_{10}\int_{0}^{t} C(\tau)\,d\tau")
        st.latex(r"\left(\frac{X_p}{V_c}\right)_{t_i} = \left(\frac{X_p}{V_c}\right)_{t_{i-1}} e^{-k_{21}\Delta t} + \frac{k_{12}}{k_{21}} C_{i-1}\left(1 - e^{-k_{21}\Delta t}\right) + \frac{k_{12}}{k_{21}}\Delta C\left(1 - \frac{1 - e^{-k_{21}\Delta t}}{k_{21}\Delta t}\right)")

        st.markdown("**4. Giải chập Số học (*Numerical Deconvolution* — Phương trình Tích phân Volterra Loại 1 & Điều chuẩn Tikhonov):**")
        st.latex(r"C_{oral}(t) = \int_{0}^{t} R_{in}(\tau) \cdot c_{\delta}(t - \tau)\,d\tau \quad \Longleftrightarrow \quad \hat{\mathbf{r}} = \arg\min_{\mathbf{r} \ge 0} \left\{ \|\mathbf{C}_{obs} - \mathbf{U}\mathbf{r}\|_2^2 + \lambda \|\mathbf{D}\mathbf{r}\|_2^2 \right\}")

        st.markdown(
            """
| Thông số & Thuật ngữ (*Parameter*) | Đơn vị | Ý nghĩa & Cách Phân biệt Cốt lõi |
| :--- | :--- | :--- |
| $F$ — *Absolute Bioavailability* | Tỷ lệ ($0-1$) / $\%$ | **Sinh khả dụng tuyệt đối:** Tỷ lệ tổng lượng thuốc uống vào được tuần hoàn chung so với tiêm tĩnh mạch |
| $\\%F(t)$ — *Percent of Dose Absorbed* | $\%$ liều uống | **Phần trăm liều uống đã hấp thu tại thời điểm $t$:** $\\%F(t) = \\frac{A_{abs}(t)}{D_{oral}} \\times 100\\%$ (tiệm cận về $F \\times 100\\%$) |
| $\\%F_{abs}(t)$ — *Fraction of Absorbed Dose* | $\%$ ($0 - 100\\%$) | **Phân suất hấp thu chuẩn hóa:** $\\%F_{abs}(t) = \\frac{A_{abs}(t)}{A_{abs,\\infty}} \\times 100\\%$ (**luôn tiệm cận về $100\\%$**, dùng lập tương quan IVIVC) |
| $R_{in}(t)$ — *In Vivo Input Rate* | $\\text{mg/h}$ | Tốc độ thuốc đi vào tuần hoàn chung tại thời điểm $t$ ($R_{in}(t) = dA_{abs}(t)/dt$) |
| $X_p(t)/V_c$ — *Peripheral Conc. Equivalent* | $\\text{mg/L}$ | Lượng thuốc đang nằm trong ngăn ngoại vi quy đổi theo thể tích ngăn trung tâm $V_c$ |
| $\\lambda$ — *Tikhonov Regularization Parameter* | — | Hệ số điều chuẩn làm mượt đường cong tốc độ hấp thu $R_{in}(t)$, chống khuếch đại nhiễu đo lường |
"""
        )

    with st.expander("3. Tóm tắt Lý thuyết & Tiêu chuẩn Pháp quy (Theory & Regulatory Criteria)", expanded=is_fullscreen):
        st.markdown(
            """
- **So sánh Chuyên sâu 3 Phương pháp Giải chập (*Comparison of Deconvolution Methods*):**
  1. **Wagner-Nelson (1963):** Giả định cơ thể là **mô hình 1 ngăn**. Ưu điểm là không bắt buộc phải có dữ liệu tiêm tĩnh mạch (có thể lấy $k_{10} \\approx \\lambda_z$ từ pha thải trừ cuối của đường uống). Tuy nhiên, nếu dược chất thực sự phân bố theo **mô hình 2 ngăn**, việc bỏ qua lượng thuốc đi vào ngăn ngoại vi ($X_p/V_c$) sẽ làm **ước lượng quá cao (*overestimate*) tốc độ hấp thu ở giai đoạn đầu** và tạo ra phần đuôi giả tạo.
  2. **Loo-Riegelman (1968) / Proost (1985):** Bắt buộc phải có bộ hằng số vi mô ($k_{10}, k_{12}, k_{21}$) từ dữ liệu tĩnh mạch ở **Phân hệ 1**. Khắc phục triệt để sai số phân bố mô ngoại vi của Wagner-Nelson đối với thuốc 2 ngăn.
  3. **Giải chập Số học (*Numerical Deconvolution*):** Là **phương pháp chuẩn vàng (*Gold Standard*) được US FDA (1997) khuyến nghị** vì không bị ràng buộc bởi giả thiết 1 hay 2 ngăn, làm việc trực tiếp với hàm đáp ứng xung đơn vị $c_{\\delta}(t)$ bất kỳ.
- **Tại sao Giải chập Số học cần Điều chuẩn Tikhonov (*Tikhonov Regularization*)?**
  - Về mặt toán học, tích chập là phép làm trơn (*smoothing operator*), do đó phép giải chập ngược là một **bài toán ngược đặt không chỉnh (*ill-posed inverse problem*)**: một sai số định lượng sinh học rất nhỏ ($\\pm 2 - 5\\%$) trên $C_{oral}(t)$ sẽ bị khuếch đại thành dao động răng cưa cực lớn trên $R_{in}(t)$. Tham số điều chuẩn $\\lambda > 0$ phạt đạo hàm bậc hai ($\\|\\mathbf{D}\\mathbf{r}\\|_2^2$) kết hợp ràng buộc không âm ($R_{in}(t) \\ge 0$) giúp thu được hồ sơ tốc độ hấp thu trơn tru và khả dĩ về mặt sinh lý.
- **Sự khác biệt Sống còn giữa $\\%F(t)$ và $\\%F_{abs}(t)$ khi xây dựng IVIVC:**
  - Nếu một viên nén giải phóng kéo dài có sinh khả dụng tuyệt đối $F = 80\\%$ (do chuyển hóa bước một qua gan *first-pass metabolism*), thì ở thời điểm vô cùng ($t \\to \\infty$), $\\%F(t)$ dừng ở $80\\%$, trong khi độ hòa tan *in vitro* $\\%F_{diss}(t)$ đạt $100\\%$.
  - Do đó, khi xây dựng mô hình IVIVC Mức A ở **Phân hệ 4**, ta dùng **$\\%F_{abs}(t)$ (đã chuẩn hóa về $100\\%$ lượng hấp thu được)** để so sánh đồng thang đo với $\\%F_{diss}(t)$, sau đó nhân lại với hệ số sinh khả dụng $F$ khi chạy tích chập dự đoán nồng độ ở **Phân hệ 5, 6, 7**.
"""
        )

    with st.expander("4. Từ điển Thuật ngữ & Tài liệu Tham khảo Tự học (Glossary & References)", expanded=is_fullscreen):
        st.markdown(
            """
- **Thời gian Lưu Trung bình (*Mean Residence Time — MRT*):** Thời gian trung bình một phân tử thuốc lưu lại trong cơ thể kể từ lúc đưa vào đến khi bị thải trừ hoàn toàn ($MRT_{oral} = MRT_{IV} + MAT$).
- **Thời gian Hấp thu Trung bình (*Mean Absorption Time — MAT*):** Thời gian trung bình cần thiết để một phân tử thuốc di chuyển từ dạng bào chế trong đường tiêu hóa vào đến tuần hoàn chung ($MAT = MRT_{oral} - MRT_{IV}$).
- **Quy tắc Hình thang Tuyến tính lên / Lôgarit xuống (*Linear-Up / Log-Down Trapezoidal Rule — LULO*):** Phương pháp tính diện tích chuẩn quốc tế dùng công thức tuyến tính khi nồng độ tăng (pha hấp thu) và công thức hàm mũ khi nồng độ giảm (pha thải trừ theo động học bậc 1).
- **📚 Tài liệu Tham khảo Tự học:**
  1. Wagner, J. G., & Nelson, E. (1963). Per cent absorbed time plots derived from blood level and/or urinary excretion data. *Journal of Pharmaceutical Sciences*, 52(6), 610–611.
  2. Loo, J. C., & Riegelman, S. (1968). New method for calculating the intrinsic absorption rate of drugs. *Journal of Pharmaceutical Sciences*, 57(6), 918–928.
  3. Proost, J. H. (1985). Wagner's exact Loo-Riegelman equation: the need for a criterion to choose between the linear and logarithmic trapezoidal rule. *Journal of Pharmaceutical Sciences*, 74(7), 793–794.
  4. Verotta, D. (1996). Concepts, properties, and applications of linear systems to describe distribution, identify input, and control endogenous substances and drugs in biological systems. *Critical Reviews in Biomedical Engineering*, 24(2-3), 73–139.
"""
        )


# ==============================================================================
# PHÂN HỆ 3: ĐỘNG HỌC HÒA TAN IN VITRO, HỆ SỐ f1/f2 & 6 MÔ HÌNH ĐỘNG HỌC HÒA TAN
# ==============================================================================
def _render_tab3_help(is_fullscreen: bool = False) -> None:
    with st.expander("1. Sơ đồ Minh họa & Vai trò trong Chuỗi IVIVC (Visual Diagrams)", expanded=True):
        st.markdown(get_ivivc_pipeline_svg(), unsafe_allow_html=True)
        st.caption(
            "**Bước 1 trong chuỗi IVIVC:** Đặc trưng hóa động học giải phóng dược chất *In Vitro* (*Dissolution Kinetics*), "
            "kiểm định khả năng phân biệt (*Discriminative Power*) giữa các công thức qua hệ số $f_1, f_2$ và tính Thời gian Hòa tan Trung bình ($MDT_{vitro}$)."
        )

    with st.expander("2. Phương trình Toán học & Giải thích Biến số (Equations & Nomenclature)", expanded=True):
        st.markdown("**1. Hệ số Khác biệt (*Difference Factor*, $f_1$) và Hệ số Tương đồng (*Similarity Factor*, $f_2$ — Moore & Flanner 1996):**")
        st.latex(r"f_1 = \left( \frac{\sum_{t=1}^{n} |R_t - T_t|}{\sum_{t=1}^{n} R_t} \right) \times 100 \quad ; \quad f_2 = 50 \cdot \log_{10} \left\{ \left[ 1 + \frac{1}{n}\sum_{t=1}^{n} (R_t - T_t)^2 \right]^{-0.5} \times 100 \right\}")

        st.markdown("**2. Thời gian Hòa tan Trung bình (*Mean Dissolution Time — $MDT_{vitro}$*, Phương pháp Diện tích Phần bù $ABC$):**")
        st.latex(r"MDT_{vitro} = \frac{\int_{0}^{\infty} t \cdot dF_{diss}(t)}{\int_{0}^{\infty} dF_{diss}(t)} = \frac{\int_{0}^{t_{last}} \left[F_{\infty} - F_{diss}(t)\right] dt}{F_{\infty}} = \frac{ABC}{F_{\infty}}")

        st.markdown("**3. Sáu Mô hình Động học Hòa tan Chuẩn (*6 Mechanistic & Empirical Dissolution Models*):**")
        st.latex(r"\text{1. Weibull (Langenbucher 1972): } F_{diss}(t) = F_{max} \left[ 1 - \exp\left( -\frac{(t - T_{lag})^\beta}{\alpha} \right) \right]")
        st.latex(r"\text{2. Hill / Sigmoid } E_{max}\text{: } F_{diss}(t) = F_{max} \frac{(t - T_{lag})^\gamma}{t_{50}^\gamma + (t - T_{lag})^\gamma}")
        st.latex(r"\text{3. Wagner / Bậc 1 (First-Order): } F_{diss}(t) = F_{max} \left[ 1 - \exp\left( -k_d (t - T_{lag}) \right) \right]")
        st.latex(r"\text{4. Korsmeyer-Peppas (Power Law): } F_{diss}(t) = k_{KP} \cdot t^n \quad \left(\text{hợp lệ cơ chế khi } F_{diss}(t) \le 60\%\right)")
        st.latex(r"\text{5. Higuchi (Khuếch tán cốt trơ, 1961): } F_{diss}(t) = k_H \sqrt{t} \quad ; \quad \text{6. Makoid-Banakar: } F_{diss}(t) = k_{MB} t^n e^{-c t}")

        st.markdown(
            """
| Thông số & Thuật ngữ (*Parameter*) | Đơn vị | Ý nghĩa Vật lý & Cơ chế Giải phóng Dược chất |
| :--- | :--- | :--- |
| $R_t, T_t$ — *Reference & Test Dissolution* | $\%$ | Phần trăm hòa tan trung bình của công thức Đối chiếu ($R$) và Thử nghiệm ($T$) tại mốc $t$ |
| $MDT_{vitro}$ — *Mean Dissolution Time* | $\\text{h}$ | Thời gian trung bình một phân tử dược chất cần để giải phóng khỏi dạng bào chế *in vitro* |
| $ABC$ — *Area Between Curves* | $\\%\\cdot\\text{h}$ | Diện tích phần bù nằm giữa đường tiệm cận ngang $F_{\\infty}$ và đường cong hòa tan $F_{diss}(t)$ |
| $\\alpha, \\beta$ — *Weibull Scale & Shape Factors* | $\\text{h}^\\beta$, — | Tham số tỷ lệ thời gian ($\\alpha$) và tham số hình dạng đường cong giải phóng ($\\beta$) |
| $t_{50}, \\gamma$ — *Half-Dissolution Time & Hill Slope* | $\\text{h}$, — | Thời điểm đạt $50\\%$ của $F_{max}$ và hệ số độ dốc Sigmoid (hệ số hợp tác Hill) |
| $n$ — *Diffusional Release Exponent* | — | Số mũ khuếch tán Korsmeyer-Peppas, định danh cơ chế giải phóng thuốc khỏi khung polyme |
"""
        )

    with st.expander("3. Tóm tắt Lý thuyết & Tiêu chuẩn Pháp quy (Theory & Regulatory Criteria)", expanded=is_fullscreen):
        st.markdown(
            """
- **Tiêu chuẩn Pháp quy của US FDA & EMA về Hệ số $f_1 / f_2$:**
  - **Để chứng minh Tương đồng Hòa tan (*Dissolution Similarity*, ví dụ ở Phân hệ 7):** Cần **$f_2 \\in [50, 100]$** và **$f_1 \\in [0, 15]$**. Điều kiện hợp lệ: tối thiểu $12$ viên/công thức, tối thiểu $3$ thời điểm lấy mẫu ($t > 0$), chỉ lấy **tối đa $1$ thời điểm sau khi đạt $> 85\\%$ hòa tan**, và độ biến thiên giữa các viên phải đạt **$CV \\le 20\\%$ ở các mốc sớm ($\\le 15$ phút)** và **$CV \\le 10\\%$ ở các mốc sau**.
  - **Để xây dựng Mô hình IVIVC (Tại Phân hệ 3 & Phân hệ 4):** US FDA (1997) yêu cầu sử dụng tối thiểu $2$ (khuyến nghị **$\\ge 3$ công thức**: Chậm *Slow*, Trung bình *Medium*, Nhanh *Fast*) có tốc độ giải phóng **khác biệt có ý nghĩa**, nghĩa là giữa các cặp công thức phải có **$f_2 < 50$** (hoặc chênh lệch độ hòa tan trung bình $\\ge 10\\%$).
- **Ý nghĩa Cơ chế Bào chế của Tham số Hình dạng Weibull ($\\beta$) và Số mũ Korsmeyer-Peppas ($n$):**
  - **Tham số Weibull $\\beta$:**
    - $\\beta = 1$: Phương trình Weibull suy biến chính xác về **động học bậc 1 (*First-Order*)** với $k_d = 1/\\alpha$.
    - $\\beta < 1$: Đường cong dạng parabol có độ dốc ban đầu rất lớn, đặc trưng cho hiện tượng **giải phóng bùng phát bề mặt (*Burst Release*)** từ cốt thân nước.
    - $\\beta > 1$: Đường cong dạng **chữ S (*Sigmoid*)** có điểm uốn, phản ánh giai đoạn trương nở lớp gel polyme hoặc ăn mòn ban đầu trước khi giải phóng mạnh.
  - **Số mũ Khuếch tán Korsmeyer-Peppas ($n$) đối với Viên nén Hình trụ (*Cylindrical Matrix Tablet*):**
    - $n \\approx 0.45$: **Khuếch tán thuần túy tuân theo định luật Fick (*Fickian Diffusion — Case I*)**, tương đương mô hình Higuchi ($t^{0.5}$).
    - $0.45 < n < 0.89$: **Vận chuyển bất thường / Không tuân theo Fick (*Anomalous / Non-Fickian Transport*)**, kết hợp đồng thời giữa khuếch tán qua lớp gel và sự trương nở/ăn mòn khung polyme (rất phổ biến ở viên cốt HPMC).
    - $n \\approx 0.89$: **Vận chuyển Case-II (*Zero-Order Release*)**, tốc độ giải phóng hằng định theo bậc 0 do sự giãn mạch polyme quyết định.
    - $n > 0.89$: **Super Case-II Transport**, khung kiểm soát giải phóng bị rã hoặc trương nở gia tốc.
"""
        )

    with st.expander("4. Từ điển Thuật ngữ & Tài liệu Tham khảo Tự học (Glossary & References)", expanded=is_fullscreen):
        st.markdown(
            """
- **Điều kiện Điểm chìm (*Sink Condition*):** Điều kiện thử hòa tan trong đó thể tích môi trường lớn gấp ít nhất $3 - 10$ lần thể tích bão hòa của dược chất (nồng độ thuốc trong cốc luôn $< 15 - 30\\%$ độ tan bão hòa $C_s$), đảm bảo tốc độ hòa tan không bị chậm giả tạo do bão hòa dung dịch.
- **Khả năng Phân biệt Sinh học (*Biorelevant Discriminative Power*):** Khả năng của phương pháp thử hòa tan phát hiện được những thay đổi quan trọng về công thức/quy trình sản xuất có ảnh hưởng thực sự đến sinh khả dụng *in vivo*.
- **Nội suy Đơn điệu Từng khúc PCHIP (*Piecewise Cubic Hermite Interpolating Polynomial*):** Thuật toán nội suy bậc ba bảo toàn tuyệt đối tính đơn điệu không giảm của dữ liệu hòa tan thực nghiệm, không bao giờ gây vọt lố (*overshooting*) vượt $100\\%$ như nội suy Spline bậc ba thông thường.
- **📚 Tài liệu Tham khảo Tự học:**
  1. Moore, J. W., & Flanner, H. H. (1996). Mathematical comparison of dissolution profiles. *Pharmaceutical Technology*, 20(6), 64–74.
  2. Korsmeyer, R. W., Gurny, R., Doelker, E., Buri, P., & Peppas, N. A. (1983). Mechanisms of solute release from porous hydrophilic polymers. *International Journal of Pharmaceutics*, 15(1), 25–35.
  3. Costa, P., & Sousa Lobo, J. M. (2001). Modeling and comparison of dissolution profiles. *European Journal of Pharmaceutical Sciences*, 13(2), 123–133.
"""
        )


# ==============================================================================
# PHÂN HỆ 4: THIẾT LẬP TƯƠNG QUAN IN VITRO - IN VIVO (IVIVC MỨC A, B, C, D)
# ==============================================================================
def _render_tab4_help(is_fullscreen: bool = False) -> None:
    with st.expander("1. Sơ đồ Minh họa & Bản chất Quy đổi Thời gian (Visual Diagrams)", expanded=True):
        st.markdown(get_ivivc_pipeline_svg(), unsafe_allow_html=True)
        st.caption(
            "**Tương quan Điểm - Điểm Mức A (*Point-to-Point Level A Correlation*):** Kết nối toàn bộ quá trình giải phóng thuốc "
            "trong cốc thử hòa tan ($t_{vitro}, \\%F_{diss}$) với quá trình hấp thu trong ống tiêu hóa ($t_{vivo}, \\%F_{abs}$)."
        )

    with st.expander("2. Phương trình Toán học & Giải thích Biến số (Equations & Nomenclature)", expanded=True):
        st.markdown("**1. Đồ thị Levy (*Levy Plot* — Quy đổi Thang Thời gian *Time-Scaling & Time-Shifting*):**")
        st.latex(r"\text{Tuyến tính: } t_{vivo} = a + b \cdot t_{vitro} \quad \Big| \quad \text{Bậc 2: } t_{vivo} = a + b_1 t_{vitro} + b_2 t_{vitro}^2 \quad \Big| \quad \text{Lũy thừa: } t_{vivo} = a + b \cdot t_{vitro}^c")

        st.markdown("**2. Bảy Phương trình Tương quan Mức A (*7 Linear & Nonlinear Level A Equations* — $X = \\%F_{diss}, Y = \\%F_{abs}$):**")
        st.latex(r"\text{1. Tuyến tính (FDA Standard): } Y = \beta_0 + \beta_1 X \quad \Big| \quad \text{2. Đa thức Bậc 2/3: } Y = \beta_0 + \beta_1 X + \beta_2 X^2 (+ \beta_3 X^3)")
        st.latex(r"\text{3. Lũy thừa (Power — Dunne 1997): } Y = \alpha X^\beta + \gamma \quad \Big| \quad \text{4. Michaelis-Menten: } Y = \frac{V_{max} X}{K_m + X}")
        st.latex(r"\text{5. Tiệm cận Mũ (Exponential): } Y = Y_{max}\left(1 - e^{-k X}\right) + Y_0 \quad \Big| \quad \text{6. Sigmoid / Hill (Polli 1996): } Y = \frac{Y_{max} X^\gamma}{X_{50}^\gamma + X^\gamma}")

        st.markdown("**3. Phương trình Tương quan Mức B (*Level B*), Mức C (*Level C*) và Mức D (*Level D*):**")
        st.latex(r"\text{Level B: } MRT_{oral} \text{ hoặc } MAT_{vivo} = f\left(MDT_{vitro}\right) \quad ; \quad \text{Level C: } C_{max} \text{ hoặc } AUC = f\left(\%F_{diss}(t_k)\right)")
        st.latex(r"\text{Level D (Spearman Rank): } \rho_s = 1 - \frac{6 \sum d_i^2}{M(M^2 - 1)} \quad ; \quad \text{Kendall } \tau_k = \frac{N_c - N_d}{\frac{1}{2}M(M-1)}")

        st.markdown(
            """
| Thông số & Thuật ngữ (*Parameter*) | Đơn vị | Ý nghĩa Sinh dược học & Pháp quy |
| :--- | :--- | :--- |
| $t_{vitro}(p\\%)$ — *In Vitro Time for $p\\%$ Dissolved* | $\\text{h}$ | Thời gian cần thiết để thuốc hòa tan được $p\\%$ ($10\\% \\to 90\\%$) trong cốc thử *in vitro* |
| $t_{vivo}(p\\%)$ — *In Vivo Time for $p\\%$ Absorbed* | $\\text{h}$ | Thời gian cần thiết để cơ thể hấp thu được cùng mức $p\\%$ trong đường tiêu hóa |
| $a$ — *Time-Shift / Lag Parameter* | $\\text{h}$ | Độ lệch thời gian gốc (phản ánh thời gian tháo rỗng dạ dày *Gastric Emptying* hoặc pha trễ *in vivo*) |
| $b$ — *Time-Scaling Factor* | — | Tỷ số tốc độ hòa tan *in vitro* so với *in vivo* ($b > 1$: *in vivo* chậm hơn; $b = 1$: đồng tốc 1:1) |
| $\\beta_1$ — *Level A Slope* | — | Độ dốc tương quan Mức A (lý tưởng $\\beta_1 \\approx 1.0$ và hệ số chặn $\\beta_0 \\approx 0\\%$ sau hiệu chỉnh Levy) |
"""
        )

    with st.expander("3. Tóm tắt Lý thuyết & Tiêu chuẩn Pháp quy (Theory & Regulatory Criteria)", expanded=is_fullscreen):
        st.markdown(
            """
- **Phân loại và Giá trị Pháp quy của 4 Mức Tương quan IVIVC theo US FDA (1997):**
  1. **Mức A (*Level A Correlation*):** Tương quan điểm - điểm (*point-to-point*) giữa toàn bộ đường cong hòa tan *in vitro* và đường cong hấp thu *in vivo*. **Đây là mức tương quan cao nhất và duy nhất cho phép dự đoán trực tiếp toàn bộ đường cong nồng độ máu $C_{plasma}(t)$** qua phép tích chập, dùng để xin miễn thử tương đương sinh học (*Biowaiver*) khi thay đổi quy mô sản xuất/thành phần tá dược (**SUPAC-MR**) và thiết lập giới hạn tiêu chuẩn hòa tan.
  2. **Mức B (*Level B Correlation*):** So sánh thời gian thống kê trung bình ($MDT_{vitro}$ với $MRT_{oral}$ hoặc $MAT_{vivo}$). **Hạn chế pháp quy:** Vì nhiều đường cong nồng độ máu có hình dạng rất khác nhau (nguy cơ quá liều $C_{max}$ hoặc thiếu liều) vẫn có thể có cùng một giá trị trung bình $MRT$, FDA **không cho phép dùng Mức B** để xin Biowaiver hay mở rộng tiêu chuẩn hòa tan.
  3. **Mức C (*Single & Multiple Level C*):**
     - *Mức C Đơn điểm (*Single Level C*):* Liên hệ $\%F_{diss}$ tại $1$ mốc thời gian với $1$ thông số PK ($C_{max}$ hoặc $AUC$). Chỉ có giá trị định hướng phát triển công thức ban đầu.
     - *Mức C Đa điểm (*Multiple Level C*):* Liên hệ $\%F_{diss}$ tại **ít nhất $3$ thời điểm** (đại diện giai đoạn đầu $\\approx 25\\%$, giữa $\\approx 50\\%$ và cuối $\\ge 80\\%$) với **cả $C_{max}$ và $AUC$**. Nếu đạt tiêu chuẩn dự đoán ở mọi thời điểm, Multiple Level C có thể được FDA chấp nhận để thiết lập tiêu chuẩn hòa tan.
  4. **Mức D (*Level D — Rank-Order Correlation*):** Tương quan thứ bậc bán định lượng, không dùng cho mục đích đăng ký thuốc.
- **Quy tắc Bất biến Co giãn Thời gian của FDA (*Time-Scaling Invariance Rule*):**
  - Khi sử dụng Đồ thị Levy để đồng bộ hóa thang thời gian $t_{vitro}$ và $t_{vivo}$, **hệ số tịnh tiến $a$ và hệ số co giãn $b$ bắt buộc phải không đổi (dùng chung một hàm quy đổi duy nhất) cho tất cả các công thức** (Chậm, Trung bình, Nhanh) tham gia xây dựng mô hình. Nếu mỗi công thức phải dùng một hệ số $b$ riêng biệt mới khớp được, mô hình IVIVC đó bị coi là không hợp lệ (*Invalid IVIVC*).
- **Khi nào Xuất hiện Tương quan Level A Phi tuyến (*Nonlinear Level A IVIVC*)?**
  - Theo **Polli et al. (1996)** và **Dunne et al. (1997)**, khi dược chất có **cửa sổ hấp thu hẹp (*Narrow Absorption Window*)** ở ruột non trên, hoặc khi thuốc giải phóng ở phần xa của đại tràng (*Colon*) bị giảm tính thấm màng ($P_{eff}$) hoặc thiếu dịch tiêu hóa, tốc độ hấp thu *in vivo* ở giai đoạn muộn sẽ chậm dần so với hòa tan *in vitro*, tạo ra đường cong tương quan dạng **Tiệm cận Mũ, Michaelis-Menten hoặc Sigmoid/Hill**.
"""
        )

    with st.expander("4. Từ điển Thuật ngữ & Tài liệu Tham khảo Tự học (Glossary & References)", expanded=is_fullscreen):
        st.markdown(
            """
- **Hệ số Phân loại Sinh dược học (*Biopharmaceutics Classification System — BCS*, Amidon 1995):**
  - *BCS Nhóm I (Độ tan cao, Tính thấm cao):* Dạng giải phóng kéo dài (ER) dễ thiết lập IVIVC Mức A nhất vì quá trình giải phóng dược chất khỏi viên là bước giới hạn tốc độ duy nhất (*Rate-Limiting Step*).
  - *BCS Nhóm II (Độ tan thấp, Tính thấm cao):* Dễ đạt IVIVC Mức A nếu môi trường thử hòa tan mô phỏng đúng dịch sinh lý đường tiêu hóa (*Biorelevant Media* như FaSSIF/FeSSIF).
- **SUPAC-MR (*Scale-Up and Postapproval Changes: Modified Release*):** Hướng dẫn của FDA cho phép dùng mô hình IVIVC đã thẩm định để phê duyệt thay đổi địa điểm sản xuất, thiết bị hoặc tỷ lệ tá dược kiểm soát giải phóng mà không cần làm lại thử nghiệm BE trên người.
- **📚 Tài liệu Tham khảo Tự học:**
  1. Levy, G. (1964). Relationship between dissolution rate and absorption rate of different dosage forms. *Journal of Pharmaceutical Sciences*, 53(12), 1446–1450.
  2. Polli, J. E., Crison, J. R., & Amidon, G. L. (1996). Novel approach to the analysis of in vitro–in vivo relationships. *Journal of Pharmaceutical Sciences*, 85(7), 753–760.
  3. Dunne, A., O'Hara, T., & Devane, J. (1997). Level A in vivo–in vitro correlation: nonlinear models and statistical methodology. *Journal of Pharmaceutical Sciences*, 86(11), 1245–1249.
"""
        )


# ==============================================================================
# PHÂN HỆ 5: THẨM ĐỊNH NỘI & NGOẠI MÔ HÌNH IVIVC QUA TÍCH CHẬP (CONVOLUTION)
# ==============================================================================
def _render_tab5_help(is_fullscreen: bool = False) -> None:
    with st.expander("1. Sơ đồ Minh họa & Chuỗi Tích chập Xuôi (Visual Diagrams)", expanded=True):
        st.markdown(get_ivivc_pipeline_svg(), unsafe_allow_html=True)
        st.caption(
            "**Chuỗi Tích chập Dự đoán (*Forward Convolution Pipeline*):** Từ đường cong hòa tan *In Vitro* $\\to$ Quy đổi thời gian Levy "
            "$\\to$ Dự đoán $\\%F_{abs,pred}(t)$ qua phương trình Level A $\\to$ Lấy đạo hàm tìm tốc độ hấp thu $R_{in,pred}(t)$ "
            "$\\to$ Tích chập với $c_{\\delta}(t)$ để tái tạo đường cong nồng độ máu $C_{pred}(t)$."
        )

    with st.expander("2. Phương trình Toán học & Giải thích Biến số (Equations & Nomenclature)", expanded=True):
        st.markdown("**1. Chuỗi Toán học Tích chập Dự đoán Nồng độ Huyết tương (*Forward Convolution Equations*):**")
        st.latex(r"t_{vitro} = g_{Levy}^{-1}(t_{vivo}) \quad \Longrightarrow \quad \%F_{abs,pred}(t_{vivo}) = f_{Level\_A}\Big(\%F_{diss}\big(t_{vitro}\big)\Big)")
        st.latex(r"A_{abs,pred}(t) = D_{oral} \cdot F \cdot \frac{\%F_{abs,pred}(t)}{100} \quad \Longrightarrow \quad R_{in,pred}(t) = \frac{d A_{abs,pred}(t)}{dt}")
        st.latex(r"C_{pred}(t) = \left(R_{in,pred} * c_{\delta}\right)(t) = \int_{0}^{t} R_{in,pred}(\tau) \cdot c_{\delta}(t - \tau)\,d\tau")

        st.markdown("**2. Sai số Dự đoán Tuyệt đối (%PE), Sai số Trung bình (Mean %PE / Overall Mean %PE) & Độ chệch (Bias / Signed %PE):**")
        st.latex(r"\%PE_{\theta} = \frac{|\theta_{obs} - \theta_{pred}|}{\theta_{obs}} \times 100\% \quad ; \quad \text{Mean } \%PE_{\theta} = \frac{1}{K}\sum_{k=1}^{K} \%PE_{\theta,k} \quad (\theta \in \{C_{max}, AUC_{0-t}\})")
        st.latex(r"\text{Overall Mean } \%PE = \frac{\text{Mean } \%PE_{Cmax} + \text{Mean } \%PE_{AUC}}{2} \le 10.0\% \quad (\text{FDA 1997})")
        st.latex(r"\text{Signed } \%PE_{\theta} = \frac{\theta_{pred} - \theta_{obs}}{\theta_{obs}} \times 100\% \quad \Longrightarrow \quad \text{Bias (\%MPE)} = \frac{1}{K}\sum_{k=1}^{K} \text{Signed } \%PE_{\theta,k}")

        st.markdown(
            """
| Thông số & Thuật ngữ (*Parameter*) | Đơn vị | Ý nghĩa Toán học & Pháp quy |
| :--- | :--- | :--- |
| $A_{abs,pred}(t)$ — *Predicted Cumulative Absorbed* | $\\text{mg}$ | Tổng lượng dược chất dự đoán đã đi vào tuần hoàn chung tính đến thời điểm $t$ |
| $R_{in,pred}(t)$ — *Predicted In Vivo Input Rate* | $\\text{mg/h}$ | Tốc độ hấp thu dự đoán tại thời điểm $t$ (đạo hàm bậc nhất theo thời gian của $A_{abs,pred}$) |
| $C_{pred}(t)$ — *Convolved Predicted Plasma Profile* | $\\text{mg/L}$ | Đường cong nồng độ huyết tương dự đoán hoàn toàn từ dữ liệu hòa tan *in vitro* |
| $\\theta_{obs}, \\theta_{pred}$ — *Observed & Predicted PK Metrics* | $\\text{mg/L}$ hoặc $\\text{mg}\\cdot\\text{h/L}$ | Giá trị $C_{max}$ và $AUC_{0-t}$ tính từ dữ liệu thực nghiệm ($obs$) và từ đường cong dự đoán ($pred$) |
| $\\%PE_{\\theta}$ — *Absolute Percent Prediction Error* | $\%$ | Sai số phần trăm tuyệt đối giữa thông số dự đoán và thực nghiệm trên từng công thức đơn lẻ |
| $\\text{Overall Mean } \\%PE$ — *Overall Average %PE* | $\%$ | Sai số dự đoán tuyệt đối trung bình chung qua cả 2 thông số $C_{max}$ và $AUC_{0-t}$ (tiêu chuẩn FDA $\\le 10.0\\%$) |
| $\\text{Bias / Signed } \\%PE$ — *Mean Prediction Error (%MPE)* | $\%$ | Sai số dự đoán có dấu: giá trị dương ($>0$) chỉ xu hướng dự đoán thừa, giá trị âm ($<0$) chỉ xu hướng dự đoán thiếu |
"""
        )

    with st.expander("3. Tóm tắt Lý thuyết & Tiêu chuẩn Pháp quy (Theory & Regulatory Criteria)", expanded=is_fullscreen):
        st.markdown(
            """
- **Tại sao Phải Thẩm định bằng $C_{max}$ và $AUC$ Dự đoán qua Tích chập chứ không chỉ dựa vào $R^2$?**
  - Một phương trình hồi quy Level A có hệ số xác định $R^2 > 0.98$ trên đồ thị $\\%F_{abs}$ vs. $\\%F_{diss}$ **chưa chắc đã dự đoán chính xác nồng độ đỉnh $C_{max}$**, bởi vì $C_{max}$ phụ thuộc rất nhạy vào đạo hàm tốc độ hấp thu tức thời $R_{in}(t) = dA_{abs}/dt$. Do đó, US FDA (1997) bắt buộc phải chạy tích chập để khôi phục đường cong $C_{pred}(t)$ và kiểm định sai số $\\%PE$ trên $C_{max}$ và $AUC$.
- **Tiêu chuẩn Chấp nhận Thẩm định Nội (*Internal Predictability Criteria* — US FDA 1997):**
  - Đánh giá khả năng mô hình dự đoán lại chính các công thức (Chậm, Trung bình, Nhanh) đã dùng để xây dựng IVIVC.
  - Mô hình **ĐẠT (*PASS*)** khi thỏa mãn đồng thời **cả 2 điều kiện** cho **cả $C_{max}$ và $AUC$**:
    1. **Sai số dự đoán trung bình qua các công thức:** $\\text{Mean }\\%PE \\le 10.0\\%$
    2. **Sai số dự đoán của từng công thức đơn lẻ:** Không có bất kỳ công thức nào có $\\%PE > 15.0\\%$
- **Tiêu chuẩn Chấp nhận Thẩm định Ngoại (*External Predictability Criteria* — US FDA 1997):**
  - Đánh giá trên **một hoặc nhiều lô/công thức độc lập (*External Test Batch*)** có tốc độ giải phóng trung gian hoặc sản xuất ở quy mô lớn hơn, **hoàn toàn không tham gia vào quá trình khớp IVIVC ở Phân hệ 4**:
    - **$\\%PE \\le 10.0\\%$** cho cả $C_{max}$ và $AUC$: **ĐẠT (*PASS*)** — Xác lập hoàn toàn khả năng dự đoán ngoại của mô hình.
    - **$10.0\\% < \\%PE \\le 20.0\\%$**: **CHƯA KẾT LUẬN ĐƯỢC (*INCONCLUSIVE*)** — Cần thẩm định bổ sung trên các lô dữ liệu độc lập khác.
    - **$\\%PE > 20.0\\%$**: **KHÔNG ĐẠT (*FAIL*)** — Mô hình không có khả năng tổng quát hóa, không được dùng cho mục đích Biowaiver.
- **Khi nào Bắt buộc phải Thực hiện Thẩm định Ngoại (*When is External Validation Mandatory*)?**
  - Theo hướng dẫn của US FDA (1997), Thẩm định ngoại là **bắt buộc** trong 3 trường hợp:
    1. Thuốc thuộc nhóm có **khoảng trị liệu hẹp (*Narrow Therapeutic Index — NTI*)**;
    2. Kết quả **Thẩm định nội không đạt** đầy đủ tiêu chuẩn ($\\text{Mean }\\%PE > 10\\%$ hoặc có công thức đơn lẻ nằm trong vùng $10 - 15\\%$ cần củng cố bằng chứng);
    3. Chỉ sử dụng **2 công thức** (thay vì $\\ge 3$ công thức) khi xây dựng mô hình IVIVC ban đầu.
"""
        )

    with st.expander("4. Từ điển Thuật ngữ & Tài liệu Tham khảo Tự học (Glossary & References)", expanded=is_fullscreen):
        st.markdown(
            """
- **Tích chập Toán học (*Mathematical Convolution*, ký hiệu $*$):** Phép toán tích phân chồng chất đáp ứng xung đơn vị $c_{\\delta}(t - \\tau)$ theo hàm trọng số là tốc độ đầu vào $R_{in}(\\tau)$ tại mọi thời điểm quá khứ $\\tau \\in [0, t]$.
- **Khả năng Dự đoán (*Predictability* vs. *Goodness-of-Fit*):** *Goodness-of-Fit* ($R^2, AIC$) chỉ đo mức độ khớp trên dữ liệu trung gian ($\\%F_{abs}$), trong khi *Predictability* ($\\%PE$) đo độ chính xác dự đoán các thông số lâm sàng quyết định tương đương sinh học ($C_{max}, AUC$).
- **📚 Tài liệu Tham khảo Tự học:**
  1. US FDA (1997). *Guidance for Industry: Extended Release Oral Dosage Forms: Development, Evaluation, and Application of In Vitro/In Vivo Correlations* (Section V: Evaluation of Predictability).
  2. EMA (2014). *Guideline on quality of oral modified release products* (EMA/CHMP/QWP/428693/2013).
"""
        )


# ==============================================================================
# PHÂN HỆ 6: DỰ ĐOÁN ĐƠN LIỀU, ĐA LIỀU (SUPERPOSITION) & BIÊN TIÊU CHUẨN HÒA TAN
# ==============================================================================
def _render_tab6_help(is_fullscreen: bool = False) -> None:
    with st.expander("1. Sơ đồ Minh họa & Ứng dụng Phát triển Bào chế (Visual Diagrams)", expanded=True):
        st.markdown(get_ivivc_pipeline_svg(), unsafe_allow_html=True)
        st.caption(
            "**Ứng dụng Mô hình IVIVC Level A trong Nghiên cứu & Phát triển (*R&D & Quality by Design — QbD*):** "
            "Dự đoán nồng độ đơn liều cho công thức mới, mô phỏng trạng thái cân bằng đa liều (*Steady-State*) "
            "và thiết lập Không gian An toàn Sinh học (*Biopharmaceutics Safe Space / Dissolution Specifications*)."
        )

    with st.expander("2. Phương trình Toán học & Giải thích Biến số (Equations & Nomenclature)", expanded=True):
        st.markdown("**1. Nguyên lý Chồng chất Tuyến tính cho Chế độ Đa liều (*Principle of Superposition*):**")
        st.latex(r"C_{multi}(t) = \frac{D_{load}}{D_{single}} C_{1}(t) + \sum_{k=1}^{N_{doses}-1} \frac{D_{maint}}{D_{single}} C_{1}(t - k\tau) \cdot \mathbb{I}(t \ge k\tau)")

        st.markdown("**2. Các Thông số Dược động học ở Trạng thái Cân bằng (*Steady-State PK Parameters*):**")
        st.latex(r"C_{avg,ss} = \frac{AUC_{0-\tau,ss}}{\tau} \quad ; \quad \%\text{Fluctuation (Dao động đỉnh - đáy)} = \frac{C_{max,ss} - C_{min,ss}}{C_{avg,ss}} \times 100\%")
        st.latex(r"\text{Swing} = \frac{C_{max,ss} - C_{min,ss}}{C_{min,ss}} \times 100\% \quad ; \quad R_{ac}\text{ (Hệ số tích lũy)} = \frac{AUC_{0-\tau,ss}}{AUC_{0-\tau,\text{liều 1}}}")

        st.markdown("**3. Đánh giá Biên Tiêu chuẩn Kiểm nghiệm Hòa tan (*Dissolution Specification Limits — FDA $\\le 20\\%$ Rule*):**")
        st.latex(r"\Delta C_{max}\% = \frac{\left|C_{max,Upper} - C_{max,Lower}\right|}{C_{max,Target}} \times 100\% \le 20\% \quad ; \quad \Delta AUC\% = \frac{\left|AUC_{Upper} - AUC_{Lower}\right|}{AUC_{Target}} \times 100\% \le 20\%")

        st.markdown(
            """
| Thông số & Thuật ngữ (*Parameter*) | Đơn vị | Ý nghĩa Lâm sàng & Kiểm soát Chất lượng |
| :--- | :--- | :--- |
| $\\tau$ — *Dosing Interval* | $\\text{h}$ | Khoảng cách giữa hai lần dùng thuốc liên tiếp (ví dụ $\\tau = 12\\text{ h}$ cho chế độ uống $2$ lần/ngày — BID) |
| $D_{load}, D_{maint}$ — *Loading & Maintenance Dose* | $\\text{mg}$ | Liều tấn công ban đầu (giúp đạt nhanh nồng độ điều trị) và liều duy trì định kỳ |
| $C_{max,ss}, C_{min,ss}$ — *Steady-State Peak & Trough* | $\\text{mg/L}$ | Nồng độ đỉnh và nồng độ đáy ngay trước liều kế tiếp ở trạng thái cân bằng |
| $C_{avg,ss}$ — *Average Steady-State Conc.* | $\\text{mg/L}$ | Nồng độ huyết tương trung bình trong một khoảng cách liều $\\tau$ ở trạng thái cân bằng |
| $\\%\\text{Fluctuation}$ — *Peak-to-Trough Fluctuation (PTF)* | $\%$ | Độ dao động nồng độ đỉnh – đáy (dạng bào chế giải phóng kéo dài tốt sẽ có $\\%\\text{Fluctuation}$ thấp) |
| $R_{ac}$ — *Accumulation Ratio / Index* | — | Mức độ tích lũy thuốc trong máu khi dùng lặp lại so với liều đầu tiên ($R_{ac} \\ge 1$) |
| $MEC, MTC$ — *Min. Effective / Toxic Conc.* | $\\text{mg/L}$ | Nồng độ tối thiểu có hiệu quả điều trị và nồng độ tối thiểu bắt đầu gây độc tính |
"""
        )

    with st.expander("3. Tóm tắt Lý thuyết & Tiêu chuẩn Pháp quy (Theory & Regulatory Criteria)", expanded=is_fullscreen):
        st.markdown(
            """
- **Cơ sở Lý thuyết của Nguyên lý Chồng chất (*Principle of Superposition*):**
  - Khi dược chất có dược động học tuyến tính (độ thanh thải $CL$ và thể tích phân bố $V_d$ không phụ thuộc nồng độ và thời gian), nồng độ huyết tương sau khi dùng nhiều liều liên tiếp bằng tổng đại số nồng độ còn dư của các liều trước cộng với liều mới dùng.
  - Trạng thái cân bằng (*Steady State*) thường đạt được sau khoảng **$3.3 \\to 5$ lần thời gian bán thải hiệu dụng ($t_{1/2,\\text{eff}}$)**, khi lượng thuốc hấp thu vào trong một khoảng cách liều $\\tau$ bằng đúng lượng thuốc bị thải trừ khỏi cơ thể trong khoảng thời gian đó.
- **Tối ưu hóa Cửa sổ Trị liệu (*Therapeutic Window Optimization*):**
  - Mục tiêu cốt lõi của dạng bào chế giải phóng biến đổi (*Modified-Release — MR*) là duy trì đường cong $C_{multi}(t)$ nằm gọn trong **Cửa sổ trị liệu $[MEC, MTC]$**: tránh hiện tượng vọt đỉnh (*Dose Dumping* hoặc $C_{max,ss} > MTC$ gây tác dụng phụ) và tránh tụt đáy ($C_{min,ss} < MEC$ làm mất tác dụng điều trị cuối liều).
- **Quy định của US FDA (1997) về Thiết lập Giới hạn Tiêu chuẩn Hòa tan Xuất xưởng (*Dissolution Specifications*):**
  - Nếu **không có IVIVC**, nhà sản xuất bị buộc phải đặt khoảng chấp nhận hòa tan rất hẹp (thường $\\pm 10\\%$ quanh đường cong trung bình của lô thử lâm sàng).
  - Nếu **đã có mô hình IVIVC Mức A đạt thẩm định**, nhà sản xuất được phép dùng phép tích chập để dự đoán đường cong nồng độ máu của **Biên trên (*Upper Specification Limit — lô giải phóng nhanh nhất cho phép*)** và **Biên dưới (*Lower Specification Limit — lô giải phóng chậm nhất cho phép*)**. Miễn là chênh lệch $C_{max}$ và $AUC$ dự đoán giữa hai biên **$\\le 20\\%$**, toàn bộ các lô thuốc nằm trong dải hòa tan đó đều được bảo chứng tương đương sinh học (*Biorelevant Safe Space*).
"""
        )

    with st.expander("4. Từ điển Thuật ngữ & Tài liệu Tham khảo Tự học (Glossary & References)", expanded=is_fullscreen):
        st.markdown(
            """
- **Chất lượng dựa trên Thiết kế (*Quality by Design — QbD*, ICH Q8):** Phương pháp phát triển dược phẩm hiện đại thiết lập mối liên hệ định lượng giữa Thông số chất lượng tới hạn của nguyên liệu/quy trình (*CMA/CPP*), Hồ sơ hòa tan đích và Hiệu quả lâm sàng *in vivo*.
- **Không gian An toàn Sinh dược học (*Biopharmaceutics Safe Space*):** Vùng giới hạn của các đường cong hòa tan *in vitro* mà mọi lô thuốc nằm trong vùng này đều được chứng minh cho đáp ứng tương đương sinh học trên người.
- **Hiện tượng Giải phóng Ồ ạt (*Dose Dumping*):** Sự phá vỡ cấu trúc kiểm soát giải phóng (ví dụ do rượu hoặc pH dịch vị), làm toàn bộ liều thuốc giải phóng quá nhanh gây độc tính cấp ($C_{max} \\gg MTC$).
- **📚 Tài liệu Tham khảo Tự học:**
  1. Shargel, L., & Yu, A. B. C. (2015). *Applied Biopharmaceutics & Pharmacokinetics* (7th ed.). McGraw-Hill Education (Chapter: Multiple-Dosage Regimens).
  2. Suarez-Sharp, S., et al. (2020). Applications of Clinically Relevant Dissolution Testing: Workshop Summary Report. *The AAPS Journal*, 22(4), 74.
"""
        )


# ==============================================================================
# PHÂN HỆ 7: MÔ PHỎNG THỬ NGHIỆM TƯƠNG ĐƯƠNG SINH HỌC ẢO (VIRTUAL BIOEQUIVALENCE - VBE)
# ==============================================================================
def _render_tab7_help(is_fullscreen: bool = False) -> None:
    with st.expander("1. Sơ đồ Minh họa & Kiến trúc 7 Bước VBE (Visual Diagrams)", expanded=True):
        st.markdown(get_ivivc_pipeline_svg(), unsafe_allow_html=True)
        st.markdown(
            """
**Kiến trúc Quy trình 7 Bước Thử nghiệm Tương đương Sinh học Ảo (*7-Step Virtual Bioequivalence Workflow*):**
1. **Bước 1 (*Dissolution Data Integrity*):** Kiểm tra tính hợp lệ của dữ liệu hòa tan thực nghiệm (`Mean %`, `CV %`, `n`) của **Thuốc Đối chiếu (*Reference — R*)** và **Thuốc Thử nghiệm (*Test — T*)**.
2. **Bước 2 (*Regulatory $f_1/f_2$ & Bootstrap $f_2$*):** Đánh giá tương đồng hòa tan *in vitro* theo khung pháp quy **US FDA** hoặc **EMA** (tự động kích hoạt *Bootstrap $f_2$* khi $CV$ vượt ngưỡng $20\\%/10\\%$).
3. **Bước 3 (*6-Model Kinetic Fitting*):** Khớp độc lập đường cong hòa tan của R và T với $6$ phương trình động học có ràng buộc vật lý, lựa chọn mô hình tối ưu theo $AIC_c$.
4. **Bước 4 (*Clinical Trial Design & Variance Segregation*):** Thiết kế sơ đồ phân bổ ngẫu nhiên (*2x2 Crossover, Parallel, 3-Way Partial Replicate, 4-Way Full Replicate*) và tách biệt $3$ nguồn biến thiên (*In Vitro Tablet-to-Tablet CV*, *Inter-Subject BSV*, *Intra-Subject WSV*).
5. **Bước 5 (*Individual Convolution Engine*):** Sinh quỹ đạo hòa tan từng viên thuốc cá thể $\\to$ Chiếu qua mô hình **Level A IVIVC** đã khóa ở Phân hệ 4 $\\to$ Tích chập với hàm đáp ứng xung cá thể $c_{\\delta,i,p}(t)$ $\\to$ Cộng nhiễu định lượng sinh học và lọc ngưỡng $LLOQ$.
6. **Bước 6 (*Subject-Level NCA*):** Phân tích không ngăn (*Linear-Up / Log-Down*) độc lập cho từng hồ sơ `Trial × Subject × Period × Treatment` để trích xuất $C_{max}, T_{max}, AUC_{0-t}, AUC_{0-\\infty}, \\lambda_z$.
7. **Bước 7 (*Regulatory BE Statistics & Monte Carlo $P(\\text{BE})$*):** Thực hiện kiểm định **TOST 90% CI** trên thang lôgarit tự nhiên, đánh giá **Average BE / NTI / EMA ABEL / US FDA RSABE** và ước lượng xác suất thành công $P(\\text{BE})$.
"""
        )

    with st.expander("2. Phương trình Toán học & Giải thích Biến số (Equations & Nomenclature)", expanded=True):
        st.markdown("**1. Phân tách Phương sai Lôgarit Tự nhiên & Cá thể hóa Thông số PK (*Lognormal Variance Segregation*):**")
        st.latex(r"\sigma_{BSV}^2 = \ln\left(1 + \left(\frac{CV_{inter}\%}{100}\right)^2\right) \quad ; \quad \sigma_{WSV,tot}^2 = \ln\left(1 + \left(\frac{CV_{intra}\%}{100}\right)^2\right)")
        st.latex(r"\sigma_{WSV,sys}^2 = \max\left(\sigma_{WSV,tot}^2 - \sigma_{diss}^2,\; 0.0001\right) \quad \Longrightarrow \quad \theta_{i,p} = \theta_{pop} \cdot \exp\left(\eta_i + \kappa_{i,p}\right)")
        st.caption("Trong đó $\\eta_i \\sim \\mathcal{N}(0, \\sigma_{BSV}^2)$ cố định theo người tình nguyện $i$, còn $\\kappa_{i,p} \\sim \\mathcal{N}(0, \\sigma_{WSV,sys}^2)$ thay đổi theo từng giai đoạn $p$.")

        st.markdown("**2. Hai Kiểm định Một Phía (*Two One-Sided Tests — TOST*, Schuirmann 1987) trên Thang Lôgarit ($Y = \\ln(\\theta)$):**")
        st.latex(r"H_0: \mu_T - \mu_R \le \ln(0.80) \;\text{ hoặc }\; \mu_T - \mu_R \ge \ln(1.25) \quad \text{vs.} \quad H_1: \ln(0.80) < \mu_T - \mu_R < \ln(1.25)")
        st.latex(r"\text{GMR (\%)} = 100 \times \exp\left(\hat{\Delta}_{T-R}\right) \quad ; \quad 90\%\text{ CI (\%)} = 100 \times \exp\left(\hat{\Delta}_{T-R} \pm t_{0.05, df} \cdot SE_{\Delta}\right)")

        st.markdown("**3. Mở rộng Giới hạn cho Thuốc Biến thiên Cao (*Highly Variable Drugs — HVD*, $CV_{WR} > 30\\%$ trên Thiết kế Lặp lại):**")
        st.latex(r"CV_{WR}(\%) = 100 \times \sqrt{\exp(s_{WR}^2) - 1} \quad ; \quad \text{EMA (ABEL): } [L, U] = 100 \times \exp\left(\mp 0.760 \cdot s_{WR}\right) \in [69.84\%, 143.19\%]")
        st.latex(r"\text{US FDA (RSABE): } \left(\bar{Y}_T - \bar{Y}_R\right)^2 - \theta_s \cdot s_{WR}^2 \le 0 \quad \text{với } \theta_s = \frac{[\ln(1.25)]^2}{\sigma_{W0}^2} = \frac{(0.22314)^2}{(0.25)^2} \approx 0.7966 \;\; (s_{WR} \ge 0.294)")

        st.markdown("**4. Mô hình Phân tích Phương sai ANOVA & Hệ số Biến thiên (*2x2 Crossover ANOVA & Variance Components*):**")
        st.latex(r"Y_{ijk} = \ln(\text{PK})_{ijk} = \mu + \text{Seq}_i + \text{Subj}(\text{Seq})_{ik} + \text{Per}_j + \text{Trt}_k + \epsilon_{ijk}")
        st.latex(r"CV_{intra}(\%) = 100 \times \sqrt{\exp(MS_{res}) - 1} \quad ; \quad CV_{inter}(\%) = 100 \times \sqrt{\exp\left(\max\left(\frac{MS_{subj(seq)} - MS_{res}}{2}, 0\right)\right) - 1}")
        st.caption("F-kiểm định: Hiệu ứng Trình tự (Sequence) được kiểm định qua MS giữa các cá thể MS_subj(seq); Hiệu ứng Thời kỳ (Period) và Chế phẩm (Treatment) được kiểm định qua MS dư MS_res.")

        st.markdown("**5. Lực Thống kê TOST (*Statistical Power for TOST*, Phillips 1990) & Ước lượng Hodges-Lehmann cho $T_{max}$:**")
        st.latex(r"\text{Power} = \int_{0}^{\infty} \left[ \Phi\left(\frac{\Delta - \ln(0.80)}{SE} - t_{1-\alpha, \nu} z\right) - \Phi\left(\frac{\Delta - \ln(1.25)}{SE} + t_{1-\alpha, \nu} z\right) \right] f_{\chi}(\sqrt{\nu} z) \sqrt{\nu} \, dz")
        st.latex(r"\hat{\Delta}_{HL} = \text{median}\left(\left\{\frac{d_i + d_j}{2} \;\middle|\; 1 \le i \le j \le N\right\}\right) \quad \text{với } d_k = T_{max,T,k} - T_{max,R,k}")

        st.markdown(
            """
| Thông số & Thuật ngữ (*Parameter*) | Đơn vị | Ý nghĩa Thống kê Sinh học & Lâm sàng |
| :--- | :--- | :--- |
| $\\eta_i$ — *Between-Subject Variability (BSV)* | Thang $\\ln$ | Độ lệch ngẫu nhiên liên cá thể (bị triệt tiêu hoàn toàn trong thiết kế chéo *Crossover* khi so sánh nội cá thể) |
| $\\kappa_{i,p}$ — *Within-Subject Variability (WSV / IOV)* | Thang $\\ln$ | Độ lệch ngẫu nhiên nội cá thể giữa các giai đoạn (quyết định trực tiếp sai số chuẩn $SE_{\\Delta}$ và độ rộng $90\\%\\text{ CI}$) |
| $\\text{GMR}$ — *Geometric Mean Ratio (T/R)* | $\%$ | Tỷ số trung bình hình học giữa thuốc Thử nghiệm (T) và thuốc Đối chiếu (R) |
| $s_{WR}, CV_{WR}$ — *Within-Subject Reference SD & CV* | Thang $\\ln$, $\%$ | Độ lệch chuẩn và hệ số biến thiên nội cá thể của riêng thuốc Đối chiếu (R), tính từ các cá thể dùng lặp lại R ($R_1, R_2$) |
| $LLOQ / BLQ$ — *Lower Limit of Quantification* | $\\text{mg/L}$ | Giới hạn định lượng dưới của phương pháp phân tích sinh học (nồng độ $< LLOQ$ được gán $0$ theo quy tắc chuẩn) |
| $P(\\text{BE})$ — *Probability of Bioequivalence* | $\%$ | Tỷ lệ phần trăm số thử nghiệm lâm sàng ảo đạt đồng thời tất cả các tiêu chí chính trên tổng số thử nghiệm hợp lệ |
| $CV_{intra}$ — *Intra-Subject Variability* | $\%$ | Hệ số biến thiên nội cá thể tính từ phương sai sai số dư của mô hình ANOVA ($MS_{res}$) |
| $CV_{inter}$ — *Inter-Subject Variability* | $\%$ | Hệ số biến thiên giữa các cá thể tính từ thành phần phương sai lồng $MS_{subj(seq)}$ |
| $\\text{Power}_{TOST}$ — *Statistical Power of TOST* | $\%$ | Lực thống kê của phép thử hai kiểm định một phía (yêu cầu chuẩn $\\ge 80.0\\%$) |
| $\\hat{\\Delta}_{HL}$ — *Hodges-Lehmann Estimator* | $\\text{h}$ | Ước lượng điểm phi tham số cho độ dịch chuyển trung vị thời gian đạt đỉnh $T_{max}$ |
| $r_i$ — *Studentized Residual* | — | Phần dư chuẩn hóa ngoại hóa, dùng nhận diện sai số thô khi $|r_i| > 3.0$ |
"""
        )

    with st.expander("3. Tóm tắt Lý thuyết & Tiêu chuẩn Pháp quy (US FDA / EMA / ICH M13A)", expanded=is_fullscreen):
        st.markdown(
            """
- **Lựa chọn Số Thời điểm Cuối Tính $\\lambda_z$ Thông minh (*Smart $\\lambda_z$ Selection*):**
  - Trong phân tích Dược động học Không ngăn (NCA), hằng số tốc độ thải trừ pha cuối $\\lambda_z$ quyết định trực tiếp diện tích ngoại suy $AUC_{0-\\infty} = AUC_{0-t} + C_{last}/\\lambda_z$ và thời gian bán thải $t_{1/2} = \\ln(2)/\\lambda_z$.
  - Theo tiêu chuẩn **EMA** và **Phoenix WinNonlin**, không được cố định số điểm thải trừ một cách chủ quan. Thuật toán thông minh tự động rà soát mọi tổ hợp $k \\ge 3$ điểm sau $T_{max}$, tính toán hồi quy $\\ln(C)$ theo $t$, và lựa chọn khoảng thời gian tối đa hóa hệ số xác định hiệu chỉnh $R^2_{adj} = 1 - (1 - R^2)\\frac{k-1}{k-2}$ kèm tối thiểu hóa tiêu chuẩn thông tin Akaike ($AIC = k \\ln(SSR/k) + 4$).
- **Quy tắc Xử lý Sai số Thô & Phân tích Độ nhạy theo Hướng dẫn EMA (Section 4.1.10):**
  - Hướng dẫn **EMA (CPMP/EWP/QWP/1401/98 Rev. 1)** và **US FDA** quy định: Đánh giá tương đương sinh học chính thức bắt buộc phải dựa trên **toàn bộ đối tượng tình nguyện hoàn thành nghiên cứu**. Cơ quan quản lý **nghiêm cấm loại bỏ điểm ngoại lai** trừ khi có lý do lâm sàng hoặc kỹ thuật được tài liệu hóa trước (ví dụ nôn mửa trong thời gian hấp thu thuốc, sai sót phân tích sinh học).
  - Phương pháp pháp quy chuẩn là: (1) Nhận diện điểm nghi ngờ ngoại lai qua **Phần dư chuẩn hóa ngoại hóa (*Studentized Residuals* $|r| > 3.0$)** và **Hàng rào Khoảng tứ phân vị Tukey ($3.0 \\times IQR$)**, (2) Thực hiện **Phân tích Độ nhạy (*Sensitivity Analysis*)** đối chiếu song song kết quả khi có và khi loại trừ đối tượng này để chứng minh kết luận nghiên cứu không bị xoay chuyển (robust).
- **Phân tích Phi tham số cho $T_{max}$ theo Hướng dẫn EMA (Section 4.1.8):**
  - Thời gian đạt nồng độ đỉnh $T_{max}$ là đại lượng rời rạc bị hạn chế bởi các mốc lấy mẫu quan sát, không tuân theo phân phối chuẩn. Do đó, EMA và FDA không cho phép dùng ANOVA trên thang log cho $T_{max}$.
  - Phải sử dụng phương pháp thống kê phi tham số: Báo cáo trung vị và khoảng [Min – Max] của T và R, kiểm định dấu xếp hạng Wilcoxon (*Wilcoxon Signed-Rank Test* cho dữ liệu cặp ghép trong thiết kế chéo) và ước lượng điểm Hodges-Lehmann kèm khoảng tin cậy phi tham số 90%.
- **Tại sao $f_2 \\ge 50$ Không Đồng nghĩa Tự động với Tương đương Sinh học (*In Vitro Similarity $\\neq$ In Vivo BE*)?**
  - Hệ số $f_2$ chỉ đánh giá sai khác trung bình toàn cục trên đường cong hòa tan *in vitro*. Hai công thức có $f_2 = 52$ vẫn có thể khác nhau về tốc độ giải phóng ở giờ đầu tiên, dẫn đến chênh lệch $C_{max}$ vượt ngoài khoảng $80.00\\% - 125.00\\%$ nếu thuốc có thời gian bán thải ngắn hoặc biến thiên nội cá thể lớn. Ngược lại, hai công thức có $f_2 = 46$ ($< 50$) vẫn có thể đạt BE hoàn toàn nếu bước hấp thu qua màng hoặc phân bố hệ thống làm đệm giảm sự khác biệt *in vitro* (*Biopharmaceutics Safe Space*).
- **So sánh 4 Thiết kế Nghiên cứu Lâm sàng Tương đương Sinh học (*Clinical Study Designs*):**
  1. **Thiết kế Chéo 2 Giai đoạn 2 Trình tự (*2x2x2 Crossover — RT / TR*):** Thiết kế tiêu chuẩn vàng (*Standard Design*) theo **ICH M13A (2024)**. Mỗi người tình nguyện là đối chứng của chính mình, loại bỏ hoàn toàn phương sai liên cá thể ($\\sigma_{BSV}^2$) khỏi sai số ước lượng điều trị.
  2. **Thiết kế Song song (*2-Group Parallel — R vs. T*):** Mỗi người chỉ dùng 1 thuốc. Chỉ bắt buộc dùng cho thuốc có **thời gian bán thải cực dài (*Very Long Half-Life*, ví dụ $t_{1/2} > 7 - 14$ ngày)** khi không thể thiết lập thời gian nghỉ rửa thuốc (*Washout Period* $\\ge 5 \\times t_{1/2}$). Vì sai số gộp cả BSV và WSV, thiết kế song song đòi hỏi cỡ mẫu $N$ lớn hơn rất nhiều.
  3. **Thiết kế Lặp lại Một phần 3 Giai đoạn (*3-Period Partial Replicate — TRR / RTR / RRT*)** & **Lặp lại Toàn phần 4 Giai đoạn (*4-Period Full Replicate — TRTR / RTRT*):** Cho phép ước lượng chính xác phương sai nội cá thể của riêng thuốc Đối chiếu ($s_{WR}^2$), là **điều kiện bắt buộc** nếu muốn áp dụng quy tắc mở rộng giới hạn BE cho thuốc biến thiên cao (**HVD**).
- **Tổng hợp Tiêu chuẩn Chấp nhận Tương đương Sinh học theo Khung Pháp quy Quốc tế:**
  - **Tiêu chuẩn Trung bình Chuẩn (*Standard Average Bioequivalence — ABE*):** Khoảng tin cậy $90\\%$ của tỷ số trung bình hình học ($\\text{GMR}$) phải nằm hoàn toàn trong khoảng **$[80.00\\%, 125.00\\%]$**:
    - **Theo US FDA:** Bắt buộc đạt đồng thời cho **cả 3 chỉ tiêu chính: $C_{max}$, $AUC_{0-t}$ và $AUC_{0-\\infty}$**.
    - **Theo EMA & ICH M13A:** Bắt buộc đạt đồng thời cho **2 chỉ tiêu chính: $C_{max}$ và $AUC_{0-t}$** ($AUC_{0-\\infty}$ là chỉ tiêu phụ trợ).
  - **Thuốc có Khoảng Trị liệu Hẹp (*Narrow Therapeutic Index — NTI*, ví dụ tacrolimus, warfarin, lithium):** Khoảng chấp nhận thu hẹp nghiêm ngặt về **$[90.00\\%, 111.11\\%]$**.
  - **Thuốc Biến thiên Cao (*Highly Variable Drugs — HVD*, khi $CV_{WR} > 30\\%$ tức $s_{WR} > 0.294$ trên thiết kế Replicate):**
    - **Khung EMA (*ABEL — Average Bioequivalence with Expanding Limits*):** Chỉ cho phép mở rộng giới hạn của **$C_{max}$** theo công thức $[L, U] = \\exp(\\mp 0.760 \\cdot s_{WR})$ (tối đa từ $69.84\\%$ đến $143.19\\%$ khi $CV_{WR} \\ge 50\\%$), kèm ràng buộc ước lượng điểm $\\text{GMR} \\in [80.00\\%, 125.00\\%]$. Chỉ tiêu $AUC_{0-t}$ **luôn giữ nguyên giới hạn $[80.00\\%, 125.00\\%]$**.
    - **Khung US FDA (*RSABE — Reference-Scaled Average Bioequivalence*):** Cho phép áp dụng quy chiếu phương sai cho **cả $C_{max}$ và $AUC$** nếu $s_{WR} \\ge 0.294$, đồng thời bắt buộc ước lượng điểm $\\text{GMR} \\in [80.00\\%, 125.00\\%]$.
"""
        )

    with st.expander("4. Từ điển Thuật ngữ & Tài liệu Tham khảo Tự học (Glossary & References)", expanded=is_fullscreen):
        st.markdown(
            """
- **Thời gian Nghỉ Rửa thuốc (*Washout Period*):** Khoảng thời gian nghỉ giữa hai giai đoạn dùng thuốc trong thiết kế chéo, phải dài **tối thiểu gấp $5$ lần thời gian bán thải pha cuối ($\\ge 5 \\times t_{1/2,\\lambda_z}$)** để nồng độ thuốc của giai đoạn 1 thải trừ $> 97\\%$, ngăn ngừa hiệu ứng mang sang (*Carryover Effect*).
- **Khấu trừ Phương sai Hòa tan (*Dissolution Variance Deduction*):** Khi mô phỏng cá thể đã đưa biến thiên giữa các viên thuốc (*tablet-to-tablet dissolution CV*) vào bước tích chập, phần phương sai này được khấu trừ khỏi tổng phương sai nội cá thể quan sát ($\sigma_{WSV,sys}^2 = \sigma_{WSV,tot}^2 - \sigma_{diss}^2$) để tránh **tính trùng lặp hai lần biến thiên (*Double-Counting of Variability*)**.
- **Khoảng Tin cậy Wilson cho Xác suất $P(\\text{BE})$ (*Wilson Score 95% Confidence Interval*):** Phương pháp thống kê chính xác dùng để ước lượng khoảng tin cậy $95\\%$ của tỷ lệ thành công nhị thức $k/N_{trials}$ ngay cả khi số lượng thử nghiệm ảo nhỏ hoặc $P(\\text{BE})$ tiến sát $0\\%$ hay $100\\%$.
- **📚 Tài liệu Tham khảo Tự học:**
  1. ICH Harmonised Guideline (2024). *Bioequivalence for Immediate-Release Solid Oral Dosage Forms — M13A*. International Council for Harmonisation.
  2. US FDA (2021). *Guidance for Industry: Bioequivalence Studies With Pharmacokinetic Endpoints for Drugs Submitted Under an ANDA*.
  3. EMA (2010). *Guideline on the Investigation of Bioequivalence* (CPMP/EWP/QWP/1401/98 Rev. 1/ Corr **).
  4. Schuirmann, D. J. (1987). A comparison of the two one-sided tests procedure and the power approach for assessing the equivalence of average bioavailability. *Journal of Pharmacokinetics and Biopharmaceutics*, 15(6), 657–680.
  5. Tothfalusi, L., & Endrenyi, L. (2016). Algorithms for evaluating reference scaled average bioequivalence: power, bias, and consumer risk. *Statistics in Medicine*, 35(16), 2790–2805.
  6. Phillips, K. E. (1990). Power of the two one-sided tests procedure in bioequivalence. *Journal of Pharmacokinetics and Biopharmaceutics*, 18(2), 137–144.
  7. Chow, S. C., & Liu, J. P. (2008). *Design and Analysis of Bioavailability and Bioequivalence Studies* (3rd ed.). Chapman and Hall/CRC.
  8. Hodges, J. L., & Lehmann, E. L. (1963). Estimates of location based on rank tests. *The Annals of Mathematical Statistics*, 34(2), 598–611.
"""
        )
