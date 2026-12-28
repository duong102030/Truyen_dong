# Cấu hình, vận hành và kiểm chứng mô phỏng PMSM

## Tổng quan

Chạy các ví dụ tại [thư mục gốc dự án](../README.md). Xem [phân tích dự án](Huong_dan_thuyet_trinh_PMSM.md) để đọc biểu đồ và [tài liệu thiết kế](thiet-ke.md) để tra phương trình điều khiển cùng các cột dữ liệu.

## Môi trường và thư viện

| Thành phần | Yêu cầu | Vai trò |
|---|---|---|
| Python | Từ 3.10, cần phiên bản thư viện tương thích | Kiểu dữ liệu, lớp dữ liệu, dòng lệnh, JSON, CSV và kiểm thử |
| NumPy | `>=2.0,<3` | Mảng dữ liệu, tích phân `trapezoid`, thống kê và lưu NPZ nén |
| Matplotlib | `>=3.9,<4` | Vẽ biểu đồ tùy chọn bằng bộ kết xuất Agg không cần giao diện đồ họa |

[requirements.txt](../requirements.txt) quy định khoảng phiên bản. [requirements_tested.txt](../requirements_tested.txt) ghi nhận NumPy 2.5.4 và Matplotlib 3.11.2 với Python 3.12.14. Chương trình chạy cục bộ, không cần MATLAB, Simulink, máy chủ web hoặc bộ giải phương trình vi phân bên ngoài.

### Windows PowerShell

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe run.py audit --output results_audit_demo
```

[CAI_DAT_WINDOWS.bat](../CAI_DAT_WINDOWS.bat) tạo hoặc dùng lại `.venv` và cài các thư viện theo khoảng phiên bản. [CHAY_MO_PHONG.bat](../CHAY_MO_PHONG.bat) dùng môi trường đó để chạy `all`, vẽ hình và mở `results/index.html` khi mã thoát bằng 0. Để giữ kết quả cũ, dùng dòng lệnh với `--output` trỏ đến thư mục mới.

### Linux hoặc macOS

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python run.py audit --output results_audit_demo
```

Trong các ví dụ tiếp theo, `python` chỉ trình thông dịch đã cài thư viện. Nếu chưa kích hoạt môi trường ảo trong PowerShell, thay bằng `.\.venv\Scripts\python.exe`. Để chỉ tính số, cài NumPy bằng `python -m pip install "numpy>=2.0,<3"` và thêm `--no-plots`. Lệnh `audit` tự bỏ qua Matplotlib.

## Thông số kỹ thuật

### Các trường cấu hình

[Parameters](../pmsm/parameters.py) là lớp dữ liệu bất biến. Bảng sau liệt kê toàn bộ trường JSON với giá trị mặc định theo cú pháp đầu vào. Mỗi giá trị phải là số hữu hạn. Chương trình từ chối giá trị logic, chuỗi, `null` và khóa không có trong bảng.

| Khóa | Mặc định | Đơn vị | Ý nghĩa và điều kiện |
|---|---:|---|---|
| `R_s` | 0.3 | Ω | Điện trở stato, dương |
| `L_d` | 0.0085 | H | Điện cảm trục d, dương |
| `L_q` | 0.0085 | H | Điện cảm trục q, dương |
| `Phi_M` | 0.185 | Wb | Từ thông móc vòng nam châm, dương |
| `n_p` | 3 | đôi | Số đôi cực, nguyên dương |
| `J_m` | 0.0755 | kg·m² | Mômen quán tính rôto, dương |
| `B_m` | 0.001 | N·m·s/rad | Hệ số ma sát nhớt, không âm |
| `T_N` | 12.5 | N·m | Mômen định mức để quy đổi tải, dương |
| `I_N` | 14.9 | A | Dòng định mức dùng để kiểm tra hằng số mômen theo công thức thay thế, dương |
| `U_N` | 180 | V | Điện áp định mức, dương |
| `P_N` | 3900 | W | Công suất định mức, dương |
| `n_N` | 3000 | rpm | Tốc độ định mức, dương |
| `f_s` | 20000 | Hz | Tần số cập nhật điều khiển, dương |
| `I_max` | 21.1 | A | Giới hạn đối xứng của dòng đặt trục q, dương |
| `U_max` | 255 | V | Độ lớn tối đa của vectơ điện áp d–q, dương |
| `dt` | 0.000025 | s | Bước tích phân, dương |
| `stop` | 2.0 | s | Thời điểm kết thúc, tối thiểu 0,4 s |
| `load_time` | 1.0 | s | Thời điểm đóng tải, lớn hơn 0 và nhỏ hơn `stop - 0.2` |
| `T_i_sw` | 0.02 | s | Thời gian tích phân của mặt trượt, dương |
| `phi` | 0.05 | rad/s | Ngưỡng bão hòa mỗi phía quanh 0, dương |
| `load_bound` | 11.25 | N·m | Cận mômen tải giả định để tính hệ số tiếp cận mặt trượt, không âm |
| `eta` | 50 | rad/s² | Biên dự phòng của luật tiếp cận, dương |
| `antiwindup` | 2000 | s⁻¹ | Hệ số chống bão hòa tích phân theo phương pháp tính ngược ở vòng dòng điện, không âm |
| `noise_rpm` | 0 | rpm | Biên độ đỉnh của nhiễu đo hình sin, không âm |
| `noise_hz` | 500 | Hz | Tần số nhiễu, không âm |

Theo [ràng buộc thời gian](thiet-ke.md), mỗi chu kỳ điều khiển và toàn bộ mô phỏng phải chứa số nguyên bước tích phân. Trước khi đóng tải phải có số nguyên chu kỳ điều khiển.

## Cấu hình và sử dụng

### Tùy chọn dòng lệnh

```text
python run.py [all|grid|validate|sensitivity|audit|case] [--config PATH]
              [--output PATH] [--no-plots] [--rpm RPM] [--load FRACTION]
              [--method {both,PI_ZPE,SMC_BL}]
```

| Đối số | Mặc định | Tác dụng |
|---|---|---|
| `command` | `all` | Chọn quy trình |
| `--config` | Giá trị trong lớp tham số | Nạp đối tượng JSON chứa một phần hoặc toàn bộ trường |
| `--output` | `results` cho `all`, `results_<command>` cho các lệnh khác | Đường dẫn mặc định tính từ thư mục chứa chương trình. Đường dẫn tương đối do người dùng nhập tính từ thư mục làm việc |
| `--no-plots` | Tắt | Bỏ qua Matplotlib và hình vẽ. Các lệnh trừ `audit` vẫn tạo HTML |
| `--rpm` | 100 | Chỉ dùng với `case`. Tốc độ hữu hạn, lớn hơn 0, đơn vị rpm |
| `--load` | 0.9 | Chỉ dùng với `case`. Hệ số nhân với `T_N`, hữu hạn và không âm, có thể lớn hơn 1 |
| `--method` | `both` | Chỉ dùng với `case`. Chọn `PI_ZPE`, `SMC_BL` hoặc cả hai |

Các chế độ khác vẫn chấp nhận ba tùy chọn của `case` nhưng dùng điểm làm việc riêng. Nhập `--load 0.9` để đặt tải 90%. Nhập `--load 90` sẽ yêu cầu tải gấp 90 lần mômen định mức.

### Ví dụ

Dùng thư mục riêng cho từng lần chạy để tránh trộn kết quả mới với tệp cũ.

```bash
python run.py --help
python run.py audit --output results_audit_demo
python run.py case --rpm 10 --load 0.9 --method both --output results_pair
python run.py grid --config example_smc.json --no-plots --output results_custom_grid
python run.py validate --no-plots --output results_check
python run.py sensitivity --no-plots --output results_sweep
python run.py all --no-plots --output results_full_check
```

[example_smc.json](../example_smc.json) chỉ ghi đè hai trường dưới đây. Các trường còn lại giữ giá trị mặc định.

```json
{
  "T_i_sw": 0.02,
  "phi": 0.1
}
```

[parameters_default.json](../parameters_default.json) là cấu hình tham khảo. Khi không có `--config`, chương trình khởi tạo trực tiếp `Parameters()`. Khóa `derived` trong thông tin lần chạy chỉ dùng cho đầu ra. Cần bỏ khóa này khi sao chép đối tượng tham số để dùng làm đầu vào.

### Tệp kết quả theo lệnh

Mỗi lần chạy hoàn tất đều tạo `equation_audit.json`, `run_metadata.json` và `run_status.json`. Ngoại trừ `audit`, các chế độ còn tạo `metrics.csv` và `index.html`. Báo cáo `case` đặt các phương pháp cạnh nhau và hiển thị ba chữ số thập phân. Giá trị dương nhỏ hơn 0,001 được ghi là `< 0,001`. Các chế độ HTML khác hiển thị sáu chữ số có nghĩa và ghi theo ngưỡng khi độ lớn dưới `1e-9`. Dùng CSV để đối chiếu số liệu.

| Lệnh | Nội dung `metrics.csv` | Tệp và thư mục bổ sung |
|---|---|---|
| `audit` | Không tạo | In kết quả kiểm tra công thức ra màn hình. Không tạo chuỗi mẫu hoặc HTML |
| `case` | Một hoặc hai dòng gồm thông tin nhận dạng và tám chỉ tiêu | `traces/` |
| `grid` | 18 dòng theo tốc độ, tải và phương pháp | `traces/`, `reference_comparison.json` và `reference_absolute_differences.csv` khi đã so sánh từng dòng |
| `validate` | Hai dòng có `method`, `max_delta_rpm` và `max_delta_Iq_A` | `validation.json`, `validation.csv`, `validation_traces/stress/` và `validation_traces/noise/` |
| `sensitivity` | Ba dòng có `phi_rad_s` và tám chỉ tiêu | `boundary_sensitivity.csv` và thư mục riêng cho từng độ rộng trong `sensitivity_traces/` |
| `all` | Chỉ 18 dòng danh định | Gộp đầu ra của lưới thí nghiệm, kiểm chứng và khảo sát. Chỉ tiêu kiểm chứng và khảo sát nằm trong các tệp riêng |

Các trường nhận dạng của `grid` và `case` gồm `rpm_ref`, `load_fraction` và `method_id`. CSV kiểm chứng có tiền tố `stress_` và `noise_` cho chỉ tiêu bổ sung. Khi bật vẽ hình, chương trình lưu từng cặp PNG và SVG trong `figures/`. Khi di chuyển báo cáo, giữ thư mục này cạnh `index.html`.

### Đọc chuỗi mẫu đầy đủ

Sau khi chạy lệnh `case` tạo `results_pair`, chạy đoạn Python dưới đây từ thư mục gốc. Đoạn mã xác định tốc độ thấp nhất và thời gian từ lúc đóng tải đến điểm đó.

```python
import json
import numpy as np

with np.load("results_pair/traces/SMC_BL_10rpm_load0p9.npz", allow_pickle=False) as trace:
    data = trace["data"]
    columns = trace["columns"].tolist()
    load_time = json.loads(trace["parameters_json"].item())["load_time"]
    time_s = data[:, columns.index("t_s")]
    speed = data[:, columns.index("n_rpm")]
    post = np.flatnonzero(time_s >= load_time)
    k = post[np.argmin(speed[post])]
    print(f"{speed[k]:.6f} rpm at {(time_s[k] - load_time) * 1000:.3f} ms")
```

Với tham số mặc định, kết quả như sau.

```text
9.604749 rpm at 0.525 ms
```

Tệp NPZ chứa `data`, `columns`, `method`, `rpm_ref`, `load_fraction`, `parameters_json` và `plant_json`. Hai chuỗi JSON tách tham số điều khiển và tham số động cơ. Tệp CSV đi kèm giữ mỗi mẫu thứ 20 tính từ chỉ số 0 và mẫu cuối, tổng cộng 4 001 dòng dữ liệu theo cấu hình mặc định. Khoảng cách 0,5 ms giữa các mẫu CSV có thể bỏ sót điểm cực tiểu trong ví dụ này.

## Xử lý lỗi

Chương trình phân tích đối số trước khi tạo thư mục kết quả. Nếu xảy ra lỗi nạp mô-đun ban đầu, chương trình giữ thông tin lỗi để vẫn có thể hiển thị trợ giúp. Sau khi phân tích đối số, chương trình kiểm tra lỗi này, xác thực cấu hình và kiểm tra thư viện vẽ nếu cần trước khi ghi `RUNNING`.

```mermaid
stateDiagram-v2
    [*] --> Preflight
    Preflight --> NoNewStatus : Lỗi đối số hoặc nạp mô-đun chính
    Preflight --> NoNewStatus : Lỗi sớm khi chưa có thư mục kết quả
    Preflight --> FAILED : Bắt được lỗi và có thể ghi vào thư mục có sẵn
    Preflight --> RUNNING : Đã khởi tạo đầu ra
    RUNNING --> COMPLETED : Hoàn tất audit, case hoặc sensitivity
    RUNNING --> PASS_NUMERICAL_VALIDATION : Lệnh validate đạt yêu cầu
    RUNNING --> PASS_REFERENCE : Lệnh grid hoặc all khớp bộ chuẩn
    RUNNING --> COMPLETED_REFERENCE_SKIPPED : Bỏ qua đối chiếu
    RUNNING --> REFERENCE_MISMATCH : Có sai khác và đã tạo xong báo cáo
    RUNNING --> FAILED : Bắt được ngoại lệ và ghi được trạng thái
    RUNNING --> Incomplete : Gián đoạn trước lần ghi cuối
    Incomplete --> [*]
    NoNewStatus --> [*]
    COMPLETED --> [*]
    PASS_NUMERICAL_VALIDATION --> [*]
    PASS_REFERENCE --> [*]
    COMPLETED_REFERENCE_SKIPPED --> [*]
    REFERENCE_MISMATCH --> [*]
    FAILED --> [*]
```

`Preflight`, `NoNewStatus` và `Incomplete` lần lượt mô tả giai đoạn chuẩn bị, trường hợp không có trạng thái mới và lần chạy dang dở. Chỉ các trạng thái viết hoa được ghi vào tệp.

| Mã thoát | Trạng thái hoặc điều kiện | Ý nghĩa |
|---:|---|---|
| 0 | `COMPLETED` | Đã tính xong, lệnh không đưa ra kết luận đối chiếu |
| 0 | `PASS_NUMERICAL_VALIDATION` | Lệnh kiểm chứng riêng đạt các ngưỡng số |
| 0 | `PASS_REFERENCE` | Kết quả danh định khớp bộ chuẩn Python và các bước sau hoàn tất |
| 0 | `COMPLETED_REFERENCE_SKIPPED` | Cấu hình khác mặc định hoặc thiếu tệp chuẩn |
| 1 | `REFERENCE_MISMATCH` | Kiểm tra số dòng, thứ tự và độ lệch từng chỉ tiêu |
| 1 | `FAILED` nếu ghi được | Đã xử lý `ValueError`, `OSError`, `AssertionError`, `FloatingPointError` hoặc `ImportError` phát sinh sau bước nạp ban đầu |
| 2 | Sai cú pháp dòng lệnh hoặc lỗi nạp ban đầu | Lần gọi này không tạo trạng thái mới |

Nếu thư mục đã tồn tại và có quyền ghi, khi bắt lỗi chương trình ghi `status`, `error` và `command`, không có `exit_code`. Khi kết thúc bình thường, tệp chứa `status`, `command`, `exit_code` và `elapsed_seconds`. Trạng thái `RUNNING` có thể còn lại sau gián đoạn hoặc ngoại lệ chưa xử lý. Cần kiểm tra mã thoát, thời gian cập nhật và tên lệnh. Nếu dòng chuẩn được kiểm tra thiếu giá trị bắt buộc hoặc chứa số không hữu hạn, chương trình báo `ValueError`. Nếu việc ghi trạng thái lỗi cũng gặp `OSError`, luồng lỗi chuẩn hiển thị cả hai lỗi.

## Kiểm thử và xác minh

### Kiểm thử đơn vị

```bash
python -m unittest discover -s tests -v
```

[tests/test_contracts.py](../tests/test_contracts.py) kiểm tra ràng buộc thời gian, tham số không hợp lệ, công thức hệ số, phương pháp không hỗ trợ, tốc độ đặt bằng 0, ranh giới cửa sổ đo và khả năng lưu đầy đủ dữ liệu cùng tên cột trong NPZ.

[tests/test_workflows.py](../tests/test_workflows.py) bổ sung mười kiểm thử về JSON và cửa sổ cuối kỳ, dữ liệu chuẩn, mẫu CSV cuối, lỗi khi ghi trạng thái, đầu ra của `audit`, so sánh hai bước tích phân và nhãn biểu đồ. Kiểm thử biểu đồ cần Matplotlib. Ba kiểm thử HTML cho `case` bao gồm so sánh hai phương pháp, một phương pháp với cấu hình khác mặc định và mốc PI bằng 0. Bộ kiểm thử gồm 15 trường hợp.

### Kiểm thử hồi quy và kiểm chứng số

| Hạng mục | Điều kiện | Tiêu chí đánh giá |
|---|---|---|
| Lưới danh định | 10, 100 và 1000 rpm × tải 10%, 50% và 90% × hai phương pháp | Trị tuyệt đối của dòng đặt sau giới hạn không vượt `I_max + 1e-9` A và độ lớn điện áp không vượt `U_max + 1e-8` V |
| Đối chiếu | Dùng mặc định và có [CSV chuẩn](../reference/metrics_legacy_python.csv) | Cùng số dòng và thứ tự. Sai khác từng trường nhận dạng dưới `1e-12`. Mỗi chỉ tiêu thỏa `abs(actual - expected) <= 1e-5 + 1e-4 * abs(expected)` |
| Hệ số điều khiển | Dùng chung bộ tham số | Sai lệch tuyệt đối dưới `1e-8` với `K_p_w * k_t / J_m = omega_cw` và dưới `1e-9` với `K_i_current / K_p_q = R_s / L_q` |
| Hội tụ RK4 | 10 rpm, tải 90%, hai phương pháp. Giảm một nửa `dt`, giữ `f_s` | So sánh mẫu bước lớn với mẫu cách hai bước nhỏ từ chỉ số 0. Sai lệch cực đại dưới 0,01 rpm và 0,05 A. Lệnh ở bước lớn phải thỏa giới hạn |
| Sai lệch tham số | 100 rpm, tải 90%. Nhân `J_m` với 1,5, `R_s` với 1,2 và `Phi_M` với 0,9 | Ghi chỉ tiêu hai phương pháp, không đặt ngưỡng riêng cho khả năng bám tốc độ |
| Nhiễu đo | 10 rpm, tải 90%, hai phương pháp | Đặt `noise_rpm` bằng 0,02 và giữ `noise_hz` theo cấu hình. Ghi chỉ tiêu, không đặt ngưỡng hiệu năng |
| Khảo sát lớp biên | `SMC_BL` ở 10 rpm, tải 90% | Lần lượt đặt `phi` bằng 0,01, 0,05 và 0,2 rad/s với biên độ nhiễu 0,02 rpm. Ghi cả ba kết quả |

Nếu mọi giá trị trong cấu hình trùng mặc định, chương trình vẫn đối chiếu với bộ chuẩn. Chế độ `all` dùng lại chuỗi mẫu danh định làm dữ liệu bước lớn. Trạng thái cuối giữ kết quả đối chiếu trừ khi bước sau gặp ngoại lệ. Đọc riêng `validation.json` để xem kết quả kiểm chứng.

### Truy xuất thông tin lần chạy

Lưu cùng nhau `run_status.json`, `run_metadata.json`, cấu hình đầu vào, các bảng chỉ tiêu và chuỗi mẫu liên quan. Thông tin lần chạy gồm thời điểm UTC, phiên bản môi trường, tham số, hệ số suy ra, cửa sổ đo, khoảng lấy mẫu CSV và mã băm SHA-256 của `run.py` cùng `pmsm/*.py`. Với `case`, lấy điểm làm việc và phương pháp từ bảng chỉ tiêu hoặc NPZ. Cần lưu riêng câu lệnh đầy đủ.

## Chẩn đoán sự cố

| Hiện tượng | Nguyên nhân có thể gặp | Cách xử lý |
|---|---|---|
| Mã thoát 2 trước khi tạo kết quả | Sai đối số hoặc thiếu thư viện tính toán | Dùng cùng trình thông dịch chạy `python run.py --help` và `python -m pip show numpy` |
| Mã thoát 1 trước khi mô phỏng | Thiếu thư viện vẽ, JSON lỗi hoặc thư mục không ghi được | Chạy `audit` với cùng cấu hình. Đọc thông báo lỗi. Thêm `--no-plots` nếu chỉ cần số liệu |
| Lỗi căn chỉnh thời gian | Chu kỳ điều khiển không chứa số nguyên bước tích phân | Ở 20 kHz, dùng `dt = 0.000025` hoặc `0.0000125` và chọn thời điểm đóng tải là bội của 0,00005 s |
| Thiếu `index.html` | Chạy `audit`, bị gián đoạn hoặc lỗi | Xem `run_status.json`. Lệnh `audit` chỉ xuất JSON |
| `COMPLETED_REFERENCE_SKIPPED` ngoài dự kiến | Cấu hình thay đổi hoặc thiếu bộ chuẩn | Xem `reference_comparison.json` và đường dẫn bộ chuẩn. Chạy lại `grid` mặc định trong thư mục mới |
| Sai khác nhưng thiếu CSV độ lệch | Số dòng khác nhau | Kiểm tra tiêu đề và số trường hợp trước khi so sánh |
| Đỉnh trong CSV khác bảng tổng hợp | CSV bỏ qua các mẫu trung gian | Tính lại từ NPZ đầy đủ theo đúng cửa sổ đo |
| Dòng quá lớn hoặc bám kém | Nhập tải theo phần trăm hoặc bão hòa | Dùng `--load 0.9` cho tải 90%. Xem `Iq_raw_A`, `Iq_ref_A` và cờ bão hòa |
| Có hình khi đã tắt vẽ | Còn tệp cũ | Dùng `--output` mới. Kiểm tra liên kết báo cáo và thông tin lần chạy |
| Mẫu không hữu hạn hoặc kiểm tra hội tụ lỗi | Bước tích phân, tham số hoặc hệ số không phù hợp | Khôi phục mặc định, chạy `validate`, thay từng trường và giữ đúng ràng buộc thời gian |

## Giới hạn và vấn đề đã biết

- Mô hình bỏ qua đóng cắt linh kiện bán dẫn, thời gian chết, động học pin, hệ truyền lực và chuyển động xe. Giới hạn điện áp hình tròn chỉ là xấp xỉ. Ước lượng điện áp một chiều trong `audit` dựa trên giả thiết lý tưởng.
- Chưa xác định chắc chắn quy ước dòng hiệu dụng hay đỉnh, điện áp pha hay dây trong bài báo gốc. Mô phỏng dùng hằng số mômen suy từ từ thông và hệ số vòng tốc độ đã hiệu chỉnh. Dự án thiếu mô hình Simulink gốc và dữ liệu MATLAB thô.
- Tốc độ đặt phải dương và tải không âm. CLI không giới hạn tốc độ theo định mức hoặc chặn tải trên 100%. Dữ liệu hợp lệ vẫn có thể vượt khả năng động cơ. Thay đổi tải không tự điều chỉnh `load_bound`.
- Nhiễu đo là một sóng hình sin xác định. Thí nghiệm thay đổi đồng thời ba tham số chưa tách được ảnh hưởng riêng. Hội tụ số và kết quả hồi quy chưa chứng minh ổn định toàn cục hoặc hiệu năng phần cứng.
- Bộ giải giữ toàn bộ chuỗi mẫu trong bộ nhớ. Mỗi mảng mặc định chiếm khoảng 6,7 MiB cho 80 001 dòng × 11 số thực 64 bit. Lưới danh định giữ 18 mảng, khoảng 121 MiB, chưa kể mảng tạm, hình và dữ liệu kiểm chứng.
- Chương trình không tự dọn hay đánh phiên bản thư mục kết quả. Tên tệp dùng sáu chữ số có nghĩa và thay dấu chấm bằng `p`. Các cấu hình cùng điểm làm việc hoặc giá trị rất gần nhau có thể ghi đè kết quả. Xem [báo cáo rà soát](review.md).
- Chỉ tiêu cuối kỳ dùng 0,2 s cuối. Một số biểu đồ nhiễu và khảo sát chỉ hiển thị 0,1 s cuối. Sai số nhỏ chỉ mô tả khoảng quan sát.

- [Danh sách mã băm](../manifest_sha256.json) phản ánh một thời điểm cụ thể. Chỉnh sửa tài liệu và chuyển đổi ký tự xuống dòng trong Git có thể làm thay đổi mã băm. Khi xác định mã nguồn đã chạy, dùng mã băm ghi trong lần chạy mới.

## Tài liệu tham khảo

1. H. H. Vo (2023). *Sliding Mode Speed Controller Design for Field Oriented Controlled PMSM Drive of an Electric Vehicle*. Journal of Advanced Engineering and Computation, 7(3), 164–173. [DOI 10.55579/jaec.202373.414](https://doi.org/10.55579/jaec.202373.414).
2. [Giới thiệu dự án](../README.md) và [biên bản kiểm chứng](../KIEM_CHUNG.md) cung cấp hướng dẫn cài đặt và bối cảnh kiểm thử ban đầu.
3. [Chỉ tiêu Python chuẩn](../reference/metrics_legacy_python.csv) và [dữ liệu kiểm chứng lưu trữ](../reference/validation_legacy_python.json). Chức năng đối chiếu hồi quy chỉ đọc CSV chỉ tiêu.
4. [Bảng 2 và 5](../paper_data/tables_2_5.csv) cùng [bảng 3 và 4](../paper_data/tables_3_4.csv) chép từ bài báo, được lưu riêng với bộ chuẩn Python.
