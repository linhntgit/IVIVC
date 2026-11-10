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
import unicodedata

import streamlit as st
from components.svg_diagrams import (
    get_compartment_svg,
    get_pk_curve_svg,
    get_lti_deconvolution_svg,
    get_ivivc_pipeline_svg,
)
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
                if hasattr(st, "dialog") and st.button(
                    "↗️ Cửa sổ nổi",
                    key="btn_help_modal_side",
                    help="Mở cẩm nang dưới dạng cửa sổ nổi",
                    use_container_width=True,
                ):
                    _show_help_modal_dialog(active_tab, unit_info)

            viewed_chapter = _help_navigation(active_tab, key_prefix="side_help")
            _render_help_body(viewed_chapter, unit_info, is_fullscreen=False)


def _render_help_body(active_tab: str, unit_info: dict, is_fullscreen: bool = False) -> None:
    """Hiển thị chi tiết nội dung cẩm nang gồm bộ kiểm tra đơn vị và 6 mục con chuẩn mực cho Nghiên cứu sinh."""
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
    dose_ref = st.session_state.get("iv_dose", 100.0)
    t_inf = st.session_state.get("iv_t_inf", 1.0)
    weighting = st.session_state.get("iv_weighting", "Bình phương nghịch đảo (w = 1/Y_obs²)")
    locked_uir = st.session_state.get("locked_uir_model")
    is_oral = "Oral" in str(route) or "uống" in str(route)
    is_inf = "Infusion" in str(route) or "Truyền" in str(route)

    with st.container(border=True):
        st.markdown("🎯 **Trạng thái Ngữ cảnh Thực hành Phân hệ 1 (Live Workspace Diagnostics):**")
        inf_str = f" ($T_{{inf}} = {t_inf}\\text{{ h}}$)" if is_inf else ""
        st.markdown(
            f"- **Đường dùng tham chiếu:** `{route}`{inf_str} | **Liều $D_{{ref}}$:** `{dose_ref} mg`\n"
            f"- **Cấu trúc ngăn đang khảo sát:** `{n_comp} ngăn` | **Trọng số hồi quy WLS:** `{weighting}`"
        )
        if isinstance(locked_uir, dict) and locked_uir:
            l_comp = locked_uir.get("n_comp", n_comp)
            cl_val = locked_uir.get("CL")
            vdss_val = locked_uir.get("Vdss")
            k10_val = locked_uir.get("k10")
            aic_val = locked_uir.get("AIC")
            metrics_txt = []
            if isinstance(cl_val, (int, float)):
                metrics_txt.append(f"$CL = {cl_val:.3f}\\text{{ L/h}}$")
            if isinstance(vdss_val, (int, float)):
                metrics_txt.append(f"$V_{{dss}} = {vdss_val:.3f}\\text{{ L}}$")
            if isinstance(k10_val, (int, float)):
                metrics_txt.append(f"$k_{{10}} = {k10_val:.4f}\\text{{ h}}^{{-1}}$")
            if isinstance(aic_val, (int, float)):
                metrics_txt.append(f"$AIC = {aic_val:.2f}$")
            joined_m = " | ".join(metrics_txt) if metrics_txt else "Đã lưu bộ tham số đa mũ"
            st.caption(f"✅ **Mô hình UIR đã khóa ({l_comp} ngăn):** {joined_m}. Sẵn sàng truyền sang Phân hệ 2 & 5.")
        else:
            st.caption("⏳ **Chưa khóa mô hình UIR:** Hãy đối chiếu $AIC, BIC, R^2_{adj}$ giữa 1, 2, 3 ngăn và nhấn khóa mô hình tối ưu.")

    with st.expander("1. Hướng dẫn Thao tác (Operational Guide & Practical SOP)", expanded=True):
        st.markdown(
            r"""
- **Bước 1 — Khai báo Đường dùng & Liều tham chiếu ($D_{ref}$):**
  - Tại thanh cấu hình, chọn **Đường dùng tham chiếu**:
    - `Tiêm tĩnh mạch nhanh (IV Bolus)`: Áp dụng khi thuốc vào thẳng vòng tuần hoàn tức thời ($t \approx 0$).
    - `Truyền tĩnh mạch (IV Infusion)`: Bắt buộc khai báo thời gian truyền $T_{inf}$ (h).
    - `Dung dịch uống (Oral Solution / IR)`: Dùng khi thuốc không thể dùng đường tiêm trên người theo hướng dẫn US FDA (1997).
  - Nhập liều tham chiếu $D_{ref}$ (mg) tương ứng với dữ liệu thử nghiệm.
- **Bước 2 — Thiết lập Trọng số Hồi quy Phi tuyến (WLS Weighting):**
  - Khuyến nghị chọn `Bình phương nghịch đảo (w = 1/Y_obs²)` (*Constant CV% Weighting*) khi nồng độ trải rộng qua 2–3 bậc thập phân nhằm tránh bỏ sót pha thải trừ cuối $\lambda_z$.
  - Có thể chọn `Nghịch đảo (w = 1/Y_obs)` hoặc `Đồng nhất (w = 1)` để đối chiếu độ nhạy của thuật toán hồi quy.
- **Bước 3 — Nhập Dữ liệu Thực nghiệm:**
  - Nhập cặp $(t_i, C_{obs,i})$ vào bảng tương tác hoặc nhấn nút `Nạp dữ liệu mẫu` để lấy bộ dữ liệu chuẩn.
- **Bước 4 — Khớp Mô hình Đa ngăn Tuyến tính:**
  - Nhấn nút `Khớp 1, 2, 3 Ngăn`. Thuật toán Levenberg-Marquardt / Trust-Region kết hợp kỹ thuật bóc tách phần dư (*Residual Stripping / Feathering*) sẽ đồng thời ước lượng tham số cho cả 3 mô hình 1 ngăn, 2 ngăn và 3 ngăn.
- **Bước 5 — Đánh giá Tiêu chuẩn Thông tin & Khóa Mô hình UIR:**
  - Đối chiếu các chỉ số $AIC, BIC, R^2_{adj}, WSS, RMSE$. Chọn cấu trúc ngăn có $AIC$ và $BIC$ thấp nhất, các hằng số vi mô $k_{ij} > 0$ và có ý nghĩa sinh lý.
  - Tích chọn số ngăn tối ưu và bấm `Khóa Mô hình Đang chọn làm Hàm Tham chiếu UIR(t)` để lưu vào hệ thống, sẵn sàng cho Phân hệ 2 & 5.
"""
        )

    with st.expander("2. Tóm tắt Lý thuyết (Sơ đồ Minh họa) & Tiêu chuẩn Pháp quy (Theory, Diagrams & Regulatory Standards)", expanded=True):
        st.markdown(f"**Sơ đồ Mô hình Ngữ cảnh Hiện tại (*Live Model* — {route}, {n_comp} ngăn):**")
        st.markdown(get_compartment_svg(n_comp=n_comp, is_oral=is_oral, route=route), unsafe_allow_html=True)
        st.markdown(
            r"""
- **Bản chất Sinh lý của Các Ngăn Dược động học (*Physiological Compartmental Meaning*):**
  - **Ngăn trung tâm (*Central Compartment*, $X_c, V_c$):** Đại diện cho huyết tương và các cơ quan tưới máu dồi dào (tim, gan, thận, phổi, não), nơi thuốc đạt cân bằng phân bố gần như tức thời sau khi vào tuần hoàn chung.
  - **Ngăn ngoại vi nông (*Shallow Peripheral Compartment*, $X_{p1}, V_{p1}$):** Các mô tưới máu trung bình (cơ vân, da), trao đổi thuốc thuận nghịch với ngăn trung tâm qua cặp hằng số phân bố vi mô $k_{12}, k_{21}$.
  - **Ngăn ngoại vi sâu (*Deep Peripheral Compartment*, $X_{p2}, V_{p2}$ — khi chọn 3 ngăn):** Các mô tưới máu kém hoặc gắn kết thuốc mạnh (mô mỡ, xương), trao đổi qua cặp $k_{13}, k_{31}$, tạo ra pha thải trừ cuối rất chậm ($\gamma$-phase, $t_{1/2,\gamma}$) trên đồ thị bán lôgarit.
- **Lý thuyết Hệ thống Tuyến tính Bất biến theo Thời gian (*Linear Time-Invariant System — LTI*):**
  - Trong dược động học tuyến tính (khi quá trình phân bố và thải trừ không bị bão hòa), cơ thể hoạt động như một hệ thống LTI.
  - Hàm $c_{\delta}(t) = \text{UIR}(t)$ là đặc trưng truyền đạt nội tại (*System Transfer Characteristic*) của riêng dược chất trong cơ thể, hoàn toàn độc lập với dạng bào chế giải phóng kéo dài.
- **Nguyên lý Tiết kiệm Tham số (*Principle of Parsimony*) & Lựa chọn Mô hình:**
  - Thêm ngăn mới luôn làm giảm $WSS$, nhưng nếu giảm không đáng kể thì hình phạt $2p$ sẽ làm tăng $AIC$. Mô hình có $AIC$ và $BIC$ nhỏ nhất sẽ tránh được hiện tượng quá khớp (*overfitting*) và suy biến ma trận tham số (*parameter ill-conditioning*).
- **Chiến lược Chọn Trọng số Hồi quy Phi tuyến (*WLS Weighting Schemes*):**
  - **Đồng nhất ($w_i = 1$, *Uniform/OLS*):** Phù hợp khi sai số đồng nhất và nồng độ chỉ biến thiên trong khoảng hẹp.
  - **Bình phương nghịch đảo ($w_i = 1/Y_{obs}^2$, *Constant CV%*):** Bắt buộc khi nồng độ trải rộng $2 - 3$ bậc độ lớn để không bỏ qua pha thải trừ cuối $\lambda_z$, $V_{dss}$ và $AUC_{0-\infty}$.
- **Tiêu chuẩn Pháp quy Quốc tế (US FDA 1997, EMA):**
  - Hàm $\text{UIR}(t)$ lý tưởng nhất được xác định từ **tiêm tĩnh mạch nhanh (IV Bolus)** hoặc **truyền tĩnh mạch (IV Infusion)**. Khi dược chất không có dạng tiêm tĩnh mạch trên người vì lý do độc tính hoặc độ tan, US FDA (1997) cho phép dùng **dung dịch uống (Oral Solution)** hoặc **dạng giải phóng ngay (IR)** hấp thu rất nhanh ($k_a \gg \lambda_z$) làm tham chiếu tương đối.
"""
        )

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
                st.caption("Sơ đồ 2 ngăn IV Bolus: Liều $D_0 \to$ Ngăn 1 ($V_c, C_c$), trao đổi thuận nghịch $k_{12}, k_{21}$ với Ngăn 2 ($V_{p1}, C_{p1}$), thải trừ $k_{10}$ từ Ngăn 1.")
                st.markdown(
                    r"""
**C. Hệ phương trình toán học:**
- **Hệ phương trình vi phân mô tả sự biến thiên lượng thuốc:**
  $$\begin{cases} \frac{dX_c}{dt} = -(k_{10} + k_{12})X_c + k_{21}X_p, & X_c(0) = D_0 \\ \frac{dX_p}{dt} = k_{12}X_c - k_{21}X_p, & X_p(0) = 0 \end{cases}$$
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
                st.caption("Sơ đồ 3 ngăn IV Bolus: Liều $D_0 \to$ Ngăn 1 ($V_c$), trao đổi đồng thời với Ngăn 2 ($k_{12}, k_{21}$) và Ngăn 3 ($k_{13}, k_{31}$), thải trừ $k_{10}$ từ Ngăn 1.")
                st.markdown(
                    r"""
**C. Hệ phương trình toán học:**
- **Hệ phương trình vi phân mô tả động học 3 ngăn:**
  $$\begin{cases} \frac{dX_c}{dt} = -(k_{10} + k_{12} + k_{13})X_c + k_{21}X_{p1} + k_{31}X_{p2}, & X_c(0) = D_0 \\ \frac{dX_{p1}}{dt} = k_{12}X_c - k_{21}X_{p1}, & X_{p1}(0) = 0 \\ \frac{dX_{p2}}{dt} = k_{13}X_c - k_{31}X_{p2}, & X_{p2}(0) = 0 \end{cases}$$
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
  $$\frac{dX_c}{dt} = \begin{cases} R_0 - k_{10} X_c, & 0 \le t \le T_{inf} \\ -k_{10} X_c, & t > T_{inf} \end{cases}$$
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
  $$\begin{cases} \frac{dX_c}{dt} = R(t) - (k_{10} + k_{12})X_c + k_{21}X_p \\ \frac{dX_p}{dt} = k_{12}X_c - k_{21}X_p \end{cases} \quad \text{với } R(t) = \begin{cases} R_0 = D/T_{inf}, & 0 \le t \le T_{inf} \\ 0, & t > T_{inf} \end{cases}$$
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
  $$\begin{cases} \frac{dX_c}{dt} = R(t) - (k_{10} + k_{12} + k_{13})X_c + k_{21}X_{p1} + k_{31}X_{p2} \\ \frac{dX_{p1}}{dt} = k_{12}X_c - k_{21}X_{p1} \\ \frac{dX_{p2}}{dt} = k_{13}X_c - k_{31}X_{p2} \end{cases} \quad \text{với } R(t) = \begin{cases} R_0, & 0 \le t \le T_{inf} \\ 0, & t > T_{inf} \end{cases}$$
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
  $$\begin{cases} \frac{dX_{gi}}{dt} = -k_a X_{gi}, & X_{gi}(T_{lag}) = F \cdot D_{oral} \\ \frac{dX_c}{dt} = k_a X_{gi} - k_{10} X_c, & X_c(T_{lag}) = 0 \end{cases}$$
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
  $$\begin{cases} \frac{dX_{gi}}{dt} = -k_a X_{gi} \\ \frac{dX_c}{dt} = k_a X_{gi} - (k_{10} + k_{12})X_c + k_{21}X_p \\ \frac{dX_p}{dt} = k_{12}X_c - k_{21}X_p \end{cases}$$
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
  $$\begin{cases} \frac{dX_{gi}}{dt} = -k_a X_{gi} \\ \frac{dX_c}{dt} = k_a X_{gi} - (k_{10} + k_{12} + k_{13})X_c + k_{21}X_{p1} + k_{31}X_{p2} \\ \frac{dX_{p1}}{dt} = k_{12}X_c - k_{21}X_{p1} \\ \frac{dX_{p2}}{dt} = k_{13}X_c - k_{31}X_{p2} \end{cases}$$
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

    with st.expander("3. Phương trình Toán học & Giải thích Biến số (Mathematical Formulations & Parameter Nomenclature)", expanded=is_fullscreen):
        st.markdown("**1. Bảng Tổng hợp Toàn diện Phương trình Toán học 9 Mô hình Dược động học Ngăn:**")
        st.markdown(
            r"""
| Đường dùng | Số ngăn | Hệ phương trình vi phân mô tả | Nghiệm giải tích nồng độ $C(t)$ | Hàm đáp ứng xung đơn vị UIR $c_{\delta}(t)$ |
| :--- | :--- | :--- | :--- | :--- |
| **IV Bolus** | **1 Ngăn** | $\frac{dX_c}{dt} = -k_{10}X_c$ | $C(t) = \frac{D_0}{V_c}e^{-k_{10}t}$ | $c_{\delta}(t) = \frac{1}{V_c}e^{-k_{10}t}$ |
| **IV Bolus** | **2 Ngăn** | $\begin{cases}\frac{dX_c}{dt}=-(k_{10}+k_{12})X_c+k_{21}X_p\\\frac{dX_p}{dt}=k_{12}X_c-k_{21}X_p\end{cases}$ | $C(t) = Ae^{-\alpha t} + Be^{-\beta t}$ | $c_{\delta}(t) = \frac{A}{D_0}e^{-\alpha t} + \frac{B}{D_0}e^{-\beta t}$ |
| **IV Bolus** | **3 Ngăn** | $\begin{cases}\frac{dX_c}{dt}=-(k_{10}+k_{12}+k_{13})X_c+k_{21}X_{p1}+k_{31}X_{p2}\\\frac{dX_{p1}}{dt}=k_{12}X_c-k_{21}X_{p1}\\\frac{dX_{p2}}{dt}=k_{13}X_c-k_{31}X_{p2}\end{cases}$ | $C(t) = \sum_{i=1}^3 A_i e^{-\lambda_i t}$ | $c_{\delta}(t) = \sum_{i=1}^3 \frac{A_i}{D_0}e^{-\lambda_i t}$ |
| **IV Infusion** | **1 Ngăn** | $\frac{dX_c}{dt} = R(t) - k_{10}X_c$ | $C(t) = \frac{A_1}{k_{10}T_{inf}}(1-e^{-k_{10}\min(t,T_{inf})})e^{-k_{10}\max(0,t-T_{inf})}$ | $c_{\delta}(t) = \frac{A_1}{D_{ref}}e^{-k_{10}t}$ |
| **IV Infusion** | **2 Ngăn** | $\begin{cases}\frac{dX_c}{dt}=R(t)-(k_{10}+k_{12})X_c+k_{21}X_p\\\frac{dX_p}{dt}=k_{12}X_c-k_{21}X_p\end{cases}$ | $C(t) = \sum_{i=1}^2 \frac{A_i}{\lambda_i T_{inf}}(1-e^{-\lambda_i\min(t,T_{inf})})e^{-\lambda_i\max(0,t-T_{inf})}$ | $c_{\delta}(t) = \sum_{i=1}^2 \frac{A_i}{D_{ref}}e^{-\lambda_i t}$ |
| **IV Infusion** | **3 Ngăn** | $\begin{cases}\frac{dX_c}{dt}=R(t)-(k_{10}+k_{12}+k_{13})X_c+k_{21}X_{p1}+k_{31}X_{p2}\\\frac{dX_{p1}}{dt}=k_{12}X_c-k_{21}X_{p1}\\\frac{dX_{p2}}{dt}=k_{13}X_c-k_{31}X_{p2}\end{cases}$ | $C(t) = \sum_{i=1}^3 \frac{A_i}{\lambda_i T_{inf}}(1-e^{-\lambda_i\min(t,T_{inf})})e^{-\lambda_i\max(0,t-T_{inf})}$ | $c_{\delta}(t) = \sum_{i=1}^3 \frac{A_i}{D_{ref}}e^{-\lambda_i t}$ |
| **Oral** | **1 Ngăn** | $\begin{cases}\frac{dX_{gi}}{dt}=-k_a X_{gi}\\\frac{dX_c}{dt}=k_a X_{gi}-k_{10}X_c\end{cases}$ | $C(t) = \frac{F D k_a}{V_c(k_a-k_{10})}(e^{-k_{10}t'}-e^{-k_a t'})$ | $c_{\delta}(t) = \frac{1}{V_c}e^{-k_{10}t}$ |
| **Oral** | **2 Ngăn** | $\begin{cases}\frac{dX_{gi}}{dt}=-k_a X_{gi}\\\frac{dX_c}{dt}=k_a X_{gi}-(k_{10}+k_{12})X_c+k_{21}X_p\\\frac{dX_p}{dt}=k_{12}X_c-k_{21}X_p\end{cases}$ | $C(t) = \sum_{i=1}^2 A_i \frac{k_a}{k_a-\lambda_i}(e^{-\lambda_i t'}-e^{-k_a t'})$ | $c_{\delta}(t) = \sum_{i=1}^2 \frac{A_i}{F D}e^{-\lambda_i t}$ |
| **Oral** | **3 Ngăn** | $\begin{cases}\frac{dX_{gi}}{dt}=-k_a X_{gi}\\\frac{dX_c}{dt}=k_a X_{gi}-(k_{10}+k_{12}+k_{13})X_c+k_{21}X_{p1}+k_{31}X_{p2}\\\frac{dX_{p1}}{dt}=k_{12}X_c-k_{21}X_{p1}\\\frac{dX_{p2}}{dt}=k_{13}X_c-k_{31}X_{p2}\end{cases}$ | $C(t) = \sum_{i=1}^3 A_i \frac{k_a}{k_a-\lambda_i}(e^{-\lambda_i t'}-e^{-k_a t'})$ | $c_{\delta}(t) = \sum_{i=1}^3 \frac{A_i}{F D}e^{-\lambda_i t}$ |
"""
        )

        st.markdown("**2. Biểu diễn Hệ Vi phân Ma trận Tuyến tính Tổng quát (State-Space Matrix Representation):**")
        st.latex(r"\frac{d\mathbf{X}(t)}{dt} = \mathbf{K} \mathbf{X}(t) + \mathbf{R}(t) \quad ; \quad C(t) = \mathbf{H} \mathbf{X}(t)")
        st.markdown(
            r"""
Với mô hình 3 ngăn:
$$\mathbf{X}(t) = \begin{bmatrix} X_c(t) \\ X_{p1}(t) \\ X_{p2}(t) \end{bmatrix} \quad ; \quad \mathbf{K} = \begin{bmatrix} -(k_{10}+k_{12}+k_{13}) & k_{21} & k_{31} \\ k_{12} & -k_{21} & 0 \\ k_{13} & 0 & -k_{31} \end{bmatrix} \quad ; \quad \mathbf{H} = \begin{bmatrix} \frac{1}{V_c} & 0 & 0 \end{bmatrix}$$
Nghiệm giải tích dạng ma trận mũ: $\mathbf{X}(t) = e^{\mathbf{K}t}\mathbf{X}(0) + \int_0^t e^{\mathbf{K}(t-\tau)}\mathbf{R}(\tau)\,d\tau$.
"""
        )

        st.markdown("**3. Thuật toán Tách Phần dư (Method of Residuals / Feathering) Bóc tách 3 Pha:**")
        st.latex(r"\begin{aligned} \text{Pha cuối: } & \ln C(t) \approx \ln C_3 - \lambda_3 t \implies R_1(t) = C_{obs}(t) - C_3 e^{-\lambda_3 t} \\ \text{Pha trung gian: } & \ln R_1(t) \approx \ln C_2 - \lambda_2 t \implies R_2(t) = R_1(t) - C_2 e^{-\lambda_2 t} \\ \text{Pha nhanh: } & \ln R_2(t) \approx \ln C_1 - \lambda_1 t \end{aligned}")

        st.markdown("**4. Bảng Tra cứu Thứ nguyên và Đơn vị Chuẩn Quốc tế:**")
        st.markdown(
            r"""
| Ký hiệu | Tên gọi chuẩn Quốc tế (Bilingual) | Thứ nguyên | Đơn vị Chuẩn | Ý nghĩa & Công thức liên hệ |
| :--- | :--- | :--- | :--- | :--- |
| $c_{\delta}(t)$ | *Unit Impulse Response (UIR)* | $[L]^{-3}$ | $\text{L}^{-1}$ | Đáp ứng nồng độ xung Dirac đơn vị: $c_{\delta}(t) = C(t)/D$ |
| $A_i, C_i$ | *Macro-constant Amplitudes* | $[M][L]^{-3}$ | $\text{mg/L}$ | Hệ số biên độ tại $t=0$ của từng pha phân rã hàm mũ |
| $\lambda_i, \alpha, \beta, \gamma$ | *Hybrid Rate Constants* | $[T]^{-1}$ | $\text{h}^{-1}$ | Hằng số tốc độ lai suy ra từ độ dốc của từng pha trên semi-log |
| $k_{10}, k_e$ | *Elimination Rate Constant* | $[T]^{-1}$ | $\text{h}^{-1}$ | Hằng số tốc độ thải trừ bậc 1 khỏi ngăn trung tâm: $k_{10} = CL / V_c$ |
| $k_{12}, k_{21}, k_{13}, k_{31}$ | *Distribution Micro-constants* | $[T]^{-1}$ | $\text{h}^{-1}$ | Hằng số tốc độ trao đổi giữa ngăn trung tâm và các ngăn ngoại vi |
| $k_a$ | *Absorption Rate Constant* | $[T]^{-1}$ | $\text{h}^{-1}$ | Hằng số tốc độ hấp thu bậc 1 từ ống tiêu hóa vào máu |
| $T_{lag}$ | *Absorption Lag Time* | $[T]$ | $\text{h}$ | Thời gian tiềm tàng trước khi bắt đầu hấp thu |
| $V_c$ | *Central Volume of Distribution* | $[L]^3$ | $\text{L}$ | Thể tích ngăn trung tâm: $V_c = D_0 / \sum A_i$ |
| $V_p, V_{p1}, V_{p2}$ | *Peripheral Volumes* | $[L]^3$ | $\text{L}$ | Thể tích ngăn ngoại vi: $V_{pi} = V_c (k_{1i} / k_{i1})$ |
| $V_{dss}$ | *Steady-State Volume of Distribution* | $[L]^3$ | $\text{L}$ | Thể tích phân bố ở trạng thái cân bằng: $V_{dss} = V_c + \sum V_{pi} = CL \times MRT_{IV}$ |
| $CL$ | *Total Body Clearance* | $[L]^3[T]^{-1}$ | $\text{L/h}$ | Độ thanh thải toàn thân: $CL = D / AUC_{0-\infty} = k_{10} V_c$ |
| $Q, Q_1, Q_2$ | *Inter-compartmental Clearance* | $[L]^3[T]^{-1}$ | $\text{L/h}$ | Độ thanh thải liên ngăn: $Q_i = k_{1i} V_c = k_{i1} V_{pi}$ |
| $t_{1/2,\alpha}, t_{1/2,\beta}, t_{1/2,\gamma}$ | *Phase Half-lives* | $[T]$ | $\text{h}$ | Thời gian bán thải của từng pha: $t_{1/2,i} = \ln(2) / \lambda_i$ |
| $AUC_{0-\infty}$ | *Area Under the Curve* | $[M][L]^{-3}[T]$ | $\text{mg}\cdot\text{h/L}$ | Diện tích dưới đường cong nồng độ: $\int_0^\infty C(t)dt = \sum A_i / \lambda_i$ |
| $MRT$ | *Mean Residence Time* | $[T]$ | $\text{h}$ | Thời gian lưu trung bình của phân tử thuốc: $AUMC / AUC$ |
| $WSS, AIC, BIC, R^2_{adj}$ | *Goodness-of-Fit Criteria* | — | — | Tiêu chuẩn thống kê đánh giá và lựa chọn cấu trúc ngăn tối ưu |
"""
        )

    with st.expander("4. Thuật ngữ (UI-Mapped Bilingual Technical Glossary)", expanded=is_fullscreen):
        st.markdown(
            r"""
- **Hàm Đáp ứng Xung Đơn vị (*Unit Impulse Response — UIR*, $c_{\delta}(t)$):** Đáp ứng nồng độ huyết tương theo thời gian khi đưa tức thời $1$ đơn vị liều dược chất vào ngăn trung tâm (đáp ứng với xung Dirac $\delta(t)$).
- **Tổng Bình phương Sai số có Trọng số (*Weighted Sum of Squares — $WSS$*):** Hàm mục tiêu tối thiểu hóa trong hồi quy phi tuyến: $WSS = \sum w_i (C_{obs,i} - C_{pred,i})^2$.
- **Tiêu chuẩn Thông tin Akaike & Bayesian (*$AIC$ & $BIC$*):** Chỉ số đánh giá chất lượng mô hình có phạt số lượng tham số $p$ ($AIC = N\ln(WSS) + 2p$; $BIC = N\ln(WSS) + p\ln N$). Giá trị càng nhỏ (hoặc càng âm) thì mô hình càng tối ưu.
- **Hệ số Xác định Hiệu chỉnh (*Adjusted R-Squared — $R^2_{adj}$*):** Hệ số $R^2$ đã hiệu chỉnh theo bậc tự do $df = N - p$, giúp so sánh công bằng giữa mô hình 1 ngăn ($p=2$), 2 ngăn ($p=4$) và 3 ngăn ($p=6$).
- **Hằng số Lai / Vĩ mô (*Macro-constants*, $A_i, \lambda_i$) vs. Hằng số Vi mô (*Micro-constants*, $k_{10}, k_{12}, k_{21}, k_{13}, k_{31}$):** Các tham số $A_i, \lambda_i$ đọc trực tiếp từ độ dốc và tung độ gốc đồ thị bán lôgarit; từ đó giải hệ phương trình Viète để suy ra các hằng số tốc độ trao đổi chất thực sự giữa các ngăn sinh lý ($k_{ij}$).
- **Thể tích Phân bố ở Trạng thái Cân bằng (*Steady-State Volume of Distribution — $V_{dss}$*):** Tổng thể tích phân bố của ngăn trung tâm và tất cả các ngăn ngoại vi khi tốc độ trao đổi thuốc giữa máu và mô đạt cân bằng động ($V_{dss} = V_c + V_{p1} + V_{p2} = CL \times MRT_{IV}$).
- **Phương pháp Tách phần dư (*Method of Residuals / Feathering / Stripping*):** Kỹ thuật bóc tách tuần tự từ pha chậm nhất ($\lambda_n$) ngược về các pha phân bố nhanh hơn để tạo bộ giá trị khởi tạo thông minh (*Smart Initial Guesses*) cho thuật toán tối ưu hóa Levenberg-Marquardt / Trust-Region.
- **Động học Đảo pha (*Flip-Flop Kinetics*):** Tình huống trong đó hằng số tốc độ hấp thu nhỏ hơn hằng số tốc độ thải trừ ($k_a < k_{10}$), dẫn đến độ dốc pha cuối trên đồ thị nồng độ phản ánh tốc độ hấp thu thay vì tốc độ thải trừ.
"""
        )

    with st.expander("5. Câu hỏi Gợi ý & Chủ đề Tự học (Inquiry-Based Questions & Doctoral Self-Study Topics)", expanded=is_fullscreen):
        st.markdown(
            f"""
- **❓ Câu hỏi Thực nghiệm & Tư duy Phản biện (Gắn với cấu hình hiện tại: `{n_comp} ngăn`, trọng số `{weighting}`):**
  1. *Hãy thử chuyển đổi qua lại giữa 3 mức trọng số (`Uniform w = 1`, `w = 1/Y_obs`, `w = 1/Y_obs²`) ngay trên Phân hệ 1: Tại sao khi dùng $w_i = 1/Y_{{obs}}^2$, giá trị ước lượng hằng số tốc độ pha cuối $\\lambda_n$ ($t_{{1/2,\\beta}}$ hoặc $t_{{1/2,\\gamma}}$) và thể tích phân bố cân bằng $V_{{dss}}$ lại ổn định và sát thực tế sinh lý hơn hẳn so với $w_i = 1$?*
  2. *So sánh bảng thông số giữa mô hình 1, 2 và 3 ngăn trên tập dữ liệu hiện tại: Nếu mô hình 3 ngăn có $WSS$ thấp hơn một chút nhưng $AIC$ và $BIC$ lại cao hơn mô hình 2 ngăn (hoặc tỷ số $\\lambda_2 / \\lambda_3 \\approx 1$), hiện tượng suy biến ma trận Jacobian (*Collinearity / Parameter Ill-conditioning*) sẽ gây hậu quả gì khi truyền bộ hằng số vi mô sang phương pháp Loo-Riegelman ở Phân hệ 2?*
  3. *Nếu bạn chuyển đường dùng tham chiếu sang `Truyền tĩnh mạch (IV Infusion)` với thời gian truyền $T_{{inf}} = {t_inf}\\text{{ h}}$, hệ thống khử ảnh hưởng của thời gian truyền như thế nào để quy đổi hệ số biên độ về trạng thái xung Dirac tức thời $A_{{i,\\text{{bolus}}}}$?*
  4. *Trong trường hợp nào một thuốc đường uống biểu hiện hiện tượng động học đảo pha (*Flip-Flop Kinetics*), và làm thế nào để chứng minh độc lập sự tồn tại của hiện tượng này nếu không có dữ liệu tiêm tĩnh mạch?*
- **🔬 Chủ đề Nghiên cứu Chuyên sâu Gợi ý cho Nghiên cứu sinh Tiến sĩ:**
  - **Khả năng định danh cấu trúc & thực nghiệm (*Structural & Practical Identifiability*):** Phân tích ma trận thông tin Fisher (*Fisher Information Matrix — FIM*), hiệp phương sai tiệm cận và số điều kiện (*Condition Number*) trong hồi quy đa mũ 3 ngăn.
  - **Mô hình Hiệu ứng Hỗn hợp Phi tuyến (*Nonlinear Mixed-Effects Modeling — NLME / PopPK*):** Cách ước lượng hàm $\\text{{UIR}}(t)$ quần thể và ma trận phương sai liên cá thể $\\Omega$ khi dữ liệu tĩnh mạch thu thập thưa (*sparse sampling*).
  - **Động học phi tuyến Michaelis-Menten (*Capacity-Limited Elimination*):** Nhận diện sự vi phạm giả thiết hệ thống LTI khi độ thanh thải $CL = V_{{max}}/(K_m + C)$ phụ thuộc nồng độ.
"""
        )

    with st.expander("6. Tài liệu Tham khảo (Authoritative Academic & Regulatory References)", expanded=is_fullscreen):
        st.markdown(
            r"""
1. Chow, S. C., & Liu, J. P. (2008). *Design and Analysis of Bioavailability and Bioequivalence Studies* (3rd ed.). Chapman & Hall/CRC.
2. Gibaldi, M., & Perrier, D. (1982). *Pharmacokinetics* (2nd ed.). Marcel Dekker, New York. *(Chương 1–3: Mô hình một ngăn, hai ngăn và ba ngăn tuyến tính đường IV Bolus, Infusion và Oral).*
3. Gabrielsson, J., & Weiner, D. (2016). *Pharmacokinetic and Pharmacodynamic Data Analysis: Concepts and Applications* (5th ed.). Swedish Pharmaceutical Press. *(Chiến lược chọn trọng số WLS, chẩn đoán WRES, định danh tham số).*
4. US FDA (1997). *Guidance for Industry: Extended Release Oral Dosage Forms: Development, Evaluation, and Application of In Vitro/In Vivo Correlations*. Center for Drug Evaluation and Research (CDER).
5. Wagner, J. G. (1976). Linear pharmacokinetic equations allowing direct calculation of many needed pharmacokinetic parameters from the coefficients and exponents of polyexponential equations which have been fitted to the data. *Journal of Pharmacokinetics and Biopharmaceutics*, 4(5), 443–467.
6. Rowland, M., & Tozer, T. N. (2011). *Clinical Pharmacokinetics and Pharmacodynamics: Concepts and Applications* (4th ed.). Lippincott Williams & Wilkins.
7. Proost, J. H. (1985). Wagner's exact Loo-Riegelman equation: the need for a criterion to choose between the linear and logarithmic trapezoidal rule. *Journal of Pharmaceutical Sciences*, 74(7), 793–794.
"""
        )


def _render_tab2_help(is_fullscreen: bool = False) -> None:
    deconv_m = st.session_state.get("ui_tab2_deconv_m", "Giải chập Số học (Volterra - Tikhonov)")
    tik_lambda = st.session_state.get("deconv_tikhonov_lambda", 0.01)
    cmp_form = st.session_state.get("ui_tab2_compare_form", "Tất cả công thức")
    n_comp_oral = st.session_state.get("sel_n_comp_oral", 1)
    use_tlag = st.session_state.get("use_tlag_oral", False)
    oral_dict = st.session_state.get("df_oral_dict", {})
    n_forms = len(oral_dict) if isinstance(oral_dict, dict) else 0

    with st.container(border=True):
        st.markdown("🎯 **Trạng thái Ngữ cảnh Thực hành Phân hệ 2 (Live Workspace Diagnostics):**")
        lam_info = f" (Hệ số làm mượt Tikhonov $\\lambda = {tik_lambda:.3f}$)" if "Volterra" in str(deconv_m) or "Tikhonov" in str(deconv_m) else ""
        tlag_str = "Có $T_{lag}$" if use_tlag else "Không dùng $T_{lag}$"
        st.markdown(
            f"- **Số công thức đường uống đang nạp:** `{n_forms} công thức` | **Công thức đang soi:** `{cmp_form}`\n"
            f"- **Phương pháp Giải chập đang chọn:** `{deconv_m}`{lam_info}\n"
            f"- **Cấu hình khớp Mô hình Ngăn Đường uống:** `{n_comp_oral} ngăn hấp thu bậc 1 ({tlag_str})`"
        )
        if "Wagner-Nelson" in str(deconv_m):
            st.caption("ℹ️ **Lưu ý học thuật:** Bạn đang chọn *Wagner-Nelson (1 ngăn)*. Nếu thuốc có pha phân bố ngoại vi rõ rệt (2 ngăn ở Phân hệ 1), phương pháp này sẽ bỏ qua lượng thuốc trong mô $X_p(t)/V_c$ và làm ước lượng vọt tốc độ hấp thu đầu kỳ.")
        elif "Loo-Riegelman" in str(deconv_m):
            st.caption("ℹ️ **Lưu ý học thuật:** Bạn đang chọn *Loo-Riegelman (2 ngăn - Proost 1985)*. Hệ thống sử dụng bộ hằng số vi mô $k_{10}, k_{12}, k_{21}$ từ Phân hệ 1 để tính chính xác lượng thuốc phân bố vào ngăn ngoại vi.")
        else:
            st.caption("ℹ️ **Lưu ý học thuật:** Bạn đang chọn *Giải chập Số học Volterra - Tikhonov*. Đây là phương pháp tổng quát nhất (khuyến nghị bởi FDA), áp dụng đúng cho mọi số ngăn (1, 2, 3 ngăn) của hàm đáp ứng xung $c_{\\delta}(t)$.")

    with st.expander("1. Hướng dẫn Thao tác (Operational Guide & Practical SOP)", expanded=True):
        st.markdown(
            r"""
- **Bước 1 — Quản lý Danh mục Công thức Đường uống:**
  - Nhập danh mục công thức thuốc: Khuyến nghị tối thiểu 3 công thức có tốc độ giải phóng khác biệt (Chậm, Trung bình, Nhanh).
  - Sử dụng nút `➕ Thêm công thức mới` hoặc `🗑️ Xóa công thức đã chọn` để cấu hình danh sách nghiên cứu (hoặc bấm `🔄 Nạp lại 3 công thức mẫu`).
- **Bước 2 — Khai báo Liều lượng ($D_{oral}$) & Nhập Dữ liệu Nồng độ - Thời gian:**
  - Với từng công thức, nhập liều dùng đường uống $D_{oral}$ (mg).
  - Nhập liệu bảng thực nghiệm nồng độ máu theo thời gian $(t_i, C_{obs,i})$ cho từng công thức.
- **Bước 3 — Cập nhật Phân tích Không ngăn (NCA) & Giải chập:**
  - Nhấn nút `⚡ Cập nhật NCA & Giải chập`. Hệ thống sẽ tự động tính toán toàn bộ thông số NCA ($C_{max}, T_{max}, AUC_{0-t}, AUC_{0-\infty}, \%AUC_{extrap}, MRT_{oral}, F\%$) và chạy đồng thời 3 thuật toán giải chập.
- **Bước 4 — Khớp Mô hình Ngăn Đường uống (Ước lượng $k_a$ & $T_{lag}$):**
  - Trong khung Khớp Mô hình Ngăn, chọn công thức, số ngăn phân bố (1, 2 hoặc 3 ngăn hấp thu bậc 1), tích chọn `Có thời gian tiềm tàng (Tlag)` nếu có pha trễ ban đầu, rồi bấm `Khớp Mô hình Ngăn`.
- **Bước 5 — Lựa chọn Phương pháp Giải chập & Tinh chỉnh Điều chuẩn Tikhonov:**
  - Chọn phương pháp giải chập: `Giải chập Số học (Volterra - Tikhonov)` (khuyến nghị chuẩn FDA/EMA), `Wagner-Nelson (1 ngăn)` hoặc `Loo-Riegelman (2 ngăn - Proost 1985)`.
  - Nếu dùng *Volterra - Tikhonov*, tinh chỉnh thanh trượt hệ số điều chuẩn $\lambda \in [0.00, 0.20]$ để triệt tiêu dao động răng cưa mà không làm bẹt đỉnh tốc độ hấp thu $R_{in}(t)$.
- **Bước 6 — Soi Chi tiết Bảng Hộp trắng Toán học:**
  - Mở expander `🔍 Xem bảng tính chi tiết từng bước: Chuỗi Phép chập Dự đoán Ngược` để kiểm tra từng bước tính trung gian (ma trận Volterra hoặc tích phân số học Loo-Riegelman).
"""
        )

    with st.expander("2. Tóm tắt Lý thuyết (Sơ đồ Minh họa) & Tiêu chuẩn Pháp quy (Theory, Diagrams & Regulatory Standards)", expanded=True):
        st.markdown("**1. Sơ đồ Hệ thống Tuyến tính Bất biến theo Thời gian (*LTI System — Deconvolution*):**")
        st.markdown(get_lti_deconvolution_svg(), unsafe_allow_html=True)
        st.markdown(f"**2. Sơ đồ Hấp thu Đường uống vào Mô hình {n_comp_oral} Ngăn (*Oral {n_comp_oral}-Compartment Model*):**")
        st.markdown(get_compartment_svg(n_comp=int(n_comp_oral) if str(n_comp_oral).isdigit() else 2, is_oral=True, route="oral"), unsafe_allow_html=True)
        st.markdown(
            r"""
- **Bản chất Sinh dược học của Phép Giải chập (*Biopharmaceutics Meaning of Deconvolution*):**
  - Giải chập (*Deconvolution*) là phép toán ngược nhằm bóc tách đường cong nồng độ huyết tương quan sát được $C_{oral}(t)$ thành hai thành phần độc lập: **Tốc độ hấp thu thuốc vào tuần hoàn chung $R_{in}(t)$** (hoặc phân suất liều hấp thu $\%F_{abs}(t)$) và **Hàm đáp ứng xung đơn vị $c_{\delta}(t)$** (phản ánh đặc tính phân bố và thải trừ nội tại của cơ thể đã khóa ở Phân hệ 1).
- **Hệ thống Mô hình Ngăn Dược động học Đường uống (Oral Compartmental Models 1, 2, 3 Ngăn):**
  - **Mô hình 1 Ngăn Đường uống (Bateman Model):** Toàn bộ cơ thể xem như 1 ngăn $V_c$. Thuốc hấp thu bậc 1 ($k_a$) qua pha trễ $T_{lag}$, thải trừ bậc 1 ($k_{10}$). Đây là nền tảng lý thuyết của phương pháp giải chập **Wagner-Nelson (1963)**. Nếu thuốc có pha phân bố mô rõ rệt, việc giả định 1 ngăn sẽ làm ước lượng vọt tốc độ hấp thu đầu kỳ.
  - **Mô hình 2 Ngăn Đường uống:** Thuốc hấp thu bậc 1 vào ngăn trung tâm ($V_c$), phân bố thuận nghịch với ngăn ngoại vi ($V_p$) qua cặp hằng số $k_{12}, k_{21}$ và thải trừ qua $k_{10}$. Đồ thị sau đỉnh tách rõ pha phân bố $\alpha$ và pha thải trừ cuối $\beta$. Đây là nền tảng của phương pháp **Loo-Riegelman (1968) / Proost (1985)**.
  - **Mô hình 3 Ngăn Đường uống:** Thuốc hấp thu bậc 1 vào ngăn trung tâm, phân bố đồng thời sang ngăn ngoại vi nông ($V_{p1}$, cặp $k_{12}, k_{21}$) và ngăn ngoại vi sâu ($V_{p2}$, cặp $k_{13}, k_{31}$), thải trừ qua $k_{10}$. Mô hình tạo ra 3 pha động học: $\alpha$ (phân bố nhanh), $\beta$ (phân bố trung gian), và $\gamma$ (pha thải trừ cuối kéo dài do giải phóng chậm từ mô sâu/mỡ).
- **So sánh Chuyên sâu 4 Trường phái Giải chập:**
  1. **Wagner-Nelson Cổ điển (1963):** Giả định cơ thể là mô hình 1 ngăn. Ưu điểm là không bắt buộc phải có dữ liệu tiêm tĩnh mạch (có thể lấy $k_{10} \approx \lambda_z$ từ pha thải trừ cuối của đường uống). Tuy nhiên, nếu dược chất thực sự phân bố 2 hoặc 3 ngăn, việc bỏ qua lượng thuốc đi vào mô ngoại vi ($X_p/V_c$) sẽ làm **ước lượng quá cao (*overestimate*) tốc độ hấp thu ở giai đoạn đầu**, đồng thời việc ép vô cùng $C_{last}/k_{10}$ dễ gây nhiễu trôi dạt ở pha cuối.
  2. **Wagner-Nelson Hiệu chỉnh (*Modified Wagner-Nelson*):** Phiên bản cải tiến giải quyết triệt để các giới hạn của bản cổ điển thông qua 3 cơ chế:
     - *Ổn định Bình nguyên & Thời gian Hấp thu Hữu hạn (F.A.T. — Macheras & Chryssafidis 2020):* Nhận diện điểm dừng hấp thu sinh học thực tế trong ruột ($t_{cutoff}$), loại bỏ sai số ngoại suy đuôi $C_{last}/k_{10}$, khóa tiệm cận bình nguyên vững chắc giúp $\%F_{abs}(t)$ đạt chuẩn 100% mượt mà.
     - *Cân bằng Khối lượng 2 Ngăn (Wagner 1974):* Tích hợp thành phần phân bố mô sâu $X_p(t)/V_c$ (tính theo công thức giải tích Proost 1985), bù đắp lượng thuốc phân bố mô và giải quyết hiện tượng đánh giá thấp hấp thu đầu kỳ.
     - *Thải trừ Phi tuyến Michaelis-Menten (Hayashi 2001):* Tích hợp tích phân số học phương trình bão hòa $(V_{max} \cdot C)/(K_m + C)$ cho các thuốc có chuyển hóa enzym gan hoặc thanh thải bão hòa qua trung gian thụ thể.
  3. **Loo-Riegelman (1968) / Proost (1985):** Bắt buộc phải có bộ hằng số vi mô ($k_{10}, k_{12}, k_{21}$) từ dữ liệu tĩnh mạch ở **Phân hệ 1**. Khắc phục triệt để sai số phân bố mô ngoại vi của Wagner-Nelson đối với thuốc 2 ngăn. Bản hiệu chỉnh của **Proost (1985)** dùng tích phân giải tích chính xác thay cho xấp xỉ Taylor bậc nhất của Loo-Riegelman gốc, loại bỏ sai số khi khoảng cách lấy mẫu máu $\Delta t$ thưa.
  4. **Giải chập Số học (*Numerical Deconvolution*):** Là **phương pháp chuẩn vàng (*Gold Standard*) được US FDA (1997) và EMA khuyến nghị** vì không bị ràng buộc bởi giả thiết 1 hay 2 ngăn, làm việc trực tiếp với hàm đáp ứng xung đơn vị $c_{\delta}(t)$ bất kỳ (kể cả 3 ngăn).
- **Tại sao Giải chập Số học cần Điều chuẩn Tikhonov (*Tikhonov Regularization*)?**
  - Tích chập là phép làm trơn (*smoothing operator*), do đó phép giải chập ngược là một **bài toán ngược đặt không chỉnh (*ill-posed inverse problem*)**: sai số định lượng sinh học nhỏ ($\pm 2 - 5\%$) trên $C_{oral}(t)$ sẽ bị khuếch đại thành dao động răng cưa cực lớn trên $R_{in}(t)$. Tham số điều chuẩn $\lambda > 0$ phạt đạo hàm bậc hai ($\|\mathbf{D}\mathbf{r}\|_2^2$) kết hợp ràng buộc không âm ($R_{in}(t) \ge 0$) giúp thu được hồ sơ tốc độ hấp thu trơn tru và khả dĩ sinh lý.
- **Sự khác biệt Sống còn giữa $\%F(t)$ và $\%F_{abs}(t)$ khi xây dựng IVIVC:**
  - Nếu viên nén giải phóng kéo dài có sinh khả dụng tuyệt đối $F = 80\%$ (do chuyển hóa bước một qua gan), ở thời điểm vô cùng ($t \to \infty$), $\%F(t)$ dừng ở $80\%$, trong khi độ hòa tan *in vitro* $\%F_{diss}(t)$ đạt $100\%$.
  - Do đó, khi xây dựng mô hình IVIVC Mức A ở **Phân hệ 4**, ta dùng **$\%F_{abs}(t)$ (đã chuẩn hóa về $100\%$ lượng hấp thu được)** để so sánh đồng thang đo với $\%F_{diss}(t)$, sau đó nhân lại với hệ số sinh khả dụng $F$ khi chạy tích chập dự đoán nồng độ ở **Phân hệ 5, 6, 7**.
"""
        )

    with st.expander("3. Phương trình Toán học & Giải thích Biến số (Mathematical Formulations & Parameter Nomenclature)", expanded=is_fullscreen):
        st.markdown("**1. Phân tích Không Ngăn (*Noncompartmental Analysis — NCA*, Quy tắc Hình thang *Linear-Up / Log-Down*):**")
        st.latex(r"\Delta AUC_{i} = \begin{cases} \frac{C_{i-1} + C_i}{2}(t_i - t_{i-1}) & \text{khi } C_i \ge C_{i-1} \text{ (Pha tăng — Linear-Up)} \\ \frac{C_{i-1} - C_i}{\ln(C_{i-1}/C_i)}(t_i - t_{i-1}) & \text{khi } C_i < C_{i-1} \text{ (Pha giảm — Log-Down)} \end{cases}")
        st.latex(r"AUC_{0-\infty} = AUC_{0-t} + \frac{C_{last}}{\lambda_z} \quad ; \quad MRT_{oral} = \frac{AUMC_{0-\infty}}{AUC_{0-\infty}} \quad ; \quad F = \frac{AUC_{0-\infty,oral} \cdot D_{ref}}{AUC_{0-\infty,IV} \cdot D_{oral}}")

        st.markdown("**2. Mô hình Hóa Ngăn Đường Uống Tuyến tính (Oral 1, 2, 3 Compartments — Hấp thu Bậc 1 & Pha Trễ $T_{lag}$):**")
        st.markdown(
            r"""
- **Mô hình 1 Ngăn Đường uống (Bateman Equation, $t \ge T_{lag}$):**
  $$C(t) = \frac{F \cdot D_{oral} \cdot k_a}{V_c (k_a - k_{10})} \left(e^{-k_{10}(t - T_{lag})} - e^{-k_a(t - T_{lag})}\right)$$
  $$T_{max} = T_{lag} + \frac{\ln(k_a / k_{10})}{k_a - k_{10}} \quad ; \quad C_{max} = \frac{F \cdot D_{oral}}{V_c} e^{-k_{10}(T_{max} - T_{lag})}$$
- **Mô hình 2 Ngăn Đường uống ($t \ge T_{lag}$, đặt $t' = t - T_{lag}$):**
  $$C(t) = \sum_{i=1}^{2} A_i \frac{k_a}{k_a - \lambda_i} \left(e^{-\lambda_i t'} - e^{-k_a t'}\right) \quad (\lambda_1 = \alpha, \; \lambda_2 = \beta)$$
- **Mô hình 3 Ngăn Đường uống ($t \ge T_{lag}$, đặt $t' = t - T_{lag}$):**
  $$C(t) = \sum_{i=1}^{3} A_i \frac{k_a}{k_a - \lambda_i} \left(e^{-\lambda_i t'} - e^{-k_a t'}\right) \quad (\lambda_1 = \alpha, \; \lambda_2 = \beta, \; \lambda_3 = \gamma)$$
"""
        )

        st.markdown("**3. Phương pháp Giải chập Wagner-Nelson Cổ điển (*1-Compartment Mass Balance*, 1963):**")
        st.latex(r"\frac{A_{abs}(t)}{V_c} = C(t) + k_{10}\int_{0}^{t} C(\tau)\,d\tau \implies \%F_{abs}(t) = \frac{C(t) + k_{10} AUC_{0-t}}{k_{10} AUC_{0-\infty}} \times 100\%")

        st.markdown("**4. Phương pháp Giải chập Wagner-Nelson Hiệu chỉnh (*Modified Wagner-Nelson*):**")
        st.latex(r"\text{F.A.T. / Bình nguyên: } A_{abs,\infty} = \max_{t_i}[V_c(C_i + k_{10}AUC_{0-t_i})] \implies \%F_{abs}(t) = \min\left(100\%, \; \frac{A_{abs}(t)}{A_{abs,\infty}} \times 100\%\right)")
        st.latex(r"\text{2 Ngăn (Wagner 1974): } \frac{A_{abs}(t)}{V_c} = C(t) + \frac{X_p(t)}{V_c} + k_{10} AUC_{0-t} \quad ; \quad \text{Phi tuyến MM: } A_{abs}(t) = V_c C(t) + \int_0^t \frac{V_{max} C(\tau)}{K_m + C(\tau)} d\tau")

        st.markdown("**5. Phương pháp Giải chập Loo-Riegelman (*2-Compartment Mass Balance*, 1968 — Công thức Chính xác Proost 1985):**")
        st.latex(r"\frac{A_{abs}(t)}{V_c} = C(t) + \frac{X_p(t)}{V_c} + k_{10}\int_{0}^{t} C(\tau)\,d\tau")
        st.latex(r"\left(\frac{X_p}{V_c}\right)_{t_i} = \left(\frac{X_p}{V_c}\right)_{t_{i-1}} e^{-k_{21}\Delta t} + \frac{k_{12}}{k_{21}} C_{i-1}\left(1 - e^{-k_{21}\Delta t}\right) + \frac{k_{12}}{k_{21}}\Delta C\left(1 - \frac{1 - e^{-k_{21}\Delta t}}{k_{21}\Delta t}\right)")

        st.markdown("**6. Giải chập Số học (*Numerical Deconvolution* — Tích phân Volterra Loại 1 & Điều chuẩn Tikhonov):**")
        st.latex(r"C_{oral}(t) = \int_{0}^{t} R_{in}(\tau) \cdot c_{\delta}(t - \tau)\,d\tau \quad \Longleftrightarrow \quad \hat{\mathbf{r}} = \arg\min_{\mathbf{r} \ge 0} \left\{ \|\mathbf{C}_{obs} - \mathbf{U}\mathbf{r}\|_2^2 + \lambda \|\mathbf{D}\mathbf{r}\|_2^2 \right\}")

        st.markdown(
            r"""
| Thông số Hiển thị trên UI | Đơn vị | Ý nghĩa & Cách Phân biệt Cốt lõi |
| :--- | :--- | :--- |
| $C_{max}, T_{max}$ | $\text{mg/L}, \text{h}$ | Nồng độ huyết tương cực đại quan sát được và thời điểm đạt nồng độ cực đại |
| $k_a, T_{lag}$ | $\text{h}^{-1}, \text{h}$ | Hằng số tốc độ hấp thu bậc 1 và Thời gian tiềm tàng (pha trễ) của dạng thuốc uống |
| $\lambda_z, t_{1/2}$ | $\text{h}^{-1}, \text{h}$ | Hằng số tốc độ thải trừ biểu kiến pha cuối và thời gian bán thải pha cuối ($t_{1/2} = \ln 2 / \lambda_z$) |
| $AUC_{0-t}, AUC_{0-\infty}, \%AUC_{extrap}$ | $\text{mg}\cdot\text{h/L}, \%$ | Diện tích dưới đường cong đến $t_{last}$, ngoại suy tới $\infty$ và tỷ lệ diện tích ngoại suy (tiêu chuẩn $\le 20\%$) |
| $AUMC_{0-\infty}, MRT_{oral}$ | $\text{mg}\cdot\text{h}^2/\text{L}, \text{h}$ | Diện tích dưới đường cong khoảnh khắc bậc nhất ($\int t \cdot C(t)dt$) và Thời gian lưu trung bình đường uống |
| $F, F\%$ — *Absolute Bioavailability* | Tỷ lệ, $\%$ | **Sinh khả dụng tuyệt đối:** Tỷ lệ tổng lượng thuốc uống vào được tuần hoàn chung so với liều tham chiếu tĩnh mạch |
| $\%F(t)$ — *Percent of Dose Absorbed* | $\%$ liều uống | **Phần trăm liều uống đã hấp thu tại thời điểm $t$:** $\%F(t) = \frac{A_{abs}(t)}{D_{oral}} \times 100\%$ (tiệm cận về $F\%$) |
| $\%F_{abs}(t)$ — *Fraction of Absorbed Dose* | $\%$ ($0 - 100\%$) | **Phân suất hấp thu chuẩn hóa:** $\%F_{abs}(t) = \frac{A_{abs}(t)}{A_{abs,\infty}} \times 100\%$ (**luôn tiệm cận về $100\%$**, dùng lập tương quan IVIVC) |
| $R_{in}(t)$ — *In Vivo Input Rate* | $\text{mg/h}$ | Tốc độ thuốc đi vào tuần hoàn chung tại thời điểm $t$ ($R_{in}(t) = dA_{abs}(t)/dt$) |
| $\lambda$ — *Tikhonov Regularization* | $[0, 0.20]$ | Hệ số điều chuẩn làm mượt đường cong tốc độ hấp thu $R_{in}(t)$, chống khuếch đại nhiễu đo lường |
"""
        )

    with st.expander("4. Thuật ngữ (UI-Mapped Bilingual Technical Glossary)", expanded=is_fullscreen):
        st.markdown(
            r"""
- **Diện tích Dưới Đường cong Khoảnh khắc Bậc nhất (*Area Under the First Moment Curve — $AUMC_{0-\infty}$*):** Tích phân của tích thời gian và nồng độ $\int_0^\infty t \cdot C(t)\,dt$, dùng để tính thời gian lưu trung bình $MRT = AUMC_{0-\infty}/AUC_{0-\infty}$.
- **Thời gian Lưu Trung bình (*Mean Residence Time — $MRT_{oral}$*) & Thời gian Hấp thu Trung bình (*Mean Absorption Time — $MAT$*):** $MRT_{oral}$ là tổng thời gian trung bình phân tử thuốc lưu lại trong ống tiêu hóa và tuần hoàn chung; $MAT = MRT_{oral} - MRT_{IV}$ là thời gian trung bình thuốc chuyển từ dạng bào chế vào máu.
- **Phần trăm Diện tích Ngoại suy (*Percent Extrapolated AUC — $\%AUC_{extrap}$*):** Tỷ lệ $\frac{AUC_{0-\infty} - AUC_{0-t}}{AUC_{0-\infty}} \times 100\%$. Tiêu chuẩn FDA/EMA yêu cầu $\%AUC_{extrap} \le 20\%$ để đảm bảo lịch lấy mẫu máu đủ dài.
- **Thời gian Tiềm tàng Hấp thu (*Absorption Lag Time — $T_{lag}$*):** Khoảng thời gian trễ từ lúc uống thuốc đến khi thuốc bắt đầu xuất hiện trong tuần hoàn chung (do thời gian thấm ướt viên, rã viên hoặc tháo rỗng dạ dày).
- **Quy tắc Hình thang Tuyến tính lên / Lôgarit xuống (*Linear-Up / Log-Down Trapezoidal Rule — LULO*):** Phương pháp tính diện tích chuẩn quốc tế dùng công thức tuyến tính khi nồng độ tăng (pha hấp thu) và công thức hàm mũ khi nồng độ giảm (pha thải trừ theo động học bậc 1).
- **Phương trình Tích phân Volterra Loại 1 (*Volterra Integral Equation of the First Kind*):** Phương trình toán học biểu diễn đầu ra $C_{oral}(t)$ dưới dạng tích phân chập giữa hạt nhân hệ thống $c_{\delta}(t - \tau)$ và hàm tốc độ đầu vào chưa biết $R_{in}(\tau)$.
- **Động học Đảo pha (*Flip-Flop Kinetics*):** Tình huống đặc thù ở các dạng giải phóng kéo dài khi tốc độ hấp thu chậm hơn tốc độ thải trừ ($k_a < k_{10}$), khiến độ dốc pha cuối của đường cong nồng độ phản ánh $k_a$ thay vì $k_{10}$.
"""
        )

    with st.expander("5. Câu hỏi Gợi ý & Chủ đề Tự học (Inquiry-Based Questions & Doctoral Self-Study Topics)", expanded=is_fullscreen):
        st.markdown(
            f"""
- **❓ Câu hỏi Thực nghiệm & Tư duy Phản biện (Gắn với phương pháp đang chọn: `{deconv_m}`):**
  1. *Hãy chuyển đổi lần lượt giữa 3 phương pháp giải chập (`Wagner-Nelson`, `Loo-Riegelman`, `Volterra - Tikhonov`) trên Phân hệ 2: Tại sao ở giai đoạn đầu ($0 - 4\\text{{ h}}$), đường cong $\\%F_{{abs}}(t)$ của Wagner-Nelson luôn nằm cao hơn Loo-Riegelman khi dược chất có mô hình 2 ngăn ở Phân hệ 1?*
  2. *Khi chọn `Giải chập Số học (Volterra - Tikhonov)` và kéo thanh trượt $\\lambda$ từ `0.00` lên `0.20` (hiện tại $\\lambda = {tik_lambda:.3f}$): Hãy quan sát đồ thị tốc độ hấp thu tức thời $R_{{in}}(t)$. Tại sao khi $\\lambda = 0$, $R_{{in}}(t)$ bị dao động răng cưa mạnh, còn khi $\\lambda$ quá lớn thì đỉnh tốc độ hấp thu lại bị bẹt xuống (*over-smoothing*)?*
  3. *Trong phần Khớp Mô hình Ngăn Đường uống, hãy chuyển đổi giữa 1, 2 và 3 ngăn và bật/tắt tùy chọn `Thời gian tiềm tàng (Tlag)`: Khi nào mô hình 3 ngăn đường uống dẫn đến hiện tượng quá khớp (*overfitting*) hoặc bất định tham số so với mô hình 2 ngăn?*
  4. *Tại sao ở dạng bào chế giải phóng biến đổi (MR/ER), nếu xảy ra hiện tượng Flip-Flop kinetics ($k_a < k_{{10}}$), việc áp dụng phương pháp Wagner-Nelson lấy hằng số thải trừ từ độ dốc pha cuối đường uống lại dẫn đến sai số nghiêm trọng khi tính toán $\\%F_{{abs}}(t)$?*
- **🔬 Chủ đề Nghiên cứu Chuyên sâu Gợi ý cho Nghiên cứu sinh Tiến sĩ:**
  - **Bài toán Ngược Đặt không chỉnh Hadamard (*Ill-Posed Inverse Problems*) & Đường cong chữ L (*L-Curve Criterion / Generalized Cross-Validation*):** Thuật toán tự động xác định hệ số điều chuẩn Tikhonov $\\lambda$ tối ưu và giải chập bằng B-Spline có ràng buộc đơn điệu (Verotta, 1996).
  - **Nhận diện Hiện tượng Đảo pha (*Flip-Flop Kinetics*, $k_a < k_{{10}}$):** Cách chứng minh sự tồn tại của động học đảo pha ở dạng bào chế giải phóng kéo dài bằng cách đối chiếu $\\lambda_z$ đường uống với $\\lambda_z$ đường tiêm tĩnh mạch.
  - **Hấp thu Đa pha (*Multi-phasic / Pulsatile Absorption*) & Chu trình Gan – Ruột (*Enterohepatic Recirculation*):** Phân biệt đỉnh phụ sinh lý trên đồ thị $R_{{in}}(t)$ với nhiễu số học.
"""
        )

    with st.expander("6. Tài liệu Tham khảo (Authoritative Academic & Regulatory References)", expanded=is_fullscreen):
        st.markdown(
            r"""
1. Wagner, J. G., & Nelson, E. (1963). Per cent absorbed time plots derived from blood level and/or urinary excretion data. *Journal of Pharmaceutical Sciences*, 52(6), 610–611.
2. Loo, J. C., & Riegelman, S. (1968). New method for calculating the intrinsic absorption rate of drugs. *Journal of Pharmaceutical Sciences*, 57(6), 918–928.
3. Proost, J. H. (1985). Wagner's exact Loo-Riegelman equation: the need for a criterion to choose between the linear and logarithmic trapezoidal rule. *Journal of Pharmaceutical Sciences*, 74(7), 793–794.
4. Verotta, D. (1996). Concepts, properties, and applications of linear systems to describe distribution, identify input, and control endogenous substances and drugs in biological systems. *Critical Reviews in Biomedical Engineering*, 24(2-3), 73–139.
5. Cutler, D. J. (1978). Numerical deconvolution by least squares: Use of prescribed input functions. *Journal of Pharmacokinetics and Biopharmaceutics*, 6(3), 227–241.
6. Murthy, C. D., Sunkara, G., & Young, D. (2007). *Pharmaceutical product development: In vitro-in vivo correlation*. CRC Press.
7. Gibaldi, M., & Perrier, D. (1982). *Pharmacokinetics* (2nd ed.). Marcel Dekker, New York. *(Chương 2–3: Động học hấp thu đường uống và mô hình đa ngăn).*
"""
        )


# ==============================================================================
# PHÂN HỆ 3: MÔ HÌNH HÓA ĐỘNG HỌC HÒA TAN IN VITRO
# ==============================================================================
def _render_tab3_help(is_fullscreen: bool = False) -> None:
    inspect_form = st.session_state.get("ui_tab3_inspect_form", "Chưa chọn")
    locked_diss = st.session_state.get("locked_diss_models", {})
    diss_dict = st.session_state.get("df_diss_dict", {})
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
            st.caption(f"✅ **Mô hình Hòa tan đã khóa:** {locked_summary}. Hệ thống sử dụng tiêu chuẩn $AIC_c$ (hiệu chỉnh mẫu nhỏ) kết hợp nội suy đơn điệu PCHIP để truyền sang Phân hệ 4.")
        else:
            st.caption("⏳ **Chưa khóa mô hình hòa tan:** Hãy khớp 6 phương trình động học (Weibull, Hill, Wagner, Korsmeyer-Peppas, Higuchi, Makoid-Banakar) và khóa mô hình có $AIC_c$ thấp nhất.")

    with st.expander("1. Hướng dẫn Thao tác (Operational Guide & Practical SOP)", expanded=True):
        st.markdown(
            r"""
- **Bước 1 — Nhập Số liệu Thử nghiệm Độ Hòa tan In Vitro:**
  - Nhập dữ liệu phần trăm hòa tan lũy tích theo thời gian $(\%F_{diss}, t)$ của từng công thức vào bảng số liệu thực nghiệm.
  - Hoặc bấm nút `📂 Nạp dữ liệu mẫu hòa tan` để nạp nhanh bộ hồ sơ hòa tan chuẩn (Chậm, Trung bình, Nhanh).
- **Bước 2 — Tính MDT & Khớp 6 Mô hình Động học Giải phóng:**
  - Nhấn nút `⚡ Tính MDT & Khớp Mô hình`.
  - Hệ thống sẽ tự động tính **Thời gian hòa tan trung bình ($MDT_{vitro}$)** theo phương pháp diện tích phần bù ($ABC$) không phụ thuộc tham số và đồng thời khớp 6 phương trình động học (Weibull, Hill, Wagner bậc 1, Korsmeyer-Peppas, Higuchi, Makoid-Banakar).
- **Bước 3 — Lựa chọn Công thức để Soi Chi tiết:**
  - Tại hộp chọn `Chọn công thức để soi chi tiết`, chọn công thức cần phân tích sâu để quan sát đồ thị chồng lấp giữa dữ liệu thực nghiệm và 6 đường cong mô hình.
- **Bước 4 — Đánh giá Bộ Chỉ số Thống kê Lựa chọn Mô hình:**
  - Quan sát bảng so sánh $AIC_c, BIC, R^2, R^2_{adj}, RMSE$. Chú trọng tiêu chuẩn $AIC_c$ (Akaike hiệu chỉnh cho cỡ mẫu nhỏ $N < 40$).
- **Bước 5 — Khóa Mô hình Hòa tan Tối ưu Cho Từng Công thức:**
  - Tại mục Khóa Mô hình, chọn phương trình động học tối ưu cho từng công thức (hoặc dùng gợi ý $AIC_c$ tối thiểu của hệ thống).
  - Mô hình hòa tan đã khóa sẽ kết hợp với thuật toán nội suy đơn điệu từng khúc PCHIP để truyền đường cong hòa tan liên tục sang Phân hệ 4.
"""
        )

    with st.expander("2. Tóm tắt Lý thuyết (Sơ đồ Minh họa) & Tiêu chuẩn Pháp quy (Theory, Diagrams & Regulatory Standards)", expanded=True):
        st.markdown(get_ivivc_pipeline_svg(), unsafe_allow_html=True)
        st.markdown(
            r"""
- **Bản chất Sinh dược học & Cơ chế Giải phóng Thuốc (*Release Mechanisms*):**
  - Quá trình hòa tan *in vitro* là bước khởi đầu quyết định tốc độ hấp thu đối với các dạng bào chế giải phóng biến đổi (Modified-Release — MR/ER) và dược chất ít tan (BCS nhóm II và IV).
  - Các cơ chế giải phóng chính:
    1. **Khuếch tán Fickian (*Fickian Diffusion*)**: Hoạt chất khuếch tán qua các lỗ xốp hoặc lớp màng gel polyme thấm nước theo gradien nồng độ.
    2. **Thư giãn / Giãn mạch Polyme (*Polymer Relaxation / Case-II Transport*)**: Mạng lưới polyme trương nở khi ngậm nước, chuyển từ trạng thái thủy tinh cứng (*glassy*) sang trạng thái cao su (*rubbery*), giải phóng hoạt chất với tốc độ không đổi (bậc 0).
    3. **Ăn mòn Cốt (*Matrix Erosion*)**: Cốt polyme bị hòa tan hoặc thủy phân dần dần trong môi trường dịch tiêu hóa.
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
- **Đánh giá Động học Hòa tan In Vitro & Thiết lập Điều kiện Thử Có Ý nghĩa Sinh học (*Biorelevant Dissolution*):**
  - Khảo sát trên thiết bị chuẩn Dược điển (USP 1 Giỏ quay, USP 2 Cánh khuấy, USP 4 Dòng chảy qua buồng); môi trường pH sinh lý ($1.2, 4.5, 6.8$); bổ sung chất diện hoạt (SLS $\le 1-2\%$, Polysorbate 80) khi dược chất ít tan; sử dụng môi trường mô phỏng dịch sinh lý đường tiêu hóa (*Biorelevant Media: FaSSIF, FeSSIF*).
- **Quy tắc Miễn thử Tương đương Sinh học In Vivo Dựa trên Công thức Bào chế Tỷ lệ (*Proportional Formulation Biowaiver*):**
  - Cùng dạng bào chế, cùng nhà sản xuất và quy trình sản xuất, tương đương biểu đồ hòa tan *in vitro* giữa các hàm lượng.
  - Dược động học tuyến tính theo liều: Chênh lệch tỷ số $AUC/\text{Liều}$ giữa các hàm lượng không quá $25\%$. Nghiên cứu TĐSH thực hiện ở **hàm lượng cao nhất** (hoặc áp dụng *Bracketing Design* thử ở cả hàm lượng cao nhất và thấp nhất khi dược động học phi tuyến do hạn chế độ tan).
"""
        )

    with st.expander("3. Phương trình Toán học & Giải thích Biến số (Mathematical Formulations & Parameter Nomenclature)", expanded=is_fullscreen):
        st.markdown("**1. Thời gian Hòa tan Trung bình (*Mean Dissolution Time — $MDT_{vitro}$*, Phương pháp Diện tích Phần bù $ABC$):**")
        st.latex(r"MDT_{vitro} = \frac{\int_{0}^{\infty} t \cdot dF_{diss}(t)}{\int_{0}^{\infty} dF_{diss}(t)} = \frac{\int_{0}^{t_{last}} \left[F_{\infty} - F_{diss}(t)\right] dt}{F_{\infty}} = \frac{ABC}{F_{\infty}}")

        st.markdown("**2. Sáu Mô hình Động học Hòa tan (*6 Mechanistic & Empirical Dissolution Models*):**")
        st.latex(r"\text{1. Weibull (Langenbucher 1972): } F_{diss}(t) = F_{max} \left[ 1 - \exp\left( -\frac{(t - T_{lag})^\beta}{\alpha} \right) \right]")
        st.latex(r"\text{2. Hill / Sigmoid } E_{max}\text{: } F_{diss}(t) = F_{max} \frac{(t - T_{lag})^\gamma}{t_{50}^\gamma + (t - T_{lag})^\gamma}")
        st.latex(r"\text{3. Wagner / Bậc 1 (First-Order): } F_{diss}(t) = F_{max} \left[ 1 - \exp\left( -k_d (t - T_{lag}) \right) \right]")
        st.latex(r"\text{4. Korsmeyer-Peppas (Power Law): } F_{diss}(t) = k_{KP} \cdot t^n \quad \left(\text{hợp lệ cơ chế khi } F_{diss}(t) \le 60\%\right)")
        st.latex(r"\text{5. Higuchi (Khuếch tán cốt trơ, 1961): } F_{diss}(t) = k_H \sqrt{t} \quad ; \quad \text{6. Makoid-Banakar: } F_{diss}(t) = k_{MB} t^n e^{-c t}")

        st.markdown("**3. Tiêu chuẩn Thông tin Akaike Hiệu chỉnh Mẫu nhỏ ($AIC_c$) & Sai số Toàn phương Trung bình ($RMSE$):**")
        st.latex(r"AIC_c = AIC + \frac{2p(p + 1)}{N - p - 1} \quad ; \quad RMSE = \sqrt{\frac{1}{N}\sum_{i=1}^{N}\left(F_{obs,i} - F_{pred,i}\right)^2}")

        st.markdown(
            r"""
| Thông số Hiển thị trên UI | Đơn vị | Ý nghĩa Vật lý & Cơ chế Giải phóng Dược chất |
| :--- | :--- | :--- |
| $MDT_{vitro}$ — *Mean Dissolution Time* | $\text{h}$ | Thời gian trung bình một phân tử dược chất cần để giải phóng khỏi dạng bào chế *in vitro* |
| $ABC$ — *Area Between Curves* | $\%\cdot\text{h}$ | Diện tích phần bù nằm giữa đường tiệm cận ngang $F_{\infty}$ và đường cong hòa tan $F_{diss}(t)$ |
| $\alpha, \beta$ — *Weibull Scale & Shape* | $\text{h}^\beta$, — | Tham số tỷ lệ thời gian ($\alpha$) và tham số hình dạng đường cong giải phóng ($\beta$) |
| $t_{50}, \gamma$ — *Half-Dissolution Time & Hill Slope* | $\text{h}$, — | Thời điểm đạt $50\%$ của $F_{max}$ và hệ số độ dốc Sigmoid (hệ số hợp tác Hill) |
| $n$ — *Diffusional Release Exponent* | — | Số mũ khuếch tán Korsmeyer-Peppas, định danh cơ chế giải phóng thuốc khỏi khung polyme |
| $k_{MB}, n, c$ — *Makoid-Banakar Parameters* | — | Mô hình thực nghiệm kết hợp hàm lũy thừa $t^n$ và hàm suy giảm mũ $e^{-ct}$ (hiệu lực đến đỉnh $t_{peak} = n/c$) |
| $AIC_c, BIC, R^2, R^2_{adj}, RMSE$ | — | Bộ chỉ số thống kê lựa chọn mô hình hòa tan tối ưu khi số điểm lấy mẫu $N$ nhỏ ($N = 6 - 10$ mốc thời gian) |
"""
        )

    with st.expander("4. Thuật ngữ (UI-Mapped Bilingual Technical Glossary)", expanded=is_fullscreen):
        st.markdown(
            r"""
- **Tiêu chuẩn Thông tin Akaike Hiệu chỉnh ($AIC_c$ — *Corrected Akaike Information Criterion*):** Tiêu chuẩn chọn mô hình tối ưu khi cỡ mẫu $N$ nhỏ ($N/p < 40$), bổ sung hình phạt bậc hai $\frac{2p(p+1)}{N-p-1}$ để ngăn chặn hiện tượng khớp quá mức (*overfitting*).
- **Căn Bậc hai Sai số Toàn phương Trung bình ($RMSE$ — *Root Mean Square Error*):** Độ lệch chuẩn của phần dư giữa phần trăm hòa tan thực nghiệm và dự đoán (có cùng đơn vị $\%$ với dữ liệu hòa tan).
- **Diện tích Phần bù Giữa Các Đường cong ($ABC$ — *Area Between Curves*):** Diện tích hình học nằm giữa đường tiệm cận giải phóng cực đại $F_{\infty}$ và đường cong hòa tan $F_{diss}(t)$, dùng để tính $MDT_{vitro} = ABC / F_{\infty}$ mà không phụ thuộc vào phương trình tham số.
- **Điều kiện Điểm chìm (*Sink Condition*):** Điều kiện thử hòa tan trong đó thể tích môi trường lớn gấp ít nhất $3 - 10$ lần thể tích bão hòa của dược chất (nồng độ thuốc trong cốc luôn $< 15 - 30\%$ độ tan bão hòa $C_s$).
- **Nội suy Đơn điệu Từng khúc PCHIP (*Piecewise Cubic Hermite Interpolating Polynomial*):** Thuật toán nội suy bậc ba bảo toàn tuyệt đối tính đơn điệu không giảm của dữ liệu hòa tan thực nghiệm, không bao giờ gây vọt lố (*overshooting*) vượt $100\%$ như nội suy Spline bậc ba thông thường.
"""
        )

    with st.expander("5. Câu hỏi Gợi ý & Chủ đề Tự học (Inquiry-Based Questions & Doctoral Self-Study Topics)", expanded=is_fullscreen):
        st.markdown(
            f"""
- **❓ Câu hỏi Thực nghiệm & Tư duy Phản biện (Đang khảo sát công thức: `{inspect_form}`):**
  1. *Quan sát bảng so sánh 6 mô hình hòa tan của công thức `{inspect_form}`: Tại sao hệ thống lại ưu tiên xếp hạng mô hình theo $AIC_c$ (*Corrected AIC*) thay vì $AIC$ thông thường hay $R^2$? Khi số điểm lấy mẫu hòa tan $N$ chỉ có $6 - 8$ điểm mà mô hình Weibull có tới $p = 4$ tham số ($F_{{max}}, \\alpha, \\beta, T_{{lag}}$), số hạng hiệu chỉnh $\\frac{{2p(p+1)}}{{N-p-1}}$ đóng vai trò gì?*
  2. *Hãy đối chiếu giá trị $MDT_{{vitro}}$ trong bảng tổng hợp của các công thức (Chậm, Trung bình, Nhanh): Tại sao công thức có tốc độ giải phóng chậm hơn lại có diện tích phần bù $ABC$ (*Area Between Curves*) và $MDT_{{vitro}}$ lớn hơn? Giá trị $MDT_{{vitro}}$ này sẽ được nối với thông số *in vivo* nào ở Phân hệ 4 để tạo thành tương quan Mức B (*Level B IVIVC*)?*
  3. *Tại sao giả thiết cơ chế của phương trình Korsmeyer-Peppas ($F_{{diss}} = k_{{KP}} \\cdot t^n$) và Higuchi ($k_H \\sqrt{{t}}$) chỉ nghiệm đúng về mặt vật lý trong giai đoạn đầu khi $F_{{diss}}(t) \\le 60\\%$, và điều gì xảy ra với đạo hàm tốc độ giải phóng ở pha muộn ($t > t_{{peak}} = n/c$) của mô hình Makoid-Banakar nếu không áp dụng ràng buộc vật lý không giảm?*
- **🔬 Chủ đề Nghiên cứu Chuyên sâu Gợi ý cho Nghiên cứu sinh Tiến sĩ:**
  - **Phương trình Peppas-Sahlin (1989) ($F = k_1 t^m + k_2 t^{{2m}}$):** Định lượng tỷ lệ phần trăm đóng góp của cơ chế khuếch tán Fickian ($k_1 t^m$) so với cơ chế giãn mạch/ăn mòn polyme Case-II ($k_2 t^{{2m}}$) theo thời gian.
  - **Thiết kế Phương pháp Hòa tan Có Khả năng Phân biệt Sinh học (*Biorelevant & Discriminative Dissolution Method Development*):** Ứng dụng thiết bị USP Apparatus 4 (*Flow-Through Cell*) và môi trường hai pha (*Biphasic Dissolution*) cho dược chất BCS Nhóm II.
  - **Liên kết Cơ chế Giải phóng Vật lý với Tham số Hình học Viên (*Aspect Ratio*):** Sự thay đổi số mũ giới hạn Korsmeyer-Peppas từ màng phẳng ($0.50 / 1.00$), hình trụ ($0.45 / 0.89$) sang vi cầu hình cầu ($0.43 / 0.85$).
"""
        )

    with st.expander("6. Tài liệu Tham khảo (Authoritative Academic & Regulatory References)", expanded=is_fullscreen):
        st.markdown(
            r"""
1. Moore, J. W., & Flanner, H. H. (1996). Mathematical comparison of dissolution profiles. *Pharmaceutical Technology*, 20(6), 64–74.
2. Korsmeyer, R. W., Gurny, R., Doelker, E., Buri, P., & Peppas, N. A. (1983). Mechanisms of solute release from porous hydrophilic polymers. *International Journal of Pharmaceutics*, 15(1), 25–35.
3. Costa, P., & Sousa Lobo, J. M. (2001). Modeling and comparison of dissolution profiles. *European Journal of Pharmaceutical Sciences*, 13(2), 123–133.
4. Higuchi, T. (1961). Rate of release of medicaments from ointment bases containing drugs in suspension. *Journal of Pharmaceutical Sciences*, 50(10), 874–875.
5. Langenbucher, F. (1972). Linearization of dissolution rate curves by the Weibull distribution. *Journal of Pharmacy and Pharmacology*, 24(12), 979–981.
6. Peppas, N. A., & Sahlin, J. J. (1989). A simple equation for the description of solute release. III. Coupling of diffusion and relaxation. *International Journal of Pharmaceutics*, 57(2), 169–172.
"""
        )

# ==============================================================================
# PHÂN HỆ 4: THIẾT LẬP TƯƠNG QUAN IN VITRO - IN VIVO (IVIVC MỨC A, B, C, D)
# ==============================================================================
def _render_tab4_help(is_fullscreen: bool = False) -> None:
    sel_forms = st.session_state.get("ivivc_selected_formulations", [])
    deconv_src = st.session_state.get("ivivc_deconv_source", "Giải chập hiện tại ở Phân hệ 2")
    use_levy = st.session_state.get("ivivc_use_levy_scaling", True)
    levy_m = st.session_state.get("levy_scaling_model", "Tuyến tính")
    level_a_m = st.session_state.get("level_a_corr_model", "Tuyến tính")
    locked_ivivc = st.session_state.get("locked_ivivc_model")

    with st.container(border=True):
        st.markdown("🎯 **Trạng thái Ngữ cảnh Thực hành Phân hệ 4 (Live Workspace Diagnostics):**")
        forms_txt = ", ".join(sel_forms) if sel_forms else "Chưa chọn"
        n_sel = len(sel_forms) if isinstance(sel_forms, (list, tuple)) else 0
        levy_status = f"BẬT (`{levy_m}`)" if use_levy else "TẮT (Đồng nhất $t_{vivo} = t_{vitro}$)"
        st.markdown(
            f"- **Các công thức đưa vào xây dựng IVIVC ({n_sel} công thức):** `{forms_txt}`\n"
            f"- **Nguồn dữ liệu hấp thu *In Vivo*:** `{deconv_src}` | **Đồng bộ thời gian Levy:** {levy_status}\n"
            f"- **Mô hình Tương quan Level A đang chọn:** `{level_a_m}`"
        )
        if n_sel > 0 and n_sel < 3:
            st.caption("⚠️ **Cảnh báo Pháp quy US FDA (1997):** Một mô hình IVIVC chuẩn mực nên được xây dựng từ **tối thiểu 3 công thức** có tốc độ giải phóng khác nhau (Chậm, Trung bình, Nhanh). Nếu chỉ dùng 2 công thức, bạn bắt buộc phải thực hiện **Thẩm định Ngoại (External Validation)** ở Phân hệ 5.")
        elif isinstance(locked_ivivc, dict) and locked_ivivc:
            st.caption("✅ **Đã khóa mô hình IVIVC Mức A:** Sẵn sàng thực hiện chuỗi Tích chập Xuôi (*Forward Convolution*) để thẩm định sai số dự đoán $\\%PE$ ở Phân hệ 5.")
        else:
            st.caption("⏳ **Chưa khóa mô hình IVIVC:** Hãy kiểm tra đồ thị Levy, hệ số xác định $R^2$ của phương trình Level A và nhấn khóa mô hình.")

    with st.expander("1. Hướng dẫn Thao tác (Operational Guide & Practical SOP)", expanded=True):
        st.markdown(
            r"""
- **Bước 1 — Lựa chọn Các Công thức Đưa vào Xây dựng IVIVC:**
  - Tích chọn các công thức thuốc dùng để lập tương quan.
  - Hướng dẫn FDA (1997) khuyến nghị sử dụng **tối thiểu 3 công thức** có tốc độ giải phóng khác biệt rõ rệt (Chậm, Trung bình, Nhanh).
- **Bước 2 — Xác định Nguồn Dữ liệu Giải chập In Vivo:**
  - Chọn `Giải chập hiện tại ở Phân hệ 2` để đồng bộ trực tiếp với kết quả giải chập của Phân hệ 2.
- **Bước 3 — Cấu hình Đồng bộ Hóa Thang Thời gian qua Đồ thị Levy (Levy Time-Scaling):**
  - Tích chọn `Đồng bộ thang thời gian qua Đồ thị Levy (Levy Time-Scaling)` nếu quá trình hòa tan *in vitro* và hấp thu *in vivo* lệch pha thời gian ($b \neq 1$ hoặc có thời gian trễ $a$).
  - Chọn mô hình co giãn: `Tuyến tính` ($t_{vivo} = a + b \cdot t_{vitro}$), `Bậc 2` hoặc `Lũy thừa`.
- **Bước 4 — Lựa chọn Phương trình Tương quan Mức A (Level A Correlation Model):**
  - Chọn dạng mô hình ánh xạ giữa $\%F_{diss}$ và $\%F_{abs}$: `Tuyến tính (FDA Standard)`, `Đa thức Bậc 2/3`, `Lũy thừa (Power — Dunne 1997)`, `Michaelis-Menten`, `Tiệm cận Mũ` hoặc `Sigmoid / Hill (Polli 1996)`.
- **Bước 5 — Tính toán Toàn diện 4 Mức Tương quan & Khóa Mô hình:**
  - Bấm nút `⚡ Tính toán & Khóa IVIVC`. Hệ thống sẽ tính toán đồng thời cả 4 mức tương quan (A, B, C, D) và lưu trữ mô hình Level A vào session state để truyền sang Phân hệ 5 và Phân hệ 6.
- **Bước 6 — Đánh giá Kết quả 4 Mức Tương quan:**
  - **Mức A:** Kiểm tra đồ thị Levy, đồ thị điểm – điểm $\%F_{abs}$ vs $\%F_{diss}$, phương trình hồi quy và hệ số xác định $R^2$.
  - **Mức B:** Đánh giá tương quan khoảnh khắc trung bình $MDT_{vitro}$ với $MRT_{oral}$ hoặc $MAT_{vivo}$.
  - **Mức C:** Đánh giá tương quan đơn điểm (*Single Level C*) và đa điểm (*Multiple Level C*) giữa các mốc hòa tan với $C_{max}$ và $AUC$.
  - **Mức D:** Đánh giá tương quan thứ bậc phi tham số Spearman ($\rho_s$) và Kendall ($\tau_k$).
"""
        )

    with st.expander("2. Tóm tắt Lý thuyết (Sơ đồ Minh họa) & Tiêu chuẩn Pháp quy (Theory, Diagrams & Regulatory Standards)", expanded=True):
        st.markdown(get_ivivc_pipeline_svg(), unsafe_allow_html=True)
        st.markdown(
            r"""
- **Mối liên hệ giữa Hệ thống Phân loại Sinh dược học (BCS) và Tỷ lệ Thành công IVIVC (Amidon et al. 1995):**
  - *BCS Nhóm I (Độ tan cao, Tính thấm cao):* Dạng giải phóng kéo dài (ER) rất dễ đạt tương quan Mức A vì quá trình giải phóng dược chất khỏi viên là bước quyết định tốc độ duy nhất (*Rate-Limiting Step*).
  - *BCS Nhóm II (Độ tan thấp, Tính thấm cao):* Quá trình hòa tan quyết định tốc độ hấp thu; đạt được Mức A nếu thiết kế môi trường hòa tan có ý nghĩa sinh học (*Biorelevant Dissolution Media* như FaSSIF/FeSSIF).
  - *BCS Nhóm III & IV (Tính thấm thấp):* Bước giới hạn là tính thấm qua màng ruột ($P_{eff}$); khó thiết lập Mức A trừ khi dạng bào chế kiểm soát được thời gian lưu tại cửa sổ hấp thu.
- **Phân loại và Giá trị Pháp quy của 4 Mức Tương quan IVIVC theo US FDA (1997):**
  1. **Mức A (*Level A Correlation*):** Tương quan điểm - điểm (*point-to-point*) giữa toàn bộ đường cong hòa tan *in vitro* và đường cong hấp thu *in vivo*. **Đây là mức tương quan cao nhất và duy nhất cho phép dự đoán trực tiếp toàn bộ đường cong nồng độ máu $C_{plasma}(t)$** qua phép tích chập, dùng để xin miễn thử tương đương sinh học (*Biowaiver*) theo **SUPAC-MR** và thiết lập giới hạn tiêu chuẩn hòa tan.
  2. **Mức B (*Level B Correlation*):** So sánh thời gian thống kê trung bình ($MDT_{vitro}$ với $MRT_{oral}$ hoặc $MAT_{vivo}$). Vì nhiều đường cong nồng độ máu có hình dạng rất khác nhau vẫn có thể có cùng một giá trị trung bình $MRT$, FDA **không cho phép dùng Mức B** để xin Biowaiver.
  3. **Mức C (*Single & Multiple Level C*):** *Single Level C* chỉ liên hệ $1$ mốc thời gian hòa tan với $C_{max}$ hoặc $AUC$. *Multiple Level C* liên hệ $\%F_{diss}$ tại **ít nhất $3$ thời điểm** (đầu $\approx 25\%$, giữa $\approx 50\%$ và cuối $\ge 80\%$) với **cả $C_{max}$ và $AUC$**, có thể dùng để thiết lập biên tiêu chuẩn hòa tan nếu đạt tiêu chí dự đoán ở mọi mốc.
  4. **Mức D (*Level D — Rank-Order Correlation*):** Tương quan thứ bậc bán định lượng ($\rho_s, \tau_k$), hỗ trợ sàng lọc công thức ban đầu.
- **Quy tắc Bất biến Co giãn Thời gian của FDA (*Time-Scaling Invariance Rule*):**
  - Khi sử dụng Đồ thị Levy để đồng bộ hóa thang thời gian $t_{vitro}$ và $t_{vivo}$, **hàm quy đổi thời gian bắt buộc phải dùng chung một bộ tham số duy nhất cho tất cả các công thức** (Chậm, Trung bình, Nhanh). Nếu mỗi công thức phải gán hệ số co giãn $b_k$ riêng biệt mới khớp được, mô hình IVIVC đó bị coi là không hợp lệ (*Invalid IVIVC*).
"""
        )

    with st.expander("3. Phương trình Toán học & Giải thích Biến số (Mathematical Formulations & Parameter Nomenclature)", expanded=is_fullscreen):
        st.markdown("**1. Đồ thị Levy (*Levy Plot* — Quy đổi Thang Thời gian *Time-Scaling & Time-Shifting*):**")
        st.latex(r"\text{Tuyến tính: } t_{vivo} = a + b \cdot t_{vitro} \quad \Big| \quad \text{Bậc 2: } t_{vivo} = a + b_1 t_{vitro} + b_2 t_{vitro}^2 \quad \Big| \quad \text{Lũy thừa: } t_{vivo} = a + b \cdot t_{vitro}^c")

        st.markdown(r"**2. Bảy Phương trình Tương quan Mức A (*7 Linear & Nonlinear Level A Equations* — $X = \%F_{diss}, Y = \%F_{abs}$):**")
        st.latex(r"\text{1. Tuyến tính (FDA Standard): } Y = \beta_0 + \beta_1 X \quad \Big| \quad \text{2. Đa thức Bậc 2/3: } Y = \beta_0 + \beta_1 X + \beta_2 X^2 (+ \beta_3 X^3)")
        st.latex(r"\text{3. Lũy thừa (Power — Dunne 1997): } Y = \alpha X^\beta + \gamma \quad \Big| \quad \text{4. Michaelis-Menten: } Y = \frac{V_{max} X}{K_m + X}")
        st.latex(r"\text{5. Tiệm cận Mũ (Exponential): } Y = Y_{max}\left(1 - e^{-k X}\right) + Y_0 \quad \Big| \quad \text{6. Sigmoid / Hill (Polli 1996): } Y = \frac{Y_{max} X^\gamma}{X_{50}^\gamma + X^\gamma}")

        st.markdown("**3. Phương trình Tương quan Mức B (*Level B*), Mức C (*Level C*) và Mức D (*Level D*):**")
        st.latex(r"\text{Level B: } MRT_{oral} \text{ hoặc } MAT_{vivo} = f\left(MDT_{vitro}\right) \quad ; \quad \text{Level C: } C_{max} \text{ hoặc } AUC = f\left(\%F_{diss}(t_k)\right)")
        st.latex(r"\text{Level D (Spearman Rank): } \rho_s = 1 - \frac{6 \sum d_i^2}{M(M^2 - 1)} \quad ; \quad \text{Kendall } \tau_k = \frac{N_c - N_d}{\frac{1}{2}M(M-1)}")

        st.markdown(
            r"""
| Thông số Hiển thị trên UI | Đơn vị | Ý nghĩa Sinh dược học & Pháp quy |
| :--- | :--- | :--- |
| $t_{vitro}(p\%), t_{vivo}(p\%)$ | $\text{h}$ | Thời gian cần thiết để thuốc hòa tan *in vitro* và hấp thu *in vivo* đạt cùng mức phần trăm $p\%$ ($10\% \to 90\%$) |
| $a$ — *Levy Time-Shift / Lag* | $\text{h}$ | Độ lệch thời gian gốc trên Đồ thị Levy (phản ánh thời gian tháo rỗng dạ dày *Gastric Emptying* hoặc pha trễ *in vivo*) |
| $b$ — *Levy Time-Scaling Factor* | — | Tỷ số co giãn tốc độ thời gian *in vitro* so với *in vivo* ($b > 1$: hấp thu *in vivo* chậm hơn hòa tan *in vitro*) |
| $\beta_0, \beta_1$ — *Level A Intercept & Slope* | $\%, —$ | Hệ số chặn và độ dốc tương quan Mức A tuyến tính (lý tưởng $\beta_1 \approx 1.0$ và $\beta_0 \approx 0\%$ sau hiệu chỉnh Levy) |
| $\rho_s, \tau_k$ — *Spearman & Kendall Rank* | $[-1, +1]$ | Hệ số tương quan thứ bậc phi tham số đánh giá mức độ bảo toàn thứ tự tốc độ giải phóng ở Mức D (*Level D*) |
"""
        )

    with st.expander("4. Thuật ngữ (UI-Mapped Bilingual Technical Glossary)", expanded=is_fullscreen):
        st.markdown(
            r"""
- **Đồ thị Levy (*Levy Plot*):** Đồ thị biểu diễn thời gian *in vivo* cần thiết để hấp thu $p\%$ dược chất ($t_{vivo}$) theo thời gian *in vitro* cần thiết để hòa tan cùng mức $p\%$ đó ($t_{vitro}$), dùng để xác định hàm quy đổi thang thời gian (*Time-Scaling Function*).
- **Tương quan Đơn điểm vs. Đa điểm Mức C (*Single vs. Multiple Level C*):** *Single Level C* chỉ nối $1$ điểm thời gian hòa tan với $1$ thông số PK; *Multiple Level C* nối $\ge 3$ điểm thời gian hòa tan (đầu, giữa, cuối) với cả $C_{max}$ và $AUC$.
- **Hệ số Tương quan Thứ bậc Spearman ($\rho_s$) & Kendall ($\tau_k$):** Hai thước đo thống kê phi tham số đánh giá mức độ đồng thuận thứ tự xếp hạng (*Rank-Order Concordance* — Level D) giữa tốc độ hòa tan *in vitro* và tốc độ hấp thu *in vivo*.
- **SUPAC-MR (*Scale-Up and Postapproval Changes: Modified Release*):** Hướng dẫn của US FDA cho phép dùng mô hình IVIVC Mức A đã thẩm định để phê duyệt thay đổi quy mô sản xuất, thiết bị hoặc thành phần tá dược kiểm soát giải phóng mà không cần làm lại thử nghiệm BE lâm sàng.
"""
        )

    with st.expander("5. Câu hỏi Gợi ý & Chủ đề Tự học (Inquiry-Based Questions & Doctoral Self-Study Topics)", expanded=is_fullscreen):
        st.markdown(
            f"""
- **❓ Câu hỏi Thực nghiệm & Tư duy Phản biện (Cấu hình hiện tại: Levy `{levy_status}`, Level A `{level_a_m}`):**
  1. *Hãy thử tắt/bật hộp kiểm `Đồng bộ thang thời gian qua Đồ thị Levy (Levy Time-Scaling)` ở Phân hệ 4: Tại sao khi quá trình hòa tan in vitro diễn ra trong $4 - 8\\text{{ h}}$ nhưng hấp thu in vivo kéo dài $12 - 24\\text{{ h}}$ ($b > 1$), nếu không bật Levy Scaling thì đồ thị điểm – điểm Level A bị uốn cong mạnh, nhưng ngay khi bật Levy Scaling lại thẳng hàng tuyến tính với độ dốc $\\beta_1 \\approx 1.0$?*
  2. *So sánh các mô hình tương quan Level A (`Tuyến tính`, `Michaelis-Menten`, `Tiệm cận Mũ`, `Sigmoid/Hill`): Khi thuốc được giải phóng tới đoạn cuối hồi tràng và đại tràng (*Colon*) nơi diện tích bề mặt hấp thu giảm và ít dịch tiêu hóa, đường cong $\\%F_{{abs}}$ theo $\\%F_{{diss}}$ sẽ lệch khỏi đường thẳng theo hướng nào?*
  3. *Quan sát bảng kết quả Mức C Đa điểm (*Multiple Level C*) tại Phân hệ 4: Tại sao hệ số tương quan $R^2$ giữa $\\%F_{{diss}}(t_k)$ và $C_{{max}}$ thường cao nhất ở các mốc thời gian sớm – trung gian, trong khi tương quan với $AUC_{{0-\\infty}}$ lại đạt đỉnh ở các mốc thời gian hòa tan muộn ($\\ge 80\\%$)?*
- **🔬 Chủ đề Nghiên cứu Chuyên sâu Gợi ý cho Nghiên cứu sinh Tiến sĩ:**
  - **Mô hình IVIVC Một bước vs. Hai bước (*One-Stage Convolution-Based NLME vs. Two-Stage Deconvolution-Based IVIVC*, Gaynor et al. 2008):** Tại sao ước lượng trực tiếp qua tích chập vi phân một bước trong NONMEM/Monolix tránh được sai số lan truyền từ bước giải chập?
  - **Tích hợp Mô hình Sinh lý Đường tiêu hóa (*Mechanistic Absorption Modeling / PBPK-IVIVC — ACAT & ADAM Models*):** Thay thế hàm tương quan thực nghiệm Level A bằng hệ phương trình vận chuyển – hòa tan – thấm màng qua 7–9 đoạn ruột non và đại tràng.
  - **Hiện tượng Suy giảm Hấp thu tại Đại tràng (*Colonic Absorption Truncation*):** Các mô hình Level A phụ thuộc thời gian (*Time-Dependent Attenuation*) cho dược chất có cửa sổ hấp thu hẹp.
"""
        )

    with st.expander("6. Tài liệu Tham khảo (Authoritative Academic & Regulatory References)", expanded=is_fullscreen):
        st.markdown(
            r"""
1. Levy, G. (1964). Relationship between dissolution rate and absorption rate of different dosage forms. *Journal of Pharmaceutical Sciences*, 53(12), 1446–1450.
2. Amidon, G. L., Lennernäs, H., Shah, V. P., & Crison, J. R. (1995). A theoretical basis for a biopharmaceutic drug classification: the correlation of in vitro drug product dissolution and in vivo bioavailability. *Pharmaceutical Research*, 12(3), 413–420.
3. Polli, J. E., Crison, J. R., & Amidon, G. L. (1996). Novel approach to the analysis of in vitro–in vivo relationships. *Journal of Pharmaceutical Sciences*, 85(7), 753–760.
4. Dunne, A., O'Hara, T., & Devane, J. (1997). Level A in vivo–in vitro correlation: nonlinear models and statistical methodology. *Journal of Pharmaceutical Sciences*, 86(11), 1245–1249.
5. US FDA (1997). *Guidance for Industry: SUPAC-MR: Modified Release Solid Oral Dosage Forms*.
6. Young, D. B., Devane, J. G., & Butler, J. (2013). *In vitro-in vivo correlations*. Springer Science & Business Media.
"""
        )


# ==============================================================================
# PHÂN HỆ 5: THẨM ĐỊNH NỘI & NGOẠI MÔ HÌNH IVIVC QUA TÍCH CHẬP (CONVOLUTION)
# ==============================================================================
def _render_tab5_help(is_fullscreen: bool = False) -> None:
    int_stage = st.session_state.get("validation_internal_stage")
    ext_stage = st.session_state.get("validation_external_stage")

    with st.container(border=True):
        st.markdown("🎯 **Trạng thái Ngữ cảnh Thực hành Phân hệ 5 (Live Workspace Diagnostics):**")
        if isinstance(int_stage, dict) and int_stage:
            pass_flag = int_stage.get("overall_pass", False)
            m_cmax = int_stage.get("mean_pe_cmax")
            m_auc = int_stage.get("mean_pe_auc")
            ov_pe = int_stage.get("overall_mean_pe")
            status_badge = "✅ **ĐẠT (PASS — FDA Criteria)**" if pass_flag else "❌ **CHƯA ĐẠT (FAIL — Vượt ngưỡng 10%/15%)**"
            if not int_stage.get("complete", True):
                status_badge = "Chưa đủ dữ liệu"
            metrics_line = []
            if isinstance(m_cmax, (int, float)):
                metrics_line.append(f"Mean $\\%PE_{{Cmax}} = {m_cmax:.2f}\\%$")
            if isinstance(m_auc, (int, float)):
                metrics_line.append(f"Mean $\\%PE_{{AUC}} = {m_auc:.2f}\\%$")
            if isinstance(ov_pe, (int, float)):
                metrics_line.append(f"Overall Mean $\\%PE = {ov_pe:.2f}\\%$")
            st.markdown(f"- **Thẩm định Nội (*Internal Predictability*):** {status_badge}")
            if metrics_line:
                st.caption(" | ".join(metrics_line))
        else:
            st.markdown("- **Thẩm định Nội (*Internal Predictability*):** ⏳ Chưa chạy thẩm định nội.")

        if isinstance(ext_stage, dict) and ext_stage:
            ext_txt = ext_stage.get("conclusion_vi", "Chưa đánh giá")
            st.markdown(f"- **Thẩm định Ngoại (*External Predictability*):** {ext_txt}")
        else:
            st.caption("- **Thẩm định Ngoại (*External Predictability*):** Chưa chạy (Bắt buộc nếu thuốc NTI, thẩm định nội không đạt hoặc chỉ xây dựng IVIVC từ 2 công thức).")

    with st.expander("1. Hướng dẫn Thao tác (Operational Guide & Practical SOP)", expanded=True):
        st.markdown(
            r"""
- **Bước 1 — Xem Kết quả Thẩm định Nội (Internal Predictability):**
  - Hệ thống tự động trích xuất mô hình IVIVC Mức A đã khóa ở Phân hệ 4 và chạy chuỗi tích chập xuôi (*Forward Convolution*) cho các công thức nội kiểm (Chậm, Trung bình, Nhanh).
- **Bước 2 — Đánh giá Bảng Sai số Dự đoán Phần trăm (%PE):**
  - Kiểm tra các chỉ số: $\text{Mean } \%PE_{Cmax}$, $\text{Mean } \%PE_{AUC}$, $\text{Overall Mean } \%PE$ và $\%PE$ của từng công thức cá biệt.
  - Đối chiếu với huy hiệu trạng thái:
    - `✅ PASS (ĐẠT)`: Thỏa mãn đồng thời $\text{Mean } \%PE \le 10.0\%$ và không có công thức nào vượt quá $15.0\%$ theo quy chế US FDA (1997).
    - `❌ FAIL (CHƯA ĐẠT)`: Sai số vượt ngưỡng, cần xem xét lại mô hình hòa tan, giải chập hoặc chuyển sang Thẩm định Ngoại.
- **Bước 3 — Soi Chi tiết Bảng Hộp trắng Toán học (White-Box Convolution):**
  - Mở expander `🔍 Xem bảng tính chi tiết từng bước: Chuỗi Tích chập Dự đoán Nồng độ In Vivo` để theo dõi minh bạch từng mắt xích:
    $t_{vivo} \to t_{vitro} \to \%F_{diss} \to \%F_{abs,pred} \to A_{abs,pred}(t) \to R_{in,pred}(t) \to C_{pred}(t)$.
- **Bước 4 — Thiết lập Cấu hình Thẩm định Ngoại (External Predictability):**
  - Bấm nút `📂 Nạp Demo (2 Lô Ngoại Chuẩn)` hoặc bấm `➕ Thêm công thức kiểm định ngoại` để nhập số liệu nồng độ máu và hòa tan của lô độc lập không dùng khi fit IVIVC.
- **Bước 5 — Thực thi Thẩm định Ngoại:**
  - Nhấn nút `⚡ Chạy Thẩm định Ngoại` và kiểm tra kết quả đối chiếu tiêu chuẩn pháp quy US FDA (1997):
    - $\%PE \le 10.0\%$: ĐẠT (*PASS*) — Xác lập hoàn toàn giá trị pháp quy của mô hình.
    - $10.0\% < \%PE \le 20.0\%$: CHƯA KẾT LUẬN (*INCONCLUSIVE*).
    - $\%PE > 20.0\%$: KHÔNG ĐẠT (*FAIL*).
"""
        )

    with st.expander("2. Tóm tắt Lý thuyết (Sơ đồ Minh họa) & Tiêu chuẩn Pháp quy (Theory, Diagrams & Regulatory Standards)", expanded=True):
        st.markdown(get_ivivc_pipeline_svg(), unsafe_allow_html=True)
        st.markdown(
            r"""
- **Tại sao Phải Thẩm định bằng $C_{max}$ và $AUC$ Dự đoán qua Tích chập chứ không chỉ dựa vào $R^2$?**
  - Một phương trình hồi quy Level A có hệ số xác định $R^2 > 0.98$ trên đồ thị $\%F_{abs}$ vs. $\%F_{diss}$ **chưa chắc đã dự đoán chính xác nồng độ đỉnh $C_{max}$**, bởi vì $C_{max}$ phụ thuộc rất nhạy vào đạo hàm tốc độ hấp thu tức thời $R_{in}(t) = dA_{abs}/dt$. Do đó, US FDA (1997) bắt buộc phải chạy tích chập để khôi phục đường cong $C_{pred}(t)$ và kiểm định sai số $\%PE$ trên $C_{max}$ và $AUC$.
- **Điều kiện Biên Vật lý tại $t = 0$ và Bảo toàn Khối lượng Hữu hạn (*Zero-Origin Finite-Volume Scheme*):**
  - Trong hồi quy tuyến tính Level A ($\%F_{abs} = \beta_0 + \beta_1 \%F_{diss}$), hệ số chặn $\beta_0 > 0$ hoặc hệ số dịch thời gian Levy $a < 0$ là sai số bù thống kê, không phải một liều tiêm tĩnh mạch Bolus tức thời tại $t = 0$. Nếu không đặt điều kiện biên vật lý $A_{abs,pred}(0) = 0$ và loại trừ $\beta_0 > 0$ khỏi xung tức thời, đạo hàm số học sẽ tạo ra xung Dirac giả tạo $\beta_0 / \Delta t \to \infty$ làm vọt đỉnh $C_{max,pred}$. Hệ thống sử dụng lược đồ thể tích hữu hạn đặt gốc hấp thu tại $0$ và tính tốc độ trung bình từng bước $\Delta A / \Delta t$, đảm bảo bảo toàn tuyệt đối khối lượng và hội tụ độc lập với lưới thời gian $\Delta t$.
- **Tiêu chuẩn Chấp nhận Thẩm định Nội (*Internal Predictability Criteria* — US FDA 1997):**
  - Mô hình **ĐẠT (*PASS*)** khi thỏa mãn đồng thời **cả 2 điều kiện** cho **cả $C_{max}$ và $AUC$**:
    1. **Sai số dự đoán trung bình qua các công thức:** $\text{Mean }\%PE \le 10.0\%$ (kèm $\text{Overall Mean }\%PE \le 10.0\%$)
    2. **Sai số dự đoán của từng công thức đơn lẻ:** Không có bất kỳ công thức nào có $\%PE > 15.0\%$
- **Tiêu chuẩn Chấp nhận Thẩm định Ngoại (*External Predictability Criteria* — US FDA 1997):**
  - Đánh giá trên **một lô/công thức độc lập (*External Test Batch*)** hoàn toàn không tham gia vào quá trình khớp IVIVC ở Phân hệ 4:
    - **$\%PE \le 10.0\%$** cho cả $C_{max}$ và $AUC$: **ĐẠT (*PASS*)** — Xác lập hoàn toàn khả năng dự đoán ngoại của mô hình.
    - **$10.0\% < \%PE \le 20.0\%$**: **CHƯA KẾT LUẬN ĐƯỢC (*INCONCLUSIVE*)** — Cần thẩm định bổ sung trên các lô dữ liệu độc lập khác.
    - **$\%PE > 20.0\%$**: **KHÔNG ĐẠT (*FAIL*)** — Mô hình không có khả năng tổng quát hóa, không được dùng cho mục đích Biowaiver.
"""
        )

    with st.expander("3. Phương trình Toán học & Giải thích Biến số (Mathematical Formulations & Parameter Nomenclature)", expanded=is_fullscreen):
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
| Cột Hiển thị trong Bảng White-Box & %PE | Đơn vị | Ý nghĩa Toán học & Pháp quy |
| :--- | :--- | :--- |
| $t_{vivo}, t_{vitro}$ | $\text{h}$ | Mốc thời gian dự đoán *in vivo* và thời điểm tương ứng trong cốc hòa tan *in vitro* qua hàm ngược Levy |
| $\%F_{diss}, \%F_{abs,pred}$ | $\%$ | Phần trăm hòa tan *in vitro* nội suy tại $t_{vitro}$ và phân suất hấp thu *in vivo* dự đoán từ mô hình Level A |
| $A_{abs,pred}(t)$ — *Cumulative Absorbed* | $\text{mg}$ | Tổng lượng dược chất dự đoán đã đi vào tuần hoàn chung tính đến thời điểm $t$ (điều kiện biên $A_{abs,pred}(0) = 0$) |
| $R_{in,pred}(t)$ — *Predicted Input Rate* | $\text{mg/h}$ | Tốc độ hấp thu dự đoán trên từng bước thể tích hữu hạn $\Delta A_{abs,pred} / \Delta t$ |
| $C_{pred}(t)$ — *Convolved Plasma Profile* | $\text{mg/L}$ | Đường cong nồng độ huyết tương dự đoán hoàn toàn từ dữ liệu hòa tan *in vitro* qua phép tích chập |
| $\%PE_{Cmax}, \%PE_{AUC}$ | $\%$ | Sai số dự đoán phần trăm tuyệt đối của từng công thức (tiêu chuẩn thẩm định nội cá biệt $\le 15.0\%$) |
| $\text{Mean } \%PE, \text{Overall Mean } \%PE$ | $\%$ | Trung bình cộng sai số tuyệt đối qua các công thức (tiêu chuẩn FDA $\le 10.0\%$) |
| $\text{Signed } \%PE / \text{Bias (\%MPE)}$ | $\%$ | Sai số dự đoán có dấu: dương ($>0$) là dự đoán thừa (*over-prediction*), âm ($<0$) là dự đoán thiếu (*under-prediction*) |
"""
        )

    with st.expander("4. Thuật ngữ (UI-Mapped Bilingual Technical Glossary)", expanded=is_fullscreen):
        st.markdown(
            r"""
- **Bảng Hộp trắng Tích chập (*White-Box Convolution Table*):** Bảng truy xuất minh bạch từng bước biến đổi toán học tại mọi thời điểm $t_i$: từ $t_{vivo} \to t_{vitro} \to \%F_{diss} \to \%F_{abs,pred} \to A_{abs,pred}(t) \to R_{in,pred}(t) \to C_{pred}(t)$.
- **Lược đồ Thể tích Hữu hạn Gốc Không (*Zero-Origin Finite-Volume Scheme*):** Phương pháp tính tốc độ hấp thu $R_{in,pred}(t_i) = \frac{A_{abs,pred}(t_i) - A_{abs,pred}(t_{i-1})}{t_i - t_{i-1}}$ với điều kiện biên $A_{abs,pred}(0) = 0$, đảm bảo tổng lượng thuốc đi vào tích chập $\sum R_{in,pred}(t_i)\Delta t_i$ bảo toàn đúng bằng $A_{abs,pred}(t_{last})$.
- **Sai số Dự đoán Phần trăm Tuyệt đối (*Absolute Percent Prediction Error — $\%PE$*):** $|\theta_{obs} - \theta_{pred}| / \theta_{obs} \times 100\%$.
- **Độ chệch Dự đoán Có dấu (*Signed %PE / Mean Prediction Error — Bias / $\%MPE$*):** $(\theta_{pred} - \theta_{obs})/\theta_{obs} \times 100\%$, giúp phát hiện khuynh hướng dự đoán cao hơn hoặc thấp hơn thực tế một cách hệ thống.
- **Vùng Chưa Kết luận được (*Inconclusive Region*, $10\% < \%PE \le 20\%$):** Kết quả thẩm định ngoại nằm giữa ngưỡng Đạt ($\le 10\%$) và Không đạt ($> 20\%$) theo US FDA (1997), đòi hỏi bổ sung thêm dữ liệu lô thử nghiệm độc lập.
"""
        )

    with st.expander("5. Câu hỏi Gợi ý & Chủ đề Tự học (Inquiry-Based Questions & Doctoral Self-Study Topics)", expanded=is_fullscreen):
        st.markdown(
            r"""
- **❓ Câu hỏi Thực nghiệm & Tư duy Phản biện (Dành cho Nghiên cứu sinh):**
  1. *Mở bảng `Hộp trắng Toán học (White-Box Convolution Table)` ở Phân hệ 5: Hãy kiểm tra giá trị tại hàng đầu tiên ($t_{vivo} = 0\text{ h}$). Tại sao điều kiện biên vật lý $A_{abs,pred}(0) = 0\text{ mg}$ và $R_{in,pred}(0) = 0\text{ mg/h}$ lại quyết định sự chính xác của nồng độ đỉnh $C_{max,pred}$ khi phương trình Level A có hệ số chặn $\beta_0 > 0$?*
  2. *Tại sao trong bảng kết quả Thẩm định Nội của hầu hết các nghiên cứu IVIVC, sai số dự đoán $\%PE_{AUC}$ thường rất nhỏ ($< 3 - 5\%$) trong khi $\%PE_{Cmax}$ lại biến thiên mạnh hơn nhiều? Hãy giải thích từ góc độ toán học của phép tích chập $\int R_{in}(\tau)c_{\delta}(t-\tau)d\tau$.*
  3. *Nếu kết quả Thẩm định Nội của bạn có một công thức bị $\%PE_{Cmax} = 13.5\%$ (nhưng $\text{Mean }\%PE_{Cmax} = 8.8\%$), mô hình vẫn ĐẠT Thẩm định Nội theo FDA ($\le 15\%$ cá biệt và $\le 10\%$ trung bình). Tuy nhiên, để xin miễn thử lâm sàng cho thay đổi cấp độ 3 (SUPAC-MR Level 3), bạn cần thực hiện thêm bước gì?*
- **🔬 Chủ đề Nghiên cứu Chuyên sâu Gợi ý cho Nghiên cứu sinh Tiến sĩ:**
  - **Thẩm định Chéo Bỏ một Công thức (*Leave-One-Formulation-Out Cross-Validation — LOFOCV*):** Đánh giá khả năng ngoại suy thực sự của mô hình IVIVC khi không có lô lâm sàng thứ 4 cho thẩm định ngoại.
  - **Sai số Rời rạc hóa trong Tích chập Số học (*Discretization Error in Numerical Convolution*):** So sánh phương pháp tích phân giải tích từng đoạn hằng số (*Piecewise-Constant Exact Exponential Integration*) với quy tắc hình thang trên lưới thời gian thưa.
  - **Đối chiếu Quy định Thẩm định IVIVC giữa US FDA (1997) và EMA (2014):** Sự khác biệt về cách tính sinh khả dụng tương đối $F_{rel}$ của từng công thức khi đưa vào tích chập.
"""
        )

    with st.expander("6. Tài liệu Tham khảo (Authoritative Academic & Regulatory References)", expanded=is_fullscreen):
        st.markdown(
            r"""
1. US FDA (1997). *Guidance for Industry: Extended Release Oral Dosage Forms: Development, Evaluation, and Application of In Vitro/In Vivo Correlations* (Section V: Evaluation of Predictability).
2. EMA (2014). *Guideline on quality of oral modified release products* (EMA/CHMP/QWP/428693/2013).
3. Gaynor, C., Dunne, A., & Davis, J. (2008). A comparison of the prediction accuracy of two IVIVC modelling techniques. *Journal of Pharmaceutical Sciences*, 97(8), 3422–3432.
4. Cardot, J. M., & Davit, B. M. (2012). In vitro–in vivo correlations: tricks and traps. *The AAPS Journal*, 14(3), 491–499.
5. Wang, Y., et al. (2009). In Vitro–In Vivo Correlation: Overall Approach and Validation. *Dissolution Technologies*, 8, 6–12.
"""
        )

# ==============================================================================
# PHÂN HỆ 6: DỰ ĐOÁN ĐƠN LIỀU, ĐA LIỀU (SUPERPOSITION) & BIÊN TIÊU CHUẨN HÒA TAN
# ==============================================================================
def _render_tab6_help(is_fullscreen: bool = False) -> None:
    input_mode = st.session_state.get("tab6_input_mode", "Bảng số liệu thực nghiệm")
    ref_form = st.session_state.get("tab6_ref_formulation", "Chưa chọn")
    target_form = st.session_state.get("tab6_spec_target_form", "Chưa chọn")

    with st.container(border=True):
        st.markdown("🎯 **Trạng thái Ngữ cảnh Thực hành Phân hệ 6 (Live Workspace Diagnostics):**")
        st.markdown(
            f"- **Chế độ thiết kế hồ sơ hòa tan thử nghiệm (Mục 6.1):** `{input_mode}`\n"
            f"- **Công thức tham chiếu đối chiếu *In Vivo*:** `{ref_form}` | **Công thức đích kiểm tra Biên Hòa tan (Mục 6.3):** `{target_form}`"
        )
        st.caption(
            "💡 **Hướng dẫn thực hành QbD:** Bạn có thể dùng thanh trượt Weibull ($\alpha, \beta, F_{max}, T_{lag}$) để thiết kế *in silico* công thức mới, kiểm tra nồng độ trạng thái cân bằng đa liều ($C_{max,ss}, C_{min,ss}, \\%PTF$) trong cửa sổ $[MEC, MTC]$ và xác lập Biên kiểm nghiệm xuất xưởng thỏa mãn quy tắc $\\Delta C_{max}\\%, \\Delta AUC\\% \\le 20\\%$."
        )

    with st.expander("1. Hướng dẫn Thao tác (Operational Guide & Practical SOP)", expanded=True):
        st.markdown(
            r"""
- **Bước 1 — Thiết kế Hồ sơ Hòa tan Đơn liều Thử nghiệm (Mục 6.1):**
  - Chọn **Phương thức cung cấp hồ sơ hòa tan**:
    - `Bảng số liệu thực nghiệm`: Nhập trực tiếp các cặp thời gian – phần trăm giải phóng $(t_i, \%F_{diss,i})$ hoặc nhấn `📂 Nạp Demo`.
    - `Thanh trượt tham số Weibull`: Thiết kế *in silico* một công thức mới bằng cách kéo 4 thanh trượt: Tham số tỷ lệ $\alpha$ (tốc độ giải phóng), Tham số hình dạng $\beta$ ($\beta < 1$ giải phóng bùng phát; $\beta > 1$ đường cong Sigmoid), Độ giải phóng cực đại $F_{max}$ (%) và Thời gian trễ $T_{lag}$ (h).
  - Chọn công thức tham chiếu đối chiếu lâm sàng và nhấn `⚡ Chạy Tích chập Dự đoán` để tạo đường cong nồng độ máu $C_{pred}(t)$ cùng các thông số $C_{max}, T_{max}, AUC$.
- **Bước 2 — Cấu hình Mô phỏng Trạng thái Cân bằng Đa liều (Mục 6.2 - Superposition):**
  - Thiết lập chế độ liều:
    - Khoảng cách liều $\tau$ (h) (ví dụ $\tau = 12\text{ h}$ hoặc $24\text{ h}$) và Tổng số liều mô phỏng $N_{doses}$ (kiểm tra hội tụ AUC và nồng độ cuối khoảng trong kết quả).
    - Liều nạp ban đầu $D_{load}$ (mg) và Liều duy trì định kỳ $D_{maint}$ (mg).
  - Nhập ngưỡng cửa sổ trị liệu: Nồng độ tối thiểu có hiệu quả $MEC$ và nồng độ tối thiểu gây độc $MTC$.
- **Bước 3 — Đánh giá Dao động Nồng độ Đa liều:**
  - Đọc các thông số trạng thái cân bằng ($ss$): $C_{max,ss}, C_{min,ss}, C_{avg,ss}$, độ dao động đỉnh – đáy $\%PTF$, độ vung $\text{Swing}$ và hệ số tích lũy $R_{ac}$.
  - Xác nhận toàn bộ đường cong trạng thái cân bằng nằm trọn trong khoảng $[MEC, MTC]$ để đảm bảo an toàn và hiệu quả điều trị.
- **Bước 4 — Thiết lập Biên Tiêu chuẩn Hòa tan Xuất xưởng (Mục 6.3 - Dissolution Safe Space):**
  - Chọn **Công thức đích** (*Target Formulation*) cần xây dựng tiêu chuẩn kiểm nghiệm.
  - Thiết lập dung sai biên hòa tan $\pm \Delta\%$ quanh đường cong đích (ví dụ $\pm 10\%$ hoặc $\pm 15\%$).
- **Bước 5 — Kiểm tra Quy tắc Safe Space US FDA:**
  - Hệ thống tự động tích chập đường Biên trên (*Upper Limit*) và Biên dưới (*Lower Limit*).
  - Kiểm tra điều kiện chấp nhận của US FDA (1997): Chênh lệch $\Delta C_{max}\% \le 20\%$ và $\Delta AUC\% \le 20\%$. Nếu thỏa mãn, dải dung sai này chính thức trở thành **Không gian An toàn Sinh dược học (*Biopharmaceutics Safe Space*)** của sản phẩm.
"""
        )

    with st.expander("2. Tóm tắt Lý thuyết (Sơ đồ Minh họa) & Tiêu chuẩn Pháp quy (Theory, Diagrams & Regulatory Standards)", expanded=True):
        st.markdown(get_ivivc_pipeline_svg(), unsafe_allow_html=True)
        st.markdown(
            r"""
- **Bốn Trụ cột Ứng dụng Thực tiễn của Mô hình IVIVC:**
  1. **Miễn thử sinh học (*Biowaiver*):** Dùng mô hình Level A thay thế thử nghiệm BE trên người khi thay đổi quy mô sản xuất, thiết bị, địa điểm hoặc tỷ lệ tá dược kiểm soát giải phóng theo quy chế SUPAC-MR (Level 3 Changes).
  2. **Xây dựng Tiêu chuẩn Kiểm nghiệm Độ hòa tan (*Setting Dissolution Specifications / Safe Space*):** Thiết lập dải chấp nhận độ hòa tan xuất xưởng có ý nghĩa sinh học (*Biorelevant Dissolution Limits*), đảm bảo mọi lô sản xuất nằm trong dải dung sai đều có $C_{max}$ và $AUC$ dự đoán chênh lệch $\le 20\%$.
  3. **Nghiên cứu & Phát triển Bào chế (R&D Formulation Development):** Hướng dẫn thiết kế công thức giải phóng biến đổi (CR/ER), tối ưu hóa tỷ lệ polyme cốt/màng bao để đường cong nồng độ máu đa liều nằm gọn trong cửa sổ trị liệu $[MEC, MTC]$, kiểm soát độ dao động $\%PTF$ và hệ số tích lũy $R_{ac}$.
  4. **Đảm bảo Chất lượng & Đánh giá Rủi ro (*Quality Assurance & Risk Assessment*):** Tầm soát nguy cơ giải phóng ồ ạt dược chất (*Dose Dumping*).
- **Quy định của US FDA (1997) về Thiết lập Giới hạn Tiêu chuẩn Hòa tan Xuất xưởng (*Dissolution Specifications*):**
  - Nếu **không có IVIVC**, nhà sản xuất bị buộc phải đặt khoảng chấp nhận hòa tan rất hẹp (thường $\pm 10\%$ quanh đường cong trung bình của lô thử lâm sàng).
  - Nếu **đã có mô hình IVIVC Mức A đạt thẩm định**, nhà sản xuất được phép mở rộng biên độ dung sai ($\pm 15\%$ hoặc rộng hơn) miễn là dùng phép tích chập chứng minh được chênh lệch $C_{max}$ và $AUC$ dự đoán giữa **Biên trên (*Upper Specification Limit*)** và **Biên dưới (*Lower Specification Limit*)** không vượt quá **$20\%$**.
"""
        )

    with st.expander("3. Phương trình Toán học & Giải thích Biến số (Mathematical Formulations & Parameter Nomenclature)", expanded=is_fullscreen):
        st.markdown("**1. Nguyên lý Chồng chất Tuyến tính cho Chế độ Đa liều (*Principle of Superposition*):**")
        st.latex(r"C_{multi}(t) = \frac{D_{load}}{D_{single}} C_{1}(t) + \sum_{k=1}^{N_{doses}-1} \frac{D_{maint}}{D_{single}} C_{1}(t - k\tau) \cdot \mathbb{I}(t \ge k\tau)")

        st.markdown("**2. Các Thông số Dược động học ở Trạng thái Cân bằng (*Steady-State PK Parameters*):**")
        st.latex(r"C_{avg,ss} = \frac{AUC_{0-\tau,ss}}{\tau} \quad ; \quad \%PTF\text{ (Dao động đỉnh - đáy)} = \frac{C_{max,ss} - C_{min,ss}}{C_{avg,ss}} \times 100\%")
        st.latex(r"\text{Swing} = \frac{C_{max,ss} - C_{min,ss}}{C_{min,ss}} \times 100\% \quad ; \quad R_{ac}\text{ (Hệ số tích lũy)} = \frac{AUC_{0-\tau,ss}}{AUC_{0-\tau,\text{liều 1}}}")

        st.markdown(r"**3. Đánh giá Biên Tiêu chuẩn Kiểm nghiệm Hòa tan (*Dissolution Specification Limits — FDA $\le 20\%$ Rule*):**")
        st.latex(r"\Delta C_{max}\% = \frac{\left|C_{max,Upper} - C_{max,Lower}\right|}{C_{max,Target}} \times 100\% \le 20\% \quad ; \quad \Delta AUC\% = \frac{\left|AUC_{Upper} - AUC_{Lower}\right|}{AUC_{Target}} \times 100\% \le 20\%")

        st.markdown(
            r"""
| Thông số Hiển thị trên UI | Đơn vị | Ý nghĩa Lâm sàng & Kiểm soát Chất lượng |
| :--- | :--- | :--- |
| $\tau, N_{doses}$ — *Dosing Interval & Count* | $\text{h}$, liều | Khoảng cách giữa hai lần dùng thuốc liên tiếp (ví dụ $\tau = 12\text{ h}$ hoặc $24\text{ h}$) và tổng số liều mô phỏng |
| $D_{load}, D_{maint}$ — *Loading & Maintenance Dose* | $\text{mg}$ | Liều nạp tấn công ban đầu (giúp đạt nhanh nồng độ điều trị ngay liều 1) và liều duy trì định kỳ |
| $C_{max,ss}, C_{min,ss}, C_{avg,ss}$ | $\text{mg/L}$ | Nồng độ đỉnh, nồng độ đáy ngay trước liều kế tiếp và nồng độ trung bình trong một chu kỳ liều $\tau$ ở trạng thái cân bằng |
| $\%PTF$ — *Peak-to-Trough Fluctuation* | $\%$ | Độ dao động nồng độ đỉnh – đáy chuẩn hóa theo $C_{avg,ss}$ (dạng ER tốt sẽ giảm mạnh $\%PTF$ so với dạng IR) |
| $\text{Swing}$ — *Swing Ratio* | $\%$ | Độ dao động đỉnh – đáy chuẩn hóa theo nồng độ đáy $C_{min,ss}$ |
| $R_{ac}$ — *Accumulation Index* | — | Hệ số tích lũy thuốc khi dùng đa liều lặp lại so với liều đầu tiên ($R_{ac} \ge 1.0$) |
| $MEC, MTC$ — *Therapeutic Window* | $\text{mg/L}$ | Nồng độ tối thiểu có hiệu quả (*Min. Effective Conc.*) và nồng độ tối thiểu gây độc (*Min. Toxic Conc.*) |
| $\Delta C_{max}\%, \Delta AUC\%$ — *Safe Space Spread* | $\%$ | Chênh lệch phần trăm thông số PK dự đoán giữa Biên hòa tan trên (*Upper Limit*) và Biên dưới (*Lower Limit*) |
"""
        )

    with st.expander("4. Thuật ngữ (UI-Mapped Bilingual Technical Glossary)", expanded=is_fullscreen):
        st.markdown(
            r"""
- **Độ Dao động Đỉnh – Đáy ($\%PTF$ — *Peak-to-Trough Fluctuation*) & Độ Vung (*Swing*):** Hai chỉ số đánh giá độ phẳng của đường cong nồng độ máu ở trạng thái cân bằng: $\%PTF = \frac{C_{max,ss} - C_{min,ss}}{C_{avg,ss}} \times 100\%$ và $\text{Swing} = \frac{C_{max,ss} - C_{min,ss}}{C_{min,ss}} \times 100\%$.
- **Hệ số Tích lũy ($R_{ac}$ — *Accumulation Ratio*):** Tỷ số giữa diện tích dưới đường cong trong một khoảng cách liều ở trạng thái cân bằng ($AUC_{0-\tau,ss}$) và diện tích dưới đường cong của liều đầu tiên ($AUC_{0-\tau,1}$).
- **Liều Nạp ($D_{load}$ — *Loading Dose*) & Liều Duy trì ($D_{maint}$ — *Maintenance Dose*):** $D_{load}$ là liều khởi đầu cao hơn nhằm đưa nồng độ huyết tương vượt qua ngưỡng $MEC$ ngay lập tức; $D_{maint}$ là liều lặp lại mỗi chu kỳ $\tau$ để bù đắp đúng lượng thuốc bị thải trừ.
- **Không gian An toàn Sinh dược học (*Biopharmaceutics Safe Space*):** Vùng giới hạn giữa Biên hòa tan trên (*Upper Limit*) và Biên hòa tan dưới (*Lower Limit*) mà mọi lô sản xuất nằm trong đó đều được bảo chứng tương đương sinh học ($\Delta C_{max}\% \le 20\%$ và $\Delta AUC\% \le 20\%$).
"""
        )

    with st.expander("5. Câu hỏi Gợi ý & Chủ đề Tự học (Inquiry-Based Questions & Doctoral Self-Study Topics)", expanded=is_fullscreen):
        st.markdown(
            f"""
- **❓ Câu hỏi Thực nghiệm & Tư duy Phản biện (Chế độ hiện tại: `{input_mode}`, Công thức đích: `{target_form}`):**
  1. *Chuyển sang chế độ `Thanh trượt tham số Weibull` ở Mục 6.1: Khi giữ nguyên $F_{{max}} = 99\\%$ nhưng tăng tham số tỷ lệ thời gian $\\alpha$ (làm thuốc giải phóng chậm hơn), tại sao nồng độ đỉnh đơn liều $C_{{max,pred}}$ giảm rõ rệt nhưng tổng diện tích $AUC_{{0-\\infty,pred}}$ hầu như không đổi? Khi nhìn xuống đồ thị Đa liều ở Mục 6.2, chỉ số $\\%PTF$ và $\\text{{Swing}}$ được cải thiện như thế nào?*
  2. *Ở Mục 6.2, nếu bạn tăng liều nạp $D_{{load}}$ lớn gấp $1.5 - 2.0$ lần liều duy trì $D_{{maint}}$, trạng thái cân bằng (*Steady State*) đạt được sớm hơn như thế nào ở chu kỳ liều đầu tiên? Tại sao giá trị $C_{{max,ss}}$ và $C_{{min,ss}}$ ở các chu kỳ cuối lại chỉ phụ thuộc vào $D_{{maint}}$ và $\\tau$ chứ không phụ thuộc vào $D_{{load}}$?*
  3. *Ở Mục 6.3 (Đánh giá Biên Hòa tan Xuất xưởng cho `{target_form}`), hãy tăng dần dung sai $\\pm\\Delta\\%$ từ $10\\%$ lên $20\\%$: Thông số nào giữa $\\Delta C_{{max}}\\%$ và $\\Delta AUC\\%$ chạm ngưỡng trần $20\\%$ của US FDA trước? Vì sao biên hòa tan ở thời điểm cuối lại quyết định trực tiếp $\\Delta AUC\\%$?*
- **🔬 Chủ đề Nghiên cứu Chuyên sâu Gợi ý cho Nghiên cứu sinh Tiến sĩ:**
  - **Tiêu chuẩn Hòa tan Có Ý nghĩa Lâm sàng (*Clinically Relevant Dissolution Specifications — CRDS*, Suarez-Sharp et al., 2020):** Phương pháp tích hợp cửa sổ PK/PD ($[MEC, MTC]$) và không gian an toàn sinh dược học (*Safe Space*) vào hồ sơ đăng ký thuốc theo ICH Q8/Q9/Q10.
  - **Phương pháp Mặt Đáp ứng (*Response Surface Methodology — DoE*) kết hợp IVIVC:** Xây dựng hàm ánh xạ trực tiếp từ biến số công thức (hàm lượng HPMC, kích thước hạt, lực dập viên) sang các thông số Weibull $(\\alpha, \\beta)$ và $\\%PTF$ trạng thái cân bằng.
  - **Sự vi phạm Nguyên lý Chồng chất Tuyến tính (*Breakdown of Superposition*):** Mô phỏng đa liều khi dược chất có hiện tượng tự cảm ứng enzyme (*Auto-induction*, ví dụ carbamazepine) hoặc ức chế phụ thuộc thời gian (*Time-Dependent Inhibition — TDI*).
"""
        )

    with st.expander("6. Tài liệu Tham khảo (Authoritative Academic & Regulatory References)", expanded=is_fullscreen):
        st.markdown(
            r"""
1. Shargel, L., & Yu, A. B. C. (2015). *Applied Biopharmaceutics & Pharmacokinetics* (7th ed.). McGraw-Hill Education *(Chapter: Multiple-Dosage Regimens)*.
2. Suarez-Sharp, S., et al. (2020). Applications of Clinically Relevant Dissolution Testing: Workshop Summary Report. *The AAPS Journal*, 22(4), 74.
3. ICH Harmonised Tripartite Guideline (2009). *Pharmaceutical Development — Q8(R2)*. International Council for Harmonisation.
4. US FDA (1997). *Guidance for Industry: Extended Release Oral Dosage Forms: Development, Evaluation, and Application of In Vitro/In Vivo Correlations* *(Section VI: Applications of an IVIVC — Setting Dissolution Specifications)*.
5. Pepin, X. J. H., et al. (2021). Justification of drug product dissolution specifications using biopharmaceutics modeling and simulation. *Journal of Pharmaceutical Sciences*, 110(2), 555–569.
"""
        )


# ==============================================================================
# PHÂN HỆ 7: MÔ PHỎNG THỬ NGHIỆM TƯƠNG ĐƯƠNG SINH HỌC ẢO (VIRTUAL BIOEQUIVALENCE - VBE)
# ==============================================================================
def _render_tab7_help(is_fullscreen: bool = False) -> None:
    study_design = st.session_state.get("vbe_study_design", "2x2 Crossover (Chéo 2 giai đoạn)")
    reg_mode = st.session_state.get("vbe_regulatory_mode", "Average BE (Chuẩn 80.00 - 125.00%)")
    nca_method = st.session_state.get("vbe_nca_method", "Linear-Up / Log-Down (Chuẩn FDA/EMA)")

    is_replicate = "Replicate" in str(study_design) or "3" in str(study_design) or "4" in str(study_design)
    needs_replicate = any(k in str(reg_mode) for k in ("RSABE", "ABEL", "NTI"))

    with st.container(border=True):
        st.markdown("🎯 **Trạng thái Ngữ cảnh Thực hành Phân hệ 7 (Live Workspace Diagnostics):**")
        st.markdown(
            f"- **Thiết kế lâm sàng ảo (Bước 2):** `{study_design}` | **Quy tắc NCA cá thể (Bước 4):** `{nca_method}`\n"
            f"- **Khung Pháp quy Đánh giá BE (Bước 5):** `{reg_mode}`"
        )
        if needs_replicate and not is_replicate:
            st.caption(
                "⚠️ **Cảnh báo Tương thích Thiết kế & Pháp quy:** Bạn đang chọn chế độ quy chiếu phương sai (`RSABE / ABEL / NTI`) nhưng thiết kế nghiên cứu chưa phải là thiết kế lặp lại (*Replicate*). Để ước lượng được độ lệch chuẩn nội cá thể của riêng thuốc Đối chiếu ($s_{WR}, CV_{WR}$), hãy chuyển Thiết kế ở Bước 2 sang **3-Way Partial Replicate** hoặc **4-Way Full Replicate**."
            )
        elif is_replicate:
            st.caption(
                "✅ **Thiết kế Lặp lại Hợp lệ (*Replicate Design*):** Cho phép bóc tách độc lập phương sai nội cá thể của thuốc Đối chiếu ($s_{WR}^2$) và thuốc Thử ($s_{WT}^2$), sẵn sàng cho kiểm định **US FDA RSABE**, **EMA ABEL** hoặc **FDA NTI**."
            )
        else:
            st.caption(
                "ℹ️ **Thiết kế Tiêu chuẩn:** Hệ thống thực hiện phân tích phương sai ANOVA trên thang lôgarit tự nhiên ($\\ln C_{max}, \\ln AUC$), kiểm định **TOST 90% CI** trong khoảng $[80.00\\%, 125.00\\%]$ và ước lượng xác suất thành công $P(\\text{BE})$ kèm khoảng tin cậy Wilson 95%."
            )

    with st.expander("1. Hướng dẫn Thao tác (Operational Guide & Practical SOP)", expanded=True):
        st.markdown(
            r"""
- **Bước 1 — Nạp Dữ liệu Hòa tan Thuốc Đối chiếu (R) & Thuốc Thử (T):**
  - Khai báo thông số hòa tan của hai thuốc: Giá trị trung bình ($\text{Mean } \%$), Độ biến thiên ($\%CV$) và Số viên thử nghiệm ($n \ge 12$).
  - Hoặc bấm `📂 Nạp Dữ liệu Mẫu R & T` để tải nhanh bộ dữ liệu chuẩn.
- **Bước 2 — Đánh giá Tương đồng In Vitro ($f_1, f_2$ & Bootstrap $f_2$):**
  - Chọn khung pháp quy đối chiếu (`US FDA` hoặc `EMA`).
  - Hệ thống tự động kiểm tra điều kiện biến thiên hòa tan. Nếu $\%CV$ vượt ngưỡng quy định ($> 20\%$ ở các mốc sớm hoặc $> 10\%$ ở các mốc muộn), hệ thống tự động kích hoạt **Bootstrap $f_2$ phi tham số ($B = 1000 - 5000$ lần lấy mẫu lại)** để tính phân vị thứ 5 của kỳ vọng $E(f_2)$.
- **Bước 3 — Khớp Động học Hòa tan 6 Mô hình cho R và T:**
  - Chọn mô hình động học tối ưu cho thuốc R và thuốc T (hệ thống tự động đề xuất mô hình có $AIC_c$ nhỏ nhất).
- **Bước 4 — Thiết kế Nghiên cứu Lâm sàng Ảo & Phân tách Phương sai:**
  - Chọn **Thiết kế Nghiên cứu**:
    - `2x2 Crossover (Chéo 2 giai đoạn)`: Thiết kế chuẩn mực cho thuốc thông thường.
    - `Parallel (Song song)`: Dùng khi thuốc có thời gian bán thải rất dài.
    - `3-Way Partial Replicate (RTR / TRT)` hoặc `4-Way Full Replicate (TRTR / RTRT)`: Bắt buộc khi kiểm định thuốc biến thiên cao (HVD: RSABE/ABEL) hoặc thuốc trị liệu hẹp (NTI).
  - Khai báo số người tình nguyện $N$, biến thiên liên cá thể $CV_{inter}\%$, biến thiên nội cá thể $CV_{intra}\%$.
  - Tích chọn `Khấu trừ phần biến thiên hòa tan khỏi tổng CV nội cá thể` ($\sigma_{WSV,sys}^2 = \sigma_{WSV,tot}^2 - \sigma_{diss}^2$) để chống tính trùng lặp hai lần biến thiên.
  - Bấm nút `📅 Tạo Sơ đồ Phân bổ Nghiên cứu`, sau đó bấm `🚀 Áp dụng Thiết kế & Chạy Mô phỏng Thử nghiệm VBE`.
- **Bước 5 — Phân tích Dược động học Không ngăn Cá thể (Subject-level NCA):**
  - Chọn quy tắc tính diện tích NCA (`Linear-Up / Log-Down`), kiểm tra bảng thông số $C_{max}, T_{max}, AUC$ của từng hồ sơ cá thể.
- **Bước 6 & 7 — Đánh giá Thống kê Tương đương Sinh học theo Khung Pháp quy:**
  - Chọn **Khung Pháp quy Đánh giá BE**:
    - `Average BE (Chuẩn 80.00 - 125.00%)`: Kiểm định TOST $90\%$ CI cho GMR.
    - `Thuốc có khoảng trị liệu hẹp (NTI)`: Khoảng hẹp $[90.00\%, 111.11\%]$ theo EMA hoặc NTI RSABE theo US FDA.
    - `Thuốc biến thiên cao (HVD - EMA ABEL)`: Mở rộng giới hạn $C_{max}$ theo $s_{WR}$.
    - `Thuốc biến thiên cao (HVD - US FDA RSABE)`: Quy chiếu tham chiếu theo tiêu chuẩn FDA.
  - Đánh giá Bảng ANOVA, Lực thống kê Power $\%$, Phân tích phi tham số Hodges-Lehmann cho $T_{max}$, Chẩn đoán Outlier ($|r_i| > 3.0$), Phân tích độ nhạy, và Xác suất thành công $P(\text{BE})$ kèm khoảng tin cậy Wilson $95\%$.
"""
        )

    with st.expander("2. Tóm tắt Lý thuyết (Sơ đồ Minh họa) & Tiêu chuẩn Pháp quy (Theory, Diagrams & Regulatory Standards)", expanded=True):
        st.markdown(get_ivivc_pipeline_svg(), unsafe_allow_html=True)
        st.markdown(
            r"""
- **Bản chất của Thử nghiệm Tương đương Sinh học Ảo (*Virtual Bioequivalence — VBE*):**
  - VBE là cầu nối giữa kiểm soát chất lượng *in vitro* (QbD) và đáp ứng lâm sàng *in vivo* trên quần thể người tình nguyện ảo. Bằng cách kết hợp mô hình IVIVC Mức A đã thẩm định với thuật toán mô phỏng Monte Carlo, VBE cho phép dự báo xác suất thành công $P(\text{BE})$ của một thử nghiệm lâm sàng thực tế trước khi tốn kém chi phí thực hiện trên người.
- **Kỹ thuật Phân tách Ba Nguồn Biến thiên (*Three Sources of Variability Segregation*):**
  - Hệ thống tách bạch ba nguồn dao động độc lập:
    1. **Biến thiên giữa các viên thuốc *in vitro* ($\sigma_{diss}^2$):** Xuất phát từ sai số khối lượng, độ xốp, phân bố kích thước hạt tá dược.
    2. **Biến thiên liên cá thể (*Between-Subject Variability — $\sigma_{BSV}^2$*):** Khác biệt về độ thanh thải $CL$, thể tích phân bố $V$, lưu lượng máu qua gan/thận giữa các cá thể. Nguồn biến thiên này được triệt tiêu trong thiết kế chéo (*Crossover*).
    3. **Biến thiên nội cá thể hệ thống (*Systemic Within-Subject Variability — $\sigma_{WSV,sys}^2$*):** Dao động sinh lý giữa các giai đoạn thử nghiệm của cùng một cá thể (nhu động ruột, tốc độ tháo rỗng dạ dày, lưu lượng máu sau ăn).
  - **Nguyên lý Khấu trừ Phương sai Hòa tan (*Dissolution Variance Deduction*):** Bắt buộc tính $\sigma_{WSV,sys}^2 = \max(\sigma_{WSV,tot}^2 - \sigma_{diss}^2, 0.0001)$ nhằm ngăn chặn hiện tượng **tính trùng lặp hai lần biến thiên (*Double-Counting of Variability*)** khi sinh nồng độ từng viên thuốc cá thể.
- **Tổng hợp Tiêu chuẩn Chấp nhận Tương đương Sinh học theo Khung Pháp quy Quốc tế:**
  - **Tiêu chuẩn Trung bình Chuẩn (*Standard Average Bioequivalence — ABE*):** Khoảng tin cậy $90\%$ của tỷ số trung bình hình học ($\text{GMR}$) phải nằm hoàn toàn trong khoảng **$[80.00\%, 125.00\%]$** (US FDA yêu cầu đồng thời trên $C_{max}, AUC_{0-t}, AUC_{0-\infty}$ đối với thuốc MR; EMA và ICH M13A yêu cầu trên $C_{max}$ và $AUC_{0-t}$).
  - **Thuốc có Khoảng Trị liệu Hẹp (*Narrow Therapeutic Index — NTI*, ví dụ tacrolimus, warfarin, levothyroxine):**
    - **Theo EMA (Section 4.1.9):** Khoảng chấp nhận $90\%\text{ CI}$ thu hẹp nghiêm ngặt về **$[90.00\%, 111.11\%]$**.
    - **Theo US FDA (NTI RSABE trên thiết kế Replicate 4 giai đoạn):** Phải đạt đồng thời **cả 3 tiêu chuẩn**: (1) Giới hạn trên $95\%$ của tiêu chuẩn quy chiếu với $\sigma_{W0} = 0.10$ phải $\le 0$, (2) Khoảng tin cậy $90\%$ không quy chiếu nằm trong $[80.00\%, 125.00\%]$, và (3) Giới hạn trên $90\%$ của tỷ số độ lệch chuẩn nội cá thể $s_{WT}/s_{WR} \le 2.5$.
  - **Thuốc Biến thiên Cao (*Highly Variable Drugs — HVD*, khi $CV_{WR} > 30\%$ tức $s_{WR} \ge 0.294$ trên thiết kế Replicate):**
    - **Khung EMA (*ABEL — Average Bioequivalence with Expanding Limits*):** Chỉ cho phép mở rộng giới hạn của **$C_{max}$** theo công thức $[L, U] = \exp(\mp 0.760 \cdot s_{WR})$ (tối đa từ $69.84\%$ đến $143.19\%$ khi $CV_{WR} \ge 50\%$), kèm ràng buộc ước lượng điểm $\text{GMR} \in [80.00\%, 125.00\%]$. Chỉ tiêu $AUC_{0-t}$ **luôn giữ nguyên giới hạn $[80.00\%, 125.00\%]$**.
    - **Khung US FDA (*RSABE — Reference-Scaled Average Bioequivalence*):** Cho phép áp dụng quy chiếu phương sai (cận trên khoảng tin cậy $95\%$ theo xấp xỉ Howe $\le 0$) cho **cả $C_{max}$ và $AUC$** nếu $s_{WR} \ge 0.294$, đồng thời bắt buộc ước lượng điểm $\text{GMR} \in [80.00\%, 125.00\%]$.
- **Quy tắc Xử lý Sai số Thô & Phân tích Độ nhạy theo Hướng dẫn EMA (Section 4.1.10):**
  - Cơ quan quản lý **nghiêm cấm loại bỏ tùy tiện điểm ngoại lai** chỉ vì lý do thống kê. Phương pháp pháp quy chuẩn là: (1) Nhận diện điểm nghi ngờ ngoại lai qua **Phần dư chuẩn hóa ngoại hóa (*Studentized Residuals* $|r_i| > 3.0$)** và **Hàng rào Khoảng tứ phân vị Tukey ($3.0 \times IQR$)**, (2) Thực hiện **Phân tích Độ nhạy (*Sensitivity Analysis*)** báo cáo song song kết quả đầy đủ và kết quả sau khi loại trừ outlier để chứng minh tính vững (*robustness*) của kết luận BE.
"""
        )

    with st.expander("3. Phương trình Toán học & Giải thích Biến số (Mathematical Formulations & Parameter Nomenclature)", expanded=is_fullscreen):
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

        st.markdown("**4. Mô hình Phân tích Phương sai ANOVA & Hệ số Biến thiên (*Crossover ANOVA & Variance Components*):**")
        st.latex(r"Y_{ijk} = \ln(\text{PK})_{ijk} = \mu + \text{Seq}_i + \text{Subj}(\text{Seq})_{ik} + \text{Per}_j + \text{Trt}_k + \epsilon_{ijk}")
        st.latex(r"CV_{intra}(\%) = 100 \times \sqrt{\exp(MS_{res}) - 1} \quad ; \quad CV_{inter}(\%) = 100 \times \sqrt{\exp\left(\max\left(\frac{MS_{subj(seq)} - MS_{res}}{2}, 0\right)\right) - 1}")

        st.markdown("**5. Lực Thống kê TOST (*Statistical Power*, Phillips 1990) & Ước lượng Hodges-Lehmann cho $T_{max}$:**")
        st.latex(r"\text{Power} = \int_{0}^{\infty} \left[ \Phi\left(\frac{\Delta - \ln(0.80)}{SE} - t_{1-\alpha, \nu} z\right) - \Phi\left(\frac{\Delta - \ln(1.25)}{SE} + t_{1-\alpha, \nu} z\right) \right] f_{\chi}(\sqrt{\nu} z) \sqrt{\nu} \, dz")
        st.latex(r"\hat{\Delta}_{HL} = \text{median}\left(\left\{\frac{d_i + d_j}{2} \;\middle|\; 1 \le i \le j \le N\right\}\right) \quad \text{với } d_k = T_{max,T,k} - T_{max,R,k}")

        st.markdown(
            r"""
| Thông số Hiển thị trên UI | Đơn vị | Ý nghĩa Thống kê Sinh học & Lâm sàng |
| :--- | :--- | :--- |
| $f_1, f_2, \text{Bootstrap } f_2$ | — | Hệ số khác biệt ($f_1 \le 15$), hệ số tương đồng ($f_2 \ge 50$) và phân vị thứ 5 của kỳ vọng Bootstrap $E(f_2)$ |
| $\sigma_{BSV}^2, \sigma_{WSV,sys}^2$ | Thang $\ln^2$ | Phương sai liên cá thể (triệt tiêu trong Crossover) và phương sai nội cá thể hệ thống sau khi khấu trừ biến thiên hòa tan |
| $\text{GMR}, 90\%\text{ CI}$ | $\%$ | Tỷ số trung bình hình học (T/R) và khoảng tin cậy $90\%$ tương ứng với hai kiểm định một phía TOST ($\alpha = 0.05$) |
| $MS_{res}, MS_{subj(seq)}$ | Thang $\ln^2$ | Trung bình bình phương sai số dư nội cá thể và trung bình bình phương cá thể lồng trong trình tự trong bảng ANOVA |
| $CV_{intra}, CV_{inter}, CV_{WR}$ | $\%$ | Hệ số biến thiên nội cá thể chung, liên cá thể và hệ số biến thiên nội cá thể của riêng thuốc Đối chiếu R |
| $P(\text{BE}), \text{Wilson } 95\%\text{ CI}$ | $\%$ | Xác suất thành công tương đương sinh học qua $N_{trials}$ mô phỏng Monte Carlo và khoảng tin cậy nhị thức Wilson |
| $\hat{\Delta}_{HL}$ — *Hodges-Lehmann* | $\text{h}$ | Ước lượng điểm phi tham số của độ dịch chuyển trung vị $T_{max,T} - T_{max,R}$ kèm kiểm định Wilcoxon |
| $|r_i| > 3.0$ — *Studentized Residual* | — | Phần dư chuẩn hóa ngoại hóa dùng phát hiện cá thể ngoại lai (*Outlier*) trong phân tích độ nhạy EMA |
"""
        )

    with st.expander("4. Thuật ngữ (UI-Mapped Bilingual Technical Glossary)", expanded=is_fullscreen):
        st.markdown(
            r"""
- **Hệ số Khác biệt ($f_1$) & Hệ số Tương đồng ($f_2$) / Bootstrap $f_2$:** $f_1 \in [0, 15]$ đo sai số tương đối phần trăm trung bình; $f_2 \in [50, 100]$ đo độ tương đồng khoảng cách Euclid lôgarit. Khi $CV\%$ hòa tan $> 20\%$ ở các mốc sớm hoặc $> 10\%$ ở các mốc sau, hệ thống tự động dùng **Bootstrap phi tham số ($B = 1000 - 5000$ lần lấy mẫu lại)** để tính phân vị thứ 5 của $f_2$.
- **Khấu trừ Phương sai Hòa tan (*Dissolution Variance Deduction*):** Kỹ thuật tách phương sai $\sigma_{WSV,sys}^2 = \sigma_{WSV,tot}^2 - \sigma_{diss}^2$ nhằm ngăn chặn hiện tượng **tính trùng lặp hai lần biến thiên (*Double-Counting of Variability*)** khi mô phỏng viên thuốc cá thể.
- **Hai Kiểm định Một Phía (*Two One-Sided Tests — TOST*, Schuirmann 1987):** Quy trình kiểm định thống kê tương đương sinh học chuẩn quốc tế với mức ý nghĩa $\alpha = 0.05$ cho mỗi phía, tương đương toán học với việc kiểm tra $90\%\text{ CI}$ của GMR nằm gọn trong giới hạn chấp nhận.
- **Tương đương Sinh học Trung bình Quy chiếu Tham chiếu (*US FDA RSABE* vs. *EMA ABEL*):** Hai phương pháp pháp quy cho phép mở rộng giới hạn chấp nhận theo độ lệch chuẩn nội cá thể của thuốc Đối chiếu ($s_{WR}$) khi $CV_{WR} > 30\%$ trên thiết kế lặp lại (*3-Way Partial* hoặc *4-Way Full Replicate*).
- **Khoảng Tin cậy Wilson 95% (*Wilson Score 95% CI*):** Khoảng tin cậy nhị thức chính xác cho tỷ lệ thành công Monte Carlo $P(\text{BE}) = k/N_{trials}$, không bị suy biến ở biên $0\%$ hoặc $100\%$.
- **Ước lượng Điểm Hodges-Lehmann ($\hat{\Delta}_{HL}$):** Trung vị của mọi trung bình cặp chênh lệch Walsh $(d_i + d_j)/2$, dùng làm ước lượng điểm phi tham số chuẩn cho độ lệch thời gian đạt đỉnh $T_{max,T} - T_{max,R}$.
- **Phần dư Chuẩn hóa Ngoại hóa (*Studentized Residual*, $r_i$):** Phần dư của từng quan sát trong mô hình ANOVA chia cho sai số chuẩn ước lượng khi đã bỏ quan sát đó, dùng để phát hiện điểm ngoại lai khi $|r_i| > 3.0$.
"""
        )

    with st.expander("5. Câu hỏi Gợi ý & Chủ đề Tự học (Inquiry-Based Questions & Doctoral Self-Study Topics)", expanded=is_fullscreen):
        st.markdown(
            f"""
- **❓ Câu hỏi Thực nghiệm & Tư duy Phản biện (Cấu hình hiện tại: `{study_design}` | `{reg_mode}`):**
  1. *Tại Bước 2, hãy thử bật và tắt hộp kiểm `Khấu trừ phần biến thiên hòa tan khỏi tổng CV nội cá thể` ($\\sigma_{{WSV,sys}}^2 = \\sigma_{{WSV,tot}}^2 - \\sigma_{{diss}}^2$): Tại sao nếu không khấu trừ, phương sai nội cá thể $CV_{{intra}}$ thu được trong bảng ANOVA ở Bước 5 lại bị đội lên cao hơn giá trị $CV_{{intra}}$ mục tiêu mà bạn đã nhập?*
  2. *Khi dược chất có $CV_{{intra}} = 38\\%$ (Thuốc biến thiên cao — HVD), hãy chuyển Thiết kế ở Bước 2 sang `4-Way Full Replicate (TRTR / RTRT)` và so sánh kết quả ở Bước 5 giữa 3 chế độ: `Average BE`, `EMA ABEL` và `US FDA RSABE`. Tại sao cỡ mẫu cần thiết để đạt xác suất thành công $P(\\text{{BE}}) \\ge 80\\%$ lại giảm đáng kể khi áp dụng RSABE/ABEL?*
  3. *Quan sát Bảng ANOVA ở Bước 5: Tại sao trong thiết kế chéo (`Crossover`), biến thiên liên cá thể lớn ($CV_{{inter}} = 40 - 50\\%$) chỉ làm tăng $MS_{{subj(seq)}}$ nhưng hoàn toàn không làm rộng khoảng tin cậy $90\\%\\text{{ CI}}$ của tỷ số GMR, trong khi nếu chuyển sang thiết kế `Parallel (Song song)` thì $90\\%\\text{{ CI}}$ lập tức bị giãn rộng và trượt BE?*
  4. *Kiểm tra bảng Phân tích Độ nhạy Outlier ($|r_i| > 3.0$) và Ước lượng Hodges-Lehmann cho $T_{{max}}$ ở Bước 5: Tại sao $T_{{max}}$ không được biến đổi lôgarit và đưa vào mô hình ANOVA tham số như $C_{{max}}$ và $AUC$?*
- **🔬 Chủ đề Nghiên cứu Chuyên sâu Gợi ý cho Nghiên cứu sinh Tiến sĩ:**
  - **Xấp xỉ Howe – Cornish-Fisher (Howe 1974) cho Cận trên 95% của Tiêu chuẩn RSABE & NTI (US FDA):** Cách xây dựng khoảng tin cậy chính xác cho tổ hợp tuyến tính các thành phần phương sai $\\eta = (\\bar{{Y}}_T - \\bar{{Y}}_R)^2 - \\theta_s s_{{WR}}^2 \\le 0$.
  - **Thiết kế Thích ứng Hai Giai đoạn (*Two-Stage Sequential Adaptive Design — Potvin et al. 2008 & ICH M13A*):** Cách kiểm soát sai số loại I tổng thể (*Familywise Type I Error Rate* $\\alpha \\le 0.05$) thông qua mức ý nghĩa hiệu chỉnh Pocock $\\alpha_{{adj}} = 0.0294$ ($94.12\\%\\text{{ CI}}$).
  - **Bằng chứng Tích hợp Mô hình (*Model-Integrated Evidence — MIE*) & PBPK-VBE:** Sử dụng thử nghiệm tương đương sinh học ảo trên quần thể bệnh nhân suy gan/suy thận hoặc tương tác thức ăn (*Food-Effect VBE*) trong hồ sơ ANDA/NDA.
"""
        )

    with st.expander("6. Tài liệu Tham khảo (Authoritative Academic & Regulatory References)", expanded=is_fullscreen):
        st.markdown(
            r"""
1. ICH Harmonised Guideline (2024). *Bioequivalence for Immediate-Release Solid Oral Dosage Forms — M13A*. International Council for Harmonisation.
2. US FDA (2021). *Guidance for Industry: Bioequivalence Studies With Pharmacokinetic Endpoints for Drugs Submitted Under an ANDA*. Center for Drug Evaluation and Research (CDER).
3. EMA (2010). *Guideline on the Investigation of Bioequivalence* (CPMP/EWP/QWP/1401/98 Rev. 1/ Corr **). European Medicines Agency.
4. Schuirmann, D. J. (1987). A comparison of the two one-sided tests procedure and the power approach for assessing the equivalence of average bioavailability. *Journal of Pharmacokinetics and Biopharmaceutics*, 15(6), 657–680.
5. Tothfalusi, L., & Endrenyi, L. (2016). Algorithms for evaluating reference scaled average bioequivalence: power, bias, and consumer risk. *Statistics in Medicine*, 35(16), 2790–2805.
6. Phillips, K. E. (1990). Power of the two one-sided tests procedure in bioequivalence. *Journal of Pharmacokinetics and Biopharmaceutics*, 18(2), 137–144.
7. Hodges, J. L., & Lehmann, E. L. (1963). Estimates of location based on rank tests. *The Annals of Mathematical Statistics*, 34(2), 598–611.
8. Shah, V. P., Tsong, Y., Sathe, P., & Liu, J. P. (1998). In vitro dissolution profile comparison—statistics and analysis of the similarity factor, f2. *Pharmaceutical Research*, 15(6), 889–896.
"""
        )
