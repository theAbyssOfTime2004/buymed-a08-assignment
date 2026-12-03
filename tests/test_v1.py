import json
import os
import subprocess
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "v1"))
import checkout_v1 as v1  # noqa: E402


def run(subtotal, shipping, order_id="T"):
    return v1.calculate({"id": order_id, "subtotal": subtotal, "shipping": shipping})


def ok(subtotal, shipping, discount, ship, total):
    return {"id": "T", "automatic_discount": discount, "voucher_discount": 0,
            "shipping": ship, "total": total}


class Discount(unittest.TestCase):
    def test_zero_subtotal(self):
        self.assertEqual(run(0, 30000), ok(0, 30000, 0, 30000, 30000))

    def test_small(self):
        self.assertEqual(run(1, 30000), ok(1, 30000, 0, 30000, 30001))

    def test_just_below_threshold(self):
        self.assertEqual(run(559_999, 30000), ok(0, 0, 0, 30000, 589_999))

    def test_exactly_threshold_has_no_discount(self):   # điều kiện là '>' nghiêm ngặt
        self.assertEqual(run(560_000, 30000), ok(0, 0, 0, 30000, 590_000))

    def test_just_above_threshold(self):                # 560001 * 11% = 61600.11 -> 61600
        self.assertEqual(run(560_001, 30000), ok(0, 0, 61_600, 30000, 560_001 - 61_600 + 30000))

    def test_rounds_down(self):                         # 600001 * 11% = 66000.11 -> 66000
        self.assertEqual(run(600_001, 0)["automatic_discount"], 66_000)
        self.assertEqual(run(999_999 - 400_000, 0)["automatic_discount"], 65_999)  # 599999*11/100=65999.89

    def test_cap_boundary(self):
        # 954545*11/100 = 104999.95 -> 104999 (chưa chạm trần); 954546 -> 105000.06 -> 105000
        self.assertEqual(run(954_545, 0)["automatic_discount"], 104_999)
        self.assertEqual(run(954_546, 0)["automatic_discount"], 105_000)
        self.assertEqual(run(1_000_000, 0)["automatic_discount"], 105_000)   # 110000 bị chặn bởi trần

    def test_discount_not_applied_on_shipping(self):
        r = run(600_000, 50_000)
        self.assertEqual(r["automatic_discount"], 66_000)
        self.assertEqual(r["total"], 600_000 - 66_000 + 50_000)


class FreeShipping(unittest.TestCase):
    def test_just_below(self):
        r = run(1_139_999, 30000)
        self.assertEqual(r["shipping"], 30000)
        self.assertEqual(r["total"], 1_139_999 - 105_000 + 30000)

    def test_exactly_at_threshold(self):                # '>=' bao gồm biên
        r = run(1_140_000, 30000)
        self.assertEqual(r["shipping"], 0)
        self.assertEqual(r["total"], 1_140_000 - 105_000)

    def test_free_shipping_based_on_pre_discount_subtotal(self):
        # sau giảm còn 1,035,000 (< 1,140,000) nhưng vẫn miễn phí vì subtotal trước giảm >= ngưỡng
        r = run(1_140_000, 99_999)
        self.assertEqual(r["shipping"], 0)

    def test_zero_shipping_input(self):
        self.assertEqual(run(100, 0), ok(0, 0, 0, 0, 100))

    def test_voucher_always_zero(self):
        for s in (0, 600_000, 2_000_000):
            self.assertEqual(run(s, 10)["voucher_discount"], 0)


class Validation(unittest.TestCase):
    def assert_invalid(self, order):
        self.assertEqual(v1.calculate(order), {"id": order.get("id"), "error": "INVALID_INPUT"})

    def test_bad_subtotal_values(self):
        for bad in (True, False, "100", "", None, 1.5, 5.0, -1, 1_000_000_001, [], {}, float("nan"), float("inf")):
            with self.subTest(subtotal=bad):
                self.assert_invalid({"id": "B", "subtotal": bad, "shipping": 0})

    def test_bad_shipping_values(self):
        for bad in (True, "0", None, 0.5, -1, 1_000_000_001):
            with self.subTest(shipping=bad):
                self.assert_invalid({"id": "B", "subtotal": 100, "shipping": bad})

    def test_missing_fields(self):
        self.assert_invalid({"id": "B", "shipping": 0})
        self.assert_invalid({"id": "B", "subtotal": 0})

    def test_upper_bound_ok(self):
        r = run(1_000_000_000, 1_000_000_000)
        self.assertNotIn("error", r)
        self.assertEqual(r["automatic_discount"], 105_000)
        self.assertEqual(r["shipping"], 0)
        self.assertEqual(r["total"], 1_000_000_000 - 105_000)
        self.assertNotIn("error", run(0, 1_000_000_000))

    def test_error_result_has_only_id_and_error(self):
        self.assertEqual(set(run(True, 0).keys()), {"id", "error"})

    def test_extra_fields_ignored(self):
        r = v1.calculate({"id": "E", "subtotal": 100, "shipping": 5, "note": "x", "eligible": "garbage"})
        self.assertEqual(r["total"], 105)

    def test_non_dict_element_does_not_crash(self):
        out = v1.calculate_all([None, 5, "x", [], {"id": "G", "subtotal": 1, "shipping": 1}])
        self.assertEqual(len(out), 5)
        self.assertTrue(all(o.get("error") == "INVALID_INPUT" for o in out[:4]))
        self.assertEqual(out[4]["total"], 2)

    def test_bad_order_does_not_stop_array(self):
        out = v1.calculate_all([
            {"id": "a", "subtotal": 1, "shipping": 1},
            {"id": "b", "subtotal": "x", "shipping": 1},
            {"id": "c", "subtotal": 2, "shipping": 2},
        ])
        self.assertEqual([o["id"] for o in out], ["a", "b", "c"])
        self.assertEqual(out[1], {"id": "b", "error": "INVALID_INPUT"})
        self.assertEqual(out[2]["total"], 4)

    def test_non_string_id_is_invalid(self):
        self.assertEqual(v1.calculate({"id": 7, "subtotal": 1, "shipping": 1}), {"id": 7, "error": "INVALID_INPUT"})
        self.assertEqual(v1.calculate({"subtotal": 1, "shipping": 1})["error"], "INVALID_INPUT")


class CommandLine(unittest.TestCase):
    def cli(self, *args, stdin=None):
        return subprocess.run([sys.executable, "-I", os.path.join(ROOT, "v1", "checkout_v1.py"), *args],
                              input=stdin, capture_output=True, text=True)

    def test_sample_file(self):
        p = self.cli(os.path.join(ROOT, "data", "sample_v1.json"))
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(json.loads(p.stdout), [
            {"id": "S1", "automatic_discount": 0, "voucher_discount": 0, "shipping": 30000, "total": 30000},
            {"id": "S2", "automatic_discount": 0, "voucher_discount": 0, "shipping": 30000, "total": 30001},
            {"id": "S3", "automatic_discount": 0, "voucher_discount": 0, "shipping": 30000, "total": 589999},
        ])

    def test_stdin(self):
        p = self.cli(stdin='[{"id":"Z","subtotal":2000000,"shipping":30000}]')
        self.assertEqual(json.loads(p.stdout)[0]["total"], 2_000_000 - 105_000)

    def test_invalid_json_exit_code(self):
        p = self.cli(stdin="not json")
        self.assertEqual(p.returncode, 2)

    def test_not_an_array_exit_code(self):
        p = self.cli(stdin='{"id":"a"}')
        self.assertEqual(p.returncode, 2)

    def test_empty_array(self):
        p = self.cli(stdin="[]")
        self.assertEqual(json.loads(p.stdout), [])


if __name__ == "__main__":
    unittest.main()
