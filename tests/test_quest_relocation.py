"""Saved quest progress must survive the industrial chapter relocation."""
import json
import sys
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / '.agents/skills/develop-modpack-quests/scripts'))
import quest_tool


class QuestRelocationTest(unittest.TestCase):
    def test_existing_completed_tasks_and_claimed_rewards_keep_their_ids(self):
        source = ROOT / 'stacks/1.21.1/pack/sources/ftbquests/chapters'
        compiled = {}
        for name in ('steel_and_power', 'power_grid', 'digital_chemistry'):
            spec = quest_tool.AuthoringSpec.model_validate(
                yaml.safe_load((source / f'{name}.yaml').read_text())
            )
            compiled[name] = quest_tool.compile_spec(spec)
        fixture = json.loads((ROOT / 'tests/fixtures/industrial-quest-relocation.json').read_text())
        for original in fixture['quests']:
            chapter, key = original['after'].split('.')
            with self.subTest(quest=original['before']):
                result = compiled[chapter]
                self.assertEqual(result.quest_ids[key], original['id'])
                node = next(q for q in result.chapter['quests'] if str(q['id']) == original['id'])
                for collection in ('tasks', 'rewards'):
                    self.assertEqual([str(item['id']) for item in node[collection]], original[collection])
                occurrences = sum(
                    str(q['id']) == original['id']
                    for other in compiled.values() for q in other.chapter['quests']
                )
                self.assertEqual(occurrences, 1)


if __name__ == '__main__':
    unittest.main()
