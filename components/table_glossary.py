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
import pandas as pd
import streamlit as st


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
        "meaning": "Số lượng ngăn sinh lý giả định trong mô hình dược động học hệ thống (1 ngăn: cơ thể đồng nhất; 2 ngăn: trung tâm + ngoại vi; 3 ngăn: trung tâm + ngoại vi nhanh + sâu).",
        "guidance": "FDA khuyến nghị lựa chọn mô hình dựa trên nguyên lý tiết kiệm tham số (AIC/BIC nhỏ nhất).",
        "short_help": "Số ngăn của mô hình PK tham chiếu (1, 2 hoặc 3 ngăn).",
    },
    "wss": {
        "label": "WSS",
        "name_en": "Weighted Sum of Squares (SSR)",
        "unit": "không thứ nguyên",
        "meaning": "Tổng bình phương phần dư có trọng số giữa nồng độ thực nghiệm và nồng độ dự đoán: WSS = ∑ w_i·(C_obs,i - C_pred,i)².",
        "guidance": "Giá trị càng nhỏ biểu thị mô hình khớp càng sát dữ liệu thực nghiệm.",
        "short_help": "Tổng bình phương sai số có trọng số: WSS = ∑ w_i·(C_obs - C_pred)². Càng nhỏ càng khớp tốt.",
    },
    "r2": {
        "label": "R²",
        "name_en": "Coefficient of Determination",
        "unit": "không thứ nguyên (0 đến 1)",
        "meaning": "Hệ số xác định, đo lường tỷ lệ biến thiên của nồng độ thực nghiệm được giải thích bởi mô hình toán học.",
        "guidance": "Giá trị R² > 0.98 thường được coi là khớp rất tốt trong nghiên cứu PK.",
        "short_help": "Hệ số xác định (0 - 1). Đo lường tỷ lệ biến thiên được mô hình giải thích. Càng gần 1 càng tốt.",
    },
    "r2_adj": {
        "label": "R² hiệu chỉnh",
        "name_en": "Adjusted R-squared (R²_adj)",
        "unit": "không thứ nguyên (0 đến 1)",
        "meaning": "Hệ số xác định đã hiệu chỉnh phạt theo số tham số (p) và bậc tự do: R²_adj = 1 - [(1-R²)·(N-1)/(N-p)].",
        "guidance": "Giúp so sánh công bằng giữa mô hình 1 ngăn (p=2), 2 ngăn (p=4) và 3 ngăn (p=6) mà không bị thiên lệch bởi việc tăng tham số.",
        "short_help": "R² đã phạt theo số tham số mô hình. Dùng để so sánh công bằng giữa mô hình 1, 2 và 3 ngăn.",
    },
    "aic": {
        "label": "AIC",
        "name_en": "Akaike Information Criterion",
        "unit": "không thứ nguyên",
        "meaning": "Tiêu chuẩn thông tin Akaike: AIC = N·ln(WSS/N) + 2p. Cân bằng giữa độ chính xác khớp và số lượng tham số.",
        "guidance": "Mô hình có AIC nhỏ nhất (hoặc chênh lệch ΔAIC ≥ 2) được ưu tiên lựa chọn theo tiêu chuẩn quốc tế.",
        "short_help": "Tiêu chuẩn thông tin Akaike: AIC = N·ln(WSS/N) + 2p. Càng nhỏ càng tối ưu.",
    },
    "bic": {
        "label": "BIC",
        "name_en": "Bayesian Information Criterion (Schwarz)",
        "unit": "không thứ nguyên",
        "meaning": "Tiêu chuẩn thông tin Bayes: BIC = N·ln(WSS/N) + p·ln(N). Phạt tham số nặng hơn AIC khi cỡ mẫu N lớn.",
        "guidance": "Mô hình tối ưu khi cả AIC và BIC đồng thời nhỏ nhất.",
        "short_help": "Tiêu chuẩn thông tin Bayes: BIC = N·ln(WSS/N) + p·ln(N). Càng nhỏ càng tối ưu.",
    },
    "vc": {
        "label": "Vc (L)",
        "name_en": "Central Volume of Distribution",
        "unit": "L (hoặc L/kg)",
        "meaning": "Thể tích phân bố của ngăn trung tâm (bao gồm thể tích huyết tương và các cơ quan được tưới máu cao).",
        "guidance": "Vc = Liều / C(0). Xác định nồng độ tức thời ngay sau khi tiêm tĩnh mạch.",
        "short_help": "Thể tích phân bố ngăn trung tâm (L). Phản ánh thể tích máu và mô tưới máu nhanh.",
    },
    "vdss": {
        "label": "Vdss (L)",
        "name_en": "Steady-State Volume of Distribution",
        "unit": "L (hoặc L/kg)",
        "meaning": "Thể tích phân bố ở trạng thái cân bằng động giữa máu và mô: Vdss = CL·MRT_IV = Vc + Vp1 + Vp2.",
        "guidance": "Phản ánh mức độ gắn kết của thuốc vào các mô ngoại vi khi nồng độ ở trạng thái ổn định.",
        "short_help": "Thể tích phân bố ở trạng thái cân bằng (L): Vdss = CL·MRT_IV. Đo lường phân bố toàn thân.",
    },
    "cl": {
        "label": "CL (L/h)",
        "name_en": "Systemic Total Clearance",
        "unit": "L/h (hoặc mL/min)",
        "meaning": "Độ thanh thải toàn thân: thể tích huyết tương được cơ thể (gan, thận...) lọc sạch hoàn toàn thuốc trong một đơn vị thời gian: CL = Liều / AUC_0-∞.",
        "guidance": "Thông số quyết định tốc độ đào thải thuốc và liều duy trì ở trạng thái ổn định.",
        "short_help": "Độ thanh thải toàn thân (L/h): CL = Liều / AUC_0-∞. Thể tích huyết tương được lọc sạch thuốc mỗi giờ.",
    },
    "k10": {
        "label": "k10 (h⁻¹)",
        "name_en": "Elimination Rate Constant from Central",
        "unit": "h⁻¹",
        "meaning": "Hằng số tốc độ đào thải thuốc trực tiếp từ ngăn trung tâm ra khỏi cơ thể: k10 = CL / Vc.",
        "guidance": "Tham số cốt lõi trong hệ phương trình vi phân mô hình ngăn và phương pháp Loo-Riegelman.",
        "short_help": "Hằng số tốc độ đào thải từ ngăn trung tâm (h⁻¹): k10 = CL / Vc.",
    },
    "k12": {
        "label": "k12 (h⁻¹)",
        "name_en": "Transfer Rate Constant (Central -> Peripheral 1)",
        "unit": "h⁻¹",
        "meaning": "Hằng số tốc độ vận chuyển thuốc từ ngăn trung tâm sang ngăn ngoại vi 1.",
        "guidance": "Phản ánh tốc độ phân bố thuốc vào mô nông.",
        "short_help": "Hằng số tốc độ chuyển từ ngăn trung tâm sang ngăn ngoại vi 1 (h⁻¹).",
    },
    "k21": {
        "label": "k21 (h⁻¹)",
        "name_en": "Transfer Rate Constant (Peripheral 1 -> Central)",
        "unit": "h⁻¹",
        "meaning": "Hằng số tốc độ vận chuyển thuốc từ ngăn ngoại vi 1 quay trở lại ngăn trung tâm.",
        "guidance": "Phản ánh tốc độ tái phân bố thuốc từ mô trở lại tuần hoàn.",
        "short_help": "Hằng số tốc độ chuyển từ ngăn ngoại vi 1 về ngăn trung tâm (h⁻¹).",
    },
    "t1_2": {
        "label": "t1/2,λz (h)",
        "name_en": "Terminal Elimination Half-life",
        "unit": "h",
        "meaning": "Thời gian bán thải ở pha đào thải cuối cùng: t1/2 = ln(2) / λz ≈ 0.693 / λz.",
        "guidance": "Quyết định thời gian cần thiết để thuốc thải trừ hoàn toàn (thường cần 4 - 5 lần t1/2).",
        "short_help": "Thời gian bán thải pha cuối (h): t1/2 = ln(2)/λz. Thời gian để nồng độ giảm một nửa.",
    },
    "auc_0_inf": {
        "label": "AUC_0-∞ (mg·h/L)",
        "name_en": "Total Area Under the Curve",
        "unit": "mg·h/L (hoặc µg·h/mL)",
        "meaning": "Tổng diện tích dưới đường cong nồng độ - thời gian từ t=0 ngoại suy đến vô cùng.",
        "guidance": "Đo lường mức độ tiếp xúc toàn thân (systemic exposure) toàn phần của cơ thể với thuốc.",
        "short_help": "Tổng diện tích dưới đường cong từ 0 đến vô cùng (mg·h/L). Đo lường tổng phơi nhiễm thuốc.",
    },
    "mrt_iv": {
        "label": "MRT_IV (h)",
        "name_en": "Mean Residence Time (IV)",
        "unit": "h",
        "meaning": "Thời gian lưu trung bình của phân tử thuốc trong cơ thể sau khi tiêm tĩnh mạch: MRT_IV = AUMC / AUC.",
        "guidance": "Dùng làm mốc tham chiếu hệ thống để tính thời gian hấp thu trung bình MAT in vivo ở Phân hệ 2 và Phân hệ 4.",
        "short_help": "Thời gian lưu trung bình khi tiêm tĩnh mạch (h): MRT_IV = AUMC / AUC.",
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
        "label": "%F_abs(t)",
        "name_en": "Normalized Fraction Absorbed",
        "unit": "% (tiệm cận 100%)",
        "meaning": "Tỷ lệ phần trăm lượng thuốc đã hấp thu in vivo tại thời điểm t, được chuẩn hóa so với tổng lượng hấp thu tối đa.",
        "guidance": "Trục tung (Y) trong tương quan Mức A: %F_abs theo %F_diss.",
        "short_help": "Phần trăm lượng thuốc đã hấp thu in vivo tại thời điểm t (tiệm cận 100%).",
    },
    "r_in": {
        "label": "R_in(t) (mg/h)",
        "name_en": "In Vivo Absorption Rate",
        "unit": "mg/h",
        "meaning": "Tốc độ hấp thu thuốc in vivo tại từng thời điểm: R_in(t) = d(Lượng hấp thu)/dt.",
        "guidance": "Tính từ đạo hàm của đường cong hấp thu hoặc nghiệm của phương trình giải chập Volterra.",
        "short_help": "Tốc độ hấp thu thuốc in vivo tại từng thời điểm (mg/h).",
    },
    "a_abs_hieu_chinh": {
        "label": "A_abs(t) hiệu chỉnh (mg)",
        "name_en": "Corrected Cumulative Amount Absorbed",
        "unit": "mg",
        "meaning": "Lượng thuốc tích lũy đã được hấp thu vào tuần hoàn chung sau khi đã áp dụng các cơ chế hiệu chỉnh (F.A.T., phân bố mô sâu 2 ngăn hoặc bão hòa Michaelis-Menten).",
        "guidance": "Đảm bảo tính đơn điệu không giảm và triệt tiêu sai số trôi dạt ở các mẫu máu cuối.",
        "short_help": "Lượng thuốc tích lũy hấp thu đã qua hiệu chỉnh (mg).",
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
}
for col_alias, target_key in EXACT_COLUMN_ALIASES.items():
    if target_key in GLOSSARY_REGISTRY and col_alias not in GLOSSARY_REGISTRY:
        GLOSSARY_REGISTRY[col_alias] = GLOSSARY_REGISTRY[target_key]


# ==============================================================================
# 2. HÀM TÌM KIẾM THUẬT NGỮ THÔNG MINH (KEYWORD MATCHING)
# ==============================================================================

def _normalize_str(s: str) -> str:
    """Chuẩn hóa chuỗi để so khớp không phân biệt hoa thường và dấu tiếng Việt."""
    s = s.lower().strip()
    s = s.replace("²", " 2 ").replace("³", " 3 ")
    s = re.sub(r"[⁻¹₀-₉_()\[\]/\-·\\%|]", " ", s)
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
        (r"duoc chon tinh|selected for", "selected_f1f2"),
        (r"tieu chi phap quy|tieu chi.*fda", "tieu_chi_phap_quy"),
        (r"gia tri thuc te|observed value", "gia_tri_thuc_te"),
        (r"trang thai|compliance status", "trang_thai_phap_quy"),
        (r"r mean|mean.*ref", "r_mean"),
        (r"t mean|mean.*test", "t_mean"),
        (r"r cv|cv.*ref", "r_cv"),
        (r"t cv|cv.*test", "t_cv"),
        (r"\br n\b|n_r|so vien r", "r_n"),
        (r"\bt n\b|n_t|so vien t", "t_n"),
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
        (r"gia tri f|f statistic|\bf stat\b", "gia_tri_f"),
        (r"p value|p val|\bp\b", "p_value"),
        (r"chi tieu pk|pk endpoint", "chi_tieu_pk"),
        (r"thuoc doi chieu|reference product", "thuoc_doi_chieu"),
        (r"thuoc thu nghiem|test product", "thuoc_thu_nghiem"),
        (r"ty so t r|t/r ratio", "ty_so_tr"),
        (r"ci duoi|ci lower", "ci_90_lower"),
        (r"ci tren|ci upper", "ci_90_upper"),
        (r"\brmse\b", "rmse"),
        (r"thoi gian|time|t_obs|t_vivo|t_vitro", "thoi_gian"),
        (r"nong do|conc|c_obs|c_plasma", "nong_do"),
        (r"so ngan|n_comp|compartment", "so_ngan"),
        (r"\bwss\b|\bssr\b|sum of square", "wss"),
        (r"r2_adj|r2 hieu chinh|adjusted r", "r2_adj"),
        (r"\br2\b|he so xac dinh|r squared", "r2"),
        (r"\baic\b|akaike", "aic"),
        (r"\bbic\b|schwarz|bayesian", "bic"),
        (r"\bvc\b|central volume", "vc"),
        (r"\bvdss\b|steady state volume", "vdss"),
        (r"\bcl\b|clearance|thanh thai", "cl"),
        (r"\bk10\b", "k10"),
        (r"\bk12\b", "k12"),
        (r"\bk21\b", "k21"),
        (r"t1/2|ban thai|half life", "t1_2"),
        (r"auc_0_inf|auc 0 inf|auc toan phan", "auc_0_inf"),
        (r"mrt_iv|mrt iv", "mrt_iv"),
        (r"cong thuc|formulation", "cong_thuc"),
        (r"lieu|dose", "lieu_oral"),
        (r"pe cmax|sai so cmax", "pe_cmax"),
        (r"cmax thuc nghiem|cmax_obs|cmax obs", "cmax_obs"),
        (r"cmax du doan|cmax_pred|cmax pred", "cmax_pred"),
        (r"\bcmax\b", "cmax"),
        (r"\btmax\b", "tmax"),
        (r"lambda_z|lambda z|\blz\b", "lambda_z"),
        (r"pe auc|sai so auc", "pe_auc"),
        (r"auc_0_t|auc 0 t", "auc_0_t"),
        (r"auc thuc nghiem|auc_obs|auc obs", "auc_obs"),
        (r"auc du doan|auc_pred|auc pred", "auc_pred"),
        (r"ngoai suy|extrap", "pct_auc_extrap"),
        (r"aumc", "aumc_0_inf"),
        (r"mrt_oral|mrt oral", "mrt_oral"),
        (r"sinh kha dung|bioavail|\bf\b", "sinh_kha_dung_f"),
        (r"f_abs|pct_f_abs|%f_abs", "pct_f_abs"),
        (r"a_abs.*hieu chinh", "a_abs_hieu_chinh"),
        (r"hieu chinh binh nguyen", "hieu_chinh_binh_nguyen"),
        (r"v_elim|thai tru.*michaelis", "v_elim"),
        (r"r_in|toc do hap thu", "r_in"),
        (r"hoa tan|dissolution|f_diss|pct_diss", "pct_diss"),
        (r"f_inf|cuc dai", "f_inf"),
        (r"\babc\b|dien tich phan bu", "abc_area"),
        (r"mdt_vitro|mdt", "mdt_vitro"),
        (r"mo hinh toi uu|best model", "mo_hinh_toi_uu"),
        (r"\bf1\b|difference factor", "f1_score"),
        (r"\bf2\b|similarity factor", "f2_score"),
        (r"level a|muc a", "level_a"),
        (r"levy", "levy_plot"),
        (r"he so goc|slope", "he_so_goc"),
        (r"he so chan|intercept", "he_so_chan"),
        (r"mat_vivo|mat", "mat_vivo"),
        (r"ket luan fda|fda outcome|ket luan", "ket_luan_fda"),
        (r"cmax,ss|cmax ss", "cmax_ss"),
        (r"cmin,ss|cmin ss", "cmin_ss"),
        (r"cavg,ss|cavg ss", "cavg_ss"),
        (r"\bptf\b|dao dong", "ptf"),
        (r"\brac\b|tich luy", "rac"),
        (r"thong so.*duoc dong|thong so.*pk", "thong_so_pk"),
        (r"cong thuc moi", "cong_thuc_moi"),
        (r"cong thuc co so", "cong_thuc_co_so"),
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
        (r"p\(be\)|p_be|xac suat be", "p_be"),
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
        entry = find_glossary_entry(c_str)
        help_text = entry["short_help"] if entry else f"Thông số: {c_str}"

        # Xác định kiểu cột số hay text
        c_lower = c_str.lower()
        if any(k in c_lower for k in ("tên", "công thức", "mô hình", "kết luận", "đánh giá", "authority", "design")):
            config[c] = st.column_config.TextColumn(
                c_str,
                help=help_text,
            )
        elif any(k in c_lower for k in ("k10", "k12", "k21", "k13", "k31", "λz", "r²", "wss", "f_abs", "r_in", "p-value")):
            config[c] = st.column_config.NumberColumn(
                c_str,
                help=help_text,
                format="%.4f",
            )
        elif any(k in c_lower for k in ("cmax", "cl", "auc", "aumc")):
            config[c] = st.column_config.NumberColumn(
                c_str,
                help=help_text,
                format="%.3f",
            )
        else:
            config[c] = st.column_config.NumberColumn(
                c_str,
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
                col_display = f'<strong style="color: inherit; font-size: 0.88rem; font-weight: 600;">{html.escape(str(col_name))}</strong>'
                name_en_display = f'<span style="color: rgba(100, 116, 139, 0.95); font-style: italic; font-size: 0.85rem;">{html.escape(str(item.get("name_en", "")))}</span>'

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
                        f'{html.escape(unit_val)}</code>'
                    )

                meaning_html = _format_markdown_inline(item.get("meaning", ""))
                guidance_text = item.get("guidance", "").strip()
                if guidance_text and guidance_text not in ("-", "—", "Tham khảo tài liệu hướng dẫn tương ứng."):
                    guidance_html = _format_markdown_inline(guidance_text)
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
        return f"{entry['meaning']} (Đơn vị: {entry['unit']}). {entry['guidance']}"
    return default_help
