"""Conservative process qualifications for authenticated effective recipe graphs.

``apply`` is a pure overlay, not an evidence-file authenticator. The caller must
verify capture, historical support and applicability files before passing their
contents. Matching input maps bind inherited code models, never a new execution
witness. Optional bucket reuse requires the exact historical report and exact source recipes,
plus unchanged authenticated tag membership and bucket fluid identities.
"""
from copy import deepcopy
from datetime import date
import importlib.util
import json
import hashlib
import sys
from pathlib import Path
import re

_spec = importlib.util.spec_from_file_location('_effective_process_semantics', Path(__file__).with_name('process_semantics.py'))
_semantics = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_semantics)

OPAQUE_IDS = frozenset('supplementaries:' + name for name in (
    'confetti_popper_dye', 'item_lore', 'item_lore_clear', 'antique_map',
    'antique_map_clean', 'antique_book', 'antique_book_clean', 'trapped_present',
    'soap/clear')) | {'quark:tools/smithing/rune_smithing_blank',
                     'stellaris:fuel_refining', 'stellaris:water_separation'}
STATE_IDS = {'stellaris:fuel_refining', 'stellaris:water_separation', 'stellaris:rocket'}
_SHA = re.compile(r'[0-9a-f]{64}\Z')


class QualificationError(ValueError):
    """The requested inherited qualification is not supported by its inputs."""


def _require(value, message):
    if not value:
        raise QualificationError(message)


def _hashes(value):
    return isinstance(value, dict) and bool(value) and all(
        isinstance(k, str) and isinstance(v, str) and _SHA.fullmatch(v)
        for k, v in value.items())


def _require_state_review(process):
    """Restrict solver use without claiming a stronger semantic projection."""
    process['processKind'] = 'dynamic'
    if process.get('fidelity') == 'exact':
        process['fidelity'] = 'structural'


def _binding(support, applicability):
    _require(isinstance(support, dict) and isinstance(applicability, dict), 'state support and applicability required together')
    try:
        date.fromisoformat(support['historical_date'])
    except (KeyError, TypeError, ValueError) as error:
        raise QualificationError('historical_date must be an ISO date') from error
    old, new = applicability.get('historical_inputs'), applicability.get('current_inputs')
    required = applicability.get('required_inputs')
    _require(_hashes(old) and _hashes(new) and old == new, 'historical/current input hashes must match exactly')
    _require(isinstance(required, list) and bool(required) and all(isinstance(x, str) for x in required)
             and set(required) <= old.keys(), 'required applicability inputs missing')
    _require(_hashes(applicability.get('evidence')), 'authenticated evidence identities required')
    _require(isinstance(support.get('historical_recipes'), dict), 'historical recipe map required')


def _legacy_recipe(identity, payload):
    """Map only the audited Stellaris fluid codec fields, rejecting ambiguity."""
    recipe = deepcopy(payload)
    if identity not in {'stellaris:fuel_refining', 'stellaris:water_separation'}:
        return recipe
    entries = [recipe.get('ingredient')]
    entries += ([recipe.get('fuel'), recipe.get('diesel')] if identity.endswith('fuel_refining')
                else recipe.get('results', []))
    expected = ([('stellaris:oil', 10), ('stellaris:fuel', 5), ('stellaris:diesel', 5)]
                if identity.endswith('fuel_refining') else
                [('minecraft:water', 5), ('stellaris:hydrogen', 10), ('stellaris:oxygen', 5)])
    _require(len(entries) == len(expected), 'unexpected Stellaris fluid slots')
    for entry, (fluid, amount) in zip(entries, expected):
        _require(isinstance(entry, dict) and set(entry) <= {'id', 'fluid', 'amount'}
                 and entry.get('id', entry.get('fluid')) == fluid
                 and entry.get('fluid', fluid) == fluid
                 and type(entry.get('amount')) is int and entry['amount'] == amount,
                 'unreviewed Stellaris fluid identity/amount')
        entry['id'] = fluid
        entry['fluid'] = fluid
    _require(recipe.get('energyContainer') == (100 if identity.endswith('fuel_refining') else 50),
             'unreviewed Stellaris energy')
    return recipe


def _bucket_module():
    # Legacy CLI uses a sibling absolute import. Resolve it without changing its
    # source, permanent sys.path, or historical authentication constants.
    previous = sys.modules.get('process_semantics')
    sys.modules['process_semantics'] = _semantics
    try:
        spec = importlib.util.spec_from_file_location('_effective_container_witnesses', Path(__file__).with_name('container_witnesses.py'))
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    finally:
        if previous is None:
            del sys.modules['process_semantics']
        else:
            sys.modules['process_semantics'] = previous


def _inherit_buckets(graph, recipes, support, applicability):
    module = _bucket_module()
    raw = support['bucket_witnesses']
    _require(isinstance(raw, bytes) and hashlib.sha256(raw).hexdigest() == module.REPORT_HASH,
             'bucket report must be exact authenticated historical bytes')
    report = json.loads(raw)
    _require(len(report['rows']) == 16, 'expected sixteen historical bucket witnesses')
    historical_tags = support.get('historical_tags')
    current_tags = support.get('current_tags')
    _require(isinstance(historical_tags, dict) and historical_tags == current_tags,
             'historical/current tag membership mismatch')
    _require(all(isinstance(k, str) and isinstance(v, list) and all(isinstance(x, str) for x in v)
                 for k, v in current_tags.items()), 'invalid tag membership inventory')
    buckets = support.get('current_bucket_fluids')
    _require(isinstance(buckets, dict) and buckets == support.get('historical_bucket_fluids')
             and all(isinstance(k, str) and isinstance(v, str) for k, v in buckets.items()),
             'unchanged authenticated bucket-to-fluid mapping required')

    def matches(ingredient, item):
        _require(isinstance(ingredient, dict), 'unsupported historical ingredient')
        if ingredient.get('type') == 'immersiveengineering:fluid_stack':
            key = 'fluid:' + ingredient['tag']
            _require(key in current_tags, 'missing bound fluid tag: ' + key)
            return ingredient['amount'] == 1000 and buckets.get(item) in current_tags[key]
        if set(ingredient) == {'item'}:
            return ingredient['item'] == item
        _require(set(ingredient) == {'tag'}, 'unsupported historical item predicate')
        key = 'item:' + ingredient['tag']
        _require(key in current_tags, 'missing bound item tag: ' + key)
        return item in current_tags[key]

    def shapeless(ingredients, items):
        if not ingredients:
            return not items
        return any(matches(ingredients[0], item) and shapeless(ingredients[1:], items[:i] + items[i+1:])
                   for i, item in enumerate(items))

    for row in report['rows']:
        identity = row['recipe']
        old = support['historical_recipes'].get(identity)
        _require(old is not None and recipes.get(identity) == old, 'bucket source recipe drift: ' + identity)
        recipe = old.get('baseRecipe', old)
        area = row['width'] * row['height']
        items = row['input'][:area]
        if 'pattern' in recipe:
            pattern = recipe['pattern']
            _require(len(pattern) == row['height'] and all(len(line) == row['width'] for line in pattern),
                     'historical grid dimensions changed')
            _require(all(item == 'minecraft:air' if symbol == ' ' else matches(recipe['key'][symbol], item)
                         for symbol, item in zip(''.join(pattern), items)), 'concrete shaped input membership changed')
        else:
            _require(shapeless(recipe['ingredients'], [item for item in items if item != 'minecraft:air']),
                     'concrete shapeless input membership changed')
    graph, covered = module.add_witnesses(graph, report)
    for process in graph['processes']:
        if process['id'].startswith('runtime:bucket_witness/'):
            process['requirements'].update(historicalDate=support['historical_date'],
                witnessStatus='inherited historical observation; not executed in current capture',
                applicability=deepcopy(applicability), throughputPolicy='exclude')
    return graph, covered


def apply(graph, effective_recipes, *, support=None, applicability=None):
    """Return ``(new_graph, report)``; retain all current values and provenance.

    Optional support contains historical_date, historical_recipes and, for AE2
    synthetic processes, historical_processes keyed by ID. Applicability contains
    identical nonempty historical_inputs/current_inputs SHA256 maps, an explicit
    required_inputs list and authenticated evidence SHA256 map. Those inventories
    must cover relevant JARs, scripts, configs and support inputs; authenticating
    their files and completeness belongs to the caller. Bucket support additionally
    accepts bucket_witnesses (exact historical report bytes), identical historical_tags/
    current_tags maps keyed item:<tag> or fluid:<tag>, and identical
    historical_bucket_fluids/current_bucket_fluids maps (item ID to fluid ID).
    Recipe equality below
    independently rejects semantic drift. No arbitrary metadata is stripped.
    """
    _require(isinstance(effective_recipes, dict), 'effective recipe map required')
    result = deepcopy(graph)
    processes = result['processes']
    _require(len({p['id'] for p in processes}) == len(processes), 'duplicate process IDs')
    if support is not None or applicability is not None:
        _binding(support, applicability)
    changes, conditional = {}, []
    mapped = {}
    for process in processes:
        identity = process['id']
        payload = effective_recipes.get(identity)
        req = process.setdefault('requirements', {})
        reasons = []
        if payload is not None:
            _require(isinstance(payload, dict), 'invalid recipe payload: ' + identity)
            serializer = payload.get('type', '')
            if serializer == 'create:crushing':
                duration = payload.get('processing_time', 0)
                _require(type(duration) is int and duration >= 0, 'invalid Create duration')
                req.update(decodedProcessingTime=duration, throughputPolicy='exclude',
                           timing='decoded processing_time; graph time is not a throughput witness')
                reasons.append('create-timing')
            if serializer in {'immersiveengineering:crusher', 'immersiveengineering:mineral_mix'}:
                req['effectiveValues'] = 'live decoded counts/probabilities; do not normalize again'
                if serializer.endswith('mineral_mix'):
                    req.update(cyclePolicy='review', extractionConditions=deepcopy(payload),
                               extractionScope='finite deposit and applicable biome; not an unrestricted source')
                reasons.append('ie-effective-values')
            if 'immersiveengineering:fluid_stack' in json.dumps(payload):
                _require_state_review(process)
                req.update(cyclePolicy='review', containerRecipe=deepcopy(payload),
                           containerSemantics='Per-slot filled item required; fluid-tag totals omit container state and remainders.')
                reasons.append('container-state')
        is_state = identity in STATE_IDS or identity.startswith('ae2:runtime/condenser/')
        if identity in OPAQUE_IDS or is_state:
            _require_state_review(process)
            req['cyclePolicy'] = 'review'
            reasons.append('state-review')
        if is_state and support is not None:
            if identity.startswith('ae2:runtime/condenser/'):
                old = support.get('historical_processes', {}).get(identity)
                original = next(p for p in graph['processes'] if p['id'] == identity)
                comparable = deepcopy(original)
                comparable.get('requirements', {}).pop('supportLineage', None)
                if isinstance(comparable.get('source'), str):
                    comparable['source'] = comparable['source'].removeprefix('historical-support:')
                _require(old == comparable, 'AE2 synthetic process drift: ' + identity)
                threshold = req.get('storageComponentCapacityAtLeast')
                _require(type(threshold) in (int, float) and threshold > 0, 'invalid AE2 threshold')
            else:
                _require(payload is not None, 'missing state recipe: ' + identity)
                historical = support['historical_recipes'].get(identity)
                _require(isinstance(historical, dict), 'missing historical recipe: ' + identity)
                mapped[identity] = _legacy_recipe(identity, payload)
                _require(mapped[identity] == _legacy_recipe(identity, historical), 'state recipe semantic drift: ' + identity)
            conditional.append(process)
            reasons.append('inherited-state-model')
        if reasons:
            changes[identity] = reasons
    if conditional:
        qualified, _ = _semantics.qualify({'processes': conditional, 'resources': []}, mapped)
        replacements = {p['id']: p for p in qualified['processes']}
        result['processes'] = [replacements.get(p['id'], p) for p in processes]
        for process in qualified['processes']:
            process['requirements']['stateEvidence'] = {
                'historicalDate': support['historical_date'],
                'scope': 'inherited installed-code model; no current execution witness',
                'applicability': deepcopy(applicability)}
    result['resources'] = sorted(set(result.get('resources', [])) | {
        resource for p in result['processes'] for field in ('in', 'out', 'catalyst') for resource in p.get(field, {})})
    covered = []
    if support is not None and 'bucket_witnesses' in support:
        result, covered = _inherit_buckets(result, effective_recipes, support, applicability)
    return result, {'changedProcesses': changes, 'inheritedStateProcesses': sorted(p['id'] for p in conditional),
                    'bucketWitnessesInherited': len(covered), 'bucketRecipes': covered, 'scope': 'qualification only; no current execution proof',
                    'authentication': 'caller authenticates evidence files and required input inventory completeness'}
