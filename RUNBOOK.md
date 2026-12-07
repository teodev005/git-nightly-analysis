# Vận hành dịch vụ phân tích Git

| Workflow | Công việc | Kết quả |
| --- | --- | --- |
| [Validate Git analysis](../../actions/workflows/validate.yml) | Kiểm thử Python và đối chiếu báo cáo chạy qua Docker trên hai kho mẫu. | Artifact demo-reports. |
| [Nightly Git analysis](../../actions/workflows/nightly.yml) | Phân tích lịch sử của repository dự án, dự kiến lúc 00:17 giờ Việt Nam mỗi ngày. | Artifact nightly-reports lưu 30 ngày. |
| [Benchmark Git analysis](../../actions/workflows/benchmark.yml) | Đo trên GitHub-hosted Ubuntu với 1.000, 5.000 và 10.000 commit mỗi kho, kết hợp 1, 3 và 5 nhóm. | raw.csv và summary.json trong từng artifact benchmark. |

## Kiểm tra và chạy bù

1. Mở Actions và chọn Nightly Git analysis. Xác nhận lượt chạy theo lịch có trạng thái Success.
2. Tải nightly-reports. Đối chiếu ngày Việt Nam và SHA trong báo cáo với lượt chạy, kiểm tra audit.json có trạng thái success. Ngày hợp lệ không phát sinh commit có các chỉ số bằng 0.
3. Khi thiếu báo cáo hoặc gặp lỗi, mở log bước lỗi. Nếu lỗi tạm thời, chọn Run workflow trên main và nhập ngày bị thiếu theo YYYY-MM-DD. Lượt chạy bù sử dụng lịch sử tại SHA mà GitHub checkout ở lần chạy mới.
4. Nếu bước checkout thất bại, kiểm tra quyền đọc kho và lịch sử đầy đủ. Nếu xuất hiện OSError trong bước phân tích, kiểm tra thư mục Git làm việc và thư mục đầu ra có quyền ghi cho UID dùng trong container.

## Theo dõi 14 đêm

Ghi một hàng cho mỗi ngày dự kiến, kể cả khi không thấy lượt chạy: ngày báo cáo, mốc 00:17, thời điểm bắt đầu thực tế, độ trễ, liên kết lượt chạy, trạng thái và tình trạng báo cáo. Ghi các lượt chạy bù ở cột riêng. Tỷ lệ thành công theo lịch bằng số đêm có báo cáo hợp lệ chia cho 14.

## Đọc kết quả hiệu năng

Mỗi kịch bản chạy 5 lần. Bộ đo sao chép cùng lịch sử mẫu sang các kho làm việc độc lập để thay đổi số nhóm với tải tương đương. Thời gian thực bao gồm khởi động tiến trình Python, đọc Git và ghi báo cáo. Bước cài phụ thuộc, tạo dữ liệu, xếp lịch và tải artifact nằm ngoài phép đo. Workflow benchmark đo trực tiếp trên runner Ubuntu. Workflow Validate và Nightly kiểm thử đường chạy Docker.

CPU time là tổng user và system. Peak RSS là chỉ số do GNU time ghi nhận cho lệnh đo, không đại diện cho tổng bộ nhớ container. P95 dùng thứ hạng gần nhất, nên bằng giá trị lớn nhất khi có 5 lượt đo. Báo cáo cả trung vị và số lượt đạt mốc 60 giây.

## Ghi nhận chi phí

Thu thập phút runner, dung lượng artifact và số ngày lưu theo cùng một tải. Với máy chủ Trường, ghi công suất điện, thời gian dùng, phần tài nguyên phân bổ và thời gian quản trị. Với đám mây, lấy đơn giá tại thời điểm khảo sát, ghi rõ phần định mức miễn phí nếu áp dụng và tính chi phí tháng dưới cùng giả định số lượt chạy. Cần dùng thông tin thanh toán thực tế trước khi kết luận giá.
