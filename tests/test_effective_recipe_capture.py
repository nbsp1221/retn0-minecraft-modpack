import sys
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import effective_recipe_capture as M

def fixture(path, recipe='{"type":"minecraft:crafting_shapeless","note":"한글"}'):
    path.mkdir()
    (path / 'cold-effective-payloads').mkdir()
    report = dict(schema=2, status='COMPLETE', phase='complete', errors=[], limits=M.LIMITS, recipeIdentityVerified=True, orderedTagsVerified=True, currentRecipeId=None, inventoryComplete=True, codecRecipeCount=1, adapterRecipeCount=0, elapsedMillis=20, startedMillis=100, finishedMillis=120, activeTicks=2, batches=2, maxBatchMillis=10, recipeCount=1, initialRecipeCount=1, tagCount=3, tagMemberCount=3, entries=[], totalBytes=0, maxPayloadBytes=0)
    rows = [('recipe', 'example:r', None, recipe), ('tag', 'example:empty', 'minecraft:item', '[]'), ('tag', 'example:ordered', 'minecraft:block', '["minecraft:stone","minecraft:dirt"]'), ('tag', 'example:fluid', 'minecraft:fluid', '["minecraft:water"]')]
    for i, (kind, rid, reg, text) in enumerate(rows):
        count = len(text.encode('utf8'))
        entry = dict(ordinal=i, kind=kind, id=rid, registryId=reg, byteCount=count)
        if kind == 'recipe':
            entry.update(representation='recipe_codec', type='minecraft:crafting', serializer='minecraft:crafting_shapeless')
        (path / 'cold-effective-payloads' / f'{i:05d}.json').write_text(json.dumps({**entry, 'jsonText': text}))
        report['entries'].append({**entry, 'payloadFile': f'kubejs/export/cold-effective-payloads/{i:05d}.json'})
        report['totalBytes'] += count
        report['maxPayloadBytes'] = max(count, report['maxPayloadBytes'])
    (path / 'cold-effective-inventory.json').write_text(json.dumps(dict(schema=2, complete=True, recipeIdentityVerified=True, initialRecipeCount=1, recipeCount=1, entries=[dict(ordinal=0, id='example:r', type='minecraft:crafting', serializer='minecraft:crafting_shapeless')])))
    (path / 'cold-effective-result.json').write_text(json.dumps(report))
    (path / 'cold-effective-trigger.json').write_text('{"run":true}')
    return report

class ValidationTests(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def test_complete_utf8_order_and_empty_tags(self):
        fixture(self.root / 'a')
        out = M.validate(self.root / 'a')
        self.assertEqual(out['recipeCount'], 1)
        self.assertEqual(out['tagMemberCount'], 3)
        self.assertEqual(out['registryCounts']['minecraft:item']['members'], 0)
        self.assertEqual(len(out['payloadInventorySha256']), 64)
        self.assertEqual(out['codecRecipeCount'], 1)

    def test_report_corruption_and_incomplete(self):
        mutations = [lambda r: r.update(schema=1), lambda r: r.update(inventoryComplete=False), lambda r: r.update(codecRecipeCount=0), lambda r: r.update(adapterRecipeCount=1), lambda r: r.update(status='FAILED', errors=['actual API unsupported']), lambda r: r.update(status='RUNNING'), lambda r: r.update(recipeIdentityVerified=False), lambda r: r.update(orderedTagsVerified=False), lambda r: r.update(recipeCount=2), lambda r: r.update(tagMemberCount=4), lambda r: r.update(totalBytes=1), lambda r: r.update(initialRecipeCount=5), lambda r: r['entries'][1].update(ordinal=0), lambda r: r.update(maxPayloadBytes=1), lambda r: r['entries'][0].update(byteCount=True), lambda r: r.update(limits={**M.LIMITS, 'payloadBytes': 1}), lambda r: r['entries'][0].update(payloadFile='../escape')]
        for i, change in enumerate(mutations):
            p = self.root / str(i)
            r = fixture(p)
            change(r)
            (p / 'cold-effective-result.json').write_text(json.dumps(r))
            with self.subTest(i=i), self.assertRaises(M.InvalidCapture):
                M.validate(p)

    def test_payload_inventory(self):
        for mode in ['extra', 'missing', 'symlink', 'directory']:
            p = self.root / mode
            fixture(p)
            q = p / 'cold-effective-payloads/00000.json'
            if mode == 'extra':
                (q.parent / 'extra.json').write_text('{}')
            elif mode == 'missing':
                q.unlink()
            elif mode == 'symlink':
                q.unlink()
                q.symlink_to(p / 'cold-effective-result.json')
            else:
                (q.parent / 'dir').mkdir()
            with self.subTest(mode=mode), self.assertRaises(M.InvalidCapture):
                M.validate(p)

    def test_payload_corruption(self):
        cases = [lambda v: v.update(id='wrong:id'), lambda v: v.update(registryId='minecraft:item'), lambda v: v.update(byteCount=1), lambda v: v.update(jsonText='{}'), lambda v: v.update(jsonText='{"type":"x:a","type":"x:b"}'), lambda v: v.update(jsonText='\ud800')]
        for i, change in enumerate(cases):
            p = self.root / str(i)
            fixture(p)
            q = p / 'cold-effective-payloads/00000.json'
            v = json.loads(q.read_text())
            change(v)
            q.write_text(json.dumps(v))
            with self.subTest(i=i), self.assertRaises(M.InvalidCapture):
                M.validate(p)

    def test_typed_recipe_and_duplicate_json_keys_with_consistent_sizes(self):
        for i, text in enumerate(['{}', '[]', '{"type":true}', '{"type":"x:a","type":"x:b"}']):
            p = self.root / str(i)
            fixture(p, text)
            with self.subTest(text=text), self.assertRaises(M.InvalidCapture):
                M.validate(p)

    def test_duplicate_logical_ids_and_invalid_tag_member(self):
        for mode in ['duplicate', 'member']:
            p = self.root / mode
            r = fixture(p)
            q = p / 'cold-effective-payloads/00002.json'
            v = json.loads(q.read_text())
            if mode == 'duplicate':
                for obj in [v, r['entries'][2]]:
                    obj.update(id='example:empty', registryId='minecraft:item')
            else:
                old = v['byteCount']
                v['jsonText'] = '[1]'
                v['byteCount'] = 3
                r['entries'][2]['byteCount'] = 3
                r['totalBytes'] += 3 - old
            q.write_text(json.dumps(v))
            (p / 'cold-effective-result.json').write_text(json.dumps(r))
            with self.subTest(mode=mode), self.assertRaises(M.InvalidCapture):
                M.validate(p)

    def test_file_wrapper_bound(self):
        p = self.root / 'a'
        fixture(p)
        with patch.object(M, 'WRAPPER_BYTES', 8), self.assertRaises(M.InvalidCapture):
            M.validate(p)

    def test_id_only_raw_export_comparison(self):
        p = self.root / 'a'
        fixture(p)
        raw = self.root / 'raw'
        (raw / 'recipes/example').mkdir(parents=True)
        (raw / 'recipes/example/r.json').write_text('{"different":"raw representation"}')
        (raw / 'recipes/example/removed.json').write_text('{}')
        out = M.validate(p, raw)['rawExportIdComparison']
        self.assertEqual(out['onlyRaw'], ['example:removed'])
        self.assertEqual(out['onlyEffective'], [])
        self.assertEqual(out['sharedCount'], 1)

def rewrite_payload(folder, value, **metadata):
    q = folder / 'cold-effective-payloads/00000.json'
    payload = json.loads(q.read_text())
    report = json.loads((folder / 'cold-effective-result.json').read_text())
    old = payload['byteCount']
    payload.update(metadata)
    payload['jsonText'] = json.dumps(value, ensure_ascii=False)
    payload['byteCount'] = len(payload['jsonText'].encode('utf-8'))
    report['entries'][0].update(metadata, byteCount=payload['byteCount'])
    report['totalBytes'] += payload['byteCount'] - old
    report['maxPayloadBytes'] = max((e['byteCount'] for e in report['entries']))
    q.write_text(json.dumps(payload))
    (folder / 'cold-effective-result.json').write_text(json.dumps(report))

def adapter_fixture(folder):
    fixture(folder)
    rid = 'immersiverailroading:item_large_wrench'
    data = dict(type=M.SHAPED, serializer=M.SHAPED, recipeType='minecraft:crafting', adapterVersion=M.ADAPTER, originalCodecFailure='Cannot encode unpacked recipe', exactClass='net.minecraft.world.item.crafting.ShapedRecipe', width=3, height=2, ingredients=[[], {'item': 'minecraft:stone'}, [], [], {'tag': 'c:ingots/iron'}, []], result={'id': rid, 'count': 2, 'components': {'minecraft:custom_name': '한글'}}, group='한글', category='equipment', showNotification=True)
    rewrite_payload(folder, data, id=rid, representation=M.ADAPTER, serializer=M.SHAPED)
    p = folder / 'cold-effective-result.json'
    r = json.loads(p.read_text())
    r.update(codecRecipeCount=0, adapterRecipeCount=1)
    p.write_text(json.dumps(r))
    p = folder / 'cold-effective-inventory.json'
    r = json.loads(p.read_text())
    r['entries'][0].update(id=rid, serializer=M.SHAPED)
    p.write_text(json.dumps(r))
    return data

class SchemaTwoTests(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def test_adapter_complete_slots_and_utf8(self):
        p = self.root / 'a'
        adapter_fixture(p)
        out = M.validate(p)
        self.assertEqual(out['adapterRecipeCount'], 1)
        self.assertEqual(out['codecRecipeCount'], 0)
        self.assertNotIn('inventory', out)
        self.assertIn('not recipe behavior', out['scope'])

    def test_adapter_corruption_consistent_byte_accounting(self):
        mutations = [lambda d: d.update(width=2), lambda d: d.update(height=True), lambda d: d.update(ingredients=d['ingredients'][1:]), lambda d: d.update(ingredients=[{}] * 6), lambda d: d.update(ingredients=[{'item': 'bad'}] * 6), lambda d: d.update(exactClass='custom.Subclass'), lambda d: d.update(recipeType=M.SHAPED), lambda d: d.update(serializer='custom:shaped'), lambda d: d.update(originalCodecFailure=''), lambda d: d.pop('originalCodecFailure'), lambda d: d.update(originalCodecFailure='Unexpected unrelated codec error'), lambda d: d.update(originalCodecFailure='Cannot encode unpacked recipe '), lambda d: d.update(result={'id': 'bad'}), lambda d: d.update(result={'id': 'minecraft:stone', 'count': True}), lambda d: d.update(result={'id': 'minecraft:stone', 'components': []}), lambda d: d.update(category='unknown'), lambda d: d.update(group=None), lambda d: d.update(showNotification=1), lambda d: d.update(extra='unexpected')]
        for i, change in enumerate(mutations):
            p = self.root / str(i)
            d = adapter_fixture(p)
            change(d)
            rewrite_payload(p, d)
            with self.subTest(i=i), self.assertRaises(M.InvalidCapture):
                M.validate(p)

    def test_inventory_corrupt_missing_duplicate_and_partial(self):
        mutations = [lambda r: r.update(schema=1), lambda r: r.update(complete=False), lambda r: r.update(recipeIdentityVerified=False), lambda r: r.update(recipeCount=2), lambda r: r.update(initialRecipeCount=True), lambda r: r.update(entries=[]), lambda r: r['entries'].append(r['entries'][0]), lambda r: r['entries'][0].update(id='example:other'), lambda r: r['entries'][0].update(ordinal=True), lambda r: r['entries'][0].update(type='example:other'), lambda r: r['entries'][0].update(serializer='example:other'), lambda r: r.update(extra=1)]
        for i, change in enumerate(mutations):
            p = self.root / str(i)
            fixture(p)
            q = p / 'cold-effective-inventory.json'
            r = json.loads(q.read_text())
            change(r)
            q.write_text(json.dumps(r))
            with self.subTest(i=i), self.assertRaises(M.InvalidCapture):
                M.validate(p)
        p = self.root / 'missing'
        fixture(p)
        (p / 'cold-effective-inventory.json').unlink()
        with self.assertRaises(M.InvalidCapture):
            M.validate(p)

    def test_unreviewed_adapter_id_consistent_everywhere(self):
        p = self.root / 'a'
        data = adapter_fixture(p)
        rewrite_payload(p, data, id='example:unreviewed')
        q = p / 'cold-effective-inventory.json'
        r = json.loads(q.read_text())
        r['entries'][0]['id'] = 'example:unreviewed'
        q.write_text(json.dumps(r))
        with self.assertRaisesRegex(M.InvalidCapture, 'unreviewed'):
            M.validate(p)

    def test_recipe_and_tag_representation_metadata(self):
        for i, (ordinal, fields) in enumerate([(0, {'representation': 'raw_json'}), (0, {'serializer': 'example:other'}), (1, {'representation': 'recipe_codec'}), (0, {'representation': None})]):
            p = self.root / str(i)
            fixture(p)
            q = p / f'cold-effective-payloads/{ordinal:05d}.json'
            r = json.loads(q.read_text())
            r.update(fields)
            q.write_text(json.dumps(r))
            with self.subTest(i=i), self.assertRaises(M.InvalidCapture):
                M.validate(p)

    def test_invalid_utf8_and_utf16_wrapper(self):
        for i, data in enumerate([b'\xff', '{}'.encode('utf-16')]):
            p = self.root / str(i)
            fixture(p)
            (p / 'cold-effective-inventory.json').write_bytes(data)
            with self.subTest(i=i), self.assertRaises(M.InvalidCapture):
                M.validate(p)

    def test_duplicate_inventory_json_key(self):
        p = self.root / 'a'
        fixture(p)
        q = p / 'cold-effective-inventory.json'
        q.write_text(q.read_text().replace('"schema": 2', '"schema": 2, "schema": 2'))
        with self.assertRaisesRegex(M.InvalidCapture, 'duplicate JSON key'):
            M.validate(p)

    def test_actual_duplicate_inventory_id_with_matching_counts(self):
        p = self.root / 'a'
        fixture(p)
        q = p / 'cold-effective-inventory.json'
        r = json.loads(q.read_text())
        r.update(initialRecipeCount=2, recipeCount=2)
        r['entries'].append({**r['entries'][0], 'ordinal': 1})
        q.write_text(json.dumps(r))
        with self.assertRaisesRegex(M.InvalidCapture, 'duplicate inventory ID'):
            M.live_inventory(p, 2)

    def test_ordered_tag_digest_changes_when_order_changes(self):
        p = self.root / 'a'
        fixture(p)
        before = M.validate(p)['payloadInventorySha256']
        q = p / 'cold-effective-payloads/00002.json'
        r = json.loads(q.read_text())
        r['jsonText'] = '["minecraft:dirt","minecraft:stone"]'
        q.write_text(json.dumps(r))
        self.assertNotEqual(before, M.validate(p)['payloadInventorySha256'])
class PublicApiTests(unittest.TestCase):
    def test_strict_json_helpers_reject_nested_duplicates_and_constants(self):
        for text in ('{"outer":{"key":1,"key":2}}', '[NaN]', '[Infinity]', '[-Infinity]'):
            with self.subTest(text=text), self.assertRaises(M.InvalidCapture):
                M.parse_json(text)
        self.assertEqual(M.parse_json('{"한국어":[1,true,null]}'), {'한국어': [1, True, None]})

    def test_bounded_json_reader(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'record.json'
            path.write_bytes(b'{"ok":true}')
            self.assertEqual(M.read_json(path, 11), {'ok': True})
            with self.assertRaisesRegex(M.InvalidCapture, 'size limit'):
                M.read_json(path, 10)

    def test_cli_success_and_invalid_capture_reports(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            capture = root / 'capture'
            fixture(capture)
            output = root / 'validation.json'
            self.assertEqual(M.main([str(capture), '--output', str(output)]), 0)
            self.assertEqual(json.loads(output.read_text()), M.validate(str(capture)))
            (capture / 'cold-effective-result.json').write_text('{}')
            self.assertEqual(M.main([str(capture), '--output', str(output)]), 2)
            self.assertEqual(json.loads(output.read_text())['status'], 'INVALID')


if __name__ == '__main__':
    unittest.main()
