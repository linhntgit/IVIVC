# -*- coding: utf-8 -*-
r"""
Hệ thống Từ điển Thuật ngữ Hợp nhất Toàn Ứng dụng IVIVC (Unified Cross-Module Glossary — Phân hệ 1–7).

Mục tiêu khoa học:
1. Quy tụ toàn bộ thuật ngữ thực tế từ Phân hệ 1 đến Phân hệ 7 về một kho tra cứu thống nhất.
2. Chuẩn hóa các thuật ngữ liên phân hệ (xuất hiện ở >= 2 phân hệ) về MỘT định nghĩa cốt lõi duy nhất,
   không mâu thuẫn, đồng thời hiển thị đầy đủ vai trò ngữ cảnh riêng của thuật ngữ tại từng phân hệ.
3. Hỗ trợ tìm kiếm đa ngôn ngữ (Tiếng Việt có/không dấu, Tiếng Anh, chữ viết tắt) và nút điều hướng
   một chạm tới đúng mục lý thuyết/thuật ngữ của Phân hệ liên quan.
"""

from functools import lru_cache
from typing import Any, Callable, Dict, List, Tuple
import streamlit as st

from components.math_display import format_help_markdown, normalize_math_for_search

from components.tab1_help_content import TAB1_GLOSSARY_ENTRIES, navigate_to_tab1_help
from components.tab2_help_content import TAB2_GLOSSARY_ENTRIES, navigate_to_tab2_help
from components.tab3_help_content import TAB3_GLOSSARY_ENTRIES, navigate_to_tab3_help
from components.tab4_help_content import TAB4_GLOSSARY_ENTRIES, navigate_to_tab4_help
from components.tab5_help_content import TAB5_GLOSSARY_ENTRIES, navigate_to_tab5_help
from components.tab6_help_content import TAB6_GLOSSARY_ENTRIES, navigate_to_tab6_help
from components.tab7_help_content import TAB7_GLOSSARY_ENTRIES, navigate_to_tab7_help


_MODULE_SOURCES: List[Tuple[int, str, List[Dict[str, str]], Callable[..., None]]] = [
    (1, "Phân hệ 1", TAB1_GLOSSARY_ENTRIES, navigate_to_tab1_help),
    (2, "Phân hệ 2", TAB2_GLOSSARY_ENTRIES, navigate_to_tab2_help),
    (3, "Phân hệ 3", TAB3_GLOSSARY_ENTRIES, navigate_to_tab3_help),
    (4, "Phân hệ 4", TAB4_GLOSSARY_ENTRIES, navigate_to_tab4_help),
    (5, "Phân hệ 5", TAB5_GLOSSARY_ENTRIES, navigate_to_tab5_help),
    (6, "Phân hệ 6", TAB6_GLOSSARY_ENTRIES, navigate_to_tab6_help),
    (7, "Phân hệ 7", TAB7_GLOSSARY_ENTRIES, navigate_to_tab7_help),
]

_NAVIGATORS: Dict[int, Callable[..., None]] = {
    1: navigate_to_tab1_help,
    2: navigate_to_tab2_help,
    3: navigate_to_tab3_help,
    4: navigate_to_tab4_help,
    5: navigate_to_tab5_help,
    6: navigate_to_tab6_help,
    7: navigate_to_tab7_help,
}

# Kho từ điển chuẩn hóa cho các khái niệm xuất hiện xuyên suốt nhiều phân hệ:
# Bảo đảm MỘT định nghĩa cốt lõi thống nhất, không mâu thuẫn, kèm công thức/đơn vị chuẩn.
_CANONICAL_CROSS_MODULE_SPECS: Dict[str, Dict[str, Any]] = {
    "uir": {
        "match_abbr": {"uir, c_δ(t)", "uir / c_δ(t)"},
        "term_vi": "Hàm Đáp ứng Xung Đơn vị (Unit Impulse Response — UIR)",
        "term_en": "Unit Impulse Response Function",
        "abbr": "UIR / c_δ(t)",
        "formula_unit": r"$c_\delta(t) = \sum A_i \exp(-\alpha_i t)$ [$(\text{mg/L})/\text{mg} = \text{L}^{-1}$]",
        "core_definition": (
            "Hàm đặc trưng nội tại của cơ thể biểu diễn diễn biến nồng độ huyết tương theo thời gian tương ứng với "
            "một đơn vị liều (1 mg) hoạt chất đưa tức thời trực tiếp vào tuần hoàn hệ thống (từ mô hình IV/Tham chiếu), "
            "đóng vai trò nhân (kernel) cho cả phép Giải chập (tính %F_abs) và Tích chập (dự đoán C(t))."
        ),
    },
    "levy_plot": {
        "match_abbr": {"levy plot"},
        "term_vi": "Đồ thị Levy (Tương quan Co giãn Thời gian In Vitro – In Vivo)",
        "term_en": "Levy Time-Scaling Plot",
        "abbr": "Levy Plot",
        "formula_unit": r"$t_{\text{vitro}} = a + b \cdot t_{\text{vivo}}$ (hoặc hàm phi tuyến) [h]",
        "core_definition": (
            "Phương trình ánh xạ giữa thời gian hòa tan in vitro và thời gian hấp thu in vivo tại cùng các mức phân suất "
            "đã giải phóng/hấp thu (%F_diss = %F_abs_norm), nhằm hiệu chỉnh sự chênh lệch tốc độ giải phóng giữa thiết bị "
            "hòa tan và ống tiêu hóa."
        ),
    },
    "flip_flop": {
        "match_abbr": {"flip-flop"},
        "term_vi": "Động học Đảo pha (Flip-Flop Pharmacokinetics)",
        "term_en": "Flip-Flop Kinetics",
        "abbr": "Flip-Flop",
        "formula_unit": "k_release / k_a < k_10",
        "core_definition": (
            "Hiện tượng dược động học trong đó tốc độ giải phóng hoặc hấp thu (k_a) chậm hơn rõ rệt so với tốc độ thải trừ "
            "hệ thống (k_10), khiến độ dốc pha cuối đường cong nồng độ đường uống phản ánh tốc độ giải phóng của dạng bào chế "
            "thay vì hằng số thải trừ thực của hoạt chất."
        ),
    },
    "weibull": {
        "match_abbr": {"weibull"},
        "term_vi": "Mô hình Động học Hòa tan Weibull",
        "term_en": "Weibull Dissolution Kinetic Model",
        "abbr": "Weibull",
        "formula_unit": r"$F(t) = F_{\max}\{1 - \exp[-(t - T_{\text{lag}})^\beta / \alpha]\}$ [%]",
        "core_definition": (
            "Hàm phân bố thực nghiệm linh hoạt biểu diễn mọi hình thái hồ sơ hòa tan (bùng nổ pha đầu khi $\\beta < 1$, "
            "bậc một khi $\\beta = 1$, chữ S khi $\\beta > 1$) dựa trên thông số tỷ lệ thời gian, hình dạng, thời gian trễ và mức bão hòa tối đa."
        ),
    },
    "weibull_alpha": {
        "match_abbr": {"α (alpha)"},
        "term_vi": r"Tham số Tỷ lệ Thời gian Weibull ($\alpha$)",
        "term_en": "Weibull Scale Parameter (alpha)",
        "abbr": "α (alpha)",
        "formula_unit": r"$\alpha$ [$\text{h}^\beta$] (với $t_{63.2\%} = T_{\text{lag}} + \alpha^{1/\beta}$)",
        "core_definition": (
            r"Tham số tỷ lệ đặc trưng cho khoảng thời gian giải phóng trong phương trình Weibull chuẩn hóa của ứng dụng "
            r"(đặt tại mẫu số $-(t - T_{\text{lag}})^\beta / \alpha$); giá trị $\alpha$ càng lớn thì tốc độ giải phóng thuốc càng chậm."
        ),
    },
    "weibull_beta": {
        "match_abbr": {"β (beta)"},
        "term_vi": r"Tham số Hình dạng Weibull ($\beta$)",
        "term_en": "Weibull Shape Parameter (beta)",
        "abbr": "β (beta)",
        "formula_unit": r"$\beta$ [Vô thứ nguyên]",
        "core_definition": (
            r"Tham số mũ quyết định hình thái độ cong đường giải phóng thuốc: $\beta < 1$ đặc trưng cho hòa tan bùng nổ sớm kiểu parabol, "
            r"$\beta = 1$ tương đương động học bậc một thuần túy, và $\beta > 1$ tạo đường cong chữ S (sigmoidal) có pha trễ khởi đầu."
        ),
    },
    "hill": {
        "match_abbr": {"hill"},
        "term_vi": r"Mô hình Sigmoid / Hill ($E_{\max}$)",
        "term_en": "Hill / Sigmoid Emax Model",
        "abbr": "Hill",
        "formula_unit": r"$y(x) = Y_{\max} \cdot \frac{x^\gamma}{K^\gamma + x^\gamma}$",
        "core_definition": (
            r"Hàm bão hòa chữ S phi tuyến đa dụng dùng để mô tả mối quan hệ tích lũy theo thời gian (đường cong hòa tan in vitro "
            r"khi $\beta > 1$) hoặc ánh xạ tương quan phi tuyến Level A từ %Hòa tan sang %Hấp thu in vivo."
        ),
    },
    "lloq": {
        "match_abbr": {"lloq"},
        "term_vi": "Giới hạn Định lượng Dưới (LLOQ)",
        "term_en": "Lower Limit of Quantitation",
        "abbr": "LLOQ",
        "formula_unit": "C < LLOQ -> 0 / BLQ [mg/L]",
        "core_definition": (
            "Ngưỡng nồng độ thấp nhất trong dịch sinh học mà phương pháp phân tích (LC-MS/MS) có thể định lượng được với "
            "độ đúng và độ chính xác chấp nhận theo quy định; mọi giá trị dưới LLOQ được xử lý BLQ trước khi chạy Giải chập/NCA."
        ),
    },
    "auc_extrap": {
        "match_abbr": {"%auc_extrap"},
        "term_vi": "Phần trăm Diện tích Dưới Đường cong Ngoại suy (%AUC_extrap)",
        "term_en": "Percentage of Extrapolated AUC",
        "abbr": "%AUC_extrap",
        "formula_unit": r"$100 \cdot (C_{\text{last}} / \lambda_z) / AUC_{0-\infty}$ [%]",
        "core_definition": (
            "Tỷ lệ phần trăm diện tích dưới đường cong nồng độ–thời gian nằm ngoài thời điểm lấy mẫu cuối cùng t_last cho đến vô cùng; "
            "theo tiêu chuẩn pháp quy cần duy trì <= 20% để bảo đảm độ tin cậy của AUC_0-∞."
        ),
    },
    "aicc": {
        "match_abbr": {"aicc"},
        "term_vi": "Tiêu chuẩn Thông tin Akaike Hiệu chỉnh (AICc)",
        "term_en": "Corrected Akaike Information Criterion",
        "abbr": "AICc",
        "formula_unit": r"$\text{AICc} = n\ln(\text{RSS}/n) + 2k + \frac{2k(k+1)}{n - k - 1}$",
        "core_definition": (
            "Chỉ số đánh giá và xếp hạng mô hình thống kê trong điều kiện cỡ mẫu nhỏ $n$, cân bằng giữa sai số dư (RSS) "
            "và hình phạt bổ sung cho số lượng tham số tự do $k$ nhằm ngăn ngừa khớp quá mức (overfitting)."
        ),
    },
    "r2_adj": {
        "match_abbr": {"r²_adj"},
        "term_vi": "Hệ số Xác định Hiệu chỉnh ($R^2_{\\text{adj}}$)",
        "term_en": "Adjusted Coefficient of Determination",
        "abbr": "R²_adj",
        "formula_unit": r"$1 - (1 - R^2)\frac{n - 1}{n - k - 1}$ [0–1]",
        "core_definition": (
            "Hệ số xác định đã hiệu chỉnh theo bậc tự do của mô hình để loại trừ hiệu ứng tăng $R^2$ giả tạo khi thêm tham số; "
            "được dùng để so sánh chất lượng khớp giữa các mô hình có số lượng tham số khác nhau."
        ),
    },
    "mat": {
        "match_abbr": {"mat", "mat_vivo"},
        "term_vi": "Thời gian Hấp thu Trung bình (MAT)",
        "term_en": "Mean Absorption Time",
        "abbr": "MAT / MAT_vivo",
        "formula_unit": "MAT = MRT_oral - MRT_IV [h]",
        "core_definition": (
            "Thời gian lưu trú trung bình của phân tử thuốc tại ống tiêu hóa trước khi hoàn tất quá trình hòa tan và "
            "thấm qua niêm mạc vào tuần hoàn chung, được tính bằng hiệu giữa MRT đường uống và MRT đường tiêm tĩnh mạch."
        ),
    },
    "mrt_oral": {
        "match_abbr": {"mrt_oral"},
        "term_vi": "Thời gian Lưu Trung bình Đường uống (MRT_oral)",
        "term_en": "Oral Mean Residence Time",
        "abbr": "MRT_oral",
        "formula_unit": "MRT_oral = AUMC_oral / AUC_oral [h]",
        "core_definition": (
            "Thời gian trung bình mỗi phân tử thuốc tồn tại trong toàn bộ chuỗi hấp thu – phân bố – thải trừ sau khi uống; "
            "là tổng của Thời gian Hấp thu Trung bình (MAT) và Thời gian Lưu Hệ thống (MRT_IV)."
        ),
    },
    "mdt_vitro": {
        "match_abbr": {"mdt_vitro"},
        "term_vi": "Thời gian Hòa tan Trung bình In Vitro (MDT_vitro)",
        "term_en": "In Vitro Mean Dissolution Time",
        "abbr": "MDT_vitro",
        "formula_unit": r"$MDT = \frac{\sum t_{\text{mid}} \Delta F}{F_{\max}}$ [h]",
        "core_definition": (
            "Chỉ số tóm tắt thời gian trung bình để các phân tử hoạt chất giải phóng khỏi dạng bào chế trong thử nghiệm hòa tan; "
            "là đại lượng in vitro dùng để đối chiếu tương quan Level B với MAT hoặc MRT_oral in vivo."
        ),
    },
}


def _strip_accents(text: str) -> str:
    """Chuẩn hóa chuỗi phục vụ tìm kiếm tiếng Việt có/không dấu, tiếng Anh và ký hiệu."""
    return normalize_math_for_search(text)


@lru_cache(maxsize=1)
def get_unified_ivivc_glossary() -> List[Dict[str, Any]]:
    """
    Hợp nhất toàn bộ từ điển thuật ngữ của Phân hệ 1–7 thành danh mục chuẩn hóa không mâu thuẫn.
    Mỗi phần tử chứa định nghĩa cốt lõi thống nhất (`core_definition`) và danh sách vai trò
    theo từng phân hệ (`module_contexts`).
    """
    canonical_buckets: Dict[str, Dict[str, Any]] = {}
    ordered_keys: List[str] = []

    abbr_to_canon: Dict[str, str] = {}
    for canon_id, spec in _CANONICAL_CROSS_MODULE_SPECS.items():
        for abbr_pat in spec["match_abbr"]:
            abbr_to_canon[abbr_pat.strip().lower()] = canon_id

    for tab_num, mod_label, entries, _nav_fn in _MODULE_SOURCES:
        role_key = f"role_in_tab{tab_num}"
        for idx, entry in enumerate(entries):
            abbr_norm = entry.get("abbr", "").strip().lower()
            canon_id = abbr_to_canon.get(abbr_norm)
            is_merged = canon_id is not None

            if not is_merged:
                canon_id = f"t{tab_num}_e{idx}"

            ctx_item = {
                "tab_num": tab_num,
                "module": mod_label,
                "term_vi_local": entry.get("term_vi", ""),
                "term_en_local": entry.get("term_en", ""),
                "category": entry.get("category", ""),
                "role": entry.get(role_key, entry.get("definition", "")),
                "formula_unit": entry.get("formula_unit", ""),
                "example": entry.get("example", ""),
                "related_topics": entry.get("related_topics", ""),
            }

            if canon_id not in canonical_buckets:
                ordered_keys.append(canon_id)
                if is_merged:
                    spec = _CANONICAL_CROSS_MODULE_SPECS[canon_id]
                    canonical_buckets[canon_id] = {
                        "canon_id": canon_id,
                        "term_vi": spec["term_vi"],
                        "term_en": spec["term_en"],
                        "abbr": spec["abbr"],
                        "core_definition": spec["core_definition"],
                        "formula_unit": spec["formula_unit"],
                        "is_cross_module": True,
                        "tab_nums": [tab_num],
                        "modules": [mod_label],
                        "module_contexts": [ctx_item],
                    }
                else:
                    canonical_buckets[canon_id] = {
                        "canon_id": canon_id,
                        "term_vi": entry.get("term_vi", ""),
                        "term_en": entry.get("term_en", ""),
                        "abbr": entry.get("abbr", ""),
                        "core_definition": entry.get("definition", ""),
                        "formula_unit": entry.get("formula_unit", ""),
                        "is_cross_module": False,
                        "tab_nums": [tab_num],
                        "modules": [mod_label],
                        "module_contexts": [ctx_item],
                    }
            else:
                bucket = canonical_buckets[canon_id]
                if tab_num not in bucket["tab_nums"]:
                    bucket["tab_nums"].append(tab_num)
                    bucket["modules"].append(mod_label)
                bucket["module_contexts"].append(ctx_item)

    result: List[Dict[str, Any]] = []
    for k in ordered_keys:
        item = canonical_buckets[k]
        item["is_cross_module"] = len(item["tab_nums"]) >= 2
        blob_parts = [
            item["term_vi"],
            item["term_en"],
            item["abbr"],
            item["core_definition"],
            item["formula_unit"],
            " ".join(item["modules"]),
        ]
        for ctx in item["module_contexts"]:
            blob_parts.append(
                f"{ctx['term_vi_local']} {ctx['term_en_local']} {ctx['role']} {ctx['category']} {ctx['example']} {ctx['related_topics']}"
            )
        item["_search_norm"] = _strip_accents(" ".join(blob_parts))
        result.append(item)
    return result


def render_unified_glossary_browser() -> None:
    """Giao diện tra cứu Từ điển Thuật ngữ Hợp nhất Toàn Ứng dụng (Phân hệ 1–7)."""
    entries = get_unified_ivivc_glossary()
    cross_count = sum(1 for e in entries if e["is_cross_module"])
    raw_count = sum(len(e["module_contexts"]) for e in entries)

    st.caption(
        f"📚 Hợp nhất **{len(entries)} khái niệm cốt lõi duy nhất** (từ {raw_count} mục ngữ cảnh thuộc **Phân hệ 1–7**), "
        f"trong đó có **{cross_count} thuật ngữ liên phân hệ** dùng chung một định nghĩa chuẩn."
    )

    c1, c2 = st.columns([1.3, 1.0])
    with c1:
        kw = st.text_input(
            "🔎 Tìm kiếm thuật ngữ liên phân hệ (Việt / Anh / Ký hiệu):",
            key="unified_glossary_search",
            placeholder="VD: UIR, Levy, Flip-Flop, %PE, Weibull, RSABE, Safe Space...",
        )
    with c2:
        scope_opts = [
            "Tất cả (Phân hệ 1–7)",
            "🔗 Thuật ngữ Liên phân hệ (Xuất hiện ở >= 2 Phân hệ)",
            "Phân hệ 1",
            "Phân hệ 2",
            "Phân hệ 3",
            "Phân hệ 4",
            "Phân hệ 5",
            "Phân hệ 6",
            "Phân hệ 7",
        ]
        cur_scope = st.session_state.get("unified_glossary_scope", scope_opts[0])
        sel_scope = st.selectbox(
            "Phạm vi lọc:",
            scope_opts,
            index=scope_opts.index(cur_scope) if cur_scope in scope_opts else 0,
            key="unified_glossary_scope",
        )

    terms = [_strip_accents(t) for t in kw.split() if t.strip()]
    filtered: List[Dict[str, Any]] = []
    for item in entries:
        if sel_scope.startswith("🔗") and not item["is_cross_module"]:
            continue
        if sel_scope.startswith("Phân hệ ") and sel_scope not in item["modules"]:
            continue
        if terms and not all(t in item["_search_norm"] for t in terms):
            continue
        filtered.append(item)

    st.caption(f"Hiển thị **{len(filtered)} / {len(entries)}** thuật ngữ phù hợp.")

    for entry in filtered:
        badge = f"🔗 Liên phân hệ ({', '.join(entry['modules'])})" if entry["is_cross_module"] else f"📌 {entry['modules'][0]}"
        term_vi_disp = format_help_markdown(entry["term_vi"])
        term_en_disp = format_help_markdown(entry["term_en"])
        abbr_disp = format_help_markdown(entry["abbr"])
        with st.expander(f"**{term_vi_disp}** (*{term_en_disp}*) — {abbr_disp} [{badge}]", expanded=False):
            st.markdown(f"- **Định nghĩa cốt lõi thống nhất:** {format_help_markdown(entry['core_definition'])}")
            st.markdown(f"- **Công thức / Đơn vị chuẩn:** {format_help_markdown(entry['formula_unit'])}")
            st.markdown("**🔍 Vai trò theo Ngữ cảnh Phân hệ & Điều hướng:**")
            for ctx in entry["module_contexts"]:
                nav_col, txt_col = st.columns([0.85, 2.5])
                with txt_col:
                    role_disp = format_help_markdown(ctx["role"])
                    ex_disp = format_help_markdown(ctx["example"])
                    rel_disp = format_help_markdown(ctx["related_topics"])
                    st.markdown(
                        f"**{ctx['module']}** (*{ctx['category']}*): {role_disp}  \n"
                        f"*Ví dụ:* {ex_disp} | *Liên quan:* {rel_disp}"
                    )
                with nav_col:
                    btn_key = f"ug_nav_{entry['canon_id']}_t{ctx['tab_num']}"
                    nav_fn = _NAVIGATORS.get(ctx["tab_num"])
                    if nav_fn is not None:
                        st.button(
                            f"📖 Tới {ctx['module']}",
                            key=btn_key,
                            on_click=nav_fn,
                            args=("4. Thuật ngữ (Searchable UI-Mapped Bilingual Technical Glossary)",),
                        )
