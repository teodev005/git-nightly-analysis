# Khai báo sử dụng AI

Nhóm sử dụng ChatGPT để hỗ trợ giải thích luồng xử lý, gợi ý cấu
hình CI, gợi ý ca kiểm thử và soạn nháp hướng dẫn cập nhật README.

- Nguyễn Văn Hùng kiểm tra ca kiểm thử mới bằng cách đọc diff và
  xem kết quả CI trên pull request.
- Lâm Hoàng Đông chạy `python -m unittest -v` và đối chiếu kết quả
  của ca kiểm thử mới với giá trị kỳ vọng.
- Phan Anh Khoa đọc cấu hình CI khi review pull request và mở từng
  liên kết GitHub Actions để đối chiếu minh chứng Nightly.
