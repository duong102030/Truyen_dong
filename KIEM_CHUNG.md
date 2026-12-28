# Kiểm chứng mô phỏng PMSM

## Kết quả ngày 28/12/2026

Môi trường chạy lại trên Linux gồm Python 3.12.3, NumPy 2.5.5 và Matplotlib
3.11.2. Các lần chạy dùng thư mục riêng để giữ nguyên [báo cáo gốc](results/index.html).

| Phép kiểm tra | Kết quả |
| --- | --- |
| Kiểm thử tự động | 12/12 đạt |
| Lưới danh định | 18/18 ca đạt, trạng thái `PASS_REFERENCE` |
| Sai khác tuyệt đối lớn nhất | 1,77636 × 10⁻¹⁴ theo đơn vị từng cột |
| Kiểm chứng hệ số, giới hạn và bước RK4 | Cả PI ZPE và SMC lớp biên đều đạt |
| Trước và sau chỉnh sửa | 25 NPZ khớp từng mảng, 29 CSV khớp từng byte |

So với bản lưu trong [results/](results/), 20 trong 25 ma trận mẫu khớp
tuyệt đối. Sai khác tuyệt đối lớn nhất trên cả 25 ma trận là 1,15676 × 10⁻¹⁰
theo đơn vị từng cột. Hai phiên bản mã cho kết quả giống nhau khi chạy lại
trên cùng máy. Chưa xác định nguyên nhân sai khác với bản lưu.

### Sai khác khi giảm một nửa bước tích phân

| Phương pháp | Sai khác tốc độ lớn nhất (rpm) | Sai khác dòng q lớn nhất (A) |
| --- | --- | --- |
| PI ZPE | 4,086 × 10⁻¹⁴ | 4,809 × 10⁻¹³ |
| SMC lớp biên | 3,908 × 10⁻¹⁴ | 7,905 × 10⁻¹³ |

## Quy trình chạy lại

Sau khi [cài đặt](README.md), chạy từ thư mục gốc với môi trường ảo đã kích hoạt.
Chọn thư mục đầu ra chưa dùng để tránh lẫn dữ liệu cũ.

```bash
python -m compileall -q run.py pmsm tests
python -m unittest discover -s tests -v
python run.py all --output results_kiem_chung
```

Xem `run_status.json` trước, sau đó đọc `reference_comparison.json` và
`validation.json` trong thư mục vừa tạo. Xem thêm
[hướng dẫn đọc dữ liệu](docs/van-hanh.md).

## Tiêu chí đánh giá

- **Lưới danh định** so các dòng theo thứ tự trong
  [bảng chuẩn Python](reference/metrics_legacy_python.csv). Ba trường nhận
  dạng phải sai khác dưới `1e-12`. Từng chỉ tiêu cần thỏa
  `abs(actual - reference) <= 1e-5 + 1e-4 * abs(reference)`.
  Cấu hình khác mặc định hoặc thiếu tệp chuẩn dẫn đến `SKIP`.
- **Giới hạn** áp dụng cho trị tuyệt đối của lệnh dòng q và chuẩn vectơ
  điện áp. Dung sai lần lượt là `1e-9` A và `1e-8` V.
- **Hệ số PI** thỏa `K_p_w k_t / J_m = omega_cw` và
  `K_i_current / K_p_q = R_s / L_q` với sai khác tuyệt đối lần lượt dưới
  `1e-8` và `1e-9`.
- **Hội tụ số** tại 10 rpm, tải 0,9 lần định mức. Bước RK4 mặc định giảm
  từ 25 xuống 12,5 µs. So tại các thời điểm chung, sai khác cực đại phải
  dưới 0,01 rpm và 0,05 A.
- **Sai lệch máy** tại 100 rpm, tải 0,9 lần định mức. Tăng quán tính 50%,
  tăng điện trở 20% và giảm từ thông 10% trong mô hình máy. Giữ nguyên
  thông số bộ điều khiển.
- **Nhiễu và lớp biên** tại 10 rpm, tải 0,9 lần định mức. Nhiễu sin có
  biên độ 0,02 rpm, tần số mặc định 500 Hz. Ba giá trị lớp biên là 0,01,
  0,05 và 0,2 rad/s. Các ca nhiễu, sai lệch máy và khảo sát lớp biên
  cung cấp chỉ tiêu so sánh, chưa có ngưỡng đạt riêng về chất lượng điều khiển.

[Kiểm thử hợp đồng](tests/test_contracts.py) bao phủ đầu vào, hệ số,
cửa sổ đo và xuất NPZ. [Kiểm thử quy trình](tests/test_workflows.py)
bao phủ JSON, bảng chuẩn, mẫu cuối CSV, báo lỗi, lệnh kiểm tra công thức,
hai lưới thời gian và nhãn tần số. Kiểm thử nhãn được bỏ qua nếu thiếu Matplotlib.

## Bản lưu ngày 22/10/2026

Biên bản gốc ghi nhận 5 kiểm thử đạt, 18 ca đạt và sai khác lớn nhất
1,77636 × 10⁻¹⁴ với chuẩn Python. Môi trường khi đó dùng Python 3.12.14,
NumPy 2.5.4 và Matplotlib 3.11.2 theo
[danh sách phiên bản cũ](requirements_tested.txt). Các lệnh `audit` và
`case --no-plots` cũng đã được ghi nhận chạy với NumPy 2.3.5.
[Mã băm trong siêu dữ liệu gốc](results/run_metadata.json) thuộc phiên bản
đã tạo bản lưu.

## Phạm vi kết luận

Chuẩn đối chiếu là kết quả Python cũ. Biên bản trước ghi nhận MATLAB Online
báo khớp qua ảnh học viên cung cấp. Dự án không có dữ liệu MATLAB xuất thô.
Các kiểm tra này chưa xác nhận thực nghiệm trên động cơ, ổn định toàn cục
hay khả năng tái lập toàn bộ hệ SVPWM trong bài báo.
Xem [các giả thiết mô hình](docs/thiet-ke.md).
