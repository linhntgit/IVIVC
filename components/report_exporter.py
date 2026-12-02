"""
Module Xuất Báo cáo Thực hành & Báo cáo Nghiên cứu Khoa học Tổng hợp:
Xuất toàn bộ dữ liệu đầu vào, phương trình mô hình đã chọn, bảng tính trung gian,
đồ thị và kết quả thẩm định %PE theo tiêu chuẩn FDA/EMA từ Tab 1 đến Tab 7 ra:
1. File Báo cáo Khoa học Microsoft Word (.docx) chuẩn cấu trúc Heading, bảng biểu, đồ thị nhúng chống vỡ
2. Báo cáo PDF với mục lục điều hướng theo phân hệ
3. File Bảng tính Excel Đa Sheet (.xlsx) và báo cáo HTML.
"""

import io
from html import escape
from datetime import datetime
from typing import Dict, Any
import pandas as pd
import streamlit as st

def generate_word_report_bytes() -> bytes:
    """Tạo tệp Word (.docx) báo cáo khoa học tổng hợp, hỗ trợ lazy import để tránh crash khi thiếu thư viện."""
    from components.word_report_generator import generate_word_report_bytes as generate

    return generate()


def generate_pdf_report_bytes() -> bytes:
    from components.pdf_report_generator import generate_pdf_report_bytes as generate

    return generate()


def generate_html_report() -> str:
    """Tạo chuỗi HTML báo cáo thực hành tổng hợp từ Tab 1 đến Tab 6."""
    inst_name = escape(str(st.session_state.get("institution_name", "Trường Đại học Dược Hà Nội")))
    dept_name = escape(str(st.session_state.get("department_name", "Bào chế và Công nghệ dược phẩm")))
    instr_name = escape(str(st.session_state.get("instructor_name", "Nguyễn Trần Linh")))
    student_name = escape(str(st.session_state.get("student_name", "Học viên Dược")))
    student_id = escape(str(st.session_state.get("student_id", "HV-2026")))
    student_class = escape(str(st.session_state.get("student_class", "")))
    student_course = escape(str(st.session_state.get("student_course", "")))
    project_title = escape(str(st.session_state.get("project_title", "Báo cáo Thực hành PK - BE - IVIVC")))
    now_str = datetime.now().strftime("%d/%m/%Y %H:%M")

    sections_html = []

    # 1. Phân hệ 1
    iv_stage = st.session_state.get("iv_fit_stage")
    locked_uir = st.session_state.get("locked_uir_model")
    if iv_stage is not None:
        df_sum1 = iv_stage["summary_df"].to_html(index=False, classes="report-table", float_format=lambda x: f"{x:.4f}")
        uir_info = ""
        if locked_uir is not None:
            pk = locked_uir["pk_params"]
            uir_info = (
                f"<p><strong>Mô hình Tham chiếu UIR đã khóa:</strong> {escape(str(locked_uir['model_name']))} ({escape(str(locked_uir['route']))}) | "
                f"Liều D = {locked_uir['dose']} mg | Vc = {pk['Vc']:.2f} L | CL = {pk['CL']:.2f} L/h | "
                f"k10 = {pk['k10']:.4f} h⁻¹ | k12 = {pk['k12']:.4f} h⁻¹ | k21 = {pk['k21']:.4f} h⁻¹</p>"
            )
        sections_html.append(
            f"""
            <div class="section">
                <h2>1. Phân hệ 1: Mô hình hóa Dược động học Tĩnh mạch / Tham chiếu (UIR)</h2>
                {uir_info}
                {df_sum1}
            </div>
            """
        )

    # 2. Phân hệ 2
    nca_stage = st.session_state.get("oral_nca_stage")
    if nca_stage is not None and "summary_df" in nca_stage:
        df_nca_html = nca_stage["summary_df"].to_html(index=False, classes="report-table", float_format=lambda x: f"{x:.4f}")
        sections_html.append(
            f"""
            <div class="section">
                <h2>2. Phân hệ 2: Dược động học Đường uống (NCA) &amp; Giải chập (Deconvolution)</h2>
                <p><strong>Phương pháp giải chập chọn cho IVIVC:</strong> {escape(str(st.session_state.get('selected_deconv_method', 'Loo-Riegelman')))}</p>
                {df_nca_html}
            </div>
            """
        )

    # 3. Phân hệ 3
    diss_stage = st.session_state.get("calibration_dissolution_stage")
    if diss_stage is not None:
        pair_df = diss_stage.get("pair_df")
        pair_html = (
            pair_df.to_html(index=False, classes="report-table")
            if isinstance(pair_df, pd.DataFrame) and not pair_df.empty
            else "<p><em>Chỉ có 1 công thức hòa tan — không tính ma trận tương đồng f₁/f₂.</em></p>"
        )
        locked_diss = st.session_state.get("locked_diss_models", {})
        diss_list_html = "<ul>" + "".join(
            [f"<li><strong>{k}:</strong> {v.get('model_name')} — <code>{v.get('equation_str')}</code></li>" for k, v in locked_diss.items()]
        ) + "</ul>"
        sections_html.append(
            f"""
            <div class="section">
                <h2>3. Phân hệ 3: Động học Hòa tan In Vitro &amp; Đánh giá Tương đồng f2</h2>
                {pair_html}
                <h3>Mô hình động học hòa tan đại diện đã chọn:</h3>
                {diss_list_html}
            </div>
            """
        )

    # 4. Phân hệ 4
    ivivc_stage = st.session_state.get("ivivc_stage")
    if ivivc_stage is not None and "level_a" in ivivc_stage:
        la = ivivc_stage["level_a"]
        reg_a = la["level_a_reg"]
        levy_reg = la["levy_reg"]
        la_models_html = la["level_a_models_df"].to_html(index=False, classes="report-table") if "level_a_models_df" in la else ""
        mode_html = (
            f"Theo % Liều %F(t) + T_cutoff = {la.get('tcutoff_h', 12.0):.2f} h"
            if la.get("ivivc_response_mode") == "dose_fraction_tcutoff" and la.get("use_tcutoff", False)
            else (
                "Theo % Liều %F(t)"
                if la.get("ivivc_response_mode") == "dose_fraction_tcutoff"
                else f"Chuẩn hóa %F_abs(t) + F_tb = {la['mean_F_bioavail']:.4f}"
            )
        )
        single_note_html = (
            "<p><strong>Lưu ý chế độ 1 công thức (Thăm dò):</strong> Mô hình Level A được thiết lập từ 1 công thức đơn lẻ; "
            "Mức B, C, D không khả dụng và cần thẩm định ngoại độc lập trước khi áp dụng pháp quy.</p>"
            if la.get("is_single_formulation", False)
            else ""
        )
        sections_html.append(
            f"""
            <div class="section">
                <h2>4. Phân hệ 4: Thiết lập Tương quan In Vitro - In Vivo (IVIVC Mức A, B, C, D)</h2>
                {single_note_html}
                <p><strong>Phương trình Levy Plot ({la.get('selected_levy_model', 'Tuyến tính')}):</strong> {levy_reg.get('formula_text', '')} (R² = {levy_reg['R2']:.4f})</p>
                <p><strong>Phương trình Tương quan Level A đang khóa ({la.get('selected_level_a_model', 'Tuyến tính')}):</strong> {reg_a.get('formula_text', '')}
                (R² = {reg_a['R2']:.4f}, R²_adj = {reg_a['R2_adj']:.4f}, AIC = {reg_a.get('AIC', float('nan')):.2f}, p-value = {reg_a['p_value']:.2e})</p>
                <p><strong>Chế độ Biến đáp ứng &amp; Sinh khả dụng:</strong> {mode_html} | <strong>F_tb tham chiếu:</strong> {la['mean_F_bioavail']:.4f}</p>
                <h3>Bảng So sánh các Dạng Phương trình Tương quan Level A (Tuyến tính &amp; Phi tuyến):</h3>
                {la_models_html}
            </div>
            """
        )

    # 5. Phân hệ 5
    int_val = st.session_state.get("validation_internal_stage")
    ext_val = st.session_state.get("validation_external_stage")
    if int_val is not None:
        int_html = int_val["summary_df"].to_html(index=False, classes="report-table")
        int_status = "CHƯA ĐỦ DỮ LIỆU" if not int_val.get("complete", True) else "ĐẠT (PASS)" if int_val["overall_pass"] else "KHÔNG ĐẠT (FAIL)"
        int_overall_pe = float(int_val.get("overall_mean_PE", (int_val["mean_PE_Cmax"] + int_val["mean_PE_AUC"]) / 2.0))
        int_bias = float(int_val.get("overall_mean_signed_PE", 0.0))

        ext_html = ext_val["summary_df"].to_html(index=False, classes="report-table") if ext_val is not None else ""
        ext_conc = ext_val["conclusion_vi"] if ext_val is not None else ""
        ext_info = ""
        if ext_val is not None:
            ext_overall_pe = float(ext_val.get("overall_mean_PE", (ext_val["mean_PE_Cmax"] + ext_val["mean_PE_AUC"]) / 2.0))
            ext_bias = float(ext_val.get("overall_mean_signed_PE", 0.0))
            ext_info = (
                f"<p><strong>Sai số dự đoán tuyệt đối trung bình chung ngoại (Overall Mean %PE):</strong> {ext_overall_pe:.2f}% (Tiêu chuẩn FDA ≤ 10%) | "
                f"<strong>Độ chệch trung bình ngoại (Bias / MPE):</strong> {ext_bias:+.2f}% | "
                f"Mean %PE Cmax = {ext_val['mean_PE_Cmax']:.2f}% | Mean %PE AUC = {ext_val['mean_PE_AUC']:.2f}%</p>"
            )

        sections_html.append(
            f"""
            <div class="section">
                <h2>5. Phân hệ 5: Thẩm định Nội &amp; Ngoại Mô hình IVIVC theo Tiêu chuẩn FDA (1997)</h2>
                <h3>5.1. Thẩm định Nội (Internal Predictability): Kết luận chung = {int_status}</h3>
                <p><strong>Sai số dự đoán tuyệt đối trung bình chung (Overall Mean %PE):</strong> {int_overall_pe:.2f}% (Tiêu chuẩn FDA ≤ 10%) | "
                f"<strong>Độ chệch trung bình (Bias / MPE):</strong> {int_bias:+.2f}%</p>
                <p>• %MAPE / Mean %PE (Cmax) = {int_val['mean_PE_Cmax']:.2f}% (Tiêu chuẩn ≤ 10%) — Max cá biệt = {int_val['max_PE_Cmax']:.2f}% (≤ 15%)<br>
                • %MAPE / Mean %PE (AUC_0-t) = {int_val['mean_PE_AUC']:.2f}% (Tiêu chuẩn ≤ 10%) — Max cá biệt = {int_val['max_PE_AUC']:.2f}% (≤ 15%)</p>
                {int_html}
                <h3>5.2. Thẩm định Ngoại (External Predictability):</h3>
                <p><strong>{ext_conc}</strong></p>
                {ext_info}
                {ext_html}
            </div>
            """
        )

    # 6. Phân hệ 6
    ss_stage = st.session_state.get("tab6_safe_space_stage")
    md_stage = st.session_state.get("tab6_multi_dose_stage")
    if ss_stage is not None or md_stage is not None:
        ss_html = ss_stage["spec_summary_df"].to_html(index=False, classes="report-table") if ss_stage is not None else ""
        md_html = md_stage["ss_table"].to_html(index=False, classes="report-table") if md_stage is not None else ""
        sections_html.append(
            f"""
            <div class="section">
                <h2>6. Phân hệ 6: Dự đoán Nồng độ Đa liều &amp; Biên Tiêu chuẩn Hòa tan</h2>
                <h3>Thông số khoảng liều cuối:</h3>
                {md_html}
                <h3>Biên Tiêu chuẩn Hòa tan (Dissolution Specifications):</h3>
                {ss_html}
            </div>
            """
        )

    # 7. Phân hệ 7: Thử nghiệm Tương đương Sinh học Ảo (Virtual Bioequivalence - VBE)
    vbe_stage = st.session_state.get("vbe_stage")
    if isinstance(vbe_stage, dict) and vbe_stage.get("is_ready", False):
        f12_res = vbe_stage.get("step2_f1f2", {})
        fit_res = vbe_stage.get("step3_fitting", {})
        des_res = vbe_stage.get("step4_design", {})
        sim_res = vbe_stage.get("step5_simulation", {})
        be_res = vbe_stage.get("step7_be_stats", {})
        diss_df = vbe_stage.get("step1_validation", {}).get("df_clean", st.session_state.get("df_vbe_diss"))
        diss_html = diss_df.to_html(index=False, classes="report-table", float_format=lambda x: f"{x:.2f}") if isinstance(diss_df, pd.DataFrame) else ""
        diag_df = fit_res.get("diagnostics_df", pd.DataFrame())
        diag_html = diag_df.to_html(index=False, classes="report-table") if isinstance(diag_df, pd.DataFrame) and not diag_df.empty else ""
        be_table_html = be_res.get("trial1_endpoint_df", pd.DataFrame()).to_html(index=False, classes="report-table", float_format=lambda x: f"{x:.3f}") if isinstance(be_res.get("trial1_endpoint_df"), pd.DataFrame) else ""
        mt_summary_html = be_res.get("trial_summary_df", pd.DataFrame()).to_html(index=False, classes="report-table", float_format=lambda x: f"{x:.2f}") if isinstance(be_res.get("trial_summary_df"), pd.DataFrame) else ""
        tmax_info = be_res.get("trial1_tmax_nonpar", {})
        tmax_html = ""
        if tmax_info.get("is_valid", False) and not tmax_info.get("summary_df", pd.DataFrame()).empty:
            tmax_html = "<h4>7.4.2. [KẾT QUẢ CỦA TRIAL 1] Phân tích Thống kê Phi tham số cho Tmax (EMA Section 4.1.8 & US FDA):</h4>" + tmax_info["summary_df"].to_html(index=False, classes="report-table")
        var_info = sim_res.get("variance_segregation_info", {})
        sections_html.append(
            f"""
            <div class="section">
                <h2>7. Phân hệ 7: Mô phỏng Thử nghiệm Tương đương Sinh học Ảo (Virtual Bioequivalence - VBE)</h2>
                <h3>7.1. Dữ liệu Hòa tan Thực nghiệm (Experimental Data) &amp; Đánh giá Tương đồng In Vitro f1/f2:</h3>
                <p><strong>Chế độ pháp quy:</strong> {f12_res.get('regulatory_mode', '')} |
                <strong>f1 = {f12_res.get('f1', float('nan')):.2f}</strong> |
                <strong>f2 = {f12_res.get('f2', float('nan')):.2f}</strong> |
                <strong>Trạng thái f2:</strong> {f12_res.get('status_label', '')}</p>
                {diss_html}
                <h3>7.2. Ước lượng Tham số Khớp Mô hình Động học Hòa tan (Fitted Parameter Estimates — 6 Mô hình Động học):</h3>
                <p><strong>Mô hình hòa tan chọn cho R:</strong> {vbe_stage.get('selected_model_R_name', '')} |
                <strong>Mô hình hòa tan chọn cho T:</strong> {vbe_stage.get('selected_model_T_name', '')}</p>
                {diag_html}
                <h3>7.3. Giả định Mô hình &amp; Thiết kế Thử nghiệm VBE (Model Assumptions &amp; Simulated Data):</h3>
                <p><strong>Thiết kế:</strong> {des_res.get('study_design', '')} |
                <strong>Cỡ mẫu:</strong> N = {des_res.get('n_subjects', '')} |
                <strong>Số thử nghiệm lặp lại:</strong> M = {be_res.get('n_requested', '')} |
                <strong>CV liên cá thể (BSV):</strong> {var_info.get('cv_inter_pct', '')}% |
                <strong>CV nội cá thể (WSV R/T):</strong> {var_info.get('cv_intra_R_pct', '')}% / {var_info.get('cv_intra_T_pct', '')}%</p>
                <h3>7.4. Kết luận Thống kê Tương đương Sinh học Pháp quy (Regulatory Statistical Conclusions):</h3>
                <p><strong>Power TOST mục tiêu:</strong> {des_res.get('target_power_pct', 80.0)}%.
                Chỉ tiêu lập cỡ mẫu: {escape(str(des_res.get('power_plan', {}).get('endpoint', 'N/A')))};
                GMR dự kiến: {des_res.get('power_plan', {}).get('gmr_pct', 'N/A')}%;
                CV PK dự kiến: {des_res.get('power_plan', {}).get('cv_pct', 'N/A')}%;
                Dropout: {des_res.get('power_plan', {}).get('dropout_pct', 'N/A')}%;
                N hoàn tất / cần tuyển: {des_res.get('power_plan', {}).get('required_completers') or 'Chưa xác định'} /
                {des_res.get('power_plan', {}).get('recommended_recruits') or 'Chưa xác định'}.
                {escape(str(des_res.get('power_plan', {}).get('reason', '')))}
                Power thiết kế theo endpoint và P(BE) đồng thời từ mô phỏng được đánh giá riêng.</p>
                <p><strong>[KẾT QUẢ CHẠY NHIỀU TRIAL] Xác suất Thành công Đa thử nghiệm P(BE):</strong> {be_res.get('P_BE_pct', 0.0):.1f}%
                (Đạt {be_res.get('n_passing', 0)}/{be_res.get('n_evaluable', 0)} thử nghiệm; 95% CI: {be_res.get('P_BE_ci95_low', 0.0):.1f}% – {be_res.get('P_BE_ci95_high', 0.0):.1f}%)</p>
                <h4>7.4.1. [KẾT QUẢ CỦA TRIAL 1] Kết quả Hai Kiểm định Một Phía (TOST 90% CI) — Thử nghiệm #1:</h4>
                {be_table_html}
                {tmax_html}
                <h4>7.4.3. [KẾT QUẢ CHẠY NHIỀU TRIAL] Tóm tắt Phân bố GMR &amp; Tỷ lệ Đạt BE qua M Thử nghiệm:</h4>
                {mt_summary_html}
            </div>
            """
        )

    body_content = "\n".join(sections_html)
    vbe_stage = st.session_state.get("vbe_stage")
    if isinstance(vbe_stage, dict) and vbe_stage.get("is_ready") and not vbe_stage.get("regulatory_ready", False):
        body_content = (
            "<p><strong>VBE THĂM DÒ (EXPLORATORY VBE):</strong> Mô hình IVIVC chưa đạt thẩm định nội; "
            "các thống kê BE và P(BE) chỉ là kết quả mô phỏng thăm dò, chưa có giá trị kết luận pháp quy.</p>"
            + body_content
        )
    extra_student_html = ""
    if student_class:
        extra_student_html += f" &nbsp;|&nbsp; <strong>Lớp:</strong> {student_class}"
    if student_course:
        extra_student_html += f" &nbsp;|&nbsp; <strong>Khoá:</strong> {student_course}"

    html = f"""<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="utf-8">
<title>{project_title}</title>
<style>
  body {{ font-family: 'Segoe UI', Roboto, Arial, sans-serif; color: #1e293b; margin: 32px; line-height: 1.55; }}
  h1 {{ color: #1e3a8a; border-bottom: 3px solid #2563eb; padding-bottom: 8px; }}
  h2 {{ color: #1d4ed8; margin-top: 28px; border-left: 4px solid #2563eb; padding-left: 10px; }}
  h3 {{ color: #334155; margin-top: 16px; }}
  .meta-box {{ background: #f8fafc; border: 1px solid #cbd5e1; border-radius: 8px; padding: 14px 18px; margin-bottom: 24px; }}
  .report-table {{ border-collapse: collapse; width: 100%; margin: 12px 0 20px 0; font-size: 13.5px; }}
  .report-table th {{ background: #eff6ff; color: #1e3a8a; border: 1px solid #cbd5e1; padding: 8px 10px; text-align: left; }}
  .report-table td {{ border: 1px solid #cbd5e1; padding: 7px 10px; }}
  .section {{ margin-bottom: 28px; page-break-inside: avoid; }}
</style>
</head>
<body>
  <h1>BÁO CÁO THỰC HÀNH DƯỢC ĐỘNG HỌC, TƯƠNG ĐƯƠNG SINH HỌC &amp; IVIVC</h1>
  <div class="meta-box">
    <p><strong>Cơ sở đào tạo:</strong> {inst_name} &nbsp;|&nbsp; <strong>Khoa:</strong> {dept_name}</p>
    <p><strong>Giảng viên hướng dẫn:</strong> {instr_name}</p>
    <p><strong>Đề tài / Bài thực hành:</strong> {project_title}</p>
    <p><strong>Học viên / Người thực hiện:</strong> {student_name} &nbsp;|&nbsp; <strong>Mã số:</strong> {student_id}{extra_student_html}</p>
    <p><strong>Thời gian xuất báo cáo:</strong> {now_str}</p>
  </div>
  {body_content}
</body>
</html>
"""
    return html


def generate_excel_report_bytes() -> bytes:
    """Tạo file Excel đa sheet (.xlsx) chứa toàn bộ bảng dữ liệu gốc và bảng kết quả từ Tab 1 -> Tab 7."""
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        # Sheet Thông tin chung
        meta_df = pd.DataFrame(
            [
                {"Trường thông tin": "Tên trường", "Giá trị": st.session_state.get("institution_name", "Trường Đại học Dược Hà Nội")},
                {"Trường thông tin": "Khoa", "Giá trị": st.session_state.get("department_name", "Bào chế và Công nghệ dược phẩm")},
                {"Trường thông tin": "Giảng viên hướng dẫn", "Giá trị": st.session_state.get("instructor_name", "Nguyễn Trần Linh")},
                {"Trường thông tin": "Tên Dự án / Bài thực hành", "Giá trị": st.session_state.get("project_title", "")},
                {"Trường thông tin": "Họ tên Sinh viên / Học viên", "Giá trị": st.session_state.get("student_name", "")},
                {"Trường thông tin": "Mã số Học viên", "Giá trị": st.session_state.get("student_id", "")},
                {"Trường thông tin": "Lớp", "Giá trị": st.session_state.get("student_class", "")},
                {"Trường thông tin": "Khoá", "Giá trị": st.session_state.get("student_course", "")},
                {"Trường thông tin": "Đơn vị Liều / Nồng độ / Thời gian", "Giá trị": f"{st.session_state.get('dose_unit')}, {st.session_state.get('conc_unit')}, {st.session_state.get('time_unit')}"},
            ]
        )
        meta_df.to_excel(writer, sheet_name="0_Thong_Tin_Chung", index=False)

        # Sheet Tab 1
        if "df_iv" in st.session_state:
            st.session_state["df_iv"].to_excel(writer, sheet_name="1_Du_Lieu_IV", index=False)
        iv_stage = st.session_state.get("iv_fit_stage")
        if iv_stage is not None and "summary_df" in iv_stage:
            iv_stage["summary_df"].to_excel(writer, sheet_name="1_Ket_Qua_Mo_Hinh_UIR", index=False)

        # Sheet Tab 2
        nca_stage = st.session_state.get("oral_nca_stage")
        if nca_stage is not None and "summary_df" in nca_stage:
            nca_stage["summary_df"].to_excel(writer, sheet_name="2_Ket_Qua_NCA_Oral", index=False)

        # Sheet Tab 3
        diss_stage = st.session_state.get("calibration_dissolution_stage")
        if diss_stage is not None and isinstance(diss_stage.get("pair_df"), pd.DataFrame) and not diss_stage["pair_df"].empty:
            diss_stage["pair_df"].to_excel(writer, sheet_name="3_Ma_Tran_f1_f2", index=False)

        # Sheet Tab 4
        ivivc_stage = st.session_state.get("ivivc_stage")
        if ivivc_stage is not None and "level_a" in ivivc_stage:
            la = ivivc_stage["level_a"]
            if "levy_df" in la and not la["levy_df"].empty:
                la["levy_df"].to_excel(writer, sheet_name="4_Levy_Plot", index=False)
            if "level_a_df" in la and not la["level_a_df"].empty:
                la["level_a_df"].to_excel(writer, sheet_name="4_Tuong_Quan_Level_A", index=False)

        # Sheet Tab 5
        int_val = st.session_state.get("validation_internal_stage")
        if int_val is not None and "summary_df" in int_val:
            int_val["summary_df"].to_excel(writer, sheet_name="5_Tham_Dinh_Noi_PE", index=False)
        ext_val = st.session_state.get("validation_external_stage")
        if ext_val is not None and "summary_df" in ext_val:
            ext_val["summary_df"].to_excel(writer, sheet_name="5_Tham_Dinh_Ngoai_PE", index=False)

        # Sheet Tab 6
        ss_stage = st.session_state.get("tab6_safe_space_stage")
        if ss_stage is not None and "spec_summary_df" in ss_stage:
            ss_stage["spec_summary_df"].to_excel(writer, sheet_name="6_Bien_Hoa_Tan", index=False)

        # Sheet Tab 7 (VBE)
        if "df_vbe_diss" in st.session_state and isinstance(st.session_state["df_vbe_diss"], pd.DataFrame):
            st.session_state["df_vbe_diss"].to_excel(writer, sheet_name="7_VBE_Hoa_Tan_RT", index=False)
        vbe_stage = st.session_state.get("vbe_stage")
        if isinstance(vbe_stage, dict):
            plan_export = vbe_stage.get('step4_design', {}).get('power_plan')
            if plan_export:
                pd.DataFrame([plan_export]).to_excel(writer, sheet_name='7_VBE_Thiet_Ke_Power', index=False)
            be_res = vbe_stage.get("step7_be_stats", {})
            if isinstance(be_res, dict):
                if "trial1_endpoint_df" in be_res and isinstance(be_res["trial1_endpoint_df"], pd.DataFrame):
                    be_res["trial1_endpoint_df"].to_excel(writer, sheet_name="7_VBE_Ket_Qua_BE", index=False)
                if "trial_summary_df" in be_res and isinstance(be_res["trial_summary_df"], pd.DataFrame):
                    be_res["trial_summary_df"].to_excel(writer, sheet_name="7_VBE_Da_Thu_Nghiem", index=False)
                if "trial1_tmax_nonpar" in be_res and be_res["trial1_tmax_nonpar"].get("is_valid", False):
                    be_res["trial1_tmax_nonpar"]["summary_df"].to_excel(writer, sheet_name="7_VBE_Tmax_Nonpar", index=False)
            if "step6_nca_df" in vbe_stage and isinstance(vbe_stage["step6_nca_df"], pd.DataFrame):
                nca_export = vbe_stage["step6_nca_df"]
                # Excel permits 1,048,576 rows including the column header.
                for part, start in enumerate(range(0, len(nca_export), 1048575), 1):
                    name = "7_VBE_NCA_Ca_The" if part == 1 else f"7_VBE_NCA_{part}"
                    nca_export.iloc[start:start + 1048575].to_excel(writer, sheet_name=name, index=False)

    return buf.getvalue()
