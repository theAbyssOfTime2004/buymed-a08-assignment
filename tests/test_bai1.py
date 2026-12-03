import csv
import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "bai1"))
import process_orders  # noqa: E402


def rec(order_id="X1", customer_id="C1", status="COMPLETED", amount="100", currency="VND"):
    return {"order_id": order_id, "customer_id": customer_id, "status": status,
            "amount": amount, "currency": currency}


class PriorityAndRules(unittest.TestCase):
    def test_valid_vnd(self):
        clean, excluded = process_orders.process([rec(amount="130000")])
        self.assertEqual(clean, [{"order_id": "X1", "customer_id": "C1", "revenue_vnd": 130000}])
        self.assertEqual(excluded, [])

    def test_usd_converted(self):
        clean, _ = process_orders.process([rec(amount="28", currency="USD")])
        self.assertEqual(clean[0]["revenue_vnd"], 28 * 24800)

    def test_zero_is_valid(self):
        clean, excluded = process_orders.process([rec(amount="0")])
        self.assertEqual(len(clean), 1)
        self.assertEqual(clean[0]["revenue_vnd"], 0)
        self.assertEqual(excluded, [])

    def test_row_numbers_start_at_2(self):
        _, excluded = process_orders.process([rec("A"), rec("B", status="PENDING")])
        self.assertEqual(excluded, [{"row": 3, "order_id": "B", "reason": "STATUS"}])

    def test_duplicate_keeps_first_even_if_first_was_excluded(self):
        # Dòng đầu thiếu tiền -> MISSING_AMOUNT; dòng sau cùng order_id -> DUPLICATE
        _, excluded = process_orders.process([rec("D", amount=""), rec("D", amount="")])
        self.assertEqual([e["reason"] for e in excluded], ["MISSING_AMOUNT", "DUPLICATE"])

    def test_duplicate_beats_status(self):
        _, excluded = process_orders.process([rec("D"), rec("D", status="CANCELLED")])
        self.assertEqual(excluded[0]["reason"], "DUPLICATE")

    def test_status_beats_missing_amount(self):
        _, excluded = process_orders.process([rec(status="PENDING", amount="")])
        self.assertEqual(excluded[0]["reason"], "STATUS")

    def test_missing_beats_negative_and_currency_checks(self):
        _, excluded = process_orders.process([rec(amount="", currency="EUR")])
        self.assertEqual(excluded[0]["reason"], "MISSING_AMOUNT")

    def test_negative_beats_currency(self):
        _, excluded = process_orders.process([rec(amount="-5", currency="EUR")])
        self.assertEqual(excluded[0]["reason"], "NEGATIVE_AMOUNT")

    def test_unsupported_currency(self):
        _, excluded = process_orders.process([rec(amount="200", currency="EUR")])
        self.assertEqual(excluded[0]["reason"], "CURRENCY")

    def test_non_integer_amount_fails_loudly(self):
        with self.assertRaises(ValueError):
            process_orders.process([rec(amount="12.5")])


class RealData(unittest.TestCase):
    """Kết quả mong đợi được tính TAY từ orders.csv (không dùng code để sinh)."""

    @classmethod
    def setUpClass(cls):
        with open(os.path.join(ROOT, "data", "orders.csv"), newline="", encoding="utf-8") as f:
            cls.rows = list(csv.DictReader(f))
        cls.clean, cls.excluded = process_orders.process(cls.rows)
        cls.summary = process_orders.summarize(cls.clean)

    def test_counts(self):
        self.assertEqual(len(self.rows), 50)
        self.assertEqual(len(self.clean), 20)
        self.assertEqual(len(self.excluded), 30)
        self.assertEqual(len(self.clean) + len(self.excluded), len(self.rows))

    def test_summary_hand_computed(self):
        self.assertEqual(self.summary["valid_orders"], 20)
        self.assertEqual(self.summary["revenue_vnd"], 9_844_400)
        self.assertEqual(self.summary["revenue_by_customer"], {
            "C01": 1_860_000, "C02": 1_690_000, "C03": 1_300_000, "C04": 1_670_000,
            "C05": 690_000, "C06": 950_000, "C07": 1_684_400,
        })

    def test_reason_counts_hand_computed(self):
        counts = {}
        for e in self.excluded:
            counts[e["reason"]] = counts.get(e["reason"], 0) + 1
        self.assertEqual(counts, {"DUPLICATE": 5, "STATUS": 22, "MISSING_AMOUNT": 1,
                                  "NEGATIVE_AMOUNT": 1, "CURRENCY": 1})

    def test_specific_rows(self):
        by_order = {}
        for e in self.excluded:
            by_order.setdefault(e["order_id"], []).append((e["row"], e["reason"]))
        self.assertEqual(by_order["O012"], [(3, "MISSING_AMOUNT"), (8, "DUPLICATE")])
        self.assertEqual(by_order["O018"], [(20, "NEGATIVE_AMOUNT")])
        self.assertEqual(by_order["O024"], [(16, "CURRENCY")])
        self.assertEqual(by_order["O001"], [(29, "DUPLICATE")])
        self.assertEqual(by_order["O006"], [(50, "DUPLICATE")])
        self.assertEqual(by_order["O030"], [(48, "DUPLICATE")])
        clean_ids = {c["order_id"] for c in self.clean}
        self.assertIn("O030", clean_ids)   # đơn 0 đồng vẫn được giữ
        self.assertIn("O006", clean_ids)   # đơn USD được giữ (dòng đầu)

    def test_invariants(self):
        # Không order_id nào vừa clean vừa "bị loại không phải DUPLICATE"
        clean_ids = [c["order_id"] for c in self.clean]
        self.assertEqual(len(clean_ids), len(set(clean_ids)))
        self.assertEqual(sum(self.summary["revenue_by_customer"].values()), self.summary["revenue_vnd"])
        excluded_rows = [e["row"] for e in self.excluded]
        self.assertEqual(len(excluded_rows), len(set(excluded_rows)))
        self.assertTrue(all(2 <= r <= 51 for r in excluded_rows))
        for c in self.clean:
            self.assertGreaterEqual(c["revenue_vnd"], 0)

    def test_naive_report_number_reproduced(self):
        """Con số sai trong report.txt = cộng thẳng cột amount."""
        naive = sum(int(r["amount"]) for r in self.rows if r["amount"] != "")
        self.assertEqual(naive, 21_160_156)

    def test_submitted_files_match_code(self):
        out = os.path.join(ROOT, "bai1")
        with open(os.path.join(out, "summary.json"), encoding="utf-8") as f:
            self.assertEqual(json.load(f), self.summary)
        with open(os.path.join(out, "clean.csv"), newline="", encoding="utf-8") as f:
            clean_rows = [{"order_id": r["order_id"], "customer_id": r["customer_id"],
                           "revenue_vnd": int(r["revenue_vnd"])} for r in csv.DictReader(f)]
        self.assertEqual(clean_rows, self.clean)
        with open(os.path.join(out, "excluded.csv"), newline="", encoding="utf-8") as f:
            excl_rows = [{"row": int(r["row"]), "order_id": r["order_id"], "reason": r["reason"]}
                         for r in csv.DictReader(f)]
        self.assertEqual(excl_rows, self.excluded)


if __name__ == "__main__":
    unittest.main()
