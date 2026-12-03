# Bài thực hành A08

Giải thích chi tiết từng bài (ban đầu → yêu cầu → cách làm → kết quả → khác biệt → lỗi đã sửa): **[GIAI_THICH.md](GIAI_THICH.md)**.

Yêu cầu: Python 3.9+ (chỉ dùng thư viện chuẩn, không cần cài gì).

## Cấu trúc

```
data/      Dữ liệu và đề gốc (orders.csv, report.txt, sample_*.json, starter.py, DE_BAI.md)
bai1/      process_orders.py + kết quả: clean.csv, excluded.csv, summary.json
v1/        checkout_v1.py   (Bài 2)
v2/        checkout_v2.py   (Bài 3, thêm `eligible`)
tests/     test_bai1.py, test_v1.py, test_v2.py
results/   Kết quả chạy thực tế (log test, output các file mẫu và bộ biên)
```

## Cách chạy

Chạy từ thư mục gốc của repo.

```bash
# Bài 1: sinh clean.csv, excluded.csv, summary.json vào thư mục bai1/
python3 -I bai1/process_orders.py data/orders.csv bai1

# Bài 2 (v1): đọc file hoặc stdin, in mảng JSON ra stdout
python3 -I v1/checkout_v1.py data/sample_v1.json
cat data/sample_v1.json | python3 -I v1/checkout_v1.py

# Bài 3 (v2): đầu vào có thêm `eligible`
python3 -I v2/checkout_v2.py data/sample_v2.json
cat data/sample_v2.json | python3 -I v2/checkout_v2.py

# Toàn bộ test (67 test)
python3 -I -m unittest discover -s tests -v
```

`-I` chạy Python ở chế độ cô lập (không nạp module từ thư mục hiện tại); bỏ cờ này đi vẫn chạy được.

## Kết quả chạy thực tế

- **Bài 1**: 20 đơn hợp lệ, doanh thu **9,844,400 VND**, 30 dòng bị loại (22 STATUS, 5 DUPLICATE, 1 MISSING_AMOUNT, 1 NEGATIVE_AMOUNT, 1 CURRENCY). Khách có doanh thu cao nhất: **C01 (1,860,000)**. Báo cáo nháp ghi 21,160,156 là sai.
- **Bài 2 / 3**: `results/output_v1_sample.json`, `results/output_v2_sample.json`; bộ biên và dữ liệu xấu: `results/edge_v1_*.json`, `results/edge_v2_*.json`.
- **Test**: 67 test, tất cả pass (`results/test_output.txt`).

## Cách kiểm tra kết quả

- Bài 1: clean + excluded = 50 dòng; tổng theo khách hàng = tổng doanh thu; so sánh với số liệu **tính tay độc lập**; phân rã con số sai 21,160,156 của báo cáo nháp cộng lại đúng; kiểm tra file nộp khớp với kết quả code.
- Bài 2: test các điểm biên (560,000 / 560,001; 954,545 / 954,546; 1,139,999 / 1,140,000; 0 và 1,000,000,000) và validation (boolean, chuỗi, null, thập phân, âm, quá 1 tỷ, thiếu trường).
- Bài 3: test `eligible` quyết định giảm giá còn ship/total vẫn theo `subtotal`; **tương thích ngược**: khi `eligible = subtotal`, v2 cho kết quả trùng v1 trên 52 tổ hợp biên và 20,000 đơn ngẫu nhiên (seed cố định).

## Giả định và giới hạn (tóm tắt, chi tiết ở GIAI_THICH.md)

- REFUNDED bị loại hoàn toàn vì đề chỉ tính COMPLETED; số tiền không phải số nguyên làm script Bài 1 dừng và báo lỗi (dữ liệu hiện tại không có ca này).
- JSON `5.0` / `1e3` là số thập phân → `INVALID_INPUT`. Phần tử không phải object, hoặc `id` không phải chuỗi → `INVALID_INPUT`.
- Không kiểm tra trùng `id` (đề đảm bảo duy nhất). Đầu vào không phải mảng JSON hợp lệ → lỗi ra stderr, mã thoát 2.
- Không có phần nào chưa hoàn thành.

## Cách sử dụng AI

Code, test và tài liệu được viết với sự hỗ trợ của AI (Claude Code). Kết quả Bài 1 được đối chiếu bằng số liệu tính tay độc lập; một lỗi cộng tay trong test đã được phát hiện và sửa (xem GIAI_THICH.md, Bài 1, mục 7.5).
