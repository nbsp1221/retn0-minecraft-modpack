#!/usr/bin/env python3

import argparse
import json
import re
import sys
import tomllib
from collections import defaultdict
from itertools import combinations
from pathlib import Path
from urllib.parse import urlparse

sys.dont_write_bytecode = True

from pack_paths import pack_root

ROOT = Path(__file__).resolve().parents[1]
KNOWLEDGE = ROOT / "docs" / "mod-knowledge"
SCHEMA = json.loads((KNOWLEDGE / "schema.json").read_text(encoding="utf-8"))


def read_jsonl(paths: list[Path]) -> list[tuple[Path, int, dict]]:
    records = []
    for path in sorted(paths):
        previous_id = None
        for line_number, raw_line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if not raw_line.strip():
                continue
            try:
                record = json.loads(raw_line)
            except json.JSONDecodeError as error:
                fail(path, line_number, f"invalid JSON: {error}")
                continue
            record_id = record.get("entity_id") or record.get("relation_id") or record.get("unresolved_id")
            if previous_id is not None and record_id is not None and record_id < previous_id:
                fail(path, line_number, f"records are not sorted: {record_id!r} follows {previous_id!r}")
            previous_id = record_id
            records.append((path, line_number, record))
    return records


ERRORS: list[str] = []
WARNINGS: list[str] = []


def fail(path: Path, line_number: int, message: str) -> None:
    ERRORS.append(f"{path.relative_to(ROOT)}:{line_number}: {message}")


def warn(path: Path, line_number: int, message: str) -> None:
    WARNINGS.append(f"{path.relative_to(ROOT)}:{line_number}: {message}")


def require_fields(path: Path, line_number: int, record: dict, fields: list[str]) -> None:
    missing = [field for field in fields if field not in record]
    if missing:
        fail(path, line_number, f"missing required fields: {', '.join(missing)}")


def ensure_unique_strings(path: Path, line_number: int, record: dict, field: str) -> None:
    value = record.get(field)
    if not isinstance(value, list) or any(not isinstance(item, str) for item in value):
        fail(path, line_number, f"{field} must be an array of strings")
        return
    if len(value) != len(set(value)):
        fail(path, line_number, f"{field} contains duplicates")


def validate_url(path: Path, line_number: int, value: object, field: str) -> None:
    if not isinstance(value, str):
        fail(path, line_number, f"{field} must be a string URL")
        return
    parsed = urlparse(value)
    if parsed.scheme != "https" or not parsed.netloc:
        fail(path, line_number, f"{field} must be an absolute HTTPS URL: {value!r}")


def validate_evidence(path: Path, line_number: int, evidence: object) -> None:
    if not isinstance(evidence, list):
        fail(path, line_number, "evidence must be an array")
        return
    for item in evidence:
        if not isinstance(item, dict):
            fail(path, line_number, "evidence entries must be objects")
            continue
        validate_url(path, line_number, item.get("url"), "evidence.url")
        supports = item.get("supports")
        if not isinstance(supports, list) or not supports or any(not isinstance(value, str) for value in supports):
            fail(path, line_number, "evidence.supports must be a non-empty array of strings")


def expected_shard(canonical_name: str) -> str:
    first = canonical_name.lstrip().casefold()[:1]
    if not first.isalpha() or "a" <= first <= "c":
        return "a-c.jsonl"
    if "d" <= first <= "h":
        return "d-h.jsonl"
    if "i" <= first <= "m":
        return "i-m.jsonl"
    if "n" <= first <= "p":
        return "n-p.jsonl"
    return "q-z.jsonl"


def validate_entities(
    records: list[tuple[Path, int, dict]],
) -> tuple[dict[str, dict], dict[tuple[str, str], str], dict[str, set[str]]]:
    entity_schema = SCHEMA["entity"]
    entities = {}
    provider_ids = {}
    name_index = defaultdict(set)
    volatile_identity = re.compile(r"\b(?:latest|currently maintained|downloads?)\b|\b\d+\.\d+(?:\.\d+)?\b", re.IGNORECASE)

    for path, line_number, record in records:
        require_fields(path, line_number, record, entity_schema["required"])
        entity_id = record.get("entity_id")
        if not isinstance(entity_id, str) or not re.fullmatch(r"(?:cf|mr):project:[A-Za-z0-9]+", entity_id):
            fail(path, line_number, f"invalid entity_id: {entity_id!r}")
            continue
        if entity_id in entities:
            fail(path, line_number, f"duplicate entity_id: {entity_id}")
        entities[entity_id] = record

        canonical_name = record.get("canonical_name")
        if not isinstance(canonical_name, str) or not canonical_name.strip():
            fail(path, line_number, "canonical_name must be a non-empty string")
        elif path.name != expected_shard(canonical_name):
            fail(path, line_number, f"entity belongs in {expected_shard(canonical_name)}, not {path.name}")

        for field in ("observed_names", "aliases", "kinds", "ecosystems", "disambiguation"):
            ensure_unique_strings(path, line_number, record, field)

        if record.get("identity_state") not in entity_schema["identity_states"]:
            fail(path, line_number, f"invalid identity_state: {record.get('identity_state')!r}")
        if record.get("confidence") not in entity_schema["confidence"]:
            fail(path, line_number, f"invalid confidence: {record.get('confidence')!r}")
        if record.get("review_state") not in entity_schema["review_states"]:
            fail(path, line_number, f"invalid review_state: {record.get('review_state')!r}")
        invalid_kinds = sorted(set(record.get("kinds", [])) - set(entity_schema["kinds"]))
        if invalid_kinds:
            fail(path, line_number, f"invalid kinds: {', '.join(invalid_kinds)}")

        source_ids = record.get("source_ids")
        local_provider_keys = set()
        if not isinstance(source_ids, list) or not source_ids:
            fail(path, line_number, "source_ids must be a non-empty array")
        else:
            for source_id in source_ids:
                if not isinstance(source_id, dict):
                    fail(path, line_number, "source_ids entries must be objects")
                    continue
                provider = source_id.get("provider")
                project_id = source_id.get("id")
                if provider not in entity_schema["providers"] or source_id.get("type") != "project" or not isinstance(project_id, str):
                    fail(path, line_number, f"invalid source ID: {source_id!r}")
                    continue
                provider_key = (provider, project_id)
                if provider_key in local_provider_keys:
                    fail(path, line_number, f"duplicate source ID within entity: {provider}:{project_id}")
                local_provider_keys.add(provider_key)
                if provider_key in provider_ids:
                    fail(path, line_number, f"provider project ID already belongs to {provider_ids[provider_key]}")
                provider_ids[provider_key] = entity_id

        entity_provider, _, entity_project_id = entity_id.partition(":project:")
        expected_provider = {"cf": "curseforge", "mr": "modrinth"}.get(entity_provider)
        if (expected_provider, entity_project_id) not in local_provider_keys:
            fail(path, line_number, "entity_id must match one of its source_ids")

        official_urls = record.get("official_urls")
        evidence = record.get("evidence")
        if not isinstance(official_urls, list) or not official_urls:
            fail(path, line_number, "official_urls must be a non-empty array")
        else:
            for item in official_urls:
                if not isinstance(item, dict):
                    fail(path, line_number, "official_urls entries must be objects")
                    continue
                if item.get("role") not in entity_schema["url_roles"]:
                    fail(path, line_number, f"invalid official URL role: {item.get('role')!r}")
                validate_url(path, line_number, item.get("url"), "official_urls.url")
        validate_evidence(path, line_number, evidence)
        if record.get("review_state") == "verified" and not evidence:
            fail(path, line_number, "verified entity requires official evidence")
        if record.get("confidence") == "high" and not evidence:
            fail(path, line_number, "high-confidence entity requires official evidence")

        identity = record.get("identity")
        if not isinstance(identity, str) or not identity.strip():
            fail(path, line_number, "identity must be a non-empty string")
        elif volatile_identity.search(identity):
            fail(path, line_number, "identity contains volatile version, recency, or popularity text")

        for name in [record.get("canonical_name"), *record.get("observed_names", []), *record.get("aliases", [])]:
            if isinstance(name, str) and name.strip():
                name_index[name.casefold()].add(entity_id)

    return entities, provider_ids, name_index


def validate_relations(records: list[tuple[Path, int, dict]], entities: dict[str, dict]) -> set[tuple[str, str]]:
    relation_schema = SCHEMA["relation"]
    relation_ids = set()
    symmetric_keys = set()
    disambiguated_pairs = set()
    for path, line_number, record in records:
        require_fields(path, line_number, record, relation_schema["required"])
        relation_id = record.get("relation_id")
        if not isinstance(relation_id, str) or not relation_id:
            fail(path, line_number, "relation_id must be a non-empty string")
            continue
        if relation_id in relation_ids:
            fail(path, line_number, f"duplicate relation_id: {relation_id}")
        relation_ids.add(relation_id)
        relation_type = record.get("type")
        if relation_type not in relation_schema["types"]:
            fail(path, line_number, f"invalid relation type: {relation_type!r}")
        if record.get("scope") not in relation_schema["scopes"]:
            fail(path, line_number, f"invalid relation scope: {record.get('scope')!r}")
        if record.get("confidence") not in relation_schema["confidence"]:
            fail(path, line_number, f"invalid confidence: {record.get('confidence')!r}")
        if record.get("review_state") not in relation_schema["review_states"]:
            fail(path, line_number, f"invalid review_state: {record.get('review_state')!r}")
        for endpoint in ("from", "to"):
            if record.get(endpoint) not in entities:
                fail(path, line_number, f"relation {endpoint} does not resolve: {record.get(endpoint)!r}")
        from_entity = entities.get(record.get("from"))
        if from_entity and path.name != expected_shard(from_entity["canonical_name"]):
            fail(path, line_number, f"relation belongs in {expected_shard(from_entity['canonical_name'])}, not {path.name}")
        if record.get("from") == record.get("to"):
            fail(path, line_number, "relation endpoints must be different")
        evidence = record.get("evidence")
        validate_evidence(path, line_number, evidence)
        if isinstance(evidence, list) and record.get("review_state") == "verified" and not evidence:
            fail(path, line_number, "verified relation requires official evidence")
        if relation_type in relation_schema["symmetric_types"]:
            symmetric_key = (relation_type, *sorted((record.get("from"), record.get("to"))))
            if symmetric_key in symmetric_keys:
                fail(path, line_number, f"duplicate symmetric relation: {symmetric_key}")
            symmetric_keys.add(symmetric_key)
        if relation_type in {"fork_of", "often_confused_with", "port_of", "same_project_as", "successor_of"}:
            disambiguated_pairs.add(tuple(sorted((record.get("from"), record.get("to")))))
    return disambiguated_pairs


def current_pack_projects(pack: Path) -> dict[tuple[str, str], tuple[Path, str | None]]:
    result = {}
    for path in sorted((pack / "mods").glob("*.pw.toml")):
        data = tomllib.loads(path.read_text(encoding="utf-8"))
        update = data.get("update", {})
        if "curseforge" in update:
            key = ("curseforge", str(update["curseforge"]["project-id"]))
        elif "modrinth" in update:
            key = ("modrinth", str(update["modrinth"]["mod-id"]))
        else:
            # Direct URL artifacts are pinned and validated by validate-pack.py,
            # but this registry currently indexes distribution-platform projects.
            url = data.get("download", {}).get("url")
            if isinstance(url, str) and url:
                continue
            fail(path, 1, "packwiz metadata has no supported provider project ID or pinned URL")
            continue
        if key in result:
            fail(path, 1, f"duplicate pack provider project ID also used by {result[key].relative_to(ROOT)}")
        result[key] = (path, data.get("name"))
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pack", type=pack_root, help="pack root under packs/")
    args = parser.parse_args()

    entity_records = read_jsonl(list((KNOWLEDGE / "entities").glob("*.jsonl")))
    relation_records = read_jsonl(list((KNOWLEDGE / "relations").glob("*.jsonl")))
    unresolved_path = KNOWLEDGE / "unresolved.jsonl"
    unresolved_records = read_jsonl([unresolved_path] if unresolved_path.exists() else [])
    entities, provider_ids, name_index = validate_entities(entity_records)
    disambiguated_pairs = validate_relations(relation_records, entities)

    for name, entity_ids in sorted(name_index.items()):
        if len(entity_ids) < 2:
            continue
        unexplained_pairs = [
            pair for pair in combinations(sorted(entity_ids), 2) if pair not in disambiguated_pairs
        ]
        if unexplained_pairs:
            WARNINGS.append(f"ambiguous name or alias {name!r}: {', '.join(sorted(entity_ids))}")

    unresolved_schema = SCHEMA["unresolved"]
    for path, line_number, record in unresolved_records:
        require_fields(path, line_number, record, unresolved_schema["required"])

    pack_projects = current_pack_projects(args.pack)
    missing = sorted(set(pack_projects) - set(provider_ids))
    for provider_key in missing:
        path, _ = pack_projects[provider_key]
        fail(path, 1, f"current pack project is absent from identity knowledge: {provider_key[0]}:{provider_key[1]}")

    for provider_key in sorted(set(pack_projects) & set(provider_ids)):
        path, observed_name = pack_projects[provider_key]
        entity = entities[provider_ids[provider_key]]
        known_names = {
            entity.get("canonical_name"),
            *entity.get("observed_names", []),
            *entity.get("aliases", []),
        }
        if not isinstance(observed_name, str) or observed_name not in known_names:
            fail(path, 1, f"packwiz name is absent from matching identity record: {observed_name!r}")

    for message in WARNINGS:
        print(f"warning: {message}", file=sys.stderr)
    for message in ERRORS:
        print(f"error: {message}", file=sys.stderr)
    print(
        f"entities={len(entities)} relations={len(relation_records)} unresolved={len(unresolved_records)} "
        f"pack_projects={len(pack_projects)} errors={len(ERRORS)} warnings={len(WARNINGS)}"
    )
    return 1 if ERRORS else 0


if __name__ == "__main__":
    raise SystemExit(main())
