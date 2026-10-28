# ĐẶC TẢ KỸ THUẬT & KẾ HOẠCH TRIỂN KHAI ỨNG DỤNG GIẢNG DẠY DƯỢC ĐỘNG HỌC (PK), TƯƠNG ĐƯƠNG SINH HỌC (BE) VÀ TƯƠNG QUAN IN VITRO - IN VIVO (IVIVC)

> **Tài liệu dành cho AI Agent (Antigravity):** Đây là tài liệu đặc tả kỹ thuật toàn diện (Master Specification). Khi triển khai mã nguồn, cần tuân thủ nghiêm ngặt kiến trúc quản lý trạng thái (`st.session_state`), chuẩn toán học dược động học, hướng dẫn của FDA (1997) về IVIVC, và yêu cầu giao diện tiếng Việt 100% có bảng trợ giúp ngữ cảnh bên phải.

---

## 1. TỔNG QUAN DỰ ÁN & YÊU CẦU CỐT LÕI

### 1.1. Mục tiêu ứng dụng
Xây dựng phần mềm web tương tác bằng **Python + Streamlit** phục vụ giảng dạy đại học và sau đại học về:
1. Mô hình hóa dược động học ngăn (Compartmental PK Modeling: $1, 2, 3$ ngăn) cho đường tĩnh mạch/tham chiếu và đường uống.
2. Các phương pháp giải chập (Deconvolution: Wagner-Nelson, Loo-Riegelman, Giải chập số học) để xác định tốc độ và mức độ hấp thu *in vivo*.
3. Mô hình hóa động học hòa tan *in vitro* và đánh giá độ tương đồng ($f_2$).
4. Thiết lập tương quan *In Vitro - In Vivo* (IVIVC) đầy đủ các mức **Level A, Level B, Level C (đơn điểm & đa điểm), và Level D** theo hướng dẫn của FDA, bao gồm kỹ thuật co giãn thời gian qua **Levy Plot**.
5. Thẩm định nội (Internal Validation) và thẩm định ngoại (External Validation) mô hình IVIVC thông qua phép chập (Convolution) và đánh giá sai số dự đoán phần trăm ($\%PE$).
6. Ứng dụng IVIVC để dự đoán nồng độ thuốc trong huyết tương ($C_{plasma}$) khi dùng đơn liều, đa liều và thiết lập không gian an toàn sinh học (Safe Space / Dissolution Specifications) cho đánh giá Tương đương sinh học (BE).

### 1.2. Ngôn ngữ hiển thị
- **100% Giao diện người dùng (UI) bằng tiếng Việt** chuẩn thuật ngữ Dược học và Sinh dược học (ví dụ: *Hàm đáp ứng xung đơn vị, Thể tích phân bố biểu kiến, Độ thanh thải, Giải chập, Phép chập, Thẩm định nội/ngoại, Hệ số tương đồng*).
- Giữ nguyên ký hiệu quốc tế trong ngoặc đơn cho các thuật ngữ viết tắt chuẩn: $AUC$, $C_{max}$, $T_{max}$, $MRT$, $MDT$, $AIC$, $R^2_{adj}$, $UIR$, $\%PE$.

---

## 2. KIẾN TRÚC GIAO DIỆN & BẢNG "TRỢ GIÚP" NGỮ CẢNH (CONTEXT-AWARE RIGHT SIDE PANE)

### 2.1. Bố cục màn hình (Layout Architecture)
Sử dụng `st.set_page_config(layout="wide")`. Trên thanh công cụ trên cùng hoặc Sidebar có nút gạt (Toggle) **`Hiển thị Bảng Trợ giúp Lý thuyết (Bên phải)`** lưu trạng thái vào `st.session_state["show_help_pane"]`.
- Khi **BẬT** trợ giúp: Chia màn hình chính thành $2$ cột bằng `main_col, help_col = st.columns([0.68, 0.32], gap="large")`.
  - `main_col` (chiếm $68\%$ chiều rộng): Hiển thị thanh điều hướng $6$ phân hệ (Tab $1 \rightarrow 6$), bảng nhập liệu, nút bấm tính toán, bảng kết quả và đồ thị.
  - `help_col` (chiếm $32\%$ chiều rộng): Là **Right Side Pane (Bảng Trợ giúp Ngữ cảnh)** được đóng khung (`st.container(border=True)`).
- Khi **TẮT** trợ giúp: `main_col` mở rộng ra $100\%$ chiều rộng màn hình để tối ưu không gian quan sát đồ thị lớn.

### 2.2. Nội dung Bảng Trợ giúp Ngữ cảnh (Right Side Pane)
Nội dung trong `help_col` tự động thay đổi theo **Phân hệ (Tab) đang mở** và **Mô hình/Phương pháp người dùng đang chọn** trong phân hệ đó. Cấu trúc chuẩn của Bảng Trợ giúp gồm $4$ thẻ gập (`st.expander` mở sẵn thẻ đầu tiên):
1. **Sơ đồ Minh họa (Visual Diagrams):**
   - Hiển thị sơ đồ khối bằng `graphviz` hoặc hình vẽ vector `SVG` nhúng trực tiếp:
     - *Tại Tab 1 & 2:* Sơ đồ mô hình $1$ ngăn, $2$ ngăn, $3$ ngăn với mũi tên chỉ hằng số tốc độ $k_a, k_{10}, k_{12}, k_{21}, k_{13}, k_{31}$, ngăn trung tâm ($V_c, C_c$) và ngăn ngoại vi ($V_p, C_p$).
     - *Tại Tab 2 (Giải chập):* Sơ đồ khối hệ thống tuyến tính bất biến theo thời gian (LTI System): Đầu vào $R_{in}(t) \rightarrow$ Hệ thống phân bố/thải trừ $UIR(t) \rightarrow$ Đầu ra $C_{oral}(t)$.
     - *Tại Tab 4 & 5:* Sơ đồ quy trình kết nối *In Vitro* $\xrightarrow{\text{IVIVC}}$ Đầu vào *In Vivo* $\xrightarrow{\text{Convolution}}$ Đường cong $C_{plasma}$ dự đoán.
2. **Phương trình Toán học & Giải thích Biến số (Equations & Nomenclature):**
   - Hiển thị bằng `st.latex` các phương trình vi phân ($\frac{dX}{dt}$) và phương trình tích phân $C(t)$ đang được chọn.
   - Bảng chú giải rõ từng đại lượng kèm **đơn vị chuẩn** (ví dụ: $k_{10}$ [$\text{h}^{-1}$]: Hằng số tốc độ thải trừ bậc $1$ khỏi ngăn trung tâm).
3. **Tóm tắt Lý thuyết & Tiêu chuẩn FDA (Theory & Regulatory Criteria):**
   - Giải thích ý nghĩa thống kê của $AIC$, $R^2_{adj}$, cách chọn trọng số ($1, 1/Y, 1/Y^2$).
   - Trích dẫn tiêu chuẩn đánh giá của FDA (1997) tương ứng với bước đang làm (ví dụ: điều kiện sử dụng Wagner-Nelson so với Loo-Riegelman; tiêu chuẩn đạt thẩm định nội $\%PE \le 10\%$).
4. **Từ điển Thuật ngữ Nhanh (Quick Glossary):**
   - Giải thích ngắn gọn các khái niệm dễ nhầm lẫn (ví dụ: sự khác biệt giữa $F(t)$ - sinh khả dụng tích lũy tuyệt đối và $F_{abs}(t)$ - phân suất liều hấp thu được chuẩn hóa về $100\%$).

---

## 3. GIẢI PHÁP KỸ THUẬT CHỐNG MẤT DỮ LIỆU TRÊN STREAMLIT (STATE PERSISTENCE ARCHITECTURE)

### 3.1. Nguyên nhân gây mất dữ liệu trên Streamlit
1. Khi dùng `st.data_editor`, các chỉnh sửa của người dùng (thêm dòng, xóa dòng, sửa ô) chỉ lưu tạm trong bộ nhớ nội bộ của widget nếu không được đồng bộ ngay lập tức về một `pd.DataFrame` gốc trong `st.session_state`.
2. Khi chuyển đổi giữa các màn hình hoặc khi bật/tắt Bảng Trợ giúp bên phải, Streamlit thực hiện chạy lại toàn bộ script (`rerun`). Nếu widget bị ẩn đi hoặc khởi tạo lại từ dữ liệu mặc định, mọi chỉnh sửa của người dùng sẽ bị xóa sạch.

### 3.2. Quy tắc Bắt buộc cho Antigravity khi lập trình Quản lý Trạng thái
1. **Khởi tạo tập trung (Centralized State Initialization):**
   - Tạo module `core/state_manager.py` chứa hàm `init_session_state()` được gọi ngay dòng đầu tiên của `app.py`.
   - Tất cả bảng dữ liệu gốc phải được lưu dưới dạng `pd.DataFrame` độc lập trong `st.session_state` (ví dụ: `st.session_state["df_iv"]`, `st.session_state["df_oral_dict"]`, `st.session_state["df_diss_dict"]`, `st.session_state["df_ext_val"]`, `st.session_state["df_pred_diss"]`).
2. **Bảo vệ khóa Widget (Widget Key Protection):**
   - Sử dụng điều hướng phân hệ bằng `st.segmented_control` hoặc `st.radio(..., horizontal=True)` kết hợp với việc sao lưu trạng thái ở đầu mỗi lần chạy:
     ```python
     for key in list(st.session_state.keys()):
         if key.startswith("persist_"):
             st.session_state[key] = st.session_state[key]
     ```
3. **Wrapper Bảng Dữ liệu Bền vững (`components/persistent_data_editor.py`):**
   - **Tuyệt đối không** gán trực tiếp `df = st.data_editor(default_df)`.
   - Phải viết một hàm dùng chung `render_persistent_editor(state_df_key: str, editor_key: str, column_config: dict)`:
     - Sử dụng một biến trung gian `version_counter` (ví dụ: `f"{editor_key}_v{st.session_state[version_key]}"`).
     - Khi người dùng sửa bảng, hàm callback `on_change` sẽ đọc dictionary thay đổi từ `st.session_state[current_editor_key]` (gồm `edited_rows`, `added_rows`, `deleted_rows`), cập nhật trực tiếp vào `st.session_state[state_df_key]` (DataFrame gốc), sau đó tăng `version_counter` hoặc giữ đồng bộ hoàn toàn.
     - Khi người dùng nhấn `"Tải dữ liệu mẫu (Demo)"` hoặc `"Tải lên file CSV/Excel"`, chương trình ghi đè `st.session_state[state_df_key]` và tăng `version_counter` lên $1$ để ép `st.data_editor` làm mới giao diện mà không bị xung đột trạng thái.
4. **Tính năng Lưu / Khôi phục Phiên làm việc (Project Save/Load JSON):**
   - Trên Sidebar, cung cấp nút **`Lưu toàn bộ dự án (.json)`** và **`Mở dự án đã lưu (.json)`**. Toàn bộ dữ liệu bảng và kết quả mô hình trong `st.session_state` được tuần tự hóa (serialize) ra file JSON để giảng viên và sinh viên có thể lưu bài tập về máy tính cá nhân và mở lại bất cứ lúc nào.

---

## 4. THIẾT KẾ CHI TIẾT 6 PHÂN HỆ CHỨC NĂNG (TAB 1 - TAB 6)

### Phân hệ 1 (Tab 1): Dược động học Tĩnh mạch / Tham chiếu (UIR Modeling)
- **Mục đích:** Xác định các thông số dược động học hệ thống (phân bố, thải trừ) và thiết lập hàm đáp ứng xung đơn vị $UIR(t) = c_{\delta}(t)$ làm tham chiếu cho giải chập ở Tab 2 và phép chập ở Tab 5, 6.
- **Nhập liệu:**
  - Chọn đường dùng tham chiếu: `Tiêm tĩnh mạch nhanh (IV Bolus)`, `Truyền tĩnh mạch (IV Infusion - nhập thêm thời gian truyền T_inf)`, hoặc `Dung dịch uống / Dạng giải phóng ngay (Oral Solution / IR)`.
  - Nhập Liều dùng ($D_{ref}$) và Đơn vị liều ($\text{mg}$), Đơn vị nồng độ ($\text{ng/mL}$ hoặc $\text{mg/L}$), Đơn vị thời gian ($\text{h}$).
  - Bảng dữ liệu `Thời gian (h)` và `Nồng độ huyết tương` (cho phép thêm/xóa dòng, sửa trực tiếp, dán từ Excel, upload CSV/XLSX, hoặc bấm nút nạp dữ liệu Demo).
  - Chọn trọng số hồi quy phi tuyến: Đồng nhất ($w_i = 1$), Tỷ lệ nghịch nồng độ ($w_i = 1/Y_{obs}$), hoặc Bình phương nghịch đảo ($w_i = 1/Y_{obs}^2$).
- **Xử lý toán học & Mô hình:**
  - Tự động tính giá trị khởi tạo (Initial Parameter Guessing) bằng phương pháp tách phần dư (Method of Residuals / Feathering) trước khi đưa vào `scipy.optimize.curve_fit` để đảm bảo hội tụ.
  - Khớp đồng thời $3$ mô hình:
    - **Mô hình 1 ngăn:** $C(t) = A_1 e^{-\lambda_1 t}$ (với IV Bolus).
    - **Mô hình 2 ngăn:** $C(t) = A_1 e^{-\lambda_1 t} + A_2 e^{-\lambda_2 t}$.
    - **Mô hình 3 ngăn:** $C(t) = A_1 e^{-\lambda_1 t} + A_2 e^{-\lambda_2 t} + A_3 e^{-\lambda_3 t}$.
    *(Biến đổi tương ứng với công thức truyền tĩnh mạch trong khoảng $t \le T_{inf}$ và $t > T_{inf}$).*
  - Quy đổi từ thông số vĩ mô ($A_i, \lambda_i$) sang thông số vi mô ($k_{10}, k_{12}, k_{21}, k_{13}, k_{31}$) và thông số dược động học: $V_c$, $V_{dss}$, $CL$, $AUC_{0-\infty}$, $t_{1/2,\lambda_z}$, $MRT$.
  - Tính bộ chỉ số đánh giá độ phù hợp (Goodness-of-Fit):
    $$WSS = \sum_{i=1}^{N} w_i (Y_{obs,i} - Y_{pred,i})^2$$
    $$R^2_{adj} = 1 - \frac{(1 - R^2)(N - 1)}{N - p - 1}$$
    $$AIC = N \ln(WSS) + 2p \quad ; \quad BIC = N \ln(WSS) + p \ln(N)$$
- **Hiển thị & Lựa chọn:**
  - Đồ thị so sánh $3$ mô hình trên thang tuyến tính (Linear) và bán lôgarit (Semi-log) + Đồ thị phần dư chuẩn hóa (Weighted Residuals vs. Time).
  - Bảng so sánh thông số và chỉ số $R^2, R^2_{adj}, AIC, BIC$ giữa $3$ ngăn (tự động tô màu xanh dòng có $AIC$ nhỏ nhất).
  - Nút chọn mô hình chính thức để lưu hàm $UIR(t)$ và các hằng số $k_{10}, k_{12}, k_{21}, V_c$ sang Tab 2, Tab 5 và Tab 6.

---

### Phân hệ 2 (Tab 2): Dược động học Đường uống & Giải chập (Deconvolution)
- **Mục đích:** Phân tích dữ liệu $C_{plasma}$ đường uống của nhiều công thức có tốc độ giải phóng khác nhau (ví dụ: Giải phóng Chậm - `Slow`, Trung bình - `Medium`, Nhanh - `Fast`) và giải chập để thu được đường cong hấp thu *in vivo*.
- **Nhập liệu:**
  - Quản lý danh sách công thức thuốc (mặc định có $3$ công thức: `Công thức A (Chậm)`, `Công thức B (Trung bình)`, `Công thức C (Nhanh)`; cho phép người dùng thêm/xóa công thức mới).
  - Mỗi công thức có bảng dữ liệu `Thời gian (h)` - `Nồng độ` và thông số Liều uống ($D_{oral}$).
- **Phần 2.1 - Mô hình hóa Ngăn Đường uống & Phân tích Không ngăn (NCA):**
  - Tính thông số NCA chuẩn cho từng công thức: $C_{max}, T_{max}, \lambda_z, t_{1/2}, AUC_{0-t}, AUC_{0-\infty}, AUMC_{0-\infty}, MRT_{oral}$, và Sinh khả dụng tuyệt đối:
    $$F = \frac{AUC_{0-\infty, oral} \times D_{IV}}{AUC_{0-\infty, IV} \times D_{oral}}$$
  - Cho phép khớp dữ liệu từng công thức với mô hình $1, 2, 3$ ngăn hấp thu bậc $1$ (có hoặc không có thời gian tiềm tàng $T_{lag}$), hiển thị $k_a, T_{lag}, R^2, R^2_{adj}, AIC$.
- **Phần 2.2 - Giải chập (Deconvolution) xác định Động học Hấp thu:**
  - Cung cấp $3$ phương pháp giải chập (cho phép chạy từng phương pháp hoặc chạy đồng thời để sinh viên so sánh):
    1. **Phương pháp Wagner-Nelson (Mô hình 1 ngăn):** Lấy $k_{10}$ từ Tab 1 (hoặc $\lambda_z$ từ chính đường uống nếu không có IV):
       $$F_{abs}(t) = \frac{C(t) + k_{10} \int_{0}^{t} C(\tau)d\tau}{k_{10} \int_{0}^{\infty} C(\tau)d\tau}$$
    2. **Phương pháp Loo-Riegelman (Mô hình 2 ngăn):** Sử dụng $k_{10}, k_{12}, k_{21}$ từ Tab 1. Tính nồng độ biểu kiến trong ngăn ngoại vi $\frac{X_p(t)}{V_c}$ bằng công thức xấp xỉ hình thang tuyến tính chính xác (Proost 1985):
       $$F_{abs}(t) = \frac{C(t) + \frac{X_p(t)}{V_c} + k_{10} \int_{0}^{t} C(\tau)d\tau}{k_{10} \int_{0}^{\infty} C(\tau)d\tau}$$
    3. **Giải chập Số học (Numerical Deconvolution - Không phụ thuộc mô hình ngăn):**
       - Giải phương trình tích phân Volterra từ hàm $c_{\delta}(t)$ ở Tab 1:
         $$C_{oral}(t) = \int_{0}^{t} R_{in}(\tau) \cdot c_{\delta}(t - \tau) d\tau$$
       - Sử dụng phương pháp ma trận bậc thang (Staircase Input Rate / Point-Area deconvolution) kết hợp điều chuẩn Tikhonov nhẹ để xuất ra cả **Tốc độ hấp thu tức thời** $R_{in}(t)$ ($\text{mg/h}$) và **Lượng hấp thu tích lũy** $A_{abs}(t)$.
- **Đầu ra:**
  - Hiển thị song song $2$ đại lượng:
    - Phần trăm liều vào tuần hoàn chung: $\%F(t) = \frac{A_{abs}(t)}{D_{oral}} \times 100\%$ (tiệm cận về $F \times 100\%$).
    - Phân suất hấp thu chuẩn hóa: $\%F_{abs}(t) = \frac{A_{abs}(t)}{A_{abs,\infty}} \times 100\%$ (tiệm cận về $100\%$, dùng để lập tương quan với $\%$ hòa tan ở Tab 4).
  - Bảng mở rộng `"Xem chi tiết các bước tính trung gian"` (hiển thị từng cột $\Delta AUC$, $k_{10} \cdot AUC_{0-t}$, $X_p/V_c$ để sinh viên đối chiếu kết quả tính tay).

---

### Phân hệ 3 (Tab 3): Mô hình hóa Hòa tan In Vitro (Dissolution Modeling)
- **Mục đích:** Phân tích dữ liệu hòa tan *in vitro* của các công thức thuốc ở Tab 2, kiểm tra sự khác biệt bằng hệ số $f_2$ và khớp các phương trình động học hòa tan để nội suy liên tục.
- **Nhập liệu:**
  - Bảng dữ liệu `Thời gian (h)` và `% Hòa tan (% Dissolved)` cho từng công thức tương ứng với Tab 2.
- **Xử lý toán học:**
  1. **Ma trận Hệ số tương đồng $f_2$ và Hệ số khác biệt $f_1$:**
     $$f_2 = 50 \cdot \log_{10} \left\{ \left[ 1 + \frac{1}{n}\sum_{t=1}^{n} (R_t - T_t)^2 \right]^{-0.5} \times 100 \right\}$$
     - Đánh giá theo hướng dẫn FDA: Để xây dựng IVIVC bền vững, các công thức cần có tốc độ hòa tan khác biệt rõ rệt ($f_2 < 50$ hoặc chênh lệch trung bình $\ge 10\%$).
  2. **Tính Thời gian hòa tan trung bình ($MDT_{vitro}$):** Bằng phương pháp diện tích ABC (Area Between Curves).
  3. **Khớp các Mô hình Động học Hòa tan:**
     - **Weibull:** $F_{diss}(t) = F_{max} \left[ 1 - \exp\left( -\frac{(t - T_{lag})^\beta}{\alpha} \right) \right]$
     - **Hill (Sigmoid $E_{max}$):** $F_{diss}(t) = F_{max} \frac{(t - T_{lag})^\gamma}{t_{50}^\gamma + (t - T_{lag})^\gamma}$
     - **Wagner (Bậc 1 có $F_{max}$):** $F_{diss}(t) = F_{max} \left[ 1 - \exp\left(-k_d (t - T_{lag})\right) \right]$
     - **Korsmeyer-Peppas:** $F_{diss}(t) = k_{KP} \cdot t^n$ (kèm cảnh báo lý thuyết chỉ áp dụng cho phần đường cong $F_{diss} \le 60\%$)
     - **Higuchi:** $F_{diss}(t) = k_H \sqrt{t}$
     - **Makoid-Banakar:** $F_{diss}(t) = k_{MB} \cdot t^n \exp(-c \cdot t)$
- **Đầu ra:**
  - Bảng xếp hạng các mô hình theo $AIC, BIC, R^2, R^2_{adj}$ cho từng công thức.
  - Người dùng chọn mô hình hòa tan đại diện tốt nhất (hoặc chọn nội suy PCHIP đơn điệu từng khúc) để truyền hàm $F_{diss}(t)$ sang Tab 4.

---

### Phân hệ 4 (Tab 4): Thiết lập Tương quan In Vitro - In Vivo (IVIVC Mức A, B, C, Đa mức C, D)
- **Mục đích:** Thiết lập và minh họa đầy đủ hệ thống phân loại tương quan của FDA (1997), trọng tâm là Level A có sử dụng **Levy Plot** để đồng bộ thang thời gian.
- **Cấu trúc hiển thị gồm 4 Sub-tabs (hoặc 4 phần trực quan):**

  1. **Mức A (Level A Correlation - Tương quan Điểm - Điểm) & Levy Plot:**
     - **Xây dựng Levy Plot:**
       - Tại các phân suất giải phóng/hấp thu định trước ($10\%, 20\%, 30\%, \dots, 90\%$), dùng hàm ngược của mô hình hòa tan (Tab 3) và nội suy đơn điệu PCHIP của đường hấp thu (Tab 2) để tìm các cặp thời gian tương ứng $(t_{vitro}, t_{vivo})$ cho tất cả các công thức.
       - Vẽ đồ thị **Levy Plot** ($t_{vivo}$ theo $t_{vitro}$) và thực hiện hồi quy tuyến tính gộp chung:
         $$t_{vivo} = a + b \cdot t_{vitro}$$
         *(Trong đó $a$ là độ trễ thời gian Time-shift, $b$ là hệ số co giãn thời gian Time-scaling factor. Nhấn mạnh quy định của FDA: hệ số $a, b$ phải đồng nhất cho mọi công thức).*
     - **Phương trình Tương quan Level A:**
       - Cho phép chọn: `Không co giãn thời gian (Direct t_vivo = t_vitro)` hoặc `Có co giãn thời gian qua Levy Plot`.
       - Thực hiện hồi quy tuyến tính gộp toàn bộ điểm dữ liệu của các công thức dùng xây dựng mô hình:
         $$\%F_{abs}(t_{vivo}) = \text{Slope} \times \%F_{diss}(t_{vitro\_scaled}) + \text{Intercept}$$
       - Xuất phương trình, $R^2$, sai số chuẩn của hệ số góc, khoảng tin cậy $95\%$, $p\text{-value}$ và biểu đồ phân tán kèm dải tin cậy.

  2. **Mức B (Level B Correlation - Tương quan Thời gian Lưu / Hòa tan Trung bình):**
     - Tính tự động từ dữ liệu Tab 2 và Tab 3 cho các công thức:
       - *In vitro:* Thời gian hòa tan trung bình ($MDT_{vitro}$).
       - *In vivo:* Thời gian lưu trung bình ($MRT_{oral}$) và Thời gian hấp thu trung bình ($MAT = MRT_{oral} - MRT_{IV}$).
     - Vẽ đồ thị và hồi quy tuyến tính giữa $MRT_{oral}$ (hoặc $MAT$) với $MDT_{vitro}$. Giải thích rõ trong Bảng Trợ giúp vì sao Level B không phản ánh duy nhất một đường cong nồng độ huyết tương.

  3. **Mức C Đơn điểm & Đa điểm (Single & Multiple Level C Correlation):**
     - **Đơn điểm (Single-point Level C):** Cho phép sinh viên chọn $1$ thời điểm lấy mẫu hòa tan (ví dụ: $t = 2\text{ h}$ hoặc $t = 4\text{ h}$) và chọn $1$ thông số dược động học ($C_{max}$ hoặc $AUC_{0-t}$ hoặc $AUC_{0-\infty}$) để vẽ đường hồi quy tuyến tính qua các công thức.
     - **Đa điểm (Multiple Level C):** Cho phép chọn nhiều thời điểm hòa tan (tối thiểu $3$ thời điểm ở giai đoạn đầu, giữa và cuối quá trình hòa tan, ví dụ $t_1, t_2, t_3$ ứng với khoảng $25\%, 50\%, 80\%$ hòa tan) và hiển thị ma trận tương quan đồng thời với cả $C_{max}$ và $AUC$. Giải thích điều kiện FDA cho phép dùng Multiple Level C để xin miễn thử tương đương sinh học (Biowaiver) tương tự Level A.

  4. **Mức D (Level D Correlation - Tương quan Thứ bậc / Bán định lượng):**
     - Hiển thị bảng xếp hạng thứ tự (Rank-Order Table) và biểu đồ cột ghép so sánh tốc độ hòa tan *in vitro* (`Chậm` < `Trung bình` < `Nhanh`) với thứ tự $C_{max}$ hoặc tốc độ hấp thu *in vivo*.
     - Tính hệ số tương quan hạng Spearman ($\rho_s$) và Kendall ($\tau_k$). Ghi chú rõ đây là mức tương quan định tính hỗ trợ phát triển công thức ban đầu, không dùng cho mục đích pháp quy thay thế BE.

---

### Phân hệ 5 (Tab 5): Thẩm định Nội và Ngoại Mô hình IVIVC (Internal & External Validation)
- **Mục đích:** Sử dụng mô hình IVIVC Level A vừa thiết lập ở Tab 4 và phép chập (Convolution) với hàm $UIR(t)$ ở Tab 1 để tái tạo đường cong nồng độ $C_{plasma}(t)$ từ dữ liệu hòa tan, từ đó đánh giá tính dự đoán của mô hình theo chuẩn FDA.
- **Thuật toán Phép chập chuẩn (Reverse Prediction Pipeline):**
  1. Từ dữ liệu hòa tan thực nghiệm (hoặc đường cong khớp ở Tab 3) $\%F_{diss}(t_{vitro})$, quy đổi sang thang thời gian *in vivo* qua phương trình Levy Plot: $t_{vivo} = a + b \cdot t_{vitro}$.
  2. Áp dụng phương trình hồi quy Level A để tính phân suất hấp thu dự đoán: $\%F_{abs,pred}(t)$. Giới hạn giá trị trong đoạn $[0\%, 100\%]$.
  3. Nhân với Liều dùng $D_{oral}$ và Sinh khả dụng trung bình $F$ để thu được lượng thuốc hấp thu tích lũy dự đoán: $A_{abs,pred}(t) = D_{oral} \cdot F \cdot \frac{\%F_{abs,pred}(t)}{100}$.
  4. Nội suy trên lưới thời gian mịn ($\Delta t = 0.01\text{ h}$) và lấy đạo hàm số học bậc nhất để thu được tốc độ đầu vào dự đoán:
     $$R_{in,pred}(t) = \frac{d A_{abs,pred}(t)}{dt}$$
  5. Thực hiện phép tích phân chập (Numerical Convolution) với hàm đáp ứng xung đơn vị $c_{\delta}(t)$ từ Tab 1:
     $$C_{pred}(t) = \int_{0}^{t} R_{in,pred}(\tau) \cdot c_{\delta}(t - \tau) d\tau$$
  6. Trích xuất giá trị $C_{pred}(t)$ tại đúng các mốc thời gian lấy mẫu máu thực nghiệm để tính $C_{max,pred}$ và $AUC_{0-t,pred}$ bằng quy tắc hình thang.
- **Phần 5.1 - Thẩm định Nội (Internal Predictability):**
  - Tự động chạy cho tất cả các công thức đã dùng để xây dựng IVIVC ở Tab 4 (ví dụ: Chậm, Trung bình, Nhanh).
  - Tính sai số dự đoán phần trăm ($\%PE$) cho từng công thức:
    $$\%PE_{\theta} = \frac{|\theta_{obs} - \theta_{pred}|}{\theta_{obs}} \times 100\% \quad (\text{với } \theta \in \{C_{max}, AUC_{0-t}\})$$
  - Kết luận tự động theo FDA: **ĐẠT (PASS)** khi $\%PE$ trung bình (Mean $\%PE$) $\le 10\%$ **VÀ** không có công thức đơn lẻ nào có $\%PE > 15\%$.
- **Phần 5.2 - Thẩm định Ngoại (External Predictability):**
  - Cung cấp bảng nhập liệu bền vững (có sẵn dữ liệu Demo của một lô công thức kiểm định độc lập, ví dụ: `Công thức Kiểm định Ngoại - Moderate-Fast`) gồm:
    - Bảng dữ liệu Hòa tan *in vitro* của công thức mới.
    - Bảng dữ liệu $C_{plasma}$ thực nghiệm của công thức mới.
  - Chạy phép chập dự đoán $C_{pred}(t)$, vẽ đồ thị chồng lấp giữa $C_{obs}$ và $C_{pred}$, tính $\%PE_{Cmax}$ và $\%PE_{AUC}$.
  - Kết luận tự động theo FDA:
    - $\%PE \le 10\%$: **ĐẠT (PASS)** - Thiết lập thành công khả năng dự đoán ngoại.
    - $10\% < \%PE \le 20\%$: **KHÔNG KẾT LUẬN ĐƯỢC (INCONCLUSIVE)** - Cần bổ sung dữ liệu nghiên cứu thêm.
    - $\%PE > 20\%$: **KHÔNG ĐẠT (FAIL)** - Mô hình IVIVC không đủ khả năng dự đoán ngoại.

---

### Phân hệ 6 (Tab 6): Dự đoán $C_{plasma}$ (Đơn liều, Đa liều) & Thiết lập Tiêu chuẩn Hòa tan / BE
- **Mục đích:** Ứng dụng mô hình IVIVC đã thẩm định để dự đoán dược động học cho công thức mới chỉ từ số liệu hòa tan *in vitro*, mô phỏng chế độ đa liều và đánh giá Tương đương sinh học *in silico* (Virtual BE / Safe Space).
- **Nhập liệu:**
  - Bảng nhập số liệu hòa tan *in vitro* của thuốc thử nghiệm mới (`Test Formulation`) - hoặc dùng thanh trượt điều chỉnh trực tiếp tham số Weibull ($\alpha, \beta, T_{lag}, F_{max}$) để quan sát sự biến đổi tức thời của đường cong nồng độ máu.
  - Chọn thuốc đối chiếu (`Reference Formulation`): Mặc định lấy công thức đích (ví dụ: `Công thức B - Trung bình` từ Tab 2/Tab 5) hoặc cho phép nhập một đường hòa tan đối chiếu riêng.
- **Chức năng 6.1 - Dự đoán Đơn liều & Đánh giá Tương đương Sinh học Dự đoán (Predicted BE):**
  - Thực hiện phép chập để dự đoán đường cong $C_{plasma}(t)$ đơn liều của thuốc thử (`Test`) và thuốc đối chiếu (`Ref`).
  - Tính tỷ số dự đoán $\frac{C_{max,Test}}{C_{max,Ref}} \times 100\%$ và $\frac{AUC_{Test}}{AUC_{Ref}} \times 100\%$, đối chiếu với khoảng chấp nhận tương đương sinh học $80.00\% - 125.00\%$.
- **Chức năng 6.2 - Mô phỏng Đa liều (Multiple-Dose Simulation & Steady-State):**
  - Nhập thông số chế độ liều: Liều duy trì ($D_m$), Liều nạp ($D_{load}$ - tùy chọn), Khoảng cách đưa thuốc ($\tau$, ví dụ $12\text{ h}$ hoặc $24\text{ h}$), Số liều dùng ($N_{doses}$, ví dụ $7$ hoặc $10$ liều).
  - Áp dụng **Nguyên lý Chồng chất (Principle of Superposition)** trên đường cong đơn liều dự đoán:
    $$C_{multi}(t) = \frac{D_{load}}{D_{single}} C_{single}(t) + \sum_{k=1}^{N_{doses}-1} \frac{D_m}{D_{single}} C_{single}(t - k\tau) \quad (\text{với } t \ge k\tau)$$
  - Vẽ đồ thị nồng độ đa liều theo thời gian (cho phép thêm đường ngang biểu diễn Nồng độ tối thiểu có hiệu quả $MEC$ và Nồng độ tối thiểu gây độc $MTC$ để minh họa cửa sổ trị liệu - Therapeutic Window).
  - Xuất bảng thông số ở trạng thái cân bằng (Steady-State): $C_{max,ss}, C_{min,ss}, C_{avg,ss}, AUC_{0-\tau,ss}$, Hệ số tích lũy ($R_{ac}$), và Độ dao động đỉnh - đáy ($\%Fluctuation = \frac{C_{max,ss} - C_{min,ss}}{C_{avg,ss}} \times 100\%$).
- **Chức năng 6.3 - Thiết lập Tiêu chuẩn Hòa tan & Không gian An toàn (Dissolution Specifications / Safe Space):**
  - Cho phép nhập (hoặc tạo tự động $\pm \Delta\%$ xung quanh công thức chuẩn) hai biên hòa tan: **Giới hạn Trên (Upper Spec Limit)** và **Giới hạn Dưới (Lower Spec Limit)**.
  - Chạy phép chập cho cả hai biên để vẽ dải nồng độ huyết tương dự đoán (Shaded Prediction Band) và kiểm tra quy định của FDA: Chênh lệch $C_{max}$ và $AUC$ dự đoán giữa biên trên và biên dưới không được vượt quá $20\%$.

---

## 5. CÁC TÍNH NĂNG CẢI TIẾN BỔ SUNG PHỤC VỤ GIẢNG DẠY

1. **Chế độ "Hộp trắng Toán học" (White-Box Step-by-Step Inspector):**
   - Khác với các phần mềm thương mại chỉ xuất kết quả cuối, ở mỗi Tab đều có một khung mở rộng **`Xem bảng tính chi tiết từng bước (Dành cho sinh viên đối chiếu bài tập)`**.
   - Hiển thị rõ bảng tính diện tích hình thang từng phân đoạn $\Delta AUC_{t_i - t_{i+1}}$, bảng tính phần dư khi tách pha (Feathering), bảng tính trung gian của Wagner-Nelson và Loo-Riegelman, và bảng nội suy thời gian $(t_{vitro}, t_{vivo})$ tại từng mức phần trăm của Levy Plot.
2. **Bộ Kiểm tra Đồng nhất Đơn vị Tự động (Automatic Dimensional & Unit Resolver):**
   - Trong thực hành giảng dạy, lỗi phổ biến nhất của sinh viên là lệch đơn vị giữa Liều dùng ($\text{mg}$) và Nồng độ ($\text{ng/mL}$ hoặc $\mu\text{g/L}$) dẫn đến thể tích phân bố $V_d$ sai lệch $1000$ lần.
   - Ứng dụng có thanh chọn đơn vị đầu vào và tự động hiển thị **Hệ số quy đổi (Conversion Factor)** ngay trong phần phương trình để sinh viên hiểu cách đồng nhất đơn vị về hệ chuẩn ($\text{mg}$, $\text{L}$, $\text{h}$).
3. **Tính năng Xuất Báo cáo Thực hành cho Sinh viên (One-Click Lab Report Exporter):**
   - Nút bấm xuất toàn bộ kết quả phân tích từ Tab 1 đến Tab 6 (bao gồm thông số người thực hiện, bảng dữ liệu đầu vào, phương trình mô hình đã chọn, bảng kết quả thẩm định $\%PE$ và kết luận) ra file báo cáo **HTML/Markdown** hoặc **Excel đa sheet** để sinh viên nộp bài thực hành.

---

## 6. THIẾT KẾ BỘ DỮ LIỆU MẪU CHUẨN (GROUND-TRUTH DEMO DATASETS)

Để đảm bảo khi giảng viên hoặc sinh viên nhấn nút **`Nạp dữ liệu Demo`** từ Tab 1 đến Tab 6 thì mọi mô hình đều hội tụ đẹp và đạt tiêu chuẩn thẩm định của FDA, module `data/sample_datasets.py` phải tạo sẵn bộ dữ liệu chuẩn có tính nhất quán toán học nội tại (Ground-Truth Synthetic PK/IVIVC Dataset) như sau:

- **Dữ liệu Tab 1 (Tham chiếu IV Bolus):**
  - Liều $D_{IV} = 100\text{ mg}$. Mô hình chuẩn là **2 ngăn** với thông số gốc: $V_c = 10\text{ L}$, $k_{10} = 0.25\text{ h}^{-1}$, $k_{12} = 0.40\text{ h}^{-1}$, $k_{21} = 0.30\text{ h}^{-1}$ (tương ứng hàm hai mũ $C_{IV}(t) = 6.22 e^{-0.80t} + 3.78 e^{-0.15t}\text{ mg/L}$, cộng nhiễu thực nghiệm rất nhỏ $\pm 1.5\%$ tại $12$ mốc thời gian từ $0.25\text{ h}$ đến $24\text{ h}$). Khi khớp trên Tab 1, mô hình $2$ ngăn sẽ cho $AIC$ thấp nhất rõ rệt so với $1$ ngăn và $3$ ngăn.
- **Dữ liệu Tab 3 (Hòa tan In Vitro):**
  - $3$ công thức viên nén giải phóng kéo dài (ER) dùng xây dựng IVIVC (Liều $D_{oral} = 100\text{ mg}$):
    - `Công thức Slow (Giải phóng chậm)`: Tuân theo hàm Weibull ($\alpha = 18.0, \beta = 1.25, F_{max} = 98\%$), đạt $80\%$ hòa tan sau khoảng $12\text{ h}$.
    - `Công thức Medium (Giải phóng trung bình)`: Tuân theo hàm Weibull ($\alpha = 8.5, \beta = 1.20, F_{max} = 99\%$), đạt $80\%$ hòa tan sau khoảng $7\text{ h}$.
    - `Công thức Fast (Giải phóng nhanh)`: Tuân theo hàm Weibull ($\alpha = 3.5, \beta = 1.15, F_{max} = 100\%$), đạt $80\%$ hòa tan sau khoảng $3.5\text{ h}$.
    - *Đảm bảo:* Hệ số $f_2$ giữa các cặp công thức đều $< 40$ (khác biệt có ý nghĩa theo FDA).
- **Quy luật IVIVC ẩn (Ground-Truth Link) để sinh dữ liệu Tab 2 & Tab 5:**
  - Thiết lập quy luật co giãn thời gian thực: $t_{vivo} = 0.20 + 1.35 \cdot t_{vitro}$ (tức là quá trình hấp thu *in vivo* chậm hơn hòa tan *in vitro* theo hệ số $1.35$ và có độ trễ $0.20\text{ h}$).
  - Phương trình Level A thực: $\%F_{abs}(t_{vivo}) = 0.98 \times \%F_{diss}(t_{vitro}) + 1.0\%$, với sinh khả dụng tuyệt đối $F = 0.85$.
  - Dùng phép chập chính xác với $UIR(t)$ của Tab 1 (cộng nhiễu sinh học ngẫu nhiên $\pm 2\%$) để tạo sẵn bảng nồng độ $C_{plasma}$ đường uống cho:
    - $3$ công thức `Slow`, `Medium`, `Fast` tại **Tab 2**.
    - $1$ công thức độc lập `External Test Batch` (Weibull $\alpha = 5.5, \beta = 1.18$) tại **Tab 5 (Thẩm định ngoại)**.
    - $1$ bộ giới hạn tiêu chuẩn hòa tan (`Upper Limit` và `Lower Limit`) tại **Tab 6**.
  - *Kết quả đạt được:* Khi chạy toàn bộ luồng từ Tab $1 \rightarrow$ Tab $6$ bằng dữ liệu Demo, sinh viên sẽ thấy Loo-Riegelman và Giải chập số học khôi phục chính xác đường hấp thu, Levy Plot hiển thị đường thẳng rõ nét ($R^2 > 0.99$), và Thẩm định nội/ngoại ở Tab 5 đạt tiêu chuẩn FDA ($\%PE \approx 2\% - 6\% \le 10\%$).

---

## 7. CẤU TRÚC THƯ MỤC & LỘ TRÌNH THỰC THI CHO ANTIGRAVITY

### 7.1. Cấu trúc Thư mục Dự án
```text
pk_be_ivivc_app/
├── app.py                              # Điểm khởi chạy chính, Layout 2 cột (Main + Right Help Pane)
├── requirements.txt                    # streamlit, numpy, scipy, pandas, plotly, openpyxl
├── PK_BE_IVIVC_ANTIGRAVITY_SPEC.md     # File đặc tả kỹ thuật này
├── core/
│   ├── __init__.py
│   ├── state_manager.py                # Khởi tạo st.session_state, lưu/mở project JSON, chống mất dữ liệu
│   ├── unit_converter.py               # Đồng nhất đơn vị Liều, Nồng độ, Thời gian, Thể tích
│   ├── metrics.py                      # NCA (Linear/Log Trapezoidal), R2, R2_adj, AIC, BIC, WSS, f1, f2, %PE
│   ├── pk_models.py                    # Mô hình 1, 2, 3 ngăn (IV Bolus, Infusion, Oral), Feathering & curve_fit
│   ├── deconvolution.py                # Wagner-Nelson, Loo-Riegelman (Proost), Numerical Deconvolution
│   ├── dissolution.py                  # Weibull, Hill, Wagner, Higuchi, Korsmeyer-Peppas, Makoid-Banakar, MDT
│   ├── ivivc.py                        # Nội suy PCHIP, Levy Plot, Hồi quy Level A, B, C, Multiple C, Level D
│   └── convolution.py                  # Phép chập số học (Numerical Convolution), Đa liều (Superposition), Safe Space
├── components/
│   ├── __init__.py
│   ├── persistent_data_editor.py       # Widget bảng dữ liệu có thêm/xóa/sửa dòng không bị mất khi chuyển Tab
│   ├── svg_diagrams.py                 # Hàm tạo hình vẽ SVG trực quan cho mô hình 1, 2, 3 ngăn & sơ đồ IVIVC
│   ├── help_pane.py                    # Nội dung Bảng Trợ giúp Ngữ cảnh (Right Side Pane) bằng tiếng Việt
│   └── report_exporter.py              # Xuất báo cáo tổng hợp HTML/Excel cho sinh viên
├── data/
│   ├── __init__.py
│   └── sample_datasets.py              # Bộ dữ liệu mẫu Ground-Truth đầy đủ cho cả 6 Tab
└── tabs/
    ├── __init__.py
    ├── tab1_iv_reference.py            # Giao diện & xử lý Phân hệ 1 (C_plasma IV / Tham chiếu)
    ├── tab2_oral_deconv.py             # Giao diện & xử lý Phân hệ 2 (C_plasma Oral & Giải chập)
    ├── tab3_dissolution.py             # Giao diện & xử lý Phân hệ 3 (Hòa tan In Vitro & f2)
    ├── tab4_ivivc_levels.py            # Giao diện & xử lý Phân hệ 4 (IVIVC Mức A, B, C, Đa mức C, D & Levy Plot)
    ├── tab5_validation.py              # Giao diện & xử lý Phân hệ 5 (Thẩm định Nội & Ngoại qua Phép chập)
    └── tab6_prediction_be.py           # Giao diện & xử lý Phân hệ 6 (Dự đoán Đơn liều, Đa liều & Safe Space BE)
```

### 7.2. Quy trình 6 Bước Giao việc (Implementation Milestones) cho Antigravity
Khi yêu cầu Antigravity viết code dựa trên file này, thực hiện tuần tự $6$ bước sau và chạy kiểm thử sau mỗi bước:

- **Bước 1 - Nền tảng Dữ liệu, Quản lý Trạng thái & Giao diện Khung:**
  - Triển khai `requirements.txt`, `core/state_manager.py`, `core/unit_converter.py`, `core/metrics.py`, `data/sample_datasets.py`, `components/persistent_data_editor.py`, `components/svg_diagrams.py`, `components/help_pane.py`, và `app.py`.
  - *Kiểm thử:* Chạy thử ứng dụng, kiểm tra giao diện tiếng Việt, bật/tắt Bảng Trợ giúp bên phải, thử sửa/thêm/xóa dòng trong bảng dữ liệu rồi chuyển qua lại giữa các Tab để xác nhận dữ liệu tuyệt đối không bị mất.
- **Bước 2 - Lõi Dược động học & Phân hệ 1 (Tab 1):**
  - Triển khai `core/pk_models.py` và `tabs/tab1_iv_reference.py`.
  - *Kiểm thử:* Nạp dữ liệu Demo IV, khớp đồng thời $1, 2, 3$ ngăn, kiểm tra sơ đồ ngăn SVG và công thức toán học hiển thị bên Bảng Trợ giúp, kiểm tra bảng xếp hạng $AIC, R^2_{adj}$.
- **Bước 3 - Giải chập & Phân hệ 2 (Tab 2):**
  - Triển khai `core/deconvolution.py` và `tabs/tab2_oral_deconv.py`.
  - *Kiểm thử:* Chạy Wagner-Nelson, Loo-Riegelman và Giải chập số học cho $3$ công thức `Slow`, `Medium`, `Fast`. Kiểm tra bảng tính trung gian "Hộp trắng" và xác nhận đường $\%F_{abs}(t)$ tăng đơn điệu, tiệm cận $100\%$.
- **Bước 4 - Động học Hòa tan & Phân hệ 3 (Tab 3):**
  - Triển khai `core/dissolution.py` và `tabs/tab3_dissolution.py`.
  - *Kiểm thử:* Tính ma trận $f_2, MDT_{vitro}$ và khớp $6$ mô hình hòa tan (Weibull, Hill, Wagner, Higuchi, Korsmeyer-Peppas, Makoid-Banakar), chọn mô hình tốt nhất theo $AIC$.
- **Bước 5 - Thiết lập IVIVC (Mức A, B, C, D) & Thẩm định Nội/Ngoại (Tab 4 & Tab 5):**
  - Triển khai `core/ivivc.py`, `core/convolution.py`, `tabs/tab4_ivivc_levels.py`, và `tabs/tab5_validation.py`.
  - *Kiểm thử:* Kiểm tra Levy Plot, phương trình Level A, B, C, Đa mức C, D ở Tab 4. Sang Tab 5 kiểm tra phép chập tái tạo nồng độ máu và bảng đánh giá $\%PE$ nội/ngoại theo tiêu chuẩn FDA ($\le 10\%$ và $\le 15\%$).
- **Bước 6 - Dự đoán Đơn/Đa liều, Không gian An toàn BE & Xuất Báo cáo (Tab 6):**
  - Triển khai `tabs/tab6_prediction_be.py` và `components/report_exporter.py`.
  - *Kiểm thử:* Mô phỏng đơn liều và đa liều (Superposition), kiểm tra dải Safe Space giữa biên trên/biên dưới của tiêu chuẩn hòa tan, và xuất báo cáo thực hành hoàn chỉnh.