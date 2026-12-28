# Cấu hình, dữ liệu và xử lý lỗi

Xem [hướng dẫn cài đặt](../README.md) và [thiết kế mô hình](thiet-ke.md).
Các ví dụ bên dưới dùng Python trong môi trường đã kích hoạt tại thư mục gốc.

## Giao diện dòng lệnh

| Tùy chọn | Giá trị | Phạm vi |
| --- | --- | --- |
| `--config` | Tệp JSON UTF-8, có thể có BOM | Thay các trường chỉ định |
| `--output` | Đường dẫn tuyệt đối hoặc tương đối | Tạo thư mục nếu thiếu |
| `--no-plots` | Cờ không kèm giá trị | Bỏ qua Matplotlib |
| `--rpm` | Số hữu hạn dương, mặc định 100 | Chỉ dùng cho `case` |
| `--load` | Tỉ số tải hữu hạn không âm, mặc định 0.9 | Chỉ dùng cho `case` |
| `--method` | `PI_ZPE`, `SMC_BL` hoặc `both` mặc định | Chỉ dùng cho `case` |

```bash
python run.py audit --config parameters_default.json
python run.py case --rpm 10 --load 0.5 --method SMC_BL --no-plots
python run.py grid --output results_grid_01
python run.py validate --output results_validate_01
python run.py sensitivity --output results_sensitivity_01
```

## Thông số kỹ thuật

[Thông số mặc định](../parameters_default.json) minh họa tất cả khóa hợp lệ.
Khi bỏ qua `--config`, chương trình lấy mặc định từ lớp
[Parameters](../pmsm/parameters.py). JSON phải là một đối tượng, dùng dấu chấm
thập phân và đúng chữ hoa, chữ thường. Không truyền nhóm `derived` từ kết quả.

| Khóa | Mặc định | Đại lượng |
| --- | --- | --- |
| `R_s` | 0,3 Ω | Điện trở stato |
| `L_d`, `L_q` | 8,5 mH mỗi trục | Điện cảm, nhập theo H |
| `Phi_M`, `n_p` | 0,185 Wb và 3 | Từ thông nam châm và số đôi cực |
| `J_m`, `B_m` | 0,0755 kg·m² và 0,001 N·m·s/rad | Quán tính và ma sát nhớt |
| `T_N`, `I_N`, `U_N` | 12,5 N·m, 14,9 A và 180 V | Mômen, dòng, áp định mức |
| `P_N`, `n_N` | 3 900 W và 3 000 rpm | Công suất và tốc độ định mức |
| `f_s` | 20 000 Hz | Tần số cập nhật điều khiển |
| `I_max`, `U_max` | 21,1 A và 255 V | Giới hạn lệnh dòng q và điện áp dq |
| `dt` | 0,000025 s | Bước tích phân RK4 |
| `load_time`, `stop` | 1 s và 2 s | Thời điểm đóng tải và kết thúc |
| `T_i_sw`, `phi` | 0,02 s và 0,05 rad/s | Hằng số thời gian và lớp biên |
| `load_bound`, `eta` | 11,25 N·m và 50 rad/s² | Cận tải và hệ số bổ sung SMC |
| `antiwindup` | 2 000 s⁻¹ | Hệ số chống bão hòa vòng dòng |
| `noise_rpm`, `noise_hz` | 0 rpm và 500 Hz | Biên độ và tần số nhiễu đo |

Mọi giá trị phải là số hữu hạn. `n_p` phải nguyên dương. Các trường `B_m`,
`load_bound`, `antiwindup`, `noise_rpm` và `noise_hz` có thể bằng 0.
Các trường còn lại phải dương.

- Chu kỳ điều khiển `Ts = 1 / f_s`. Cần `dt ≤ Ts` và các tỉ số `Ts / dt`,
  `stop / dt`, `load_time / Ts` nguyên trong dung sai tuyệt đối `1e-7`.
- Cần `stop ≥ 0.4` và `0 < load_time < stop - 0.2`. Ví dụ với `stop = 2`,
  đóng tải tại 1,8 s sẽ bị từ chối.
- Khi chạy `validate`, ca nhiễu dùng biên độ 0,02 rpm. Khi chạy `sensitivity`,
  chương trình đặt lại cả biên độ này và `phi` lần lượt bằng 0,01, 0,05 và
  0,2 rad/s. Tần số vẫn lấy từ `noise_hz`.

## Đọc kết quả

| Tệp hoặc thư mục | Nội dung |
| --- | --- |
| `run_status.json` | Trạng thái và mã thoát khi hoàn tất |
| `run_metadata.json` | Phiên bản, tham số, cửa sổ đo và SHA-256 mã nguồn |
| `equation_audit.json` | Hệ số mômen, PI và điểm làm việc 1 000 rpm ở tải 0,9 |
| `index.html`, `figures/` | Báo cáo ngoài lệnh `audit` và hình nếu bật vẽ |
| `metrics.csv` | Bảng chính theo lệnh, trừ `audit` |
| `traces/` | Dữ liệu từng ca của `grid`, `all` hoặc `case` |
| `reference_comparison.json` | Kết quả đối chiếu lưới với chuẩn Python |
| `reference_absolute_differences.csv` | Sai khác từng chỉ tiêu nếu có |
| `validation.json`, `validation.csv`, `validation_traces/` | Kiểm chứng số |
| `boundary_sensitivity.csv`, `sensitivity_traces/` | Khảo sát lớp biên |

Với lưới và ca riêng, `method_id` bằng 1 cho PI ZPE và 2 cho SMC lớp biên.
Khi chạy riêng `validate`, bảng chính chứa tên phương pháp và hai sai khác
cực đại. Khi chạy riêng `sensitivity`, bảng chính chứa `phi_rad_s` và chỉ tiêu.

### Mẫu thời gian

Mặc định mỗi NPZ chứa 80 001 hàng, kể cả hai đầu mút. Khóa `data` lưu ma trận,
`columns` lưu thứ tự cột. Các khóa còn lại là `method`, `rpm_ref`,
`load_fraction`, `parameters_json` và `plant_json`. CSV lấy cách 20 mẫu
và luôn giữ mẫu cuối. Dùng NPZ để tính lại cực trị.

```python
from pathlib import Path

import numpy as np

path = Path("results/traces/PI_ZPE_100rpm_load0p9.npz")
with np.load(path, allow_pickle=False) as trace:
    columns = trace["columns"].tolist()
    speed_rpm = trace["data"][:, columns.index("n_rpm")]
    print(speed_rpm.size, speed_rpm.max())
```

| Cột | Ý nghĩa |
| --- | --- |
| `t_s`, `Id_A`, `Iq_A`, `n_rpm` | Thời gian, dòng máy và tốc độ thực |
| `Iq_ref_A`, `Iq_raw_A` | Lệnh dòng sau và trước giới hạn |
| `usd_V`, `usq_V` | Hai thành phần điện áp sau giới hạn |
| `S_rad_s` | Mặt trượt SMC, bằng 0 với PI |
| `current_command_saturated`, `voltage_saturated` | Cờ bão hòa dòng và áp |

### Chỉ tiêu trên toàn bộ mẫu

Các phần trăm sai số tốc độ dùng tốc độ đặt làm mẫu số. Nhiễu đo chỉ tác
động lên phản hồi điều khiển. Cửa sổ trước tải loại thời điểm đóng tải,
cửa sổ sau tải tính từ đúng thời điểm đó đến hết mô phỏng.

| Chỉ tiêu | Cách tính |
| --- | --- |
| `overshoot_pct` | Phần vượt tốc độ đặt lớn nhất trước tải, tối thiểu 0% |
| `undershoot_pct` | Phần hụt tốc độ đặt lớn nhất sau tải, tối thiểu 0% |
| `tail_mae_pct` | Trung bình sai số tuyệt đối tương đối trên 0,2 s cuối |
| `IAE_rpm_s` | Tích phân hình thang của sai số tuyệt đối toàn ca, rpm·s |
| `iq_peak_A` | Trị tuyệt đối lớn nhất của dòng q thực sau tải |
| `iq_tail_pp_A` | Hiệu giữa dòng q lớn nhất và nhỏ nhất trong 0,2 s cuối |
| `current_command_sat_pct` | Tỉ lệ mẫu bão hòa lệnh dòng trong toàn ca |
| `voltage_sat_pct` | Tỉ lệ mẫu bão hòa điện áp trong toàn ca |

Dòng thực có thể vượt giới hạn lệnh. Sai số rất nhỏ ở cuối mô phỏng chỉ
phản ánh cửa sổ hữu hạn của mô hình lý tưởng.

## Trạng thái và xử lý lỗi

```mermaid
stateDiagram-v2
    [*] --> RUNNING
    RUNNING --> COMPLETED : audit, case hoặc sensitivity
    RUNNING --> PASS_NUMERICAL_VALIDATION : validate đạt
    RUNNING --> PASS_REFERENCE : grid hoặc all đạt
    RUNNING --> COMPLETED_REFERENCE_SKIPPED : bỏ qua chuẩn
    RUNNING --> REFERENCE_MISMATCH : sai khác chuẩn
    RUNNING --> FAILED : lỗi được bắt và ghi được trạng thái
```

Sơ đồ bắt đầu sau khi tạo được thư mục và ghi `RUNNING`. Lỗi sớm có thể
không tạo tệp. Mã thoát 2 báo lỗi đối số hoặc nhập thư viện cơ sở.
Mã 1 báo lỗi thực thi hoặc `REFERENCE_MISMATCH`. Các trạng thái hoàn tất
còn lại trả mã 0, kể cả khi bỏ qua chuẩn.

| Hiện tượng | Cách kiểm tra và khắc phục |
| --- | --- |
| Thiếu thư viện | Cài theo `requirements.txt` trong môi trường ảo. |
| Lỗi tham số | So khóa với tệp mặc định và kiểm tra các tỉ số thời gian. |
| `COMPLETED_REFERENCE_SKIPPED` | Xem `reason`, cấu hình và CSV chuẩn. |
| `REFERENCE_MISMATCH` | Kiểm tra số dòng, thứ tự ca và sai khác từng cột theo [ngưỡng kiểm chứng](../KIEM_CHUNG.md). |
| `FAILED` hoặc không ghi được tệp | Xem quyền ghi, dung lượng và đường dẫn. |
| Còn `RUNNING` sau khi tiến trình dừng | Chạy lại trong thư mục mới. |

Chương trình không dọn kết quả cũ khi dùng lại thư mục. Hình hoặc CSV còn
sót lại có thể thuộc lần chạy khác.
