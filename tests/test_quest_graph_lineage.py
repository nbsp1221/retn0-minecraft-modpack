"""A quest correction must not authorize reuse after gameplay/evidence drift."""
import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).parents[1] / 'scripts'))
import quest_graph_lineage as m


class QuestGraphLineageTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.old_root = Path(self.temp.name) / 'old'
        self.new_root = Path(self.temp.name) / 'new'
        self.old = {'schema': 1, 'producer': 'capture', 'runtimeMods': {'neoforge': 'exact'},
                    'installedArtifacts': {'test.jar': 'pinned'}, 'completion': {'complete': True},
                    'exportFiles': {'recipes/example.json': 'same', 'registries/item.json': 'old'},
                    'serverInputFiles': {name: 'old' for name in m.QUEST_CHANGES}}
        self.old['serverInputFiles']['config/gameplay.toml'] = 'same'
        self.new = copy.deepcopy(self.old)
        self.new['exportFiles']['registries/item.json'] = 'new'
        for name in m.QUEST_CHANGES:
            self.new['serverInputFiles'][name] = 'new'
        for root, address in ((self.old_root, 'abc'), (self.new_root, 'def')):
            (root / 'registries').mkdir(parents=True)
            (root / 'registries/item.json').write_text(json.dumps({'mod:a': f'mod.Factory$$Lambda/0x{address}'}))

    def compare(self):
        return m.compare_captures(self.old_root, self.new_root, self.old, self.new)

    def test_only_audited_quest_change_and_lambda_address_are_accepted(self):
        self.assertEqual(self.compare()['changedQuestInputs'], sorted(m.QUEST_CHANGES))

    def test_recipe_tag_or_nonregistry_export_change_is_rejected(self):
        for name in ('recipes/example.json', 'tags/item/metal.json', 'mods.json'):
            with self.subTest(name=name):
                self.old['exportFiles'][name] = 'old'
                self.new['exportFiles'][name] = 'new'
                with self.assertRaisesRegex(ValueError, 'process export drift'):
                    self.compare()
                self.old['exportFiles'][name] = self.new['exportFiles'][name] = 'same'

    def test_gameplay_or_unreviewed_quest_input_change_is_rejected(self):
        for name in ('config/gameplay.toml', 'config/ftbquests/quests/data.snbt'):
            with self.subTest(name=name):
                self.old['serverInputFiles'][name] = 'old'
                self.new['serverInputFiles'][name] = 'new'
                with self.assertRaisesRegex(ValueError, 'quest-only'):
                    self.compare()
                self.old['serverInputFiles'][name] = self.new['serverInputFiles'][name] = 'same'

    def test_registry_class_key_and_nonterminal_address_changes_are_rejected(self):
        for value in ({'mod:b': 'mod.Factory$$Lambda/0xdef'},
                      {'mod:a': 'mod.Other$$Lambda/0xdef'},
                      {'mod:a': 'mod.Factory$$Lambda/0xdef/extra'}):
            with self.subTest(value=value):
                (self.new_root / 'registries/item.json').write_text(json.dumps(value))
                with self.assertRaisesRegex(ValueError, 'registry identity'):
                    self.compare()

    def test_loader_or_installed_artifact_drift_is_rejected(self):
        for key in ('runtimeMods', 'installedArtifacts', 'completion'):
            with self.subTest(key=key):
                previous = self.new[key]
                self.new[key] = {'changed': True}
                with self.assertRaisesRegex(ValueError, 'runtime identity'):
                    self.compare()
                self.new[key] = previous

    def test_added_export_or_server_input_is_rejected(self):
        for key in ('exportFiles', 'serverInputFiles'):
            with self.subTest(key=key):
                self.new[key]['unexpected'] = 'hash'
                with self.assertRaisesRegex(ValueError, 'domain drift'):
                    self.compare()
                del self.new[key]['unexpected']

    def test_anchor_payload_tampering_and_path_escape_are_rejected(self):
        path = self.old_root / 'evidence.json'
        path.write_text('{}')
        fingerprint = m.sha(path)
        path.write_text('{"changed": true}')
        with self.assertRaisesRegex(ValueError, 'evidence drift'):
            m.load_anchored(path, fingerprint)
        with self.assertRaises(ValueError):
            m.checked_file(self.old_root, '../outside')
        link = self.old_root / 'alias'
        link.symlink_to(self.new_root, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, 'symlink'):
            m.checked_file(self.old_root, 'alias/registries/item.json')

    def test_capture_rehashes_payload_and_rejects_extra_inputs(self):
        root = Path(self.temp.name) / 'capture'
        (root / 'recipes').mkdir(parents=True)
        (root / 'server-inputs/config').mkdir(parents=True)
        files = {'index.json': '["mods.json", "recipes:test.json"]',
                 'mods.json': '["example"]', 'recipes/test.json': '{}'}
        for name, text in files.items():
            (root / name).write_text(text)
        (root / 'server-inputs/config/example.toml').write_text('a = 1')
        manifest = {'exportFiles': {name: m.sha(root / name) for name in files},
                    'serverInputFiles': m.inventory(root / 'server-inputs', lambda: None)}
        m.verify_capture(root, manifest)
        for name in ('recipes/test.json', 'server-inputs/config/example.toml'):
            path = root / name
            before = path.read_text()
            path.write_text('changed')
            with self.assertRaisesRegex(ValueError, 'payload drift'):
                m.verify_capture(root, manifest)
            path.write_text(before)
        (root / 'server-inputs/config/extra.toml').write_text('extra = true')
        with self.assertRaisesRegex(ValueError, 'payload drift'):
            m.verify_capture(root, manifest)

    def test_known_config_formatting_is_allowed_but_values_are_not(self):
        pack = Path(self.temp.name) / 'pack'
        runtime = Path(self.temp.name) / 'runtime'
        (pack / 'config').mkdir(parents=True)
        (runtime / 'server-inputs/config').mkdir(parents=True)
        for name, source_text, installed_text, changed_text in (
            ('config/fml.toml', '# shipped\na = 1\n', '# loader\na=1\n', 'a = 2\n'),
            ('config/stellaris-config.json', '{"a": 1}\n', '{"a":1}', '{"a":2}'),
        ):
            source, installed = pack / name, runtime / 'server-inputs' / name
            source.write_text(source_text)
            installed.write_text(installed_text)
            self.assertEqual(m.verify_managed_sources(pack, runtime, {name: m.sha(installed)}), [name])
            installed.write_text(changed_text)
            with self.assertRaisesRegex(ValueError, 'configuration value drift'):
                m.verify_managed_sources(pack, runtime, {name: m.sha(installed)})


if __name__ == '__main__':
    unittest.main()
