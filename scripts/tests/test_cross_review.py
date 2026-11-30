import copy
import importlib.machinery
import importlib.util
import json
from pathlib import Path
import unittest

loader = importlib.machinery.SourceFileLoader('cross_review', str(Path(__file__).parents[1] / 'cross-review'))
spec = importlib.util.spec_from_loader(loader.name, loader)
m = importlib.util.module_from_spec(spec)
loader.exec_module(m)


def finding(**kw):
    return dict(priority=2, path='a.py', line=3, title='Bug', detail='Trigger and impact', **kw)


class ContractTests(unittest.TestCase):
    def test_extract_prose_fence_nested_and_quoted_braces(self):
        value = {'findings': [finding()]}
        value['findings'][0]['detail'] = 'a { "quoted" } brace'
        self.assertEqual(m.extract_json('Explanation\n```json\n' + json.dumps(value) + '\n```'), value)

    def test_prose_brackets_do_not_hide_review(self):
        self.assertEqual(m.extract_json('Review [summary] {placeholder}\n{"findings":[]}'), {'findings': []})

    def test_reject_ambiguous_objects_even_identical(self):
        with self.assertRaises(ValueError):
            m.extract_json('{"findings":[]}\n{"findings":[]}')

    def test_reject_no_object_arrays_duplicate_keys_and_invalid_contract(self):
        for text in ['none', '[{"findings":[]}]', '{"findings":[],"findings":[]}',
                     '{"findings":[],"extra":0}', '{"findings":[],"resolved":["bad"]}',
                     '{"findings":[{"priority":true}]}', '{"findings":NaN}']:
            with self.subTest(text=text), self.assertRaises(ValueError):
                m.extract_json(text)

    def test_union_dedup_priority_category_and_resolved_intersection(self):
        a = {'findings': [finding(category='nit')], 'resolved': ['a'*64, 'b'*64]}
        b = copy.deepcopy(a)
        b['findings'][0].update(priority=1, category='important', detail='More severe')
        b['findings'].append(dict(finding(), title='Other'))
        b['resolved'] = ['b'*64, 'c'*64]
        before = copy.deepcopy((a, b))
        out = m.merge_reviews(a, b)
        self.assertEqual(len(out['findings']), 2)
        self.assertEqual(out['findings'][0]['priority'], 1)
        self.assertEqual(out['findings'][0]['category'], 'important')
        self.assertEqual(out['resolved'], ['b'*64])
        self.assertEqual((a, b), before)

    def test_important_cannot_be_downgraded_by_nit(self):
        a = {'findings': [dict(finding(), priority=2, category='important')]}
        b = {'findings': [dict(finding(), priority=1, category='nit')]}
        out = m.merge_reviews(a,b)['findings'][0]
        self.assertEqual((out['priority'],out['category']), (1,'important'))

    def test_missing_category_is_important_for_priority_1_2(self):
        a = {'findings': [finding()]}
        b = {'findings': [finding(category='nit')]}
        self.assertEqual(m.merge_reviews(a,b)['findings'][0]['category'], 'important')

    def test_grok_failure_does_not_resolve_old_findings(self):
        self.assertEqual(m.merge_reviews({'findings': [], 'resolved': ['a'*64]}, None),
                         {'findings': [], 'resolved': []})

    def test_overflow_fails_instead_of_truncating(self):
        a = {'findings': [dict(finding(), line=i+1) for i in range(20)]}
        b = {'findings': [dict(finding(), line=i+21) for i in range(20)]}
        with self.assertRaises(ValueError):
            m.merge_reviews(a,b)


if __name__ == '__main__':
    unittest.main()
