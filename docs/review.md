# Rà soát dự án PMSM Python 1.0.0

## Tổng quan

Đợt rà soát ngày 29/12/2026 bao gồm giao diện dòng lệnh (CLI), mô hình động cơ, bộ điều khiển, cấu hình, xuất dữ liệu, các thí nghiệm, báo cáo HTML, biểu đồ, bộ kiểm thử, tệp lệnh Windows và kết quả lưu trữ. Lần chạy mới tái lập được các chỉ tiêu danh định. Ba vấn đề dưới đây có thể ảnh hưởng đến việc lưu và diễn giải kết quả khi chạy lại hoặc thay đổi tham số.

## Kiểm thử và xác minh

Môi trường kiểm tra gồm Windows, Python 3.13.0, NumPy 2.5.5 và Matplotlib 3.11.2. Mỗi lần chạy dùng một thư mục tạm riêng. Các lệnh CLI chạy trực tiếp trong môi trường ảo của dự án. Hai tệp lệnh Windows chỉ được kiểm tra qua nội dung mã.

| Hạng mục | Điều kiện | Kết quả |
|---|---|---|
| [Kiểm thử các ràng buộc](../tests/test_contracts.py) và [kiểm thử quy trình](../tests/test_workflows.py) | Bật chức năng vẽ biểu đồ | Đạt 15/15 |
| `all` | Cấu hình mặc định, có biểu đồ | `PASS_REFERENCE`, cả 18 dòng khớp dữ liệu chuẩn |
| `case` | 100 rpm có biểu đồ và 10 rpm không vẽ biểu đồ, cả hai phương pháp, tải 90% | `COMPLETED`, mỗi lần chạy có hai dòng |
| `grid` | [Cấu hình SMC tùy chỉnh](../example_smc.json), không vẽ biểu đồ | `COMPLETED_REFERENCE_SKIPPED` |
| `validate` | Mặc định, không vẽ biểu đồ | `PASS_NUMERICAL_VALIDATION` |
| `sensitivity` | Mặc định, không vẽ biểu đồ | `COMPLETED`, ba độ rộng lớp biên |
| `audit` | Mặc định | `COMPLETED`, xuất kết quả kiểm tra công thức, không tạo HTML |

Các giá trị số của lần chạy mới trùng với [18 dòng danh định](../results/metrics.csv), [2 dòng kiểm chứng](../results/validation.csv) và [3 dòng khảo sát lớp biên](../results/boundary_sensitivity.csv) đã lưu. [Thông tin lần chạy cũ](../results/run_metadata.json) ghi Python 3.12.14 và NumPy 2.5.4. Mã băm của cả tám tệp Python đều khác bản hiện tại, kể cả sau khi chuẩn hóa ký tự xuống dòng về LF. Kết quả xác nhận khả năng tái lập các số liệu đã so sánh. Khi xác định phiên bản mã nguồn đã chạy, cần dùng thông tin của lần chạy mới.

## Giới hạn và vấn đề đã xác nhận

### Ưu tiên trung bình — nguy cơ ghi đè kết quả

[Chương trình dòng lệnh](../run.py) dùng lại thư mục đầu ra nếu đã tồn tại. Lệnh `all` mặc định ghi vào thư mục lưu trữ `results/`. Lần chạy mới có thể ghi đè một phần dữ liệu và để lại hình hoặc chuỗi mẫu cũ. Nếu cấu hình lỗi ngay từ đầu, chương trình vẫn có thể ghi trạng thái `FAILED` vào thư mục cũ dù chưa tạo chỉ tiêu mới.

Trong [mô-đun xuất dữ liệu](../pmsm/experiments.py), hàm `case_name` dùng sáu chữ số có nghĩa. Với tải 0,9, hai tốc độ 100,00001 và 100,00002 rpm cùng tạo tên `SMC_BL_100rpm_load0p9`. Nếu dùng chung thư mục, lần xuất thứ hai ghi đè cả tệp NPZ và CSV của lần đầu.

**Cách phòng tránh.** Dùng một thư mục mới cho mỗi lần chạy. Lưu câu lệnh, cấu hình và thông tin môi trường cùng kết quả. Đối chiếu tốc độ và hệ số tải trong từng tệp NPZ trước khi tổng hợp.

**Kiểm thử đề xuất.** Xuất hai điểm làm việc gần nhau vào cùng thư mục. Sau khi sửa, chương trình cần giữ được cả hai bộ dữ liệu hoặc báo rõ lý do từ chối lần xuất thứ hai.

### Ưu tiên thấp — phân loại mẫu tại thời điểm đóng tải

[Bộ kiểm tra tham số](../pmsm/parameters.py) cho phép sai số nhỏ khi căn chỉnh thời gian. [Bộ giải](../pmsm/simulation.py) làm tròn thời điểm đóng tải về chỉ số bước tích phân, còn [hàm tính chỉ tiêu](../pmsm/metrics.py) so sánh thời gian từng mẫu với giá trị cấu hình ban đầu.

Với bước tích phân mặc định và `load_time = 1.0000000000001`, bộ giải đóng tải ở mẫu có chỉ số 40 000 (1,0 s). Hàm tính chỉ tiêu bắt đầu cửa sổ sau đóng tải ở chỉ số 40 001 (1,000025 s). Khi dùng giá trị mặc định 1,0 s, hai cách xác định trùng nhau.

**Cách phòng tránh.** Chọn thời điểm trùng với bước tính. Nên bổ sung kiểm thử yêu cầu bộ giải và hàm tính chỉ tiêu sử dụng cùng chỉ số đóng tải.

### Ưu tiên thấp — bảng khảo sát lớp biên xuất hiện hai lần

Khi chạy riêng `sensitivity`, [chương trình chính](../run.py) truyền cùng dữ liệu vào bảng chính và bảng bổ sung của [mô-đun tạo HTML](../pmsm/html_report.py). Trang kết quả hiển thị hai bảng giống nhau, mỗi bảng có ba độ rộng lớp biên. Trong chế độ `all`, hai bảng sử dụng dữ liệu khác nhau.

**Cách xử lý.** Chỉ đọc `boundary_sensitivity.csv` một lần. Nên bổ sung kiểm thử xác nhận mỗi chế độ chỉ hiển thị một bảng khảo sát lớp biên.

## Tài liệu liên quan

- [Phân tích dự án](Huong_dan_thuyet_trinh_PMSM.md) giải thích ý nghĩa vật lý của kết quả.
- [Thiết kế hệ thống](thiet-ke.md) mô tả bộ điều khiển, chuỗi mẫu và cách tính chỉ tiêu.
- [Vận hành](van-hanh.md) trình bày câu lệnh, ngưỡng kiểm tra và trạng thái chạy.
- [Biên bản kiểm chứng](../KIEM_CHUNG.md) ghi lại môi trường kiểm tra trước đây.
