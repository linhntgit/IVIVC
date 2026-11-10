# Kế hoạch sửa và kiểm chứng khoa học ứng dụng IVIVC

Ngày rà soát 09/11/2026. Ưu tiên đầu tiên là bảo đảm mọi kết luận “đạt” có đủ dữ liệu và mọi đại lượng PK có nghĩa ở điều kiện đang xét. Phạm vi gồm chuỗi PK tham chiếu → giải chập → hòa tan → IVIVC → thẩm định → dự đoán → BE ảo. Đây là rà soát mã và một số phép thử số, chưa phải thẩm định độc lập toàn bộ ứng dụng.

## Các sửa đổi theo thứ tự ưu tiên

|Ưu tiên và vị trí|Bằng chứng và ảnh hưởng|Sửa đề xuất và phép nghiệm thu|
|---|---|---|
|1 · Thẩm định nội bộ, Tab 5. `core/convolution.py`, hàm `run_internal_validation`|Các nhánh tại dòng 171–200 bỏ qua công thức thiếu mô hình, trùng thời điểm hoặc gặp lỗi dự đoán. Điều kiện đạt tại dòng 254–257 chỉ xét tập đã tính. Tab 5 đọc trực tiếp `overall_pass`. Một lô khó dự đoán có thể biến mất khỏi mẫu số.|Ghi một dòng cho mỗi công thức đã chọn, kèm lý do loại và số điểm bị bỏ. Chỉ kết luận tổng thể khi tính đủ hai chỉ tiêu cho toàn bộ tập đã định trước. Thử ba lô, trong đó hai lô có PE bằng 0 và một lô trùng thời điểm. Kết quả phải là “chưa đủ dữ liệu”, vẫn hiển thị hai PE hợp lệ. Áp dụng cùng phép kiểm tra độ đầy đủ cho thẩm định ngoài.|
|1 · Độ chính xác trước phân tích BE, Tab 7. `core/vbe_engine.py`, hàm `compute_vbe_individual_nca`|Cmax được làm tròn 4 chữ số thập phân, AUC 3 chữ số ngay khi tạo bảng. Tab 7 dòng 252–266 đưa chính bảng này vào phân tích BE. Ví dụ Cmax dương 0,00004 trở thành 0, làm mất khả năng lấy log.|Giữ giá trị đầy đủ đến sau khi tính GMR, CI và quyết định. Kiểm thử bằng cách nhân mọi nồng độ với 0,001, đồng thời đổi LLOQ tương ứng. Tập đối tượng, GMR và CI phải giữ nguyên trong sai số số học.|
|1 · Liều lặp, Tab 6. `core/convolution.py`, hàm `simulate_multiple_dose_superposition`|Khoảng liều cuối luôn mang nhãn ss. Độ dốc ngoại suy bị chặn ở 0,05/h hoặc gán 0,15/h khi thiếu dữ liệu. Ví dụ với thời gian bán thải 48 h, hằng số thật là 0,01444/h. Sàn 0,05/h làm giảm phần thuốc tồn dư dự đoán.|Báo riêng thông số khoảng liều thứ N. Chỉ ghi ss khi có nghiệm tuần hoàn hoặc đạt tiêu chí hội tụ định trước cho cả AUC theo khoảng và nồng độ đáy. Trả trạng thái thiếu thông tin nếu cần ngoại suy mà chưa ước lượng được đuôi. Đối chiếu chồng liều một ngăn với tổng cấp số nhân ở N = 1, 2 và N lớn, gồm cả liều nạp khác liều duy trì.|
|1 · NCA và mẫu dưới giới hạn định lượng, `core/metrics.py`, dòng 147 và 212–219|Hồi quy đuôi dùng mẫu dương, còn phần ngoại suy dùng nồng độ của dòng cuối. Chạy với t = 0…5 h và C = [0; 8; 4; 2; 1; 0,5] cho AUC∞ = 15,97135 và ngoại suy 4,52%. Nối thêm C = 0 ở 6 h cho 15,5 và 0%. Nếu số 0 mã hóa BLQ, app tạo ấn tượng đã đo hết phơi nhiễm.|Lưu dấu BLQ, LLOQ và quy tắc xử lý theo vị trí mẫu. Xác định rõ t_last và C_last dùng chung cho AUC_last và đuôi. Với quy tắc bỏ BLQ cuối, hai bộ dữ liệu trên phải cho cùng kết quả. Thử riêng mẫu thiếu, số 0 tiền liều và BLQ giữa hồ sơ.|
|2 · MDT hòa tan, Tab 3 → Level B. `core/dissolution.py`, hàm `compute_mdt_vitro`|Phần mô tả dùng F_last, còn phép tính dùng max(F) với sàn 10⁻⁶. Chạy t = [0,1,2] h và F = [0,0,0]% trả MDT = 2 h dù chưa có thuốc hòa tan. Với đường giảm ở cuối, mẫu số cũng khác định nghĩa hiển thị.|Trả MDT không xác định khi lượng hòa tan bằng 0, loại khỏi hồi quy Level B và nêu lý do. Thống nhất cách xử lý đường giảm, ghi rõ MDT bị giới hạn bởi thời gian quan sát. Với F = [0,50,100]% ở cùng lịch, nghiệm thu MDT = 1 h.|
|2 · Diễn giải IVIVC Level C, `core/ivivc.py`, hàm `build_level_c_correlations`|Bảng ghi “ĐẠT” khi R² của Cmax và AUC đạt 0,90. Với hai công thức có giá trị X khác nhau, đường thẳng qua hai điểm có thể cho R² = 1 dù chưa có phép thử dự đoán độc lập.|Hiển thị R² cùng số công thức, số tham số, bậc tự do phần dư và phạm vi X. Dùng nhãn mô tả độ khớp. Với hai điểm, báo chưa đủ dữ liệu đánh giá sai số hồi quy.|
|2 · Biên tiêu chuẩn hòa tan, Tab 6. `core/convolution.py`, dòng 693–701|Đại lượng đang tính là 100 × abs(P_trên − P_dưới)/P_đích. Khi cả ba dự đoán bằng 0, sàn mẫu số làm cả hai chênh lệch bằng 0 và cờ `fda_pass` thành đúng.|Kiểm tra P_đích dương, hữu hạn cho từng chỉ tiêu, tính hợp lệ của IVIVC và miền dự đoán trước khi đánh giá biên. Kiểm thử ba hồ sơ bằng 0 và hồ sơ ngoài miền hiệu chuẩn. Ghi rõ mẫu số của quy tắc 20% và xác minh căn cứ theo trường hợp sử dụng trước khi hiển thị kết luận pháp quy.|

## Kiểm chứng các thuật toán còn lại

Các mục sau là công việc cần kiểm chứng. Chưa có căn cứ để kết luận mọi thuật toán dưới đây có lỗi.

1. **Tab 1 và 2 — PK tham chiếu và giải chập.** Tạo bộ một ngăn với hàm đáp ứng đơn vị U(t) = exp(−kt)/V và bộ hai ngăn có hệ số đã biết. Kiểm tra CL = liều IV/AUC∞, đơn vị của U, chuyển đổi macro–micro và tính bất biến khi đổi đơn vị đầu vào. Sinh đường uống từ tốc độ hấp thu biết trước, so lượng tích lũy và tái tạo nồng độ bằng Wagner–Nelson cho một ngăn, Loo–Riegelman cho hai ngăn và giải chập số cho cả hai. Báo sai số trước/sau ép đơn điệu và độ nhạy với lưới thời gian, nhiễu, hệ số chính quy hóa.
2. **Tab 3 và 4 — độ nhận diện mô hình.** Với f2, kiểm tra hai đường trùng nhau cho 100, ghi rõ lịch đo chung, quy tắc chọn điểm và việc dùng dữ liệu từng viên. Với Levy, thử đường hòa tan có plateau và mức hấp thu vượt miền quan sát. Theo dõi tỷ lệ điểm cần ngoại suy. Với Level A, giữ nguyên từng công thức khi chia tập để kiểm tra dự đoán ngoài mẫu. Đối chiếu AIC trên cùng tập quan sát và cùng giả thiết sai số. Rà lại chú giải, biểu đồ Level B/C/D và phạm vi được phép chuyển sang dự đoán.
3. **Tab 5 và 6 — dự đoán thuận.** Với hấp thu và thải trừ bậc nhất, so đường tích chập với nghiệm Bateman trên cùng lịch lấy mẫu. Giảm một nửa bước lưới hai lần để đo hội tụ. Kiểm tra bảo toàn lượng hấp thu và quan hệ AUC∞ = F × liều/CL trong mô hình tuyến tính. Dùng một lô ngoài chưa tham gia chọn mô hình, báo PE theo từng chỉ tiêu và ghi quy ước dấu bên cạnh PE tuyệt đối.
4. **Tab 7 — thống kê BE và cỡ mẫu.** Dùng bộ crossover cân bằng có nghiệm đối chứng để so chênh lệch log, sai số chuẩn, bậc tự do và CI 90% sau biến đổi ngược. Bổ sung bộ replicate thiếu kỳ, bất cân bằng trình tự và sát ngưỡng quyết định. Đối chiếu từng nhánh ABE, HVD và NTI với triển khai độc lập theo thiết kế và thị trường đã chọn. So công suất và cỡ mẫu với kết quả độc lập ở nhiều CV và GMR. Với xác suất đạt BE ảo, báo số thử nghiệm yêu cầu, số tính được, số đạt và sai số Monte Carlo. Kiểm tra cùng seed tái lập kết quả.

## Trình tự triển khai và tiêu chí bàn giao

- **Đợt 1:** Đóng băng bộ dữ liệu tái hiện và kết quả hiện tại cho bảy phát hiện. Ưu tiên sửa bốn mục mức 1. Kiểm tra nhãn kết quả ở hàm lõi, tab và báo cáo xuất. Mỗi trường hợp thiếu dữ liệu phải truy được tới lô, chỉ tiêu và lý do.
- **Đợt 2:** Sửa ba mục mức 2. Chạy lại dữ liệu bài thực hành trong `exercises/1/csv_inputs`; lập bảng trước/sau cho MDT, AUC, PE, CI và trạng thái kết luận. Giải thích từng thay đổi bằng công thức hoặc quy tắc xử lý mẫu.
- **Đợt 3:** Chạy các đối chứng độc lập theo từng tab. Chốt trước dung sai theo đơn vị, độ chính xác bộ tham chiếu và sai số tích phân. Với kết luận phân loại, yêu cầu khớp cả tại ranh giới sau khi thống nhất quy tắc làm tròn. Lưu phiên bản, cấu hình, seed và kết quả tái lập cùng bộ kiểm thử.

**Hiện trạng kiểm thử.** Đã chạy trực tiếp hai ví dụ NCA và MDT nêu trên. Python 3.10 thiếu pytest. Lệnh unittest discovery ghi nhận 25 mục và một lỗi nạp module test_table_glossary do thiếu pytest. Con số này chưa đại diện cho toàn bộ bài test viết theo pytest. Chưa chạy thử tương tác đủ bảy tab hoặc đối chứng BE bằng phần mềm thống kê độc lập.

**Phạm vi hướng dẫn.** FDA mô tả việc phát triển, đánh giá khả năng dự đoán IVIVC và sử dụng IVIVC để thiết lập tiêu chuẩn hòa tan cho thuốc uống giải phóng kéo dài trong hướng dẫn cuối cùng tháng 9/1997. Khi triển khai các cờ quyết định, cần ghi rõ dạng thuốc, mục đích, thị trường, phiên bản và mục hướng dẫn tương ứng cho từng nhánh. [FDA — Extended Release Oral Dosage Forms](https://www.fda.gov/regulatory-information/search-fda-guidance-documents/extended-release-oral-dosage-forms-development-evaluation-and-application-vitroin-in-vivo-correlations)

## Kết quả triển khai và đối chứng ngày 10/11/2026

Đã sửa bảy mục trong bảng ưu tiên. Tab 2 cho nhập LLOQ dùng chung với thẩm định hồ sơ quan sát ở Tab 5; Tab 7 tiếp tục dùng LLOQ riêng của thử nghiệm ảo. Với dữ liệu quan sát, app gán BLQ giữa hồ sơ bằng 0 và kết thúc AUC_last tại mẫu dương cuối cùng đạt LLOQ. Tại mặc định LLOQ = 0, mẫu 0 cuối hồ sơ được xử lý như BLQ. Tab 6 báo khoảng liều thứ N, chỉ trả thông số ss khi có ít nhất ba khoảng và cả AUC lẫn nồng độ cuối khoảng thay đổi không quá 1% giữa hai khoảng cuối. Đây là dung sai số đã chọn cho ứng dụng. Nếu thiếu đuôi để ngoại suy, kết quả phụ thuộc ngoại suy mang giá trị không xác định.

### So sánh với phiên bản 4d60ce0

Đã chạy cùng các CSV ở `exercises/1/csv_inputs`, một thử nghiệm ảo, 24 đối tượng, seed 2026. Các chữ số dưới đây là kết quả hiển thị. PE là sai số tuyệt đối. Dữ liệu bài tập không có thay đổi kết luận nội kiểm, ngoại kiểm hay ABE sau sửa.

|Công thức|MDT trước → sau (h)|AUC quan sát trước → sau (mg·h/L)|PE Cmax trước → sau (%)|PE AUC trước → sau (%)|
|---|---:|---:|---:|---:|
|A|8,223 → 8,223|27,710 → 27,710|3,032 → 3,032|1,102 → 1,102|
|B|5,513 → 5,513|30,659 → 30,659|3,703 → 3,703|0,296 → 0,296|
|C|2,895 → 2,895|31,994 → 31,994|3,378 → 3,378|0,873 → 0,873|

|Chỉ tiêu|GMR trước → sau (%)|CI 90% trước (%)|CI 90% sau (%)|
|---|---:|---:|---:|
|Cmax|103,29 → 103,29|97,50–109,43|97,50–109,43|
|AUC0–t|104,20 → 104,20|98,46–110,27|98,46–110,27|
|AUC0–∞|104,59 → 104,59|98,62–110,93|98,61–110,93|

Sai khác của CI AUC0–∞ xuất hiện sau khi truyền nồng độ và chỉ tiêu NCA đủ độ chính xác vào mô hình. Đối chứng riêng bằng statsmodels OLS cho log(PK) theo đối tượng, kỳ và điều trị có 22 bậc tự do dư. GMR và hai cận CI của cả ba chỉ tiêu khớp với app trong dung sai tương đối 10⁻⁹, kể cả khi nhân chỉ tiêu với 0,001.

### Kiểm tra dự đoán và phép tính độc lập

- Lần lượt giữ lại nguyên một công thức và hiệu chuẩn Level A bằng hai công thức còn lại. PE Cmax và AUC0–t của A lần lượt là 0,29% và 0,93%, của B là 4,15% và 0,68%, của C là 1,96% và 1,38%. Trong lần hiệu chuẩn cả ba công thức, 0% các điểm Levy được sử dụng cần ngoại suy thời gian in vitro khỏi lịch đo.
- Đối chứng một và hai ngăn với đầu vào cố định 5 mg/h trên 8 giờ. So lượng tích lũy với 5t bằng Wagner–Nelson hoặc Loo–Riegelman, dung sai tuyệt đối 0,006 mg. Với giải chập số, kiểm tra hai hệ số chính quy 0 và 0,02, dung sai 10⁻⁸ mg. Bảng giải chập hiển thị cả lượng ban đầu và phần điều chỉnh để ép đơn điệu.
- Với bán thải 48 giờ, khoảng liều 12 giờ và liều nạp 120% liều duy trì, kiểm tra N = 1, 2 và 64. So AUC của khoảng cuối với tổng cấp số nhân giải tích ở dung sai tương đối 10⁻⁶.
- Kiểm thử biên tại `tests/test_scientific_boundaries.py` bao gồm thẩm định thiếu công thức, BLQ cuối và giữa hồ sơ, phơi nhiễm thấp, MDT không xác định, Level C hai điểm, thiếu đuôi ngoại suy và biên hòa tan ngoài miền hiệu chuẩn. Các phép thử có sẵn kiểm tra nghiệm Bateman, bảo toàn lượng thuốc, hội tụ lưới, cỡ mẫu và tương phản replicate.
- Tham chiếu phạm vi thuốc uống giải phóng kéo dài và chênh lệch dự đoán giữa lô giải phóng nhanh nhất và chậm nhất: FDA, mục V.B.2.a. App hiển thị mẫu số là giá trị dự đoán của đường đích, một quy ước tính toán của app. [Hướng dẫn FDA, trang in 18](https://www.fda.gov/media/70939/download#page=21)

Môi trường kiểm tra: Python 3.10.11, NumPy 2.2.6, SciPy 1.15.3, pandas 2.3.3, statsmodels 0.14.6, Streamlit 1.58.0. Lệnh tái chạy là `python -m pytest tests -q`. Đối chứng ABE độc lập ở trên áp dụng cho crossover 2×2. Các nhánh HVD/NTI có kiểm thử tương phản giải tích trong kho mã. Việc so khớp toàn bộ nhánh pháp quy với bộ dữ liệu và đầu ra chuẩn bên ngoài vẫn mở.

**Kiểm tra bàn giao.** Thư mục tests có 78 phép thử đạt. SciPy cảnh báo không ước lượng được hiệp phương sai tham số trong một bài thử nhập dữ liệu PK. Đã mở lần lượt cả bảy phân hệ qua Streamlit AppTest. Bản HTML và nội dung đoạn văn trong DOCX hiển thị đúng “CHƯA ĐỦ DỮ LIỆU” khi tập nội kiểm thiếu. Tệp Excel xuất từ bài thực hành đọc lại được 16 sheet. Kiểm tra nội dung DOCX thực hiện riêng với bước dựng ảnh tắt; chưa xác nhận hình và bố cục báo cáo Word khi in.
