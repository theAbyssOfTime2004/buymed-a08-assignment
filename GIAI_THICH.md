# Giải thích chi tiết bài thực hành A08

Tài liệu này đi qua từng bài theo cùng một khuôn:
**(1) Ban đầu như thế nào → (2) Đề yêu cầu gì → (3) Cách tiếp cận → (4) Các bước làm → (5) Kết quả → (6) Khác gì so với ban đầu → (7) Đã khắc phục lỗi gì.**

Mọi con số trong tài liệu đều lấy từ lần chạy thực tế (xem thư mục `results/`), không phải số ước lượng.

---

## Bức tranh chung

| | Bài 1 | Bài 2 | Bài 3 |
|---|---|---|---|
| Bản chất | Làm sạch dữ liệu + sửa báo cáo | Viết chương trình tính thanh toán (v1) | Đổi yêu cầu, nâng cấp thành v2 |
| Đầu vào | `data/orders.csv`, `data/report.txt` | `data/sample_v1.json`, `data/starter.py` | `data/sample_v2.json` |
| Sản phẩm | `bai1/clean.csv`, `excluded.csv`, `summary.json` | `v1/checkout_v1.py` | `v2/checkout_v2.py` |
| Kiểm thử | `tests/test_bai1.py` | `tests/test_v1.py` | `tests/test_v2.py` |

Không có phần nào cần AI/machine learning: toàn bộ là logic xác định (if/else, số học nguyên, đọc/ghi CSV/JSON). Chỉ dùng thư viện chuẩn của Python 3.

---

# BÀI 1 — Kiểm tra và sửa báo cáo từ `orders.csv`

## 1. Ban đầu như thế nào

- `orders.csv`: 50 dòng dữ liệu (51 dòng kể cả header) với cột `order_id, customer_id, status, amount, currency`.
- `report.txt` (báo cáo nháp) chỉ có 3 khẳng định:
  1. "số dòng = 50"
  2. "doanh thu = 21,160,156 VND (cộng trực tiếp cột amount)"
  3. "khách hàng có doanh thu cao nhất là khách hàng có lợi nhuận cao nhất; nên cấp toàn bộ ngân sách ưu đãi cho khách hàng đó"
- Trong CSV có nhiều "bẫy" cố ý: order_id trùng, trạng thái không phải COMPLETED, ô tiền trống, số âm, số 0, tiền tệ EUR và USD.

## 2. Đề yêu cầu gì

Quy tắc xử lý (đọc theo thứ tự dòng):

1. `order_id` trùng → giữ **dòng đầu tiên**.
2. Chỉ tính `COMPLETED`.
3. Số tiền phải là **số nguyên không âm**; **không bỏ qua giá trị 0**.
4. Chỉ hỗ trợ **VND** và **USD** (1 USD = 24,800 VND).
5. **Không tự điền** dữ liệu thiếu.
6. Mỗi dòng bị loại phải ghi: số dòng trong CSV (header = dòng 1), `order_id`, lý do.
7. Thứ tự ưu tiên lý do: **DUPLICATE → STATUS → MISSING_AMOUNT → NEGATIVE_AMOUNT → CURRENCY**.

Sản phẩm phải nộp: `clean.csv`, `excluded.csv`, `summary.json`, cùng phần giải thích bằng chữ: sai sót của báo cáo, khách hàng doanh thu cao nhất, có xác định được lợi nhuận / phân bổ ngân sách không, cần thêm dữ liệu gì, và cách đối chiếu kết quả.

## 3. Cách tiếp cận

Tôi coi mỗi dòng CSV đi qua một **chuỗi kiểm tra theo đúng thứ tự ưu tiên của đề**; dòng bị loại ở bước đầu tiên nó vi phạm và dừng ngay (`continue`). Cách này làm cho quy tắc "ưu tiên lý do" tự động đúng: một dòng vừa trùng vừa sai trạng thái luôn được ghi là DUPLICATE, không cần xử lý đặc biệt.

Hai quyết định thiết kế quan trọng:

- **Dùng số nguyên cho tiền.** `amount` được đọc từ chuỗi bằng `int(...)`, quy đổi USD bằng phép nhân số nguyên (`28 × 24800 = 694,400`), không dùng float nên không có sai số làm tròn.
- **Không đoán.** Ô tiền trống bị loại (MISSING_AMOUNT) chứ không điền 0. Nếu gặp số tiền không phải số nguyên (ví dụ `12.5`, không xuất hiện trong dữ liệu này), script **dừng và báo lỗi** thay vì tự bịa một lý do ngoài 5 lý do của đề.

## 4. Các bước làm

1. **Đọc kỹ dữ liệu** và liệt kê các "bẫy" bằng mắt: O012 (tiền trống, xuất hiện 2 lần), O001/O002/O030/O006 (trùng), O018 (-100), O024 (200 EUR), O030 (0 đồng, hợp lệ), O006 (28 USD).
2. **Viết `bai1/process_orders.py`** với hàm `process(rows)` (logic thuần, dễ test) và `summarize(clean)`.
3. **Xử lý trùng trước tiên**: dùng một tập `seen_order_ids`. Điểm tinh tế: dòng đầu tiên của một `order_id` *luôn chiếm chỗ* order_id đó, kể cả khi chính nó bị loại. Ví dụ O012: dòng 3 thiếu tiền → MISSING_AMOUNT; dòng 8 cùng order_id → DUPLICATE (không "cứu" dòng 8 để dùng thay dòng 3, vì đề nói giữ dòng đầu).
4. **Kiểm tra tiếp theo thứ tự**: STATUS → MISSING_AMOUNT → NEGATIVE_AMOUNT → CURRENCY. Số 0 đi qua mọi kiểm tra (`amount < 0` mới là âm), nên O030 được giữ.
5. **Quy đổi** USD → VND, tạo `clean`; **gộp** theo khách hàng thành `revenue_by_customer` (chỉ khách có đơn hợp lệ).
6. **Tính tay độc lập** kết quả mong đợi từ CSV (không dùng code) để làm "đáp án đối chiếu" trong test.
7. **Phân rã con số 21,160,156** của báo cáo nháp để chứng minh nó sai ở đâu (xem bảng bên dưới).
8. **Viết 18 test** (quy tắc ưu tiên, dòng số, dữ liệu thật, bất biến) và chạy.

## 5. Kết quả

`summary.json`:

```json
{
  "valid_orders": 20,
  "revenue_vnd": 9844400,
  "revenue_by_customer": {
    "C01": 1860000, "C02": 1690000, "C03": 1300000, "C04": 1670000,
    "C05": 690000,  "C06": 950000,  "C07": 1684400
  }
}
```

- `clean.csv`: **20 đơn hợp lệ**.
- `excluded.csv`: **30 dòng bị loại** = 22 STATUS + 5 DUPLICATE + 1 MISSING_AMOUNT + 1 NEGATIVE_AMOUNT + 1 CURRENCY.
- Kiểm tra cộng: 20 + 30 = 50 dòng dữ liệu ✔.

Các dòng đáng chú ý:

| Order | Dòng | Kết quả | Vì sao |
|---|---|---|---|
| O012 | 3 | MISSING_AMOUNT | Ô tiền trống, không tự điền |
| O012 | 8 | DUPLICATE | Trùng order_id với dòng 3 (dòng đầu đã chiếm chỗ) |
| O018 | 20 | NEGATIVE_AMOUNT | -100 |
| O024 | 16 | CURRENCY | 200 EUR không được hỗ trợ |
| O030 | 36 | **Giữ**, doanh thu 0 | 0 là số nguyên không âm hợp lệ |
| O030 | 48 | DUPLICATE | Bản sao |
| O006 | 46 | **Giữ**, 694,400 | 28 USD × 24,800 |
| O006 | 50 | DUPLICATE | Bản sao |

## 6. Khác gì so với ban đầu

| | Báo cáo nháp | Sau khi sửa |
|---|---|---|
| Số đơn | 50 "dòng" | **20 đơn hợp lệ** (45 order_id duy nhất, trong đó chỉ 20 là COMPLETED hợp lệ) |
| Doanh thu | 21,160,156 | **9,844,400 VND** |
| Cách tính | Cộng thẳng cột `amount` | Lọc + khử trùng + quy đổi tiền tệ |
| Khách số 1 | "Cao nhất = lợi nhuận cao nhất" | **C01 có doanh thu cao nhất (1,860,000)**; chưa suy ra được lợi nhuận |

## 7. Đã khắc phục lỗi gì

### 7.1 Sai sót trong báo cáo (con số 21,160,156 từ đâu ra)

Tôi tách 21,160,156 theo từng loại dòng để thấy nó "phình" lên bởi những gì:

| Thành phần | Số tiền | Ý nghĩa |
|---|---:|---|
| Dòng được giữ (USD chưa đổi: 28 tính là 28) | 9,150,028 | Phần "đúng" nhưng USD bị tính như VND |
| Dòng sai trạng thái (PENDING / CANCELLED / REFUNDED) | 11,700,000 | **Không phải doanh thu** — đây là lỗi lớn nhất |
| Dòng trùng (O001, O002, O006, …) | 310,028 | Tính 2 lần |
| Dòng EUR | 200 | Cộng 200 EUR như 200 VND |
| Dòng số âm | -100 | Làm giảm doanh thu một cách vô nghĩa |
| **Tổng** | **21,160,156** | khớp báo cáo ✔ |

Từ đó các lỗi là:

1. **Cộng cả đơn chưa hoàn tất / đã huỷ / đã hoàn tiền** (11.7 triệu — hơn một nửa con số báo cáo).
2. **Không khử trùng** → đơn trùng bị tính 2 lần.
3. **Trộn tiền tệ**: 200 EUR và 28 USD bị cộng như VND. Đơn USD thực tế là 694,400 VND, bị tính thiếu 694,372.
4. **Cộng cả số âm** (-100).
5. **"Số dòng = 50"** là số dòng dữ liệu thô, không phải số đơn hợp lệ. Số đơn hợp lệ là 20.
6. **Nhảy từ doanh thu sang lợi nhuận** (xem 7.3).

Sai số tổng: 21,160,156 − 9,844,400 = **11,315,756 VND (báo cáo đang thổi phồng ~115%)**.

### 7.2 Khách hàng có doanh thu cao nhất

**C01 với 1,860,000 VND** (3 đơn: O014 510,000 + O042 900,000 + O007 450,000).

Lưu ý: khoảng cách rất sát. Xếp hạng: C01 1,860,000 > C02 1,690,000 > C07 1,684,400 > C04 1,670,000. C01 hơn C02 khoảng 10%, còn C02 → C07 → C04 chỉ cách nhau vài chục nghìn. Với 20 đơn, chỉ cần một đơn thay đổi là thứ hạng đổi.

### 7.3 Có xác định được lợi nhuận và phân bổ ngân sách không?

**Không.**

- **Doanh thu ≠ lợi nhuận.** Lợi nhuận = doanh thu − giá vốn − chi phí khác. Dữ liệu chỉ có doanh thu. Khách mua nhiều hàng biên lợi nhuận thấp, hoặc hay trả hàng, hoặc ăn nhiều khuyến mãi vẫn có thể lỗ.
- **Phân bổ "toàn bộ ngân sách cho một khách"** là kết luận không có căn cứ: (a) không biết lợi nhuận; (b) không biết ưu đãi có *làm tăng mua thêm* hay chỉ tặng tiền cho người vốn đã mua; (c) quá ít dữ liệu (20 đơn, chênh lệch thứ hạng mỏng); (d) dồn hết vào một khách là rủi ro tập trung.

### 7.4 Dữ liệu cần thêm

- **Giá vốn / chi phí sản phẩm** theo đơn hoặc theo SKU (cần chi tiết dòng hàng, không chỉ tổng tiền).
- **Chi phí liên quan đơn**: vận chuyển, phí thanh toán, khuyến mãi đã áp, chi phí chăm sóc khách.
- **Hoàn / trả hàng**: REFUNDED hoàn bao nhiêu (toàn phần hay một phần)?
- **Ngân sách ưu đãi**: bao nhiêu, mục tiêu gì, và dữ liệu về hiệu quả (ưu đãi trước đây có làm tăng doanh thu không).
- **Khoảng thời gian** của dữ liệu và **lịch sử dài hơn** của khách (giá trị vòng đời).
- **Tỷ giá tại ngày đơn** (đề dùng tỷ giá cố định), cách xử lý EUR, và nguyên nhân thiếu tiền ở O012.

### 7.5 Cách đối chiếu kết quả

1. **Bảo toàn số dòng**: clean (20) + excluded (30) = 50 dòng dữ liệu.
2. **Bảo toàn tiền**: tổng `revenue_by_customer` = `revenue_vnd` = 9,844,400.
3. **Tính tay độc lập**: tôi tự liệt kê 20 đơn hợp lệ từ CSV và cộng bằng tay ra cùng 9,844,400 và cùng 7 tổng theo khách; test so sánh code với các số này.
4. **Đối chiếu ngược với báo cáo cũ**: bảng phân rã ở 7.1 cộng lại đúng 21,160,156 — chứng tỏ hiểu đúng nguồn gốc sai lệch.
5. **Bất biến**: `order_id` trong clean là duy nhất; số dòng bị loại không trùng nhau và nằm trong 2..51; mọi doanh thu ≥ 0.
6. **Test file nộp khớp code**: `test_submitted_files_match_code` đọc lại 3 file đã nộp và so với kết quả code sinh ra.
7. **Lưu ý trung thực**: lần chạy test đầu có 1 test fail, do tôi cộng tay nhầm số dòng STATUS (ghi 21 thay vì 22). Đếm lại từng dòng cho kết quả 22 (22+5+1+1+1 = 30 ✔), code đúng, tôi sửa **test**, không sửa code.

---

# BÀI 2 — Chương trình tính thanh toán (v1)

## 1. Ban đầu như thế nào

`data/starter.py` — chương trình mẫu cố ý làm sai:

```python
def solve(x):
    total=x['subtotal']+x['shipping']
    if total>=500000: total=int(total*.9)
    return {'id':x['id'],'total':total}
```

Chạy thử trên `sample_v1.json`: `[{"id":"S1","total":30000},{"id":"S2","total":30001},{"id":"S3","total":530999}]`.
Với S3 (subtotal 559,999 + ship 30,000), đáp án đúng là **589,999** (không có giảm giá), starter trả **530,999**.

Các lỗi của starter:

| # | Lỗi | Hậu quả |
|---|---|---|
| 1 | Ngưỡng 500,000 thay vì **> 560,000** | Giảm sai cho đơn 500k–560k |
| 2 | Giảm **10%** thay vì **11%** | Sai số tiền giảm |
| 3 | Tính giảm trên `subtotal + shipping` | **Giảm cả phí giao hàng** — đề cấm |
| 4 | Không có trần **105,000** | Đơn lớn được giảm quá |
| 5 | Không có **miễn phí giao hàng** (≥ 1,140,000) | Thiếu quy tắc |
| 6 | Kết quả chỉ có `id`, `total` | Thiếu `automatic_discount`, `voucher_discount`, `shipping` |
| 7 | **Không kiểm tra đầu vào** | Chuỗi/null/boolean/thập phân đều lọt vào tính toán |
| 8 | Một đơn sai làm **sập cả mảng** (`TypeError` — tôi đã chạy thử) | Vi phạm "không dừng cả mảng" |
| 9 | Dùng `total*.9` (float) | Rủi ro sai số dấu phẩy động |

## 2. Đề yêu cầu gì

Đơn vị VND. Với mỗi phần tử `{id, subtotal, shipping}`:

- `subtotal > 560,000` → giảm tự động **11% của subtotal, làm tròn xuống, tối đa 105,000**. Không giảm trên phí giao hàng.
- `subtotal >= 1,140,000` → **miễn phí giao hàng** (dựa trên subtotal *trước giảm*).
- Không có voucher: `voucher_discount = 0`.
- `subtotal`, `shipping` phải là **số nguyên 0 … 1,000,000,000**. Không nhận boolean, chuỗi, null, số thập phân → `error=INVALID_INPUT`. Trường dư thì bỏ qua.
- `total = subtotal − automatic_discount − voucher_discount + shipping(sau miễn giảm)`.
- Giao diện: đọc mảng JSON từ file hoặc stdin, trả mảng JSON. Kết quả: `id, automatic_discount, voucher_discount, shipping, total`; nếu lỗi chỉ `id` và `error`. Xử lý **mọi** phần tử, không dừng khi một đơn sai.
- Nộp: v1 + hướng dẫn chạy + test tự động + kết quả chạy thực tế.

## 3. Cách tiếp cận

Tách thành các hàm nhỏ, mỗi hàm một nhiệm vụ để test từng cái:

- `is_valid_money(v)` — kiểm tra đầu vào.
- `automatic_discount(amount)` — tính giảm.
- `calculate(order)` — ghép lại cho một đơn; **không bao giờ ném lỗi vì dữ liệu sai**.
- `calculate_all(orders)` — áp `calculate` cho từng phần tử, nên một đơn lỗi không ảnh hưởng đơn khác.
- `main()` — đọc file/stdin, in JSON.

Ba quyết định kỹ thuật chính:

1. **Số học nguyên**: `amount * 11 // 100`. `//` trên số nguyên không âm chính là "làm tròn xuống", và không có sai số float (so với `amount * 0.11`).
2. **`type(v) is int`** thay vì `isinstance(v, int)`. Trong Python, `True` là một `int` (`isinstance(True, int)` là `True`!), nên `isinstance` sẽ lọt boolean. `type(v) is int` loại được boolean; đồng thời loại `5.0` (float), chuỗi, `None`, list, dict, `NaN`, `Infinity`.
3. **Thứ tự phép toán đúng theo đề**: giảm giá tính trên subtotal (không đụng vào ship), miễn ship quyết định bởi subtotal gốc, rồi mới cộng lại vào tổng.

## 4. Các bước làm

1. Đọc starter, liệt kê 9 lỗi ở bảng trên.
2. Viết `v1/checkout_v1.py` với các hằng số có tên (`DISCOUNT_THRESHOLD = 560_000`, …) để không có "số ma thuật".
3. Xác định các **điểm biên** cần test đặc biệt, vì lỗi hay nằm ở đây:
   - `560,000` (không giảm vì điều kiện là `>`) và `560,001` (giảm 61,600 vì 61,600.11 làm tròn xuống);
   - `954,545` (giảm 104,999) và `954,546` (chạm trần 105,000) — điểm mà 11% bắt đầu vượt trần;
   - `1,139,999` (còn ship) và `1,140,000` (miễn ship, vì điều kiện là `>=`);
   - `0` và `1,000,000,000` (hai biên của khoảng hợp lệ), `1,000,000,001` (ngay ngoài biên).
4. Viết `tests/test_v1.py` (27 test): giảm giá, miễn ship, validation, xử lý mảng, chạy CLI qua `subprocess`.
5. Chạy trên `sample_v1.json` và một file "biên + dữ liệu xấu" tự tạo (`results/edge_v1_input.json`).
6. Chạy CLI bằng `python3 -I` (chế độ cô lập) để chắc chắn không vô tình nạp module lạ từ thư mục hiện tại.

## 5. Kết quả

Trên `sample_v1.json`:

| id | subtotal | shipping | automatic_discount | shipping (kết quả) | total |
|---|---:|---:|---:|---:|---:|
| S1 | 0 | 30,000 | 0 | 30,000 | 30,000 |
| S2 | 1 | 30,000 | 0 | 30,000 | 30,001 |
| S3 | 559,999 | 30,000 | 0 | 30,000 | 589,999 |

Trên bộ biên tự tạo (`results/edge_v1_output.json`):

| id | Đầu vào | Kết quả |
|---|---|---|
| e1 | subtotal 560,000 | giảm 0, total 590,000 |
| e2 | subtotal 560,001 | giảm 61,600, total 528,401 |
| e3 | subtotal 1,000,000 | giảm **105,000 (chạm trần; 11% = 110,000)**, ship 30,000, total 925,000 |
| e4 | subtotal 1,140,000 | giảm 105,000, **ship 0**, total 1,035,000 |
| e5…e9 | `true`, `"100"`, `100.5`, `null`, `1000000001` | `INVALID_INPUT` |
| e10 | có trường dư `note` | tính bình thường, bỏ qua `note` |

Kết quả test: toàn bộ **67 test (Bài 1 + v1 + v2) pass** — log đầy đủ ở `results/test_output.txt`.

## 6. Khác gì so với ban đầu

| | `starter.py` | `checkout_v1.py` |
|---|---|---|
| Ngưỡng giảm | ≥ 500,000 | **> 560,000** |
| Mức giảm | 10% trên subtotal+ship | **11% trên subtotal**, làm tròn xuống, **trần 105,000** |
| Phí giao hàng | Bị giảm giá | **Không bị giảm**; **miễn khi subtotal ≥ 1,140,000** |
| Trường kết quả | `id`, `total` | `id`, `automatic_discount`, `voucher_discount`, `shipping`, `total` |
| Đầu vào sai | Crash cả chương trình | `{id, error: INVALID_INPUT}` cho riêng đơn đó |
| Số học | float | số nguyên |
| Kiểm thử | Không | 27 test cho v1 |

## 7. Đã khắc phục lỗi gì

Đối chiếu từng lỗi ở mục 1:

- Lỗi 1–2, 4: ngưỡng, tỷ lệ, trần → đã đúng, có test biên (560,000 / 560,001 / 954,545 / 954,546 / 1,000,000).
- Lỗi 3: không còn giảm giá trên phí giao hàng → `test_discount_not_applied_on_shipping`.
- Lỗi 5: có miễn phí giao hàng với biên `>=` → `test_exactly_at_threshold`, `test_free_shipping_based_on_pre_discount_subtotal`.
- Lỗi 6: đủ 5 trường kết quả; lỗi chỉ có `id` + `error` → `test_error_result_has_only_id_and_error`.
- Lỗi 7: validation nghiêm ngặt (boolean, chuỗi, null, thập phân, âm, quá 1 tỷ, thiếu trường) → `test_bad_subtotal_values`, `test_bad_shipping_values`, `test_missing_fields`.
- Lỗi 8: một đơn sai không dừng cả mảng; phần tử không phải object cũng không làm crash → `test_bad_order_does_not_stop_array`, `test_non_dict_element_does_not_crash`.
- Lỗi 9: số nguyên thay float.

---

# BÀI 3 — Thêm trường `eligible` (v2)

## 1. Ban đầu như thế nào

v1 (Bài 2) tính **mọi thứ dựa trên `subtotal`**: điều kiện giảm, số tiền giảm, trần, miễn ship, tổng. Giả định ngầm là *toàn bộ* giá trị đơn hàng đều được hưởng ưu đãi. Thực tế có những sản phẩm không được áp dụng ưu đãi, và v1 không phân biệt được.

## 2. Đề yêu cầu gì

- Thêm trường **`eligible`**: tổng giá trị sản phẩm *được áp dụng ưu đãi*. Bắt buộc, số nguyên, **0 ≤ eligible ≤ subtotal**.
- **Điều kiện giảm và khoản giảm** (kể cả trần kết hợp nếu có) dùng **`eligible`** thay cho subtotal.
- **Miễn phí giao hàng và tổng thanh toán vẫn dùng `subtotal`** đầy đủ.
- Giữ nguyên các quy tắc khác; giao diện JSON như cũ, chỉ thêm `eligible` ở đầu vào (`sample_v2.json`).
- Nộp v2, giải thích phần thay đổi, thêm test, và **kiểm tra không làm hỏng hành vi cũ khi `eligible = subtotal`**.

## 3. Cách tiếp cận

Đây là bài **thay đổi có chủ đích, tối thiểu**. Thay vì viết lại, tôi tự hỏi: "mỗi chỗ trong v1 đang dùng `subtotal`, chỗ nào phải đổi thành `eligible`, chỗ nào giữ?" Phân loại:

| Chỗ dùng trong v1 | v2 |
|---|---|
| Điều kiện giảm `> 560,000` | → **eligible** |
| 11%, làm tròn xuống | → **eligible** |
| Trần 105,000 | → so với giảm tính từ **eligible** |
| Miễn phí giao hàng `>= 1,140,000` | giữ **subtotal** |
| `total = subtotal − giảm + ship` | giữ **subtotal** |
| Validation `subtotal`, `shipping` | giữ nguyên |

Về "trần kết hợp nếu có": ở bài này **không có voucher** (`voucher_discount` luôn bằng 0), nên chỉ có một khoản giảm tự động và một trần 105,000, nay tính trên eligible. Không có trần kết hợp nào khác để xử lý.

## 4. Các bước làm

1. Sao chép `checkout_v1.py` thành `checkout_v2.py` (mỗi phiên bản **độc lập, tự chạy được** để nộp riêng).
2. Đổi đối số của `automatic_discount` từ `subtotal` sang `eligible` (một dòng: `discount = automatic_discount(eligible)`).
3. Thêm kiểm tra `eligible`: `type(eligible) is int` và `0 <= eligible <= subtotal`. Kiểm tra **sau** khi `subtotal` đã hợp lệ (vì phụ thuộc vào nó).
4. Giữ nguyên dòng tính ship và total, vẫn dùng `subtotal`. Tôi cố ý để comment `# <-- vẫn dùng subtotal` ở hai dòng này để người đọc thấy đó là chủ ý.
5. Viết `tests/test_v2.py` (22 test) gồm 4 nhóm:
   - **eligible quyết định giảm giá** (biên 560,000/560,001, trần 954,545/954,546, eligible = 0);
   - **ship và total vẫn dùng subtotal**;
   - **validation của eligible**;
   - **tương thích ngược**.
6. Chạy `sample_v2.json` và bộ biên riêng `results/edge_v2_input.json`.

## 5. Kết quả

Phần thay đổi trong code (chỉ khác v1 ở 2 chỗ):

```diff
-    discount = automatic_discount(subtotal)
+    discount = automatic_discount(eligible)       # dùng eligible
 ...
+    if type(eligible) is not int or not (0 <= eligible <= subtotal):
+        return {"id": order_id, "error": "INVALID_INPUT"}
```

Kết quả `sample_v2.json` giống hệt `sample_v1.json` (vì ở các mẫu đó `eligible = subtotal`): S1 → 30,000; S2 → 30,001; S3 → 589,999.

Bộ biên của v2 (`results/edge_v2_output.json`) — đây là những ca **v1 sẽ cho kết quả khác**:

| id | subtotal | eligible | Giảm | Ship | Total | Giải thích |
|---|---:|---:|---:|---:|---:|---|
| f1 | 1,000,000 | 1,000,000 | 105,000 | 30,000 | 925,000 | eligible = subtotal → như v1 |
| f2 | 1,000,000 | 700,000 | **77,000** | 30,000 | 953,000 | 11% × 700,000, không phải 105,000 (v1 sẽ ra 105,000) |
| f3 | 2,000,000 | 100,000 | **0** | **0** | 2,000,000 | eligible quá thấp để giảm, nhưng subtotal ≥ 1,140,000 nên vẫn **miễn ship** |
| f4 | 800,000 | 560,000 | 0 | 30,000 | 830,000 | eligible đúng bằng ngưỡng → không giảm (v1 sẽ giảm 88,000) |
| f5 | 800,000 | 560,001 | 61,600 | 30,000 | 768,400 | eligible vừa qua ngưỡng |
| f6 | 100,000 | 100,001 | — | — | — | `INVALID_INPUT`: eligible > subtotal |
| f7 | 100,000 | (thiếu) | — | — | — | `INVALID_INPUT`: eligible bắt buộc |
| f8 | 100,000 | `true` | — | — | — | `INVALID_INPUT`: boolean |

## 6. Khác gì so với ban đầu (v1)

| | v1 | v2 |
|---|---|---|
| Đầu vào | `id, subtotal, shipping` | thêm **`eligible`** (bắt buộc) |
| Điều kiện + mức giảm + trần | theo `subtotal` | theo **`eligible`** |
| Miễn phí giao hàng | theo `subtotal` | theo `subtotal` (**không đổi**) |
| Tổng thanh toán | dựa `subtotal` | dựa `subtotal` (**không đổi**) |
| Đầu ra | 5 trường | 5 trường (**không đổi**) |
| Khi `eligible = subtotal` | — | **kết quả y hệt v1** |

## 7. Đã khắc phục lỗi gì

Bài 3 không sửa lỗi như Bài 1–2; nó giải quyết **một hạn chế về mô hình**: v1 coi toàn bộ đơn hàng đều được ưu đãi, nên khi có sản phẩm không đủ điều kiện, v1 giảm giá **quá tay** (ví dụ f2: v1 giảm 105,000 trong khi chỉ 700,000 đủ điều kiện nên chỉ được giảm 77,000; f4: v1 giảm 88,000 trong khi eligible không vượt ngưỡng nên đáng ra là 0).

Rủi ro khi sửa một chương trình đang chạy là **làm hỏng hành vi cũ**. Tôi chặn rủi ro đó bằng 3 lớp kiểm tra "tương thích ngược" (`BackwardCompatibility` trong `tests/test_v2.py`):

1. **Lưới biên**: 13 giá trị subtotal (0, 1, 559,999, 560,000, 560,001, 954,545, 954,546, 1,000,000, 1,139,999, 1,140,000, 1,140,001, 5,000,000, 1,000,000,000) × 4 giá trị shipping (0, 1, 30,000, 1,000,000,000) = 52 tổ hợp, với `eligible = subtotal`; kết quả của v2 phải **bằng đúng** v1.
2. **20,000 đơn ngẫu nhiên** (seed cố định `20240601` nên tái lập được), cùng điều kiện, so sánh từng đơn.
3. **Ca lỗi**: shipping sai (`true`, `"1"`, `null`, `1.5`, `-1`, quá 1 tỷ) cho kết quả lỗi giống nhau ở hai phiên bản.

Cả ba đều pass → với `eligible = subtotal`, v2 không làm hỏng hành vi của v1.

---

# Giả định và giới hạn

Những chỗ đề không nói rõ, tôi tự quyết định và ghi lại để bạn có thể giải thích hoặc đổi:

**Bài 1**
- `REFUNDED` bị loại hoàn toàn (do đề: "chỉ tính COMPLETED"). Nếu muốn trừ phần hoàn tiền thì cần dữ liệu số tiền hoàn.
- Một `order_id` bị loại không làm dòng sau cùng `order_id` "thế chỗ" — dòng sau luôn là DUPLICATE.
- Số tiền không phải số nguyên (ví dụ `12.5`) làm script **dừng với thông báo lỗi**, vì đề không có mã lý do cho trường hợp đó. Dữ liệu hiện tại không có ca này.
- Tỷ giá cố định 24,800; không xử lý `customer_id` rỗng (dữ liệu không có).

**Bài 2 và 3**
- JSON `5.0` hay `1e3` được Python đọc thành float nên bị coi là "số thập phân" → `INVALID_INPUT`.
- Phần tử mảng không phải object, hoặc `id` không phải chuỗi → `INVALID_INPUT`. Nếu không có `id` thì in `"id": null`.
- Đề nói `id` duy nhất; chương trình **không** kiểm tra trùng `id`, mỗi phần tử được xử lý độc lập.
- Đầu vào không phải JSON hợp lệ hoặc không phải mảng → in lỗi ra stderr, thoát mã 2 (không phải kiểu lỗi theo từng phần tử).
- v2: nếu `subtotal` hoặc `shipping` sai thì báo lỗi, bất kể `eligible`.
- Chỉ dùng thư viện chuẩn, đã chạy trên Python 3.9.6.

# Cách tôi dùng AI

Phần code, test và tài liệu này được viết với sự hỗ trợ của AI (Claude Code). Các con số của Bài 1 được tính tay độc lập để làm đáp án đối chiếu thay vì chỉ tin vào code; một lỗi cộng tay của chính phần AI hỗ trợ đã được test phát hiện và sửa (mục 7.5 của Bài 1).
