"""
Ứng dụng Giảng dạy & Nghiên cứu Dược động học (PK), Tương đương Sinh học (BE)
và Tương quan In Vitro - In Vivo (IVIVC) theo Hướng dẫn FDA (1997).
Điểm khởi chạy chính (app.py).
"""

import streamlit as st

st.set_page_config(
    page_title="Hệ thống Mô phỏng & Phân tích PK - BE - IVIVC (Chuẩn FDA)",
    page_icon="🧬",
    layout="wide",
    initial_sidebar_state="expanded",
)

import importlib
import data.sample_datasets as _ds_mod
import core.state_manager as _sm_mod
import components.help_pane as _hp_mod
import components.report_exporter as _re_mod
import tabs.tab6_prediction_be as _t6_mod
import tabs.tab7_virtual_be as _t7_mod

importlib.reload(_ds_mod)
importlib.reload(_sm_mod)
importlib.reload(_hp_mod)
importlib.reload(_re_mod)
importlib.reload(_t6_mod)
importlib.reload(_t7_mod)

from core.state_manager import (
    init_session_state,
    reset_all_to_demo,
    export_project_json,
    import_project_json,
    export_project_zip_bytes,
    import_project_zip_bytes,
)
from core.unit_converter import DOSE_TO_MG, CONC_TO_MG_PER_L, TIME_TO_HOURS, get_unit_conversion_info
from components.help_pane import render_help_pane
from components.report_exporter import generate_html_report, generate_excel_report_bytes, generate_word_report_bytes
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
    "Tab 1: PK Tĩnh mạch / Tham chiếu (UIR)",
    "Tab 2: PK Đường uống & Giải chập",
    "Tab 3: Hòa tan In Vitro & Hệ số f2",
    "Tab 4: Thiết lập IVIVC (Mức A, B, C, D)",
    "Tab 5: Thẩm định Nội & Ngoại (%PE)",
    "Tab 6: Dự đoán Nồng độ & Biên Hòa tan",
    "Tab 7: Thử nghiệm Tương đương Sinh học Ảo (VBE)",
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

      /* Sửa triệt để lỗi st.metric chữ quá to và bị cắt dấu '...' trên mọi thẻ con (label, div, p) */
      [data-testid="stMetric"] {
          background-color: #f8fafc;
          border: 1px solid #e2e8f0;
          padding: 8px 10px !important;
          border-radius: 8px;
      }
      [data-testid="stMetricLabel"],
      [data-testid="stMetricLabel"] * {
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
      [data-testid="stMetricValue"] * {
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
      [data-testid="stMetricDelta"] * {
          font-size: 0.75rem !important;
          white-space: normal !important;
          overflow: visible !important;
          text-overflow: unset !important;
          overflow-wrap: anywhere !important;
          line-height: 1.25 !important;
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


# --- SIDEBAR: ĐIỀU KHIỂN CHUNG, ĐƠN VỊ, LƯU/MỞ DỰ ÁN JSON & XUẤT BÁO CÁO ---
with st.sidebar:
    st.markdown("## 🧬 Hệ thống PK - BE - IVIVC")
    st.caption("Phần mềm Giảng dạy Đại học & Sau đại học")
    st.divider()
    with st.expander("🏫 Cơ sở Đào tạo & Giảng viên hướng dẫn", expanded=True):
        inst_name = st.text_input(
            "Tên trường:",
            value=st.session_state.get("institution_name", "Trường Đại học Dược Hà Nội"),
            key="ui_institution_name",
        )
        dept_name = st.text_input(
            "Khoa / Bộ môn:",
            value=st.session_state.get("department_name", "Bào chế và Công nghệ Dược phẩm"),
            key="ui_department_name",
        )
        instr_name = st.text_input(
            "Giảng viên hướng dẫn:",
            value=st.session_state.get("instructor_name", "Nguyễn Trần Linh"),
            key="ui_instructor_name",
        )
        st.session_state["institution_name"] = inst_name
        st.session_state["department_name"] = dept_name
        st.session_state["instructor_name"] = instr_name

    with st.expander("👤 Thông tin Sinh viên / Học viên", expanded=False):
        s_name = st.text_input("Họ và tên:", value=st.session_state.get("student_name", ""), key="ui_student_name")
        s_id = st.text_input("Mã học viên / MSSV:", value=st.session_state.get("student_id", ""), key="ui_student_id")
        p_title = st.text_input("Tên bài thực hành:", value=st.session_state.get("project_title", ""), key="ui_proj_title")
        st.session_state["student_name"] = s_name
        st.session_state["student_id"] = s_id
        st.session_state["project_title"] = p_title

    with st.expander("📐 Bộ Kiểm tra & Đồng nhất Đơn vị", expanded=False):
        d_opts = list(DOSE_TO_MG.keys())
        c_opts = list(CONC_TO_MG_PER_L.keys())
        t_opts = list(TIME_TO_HOURS.keys())

        cur_du = st.session_state.get("dose_unit", "mg")
        cur_cu = st.session_state.get("conc_unit", "mg/L")
        cur_tu = st.session_state.get("time_unit", "h")

        sel_du = st.selectbox("Đơn vị Liều dùng:", options=d_opts, index=d_opts.index(cur_du) if cur_du in d_opts else 0, key="ui_du")
        sel_cu = st.selectbox("Đơn vị Nồng độ:", options=c_opts, index=c_opts.index(cur_cu) if cur_cu in c_opts else 0, key="ui_cu")
        sel_tu = st.selectbox("Đơn vị Thời gian:", options=t_opts, index=t_opts.index(cur_tu) if cur_tu in t_opts else 0, key="ui_tu")

        st.session_state["dose_unit"] = sel_du
        st.session_state["conc_unit"] = sel_cu
        st.session_state["time_unit"] = sel_tu

        u_info = get_unit_conversion_info(sel_du, sel_cu, sel_tu)
        st.caption(u_info["explanation_vi"])

    st.divider()
    st.markdown("### 💾 Lưu / Mở phiên làm việc (.json / .vbeproject.zip)")
    json_payload = export_project_json()
    zip_payload = export_project_zip_bytes()
    st.download_button(
        label="⬇️ Lưu dự án (.json)",
        data=json_payload.encode("utf-8"),
        file_name="du_an_pk_be_ivivc.json",
        mime="application/json",
        use_container_width=True,
    )
    st.download_button(
        label="📦 Lưu gói dự án VBE (.vbeproject.zip)",
        data=zip_payload,
        file_name="du_an_vbe_project.vbeproject.zip",
        mime="application/zip",
        use_container_width=True,
    )

    uploaded_proj = st.file_uploader(
        "📂 Mở tệp dự án đã lưu (.json / .zip):",
        type=["json", "zip"],
        key="ui_load_project_json",
    )
    if uploaded_proj is not None:
        if st.button("📥 Khôi phục dự án đã lưu", key="btn_restore_json", use_container_width=True):
            try:
                raw_bytes = uploaded_proj.read()
                import_project_zip_bytes(raw_bytes)
                st.success("Đã khôi phục toàn bộ dữ liệu, mô hình đã khóa và kết quả tính toán.")
                st.rerun()
            except Exception as e:
                st.error(f"Tệp dự án không hợp lệ: {e}")

    st.divider()
    st.markdown("### 📑 Xuất báo cáo nghiên cứu (Tab 1 → 7)")
    ensure_tab5_validated()
    word_bytes = generate_word_report_bytes()
    excel_bytes = generate_excel_report_bytes()

    st.download_button(
        label="📄 Xuất Báo cáo Khoa học MS Word (.docx)",
        data=word_bytes,
        file_name="Bao_Cao_Khoa_Hoc_PK_BE_IVIVC.docx",
        mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        use_container_width=True,
    )
    st.download_button(
        label="📊 Xuất Sổ tay Dữ liệu Excel (.xlsx)",
        data=excel_bytes,
        file_name="Ket_Qua_Nghien_Cuu_PK_BE_IVIVC.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        use_container_width=True,
    )

    st.divider()
    if st.button("🔄 Khôi phục dữ liệu mẫu chuẩn (Tab 1 → 7)", key="btn_reset_all_demo", use_container_width=True):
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
top_c1, top_c2 = st.columns([0.76, 0.24], vertical_alignment="center")
with top_c1:
    st.markdown("# 🎓 Phần mềm Mô phỏng & Thực hành Dược động học (PK) – Tương đương Sinh học (BE) – IVIVC")
with top_c2:
    st.toggle(
        "📘 Trợ giúp",
        value=bool(st.session_state.get("show_help_pane", True)),
        key="ui_top_help_toggle",
        on_change=_on_top_help_change,
    )

if "persist_active_tab_radio" not in st.session_state or st.session_state["persist_active_tab_radio"] not in TAB_NAMES:
    cur_active = st.session_state.get("active_tab", TAB_NAMES[0])
    st.session_state["persist_active_tab_radio"] = cur_active if cur_active in TAB_NAMES else TAB_NAMES[0]

selected_tab = st.radio(
    "Chọn Phân hệ Chức năng (Tab 1 → Tab 7):",
    options=TAB_NAMES,
    horizontal=True,
    key="persist_active_tab_radio",
)
st.session_state["active_tab"] = selected_tab


def _render_active_tab_content(tab_label: str) -> None:
    if tab_label == TAB_NAMES[0]:
        render_tab1()
    elif tab_label == TAB_NAMES[1]:
        render_tab2()
    elif tab_label == TAB_NAMES[2]:
        render_tab3()
    elif tab_label == TAB_NAMES[3]:
        render_tab4()
    elif tab_label == TAB_NAMES[4]:
        render_tab5()
    elif tab_label == TAB_NAMES[5]:
        render_tab6()
    else:
        render_tab7()


# --- BỐ CỤC MÀN HÌNH 2 CỘT (MAIN COL 68% + CONTEXT-AWARE RIGHT SIDE PANE 32%) ---
if st.session_state.get("show_help_pane", True):
    main_col, help_col = st.columns([0.68, 0.32], gap="medium")
    with main_col:
        _render_active_tab_content(selected_tab)
    with help_col:
        render_help_pane()
else:
    _render_active_tab_content(selected_tab)
