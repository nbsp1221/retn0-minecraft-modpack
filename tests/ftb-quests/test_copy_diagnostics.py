import importlib.util
from pathlib import Path
import unittest

PATH = Path(__file__).resolve().parents[2] / '.agents/skills/develop-modpack-quests/scripts/copy_diagnostics.py'
spec = importlib.util.spec_from_file_location('copy_diagnostics', PATH)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


def pack(ident, descriptions):
    return {'id': ident, 'chapters': [{'file': 'chapter.snbt', 'nodes': [
        {'id': str(i), 'description': d, 'title': {'en_us': str(i)}}
        for i, d in enumerate(descriptions)]}]}


class CopyDiagnosticsTests(unittest.TestCase):
    def test_missing_empty_and_unresolved_do_not_become_short_translations(self):
        data = {'packs': [pack('p', [{}, {'en_us': []}, {'en_us': ['{cabin.quest.id.description1}']}, {'en_us': ['&aOne two', '', 'three']}])]}
        result = m.report(data, ['p:*'], 'en_us', 'words')['cohorts'][0]
        self.assertEqual(result['summary']['nonempty'], 1)
        self.assertEqual(result['summary']['mean'], 3)
        self.assertEqual([result['summary'][k] for k in ('missingLocale','empty','unresolvedText')], [1,1,1])

    def test_external_cohort_detects_uniform_growth_without_internal_outliers(self):
        data = {'packs': [pack('target', [{'en_us': 'word ' * 80}] * 6), pack('ref', [{'en_us': 'word ' * 20}] * 6)]}
        result = m.report(data, ['target:*','ref:*'], 'en_us', 'words')
        self.assertEqual(result['cohorts'][0]['summary']['tukeyUpper'], 80)
        self.assertEqual(result['comparisons'][0]['medianRatio'], 4)
        self.assertEqual(len(result['comparisons'][0]['aboveReferenceP90']), 6)

    def test_no_locale_fallback_and_all_missing_has_no_percentiles(self):
        data = {'packs': [pack('p', [{'en_us': 'English only'}])]}
        summary = m.report(data, ['p:*'], 'ko_kr', 'characters')['cohorts'][0]['summary']
        self.assertIsNone(summary['median'])
        self.assertEqual(summary['missingLocale'], 1)

    def test_invalid_cohort_and_non_english_word_counts_fail(self):
        data = {'packs': [pack('p', [])]}
        for selector in ['unknown:*', 'p:missing.snbt', 'p']:
            with self.assertRaises(ValueError):m.report(data, [selector], 'en_us', 'words')
        with self.assertRaises(ValueError):m.report(data, ['p:*'], 'ko_kr', 'words')

    def test_linear_percentiles_and_normalized_characters(self):
        self.assertEqual(m.percentile([10,20,30,40], .9), 37)
        data = {'packs': [pack('p', [{'ko_kr': ['하나', '', '둘']}])]}
        result = m.report(data, ['p:*'], 'ko_kr', 'characters')
        self.assertEqual(result['cohorts'][0]['rows'][0]['length'], 4)
