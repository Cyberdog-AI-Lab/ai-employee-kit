"""Exercise intake rules and independently reconcile the published slips with the paper design."""
from pathlib import Path
from contextlib import redirect_stdout
from io import StringIO
import json
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "sample/bento-orders/scripts"))
from slips import summarize
import papers


class PrintedDay(unittest.TestCase):
    def test_all_lines_calls_and_destinations_match_the_paper_design(self):
        kit = Path(__file__).resolve().parents[1]
        design = json.loads((kit / "docs/validation/bento-orders/fixture-design.json").read_text())
        employee = kit / "sample/bento-orders"
        latest = json.loads((employee / "sample.json").read_text())["latest_run"]["id"]
        items = ["日替わり弁当", "幕の内弁当"]
        for name, calls in [("fax-only", []), ("report", design["changes"])]:
            with self.subTest(stage=name):
                report = json.loads((employee / "outputs" / latest / (name + ".json")).read_text())
                expected = {}
                for fax, company, received, place, arrival, daily, maku, *_ in design["customers"]:
                    for item, count in zip(items, [daily, maku]):
                        if count:
                            expected[company, item] = dict(source="inputs/" + fax, qty=count, original=count,
                                place=place, delivery_time=arrival, received="2026-11-17 " + received)
                self.assertEqual(len(report["changes"]), len(calls))
                previous = {}
                for change, (memo, received, company, item, old, new) in zip(report["changes"], calls):
                    target = company, item
                    line = expected[target]
                    self.assertEqual(line["qty"], old)
                    self.assertEqual(change, dict(customer=company, item=item, fax=line["source"], fax_page=1,
                        memo="inputs/" + memo, page=1, received="2026-11-17 " + received, before=old,
                        after=new, delta=new-old, previous_memo=previous.get(target)))
                    previous[target] = change["memo"]
                    line["qty"] = new
                self.assertEqual(len(report["orders"]), len(expected))
                self.assertEqual({(o["customer"], o["item"]) for o in report["orders"]}, set(expected))
                for order in report["orders"]:
                    line = expected[order["customer"], order["item"]]
                    self.assertEqual({field: order[field] for field in line}, line)
                totals = {item: sum(row["qty"] for (_, product), row in expected.items() if product == item)
                          for item in items}
                self.assertEqual(report["kitchen"], totals)
                self.assertEqual(report["kitchen_total"], sum(totals.values()))
                self.assertEqual(report["load_total"], sum(totals.values()))
                self.assertEqual(report["parameters"]["delivery_date"], design["delivery"])
                self.assertEqual(report["holds"], [])
                self.assertEqual(report["excluded"], [])


class OrderChanges(unittest.TestCase):
    def setUp(self):
        self.day = "2027-03-09"
        self.order = dict(source="inputs/request.pdf", page=1, kind="fax", customer="試験会社",
                          received="2027-03-08 08:00", delivery=self.day, place=None,
                          lines=[dict(item="魚弁当", qty=31)], written_total=31)
        self.change = dict(source="inputs/note.png", page=1, kind="change", customer="試験会社",
                           received="2027-03-08 10:10", delivery=self.day, item="魚",
                           before=31, after=27)

    def collect(self, *rows):
        pages = [{"source": row["source"], "page": row["page"]} for row in rows]
        return summarize(self.day, {"pages": pages}, list(rows))

    def test_absolute_decrease_and_replay(self):
        a = self.collect(self.change, self.order)
        b = self.collect(self.order, self.change)
        self.assertEqual(a["changes"], b["changes"])
        self.assertEqual(a["changes"][0]["delta"], -4)
        self.assertEqual(a["kitchen"], {"魚弁当": 27})
        self.assertEqual(a["load_total"], 27)
        self.assertIsNone(a["orders"][0]["place"])

    def test_ambiguous_or_unreadable_change_is_held(self):
        for field, value in [("before", 30), ("after", None), ("item", None),
                             ("customer", ""), ("received", "2027-03-08 07:59")]:
            with self.subTest(field=field):
                r = self.collect(self.order, dict(self.change, **{field: value}))
                self.assertEqual(len(r["holds"]), 1)
                self.assertEqual(r["changes"], [])
                self.assertEqual(r["kitchen_total"], 31)
        other = dict(self.order, source="inputs/second.pdf", received="2027-03-08 09:00")
        result = self.collect(self.order, other, self.change)
        self.assertEqual(result["changes"], [])
        self.assertEqual(len(result["holds"]), 1)

    def test_unreadable_page_and_inconsistent_fax_sum(self):
        unknown = dict(source="inputs/poor.png", page=1, kind="unreadable", reason="数量を受付へ確認")
        result = self.collect(unknown, dict(self.order, written_total=10))
        self.assertEqual(len(result["holds"]), 2)
        self.assertEqual(result["kitchen_total"], 0)

    def test_other_day_is_excluded(self):
        r = self.collect(self.order, dict(self.change, delivery="2027-03-10"))
        self.assertEqual(len(r["excluded"]), 1)
        self.assertEqual(r["kitchen_total"], 31)

    def test_missing_or_duplicate_page_reading(self):
        pages = {"pages": [self.order, self.change]}
        for rows in [[self.order], [self.order, self.order, self.change]]:
            with self.assertRaises(ValueError):
                summarize(self.day, pages, rows)

    def test_second_call_changes_only_the_matching_line_in_reception_order(self):
        fax = dict(self.order, lines=[*self.order["lines"], dict(item="野菜弁当", qty=5)], written_total=36)
        second = dict(self.change, source="inputs/again.jpg", received="2027-03-08 12:55", before=27, after=30)
        result = self.collect(second, fax, self.change)
        self.assertEqual(result["kitchen"], {"魚弁当": 30, "野菜弁当": 5})
        self.assertEqual([c["delta"] for c in result["changes"]], [-4, 3])
        self.assertEqual(result["changes"][1]["previous_memo"], self.change["source"])
        self.assertEqual(result["changes"][1]["fax"], fax["source"])
        stale = self.collect(second | {"before": 31}, self.change, fax)
        self.assertEqual(len(stale["holds"]), 1)
        self.assertEqual(stale["load_total"], 32)

    def test_same_paper_with_another_filename_is_read_once(self):
        with tempfile.TemporaryDirectory() as temp, patch.object(papers, "ROOT", Path(temp).resolve()):
            folder = papers.ROOT / "inputs"
            folder.mkdir()
            first, second = folder / "first.jpg", folder / "forwarded.jpg"
            first.write_bytes(b"fixture photo bytes")
            second.write_bytes(first.read_bytes())
            with redirect_stdout(StringIO()):
                papers.prepare([first, second, first])
            manifest, = (papers.ROOT / "records/work").glob("*/papers.json")
            contents = json.loads(manifest.read_text())
            self.assertEqual(len(contents["input_sha256"]), 2)
            self.assertEqual([p["source"] for p in contents["pages"]], ["inputs/first.jpg"])


if __name__ == "__main__":
    unittest.main()
