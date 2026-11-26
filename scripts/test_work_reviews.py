"""Regress the new sample reports against their packaged business results."""
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import unittest

SAMPLE = Path(__file__).resolve().parents[1] / 'sample'


def materials(case):
    root = SAMPLE / case
    manifest = json.loads((root / 'sample.json').read_text())
    review = manifest['definition_review']
    generation = json.loads((root / review['generation']).read_text())
    art = generation['presentation']
    spec = importlib.util.spec_from_file_location(case + '_review', root / art['renderer'])
    renderer = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(renderer)
    return renderer, root / art['source'], art['created'], (root / art['path']).read_text()


class WorkReviews(unittest.TestCase):
    def test_sales_reproduces_report_and_both_original_quantities(self):
        renderer, source, created, published = materials('sales')
        self.assertEqual(renderer.render(source, created), published)
        issue = published.split('id="Q018"', 1)[1].split('</div></details>', 1)[0]
        for value in ('T004841', '数量 <b>4</b>', '数量 <b>5</b>', '2026-09-S03.csv:L42', '2026-09-S03.csv:L482'):
            self.assertIn(value, issue)
        self.assertIn('金額は未集計', published)

    def test_reconciliation_groups_competing_cash_without_allocating_it(self):
        renderer, source, created, published = materials('reconciliation')
        data = json.loads(source.read_text())
        self.assertEqual(renderer.render(data, created), published)
        case = published.split('id="case-BNK-0082"', 1)[1].split('<details class="evidence">', 1)[0]
        for value in ('INV-0087', 'BNK-0082', 'BNK-0083', '残額 <b>22,000円</b>'):
            self.assertIn(value, case)
        mismatched = deepcopy(data)
        mismatched['equations'][0]['difference'] = 1
        with self.assertRaises(ValueError):
            renderer.render(mismatched, created)


if __name__ == '__main__':
    unittest.main()
