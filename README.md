# Phân tích nhật ký Git hằng đêm

## Phạm vi bản 0.1

Một tác vụ batch đọc các kho Git đã có trên máy, thống kê riêng theo nhóm, kho và ngày, xuất JSON/CSV rồi ghi nhật ký kết xuất. Lần chạy mặc định phân tích ngày liền trước theo UTC+7. Đầu ra đi theo cấu trúc ngày / mã lần chạy / nhóm / kho. Báo cáo của lần chạy thành công nằm trong thư mục reports, cạnh audit.json. Một kho lỗi vẫn cho phép xử lý các kho còn lại, và tiến trình trả mã 1 để bộ lập lịch nhận biết tác vụ gặp lỗi.

## Quy tắc cần rà soát trước thực nghiệm

- Chốt lịch sử theo SHA của ref đầu vào. Chọn ref của nhánh mặc định hoặc SHA cụ thể khi cấu hình.
- Dùng ngày committer sau khi đổi sang UTC+7 và loại commit merge. Các commit thường đã được merge vào nhánh đích vẫn được tính.
- Đếm tác giả theo email chuẩn hóa chữ thường. Dùng tên làm giá trị dự phòng khi email rỗng. Báo cáo chỉ chứa số lượng.
- Đếm lượt thay đổi tệp theo từng commit, nên một tệp sửa trong hai commit đóng góp hai lượt. Thống kê dòng lấy từ chỉ số diff của PyDriller. Ngày trống tạo báo cáo với năm chỉ số bằng 0.
- Mỗi mã nhóm có thể có nhiều kho. Báo cáo hiện tại ở cấp nhóm và kho. Nếu cần tổng số tác giả duy nhất trên nhiều kho của một nhóm, phải xác định quy tắc khử trùng trước khi tổng hợp.

## Chạy demo trên máy có Python và Git

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe demo.py --root fixture
.\.venv\Scripts\python.exe analyze.py --config fixture/sources.json --date 2026-12-06
.\.venv\Scripts\python.exe analyze.py --config fixture/sources.json --date 2026-12-05
```

Mỗi kho fixture ngày 06/12 có 3 commit từ 2 tác giả, 3 lượt thay đổi tệp, 3 dòng thêm và 0 dòng xóa. Ngày 05/12 có năm chỉ số bằng 0. Chạy lại cùng dữ liệu và SHA, đối chiếu nội dung report.json. Mã lần chạy và thời gian nằm ở audit.json. Để thử lỗi, đổi một đường dẫn trong bản sao cấu hình rồi kiểm tra audit.json của kho tương ứng có trạng thái failed.

## Đóng gói và chạy bằng Docker

Chạy từ gốc dự án sau khi đã sinh fixture. Dữ liệu đầu vào được gắn ở chế độ chỉ đọc.

```powershell
New-Item -ItemType Directory -Path output -Force
docker build -t git-nightly-analysis:0.1.1 .
docker run --rm --mount "type=bind,source=$($PWD.Path)\fixture,target=/input,readonly" --mount "type=bind,source=$($PWD.Path)\output,target=/output" git-nightly-analysis:0.1.1 --config /input/sources.json --output /output --date 2026-12-06
```

Nếu Git báo dubious ownership trong container, chạy với UID của chủ dữ liệu hoặc cấu hình safe.directory riêng cho các kho demo đã xác minh, ví dụ bằng các tùy chọn sau ngay trước tên image.

```powershell
-e GIT_CONFIG_COUNT=2 -e GIT_CONFIG_KEY_0=safe.directory -e GIT_CONFIG_VALUE_0=/input/repo-1 -e GIT_CONFIG_KEY_1=safe.directory -e GIT_CONFIG_VALUE_1=/input/repo-2
```

## Các mốc xây dựng tiếp theo

| Mốc | Tiêu chí hoàn thành |
| --- | --- |
| Tính đúng | Bổ sung fixture có merge, xóa tệp, thêm nhiều tệp và commit qua ranh giới ngày UTC+7. Đối chiếu với kết quả kỳ vọng và kiểm thử thêm 2–3 kho công khai cố định SHA. |
| Vận hành đám mây | Đưa image có phiên bản lên GHCR, cấu hình GitHub Actions chạy tay và chạy lịch. Cố định ngày đích khi chạy lại. Quản lý quyền đọc repo riêng qua Secrets, tách quyền truy cập báo cáo khỏi cách đặt thư mục. |
| Đo hiệu năng | Thử 1.000, 5.000, 10.000 commit mỗi kho theo số nhóm đã xác định, chẳng hạn 1, 3, 5 nhóm. Chạy 5 lần mỗi cấu hình. Ghi CPU time, RAM đỉnh, trung vị, P95 và tỷ lệ hoàn thành trong 60 giây. Đo toàn lô đọc Git và kết xuất với kho đã có sẵn. Đo thêm truy xuất từ xa và độ trễ lập lịch ở các cột riêng. |
| Chạy lịch 14 đêm | Ghi 14 thời điểm dự kiến kể cả lịch bị bỏ lỡ. Đếm thành công theo báo cáo hợp lệ, ghi độ trễ so với lịch và thực hành chạy lại khi lỗi. |
| Chi phí và runbook | Dùng cùng tải và thời hạn lưu báo cáo. Máy Trường tính tài nguyên phân bổ, điện và quản trị. Cloud tính giờ máy hoặc phút runner, lưu trữ và các phí áp dụng. Runbook có triển khai, kiểm tra kết quả, lỗi kho/token, lỗi kết xuất và chạy bù. |
| Lưu trữ | Khảo sát DuckDB làm nơi tổng hợp số liệu vận hành. Giữ JSON/CSV làm đầu ra kiểm tra và trao đổi dữ liệu. |

Ví dụ tạo tải riêng bằng `python demo.py --root fixture-1000x3 --commits 1000 --groups 3`. Loại thời gian sinh dữ liệu khỏi phép đo phân tích. Với tải thực nghiệm, dùng cùng ảnh container, cấu hình CPU/RAM và điều kiện lưu trữ giữa các lần lặp.


## Workflow kiểm chứng trên GitHub

Đặt toàn bộ tệp của bản 0.1.1 ở gốc kho GitHub, bao gồm .github/workflows/validate.yml. Trên nhánh mặc định, mở Actions, chọn Validate Git analysis và bấm Run workflow. Workflow kiểm thử với PyDriller, build ảnh Docker, chạy hai kho mẫu trong container và đối chiếu báo cáo trước khi lưu artifact demo-reports. Workflow kiểm chứng dùng thao tác chạy tay. Lịch hằng đêm là bước vận hành sau khi kiểm chứng thành công.

## Chạy kiểm thử

Tại thư mục gốc của dự án, chạy:

```powershell
python -m pip install -r requirements.txt
python -m unittest -v
```

GitHub Actions tự chạy bộ kiểm thử khi mở pull request vào `main`
và khi có commit mới được đẩy lên `main`.

## Minh chứng Nightly chạy theo lịch

Workflow Nightly được cấu hình chạy lúc 00:17 giờ Việt Nam. Ba lượt
dưới đây đã chạy thành công với sự kiện `schedule`:

- [Lượt 47996327212](https://github.com/teodev005/git-nightly-analysis/actions/runs/47996327212)
- [Lượt 48215191330](https://github.com/teodev005/git-nightly-analysis/actions/runs/48215191330)
- [Lượt 48491316656](https://github.com/teodev005/git-nightly-analysis/actions/runs/48491316656)

## Thành viên và phần việc trong bản nộp lại

| Thành viên | Phần việc |
| --- | --- |
| Nguyễn Văn Hùng | Bổ sung workflow CI tự động chạy bộ kiểm thử. |
| Lâm Hoàng Đông | Bổ sung ca kiểm thử đếm lượt thay đổi khi cùng một tệp được sửa qua hai commit. |
| Phan Anh Khoa | Review workflow CI, cập nhật hướng dẫn và tổng hợp minh chứng Nightly. |

## Thực nghiệm trên kho đồ án sinh viên

Kết quả chạy cục bộ khớp cả năm chỉ số với Git CLI tại SHA và ngày đã chọn.

| Kho | SHA | Ngày (UTC+7) | Commit | Tác giả | Lượt tệp | Dòng thêm | Dòng xóa |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| [Phát hiện mã trùng lặp](https://github.com/2324802010297-netizen/phat-hien-ma-trung-lap/tree/6a55d93b7aafb190e28f2a387d18fa15c3ffe25a) | `6a55d93` | 10/12/2026 | 8 | 3 | 8 | 237 | 197 |
| [CalmLearn](https://github.com/johnmain2324/CalmLearn/tree/ae31ab6a5f32c9fc483bed1f4d31b55f68444734) | `ae31ab6` | 01/11/2026 | 7 | 1 | 63 | 2.346 | 45 |

Để chạy lại trên GitHub, mở **Actions → Cross-check public Git repositories → Run workflow**.
Khi job hoàn tất, xem **Summary** hoặc tải artifact `public-evidence`.
Workflow chỉ đọc lịch sử của các kho nguồn và đối chiếu kết quả bằng Git CLI.
