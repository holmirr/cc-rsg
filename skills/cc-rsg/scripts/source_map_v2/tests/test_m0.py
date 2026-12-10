"""Acceptance tests for the JavaScript/TypeScript source-map schema and pipeline.

Run from the scripts/ directory:
    python3 -m pytest source_map_v2/tests/test_m0.py -q
"""

from __future__ import annotations

import json

import pytest

from source_map_v2 import SCHEMA_VERSION, build_source_map
from source_map_v2 import extractors, taxonomy
from source_map_v2.model import SourceMap, SourceUnit


# --------------------------------------------------------------------------
# Constitution (taxonomy)
# --------------------------------------------------------------------------

def test_every_role_maps_to_a_universal_table():
    for role in taxonomy.ROLES:
        assert taxonomy.table_for_role(role) in taxonomy.UNIVERSAL_TABLES


def test_register_kind_binds_role_and_tier():
    taxonomy.register_kind("test_widget", "schema", "micro")
    assert taxonomy.role_for_kind("test_widget") == "schema"
    assert taxonomy.tier_for_kind("test_widget") == "micro"


def test_register_kind_rejects_unknown_role_and_tier():
    with pytest.raises(taxonomy.TaxonomyError):
        taxonomy.register_kind("bad_role_kind", "not_a_role")
    with pytest.raises(taxonomy.TaxonomyError):
        taxonomy.register_kind("bad_tier_kind", "class", "nano")


def test_register_kind_refuses_conflicting_rebind():
    taxonomy.register_kind("stable_kind", "class")
    taxonomy.register_kind("stable_kind", "class")  # idempotent ok
    with pytest.raises(taxonomy.TaxonomyError):
        taxonomy.register_kind("stable_kind", "endpoint")


# --------------------------------------------------------------------------
# Schema 0.2.0 (model)
# --------------------------------------------------------------------------

def test_unit_to_dict_carries_table_and_endpoint():
    u = SourceUnit(
        id="SRC-0001", path="a/api.js", line_range=(10, 20), language="javascript",
        role="endpoint", kind="express_route", name="create", tier="middle",
        framework="express", endpoint={"method": "POST", "path": "/x"},
    )
    u.validate()
    d = u.to_dict()
    assert d["table"] == taxonomy.TABLE_ACTIONS
    assert d["endpoint"] == {"method": "POST", "path": "/x"}
    assert d["framework"] == "express"
    assert d["line_range"] == [10, 20]


def test_endpoint_metadata_only_on_endpoint_role():
    bad = SourceUnit(
        id="SRC-0002", path="a.js", line_range=(1, 2), language="javascript",
        role="class", kind="ts_class", name="X", endpoint={"method": "GET", "path": "/"},
    )
    with pytest.raises(taxonomy.TaxonomyError):
        bad.validate()


def test_sourcemap_stats_and_schema_version():
    sm = SourceMap(target_root="demo")
    sm.units = [
        SourceUnit("SRC-0001", "a.js", (1, 2), "javascript", "class", "ts_class", "A"),
        SourceUnit("SRC-0002", "a.js", (3, 9), "javascript", "endpoint", "express_route", "f",
                   endpoint={"method": "GET", "path": "/"}),
        SourceUnit("SRC-0003", "b.ts", (1, 1), "typescript", "schema", "ts_interface", "T"),
    ]
    sm.files_scanned = 2
    payload = sm.to_dict()
    assert payload["schema_version"] == SCHEMA_VERSION == "0.2.0"
    stats = payload["stats"]
    assert stats["units_total"] == 3
    assert stats["by_role"] == {"class": 1, "endpoint": 1, "schema": 1}
    assert stats["by_language"] == {"javascript": 2, "typescript": 1}
    # round-trips through JSON
    assert json.loads(json.dumps(payload))["stats"]["units_total"] == 3


# --------------------------------------------------------------------------
# Three-layer skeleton (pipeline)
# --------------------------------------------------------------------------

def _make_project(tmp_path):
    root = tmp_path / "proj"
    (root / "src").mkdir(parents=True)
    (root / "src" / "health.cjs").write_text(
        'function health(req, res) { res.send("ok"); }\napp.get("/health", health);\n',
        encoding="utf-8",
    )
    (root / "src" / "types.mts").write_text("export interface Health {}\n", encoding="utf-8")
    (root / "src" / "legacy.py").write_text("class Legacy: pass\n", encoding="utf-8")
    (root / "src" / "legacy.sql").write_text("CREATE TABLE legacy (id INT);\n", encoding="utf-8")
    (root / "src" / "README.txt").write_text("documentation\n", encoding="utf-8")
    (root / "package.json").write_text(json.dumps({"dependencies": {"express": "5"}}),
                                       encoding="utf-8")
    (root / "tsconfig.json").write_text("{}", encoding="utf-8")
    return root


def test_layer1_detects_framework_from_parent_package(tmp_path):
    root = _make_project(tmp_path)
    payload = build_source_map(root / "src").to_dict()
    assert payload["detected_frameworks"] == [{
        "lang": "typescript", "framework": "express", "confidence": "high",
        "evidence": "express in package.json dependencies",
    }]


def test_counts_only_javascript_and_typescript_sources(tmp_path):
    root = _make_project(tmp_path)
    payload = build_source_map(root / "src").to_dict()
    assert payload["stats"]["files_scanned"] == 2
    assert payload["stats"]["files_excluded"] == 3
    assert {u["language"] for u in payload["units"]} == {"javascript", "typescript"}


def test_missing_optional_parser_falls_back_with_warning(tmp_path, monkeypatch):
    monkeypatch.setattr(extractors, "get_extractor", lambda language: None)
    root = _make_project(tmp_path)
    payload = build_source_map(root / "src").to_dict()
    assert len(payload["warnings"]) == 2
    assert {u["kind"] for u in payload["units"]} == {"javascript_file", "typescript_file"}


@pytest.mark.skipif(
    extractors.get_extractor("javascript") is None,
    reason="tree-sitter (typescript grammar) not installed",
)
def test_registered_extractors_receive_framework_for_mixed_package(tmp_path):
    root = _make_project(tmp_path)
    payload = build_source_map(root / "src").to_dict()
    assert payload["warnings"] == []
    units = {u["name"]: u for u in payload["units"]}
    assert units["GET /health"]["language"] == "javascript"
    assert units["GET /health"]["framework"] == "express"
    assert units["Health"]["language"] == "typescript"
    assert units["Health"]["framework"] == "express"
