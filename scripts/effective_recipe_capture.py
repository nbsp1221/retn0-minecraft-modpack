#!/usr/bin/env python3
"""Validate schema-2 effective recipe captures without executing game code.

``validate(folder, raw_export=None)`` returns a compact validation report. It
checks capture syntax, inventories, byte counts and provenance assertions; it
cannot establish recipe behavior, generic codec fidelity or server lifecycle
success. ``parse_json`` and ``read_json`` expose the same strict JSON decoding
used for report and payload validation.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

LIMITS = dict(rowsPerTick=8, cooperativeMillis=10, entries=70000, recipes=50000,
              tags=20000, tagMembers=1000000, payloadBytes=8388608,
              totalBytes=134217728, millis=900000, ticks=18000)
REGISTRIES = {'minecraft:item', 'minecraft:block', 'minecraft:fluid'}
RESOURCE_ID = re.compile(r'[a-z0-9_.-]+:[a-z0-9/._-]+\Z')
MANIFEST_BYTES = 32 * 1024 * 1024
# A UTF-8 byte may become a six-character JSON escape in the wrapper.
WRAPPER_BYTES = 6 * LIMITS['payloadBytes'] + 65536


class InvalidCapture(ValueError):
    """The capture fails a schema, inventory or content-integrity check."""


def require(ok, message):
    if not ok:
        raise InvalidCapture(message)


def integer(value, name, minimum=0, maximum=None):
    require(type(value) is int and value >= minimum and
            (maximum is None or value <= maximum), f'invalid {name}')
    return value


def object_pairs(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, f'duplicate JSON key: {key}')
        result[key] = value
    return result


def reject_constant(value):
    raise InvalidCapture(f'invalid JSON constant: {value}')


def parse_json(value):
    """Decode JSON, rejecting duplicate keys and nonstandard numeric constants."""
    try:
        return json.loads(value, object_pairs_hook=object_pairs, parse_constant=reject_constant)
    except (ValueError, UnicodeError, RecursionError) as error:
        raise InvalidCapture(f'invalid JSON: {error}') from error


def read_json(path: Path, maximum: int):
    """Read bounded strict UTF-8 JSON from a regular nonsymlink file."""
    require(not path.is_symlink() and path.is_file(), f'not a regular nonsymlink file: {path}')
    with path.open('rb') as handle:
        raw = handle.read(maximum + 1)
    require(len(raw) <= maximum, f'wrapper size limit: {path}')
    try:
        text = raw.decode('utf-8', errors='strict')
    except UnicodeError as error:
        raise InvalidCapture('file is not valid UTF-8') from error
    return parse_json(text)


def resource_id(value, label):
    require(isinstance(value, str) and len(value) <= 4096 and RESOURCE_ID.fullmatch(value), f'invalid {label}')
    return value


def raw_recipe_ids(path):
    path = Path(path)
    require(not path.is_symlink() and path.is_dir(), 'raw export must be a nonsymlink directory')
    if (path / 'recipes').exists():
        path = path / 'recipes'
    require(not path.is_symlink() and path.is_dir(), 'raw recipe directory is invalid')
    ids = set()
    pending = [path]
    walked = 0
    while pending:
        directory = pending.pop()
        for file in directory.iterdir():
            walked += 1
            require(walked <= 4 * LIMITS['entries'], 'raw inventory traversal limit')
            require(not file.is_symlink(), 'raw inventory contains symlink')
            if file.is_dir():
                pending.append(file)
                continue
            require(file.is_file() and file.suffix == '.json', f'unexpected raw recipe entry: {file}')
            name = file.relative_to(path).as_posix()
            require('/' in name, 'raw recipe lacks namespace directory')
            namespace, tail = name.split('/', 1)
            rid = resource_id(namespace + ':' + tail[:-5], 'raw recipe ID')
            require(rid not in ids, 'duplicate raw recipe ID')
            ids.add(rid)
            require(len(ids) <= LIMITS['entries'], 'raw recipe count limit')
    require(ids, 'raw recipe inventory is empty')
    return ids


ADAPTER = 'vanilla_shaped_effective_v1'
SHAPED = 'minecraft:crafting_shaped'
ADAPTER_IDS = {'immersiverailroading:' + name for name in (
    'item_conductor_whistle', 'item_golden_spike', 'item_paint_brush',
    'item_radio_control_card', 'item_track_exchanger', 'item_hook',
    'item_large_wrench', 'item_manual', 'item_switch_key', 'item_rail')}


def live_inventory(folder, recipe_count):
    value = read_json(folder / 'cold-effective-inventory.json', MANIFEST_BYTES)
    require(isinstance(value, dict) and set(value) == {
        'schema', 'complete', 'initialRecipeCount', 'recipeCount', 'recipeIdentityVerified', 'entries'},
        'live inventory schema mismatch')
    require(type(value['schema']) is int and value['schema'] == 2 and value['complete'] is True
            and value['recipeIdentityVerified'] is True, 'incomplete live inventory')
    for field in ('initialRecipeCount', 'recipeCount'):
        require(integer(value[field], 'inventory ' + field) == recipe_count, 'inventory count mismatch')
    entries = value['entries']
    require(isinstance(entries, list) and len(entries) == recipe_count, 'inventory entries count mismatch')
    result = {}
    for ordinal, entry in enumerate(entries):
        require(isinstance(entry, dict) and set(entry) == {'ordinal', 'id', 'type', 'serializer'},
                'inventory entry schema mismatch')
        require(type(entry['ordinal']) is int and entry['ordinal'] == ordinal, 'inventory ordinal mismatch')
        for field in ('id', 'type', 'serializer'):
            resource_id(entry[field], 'inventory ' + field)
        require(entry['id'] not in result, 'duplicate inventory ID')
        result[entry['id']] = entry
    return result


def ingredient(value):
    # Validate only the known Ingredient.CODEC JSON syntax, never ingredient behavior.
    if isinstance(value, list):
        for alternative in value:
            require(isinstance(alternative, dict), 'invalid ingredient alternative')
            ingredient(alternative)
    else:
        require(isinstance(value, dict) and set(value) in ({'item'}, {'tag'}), 'invalid ingredient')
        resource_id(next(iter(value.values())), 'ingredient resource')


def adapted_recipe(value, rid):
    require(rid in ADAPTER_IDS, 'unreviewed adapter recipe ID')
    require(set(value) == {'type', 'serializer', 'adapterVersion', 'originalCodecFailure',
        'exactClass', 'recipeType', 'width', 'height', 'ingredients', 'result', 'group', 'category', 'showNotification'},
        'adapter schema mismatch')
    require(value['type'] == SHAPED and value['serializer'] == SHAPED
            and value['recipeType'] == 'minecraft:crafting'
            and value['adapterVersion'] == ADAPTER
            and value['exactClass'] == 'net.minecraft.world.item.crafting.ShapedRecipe',
            'adapter vanilla shaped guard mismatch')
    require(value['originalCodecFailure'] == 'Cannot encode unpacked recipe',
            'adapter original codec failure is not the reviewed failure')
    width = integer(value['width'], 'adapter width', 1, 3)
    height = integer(value['height'], 'adapter height', 1, 3)
    require(isinstance(value['ingredients'], list) and len(value['ingredients']) == width * height,
            'adapter slot count mismatch')
    for slot in value['ingredients']:
        ingredient(slot)
    result = value['result']
    require(isinstance(result, dict) and 'id' in result and set(result) <= {'id', 'count', 'components'},
            'adapter ItemStack schema mismatch')
    resource_id(result['id'], 'result item ID')
    if 'count' in result:
        integer(result['count'], 'result count', 1)
    if 'components' in result:
        require(isinstance(result['components'], dict), 'invalid result components')
        for key in result['components']:
            resource_id(key.removeprefix('!'), 'result component ID')
    require(isinstance(value['group'], str), 'invalid adapter group')
    require(value['category'] in ('building', 'redstone', 'equipment', 'misc'), 'invalid adapter category')
    require(type(value['showNotification']) is bool, 'invalid adapter notification')


def validate(folder: str | Path, raw_export: str | Path | None = None) -> dict:
    """Return the validated inventory summary, or raise on invalid input.

    ``raw_export`` optionally adds an ID-only comparison; it does not assert
    equivalence between raw recipes and effective codec/adapter payloads.
    Filesystem failures remain OSError; structural failures are InvalidCapture.
    """
    folder = Path(folder)
    require(not folder.is_symlink() and folder.is_dir(), 'capture must be a nonsymlink directory')
    report_path = folder / 'cold-effective-result.json'
    report = read_json(report_path, MANIFEST_BYTES)
    require(isinstance(report, dict), 'report must be an object')
    require(type(report.get('schema')) is int and report['schema'] == 2, 'unsupported report schema')
    require(report.get('status') == 'COMPLETE' and report.get('phase') == 'complete' and report.get('errors') == [],
            'incomplete/failed capture; unsupported API or codec errors are fatal')
    require(report.get('recipeIdentityVerified') is True and report.get('orderedTagsVerified') is True,
            'missing live identity/ordered-tag verification')
    require('currentRecipeId' in report and report['currentRecipeId'] is None, 'unfinished/missing current recipe')
    require(report.get('inventoryComplete') is True, 'missing complete live inventory')
    limits = report.get('limits')
    require(isinstance(limits, dict) and set(limits) == set(LIMITS), 'limits schema mismatch')
    require(all(type(limits[k]) is int and limits[k] == v for k,v in LIMITS.items()), 'probe limit mismatch')
    elapsed = integer(report.get('elapsedMillis'), 'elapsedMillis', maximum=LIMITS['millis'])
    ticks = integer(report.get('activeTicks'), 'activeTicks', 1, LIMITS['ticks'])
    started = integer(report.get('startedMillis'), 'startedMillis')
    finished = integer(report.get('finishedMillis'), 'finishedMillis')
    require(finished - started == elapsed, 'timestamp/elapsed mismatch')
    batches = integer(report.get('batches'), 'batches', 1, ticks)
    require(batches == ticks, 'batch/tick mismatch')
    integer(report.get('maxBatchMillis'), 'maxBatchMillis', maximum=elapsed)
    recipe_count = integer(report.get('recipeCount'), 'recipeCount', 1, LIMITS['recipes'])
    require(integer(report.get('initialRecipeCount'), 'initialRecipeCount') == recipe_count, 'initial recipe count mismatch')
    codec_count = integer(report.get('codecRecipeCount'), 'codecRecipeCount', maximum=recipe_count)
    adapter_count = integer(report.get('adapterRecipeCount'), 'adapterRecipeCount', maximum=len(ADAPTER_IDS))
    require(codec_count + adapter_count == recipe_count, 'representation count mismatch')
    live = live_inventory(folder, recipe_count)
    tag_count = integer(report.get('tagCount'), 'tagCount', maximum=LIMITS['tags'])
    member_count = integer(report.get('tagMemberCount'), 'tagMemberCount', maximum=LIMITS['tagMembers'])
    entries = report.get('entries')
    require(isinstance(entries, list) and len(entries) == recipe_count + tag_count and len(entries) <= LIMITS['entries'],
            'entry count mismatch/limit')
    payloads = folder / 'cold-effective-payloads'
    require(not payloads.is_symlink() and payloads.is_dir(), 'invalid payload directory')
    actual = set()
    for file in payloads.iterdir():
        require(len(actual) < LIMITS['entries'], 'payload inventory limit')
        require(file.is_file() and not file.is_symlink(), 'nonregular payload entry')
        actual.add(file.name)
    require(actual == {f'{i:05d}.json' for i in range(len(entries))}, 'missing/extra/noncanonical payload inventory')
    seen, recipe_ids, total, maximum, tags, members = set(), set(), 0, 0, 0, 0
    inventory = []
    representations = {'recipe_codec': 0, ADAPTER: 0}
    registry_counts = {r: {'tags': 0, 'members': 0} for r in sorted(REGISTRIES)}
    for ordinal, entry in enumerate(entries):
        require(isinstance(entry, dict) and all(field in entry for field in
                ('ordinal', 'kind', 'id', 'registryId', 'byteCount', 'payloadFile')), 'invalid/incomplete entry record')
        require(type(entry.get('ordinal')) is int and entry['ordinal'] == ordinal, 'duplicate/noncanonical ordinal')
        kind, registry = entry.get('kind'), entry.get('registryId')
        rid = resource_id(entry.get('id'), 'entry ID')
        require(kind in ('recipe', 'tag'), 'invalid entry kind')
        require((kind == 'recipe' and registry is None) or
                (kind == 'tag' and isinstance(registry, str) and registry in REGISTRIES), 'invalid registry metadata')
        key = (kind, registry, rid)
        require(key not in seen, 'duplicate logical ID')
        seen.add(key)
        count = integer(entry.get('byteCount'), 'entry byteCount', maximum=LIMITS['payloadBytes'])
        canonical = f'kubejs/export/cold-effective-payloads/{ordinal:05d}.json'
        require(entry.get('payloadFile') == canonical, 'unsafe/noncanonical payload reference')
        payload = read_json(payloads / f'{ordinal:05d}.json', WRAPPER_BYTES)
        require(isinstance(payload, dict), 'payload must be an object')
        require(type(payload.get('ordinal')) is int and payload['ordinal'] == ordinal, 'payload ordinal mismatch')
        for field in ('kind', 'id', 'registryId'):
            require(field in payload and payload[field] == entry[field], f'payload {field} mismatch')
        require(integer(payload.get('byteCount'), 'payload byteCount') == count, 'payload byteCount mismatch')
        text = payload.get('jsonText')
        require(isinstance(text, str), 'jsonText must be a string')
        try:
            raw = text.encode('utf-8', errors='strict')
        except UnicodeError as error:
            raise InvalidCapture('jsonText is not valid UTF-8') from error
        require(len(raw) == count, 'decoded UTF-8 byte count mismatch')
        total += count
        require(total <= LIMITS['totalBytes'], 'aggregate byte limit')
        maximum = max(maximum, count)
        value = parse_json(text)
        item = {'ordinal': ordinal, 'kind': kind, 'id': rid, 'registryId': registry,
                'byteCount': count, 'sha256': hashlib.sha256(raw).hexdigest()}
        if kind == 'recipe':
            require(isinstance(value, dict) and 'type' in value, 'recipe is not a typed object')
            resource_id(value['type'], 'recipe type')
            require(rid in live, 'recipe absent from live inventory')
            representation = entry.get('representation')
            require(isinstance(representation, str) and representation in representations, 'invalid recipe representation')
            for field in ('representation', 'type', 'serializer'):
                require(field in payload and field in entry and payload[field] == entry[field],
                        'recipe metadata mismatch: ' + field)
            require(entry['type'] == live[rid]['type'] and entry['serializer'] == live[rid]['serializer'],
                    'recipe live inventory metadata mismatch')
            require(value['type'] == entry['serializer'], 'decoded recipe serializer mismatch')
            if representation == ADAPTER:
                require(entry['type'] == 'minecraft:crafting' and entry['serializer'] == SHAPED, 'adapter wrapper guard mismatch')
                adapted_recipe(value, rid)
            representations[representation] += 1
            item['representation'] = representation
            recipe_ids.add(rid)
        else:
            require(all(record.get(field) is None for record in (entry, payload)
                        for field in ('representation', 'type', 'serializer')), 'recipe metadata on tag')
            require(isinstance(value, list), 'tag payload must be an array')
            require(len(value) <= LIMITS['tagMembers'], 'single tag member limit')
            for member in value:
                resource_id(member, 'tag member ID')
            tags += 1
            members += len(value)
            require(members <= LIMITS['tagMembers'], 'aggregate tag member limit')
            registry_counts[registry]['tags'] += 1
            registry_counts[registry]['members'] += len(value)
            item['memberCount'] = len(value)
            # Hash exact UTF-8 text: member order and explicit empty arrays survive.
        inventory.append(item)
    require(recipe_ids == set(live), 'decoded/live inventory ID set mismatch')
    require(representations['recipe_codec'] == codec_count and representations[ADAPTER] == adapter_count,
            'decoded representation counts mismatch')
    require(len(recipe_ids) == recipe_count and tags == tag_count and members == member_count, 'decoded counts mismatch')
    require(integer(report.get('totalBytes'), 'totalBytes') == total, 'totalBytes mismatch')
    require(integer(report.get('maxPayloadBytes'), 'maxPayloadBytes') == maximum, 'maxPayloadBytes mismatch')
    output = {'status': 'VALID', 'scope': 'syntactic/provenance validation of codec/adapted live recipes and ordered tags; not recipe behavior or codec fidelity proof',
              'recipeCount': recipe_count, 'codecRecipeCount': codec_count, 'adapterRecipeCount': adapter_count,
              'inventoryRecipeCount': len(live), 'tagCount': tags, 'tagMemberCount': members,
              'totalBytes': total, 'maxPayloadBytes': maximum, 'registryCounts': registry_counts,
              'payloadInventorySha256': hashlib.sha256(json.dumps(inventory, sort_keys=True).encode('utf-8')).hexdigest()}
    if raw_export is not None:
        raw_ids = raw_recipe_ids(raw_export)
        output['rawExportIdComparison'] = {
            'scope': 'IDs only; raw JSON and effective codec output are not generically structurally equivalent',
            'rawRecipeCount': len(raw_ids), 'effectiveRecipeCount': len(recipe_ids),
            'onlyRaw': sorted(raw_ids - recipe_ids), 'onlyEffective': sorted(recipe_ids - raw_ids),
            'sharedCount': len(raw_ids & recipe_ids)}
    return output


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    parser.add_argument('--raw-export', type=Path)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args(argv)
    try:
        result, code = validate(args.folder, args.raw_export), 0
    except (InvalidCapture, OSError, KeyError, TypeError, RecursionError) as error:
        result, code = {'status': 'INVALID', 'error': str(error)}, 2
    text = json.dumps(result, indent=2) + '\n'
    if args.output:
        args.output.write_text(text)
    else:
        sys.stdout.write(text)
    return code


if __name__ == '__main__':
    sys.exit(main())
