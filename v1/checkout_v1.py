"""Bài 2 - Tính thanh toán, phiên bản v1 (không có `eligible`).

Cách chạy:
    python3 -I v1/checkout_v1.py data/sample_v1.json        # đọc từ file
    cat data/sample_v1.json | python3 -I v1/checkout_v1.py  # đọc từ stdin

Đầu vào : mảng JSON, mỗi phần tử {id, subtotal, shipping} (trường dư bị bỏ qua).
Đầu ra  : mảng JSON cùng thứ tự; mỗi phần tử
            {id, automatic_discount, voucher_discount, shipping, total}
          hoặc, nếu đầu vào sai, chỉ {id, error: "INVALID_INPUT"}.
"""
import json
import sys

MAX_MONEY = 1_000_000_000          # subtotal/shipping hợp lệ: 0..1.000.000.000
DISCOUNT_THRESHOLD = 560_000       # giảm khi subtotal > ngưỡng này (nghiêm ngặt)
DISCOUNT_PERCENT = 11              # 11%
DISCOUNT_CAP = 105_000             # trần giảm
FREE_SHIPPING_THRESHOLD = 1_140_000  # miễn phí ship khi subtotal >= ngưỡng này


def is_valid_money(value):
    """Số nguyên Python từ 0..MAX_MONEY. `type(...) is int` loại bool (True là
    subclass của int), float (kể cả 5.0), chuỗi, None, list, dict."""
    return type(value) is int and 0 <= value <= MAX_MONEY


def automatic_discount(amount):
    """11% của `amount`, làm tròn xuống, tối đa 105,000; chỉ khi amount > 560,000.
    Dùng số nguyên (amount * 11 // 100) để tránh sai số dấu phẩy động."""
    if amount > DISCOUNT_THRESHOLD:
        return min(amount * DISCOUNT_PERCENT // 100, DISCOUNT_CAP)
    return 0


def calculate(order):
    """Tính một đơn. Không bao giờ raise vì dữ liệu sai."""
    if not isinstance(order, dict):
        return {"id": None, "error": "INVALID_INPUT"}

    order_id = order.get("id")
    if not isinstance(order_id, str):
        return {"id": order_id, "error": "INVALID_INPUT"}

    subtotal = order.get("subtotal")
    shipping = order.get("shipping")
    if not is_valid_money(subtotal) or not is_valid_money(shipping):
        return {"id": order_id, "error": "INVALID_INPUT"}

    discount = automatic_discount(subtotal)
    voucher = 0  # đề: không áp dụng voucher
    final_shipping = 0 if subtotal >= FREE_SHIPPING_THRESHOLD else shipping
    total = subtotal - discount - voucher + final_shipping

    return {
        "id": order_id,
        "automatic_discount": discount,
        "voucher_discount": voucher,
        "shipping": final_shipping,
        "total": total,
    }


def calculate_all(orders):
    return [calculate(order) for order in orders]


def main(argv):
    try:
        if len(argv) > 1:
            with open(argv[1], encoding="utf-8") as f:
                data = json.load(f)
        else:
            data = json.load(sys.stdin)
    except (OSError, ValueError) as exc:
        sys.stderr.write("Không đọc được đầu vào: %s\n" % exc)
        return 2
    if not isinstance(data, list):
        sys.stderr.write("Đầu vào phải là một mảng JSON.\n")
        return 2
    print(json.dumps(calculate_all(data), indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
