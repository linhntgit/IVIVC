"""
Hệ thống Trợ giúp Ngay tại Bảng & Ô Nhập liệu (In-App Table & Input Help System).
Cung cấp:
- Từ điển thuật ngữ khoa học song ngữ (Việt - Anh), đơn vị, công thức và ngưỡng pháp quy (FDA / EMA / ICH).
- Tự động cấu hình Tooltip (st.column_config) cho tiêu đề cột trong st.dataframe & st.data_editor.
- Nút xem chú thích tức thì ngay tại bảng (st.popover) để người dùng tra cứu trực tiếp mà không cần mở tài liệu riêng.
- Chuỗi chú thích ngắn gọn (help) cho các ô nhập liệu (widgets).
"""

from typing import Dict, Any, List, Optional, Union
import html
import re
import unicodedata
import pandas as pd
import streamlit as st

from components.math_display import (
    format_canvas_column_label,
    format_html_math_symbols,
    format_katex_math_symbols,
)


# ==============================================================================
# 1. TỪ ĐIỂN THUẬT NGỮ, TIÊU ĐỀ CỘT & THÔNG SỐ ĐẦY ĐỦ CẢ 7 PHÂN HỆ
# ==============================================================================

GLOSSARY_REGISTRY: Dict[str, Dict[str, str]] = {
    # --- PHÂN HỆ 1: PK TĨNH MẠCH & UIR ---
    "thoi_gian": {
        "label": "Thời gian (h)",
        "name_en": "Time (t)",
        "unit": "h (hoặc min, day)",
        "meaning": "Thời điểm lấy mẫu máu sau khi bắt đầu dùng thuốc.",
        "guidance": "Cần lấy mẫu đủ dày ở pha phân bố ban đầu và kéo dài ít nhất 3-5 lần thời gian bán thải t1/2 để ước lượng chính xác AUC.",
        "short_help": "Thời điểm lấy mẫu máu (h). Cần bao phủ từ t=0 đến ít nhất 3-5 lần t1/2 của dược chất.",
    },
    "nong_do": {
        "label": "Nồng độ (mg/L)",
        "name_en": "Plasma Drug Concentration (C_obs)",
        "unit": "mg/L (tương đương µg/mL)",
        "meaning": "Nồng độ dược chất nguyên vẹn đo được trong huyết tương/huyết thanh bằng phương pháp phân tích hợp lệ (HPLC/LC-MS).",
        "guidance": "Giới hạn định lượng dưới (LLOQ) cần đủ nhỏ để đo nồng độ ở pha thải trừ cuối.",
        "short_help": "Nồng độ dược chất trong huyết tương (mg/L). Đo bằng phương pháp phân tích đã thẩm định.",
    },
    "so_ngan": {
        "label": "Số ngăn",
        "name_en": "Number of Compartments",
        "unit": "ngăn (1, 2, 3)",
        "meaning": "Số lượng ngăn động học giả định trong mô hình dược động học hệ thống (1 ngăn: cơ thể đồng nhất; 2 ngăn: trung tâm + ngoại vi nông; 3 ngăn: trung tâm + ngoại vi nông + ngoại vi sâu).",
        "guidance": "FDA khuyến nghị lựa chọn mô hình dựa trên nguyên lý tiết kiệm tham số (AIC/BIC nhỏ nhất) kết hợp kiểm tra đồ thị phần dư WRES.",
        "short_help": "Số ngăn của mô hình PK tham chiếu (1, 2 hoặc 3 ngăn).",
    },
    "mo_hinh_ngan": {
        "label": "Mô hình",
        "name_en": "Compartmental PK Model",
        "unit": "tên mô hình",
        "meaning": "Tên cấu trúc mô hình dược động học ngăn tuyến tính đang được khớp đồng thời (Mô hình 1 ngăn, Mô hình 2 ngăn, Mô hình 3 ngăn).",
        "guidance": "So sánh đồng thời cả 3 mô hình trên cùng tập dữ liệu và cùng trọng số WLS để chọn cấu trúc mô tả đúng bản chất phân bố/thải trừ.",
        "short_help": "Tên mô hình dược động học ngăn (1 ngăn, 2 ngăn, 3 ngăn).",
    },
    "so_tham_so_p": {
        "label": "Số tham số (p)",
        "name_en": "Number of Estimated Parameters (p)",
        "unit": "tham số",
        "meaning": "Tổng số tham số tự do được ước lượng trong mô hình hồi quy phi tuyến: p = 2·n_comp đối với IV Bolus / IV Infusion (gồm các cặp A_i, λ_i), hoặc p = 2·n_comp + 1 đối với Dung dịch uống (thêm hằng số hấp thu k_a).",
        "guidance": "Số tham số p càng lớn thì bậc tự do df = N - p càng giảm và hình phạt trong chỉ số AIC (+2p), BIC (+p·ln N) càng nặng nhằm chống quá khớp (overfitting).",
        "short_help": "Số lượng tham số tự do p của mô hình (IV: p = 2, 4, 6; Oral Solution: p = 3, 5, 7).",
    },
    "wss": {
        "label": "WSS",
        "name_en": "Weighted Sum of Squares (WSS)",
        "unit": "tùy trọng số w_i",
        "meaning": "Tổng bình phương phần dư có trọng số giữa nồng độ thực nghiệm và nồng độ dự đoán: WSS = ∑ w_i·(C_obs,i - C_pred,i)².",
        "guidance": "Là hàm mục tiêu tối thiểu hóa của thuật toán Trust-Region Reflective. Giá trị càng nhỏ chứng tỏ đường cong khớp càng sát dữ liệu (chỉ so sánh WSS giữa các mô hình có cùng trọng số w_i).",
        "short_help": "Tổng bình phương sai số có trọng số: WSS = ∑ w_i·(C_obs - C_pred)². Càng nhỏ càng khớp tốt.",
    },
    "r2": {
        "label": "R²",
        "name_en": "Coefficient of Determination",
        "unit": "không thứ nguyên (0 đến 1)",
        "meaning": "Hệ số xác định không trọng số: R² = 1 - (SSR / SST), đo lường tỷ lệ phương sai của nồng độ thực nghiệm được giải thích bởi mô hình toán học.",
        "guidance": "R² luôn tăng khi thêm tham số; do đó không dùng riêng R² để chọn số ngăn mà phải kết hợp R² hiệu chỉnh, AIC, BIC và đồ thị WRES.",
        "short_help": "Hệ số xác định (0 - 1). Đo lường tỷ lệ biến thiên được mô hình giải thích. Càng gần 1 càng tốt.",
    },
    "r2_adj": {
        "label": "R² hiệu chỉnh",
        "name_en": "Adjusted R-squared (R²_adj)",
        "unit": "không thứ nguyên (≤ 1)",
        "meaning": "Hệ số xác định đã hiệu chỉnh phạt theo số tham số (p) và cỡ mẫu (N): công thức triển khai trong ứng dụng là R²_adj = 1 - [(1-R²)·(N-1)/(N-p-1)] (khi N > p + 1).",
        "guidance": "Giúp so sánh công bằng giữa mô hình 1 ngăn, 2 ngăn và 3 ngăn: nếu thêm ngăn mới không làm giảm đáng kể sai số, R²_adj sẽ giảm xuống.",
        "short_help": "R² đã phạt theo số tham số p. Dùng để so sánh công bằng giữa mô hình 1, 2 và 3 ngăn.",
    },
    "aic": {
        "label": "AIC",
        "name_en": "Akaike Information Criterion",
        "unit": "không thứ nguyên",
        "meaning": "Tiêu chuẩn thông tin Akaike đánh giá sự cân bằng giữa độ khớp và độ phức tạp của mô hình. Công thức triển khai theo quy ước Yamaoka (1978) trong ứng dụng: AIC = N·ln(WSS) + 2p (sai khác hằng số N·ln(N) so với dạng N·ln(WSS/N) + 2p).",
        "guidance": "Khi so sánh các mô hình trên cùng tập dữ liệu N và cùng trọng số w_i, mô hình có AIC nhỏ nhất (hoặc âm nhất) là mô hình tối ưu theo nguyên lý tiết kiệm tham số (Parsimony).",
        "short_help": "Tiêu chuẩn thông tin Akaike: AIC = N·ln(WSS) + 2p. Giá trị càng nhỏ (càng âm) càng tối ưu.",
    },
    "bic": {
        "label": "BIC",
        "name_en": "Bayesian Information Criterion (Schwarz)",
        "unit": "không thứ nguyên",
        "meaning": "Tiêu chuẩn thông tin Bayes (Schwarz): BIC = N·ln(WSS) + p·ln(N). Tương tự AIC nhưng hệ số phạt theo ln(N) đối với mỗi tham số tăng thêm.",
        "guidance": "Khi N > 8 (ln(N) > 2), BIC phạt mô hình nhiều tham số (như 3 ngăn) nghiêm khắc hơn AIC. Mô hình đáng tin cậy nhất khi đồng thời đạt AIC và BIC nhỏ nhất.",
        "short_help": "Tiêu chuẩn thông tin Bayes: BIC = N·ln(WSS) + p·ln(N). Giá trị càng nhỏ càng tối ưu.",
    },
    "vc": {
        "label": "Vc (L)",
        "name_en": "Central Volume of Distribution",
        "unit": "L",
        "meaning": "Thể tích phân bố biểu kiến của ngăn trung tâm (huyết tương và các cơ quan tưới máu dồi dào đạt cân bằng tức thời): Vc = D_ref / C(0) = D_ref / ∑ A_i.",
        "guidance": "Quyết định nồng độ đỉnh tức thời ngay sau khi tiêm Bolus (C0 = D_ref / Vc). Với người trưởng thành 70 kg, Vc tối thiểu không nhỏ hơn thể tích huyết tương (~3 L).",
        "short_help": "Thể tích phân bố ngăn trung tâm (L): Vc = D_ref / ∑ A_i. Phản ánh máu và mô tưới máu nhanh.",
    },
    "vdss": {
        "label": "Vdss (L)",
        "name_en": "Steady-State Volume of Distribution",
        "unit": "L",
        "meaning": "Thể tích phân bố ở trạng thái cân bằng động khi tốc độ trao đổi thuốc giữa ngăn trung tâm và các ngăn ngoại vi bằng nhau: Vdss = CL · MRT_IV = Vc + Vp1 + Vp2.",
        "guidance": "Thông số thể tích phản ánh thuần túy mức độ phân bố vào mô mà không bị phụ thuộc vào hằng số thải trừ k10 (khác với Vd,β = CL/λz). Luôn có Vdss ≥ Vc.",
        "short_help": "Thể tích phân bố ở trạng thái cân bằng (L): Vdss = CL·MRT_IV = Vc + ∑Vp.",
    },
    "cl": {
        "label": "CL (L/h)",
        "name_en": "Systemic Total Clearance",
        "unit": "L/h",
        "meaning": "Độ thanh thải toàn thân: thể tích huyết tương được cơ thể đào thải sạch thuốc hoàn toàn trong một đơn vị thời gian: CL = D_ref / AUC_0-∞ = k10 · Vc.",
        "guidance": "Thông số dược động học hệ thống quan trọng nhất quyết định phơi nhiễm toàn phần (AUC_0-∞) và nồng độ trung bình ở trạng thái ổn định khi dùng đa liều.",
        "short_help": "Độ thanh thải toàn thân (L/h): CL = D_ref / AUC_0-∞ = k10·Vc.",
    },
    "k10": {
        "label": "k10 (h⁻¹)",
        "name_en": "Central Elimination Micro-constant",
        "unit": "h⁻¹",
        "meaning": "Hằng số tốc độ thải trừ bậc 1 trực tiếp từ ngăn trung tâm ra khỏi cơ thể: k10 = CL / Vc (trong mô hình 2 ngăn: k10 = α·β / k21; 3 ngăn: k10 = α·β·γ / (k21·k31)).",
        "guidance": "Là tham số bắt buộc truyền sang phương pháp giải chập Loo-Riegelman (Proost 1985) ở Phân hệ 2. Lưu ý: Trong mô hình đa ngăn, k10 luôn lớn hơn hằng số pha cuối λz (β hoặc γ).",
        "short_help": "Hằng số tốc độ đào thải từ ngăn trung tâm (h⁻¹): k10 = CL / Vc.",
    },
    "k12": {
        "label": "k12 (h⁻¹)",
        "name_en": "Distribution Rate Constant (Central -> Peripheral 1)",
        "unit": "h⁻¹",
        "meaning": "Hằng số tốc độ vi mô vận chuyển thuốc bậc 1 từ ngăn trung tâm (Ngăn 1) sang ngăn ngoại vi nông (Ngăn 2).",
        "guidance": "Trong mô hình 1 ngăn, k12 = 0. Trong mô hình 2 ngăn, cặp (k12, k21) quyết định lượng thuốc phân bố vào mô X_p(t)/Vc trong công thức giải chập Loo-Riegelman.",
        "short_help": "Hằng số tốc độ chuyển từ ngăn trung tâm sang ngăn ngoại vi 1 (h⁻¹).",
    },
    "k21": {
        "label": "k21 (h⁻¹)",
        "name_en": "Redistribution Rate Constant (Peripheral 1 -> Central)",
        "unit": "h⁻¹",
        "meaning": "Hằng số tốc độ vi mô vận chuyển thuốc từ ngăn ngoại vi nông (Ngăn 2) quay trở lại ngăn trung tâm (Ngăn 1).",
        "guidance": "Tỷ số k12 / k21 quyết định thể tích ngăn ngoại vi: Vp1 = Vc · (k12 / k21). Trong mô hình 1 ngăn, k21 = 0.",
        "short_help": "Hằng số tốc độ chuyển từ ngăn ngoại vi 1 về ngăn trung tâm (h⁻¹).",
    },
    "t1_2": {
        "label": "t1/2,λz (h)",
        "name_en": "Terminal Elimination Half-life",
        "unit": "h",
        "meaning": "Thời gian bán thải ở pha cuối cùng (pha chậm nhất λz, tương ứng với k10 ở 1 ngăn, β ở 2 ngăn, hoặc γ ở 3 ngăn): t1/2,λz = ln(2) / λz ≈ 0.69315 / λz.",
        "guidance": "Quyết định thời gian cần thiết để đạt trạng thái ổn định khi dùng đa liều (3.3 - 5 lần t1/2) và thời gian rửa giải (washout period ≥ 5 lần t1/2) trong thiết kế BE.",
        "short_help": "Thời gian bán thải pha cuối (h): t1/2,λz = ln(2)/λz. Thời gian để nồng độ pha cuối giảm một nửa.",
    },
    "auc_0_inf": {
        "label": "AUC_0-∞ (mg·h/L)",
        "name_en": "Total Area Under the Curve (0 to Infinity)",
        "unit": "mg·h/L",
        "meaning": "Tổng diện tích dưới đường cong nồng độ - thời gian từ t=0 đến vô cùng. Trong mô hình đa mũ tham chiếu: AUC_0-∞ = ∫₀^∞ C(t)dt = ∑ (A_i / λ_i).",
        "guidance": "Đo lường tổng mức độ phơi nhiễm hệ thống (total systemic exposure) và dùng làm chuẩn mẫu số để tính Sinh khả dụng tuyệt đối F ở Phân hệ 2.",
        "short_help": "Tổng diện tích dưới đường cong từ 0 đến vô cùng (mg·h/L): AUC_0-∞ = ∑(A_i/λ_i).",
    },
    "mrt_iv": {
        "label": "MRT_IV (h)",
        "name_en": "Mean Residence Time (IV / Reference)",
        "unit": "h",
        "meaning": "Thời gian lưu trung bình của một phân tử thuốc trong cơ thể sau khi đưa vào tuần hoàn: MRT_IV = AUMC_0-∞ / AUC_0-∞ = [∑(A_i / λ_i²)] / [∑(A_i / λ_i)].",
        "guidance": "Dùng để tính Vdss = CL · MRT_IV ở Phân hệ 1 và tính Thời gian hấp thu trung bình MAT = MRT_oral - MRT_IV cho Tương quan IVIVC Mức B ở Phân hệ 4.",
        "short_help": "Thời gian lưu trung bình tham chiếu (h): MRT_IV = AUMC_0-∞ / AUC_0-∞.",
    },
    "ln_c_obs": {
        "label": "ln(C_obs)",
        "name_en": "Natural Logarithm of Observed Concentration",
        "unit": "ln(mg/L)",
        "meaning": "Lôgarit tự nhiên (cơ số e) của nồng độ thực nghiệm C_obs(t). Dùng để tuyến tính hóa pha thải trừ cuối theo phương trình ln C_cuối(t) = ln(A_z) - λ_z·t.",
        "guidance": "Nếu dữ liệu tuân theo mô hình 1 ngăn, toàn bộ cột ln(C_obs) sẽ nằm trên một đường thẳng duy nhất theo thời gian t.",
        "short_help": "Lôgarit tự nhiên của nồng độ thực nghiệm ln(C_obs), dùng để hồi quy tuyến tính pha cuối.",
    },
    "c_ngoai_suy_pha_cuoi": {
        "label": "C_ngoại suy pha cuối",
        "name_en": "Back-Extrapolated Terminal Concentration",
        "unit": "mg/L",
        "meaning": "Nồng độ của riêng pha thải trừ cuối cùng được phóng chiếu ngược (back-extrapolated) về các thời điểm đầu kỳ: C_cuối(t) = A_z · exp(-λ_z · t).",
        "guidance": "Ở các điểm cuối (pha thải trừ thuần túy), C_ngoại suy pha cuối xấp xỉ bằng C_obs. Ở các điểm đầu kỳ (pha phân bố), C_obs > C_ngoại suy pha cuối đối với mô hình 2-3 ngăn.",
        "short_help": "Nồng độ pha cuối ngoại suy ngược về đầu kỳ: C_cuối(t) = A_z·exp(-λ_z·t) (mg/L).",
    },
    "phan_du_r1": {
        "label": "Phần dư bậc 1 (R1 = C_obs - C_cuối)",
        "name_en": "First-Order Feathering Residual (R1)",
        "unit": "mg/L",
        "meaning": "Phần nồng độ chênh lệch sau khi đã trừ đi đóng góp của pha thải trừ cuối: R1(t) = C_obs(t) - A_z·exp(-λ_z·t).",
        "guidance": "Trong mô hình 2 ngăn IV Bolus, các giá trị R1(t) > 0 ở giai đoạn sớm đại diện cho pha phân bố nhanh (α-phase). Lưu ý: Với Truyền tĩnh mạch hoặc Dung dịch uống, R1 tại các thời điểm đầu khi đang truyền/hấp thu có thể âm và được thuật toán lọc bỏ khi lấy ln(R1).",
        "short_help": "Phần dư bậc 1: R1(t) = C_obs(t) - C_cuối(t) (mg/L), dùng để bóc tách pha phân bố α.",
    },
    "r1_ngoai_suy": {
        "label": "R1_ngoại suy pha phân bố",
        "name_en": "Extrapolated Distribution Phase Residual",
        "unit": "mg/L",
        "meaning": "Giá trị phần dư pha phân bố tính từ hàm mũ khớp trên các điểm R1 dương đầu kỳ: R1_extrap(t) = A_1 · exp(-λ_1 · t).",
        "guidance": "Cung cấp cặp tham số khởi tạo (A_1, λ_1) cho pha phân bố của mô hình 2 ngăn trước khi chạy tối ưu hóa phi tuyến toàn cục.",
        "short_help": "Phần dư pha phân bố ngoại suy: R1_extrap(t) = A_1·exp(-λ_1·t) (mg/L).",
    },
    "phan_du_r2": {
        "label": "Phần dư bậc 2 (R2)",
        "name_en": "Second-Order Feathering Residual (R2)",
        "unit": "mg/L",
        "meaning": "Phần dư bậc 2 thu được khi bóc tách tiếp pha phân bố khỏi phần dư bậc 1 trong mô hình 3 ngăn: R2(t) = R1(t) - R1_extrap(t).",
        "guidance": "Phản ánh thành phần phân bố cực nhanh (α-phase) trong mô hình 3 ngăn trước khi đưa vào thuật toán tối ưu hóa phi tuyến Trust-Region Reflective.",
        "short_help": "Phần dư bậc 2 cho mô hình 3 ngăn: R2(t) = R1(t) - R1_extrap(t) (mg/L).",
    },
    "uir_c_delta": {
        "label": "Hàm đáp ứng xung đơn vị UIR c_δ(t)",
        "name_en": "Unit Impulse Response Function (UIR)",
        "unit": "L⁻¹ (tức là (mg/L)/mg)",
        "meaning": "Đáp ứng nồng độ thuốc trong huyết tương theo thời gian khi đưa tức thời 1 đơn vị liều (1 mg) vào tuần hoàn hệ thống: c_δ(t) = ∑ (A_i / D_ref)·exp(-λ_i·t).",
        "guidance": "Là hàm truyền đạt đặc trưng nội tại của hệ thống dược động học tuyến tính bất biến theo thời gian (LTI), đóng vai trò nhân toán học cho cả Giải chập (Phân hệ 2) và Tích chập (Phân hệ 5, 6, 7).",
        "short_help": "Hàm đáp ứng xung đơn vị c_δ(t) = C_bolus(t)/D_ref [đơn vị: L⁻¹].",
    },
    "wres": {
        "label": "Phần dư có trọng số (WRES)",
        "name_en": "Weighted Residual (WRES)",
        "unit": "tùy trọng số w_i",
        "meaning": "Sai số giữa nồng độ thực nghiệm và nồng độ dự đoán đã chuẩn hóa theo căn bậc hai của trọng số: WRES_i = √w_i · (C_obs,i - C_pred,i).",
        "guidance": "Đồ thị WRES theo thời gian phải phân bố ngẫu nhiên quanh đường 0. Nếu WRES có hình chữ U/vòm là dấu hiệu thiếu ngăn; nếu loe hình phễu là dấu hiệu chọn sai trọng số w_i.",
        "short_help": "Phần dư có trọng số: WRES = √w_i · (C_obs - C_pred). Dùng để chẩn đoán sai lệch mô hình.",
    },
    "max_cv_tham_so": {
        "label": "Max %CV tham số",
        "name_en": "Maximum Parameter Relative Standard Error (Max %CV / %RSE)",
        "unit": "%",
        "meaning": "Hệ số biến thiên tiệm cận lớn nhất (%CV = 100 · SE / |θ̂|) trong số các tham số cấu trúc của mô hình ngăn, trích xuất từ ma trận hiệp phương sai pcov và phương pháp Delta đa biến.",
        "guidance": "Nếu Max %CV ≤ 25%: thông số ước lượng có độ chụm cao. Nếu 25% < Max %CV ≤ 50%: chấp nhận được. Nếu Max %CV > 50% (hoặc chạm 999.9%): mô hình bị quá khớp (over-parameterized) và suy biến đa cộng tuyến (thường gặp khi ép khớp 3 ngăn trên dữ liệu chỉ có 2 ngăn).",
        "short_help": "Sai số chuẩn tương đối lớn nhất (%CV = 100·SE/|θ̂|) của các tham số mô hình. ≤ 25%: Tốt; > 50%: Quá khớp/Suy biến.",
    },
    "chan_doan_kha_dinh_danh": {
        "label": "Chẩn đoán Khả định danh",
        "name_en": "Structural & Practical Identifiability Status",
        "unit": "phân loại",
        "meaning": "Kết luận tự động về tính khả định danh thực nghiệm (Practical Identifiability) của mô hình dựa trên Max %CV tham số và hệ số tương quan chéo cực đại max |r_ij| từ ma trận hiệp phương sai pcov.",
        "guidance": "Tuyệt đối tránh khóa mô hình có trạng thái 'Suy biến / Quá khớp (CV > 50%)' dù R² cao, vì các hằng số tốc độ vi mô (k12, k21, k13, k31) lúc này không có ý nghĩa sinh lý.",
        "short_help": "Đánh giá tính khả định danh thực nghiệm dựa trên %CV tiệm cận và đa cộng tuyến giữa các tham số.",
    },
    "tham_so_pk": {
        "label": "Tham số",
        "name_en": "Model Parameter Symbol",
        "unit": "ký hiệu",
        "meaning": "Ký hiệu toán học của tham số vĩ mô (A_i, λ_i, k_a, T_lag) hoặc tham số dược động học vi mô / sơ cấp (Vc, Vdss, CL, k10, k12, k21, k13, k31, t1/2,λz, AUC_0-∞, MRT_IV).",
        "guidance": "Mỗi tham số phản ánh một quá trình phân bố, thải trừ hoặc phơi nhiễm cụ thể trong hệ thống dược động học tuyến tính.",
        "short_help": "Ký hiệu tham số dược động học của mô hình.",
    },
    "y_nghia_tham_so": {
        "label": "Ý nghĩa",
        "name_en": "Physiological & Mathematical Meaning",
        "unit": "mô tả",
        "meaning": "Diễn giải ý nghĩa sinh lý học và vai trò toán học của từng tham số trong mô hình ngăn.",
        "guidance": "Giúp đối chiếu nhanh giữa ký hiệu toán học và bản chất dược động học.",
        "short_help": "Ý nghĩa khoa học và sinh lý của tham số.",
    },
    "don_vi_tham_so": {
        "label": "Đơn vị",
        "name_en": "Measurement Unit",
        "unit": "hệ chuẩn",
        "meaning": "Đơn vị đo chuẩn nội bộ của tham số sau khi đã đồng nhất thứ nguyên (L, L/h, h⁻¹, mg/L, mg·h/L, h).",
        "guidance": "Luôn kiểm tra đơn vị trước khi trích xuất thông số sang báo cáo hoặc phần mềm khác.",
        "short_help": "Đơn vị chuẩn của tham số dược động học.",
    },
    "uoc_luong_theta": {
        "label": "Ước lượng (θ̂)",
        "name_en": "Point Estimate (θ̂)",
        "unit": "theo cột Đơn vị",
        "meaning": "Giá trị ước lượng điểm tối ưu của tham số thu được từ thuật toán bình phương tối thiểu phi tuyến có trọng số (WNLS) hoặc quy đổi qua định lý Viète.",
        "guidance": "Cần đọc giá trị ước lượng điểm kèm theo Sai số chuẩn (SE) và Khoảng tin cậy 95%.",
        "short_help": "Giá trị ước lượng điểm tối ưu của tham số.",
    },
    "sai_so_chuan_se": {
        "label": "Sai số chuẩn (SE)",
        "name_en": "Asymptotic Standard Error (SE)",
        "unit": "theo cột Đơn vị",
        "meaning": "Độ lệch chuẩn tiệm cận của ước lượng tham số: SE(θ̂_j) = √(pcov_jj) đối với tham số vĩ mô, hoặc tính qua Phương pháp Delta Đa biến SE(g_k) = √((J_g · pcov · J_g^T)_kk) đối với tham số vi mô.",
        "guidance": "SE càng nhỏ chứng tỏ mặt hàm mục tiêu WSS có độ cong lớn quanh điểm cực tiểu và thông số được định danh sắc nét từ dữ liệu.",
        "short_help": "Sai số chuẩn tiệm cận SE(θ̂) trích xuất từ ma trận hiệp phương sai pcov và phương pháp Delta.",
    },
    "cv_rse_pct": {
        "label": "%CV (RSE %)",
        "name_en": "Relative Standard Error (%RSE / %CV)",
        "unit": "%",
        "meaning": "Sai số chuẩn tương đối (hay hệ số biến thiên của ước lượng tham số): %CV = %RSE = 100 × SE(θ̂) / |θ̂|.",
        "guidance": "Tiêu chuẩn thực hành dược động học: %CV ≤ 25% là độ chụm Tốt; 25%–50% là Chấp nhận được; > 50% là Kém (dấu hiệu đa cộng tuyến hoặc thiếu điểm lấy mẫu ở pha tương ứng).",
        "short_help": "Sai số chuẩn tương đối: %CV = 100 × SE / |θ̂|. Chuẩn tốt khi ≤ 25%.",
    },
    "ci_95_duoi": {
        "label": "95% CI Cận dưới",
        "name_en": "95% Confidence Interval Lower Bound",
        "unit": "theo cột Đơn vị",
        "meaning": "Giới hạn dưới của khoảng tin cậy 95% tiệm cận theo phân phối Student-t với bậc tự do df = N - p: max(θ̂ - t_{0.975, df} · SE, 0).",
        "guidance": "Nếu cận dưới chạm 0.0000 (hoặc khoảng tin cậy quá rộng), tham số đó không khác 0 có ý nghĩa thống kê — mô hình đang dư thừa tham số.",
        "short_help": "Cận dưới khoảng tin cậy 95% tiệm cận: max(θ̂ - t_{0.975, df}·SE, 0).",
    },
    "ci_95_tren": {
        "label": "95% CI Cận trên",
        "name_en": "95% Confidence Interval Upper Bound",
        "unit": "theo cột Đơn vị",
        "meaning": "Giới hạn trên của khoảng tin cậy 95% tiệm cận theo phân phối Student-t với bậc tự do df = N - p: θ̂ + t_{0.975, df} · SE.",
        "guidance": "Khoảng [Cận dưới, Cận trên] càng hẹp thì độ tin cậy của thông số dược động học càng cao.",
        "short_help": "Cận trên khoảng tin cậy 95% tiệm cận: θ̂ + t_{0.975, df}·SE.",
    },
    "danh_gia_do_chum": {
        "label": "Đánh giá độ chụm",
        "name_en": "Parameter Precision Classification",
        "unit": "phân loại",
        "meaning": "Phân loại mức độ chính xác của ước lượng tham số dựa trên %CV (%RSE): 'Tốt (CV ≤ 25%)', 'Chấp nhận được (25–50%)', hoặc 'Kém / Quá khớp (CV > 50%)'.",
        "guidance": "Giúp nhận diện tức thì tham số nào trong mô hình đang bị bất định cao.",
        "short_help": "Phân loại độ chụm của tham số dựa trên ngưỡng %CV (≤ 25%, 25–50%, > 50%).",
    },

    # --- PHÂN HỆ 2: PK ĐƯỜNG UỐNG & GIẢI CHẬP ---
    "cong_thuc": {
        "label": "Công thức Đường uống",
        "name_en": "Oral Formulation",
        "unit": "tên dạng thuốc",
        "meaning": "Tên chế phẩm bào chế hoặc lô thuốc đường uống nghiên cứu (ví dụ: Chậm, Trung bình, Nhanh).",
        "guidance": "FDA yêu cầu tối thiểu 2-3 công thức có tốc độ hòa tan khác biệt để xây dựng IVIVC vững chắc.",
        "short_help": "Tên công thức/chế phẩm thử nghiệm đường uống.",
    },
    "lieu_oral": {
        "label": "Liều D_oral (mg)",
        "name_en": "Oral Dose",
        "unit": "mg",
        "meaning": "Lượng hoạt chất chứa trong một đơn vị liều dùng đường uống.",
        "guidance": "Dùng để chuẩn hóa nồng độ và tính sinh khả dụng tuyệt đối F.",
        "short_help": "Liều dùng đường uống của công thức (mg).",
    },
    "cmax": {
        "label": "Cmax (mg/L)",
        "name_en": "Maximum Observed Plasma Concentration",
        "unit": "mg/L",
        "meaning": "Nồng độ đỉnh huyết tương thực nghiệm cao nhất đo được sau khi dùng thuốc đường uống.",
        "guidance": "Chỉ tiêu cốt lõi đánh giá tương đương sinh học (BE) và độ an toàn (tránh vượt ngưỡng độc tính MTC).",
        "short_help": "Nồng độ đỉnh huyết tương thực nghiệm cao nhất (mg/L). Tiêu chí chính đánh giá BE.",
    },
    "tmax": {
        "label": "Tmax (h)",
        "name_en": "Time to Reach Peak Concentration",
        "unit": "h",
        "meaning": "Thời điểm đạt nồng độ đỉnh Cmax sau khi uống.",
        "guidance": "Phản ánh tốc độ hấp thu ban đầu của dạng bào chế.",
        "short_help": "Thời điểm đạt nồng độ đỉnh Cmax (h). Phản ánh tốc độ hấp thu.",
    },
    "lambda_z": {
        "label": "λz (h⁻¹)",
        "name_en": "Terminal Elimination Rate Constant",
        "unit": "h⁻¹",
        "meaning": "Hằng số tốc độ đào thải pha cuối, xác định bằng hồi quy tuyến tính các điểm cuối của ln(C) theo thời gian.",
        "guidance": "Cần tối thiểu 3 điểm nồng độ ở pha thải trừ tuyến tính (không tính Cmax), R² hồi quy nên ≥ 0.85.",
        "short_help": "Hằng số tốc độ đào thải pha cuối (h⁻¹). Xác định bằng hồi quy ln(C) theo thời gian.",
    },
    "auc_0_t": {
        "label": "AUC_0-t (mg·h/L)",
        "name_en": "Area Under Curve to Last Quantifiable Time",
        "unit": "mg·h/L",
        "meaning": "Diện tích dưới đường cong nồng độ - thời gian từ t=0 đến điểm lấy mẫu cuối cùng có nồng độ đo được (t_last).",
        "guidance": "Tính theo quy tắc hình thang tuyến tính/log. Tiêu chí chính trong đánh giá tương đương sinh học.",
        "short_help": "Diện tích dưới đường cong từ 0 đến thời điểm đo cuối cùng t_last (mg·h/L).",
    },
    "pct_auc_extrap": {
        "label": "%AUC ngoại suy (%)",
        "name_en": "Percentage of Extrapolated AUC",
        "unit": "%",
        "meaning": "Tỷ lệ diện tích ngoại suy từ t_last đến vô cùng so với AUC toàn phần: %AUC_extrap = (C_last / λz) / AUC_0-∞ × 100%.",
        "guidance": "Theo hướng dẫn FDA/EMA: %AUC ngoại suy cần < 20% để nghiên cứu PK đạt độ tin cậy chấp nhận được.",
        "short_help": "Tỷ lệ AUC ngoại suy: (C_last/λz)/AUC_0-∞ × 100%. Tiêu chuẩn FDA: cần < 20%.",
    },
    "aumc_0_inf": {
        "label": "AUMC_0-∞ (mg·h²/L)",
        "name_en": "Area Under First Moment Curve",
        "unit": "mg·h²/L",
        "meaning": "Diện tích dưới đường cong mô-men thống kê bậc 1: ∫₀^∞ t·C(t) dt.",
        "guidance": "Dùng để tính thời gian lưu trung bình MRT = AUMC / AUC.",
        "short_help": "Diện tích dưới đường cong tích số thời gian × nồng độ (mg·h²/L). Dùng tính MRT.",
    },
    "mrt_oral": {
        "label": "MRT_oral (h)",
        "name_en": "Mean Residence Time (Oral)",
        "unit": "h",
        "meaning": "Thời gian lưu trung bình của phân tử thuốc trong cơ thể sau khi uống: MRT_oral = AUMC_0-∞ / AUC_0-∞.",
        "guidance": "Bao gồm cả thời gian hòa tan, thời gian hấp thu và thời gian lưu chuyển hệ thống.",
        "short_help": "Thời gian lưu trung bình sau khi uống (h): MRT_oral = AUMC / AUC.",
    },
    "sinh_kha_dung_f": {
        "label": "Sinh khả dụng tuyệt đối F",
        "name_en": "Absolute Bioavailability (F)",
        "unit": "phân số (0 đến 1) hoặc %",
        "meaning": "Tỷ lệ lượng thuốc nguyên vẹn vào được tuần hoàn chung so với đường tiêm tĩnh mạch: F = (AUC_oral/Dose_oral) / (AUC_IV/Dose_IV).",
        "guidance": "F = 1.0 (100%) nghĩa là hấp thu hoàn toàn tương đương tiêm tĩnh mạch.",
        "short_help": "Sinh khả dụng tuyệt đối: F = (AUC_oral/D_oral) / (AUC_IV/D_IV). Tỷ lệ thuốc vào được vòng tuần hoàn.",
    },
    "pct_f_abs": {
        "label": "%F_abs(t) (Chuẩn hóa %)",
        "name_en": "Normalized Cumulative Fraction Absorbed",
        "unit": "% (chuẩn hóa 0 → 100%)",
        "meaning": "Tỷ lệ phần trăm lượng thuốc đã hấp thu tại thời điểm t được chuẩn hóa theo tổng lượng hấp thu tối đa của chính công thức đó: %F_abs(t) = [A_abs(t) / A_abs,∞] × 100%. Do chia cho A_abs,∞ (= F × D_oral) nên đường cong luôn tiệm cận 100% dù sinh khả dụng tuyệt đối F < 1 (khác với %F(t) tính trên liều uống D_oral).",
        "guidance": "Dùng làm trục tung (Y) trong tương quan Mức A (%F_abs theo %F_diss) và kiểm tra tiến độ giải phóng - hấp thu tương đối (0–100%).",
        "short_help": "Phần trăm hấp thu chuẩn hóa [A_abs(t)/A_abs,∞]×100% (tiệm cận 100% ngay cả khi F < 1).",
    },
    "r_in": {
        "label": "R_in(t) (mg/h)",
        "name_en": "In Vivo Absorption Rate",
        "unit": "mg/h",
        "meaning": "Tốc độ hấp thu thuốc thực tế vào tuần hoàn chung tại từng thời điểm: R_in(t) = dA_abs/dt (hoặc (Dose · F_tb / 100) · d(%F_abs)/dt trong tích chập thuận).",
        "guidance": "Tính từ đạo hàm của đường cong lượng hấp thu thực tế A_abs(t) hoặc nghiệm của phương trình giải chập Volterra.",
        "short_help": "Tốc độ hấp thu thực tế vào tuần hoàn chung R_in(t) = dA_abs/dt (mg/h).",
    },
    "a_abs_hieu_chinh": {
        "label": "A_abs(t) hiệu chỉnh (mg)",
        "name_en": "Corrected Cumulative Amount Absorbed",
        "unit": "mg",
        "meaning": "Lượng thuốc thực tế (mg) tích lũy đã hấp thu vào tuần hoàn chung sau hiệu chỉnh (F.A.T., phân bố 2 ngăn hoặc bão hòa Michaelis-Menten), trước khi chuẩn hóa về 100%. Giá trị cuối tiệm cận A_abs,∞ = F × D_oral.",
        "guidance": "Đảm bảo tính đơn điệu không giảm, triệt tiêu sai số trôi dạt ở các mẫu máu cuối và giữ đúng thứ nguyên khối lượng (mg).",
        "short_help": "Lượng thuốc thực tế tích lũy đã qua hiệu chỉnh (mg; tiệm cận F × D_oral).",
    },
    "hieu_chinh_binh_nguyen": {
        "label": "Hiệu chỉnh bình nguyên (mg)",
        "name_en": "Asymptotic Plateau Adjustment",
        "unit": "mg",
        "meaning": "Lượng chênh lệch điều chỉnh để đưa đường cong tích lũy về trạng thái bình nguyên ổn định sau khi quá trình hấp thu sinh học trong đường tiêu hóa đã kết thúc.",
        "guidance": "Giúp triệt tiêu hiện tượng sụt lún hoặc tăng ảo do nhiễu đo lường nồng độ ở pha thải trừ cuối.",
        "short_help": "Lượng điều chỉnh để ổn định trạng thái bình nguyên hấp thu (mg).",
    },
    "v_elim": {
        "label": "Tốc độ thải trừ v_elim (mg/h)",
        "name_en": "Nonlinear Elimination Rate (Michaelis-Menten)",
        "unit": "mg/h",
        "meaning": "Tốc độ đào thải thuốc theo động học bão hòa Michaelis-Menten: v_elim = (Vmax · C) / (Km + C).",
        "guidance": "Thay thế cho tốc độ đào thải bậc 1 tuyến tính k10·Vc·C đối với các thuốc có chuyển hóa bão hòa.",
        "short_help": "Tốc độ thải trừ phi tuyến Michaelis-Menten: (Vmax·C)/(Km+C) (mg/h).",
    },
    "delta_auc_seg": {
        "label": "ΔAUC (mg·h/L)",
        "name_en": "Incremental Trapezoidal AUC Segment",
        "unit": "mg·h/L",
        "meaning": "Diện tích hình thang tuyến tính trên đoạn thời gian [t_{i-1}, t_i]: ΔAUC_i = 0.5·(C_{i-1} + C_i)·(t_i - t_{i-1}).",
        "guidance": "Là đơn vị tích phân cơ bản trong compute_nca_parameters() và các thuật toán giải chập Wagner-Nelson / Loo-Riegelman.",
        "short_help": "Diện tích hình thang từng đoạn thời gian ΔAUC_i (mg·h/L).",
    },
    "k10_auc": {
        "label": "k10 · AUC_0-t (mg/L)",
        "name_en": "Cumulative Eliminated Concentration Equivalent",
        "unit": "mg/L",
        "meaning": "Lượng thuốc đã thải trừ khỏi cơ thể tính đến thời điểm t, quy đổi theo thể tích ngăn trung tâm Vc: k10 · AUC_{0-t} = CL·AUC_{0-t}/Vc.",
        "guidance": "Đại diện cho thành phần thuốc đã thải trừ tích lũy trong phương trình cân bằng khối lượng Wagner-Nelson và Loo-Riegelman.",
        "short_help": "Lượng thuốc thải trừ tích lũy quy đổi về nồng độ Vc: k10·AUC_0-t (mg/L).",
    },
    "c_plus_k10_auc": {
        "label": "C(t) + k10·AUC_0-t",
        "name_en": "Wagner-Nelson Normalized Absorbed Term",
        "unit": "mg/L",
        "meaning": "Tổng nồng độ hiện diện trong ngăn trung tâm C(t) cộng lượng đã thải trừ k10·AUC_{0-t}, bằng A_abs(t)/Vc trong mô hình 1 ngăn.",
        "guidance": "Nhân đại lượng này với Vc cho ra lượng thuốc đã hấp thu A_abs(t) [mg] theo Wagner-Nelson (1963).",
        "short_help": "Biểu thức vế phải Wagner-Nelson: C(t) + k10·AUC_0-t = A_abs(t)/Vc (mg/L).",
    },
    "xp_over_vc": {
        "label": "Xp(t) / Vc (mg/L)",
        "name_en": "Peripheral Compartment Amount Normalized by Vc",
        "unit": "mg/L",
        "meaning": "Lượng thuốc đang phân bố trong ngăn ngoại vi X_p(t) chia cho thể tích ngăn trung tâm V_c, tính theo công thức tích phân chính xác Proost (1985).",
        "guidance": "Là thành phần hiệu chỉnh đặc trưng của Loo-Riegelman (1968) và Modified W-N 2 ngăn giúp loại bỏ sai số ước lượng vọt đầu kỳ.",
        "short_help": "Lượng thuốc tại ngăn ngoại vi chuẩn hóa theo Vc: X_p(t)/Vc (mg/L) theo Proost (1985).",
    },
    "c_plus_xp_plus_k10_auc": {
        "label": "C + Xp/Vc + k10·AUC",
        "name_en": "Loo-Riegelman Total Normalized Absorbed Term",
        "unit": "mg/L",
        "meaning": "Tổng ba thành phần cân bằng khối lượng 2 ngăn: thuốc ở ngăn trung tâm C(t), ở ngăn ngoại vi X_p(t)/Vc và thuốc đã thải trừ k10·AUC_{0-t}.",
        "guidance": "Nhân với Vc thu được lượng thuốc hấp thu tích lũy A_abs(t) chính xác cho thuốc có động học phân bố 2 ngăn.",
        "short_help": "Biểu thức Loo-Riegelman: C(t) + Xp(t)/Vc + k10·AUC_0-t = A_abs(t)/Vc (mg/L).",
    },
    "a_abs_raw": {
        "label": "A_abs ban đầu (mg)",
        "name_en": "Unconstrained Cumulative Amount Absorbed",
        "unit": "mg",
        "meaning": "Lượng thuốc hấp thu tích lũy thô trước khi áp dụng bộ lọc đơn điệu không giảm (maximum accumulate) hoặc khóa bình nguyên F.A.T.",
        "guidance": "Do nhiễu định lượng máu ở pha cuối, A_abs thô có thể sụt giảm nhẹ giữa 2 mốc liên tiếp.",
        "short_help": "Lượng hấp thu tích lũy thô trước khi chuẩn hóa đơn điệu không giảm (mg).",
    },
    "mono_adj": {
        "label": "Điều chỉnh đơn điệu (mg)",
        "name_en": "Monotonicity Enforcement Adjustment",
        "unit": "mg",
        "meaning": "Chênh lệch giữa A_abs(t) đã khóa đơn điệu không giảm (np.maximum.accumulate) và A_abs ban đầu do nhiễu sinh học/định lượng.",
        "guidance": "Nếu cột này lớn bất thường ở nhiều thời điểm liên tiếp, cần kiểm tra lại k10 hoặc xem xét dùng Modified W-N (F.A.T.) / Volterra-Tikhonov.",
        "short_help": "Phần bù giữ cho A_abs(t) đơn điệu không giảm về mặt vật lý (mg).",
    },
    "a_abs_cum": {
        "label": "A_abs(t) (mg)",
        "name_en": "Cumulative Amount Absorbed (A_abs)",
        "unit": "mg",
        "meaning": "Tổng lượng hoạt chất thực tế tích lũy (mg) đã vượt qua niêm mạc tiêu hóa và gan để vào tuần hoàn chung từ t = 0 đến t. Khi hấp thu hoàn tất, A_abs(t) tiệm cận A_abs,∞ = F × D_oral (ví dụ ~85 mg nếu liều 100 mg và F = 0.85).",
        "guidance": "Là cơ sở để tính %F(t) = 100·A_abs(t)/D_oral (tiệm cận F%) và %F_abs(t) = 100·A_abs(t)/A_abs,∞ (tiệm cận 100%).",
        "short_help": "Lượng thuốc thực tế tích lũy vào tuần hoàn chung (mg; tiệm cận F × D_oral).",
    },
    "pct_f_dose": {
        "label": "%F(t) (% Liều)",
        "name_en": "Percent of Oral Dose Absorbed (%F)",
        "unit": "% liều uống",
        "meaning": "Phần trăm liều uống D_oral đã vào được tuần hoàn chung tại thời điểm t: %F(t) = [A_abs(t) / D_oral] × 100%.",
        "guidance": "Khi t → ∞, %F(t) tiệm cận về Sinh khả dụng tuyệt đối F% (ví dụ 85% nếu F = 0.85). Không nhầm với %F_abs(t) tiệm cận 100%.",
        "short_help": "Phần trăm liều uống vào tuần hoàn chung: [A_abs(t)/D_oral]×100% (tiệm cận F%).",
    },
    "xp_adj_mg": {
        "label": "Hiệu chỉnh phân bố Xp (mg)",
        "name_en": "Peripheral Distribution Mass Correction (Vc · Xp/Vc)",
        "unit": "mg",
        "meaning": "Khối lượng thuốc đang lưu giữ tại ngăn ngoại vi tại thời điểm t: X_p(t) = Vc · [X_p(t)/Vc] trong Modified W-N 2 ngăn (Wagner 1974).",
        "guidance": "Phản ánh phần thuốc tạm thời rời máu vào mô mà phương pháp Wagner-Nelson 1 ngăn cổ điển bỏ sót.",
        "short_help": "Lượng thuốc đang phân bố ở ngăn ngoại vi: Xp(t) = Vc·(Xp/Vc) (mg).",
    },
    "cum_elim_mm": {
        "label": "Lượng thải trừ tích lũy (mg)",
        "name_en": "Cumulative Nonlinear Amount Eliminated",
        "unit": "mg",
        "meaning": "Tích phân hình thang tốc độ thải trừ bão hòa Michaelis-Menten theo thời gian: ∫₀^t [Vmax·C(τ)/(Km + C(τ))] dτ.",
        "guidance": "Dùng trong chế độ Modified Wagner-Nelson (Hayashi 2001) cho thuốc có chuyển hóa bão hòa.",
        "short_help": "Tổng lượng thuốc đã thải trừ tích lũy theo động học Michaelis-Menten (mg).",
    },
    "delta_t_step": {
        "label": "Khoảng Δt (h)",
        "name_en": "Sampling Time Interval (Δt)",
        "unit": "h",
        "meaning": "Độ rộng bước thời gian giữa hai mốc lấy mẫu liên tiếp: Δt_j = t_j - t_{j-1}.",
        "guidance": "Nhân với tốc độ bậc thang R_in,j để thu được lượng hấp thu ΔA_j trong khoảng thời gian tương ứng.",
        "short_help": "Khoảng thời gian giữa hai lần lấy mẫu liên tiếp Δt = t_j - t_{j-1} (h).",
    },
    "c_recon_volterra": {
        "label": "C_tái tạo(t) (mg/L)",
        "name_en": "Reconstructed Plasma Concentration (K · r)",
        "unit": "mg/L",
        "meaning": "Nồng độ huyết tương tái tạo ngược từ nghiệm tốc độ hấp thu R_in(t) qua phép tích chập với hạt nhân UIR: C_recon = K · r_stair.",
        "guidance": "So sánh C_tái tạo(t) với C_obs(t): nếu hai cột lệch nhau nhiều khi tăng λ nghĩa là λ đang quá lớn (over-smoothing).",
        "short_help": "Nồng độ tái tạo từ tích chập ngược K·r trong giải chập Volterra-Tikhonov (mg/L).",
    },
    "r_in_stair": {
        "label": "Tốc độ bậc thang R_in (mg/h)",
        "name_en": "Piecewise-Constant Staircase Input Rate",
        "unit": "mg/h",
        "meaning": "Tốc độ hấp thu không đổi trên từng phân đoạn [t_{j-1}, t_j] thu được từ thuật toán bình phương tối thiểu không âm (NNLS) có điều chuẩn Tikhonov.",
        "guidance": "Đảm bảo R_in ≥ 0 tại mọi khoảng thời gian để có ý nghĩa sinh lý.",
        "short_help": "Tốc độ hấp thu bậc thang không âm R_in trên từng đoạn Δt (mg/h).",
    },
    "delta_a_step": {
        "label": "Lượng hấp thu ΔA (mg)",
        "name_en": "Interval Amount Absorbed (R_in · Δt)",
        "unit": "mg",
        "meaning": "Lượng dược chất hấp thu vào tuần hoàn trong khoảng thời gian Δt_j: ΔA_j = R_in,j · Δt_j.",
        "guidance": "Tổng cộng dồn các ΔA_j từ 0 đến t chính là A_abs(t).",
        "short_help": "Lượng thuốc hấp thu trong từng đoạn Δt: ΔA_j = R_in,j·Δt_j (mg).",
    },
    "step_index_i": {
        "label": "Mốc i",
        "name_en": "Sampling Time Index (i)",
        "unit": "số thứ tự",
        "meaning": "Chỉ số thứ tự của điểm thời gian lấy mẫu sau khi đã lọc LLOQ và chèn mốc t = 0 (nếu đường uống có t₀ > 0).",
        "guidance": "Mốc i = 0 tương ứng thời điểm bắt đầu dùng thuốc t = 0.",
        "short_help": "Số thứ tự điểm lấy mẫu trong bảng tích phân hình thang NCA.",
    },
    "ti_ci_prod": {
        "label": "t_i * C_i (mg·h/L)",
        "name_en": "First Moment Integrand (t · C)",
        "unit": "mg·h/L",
        "meaning": "Giá trị hàm dưới dấu tích phân mô-men bậc nhất tại thời điểm t_i, bằng tích số thời gian nhân nồng độ.",
        "guidance": "Hình thang của cột này tạo ra từng phân đoạn ΔAUMC dùng để tính MRT_oral.",
        "short_help": "Tích số t_i × C_i dùng để tính diện tích mô-men bậc nhất AUMC.",
    },
    "d_aumc_seg": {
        "label": "ΔAUMC (t_{i-1}→t_i)",
        "name_en": "Incremental Trapezoidal AUMC Segment",
        "unit": "mg·h²/L",
        "meaning": "Diện tích hình thang mô-men bậc nhất trên đoạn [t_{i-1}, t_i]: ΔAUMC_i = 0.5·(t_{i-1}C_{i-1} + t_i C_i)·Δt_i.",
        "guidance": "Cộng dồn cho ra AUMC_{0-t}, kết hợp ngoại suy đuôi cho AUMC_{0-∞} và MRT_oral.",
        "short_help": "Phân đoạn diện tích mô-men bậc nhất ΔAUMC_i (mg·h²/L).",
    },
    "cum_aumc_seg": {
        "label": "AUMC tích lũy (0→t_i)",
        "name_en": "Cumulative AUMC (0 to t_i)",
        "unit": "mg·h²/L",
        "meaning": "Tổng diện tích dưới đường cong mô-men bậc nhất tích lũy từ t = 0 đến t_i.",
        "guidance": "Tại mốc cuối t_last, giá trị này chính là AUMC_{0-t}.",
        "short_help": "Tổng tích lũy AUMC từ 0 đến mốc thời gian t_i (mg·h²/L).",
    },

    # --- PHÂN HỆ 3: HÒA TAN IN VITRO ---
    "pct_diss": {
        "label": "% Hòa tan (%)",
        "name_en": "Percentage Dissolved (%F_diss)",
        "unit": "% (0 đến 100%)",
        "meaning": "Tỷ lệ phần trăm hoạt chất giải phóng và hòa tan vào môi trường thử nghiệm so với hàm lượng ghi trên nhãn.",
        "guidance": "Đo lường bằng thiết bị thử độ hòa tan chuẩn Dược điển (USP Apparatus 1 hoặc 2).",
        "short_help": "Phần trăm hoạt chất hòa tan vào môi trường in vitro so với hàm lượng nhãn (%).",
    },
    "f_inf": {
        "label": "Độ hòa tan cực đại F_∞ (%)",
        "name_en": "Asymptotic Dissolution Maximum",
        "unit": "%",
        "meaning": "Phần trăm hòa tan tiệm cận tối đa khi thời gian t tiến tới vô cùng.",
        "guidance": "Với dạng giải phóng kéo dài lý tưởng, F_∞ nên đạt xấp xỉ 100%.",
        "short_help": "Phần trăm hòa tan tối đa tiệm cận khi t -> vô cùng (%). Lý tưởng xấp xỉ 100%.",
    },
    "abc_area": {
        "label": "Diện tích phần bù ABC (%·h)",
        "name_en": "Area Between Curves (ABC)",
        "unit": "%·h",
        "meaning": "Diện tích nằm giữa đường hòa tan cực đại F_∞ (hoặc 100%) và đường cong hòa tan thực nghiệm F_diss(t).",
        "guidance": "ABC = ∫₀^∞ [F_∞ - F_diss(t)] dt. Dùng để tính thời gian hòa tan trung bình MDT_vitro.",
        "short_help": "Diện tích phần bù giữa mức cực đại và đường cong hòa tan (%·h). Dùng để tính MDT.",
    },
    "mdt_vitro": {
        "label": "Thời gian hòa tan trung bình MDT_vitro (h)",
        "name_en": "Mean Dissolution Time (MDT)",
        "unit": "h",
        "meaning": "Thời gian hòa tan trung bình: MDT_vitro = ABC / F_∞.",
        "guidance": "Đại diện cho tốc độ giải phóng tổng thể của dạng thuốc, được tự động truyền sang Phân hệ 4 (Tương quan Mức B).",
        "short_help": "Thời gian hòa tan trung bình in vitro (h): MDT = ABC / F_∞. Đại diện tốc độ giải phóng.",
    },
    "mo_hinh_toi_uu": {
        "label": "Mô hình tối ưu (AIC nhỏ nhất)",
        "name_en": "Best Kinetic Model by AIC",
        "unit": "tên mô hình",
        "meaning": "Mô hình động học hòa tan có chỉ số Akaike AIC nhỏ nhất trong 6 mô hình toán học (Weibull, Hill, Wagner, Makoid-Banakar, Korsmeyer-Peppas, Higuchi).",
        "guidance": "Mô hình được hệ thống tự động đề xuất ưu tiên truyền sang Phân hệ 4.",
        "short_help": "Mô hình động học hòa tan có chỉ số AIC nhỏ nhất (khớp tối ưu nhất).",
    },
    "f1_score": {
        "label": "f1 (%)",
        "name_en": "Difference Factor (f1)",
        "unit": "% (0 đến 100%)",
        "meaning": "Hệ số khác biệt hòa tan giữa 2 công thức: f1 = [∑ |R_t - T_t| / ∑ R_t] × 100%.",
        "guidance": "Tiêu chuẩn FDA/EMA: f1 nằm trong khoảng 0 - 15% biểu thị hai đường cong hòa tan tương đồng.",
        "short_help": "Hệ số khác biệt hòa tan: f1 = [∑|Rt - Tt| / ∑Rt] × 100%. Chuẩn FDA: 0 - 15%.",
    },
    "f2_score": {
        "label": "f2",
        "name_en": "Similarity Factor (f2)",
        "unit": "không thứ nguyên (0 đến 100)",
        "meaning": "Hệ số tương đồng hòa tan theo chuẩn US FDA & EMA: f2 = 50·log10{[1 + (1/n)∑(R_t - T_t)²]^(-0.5) × 100}.",
        "guidance": "Tiêu chuẩn FDA/EMA: f2 ≥ 50 (khoảng 50 - 100) kết luận hai cấu hình hòa tan tương đương/tương đồng.",
        "short_help": "Hệ số tương đồng hòa tan FDA/EMA. Chuẩn đạt tương đồng: f2 từ 50 đến 100.",
    },
    "mo_hinh_hoa_tan": {
        "label": "Mô hình Hòa tan",
        "name_en": "Dissolution Kinetic Model",
        "unit": "tên mô hình",
        "meaning": "Tên phương trình động học giải phóng dược chất in vitro được khớp trên dữ liệu thực nghiệm (Weibull, Hill, Wagner, Korsmeyer-Peppas, Higuchi, Makoid-Banakar).",
        "guidance": "Ưu tiên chọn mô hình có chỉ số AIC nhỏ nhất và khớp tốt trên toàn miền thời gian để truyền sang Phân hệ 4.",
        "short_help": "Tên phương trình động học hòa tan in vitro đang đánh giá.",
    },
    "phuong_trinh_khop_diss": {
        "label": "Phương trình khớp",
        "name_en": "Fitted Dissolution Equation",
        "unit": "biểu thức toán học",
        "meaning": "Biểu thức hàm số F_diss(t) cụ thể với các hệ số tối ưu đã ước lượng bằng thuật toán bình phương tối thiểu phi tuyến (curve_fit).",
        "guidance": "Dùng để tái tạo đường cong hòa tan mượt và giải ngược tìm t_vitro(p%) phục vụ Đồ thị Levy ở Phân hệ 4.",
        "short_help": "Phương trình động học F_diss(t) kèm tham số số học đã khớp.",
    },
    "tham_so_uoc_luong_diss": {
        "label": "Tham số ước lượng",
        "name_en": "Estimated Dissolution Parameters",
        "unit": "tùy mô hình",
        "meaning": "Giá trị số học của các tham số động học đặc trưng (như α, β, Tlag của Weibull; t50, γ của Hill; kd của Wagner; k_KP, n của Korsmeyer-Peppas).",
        "guidance": "Các tham số như β (Weibull) hoặc n (Korsmeyer-Peppas) giúp nhận diện cơ chế giải phóng vật lý khỏi dạng bào chế.",
        "short_help": "Bộ giá trị tham số động học ước lượng được của mô hình hòa tan.",
    },
    "khoang_thoi_gian_mdt": {
        "label": "Khoảng thời gian (h)",
        "name_en": "Dissolution Sampling Interval",
        "unit": "h",
        "meaning": "Đoạn thời gian liên tiếp [t_i → t_{i+1}] dùng để tính tích phân hình thang diện tích phần bù ΔABC và mô-men ΔMDT.",
        "guidance": "Tự động chèn mốc t = 0 nếu thời điểm đo đầu tiên > 0 để bảo đảm đủ diện tích đoạn đầu.",
        "short_help": "Khoảng thời gian giữa hai lần lấy mẫu hòa tan liên tiếp (h).",
    },
    "t_tb_mdt": {
        "label": "t_tb (h)",
        "name_en": "Midpoint Sampling Time (t_mid)",
        "unit": "h",
        "meaning": "Trung điểm của khoảng lấy mẫu hòa tan: t_tb,i = 0.5 · (t_i + t_{i+1}).",
        "guidance": "Dùng để nhân với lượng giải phóng tăng thêm ΔF_diss trong phân đoạn nhằm tính mô-men bậc nhất t_tb · ΔF_diss.",
        "short_help": "Thời điểm trung bình của phân đoạn lấy mẫu: t_tb = 0.5·(t_i + t_{i+1}) (h).",
    },
    "delta_f_diss_mdt": {
        "label": "ΔF_diss (%)",
        "name_en": "Incremental Percentage Dissolved (ΔF_diss)",
        "unit": "%",
        "meaning": "Lượng hoạt chất giải phóng thêm trong khoảng thời gian [t_i → t_{i+1}]: ΔF_diss,i = F_diss(t_{i+1}) − F_diss(t_i).",
        "guidance": "Phải không âm (ΔF_diss ≥ 0) để MDT_vitro xác định về mặt vật lý; nếu đường cong sụt giảm, hệ thống sẽ báo NaN.",
        "short_help": "Phần trăm hoạt chất giải phóng tăng thêm trong đoạn thời gian (t_i → t_{i+1}).",
    },
    "moment_seg_mdt": {
        "label": "t_tb · ΔF_diss",
        "name_en": "Incremental Dissolution First Moment",
        "unit": "%·h",
        "meaning": "Đóng góp mô-men thời gian bậc nhất của phân đoạn [t_i → t_{i+1}] vào tử số công thức MDT: t_tb · ΔF_diss.",
        "guidance": "Về mặt toán học, tổng ∑(t_tb · ΔF_diss) trùng khớp với tổng diện tích phần bù ∑ΔABC = ABC.",
        "short_help": "Tích số trung điểm thời gian nhân lượng hòa tan tăng thêm (%·h).",
    },
    "delta_abc_mdt": {
        "label": "ΔABC (%·h)",
        "name_en": "Incremental Area Between Curves (ΔABC)",
        "unit": "%·h",
        "meaning": "Diện tích hình thang phần bù nằm phía trên đường hòa tan tới đường tiệm cận cuối F_last trên đoạn Δt: [F_last − 0.5·(F_i + F_{i+1})] · Δt_i.",
        "guidance": "Tổng ∑ΔABC chính là tổng diện tích phần bù ABC dùng để chia cho F_last ra MDT_vitro.",
        "short_help": "Diện tích phần bù hình thang trên đoạn [t_i, t_{i+1}] (%·h).",
    },
    "cap_cong_thuc_f1f2": {
        "label": "Cặp công thức so sánh",
        "name_en": "Compared Formulation Pair",
        "unit": "tên cặp R vs. T",
        "meaning": "Tên hai công thức hòa tan được ghép cặp để đánh giá mức độ tương đồng hoặc khác biệt bằng hệ số f1 và f2.",
        "guidance": "Với bộ công thức xây dựng IVIVC (A, B, C), cần đánh giá đủ cả 3 cặp (A-B, A-C, B-C).",
        "short_help": "Cặp hai hồ sơ hòa tan đang so sánh chỉ số f1 và f2.",
    },
    "so_moc_thoi_gian_f1f2": {
        "label": "Số mốc thời gian (n)",
        "name_en": "Number of Comparison Timepoints (n)",
        "unit": "điểm",
        "meaning": "Số mốc thời gian có t > 0 được đưa vào công thức f1/f2 sau khi áp dụng quy tắc cắt 85% của FDA/EMA (chỉ lấy tối đa 1 mốc vượt 85%).",
        "guidance": "Hướng dẫn FDA (1997) & EMA (2010) yêu cầu tối thiểu n ≥ 3 mốc thời gian (không tính t = 0) để f2 có giá trị pháp quy.",
        "short_help": "Số mốc thời gian dương (sau cắt 85%) tham gia tính f1 và f2.",
    },
    "chenh_lech_tb_f1f2": {
        "label": "Chênh lệch TB (%)",
        "name_en": "Mean Absolute Dissolution Difference",
        "unit": "%",
        "meaning": "Trung bình cộng độ lệch tuyệt đối |R_t − T_t| trên n mốc thời gian được chọn tính f1/f2.",
        "guidance": "Ngưỡng quy chiếu IVIVC: Chênh lệch TB ≥ 10% (hoặc f2 < 50) chứng tỏ hai công thức có tốc độ giải phóng phân tách đủ rõ rệt.",
        "short_help": "Chênh lệch phần trăm hòa tan trung bình giữa hai công thức trên n mốc (%).",
    },
    "danh_gia_khac_biet_ivivc": {
        "label": "Đánh giá khác biệt cho IVIVC (FDA)",
        "name_en": "IVIVC Formulation Discrimination Check (FDA)",
        "unit": "ĐẠT / CẢNH BÁO",
        "meaning": "Đánh giá xem hai công thức có tốc độ giải phóng đủ khác biệt để xây dựng mô hình IVIVC Mức A hay không (ngược chiều với bài toán tương đồng lô).",
        "guidance": "Trong Phân hệ 3, mục tiêu là phân biệt rõ các công thức Chậm/TB/Nhanh nên ĐẠT khi f2 < 50 hoặc Chênh lệch TB ≥ 10%.",
        "short_help": "Kiểm tra phân tách tốc độ cho IVIVC: ĐẠT khi f2 < 50 (khác biệt rõ rệt).",
    },

    # --- PHÂN HỆ 4: IVIVC MỨC A, B, C, D ---
    "level_a": {
        "label": "Tương quan Mức A (Level A)",
        "name_en": "Point-to-Point Level A Correlation",
        "unit": "% Hấp thu vs % Hòa tan",
        "meaning": "Tương quan điểm - điểm giữa toàn bộ đường cong hòa tan in vitro và đường cong hấp thu in vivo.",
        "guidance": "Mức tương quan cao nhất theo hướng dẫn FDA (1997), cho phép xin miễn thử tương đương sinh học (Biowaiver).",
        "short_help": "Tương quan điểm - điểm Level A (%F_abs theo %F_diss). Mức cao nhất dùng xin Biowaiver.",
    },
    "levy_plot": {
        "label": "Đồ thị Levy (Levy Plot)",
        "name_en": "Levy Time-Scaling Plot",
        "unit": "t_vivo (h) vs t_vitro (h)",
        "meaning": "Đồ thị biểu diễn thời gian in vivo tương ứng với thời gian in vitro tại cùng các phân vị hấp thu/hòa tan (10% - 90%).",
        "guidance": "Dùng để xác định hệ số co giãn thời gian (Time-scaling: t_vivo = a + b·t_vitro), đồng bộ độ trễ sinh lý đường tiêu hóa.",
        "short_help": "Đồ thị đồng bộ thang thời gian: t_vivo = a + b·t_vitro tại các phân vị hấp thu/hòa tan tương ứng.",
    },
    "he_so_goc": {
        "label": "Hệ số góc (Slope)",
        "name_en": "Regression Slope",
        "unit": "không thứ nguyên",
        "meaning": "Độ dốc của đường hồi quy tương quan Mức A (%F_abs = Slope · %F_diss + Intercept).",
        "guidance": "Hệ số góc lý tưởng bằng 1.0 biểu thị tương quan 1:1 hoàn hảo giữa hòa tan và hấp thu.",
        "short_help": "Độ dốc đường hồi quy Level A. Giá trị lý tưởng xấp xỉ 1.0 (tương quan 1:1).",
    },
    "he_so_chan": {
        "label": "Hệ số chặn (Intercept)",
        "name_en": "Regression Intercept",
        "unit": "%",
        "meaning": "Tung độ gốc của đường hồi quy Level A. Biểu thị lượng thuốc hấp thu giả định khi độ hòa tan bằng 0.",
        "guidance": "Giá trị lý tưởng xấp xỉ 0%. Nếu khác 0 đáng kể, có thể do độ trễ sinh lý hoặc hấp thu ban đầu chưa kịp hòa tan.",
        "short_help": "Tung độ gốc đường hồi quy Level A (%). Lý tưởng xấp xỉ 0%.",
    },
    "mat_vivo": {
        "label": "MAT_vivo (h)",
        "name_en": "Mean Absorption Time",
        "unit": "h",
        "meaning": "Thời gian hấp thu trung bình in vivo: MAT_vivo = MRT_oral - MRT_IV.",
        "guidance": "Tham số cốt lõi trong tương quan Mức B: MAT_vivo theo MDT_vitro.",
        "short_help": "Thời gian hấp thu trung bình in vivo: MAT = MRT_oral - MRT_IV (h).",
    },

    # --- PHÂN HỆ 5: THẨM ĐỊNH NỘI & NGOẠI (%PE) ---
    "cmax_obs": {
        "label": "Cmax thực nghiệm (mg/L)",
        "name_en": "Observed Peak Concentration",
        "unit": "mg/L",
        "meaning": "Nồng độ đỉnh huyết tương thực nghiệm đo được trên người tình nguyện.",
        "guidance": "Giá trị chuẩn để so sánh sai số với nồng độ đỉnh dự đoán từ mô hình.",
        "short_help": "Nồng độ đỉnh huyết tương thực nghiệm đo được (mg/L).",
    },
    "cmax_pred": {
        "label": "Cmax dự đoán (mg/L)",
        "name_en": "Predicted Peak Concentration",
        "unit": "mg/L",
        "meaning": "Nồng độ đỉnh huyết tương dự đoán bằng tích chập số học từ dữ liệu hòa tan in vitro qua mô hình IVIVC và hàm UIR.",
        "guidance": "Dùng để tính sai số dự đoán %PE Cmax theo tiêu chuẩn FDA.",
        "short_help": "Nồng độ đỉnh huyết tương dự đoán từ tích chập IVIVC (mg/L).",
    },
    "pe_cmax": {
        "label": "%PE Cmax (%)",
        "name_en": "Prediction Error for Cmax",
        "unit": "%",
        "meaning": "Sai số dự đoán phần trăm đối với nồng độ đỉnh: %PE = |(Cmax_obs - Cmax_pred) / Cmax_obs| × 100%.",
        "guidance": "Tiêu chuẩn FDA (1997): Trung bình %PE Cmax ≤ 10%, và không có công thức đơn lẻ nào vượt quá 15%.",
        "short_help": "Sai số dự đoán phần trăm của Cmax: |(Obs - Pred)/Obs| × 100%. Chuẩn FDA: TB ≤ 10%, cá biệt ≤ 15%.",
    },
    "auc_obs": {
        "label": "AUC0-t thực nghiệm (mg·h/L)",
        "name_en": "Observed Area Under the Curve",
        "unit": "mg·h/L",
        "meaning": "Diện tích dưới đường cong nồng độ thực nghiệm đo được trên người tình nguyện.",
        "guidance": "Giá trị chuẩn để so sánh sai số tiếp xúc toàn thân với giá trị dự đoán.",
        "short_help": "Diện tích dưới đường cong thực nghiệm đo được (mg·h/L).",
    },
    "auc_pred": {
        "label": "AUC0-t dự đoán (mg·h/L)",
        "name_en": "Predicted Area Under the Curve",
        "unit": "mg·h/L",
        "meaning": "Diện tích dưới đường cong dự đoán bằng tích chập số học từ dữ liệu hòa tan in vitro.",
        "guidance": "Dùng để tính sai số dự đoán %PE AUC theo tiêu chuẩn FDA.",
        "short_help": "Diện tích dưới đường cong dự đoán từ tích chập IVIVC (mg·h/L).",
    },
    "pe_auc": {
        "label": "%PE AUC0-t (%)",
        "name_en": "Prediction Error for AUC",
        "unit": "%",
        "meaning": "Sai số dự đoán phần trăm đối với diện tích dưới đường cong: %PE = |(AUC_obs - AUC_pred) / AUC_obs| × 100%.",
        "guidance": "Tiêu chuẩn FDA (1997): Trung bình %PE AUC ≤ 10%, và không có công thức đơn lẻ nào vượt quá 15%.",
        "short_help": "Sai số dự đoán phần trăm của AUC: |(Obs - Pred)/Obs| × 100%. Chuẩn FDA: TB ≤ 10%, cá biệt ≤ 15%.",
    },
    "ket_luan_fda": {
        "label": "Kết luận FDA",
        "name_en": "FDA Regulatory Outcome",
        "unit": "ĐẠT / KHÔNG ĐẠT",
        "meaning": "Kết luận thẩm định theo Hướng dẫn US FDA (1997): ĐẠT (PASS) khi Overall Mean %PE ≤ 10% VÀ mọi công thức đơn lẻ có %PE ≤ 15%.",
        "guidance": "Nếu đạt, mô hình IVIVC Mức A được công nhận có giá trị dự đoán tin cậy và có thể dùng để xin miễn thử tương đương sinh học.",
        "short_help": "Đánh giá theo chuẩn FDA (1997): ĐẠT (PASS) khi TB chung ≤ 10% và từng công thức ≤ 15%.",
    },

    # --- PHÂN HỆ 6: DỰ ĐOÁN & BIÊN HÒA TAN ---
    "cmax_ss": {
        "label": "Cmax,ss (mg/L)",
        "name_en": "Steady-State Peak Concentration",
        "unit": "mg/L",
        "meaning": "Nồng độ đỉnh ở trạng thái ổn định khi dùng đa liều lặp lại theo khoảng cách liều τ.",
        "guidance": "Cần đảm bảo Cmax,ss < MTC (ngưỡng độc tính tối thiểu) để tránh quá liều gây tác dụng phụ.",
        "short_help": "Nồng độ đỉnh ở trạng thái ổn định (mg/L). Phải thấp hơn ngưỡng độc tính MTC.",
    },
    "cmin_ss": {
        "label": "Cmin,ss (mg/L)",
        "name_en": "Steady-State Trough Concentration",
        "unit": "mg/L",
        "meaning": "Nồng độ đáy ngay trước khi dùng liều tiếp theo ở trạng thái ổn định.",
        "guidance": "Cần đảm bảo Cmin,ss > MEC (ngưỡng hiệu quả tối thiểu) để duy trì tác dụng điều trị liên tục.",
        "short_help": "Nồng độ đáy ở trạng thái ổn định (mg/L). Phải cao hơn ngưỡng hiệu quả MEC.",
    },
    "cavg_ss": {
        "label": "Cavg,ss (mg/L)",
        "name_en": "Steady-State Average Concentration",
        "unit": "mg/L",
        "meaning": "Nồng độ trung bình trong một khoảng cách liều τ ở trạng thái ổn định: Cavg,ss = AUC_0-τ / τ.",
        "guidance": "Quyết định mức độ tiếp xúc dược lý trung bình trong suốt liệu trình điều trị.",
        "short_help": "Nồng độ trung bình ở trạng thái ổn định: Cavg,ss = AUC_0-τ / τ (mg/L).",
    },
    "ptf": {
        "label": "PTF (%)",
        "name_en": "Peak-Trough Fluctuation",
        "unit": "%",
        "meaning": "Chỉ số dao động đỉnh - đáy ở trạng thái ổn định: PTF = [(Cmax,ss - Cmin,ss) / Cavg,ss] × 100%.",
        "guidance": "Dạng giải phóng kéo dài lý tưởng cần có PTF nhỏ (thường < 100%) để nồng độ máu dao động êm dịu.",
        "short_help": "Dao động đỉnh - đáy: PTF = [(Cmax,ss - Cmin,ss)/Cavg,ss] × 100%. Càng nhỏ nồng độ càng ổn định.",
    },
    "rac": {
        "label": "Rac",
        "name_en": "Accumulation Ratio",
        "unit": "hệ số tích lũy",
        "meaning": "Tỷ số tích lũy thuốc ở trạng thái ổn định so với liều đầu tiên: Rac = 1 / [1 - exp(-λz·τ)].",
        "guidance": "Phản ánh mức độ tích tụ thuốc trong cơ thể sau nhiều lần dùng liều lặp lại.",
        "short_help": "Hệ số tích lũy thuốc ở trạng thái ổn định: Rac = 1 / [1 - exp(-λz·τ)].",
    },

    # --- PHÂN HỆ 7: VIRTUAL BIOEQUIVALENCE (VBE) ---
    "gmr": {
        "label": "Tỷ số GMR (%)",
        "name_en": "Geometric Mean Ratio (T/R)",
        "unit": "%",
        "meaning": "Tỷ số trung bình hình học giữa Thuốc thử nghiệm (Test) và Thuốc đối chiếu (Reference): GMR = exp(µ_T - µ_R) × 100%.",
        "guidance": "Giá trị lý tưởng xấp xỉ 100.00%. Tiêu chuẩn BE yêu cầu khoảng tin cậy 90% CI của GMR nằm trong giới hạn quy định.",
        "short_help": "Tỷ số trung bình hình học Test/Reference (GMR %). Giá trị lý tưởng xấp xỉ 100%.",
    },
    "ci_90": {
        "label": "Khoảng tin cậy 90% CI",
        "name_en": "90% Confidence Interval",
        "unit": "[Cận dưới % - Cận trên %]",
        "meaning": "Khoảng tin cậy 90% cho tỷ số GMR (tương đương 2 phép kiểm định một phía TOST ở mức α = 0.05).",
        "guidance": "Tiêu chuẩn BE quốc tế (FDA, EMA): Khoảng 90% CI của cả Cmax và AUC phải nằm hoàn toàn trong giới hạn [80.00% - 125.00%]. Với thuốc NTI: [90.00% - 111.11%].",
        "short_help": "Khoảng tin cậy 90% CI của GMR. Chuẩn đạt BE: nằm trọn trong khoảng 80.00% - 125.00%.",
    },
    "iscv": {
        "label": "CV% nội cá thể (ISCV%)",
        "name_en": "Intra-Subject Coefficient of Variation",
        "unit": "%",
        "meaning": "Hệ số biến thiên nồng độ thuốc trong cùng một cá thể giữa các lần dùng thuốc khác nhau.",
        "guidance": "Nếu ISCV > 30%, thuốc được xếp vào nhóm biến thiên cao (HVD) và được phép nới rộng giới hạn BE theo RSABE/ABEL.",
        "short_help": "Hệ số biến thiên nội cá thể (ISCV%). Nếu > 30% là thuốc biến thiên cao (HVD).",
    },
    "p_be": {
        "label": "Xác suất đạt BE P(BE)",
        "name_en": "Probability of Bioequivalence Success",
        "unit": "% (0 đến 100%)",
        "meaning": "Tỷ lệ phần trăm các thử nghiệm lâm sàng ảo đạt tiêu chuẩn tương đương sinh học: P(BE) = (Số thử nghiệm Pass / Tổng số N_trials) × 100%.",
        "guidance": "P(BE) ≥ 80% (hoặc ≥ 90%) là ngưỡng khuyến nghị để tự tin tiến hành thử nghiệm BE thực tế trên người.",
        "short_help": "Xác suất thành công tương đương sinh học qua các thử nghiệm ảo: (Pass / N_trials) × 100%.",
    },
    "thong_so_pk": {
        "label": "Thông số Dược động học Dự đoán",
        "name_en": "Predicted PK Parameter",
        "unit": "tùy thông số",
        "meaning": "Các chỉ tiêu PK chủ yếu (Cmax, Tmax, AUC) dự đoán bằng tích chập số học từ dữ liệu hòa tan.",
        "guidance": "Dùng để so sánh độ tương đồng sinh học với công thức cơ sở.",
        "short_help": "Thông số PK dự đoán từ tích chập số học.",
    },
    "cong_thuc_moi": {
        "label": "Công thức Mới (Dự đoán)",
        "name_en": "New Formulation (Predicted)",
        "unit": "giá trị dự đoán",
        "meaning": "Dự đoán nồng độ và các thông số PK của công thức thử nghiệm mới.",
        "guidance": "Dự đoán từ hồ sơ hòa tan in vitro qua mô hình IVIVC đã thẩm định.",
        "short_help": "Giá trị PK dự đoán của công thức thử nghiệm mới.",
    },
    "cong_thuc_co_so": {
        "label": "Công thức Cơ sở",
        "name_en": "Reference Formulation",
        "unit": "giá trị cơ sở",
        "meaning": "Thông số PK của công thức đối chứng/cơ sở dùng làm mốc so sánh trực quan.",
        "guidance": "Thường là công thức đã thẩm định trong mô hình IVIVC.",
        "short_help": "Giá trị PK của công thức cơ sở/đối chứng.",
    },
    "thong_so_ss": {
        "label": "Thông số Trạng thái Cân bằng (Steady-State)",
        "name_en": "Steady-State PK Parameter",
        "unit": "tùy thông số",
        "meaning": "Các chỉ số PK mô phỏng khi thuốc đã đạt nồng độ ổn định sau nhiều liều lặp lại theo nguyên lý chồng chất.",
        "guidance": "Đánh giá cửa sổ điều trị (MEC - MTC) và mức độ tích lũy.",
        "short_help": "Thông số PK mô phỏng ở trạng thái ổn định đa liều.",
    },
    "gia_tri": {
        "label": "Giá trị",
        "name_en": "Value",
        "unit": "tùy chỉ tiêu",
        "meaning": "Giá trị số liệu tính toán hoặc đo lường được.",
        "guidance": "So sánh với khoảng trị liệu hoặc tiêu chuẩn kiểm nghiệm.",
        "short_help": "Giá trị tính toán của thông số.",
    },
    "don_vi": {
        "label": "Đơn vị",
        "name_en": "Unit",
        "unit": "đơn vị đo",
        "meaning": "Đơn vị đo lường tương ứng của thông số.",
        "guidance": "Quy chuẩn theo hệ SI hoặc dược điển (mg, mg/L, h, %...).",
        "short_help": "Đơn vị đo của thông số.",
    },
    "bien_tieu_chuan": {
        "label": "Biên Tiêu chuẩn Hòa tan",
        "name_en": "Dissolution Specification Limits",
        "unit": "Biên trên / Biên dưới / Đích",
        "meaning": "Khoảng dung sai hòa tan in vitro cho phép đối với lô sản xuất nhằm đảm bảo chất lượng sinh học.",
        "guidance": "Theo FDA (1997): Chênh lệch Cmax và AUC dự đoán giữa 2 biên trên/dưới không vượt quá 20%.",
        "short_help": "Biên tiêu chuẩn hòa tan cho phép theo FDA (chênh lệch PK ≤ 20%).",
    },
    "ty_so_cmax_dich": {
        "label": "Tỷ số Cmax so với Đích (%)",
        "name_en": "Ratio of Cmax to Target (%)",
        "unit": "%",
        "meaning": "Tỷ lệ phần trăm nồng độ đỉnh dự đoán của biên hòa tan so với công thức đích.",
        "guidance": "Theo FDA: dao động không vượt quá ±10% (hoặc biên trên - biên dưới ≤ 20%).",
        "short_help": "Tỷ số Cmax so với đích (%). Chênh lệch trên-dưới theo FDA ≤ 20%.",
    },
    "ty_so_auc_dich": {
        "label": "Tỷ số AUC so với Đích (%)",
        "name_en": "Ratio of AUC to Target (%)",
        "unit": "%",
        "meaning": "Tỷ lệ phần trăm diện tích dưới đường cong dự đoán của biên hòa tan so với công thức đích.",
        "guidance": "Theo FDA: dao động không vượt quá ±10% (hoặc biên trên - biên dưới ≤ 20%).",
        "short_help": "Tỷ số AUC so với đích (%). Chênh lệch trên-dưới theo FDA ≤ 20%.",
    },
    "subject_id": {
        "label": "Mã cá thể (Subject)",
        "name_en": "Subject ID",
        "unit": "STT",
        "meaning": "Mã số định danh của người tình nguyện ảo trong thử nghiệm lâm sàng.",
        "guidance": "Số lượng cá thể N thường từ 18 - 36 tùy vào độ biến thiên ISCV.",
        "short_help": "Mã định danh cá thể ảo trong thử nghiệm.",
    },
    "sequence": {
        "label": "Trình tự (Sequence)",
        "name_en": "Sequence (TR / RT)",
        "unit": "nhóm trình tự",
        "meaning": "Thứ tự dùng thuốc trong thiết kế chéo: TR (Test trước, Ref sau) hoặc RT (Ref trước, Test sau).",
        "guidance": "Cần phân bổ ngẫu nhiên và cân bằng số đối tượng giữa 2 chuỗi.",
        "short_help": "Trình tự dùng thuốc chéo đôi ngẫu nhiên (TR hoặc RT).",
    },
    "period": {
        "label": "Thời kỳ (Period)",
        "name_en": "Study Period",
        "unit": "giai đoạn (1, 2)",
        "meaning": "Đợt dùng thuốc thử nghiệm tương đương sinh học (Period 1 và Period 2), cách nhau thời gian rửa giải (Washout).",
        "guidance": "Washout cần kéo dài tối thiểu 5-7 lần thời gian bán thải t1/2.",
        "short_help": "Thời kỳ nghiên cứu (Period 1 hoặc Period 2), cách nhau thời gian washout.",
    },
    "treatment": {
        "label": "Thuốc dùng (Treatment)",
        "name_en": "Treatment (Test / Reference)",
        "unit": "T hoặc R",
        "meaning": "Chế phẩm thuốc dùng trong thời kỳ tương ứng: Test (T - thuốc thử) hoặc Reference (R - thuốc đối chứng).",
        "guidance": "Dùng để so sánh trực tiếp sinh khả dụng giữa 2 chế phẩm.",
        "short_help": "Chế phẩm nghiên cứu: T (Test - thuốc thử) hoặc R (Ref - đối chứng).",
    },
    "power_be": {
        "label": "Độ mạnh thống kê (Power %)",
        "name_en": "Statistical Power",
        "unit": "% (0 đến 100%)",
        "meaning": "Xác suất bác bỏ chính xác giả thuyết H0 khi hai thuốc thực sự tương đương sinh học (1 - β).",
        "guidance": "FDA/EMA yêu cầu thiết kế thử nghiệm có Power ≥ 80% (ưu tiên ≥ 90%).",
        "short_help": "Độ mạnh thử nghiệm (Power %). Yêu cầu tiêu chuẩn ≥ 80%.",
    },
    "be_conclusion": {
        "label": "Kết luận BE",
        "name_en": "Bioequivalence Conclusion",
        "unit": "ĐẠT / KHÔNG ĐẠT",
        "meaning": "Kết luận cuối cùng về tương đương sinh học theo tiêu chuẩn cơ quan quản lý (FDA, EMA, WHO).",
        "guidance": "ĐẠT (PASS) khi khoảng 90% CI của cả Cmax và AUC nằm hoàn toàn trong giới hạn quy định.",
        "short_help": "Kết luận tương đương sinh học: ĐẠT (PASS) khi 90% CI của Cmax & AUC nằm trong giới hạn.",
    },

    # --- BỔ SUNG: BẢNG HÒA TAN SO SÁNH, VBE & THỐNG KÊ ANOVA ---
    "r_mean": {
        "label": "R Mean (%)",
        "name_en": "Reference Mean Dissolved (%)",
        "unit": "%",
        "meaning": "Phần trăm giải phóng trung bình của thuốc đối chứng (Reference) tại thời điểm thử nghiệm.",
        "guidance": "Tính từ ít nhất 12 đơn vị thuốc (n ≥ 12) theo khuyến cáo US FDA và EMA.",
        "short_help": "Phần trăm hòa tan trung bình của thuốc đối chứng R (%).",
    },
    "t_mean": {
        "label": "T Mean (%)",
        "name_en": "Test Mean Dissolved (%)",
        "unit": "%",
        "meaning": "Phần trăm giải phóng trung bình của thuốc thử nghiệm (Test) tại thời điểm thử nghiệm.",
        "guidance": "Tính từ ít nhất 12 đơn vị thuốc (n ≥ 12) theo khuyến cáo US FDA và EMA.",
        "short_help": "Phần trăm hòa tan trung bình của thuốc thử nghiệm T (%).",
    },
    "r_cv": {
        "label": "R CV (%)",
        "name_en": "Reference Coefficient of Variation (%)",
        "unit": "%",
        "meaning": "Hệ số biến thiên phần trăm giữa các đơn vị đo của thuốc đối chứng R: CV% = (SD / Mean) × 100%.",
        "guidance": "Tiêu chuẩn US FDA / EMA: Mốc thời gian đầu tiên (≤ 15 phút) CV% ≤ 20%; các mốc tiếp theo CV% ≤ 10%. Nếu vượt ngưỡng, cần dùng f2 Bootstrap.",
        "short_help": "Hệ số biến thiên hòa tan của R (%). Tiêu chuẩn: mốc đầu ≤ 20%, mốc sau ≤ 10%.",
    },
    "t_cv": {
        "label": "T CV (%)",
        "name_en": "Test Coefficient of Variation (%)",
        "unit": "%",
        "meaning": "Hệ số biến thiên phần trăm giữa các đơn vị đo của thuốc thử nghiệm T: CV% = (SD / Mean) × 100%.",
        "guidance": "Tiêu chuẩn US FDA / EMA: Mốc thời gian đầu tiên (≤ 15 phút) CV% ≤ 20%; các mốc tiếp theo CV% ≤ 10%. Nếu vượt ngưỡng, cần dùng f2 Bootstrap.",
        "short_help": "Hệ số biến thiên hòa tan của T (%). Tiêu chuẩn: mốc đầu ≤ 20%, mốc sau ≤ 10%.",
    },
    "r_n": {
        "label": "R n",
        "name_en": "Number of Reference Units (n_R)",
        "unit": "viên (đơn vị)",
        "meaning": "Số lượng đơn vị phân liều thuốc đối chứng (Reference) được lấy mẫu thử nghiệm tại thời điểm t.",
        "guidance": "Quy định US FDA / EMA: Tối thiểu 12 viên/đơn vị phân liều (n ≥ 12) để phép so sánh f1/f2 có ý nghĩa.",
        "short_help": "Số đơn vị thử thuốc đối chứng R (tiêu chuẩn n ≥ 12).",
    },
    "t_n": {
        "label": "T n",
        "name_en": "Number of Test Units (n_T)",
        "unit": "viên (đơn vị)",
        "meaning": "Số lượng đơn vị phân liều thuốc thử nghiệm (Test) được lấy mẫu thử nghiệm tại thời điểm t.",
        "guidance": "Quy định US FDA / EMA: Tối thiểu 12 viên/đơn vị phân liều (n ≥ 12) để phép so sánh f1/f2 có ý nghĩa.",
        "short_help": "Số đơn vị thử thuốc thử nghiệm T (tiêu chuẩn n ≥ 12).",
    },
    "r_sd": {
        "label": "R SD (%)",
        "name_en": "Reference Standard Deviation (%)",
        "unit": "%",
        "meaning": "Độ lệch chuẩn giải phóng thuốc giữa các đơn vị thử của thuốc đối chứng R: SD = Mean × CV% / 100.",
        "guidance": "Phản ánh độ phân tán giữa các viên thử nghiệm của thuốc đối chứng.",
        "short_help": "Độ lệch chuẩn hòa tan của thuốc đối chứng R (%).",
    },
    "t_sd": {
        "label": "T SD (%)",
        "name_en": "Test Standard Deviation (%)",
        "unit": "%",
        "meaning": "Độ lệch chuẩn giải phóng thuốc giữa các đơn vị thử của thuốc thử nghiệm T: SD = Mean × CV% / 100.",
        "guidance": "Phản ánh độ phân tán giữa các viên thử nghiệm của thuốc thử nghiệm.",
        "short_help": "Độ lệch chuẩn hòa tan của thuốc thử nghiệm T (%).",
    },
    "r_se": {
        "label": "R SE (%)",
        "name_en": "Reference Standard Error (%)",
        "unit": "%",
        "meaning": "Sai số chuẩn của giá trị trung bình thuốc đối chứng: SE = SD / √n.",
        "guidance": "Dùng để vẽ thanh sai số (error bar) phản ánh độ chụm của ước lượng trung bình.",
        "short_help": "Sai số chuẩn của giá trị trung bình thuốc đối chứng (SE = SD / √n).",
    },
    "t_se": {
        "label": "T SE (%)",
        "name_en": "Test Standard Error (%)",
        "unit": "%",
        "meaning": "Sai số chuẩn của giá trị trung bình thuốc thử nghiệm: SE = SD / √n.",
        "guidance": "Dùng để vẽ thanh sai số (error bar) phản ánh độ chụm của ước lượng trung bình.",
        "short_help": "Sai số chuẩn của giá trị trung bình thuốc thử nghiệm (SE = SD / √n).",
    },
    "diff_rt": {
        "label": "|Rt - Tt| (%)",
        "name_en": "Absolute Dissolution Difference |Rt - Tt| (%)",
        "unit": "%",
        "meaning": "Độ lệch tuyệt đối về phần trăm giải phóng giữa thuốc đối chứng (R) và thuốc thử nghiệm (T) tại thời điểm t: |R(t) - T(t)|.",
        "guidance": "Phản ánh độ chênh lệch hòa tan thực tế tại từng mốc thời gian.",
        "short_help": "Chênh lệch tuyệt đối về % hòa tan giữa R và T tại mốc t.",
    },
    "sq_diff_rt": {
        "label": "(Rt - Tt)²",
        "name_en": "Squared Dissolution Difference (Rt - Tt)²",
        "unit": "%²",
        "meaning": "Bình phương độ lệch phần trăm hòa tan giữa R và T: [R(t) - T(t)]².",
        "guidance": "Dùng để tính tổng bình phương sai số trong công thức tính hệ số tương đồng f2.",
        "short_help": "Bình phương chênh lệch hòa tan giữa R và T, phục vụ tính f2.",
    },
    "selected_f1f2": {
        "label": "Được chọn tính f1/f2",
        "name_en": "Selected for f1/f2 Calculation",
        "unit": "Có / Không",
        "meaning": "Trạng thái mốc thời gian có được đưa vào công thức tính hệ số khác biệt f1 và tương đồng f2 hay không.",
        "guidance": "Quy tắc FDA / EMA: Chỉ lấy tối đa 1 mốc sau khi cả hai thuốc đạt mức hòa tan ≥ 85%. Các mốc sau đó bị loại bỏ để tránh làm sai lệch hệ số f2.",
        "short_help": "Trạng thái chọn mốc tính f1/f2 (chỉ lấy tối đa 1 mốc sau khi đạt ≥ 85%).",
    },
    "tieu_chi_phap_quy": {
        "label": "Tiêu chí Pháp quy",
        "name_en": "Regulatory Checklist Criterion",
        "unit": "tiêu chí",
        "meaning": "Danh mục các điều kiện kiểm tra bắt buộc theo hướng dẫn tương đương sinh học in vitro của US FDA và EMA.",
        "guidance": "Bao gồm số mốc thời gian (n ≥ 3), cỡ mẫu (n ≥ 12), giới hạn biến thiên CV% (≤ 20% và ≤ 10%), và ngưỡng f2 ≥ 50.",
        "short_help": "Tiêu chí kiểm tra điều kiện áp dụng f1/f2 theo quy định FDA/EMA.",
    },
    "gia_tri_thuc_te": {
        "label": "Giá trị Thực tế",
        "name_en": "Observed Value / Study Data",
        "unit": "tùy tiêu chí",
        "meaning": "Giá trị thực tế quan sát được hoặc tính toán từ tập dữ liệu thử nghiệm.",
        "guidance": "Dùng để đối chiếu trực tiếp với các ngưỡng tiêu chuẩn của cơ quan quản lý dược.",
        "short_help": "Giá trị thực tế tính từ dữ liệu để đối chiếu với tiêu chuẩn pháp quy.",
    },
    "trang_thai_phap_quy": {
        "label": "Trạng thái",
        "name_en": "Compliance Assessment Status",
        "unit": "ĐẠT / VƯỢT NGƯỠNG / VI PHẠM",
        "meaning": "Kết quả đánh giá tuân thủ quy chế đối với tiêu chí pháp quy tương ứng.",
        "guidance": "Nếu tất cả tiêu chí đều ĐẠT, hệ số f2 thông thường là hợp lệ. Nếu vượt ngưỡng CV%, quy chế FDA/EMA khuyến cáo dùng Bootstrap f2.",
        "short_help": "Trạng thái thẩm định: ĐẠT, VƯỢT NGƯỠNG hoặc VI PHẠM.",
    },
    "nguon_bien_thien": {
        "label": "Nguồn biến thiên",
        "name_en": "Source of Variation (ANOVA)",
        "unit": "nguồn phương sai",
        "meaning": "Các nhân tố gây ra sự biến thiên nồng độ trong mô hình phân tích ANOVA cho thiết kế chéo 2×2.",
        "guidance": "Bao gồm Sequence (Trình tự), Subject(Sequence) (Cá thể trong trình tự), Period (Thời kỳ), và Treatment (Thuốc).",
        "short_help": "Nguồn biến thiên trong mô hình ANOVA thiết kế chéo 2×2.",
    },
    "bac_tu_do": {
        "label": "Bậc tự do (DF)",
        "name_en": "Degrees of Freedom (DF)",
        "unit": "bậc tự do",
        "meaning": "Số lượng giá trị độc lập có thể tự do biến thiên trong phép ước lượng thống kê.",
        "guidance": "Quyết định hình dạng phân phối kiểm định F và t trong suy luận thống kê.",
        "short_help": "Bậc tự do thống kê (DF).",
    },
    "tong_binh_phuong": {
        "label": "Tổng bình phương (SS)",
        "name_en": "Sum of Squares (SS)",
        "unit": "tùy thang đo",
        "meaning": "Tổng độ lệch bình phương quy cho nhân tố tương ứng: SS = ∑ (y - y_mean)².",
        "guidance": "Thành phần phân rã phương sai trong bảng ANOVA.",
        "short_help": "Tổng bình phương sai số của nhân tố biến thiên (SS).",
    },
    "trung_binh_binh_phuong": {
        "label": "Trung bình bình phương (MS)",
        "name_en": "Mean Square (MS)",
        "unit": "SS/DF",
        "meaning": "Phương sai ước lượng của nguồn biến thiên: MS = SS / DF. Trong đó MS_error chính là phương sai phần dư nội cá thể s²_intra.",
        "guidance": "MS_error là đại lượng cốt lõi để tính ISCV% và khoảng tin cậy 90% CI cho tỷ số GMR.",
        "short_help": "Phương sai ước lượng (MS = SS / DF). MS_error dùng tính phương sai nội cá thể.",
    },
    "gia_tri_f": {
        "label": "Giá trị F",
        "name_en": "F-Statistic",
        "unit": "tỷ số F",
        "meaning": "Tỷ số kiểm định Fisher giữa MS của nhân tố và MS của sai số.",
        "guidance": "Dùng để kiểm tra ý nghĩa thống kê của hiệu ứng Trình tự, Thời kỳ và Thuốc.",
        "short_help": "Thống kê F-test kiểm định ý nghĩa của nhân tố biến thiên.",
    },
    "p_value": {
        "label": "p-value",
        "name_en": "p-value (Significance Level)",
        "unit": "xác suất (0 đến 1)",
        "meaning": "Mức ý nghĩa thống kê của giả thuyết kiểm định.",
        "guidance": "Nếu p < 0.05: hiệu ứng có ý nghĩa thống kê ở mức α = 5%.",
        "short_help": "Mức ý nghĩa p-value. Nhỏ hơn 0.05 chứng tỏ hiệu ứng có ý nghĩa thống kê.",
    },
    "chi_tieu_pk": {
        "label": "Chỉ tiêu PK",
        "name_en": "PK Endpoint / Parameter",
        "unit": "tùy chỉ tiêu",
        "meaning": "Các thông số sơ cấp dùng để đánh giá tương đương sinh học (thường là Cmax, AUC0-t, AUC0-inf).",
        "guidance": "Cả Cmax và AUC đều bắt buộc phải đạt tiêu chuẩn tương đương sinh học.",
        "short_help": "Thông số PK chính (Cmax, AUC) trong đánh giá tương đương sinh học.",
    },
    "thuoc_doi_chieu": {
        "label": "Thuốc Đối chiếu (R)",
        "name_en": "Reference Product (R)",
        "unit": "giá trị R",
        "meaning": "Giá trị nồng độ hoặc thông số PK trung bình của thuốc đối chứng (thường là biệt dược gốc Innovator).",
        "guidance": "Là chuẩn đối sánh quy chuẩn sinh khả dụng.",
        "short_help": "Giá trị của thuốc đối chứng R.",
    },
    "thuoc_thu_nghiem": {
        "label": "Thuốc Thử nghiệm (T)",
        "name_en": "Test Product (T)",
        "unit": "giá trị T",
        "meaning": "Giá trị nồng độ hoặc thông số PK trung bình của thuốc thử nghiệm (thuốc generic đang nghiên cứu).",
        "guidance": "Cần chứng minh tương đương sinh học so với Reference.",
        "short_help": "Giá trị của thuốc generic thử nghiệm T.",
    },
    "ty_so_tr": {
        "label": "Tỷ số T/R (%)",
        "name_en": "Point Estimate T/R Ratio (%)",
        "unit": "%",
        "meaning": "Tỷ số điểm ước lượng phần trăm giữa thuốc thử và thuốc đối chứng: (T / R) × 100%.",
        "guidance": "Mục tiêu tối ưu là xấp xỉ 100.00%.",
        "short_help": "Tỷ số điểm Test / Reference (%).",
    },
    "ci_90_lower": {
        "label": "90% CI Dưới (%)",
        "name_en": "90% CI Lower Bound (%)",
        "unit": "%",
        "meaning": "Cận dưới của khoảng tin cậy 90% cho tỷ số trung bình hình học GMR.",
        "guidance": "Yêu cầu FDA/EMA: Cận dưới ≥ 80.00% (hoặc ≥ 90.00% với thuốc khoảng điều trị hẹp NTI).",
        "short_help": "Cận dưới 90% CI (yêu cầu ≥ 80.00%).",
    },
    "ci_90_upper": {
        "label": "90% CI Trên (%)",
        "name_en": "90% CI Upper Bound (%)",
        "unit": "%",
        "meaning": "Cận trên của khoảng tin cậy 90% cho tỷ số trung bình hình học GMR.",
        "guidance": "Yêu cầu FDA/EMA: Cận trên ≤ 125.00% (hoặc ≤ 111.11% với thuốc khoảng điều trị hẹp NTI).",
        "short_help": "Cận trên 90% CI (yêu cầu ≤ 125.00%).",
    },
    "rmse": {
        "label": "RMSE",
        "name_en": "Root Mean Squared Error",
        "unit": "tùy chỉ tiêu",
        "meaning": "Căn bậc hai của sai số bình phương trung bình giữa giá trị thực tế và dự đoán mô hình: RMSE = √(WSS / N).",
        "guidance": "Càng nhỏ mô hình càng khớp chính xác với dữ liệu thực nghiệm.",
        "short_help": "Căn sai số bình phương trung bình (RMSE). Càng nhỏ càng tốt.",
    },
    "c_obs_oral": {
        "label": "C_obs(t) (mg/L)",
        "name_en": "Observed Oral Plasma Concentration",
        "unit": "mg/L",
        "meaning": "Nồng độ thuốc trong huyết tương đo được thực nghiệm tại từng thời điểm sau khi uống công thức thử nghiệm, dùng làm vế trái để giải phương trình tích chập Volterra hoặc đối chiếu tái tạo.",
        "guidance": "Dùng trực tiếp đối chiếu với C_tái tạo(t) nhằm kiểm tra mức độ làm mượt (Tikhonov λ) có bị over-smoothing ở vùng đỉnh Cmax hay không.",
        "short_help": "Nồng độ huyết tương thực nghiệm của công thức đường uống tại thời điểm t (mg/L).",
    },
    "c_plasma_t": {
        "label": "C(t) (mg/L)",
        "name_en": "Plasma Concentration at Time t",
        "unit": "mg/L",
        "meaning": "Nồng độ thuốc trong huyết tương (khoang trung tâm) tại thời điểm t dùng làm thành phần tức thời C(t) trong phương trình cân bằng khối lượng Wagner-Nelson / Loo-Riegelman.",
        "guidance": "Cộng cùng thành phần tích lũy thải trừ k10·AUC_0-t (và Xp/Vc nếu là 2 ngăn) rồi nhân Vc (hoặc Vd) để thu được A_abs(t).",
        "short_help": "Nồng độ thuốc trong huyết tương tại thời điểm t (mg/L) dùng trong tính giải chập.",
    },
    "levy_pct_target": {
        "label": "Mức phần trăm (%)",
        "name_en": "Levy Target Percentage Level",
        "unit": "%",
        "meaning": "Mức phần trăm giải phóng/hấp thu mục tiêu (ví dụ 10%, 20%, ..., 90%) được dùng làm mốc tham chiếu chung để nội suy đồng thời cặp thời gian t_vitro và t_vivo trên Đồ thị Levy.",
        "guidance": "Chọn các mức phân vị nằm trong miền quan sát được của cả hồ sơ hòa tan và hồ sơ hấp thu để tránh ngoại suy sai lệch.",
        "short_help": "Mức phân vị phần trăm mục tiêu (%) dùng để ghép cặp (t_vitro, t_vivo) trên Đồ thị Levy.",
    },
    "levy_pct_num": {
        "label": "Phần trăm số (%)",
        "name_en": "Numeric Fraction Value (%)",
        "unit": "%",
        "meaning": "Giá trị số thực của phân vị phần trăm giải phóng/hấp thu (ví dụ 10.0, 20.0, ..., 90.0) dùng làm trục X/Y phục vụ nội suy và tính toán tuyến tính trong bảng Levy.",
        "guidance": "Tương ứng giá trị số của cột Mức phần trăm (%) để tính tỷ số thời gian và độ trễ.",
        "short_help": "Giá trị số của mốc phần trăm (%) phục vụ nội suy thời gian trên Đồ thị Levy.",
    },
    "levy_extrap_flag": {
        "label": "Ngoại suy thời gian in vitro",
        "name_en": "In Vitro Time Extrapolation Flag",
        "unit": "True / False",
        "meaning": "Cờ cảnh báo cho biết thời điểm t_vitro nội suy tại mức phân vị tương ứng có nằm ngoài khoảng thời gian lấy mẫu hòa tan in vitro thực nghiệm hay không.",
        "guidance": "Ưu tiên các phân vị có giá trị False (nội suy bên trong khoảng đo thực nghiệm) để phương trình co giãn thời gian Levy giữ được độ tin cậy cao.",
        "short_help": "Cho biết mốc t_vitro suy ra có bị ngoại suy ra ngoài khoảng thời gian đo thực nghiệm hay không.",
    },
    "t_vitro_levy": {
        "label": "t_vitro (h)",
        "name_en": "In Vitro Time to Reach Target %",
        "unit": "h",
        "meaning": "Thời gian thử hòa tan in vitro (h) cần thiết để chế phẩm đạt tới cùng mức phân vị phần trăm giải phóng mục tiêu (%F_diss = Mức %).",
        "guidance": "Đóng vai trò biến độc lập (trục X) trong hồi quy Đồ thị Levy tuyến tính t_vivo = a + b·t_vitro.",
        "short_help": "Thời gian hòa tan in vitro cần để đạt cùng phân vị phần trăm (%) trên Đồ thị Levy (h).",
    },
    "t_vivo_levy": {
        "label": "t_vivo (h)",
        "name_en": "In Vivo Time to Reach Target %",
        "unit": "h",
        "meaning": "Thời gian in vivo (h) cần thiết để đạt tới cùng mức phân vị hấp thu chuẩn hóa (%F_abs = Mức %) sau khi dùng thuốc đường uống.",
        "guidance": "Đóng vai trò biến phụ thuộc (trục Y) trong hồi quy Đồ thị Levy; chênh lệch với t_vitro phản ánh sự khác biệt tốc độ và thời gian trễ sinh lý.",
        "short_help": "Thời gian hấp thu in vivo cần để đạt cùng phân vị phần trăm (%) trên Đồ thị Levy (h).",
    },
    "levy_time_ratio": {
        "label": "Tỷ số t_vivo / t_vitro",
        "name_en": "In Vivo to In Vitro Time Scaling Ratio",
        "unit": "không thứ nguyên",
        "meaning": "Tỷ số giữa thời gian hấp thu in vivo và thời gian hòa tan in vitro tại cùng một phân vị phần trăm: t_vivo / t_vitro.",
        "guidance": "Nếu tỷ số này xấp xỉ hằng số (ví dụ ~1.8–2.2) qua các mức phần trăm, mô hình co giãn thời gian Levy tuyến tính mô tả rất tốt mối liên hệ giữa in vitro và in vivo.",
        "short_help": "Tỷ số co giãn thời gian t_vivo / t_vitro tại cùng mức phần trăm giải phóng/hấp thu.",
    },
    "t_vivo_step": {
        "label": "t_vivo lấy mẫu (h)",
        "name_en": "In Vivo Sampling Time",
        "unit": "h",
        "meaning": "Thời điểm lấy mẫu huyết tương in vivo thực tế (h) tại đó các giá trị dự đoán tích chập thuận được trích xuất để đối chiếu từng bước.",
        "guidance": "Dùng để đối chiếu trực tiếp nồng độ dự đoán C_pred(t) với dữ liệu quan sát C_obs(t) tại cùng thời điểm lấy máu.",
        "short_help": "Thời điểm lấy mẫu in vivo thực tế tại từng dòng kiểm chứng (h).",
    },
    "t_vitro_scaled": {
        "label": "t_vitro quy đổi (h)",
        "name_en": "Levy-Scaled In Vitro Time",
        "unit": "h",
        "meaning": "Thời gian hòa tan in vitro tương đương sau khi ánh xạ ngược từ thời điểm t_vivo bằng hàm co giãn Levy: t_vitro* = max(0, g_Levy(t_vivo)).",
        "guidance": "Nếu không bật Levy time-scaling thì t_vitro quy đổi = t_vivo. Nếu t_vitro* vượt quá điểm đo hòa tan cuối cùng thì phần %F_diss dùng mô hình hòa tan hoặc kẹp cận.",
        "short_help": "Thời gian hòa tan in vitro tương ứng sau ánh xạ Levy từ t_vivo (h).",
    },
    "pct_diss_scaled": {
        "label": "%F_diss(t_vitro) (%)",
        "name_en": "Dissolved Percentage at Scaled In Vitro Time",
        "unit": "% (0 → 100%)",
        "meaning": "Phần trăm hoạt chất hòa tan in vitro (%) tại thời điểm t_vitro quy đổi, thu được từ đường cong hòa tan thực nghiệm hoặc mô hình hóa tan đã khớp.",
        "guidance": "Là đầu vào X cho phương trình tương quan Mức A để tính ra %F_abs,pred(t_vivo).",
        "short_help": "Phần trăm hòa tan in vitro (%) tại mốc t_vitro quy đổi làm đầu vào cho mô hình Mức A.",
    },
    "pct_f_abs_pred": {
        "label": "%F_abs,pred(t_vivo) (%)",
        "name_en": "Predicted Fraction Absorbed (%F_abs or %F Dose Fraction)",
        "unit": "%",
        "meaning": "Phần trăm hấp thu in vivo dự đoán bởi mô hình Mức A từ %F_diss(t_vitro) (ràng buộc xuất phát từ 0 và đơn điệu không giảm). Ở chế độ mặc định đây là %F_abs chuẩn hóa (tiệm cận 100%, sẽ nhân thêm F_tb khi quy đổi sang mg); nếu Phân hệ 4 đang bật chế độ '%F(t) (% Liều) + T_cutoff', cột này phản ánh trực tiếp %F,pred(t) tính theo phần trăm liều uống (tiệm cận 100 × F_pred).",
        "guidance": "Ở chế độ chuẩn hóa: A_abs,pred(t) = Dose × F_tb × %F_abs,pred(t) / 100. Ở chế độ %F(t) + T_cutoff: A_abs,pred(t) = Dose × %F,pred(t) / 100 (không nhân lặp F_tb).",
        "short_help": "Phần trăm hấp thu dự đoán từ Level A (%F_abs chuẩn hóa 0–100% ở chế độ mặc định, hoặc %F theo liều ở chế độ T_cutoff).",
    },
    "a_abs_pred": {
        "label": "A_abs,pred(t) (mg)",
        "name_en": "Predicted Cumulative Amount Absorbed",
        "unit": "mg",
        "meaning": "Tổng lượng hoạt chất thực tế (mg) dự đoán đi vào tuần hoàn chung tính đến t. Ở chế độ mặc định (%F_abs chuẩn hóa): A_abs,pred(t) = Dose × F_tb × %F_abs,pred(t) / 100 (tiệm cận Dose × F_tb). Ở chế độ %F(t) + T_cutoff: A_abs,pred(t) = Dose × %F,pred(t) / 100 và giữ cố định tại plateau sau mốc T_cutoff.",
        "guidance": "Đây là đầu vào khối lượng thực dùng để lấy sai phân ΔA/Δt ra R_in,pred(t) và tích chập với UIR.",
        "short_help": "Lượng hấp thu thực tế dự đoán (mg) vào tuần hoàn chung (tính từ %F_abs·F_tb hoặc trực tiếp từ %F(t) + T_cutoff).",
    },
    "r_in_pred": {
        "label": "R_in,pred(t) (mg/h)",
        "name_en": "Predicted In Vivo Absorption Rate",
        "unit": "mg/h",
        "meaning": "Tốc độ đưa thuốc thực tế vào tuần hoàn chung trên lưới tích phân mịn (Δt = 0.01 h): R_in,pred[k] = ΔA_abs,pred[k] / Δt = (Dose · F_tb / 100) · (%F_abs,pred[k] − %F_abs,pred[k−1]) / Δt.",
        "guidance": "Diện tích dưới đường cong R_in,pred(t) bảo toàn đúng bằng tổng lượng hấp thu cuối A_abs,pred(∞) ≈ Dose × F_tb × (%F_abs,end / 100).",
        "short_help": "Tốc độ nhập thực tế dự đoán ΔA_abs,pred/Δt trên lưới mịn Δt = 0.01 h (mg/h).",
    },
    "c_pred_t": {
        "label": "C_pred(t) (mg/L)",
        "name_en": "Predicted Plasma Concentration",
        "unit": "mg/L",
        "meaning": "Nồng độ thuốc trong huyết tương tại thời điểm t được dự đoán bằng tích chập rời rạc giữa tốc độ hấp thu R_in,pred(t) và hàm đáp ứng xung đơn vị UIR c_δ(t) thu từ Phân hệ 1.",
        "guidance": "Đường cong C_pred(t) cung cấp AUC_0-t và Cmax dự đoán để tính %PE thẩm định FDA hoặc dự đoán Tương đương Sinh học ảo.",
        "short_help": "Nồng độ huyết tương dự đoán từ tích chập giữa R_in,pred(t) và hàm UIR (mg/L).",
    },
    "sai_so_tb_form": {
        "label": "Sai số TB Công thức (%)",
        "name_en": "Mean Formulation Prediction Error (%)",
        "unit": "%",
        "meaning": "Trung bình cộng giá trị tuyệt đối của %PE Cmax và %PE AUC_0-t cho từng công thức trong bảng thẩm định nội/ngoại: 0.5 × (|%PE_Cmax| + |%PE_AUC|).",
        "guidance": "Cung cấp góc nhìn nhanh về sai số tổng hợp của từng chế phẩm; ngưỡng đánh giá FDA chính thức vẫn xét riêng rẽ trên cả hai chỉ tiêu Cmax và AUC_0-t.",
        "short_help": "Trung bình sai số dự đoán giữa %PE(Cmax) và %PE(AUC_0-t) cho mỗi công thức (%).",
    },
    "tieu_chuan_don_le_fda": {
        "label": "Tiêu chuẩn Đơn lẻ (≤15%)",
        "name_en": "FDA Single Formulation Limit (≤15%)",
        "unit": "ĐẠT / KHÔNG ĐẠT",
        "meaning": "Kiểm tra tiêu chuẩn FDA (1997) cho từng công thức riêng lẻ tại Thẩm định Nội: cả |%PE(Cmax)| và |%PE(AUC_0-t)| của công thức đó đều phải ≤ 15% (và trung bình chung mọi công thức ở dòng tổng hợp ≤ 10%).",
        "guidance": "Một công thức đơn lẻ vượt 15% khiến mô hình Mức A không đạt điều kiện thẩm định nội tổng thể.",
        "short_help": "Kiểm tra ngưỡng đơn lẻ FDA (≤15% cho từng công thức; dòng tổng hợp kiểm tra chuẩn ≤10%).",
    },
}

# Ánh xạ trực tiếp tiêu đề cột thực tế trong bảng vào registry
EXACT_COLUMN_ALIASES: Dict[str, str] = {
    "Time": "thoi_gian",
    "Time_h": "thoi_gian",
    "R Mean (%)": "r_mean",
    "T Mean (%)": "t_mean",
    "R CV (%)": "r_cv",
    "T CV (%)": "t_cv",
    "R n": "r_n",
    "T n": "t_n",
    "R SD (%)": "r_sd",
    "T SD (%)": "t_sd",
    "R SE (%)": "r_se",
    "T SE (%)": "t_se",
    "|Rt - Tt| (%)": "diff_rt",
    "(Rt - Tt)²": "sq_diff_rt",
    "Được chọn tính f1/f2": "selected_f1f2",
    "Tiêu chí Pháp quy": "tieu_chi_phap_quy",
    "Giá trị Thực tế": "gia_tri_thuc_te",
    "Trạng thái": "trang_thai_phap_quy",
    "Nguồn biến thiên": "nguon_bien_thien",
    "Bậc tự do (DF)": "bac_tu_do",
    "Tổng bình phương (SS)": "tong_binh_phuong",
    "Trung bình bình phương (MS)": "trung_binh_binh_phuong",
    "Giá trị F": "gia_tri_f",
    "p-value": "p_value",
    "Chỉ tiêu PK": "chi_tieu_pk",
    "Thuốc Đối chiếu (R)": "thuoc_doi_chieu",
    "Thuốc Thử nghiệm (T)": "thuoc_thu_nghiem",
    "Tỷ số T/R (%)": "ty_so_tr",
    "90% CI Dưới (%)": "ci_90_lower",
    "90% CI Trên (%)": "ci_90_upper",
    "RMSE": "rmse",
    "Mô hình": "mo_hinh_ngan",
    "Số tham số (p)": "so_tham_so_p",
    "Thời gian t (h)": "thoi_gian",
    "C_obs (mg/L)": "nong_do",
    "ln(C_obs)": "ln_c_obs",
    "C_ngoại suy pha cuối": "c_ngoai_suy_pha_cuoi",
    "Phần dư bậc 1 (R1 = C_obs - C_cuối)": "phan_du_r1",
    "R1_ngoại suy pha phân bố": "r1_ngoai_suy",
    "Phần dư bậc 2 (R2)": "phan_du_r2",
    "WRES": "wres",
    "UIR": "uir_c_delta",
    "Max %CV tham số": "max_cv_tham_so",
    "Chẩn đoán Khả định danh": "chan_doan_kha_dinh_danh",
    "Tham số": "tham_so_pk",
    "Ý nghĩa": "y_nghia_tham_so",
    "Đơn vị": "don_vi_tham_so",
    "Ước lượng (θ̂)": "uoc_luong_theta",
    "Sai số chuẩn (SE)": "sai_so_chuan_se",
    "%CV (RSE %)": "cv_rse_pct",
    "95% CI Cận dưới": "ci_95_duoi",
    "95% CI Cận trên": "ci_95_tren",
    "Đánh giá độ chụm": "danh_gia_do_chum",
    "ΔAUC (mg·h/L)": "delta_auc_seg",
    "k10 · AUC_0-t (mg/L)": "k10_auc",
    "C(t) + k10·AUC_0-t": "c_plus_k10_auc",
    "Xp(t) / Vc (mg/L)": "xp_over_vc",
    "C + Xp/Vc + k10·AUC": "c_plus_xp_plus_k10_auc",
    "A_abs ban đầu (mg)": "a_abs_raw",
    "Điều chỉnh đơn điệu (mg)": "mono_adj",
    "A_abs(t) (mg)": "a_abs_cum",
    "A_abs(t) tích lũy (mg)": "a_abs_cum",
    "%F(t) (% Liều)": "pct_f_dose",
    "Hiệu chỉnh phân bố Xp (mg)": "xp_adj_mg",
    "Lượng thải trừ tích lũy (mg)": "cum_elim_mm",
    "Khoảng Δt (h)": "delta_t_step",
    "C_tái tạo(t) (mg/L)": "c_recon_volterra",
    "Tốc độ bậc thang R_in (mg/h)": "r_in_stair",
    "Lượng hấp thu ΔA (mg)": "delta_a_step",
    "Mốc i": "step_index_i",
    "Thời gian t_i (h)": "thoi_gian",
    "Nồng độ C_i (mg/L)": "nong_do",
    "t_i * C_i (mg·h/L)": "ti_ci_prod",
    "ΔAUC (t_{i-1}→t_i)": "delta_auc_seg",
    "AUC tích lũy (0→t_i)": "auc_0_t",
    "ΔAUMC (t_{i-1}→t_i)": "d_aumc_seg",
    "AUMC tích lũy (0→t_i)": "cum_aumc_seg",
    "Độ hòa tan tại mẫu cuối (%)": "f_inf",
    "Diện tích phần bù ABC (%·h)": "abc_area",
    "Thời gian hòa tan trung bình MDT_vitro (h)": "mdt_vitro",
    "Mô hình tối ưu (AIC nhỏ nhất)": "mo_hinh_toi_uu",
    "Mô hình Hòa tan": "mo_hinh_hoa_tan",
    "Phương trình khớp": "phuong_trinh_khop_diss",
    "Tham số ước lượng": "tham_so_uoc_luong_diss",
    "R² hiệu chỉnh": "r2_adj",
    "Khoảng thời gian (h)": "khoang_thoi_gian_mdt",
    "t_tb (h)": "t_tb_mdt",
    "Δt (h)": "delta_t_step",
    "ΔF_diss (%)": "delta_f_diss_mdt",
    "t_tb · ΔF_diss": "moment_seg_mdt",
    "ΔABC (%·h)": "delta_abc_mdt",
    "Cặp công thức so sánh": "cap_cong_thuc_f1f2",
    "Số mốc thời gian (n)": "so_moc_thoi_gian_f1f2",
    "Chênh lệch TB (%)": "chenh_lech_tb_f1f2",
    "Hệ số khác biệt f1": "f1_score",
    "Hệ số tương đồng f2": "f2_score",
    "Đánh giá khác biệt cho IVIVC (FDA)": "danh_gia_khac_biet_ivivc",
    # --- Phân hệ 2 (Giải chập & NCA) ---
    "%F_abs(t) (Chuẩn hóa %)": "pct_f_abs",
    "C(t) (mg/L)": "c_plasma_t",
    "C_obs(t) (mg/L)": "c_obs_oral",
    "A_abs(t) hiệu chỉnh (mg)": "a_abs_hieu_chinh",
    "R_in(t) (mg/h)": "r_in",
    "Tốc độ thải trừ v_elim (mg/h)": "v_elim",
    "Hiệu chỉnh bình nguyên (mg)": "hieu_chinh_binh_nguyen",
    "F (%)": "sinh_kha_dung_f",
    # --- Phân hệ 4 (Đồ thị Levy & Mức A) ---
    "% Hòa tan In Vitro (%F_diss)": "pct_diss",
    "% Hấp thu In Vivo (%F_abs)": "pct_f_abs",
    "Mức phần trăm (%)": "levy_pct_target",
    "Phần trăm số (%)": "levy_pct_num",
    "t_vitro (h)": "t_vitro_levy",
    "t_vivo (h)": "t_vivo_levy",
    "Tỷ số t_vivo / t_vitro": "levy_time_ratio",
    "Ngoại suy thời gian in vitro": "levy_extrap_flag",
    "F_inf": "f_inf",
    "F-thống kê": "gia_tri_f",
    # --- Phân hệ 5 & 6 (Bảng Hộp trắng Tích chập & Thẩm định FDA) ---
    "t_vivo lấy mẫu (h)": "t_vivo_step",
    "t_vitro quy đổi (h)": "t_vitro_scaled",
    "%F_diss(t_vitro) (%)": "pct_diss_scaled",
    "%F_abs,pred(t_vivo) (%)": "pct_f_abs_pred",
    "A_abs,pred(t) (mg)": "a_abs_pred",
    "R_in,pred(t) (mg/h)": "r_in_pred",
    "C_pred(t) (mg/L)": "c_pred_t",
    "Công thức Kiểm định Ngoại": "cong_thuc",
    "Liều (mg)": "lieu_oral",
    "Cmax Quan sát (mg/L)": "cmax_obs",
    "AUC_0-t Quan sát (mg·h/L)": "auc_obs",
    "AUC_0-t Dự đoán (mg·h/L)": "auc_pred",
    "%PE (Cmax) [≤15%]": "pe_cmax",
    "%PE (Cmax) [≤10%]": "pe_cmax",
    "%PE (AUC_0-t) [≤15%]": "pe_auc",
    "%PE (AUC_0-t) [≤10%]": "pe_auc",
    "Sai số TB Công thức (%)": "sai_so_tb_form",
    "Tiêu chuẩn Đơn lẻ (≤15%)": "tieu_chuan_don_le_fda",
    "Kết luận FDA (≤10%)": "ket_luan_fda",
}
for col_alias, target_key in EXACT_COLUMN_ALIASES.items():
    if target_key in GLOSSARY_REGISTRY and col_alias not in GLOSSARY_REGISTRY:
        GLOSSARY_REGISTRY[col_alias] = GLOSSARY_REGISTRY[target_key]


# ==============================================================================
# 2. HÀM TÌM KIẾM THUẬT NGỮ THÔNG MINH (KEYWORD MATCHING)
# ==============================================================================

def _normalize_str(s: str) -> str:
    """Chuẩn hóa chuỗi để so khớp không phân biệt hoa thường và dấu tiếng Việt."""
    s = s.lower().strip().replace("đ", "d")
    s = unicodedata.normalize("NFD", s)
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    s = s.replace("²", " 2 ").replace("³", " 3 ")
    s = re.sub(r"[⁻¹₀-₉_,()\[\]/\-·\\%|=]", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def find_glossary_entry(column_or_term: str) -> Optional[Dict[str, str]]:
    """Tìm định nghĩa thuật ngữ phù hợp nhất cho tiêu đề cột hoặc từ khóa."""
    col_raw = str(column_or_term).strip()
    col_norm = _normalize_str(col_raw)

    # 1. So khớp chính xác theo key
    if col_raw in GLOSSARY_REGISTRY:
        return GLOSSARY_REGISTRY[col_raw]
    if col_norm in GLOSSARY_REGISTRY:
        return GLOSSARY_REGISTRY[col_norm]

    # 2. So khớp theo label hoặc name_en
    for key, item in GLOSSARY_REGISTRY.items():
        if _normalize_str(item["label"]) == col_norm or _normalize_str(item["name_en"]) == col_norm:
            return item

    # 3. So khớp theo từ khóa đặc trưng (Patterns)
    patterns = [
        (r"so tham so|number of.*param", "so_tham_so_p"),
        (r"phan du bac 2|second order.*residual|\br2\b.*phan du", "phan_du_r2"),
        (r"phan du bac 1|first order.*residual|\br1\b.*c obs", "phan_du_r1"),
        (r"r1.*ngoai suy|extrapolated.*distribution", "r1_ngoai_suy"),
        (r"c.*ngoai suy.*pha cuoi|back.*extrapolated.*terminal", "c_ngoai_suy_pha_cuoi"),
        (r"ln\s*c\s*obs|natural log.*conc", "ln_c_obs"),
        (r"\bwres\b|weighted residual|phan du co trong so", "wres"),
        (r"\buir\b|unit impulse response|dap ung xung don vi|c delta", "uir_c_delta"),
        (r"duoc chon tinh|selected for", "selected_f1f2"),
        (r"tieu chi phap quy|tieu chi.*fda", "tieu_chi_phap_quy"),
        (r"gia tri thuc te|observed value", "gia_tri_thuc_te"),
        (r"trang thai|compliance status", "trang_thai_phap_quy"),
        (r"r mean|mean.*ref", "r_mean"),
        (r"t mean|mean.*test", "t_mean"),
        (r"r cv|cv.*ref", "r_cv"),
        (r"t cv|cv.*test", "t_cv"),
        (r"\br n\b|n r|so vien r", "r_n"),
        (r"\bt n\b|n t|so vien t", "t_n"),
        (r"r sd", "r_sd"),
        (r"t sd", "t_sd"),
        (r"r se", "r_se"),
        (r"t se", "t_se"),
        (r"rt tt 2|sq diff|binh phuong.*rt", "sq_diff_rt"),
        (r"rt tt|chenh lech rt|diff rt", "diff_rt"),
        (r"nguon bien thien|source of variation", "nguon_bien_thien"),
        (r"bac tu do|\bdf\b|degrees of freedom", "bac_tu_do"),
        (r"tong binh phuong|\bss\b|sum of squares", "tong_binh_phuong"),
        (r"trung binh binh phuong|\bms\b|mean square", "trung_binh_binh_phuong"),
        (r"gia tri f|f thong ke|f statistic|\bf stat\b", "gia_tri_f"),
        (r"p value|p val|\bp\b(?!\s*be\b)", "p_value"),
        (r"chi tieu pk|pk endpoint", "chi_tieu_pk"),
        (r"thuoc doi chieu|reference product", "thuoc_doi_chieu"),
        (r"thuoc thu nghiem|test product", "thuoc_thu_nghiem"),
        (r"ty so t r|t/r ratio", "ty_so_tr"),
        (r"ci duoi|ci lower", "ci_90_lower"),
        (r"ci tren|ci upper", "ci_90_upper"),
        (r"\brmse\b", "rmse"),
        (r"ngoai suy thoi gian|in vitro time extrap", "levy_extrap_flag"),
        (r"ty so t vivo.*t vitro|time scaling ratio", "levy_time_ratio"),
        (r"t vitro quy doi|levy scaled", "t_vitro_scaled"),
        (r"t vivo lay mau|in vivo sampling time", "t_vivo_step"),
        (r"^t vitro\b", "t_vitro_levy"),
        (r"^t vivo\b", "t_vivo_levy"),
        (r"muc phan tram|target percent", "levy_pct_target"),
        (r"phan tram so|numeric fraction", "levy_pct_num"),
        (r"thoi gian|time|t obs|t vivo|t vitro", "thoi_gian"),
        (r"c pred|predicted plasma", "c_pred_t"),
        (r"c tai tao|c recon", "c_recon_volterra"),
        (r"^c obs t|observed oral", "c_obs_oral"),
        (r"^c t mg l$", "c_plasma_t"),
        (r"nong do|conc|c obs|c plasma", "nong_do"),
        (r"so ngan|n comp|compartment", "so_ngan"),
        (r"\bwss\b|\bssr\b|sum of square", "wss"),
        (r"r2 adj|r2 hieu chinh|adjusted r", "r2_adj"),
        (r"\br2\b|he so xac dinh|r squared", "r2"),
        (r"\baic\b|akaike", "aic"),
        (r"\bbic\b|schwarz|bayesian", "bic"),
        (r"\bvc\b|central volume", "vc"),
        (r"\bvdss\b|steady state volume", "vdss"),
        (r"\bcl\b|clearance|thanh thai", "cl"),
        (r"\bk10\b", "k10"),
        (r"\bk12\b", "k12"),
        (r"\bk21\b", "k21"),
        (r"t1/2|t1 2|ban thai|half life", "t1_2"),
        (r"mrt iv", "mrt_iv"),
        (r"mo hinh toi uu|best model", "mo_hinh_toi_uu"),
        (r"^mo hinh$|compartmental pk model", "mo_hinh_ngan"),
        (r"sai so tb cong thuc|mean formulation.*error", "sai_so_tb_form"),
        (r"cap cong thuc", "cap_cong_thuc_f1f2"),
        (r"cong thuc moi", "cong_thuc_moi"),
        (r"cong thuc co so", "cong_thuc_co_so"),
        (r"cong thuc|formulation", "cong_thuc"),
        (r"lieu|dose", "lieu_oral"),
        (r"cmax ss", "cmax_ss"),
        (r"cmin ss", "cmin_ss"),
        (r"cavg ss", "cavg_ss"),
        (r"pe cmax|sai so cmax", "pe_cmax"),
        (r"cmax quan sat|cmax thuc nghiem|cmax obs", "cmax_obs"),
        (r"cmax du doan|cmax pred", "cmax_pred"),
        (r"\bcmax\b", "cmax"),
        (r"\btmax\b", "tmax"),
        (r"lambda z|\blz\b", "lambda_z"),
        (r"pe auc|sai so auc", "pe_auc"),
        (r"auc.*quan sat|auc.*thuc nghiem|auc obs", "auc_obs"),
        (r"auc.*du doan|auc pred", "auc_pred"),
        (r"auc 0 t", "auc_0_t"),
        (r"auc 0 inf|auc 0 ∞|auc ∞|auc toan phan", "auc_0_inf"),
        (r"ngoai suy|extrap", "pct_auc_extrap"),
        (r"aumc", "aumc_0_inf"),
        (r"mrt oral", "mrt_oral"),
        (r"a abs pred|a abs du doan", "a_abs_pred"),
        (r"a abs.*hieu chinh", "a_abs_hieu_chinh"),
        (r"a abs", "a_abs_cum"),
        (r"hieu chinh binh nguyen", "hieu_chinh_binh_nguyen"),
        (r"v elim|thai tru.*michaelis", "v_elim"),
        (r"f abs pred", "pct_f_abs_pred"),
        (r"f abs|pct f abs|hap thu in vivo", "pct_f_abs"),
        (r"f diss.*t vitro|f diss.*quy doi", "pct_diss_scaled"),
        (r"hoa tan|dissolution|f diss|pct diss", "pct_diss"),
        (r"r in pred", "r_in_pred"),
        (r"r in|toc do hap thu", "r_in"),
        (r"f inf|cuc dai", "f_inf"),
        (r"\babc\b|dien tich phan bu", "abc_area"),
        (r"mdt vitro|\bmdt\b", "mdt_vitro"),
        (r"\bf1\b|difference factor", "f1_score"),
        (r"\bf2\b|similarity factor", "f2_score"),
        (r"f t lieu|phan tram lieu", "pct_f_dose"),
        (r"sinh kha dung|bioavail|\bf\b(?!\s*(?:abs|diss|inf|thong|t\b|1\b|2\b))", "sinh_kha_dung_f"),
        (r"tieu chuan don le|single formulation.*limit", "tieu_chuan_don_le_fda"),
        (r"level a|muc a", "level_a"),
        (r"levy", "levy_plot"),
        (r"he so goc|slope", "he_so_goc"),
        (r"he so chan|intercept", "he_so_chan"),
        (r"mat vivo|\bmat\b", "mat_vivo"),
        (r"ket luan fda|fda outcome|ket luan", "ket_luan_fda"),
        (r"\bptf\b|dao dong", "ptf"),
        (r"\brac\b|tich luy", "rac"),
        (r"thong so.*duoc dong|thong so.*pk", "thong_so_pk"),
        (r"thong so.*can bang|thong so.*steady", "thong_so_ss"),
        (r"\bgia tri\b|\bvalue\b", "gia_tri"),
        (r"\bdon vi\b|\bunit\b", "don_vi"),
        (r"bien tieu chuan|specification limit", "bien_tieu_chuan"),
        (r"ty so cmax|ratio cmax", "ty_so_cmax_dich"),
        (r"ty so auc|ratio auc", "ty_so_auc_dich"),
        (r"ma ca the|subject|nguoi tinh nguyen", "subject_id"),
        (r"trinh tu|sequence", "sequence"),
        (r"thoi ky|period", "period"),
        (r"thuoc dung|treatment", "treatment"),
        (r"do manh|power", "power_be"),
        (r"ket luan be|be outcome|be conclusion", "be_conclusion"),
        (r"\bgmr\b|geometric mean ratio", "gmr"),
        (r"ci 90|90% ci|khoang tin cay", "ci_90"),
        (r"iscv|noi ca the", "iscv"),
        (r"\bp be\b|xac suat be", "p_be"),
    ]

    for pat, key in patterns:
        if re.search(pat, col_norm):
            return GLOSSARY_REGISTRY[key]

    return None


# ==============================================================================
# 3. HÀM TẠO CẤU HÌNH CỘT (COLUMN_CONFIG) VỚI TOOLTIP TỰ ĐỘNG
# ==============================================================================

def get_column_config(
    columns_or_df: Union[List[str], pd.DataFrame],
    overrides: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Tự động xây dựng dictionary column_config cho Streamlit st.dataframe và st.data_editor.
    Mỗi cột được gắn tooltip giải thích (help), định dạng số phù hợp (%.2f, %.4f...) và nhãn rõ ràng.
    """
    if isinstance(columns_or_df, pd.DataFrame):
        cols = list(columns_or_df.columns)
    else:
        cols = list(columns_or_df)

    config: Dict[str, Any] = {}
    overrides = overrides or {}

    for c in cols:
        if c in overrides:
            config[c] = overrides[c]
            continue

        c_str = str(c)
        display_label = format_canvas_column_label(c_str)
        entry = find_glossary_entry(c_str)
        raw_help = entry["short_help"] if entry else f"Thông số: {c_str}"
        help_text = format_katex_math_symbols(raw_help)

        # Xác định kiểu cột số hay text
        c_lower = c_str.lower()
        if any(k in c_lower for k in ("tên", "công thức", "mô hình", "kết luận", "tiêu chuẩn đơn lẻ", "đánh giá", "chẩn đoán", "tham số", "ý nghĩa", "đơn vị", "ngoại suy thời gian", "authority", "design")) and "số tham số" not in c_lower and "%cv" not in c_lower and "sai số" not in c_lower:
            config[c] = st.column_config.TextColumn(
                display_label,
                help=help_text,
            )
        elif any(k in c_lower for k in ("k10", "k12", "k21", "k13", "k31", "λz", "r²", "wss", "f_abs", "r_in", "p-value")):
            config[c] = st.column_config.NumberColumn(
                display_label,
                help=help_text,
                format="%.4f",
            )
        elif any(k in c_lower for k in ("cmax", "cl", "auc", "aumc")):
            config[c] = st.column_config.NumberColumn(
                display_label,
                help=help_text,
                format="%.3f",
            )
        else:
            config[c] = st.column_config.NumberColumn(
                display_label,
                help=help_text,
                format="%.2f",
            )

    return config


# ==============================================================================
# 4. COMPONENT XEM CHÚ THÍCH TRỰC TIẾP NGAY TẠI BẢNG (POPOVER / EXPANDER)
# ==============================================================================

def _format_markdown_inline(text: str) -> str:
    """
    Chuyển đổi cú pháp markdown thông dụng (**bold**, *italic*, `code`) thành thẻ HTML an toàn và hiển thị đẹp:
    - `code` -> <code>...</code>
    - **bold** -> <strong>...</strong>
    - *italic* -> <em>...</em>
    - Xử lý xuống dòng
    """
    if not text:
        return ""
    s = str(text).strip()

    # 1. Chuyển đổi `code`
    def repl_code(m: re.Match) -> str:
        code_content = html.escape(m.group(1))
        return (
            f'<code style="background-color: rgba(100, 116, 139, 0.12); color: #1e3a8a; '
            f'padding: 1px 5px; border-radius: 4px; font-family: ui-monospace, SFMono-Regular, Consolas, monospace; '
            f'font-size: 0.84em; font-weight: 600;">{code_content}</code>'
        )
    s = re.sub(r"`([^`]+)`", repl_code, s)

    # 2. Chuyển đổi **bold**
    s = re.sub(r"\*\*([^*]+)\*\*", r'<strong style="color: inherit; font-weight: 600;">\1</strong>', s)

    # 3. Chuyển đổi *italic*
    s = re.sub(r"\*([^*]+)\*", r'<em style="color: inherit; font-style: italic;">\1</em>', s)

    # 4. Chuyển đổi newline thành <br>
    s = s.replace("\n", "<br>")

    return s


def render_table_glossary_popover(
    columns_or_df: Union[List[str], pd.DataFrame],
    title: str = "ℹ️ Chú thích tiêu đề cột & thuật ngữ bảng này",
    button_label: str = "ℹ️ Chú thích tiêu đề cột & thuật ngữ",
    key: Optional[str] = None,
    extra_notes: Optional[List[str]] = None,
    key_prefix: Optional[str] = None,
    **kwargs: Any,
) -> None:
    """
    Hiển thị nút bấm st.popover ngay bên cạnh hoặc dưới bảng dữ liệu.
    Khi nhấn vào, popover bung ra bảng tra cứu súc tích giải thích:
    - Ký hiệu / Tên cột
    - Tên khoa học tiếng Anh & Đơn vị đo
    - Ý nghĩa sinh dược học & Tiêu chuẩn pháp quy (FDA / EMA)
    Giúp người dùng hiểu ngay bảng số liệu mà không cần tra cứu tài liệu ngoài.
    """
    if isinstance(columns_or_df, pd.DataFrame):
        cols = list(columns_or_df.columns)
    else:
        cols = list(columns_or_df)

    # Gom các mục giải thích cho các cột xuất hiện trong bảng (loại trừ trùng lặp)
    matched_entries = []
    seen_labels = set()

    for c in cols:
        col_str = str(c).strip()
        entry = find_glossary_entry(col_str)
        if entry:
            entry_id = entry.get("label", col_str)
            if entry_id not in seen_labels:
                matched_entries.append((col_str, entry))
                seen_labels.add(entry_id)
        else:
            if col_str not in seen_labels:
                matched_entries.append((
                    col_str,
                    {
                        "label": col_str,
                        "name_en": col_str,
                        "unit": "—",
                        "meaning": "Thông số tính toán hoặc dữ liệu đo lường trong bảng.",
                        "guidance": "",
                        "short_help": col_str,
                    },
                ))
                seen_labels.add(col_str)

    # Render st.popover nếu phiên bản Streamlit hỗ trợ, fallback sang expander
    final_key = key or (f"{key_prefix}_glossary_popover" if key_prefix else None)
    try:
        if final_key:
            popover_container = st.popover(button_label, use_container_width=False, key=final_key)
        else:
            popover_container = st.popover(button_label, use_container_width=False)
    except Exception:
        popover_container = st.expander(title, expanded=False)

    with popover_container:
        st.markdown(f"#### {title}")
        st.caption("Tra cứu nhanh ý nghĩa ký hiệu, đơn vị đo và tiêu chuẩn đánh giá theo US FDA & EMA:")

        if matched_entries:
            table_html_rows = []
            for idx, (col_name, item) in enumerate(matched_entries):
                bg_color = "rgba(248, 250, 252, 0.6)" if idx % 2 == 1 else "transparent"
                col_display = f'<strong style="color: inherit; font-size: 0.88rem; font-weight: 600;">{format_html_math_symbols(html.escape(str(col_name)))}</strong>'
                name_en_display = f'<span style="color: rgba(100, 116, 139, 0.95); font-style: italic; font-size: 0.85rem;">{format_html_math_symbols(html.escape(str(item.get("name_en", ""))))}</span>'

                unit_val = str(item.get("unit", "—")).strip()
                if unit_val in ("-", "—", ""):
                    unit_display = '<span style="color: #94a3b8; font-size: 0.9rem;">—</span>'
                elif unit_val.lower() in ("không thứ nguyên", "dimensionless"):
                    unit_display = '<span style="color: #64748b; font-size: 0.80rem; font-style: italic;">Không thứ nguyên</span>'
                else:
                    unit_display = (
                        f'<code style="background-color: rgba(37, 99, 235, 0.09); color: #2563eb; '
                        f'padding: 2px 6px; border-radius: 4px; font-family: ui-monospace, SFMono-Regular, Consolas, monospace; '
                        f'font-size: 0.82rem; font-weight: 600; white-space: nowrap; display: inline-block;">'
                        f'{format_html_math_symbols(html.escape(unit_val))}</code>'
                    )

                meaning_html = format_html_math_symbols(_format_markdown_inline(item.get("meaning", "")))
                guidance_text = item.get("guidance", "").strip()
                if guidance_text and guidance_text not in ("-", "—", "Tham khảo tài liệu hướng dẫn tương ứng."):
                    guidance_html = format_html_math_symbols(_format_markdown_inline(guidance_text))
                    guidance_box = (
                        f'<div style="margin-top: 6px; padding: 5px 9px; background-color: rgba(37, 99, 235, 0.08); '
                        f'border-left: 3px solid #2563eb; border-radius: 4px; font-size: 0.81rem; line-height: 1.45; color: #1e3a8a;">'
                        f'<strong style="color: #1d4ed8; font-weight: 600;">📋 Tiêu chuẩn / Pháp quy:</strong> {guidance_html}'
                        f'</div>'
                    )
                    desc_display = f'<div style="color: inherit; line-height: 1.45; font-size: 0.85rem;">{meaning_html}</div>{guidance_box}'
                else:
                    desc_display = f'<div style="color: inherit; line-height: 1.45; font-size: 0.85rem;">{meaning_html}</div>'

                row_html = (
                    f'<tr style="background-color: {bg_color}; border-bottom: 1px solid rgba(226, 232, 240, 0.8);">'
                    f'<td style="padding: 9px 11px; vertical-align: top; border-right: 1px solid rgba(226, 232, 240, 0.6);">{col_display}</td>'
                    f'<td style="padding: 9px 11px; vertical-align: top; border-right: 1px solid rgba(226, 232, 240, 0.6);">{name_en_display}</td>'
                    f'<td style="padding: 9px 11px; vertical-align: top; border-right: 1px solid rgba(226, 232, 240, 0.6); text-align: center;">{unit_display}</td>'
                    f'<td style="padding: 9px 11px; vertical-align: top;">{desc_display}</td>'
                    f'</tr>'
                )
                table_html_rows.append(row_html)

            full_table_html = (
                f'<div style="max-height: 480px; overflow-y: auto; overflow-x: auto; margin-top: 8px; margin-bottom: 8px; '
                f'border: 1px solid rgba(203, 213, 225, 0.8); border-radius: 8px; box-shadow: 0 1px 3px rgba(0,0,0,0.03);">'
                f'<table style="width: 100%; border-collapse: collapse; font-family: -apple-system, BlinkMacSystemFont, Segoe UI, Roboto, Helvetica, Arial, sans-serif; line-height: 1.4;">'
                f'<thead>'
                f'<tr style="background-color: rgba(241, 245, 249, 0.98); color: #0f172a; border-bottom: 2px solid rgba(203, 213, 225, 0.9); position: sticky; top: 0; z-index: 10;">'
                f'<th style="padding: 10px 11px; font-weight: 600; font-size: 0.84rem; width: 17%; text-align: left; border-right: 1px solid rgba(203, 213, 225, 0.6);">Tiêu đề cột / Ký hiệu</th>'
                f'<th style="padding: 10px 11px; font-weight: 600; font-size: 0.84rem; width: 21%; text-align: left; border-right: 1px solid rgba(203, 213, 225, 0.6);">Thuật ngữ Quốc tế (EN)</th>'
                f'<th style="padding: 10px 11px; font-weight: 600; font-size: 0.84rem; width: 12%; text-align: center; border-right: 1px solid rgba(203, 213, 225, 0.6);">Đơn vị</th>'
                f'<th style="padding: 10px 11px; font-weight: 600; font-size: 0.84rem; width: 50%; text-align: left;">Ý nghĩa Sinh dược học & Ngưỡng Pháp quy</th>'
                f'</tr>'
                f'</thead>'
                f'<tbody>'
                f'{"".join(table_html_rows)}'
                f'</tbody>'
                f'</table>'
                f'</div>'
            )
            st.markdown(full_table_html, unsafe_allow_html=True)

        if extra_notes:
            st.markdown("---")
            st.markdown("📌 **Ghi chú bổ sung:**")
            for note in extra_notes:
                st.markdown(f"- {note}")


def get_widget_help(term_key: str, default_help: str = "") -> str:
    """Hàm tiện ích lấy tooltip ngắn gọn cho ô nhập liệu (st.number_input, st.selectbox...)."""
    entry = find_glossary_entry(term_key)
    if entry:
        return format_katex_math_symbols(
            f"{entry['meaning']} (Đơn vị: {entry['unit']}). {entry['guidance']}"
        )
    return format_katex_math_symbols(default_help) if default_help else default_help
