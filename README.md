# Mô phỏng điều khiển tốc độ PMSM bằng Python

Nguyễn Khả Dương (MSSV 261806401) thực hiện chuyên đề dưới sự hướng dẫn của
giảng viên Võ Hữu Hậu.

Dự án so sánh bộ điều khiển PI khử cực và zero (`PI_ZPE`) với bộ điều khiển
trượt có lớp biên (`SMC_BL`) trên động cơ đồng bộ nam châm vĩnh cửu (PMSM).
Mô hình dq trung bình chạy cục bộ bằng Python, không cần MATLAB hay Simulink.

Để xem ngay 18 ca danh định, mở [báo cáo có sẵn](results/index.html) trong
trình duyệt. Để giữ bản này, hãy chọn thư mục mới bằng `--output` khi chạy lại.

## Cài đặt và chạy thử

Cần Python từ 3.10, NumPy từ 2.0 đến dưới 3 và Matplotlib từ 3.9 đến dưới 4
để vẽ hình. Cài đặt từ [danh sách thư viện](requirements.txt) tại thư mục
chứa [run.py](run.py). Sau khi cài xong, có thể mô phỏng ngoại tuyến.

### Windows

Cài [Python](https://www.python.org/downloads/) và bật tùy chọn thêm Python
vào PATH. Trong PowerShell, chạy một ca với cả hai bộ điều khiển.

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe run.py case --rpm 100 --load 0.9 --output results_demo
```

Cũng có thể nhấp đúp [CAI_DAT_WINDOWS.bat](CAI_DAT_WINDOWS.bat) để cài đặt,
sau đó chạy [CHAY_MO_PHONG.bat](CHAY_MO_PHONG.bat). Tệp thứ hai chạy toàn bộ
thí nghiệm, **ghi vào `results/`** và mở báo cáo nếu lệnh thành công.

### Linux và macOS

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python run.py case --rpm 100 --load 0.9 --output results_demo
```

Kiểm tra `results_demo/run_status.json`. Khi trạng thái là `COMPLETED`,
mở `results_demo/index.html` để xem tốc độ, dòng trục q và mômen.
Tải bằng 90% mômen định mức được đóng tại giây thứ nhất.

## Chọn thí nghiệm

| Lệnh sau `python run.py` | Nhiệm vụ | Thư mục mặc định |
| --- | --- | --- |
| `all` hoặc bỏ trống | Chạy lưới, kiểm chứng và khảo sát | `results/` |
| `grid` | So 18 ca với chuẩn Python | `results_grid/` |
| `validate` | Kiểm tra hệ số, giới hạn và bước RK4 | `results_validate/` |
| `sensitivity` | Khảo sát ba chiều rộng lớp biên SMC | `results_sensitivity/` |
| `audit` | In và lưu kết quả kiểm tra công thức | `results_audit/` |
| `case` | Chạy một điểm tốc độ và tải | `results_case/` |

Thêm `--no-plots` để chỉ cần NumPy. Lệnh `audit` luôn bỏ qua phần vẽ và HTML.
Dùng `--config` để thay tham số. Ví dụ sau áp dụng
[cấu hình SMC](example_smc.json) với lớp biên 0,1 rad/s.

```bash
.venv/bin/python run.py all --config example_smc.json --output results_smc
.venv/bin/python -m unittest discover -s tests -v
```

## Tài liệu

- [Phân tích dự án PMSM](docs/Huong_dan_thuyet_trinh_PMSM.md) giải thích
  nguyên lý điều khiển, từng biểu đồ và cách tính các chỉ tiêu từ dữ liệu gốc.
- [Thiết kế và mô hình](docs/thiet-ke.md) trình bày kiến trúc, phương trình,
  giả thiết và trình tự cập nhật bộ điều khiển.
- [Cấu hình và dữ liệu](docs/van-hanh.md) giải thích tham số, cách đọc chỉ tiêu,
  trạng thái chạy và cách xử lý lỗi.
- [Rà soát dự án](docs/review.md) ghi kết quả chạy lại và các vấn đề
  liên quan đến tệp đầu ra, thời điểm đóng tải và báo cáo HTML.
- [Biên bản kiểm chứng](KIEM_CHUNG.md) ghi môi trường, ngưỡng so sánh và
  kết quả kiểm thử.

Mô hình phục vụ so sánh số. Khi sử dụng kết quả, cần trích dẫn
[bài báo của Hau Huu Vo (2023)](https://doi.org/10.55579/jaec.202373.414)
và nêu rõ các giả thiết triển khai.
