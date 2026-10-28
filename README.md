# IVIVC
IVIVC Toolkit

## Dữ liệu và kết quả tính

- Nhấn Enter hoặc rời ô để xác nhận chỉnh sửa trước khi chuyển phân hệ. Dữ liệu đã xác nhận được giữ trong phiên làm việc; lưu dự án JSON/ZIP để mở lại sau khi đóng trình duyệt hoặc khởi động lại app.
- File tải lên ở Phân hệ 1 chỉ thay bảng khi nhấn **Áp dụng file vào bảng**.
- Khi kết quả chưa khớp với đầu vào hiện tại, app hiển thị cảnh báo thường trực. Nhấn **Cập nhật kết quả theo dữ liệu đang hiển thị** để cập nhật các kết quả liên quan đã được tính.
- Ô trống/không hợp lệ được giữ để sửa, không đổi thành số 0. App cảnh báo rõ rằng bảng hợp lệ gần nhất vẫn được sử dụng; có thể sửa hoặc hoàn tác phần chưa hợp lệ.
- Đơn vị ở sidebar áp dụng cho dữ liệu tham chiếu Phân hệ 1. Phân hệ 2–7 dùng đơn vị ghi trên từng ô/cột; VBE có bộ chọn thời gian riêng. Kết quả PK dùng đơn vị chuẩn mg, mg/L, h.
- Chọn định dạng, nhấn **Chuẩn bị tệp để tải**, rồi tải tệp. App không tạo báo cáo khi chỉ chuyển phân hệ hoặc bật/tắt trợ giúp. Báo cáo chứa các phân hệ đã tính; phần chưa tính không được tự động chạy để xuất.

## Kiểm thử trạng thái

Chạy `python -X utf8 tests/test_state_consistency.py` (không yêu cầu pytest). Các ca kiểm thử gồm sửa/thêm/xóa dòng, chuyển phân hệ, ẩn bảng, ô chưa hợp lệ, file tải lên, cảnh báo kết quả cũ và lưu/mở dự án.
