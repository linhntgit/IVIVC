"""
Ứng dụng Giảng dạy & Nghiên cứu Dược động học (PK), Tương đương Sinh học (BE)
và Tương quan In Vitro - In Vivo (IVIVC) theo Hướng dẫn FDA (1997).
Điểm khởi chạy chính (app.py).
"""

import sys
import importlib
from pathlib import Path
import streamlit as st

# Đảm bảo reload các module tabs và core nếu tiến trình Streamlit đang chạy giữ cache module cũ trong bộ nhớ
for _mod in ("core.state_manager", "core.convolution", "core.dissolution", "core.ivivc", "tabs.tab6_prediction_be"):
    if _mod in sys.modules:
        try:
            importlib.reload(sys.modules[_mod])
        except Exception:
            pass

st.set_page_config(
    page_title="Hệ thống Mô phỏng & Phân tích PK - IVIVC - VBE (Chuẩn FDA)",
    page_icon="🧬",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Streamlit's native widgets can discard bad keystrokes before they reach Python.
st.html(Path(__file__).with_name('components') / 'input_format_feedback.html', unsafe_allow_javascript=True)

from core.state_manager import (
    init_session_state,
    reset_all_to_demo,
    clear_all_data,
    export_project_json,
    import_project_json,
    export_project_zip_bytes,
    import_project_zip_bytes,
)
from core.unit_converter import DOSE_TO_MG, CONC_TO_MG_PER_L, TIME_TO_HOURS, get_unit_conversion_info
from core.consistency import render_consistency_status, stale_groups, fingerprint, input_signature
from components.help_pane import render_help_pane
from components.report_content import capture_report_views, current_report_views
from components.report_exporter import generate_excel_report_bytes, generate_pdf_report_bytes, generate_word_report_bytes
from tabs.tab1_iv_reference import render_tab1
from tabs.tab2_oral_deconv import render_tab2
from tabs.tab3_dissolution import render_tab3
from tabs.tab4_ivivc_levels import render_tab4
from tabs.tab5_validation import render_tab5, ensure_tab5_validated
from tabs.tab6_prediction_be import render_tab6
from tabs.tab7_virtual_be import render_tab7


# 1. Khởi tạo tập trung st.session_state ngay dòng đầu tiên
init_session_state()

TAB_NAMES = [
    "Phân hệ 1: PK Tĩnh mạch / Tham chiếu (UIR)",
    "Phân hệ 2: PK Đường uống & Giải chập",
    "Phân hệ 3: Mô hình hóa Động học Hòa tan In Vitro",
    "Phân hệ 4: Thiết lập IVIVC (Mức A, B, C, D)",
    "Phân hệ 5: Thẩm định Nội & Ngoại (%PE)",
    "Phân hệ 6: Dự đoán Nồng độ & Biên Hòa tan",
    "Phân hệ 7: Thử nghiệm Tương đương Sinh học Ảo (VBE)",
]

# Hệ thống CSS chuẩn hóa toàn diện kích thước phông chữ, chống tràn chữ, chống cắt chữ ở st.metric & tiêu đề
st.markdown(
    """
    <style>
      /* Đảm bảo khoảng đệm phía trên không bị thanh Header của Streamlit che khuất */
      .block-container {
          padding-top: 3.4rem !important;
          padding-bottom: 2.5rem !important;
          padding-left: 1.8rem !important;
          padding-right: 1.8rem !important;
          max-width: 100% !important;
      }

      /* Hệ thống phân cấp tiêu đề đồng bộ, gọn gàng, không quá khổ */
      h1 {
          font-size: 1.32rem !important;
          font-weight: 700 !important;
          line-height: 1.35 !important;
          color: #0f172a !important;
          margin-top: 0 !important;
          margin-bottom: 0.35rem !important;
      }
      h2 {
          font-size: 1.15rem !important;
          font-weight: 700 !important;
          line-height: 1.35 !important;
          color: #1e3a8a !important;
          margin-top: 0.25rem !important;
          margin-bottom: 0.35rem !important;
      }
      h3 {
          font-size: 1.02rem !important;
          font-weight: 600 !important;
          line-height: 1.35 !important;
          color: #1e293b !important;
          margin-top: 0.35rem !important;
          margin-bottom: 0.3rem !important;
      }
      h4 {
          font-size: 0.94rem !important;
          font-weight: 600 !important;
          line-height: 1.35 !important;
          color: #334155 !important;
          margin-top: 0.25rem !important;
          margin-bottom: 0.25rem !important;
      }

      /* Văn bản nội dung, chú thích và bảng Markdown */
      div[data-testid="stMarkdownContainer"] p,
      div[data-testid="stMarkdownContainer"] li {
          font-size: 0.88rem !important;
          line-height: 1.5 !important;
      }
      div[data-testid="stCaptionContainer"] p {
          font-size: 0.82rem !important;
          line-height: 1.4 !important;
          color: #475569 !important;
      }
      div[data-testid="stMarkdownContainer"] table {
          display: block !important;
          width: 100% !important;
          max-width: 100% !important;
          overflow-x: auto !important;
          -webkit-overflow-scrolling: touch !important;
          border-collapse: collapse !important;
          margin: 0.5rem 0 0.8rem 0 !important;
          border: 1px solid #e2e8f0 !important;
          border-radius: 6px !important;
          background-color: #ffffff !important;
          box-sizing: border-box !important;
          font-size: 0.80rem !important;
      }
      div[data-testid="stMarkdownContainer"] th {
          background-color: #f1f5f9 !important;
          color: #0f172a !important;
          font-weight: 600 !important;
          border: 1px solid #cbd5e1 !important;
          padding: 6px 9px !important;
          text-align: left !important;
          font-size: 0.80rem !important;
          white-space: nowrap !important;
      }
      div[data-testid="stMarkdownContainer"] td {
          border: 1px solid #e2e8f0 !important;
          padding: 6px 9px !important;
          vertical-align: top !important;
          line-height: 1.45 !important;
          font-size: 0.79rem !important;
          color: #334155 !important;
      }
      div[data-testid="stMarkdownContainer"] tr:nth-child(even) td {
          background-color: #f8fafc !important;
      }
      div[data-testid="stMarkdownContainer"] tr:hover td {
          background-color: #f1f5f9 !important;
      }

      /* Đảm bảo khung stExpander và container con không bị tràn lề hay viền cắt ngang bảng */
      div[data-testid="stExpander"] {
          overflow: hidden !important;
          border-radius: 8px !important;
      }
      div[data-testid="stExpander"] [data-testid="stMarkdownContainer"] {
          max-width: 100% !important;
          overflow-x: clip !important;
      }

      /* Đồng bộ kích thước công thức toán học KaTeX không bị phình to làm vỡ dòng */
      .katex {
          font-size: 0.95em !important;
      }
      .katex-display {
          font-size: 0.88rem !important;
          overflow-x: auto !important;
          overflow-y: hidden !important;
          padding: 4px 2px !important;
          margin: 0.35rem 0 !important;
      }
      /* Định dạng chỉ số dưới/trên HTML trong thẻ bảng và chú thích */
      sub, sup {
          font-size: 0.75em;
          line-height: 0;
          position: relative;
          vertical-align: baseline;
      }
      sup { top: -0.45em; }
      sub { bottom: -0.22em; }

      /* Sửa triệt để lỗi st.metric chữ quá to và bị cắt dấu '...' trên mọi thẻ con (label, div, p) */
      [data-testid="stMetric"] {
          background-color: #f8fafc;
          border: 1px solid #e2e8f0;
          padding: 8px 10px !important;
          border-radius: 8px;
      }
      [data-testid="stMetricLabel"],
      [data-testid="stMetricLabel"] *:not(.katex):not(.katex *) {
          font-size: 0.78rem !important;
          font-weight: 600 !important;
          color: #475569 !important;
          white-space: normal !important;
          overflow: visible !important;
          text-overflow: unset !important;
          overflow-wrap: anywhere !important;
          line-height: 1.25 !important;
      }
      [data-testid="stMetricValue"],
      [data-testid="stMetricValue"] *:not(.katex):not(.katex *) {
          font-size: 0.96rem !important;
          font-weight: 700 !important;
          color: #0f172a !important;
          white-space: normal !important;
          overflow: visible !important;
          text-overflow: unset !important;
          overflow-wrap: anywhere !important;
          line-height: 1.3 !important;
      }
      [data-testid="stMetricDelta"],
      [data-testid="stMetricDelta"] *:not(.katex):not(.katex *) {
          font-size: 0.75rem !important;
          white-space: normal !important;
          overflow: visible !important;
          text-overflow: unset !important;
          overflow-wrap: anywhere !important;
          line-height: 1.25 !important;
      }
      [data-testid="stMetric"] .katex {
          white-space: nowrap !important;
          font-size: 0.95em !important;
      }
      [data-testid="stMetric"] .katex * {
          overflow: visible !important;
          overflow-wrap: normal !important;
      }
      span[data-baseweb="tag"] {
          max-width: 100% !important;
      }
      span[data-baseweb="tag"] span {
          max-width: 100% !important;
          overflow: visible !important;
          text-overflow: unset !important;
      }

      /* Nhãn của các ô nhập liệu, nút bấm và thanh chọn phân hệ */
      [data-testid="stWidgetLabel"],
      [data-testid="stWidgetLabel"] p {
          font-size: 0.83rem !important;
          font-weight: 600 !important;
          color: #334155 !important;
          line-height: 1.3 !important;
          white-space: normal !important;
      }
      div.stButton > button,
      div.stDownloadButton > button {
          font-size: 0.83rem !important;
          font-weight: 600 !important;
          padding: 0.35rem 0.7rem !important;
          min-height: 2.25rem !important;
          line-height: 1.25 !important;
      }
      div[data-testid="stExpander"] summary p {
          font-size: 0.88rem !important;
          font-weight: 600 !important;
      }
      hr {
          margin: 0.85rem 0 !important;
      }
    </style>
    """,
    unsafe_allow_html=True,
)


def _on_top_help_change() -> None:
    val = bool(st.session_state.get("ui_top_help_toggle", True))
    st.session_state["show_help_pane"] = val
    if not val:
        st.session_state["help_view_mode"] = "side"


# --- SIDEBAR: ĐIỀU KHIỂN CHUNG, ĐƠN VỊ, LƯU/MỞ DỰ ÁN JSON & XUẤT BÁO CÁO ---
with st.sidebar:
    st.markdown("## 🧬 Hệ thống PK - IVIVC - VBE")
    st.caption("Phần mềm Giảng dạy Đại học & Sau đại học")
    st.divider()
    with st.expander("🏫 Cơ sở Đào tạo & Giảng viên hướng dẫn", expanded=True):
        inst_name = st.text_input(
            "Tên trường:",
            value=st.session_state.get("institution_name", "Trường Đại học Dược Hà Nội"),
            key="ui_institution_name",
            help="Tên trường đại học, học viện hoặc viện nghiên cứu thực hiện đề tài/bài thực hành.",
        )
        dept_name = st.text_input(
            "Khoa / Bộ môn:",
            value=st.session_state.get("department_name", "Bào chế và Công nghệ Dược phẩm"),
            key="ui_department_name",
            help="Khoa, Bộ môn hoặc Phòng thí nghiệm phụ trách.",
        )
        instr_name = st.text_input(
            "Giảng viên hướng dẫn:",
            value=st.session_state.get("instructor_name", "Nguyễn Trần Linh"),
            key="ui_instructor_name",
            help="Họ và tên giảng viên hướng dẫn hoặc nghiên cứu viên chính.",
        )
        st.session_state["institution_name"] = inst_name
        st.session_state["department_name"] = dept_name
        st.session_state["instructor_name"] = instr_name

    with st.expander("👤 Thông tin Sinh viên / Học viên", expanded=False):
        s_name = st.text_input("Họ và tên:", value=st.session_state.get("student_name", ""), key="ui_student_name", help="Họ và tên sinh viên, học viên cao học hoặc nghiên cứu sinh.")
        s_id = st.text_input("Mã học viên / MSSV:", value=st.session_state.get("student_id", ""), key="ui_student_id", help="Mã số sinh viên (MSSV) hoặc mã học viên.")
        s_class = st.text_input("Lớp:", value=st.session_state.get("student_class", ""), key="ui_student_class", help="Lớp sinh hoạt hoặc lớp chuyên ngành.")
        s_course = st.text_input("Khoá:", value=st.session_state.get("student_course", ""), key="ui_student_course", help="Khóa đào tạo (ví dụ: K74, K75...).")
        p_title = st.text_input("Tên bài thực hành:", value=st.session_state.get("project_title", ""), key="ui_proj_title", help="Tên đề tài hoặc tên bài thực hành dược động học / IVIVC.")
        st.session_state["student_name"] = s_name
        st.session_state["student_id"] = s_id
        st.session_state["student_class"] = s_class
        st.session_state["student_course"] = s_course
        st.session_state["project_title"] = p_title

    with st.expander("📐 Đơn vị nhập liệu tham chiếu (Phân hệ 1)", expanded=False):
        d_opts = list(DOSE_TO_MG.keys())
        c_opts = list(CONC_TO_MG_PER_L.keys())
        t_opts = list(TIME_TO_HOURS.keys())

        cur_du = st.session_state.get("dose_unit", "mg")
        cur_cu = st.session_state.get("conc_unit", "mg/L")
        cur_tu = st.session_state.get("time_unit", "h")

        units_disabled = any(st.session_state[k] for k in st.session_state if k.startswith("_editor_invalid_"))
        sel_du = st.selectbox("Đơn vị Liều dùng:", options=d_opts, index=d_opts.index(cur_du) if cur_du in d_opts else 0, key="ui_du", disabled=units_disabled, help="Đơn vị đo liều dùng tiêm tĩnh mạch ở Phân hệ 1 (mg, g, µg).")
        sel_cu = st.selectbox("Đơn vị Nồng độ:", options=c_opts, index=c_opts.index(cur_cu) if cur_cu in c_opts else 0, key="ui_cu", disabled=units_disabled, help="Đơn vị đo nồng độ thuốc trong huyết tương ở Phân hệ 1 (mg/L, µg/mL, ng/mL...).")
        sel_tu = st.selectbox("Đơn vị Thời gian:", options=t_opts, index=t_opts.index(cur_tu) if cur_tu in t_opts else 0, key="ui_tu", disabled=units_disabled, help="Đơn vị thời gian lấy mẫu máu ở Phân hệ 1 (h, min, day).")

        st.session_state["dose_unit"] = sel_du
        st.session_state["conc_unit"] = sel_cu
        st.session_state["time_unit"] = sel_tu

        u_info = get_unit_conversion_info(sel_du, sel_cu, sel_tu)
        expl_vi = u_info["explanation_vi"].replace(
            "Vd (Dose/C)", r"$V_d$ ($\text{Dose}/C$)"
        )
        st.caption(expl_vi)
        st.caption("Các lựa chọn này áp dụng cho số liệu nhập ở Phân hệ 1. Các bảng ở Phân hệ 2–7 dùng đơn vị ghi trên từng cột: mg, mg/L và h; VBE có lựa chọn thời gian riêng.")

    st.divider()
    st.markdown("### 💾 Lưu / Mở phiên làm việc (.json / .vbeproject.zip)")
    project_export_slot = st.container()

    uploaded_proj = st.file_uploader(
        "📂 Mở tệp dự án đã lưu (.json / .zip):",
        type=["json", "zip"],
        key="ui_load_project_json",
        help="Tải lên tệp dự án định dạng .vbeproject.zip hoặc .json đã lưu từ phiên làm việc trước để khôi phục toàn bộ trạng thái.",
    )
    if uploaded_proj is not None:
        if st.button("📥 Khôi phục dự án đã lưu", key="btn_restore_json", width="stretch", help="Đọc dữ liệu từ tệp tải lên và nạp lại vào phiên làm việc."):
            try:
                raw_bytes = uploaded_proj.getvalue()
                import_project_zip_bytes(raw_bytes)
                st.success("Đã khôi phục toàn bộ dữ liệu, mô hình đã khóa và kết quả tính toán.")
                st.rerun()
            except Exception as e:
                st.error(f"Tệp dự án không hợp lệ: {e}")

    st.divider()
    st.markdown("### 📑 Xuất báo cáo nghiên cứu (Phân hệ 1 → 7)")
    report_export_slot = st.container()

    st.divider()
    if st.button("🗑️ Xoá tất cả dữ liệu", key="btn_clear_all_data", width="stretch", help="Xóa rỗng toàn bộ dữ liệu bảng và kết quả tính toán để bắt đầu nhập liệu dự án mới"):
        clear_all_data()
        st.rerun()

    if st.button("🔄 Khôi phục dữ liệu mẫu chuẩn (Phân hệ 1 → 7)", key="btn_reset_all_demo", width="stretch", help="Khôi phục toàn bộ dữ liệu mẫu chuẩn và đặt lại các phân hệ từ 1 đến 7 về trạng thái ban đầu."):
        reset_all_to_demo()
        for stage_k in [
            "iv_fit_stage",
            "locked_uir_model",
            "oral_nca_stage",
            "deconv_stage",
            "calibration_dissolution_stage",
            "ivivc_stage",
            "locked_ivivc_model",
            "validation_internal_stage",
            "validation_external_stage",
            "tab6_single_dose_stage",
            "tab6_multi_dose_stage",
            "tab6_safe_space_stage",
            "vbe_stage",
            "vbe_sensitivity_df",
        ]:
            st.session_state[stage_k] = None
        st.session_state["locked_diss_models"] = {}
        st.rerun()


# --- THANH TIÊU ĐỀ TRÊN CÙNG & NÚT GẠT TRỢ GIÚP ---
top_c1, top_c2 = st.columns([0.82, 0.18], vertical_alignment="center")
with top_c1:
    st.markdown("# 🎓 Hệ thống mô phỏng & thực hành Dược động học (PK) – Tương quan in vitro - in vivo (IVIVC) – Tương đương sinh học ảo (VBE)")
with top_c2:
    help_on = bool(st.session_state.get("show_help_pane", True))
    st.toggle(
        "📘 Trợ giúp",
        value=help_on,
        key="ui_top_help_toggle",
        on_change=_on_top_help_change,
        help="Bật/Tắt thanh tra cứu tài liệu và hướng dẫn lý thuyết ở khung bên phải màn hình.",
    )

if "persist_active_tab_radio" not in st.session_state or st.session_state["persist_active_tab_radio"] not in TAB_NAMES:
    cur_active = st.session_state.get("active_tab", TAB_NAMES[0])
    if isinstance(cur_active, str) and cur_active.startswith("Tab "):
        for tname in TAB_NAMES:
            if cur_active.split(":")[0].replace("Tab ", "Phân hệ ") in tname:
                cur_active = tname
                break
    st.session_state["persist_active_tab_radio"] = cur_active if cur_active in TAB_NAMES else TAB_NAMES[0]

consistency_slot = st.container()

selected_tab = st.radio(
    "Chọn Phân hệ Chức năng (Phân hệ 1 → Phân hệ 7):",
    options=TAB_NAMES,
    horizontal=True,
    key="persist_active_tab_radio",
    help="Chuyển đổi giữa 7 phân hệ chức năng từ Tiêm tĩnh mạch, Đường uống, Hòa tan, IVIVC, Thẩm định, Dự đoán đến Tương đương sinh học ảo.",
)
st.session_state["active_tab"] = selected_tab


def _render_active_tab_content(tab_label: str) -> None:
    renderers = (render_tab1, render_tab2, render_tab3, render_tab4, render_tab5, render_tab6, render_tab7)
    index = TAB_NAMES.index(tab_label)
    with capture_report_views(index + 1):
        renderers[index]()


# --- BỐ CỤC MÀN HÌNH (MAIN WORKSPACE 68% + RIGHT PANE 32%) ---
show_help = bool(st.session_state.get("show_help_pane", True))

if not show_help:
    _render_active_tab_content(selected_tab)
else:
    main_col, help_col = st.columns([0.68, 0.32], gap="medium")
    with main_col:
        _render_active_tab_content(selected_tab)
    with help_col:
        render_help_pane(mode="side")


# Fill these containers after input widgets have committed their values.
with consistency_slot:
    unsynced = render_consistency_status()


def _render_export_controls(slot, formats, namespace, default_format=None):
    from core.state_manager import EXPORTABLE_KEYS
    with slot:
        options = list(formats)
        current_val = st.session_state.get(f"export_format_{namespace}", default_format or options[0])
        default_idx = options.index(current_val) if current_val in options else 0
        selected = st.selectbox(
            "Định dạng xuất:",
            options,
            index=default_idx,
            key=f"export_format_{namespace}",
            help="Lựa chọn định dạng tệp xuất dữ liệu dự án hoặc báo cáo tổng hợp.",
        )
        pending = any(st.session_state[k] for k in st.session_state if k.startswith('_editor_invalid_'))
        blocked = pending or (namespace == 'report' and unsynced)
        if blocked:
            st.caption('Hãy sửa ô chưa hợp lệ và cập nhật kết quả theo dữ liệu hiện tại trước khi xuất báo cáo.')
        signature = fingerprint({
            'inputs': {k: st.session_state.get(k) for k in EXPORTABLE_KEYS},
            'versions': st.session_state.get('_calculation_versions', {}),
            'models': {g: input_signature(g) for g in ('oral', 'ivivc', 'single', 'spec')},
            'report_views': {k: view['revision'] for k, view in current_report_views().items()},
            'format': selected,
        })
        generator, filename, mime = formats[selected]
        if st.button('📦 Chuẩn bị tệp để tải', key=f'prepare_export_{namespace}', disabled=blocked, width='stretch', help="Biên dịch toàn bộ số liệu và đồ họa của các phân hệ đã tính thành tệp hoàn chỉnh."):
            with st.spinner('Đang tạo tệp theo dữ liệu hiện tại...'):
                try:
                    payload = generator()
                    if isinstance(payload, str):
                        payload = payload.encode('utf-8')
                    st.session_state[f'_export_{namespace}'] = (signature, payload)
                except Exception as exc:
                    st.error(f'Không thể tạo tệp. {exc}')
        prepared = st.session_state.get(f'_export_{namespace}')
        if prepared and prepared[0] == signature and not blocked:
            st.download_button('⬇️ Tải tệp đã chuẩn bị', data=prepared[1], file_name=filename,
                               mime=mime, key=f'download_export_{namespace}', on_click='ignore', width='stretch')
        elif prepared:
            st.caption('Dữ liệu đã thay đổi. Nhấn Chuẩn bị tệp để tạo bản cập nhật.')
        if namespace == 'report':
            st.caption('Word và PDF dùng bảng, hình theo lần hiển thị gần nhất của mỗi phân hệ. Mở phân hệ để cập nhật nội dung và bộ lọc trước khi xuất.')


_render_export_controls(project_export_slot, {
    'Gói dự án ZIP': (export_project_zip_bytes, 'du_an_vbe_project.vbeproject.zip', 'application/zip'),
    'Dự án JSON': (export_project_json, 'du_an_pk_be_ivivc.json', 'application/json'),
}, 'project', default_format='Gói dự án ZIP')
_render_export_controls(report_export_slot, {
    'MS Word (.docx)': (generate_word_report_bytes, 'Bao_Cao_Khoa_Hoc_PK_BE_IVIVC.docx', 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'),
    'PDF (.pdf)': (generate_pdf_report_bytes, 'Bao_Cao_Khoa_Hoc_PK_BE_IVIVC.pdf', 'application/pdf'),
    'Excel (.xlsx)': (generate_excel_report_bytes, 'Ket_Qua_Nghien_Cuu_PK_BE_IVIVC.xlsx', 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'),
}, 'report')
