#!/usr/bin/env python3
"""Inspect description-length distributions in an imported Workbench corpus.

Diagnostic evidence only: no quality score, pass/fail threshold or inferred roles.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import re
from pathlib import Path
from statistics import mean

FORMAT = re.compile(r'[&§][0-9a-fk-or]', re.I)
WORDS = re.compile(r"\b\w+(?:[’'-]\w+)*\b")
PLACEHOLDER = re.compile(r'\{(?:cabin|ftbquests)\.')


def percentile(values, fraction):
    if not values:
        return None
    values = sorted(values)
    index = (len(values) - 1) * fraction
    lower = int(index)
    return values[lower] + (values[min(lower + 1, len(values) - 1)] - values[lower]) * (index - lower)


def summarize(rows):
    values = [r['length'] for r in rows if r['status'] == 'measured' and r['length'] > 0]
    q1, q3 = percentile(values, .25), percentile(values, .75)
    return {
        'quests': len(rows),
        'missingLocale': sum(r['status'] == 'missing_locale' for r in rows),
        'unresolvedText': sum(r['status'] == 'unresolved' for r in rows),
        'empty': sum(r['status'] == 'measured' and r['length'] == 0 for r in rows),
        'nonempty': len(values),
        'total': sum(values),
        'mean': mean(values) if values else None,
        'median': percentile(values, .5),
        'p90': percentile(values, .9),
        'p95': percentile(values, .95),
        'maximum': max(values) if values else None,
        'tukeyUpper': q3 + 1.5 * (q3 - q1) if values else None,
    }


def cohort(data, selector, locale, unit):
    pack_id, separator, chapter_file = selector.partition(':')
    if not separator or not chapter_file:
        raise ValueError('Use pack:chapter.snbt, or pack:* for the whole pack')
    matches = [p for p in data['packs'] if p['id'] == pack_id]
    if len(matches) != 1:
        raise ValueError(f'Expected exactly one pack: {pack_id}')
    pack = matches[0]
    chapters = [c for c in pack['chapters'] if chapter_file == '*' or c['file'] == chapter_file]
    if not chapters:
        raise ValueError(f'No chapters matched {selector}')
    rows = []
    for chapter in chapters:
        for node in chapter['nodes']:
            value = node.get('description', {}).get(locale)
            status = 'missing_locale' if value is None else 'measured'
            if value is not None and not isinstance(value, (str, list)):
                raise ValueError(f'Invalid description: {node["id"]}')
            if isinstance(value, list) and not all(isinstance(part, str) for part in value):
                raise ValueError(f'Invalid description paragraphs: {node["id"]}')
            raw = '\n'.join(value) if isinstance(value, list) else (value or '')
            text = ' '.join(FORMAT.sub('', raw).split())
            if PLACEHOLDER.search(text):
                status = 'unresolved'
            length = len(WORDS.findall(text)) if unit == 'words' else len(text)
            rows.append({'id': node['id'], 'chapter': chapter['file'],
                         'title': node.get('title', {}).get(locale), 'status': status,
                         'length': length if status == 'measured' else None})
    summary = summarize(rows)
    return {'selector': selector, 'source': pack.get('source'), 'summary': summary,
            'rows': sorted(rows, key=lambda r: r['length'] if r['length'] is not None else -1, reverse=True)}


def report(data, selectors, locale, unit):
    if unit == 'words' and not locale.startswith('en_'):
        raise ValueError('Word tokenization is English-only; use characters for other locales')
    cohorts = [cohort(data, s, locale, unit) for s in selectors]
    target = cohorts[0]
    comparisons = []
    for reference in cohorts[1:]:
        threshold = reference['summary']['p90']
        a, b = target['summary']['median'], reference['summary']['median']
        comparisons.append({'reference': reference['selector'],
            'medianRatio': a / b if a is not None and b else None,
            'aboveReferenceP90': [r['id'] for r in target['rows'] if r['length'] is not None and threshold is not None and r['length'] > threshold]})
    return {'locale': locale, 'unit': unit,
            'method': 'Description only; whitespace normalized; nonempty quantiles use linear interpolation. No fallback translations. Missing/empty/unresolved reported separately.',
            'limitations': ['Roles are not inferred: select matching cohorts and inspect actual text.',
                           'Within-chapter outliers can miss a chapter-wide shift.',
                           'No quality score, fixed limit, automatic shortening or reading-time claim.'],
            'cohorts': cohorts, 'comparisons': comparisons}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('data', type=Path)
    parser.add_argument('--cohort', action='append', required=True, help='First cohort is target; subsequent cohorts are separate references: pack:chapter.snbt or pack:*')
    parser.add_argument('--locale', default='en_us')
    parser.add_argument('--unit', choices=['words', 'characters'], default='words')
    args = parser.parse_args()
    try:
        raw = args.data.read_bytes()
        result = report(json.loads(raw), args.cohort, args.locale, args.unit)
        result['datasetSha256'] = hashlib.sha256(raw).hexdigest()
    except (ValueError, KeyError, OSError, TypeError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
