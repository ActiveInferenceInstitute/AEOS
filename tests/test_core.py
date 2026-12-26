from __future__ import annotations

import copy
import json
import os
from pathlib import Path

import pytest

from aeos.core import (
    DEFAULT_INPUT,
    DEFAULT_OUTPUT,
    DEFAULT_SCHEMA,
    CrosswalkMapping,
    OntologyError,
    audit_crosswalk,
    build_document,
    diff_documents,
    load_schema,
    load_source,
    read_json,
    read_yaml,
    semantic_errors,
    serialize,
    validate_document,
)


def source() -> dict:
    return load_source(DEFAULT_INPUT)


def test_repository_source_is_valid() -> None:
    errors = validate_document(source(), load_schema(DEFAULT_SCHEMA))
    assert errors == []


def test_generated_graph_is_deterministic() -> None:
    document = source()
    first = serialize(build_document(document))
    second = serialize(build_document(copy.deepcopy(document)))
    assert first == second


def test_crosswalk_is_stable_across_source_and_review_order() -> None:
    document = source()
    canonical_bytes = DEFAULT_OUTPUT.read_bytes()
    # Review inputs for this test only; these are not Institute mapping decisions.
    mappings: list[CrosswalkMapping] = [
        {
            "source_id": "role-reviewer",
            "target_id": "term-sense-state",
            "relation": "related",
            "rationale": "Artifacts supplied for evaluation can be observations in a model of the reviewer.",
            "review_status": "approved",
        },
        {
            "source_id": "affordance-communicates-asynchronously-to",
            "target_id": "term-sense-state",
            "relation": "related",
            "rationale": "A delivered message can be observed by its recipient; sending and sensing are distinct.",
            "review_status": "approved",
        },
    ]
    options = {
        "source_revision": "58673e1ba05e78b26b9281ee95b6b065a414da8a",
        "target_revision": "0e127a5b5ed5db33a9fdd06be65c1dfca730dcf4",
        "target_ids": {"term-sense-state", "term-internal-state"},
        "retired_target_ids": set(),
    }
    first = audit_crosswalk(document, mappings, **options)
    for collection in ("roles", "affordances"):
        document[collection].reverse()
    assert serialize(audit_crosswalk(document, reversed(mappings), **options)) == serialize(first)
    assert audit_crosswalk(load_source(DEFAULT_OUTPUT), mappings, **options) == first
    assert [(row["source_id"], row["source_kind"], row["relation"]) for row in first["mappings"]] == [
        ("affordance-communicates-asynchronously-to", "affordance", "related"),
        ("role-reviewer", "role", "related"),
    ]
    assert first["excluded"] == []
    assert (first["source_revision"], first["target_revision"]) == (
        options["source_revision"],
        options["target_revision"],
    )
    assert DEFAULT_OUTPUT.read_bytes() == canonical_bytes == serialize(build_document(document)).encode("utf-8")


def test_crosswalk_exact_export_does_not_promote_a_broader_match() -> None:
    # Use the same role in AEOS's source and JSON export as a genuine exact control.
    export = load_source(DEFAULT_OUTPUT)
    target_ids = {node["id"] for node in export["graph"]["nodes"]}
    mappings: list[CrosswalkMapping] = [
        {
            "source_id": "role-research-investigator",
            "target_id": "role-research-investigator",
            "relation": "exact",
            "rationale": "The same role in two representations of this revision.",
            "review_status": "approved",
        },
        {
            "source_id": "role-reviewer",
            "target_id": "role-research-investigator",
            "relation": "broader",
            "rationale": "The investigator role also investigates and publishes, beyond artifact assessment.",
            "review_status": "approved",
        },
    ]
    options = {
        "source_revision": "1.0.0",
        "target_revision": export["ontology"]["version"],
        "target_ids": target_ids,
        "retired_target_ids": set(),
    }
    document = source()
    assert audit_crosswalk(document, mappings, **options)["mappings"][1]["relation"] == "broader"
    exact = audit_crosswalk(document, mappings, exact_only=True, **options)
    assert [(row["source_id"], row["relation"]) for row in exact["mappings"]] == [
        ("role-research-investigator", "exact"),
    ]
    assert exact["excluded"] == [{**mappings[1], "source_kind": "role", "issues": ["not-exact"]}]

    # A conflicting exact review cannot override the recorded broader relation.
    override: CrosswalkMapping = {**mappings[1], "relation": "exact"}
    conflicting = audit_crosswalk(document, [*mappings, override], exact_only=True, **options)
    assert conflicting["mappings"] == exact["mappings"]
    assert [(row["relation"], row["issues"]) for row in conflicting["excluded"]] == [
        ("broader", ["duplicate-pair", "not-exact"]),
        ("exact", ["duplicate-pair"]),
    ]


@pytest.mark.parametrize(
    ("source_id", "target_id", "review_status", "issues"),
    [
        ("role-reviewer", "term-absent", "approved", ["dangling-target"]),
        ("role-reviewer", "term-internal-state", "approved", ["retired-target"]),
        ("role-reviewer", "term-sense-state", "pending", ["not-approved"]),
        ("state-sense", "term-sense-state", "approved", ["not-role-or-affordance"]),
    ],
)
def test_crosswalk_excludes_unresolvable_or_unapproved_mappings(
    source_id: str, target_id: str, review_status: str, issues: list[str]
) -> None:
    audit = audit_crosswalk(
        source(),
        [
            {
                "source_id": source_id,
                "target_id": target_id,
                "relation": "related",
                "rationale": "A modeling relationship, not an identifier synonym.",
                "review_status": review_status,
            }
        ],
        source_revision="1.0.0",
        target_revision="v5",
        target_ids={"term-internal-state", "term-sense-state"},
        # Exercise a local retirement overlay, even if the term remains indexed.
        retired_target_ids={"term-internal-state"},
    )
    assert audit["mappings"] == []
    assert [(row["target_id"], row["issues"]) for row in audit["excluded"]] == [(target_id, issues)]


def test_generated_graph_contains_all_nodes_and_edges() -> None:
    built = build_document(source())
    assert built["summary"]["graph_node_count"] == len(built["graph"]["nodes"])
    assert built["summary"]["graph_edge_count"] == len(built["graph"]["edges"])
    assert {node["id"] for node in built["graph"]["nodes"]}


def test_generated_export_satisfies_the_same_schema() -> None:
    errors = validate_document(load_source(DEFAULT_OUTPUT), load_schema(DEFAULT_SCHEMA))
    assert errors == []


def test_missing_required_field_is_rejected() -> None:
    document = source()
    del document["entity_types"][0]["label"]
    errors = validate_document(document, load_schema(DEFAULT_SCHEMA))
    assert any(error.code == "schema" for error in errors)


def test_duplicate_ids_are_rejected() -> None:
    document = source()
    document["entity_types"].append(copy.deepcopy(document["entity_types"][0]))
    errors = validate_document(document, load_schema(DEFAULT_SCHEMA))
    assert any(error.code == "duplicate-id" for error in errors)


def test_unknown_role_affordance_is_rejected() -> None:
    document = source()
    document["roles"][0]["affordances"].append("affordance-does-not-exist")
    errors = validate_document(document, load_schema(DEFAULT_SCHEMA))
    assert any(error.code == "unknown-reference" for error in errors)


def test_unknown_entity_class_reference_is_rejected() -> None:
    document = source()
    document["entity_types"][0]["class"] = "class-does-not-exist"
    errors = validate_document(document, load_schema(DEFAULT_SCHEMA))
    assert any(error.code == "unknown-reference" for error in errors)


def test_unknown_entity_type_reference_is_rejected() -> None:
    document = source()
    document["roles"][0]["entity_types"].append("type-does-not-exist")
    errors = validate_document(document, load_schema(DEFAULT_SCHEMA))
    assert any(error.code == "unknown-reference" for error in errors)


def test_unknown_area_reference_is_rejected() -> None:
    document = source()
    document["affordances"][0]["areas"].append("area-does-not-exist")
    errors = validate_document(document, load_schema(DEFAULT_SCHEMA))
    assert any(error.code == "unknown-reference" for error in errors)


def test_unknown_affordance_endpoint_is_rejected() -> None:
    document = source()
    document["affordances"][0]["actors"].append("type-does-not-exist")
    errors = validate_document(document, load_schema(DEFAULT_SCHEMA))
    assert any(error.code == "unknown-reference" for error in errors)


@pytest.mark.parametrize(
    ("field", "wrong", "right"),
    [
        ("actors", "type-paper", "type-team"),
        ("actors", "class-informational", "class-active"),
        ("objects", "type-team", "type-paper"),
        ("objects", "class-active", "class-informational"),
    ],
)
def test_affordance_endpoint_class(field: str, wrong: str, right: str) -> None:
    document = source()
    affordance = document["affordances"][0]
    affordance[field] = [wrong]
    errors = validate_document(document)
    assert [(error.code, error.path) for error in errors] == [("affordance-class", f"affordances[0].{field}[0]")]
    affordance[field] = [right]
    assert validate_document(document) == []


@pytest.mark.parametrize("actor", ["type-paper", "class-informational"])
def test_motif_actor_must_be_active(actor: str) -> None:
    document = source()
    document["motifs"][0]["steps"][0]["actor"] = actor
    errors = validate_document(document)
    assert [(error.code, error.path) for error in errors] == [("affordance-class", "motifs[0].steps[0].actor")]


def test_unknown_actor_has_only_the_reference_error() -> None:
    document = source()
    document["motifs"][0]["steps"][0]["actor"] = "type-absent"
    errors = validate_document(document)
    assert [(error.code, error.path) for error in errors] == [("unknown-reference", "motifs[0].steps[0].actor")]


def test_invalid_state_kind_is_rejected() -> None:
    document = source()
    document["states"][0]["kind"] = "unknown"
    errors = validate_document(document, load_schema(DEFAULT_SCHEMA))
    assert any(error.code == "schema" for error in errors)


def test_invalid_motif_sequence_is_rejected() -> None:
    document = source()
    document["motifs"][0]["steps"][0]["sequence"] = 2
    errors = validate_document(document, load_schema(DEFAULT_SCHEMA))
    assert any(error.code == "sequence-contract" for error in errors)


def test_malformed_motif_endpoint_is_rejected() -> None:
    document = source()
    document["motifs"][0]["steps"][0]["target"] = "type-does-not-exist"
    errors = validate_document(document, load_schema(DEFAULT_SCHEMA))
    assert any(error.code == "unknown-reference" for error in errors)


def test_malformed_motif_step_is_rejected() -> None:
    document = source()
    del document["motifs"][0]["steps"][0]["target"]
    errors = validate_document(document, load_schema(DEFAULT_SCHEMA))
    assert any(error.code == "schema" for error in errors)


def test_malformed_collection_values_return_structured_errors() -> None:
    document = source()
    document["roles"][0]["entity_types"] = None
    document["motifs"][0]["steps"] = None
    errors = validate_document(document, load_schema(DEFAULT_SCHEMA))
    assert sum(error.code == "schema" for error in errors) >= 2


def test_diff_reports_added_and_changed_records() -> None:
    old = source()
    new = copy.deepcopy(old)
    new["ontology"]["description"] = "Updated description"
    new["entity_classes"].append({"id": "class-example", "label": "Example", "description": "An additional class."})
    result = diff_documents(old, new)
    assert result["has_changes"] is True
    assert "class-example" in result["added"]["entity_classes"]
    assert "ontology" in result["changed"]["metadata"]


def test_diff_rejects_records_without_string_ids() -> None:
    old = source()
    new = copy.deepcopy(old)
    new["entity_classes"].append({"label": "Missing id"})
    with pytest.raises(OntologyError, match="string id"):
        diff_documents(old, new)


def test_export_is_json_serializable() -> None:
    built = build_document(source())
    parsed = json.loads(serialize(built))
    assert parsed["ontology"]["id"] == "aeos"
    assert parsed["source"] == "data/aeos.yaml"


def test_diff_ignores_export_wrappers_and_source_order() -> None:
    result = diff_documents(source(), load_source(DEFAULT_OUTPUT))
    assert result["has_changes"] is False


def test_diff_reports_removed_records() -> None:
    old = source()
    new = copy.deepcopy(old)
    del new["entity_classes"][0]
    result = diff_documents(old, new)
    assert result["has_changes"] is True
    assert "class-active" in result["removed"]["entity_classes"]


def test_read_yaml_missing_input_raises(tmp_path: Path) -> None:
    with pytest.raises(OntologyError) as excinfo:
        read_yaml(tmp_path / "absent.yaml")
    assert excinfo.value.code == "missing-input"


def test_read_yaml_malformed_raises(tmp_path: Path) -> None:
    bad = tmp_path / "bad.yaml"
    bad.write_text(": :\n  - broken\n", encoding="utf-8")
    with pytest.raises(OntologyError) as excinfo:
        read_yaml(bad)
    assert excinfo.value.code == "yaml-parse"


def test_read_yaml_non_mapping_root_raises(tmp_path: Path) -> None:
    bad = tmp_path / "list.yaml"
    bad.write_text("- one\n- two\n", encoding="utf-8")
    with pytest.raises(OntologyError) as excinfo:
        read_yaml(bad)
    assert excinfo.value.code == "root-type"


def test_read_json_missing_input_raises(tmp_path: Path) -> None:
    with pytest.raises(OntologyError) as excinfo:
        read_json(tmp_path / "absent.json")
    assert excinfo.value.code == "missing-input"


def test_read_json_malformed_raises(tmp_path: Path) -> None:
    bad = tmp_path / "bad.json"
    bad.write_text("{not json", encoding="utf-8")
    with pytest.raises(OntologyError) as excinfo:
        read_json(bad)
    assert excinfo.value.code == "json-parse"


def test_read_json_non_mapping_root_raises(tmp_path: Path) -> None:
    bad = tmp_path / "array.json"
    bad.write_text("[]", encoding="utf-8")
    with pytest.raises(OntologyError) as excinfo:
        read_json(bad)
    assert excinfo.value.code == "root-type"


def test_non_list_collection_value_is_ignored() -> None:
    document = source()
    document["roles"] = "not-a-list"
    errors = semantic_errors(document)
    assert isinstance(errors, list)


def test_reference_type_mismatch_is_rejected() -> None:
    document = source()
    document["roles"][0]["entity_types"] = ["affordance-publishes-knowledge-artifact"]
    errors = validate_document(document, load_schema(DEFAULT_SCHEMA))
    assert any(error.code == "reference-type" for error in errors)


def test_invalid_kebab_case_id_is_rejected() -> None:
    document = source()
    document["entity_types"][0]["id"] = "Bad ID!"
    errors = semantic_errors(document)
    assert any(error.code == "invalid-id" for error in errors)


def test_non_string_id_is_skipped() -> None:
    document = source()
    document["entity_types"][0]["id"] = 123
    errors = semantic_errors(document)
    assert not any(error.code == "invalid-id" for error in errors)


def test_unknown_relationship_reference_is_rejected() -> None:
    document = source()
    document["relationships"][0]["source"] = "does-not-exist"
    errors = validate_document(document, load_schema(DEFAULT_SCHEMA))
    assert any(error.code == "unknown-reference" for error in errors)


def test_unknown_affordance_object_is_rejected() -> None:
    document = source()
    document["affordances"][0]["objects"].append("does-not-exist")
    errors = validate_document(document, load_schema(DEFAULT_SCHEMA))
    assert any(error.code == "unknown-reference" for error in errors)


def test_read_yaml_directory_input_raises_structured_error(tmp_path: Path) -> None:
    directory = tmp_path / "data"
    directory.mkdir()
    with pytest.raises(OntologyError) as excinfo:
        read_yaml(directory)
    assert excinfo.value.code == "unreadable-input"


def test_read_json_directory_input_raises_structured_error(tmp_path: Path) -> None:
    directory = tmp_path / "data"
    directory.mkdir()
    with pytest.raises(OntologyError) as excinfo:
        read_json(directory)
    assert excinfo.value.code == "unreadable-input"


def test_read_yaml_binary_input_raises_structured_error(tmp_path: Path) -> None:
    binary = tmp_path / "binary.yaml"
    binary.write_bytes(b"\x00\x01\x02\xff\xfe")
    with pytest.raises(OntologyError) as excinfo:
        read_yaml(binary)
    assert excinfo.value.code in {"unreadable-input", "yaml-parse"}


def test_read_json_binary_input_raises_structured_error(tmp_path: Path) -> None:
    binary = tmp_path / "binary.json"
    binary.write_bytes(b"\x00\x01\x02\xff\xfe")
    with pytest.raises(OntologyError) as excinfo:
        read_json(binary)
    assert excinfo.value.code in {"unreadable-input", "json-parse"}


@pytest.mark.skipif(
    hasattr(os, "geteuid") and os.geteuid() == 0,
    reason="root can read files without the read permission",
)
def test_read_yaml_unreadable_file_raises_structured_error(tmp_path: Path) -> None:
    locked = tmp_path / "locked.yaml"
    locked.write_text("schema_version: '1.0.0'\n", encoding="utf-8")
    locked.chmod(0o000)
    try:
        with pytest.raises(OntologyError) as excinfo:
            read_yaml(locked)
        assert excinfo.value.code == "unreadable-input"
    finally:
        locked.chmod(0o644)
