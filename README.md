# Hệ thống mô phỏng và phân tích PK – IVIVC – VBE

Ứng dụng web tương tác xây dựng trên nền tảng **Streamlit**, phục vụ giảng dạy đại học, sau đại học và nghiên cứu khoa học trong lĩnh vực **Dược động học (PK)**, **Tương quan *in vitro – in vivo* (IVIVC)** và **Thử nghiệm tương đương sinh học ảo (VBE)** theo định hướng của Hướng dẫn FDA (1997) và EMA.

- **Cơ sở đào tạo mặc định trong cấu hình hệ thống:** Khoa Bào chế và Công nghệ dược phẩm, Trường Đại học Dược Hà Nội.
- **Giảng viên hướng dẫn mặc định:** TS. Nguyễn Trần Linh.

---

## Các phân hệ chức năng

Hệ thống được tổ chức thành 7 phân hệ nối tiếp từ mô hình tham chiếu tĩnh mạch đến thử nghiệm tương đương sinh học ảo, đi kèm khung trợ giúp lý thuyết song song ở bên phải màn hình:

| Phân hệ | Tên phân hệ | Chức năng chính |
| :--- | :--- | :--- |
| **Phân hệ 1** | **PK tĩnh mạch / tham chiếu (UIR)** | Khớp mô hình dược động học cho đường dùng tham chiếu (tiêm tĩnh mạch nhanh *IV Bolus*, truyền tĩnh mạch *IV Infusion*, hoặc dung dịch uống / giải phóng ngay); hỗ trợ các phương pháp trọng số ($w = 1$, $1/Y_{\text{obs}}$, $1/Y_{\text{obs}}^2$) và khóa hàm đáp ứng xung đơn vị $\text{UIR}(t)$. |
| **Phân hệ 2** | **PK đường uống và giải chập** | Quản lý đa công thức đường uống; tính thông số dược động học không ngăn (NCA) và sinh khả dụng tuyệt đối ($F$); khớp mô hình ngăn đường uống và thực hiện giải chập theo 4 phương pháp: **Loo-Riegelman** (2 ngăn – Proost 1985), **Giải chập số học** (Volterra – Tikhonov), **Wagner-Nelson** (1 ngăn) và **Wagner-Nelson hiệu chỉnh** (Modified W-N). |
| **Phân hệ 3** | **Mô hình hóa động học hòa tan *in vitro*** | Tính ma trận các hệ số khác biệt và tương đồng $f_1/f_2$ theo tiêu chuẩn FDA, thời gian hòa tan trung bình ($\text{MDT}_{\text{vitro}}$); khớp đồng thời 6 mô hình động học (**Weibull**, **Hill / Sigmoid $E_{\max}$**, **Wagner bậc 1**, **Makoid-Banakar**, **Korsmeyer-Peppas**, **Higuchi**) cùng nội suy đơn điệu **PCHIP**. |
| **Phân hệ 4** | **Thiết lập IVIVC (Mức A, B, C, D)** | Xây dựng đồ thị Levy và thiết lập tương quan **Mức A** (tuyến tính và 6 mô hình phi tuyến), **Mức B** ($\text{MRT}_{\text{oral}}$ / $\text{MAT}_{\text{vivo}}$ theo $\text{MDT}_{\text{vitro}}$), **Mức C đơn điểm & đa điểm** ($C_{\max}$, $\text{AUC}$ theo phần trăm hòa tan) và **Mức D** (tương quan thứ bậc Spearman & Kendall). |
| **Phân hệ 5** | **Thẩm định nội và ngoại ($\text{\%PE}$)** | Thực hiện tích chập số học dự đoán đường cong nồng độ huyết tương và đánh giá sai số dự đoán ($\text{\%PE}$) trên các công thức hiệu chuẩn (**thẩm định nội**) và các lô kiểm chứng độc lập (**thẩm định ngoại**) theo tiêu chuẩn FDA (1997). |
| **Phân hệ 6** | **Dự đoán nồng độ và biên hòa tan** | Dự đoán nồng độ huyết tương đơn liều (từ bảng số liệu thực nghiệm hoặc thanh trượt tham số Weibull); mô phỏng chế độ đa liều theo **nguyên lý chồng chất** (Principle of Superposition); đánh giá vùng an toàn và biên tiêu chuẩn kiểm nghiệm hòa tan (*Dissolution Specification Limits*). |
| **Phân hệ 7** | **Thử nghiệm tương đương sinh học ảo (VBE)** | Quy trình 5 bước tích hợp mô hình IVIVC Mức A và UIR: đánh giá $f_1/f_2$ (chế độ pháp quy FDA/EMA) và khớp động học hòa tan cho thuốc đối chiếu ($R$) và thuốc thử nghiệm ($T$); thiết kế thử nghiệm (*2×2 Crossover*, *Parallel*, *Full/Partial Replicate*); mô phỏng đường cong nồng độ cá thể; phân tích NCA cá thể; thống kê BE pháp quy (**TOST 90% CI**, **EMA ABEL**, **FDA RSABE**), ước tính xác suất đạt $P(\text{BE})$ đa thử nghiệm và phân tích độ nhạy. |

---

## Yêu cầu hệ thống và cài đặt

### 1. Yêu cầu môi trường
- **Python:** Phiên bản Python 3.10 trở lên (môi trường phát triển sử dụng Python 3.12).
- **Trình duyệt nhân Chromium (Chrome / Chromium):** Cần thiết khi xuất đồ thị Plotly sang ảnh tĩnh qua `kaleido` trong báo cáo Word/PDF. Trên môi trường Linux hoặc Streamlit Community Cloud, tệp `packages.txt` khai báo sẵn `chromium` và `fonts-liberation2`; nếu môi trường chưa có trình duyệt hệ thống, ứng dụng hỗ trợ tự tải bản Chrome dự phòng của Kaleido.
- **Các thư viện phụ thuộc (`requirements.txt`):** `streamlit>=1.58.0`, `numpy>=1.24.0`, `scipy>=1.10.0`, `pandas>=2.0.0`, `plotly>=6.1.1`, `openpyxl>=3.1.0`, `python-docx>=1.1.0`, `kaleido>=1.0.0`, `reportlab>=4.2.0`, `matplotlib>=3.8.0`.

### 2. Cài đặt môi trường ảo (Windows)

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install --upgrade pip
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

---

## Khởi chạy ứng dụng

### Cách 1: Sử dụng tệp thực thi nhanh trên Windows
Nhấp đúp hoặc chạy tệp `run_app.bat` tại thư mục gốc dự án. Script sẽ tự động ưu tiên `.venv\Scripts\python.exe` (hoặc Python/Streamlit trên `PATH`) và khởi chạy ứng dụng mặc định trên cổng **`8502`** (`http://localhost:8502`).

### Cách 2: Khởi chạy từ dòng lệnh

```powershell
.venv\Scripts\python.exe -m streamlit run app.py --server.port=8502
```

---

## Quy ước nhập liệu, quản lý trạng thái và xuất báo cáo

### Nhập liệu và bảo toàn trạng thái
- **Xác nhận chỉnh sửa ô bảng:** Nhấn `Enter` hoặc rời khỏi ô đang nhập để xác nhận giá trị trước khi chuyển phân hệ. Dữ liệu đã xác nhận được bảo toàn trong suốt phiên làm việc (`st.session_state`).
- **Xử lý ô trống hoặc sai định dạng:** Các ô trống hoặc chưa hợp lệ được giữ nguyên tại chỗ để người dùng chỉnh sửa hoặc hoàn tác, tuyệt đối không tự động quy đổi thành số `0`. Trong thời gian chờ sửa, hệ thống vẫn dùng bảng dữ liệu hợp lệ gần nhất và hiển thị cảnh báo rõ ràng.
- **Tải tệp ở Phân hệ 1:** Tệp tải lên chỉ ghi đè lên bảng số liệu hiện hành sau khi nhấn **Áp dụng file vào bảng**.
- **Đồng bộ tính toán:** Khi dữ liệu đầu vào hoặc cấu hình thay đổi làm kết quả cũ chưa khớp với đầu vào hiện tại, ứng dụng sẽ hiển thị cảnh báo thường trực. Nhấn **Cập nhật kết quả theo dữ liệu đang hiển thị** để tính lại các phân hệ liên quan.

### Quy ước đơn vị đo lường
- Bộ chọn đơn vị tại thanh bên (**Sidebar**) chỉ áp dụng cho dữ liệu tham chiếu ở **Phân hệ 1** (`dose_unit`, `conc_unit`, `time_unit`).
- Các bảng số liệu ở **Phân hệ 2–7** sử dụng đơn vị ghi trực tiếp trên từng ô/cột (đơn vị PK chuẩn nội bộ: `mg`, `mg/L`, `h`); riêng **Phân hệ 7 (VBE)** có bộ chọn đơn vị thời gian độc lập.

### Lưu dự án và xuất báo cáo nghiên cứu
- **Lưu / khôi phục phiên làm việc:** Hỗ trợ đóng gói toàn bộ dữ liệu, mô hình đã khóa và trạng thái tính toán thành **Gói dự án ZIP** (`.vbeproject.zip`) hoặc **Dự án JSON** (`.json`) để mở lại sau khi đóng trình duyệt hoặc khởi động lại ứng dụng.
- **Xuất báo cáo nghiên cứu (Phân hệ 1 → 7):** Trong mục **Xuất báo cáo nghiên cứu** ở thanh bên, chọn định dạng **MS Word (`.docx`)**, **PDF (`.pdf`)** hoặc **Excel (`.xlsx`)**, nhấn **Chuẩn bị tệp để tải**, sau đó tải tệp hoàn chỉnh:
  - Báo cáo **Word (`.docx`)** sử dụng hệ thống Word Heading chuẩn để điều hướng trong *Navigation Pane*.
  - Báo cáo **PDF (`.pdf`)** đi kèm hệ thống *bookmark* phân cấp theo cùng cấu trúc phân hệ.
  - Nội dung Word và PDF sử dụng bảng và đồ thị theo lần hiển thị gần nhất của mỗi phân hệ (bao gồm các bộ lọc đang áp dụng). Đối với tệp dự án cũ chưa lưu ảnh đồ thị, cần mở qua các phân hệ có kết quả trước khi xuất báo cáo.

---

## Cấu trúc thư mục dự án

```text
IVIVC/
├── app.py                     # Điểm khởi chạy chính, bố cục 7 phân hệ, sidebar & xuất báo cáo
├── run_app.bat                # Script khởi chạy nhanh ứng dụng trên Windows (cổng 8502)
├── requirements.txt           # Danh sách thư viện Python phụ thuộc
├── packages.txt               # Gói hệ thống cho Linux / Streamlit Cloud (chromium, fonts-liberation2)
├── core/                      # Lõi tính toán khoa học & quản lý trạng thái
│   ├── pk_models.py           # Khớp mô hình PK ngăn tham chiếu và đường uống
│   ├── deconvolution.py       # Giải chập (Wagner-Nelson, Modified W-N, Loo-Riegelman, Volterra)
│   ├── dissolution.py         # Khớp 6 mô hình động học hòa tan, PCHIP, ma trận f1/f2 & MDT
│   ├── ivivc.py               # Thiết lập IVIVC Mức A, B, C, D và đồ thị Levy
│   ├── convolution.py         # Tích chập số học, thẩm định %PE, mô phỏng đa liều & biên hòa tan
│   ├── vbe_engine.py          # Động cơ mô phỏng VBE, NCA cá thể & phân tích độ nhạy
│   ├── be_rules.py            # Quy tắc thiết kế nghiên cứu và tiêu chuẩn BE (ABE/ABEL/RSABE/NTI)
│   ├── be_planning.py         # Hoạch định cỡ mẫu thử nghiệm BE
│   ├── metrics.py             # Tính toán thông số NCA
│   ├── unit_converter.py      # Quy đổi đơn vị liều, nồng độ và thời gian
│   ├── input_validation.py    # Kiểm tra hợp lệ dữ liệu đầu vào dạng bảng
│   ├── consistency.py         # Theo dõi chữ ký đầu vào & cảnh báo kết quả chưa đồng bộ
│   └── state_manager.py       # Quản lý st.session_state và lưu/khôi phục dự án JSON/ZIP
├── tabs/                      # Giao diện 7 phân hệ chức năng (tab1_iv_reference.py → tab7_virtual_be.py)
├── components/                # Trình soạn thảo bảng bền vững, trợ giúp lý thuyết, công thức toán & xuất báo cáo
├── data/                      # Bộ dữ liệu mẫu chuẩn phục vụ giảng dạy và trình diễn
├── exercises/                 # Tài liệu và dữ liệu bài tập thực hành
└── tests/                     # Bộ kiểm thử hồi quy, nhất quán trạng thái và ranh giới khoa học
```

---

## Kiểm thử

Để chạy bộ kiểm thử nhất quán trạng thái và quy trình chỉnh sửa dữ liệu (không yêu cầu `pytest`):

```powershell
python -X utf8 tests/test_state_consistency.py
```

Các ca kiểm thử trong `tests/test_state_consistency.py` bao phủ các tình huống: sửa/thêm/xóa dòng trên bảng dữ liệu, chuyển phân hệ khi widget bị ẩn, giữ nguyên ô chưa hợp lệ, nạp tệp tải lên, cảnh báo kết quả chưa đồng bộ và lưu/khôi phục tệp dự án.

Ngoài ra, thư mục `tests/` còn chứa các bộ kiểm thử chuyên biệt cho tính liên tục tốc độ hấp thu, phương pháp giải chập, thống kê BE nâng cao, VBE, xuất báo cáo và cấu trúc nội dung trợ giúp.
