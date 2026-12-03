"""Bài 1 - Làm sạch orders.csv và sinh clean.csv, excluded.csv, summary.json.

Cách chạy:
    python3 -I bai1/process_orders.py data/orders.csv bai1

Quy tắc (theo đề):
  * Đọc theo thứ tự dòng; order_id trùng -> giữ dòng đầu tiên.
  * Chỉ tính status == COMPLETED.
  * amount phải là số nguyên không âm; 0 là hợp lệ.
  * Chỉ hỗ trợ VND và USD (1 USD = 24,800 VND).
  * Không tự điền dữ liệu thiếu.
  * Mỗi dòng bị loại ghi: số dòng trong CSV (header = dòng 1), order_id, lý do.
  * Thứ tự ưu tiên lý do: DUPLICATE > STATUS > MISSING_AMOUNT > NEGATIVE_AMOUNT > CURRENCY.
"""
import csv
import json
import os
import re
import sys

USD_TO_VND = 24800
RATE_TO_VND = {"VND": 1, "USD": USD_TO_VND}
INTEGER_RE = re.compile(r"^-?\d+$")


def process(rows):
    """Nhận list[dict] (các dòng dữ liệu, không gồm header).

    Trả về (clean, excluded):
      clean    : list[dict(order_id, customer_id, revenue_vnd)]
      excluded : list[dict(row, order_id, reason)]
    Số dòng `row` tính theo file CSV, header là dòng 1 nên dòng dữ liệu đầu là 2.
    """
    seen_order_ids = set()
    clean = []
    excluded = []

    for row_number, record in enumerate(rows, start=2):
        order_id = (record.get("order_id") or "").strip()
        customer_id = (record.get("customer_id") or "").strip()
        status = (record.get("status") or "").strip()
        amount_text = (record.get("amount") or "").strip()
        currency = (record.get("currency") or "").strip()

        def exclude(reason):
            excluded.append({"row": row_number, "order_id": order_id, "reason": reason})

        # 1) DUPLICATE: kiểm tra trước mọi thứ khác. Dòng đầu tiên của một order_id
        #    luôn "chiếm" order_id đó, kể cả khi chính dòng đầu bị loại vì lý do khác
        #    (ví dụ O012: dòng đầu thiếu số tiền, dòng sau vẫn là DUPLICATE, không tự
        #    "cứu" dòng sau).
        if order_id in seen_order_ids:
            exclude("DUPLICATE")
            continue
        seen_order_ids.add(order_id)

        # 2) STATUS
        if status != "COMPLETED":
            exclude("STATUS")
            continue

        # 3) MISSING_AMOUNT: ô trống -> không tự điền.
        if amount_text == "":
            exclude("MISSING_AMOUNT")
            continue
        if not INTEGER_RE.match(amount_text):
            # Đề chỉ định nghĩa 5 lý do loại. Dữ liệu thật không có trường hợp này;
            # nếu xuất hiện thì dừng và báo rõ thay vì đoán lý do.
            raise ValueError(
                "Dòng %d: amount %r không phải số nguyên - cần quyết định quy tắc mới"
                % (row_number, amount_text)
            )
        amount = int(amount_text)

        # 4) NEGATIVE_AMOUNT (0 là hợp lệ, không bị loại)
        if amount < 0:
            exclude("NEGATIVE_AMOUNT")
            continue

        # 5) CURRENCY
        if currency not in RATE_TO_VND:
            exclude("CURRENCY")
            continue

        clean.append(
            {
                "order_id": order_id,
                "customer_id": customer_id,
                "revenue_vnd": amount * RATE_TO_VND[currency],
            }
        )

    return clean, excluded


def summarize(clean):
    by_customer = {}
    for order in clean:
        cid = order["customer_id"]
        by_customer[cid] = by_customer.get(cid, 0) + order["revenue_vnd"]
    return {
        "valid_orders": len(clean),
        "revenue_vnd": sum(o["revenue_vnd"] for o in clean),
        "revenue_by_customer": dict(sorted(by_customer.items())),
    }


def write_outputs(clean, excluded, summary, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "clean.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["order_id", "customer_id", "revenue_vnd"], lineterminator="\n")
        w.writeheader()
        w.writerows(clean)
    with open(os.path.join(out_dir, "excluded.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["row", "order_id", "reason"], lineterminator="\n")
        w.writeheader()
        w.writerows(excluded)
    with open(os.path.join(out_dir, "summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)
        f.write("\n")


def main(argv):
    if len(argv) != 3:
        sys.stderr.write("Usage: process_orders.py <orders.csv> <output_dir>\n")
        return 2
    with open(argv[1], newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    clean, excluded = process(rows)
    summary = summarize(clean)
    write_outputs(clean, excluded, summary, argv[2])
    print("valid_orders=%d excluded=%d revenue_vnd=%d" % (summary["valid_orders"], len(excluded), summary["revenue_vnd"]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
