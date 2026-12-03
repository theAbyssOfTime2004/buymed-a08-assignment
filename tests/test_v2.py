import json
import os
import random
import subprocess
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "v1"))
sys.path.insert(0, os.path.join(ROOT, "v2"))
import checkout_v1 as v1  # noqa: E402
import checkout_v2 as v2  # noqa: E402


def run(subtotal, shipping, eligible, order_id="T"):
    return v2.calculate({"id": order_id, "subtotal": subtotal, "shipping": shipping, "eligible": eligible})


class EligibleDrivesDiscount(unittest.TestCase):
    def test_eligible_below_threshold_no_discount_even_if_subtotal_high(self):
        r = run(800_000, 30_000, 560_000)       # eligible == ngưỡng -> không giảm
        self.assertEqual(r["automatic_discount"], 0)
        self.assertEqual(r["total"], 830_000)

    def test_eligible_just_above_threshold(self):
        r = run(800_000, 30_000, 560_001)
        self.assertEqual(r["automatic_discount"], 61_600)
        self.assertEqual(r["total"], 800_000 - 61_600 + 30_000)

    def test_discount_uses_eligible_not_subtotal(self):
        r = run(1_000_000, 30_000, 700_000)     # 11% * 700000 = 77000 (không phải 105000)
        self.assertEqual(r["automatic_discount"], 77_000)
        self.assertEqual(r["total"], 1_000_000 - 77_000 + 30_000)

    def test_cap_applies_to_eligible_discount(self):
        self.assertEqual(run(1_000_000, 0, 954_545)["automatic_discount"], 104_999)
        self.assertEqual(run(1_000_000, 0, 954_546)["automatic_discount"], 105_000)
        self.assertEqual(run(1_000_000, 0, 1_000_000)["automatic_discount"], 105_000)

    def test_eligible_zero(self):
        r = run(700_000, 30_000, 0)
        self.assertEqual(r["automatic_discount"], 0)
        self.assertEqual(r["total"], 730_000)


class ShippingAndTotalStillUseSubtotal(unittest.TestCase):
    def test_free_shipping_even_if_eligible_small(self):
        r = run(2_000_000, 50_000, 100_000)
        self.assertEqual(r["automatic_discount"], 0)
        self.assertEqual(r["shipping"], 0)
        self.assertEqual(r["total"], 2_000_000)

    def test_free_shipping_boundary_uses_subtotal(self):
        self.assertEqual(run(1_139_999, 30_000, 1_139_999)["shipping"], 30_000)
        self.assertEqual(run(1_140_000, 30_000, 0)["shipping"], 0)

    def test_big_eligible_but_subtotal_equals_it(self):
        r = run(1_140_000, 30_000, 1_140_000)
        self.assertEqual(r["automatic_discount"], 105_000)
        self.assertEqual(r["shipping"], 0)
        self.assertEqual(r["total"], 1_035_000)

    def test_voucher_zero(self):
        self.assertEqual(run(900_000, 0, 500_000)["voucher_discount"], 0)


class EligibleValidation(unittest.TestCase):
    def invalid(self, **kw):
        order = {"id": "B", "subtotal": 100_000, "shipping": 0}
        order.update(kw)
        out = v2.calculate(order)
        self.assertEqual(out, {"id": "B", "error": "INVALID_INPUT"}, kw)

    def test_missing_eligible(self):
        self.invalid_missing = v2.calculate({"id": "B", "subtotal": 1, "shipping": 1})
        self.assertEqual(self.invalid_missing, {"id": "B", "error": "INVALID_INPUT"})

    def test_bad_eligible_values(self):
        for bad in (True, False, "5", None, 1.5, 5.0, -1, 100_001, [], {}):
            with self.subTest(eligible=bad):
                self.invalid(eligible=bad)

    def test_eligible_equal_to_subtotal_ok(self):
        self.assertNotIn("error", run(100_000, 0, 100_000))

    def test_eligible_greater_than_subtotal_invalid(self):
        self.invalid(eligible=100_001)

    def test_invalid_subtotal_still_invalid(self):
        self.assertEqual(run("x", 0, 0), {"id": "T", "error": "INVALID_INPUT"})
        self.assertEqual(run(10, True, 0), {"id": "T", "error": "INVALID_INPUT"})

    def test_bad_order_does_not_stop_array(self):
        out = v2.calculate_all([
            {"id": "a", "subtotal": 10, "shipping": 1, "eligible": 10},
            {"id": "b", "subtotal": 10, "shipping": 1, "eligible": 11},
            {"id": "c", "subtotal": 10, "shipping": 1, "eligible": 0},
            None,
        ])
        self.assertEqual([o.get("id") for o in out], ["a", "b", "c", None])
        self.assertEqual(out[1], {"id": "b", "error": "INVALID_INPUT"})
        self.assertEqual(out[2]["total"], 11)

    def test_extra_fields_ignored(self):
        r = v2.calculate({"id": "E", "subtotal": 10, "shipping": 1, "eligible": 5, "x": [1]})
        self.assertEqual(r["total"], 11)


class BackwardCompatibility(unittest.TestCase):
    """Khi eligible == subtotal, v2 phải cho đúng kết quả của v1."""

    def test_boundaries_grid(self):
        subtotals = [0, 1, 559_999, 560_000, 560_001, 954_545, 954_546, 1_000_000,
                     1_139_999, 1_140_000, 1_140_001, 5_000_000, 1_000_000_000]
        shippings = [0, 1, 30_000, 1_000_000_000]
        for s in subtotals:
            for sh in shippings:
                with self.subTest(subtotal=s, shipping=sh):
                    old = v1.calculate({"id": "x", "subtotal": s, "shipping": sh})
                    new = v2.calculate({"id": "x", "subtotal": s, "shipping": sh, "eligible": s})
                    self.assertEqual(new, old)

    def test_random_orders(self):
        rng = random.Random(20240601)   # seed cố định -> tái lập được
        for _ in range(20_000):
            s = rng.choice([rng.randint(0, 2_000_000), rng.randint(0, 1_000_000_000)])
            sh = rng.randint(0, 200_000)
            old = v1.calculate({"id": "r", "subtotal": s, "shipping": sh})
            new = v2.calculate({"id": "r", "subtotal": s, "shipping": sh, "eligible": s})
            self.assertEqual(new, old, (s, sh))

    def test_invalid_cases_agree_when_eligible_equals_subtotal(self):
        # Với subtotal/shipping hợp lệ hoặc không, cả hai phiên bản đều báo lỗi cùng lúc
        # (khi subtotal không hợp lệ thì không có eligible == subtotal hợp lệ để so sánh,
        #  nên chỉ kiểm tra shipping sai).
        for bad in (True, "1", None, 1.5, -1, 1_000_000_001):
            old = v1.calculate({"id": "x", "subtotal": 100, "shipping": bad})
            new = v2.calculate({"id": "x", "subtotal": 100, "shipping": bad, "eligible": 100})
            self.assertEqual(new, old)


class CommandLine(unittest.TestCase):
    def cli(self, *args, stdin=None):
        return subprocess.run([sys.executable, "-I", os.path.join(ROOT, "v2", "checkout_v2.py"), *args],
                              input=stdin, capture_output=True, text=True)

    def test_sample_file(self):
        p = self.cli(os.path.join(ROOT, "data", "sample_v2.json"))
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(json.loads(p.stdout), [
            {"id": "S1", "automatic_discount": 0, "voucher_discount": 0, "shipping": 30000, "total": 30000},
            {"id": "S2", "automatic_discount": 0, "voucher_discount": 0, "shipping": 30000, "total": 30001},
            {"id": "S3", "automatic_discount": 0, "voucher_discount": 0, "shipping": 30000, "total": 589999},
        ])

    def test_stdin_mixed(self):
        payload = json.dumps([
            {"id": "A", "subtotal": 2_000_000, "shipping": 40_000, "eligible": 600_000},
            {"id": "B", "subtotal": 100, "shipping": 0},
        ])
        p = self.cli(stdin=payload)
        out = json.loads(p.stdout)
        self.assertEqual(out[0], {"id": "A", "automatic_discount": 66_000, "voucher_discount": 0,
                                  "shipping": 0, "total": 2_000_000 - 66_000})
        self.assertEqual(out[1], {"id": "B", "error": "INVALID_INPUT"})

    def test_bad_input_exit_code(self):
        self.assertEqual(self.cli(stdin="{").returncode, 2)
        self.assertEqual(self.cli(stdin="{}").returncode, 2)


if __name__ == "__main__":
    unittest.main()
