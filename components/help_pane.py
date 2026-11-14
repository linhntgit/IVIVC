"""
Bảng Trợ giúp Ngữ cảnh Bên phải (Context-Aware Right Side Pane).
Tự động thay đổi nội dung theo Phân hệ (Phân hệ 1 -> Phân hệ 7) và Mô hình/Phương pháp người dùng đang chọn.
Được thiết kế như một Cẩm nang Nghiên cứu & Bài giảng Chuyên sâu dành cho Nghiên cứu sinh (PhD / Doctoral Candidates)
với hệ thống thuật ngữ song ngữ Việt - Anh chuẩn quốc tế, bao gồm:
- Banner Ngữ cảnh Động (Live Context-Aware Diagnostic Banner) kết nối trực tiếp với st.session_state
- 6 mục con chuẩn ở mỗi phân hệ:
  1. Hướng dẫn thao tác (Operational Guide & Practical SOP).
  2. Tóm tắt lý thuyết (sơ đồ minh họa nếu cần) và tiêu chuẩn pháp quy (Theory, Diagrams & Regulatory Standards).
  3. Phương trình toán học và giải thích biến số (Mathematical Equations & Parameter Nomenclature).
  4. Thuật ngữ (UI-Mapped Bilingual Technical Glossary).
  5. Câu hỏi gợi ý và chủ đề tự học (Inquiry-Based Questions & Doctoral Self-Study Topics).
  6. Tài liệu tham khảo (Authoritative Academic & Regulatory References).
"""

import ast
from functools import lru_cache
from pathlib import Path

import streamlit as st
from components.math_display import format_katex_math_symbols, normalize_math_for_search
from components.svg_diagrams import (
    get_compartment_svg,
    get_pk_curve_svg,
    get_lti_deconvolution_svg,
    get_ivivc_pipeline_svg,
)
from components.tab1_help_content import (
    get_tab1_full_search_corpus,
    render_tab1_live_diagnostics_banner,
    render_tab1_navigation_banner,
    render_tab1_section_overview_and_sop,
    render_tab1_section_theory_and_diagrams,
    render_tab1_section_equations,
    render_tab1_section_glossary,
    render_tab1_section_questions_and_self_learning,
    render_tab1_section_references,
)
from components.tab2_help_content import (
    get_tab2_full_search_corpus,
    render_tab2_live_diagnostics_banner,
    render_tab2_navigation_banner,
    render_tab2_section_overview_and_sop,
    render_tab2_section_theory_and_diagrams,
    render_tab2_section_equations,
    render_tab2_section_glossary,
    render_tab2_section_questions_and_self_learning,
    render_tab2_section_references,
)
from components.tab3_help_content import (
    get_tab3_full_search_corpus,
    render_tab3_live_diagnostics_banner,
    render_tab3_navigation_banner,
    render_tab3_section_overview_and_sop,
    render_tab3_section_theory_and_diagrams,
    render_tab3_section_equations,
    render_tab3_section_glossary,
    render_tab3_section_questions_and_self_learning,
    render_tab3_section_references,
)
from components.tab4_help_content import (
    get_tab4_full_search_corpus,
    render_tab4_live_diagnostics_banner,
    render_tab4_navigation_banner,
    render_tab4_section_overview_and_sop,
    render_tab4_section_theory_and_diagrams,
    render_tab4_section_equations,
    render_tab4_section_glossary,
    render_tab4_section_questions_and_self_learning,
    render_tab4_section_references,
)
from components.tab5_help_content import (
    get_tab5_full_search_corpus,
    render_tab5_live_diagnostics_banner,
    render_tab5_navigation_banner,
    render_tab5_section_overview_and_sop,
    render_tab5_section_theory_and_diagrams,
    render_tab5_section_equations,
    render_tab5_section_glossary,
    render_tab5_section_questions_and_self_learning,
    render_tab5_section_references,
)
from components.tab6_help_content import (
    get_tab6_full_search_corpus,
    render_tab6_live_diagnostics_banner,
    render_tab6_navigation_banner,
    render_tab6_section_overview_and_sop,
    render_tab6_section_theory_and_diagrams,
    render_tab6_section_equations,
    render_tab6_section_glossary,
    render_tab6_section_questions_and_self_learning,
    render_tab6_section_references,
)
from components.tab7_help_content import (
    get_tab7_full_search_corpus,
    render_tab7_live_diagnostics_banner,
    render_tab7_navigation_banner,
    render_tab7_section_overview_and_sop,
    render_tab7_section_theory_and_diagrams,
    render_tab7_section_equations,
    render_tab7_section_glossary,
    render_tab7_section_questions_and_self_learning,
    render_tab7_section_references,
)
from components.unified_glossary import render_unified_glossary_browser
from core.unit_converter import get_unit_conversion_info


HELP_TOPICS = (
    (
        "Phân hệ 1",
        "PK tĩnh mạch, mô hình ngăn, UIR, IV bolus, infusion",
        "liều, truyền tĩnh mạch, clearance, thể tích phân bố, k10, k12, k21, k13, k31, Vc, Vp, Vdss, WSS, AIC, BIC, R2_adj",
    ),
    (
        "Phân hệ 2",
        "PK đường uống, NCA, giải chập (deconvolution)",
        "AUC, AUMC, MRT, MAT, Cmax, Tmax, Tlag, lambda_z, tikhonov, Wagner-Nelson, Loo-Riegelman, Proost, Volterra, F, F_abs, Rin",
    ),
    (
        "Phân hệ 3",
        "Động học hòa tan in vitro, MDT, Weibull, Hill",
        "dissolution, kinetics, fitting, Korsmeyer-Peppas, Higuchi, Makoid-Banakar, AICc, RMSE, ABC, PCHIP, MDT_vitro",
    ),
    (
        "Phân hệ 4",
        "IVIVC mức A, B, C, D, Levy scaling",
        "tương quan, hiệu chỉnh, fraction absorbed, correlation, Levy plot, Michaelis-Menten, Sigmoid, Spearman, Kendall, SUPAC-MR",
    ),
    (
        "Phân hệ 5",
        "Thẩm định nội/ngoại, sai số dự đoán %PE",
        "validation, internal, external, prediction error, White-Box convolution, Bias, MPE, MAPE, inconclusive, finite-volume",
    ),
    (
        "Phân hệ 6",
        "Dự đoán nồng độ, đa liều, biên hòa tan",
        "prediction, concentration, safe space, multiple dose, superposition, PTF, Swing, Rac, MEC, MTC, D_load, D_maint",
    ),
    (
        "Phân hệ 7",
        "Virtual BE, thiết kế nghiên cứu, CV, thống kê BE",
        "VBE, bioequivalence, crossover, replicate, parallel, ANOVA, GMR, CI90, TOST, RSABE, ABEL, NTI, Hodges-Lehmann, f1, f2, bootstrap",
    ),
)


def _search_normalize(value: str) -> str:
    return normalize_math_for_search(value)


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
    corpus["Phân hệ 1"] = f"{corpus.get('Phân hệ 1', '')} {get_tab1_full_search_corpus()}"
    corpus["Phân hệ 2"] = f"{corpus.get('Phân hệ 2', '')} {get_tab2_full_search_corpus()}"
    corpus["Phân hệ 3"] = f"{corpus.get('Phân hệ 3', '')} {get_tab3_full_search_corpus()}"
    corpus["Phân hệ 4"] = f"{corpus.get('Phân hệ 4', '')} {get_tab4_full_search_corpus()}"
    corpus["Phân hệ 5"] = f"{corpus.get('Phân hệ 5', '')} {get_tab5_full_search_corpus()}"
    corpus["Phân hệ 6"] = f"{corpus.get('Phân hệ 6', '')} {get_tab6_full_search_corpus()}"
    corpus["Phân hệ 7"] = f"{corpus.get('Phân hệ 7', '')} {get_tab7_full_search_corpus()}"
    return corpus


def search_help_topics(query: str) -> list[tuple[str, str]]:
    """Search the help content and titles, including Vietnamese without accents."""
    terms = _search_normalize(query).split()
    if not terms:
        return []
    corpus = _help_search_corpus()
    return [
        (chapter, title)
        for chapter, title, keywords in HELP_TOPICS
        if all(
            term in _search_normalize(f"{chapter} {title} {keywords} {corpus.get(chapter, '')}")
            for term in terms
        )
    ]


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
        st.button(
            "↩ Quay lại ngữ cảnh đang mở",
            key=f"{key_prefix}_back_context",
            use_container_width=True,
            on_click=_set_help_chapter,
            args=(current,),
        )

    query = st.text_input(
        "🔎 Tìm trong trợ giúp",
        key=f"{key_prefix}_search",
        placeholder="VD: AUC, hòa tan, replicate, RSABE, Tikhonov…",
    )
    if query.strip():
        matches = search_help_topics(query)
        if not matches:
            st.caption("Không tìm thấy chủ đề phù hợp. Thử từ khóa khác hoặc ngắn hơn.")
        else:
            st.caption(f"Tìm thấy {len(matches)} chủ đề:")
            for chapter, title in matches:
                st.button(
                    f"🔍 {title}",
                    key=f"{key_prefix}_result_{chapter}",
                    use_container_width=True,
                    on_click=_set_help_chapter,
                    args=(chapter,),
                )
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
                st.caption(
                    f"📍 Phân hệ hiện tại: **{active_tab}** | Hệ đơn vị chuẩn: **{dose_u}**, **{conc_u}**, **{time_u}**"
                )
            with bar_c2:
                if st.button(
                    "🗗 Thu nhỏ lại (32%)",
                    key="btn_help_collapse_top",
                    type="primary",
                    use_container_width=True,
                    help="Thu cẩm nang về lại thanh bên phải 32% để tiếp tục thực hành tính toán",
                ):
                    st.session_state["help_view_mode"] = "side"
                    st.rerun()
            with bar_c3:
                if st.button(
                    "✖ Đóng trợ giúp",
                    key="btn_help_close_top",
                    use_container_width=True,
                    help="Đóng cẩm nang trợ giúp",
                ):
                    st.session_state["show_help_pane"] = False
                    st.session_state["_sync_help_toggle_pending"] = True
                    st.session_state["help_view_mode"] = "side"
                    st.rerun()

            st.info(
                "💡 **Chế độ Đọc Toàn màn hình (Full-Screen Reading Mode):** "
                "Toàn bộ chiều rộng màn hình được mở rộng tối đa giúp các sơ đồ SVG, phương trình vi phân / đa mũ KaTeX và các bảng đối chiếu pháp quy hiển thị rõ ràng, không bị co kéo. "
                "Khi đọc xong, bạn có thể nhấn nút **'Thu nhỏ lại (32%)'** ở trên hoặc cuối trang để quay lại bảng tính toán song song."
            )

            viewed_chapter = _help_navigation(active_tab, key_prefix="full_help")
            _render_help_body(viewed_chapter, unit_info, is_fullscreen=True)

            st.markdown("---")
            bot_c1, bot_c2 = st.columns([0.72, 0.28], vertical_alignment="center")
            with bot_c1:
                st.caption(f"Đã xem xong cẩm nang **{active_tab}**. Nhấn nút bên cạnh để quay lại màn hình thực hành.")
            with bot_c2:
                if st.button(
                    "🗗 Thu nhỏ lại (32% bên phải)",
                    key="btn_help_collapse_bottom",
                    type="primary",
                    use_container_width=True,
                ):
                    st.session_state["help_view_mode"] = "side"
                    st.rerun()
    else:
        with st.container(border=True):
            col_h1, col_h2 = st.columns([0.65, 0.35], vertical_alignment="center")
            with col_h1:
                st.markdown("### 📘 Cẩm nang")
            with col_h2:
                open_modal = bool(
                    hasattr(st, "dialog")
                    and st.button(
                        "↗️ Cửa sổ nổi",
                        key="btn_help_modal_side",
                        help="Mở cẩm nang dưới dạng cửa sổ nổi",
                        use_container_width=True,
                    )
                )

            if open_modal:
                _show_help_modal_dialog(active_tab, unit_info)
                st.info("📘 Cẩm nang đang mở trong cửa sổ nổi.")
            else:
                viewed_chapter = _help_navigation(active_tab, key_prefix="side_help")
                _render_help_body(viewed_chapter, unit_info, is_fullscreen=False)


def _render_help_body(active_tab: str, unit_info: dict, is_fullscreen: bool = False) -> None:
    """Hiển thị chi tiết nội dung cẩm nang gồm bộ kiểm tra đơn vị và 6 mục con chuẩn mực cho Nghiên cứu sinh."""
    with st.expander("📐 Bộ Kiểm tra Đồng nhất Thứ nguyên & Đơn vị Tự động (Dimensional Analysis)", expanded=is_fullscreen):
        st.markdown(
            format_katex_math_symbols(
                unit_info["explanation_vi"].replace("Vd (Dose/C)", r"$V_d$ ($\text{Dose}/C$)")
            )
        )
        st.latex(unit_info["latex_formula"])
        st.caption(
            "💡 **Nguyên tắc bảo toàn thứ nguyên (*Dimensional Homogeneity*):** Mọi phép tính tích chập (*Convolution*) "
            "và giải chập (*Deconvolution*) trong hệ thống đều tự động quy đổi nội bộ về hệ đơn vị chuẩn "
            "(mg, mg/L, h, L) trước khi giải hệ phương trình."
        )

    with st.expander("📚 Từ điển Thuật ngữ Hợp nhất Toàn Hệ thống (Unified IVIVC Glossary — Phân hệ 1–7)", expanded=False):
        render_unified_glossary_browser()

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
    dose_ref = st.session_state.get("iv_dose", 100.0)
    t_inf = st.session_state.get("iv_t_inf", 1.0)
    weighting = st.session_state.get("iv_weighting", "Bình phương nghịch đảo (w = 1/Y_obs^2)")
    is_oral = "Oral" in str(route) or "uống" in str(route)
    is_inf = "Infusion" in str(route) or "Truyền" in str(route)
    target_sub = str(st.session_state.get("tab1_help_sub_section", ""))

    render_tab1_live_diagnostics_banner()
    render_tab1_navigation_banner()

    with st.expander(
        "1. Hướng dẫn Thao tác (Operational Guide & Practical SOP)",
        expanded=True or ("1." in target_sub),
    ):
        render_tab1_section_overview_and_sop()

    with st.expander(
        "2. Tóm tắt Lý thuyết (Sơ đồ Minh họa) & Tiêu chuẩn Pháp quy (Theory, Diagrams & Regulatory Standards)",
        expanded=True or ("2." in target_sub),
    ):
        st.markdown(f"**Sơ đồ Mô hình Ngữ cảnh Hiện tại (*Live Model* — {route}, {n_comp} ngăn):**")
        st.markdown(get_compartment_svg(n_comp=n_comp, is_oral=is_oral, route=route), unsafe_allow_html=True)
        render_tab1_section_theory_and_diagrams()

        st.markdown("---")
        st.markdown("### 📚 Cẩm nang Toàn diện 9 Mô hình Dược động học Ngăn (Compartmental PK Atlas)")
        st.caption("Khảo sát chi tiết cấu trúc lý thuyết, sơ đồ khối, hệ phương trình vi phân, nghiệm giải tích, thông số PK và đồ thị nồng độ đặc trưng cho 3 đường dùng thuốc × 3 mô hình ngăn.")

        # Interactive navigation inside Help Pane
        c_nav1, c_nav2 = st.columns([0.55, 0.45])
        with c_nav1:
            default_route_idx = 1 if is_inf else (2 if is_oral else 0)
            sel_atlas_route = st.selectbox(
                "📌 Chọn đường dùng thuốc để tra cứu cẩm nang:",
                options=["Tiêm tĩnh mạch nhanh (IV Bolus)", "Truyền tĩnh mạch (IV Infusion)", "Đường uống (Oral)"],
                index=default_route_idx,
                key="ui_help_atlas_route_sel",
                help="Chọn đường dùng thuốc để xem tài liệu hướng dẫn chuyên sâu chi tiết.",
            )
        with c_nav2:
            default_comp_idx = n_comp - 1 if 1 <= n_comp <= 3 else 1
            sel_atlas_comp = st.selectbox(
                "🔢 Chọn số ngăn khảo sát:",
                options=["1 Ngăn", "2 Ngăn", "3 Ngăn", "Xem toàn bộ 3 mô hình ngăn"],
                index=default_comp_idx,
                key="ui_help_atlas_comp_sel",
                help="Chọn mô hình ngăn cụ thể hoặc duyệt toàn bộ cả 3 mô hình.",
            )

        show_all_comps = "toàn bộ" in sel_atlas_comp.lower()
        target_comps = [1, 2, 3] if show_all_comps else [int(sel_atlas_comp[0])]

        # ==============================================================================
        # 1. NHÓM ĐƯỜNG TIÊM TĨNH MẠCH NHANH (IV BOLUS)
        # ==============================================================================
        if "Bolus" in sel_atlas_route:
            st.markdown("## 💉 ĐƯỜNG TIÊM TĨNH MẠCH NHANH (IV BOLUS)")

            # 1.1 IV BOLUS 1 NGĂN
            if 1 in target_comps:
                st.markdown("### 1. Mô hình 1 Ngăn — Tiêm Tĩnh mạch Nhanh (1-Compartment IV Bolus)")
                st.markdown(
                    r"""
**A. Cơ sở lý thuyết:**
- **Khái niệm & Nguyên lý:** Toàn bộ cơ thể được xem như một ngăn động học đồng nhất duy nhất ($V_c$). Thuốc được đưa tức thời vào tuần hoàn chung tại thời điểm $t = 0$.
- **Đặc điểm Dược động học:**
  - *Hấp thu:* Không có pha hấp thu (thuốc vào thẳng tuần hoàn, sinh khả dụng $F = 100\%$).
  - *Phân bố:* Quá trình phân bố giữa huyết tương và mô diễn ra gần như tức thời ($t \approx 0$) so với tốc độ thải trừ, do đó không quan sát thấy pha phân bố riêng biệt trên đồ thị.
  - *Thải trừ:* Thuốc được thải trừ qua thận và chuyển hóa tại gan tuân theo động học bậc 1 tuyến tính không bão hòa với hằng số tốc độ $k_{10}$ (hoặc $k_e$).
- **Ý nghĩa Dược động học của Ngăn:** Ngăn trung tâm đại diện cho thể tích dịch trong đó thuốc hòa tan đồng nhất (thể tích phân bố biểu kiến $V_c$).
- **Điều kiện & Trường hợp Áp dụng:** Thuốc phân bố cực nhanh vào dịch ngoại bào hoặc mô (ví dụ: aminoglycosid như gentamicin, theophylline ở một số bệnh nhân, thuốc cản quang mạch máu), hoặc khi khoảng cách lấy mẫu máu đầu kỳ không đủ dày để bóc tách pha phân bố.
"""
                )
                st.markdown("**B. Sơ đồ minh họa:**")
                st.markdown(get_compartment_svg(n_comp=1, is_oral=False, route="bolus"), unsafe_allow_html=True)
                st.caption("Sơ đồ 1 ngăn IV Bolus: Liều $D_0$ vào tức thời Ngăn Trung tâm ($V_c, C_c$), thải trừ bậc 1 qua $k_{10}$ ($CL$).")
                st.markdown(
                    r"""
**C. Hệ phương trình toán học:**
- **Hệ phương trình vi phân:**
  $$\frac{dX_c}{dt} = -k_{10} X_c \quad \text{với điều kiện ban đầu } X_c(0) = D_0$$
- **Nghiệm giải tích lượng thuốc trong cơ thể:**
  $$X_c(t) = D_0 e^{-k_{10} t}$$
- **Phương trình nồng độ huyết tương theo thời gian $C(t)$:**
  $$C(t) = \frac{X_c(t)}{V_c} = \frac{D_0}{V_c} e^{-k_{10} t} = C_0 e^{-k_{10} t}$$
- **Dạng tuyến tính hóa trên thang Bán Lôgarit (Semi-log):**
  $$\ln C(t) = \ln C_0 - k_{10} t \quad \Longleftrightarrow \quad \log_{10} C(t) = \log_{10} C_0 - \frac{k_{10}}{2.303} t$$
- **Hàm đáp ứng xung đơn vị (UIR):**
  $$c_{\delta}(t) = \text{UIR}(t) = \frac{C(t)}{D_0} = \frac{1}{V_c} e^{-k_{10} t}$$
- **Giải thích biến số & đơn vị:** $D_0$ (liều tiêm, $\text{mg}$); $V_c$ (thể tích phân bố, $\text{L}$); $C_0$ (nồng độ tức thời tại $t=0$, $\text{mg/L}$); $k_{10}$ (hằng số tốc độ thải trừ, $\text{h}^{-1}$); $t$ (thời gian, $\text{h}$). Giả định thải trừ bậc nhất không bão hòa.

**D. Các thông số dược động học & Quan hệ Tham số:**
- $C_0 = D_0 / V_c$: Nồng độ ban đầu tại $t=0$.
- $k_{10}$ (hay $k_e$): Hằng số tốc độ thải trừ bậc 1.
- $t_{1/2} = \frac{\ln 2}{k_{10}} \approx \frac{0.693}{k_{10}}$: Thời gian bán thải (h).
- $V_d = V_c = \frac{D_0}{C_0}$: Thể tích phân bố biểu kiến (L).
- $CL = k_{10} \cdot V_c = \frac{D_0}{AUC_{0-\infty}}$: Độ thanh thải toàn phần của cơ thể ($\text{L/h}$).
- $AUC_{0-\infty} = \int_0^\infty C(t)dt = \frac{C_0}{k_{10}} = \frac{D_0}{CL}$ ($\text{mg}\cdot\text{h/L}$).
- $AUMC_{0-\infty} = \int_0^\infty t C(t)dt = \frac{C_0}{k_{10}^2}$ ($\text{mg}\cdot\text{h}^2/\text{L}$).
- $MRT = \frac{AUMC_{0-\infty}}{AUC_{0-\infty}} = \frac{1}{k_{10}}$: Thời gian lưu trung bình (h).

**E. Minh họa và diễn giải kết quả:**
"""
                )
                st.markdown(get_pk_curve_svg(route="bolus", n_comp=1), unsafe_allow_html=True)
                st.markdown(
                    r"""
- **Diễn giải hình dạng đường cong:** Đường cong $C(t)$ suy giảm đơn điệu dạng hàm mũ lồi. Trên đồ thị bán lôgarit ($\ln C$ vs $t$), đồ thị là một **đường thẳng duy nhất** với độ dốc âm là $-k_{10}$ và tung độ gốc là $\ln C_0$.
- **Ví dụ minh họa giả định:**
  - Liều $D_0 = 500\text{ mg}$ tiêm IV bolus.
  - Đo được: $C_0 = 20.0\text{ mg/L}$, $k_{10} = 0.1386\text{ h}^{-1}$.
  - Tính được: $V_c = 500 / 20.0 = 25.0\text{ L}$; $t_{1/2} = 0.69315 / 0.1386 = 5.0\text{ h}$.
  - $CL = 0.1386 \times 25.0 = 3.465\text{ L/h}$; $AUC_{0-\infty} = 20.0 / 0.1386 = 144.3\text{ mg}\cdot\text{h/L}$; $MRT = 1 / 0.1386 = 7.21\text{ h}$.
- **Lưu ý khi lựa chọn & ước lượng:** Nếu lấy mẫu máu sớm (ví dụ 5–15 phút sau tiêm) mà thấy điểm thực nghiệm nằm cao hơn đáng kể so với đường thẳng ngoại suy từ các điểm cuối, thuốc thực chất có pha phân bố mô và cần chuyển sang mô hình 2 ngăn.
"""
                )
                st.markdown("---")

            # 1.2 IV BOLUS 2 NGĂN
            if 2 in target_comps:
                st.markdown("### 2. Mô hình 2 Ngăn — Tiêm Tĩnh mạch Nhanh (2-Compartment IV Bolus)")
                st.markdown(
                    r"""
**A. Cơ sở lý thuyết:**
- **Khái niệm & Nguyên lý:** Cơ thể được chia làm 2 ngăn: Ngăn trung tâm ($V_c$) và Ngăn ngoại vi ($V_p$ / $V_{p1}$). Thuốc được đưa tức thời vào ngăn trung tâm tại $t = 0$.
- **Đặc điểm Dược động học:**
  - *Hấp thu:* Đưa trực tiếp vào máu ($F = 100\%$).
  - *Phân bố:* Thuốc khuếch tán thuận nghịch giữa ngăn trung tâm và ngăn ngoại vi theo động học bậc 1 với hai hằng số tốc độ chuyển ngăn $k_{12}$ (từ trung tâm ra ngoại vi) và $k_{21}$ (từ ngoại vi về trung tâm).
  - *Thải trừ:* Thuốc chỉ được thải trừ trực tiếp khỏi ngăn trung tâm với hằng số tốc độ $k_{10}$.
- **Ý nghĩa Dược động học của từng Ngăn:**
  - *Ngăn 1 (Trung tâm, $V_c$):* Huyết tương và các mô tưới máu dồi dào (tim, phổi, gan, thận, não).
  - *Ngăn 2 (Ngoại vi, $V_p$):* Các mô tưới máu chậm hơn như cơ vân, da và mô liên kết.
- **Điều kiện & Trường hợp Áp dụng:** Áp dụng cho phần lớn các thuốc dùng đường tĩnh mạch (ví dụ: theophylline, vancomycin, lidocaine, gentamicin ở người khỏe mạnh). Đồ thị bán lôgarit có 2 pha rõ rệt: pha dốc ban đầu (phân bố) và pha thoải về sau (thải trừ).
"""
                )
                st.markdown("**B. Sơ đồ minh họa:**")
                st.markdown(get_compartment_svg(n_comp=2, is_oral=False, route="bolus"), unsafe_allow_html=True)
                st.caption(r"Sơ đồ 2 ngăn IV Bolus: Liều $D_0 \to$ Ngăn 1 ($V_c, C_c$), trao đổi thuận nghịch $k_{12}, k_{21}$ với Ngăn 2 ($V_{p1}, C_{p1}$), thải trừ $k_{10}$ từ Ngăn 1.")
                st.markdown(
                    r"""
**C. Hệ phương trình toán học:**
- **Hệ phương trình vi phân mô tả sự biến thiên lượng thuốc:**
  $$\frac{dX_c}{dt} = -(k_{10} + k_{12})X_c + k_{21}X_p, \quad X_c(0) = D_0$$
  $$\frac{dX_p}{dt} = k_{12}X_c - k_{21}X_p, \quad X_p(0) = 0$$
- **Nghiệm giải tích nồng độ thuốc trong huyết tương $C(t)$:**
  $$C(t) = \frac{X_c(t)}{V_c} = A e^{-\alpha t} + B e^{-\beta t}$$
  trong đó $\alpha > \beta > 0$ là các hằng số tốc độ lai (*macroconstants*); $A, B$ là các hệ số biên độ tại $t = 0$.
- **Nồng độ ban đầu tại $t = 0$:**
  $$C(0) = C_0 = A + B = \frac{D_0}{V_c} \implies V_c = \frac{D_0}{A + B}$$
- **Lượng thuốc trong ngăn ngoại vi $X_p(t)$:**
  $$X_p(t) = \frac{D_0 k_{12}}{\alpha - \beta} \left(e^{-\beta t} - e^{-\alpha t}\right)$$
- **Hàm đáp ứng xung đơn vị (UIR):**
  $$c_{\delta}(t) = \text{UIR}(t) = \frac{A}{D_0} e^{-\alpha t} + \frac{B}{D_0} e^{-\beta t} = c_1 e^{-\alpha t} + c_2 e^{-\beta t}$$

**D. Các thông số dược động học & Mối quan hệ Micro — Macro:**
- **Phương trình đặc trưng Laplace:** $s^2 + (k_{10} + k_{12} + k_{21})s + k_{10}k_{21} = 0$.
- **Định lý Viète liên kết Macro $(\alpha, \beta)$ và Micro $(k_{10}, k_{12}, k_{21})$:**
  $$\alpha + \beta = k_{10} + k_{12} + k_{21}$$
  $$\alpha \beta = k_{10} k_{21}$$
- **Chuyển đổi ngược từ Macro $(A, \alpha, B, \beta)$ sang Micro:**
  $$k_{21} = \frac{A\beta + B\alpha}{A + B} \quad ; \quad k_{10} = \frac{\alpha \beta}{k_{21}} \quad ; \quad k_{12} = (\alpha + \beta) - k_{10} - k_{21}$$
- **Các thể tích phân bố:**
  - *Thể tích ngăn trung tâm:* $V_c = \frac{D_0}{A + B}$.
  - *Thể tích ngăn ngoại vi:* $V_p = V_c \frac{k_{12}}{k_{21}}$.
  - *Thể tích ở trạng thái cân bằng động (Steady-State):* $V_{dss} = V_c + V_p = V_c \left(1 + \frac{k_{12}}{k_{21}}\right) = CL \times MRT_{IV}$.
  - *Thể tích theo diện tích (Area/Beta Volume):* $V_{d,\beta} = \frac{CL}{\beta} = \frac{D_0}{\beta \cdot AUC_{0-\infty}} > V_{dss} > V_c$.
- **Độ thanh thải toàn phần và liên ngăn:**
  - $CL = k_{10} V_c = \frac{D_0}{AUC_{0-\infty}}$ với $AUC_{0-\infty} = \frac{A}{\alpha} + \frac{B}{\beta}$.
  - $Q = CL_d = k_{12} V_c = k_{21} V_p$ (Độ thanh thải liên ngăn / Inter-compartmental clearance).
- **Thời gian bán thải từng pha:**
  - $t_{1/2,\alpha} = \frac{\ln 2}{\alpha}$ (Bán thải phân bố nhanh).
  - $t_{1/2,\beta} = \frac{\ln 2}{\beta}$ (Bán thải thải trừ pha cuối $\lambda_z$).

**E. Minh họa và diễn giải kết quả:**
"""
                )
                st.markdown(get_pk_curve_svg(route="bolus", n_comp=2), unsafe_allow_html=True)
                st.markdown(
                    r"""
- **Diễn giải hình dạng đường cong:**
  - *Pha phân bố ($\alpha$-phase):* Nồng độ giảm rất dốc ngay sau tiêm do thuốc đồng thời vừa bị thải trừ ($k_{10}$), vừa khuếch tán mạnh từ máu sang mô ngoại vi ($k_{12}$).
  - *Pha thải trừ ($\beta$-phase):* Khi nồng độ thuốc ở máu và mô đạt trạng thái cân bằng giả định ($dX_p/dt \approx 0$), tốc độ giảm nồng độ chậm lại và trở thành một đường thẳng trên đồ thị bán lôgarit với độ dốc $-\beta$.
- **Ví dụ minh họa giả định:**
  - $D_0 = 500\text{ mg}$ tiêm IV bolus.
  - Phân tích bóc tách phần dư thu được: $A = 15.0\text{ mg/L}, \alpha = 1.20\text{ h}^{-1}$; $B = 5.0\text{ mg/L}, \beta = 0.10\text{ h}^{-1}$.
  - Nồng độ $C_0 = 15.0 + 5.0 = 20.0\text{ mg/L} \implies V_c = 500 / 20.0 = 25.0\text{ L}$.
  - $k_{21} = \frac{15(0.10) + 5(1.20)}{20.0} = \frac{1.5 + 6.0}{20} = 0.375\text{ h}^{-1}$.
  - $k_{10} = \frac{1.20 \times 0.10}{0.375} = 0.320\text{ h}^{-1}$.
  - $k_{12} = (1.20 + 0.10) - 0.320 - 0.375 = 0.605\text{ h}^{-1}$.
  - $V_p = 25.0 \times \frac{0.605}{0.375} = 40.33\text{ L} \implies V_{dss} = 25.0 + 40.33 = 65.33\text{ L}$.
  - $CL = 0.320 \times 25.0 = 8.0\text{ L/h}$; $Q = 0.605 \times 25.0 = 15.13\text{ L/h}$.
  - $t_{1/2,\alpha} = 0.58\text{ h}$; $t_{1/2,\beta} = 6.93\text{ h}$; $AUC_{0-\infty} = \frac{15}{1.2} + \frac{5}{0.1} = 62.5\text{ mg}\cdot\text{h/L}$.
- **Lưu ý quan trọng:** Tuyệt đối không nhầm lẫn $k_{10}$ với $\beta$. Trong mô hình 2 ngăn luôn có mối quan hệ thứ bậc: $\alpha > k_{12} + k_{21} > k_{10} > \beta$. Nếu dùng $k_{10}$ thay cho $\beta$ để tính thời gian bán thải sẽ làm đánh giá sai lệch tốc độ tích lũy thuốc khi dùng đa liều.
"""
                )
                st.markdown("---")

            # 1.3 IV BOLUS 3 NGĂN
            if 3 in target_comps:
                st.markdown("### 3. Mô hình 3 Ngăn — Tiêm Tĩnh mạch Nhanh (3-Compartment IV Bolus)")
                st.markdown(
                    r"""
**A. Cơ sở lý thuyết:**
- **Khái niệm & Nguyên lý:** Cơ thể được chia làm 3 ngăn: Ngăn trung tâm ($V_c$), Ngăn ngoại vi 1 nông ($V_{p1}$ — mô tưới máu nhanh/trung bình), và Ngăn ngoại vi 2 sâu ($V_{p2}$ — mô tưới máu kém hoặc gắn kết thuốc rất mạnh).
- **Đặc điểm Dược động học:**
  - *Phân bố:* Hai ngăn ngoại vi trao đổi độc lập với ngăn trung tâm theo mô hình hình sao (*mammillary model*): cặp $k_{12}, k_{21}$ cho ngăn nông và cặp $k_{13}, k_{31}$ cho ngăn sâu. Không có sự trao đổi trực tiếp giữa hai ngăn ngoại vi.
  - *Thải trừ:* Thuốc chỉ thải trừ từ ngăn trung tâm với hằng số $k_{10}$.
- **Ý nghĩa Dược động học của từng Ngăn:**
  - *Ngăn 1 ($V_c$):* Huyết tương, tim, phổi, gan, thận.
  - *Ngăn 2 ($V_{p1}$):* Cơ vân, da (tưới máu trung bình).
  - *Ngăn 3 ($V_{p2}$):* Mô mỡ, xương, răng, hoặc các cấu trúc nội bào gắn kết thuốc chặt chẽ, tạo ra pha thải trừ cuối cực kỳ chậm.
- **Điều kiện & Trường hợp Áp dụng:** Các thuốc tan mạnh trong lipid, gắn kết mô sâu hoặc có phân bố đa pha phức tạp (ví dụ: fentanyl, digoxin, thiopental, propofol, amiodarone). Dữ liệu quan sát có 3 pha phân rã tuyến tính rõ rệt trên thang logarit.
"""
                )
                st.markdown("**B. Sơ đồ minh họa:**")
                st.markdown(get_compartment_svg(n_comp=3, is_oral=False, route="bolus"), unsafe_allow_html=True)
                st.caption(r"Sơ đồ 3 ngăn IV Bolus: Liều $D_0 \to$ Ngăn 1 ($V_c$), trao đổi đồng thời với Ngăn 2 ($k_{12}, k_{21}$) và Ngăn 3 ($k_{13}, k_{31}$), thải trừ $k_{10}$ từ Ngăn 1.")
                st.markdown(
                    r"""
**C. Hệ phương trình toán học:**
- **Hệ phương trình vi phân mô tả động học 3 ngăn:**
  $$\frac{dX_c}{dt} = -(k_{10} + k_{12} + k_{13})X_c + k_{21}X_{p1} + k_{31}X_{p2}, \quad X_c(0) = D_0$$
  $$\frac{dX_{p1}}{dt} = k_{12}X_c - k_{21}X_{p1}, \quad X_{p1}(0) = 0 \quad ; \quad \frac{dX_{p2}}{dt} = k_{13}X_c - k_{31}X_{p2}, \quad X_{p2}(0) = 0$$
- **Nghiệm giải tích nồng độ huyết tương $C(t)$ (Dạng hàm tam mũ):**
  $$C(t) = A e^{-\alpha t} + B e^{-\beta t} + C e^{-\gamma t} \quad (\alpha > \beta > \gamma > 0)$$
  hoặc ký hiệu $C(t) = \sum_{i=1}^3 A_i e^{-\lambda_i t}$ với $\lambda_1 > \lambda_2 > \lambda_3 > 0$.
- **Nồng độ tại $t = 0$:**
  $$C(0) = C_0 = A + B + C = \frac{D_0}{V_c} \implies V_c = \frac{D_0}{A + B + C}$$
- **Hàm đáp ứng xung đơn vị (UIR):**
  $$c_{\delta}(t) = \text{UIR}(t) = \frac{A}{D_0} e^{-\alpha t} + \frac{B}{D_0} e^{-\beta t} + \frac{C}{D_0} e^{-\gamma t}$$

**D. Các thông số dược động học & Mối quan hệ Micro — Macro:**
- **Phương trình đặc trưng bậc 3 Laplace:** $s^3 + a_1 s^2 + a_2 s + a_3 = 0$.
  $$a_1 = \alpha + \beta + \gamma = k_{10} + k_{12} + k_{21} + k_{13} + k_{31}$$
  $$a_2 = \alpha\beta + \alpha\gamma + \beta\gamma = k_{10}(k_{21} + k_{31}) + k_{21}k_{31} + k_{12}k_{31} + k_{13}k_{21}$$
  $$a_3 = \alpha\beta\gamma = k_{10} k_{21} k_{31}$$
- **Quy đổi từ Macro sang Micro:** Hệ thống sử dụng phương pháp phần dư chuẩn hóa $f_i = A_i/C_0$ giải nghiệm bậc hai để xác định duy nhất bộ $(k_{21}, k_{31})$, từ đó suy ra:
  $$k_{10} = \frac{\alpha\beta\gamma}{k_{21}k_{31}} \quad ; \quad V_{p1} = V_c \frac{k_{12}}{k_{21}} \quad ; \quad V_{p2} = V_c \frac{k_{13}}{k_{31}}$$
- **Thể tích phân bố & Độ thanh thải:**
  - $V_{dss} = V_c + V_{p1} + V_{p2} = CL \times MRT_{IV}$.
  - $CL = k_{10} V_c = \frac{D_0}{AUC_{0-\infty}} = \frac{D_0}{A/\alpha + B/\beta + C/\gamma}$.
  - Độ thanh thải liên ngăn: $Q_1 = k_{12} V_c$, $Q_2 = k_{13} V_c$.
- **Thời gian bán thải 3 pha:**
  - $t_{1/2,\alpha} = \frac{\ln 2}{\alpha}$ (Phân bố nhanh).
  - $t_{1/2,\beta} = \frac{\ln 2}{\beta}$ (Phân bố trung gian).
  - $t_{1/2,\gamma} = \frac{\ln 2}{\gamma}$ (Thải trừ pha cuối $\lambda_z$).

**E. Minh họa và diễn giải kết quả:**
"""
                )
                st.markdown(get_pk_curve_svg(route="bolus", n_comp=3), unsafe_allow_html=True)
                st.markdown(
                    r"""
- **Diễn giải hình dạng đường cong:** Đồ thị bán lôgarit có 3 đoạn độ dốc: Pha $\alpha$ dốc đứng ngay sau tiêm; pha $\beta$ chuyển tiếp lượn cong; và pha $\gamma$ thoải dài dai dẳng phản ánh thuốc từ mô mỡ giải phóng chậm trở lại máu.
- **Ví dụ minh họa giả định:**
  - $D_0 = 100\text{ mg}$ tiêm IV bolus.
  - Ước lượng được: $A = 8.0, \alpha = 3.0\text{ h}^{-1}$; $B = 3.0, \beta = 0.40\text{ h}^{-1}$; $C = 1.0, \gamma = 0.03\text{ h}^{-1}$.
  - $C_0 = 8 + 3 + 1 = 12.0\text{ mg/L} \implies V_c = 100 / 12 = 8.33\text{ L}$.
  - $t_{1/2,\alpha} = 0.23\text{ h}$; $t_{1/2,\beta} = 1.73\text{ h}$; $t_{1/2,\gamma} = 23.1\text{ h}$.
  - $AUC = 8/3 + 3/0.4 + 1/0.03 = 2.67 + 7.50 + 33.33 = 43.5\text{ mg}\cdot\text{h/L} \implies CL = 100 / 43.5 = 2.30\text{ L/h}$.
- **Lưu ý khi lựa chọn mô hình:** Mô hình 3 ngăn có 6 tham số ($A, \alpha, B, \beta, C, \gamma$). Nếu dữ liệu lấy mẫu không đủ dài (ngừng lấy mẫu trước $3 \times t_{1/2,\gamma}$), thuật toán sẽ bỏ sót pha $\gamma$, dẫn đến ước lượng thiếu hụt nghiêm trọng $AUC_{0-\infty}$ và tính sai $V_{dss}$.
"""
                )
                st.markdown("---")

        # ==============================================================================
        # 2. NHÓM ĐƯỜNG TRUYỀN TĨNH MẠCH (IV INFUSION)
        # ==============================================================================
        elif "Infusion" in sel_atlas_route:
            st.markdown("## 🩸 ĐƯỜNG TRUYỀN TĨNH MẠCH (IV INFUSION)")

            # 2.1 IV INFUSION 1 NGĂN
            if 1 in target_comps:
                st.markdown("### 1. Mô hình 1 Ngăn — Truyền Tĩnh mạch (1-Compartment IV Infusion)")
                st.markdown(
                    r"""
**A. Cơ sở lý thuyết:**
- **Khái niệm & Nguyên lý:** Thuốc được đưa vào ngăn trung tâm duy nhất ($V_c$) với tốc độ không đổi $R_0 = D / T_{inf}$ (bậc 0) trong khoảng thời gian truyền $T_{inf}$.
- **Đặc điểm Dược động học:**
  - *Giai đoạn 1 ($0 \le t \le T_{inf}$ — Đang truyền):* Thuốc vừa đi vào theo tốc độ bậc 0 ($R_0$), vừa bị thải trừ theo bậc 1 ($k_{10}$). Nồng độ tăng dần và tiệm cận về trạng thái ổn định $C_{ss} = R_0 / CL$.
  - *Giai đoạn 2 ($t > T_{inf}$ — Sau khi ngừng truyền):* Ngừng cấp thuốc ($R_0 = 0$), nồng độ bắt đầu suy giảm đơn điệu theo động học thải trừ bậc 1 ($k_{10}$).
- **Ý nghĩa Dược động học của Ngăn:** Ngăn trung tâm chứa thể tích dịch phân bố đồng nhất $V_c$.
- **Điều kiện & Trường hợp Áp dụng:** Kháng sinh, thuốc vận mạch hoặc dịch truyền truyền tĩnh mạch kiểm soát tốc độ (ví dụ: vancomycin, aminophylline truyền tĩnh mạch trong 1–2 giờ).
"""
                )
                st.markdown("**B. Sơ đồ minh họa:**")
                st.markdown(get_compartment_svg(n_comp=1, is_oral=False, route="infusion"), unsafe_allow_html=True)
                st.caption("Sơ đồ 1 ngăn IV Infusion: Truyền tốc độ $R_0$ vào Ngăn Trung tâm ($V_c$) trong thời gian $T_{inf}$, thải trừ bậc 1 qua $k_{10}$.")
                st.markdown(
                    r"""
**C. Hệ phương trình toán học:**
- **Hệ phương trình vi phân:**
  $$\frac{dX_c}{dt} = R_0 - k_{10} X_c \quad (0 \le t \le T_{inf}) \quad ; \quad \frac{dX_c}{dt} = -k_{10} X_c \quad (t > T_{inf})$$
  với tốc độ truyền $R_0 = \frac{D}{T_{inf}}$ ($\text{mg/h}$).
- **Phương trình nồng độ huyết tương $C(t)$:**
  - *Giai đoạn đang truyền ($0 \le t \le T_{inf}$):*
    $$C(t) = \frac{R_0}{k_{10} V_c} \left(1 - e^{-k_{10} t}\right) = \frac{R_0}{CL} \left(1 - e^{-k_{10} t}\right)$$
  - *Nồng độ cực đại tại thời điểm ngắt truyền $t = T_{inf}$:*
    $$C_{max} = C(T_{inf}) = \frac{R_0}{CL} \left(1 - e^{-k_{10} T_{inf}}\right)$$
  - *Giai đoạn sau khi ngừng truyền ($t > T_{inf}$):*
    $$C(t) = C(T_{inf}) e^{-k_{10}(t - T_{inf})} = \frac{R_0}{CL} \left(1 - e^{-k_{10} T_{inf}}\right) e^{-k_{10}(t - T_{inf})}$$
- **Công thức tích hợp tổng quát quy đổi theo hệ số Bolus $A_1 = D / V_c$:**
  $$C(t) = \frac{A_1}{k_{10} T_{inf}} \left(1 - e^{-k_{10} \min(t, T_{inf})}\right) e^{-k_{10} \max(0, t - T_{inf})}$$

**D. Các thông số dược động học & Ý nghĩa:**
- $R_0 = D / T_{inf}$: Tốc độ truyền tĩnh mạch ($\text{mg/h}$).
- $C_{ss} = \frac{R_0}{CL} = \frac{R_0}{k_{10} V_c}$: Nồng độ trạng thái ổn định lý thuyết khi truyền vô hạn định ($T_{inf} \to \infty$).
- Thời gian đạt $90\% C_{ss}$ bằng $3.3 \times t_{1/2}$; đạt $95\% C_{ss}$ bằng $4.3 \times t_{1/2}$.
- $CL = \frac{D}{AUC_{0-\infty}} = k_{10} V_c$ ; $AUC_{0-\infty} = \frac{D}{CL}$.

**E. Minh họa và diễn giải kết quả:**
"""
                )
                st.markdown(get_pk_curve_svg(route="infusion", n_comp=1), unsafe_allow_html=True)
                st.markdown(
                    r"""
- **Diễn giải hình dạng đường cong:** Đường cong tăng dần lồi trong pha truyền đạt đỉnh $C_{max}$ đúng tại $t = T_{inf}$, sau đó đổi chiều thành đường suy giảm hàm mũ đơn thuần với độ dốc $-k_{10}$ trên thang bán lôgarit.
- **Ví dụ minh họa giả định:**
  - Liều $D = 1000\text{ mg}$ truyền trong $T_{inf} = 2.0\text{ h} \implies R_0 = 500\text{ mg/h}$.
  - Tham số: $V_c = 20.0\text{ L}$, $k_{10} = 0.15\text{ h}^{-1} \implies CL = 3.0\text{ L/h}$, $t_{1/2} = 4.62\text{ h}$.
  - Nồng độ $C_{ss} = 500 / 3.0 = 166.7\text{ mg/L}$.
  - Tại $T_{inf} = 2.0\text{ h}$: $C_{max} = 166.7 \times (1 - e^{-0.15 \times 2}) = 166.7 \times 0.2592 = 43.2\text{ mg/L}$.
  - Tại $t = 6.0\text{ h}$ (4h sau ngừng truyền): $C(6) = 43.2 \times e^{-0.15 \times 4} = 43.2 \times 0.5488 = 23.7\text{ mg/L}$.
- **Lưu ý khi ước lượng UIR:** Khi dùng dữ liệu truyền tĩnh mạch để xây dựng hàm $c_{\delta}(t)$, hệ thống phải sử dụng nghiệm giải tích trên để **khử thời gian truyền $T_{inf}$**, quy đổi về hệ số xung Dirac tức thời $A_{\text{bolus}} = A_1$, tránh làm sai lệch hàm đáp ứng xung sang Phân hệ 2.
"""
                )
                st.markdown("---")

            # 2.2 IV INFUSION 2 NGĂN
            if 2 in target_comps:
                st.markdown("### 2. Mô hình 2 Ngăn — Truyền Tĩnh mạch (2-Compartment IV Infusion)")
                st.markdown(
                    r"""
**A. Cơ sở lý thuyết:**
- **Khái niệm & Nguyên lý:** Thuốc được truyền hằng tốc $R_0 = D/T_{inf}$ vào ngăn trung tâm ($V_c$), đồng thời trao đổi thuận nghịch với ngăn ngoại vi ($V_p$) và thải trừ khỏi ngăn trung tâm ($k_{10}$).
- **Đặc điểm Dược động học:**
  - *Trong khi truyền ($t \le T_{inf}$):* Thuốc vừa tích lũy trong ngăn trung tâm, vừa phân bố sang ngăn ngoại vi ($k_{12}$) và bị thải trừ ($k_{10}$).
  - *Sau khi ngừng truyền ($t > T_{inf}$):* Nồng độ huyết tương có **pha phân bố nhanh ($\alpha$)** uốn cong xuống trước khi chuyển sang **pha thải trừ cuối ($\beta$)**.
- **Ý nghĩa của Ngăn:** Ngăn trung tâm chứa máu và các tạng tưới máu mạnh; ngăn ngoại vi là các mô tưới máu chậm.
- **Điều kiện Áp dụng:** Kháng sinh nhóm glycopeptide (vancomycin) hoặc aminoglycosid truyền ngắt quãng 30–60 phút; thuốc giãn phế quản aminophylline truyền liên tục.
"""
                )
                st.markdown("**B. Sơ đồ minh họa:**")
                st.markdown(get_compartment_svg(n_comp=2, is_oral=False, route="infusion"), unsafe_allow_html=True)
                st.caption("Sơ đồ 2 ngăn IV Infusion: Truyền $R_0$ vào Ngăn 1 trong $T_{inf}$, trao đổi $k_{12}, k_{21}$ với Ngăn 2, thải trừ $k_{10}$.")
                st.markdown(
                    r"""
**C. Hệ phương trình toán học:**
- **Hệ phương trình vi phân:**
  $$\frac{dX_c}{dt} = R(t) - (k_{10} + k_{12})X_c + k_{21}X_p \quad ; \quad \frac{dX_p}{dt} = k_{12}X_c - k_{21}X_p$$
  với $R(t) = R_0 = D/T_{inf}$ khi $0 \le t \le T_{inf}$ và $R(t) = 0$ khi $t > T_{inf}$.
- **Nghiệm giải tích nồng độ huyết tương $C(t)$ (Quy đổi theo hệ số Bolus $A, B$ và số mũ $\alpha, \beta$):**
  - *Giai đoạn đang truyền ($0 \le t \le T_{inf}$):*
    $$C(t) = \frac{A}{\alpha T_{inf}} \left(1 - e^{-\alpha t}\right) + \frac{B}{\beta T_{inf}} \left(1 - e^{-\beta t}\right)$$
  - *Giai đoạn sau khi ngừng truyền ($t > T_{inf}$):*
    $$C(t) = \frac{A}{\alpha T_{inf}} \left(1 - e^{-\alpha T_{inf}}\right) e^{-\alpha (t - T_{inf})} + \frac{B}{\beta T_{inf}} \left(1 - e^{-\beta T_{inf}}\right) e^{-\beta (t - T_{inf})}$$
- **Công thức gọn bằng hàm $\min / \max$:**
  $$C(t) = \sum_{i=1}^2 \frac{A_i}{\lambda_i T_{inf}} \left(1 - e^{-\lambda_i \min(t, T_{inf})}\right) e^{-\lambda_i \max(0, t - T_{inf})}$$

**D. Các thông số dược động học & Mối quan hệ:**
- $R_0 = D / T_{inf}$; $CL = \frac{D}{AUC_{0-\infty}} = k_{10} V_c$; $C_{ss} = \frac{R_0}{CL}$.
- $k_{21} = \frac{A\beta + B\alpha}{A + B} \quad ; \quad k_{10} = \frac{\alpha \beta}{k_{21}} \quad ; \quad k_{12} = (\alpha + \beta) - k_{10} - k_{21}$.
- $V_c = \frac{D}{A + B} \quad ; \quad V_p = V_c \frac{k_{12}}{k_{21}} \quad ; \quad V_{dss} = V_c + V_p$.

**E. Minh họa và diễn giải kết quả:**
"""
                )
                st.markdown(get_pk_curve_svg(route="infusion", n_comp=2), unsafe_allow_html=True)
                st.markdown(
                    r"""
- **Diễn giải hình dạng đường cong:** Đạt đỉnh tại $t = T_{inf}$. Ngay sau ngắt truyền, nồng độ giảm rất dốc do thuốc vừa thải trừ vừa tiếp tục tràn vào mô ngoại vi (pha $\alpha$), sau đó dần chuyển thành đường thẳng $\beta$ trên đồ thị bán lôgarit.
- **Ví dụ minh họa giả định:**
  - $D = 500\text{ mg}$, $T_{inf} = 1.0\text{ h} \implies R_0 = 500\text{ mg/h}$.
  - Giả sử hệ số tương đương Bolus: $A = 15.0\text{ mg/L}, \alpha = 1.20\text{ h}^{-1}$; $B = 5.0\text{ mg/L}, \beta = 0.10\text{ h}^{-1}$.
  - Tại $t = 1.0\text{ h}$: $C_{max} = \frac{15}{1.2}(1 - e^{-1.2}) + \frac{5}{0.1}(1 - e^{-0.1}) = 12.5(0.6988) + 50(0.09516) = 8.74 + 4.76 = 13.50\text{ mg/L}$.
- **Lưu ý thực tế:** Nếu lấy mẫu máu giám sát nồng độ trị liệu (TDM) quá sớm ngay sau khi ngừng truyền (trước 1–2 giờ), nồng độ đo được sẽ thuộc pha $\alpha$ và cao hơn nhiều so với nồng độ ở pha thải trừ $\beta$, dễ dẫn đến quyết định giảm liều sai lầm.
"""
                )
                st.markdown("---")

            # 2.3 IV INFUSION 3 NGĂN
            if 3 in target_comps:
                st.markdown("### 3. Mô hình 3 Ngăn — Truyền Tĩnh mạch (3-Compartment IV Infusion)")
                st.markdown(
                    r"""
**A. Cơ sở lý thuyết:**
- **Khái niệm & Nguyên lý:** Truyền hằng tốc $R_0 = D/T_{inf}$ vào ngăn trung tâm ($V_c$), thuốc đồng thời trao đổi thuận nghịch với 2 ngăn ngoại vi (ngăn nông $V_{p1}$ và ngăn sâu $V_{p2}$).
- **Đặc điểm Dược động học:** Mô tả các thuốc gây mê tĩnh mạch hoặc các thuốc thân dầu mạnh được truyền tĩnh mạch kéo dài. Sau khi ngừng truyền, thuốc phân bố đa pha phức tạp.
- **Hiện tượng Bán thải Phụ thuộc Thời gian Truyền (*Context-Sensitive Half-Time*):** Khi thời gian truyền $T_{inf}$ càng dài, lượng thuốc tích lũy trong ngăn sâu $V_{p2}$ càng lớn; khi ngừng truyền, thuốc từ mô sâu tái khuếch tán ngược về máu làm kéo dài thời gian để nồng độ giảm đi một nửa.
"""
                )
                st.markdown("**B. Sơ đồ minh họa:**")
                st.markdown(get_compartment_svg(n_comp=3, is_oral=False, route="infusion"), unsafe_allow_html=True)
                st.caption("Sơ đồ 3 ngăn IV Infusion: Truyền $R_0$ vào Ngăn 1, trao đổi với Ngăn 2 ($k_{12}, k_{21}$) và Ngăn 3 ($k_{13}, k_{31}$), thải trừ $k_{10}$.")
                st.markdown(
                    r"""
**C. Hệ phương trình toán học:**
- **Hệ phương trình vi phân:**
  $$\frac{dX_c}{dt} = R(t) - (k_{10} + k_{12} + k_{13})X_c + k_{21}X_{p1} + k_{31}X_{p2}$$
  $$\frac{dX_{p1}}{dt} = k_{12}X_c - k_{21}X_{p1} \quad ; \quad \frac{dX_{p2}}{dt} = k_{13}X_c - k_{31}X_{p2}$$
  với $R(t) = R_0$ khi $0 \le t \le T_{inf}$ và $R(t) = 0$ khi $t > T_{inf}$.
- **Nghiệm giải tích nồng độ tổng quát:**
  $$C(t) = \sum_{i=1}^{3} \frac{A_i}{\lambda_i T_{inf}} \left(1 - e^{-\lambda_i \min(t, T_{inf})}\right) e^{-\lambda_i \max(0, t - T_{inf})}$$
- **Giải thích biến số:** $A_1, A_2, A_3$ là các biên độ Bolus tương đương; $\lambda_1 > \lambda_2 > \lambda_3 > 0$ là 3 hằng số tốc độ lai ($\alpha, \beta, \gamma$).

**D. Các thông số dược động học:**
- $CL = \frac{D}{AUC_{0-\infty}} = k_{10} V_c$ ; $V_{dss} = V_c + V_{p1} + V_{p2}$.
- Độ thanh thải liên ngăn: $Q_1 = k_{12} V_c$, $Q_2 = k_{13} V_c$.
- Các pha: $\alpha$ (phân bố nhanh), $\beta$ (phân bố trung gian), $\gamma$ (pha thải trừ cuối kéo dài do giải phóng chậm từ ngăn sâu).

**E. Minh họa và diễn giải kết quả:**
"""
                )
                st.markdown(get_pk_curve_svg(route="infusion", n_comp=3), unsafe_allow_html=True)
                st.markdown(
                    r"""
- **Diễn giải hình dạng đường cong:** Đạt đỉnh tại $T_{inf}$, sau đó suy giảm qua 3 giai đoạn rõ rệt: pha phân bố mô nhanh, pha chuyển tiếp, và pha đuôi $\gamma$ kéo dài.
- **Ví dụ minh họa giả định:** $D = 1000\text{ mg}$, $T_{inf} = 2.0\text{ h}$, $R_0 = 500\text{ mg/h}$. Hệ số Bolus tương đương: $A_1 = 12.0, \lambda_1 = 3.0\text{ h}^{-1}$; $A_2 = 5.0, \lambda_2 = 0.40\text{ h}^{-1}$; $A_3 = 3.0, \lambda_3 = 0.03\text{ h}^{-1}$.
- **Lưu ý:** Việc ước lượng mô hình 3 ngăn truyền tĩnh mạch đòi hỏi số lượng mẫu máu sau truyền đủ dày (tối thiểu 10–12 điểm) để bóc tách chính xác cả 3 pha mũ.
"""
                )
                st.markdown("---")

        # ==============================================================================
        # 3. NHÓM ĐƯỜNG UỐNG (ORAL)
        # ==============================================================================
        else:
            st.markdown("## 💊 ĐƯỜNG UỐNG (ORAL)")

            # 3.1 ORAL 1 NGĂN
            if 1 in target_comps:
                st.markdown("### 1. Mô hình 1 Ngăn — Đường Uống (1-Compartment Oral)")
                st.markdown(
                    r"""
**A. Cơ sở lý thuyết:**
- **Khái niệm & Nguyên lý:** Thuốc được giải phóng và hấp thu từ ống tiêu hóa vào ngăn trung tâm duy nhất ($V_c$) theo động học bậc 1 với hằng số $k_a$, sau đó thải trừ khỏi cơ thể theo bậc 1 với hằng số $k_{10}$.
- **Đặc điểm Dược động học:**
  - *Hấp thu:* Tuân theo động học bậc 1. Có thể xuất hiện thời gian tiềm tàng $T_{lag}$ trước khi thuốc bắt đầu hấp thu vào máu (do thời gian làm rỗng dạ dày, thời gian thấm ướt hoặc rã viên). Sinh khả dụng đường uống là $F$.
  - *Phân bố:* Diễn ra tức thời trong ngăn trung tâm $V_c$.
  - *Thải trừ:* Bậc 1 tuyến tính không bão hòa với hằng số $k_{10}$.
- **Ý nghĩa Ngăn:** Toàn bộ cơ thể hoạt động như một thể tích phân bố đồng nhất $V_c$.
- **Điều kiện Áp dụng:** Dạng dung dịch uống, viên nén/viên nang giải phóng ngay (IR) của các thuốc phân bố nhanh; thuốc hấp thu tuân theo phương trình Bateman kinh điển.
"""
                )
                st.markdown("**B. Sơ đồ minh họa:**")
                st.markdown(get_compartment_svg(n_comp=1, is_oral=True, route="oral"), unsafe_allow_html=True)
                st.caption("Sơ đồ 1 ngăn Đường uống: Ống tiêu hóa ($D_{oral}, F$) $\\xrightarrow{k_a}$ Ngăn Trung tâm ($V_c, C_c$) $\\xrightarrow{k_{10}}$ Thải trừ.")
                st.markdown(
                    r"""
**C. Hệ phương trình toán học:**
- **Hệ phương trình vi phân mô tả lượng thuốc ($t \ge T_{lag}$):**
  $$\frac{dX_{gi}}{dt} = -k_a X_{gi}, \quad X_{gi}(T_{lag}) = F \cdot D_{oral} \quad ; \quad \frac{dX_c}{dt} = k_a X_{gi} - k_{10} X_c, \quad X_c(T_{lag}) = 0$$
- **Nghiệm giải tích nồng độ huyết tương (Phương trình Bateman):**
  - Khi $t < T_{lag}$: $C(t) = 0$.
  - Khi $t \ge T_{lag}$ (đặt $t' = t - T_{lag}$):
    $$C(t) = \frac{F \cdot D_{oral} \cdot k_a}{V_c (k_a - k_{10})} \left(e^{-k_{10} t'} - e^{-k_a t'}\right)$$
- **Thời điểm đạt nồng độ cực đại ($T_{max}$) và Nồng độ cực đại ($C_{max}$):**
  $$T_{max} = T_{lag} + \frac{\ln(k_a / k_{10})}{k_a - k_{10}}$$
  $$C_{max} = \frac{F \cdot D_{oral}}{V_c} \left(\frac{k_a}{k_{10}}\right)^{-\frac{k_{10}}{k_a - k_{10}}} = \frac{F \cdot D_{oral}}{V_c} e^{-k_{10}(T_{max} - T_{lag})}$$

**D. Các thông số dược động học & Hiện tượng Đảo pha (Flip-Flop):**
- $k_a$ ($\text{h}^{-1}$): Hằng số tốc độ hấp thu bậc 1; $t_{1/2,a} = \frac{\ln 2}{k_a}$.
- $k_{10}$ ($\text{h}^{-1}$): Hằng số tốc độ thải trừ bậc 1; $t_{1/2,e} = \frac{\ln 2}{k_{10}}$.
- $T_{lag}$ (h): Thời gian tiềm tàng (pha trễ).
- $CL/F = \frac{D_{oral}}{AUC_{0-\infty}}$ (Độ thanh thải biểu kiến); $V_c/F = \frac{CL/F}{k_{10}}$ (Thể tích biểu kiến).
- **Hiện tượng Động học Đảo pha (*Flip-Flop Kinetics*):**
  - Thông thường: $k_a \gg k_{10}$, tốc độ thải trừ quyết định độ dốc pha cuối ($\text{slope} = -k_{10}$).
  - Ở dạng giải phóng kéo dài (ER/MR): Tốc độ giải phóng/hấp thu diễn ra rất chậm khiến $k_a < k_{10}$. Khi đó, độ dốc pha cuối trên đồ thị bán lôgarit phản ánh **tốc độ hấp thu $k_a$**, chứ không phải tốc độ thải trừ! Nếu không có dữ liệu tĩnh mạch đối chiếu, ta sẽ nhầm lẫn nghiêm trọng về thời gian bán thải thực sự của thuốc.

**E. Minh họa và diễn giải kết quả:**
"""
                )
                st.markdown(get_pk_curve_svg(route="oral", n_comp=1), unsafe_allow_html=True)
                st.markdown(
                    r"""
- **Diễn giải hình dạng đường cong:** Đường cong xuất phát từ $0$ sau khoảng trễ $T_{lag}$, tăng nhanh trong pha hấp thu, đạt đỉnh $C_{max}$ tại $T_{max}$, rồi suy giảm đơn điệu; trên đồ thị bán lôgarit, pha cuối tiệm cận một đường thẳng có độ dốc $-\min(k_a, k_{10})$.
- **Ví dụ minh họa giả định:**
  - $D_{oral} = 200\text{ mg}$, $F = 1.0$, $V_c = 20.0\text{ L}$, $k_a = 1.20\text{ h}^{-1}$, $k_{10} = 0.15\text{ h}^{-1}$, $T_{lag} = 0.25\text{ h}$.
  - $T_{max} = 0.25 + \frac{\ln(1.20 / 0.15)}{1.20 - 0.15} = 0.25 + \frac{2.0794}{1.05} = 0.25 + 1.98 = 2.23\text{ h}$.
  - $C_{max} = \frac{200 \times 1.2}{20 \times 1.05} \times (e^{-0.15 \times 1.98} - e^{-1.2 \times 1.98}) = 11.43 \times (0.743 - 0.093) = 7.43\text{ mg/L}$.
  - $AUC_{0-\infty} = \frac{200}{0.15 \times 20} = 66.67\text{ mg}\cdot\text{h/L}$.
- **Lưu ý khi áp dụng trong IVIVC:** Phương pháp giải chập Wagner-Nelson ở Phân hệ 2 dựa trực tiếp trên giả định mô hình 1 ngăn đường uống này ($k_{10} \approx \lambda_z$).
"""
                )
                st.markdown("---")

            # 3.2 ORAL 2 NGĂN
            if 2 in target_comps:
                st.markdown("### 2. Mô hình 2 Ngăn — Đường Uống (2-Compartment Oral)")
                st.markdown(
                    r"""
**A. Cơ sở lý thuyết:**
- **Khái niệm & Nguyên lý:** Thuốc được hấp thu từ ống tiêu hóa vào ngăn trung tâm ($V_c$) theo bậc 1 ($k_a$), đồng thời trao đổi thuận nghịch với ngăn ngoại vi ($V_p$) qua cặp $k_{12}, k_{21}$ và thải trừ khỏi ngăn trung tâm qua $k_{10}$.
- **Đặc điểm Dược động học:** Kết hợp đồng thời động học hấp thu và động học phân bố mô. Sau khi thuốc đạt đỉnh $C_{max}$, thuốc vừa bị thải trừ vừa tiếp tục phân bố sâu vào mô ngoại vi.
- **Ý nghĩa Ngăn:** Phản ánh đúng bản chất sinh lý của các dược chất có thể tích phân bố mô đáng kể (như propranolol, ciprofloxacin, omeprazole).
- **Điều kiện Áp dụng:** Khớp mô hình ngăn đường uống ở Phân hệ 2 (Section 2.1) hoặc làm cơ sở cho phương pháp giải chập Loo-Riegelman.
"""
                )
                st.markdown("**B. Sơ đồ minh họa:**")
                st.markdown(get_compartment_svg(n_comp=2, is_oral=True, route="oral"), unsafe_allow_html=True)
                st.caption("Sơ đồ 2 ngăn Đường uống: Ống tiêu hóa ($D_{oral}, F$) $\\xrightarrow{k_a}$ Ngăn Trung tâm $\\underset{k_{21}}{\\overset{k_{12}}{\\rightleftharpoons}}$ Ngăn Ngoại vi, thải trừ $k_{10}$.")
                st.markdown(
                    r"""
**C. Hệ phương trình toán học:**
- **Hệ phương trình vi phân mô tả sự biến thiên ($t \ge T_{lag}$):**
  $$\frac{dX_{gi}}{dt} = -k_a X_{gi} \quad ; \quad \frac{dX_c}{dt} = k_a X_{gi} - (k_{10} + k_{12})X_c + k_{21}X_p \quad ; \quad \frac{dX_p}{dt} = k_{12}X_c - k_{21}X_p$$
- **Nghiệm giải tích nồng độ huyết tương $C(t)$ (với $t' = t - T_{lag} \ge 0$):**
  $$C(t) = \frac{F \cdot D_{oral} \cdot k_a}{V_c} \left[ \frac{k_{21} - \alpha}{(k_a - \alpha)(\beta - \alpha)} e^{-\alpha t'} + \frac{k_{21} - \beta}{(k_a - \beta)(\alpha - \beta)} e^{-\beta t'} + \frac{k_{21} - k_a}{(\alpha - k_a)(\beta - k_a)} e^{-k_a t'} \right]$$
  hoặc biểu diễn tương đương theo tích chập với các hệ số đáp ứng xung Bolus ($A_1, A_2$ và số mũ $\lambda_1, \lambda_2$):
  $$C(t) = \sum_{i=1}^{2} A_i \frac{k_a}{k_a - \lambda_i} \left(e^{-\lambda_i t'} - e^{-k_a t'}\right)$$

**D. Các thông số dược động học & Kết nối với Loo-Riegelman:**
- Các hằng số: $k_a, k_{10}, k_{12}, k_{21}$, thời gian trễ $T_{lag}$.
- Thể tích biểu kiến: $V_c/F, V_p/F, V_{dss}/F$.
- Thanh thải biểu kiến: $CL/F = k_{10} \cdot (V_c/F)$.
- **Kết nối cốt lõi với Phân hệ 2:** Phương pháp giải chập Loo-Riegelman (1968) và bản hiệu chỉnh giải tích Proost (1985) sử dụng chính bộ thông số vi mô $k_{10}, k_{12}, k_{21}$ của mô hình 2 ngăn này để tính lượng thuốc trong ngăn ngoại vi $X_p(t)/V_c$, khắc phục hoàn toàn nhược điểm ước lượng vọt của Wagner-Nelson.

**E. Minh họa và diễn giải kết quả:**
"""
                )
                st.markdown(get_pk_curve_svg(route="oral", n_comp=2), unsafe_allow_html=True)
                st.markdown(
                    r"""
- **Diễn giải hình dạng đường cong:** Đỉnh $C_{max}$ xuất hiện sớm và nhọn hơn so với 1 ngăn vì thuốc nhanh chóng thoát sang mô ngoại vi; sau đỉnh có một đoạn uốn chuyển tiếp rõ rệt (pha $\alpha$) trước khi chuyển sang pha thải trừ tuyến tính cuối $\beta$.
- **Ví dụ minh họa giả định:**
  - $D_{oral} = 250\text{ mg}$, $k_a = 1.50\text{ h}^{-1}$, $T_{lag} = 0.30\text{ h}$.
  - $A_1 = 15.0\text{ mg/L}, \lambda_1 = 1.0\text{ h}^{-1}$; $A_2 = 5.0\text{ mg/L}, \lambda_2 = 0.10\text{ h}^{-1}$.
  - Đường cong đạt đỉnh $C_{max} \approx 9.3\text{ mg/L}$ tại $T_{max} \approx 1.8\text{ h}$.
- **Lưu ý:** Khi khớp mô hình 2 ngăn đường uống, cần chú ý hiện tượng collinearity giữa $k_a$ và $\lambda_1$ nếu tốc độ hấp thu và tốc độ phân bố có độ lớn tương đương nhau ($k_a \approx \lambda_1$).
"""
                )
                st.markdown("---")

            # 3.3 ORAL 3 NGĂN
            if 3 in target_comps:
                st.markdown("### 3. Mô hình 3 Ngăn — Đường Uống (3-Compartment Oral)")
                st.markdown(
                    r"""
**A. Cơ sở lý thuyết:**
- **Khái niệm & Nguyên lý:** Thuốc được hấp thu từ đường tiêu hóa vào ngăn trung tâm ($V_c$) theo bậc 1 ($k_a$), đồng thời phân bố thuận nghịch sang 2 ngăn ngoại vi độc lập: Ngăn ngoại vi 1 nông ($V_{p1}$) và Ngăn ngoại vi 2 sâu ($V_{p2}$), và thải trừ bậc 1 khỏi ngăn trung tâm ($k_{10}$).
- **Đặc điểm Dược động học:**
  - *Hấp thu:* Hấp thu bậc 1 có thời gian trễ $T_{lag}$.
  - *Phân bố:* Quá trình phân bố đa pha gồm cân bằng nhanh với mô giàu mạch (pha $\alpha$) và chuyển dịch chậm vào mô mỡ hoặc cấu trúc tế bào sâu (pha $\beta$).
  - *Thải trừ:* Tạo ra một pha thải trừ cuối cực kỳ chậm ($\gamma$-phase) kéo dài nhiều ngày hoặc nhiều tuần do giải phóng từ từ từ ngăn sâu $V_{p2}$ ($k_{31} \ll k_{10}$).
- **Ý nghĩa Ngăn:** Mô tả các thuốc đường uống có thể tích phân bố rất lớn ($V_{dss} \gg 100\text{ L}$) và gắn kết mô sâu mạnh (ví dụ: amiodarone, chloroquine, hydroxychloroquine, itraconazole, digoxin).
- **Điều kiện Áp dụng:** Dữ liệu nghiên cứu lâm sàng lấy mẫu kéo dài và dày đặc, khẳng định sự tồn tại của 3 pha phân bố/thải trừ sau khi đạt đỉnh hấp thu.
"""
                )
                st.markdown("**B. Sơ đồ minh họa:**")
                st.markdown(get_compartment_svg(n_comp=3, is_oral=True, route="oral"), unsafe_allow_html=True)
                st.caption("Sơ đồ 3 ngăn Đường uống: Ống tiêu hóa ($D_{oral}, F$) $\\xrightarrow{k_a}$ Ngăn Trung tâm, trao đổi với Ngăn 2 ($k_{12}, k_{21}$) và Ngăn 3 ($k_{13}, k_{31}$), thải trừ $k_{10}$.")
                st.markdown(
                    r"""
**C. Hệ phương trình toán học:**
- **Hệ phương trình vi phân mô tả biến thiên lượng thuốc ($t \ge T_{lag}$):**
  $$\frac{dX_{gi}}{dt} = -k_a X_{gi} \quad ; \quad \frac{dX_c}{dt} = k_a X_{gi} - (k_{10} + k_{12} + k_{13})X_c + k_{21}X_{p1} + k_{31}X_{p2}$$
  $$\frac{dX_{p1}}{dt} = k_{12}X_c - k_{21}X_{p1} \quad ; \quad \frac{dX_{p2}}{dt} = k_{13}X_c - k_{31}X_{p2}$$
- **Nghiệm giải tích nồng độ huyết tương $C(t)$ (với $t' = t - T_{lag} \ge 0$):**
  $$C(t) = \sum_{i=1}^{3} A_i \frac{k_a}{k_a - \lambda_i} \left(e^{-\lambda_i t'} - e^{-k_a t'}\right) \quad (\lambda_1 > \lambda_2 > \lambda_3 > 0)$$
  trong đó $A_i$ là các hệ số biên độ UIR nhân với liều hấp thu $F \cdot D_{oral}$; $\lambda_1, \lambda_2, \lambda_3$ tương ứng với các hằng số pha $\alpha, \beta, \gamma$.

**D. Các thông số dược động học & Quan hệ Micro — Macro:**
- Microconstants: $k_a, k_{10}, k_{12}, k_{21}, k_{13}, k_{31}$, thời gian trễ $T_{lag}$.
- Thể tích biểu kiến: $V_c/F, V_{p1}/F, V_{p2}/F, V_{dss}/F$.
- Thanh thải biểu kiến: $CL/F = \frac{D_{oral}}{AUC_{0-\infty}}$, $Q_1/F = k_{12}(V_c/F)$, $Q_2/F = k_{13}(V_c/F)$.
- Các thời gian bán thải:
  - $t_{1/2,a} = \frac{\ln 2}{k_a}$ (Bán hấp thu).
  - $t_{1/2,\alpha} = \frac{\ln 2}{\lambda_1}$ (Phân bố nhanh).
  - $t_{1/2,\beta} = \frac{\ln 2}{\lambda_2}$ (Phân bố trung gian).
  - $t_{1/2,\gamma} = \frac{\ln 2}{\lambda_3}$ (Thải trừ pha cuối $\lambda_z$).

**E. Minh họa và diễn giải kết quả:**
"""
                )
                st.markdown(get_pk_curve_svg(route="oral", n_comp=3), unsafe_allow_html=True)
                st.markdown(
                    r"""
- **Diễn giải hình dạng đường cong:** Sau khi hấp thu đạt đỉnh $C_{max}$, nồng độ suy giảm nhanh trong pha $\alpha$, sau đó chuyển tiếp qua pha $\beta$, và cuối cùng là đuôi nồng độ cực thấp nhưng kéo dài dai dẳng (pha $\gamma$).
- **Ví dụ minh họa giả định:**
  - $D_{oral} = 100\text{ mg}$, $k_a = 2.0\text{ h}^{-1}$, $T_{lag} = 0.25\text{ h}$.
  - $A_1 = 10.0, \lambda_1 = 2.5\text{ h}^{-1}$; $A_2 = 6.0, \lambda_2 = 0.35\text{ h}^{-1}$; $A_3 = 3.0, \lambda_3 = 0.03\text{ h}^{-1}$.
  - Đỉnh $C_{max} \approx 7.5\text{ mg/L}$ tại $T_{max} \approx 1.2\text{ h}$; thời gian bán thải pha cuối $t_{1/2,\gamma} = 23.1\text{ h}$.
- **Cảnh báo nghiên cứu sinh về Nguy cơ Quá khớp (Overfitting):** Mô hình 3 ngăn đường uống có tới 7–8 tham số tự do ($k_a, T_{lag}, A_1, \lambda_1, A_2, \lambda_2, A_3, \lambda_3$). Nếu dữ liệu lấy mẫu không đủ dày ($N < 15$ điểm) hoặc có độ nhiễu lớn, ma trận Jacobian sẽ bị suy biến (*ill-conditioned*). Luôn phải kiểm tra chỉ số $AIC, BIC$ để đối chiếu với mô hình 2 ngăn trước khi quyết định lựa chọn mô hình 3 ngăn.
"""
                )
                st.markdown("---")

    with st.expander(
        "3. Phương trình Toán học & Giải thích Biến số (Mathematical Formulations & Parameter Nomenclature)",
        expanded=is_fullscreen or ("3." in target_sub),
    ):
        render_tab1_section_equations()

        st.markdown("---")
        st.markdown("**Bảng Tổng hợp Toàn diện Phương trình Toán học 9 Mô hình Dược động học Ngăn:**")
        st.markdown(
            r"""
| Đường dùng | Số ngăn | Hệ phương trình vi phân mô tả | Nghiệm giải tích nồng độ $C(t)$ | Hàm đáp ứng xung đơn vị UIR $c_{\delta}(t)$ |
| :--- | :--- | :--- | :--- | :--- |
| **IV Bolus** | **1 Ngăn** | $\frac{dX_c}{dt} = -k_{10}X_c$ | $C(t) = \frac{D_0}{V_c}e^{-k_{10}t}$ | $c_{\delta}(t) = \frac{1}{V_c}e^{-k_{10}t}$ |
| **IV Bolus** | **2 Ngăn** | $\frac{dX_c}{dt}=-(k_{10}+k_{12})X_c+k_{21}X_p$; $\frac{dX_p}{dt}=k_{12}X_c-k_{21}X_p$ | $C(t) = Ae^{-\alpha t} + Be^{-\beta t}$ | $c_{\delta}(t) = \frac{A}{D_0}e^{-\alpha t} + \frac{B}{D_0}e^{-\beta t}$ |
| **IV Bolus** | **3 Ngăn** | $\frac{dX_c}{dt}=-(k_{10}+k_{12}+k_{13})X_c+k_{21}X_{p1}+k_{31}X_{p2}$; $\frac{dX_{p1}}{dt}=k_{12}X_c-k_{21}X_{p1}$; $\frac{dX_{p2}}{dt}=k_{13}X_c-k_{31}X_{p2}$ | $C(t) = \sum_{i=1}^3 A_i e^{-\lambda_i t}$ | $c_{\delta}(t) = \sum_{i=1}^3 \frac{A_i}{D_0}e^{-\lambda_i t}$ |
| **IV Infusion** | **1 Ngăn** | $\frac{dX_c}{dt} = R(t) - k_{10}X_c$ | $C(t) = \frac{A_1}{k_{10}T_{inf}}(1-e^{-k_{10}\min(t,T_{inf})})e^{-k_{10}\max(0,t-T_{inf})}$ | $c_{\delta}(t) = \frac{A_1}{D_{ref}}e^{-k_{10}t}$ |
| **IV Infusion** | **2 Ngăn** | $\frac{dX_c}{dt}=R(t)-(k_{10}+k_{12})X_c+k_{21}X_p$; $\frac{dX_p}{dt}=k_{12}X_c-k_{21}X_p$ | $C(t) = \sum_{i=1}^2 \frac{A_i}{\lambda_i T_{inf}}(1-e^{-\lambda_i\min(t,T_{inf})})e^{-\lambda_i\max(0,t-T_{inf})}$ | $c_{\delta}(t) = \sum_{i=1}^2 \frac{A_i}{D_{ref}}e^{-\lambda_i t}$ |
| **IV Infusion** | **3 Ngăn** | $\frac{dX_c}{dt}=R(t)-(k_{10}+k_{12}+k_{13})X_c+k_{21}X_{p1}+k_{31}X_{p2}$; $\frac{dX_{p1}}{dt}=k_{12}X_c-k_{21}X_{p1}$; $\frac{dX_{p2}}{dt}=k_{13}X_c-k_{31}X_{p2}$ | $C(t) = \sum_{i=1}^3 \frac{A_i}{\lambda_i T_{inf}}(1-e^{-\lambda_i\min(t,T_{inf})})e^{-\lambda_i\max(0,t-T_{inf})}$ | $c_{\delta}(t) = \sum_{i=1}^3 \frac{A_i}{D_{ref}}e^{-\lambda_i t}$ |
| **Oral** | **1 Ngăn** | $\frac{dX_{gi}}{dt}=-k_a X_{gi}$; $\frac{dX_c}{dt}=k_a X_{gi}-k_{10}X_c$ | $C(t) = \frac{F D k_a}{V_c(k_a-k_{10})}(e^{-k_{10}t'}-e^{-k_a t'})$ | $c_{\delta}(t) = \frac{1}{V_c}e^{-k_{10}t}$ |
| **Oral** | **2 Ngăn** | $\frac{dX_{gi}}{dt}=-k_a X_{gi}$; $\frac{dX_c}{dt}=k_a X_{gi}-(k_{10}+k_{12})X_c+k_{21}X_p$; $\frac{dX_p}{dt}=k_{12}X_c-k_{21}X_p$ | $C(t) = \sum_{i=1}^2 A_i \frac{k_a}{k_a-\lambda_i}(e^{-\lambda_i t'}-e^{-k_a t'})$ | $c_{\delta}(t) = \sum_{i=1}^2 \frac{A_i}{F D}e^{-\lambda_i t}$ |
| **Oral** | **3 Ngăn** | $\frac{dX_{gi}}{dt}=-k_a X_{gi}$; $\frac{dX_c}{dt}=k_a X_{gi}-(k_{10}+k_{12}+k_{13})X_c+k_{21}X_{p1}+k_{31}X_{p2}$; $\frac{dX_{p1}}{dt}=k_{12}X_c-k_{21}X_{p1}$; $\frac{dX_{p2}}{dt}=k_{13}X_c-k_{31}X_{p2}$ | $C(t) = \sum_{i=1}^3 A_i \frac{k_a}{k_a-\lambda_i}(e^{-\lambda_i t'}-e^{-k_a t'})$ | $c_{\delta}(t) = \sum_{i=1}^3 \frac{A_i}{F D}e^{-\lambda_i t}$ |
"""
        )

    with st.expander(
        "4. Thuật ngữ (UI-Mapped Bilingual Technical Glossary)",
        expanded=is_fullscreen or ("4." in target_sub),
    ):
        render_tab1_section_glossary()

    with st.expander(
        "5. Câu hỏi Gợi ý & Chủ đề Tự học (Inquiry-Based Questions & Doctoral Self-Study Topics)",
        expanded=is_fullscreen or ("5." in target_sub),
    ):
        render_tab1_section_questions_and_self_learning()

    with st.expander(
        "6. Tài liệu Tham khảo (Authoritative Academic & Regulatory References)",
        expanded=is_fullscreen or ("6." in target_sub),
    ):
        render_tab1_section_references()


def _render_tab2_help(is_fullscreen: bool = False) -> None:
    target_sub = str(st.session_state.get("tab2_help_sub_section", ""))

    render_tab2_live_diagnostics_banner()
    render_tab2_navigation_banner()

    with st.expander(
        "1. Hướng dẫn Thao tác (Operational Guide & Practical SOP)",
        expanded=True if not target_sub else ("1." in target_sub),
    ):
        render_tab2_section_overview_and_sop()

    with st.expander(
        "2. Tóm tắt Lý thuyết (Sơ đồ Minh họa) & Tiêu chuẩn Pháp quy (Theory, Diagrams & Regulatory Standards)",
        expanded=True if not target_sub else ("2." in target_sub),
    ):
        render_tab2_section_theory_and_diagrams()

    with st.expander(
        "3. Phương trình Toán học & Giải thích Biến số (Mathematical Formulations & Parameter Nomenclature)",
        expanded=is_fullscreen or ("3." in target_sub),
    ):
        render_tab2_section_equations()

    with st.expander(
        "4. Thuật ngữ (UI-Mapped Bilingual Technical Glossary)",
        expanded=is_fullscreen or ("4." in target_sub),
    ):
        render_tab2_section_glossary()

    with st.expander(
        "5. Câu hỏi Gợi ý & Chủ đề Tự học (Inquiry-Based Questions & Doctoral Self-Study Topics)",
        expanded=is_fullscreen or ("5." in target_sub),
    ):
        render_tab2_section_questions_and_self_learning()

    with st.expander(
        "6. Tài liệu Tham khảo (Authoritative Academic & Regulatory References)",
        expanded=is_fullscreen or ("6." in target_sub),
    ):
        render_tab2_section_references()


# ==============================================================================
# PHÂN HỆ 3: MÔ HÌNH HÓA ĐỘNG HỌC HÒA TAN IN VITRO
# ==============================================================================
def _render_tab3_help(is_fullscreen: bool = False) -> None:
    target_sub = str(st.session_state.get("tab3_help_sub_section", ""))
    render_tab3_live_diagnostics_banner()
    render_tab3_navigation_banner()

    with st.expander(
        "1. Hướng dẫn Thao tác (Operational Guide, Parameters & Practical SOP)",
        expanded=is_fullscreen or (not target_sub) or ("1." in target_sub),
    ):
        render_tab3_section_overview_and_sop()

    with st.expander(
        "2. Tóm tắt Lý thuyết (Sơ đồ Minh họa) & Biện luận Khoa học (Theory, Diagrams & Biopharmaceutic Standards)",
        expanded=is_fullscreen or (not target_sub) or ("2." in target_sub),
    ):
        render_tab3_section_theory_and_diagrams()

    with st.expander(
        "3. Phương trình Toán học & Giải thích Biến số (Mathematical Formulations & Parameter Nomenclature)",
        expanded=is_fullscreen or ("3." in target_sub),
    ):
        render_tab3_section_equations()

    with st.expander(
        "4. Thuật ngữ (Searchable UI-Mapped Bilingual Technical Glossary)",
        expanded=is_fullscreen or ("4." in target_sub),
    ):
        render_tab3_section_glossary()

    with st.expander(
        "5. Câu hỏi Gợi ý & Chủ đề Tự học (Inquiry-Based Questions & Doctoral Self-Study Topics)",
        expanded=is_fullscreen or ("5." in target_sub),
    ):
        render_tab3_section_questions_and_self_learning()

    with st.expander(
        "6. Tài liệu Tham khảo (Authoritative Academic & Regulatory References)",
        expanded=is_fullscreen or ("6." in target_sub),
    ):
        render_tab3_section_references()

# ==============================================================================
# PHÂN HỆ 4: THIẾT LẬP TƯƠNG QUAN IN VITRO - IN VIVO (IVIVC MỨC A, B, C, D)
# ==============================================================================
def _render_tab4_help(is_fullscreen: bool = False) -> None:
    target_sub = str(st.session_state.get("tab4_help_sub_section", ""))
    render_tab4_live_diagnostics_banner()
    render_tab4_navigation_banner()

    with st.expander(
        "1. Hướng dẫn Thao tác (Operational Guide, Parameters & Practical SOP)",
        expanded=is_fullscreen or (not target_sub) or ("1." in target_sub),
    ):
        render_tab4_section_overview_and_sop()

    with st.expander(
        "2. Tóm tắt Lý thuyết (Sơ đồ Minh họa) & Biện luận Khoa học (Theory, Diagrams & Biopharmaceutic Standards)",
        expanded=is_fullscreen or (not target_sub) or ("2." in target_sub),
    ):
        render_tab4_section_theory_and_diagrams()

    with st.expander(
        "3. Phương trình Toán học & Giải thích Biến số (Mathematical Formulations & Parameter Nomenclature)",
        expanded=is_fullscreen or ("3." in target_sub),
    ):
        render_tab4_section_equations()

    with st.expander(
        "4. Thuật ngữ (Searchable UI-Mapped Bilingual Technical Glossary)",
        expanded=is_fullscreen or ("4." in target_sub),
    ):
        render_tab4_section_glossary()

    with st.expander(
        "5. Câu hỏi Gợi ý & Chủ đề Tự học (Inquiry-Based Questions & Doctoral Self-Study Topics)",
        expanded=is_fullscreen or ("5." in target_sub),
    ):
        render_tab4_section_questions_and_self_learning()

    with st.expander(
        "6. Tài liệu Tham khảo (Authoritative Academic & Regulatory References)",
        expanded=is_fullscreen or ("6." in target_sub),
    ):
        render_tab4_section_references()


# ==============================================================================
# PHÂN HỆ 5: THẨM ĐỊNH NỘI & NGOẠI MÔ HÌNH IVIVC QUA TÍCH CHẬP (CONVOLUTION)
# ==============================================================================
def _render_tab5_help(is_fullscreen: bool = False) -> None:
    target_sub = str(st.session_state.get("tab5_help_sub_section", ""))
    render_tab5_live_diagnostics_banner()
    render_tab5_navigation_banner()

    with st.expander(
        "1. Hướng dẫn Thao tác (Operational Guide, Parameters & Practical SOP)",
        expanded=is_fullscreen or (not target_sub) or ("1." in target_sub),
    ):
        render_tab5_section_overview_and_sop()

    with st.expander(
        "2. Tóm tắt Lý thuyết (Sơ đồ Minh họa) & Biện luận Khoa học (Theory, Diagrams & Biopharmaceutic Standards)",
        expanded=is_fullscreen or (not target_sub) or ("2." in target_sub),
    ):
        render_tab5_section_theory_and_diagrams()

    with st.expander(
        "3. Phương trình Toán học & Giải thích Biến số (Mathematical Formulations & Parameter Nomenclature)",
        expanded=is_fullscreen or ("3." in target_sub),
    ):
        render_tab5_section_equations()

    with st.expander(
        "4. Thuật ngữ (Searchable UI-Mapped Bilingual Technical Glossary)",
        expanded=is_fullscreen or ("4." in target_sub),
    ):
        render_tab5_section_glossary()

    with st.expander(
        "5. Câu hỏi Gợi ý & Chủ đề Tự học (Inquiry-Based Questions & Doctoral Self-Study Topics)",
        expanded=is_fullscreen or ("5." in target_sub),
    ):
        render_tab5_section_questions_and_self_learning()

    with st.expander(
        "6. Tài liệu Tham khảo (Authoritative Academic & Regulatory References)",
        expanded=is_fullscreen or ("6." in target_sub),
    ):
        render_tab5_section_references()

# ==============================================================================
# PHÂN HỆ 6: DỰ ĐOÁN ĐƠN LIỀU, ĐA LIỀU (SUPERPOSITION) & BIÊN TIÊU CHUẨN HÒA TAN
# ==============================================================================
def _render_tab6_help(is_fullscreen: bool = False) -> None:
    target_sub = str(st.session_state.get("tab6_help_sub_section", ""))
    render_tab6_live_diagnostics_banner()
    render_tab6_navigation_banner()

    with st.expander(
        "1. Hướng dẫn Thao tác (Operational Guide, Parameters & Practical SOP)",
        expanded=is_fullscreen or (not target_sub) or ("1." in target_sub),
    ):
        render_tab6_section_overview_and_sop()

    with st.expander(
        "2. Tóm tắt Lý thuyết (Sơ đồ Minh họa) & Biện luận Khoa học (Theory, Diagrams & Biopharmaceutic Standards)",
        expanded=is_fullscreen or (not target_sub) or ("2." in target_sub),
    ):
        render_tab6_section_theory_and_diagrams()

    with st.expander(
        "3. Phương trình Toán học & Giải thích Biến số (Mathematical Formulations & Parameter Nomenclature)",
        expanded=is_fullscreen or ("3." in target_sub),
    ):
        render_tab6_section_equations()

    with st.expander(
        "4. Thuật ngữ (Searchable UI-Mapped Bilingual Technical Glossary)",
        expanded=is_fullscreen or ("4." in target_sub),
    ):
        render_tab6_section_glossary()

    with st.expander(
        "5. Câu hỏi Gợi ý & Chủ đề Tự học (Inquiry-Based Questions & Doctoral Self-Study Topics)",
        expanded=is_fullscreen or ("5." in target_sub),
    ):
        render_tab6_section_questions_and_self_learning()

    with st.expander(
        "6. Tài liệu Tham khảo (Authoritative Academic & Regulatory References)",
        expanded=is_fullscreen or ("6." in target_sub),
    ):
        render_tab6_section_references()


# ==============================================================================
# PHÂN HỆ 7: MÔ PHỎNG THỬ NGHIỆM TƯƠNG ĐƯƠNG SINH HỌC ẢO (VIRTUAL BIOEQUIVALENCE - VBE)
# ==============================================================================
def _render_tab7_help(is_fullscreen: bool = False) -> None:
    target_sub = str(st.session_state.get("tab7_help_sub_section", ""))
    render_tab7_live_diagnostics_banner()
    render_tab7_navigation_banner()

    with st.expander(
        "1. Hướng dẫn Thao tác (Operational Guide, Parameters & Practical SOP)",
        expanded=is_fullscreen or (not target_sub) or ("1." in target_sub),
    ):
        render_tab7_section_overview_and_sop()

    with st.expander(
        "2. Tóm tắt Lý thuyết (Sơ đồ Minh họa) & Tiêu chuẩn Pháp quy (Theory, Diagrams & Regulatory Standards)",
        expanded=is_fullscreen or (not target_sub) or ("2." in target_sub),
    ):
        render_tab7_section_theory_and_diagrams()

    with st.expander(
        "3. Phương trình Toán học & Giải thích Biến số (Mathematical Formulations & Parameter Nomenclature)",
        expanded=is_fullscreen or ("3." in target_sub),
    ):
        render_tab7_section_equations()

    with st.expander(
        "4. Thuật ngữ (Searchable UI-Mapped Bilingual Technical Glossary)",
        expanded=is_fullscreen or ("4." in target_sub),
    ):
        render_tab7_section_glossary()

    with st.expander(
        "5. Câu hỏi Gợi ý & Chủ đề Tự học (Inquiry-Based Questions & Doctoral Self-Study Topics)",
        expanded=is_fullscreen or ("5." in target_sub),
    ):
        render_tab7_section_questions_and_self_learning()

    with st.expander(
        "6. Tài liệu Tham khảo (Authoritative Academic & Regulatory References)",
        expanded=is_fullscreen or ("6." in target_sub),
    ):
        render_tab7_section_references()
