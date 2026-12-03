"""Bài 3 - Tính thanh toán, phiên bản v2 (thêm `eligible`).

Cách chạy:
    python3 -I v2/checkout_v2.py data/sample_v2.json
    cat data/sample_v2.json | python3 -I v2/checkout_v2.py

Khác v1:
  * Đầu vào thêm `eligible` (bắt buộc, số nguyên 0..subtotal) = tổng giá trị sản phẩm
    được áp dụng ưu đãi.
  * Điều kiện giảm giá (> 560,000), 11%, và trần 105,000 tính trên `eligible`.
  * Miễn phí giao hàng (>= 1,140,000) và tổng thanh toán vẫn dựa trên `subtotal`.
  * Mọi quy tắc khác giữ nguyên. Khi eligible == subtotal, kết quả trùng v1.
"""
import json
import sys

MAX_MONEY = 1_000_000_000
DISCOUNT_THRESHOLD = 560_000
DISCOUNT_PERCENT = 11
DISCOUNT_CAP = 105_000
FREE_SHIPPING_THRESHOLD = 1_140_000


def is_valid_money(value):
    return type(value) is int and 0 <= value <= MAX_MONEY


def automatic_discount(eligible):
    """Giống v1 nhưng áp dụng trên `eligible` thay vì `subtotal`."""
    if eligible > DISCOUNT_THRESHOLD:
        return min(eligible * DISCOUNT_PERCENT // 100, DISCOUNT_CAP)
    return 0


def calculate(order):
    if not isinstance(order, dict):
        return {"id": None, "error": "INVALID_INPUT"}

    order_id = order.get("id")
    if not isinstance(order_id, str):
        return {"id": order_id, "error": "INVALID_INPUT"}

    subtotal = order.get("subtotal")
    shipping = order.get("shipping")
    eligible = order.get("eligible")
    if not is_valid_money(subtotal) or not is_valid_money(shipping):
        return {"id": order_id, "error": "INVALID_INPUT"}
    # eligible: bắt buộc, số nguyên, 0 <= eligible <= subtotal (đã biết subtotal hợp lệ)
    if type(eligible) is not int or not (0 <= eligible <= subtotal):
        return {"id": order_id, "error": "INVALID_INPUT"}

    discount = automatic_discount(eligible)          # <-- dùng eligible
    voucher = 0
    final_shipping = 0 if subtotal >= FREE_SHIPPING_THRESHOLD else shipping  # <-- vẫn dùng subtotal
    total = subtotal - discount - voucher + final_shipping                   # <-- vẫn dùng subtotal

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
