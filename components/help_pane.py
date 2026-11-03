"""
Bảng Trợ giúp Ngữ cảnh Bên phải (Context-Aware Right Side Pane).
Tự động thay đổi nội dung theo Phân hệ (Phân hệ 1 -> Phân hệ 7) và Mô hình/Phương pháp người dùng đang chọn.
Được thiết kế như một Cẩm nang Nghiên cứu & Tự học Chuyên sâu dành cho Nghiên cứu sinh (PhD / Doctoral Candidates)
với hệ thống thuật ngữ song ngữ Việt - Anh chuẩn quốc tế, bao gồm 6 thẻ gập chuẩn ở mỗi phân hệ:
1. Sơ đồ Minh họa & Bản chất Hệ thống (Visual Diagrams & Physical/Physiological Meaning)
2. Phương trình Toán học & Giải thích Biến số (Mathematical Equations & Nomenclature)
3. Tóm tắt Lý thuyết & Tiêu chuẩn Pháp quy (Biopharmaceutics Theory & Regulatory Guidance)
4. Câu hỏi Gợi ý, Chủ đề Tự tìm hiểu & Tự học (Guided Inquiry & Doctoral Self-Study Topics)
5. Thuật ngữ Chuyên ngành (Bilingual Glossary)
6. Tài liệu Tham khảo Tự học (Key References & Further Reading)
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
    ("Phân hệ 3", "Động học hòa tan in vitro, MDT, Weibull, Hill", "dissolution, kinetics, fitting, đường cong hòa tan"),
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
            col_h1, col_h2 = st.columns([0.65, 0.35], vertical_alignment="center")
            with col_h1:
                st.markdown("### 📘 Cẩm nang")
            with col_h2:
                if hasattr(st, "dialog") and st.button("↗️ Cửa sổ nổi", key="btn_help_modal_side", help="Mở cẩm nang dưới dạng cửa sổ nổi", use_container_width=True):
                    _show_help_modal_dialog(active_tab, unit_info)

            viewed_chapter = _help_navigation(active_tab, key_prefix="side_help")
            _render_help_body(viewed_chapter, unit_info, is_fullscreen=False)


def _render_help_body(active_tab: str, unit_info: dict, is_fullscreen: bool = False) -> None:
    """Hiển thị chi tiết nội dung cẩm nang gồm bộ kiểm tra đơn vị và 6 thẻ gập chuyên sâu cho Nghiên cứu sinh."""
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
            r"""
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
            r"""
| Thông số & Thuật ngữ (*Parameter*) | Đơn vị | Công thức & Ý nghĩa Sinh dược học |
| :--- | :--- | :--- |
| $c_{\delta}(t)$ — *Unit Impulse Response (UIR)* | $\text{L}^{-1}$ | Đáp ứng nồng độ của cơ thể với $1$ đơn vị liều nhập vào tức thời (hạt nhân của phép tích chập/giải chập) |
| $A_i, \lambda_i$ — *Macro-constants (Slopes & Intercepts)* | $\text{mg/L}, \text{h}^{-1}$ | Hệ số biên độ và hằng số tốc độ lai (*hybrid rate constants*) của từng pha mũ ($i = 1..n$) |
| $k_{10}$ — *Elimination Micro-constant* | $\text{h}^{-1}$ | Hằng số tốc độ thải trừ bậc 1 không thuận nghịch khỏi ngăn trung tâm ($k_{10} = CL / V_c$) |
| $k_{12}, k_{21}$ — *Distribution Micro-constants* | $\text{h}^{-1}$ | Hằng số tốc độ vận chuyển thuận nghịch giữa ngăn trung tâm và ngăn ngoại vi |
| $V_c$ — *Central Volume of Distribution* | $\text{L}$ | Thể tích phân bố biểu kiến của ngăn trung tâm ($V_c = D_{IV} / \sum A_i$) |
| $V_{dss}$ — *Steady-State Distribution Volume* | $\text{L}$ | Thể tích phân bố ở trạng thái cân bằng ($V_{dss} = CL \times MRT_{IV} = V_c [1 + k_{12}/k_{21} + \dots]$) |
| $CL$ — *Total Systemic Clearance* | $\text{L/h}$ | Độ thanh thải toàn phần của cơ thể ($CL = D_{IV} / AUC_{0-\infty}$), phản ánh năng lực thải trừ của gan/thận |
| $t_{1/2,\lambda_z}$ — *Terminal Half-life* | $\text{h}$ | Thời gian bán thải pha cuối ($t_{1/2,\lambda_z} = \ln(2) / \lambda_z \approx 0.693 / \lambda_n$) |
"""
        )

    with st.expander("3. Tóm tắt Lý thuyết & Tiêu chuẩn Pháp quy (Theory & Regulatory Criteria)", expanded=is_fullscreen):
        st.markdown(
            r"""
- **Phân loại Các Trường phái Mô hình Dược động học (*PK Modeling Landscape* — Slide 5):**
  - **Mô hình Ngăn (*Compartmentally Based PK Modeling*):** 1, 2, 3 ngăn; xem cơ thể như các ngăn đồng nhất trao đổi chất thuận nghịch. Đánh giá độ khớp mô hình thông qua tiêu chuẩn thông tin Akaike ($AIC$) và hệ số xác định hiệu chỉnh ($R^2_{\text{adj}}$).
  - **Mô hình Không Ngăn (*Noncompartmental PK Modeling — NCA*):** Dựa trên lý thuyết khoảnh khắc thống kê (*Statistical Moment Theory*), tính toán trực tiếp các thông số phơi nhiễm ($C_{max}, T_{max}, AUC, AUMC, MRT$) mà không cần giả định cấu trúc ngăn.
  - **Mô hình Sinh lý (*Physiologically Based Pharmacokinetic Modeling — PBPK*):** Tích hợp giải phẫu, lưu lượng máu cơ quan ($Q_t$), thể tích mô ($V_t$) và hệ số phân bố mô – máu ($K_p$).
- **Lý thuyết Hệ thống Tuyến tính Bất biến theo Thời gian (*Linear Time-Invariant System — LTI*):**
  - Trong dược động học tuyến tính (khi các quá trình phân bố, chuyển hóa, thải trừ không bị bão hòa enzyme hay protein vận chuyển), cơ thể hoạt động như một hệ thống LTI.
  - Hàm $c_{\delta}(t) = \text{UIR}(t)$ đóng vai trò là **đặc trưng truyền đạt nội tại (*System Transfer Characteristic*)** của riêng dược chất đó trong cơ thể, hoàn toàn độc lập với dạng bào chế.
- **Phân biệt 4 Loại Diện tích Dưới Đường cong ($AUC$) trong Phân tích Dược động học (Slide 66):**
  - $AUC_{\text{last}}$: Diện tích tính từ $t = 0$ đến thời điểm lấy mẫu có nồng độ đo được cuối cùng $t_{\text{last}}$ ($C_{\text{last}} \ge LLOQ$).
  - $AUC_{\text{all}}$: Diện tích tính toàn bộ các mốc thời gian, kể cả các điểm bằng $0$ ($< LLOQ$) sau $t_{\text{last}}$.
  - $AUC_{0-\infty,\text{obs}}$: Diện tích ngoại suy đến vô cùng sử dụng nồng độ quan sát thực tế tại điểm cuối: $AUC_{0-\infty,\text{obs}} = AUC_{0-t} + C_{\text{last}}/\lambda_z$.
  - $AUC_{0-\infty,\text{pred}}$: Diện tích ngoại suy sử dụng nồng độ dự đoán từ đường hồi quy pha thải trừ $\hat{C}_{\text{last}}/\lambda_z$ (giúp giảm thiểu sai số ngẫu nhiên của điểm đo đơn lẻ cuối cùng).
- **Yêu cầu Pháp quy về Dữ liệu Pha Thải trừ ($\lambda_z$) & Thời gian Lấy mẫu theo Bài giảng (Slide 35 & 66):**
  - Số điểm lấy mẫu tối thiểu để tính $\lambda_z$ là **$\ge 3$ điểm** ở pha thải trừ cuối sau $T_{max}$ ($R^2 \ge 0.85$).
  - Tỷ số $AUC_{0-t} / AUC_{0-\infty} \ge 80\%$ (tương đương phần trăm diện tích ngoại suy $\%AUC_{\text{extrap}} \le 20\%$) phải đạt được trên **ít nhất $80\%$ số đối tượng tình nguyện** trong nghiên cứu.
  - Đối với thuốc giải phóng ngay (IR), không nên kéo dài thời gian lấy mẫu quá 72h (theo hướng dẫn EMA và US FDA) để tránh tích lũy sai số phân tích ở vùng nồng độ vết quanh $LLOQ$.
  - **Cảnh báo về $\lambda_z$ đường uống:** $\lambda_z$ tính từ đường uống là hằng số thải trừ biểu kiến; nếu xảy ra hiện tượng đảo pha (*Flip-Flop* do hấp thu chậm hơn thải trừ, $k_a < k_{10}$), $\lambda_z$ quan sát được chính là hằng số tốc độ hấp thu $k_a$ chứ không phải thải trừ thực sự.
- **Nguyên lý Tiết kiệm Tham số (*Principle of Parsimony*) & Lựa chọn Số Ngăn Tối ưu:**
  $$AIC = N \ln(WSS) + 2p \quad ; \quad BIC = N \ln(WSS) + p \ln(N) \quad ; \quad WSS = \sum_{i=1}^{N} w_i \left(C_{obs,i} - C_{pred,i}\right)^2$$
  - Thêm ngăn mới luôn làm giảm tổng bình phương sai số có trọng số ($WSS$), nhưng nếu giảm không đáng kể thì hình phạt $2p$ sẽ làm tăng $AIC$. **Mô hình có $AIC$ nhỏ nhất** tránh được hiện tượng khớp quá mức (*overfitting*) và bất định tham số (*parameter ill-conditioning*).
- **Chiến lược Chọn Trọng số Hồi quy Phi tuyến (*Nonlinear Regression Weighting Schemes*):**
  - **Đồng nhất ($w_i = 1$, *Uniform / OLS*):** Phù hợp khi sai số phép đo đồng nhất (*homoscedastic*) và nồng độ chỉ biến thiên trong khoảng hẹp ($< 1$ bậc độ lớn).
  - **Tỷ lệ nghịch nồng độ ($w_i = 1/Y_{obs}$, *Poisson Weighting*)** hoặc **Bình phương nghịch đảo ($w_i = 1/Y_{obs}^2$, *Constant CV% Weighting*):** Bắt buộc sử dụng khi nồng độ huyết tương giảm qua $2 - 3$ bậc độ lớn. Nếu dùng $w_i = 1$, thuật toán tối ưu sẽ chỉ cố khớp các điểm nồng độ đỉnh đầu tiên và bỏ qua hoàn toàn pha thải trừ cuối (*terminal phase*), dẫn đến sai lệch nghiêm trọng $\lambda_z$ và $AUC_{0-\infty}$.
- **Hướng dẫn của US FDA (1997) về Dữ liệu Tham chiếu xây dựng UIR:**
  - Hàm $\text{UIR}(t)$ lý tưởng nhất được xác định từ **tiêm tĩnh mạch nhanh (*IV Bolus*)** hoặc **truyền tĩnh mạch (*IV Infusion*)**. Khi dược chất không có dạng tiêm tĩnh mạch trên người vì lý do an toàn/độ tan, FDA cho phép dùng **dung dịch uống (*Oral Solution*)** hoặc **dạng giải phóng ngay (*Immediate-Release — IR*)** hấp thu rất nhanh ($k_a \gg \lambda_z$) để ước lượng hàm đáp ứng đơn vị tương đối.
"""
        )

    with st.expander("4. Câu hỏi Gợi ý, Chủ đề Tự tìm hiểu & Tự học (Guided Inquiry & PhD Self-Study)", expanded=is_fullscreen):
        st.markdown(
            r"""
- **❓ Câu hỏi Thảo luận & Tư duy Phản biện (Dành cho Nghiên cứu sinh):**
  1. *Tại sao khi chuyển trọng số hồi quy từ $w_i = 1$ (OLS) sang $w_i = 1/Y_{obs}^2$ tại Phân hệ 1, giá trị ước lượng hằng số tốc độ pha cuối $\lambda_z$ và thể tích phân bố cân bằng $V_{dss}$ lại thay đổi đáng kể? Hãy kiểm tra đồ thị Phần dư có trọng số (WRES) để chứng minh.*
  2. *Khi sử dụng Dung dịch uống (Oral Solution) thay cho đường tiêm tĩnh mạch để thiết lập hàm $\text{UIR}(t)$, giả định toán học cốt lõi nào đang được áp dụng? Sai số hệ thống này ảnh hưởng thế nào đến sinh khả dụng tuyệt đối $F$ và phân suất hấp thu $\%F_{abs}(t)$ ở Phân hệ 2?*
  3. *Trong trường hợp mô hình 3 ngăn có $WSS$ nhỏ hơn mô hình 2 ngăn nhưng chỉ số $AIC$ lại lớn hơn (hoặc hai hằng số $\lambda_2, \lambda_3$ quá gần nhau), vì sao việc ép chọn mô hình 3 ngăn sẽ gây bất ổn số học khi giải chập ở Phân hệ 2?*
- **🔬 Chủ đề Tự tìm hiểu & Nghiên cứu Chuyên sâu:**
  - **Khả năng định danh cấu trúc & thực nghiệm (*Structural & Practical Identifiability*):** Phân tích ma trận thông tin Fisher (*Fisher Information Matrix — FIM*) và số điều kiện (*Condition Number*) trong hồi quy đa mũ.
  - **Mối liên hệ giữa Dược động học Ngăn cổ điển và PBPK (*Physiologically Based Pharmacokinetics*):** Cách quy đổi từ lưu lượng máu cơ quan ($Q_t$) và hệ số phân bố mô – máu ($K_p$) sang các hằng số tốc độ vi mô $k_{12}, k_{21}$.
  - **Động học phi tuyến Michaelis-Menten (*Capacity-Limited Elimination*):** Nhận diện sự vi phạm giả thiết hệ thống LTI khi độ thanh thải $CL$ thay đổi theo liều dùng.
"""
        )

    with st.expander("5. Thuật ngữ Chuyên ngành (Bilingual Glossary)", expanded=is_fullscreen):
        st.markdown(
            r"""
- **Hàm Đáp ứng Xung Đơn vị (*Unit Impulse Response — UIR*, $c_{\delta}(t)$):** Đáp ứng nồng độ máu theo thời gian khi đưa tức thời $1$ đơn vị liều dược chất vào ngăn trung tâm (tương đương đáp ứng với xung Dirac $\delta(t)$).
- **Phương pháp Tách phần dư (*Method of Residuals / Feathering / Stripping*):** Kỹ thuật đồ thị cổ điển bóc tách tuần tự từ pha chậm nhất (pha thải trừ cuối $\lambda_n$) ngược về các pha phân bố nhanh hơn bằng cách lấy phần dư $R_1(t) = C_{obs}(t) - A_n e^{-\lambda_n t}$ trên thang bán lôgarit. Hệ thống sử dụng thuật toán này làm bộ khởi tạo thông minh (*Smart Initial Guesses*) trước khi chạy tối ưu hóa Levenberg-Marquardt / Trust-Region.
- **Hiện tượng Đảo pha (*Flip-Flop Kinetics*):** Xảy ra ở đường uống khi hằng số tốc độ hấp thu nhỏ hơn hằng số tốc độ thải trừ ($k_a < k_{10}$); lúc này độ dốc pha cuối trên đồ thị bán lôgarit phản ánh tốc độ hấp thu ($k_a$) chứ không phải tốc độ thải trừ thực sự ($k_{10}$). Cần đối chiếu với đường tiêm tĩnh mạch để nhận diện.
- **Phương sai Sai số Dị biệt (*Heteroscedasticity*):** Hiện tượng phương sai của sai số đo lường phân tích sinh học phụ thuộc vào độ lớn của nồng độ thực (thường có hệ số biến thiên $CV\%$ không đổi, tức $\sigma_i \propto C_i$), đòi hỏi hồi quy bình phương tối thiểu có trọng số (*Weighted Least Squares — WLS*).
"""
        )

    with st.expander("6. Tài liệu Tham khảo Tự học (Key References)", expanded=is_fullscreen):
        st.markdown(
            r"""
1. Chow, S. C., & Liu, J. P. (1999/2008). *Design and Analysis of Bioavailability and Bioequivalence Studies* (3rd ed.). Chapman & Hall/CRC.
2. Gibaldi, M., & Perrier, D. (1982). *Pharmacokinetics* (2nd ed.). Marcel Dekker, New York. *(Chương 1–2: Mô hình một ngăn và đa ngăn tuyến tính).*
3. Gabrielsson, J., & Weiner, D. (2016). *Pharmacokinetic and Pharmacodynamic Data Analysis: Concepts and Applications* (5th ed.). Swedish Pharmaceutical Press. *(Chiến lược chọn trọng số WLS, chẩn đoán WRES và định danh tham số).*
4. US FDA (1997). *Guidance for Industry: Extended Release Oral Dosage Forms: Development, Evaluation, and Application of In Vitro/In Vivo Correlations*. Center for Drug Evaluation and Research (CDER).
5. Wagner, J. G. (1976). Linear pharmacokinetic equations allowing direct calculation of many needed pharmacokinetic parameters from the coefficients and exponents of polyexponential equations which have been fitted to the data. *Journal of Pharmacokinetics and Biopharmaceutics*, 4(5), 443–467.
6. Rowland, M., & Tozer, T. N. (2011). *Clinical Pharmacokinetics and Pharmacodynamics: Concepts and Applications* (4th ed.). Lippincott Williams & Wilkins.
7. Nguyễn Trần Linh (2024). *Bài giảng Tương đương sinh học và tương quan in vitro – in vivo (BE & IVIVC)*. Bộ môn Công nghiệp Dược.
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
            r"và **Phân suất liều đã hấp thu $\%F_{abs}(t)$** bằng cách loại bỏ ảnh hưởng của quá trình phân bố và thải trừ hệ thống $c_{\delta}(t)$."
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
            r"""
| Thông số & Thuật ngữ (*Parameter*) | Đơn vị | Ý nghĩa & Cách Phân biệt Cốt lõi |
| :--- | :--- | :--- |
| $F$ — *Absolute Bioavailability* | Tỷ lệ ($0-1$) / $\%$ | **Sinh khả dụng tuyệt đối:** Tỷ lệ tổng lượng thuốc uống vào được tuần hoàn chung so với tiêm tĩnh mạch |
| $\%F(t)$ — *Percent of Dose Absorbed* | $\%$ liều uống | **Phần trăm liều uống đã hấp thu tại thời điểm $t$:** $\%F(t) = \frac{A_{abs}(t)}{D_{oral}} \times 100\%$ (tiệm cận về $F \times 100\%$) |
| $\%F_{abs}(t)$ — *Fraction of Absorbed Dose* | $\%$ ($0 - 100\%$) | **Phân suất hấp thu chuẩn hóa:** $\%F_{abs}(t) = \frac{A_{abs}(t)}{A_{abs,\infty}} \times 100\%$ (**luôn tiệm cận về $100\%$**, dùng lập tương quan IVIVC) |
| $R_{in}(t)$ — *In Vivo Input Rate* | $\text{mg/h}$ | Tốc độ thuốc đi vào tuần hoàn chung tại thời điểm $t$ ($R_{in}(t) = dA_{abs}(t)/dt$) |
| $X_p(t)/V_c$ — *Peripheral Conc. Equivalent* | $\text{mg/L}$ | Lượng thuốc đang nằm trong ngăn ngoại vi quy đổi theo thể tích ngăn trung tâm $V_c$ |
| $\lambda$ — *Tikhonov Regularization Parameter* | — | Hệ số điều chuẩn làm mượt đường cong tốc độ hấp thu $R_{in}(t)$, chống khuếch đại nhiễu đo lường |
"""
        )

    with st.expander("3. Tóm tắt Lý thuyết & Tiêu chuẩn Pháp quy (Theory & Regulatory Criteria)", expanded=is_fullscreen):
        st.markdown(
            r"""
- **So sánh Chuyên sâu 3 Phương pháp Giải chập (*Comparison of Deconvolution Methods*):**
  1. **Wagner-Nelson (1963) & Wagner-Nelson Hiệu chỉnh (*Modified Wagner-Nelson*, Slide 9–10):** Giả định cơ thể là **mô hình 1 ngăn**. Ưu điểm là không bắt buộc phải có dữ liệu tiêm tĩnh mạch (có thể lấy $k_{10} \approx \lambda_z$ từ pha thải trừ cuối của đường uống). Tuy nhiên, nếu dược chất thực sự phân bố theo **mô hình 2 ngăn**, việc bỏ qua lượng thuốc đi vào ngăn ngoại vi ($X_p/V_c$) sẽ làm **ước lượng quá cao (*overestimate*) tốc độ hấp thu ở giai đoạn đầu** và tạo ra phần đuôi giả tạo. Phương pháp *Modified Wagner-Nelson* được áp dụng khi có sự biến thiên thanh thải hoặc thể tích theo thời gian.
  2. **Loo-Riegelman (1968) / Proost (1985):** Bắt buộc phải có bộ hằng số vi mô ($k_{10}, k_{12}, k_{21}$) từ dữ liệu tĩnh mạch ở **Phân hệ 1**. Khắc phục triệt để sai số phân bố mô ngoại vi của Wagner-Nelson đối với thuốc 2 ngăn.
  3. **Giải chập Số học (*Numerical Deconvolution* — Slide 11–14):** Là **phương pháp chuẩn vàng (*Gold Standard*) được US FDA (1997) và EMA khuyến nghị** vì không bị ràng buộc bởi giả thiết 1 hay 2 ngăn, làm việc trực tiếp với hàm đáp ứng xung đơn vị $c_{\delta}(t)$ bất kỳ.
- **Tại sao Giải chập Số học cần Điều chuẩn Tikhonov (*Tikhonov Regularization*)?**
  - Về mặt toán học, tích chập là phép làm trơn (*smoothing operator*), do đó phép giải chập ngược là một **bài toán ngược đặt không chỉnh (*ill-posed inverse problem*)**: một sai số định lượng sinh học rất nhỏ ($\pm 2 - 5\%$) trên $C_{oral}(t)$ sẽ bị khuếch đại thành dao động răng cưa cực lớn trên $R_{in}(t)$. Tham số điều chuẩn $\lambda > 0$ phạt đạo hàm bậc hai ($\|\mathbf{D}\mathbf{r}\|_2^2$) kết hợp ràng buộc không âm ($R_{in}(t) \ge 0$) giúp thu được hồ sơ tốc độ hấp thu trơn tru và khả dĩ về mặt sinh lý.
- **Sự khác biệt Sống còn giữa $\%F(t)$ và $\%F_{abs}(t)$ khi xây dựng IVIVC:**
  - Nếu một viên nén giải phóng kéo dài có sinh khả dụng tuyệt đối $F = 80\%$ (do chuyển hóa bước một qua gan *first-pass metabolism*), thì ở thời điểm vô cùng ($t \to \infty$), $\%F(t)$ dừng ở $80\%$, trong khi độ hòa tan *in vitro* $\%F_{diss}(t)$ đạt $100\%$.
  - Do đó, khi xây dựng mô hình IVIVC Mức A ở **Phân hệ 4**, ta dùng **$\%F_{abs}(t)$ (đã chuẩn hóa về $100\%$ lượng hấp thu được)** để so sánh đồng thang đo với $\%F_{diss}(t)$, sau đó nhân lại với hệ số sinh khả dụng $F$ khi chạy tích chập dự đoán nồng độ ở **Phân hệ 5, 6, 7**.
"""
        )

    with st.expander("4. Câu hỏi Gợi ý, Chủ đề Tự tìm hiểu & Tự học (Guided Inquiry & PhD Self-Study)", expanded=is_fullscreen):
        st.markdown(
            r"""
- **❓ Câu hỏi Thảo luận & Tư duy Phản biện (Dành cho Nghiên cứu sinh):**
  1. *Cho một dược chất phân bố rõ rệt theo mô hình 2 ngăn ($k_{12}, k_{21}$ đáng kể), nhưng nếu người nghiên cứu dùng phương pháp Wagner-Nelson (1 ngăn) thay vì Loo-Riegelman (2 ngăn) ở Phân hệ 2, đường cong $\%F_{abs}(t)$ sẽ bị sai lệch hệ thống theo chiều hướng nào ở pha đầu và pha cuối? Hãy đối chiếu hai đường cong trên đồ thị Phân hệ 2 để kiểm chứng.*
  2. *Khi thay đổi hệ số điều chuẩn Tikhonov $\lambda$ trong phương pháp Giải chập Số học Volterra (từ $\lambda \to 0$ đến $\lambda$ rất lớn), sự đánh đổi giữa Độ chệch – Phương sai (Bias–Variance Trade-off) diễn ra như thế nào trên đồ thị tốc độ hấp thu $R_{in}(t)$?*
  3. *Nếu phần trăm diện tích ngoại suy $\%AUC_{\text{extrap}} > 20\%$ trong bảng NCA, sai số của hằng số $\lambda_z$ sẽ lan truyền (*error propagation*) sang mẫu số $A_{abs,\infty}$ của đường cong $\%F_{abs}(t)$ ra sao?*
- **🔬 Chủ đề Tự tìm hiểu & Nghiên cứu Chuyên sâu:**
  - **Bài toán Ngược Đặt không chỉnh Hadamard (*Ill-Posed Inverse Problems*) & Đường cong chữ L (*L-Curve / Cross-Validation*):** Thuật toán tự động chọn tham số điều chuẩn Tikhonov $\lambda$ tối ưu và phương pháp Spline bậc ba có ràng buộc đơn điệu (Verotta, 1996).
  - **So sánh Loo-Riegelman Cổ điển (1968) và Hiệu chỉnh Chính xác Proost (1985):** Sai số xấp xỉ hình thang tuyến tính so với tích phân giải tích chính xác lượng thuốc trong ngăn ngoại vi $(X_p/V_c)_{t_i}$ khi khoảng cách lấy mẫu máu $\Delta t$ thưa.
  - **Hấp thu Đa pha (*Multi-phasic / Pulsatile Absorption*) & Chu trình Gan – Ruột (*Enterohepatic Recirculation*):** Nhận diện đỉnh phụ trên đồ thị tốc độ hấp thu $R_{in}(t)$ do sinh lý tiêu hóa so với nhiễu số học.
"""
        )

    with st.expander("5. Thuật ngữ Chuyên ngành (Bilingual Glossary)", expanded=is_fullscreen):
        st.markdown(
            r"""
- **Thời gian Lưu Trung bình (*Mean Residence Time — MRT*):** Thời gian trung bình một phân tử thuốc lưu lại trong cơ thể kể từ lúc đưa vào đến khi bị thải trừ hoàn toàn ($MRT_{oral} = MRT_{IV} + MAT$).
- **Thời gian Hấp thu Trung bình (*Mean Absorption Time — MAT*):** Thời gian trung bình cần thiết để một phân tử thuốc di chuyển từ dạng bào chế trong đường tiêu hóa vào đến tuần hoàn chung ($MAT = MRT_{oral} - MRT_{IV}$).
- **Quy tắc Hình thang Tuyến tính lên / Lôgarit xuống (*Linear-Up / Log-Down Trapezoidal Rule — LULO*):** Phương pháp tính diện tích chuẩn quốc tế dùng công thức tuyến tính khi nồng độ tăng (pha hấp thu) và công thức hàm mũ khi nồng độ giảm (pha thải trừ theo động học bậc 1).
- **Phương trình Tích phân Volterra Loại 1 (*Volterra Integral Equation of the First Kind*):** Phương trình toán học biểu diễn đầu ra $C_{oral}(t)$ dưới dạng tích phân chập giữa hàm nhân hệ thống $c_{\delta}(t - \tau)$ và hàm tốc độ đầu vào chưa biết $R_{in}(\tau)$.
"""
        )

    with st.expander("6. Tài liệu Tham khảo Tự học (Key References)", expanded=is_fullscreen):
        st.markdown(
            r"""
1. Wagner, J. G., & Nelson, E. (1963). Per cent absorbed time plots derived from blood level and/or urinary excretion data. *Journal of Pharmaceutical Sciences*, 52(6), 610–611.
2. Loo, J. C., & Riegelman, S. (1968). New method for calculating the intrinsic absorption rate of drugs. *Journal of Pharmaceutical Sciences*, 57(6), 918–928.
3. Proost, J. H. (1985). Wagner's exact Loo-Riegelman equation: the need for a criterion to choose between the linear and logarithmic trapezoidal rule. *Journal of Pharmaceutical Sciences*, 74(7), 793–794.
4. Verotta, D. (1996). Concepts, properties, and applications of linear systems to describe distribution, identify input, and control endogenous substances and drugs in biological systems. *Critical Reviews in Biomedical Engineering*, 24(2-3), 73–139.
5. Cutler, D. J. (1978). Numerical deconvolution by least squares: Use of prescribed input functions. *Journal of Pharmacokinetics and Biopharmaceutics*, 6(3), 227–241.
6. Murthy, C. D., Sunkara, G., & Young, D. (2007). *Pharmaceutical product development: In vitro-in vivo correlation*. CRC Press.
7. Nguyễn Trần Linh (2024). *Bài giảng Tương đương sinh học và tương quan in vitro – in vivo (BE & IVIVC)*. Bộ môn Công nghiệp Dược.
"""
        )


# ==============================================================================
# PHÂN HỆ 3: MÔ HÌNH HÓA ĐỘNG HỌC HÒA TAN IN VITRO
# ==============================================================================
def _render_tab3_help(is_fullscreen: bool = False) -> None:
    st.caption(r"Ký hiệu toán học được trình bày theo chuẩn: $R^2$, $R^2_{\mathrm{adj}}$, $MDT_{\mathrm{vitro}}$ và $F_{\mathrm{diss}}(t)$.")
    with st.expander("1. Sơ đồ Minh họa & Vai trò trong Chuỗi IVIVC (Visual Diagrams)", expanded=True):
        st.markdown(get_ivivc_pipeline_svg(), unsafe_allow_html=True)
        st.caption(
            "**Bước 1 trong chuỗi IVIVC:** Đặc trưng hóa động học giải phóng dược chất *In Vitro* (*Dissolution Kinetics*), "
            "khớp các mô hình giải phóng và tính Thời gian Hòa tan Trung bình ($MDT_{vitro}$)."
        )

    with st.expander("2. Phương trình Toán học & Giải thích Biến số (Equations & Nomenclature)", expanded=True):
        st.markdown("**1. Thời gian Hòa tan Trung bình (*Mean Dissolution Time — $MDT_{vitro}$*, Phương pháp Diện tích Phần bù $ABC$):**")
        st.latex(r"MDT_{vitro} = \frac{\int_{0}^{\infty} t \cdot dF_{diss}(t)}{\int_{0}^{\infty} dF_{diss}(t)} = \frac{\int_{0}^{t_{last}} \left[F_{\infty} - F_{diss}(t)\right] dt}{F_{\infty}} = \frac{ABC}{F_{\infty}}")

        st.markdown("**2. Các Mô hình Động học Hòa tan (*Mechanistic & Empirical Dissolution Models*):**")
        st.latex(r"\text{1. Weibull (Langenbucher 1972): } F_{diss}(t) = F_{max} \left[ 1 - \exp\left( -\frac{(t - T_{lag})^\beta}{\alpha} \right) \right]")
        st.latex(r"\text{2. Hill / Sigmoid } E_{max}\text{: } F_{diss}(t) = F_{max} \frac{(t - T_{lag})^\gamma}{t_{50}^\gamma + (t - T_{lag})^\gamma}")
        st.latex(r"\text{3. Wagner / Bậc 1 (First-Order): } F_{diss}(t) = F_{max} \left[ 1 - \exp\left( -k_d (t - T_{lag}) \right) \right]")
        st.latex(r"\text{4. Korsmeyer-Peppas (Power Law): } F_{diss}(t) = k_{KP} \cdot t^n \quad \left(\text{hợp lệ cơ chế khi } F_{diss}(t) \le 60\%\right)")
        st.latex(r"\text{5. Higuchi (Khuếch tán cốt trơ, 1961): } F_{diss}(t) = k_H \sqrt{t} \quad ; \quad \text{6. Makoid-Banakar: } F_{diss}(t) = k_{MB} t^n e^{-c t}")

        st.markdown(
            r"""
| Thông số & Thuật ngữ (*Parameter*) | Đơn vị | Ý nghĩa Vật lý & Cơ chế Giải phóng Dược chất |
| :--- | :--- | :--- |
| $MDT_{vitro}$ — *Mean Dissolution Time* | $\text{h}$ | Thời gian trung bình một phân tử dược chất cần để giải phóng khỏi dạng bào chế *in vitro* |
| $ABC$ — *Area Between Curves* | $\%\cdot\text{h}$ | Diện tích phần bù nằm giữa đường tiệm cận ngang $F_{\infty}$ và đường cong hòa tan $F_{diss}(t)$ |
| $\alpha, \beta$ — *Weibull Scale & Shape Factors* | $\text{h}^\beta$, — | Tham số tỷ lệ thời gian ($\alpha$) và tham số hình dạng đường cong giải phóng ($\beta$) |
| $t_{50}, \gamma$ — *Half-Dissolution Time & Hill Slope* | $\text{h}$, — | Thời điểm đạt $50\%$ của $F_{max}$ và hệ số độ dốc Sigmoid (hệ số hợp tác Hill) |
| $n$ — *Diffusional Release Exponent* | — | Số mũ khuếch tán Korsmeyer-Peppas, định danh cơ chế giải phóng thuốc khỏi khung polyme |
"""
        )

    with st.expander("3. Tóm tắt Lý thuyết & Tiêu chuẩn Pháp quy (Theory & Regulatory Criteria)", expanded=is_fullscreen):
        st.markdown(
            r"""
- **Đánh giá Động học Hòa tan In Vitro & Thiết lập Điều kiện Thử theo Bài giảng (Slide 63 & 102):**
  - Khảo sát trên thiết bị chuẩn Dược điển (USP 1 Giỏ quay, USP 2 Cánh khuấy, USP 4 Dòng chảy qua buồng); môi trường pH sinh lý ($1.2, 4.5, 6.8$); bổ sung chất diện hoạt (SLS $\le 1-2\%$, Polysorbate 80) khi dược chất ít tan; sử dụng môi trường mô phỏng dịch sinh lý đường tiêu hóa (*Biorelevant Media: FaSSIF, FeSSIF*).
- **Quy tắc Miễn thử Tương đương Sinh học In Vivo Dựa trên Công thức Bào chế Tỷ lệ (*Proportional Formulation Biowaiver*, Slide 42–46):**
  - Cùng dạng bào chế, cùng nhà sản xuất và quy trình sản xuất, tương đương biểu đồ hòa tan *in vitro* giữa các hàm lượng.
  - Dược động học tuyến tính theo liều: Chênh lệch tỷ số $AUC/\text{Liều}$ giữa các hàm lượng không quá $25\%$. Nghiên cứu TĐSH thực hiện ở **hàm lượng cao nhất**, các hàm lượng thấp hơn được xem xét miễn thử *in vivo*.
  - *Quy định riêng theo dạng bào chế:*
    - Dạng IR và giải phóng kéo dài: Không tính các tá dược không ảnh hưởng đến sinh khả dụng có tỷ lệ $\le 5\%$.
    - Viên nén bao tan ở ruột: Tỷ lệ khối lượng màng bao kháng acid trên diện tích bề mặt viên phải tương đương giữa các hàm lượng.
    - Viên nang chứa hạt vi nang bao tan ở ruột: Tỷ lệ khối lượng trên số hạt phải tương đương.
    - Hệ trị liệu qua da (*Transdermal Patches*): Tỷ lệ tương ứng với diện tích bề mặt giải phóng có tác dụng.
    - Thuốc phối hợp cố định liều (FDC): Hoạt chất còn lại được xem như tá dược khi đánh giá hoạt chất đang xét.
- **Chiến lược Miễn thử theo Cách Tiếp cận Phân cực (*Bracketing Approach* khi Dược động học Phi tuyến, Slide 47–48):**
  - Hấp thu tăng siêu tuyến tính (tăng nhiều hơn liều do bão hòa chuyển hóa bước 1 qua gan): Báo cáo thử TĐSH ở ít nhất **hàm lượng cao nhất**.
  - Hấp thu tăng dưới tuyến tính do bão hòa chất vận chuyển tích cực vào tế bào: Báo cáo thử TĐSH ở **hàm lượng thấp nhất** (vùng chất vận chuyển chưa bão hòa, nhạy nhất với sự khác biệt bào chế).
  - Hấp thu tăng dưới tuyến tính do hạn chế độ tan ở liều cao: Áp dụng phân cực (*Bracketing Design*) thử ở **cả 2 hàm lượng: cao nhất và thấp nhất**.
- **Quy định Miễn thử TĐSH cho các Dạng Bào chế Đặc biệt (Slide 59–61):**
  - Viên ODT (rã nhanh trong miệng): Nếu HDSD chỉ dùng tại khoang miệng (không nuốt) và chứng minh hoạt chất không hấp thu tại miệng $\to$ miễn thử theo BCS; nếu nuốt cả viên hoặc dùng cả hai cách $\to$ phải thử BE lâm sàng.
  - Dung dịch uống: Miễn thử BE, trừ khi chứa tá dược ảnh hưởng đến nhu động ruột, độ tan *in vivo* hoặc tính thấm (sorbitol, mannitol...).
  - Thuốc tiêm: Dung dịch tiêm tĩnh mạch (IV) miễn thử; tiêm IM/SC nếu là dung dịch nước cùng loại và lượng tá dược, không ảnh hưởng độ nhớt; các hệ phân tán phức tạp (liposome, micelle nano, nhũ tương tiêm) bắt buộc phải thử BE.
- **Ý nghĩa Cơ chế Bào chế của Tham số Hình dạng Weibull ($\beta$) và Số mũ Korsmeyer-Peppas ($n$):**
  - **Tham số Weibull $\beta$:**
    - $\beta = 1$: Phương trình Weibull suy biến chính xác về **động học bậc 1 (*First-Order*)** với $k_d = 1/\alpha$.
    - $\beta < 1$: Đường cong dạng parabol có độ dốc ban đầu rất lớn, đặc trưng cho hiện tượng **giải phóng bùng phát bề mặt (*Burst Release*)** từ cốt thân nước.
    - $\beta > 1$: Đường cong dạng **chữ S (*Sigmoid*)** có điểm uốn, phản ánh giai đoạn trương nở lớp gel polyme hoặc ăn mòn ban đầu trước khi giải phóng mạnh.
  - **Số mũ Khuếch tán Korsmeyer-Peppas ($n$) đối với Viên nén Hình trụ (*Cylindrical Matrix Tablet*):**
    - $n \approx 0.45$: **Khuếch tán thuần túy tuân theo định luật Fick (*Fickian Diffusion — Case I*)**, tương đương mô hình Higuchi ($t^{0.5}$).
    - $0.45 < n < 0.89$: **Vận chuyển bất thường / Không tuân theo Fick (*Anomalous / Non-Fickian Transport*)**, kết hợp đồng thời giữa khuếch tán qua lớp gel và sự trương nở/ăn mòn khung polyme (rất phổ biến ở viên cốt HPMC).
    - $n \approx 0.89$: **Vận chuyển Case-II (*Zero-Order Release*)**, tốc độ giải phóng hằng định theo bậc 0 do sự giãn mạch polyme quyết định.
    - $n > 0.89$: **Super Case-II Transport**, khung kiểm soát giải phóng bị rã hoặc trương nở gia tốc.
"""
        )

    with st.expander("4. Câu hỏi Gợi ý, Chủ đề Tự tìm hiểu & Tự học (Guided Inquiry & PhD Self-Study)", expanded=is_fullscreen):
        st.markdown(
            r"""
- **❓ Câu hỏi Thảo luận & Tư duy Phản biện (Dành cho Nghiên cứu sinh):**
  1. *Tại sao giả thiết cơ chế của phương trình Korsmeyer-Peppas ($F_{diss} = k_{KP} \cdot t^n$) và Higuchi ($k_H \sqrt{t}$) chỉ nghiệm đúng về mặt vật lý trong giai đoạn đầu khi $F_{diss}(t) \le 60\%$? Điều gì xảy ra với đạo hàm tốc độ giải phóng $dF_{diss}/dt$ khi ngoại suy các hàm không tiệm cận này sang thời gian dài ở Phân hệ 5?*
  2. *Giữa việc chọn một mô hình tham số trơn (như Weibull hoặc Hill) và thuật toán Nội suy Đơn điệu Từng khúc PCHIP ở Phân hệ 3 để truyền sang Phân hệ 4, lựa chọn nào có lợi thế hơn khi đường cong hòa tan có pha trễ (*Lag Phase*) hoặc hai pha giải phóng (*Biphasic Release*)?*
  3. *Tại sao số mũ giới hạn phân biệt cơ chế Fickian và Case-II của Korsmeyer-Peppas lại thay đổi theo hình học dạng bào chế (màng phẳng: $0.50$ và $1.00$; hình trụ: $0.45$ và $0.89$; hình cầu/vi cầu: $0.43$ và $0.85$)?*
- **🔬 Chủ đề Tự tìm hiểu & Nghiên cứu Chuyên sâu:**
  - **Phương trình Peppas-Sahlin (1989) ($F = k_1 t^m + k_2 t^{2m}$):** Định lượng tỷ lệ phần trăm đóng góp của cơ chế khuếch tán Fickian ($k_1 t^m$) so với cơ chế giãn mạch/ăn mòn polyme Case-II ($k_2 t^{2m}$) theo thời gian.
  - **Phương pháp Thử Hòa tan Tương thích Sinh lý (*Biorelevant Dissolution Testing*):** Vai trò của muối mật, lecithin (môi trường FaSSIF, FeSSIF) và thiết bị dòng chảy qua buồng (USP Apparatus 4 / Flow-Through Cell) trong việc thiết lập khả năng phân biệt sinh học cho dược chất nhóm II theo BCS.
  - **Mối liên hệ Toán học giữa Tham số Weibull ($\alpha, \beta$) và Cơ chế Khuếch tán Thực nghiệm:** Nghiên cứu của Papadopoulou et al. (2006) liên kết hệ số hình dạng $\beta$ với số mũ khuếch tán $n$.
"""
        )

    with st.expander("5. Thuật ngữ Chuyên ngành (Bilingual Glossary)", expanded=is_fullscreen):
        st.markdown(
            r"""
- **Điều kiện Điểm chìm (*Sink Condition*):** Điều kiện thử hòa tan trong đó thể tích môi trường lớn gấp ít nhất $3 - 10$ lần thể tích bão hòa của dược chất (nồng độ thuốc trong cốc luôn $< 15 - 30\%$ độ tan bão hòa $C_s$), đảm bảo tốc độ hòa tan không bị chậm giả tạo do bão hòa dung dịch.
- **Khả năng Phân biệt Sinh học (*Biorelevant Discriminative Power*):** Khả năng của phương pháp thử hòa tan phát hiện được những thay đổi quan trọng về công thức/quy trình sản xuất (CMA/CPP) có ảnh hưởng thực sự đến sinh khả dụng *in vivo*.
- **Nội suy Đơn điệu Từng khúc PCHIP (*Piecewise Cubic Hermite Interpolating Polynomial*):** Thuật toán nội suy bậc ba bảo toàn tuyệt đối tính đơn điệu không giảm của dữ liệu hòa tan thực nghiệm, không bao giờ gây vọt lố (*overshooting*) vượt $100\%$ như nội suy Spline bậc ba thông thường.
- **Giải phóng Bùng phát (*Burst Release*):** Hiện tượng một lượng lớn dược chất trên bề mặt cốt giải phóng quá nhanh ngay giai đoạn đầu tiếp xúc môi trường, biểu hiện qua hệ số hình dạng Weibull $\beta < 1$.
"""
        )

    with st.expander("6. Tài liệu Tham khảo Tự học (Key References)", expanded=is_fullscreen):
        st.markdown(
            r"""
1. Moore, J. W., & Flanner, H. H. (1996). Mathematical comparison of dissolution profiles. *Pharmaceutical Technology*, 20(6), 64–74.
2. Korsmeyer, R. W., Gurny, R., Doelker, E., Buri, P., & Peppas, N. A. (1983). Mechanisms of solute release from porous hydrophilic polymers. *International Journal of Pharmaceutics*, 15(1), 25–35.
3. Costa, P., & Sousa Lobo, J. M. (2001). Modeling and comparison of dissolution profiles. *European Journal of Pharmaceutical Sciences*, 13(2), 123–133.
4. Higuchi, T. (1961). Rate of release of medicaments from ointment bases containing drugs in suspension. *Journal of Pharmaceutical Sciences*, 50(10), 874–875.
5. Langenbucher, F. (1972). Linearization of dissolution rate curves by the Weibull distribution. *Journal of Pharmacy and Pharmacology*, 24(12), 979–981.
6. Peppas, N. A., & Sahlin, J. J. (1989). A simple equation for the description of solute release. III. Coupling of diffusion and relaxation. *International Journal of Pharmaceutics*, 57(2), 169–172.
7. Niazi, S. K. (2015). *Handbook of Bioequivalence Testing* (2nd ed.). CRC Press.
8. Kanfer, I. (2017). *Bioequivalence Requirements in Various Global Jurisdictions*. Springer.
9. Nguyễn Trần Linh (2024). *Bài giảng Tương đương sinh học và tương quan in vitro – in vivo (BE & IVIVC)*. Bộ môn Công nghiệp Dược.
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
            r"""
| Thông số & Thuật ngữ (*Parameter*) | Đơn vị | Ý nghĩa Sinh dược học & Pháp quy |
| :--- | :--- | :--- |
| $t_{vitro}(p\%)$ — *In Vitro Time for $p\%$ Dissolved* | $\text{h}$ | Thời gian cần thiết để thuốc hòa tan được $p\%$ ($10\% \to 90\%$) trong cốc thử *in vitro* |
| $t_{vivo}(p\%)$ — *In Vivo Time for $p\%$ Absorbed* | $\text{h}$ | Thời gian cần thiết để cơ thể hấp thu được cùng mức $p\%$ trong đường tiêu hóa |
| $a$ — *Time-Shift / Lag Parameter* | $\text{h}$ | Độ lệch thời gian gốc (phản ánh thời gian tháo rỗng dạ dày *Gastric Emptying* hoặc pha trễ *in vivo*) |
| $b$ — *Time-Scaling Factor* | — | Tỷ số tốc độ hòa tan *in vitro* so với *in vivo* ($b > 1$: *in vivo* chậm hơn; $b = 1$: đồng tốc 1:1) |
| $\beta_1$ — *Level A Slope* | — | Độ dốc tương quan Mức A (lý tưởng $\beta_1 \approx 1.0$ và hệ số chặn $\beta_0 \approx 0\%$ sau hiệu chỉnh Levy) |
"""
        )

    with st.expander("3. Tóm tắt Lý thuyết & Tiêu chuẩn Pháp quy (Theory & Regulatory Criteria)", expanded=is_fullscreen):
        st.markdown(
            r"""
- **Nguyên lý Nền tảng của IVIVC theo Bài giảng (USP / FDA / EMA, Slide 97):**
  - $\text{Phương pháp In Vitro \& In Vivo Hợp lệ } \Longrightarrow \text{ Mô hình IVIVC Hợp lệ (Valid IVIVC)}$: Chỉ khi dữ liệu thử nghiệm hòa tan *in vitro* có tính phân biệt sinh dược học (*biorelevant*) và dữ liệu lâm sàng *in vivo* chuẩn xác thì mô hình tương quan mới có giá trị pháp lý.
- **Mối liên hệ giữa Hệ thống Phân loại Sinh dược học (BCS) và Tỷ lệ Thành công IVIVC (Amidon et al. 1995, Swarbrick 2007, Slide 99):**
  - *BCS Nhóm I (Độ tan cao, Tính thấm cao):* Dạng giải phóng kéo dài (ER) rất dễ đạt tương quan Mức A vì quá trình giải phóng dược chất khỏi viên là bước quyết định tốc độ duy nhất (*Rate-Limiting Step*).
  - *BCS Nhóm II (Độ tan thấp, Tính thấm cao):* Quá trình hòa tan quyết định tốc độ hấp thu; đạt được Mức A nếu thiết kế môi trường hòa tan có ý nghĩa sinh học (*Biorelevant Dissolution Media* như FaSSIF/FeSSIF).
  - *BCS Nhóm III (Độ tan cao, Tính thấm thấp):* Bước giới hạn là tính thấm qua màng ruột; khó thiết lập Mức A trừ khi dạng bào chế kiểm soát được thời gian lưu tại cửa sổ hấp thu.
  - *BCS Nhóm IV (Độ tan thấp, Tính thấm thấp):* Hầu như không thể thiết lập IVIVC.
- **Phân loại và Giá trị Pháp quy của 4 Mức Tương quan IVIVC theo US FDA (1997) & Slide 100:**
  1. **Mức A (*Level A Correlation*):** Tương quan điểm - điểm (*point-to-point*) giữa toàn bộ đường cong hòa tan *in vitro* và đường cong hấp thu *in vivo*. Khử tích chập tìm $\%F_{abs}(t)$ *in vivo* ($F_2$), so sánh với $\%F_{diss}(t)$ *in vitro* ($F_1$). **Đây là mức tương quan cao nhất và duy nhất cho phép dự đoán trực tiếp toàn bộ đường cong nồng độ máu $C_{plasma}(t)$** qua phép tích chập, dùng để xin miễn thử tương đương sinh học (*Biowaiver*) khi thay đổi quy mô sản xuất/thành phần tá dược (**SUPAC-MR**) và thiết lập giới hạn tiêu chuẩn hòa tan.
  2. **Mức B (*Level B Correlation*):** So sánh thời gian thống kê trung bình ($MDT_{vitro}$ với $MRT_{oral}$ hoặc $MAT_{vivo}$). **Hạn chế pháp quy:** Vì nhiều đường cong nồng độ máu có hình dạng rất khác nhau (nguy cơ quá liều $C_{max}$ hoặc thiếu liều) vẫn có thể có cùng một giá trị trung bình $MRT$, FDA **không cho phép dùng Mức B** để xin Biowaiver hay mở rộng tiêu chuẩn hòa tan.
  3. **Mức C (*Single & Multiple Level C*):**
     - *Mức C Đơn điểm (*Single Level C*):* Liên hệ $\%F_{diss}$ tại $1$ mốc thời gian với $1$ thông số PK ($C_{max}$ hoặc $AUC$). Chỉ có giá trị định hướng phát triển công thức ban đầu.
     - *Mức C Đa điểm (*Multiple Level C*):* Liên hệ $\%F_{diss}$ tại **ít nhất $3$ thời điểm** (đại diện giai đoạn đầu $\approx 25\%$, giữa $\approx 50\%$ và cuối $\ge 80\%$) với **cả $C_{max}$ và $AUC$**. Nếu đạt tiêu chuẩn dự đoán ở mọi thời điểm, Multiple Level C có thể được FDA chấp nhận để thiết lập tiêu chuẩn hòa tan.
  4. **Mức D (*Level D — Rank-Order Correlation*):** Tương quan thứ bậc bán định lượng, không dùng cho mục đích đăng ký thuốc.
- **Quy tắc Bất biến Co giãn Thời gian của FDA (*Time-Scaling Invariance Rule*):**
  - Khi sử dụng Đồ thị Levy để đồng bộ hóa thang thời gian $t_{vitro}$ và $t_{vivo}$, **hệ số tịnh tiến $a$ và hệ số co giãn $b$ bắt buộc phải không đổi (dùng chung một hàm quy đổi duy nhất) cho tất cả các công thức** (Chậm, Trung bình, Nhanh) tham gia xây dựng mô hình. Nếu mỗi công thức phải dùng một hệ số $b$ riêng biệt mới khớp được, mô hình IVIVC đó bị coi là không hợp lệ (*Invalid IVIVC*).
- **Khi nào Xuất hiện Tương quan Level A Phi tuyến (*Nonlinear Level A IVIVC*)?**
  - Theo **Polli et al. (1996)** và **Dunne et al. (1997)**, khi dược chất có **cửa sổ hấp thu hẹp (*Narrow Absorption Window*)** ở ruột non trên, hoặc khi thuốc giải phóng ở phần xa của đại tràng (*Colon*) bị giảm tính thấm màng ($P_{eff}$) hoặc thiếu dịch tiêu hóa, tốc độ hấp thu *in vivo* ở giai đoạn muộn sẽ chậm dần so với hòa tan *in vitro*, tạo ra đường cong tương quan dạng **Tiệm cận Mũ, Michaelis-Menten hoặc Sigmoid/Hill**.
"""
        )

    with st.expander("4. Câu hỏi Gợi ý, Chủ đề Tự tìm hiểu & Tự học (Guided Inquiry & PhD Self-Study)", expanded=is_fullscreen):
        st.markdown(
            r"""
- **❓ Câu hỏi Thảo luận & Tư duy Phản biện (Dành cho Nghiên cứu sinh):**
  1. *Hãy tắt/bật tùy chọn 'Đồng bộ thang thời gian qua Đồ thị Levy' ở Phân hệ 4: Tại sao khi tốc độ hòa tan in vitro nhanh gấp 2–3 lần tốc độ hấp thu in vivo ($b > 1$), nếu không qua phép quy đổi Levy thì tương quan điểm – điểm Level A bị cong phi tuyến giả tạo, nhưng sau khi hiệu chỉnh Levy lại trở về tuyến tính chuẩn?*
  2. *Vì sao US FDA (1997) quy định hệ số co giãn thời gian $b$ trên Đồ thị Levy bắt buộc phải dùng chung một giá trị duy nhất cho tất cả các công thức (Chậm, Trung bình, Nhanh)? Nếu một nghiên cứu sinh phải gán hệ số $b_k$ riêng cho từng công thức mới đạt $R^2 > 0.99$, tại sao mô hình đó lại mất hoàn toàn khả năng dự đoán cho một công thức mới ở Phân hệ 5 & 6?*
  3. *Trong những trường hợp sinh lý tiêu hóa nào (ví dụ: bão hòa chất vận chuyển hấp thu chủ động PEPT1/OATP, cửa sổ hấp thu hẹp ở tá tràng – hỗng tràng, hoặc giảm thấm tại đại tràng), phương trình tương quan Level A phi tuyến (Sigmoid/Hill hoặc Michaelis-Menten) phản ánh đúng bản chất sinh học hơn hồi quy tuyến tính?*
- **🔬 Chủ đề Tự tìm hiểu & Nghiên cứu Chuyên sâu:**
  - **Mô hình IVIVC Một bước vs. Hai bước (*One-Stage Convolution-Based vs. Two-Stage Deconvolution-Based IVIVC*):** So sánh phương pháp hai bước cổ điển (Giải chập $\to$ Hồi quy Level A) với phương pháp một bước khớp trực tiếp phương trình vi phân tích chập vào nồng độ huyết tương qua mô hình hiệu ứng hỗn hợp phi tuyến (*NONMEM / NLME*, Gaynor et al., 2008).
  - **Mối liên hệ giữa Hệ thống Phân loại Sinh dược học (BCS) / BDDCS và Khả năng Thiết lập IVIVC:** Phân tích lý do tại sao thuốc giải phóng kéo dài (ER) thuộc BCS Nhóm I và II có tỷ lệ thành công Level A cao hơn hẳn dạng giải phóng ngay (IR).
  - **Ứng dụng Pháp quy của Multiple Level C:** Điều kiện để Multiple Level C có thể thay thế Level A trong việc thiết lập giới hạn tiêu chuẩn hòa tan đa điểm.
"""
        )

    with st.expander("5. Thuật ngữ Chuyên ngành (Bilingual Glossary)", expanded=is_fullscreen):
        st.markdown(
            r"""
- **Hệ thống Phân loại Sinh dược học (*Biopharmaceutics Classification System — BCS*, Amidon 1995):**
  - *BCS Nhóm I (Độ tan cao, Tính thấm cao):* Dạng giải phóng kéo dài (ER) dễ thiết lập IVIVC Mức A nhất vì quá trình giải phóng dược chất khỏi viên là bước giới hạn tốc độ duy nhất (*Rate-Limiting Step*).
  - *BCS Nhóm II (Độ tan thấp, Tính thấm cao):* Dễ đạt IVIVC Mức A nếu môi trường thử hòa tan mô phỏng đúng dịch sinh lý đường tiêu hóa (*Biorelevant Media* như FaSSIF/FeSSIF).
- **SUPAC-MR (*Scale-Up and Postapproval Changes: Modified Release*):** Hướng dẫn của FDA cho phép dùng mô hình IVIVC đã thẩm định để phê duyệt thay đổi địa điểm sản xuất, thiết bị hoặc tỷ lệ tá dược kiểm soát giải phóng mà không cần làm lại thử nghiệm BE trên người.
- **Đồ thị Levy (*Levy Plot*):** Đồ thị biểu diễn thời gian *in vivo* cần thiết để hấp thu $p\%$ dược chất ($t_{vivo}$) theo thời gian *in vitro* cần thiết để hòa tan cùng mức $p\%$ đó ($t_{vitro}$), dùng để xác định hàm quy đổi thang thời gian (*Time-Scaling Function*).
- **Cửa sổ Hấp thu Hẹp (*Narrow Absorption Window*):** Đặc tính sinh dược học của các dược chất chỉ được hấp thu tốt tại một đoạn ngắn của ruột non trên, dẫn đến suy giảm độ dốc tương quan IVIVC ở các mốc thời gian muộn.
"""
        )

    with st.expander("6. Tài liệu Tham khảo Tự học (Key References)", expanded=is_fullscreen):
        st.markdown(
            r"""
1. Levy, G. (1964). Relationship between dissolution rate and absorption rate of different dosage forms. *Journal of Pharmaceutical Sciences*, 53(12), 1446–1450.
2. Amidon, G. L., Lennernäs, H., Shah, V. P., & Crison, J. R. (1995). A theoretical basis for a biopharmaceutic drug classification: the correlation of in vitro drug product dissolution and in vivo bioavailability. *Pharmaceutical Research*, 12(3), 413–420.
3. Polli, J. E., Crison, J. R., & Amidon, G. L. (1996). Novel approach to the analysis of in vitro–in vivo relationships. *Journal of Pharmaceutical Sciences*, 85(7), 753–760.
4. Dunne, A., O'Hara, T., & Devane, J. (1997). Level A in vivo–in vitro correlation: nonlinear models and statistical methodology. *Journal of Pharmaceutical Sciences*, 86(11), 1245–1249.
5. US FDA (1997). *Guidance for Industry: SUPAC-MR: Modified Release Solid Oral Dosage Forms — Scale-Up and Postapproval Changes: Chemistry, Manufacturing, and Controls; In Vitro Dissolution Testing and In Vivo Bioequivalence Documentation*.
6. Murthy, C. D., Sunkara, G., & Young, D. (2007). *Pharmaceutical product development: In vitro-in vivo correlation*. CRC Press.
7. Wang, Y., et al. (2009). In Vitro–In Vivo Correlation: Overall Approach and Validation. *Dissolution Technologies*, 8, 6–12.
8. Young, D. B., Devane, J. G., & Butler, J. (2013). *In vitro-in vivo correlations*. Springer Science & Business Media.
9. Nguyễn Trần Linh (2024). *Bài giảng Tương đương sinh học và tương quan in vitro – in vivo (BE & IVIVC)*. Bộ môn Công nghiệp Dược.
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
            r"""
| Thông số & Thuật ngữ (*Parameter*) | Đơn vị | Ý nghĩa Toán học & Pháp quy |
| :--- | :--- | :--- |
| $A_{abs,pred}(t)$ — *Predicted Cumulative Absorbed* | $\text{mg}$ | Tổng lượng dược chất dự đoán đã đi vào tuần hoàn chung tính đến thời điểm $t$ |
| $R_{in,pred}(t)$ — *Predicted In Vivo Input Rate* | $\text{mg/h}$ | Tốc độ hấp thu dự đoán tại thời điểm $t$ (đạo hàm bậc nhất theo thời gian của $A_{abs,pred}$) |
| $C_{pred}(t)$ — *Convolved Predicted Plasma Profile* | $\text{mg/L}$ | Đường cong nồng độ huyết tương dự đoán hoàn toàn từ dữ liệu hòa tan *in vitro* |
| $\theta_{obs}, \theta_{pred}$ — *Observed & Predicted PK Metrics* | $\text{mg/L}$ hoặc $\text{mg}\cdot\text{h/L}$ | Giá trị $C_{max}$ và $AUC_{0-t}$ tính từ dữ liệu thực nghiệm ($obs$) và từ đường cong dự đoán ($pred$) |
| $\%PE_{\theta}$ — *Absolute Percent Prediction Error* | $\%$ | Sai số phần trăm tuyệt đối giữa thông số dự đoán và thực nghiệm trên từng công thức đơn lẻ |
| $\text{Overall Mean } \%PE$ — *Overall Average %PE* | $\%$ | Sai số dự đoán tuyệt đối trung bình chung qua cả 2 thông số $C_{max}$ và $AUC_{0-t}$ (tiêu chuẩn FDA $\le 10.0\%$) |
| $\text{Bias / Signed } \%PE$ — *Mean Prediction Error (%MPE)* | $\%$ | Sai số dự đoán có dấu: giá trị dương ($>0$) chỉ xu hướng dự đoán thừa, giá trị âm ($<0$) chỉ xu hướng dự đoán thiếu |
"""
        )

    with st.expander("3. Tóm tắt Lý thuyết & Tiêu chuẩn Pháp quy (Theory & Regulatory Criteria)", expanded=is_fullscreen):
        st.markdown(
            r"""
- **Quy trình Thẩm định Toàn diện IVIVC theo Bài giảng (Wang et al., 2009 & Swarbrick 2007, Slide 101, 109):**
  - Chu trình thẩm định chuẩn gồm 5 bước khép kín: (1) Khử tích chập $C_{vivo}(t) \to \%F_{abs}(t)$, (2) Khớp mô hình tương quan Mức A (tuyến tính / phi tuyến kèm hiệu chỉnh Levy), (3) Tích chập xuôi (*Forward Convolution*) dự đoán nồng độ máu $C_{pred}(t)$, (4) Thẩm định nội (*Internal Predictability*) trên các công thức xây dựng mô hình, và (5) Thẩm định ngoại (*External Predictability*) trên công thức độc lập.
- **Tại sao Phải Thẩm định bằng $C_{max}$ và $AUC$ Dự đoán qua Tích chập chứ không chỉ dựa vào $R^2$?**
  - Một phương trình hồi quy Level A có hệ số xác định $R^2 > 0.98$ trên đồ thị $\%F_{abs}$ vs. $\%F_{diss}$ **chưa chắc đã dự đoán chính xác nồng độ đỉnh $C_{max}$**, bởi vì $C_{max}$ phụ thuộc rất nhạy vào đạo hàm tốc độ hấp thu tức thời $R_{in}(t) = dA_{abs}/dt$. Do đó, US FDA (1997) bắt buộc phải chạy tích chập để khôi phục đường cong $C_{pred}(t)$ và kiểm định sai số $\%PE$ trên $C_{max}$ và $AUC$.
- **Điều kiện Biên Vật lý tại $t = 0$ và Bảo toàn Khối lượng Hữu hạn (*Zero-Origin Finite-Volume Scheme*):**
  - Trong hồi quy tuyến tính Level A ($\%F_{abs} = \beta_0 + \beta_1 \%F_{diss}$), hệ số chặn $\beta_0 > 0$ hoặc hệ số dịch thời gian Levy $a < 0$ là sai số bù thống kê, không phải một liều tiêm tĩnh mạch Bolus tức thời tại $t = 0$. Nếu không đặt điều kiện biên vật lý $A_{abs,pred}(0) = 0$, đạo hàm số học sẽ tạo ra xung Dirac giả tạo $\beta_0 / \Delta t \to \infty$ làm vọt đỉnh $C_{max,pred}$. Hệ thống sử dụng lược đồ thể tích hữu hạn đặt gốc hấp thu tại $0$ và tính tốc độ trung bình từng bước $\Delta A / \Delta t$, đảm bảo bảo toàn tuyệt đối khối lượng và hội tụ độc lập với lưới thời gian $\Delta t$.
- **Tiêu chuẩn Chấp nhận Thẩm định Nội (*Internal Predictability Criteria* — US FDA 1997):**
  - Đánh giá khả năng mô hình dự đoán lại chính các công thức (Chậm, Trung bình, Nhanh) đã dùng để xây dựng IVIVC.
  - Mô hình **ĐẠT (*PASS*)** khi thỏa mãn đồng thời **cả 2 điều kiện** cho **cả $C_{max}$ và $AUC$**:
    1. **Sai số dự đoán trung bình qua các công thức:** $\text{Mean }\%PE \le 10.0\%$ (kèm $\text{Overall Mean }\%PE \le 10.0\%$)
    2. **Sai số dự đoán của từng công thức đơn lẻ:** Không có bất kỳ công thức nào có $\%PE > 15.0\%$
- **Tiêu chuẩn Chấp nhận Thẩm định Ngoại (*External Predictability Criteria* — US FDA 1997):**
  - Đánh giá trên **một hoặc nhiều lô/công thức độc lập (*External Test Batch*)** có tốc độ giải phóng trung gian hoặc sản xuất ở quy mô lớn hơn, **hoàn toàn không tham gia vào quá trình khớp IVIVC ở Phân hệ 4**:
    - **$\%PE \le 10.0\%$** cho cả $C_{max}$ và $AUC$: **ĐẠT (*PASS*)** — Xác lập hoàn toàn khả năng dự đoán ngoại của mô hình.
    - **$10.0\% < \%PE \le 20.0\%$**: **CHƯA KẾT LUẬN ĐƯỢC (*INCONCLUSIVE*)** — Cần thẩm định bổ sung trên các lô dữ liệu độc lập khác.
    - **$\%PE > 20.0\%$**: **KHÔNG ĐẠT (*FAIL*)** — Mô hình không có khả năng tổng quát hóa, không được dùng cho mục đích Biowaiver.
- **Khi nào Bắt buộc phải Thực hiện Thẩm định Ngoại (*When is External Validation Mandatory*)?**
  - Theo hướng dẫn của US FDA (1997), Thẩm định ngoại là **bắt buộc** trong 3 trường hợp:
    1. Thuốc thuộc nhóm có **khoảng trị liệu hẹp (*Narrow Therapeutic Index — NTI*)**;
    2. Kết quả **Thẩm định nội không đạt** đầy đủ tiêu chuẩn ($\text{Mean }\%PE > 10\%$ hoặc có công thức đơn lẻ nằm trong vùng $10 - 15\%$ cần củng cố bằng chứng);
    3. Chỉ sử dụng **2 công thức** (thay vì $\ge 3$ công thức) khi xây dựng mô hình IVIVC ban đầu.
"""
        )

    with st.expander("4. Câu hỏi Gợi ý, Chủ đề Tự tìm hiểu & Tự học (Guided Inquiry & PhD Self-Study)", expanded=is_fullscreen):
        st.markdown(
            r"""
- **❓ Câu hỏi Thảo luận & Tư duy Phản biện (Dành cho Nghiên cứu sinh):**
  1. *Tại sao trong thực hành thẩm định IVIVC, sai số dự đoán $\%PE$ của $C_{max}$ hầu như luôn lớn hơn và khó đạt ngưỡng $\le 10\%$ hơn so với $\%PE$ của $AUC_{0-t}$? Hãy giải thích dựa trên bản chất toán học của tích phân toàn cục ($AUC$) so với giá trị cực đại cục bộ ($C_{max}$).*
  2. *Hãy phân biệt ý nghĩa thống kê giữa hai chỉ số trong bảng kết quả Phân hệ 5: Sai số tuyệt đối trung bình ($\text{Mean }\%PE$ / $\%MAPE$) và Độ chệch có dấu ($\text{Bias / Signed }\%PE$). Nếu một mô hình có $\text{Mean }\%PE = 8.5\%$ nhưng $\text{Signed }\%PE = +8.5\%$ ở cả 3 công thức, điều đó cảnh báo hiện tượng gì?*
  3. *Mở bảng 'Hộp trắng Toán học (White-Box Convolution Table)' ở Phân hệ 5: Hãy giải thích cách lượng hấp thu dự đoán $A_{abs,pred}(t_i)$ và tốc độ hấp thu $R_{in,pred}(t_i)$ được rời rạc hóa để tích chập với $c_{\delta}(t)$ mà không làm thất thoát tổng liều hấp thu $D_{oral} \cdot F$.*
- **🔬 Chủ đề Tự tìm hiểu & Nghiên cứu Chuyên sâu:**
  - **Thẩm định Chéo Bỏ một Công thức (*Leave-One-Formulation-Out Cross-Validation — LOFOCV*):** Phương pháp đánh giá khả năng ngoại suy của mô hình IVIVC khi số lượng công thức thử lâm sàng hạn chế.
  - **Xử lý Điều kiện Biên tại $t = 0$ trong Tích chập Số học:** Phân tích hiện tượng xung giả tạo (*Artificial Impulse Artifact*) khi hệ số chặn hồi quy Level A $\beta_0 \neq 0$ và phương pháp bảo toàn thể tích hữu hạn.
  - **So sánh Quy định Thẩm định IVIVC giữa US FDA (1997) và EMA (2014):** Các yêu cầu bổ sung của EMA về khoảng cách tốc độ giải phóng giữa các công thức và điều kiện miễn thử lâm sàng.
"""
        )

    with st.expander("5. Thuật ngữ Chuyên ngành (Bilingual Glossary)", expanded=is_fullscreen):
        st.markdown(
            r"""
- **Tích chập Toán học (*Mathematical Convolution*, ký hiệu $*$):** Phép toán tích phân chồng chất đáp ứng xung đơn vị $c_{\delta}(t - \tau)$ theo hàm trọng số là tốc độ đầu vào $R_{in}(\tau)$ tại mọi thời điểm quá khứ $\tau \in [0, t]$.
- **Khả năng Dự đoán (*Predictability* vs. *Goodness-of-Fit*):** *Goodness-of-Fit* ($R^2, AIC$) chỉ đo mức độ khớp trên dữ liệu trung gian ($\%F_{abs}$), trong khi *Predictability* ($\%PE$) đo độ chính xác dự đoán các thông số lâm sàng quyết định tương đương sinh học ($C_{max}, AUC$).
- **Sai số Dự đoán Phần trăm Tuyệt đối (*Absolute Percent Prediction Error — $\%PE$*):** Tỷ lệ phần trăm chênh lệch tuyệt đối giữa thông số dược động học dự đoán qua tích chập và giá trị quan sát thực nghiệm: $|\theta_{obs} - \theta_{pred}| / \theta_{obs} \times 100\%$.
- **Độ chệch Dự đoán Trung bình (*Mean Prediction Error — Bias / $\%MPE$*):** Trung bình cộng của các sai số dự đoán có dấu $(\theta_{pred} - \theta_{obs})/\theta_{obs} \times 100\%$, dùng để phát hiện khuynh hướng dự đoán cao hơn (*over-prediction*) hoặc thấp hơn (*under-prediction*) một cách hệ thống.
"""
        )

    with st.expander("6. Tài liệu Tham khảo Tự học (Key References)", expanded=is_fullscreen):
        st.markdown(
            r"""
1. US FDA (1997). *Guidance for Industry: Extended Release Oral Dosage Forms: Development, Evaluation, and Application of In Vitro/In Vivo Correlations* (Section V: Evaluation of Predictability).
2. EMA (2014). *Guideline on quality of oral modified release products* (EMA/CHMP/QWP/428693/2013).
3. Gaynor, C., Dunne, A., & Davis, J. (2008). A comparison of the prediction accuracy of two IVIVC modelling techniques. *Journal of Pharmaceutical Sciences*, 97(8), 3422–3432.
4. Cardot, J. M., & Davit, B. M. (2012). In vitro–in vivo correlations: tricks and traps. *The AAPS Journal*, 14(3), 491–499.
5. Wang, Y., et al. (2009). In Vitro–In Vivo Correlation: Overall Approach and Validation. *Dissolution Technologies*, 8, 6–12.
6. Murthy, C. D., Sunkara, G., & Young, D. (2007). *Pharmaceutical product development: In vitro-in vivo correlation*. CRC Press.
7. Nguyễn Trần Linh (2024). *Bài giảng Tương đương sinh học và tương quan in vitro – in vivo (BE & IVIVC)*. Bộ môn Công nghiệp Dược.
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
            r"""
| Thông số & Thuật ngữ (*Parameter*) | Đơn vị | Ý nghĩa Lâm sàng & Kiểm soát Chất lượng |
| :--- | :--- | :--- |
| $\tau$ — *Dosing Interval* | $\text{h}$ | Khoảng cách giữa hai lần dùng thuốc liên tiếp (ví dụ $\tau = 12\text{ h}$ cho chế độ uống $2$ lần/ngày — BID) |
| $D_{load}, D_{maint}$ — *Loading & Maintenance Dose* | $\text{mg}$ | Liều tấn công ban đầu (giúp đạt nhanh nồng độ điều trị) và liều duy trì định kỳ |
| $C_{max,ss}, C_{min,ss}$ — *Steady-State Peak & Trough* | $\text{mg/L}$ | Nồng độ đỉnh và nồng độ đáy ngay trước liều kế tiếp ở trạng thái cân bằng |
| $C_{avg,ss}$ — *Average Steady-State Conc.* | $\text{mg/L}$ | Nồng độ huyết tương trung bình trong một khoảng cách liều $\tau$ ở trạng thái cân bằng |
| $\% \text{Fluctuation}$ — *Peak-to-Trough Fluctuation (PTF)* | $\%$ | Độ dao động nồng độ đỉnh – đáy (dạng bào chế giải phóng kéo dài tốt sẽ có $\% \text{Fluctuation}$ thấp) |
| $R_{ac}$ — *Accumulation Ratio / Index* | — | Mức độ tích lũy thuốc trong máu khi dùng lặp lại so với liều đầu tiên ($R_{ac} \ge 1$) |
| $MEC, MTC$ — *Min. Effective / Toxic Conc.* | $\text{mg/L}$ | Nồng độ tối thiểu có hiệu quả điều trị và nồng độ tối thiểu bắt đầu gây độc tính |
"""
        )

    with st.expander("3. Tóm tắt Lý thuyết & Tiêu chuẩn Pháp quy (Theory & Regulatory Criteria)", expanded=is_fullscreen):
        st.markdown(
            r"""
- **Bốn Trụ cột Ứng dụng Thực tiễn của Mô hình IVIVC theo Bài giảng (Slide 98, 112):**
  1. **Miễn thử sinh học (*Biowaiver*):** Dùng mô hình Level A thay thế thử nghiệm BE trên người khi thay đổi quy mô sản xuất, thiết bị, địa điểm hoặc tỷ lệ tá dược kiểm soát giải phóng theo quy chế SUPAC-MR (Level 3 Changes).
  2. **Xây dựng Tiêu chuẩn Kiểm nghiệm Độ hòa tan (*Setting Dissolution Specifications / Safe Space*):** Thiết lập dải chấp nhận độ hòa tan xuất xưởng có ý nghĩa sinh học (*Biorelevant Dissolution Limits*), đảm bảo mọi lô sản xuất nằm trong dải dung sai đều có $C_{max}$ và $AUC$ dự đoán chênh lệch $\le 20\%$.
  3. **Nghiên cứu & Phát triển Bào chế (R&D Formulation Development, Retig et al. 2008):** Hướng dẫn thiết kế công thức giải phóng biến đổi (CR/ER), tối ưu hóa tỷ lệ polyme cốt/màng bao để đường cong nồng độ máu đa liều nằm gọn trong cửa sổ trị liệu $[MEC, MTC]$, kiểm soát độ dao động $\%PTF$ và hệ số tích lũy $R_{ac}$.
  4. **Đảm bảo Chất lượng & Đánh giá Rủi ro (*Quality Assurance & Risk Assessment*):** Chứng minh cải thiện độ hòa tan, tính thấm, sinh khả dụng và tầm soát nguy cơ giải phóng ồ ạt dược chất (*Dose Dumping*).
- **Cơ sở Lý thuyết của Nguyên lý Chồng chất (*Principle of Superposition*):**
  - Khi dược chất có dược động học tuyến tính (độ thanh thải $CL$ và thể tích phân bố $V_d$ không phụ thuộc nồng độ và thời gian), nồng độ huyết tương sau khi dùng nhiều liều liên tiếp bằng tổng đại số nồng độ còn dư của các liều trước cộng với liều mới dùng.
  - Trạng thái cân bằng (*Steady State*) thường đạt được sau khoảng **$3.3 \to 5$ lần thời gian bán thải hiệu dụng ($t_{1/2,\text{eff}}$)**, khi lượng thuốc hấp thu vào trong một khoảng cách liều $\tau$ bằng đúng lượng thuốc bị thải trừ khỏi cơ thể trong khoảng thời gian đó.
- **Tối ưu hóa Cửa sổ Trị liệu (*Therapeutic Window Optimization*):**
  - Mục tiêu cốt lõi của dạng bào chế giải phóng biến đổi (*Modified-Release — MR*) là duy trì đường cong $C_{multi}(t)$ nằm gọn trong **Cửa sổ trị liệu $[MEC, MTC]$**: tránh hiện tượng vọt đỉnh (*Dose Dumping* hoặc $C_{max,ss} > MTC$ gây tác dụng phụ) và tránh tụt đáy ($C_{min,ss} < MEC$ làm mất tác dụng điều trị cuối liều).
- **Quy định của US FDA (1997) về Thiết lập Giới hạn Tiêu chuẩn Hòa tan Xuất xưởng (*Dissolution Specifications*):**
  - Nếu **không có IVIVC**, nhà sản xuất bị buộc phải đặt khoảng chấp nhận hòa tan rất hẹp (thường $\pm 10\%$ quanh đường cong trung bình của lô thử lâm sàng).
  - Nếu **đã có mô hình IVIVC Mức A đạt thẩm định**, nhà sản xuất được phép dùng phép tích chập để dự đoán đường cong nồng độ máu của **Biên trên (*Upper Specification Limit — lô giải phóng nhanh nhất cho phép*)** và **Biên dưới (*Lower Specification Limit — lô giải phóng chậm nhất cho phép*)**. Miễn là chênh lệch $C_{max}$ và $AUC$ dự đoán giữa hai biên **$\le 20\%$**, toàn bộ các lô thuốc nằm trong dải hòa tan đó đều được bảo chứng tương đương sinh học (*Biorelevant Safe Space*).
"""
        )

    with st.expander("4. Câu hỏi Gợi ý, Chủ đề Tự tìm hiểu & Tự học (Guided Inquiry & PhD Self-Study)", expanded=is_fullscreen):
        st.markdown(
            r"""
- **❓ Câu hỏi Thảo luận & Tư duy Phản biện (Dành cho Nghiên cứu sinh):**
  1. *Sử dụng thanh trượt tham số Weibull ở Mục 6.1: Khi giữ nguyên độ hòa tan cực đại $F_{max} = 99\%$ nhưng tăng hệ số tỷ lệ thời gian $\alpha$ từ $4$ lên $18$, tại sao nồng độ đỉnh đơn liều $C_{max,pred}$ giảm mạnh nhưng diện tích $AUC_{0-\infty,pred}$ gần như được bảo toàn? Khi chuyển sang chế độ Đa liều ở Mục 6.2 ($\tau = 12\text{ h}$), độ dao động đỉnh – đáy $\%\text{Fluctuation}$ và hệ số tích lũy $R_{ac}$ biến đổi ra sao?*
  2. *Tại Mục 6.3, hãy tăng dần biên độ dung sai hòa tan tự động $\pm\Delta\%$ xung quanh công thức đích: Thông số nào giữa $\Delta C_{max}\%$ và $\Delta AUC\%$ sẽ chạm trần giới hạn pháp quy $20\%$ của US FDA trước tiên? Điều đó gợi ý chiến lược kiểm soát chất lượng (QTPP / CQA) tại thời điểm lấy mẫu sớm hay muộn chặt chẽ hơn?*
  3. *Trong những trường hợp nào Nguyên lý Chồng chất Tuyến tính (*Principle of Superposition*) ở Mục 6.2 không còn nghiệm đúng (ví dụ: cảm ứng tự động enzyme CYP450, bão hòa chuyển hóa bước một qua gan hoặc thay đổi nhịp sinh học tháo rỗng dạ dày)?*
- **🔬 Chủ đề Tự tìm hiểu & Nghiên cứu Chuyên sâu:**
  - **Tiêu chuẩn Hòa tan Có Ý nghĩa Lâm sàng (*Clinically Relevant Dissolution Specifications — CRDS*, Suarez-Sharp et al., 2020):** Phương pháp tích hợp dữ liệu PK/PD và vùng an toàn sinh dược học (*Safe Space*) vào hồ sơ đăng ký thuốc theo ICH Q8/Q9/Q10.
  - **Thiết kế Thực nghiệm (*Design of Experiments — DoE*) kết hợp Mô hình IVIVC:** Xây dựng hàm mặt đáp ứng (*Response Surface Methodology*) liên kết trực tiếp tỷ lệ tá dược polyme kiểm soát giải phóng, lực dập viên với $C_{max,ss}$ và $C_{min,ss}$ dự đoán.
  - **Đánh giá Nguy cơ Giải phóng Ồ ạt do Rượu (*Alcohol-Induced Dose Dumping — AIDD*):** Các yêu cầu thử nghiệm hòa tan *in vitro* trong môi trường chứa ethanol $5\% - 40\%$ của FDA và EMA đối với dạng bào chế giải phóng kéo dài.
"""
        )

    with st.expander("5. Thuật ngữ Chuyên ngành (Bilingual Glossary)", expanded=is_fullscreen):
        st.markdown(
            r"""
- **Chất lượng dựa trên Thiết kế (*Quality by Design — QbD*, ICH Q8):** Phương pháp phát triển dược phẩm hiện đại thiết lập mối liên hệ định lượng giữa Thông số chất lượng tới hạn của nguyên liệu/quy trình (*CMA/CPP*), Hồ sơ hòa tan đích và Hiệu quả lâm sàng *in vivo*.
- **Không gian An toàn Sinh dược học (*Biopharmaceutics Safe Space*):** Vùng giới hạn của các đường cong hòa tan *in vitro* mà mọi lô thuốc nằm trong vùng này đều được chứng minh cho đáp ứng tương đương sinh học trên người.
- **Hiện tượng Giải phóng Ồ ạt (*Dose Dumping*):** Sự phá vỡ cấu trúc kiểm soát giải phóng (ví dụ do rượu hoặc pH dịch vị), làm toàn bộ liều thuốc giải phóng quá nhanh gây độc tính cấp ($C_{max} \gg MTC$).
- **Độ Dao động Đỉnh – Đáy (*Peak-to-Trough Fluctuation — $\%PTF$*):** Tỷ số giữa hiệu nồng độ đỉnh – đáy $(C_{max,ss} - C_{min,ss})$ và nồng độ trung bình $C_{avg,ss}$ ở trạng thái cân bằng, thước đo cốt lõi đánh giá hiệu quả kiểm soát giải phóng của dạng bào chế MR.
"""
        )

    with st.expander("6. Tài liệu Tham khảo Tự học (Key References)", expanded=is_fullscreen):
        st.markdown(
            r"""
1. Shargel, L., & Yu, A. B. C. (2015). *Applied Biopharmaceutics & Pharmacokinetics* (7th ed.). McGraw-Hill Education *(Chapter: Multiple-Dosage Regimens)*.
2. Suarez-Sharp, S., et al. (2020). Applications of Clinically Relevant Dissolution Testing: Workshop Summary Report. *The AAPS Journal*, 22(4), 74.
3. ICH Harmonised Tripartite Guideline (2009). *Pharmaceutical Development — Q8(R2)*. International Council for Harmonisation.
4. US FDA (1997). *Guidance for Industry: Extended Release Oral Dosage Forms: Development, Evaluation, and Application of In Vitro/In Vivo Correlations* *(Section VI: Applications of an IVIVC — Setting Dissolution Specifications)*.
5. Pepin, X. J. H., et al. (2021). Justification of drug product dissolution specifications using biopharmaceutics modeling and simulation. *Journal of Pharmaceutical Sciences*, 110(2), 555–569.
6. Retig, J., et al. (2008). Dissolution in Controlled Release Formulation Development. *Dissolution Technologies*, Feb. 2008, 6–8.
7. Murthy, C. D., Sunkara, G., & Young, D. (2007). *Pharmaceutical product development: In vitro-in vivo correlation*. CRC Press.
8. Nguyễn Trần Linh (2024). *Bài giảng Tương đương sinh học và tương quan in vitro – in vivo (BE & IVIVC)*. Bộ môn Công nghiệp Dược.
"""
        )


# ==============================================================================
# PHÂN HỆ 7: MÔ PHỎNG THỬ NGHIỆM TƯƠNG ĐƯƠNG SINH HỌC ẢO (VIRTUAL BIOEQUIVALENCE - VBE)
# ==============================================================================
def _render_tab7_help(is_fullscreen: bool = False) -> None:
    with st.expander("1. Sơ đồ Minh họa & Kiến trúc 7 Bước VBE (Visual Diagrams)", expanded=True):
        st.markdown(get_ivivc_pipeline_svg(), unsafe_allow_html=True)
        st.markdown(
            r"""
**Kiến trúc Quy trình 7 Bước Thử nghiệm Tương đương Sinh học Ảo (*7-Step Virtual Bioequivalence Workflow*):**
1. **Bước 1 (*Dissolution Data Integrity*):** Kiểm tra tính hợp lệ của dữ liệu hòa tan thực nghiệm (`Mean %`, `CV %`, `n`) của **Thuốc Đối chiếu (*Reference — R*)** và **Thuốc Thử nghiệm (*Test — T*)**.
2. **Bước 2 (*Regulatory $f_1/f_2$ & Bootstrap $f_2$*):** Đánh giá tương đồng hòa tan *in vitro* theo khung pháp quy **US FDA** hoặc **EMA** (tự động kích hoạt *Bootstrap $f_2$* khi $CV$ vượt ngưỡng $20\%/10\%$).
3. **Bước 3 (*6-Model Kinetic Fitting*):** Khớp độc lập đường cong hòa tan của R và T với $6$ phương trình động học có ràng buộc vật lý, lựa chọn mô hình tối ưu theo $AIC_c$.
4. **Bước 4 (*Clinical Trial Design & Variance Segregation*):** Thiết kế sơ đồ phân bổ ngẫu nhiên (*2x2 Crossover, Parallel, 3-Way Partial Replicate, 4-Way Full Replicate*) và tách biệt $3$ nguồn biến thiên (*In Vitro Tablet-to-Tablet CV*, *Inter-Subject BSV*, *Intra-Subject WSV*).
5. **Bước 5 (*Individual Convolution Engine*):** Sinh quỹ đạo hòa tan từng viên thuốc cá thể $\to$ Chiếu qua mô hình **Level A IVIVC** đã khóa ở Phân hệ 4 $\to$ Tích chập với hàm đáp ứng xung cá thể $c_{\delta,i,p}(t)$ $\to$ Cộng nhiễu định lượng sinh học và lọc ngưỡng $LLOQ$.
6. **Bước 6 (*Subject-Level NCA*):** Phân tích không ngăn (*Linear-Up / Log-Down*) độc lập cho từng hồ sơ `Trial × Subject × Period × Treatment` để trích xuất $C_{max}, T_{max}, AUC_{0-t}, AUC_{0-\infty}, \lambda_z$.
7. **Bước 7 (*Regulatory BE Statistics & Monte Carlo $P(\text{BE})$*):** Thực hiện kiểm định **TOST 90% CI** trên thang lôgarit tự nhiên, đánh giá **Average BE / NTI / EMA ABEL / US FDA RSABE** và ước lượng xác suất thành công $P(\text{BE})$.
"""
        )

    with st.expander("2. Phương trình Toán học & Giải thích Biến số (Equations & Nomenclature)", expanded=True):
        st.markdown("**1. Phân tách Phương sai Lôgarit Tự nhiên & Cá thể hóa Thông số PK (*Lognormal Variance Segregation*):**")
        st.latex(r"\sigma_{BSV}^2 = \ln\left(1 + \left(\frac{CV_{inter}\%}{100}\right)^2\right) \quad ; \quad \sigma_{WSV,tot}^2 = \ln\left(1 + \left(\frac{CV_{intra}\%}{100}\right)^2\right)")
        st.latex(r"\sigma_{WSV,sys}^2 = \max\left(\sigma_{WSV,tot}^2 - \sigma_{diss}^2,\; 0.0001\right) \quad \Longrightarrow \quad \theta_{i,p} = \theta_{pop} \cdot \exp\left(\eta_i + \kappa_{i,p}\right)")
        st.caption(r"Trong đó $\eta_i \sim \mathcal{N}(0, \sigma_{BSV}^2)$ cố định theo người tình nguyện $i$, còn $\kappa_{i,p} \sim \mathcal{N}(0, \sigma_{WSV,sys}^2)$ thay đổi theo từng giai đoạn $p$.")

        st.markdown(r"**2. Hai Kiểm định Một Phía (*Two One-Sided Tests — TOST*, Schuirmann 1987) trên Thang Lôgarit ($Y = \ln(\theta)$):**")
        st.latex(r"H_0: \mu_T - \mu_R \le \ln(0.80) \;\text{ hoặc }\; \mu_T - \mu_R \ge \ln(1.25) \quad \text{vs.} \quad H_1: \ln(0.80) < \mu_T - \mu_R < \ln(1.25)")
        st.latex(r"\text{GMR (\%)} = 100 \times \exp\left(\hat{\Delta}_{T-R}\right) \quad ; \quad 90\%\text{ CI (\%)} = 100 \times \exp\left(\hat{\Delta}_{T-R} \pm t_{0.05, df} \cdot SE_{\Delta}\right)")

        st.markdown(r"**3. Mở rộng Giới hạn cho Thuốc Biến thiên Cao (*Highly Variable Drugs — HVD*, $CV_{WR} > 30\%$ trên Thiết kế Lặp lại):**")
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
            r"""
| Thông số & Thuật ngữ (*Parameter*) | Đơn vị | Ý nghĩa Thống kê Sinh học & Lâm sàng |
| :--- | :--- | :--- |
| $\eta_i$ — *Between-Subject Variability (BSV)* | Thang $\ln$ | Độ lệch ngẫu nhiên liên cá thể (bị triệt tiêu hoàn toàn trong thiết kế chéo *Crossover* khi so sánh nội cá thể) |
| $\kappa_{i,p}$ — *Within-Subject Variability (WSV / IOV)* | Thang $\ln$ | Độ lệch ngẫu nhiên nội cá thể giữa các giai đoạn (quyết định trực tiếp sai số chuẩn $SE_{\Delta}$ và độ rộng $90\%\text{ CI}$) |
| $\text{GMR}$ — *Geometric Mean Ratio (T/R)* | $\%$ | Tỷ số trung bình hình học giữa thuốc Thử nghiệm (T) và thuốc Đối chiếu (R) |
| $s_{WR}, CV_{WR}$ — *Within-Subject Reference SD & CV* | Thang $\ln$, $\%$ | Độ lệch chuẩn và hệ số biến thiên nội cá thể của riêng thuốc Đối chiếu (R), tính từ các cá thể dùng lặp lại R ($R_1, R_2$) |
| $LLOQ / BLQ$ — *Lower Limit of Quantification* | $\text{mg/L}$ | Giới hạn định lượng dưới của phương pháp phân tích sinh học (nồng độ $< LLOQ$ được gán $0$ theo quy tắc chuẩn) |
| $P(\text{BE})$ — *Probability of Bioequivalence* | $\%$ | Tỷ lệ phần trăm số thử nghiệm lâm sàng ảo đạt đồng thời tất cả các tiêu chí chính trên tổng số thử nghiệm hợp lệ |
| $CV_{intra}$ — *Intra-Subject Variability* | $\%$ | Hệ số biến thiên nội cá thể tính từ phương sai sai số dư của mô hình ANOVA ($MS_{res}$) |
| $CV_{inter}$ — *Inter-Subject Variability* | $\%$ | Hệ số biến thiên giữa các cá thể tính từ thành phần phương sai lồng $MS_{subj(seq)}$ |
| $\text{Power}_{TOST}$ — *Statistical Power of TOST* | $\%$ | Lực thống kê của phép thử hai kiểm định một phía (yêu cầu chuẩn $\ge 80.0\%$) |
| $\hat{\Delta}_{HL}$ — *Hodges-Lehmann Estimator* | $\text{h}$ | Ước lượng điểm phi tham số cho độ dịch chuyển trung vị thời gian đạt đỉnh $T_{max}$ |
| $r_i$ — *Studentized Residual* | — | Phần dư chuẩn hóa ngoại hóa, dùng nhận diện sai số thô khi $|r_i| > 3.0$ |
"""
        )

    with st.expander("3. Tóm tắt Lý thuyết & Tiêu chuẩn Pháp quy (US FDA / EMA / ICH M13A)", expanded=is_fullscreen):
        st.markdown(
            r"""
- **Khái niệm Cốt lõi & Tiêu chuẩn Lựa chọn Thuốc Đối chứng theo Bài giảng (Slides 16–24):**
  - *Thuốc Generic vs Thuốc Phát minh (Innovator) vs Thuốc Đối chứng (Comparator/Reference):* Thuốc đối chứng là thuốc phát minh hoặc thuốc đã cấp phép với đầy đủ dữ liệu an toàn, hiệu quả dùng làm chuẩn đối chiếu.
  - *Tương đương bào chế (*Pharmaceutical Equivalence*) vs Thế phẩm bào chế (*Pharmaceutical Alternatives*):* Cùng dược chất, cùng hàm lượng (mol), cùng dạng bào chế và đường dùng; thế phẩm khác nhau về dạng muối/este, hàm lượng hoặc dạng bào chế.
  - *Tiêu chuẩn lựa chọn thuốc đối chứng:* Ưu tiên danh mục Biệt dược gốc của Bộ Y tế Việt Nam, danh mục WHO Comparator List hoặc FDA Orange Book. Chênh lệch hàm lượng định lượng giữa thuốc Thử (T) và thuốc Đối chứng (R) không được vượt quá $5\%$ ($\le 5\%$).
- **Thiết kế Nghiên cứu Lâm sàng Chuyên biệt cho từng Dạng Thuốc (Slides 25–28):**
  - *Thuốc MR (Giải phóng biến đổi):* Bắt buộc thực hiện ở cả 2 tình trạng **ĐÓI** và **NO** (do thức ăn ảnh hưởng mạnh tới thời gian lưu dạ dày và tương tác với khung polyme kiểm soát giải phóng).
  - *Thuốc IR (Giải phóng ngay):* Thực hiện ở tình trạng ĐÓI (trừ trường hợp thức ăn làm tăng hấp thu hoặc nhãn thuốc yêu cầu dùng sau ăn).
  - *Khoảng cách giữa các giai đoạn (Washout Period):* Bắt buộc $\ge 5 \times t_{1/2}$ để đảm bảo nồng độ thuốc của giai đoạn 1 đào thải $> 97\%$.
  - *Thiết kế song song (*Parallel*):* Bắt buộc cho thuốc có $t_{1/2}$ rất dài để tránh thời gian thử nghiệm kéo dài.
  - *Thiết kế lặp lại (*Replicate*):* Dành riêng cho thuốc dao động lớn (HVD) và thuốc có khoảng trị liệu hẹp (NTID).
- **Yêu cầu Thẩm định Phân tích Sinh học & Quy định Đồng phân Đối quang (Slides 30–32):**
  - Giới hạn định lượng dưới $LLOQ \le \frac{1}{20} \times C_{max}$ ($5\%$ của $C_{max}$).
  - Báo cáo phải nộp tối thiểu **$20\%$ sắc ký đồ đại diện** của các đối tượng tình nguyện.
  - *Quy định về Đồng phân đối quang (EMA & FDA):* Thường chỉ cần đo hỗn hợp racemic bằng phương pháp không quang học (*achiral assay*). Chỉ bắt buộc phân tích từng enantiomer riêng lẻ (*chiral assay*) khi: hai đồng phân có DĐH khác nhau, DLS khác nhau, hoạt tính chủ yếu thuộc đồng phân thiểu số (minor enantiomer) và có sự hấp thu phi tuyến làm thay đổi tỷ lệ nồng độ hai đồng phân theo tốc độ giải phóng.
- **Tiêu chuẩn Loại bỏ Đối tượng Ngoại lai theo Hướng dẫn EMA (Slide 36):**
  - Đối tượng có $AUC < 5\%$ so với AUC trung bình của thuốc Đối chiếu (R).
  - Đối tượng có nồng độ trước khi dùng thuốc (*non-zero baseline*) $> 5\% C_{max}$.
- **Khung Phân tích Thống kê ABE theo Bài giảng & Phoenix WinNonlin (Slides 71–76):**
  - *Khung EMA:* Mô hình hiệu ứng cố định (*Fixed Effects*): `Sequence + Formulation + Period + Subject(Sequence)`, không có hiệu ứng ngẫu nhiên; tính thủ công $CV_{intra}$ từ phương sai sai số dư $MS_{res}$; không so sánh $AUC_{0-\infty}$, so sánh $T_{max}$ phi tham số (nếu có ý nghĩa lâm sàng).
  - *Khung US FDA:* Mô hình hiệu ứng hỗn hợp: Fixed effects `Sequence + Formulation + Period`, Random effects `Subject(Sequence)` với Variance Components; tự động tính $CV$; bắt buộc so sánh $C_{max}, AUC_{0-t}, AUC_{0-\infty}$; không so sánh $T_{max}$.
- **So sánh Thống kê Phi tham số cho $T_{max}$ (Slide 94):**
  - Thiết kế song song: Kiểm định tổng hạng Wilcoxon (*Wilcoxon Rank-Sum / Mann-Whitney U*).
  - Thiết kế chéo $2 \times 2$: Kiểm định dấu xếp hạng Wilcoxon (*Wilcoxon Signed-Rank Test*) hoặc phân tích hạng theo thời kỳ (*Koch's Non-parametric Rank Analysis*) bằng Phoenix WinNonlin Crossover Object.
  - Thiết kế lặp lại: US FDA khuyến nghị dùng **Partial AUC** (cắt tại trung vị $T_{max}$ của thuốc R) hoặc gói R `ARTool` (Aligned Rank Transform).
- **Thiết kế Thích ứng Hai Giai đoạn (*Two-Stage Adaptive Design*, Slide 38):**
  - Giai đoạn 1: Nếu $Power_{TOST} < 80\%$, cho phép chuyển sang Giai đoạn 2 bổ sung số lượng người tình nguyện.
  - Để bảo toàn sai số loại I ($\alpha = 0.05$), khoảng tin cậy ở cả 2 giai đoạn được tính ở mức **$94.12\% \text{ CI}$** ($\alpha = 0.0294$) bằng thuật toán chuẩn trong R package `Power2Stage`.
- **Population Bioequivalence (PBE) & Individual Bioequivalence (IBE) (Slides 89–93):**
  - *PBE (Tương đương Quần thể):* Đánh giá tổng dao động trong quần thể, liên quan đến **khả năng kê đơn lần đầu (*Prescribability*)**.
  - *IBE (Tương đương Cá thể):* Đánh giá biến thiên nội cá thể và tương tác cá thể - công thức ($\sigma_D^2$), liên quan đến **khả năng chuyển đổi/thay thế thuốc đang điều trị (*Switchability*)**.
  - Phân loại scaling: *Reference scaling*, *Constant scaling*, và *Mixed scaling*.
- **Lựa chọn Số Thời điểm Cuối Tính $\lambda_z$ Thông minh (*Smart $\lambda_z$ Selection*):**
  - Trong phân tích Dược động học Không ngăn (NCA), hằng số tốc độ thải trừ pha cuối $\lambda_z$ quyết định trực tiếp diện tích ngoại suy $AUC_{0-\infty} = AUC_{0-t} + C_{last}/\lambda_z$ và thời gian bán thải $t_{1/2} = \ln(2)/\lambda_z$.
  - Theo tiêu chuẩn **EMA** và **Phoenix WinNonlin**, không được cố định số điểm thải trừ một cách chủ quan. Thuật toán thông minh tự động rà soát mọi tổ hợp $k \ge 3$ điểm sau $T_{max}$, tính toán hồi quy $\ln(C)$ theo $t$, và lựa chọn khoảng thời gian tối đa hóa hệ số xác định hiệu chỉnh $R^2_{adj} = 1 - (1 - R^2)\frac{k-1}{k-2}$ kèm tối thiểu hóa tiêu chuẩn thông tin Akaike ($AIC = k \ln(SSR/k) + 4$).
- **Quy tắc Xử lý Sai số Thô & Phân tích Độ nhạy theo Hướng dẫn EMA (Section 4.1.10):**
  - Hướng dẫn **EMA (CPMP/EWP/QWP/1401/98 Rev. 1)** và **US FDA** quy định: Đánh giá tương đương sinh học chính thức bắt buộc phải dựa trên **toàn bộ đối tượng tình nguyện hoàn thành nghiên cứu**. Cơ quan quản lý **nghiêm cấm loại bỏ điểm ngoại lai** trừ khi có lý do lâm sàng hoặc kỹ thuật được tài liệu hóa trước (ví dụ nôn mửa trong thời gian hấp thu thuốc, sai sót phân tích sinh học).
  - Phương pháp pháp quy chuẩn là: (1) Nhận diện điểm nghi ngờ ngoại lai qua **Phần dư chuẩn hóa ngoại hóa (*Studentized Residuals* $|r| > 3.0$)** và **Hàng rào Khoảng tứ phân vị Tukey ($3.0 \times IQR$)**, (2) Thực hiện **Phân tích Độ nhạy (*Sensitivity Analysis*)** đối chiếu song song kết quả khi có và khi loại trừ đối tượng này để chứng minh kết luận nghiên cứu không bị xoay chuyển (robust).
- **Tại sao $f_2 \ge 50$ Không Đồng nghĩa Tự động với Tương đương Sinh học (*In Vitro Similarity $\neq$ In Vivo BE*)?**
  - Hệ số $f_2$ chỉ đánh giá sai khác trung bình toàn cục trên đường cong hòa tan *in vitro*. Hai công thức có $f_2 = 52$ vẫn có thể khác nhau về tốc độ giải phóng ở giờ đầu tiên, dẫn đến chênh lệch $C_{max}$ vượt ngoài khoảng $80.00\% - 125.00\%$ nếu thuốc có thời gian bán thải ngắn hoặc biến thiên nội cá thể lớn. Ngược lại, hai công thức có $f_2 = 46$ ($< 50$) vẫn có thể đạt BE hoàn toàn nếu bước hấp thu qua màng hoặc phân bố hệ thống làm đệm giảm sự khác biệt *in vitro* (*Biopharmaceutics Safe Space*).
- **Tổng hợp Tiêu chuẩn Chấp nhận Tương đương Sinh học theo Khung Pháp quy Quốc tế:**
  - **Tiêu chuẩn Trung bình Chuẩn (*Standard Average Bioequivalence — ABE*):** Khoảng tin cậy $90\%$ của tỷ số trung bình hình học ($\text{GMR}$) phải nằm hoàn toàn trong khoảng **$[80.00\%, 125.00\%]$**:
    - **Theo US FDA:** Đối với dạng **Giải phóng biến đổi (*Modified-Release — MR*)**, bắt buộc đạt đồng thời cho **cả 3 chỉ tiêu chính: $C_{max}$, $AUC_{0-t}$ và $AUC_{0-\infty}$**; đối với dạng **Giải phóng ngay (*Immediate-Release — IR* theo ICH M13A)**, hai chỉ tiêu chính là **$C_{max}$ và $AUC_{0-t}$**.
    - **Theo EMA & ICH M13A:** Bắt buộc đạt đồng thời cho **2 chỉ tiêu chính: $C_{max}$ và $AUC_{0-t}$** ($AUC_{0-\infty}$ là chỉ tiêu phụ trợ).
  - **Thuốc có Khoảng Trị liệu Hẹp (*Narrow Therapeutic Index — NTI*, ví dụ tacrolimus, warfarin, levothyroxine):**
    - **Theo EMA (Section 4.1.9):** Khoảng chấp nhận $90\%\text{ CI}$ thu hẹp nghiêm ngặt về **$[90.00\%, 111.11\%]$**.
    - **Theo US FDA (NTI RSABE trên thiết kế Replicate 4 giai đoạn):** Phải đạt đồng thời **cả 3 tiêu chuẩn**: (1) Giới hạn trên $95\%$ của tiêu chuẩn quy chiếu với $\sigma_{W0} = 0.10$ phải $\le 0$, (2) Khoảng tin cậy $90\%$ chuẩn nằm trong $[80.00\%, 125.00\%]$, và (3) Giới hạn trên $90\%$ của tỷ số độ lệch chuẩn nội cá thể $s_{WT}/s_{WR} \le 2.5$.
  - **Thuốc Biến thiên Cao (*Highly Variable Drugs — HVD*, khi $CV_{WR} > 30\%$ tức $s_{WR} \ge 0.294$ trên thiết kế Replicate):**
    - **Khung EMA (*ABEL — Average Bioequivalence with Expanding Limits*):** Chỉ cho phép mở rộng giới hạn của **$C_{max}$** theo công thức $[L, U] = \exp(\mp 0.760 \cdot s_{WR})$ (tối đa từ $69.84\%$ đến $143.19\%$ khi $CV_{WR} \ge 50\%$), kèm ràng buộc ước lượng điểm $\text{GMR} \in [80.00\%, 125.00\%]$. Chỉ tiêu $AUC_{0-t}$ **luôn giữ nguyên giới hạn $[80.00\%, 125.00\%]$**.
    - **Khung US FDA (*RSABE — Reference-Scaled Average Bioequivalence*):** Cho phép áp dụng quy chiếu phương sai (cận trên khoảng tin cậy $95\%$ theo xấp xỉ Howe $\le 0$) cho **cả $C_{max}$ và $AUC$** nếu $s_{WR} \ge 0.294$, đồng thời bắt buộc ước lượng điểm $\text{GMR} \in [80.00\%, 125.00\%]$.
"""
        )

    with st.expander("4. Câu hỏi Gợi ý, Chủ đề Tự tìm hiểu & Tự học (Guided Inquiry & PhD Self-Study)", expanded=is_fullscreen):
        st.markdown(
            r"""
- **❓ Câu hỏi Thảo luận & Tư duy Phản biện (Dành cho Nghiên cứu sinh):**
  1. *Tại sao trong phương trình mô phỏng cá thể ở Bước 4 & 5 ($\sigma_{WSV,sys}^2 = \max(\sigma_{WSV,tot}^2 - \sigma_{diss}^2, 0.0001)$), việc bật tùy chọn 'Khấu trừ phần biến thiên hòa tan khỏi tổng CV nội cá thể' lại giúp tránh sai số tính trùng lặp hai lần phương sai (*Double-Counting of Variability*)? Hãy thử tắt tùy chọn này và quan sát sự thay đổi của $CV_{intra}$ trong bảng ANOVA và xác suất $P(\text{BE})$.*
  2. *Hãy phân biệt bản chất toán học giữa **Lực thống kê mục tiêu (Target Power TOST)** tính cho từng chỉ tiêu đơn lẻ ở Bước 4 và **Xác suất thành công tổng hợp $P(\text{BE})$** ước lượng qua Monte Carlo ở Bước 7. Tại sao khi $C_{max}$ và $AUC_{0-t}$ đều có Power đơn lẻ $= 80\%$, xác suất đạt đồng thời cả hai chỉ tiêu $P(\text{BE})$ lại có thể thấp hơn $80\%$?*
  3. *Giả sử một thuốc có biến thiên nội cá thể của thuốc Đối chiếu $CV_{WR} = 38\%$ trên thiết kế 4-Period Full Replicate, trong đó $C_{max}$ có $\text{GMR} = 104\%$ (90% CI: $76\% - 134\%$) và $AUC_{0-t}$ có $\text{GMR} = 103\%$ (90% CI: $78\% - 129\%$). Tại sao thử nghiệm này có thể **ĐẠT** theo khung **US FDA (RSABE)** nhưng lại **KHÔNG ĐẠT** theo khung **EMA (ABEL)**? Hãy kiểm chứng bằng cách chuyển đổi chế độ pháp quy ở Bước 7.*
  4. *Vì sao trong bảng ANOVA của thiết kế chéo $2 \times 2$, hiệu ứng Trình tự (*Sequence Effect*) phải được kiểm định F thông qua Trung bình bình phương của Cá thể lồng trong Trình tự $MS_{\text{Subj(Seq)}}$, trong khi hiệu ứng Thời kỳ (*Period*) và Chế phẩm (*Treatment*) lại được kiểm định qua phương sai sai số dư nội cá thể $MS_{\text{res}}$?*
- **🔬 Chủ đề Tự tìm hiểu & Nghiên cứu Chuyên sâu:**
  - **Xấp xỉ Howe – Cornish-Fisher (Howe 1974) cho Cận trên 95% của Tiêu chuẩn RSABE & NTI (US FDA):** Cách xây dựng khoảng tin cậy chính xác cho tổ hợp tuyến tính các thành phần phương sai $\eta = (\bar{Y}_T - \bar{Y}_R)^2 - \theta_s s_{WR}^2 \le 0$.
  - **Ước lượng Bootstrap Phi tham số và Hệ số $E(f_2)$ (Shah et al., 1998; Hướng dẫn EMA/FDA):** Cơ sở lý thuyết của khoảng tin cậy phân vị thứ 5 (*5th Percentile Bootstrap CI*) có hiệu chỉnh độ chệch khi $CV$ hòa tan vượt ngưỡng $20\%/10\%$.
  - **Thử nghiệm Tương đương Sinh học Ảo dựa trên Mô hình Sinh lý (PBPK-Based Virtual Bioequivalence):** Xu hướng pháp quy hiện đại của US FDA và EMA trong việc kết hợp biến thiên sinh lý quần thể (pH dạ dày, thời gian vận chuyển ruột, biểu hiện enzyme CYP3A4) với biến thiên bào chế để xin miễn thử lâm sàng (*Model-Integrated Evidence — MIE*).
"""
        )

    with st.expander("5. Thuật ngữ Chuyên ngành (Bilingual Glossary)", expanded=is_fullscreen):
        st.markdown(
            r"""
- **Thời gian Nghỉ Rửa thuốc (*Washout Period*):** Khoảng thời gian nghỉ giữa hai giai đoạn dùng thuốc trong thiết kế chéo, phải dài **tối thiểu gấp $5$ lần thời gian bán thải pha cuối ($\ge 5 \times t_{1/2,\lambda_z}$)** để nồng độ thuốc của giai đoạn 1 thải trừ $> 97\%$, ngăn ngừa hiệu ứng mang sang (*Carryover Effect*).
- **Khấu trừ Phương sai Hòa tan (*Dissolution Variance Deduction*):** Khi mô phỏng cá thể đã đưa biến thiên giữa các viên thuốc (*tablet-to-tablet dissolution CV*) vào bước tích chập, phần phương sai này được khấu trừ khỏi tổng phương sai nội cá thể quan sát ($\sigma_{WSV,sys}^2 = \sigma_{WSV,tot}^2 - \sigma_{diss}^2$) để tránh **tính trùng lặp hai lần biến thiên (*Double-Counting of Variability*)**.
- **Khoảng Tin cậy Wilson cho Xác suất $P(\text{BE})$ (*Wilson Score 95% Confidence Interval*):** Phương pháp thống kê chính xác dùng để ước lượng khoảng tin cậy $95\%$ của tỷ lệ thành công nhị thức $k/N_{trials}$ ngay cả khi số lượng thử nghiệm ảo nhỏ hoặc $P(\text{BE})$ tiến sát $0\%$ hay $100\%$.
- **Hai Kiểm định Một Phía (*Two One-Sided Tests — TOST*, Schuirmann 1987):** Quy trình kiểm định thống kê tương đương sinh học chuẩn quốc tế với mức ý nghĩa $\alpha = 0.05$ cho mỗi phía, tương đương về mặt toán học với việc kiểm tra khoảng tin cậy $90\%$ ($1 - 2\alpha$) của tỷ số GMR nằm gọn trong giới hạn chấp nhận $[\theta_1, \theta_2]$.
- **Tương đương Sinh học Trung bình Quy chiếu Tham chiếu (*Reference-Scaled Average Bioequivalence — RSABE*):** Phương pháp thống kê của US FDA tự động co giãn giới hạn chấp nhận tương đương sinh học theo phương sai nội cá thể của thuốc đối chiếu ($s_{WR}^2$) đối với thuốc biến thiên cao (HVD) hoặc thuốc khoảng trị liệu hẹp (NTI).
"""
        )

    with st.expander("6. Tài liệu Tham khảo Tự học (Key References)", expanded=is_fullscreen):
        st.markdown(
            r"""
1. ICH Harmonised Guideline (2024). *Bioequivalence for Immediate-Release Solid Oral Dosage Forms — M13A*. International Council for Harmonisation.
2. US FDA (2021). *Guidance for Industry: Bioequivalence Studies With Pharmacokinetic Endpoints for Drugs Submitted Under an ANDA*. Center for Drug Evaluation and Research (CDER).
3. EMA (2010). *Guideline on the Investigation of Bioequivalence* (CPMP/EWP/QWP/1401/98 Rev. 1/ Corr **). European Medicines Agency.
4. Schuirmann, D. J. (1987). A comparison of the two one-sided tests procedure and the power approach for assessing the equivalence of average bioavailability. *Journal of Pharmacokinetics and Biopharmaceutics*, 15(6), 657–680.
5. Tothfalusi, L., & Endrenyi, L. (2016). Algorithms for evaluating reference scaled average bioequivalence: power, bias, and consumer risk. *Statistics in Medicine*, 35(16), 2790–2805.
6. Phillips, K. E. (1990). Power of the two one-sided tests procedure in bioequivalence. *Journal of Pharmacokinetics and Biopharmaceutics*, 18(2), 137–144.
7. Chow, S. C., & Liu, J. P. (2008). *Design and Analysis of Bioavailability and Bioequivalence Studies* (3rd ed.). Chapman and Hall/CRC.
8. Hodges, J. L., & Lehmann, E. L. (1963). Estimates of location based on rank tests. *The Annals of Mathematical Statistics*, 34(2), 598–611.
9. Shah, V. P., Tsong, Y., Sathe, P., & Liu, J. P. (1998). In vitro dissolution profile comparison—statistics and analysis of the similarity factor, f2. *Pharmaceutical Research*, 15(6), 889–896.
10. Kanfer, I. (2017). *Bioequivalence Requirements in Various Global Jurisdictions*. Springer.
11. Lawrence, X. Y., & Li, B. V. (2014). *FDA Bioequivalence Standards*. Springer.
12. Niazi, S. K. (2015). *Handbook of Bioequivalence Testing* (2nd ed.). CRC Press.
13. Schütz, H. *Tài liệu chuyên đề và khóa đào tạo Phân tích Tương đương sinh học* (Tác giả R package PowerTOST & Power2Stage).
14. Nguyễn Trần Linh (2024). *Bài giảng Tương đương sinh học và tương quan in vitro – in vivo (BE & IVIVC)*. Bộ môn Công nghiệp Dược.
"""
        )
