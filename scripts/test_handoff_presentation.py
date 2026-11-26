"""Exercise the meeting presentation with frozen and changed business results."""
from copy import deepcopy
from html.parser import HTMLParser
import importlib.util
import json
from pathlib import Path
import unittest
from xml.etree.ElementTree import TreeBuilder

ROOT = Path(__file__).resolve().parents[1] / 'sample/minutes'
spec = importlib.util.spec_from_file_location('handoff_renderer', ROOT / 'scripts/render_handoff_review.py')
renderer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(renderer)


class ReportTree(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tree = TreeBuilder()

    def handle_starttag(self, tag, attrs):
        self.tree.start(tag, dict(attrs))
        if tag == 'meta':
            self.tree.end(tag)

    def handle_endtag(self, tag):
        self.tree.end(tag)

    def handle_data(self, data):
        self.tree.data(data)


def document(html):
    parser = ReportTree()
    parser.feed(html)
    parser.close()
    return parser.tree.close()


class HandoffPresentation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        sample = json.loads((ROOT / 'sample.json').read_text())
        generation = json.loads((ROOT / sample['definition_review']['generation']).read_text())
        cls.artifact = generation['presentation']
        cls.data = json.loads((ROOT / cls.artifact['source']).read_text())
        cls.html = (ROOT / cls.artifact['path']).read_text()
        cls.tree = document(cls.html)

    def test_published_output_and_evidence(self):
        self.assertEqual(self.html, renderer.render(self.data, self.artifact['created']))
        ids = [el.get('id') for el in self.tree.iter() if el.get('id')]
        self.assertEqual(len(set(ids)),len(ids))
        for group in ('actions','decisions','proposals','confirmations'):
            for item in self.data[group]:
                self.assertIn(item['id'],ids)
        for link in self.tree.iter('a'):
            self.assertIn(link.get('href').removeprefix('#'),ids)
        quotes = [''.join(q.itertext()) for q in self.tree.iter('blockquote')]
        for s in self.data['statements']:
            self.assertTrue(any(s['statement_id'] in q and s['quote'] in q for q in quotes),s['statement_id'])

    def test_recipient_can_separate_ready_from_conflicting_dates(self):
        person = next(el for el in self.tree.findall(".//section[@class='person']") if el.findtext('h3')=='企画担当')
        ready = person.findall("./div[@class='ready']/ul/li")
        self.assertEqual([(r.find('.//time').get('datetime'),r.findtext('span[2]')) for r in ready],
                         [('2026-10-19','展示台レイアウトの確定'),('2026-10-25','納品予定の突合')])
        issue = person.find("./div[@class='review']/article[@id='A07']")
        self.assertIsNotNone(issue)
        candidates = issue.findall("./ul[@class='candidates']/li")
        self.assertEqual([c.find('b/time').get('datetime') for c in candidates],['2026-10-22','2026-10-24'])
        self.assertIn('元の宿題記録',''.join(candidates[0].itertext()))
        self.assertIn('正式変更か不明',''.join(candidates[1].itertext()))
        self.assertIn('企画責任者',issue.findtext("./div[@id='Q01']/strong"))
        self.assertIn('正式変更',''.join(issue.find("./div[@id='Q01']/p").itertext()))
        self.assertEqual([''.join(c.itertext()).split(' · ')[-1]
                          for c in issue.findall('./details/blockquote/cite')],['M02-004','M08-027'])
        self.assertEqual(len(self.tree.findall(".//a[@href='#A09']")),2)

    def test_role_choices_are_visible_and_control_every_person(self):
        choices = self.tree.find(".//nav[@class='picker']/div[@class='choices']")
        people = self.tree.findall(".//section[@class='person']")
        self.assertEqual(choices[0].text, '企画担当')
        self.assertEqual([link.get('aria-controls') for link in choices], [p.get('id') for p in people])
        self.assertEqual([link.get('href')[1:] for link in choices], [p.find('h3').get('id') for p in people])
        for person in people:
            self.assertIsNotNone(person.find("./div[@class='ready']/h4"))
            self.assertIsNotNone(person.find("./div[@class='review']/h4"))

    def test_resolving_a_conflict_changes_the_presentation(self):
        data = deepcopy(self.data)
        item = next(a for a in data['actions'] if a['id']=='A07')
        item.update(title='印刷の再手配', due='2026-10-28', deadline_status='正式変更済み')
        item.pop('due_candidates')
        data['confirmations'] = [q for q in data['confirmations'] if q['item_id']!='A07']
        tree = document(renderer.render(data,self.artifact['created']))
        ready = tree.find(".//div[@class='ready']/ul/li[@id='A07']")
        self.assertEqual(ready.find('span/time').get('datetime'),'2026-10-28')
        self.assertEqual(ready.findtext('span[2]'),'印刷の再手配')
        self.assertIsNone(tree.find(".//div[@class='review']/article[@id='A07']"))


if __name__ == '__main__':
    unittest.main()
