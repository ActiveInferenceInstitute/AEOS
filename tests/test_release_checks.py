from __future__ import annotations

import base64
import hashlib
import json
import re
import shutil
import sys
import zipfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import check_release
import gate_metrics
import render_standalone

needs_pdftotext = pytest.mark.skipif(
    shutil.which("pdftotext") is None,
    reason="pdftotext is not available on this host",
)


@needs_pdftotext
def test_paper_freshness_passes_on_maintained_artifacts() -> None:
    failures: list[str] = []
    check_release.check_paper_freshness(failures)
    assert failures == []


def test_paper_freshness_detects_stale_html(tmp_path: Path) -> None:
    paper = tmp_path / "paper"
    paper.mkdir()
    source = tmp_path / "docs" / "manuscript" / "01_aeos.md"
    source.parent.mkdir(parents=True)
    source.write_text("# Title\n\n## Alpha\n\n## Beta\n\n", encoding="utf-8")
    (paper / "aeos-local.html").write_text(
        "<html><body><h1>Active Entity Ontology for Science (AEOS)</h1>"
        "<p>informational entity</p><p>10.5281/zenodo.7484994</p><h2>Alpha</h2></body></html>",
        encoding="utf-8",
    )
    failures: list[str] = []
    check_release.check_paper_freshness(failures, root=tmp_path)
    stale = [message for message in failures if "stale" in message]
    assert any("aeos-local.html" in message and "Beta" in message for message in stale)


def test_paper_headings_parses_source() -> None:
    headings = check_release._paper_headings(ROOT / "docs" / "manuscript" / "01_aeos.md")
    assert "Abstract" in headings
    assert "Interaction motifs" in headings


def test_normalize_collapses_whitespace_and_lowercases() -> None:
    assert check_release._normalize("  Active  Entity \n\tOntology  ") == "active entity ontology"


def test_release_digests_pass_on_current_tree() -> None:
    failures: list[str] = []
    check_release.check_release_digests(failures)
    assert failures == []


def test_release_digests_detect_edited_artifact(tmp_path: Path) -> None:
    data = tmp_path / "data"
    data.mkdir()
    artifact = data / "aeos.yaml"
    artifact.write_text('schema_version: "1.0.0"\n', encoding="utf-8")
    manifest = {
        "currentRelease": "v1.0.0",
        "releases": [
            {
                "version": "v1.0.0",
                "status": "current",
                "sourceFiles": ["data/aeos.yaml"],
                "generatedFiles": [],
                "digests": {
                    "algorithm": "sha256",
                    "recorded": "2026-11-01",
                    "files": {"data/aeos.yaml": hashlib.sha256(artifact.read_bytes()).hexdigest()},
                },
            }
        ],
    }
    (tmp_path / "releases.json").write_text(json.dumps(manifest), encoding="utf-8")

    failures: list[str] = []
    check_release.check_release_digests(failures, root=tmp_path)
    assert failures == []

    artifact.write_text('schema_version: "1.0.1"\n', encoding="utf-8")
    failures = []
    check_release.check_release_digests(failures, root=tmp_path)
    assert any("digest mismatch" in message and "data/aeos.yaml" in message for message in failures)


def test_release_digests_require_all_listed_files(tmp_path: Path) -> None:
    manifest = {
        "currentRelease": "v1.0.0",
        "releases": [
            {
                "version": "v1.0.0",
                "status": "current",
                "sourceFiles": ["data/aeos.yaml"],
                "generatedFiles": ["aeos.json"],
                "digests": {"algorithm": "sha256", "recorded": "2026-11-01", "files": {}},
            }
        ],
    }
    (tmp_path / "releases.json").write_text(json.dumps(manifest), encoding="utf-8")
    failures: list[str] = []
    check_release.check_release_digests(failures, root=tmp_path)
    assert any("omit listed files" in message for message in failures)


@needs_pdftotext
@pytest.mark.skipif(shutil.which("pdfinfo") is None, reason="Poppler pdfinfo is unavailable")
def test_maintained_creators_match_the_personal_byline() -> None:
    failures: list[str] = []
    check_release.check_local_credits(failures)
    assert failures == []


def test_author_and_affiliation_are_distinct_in_current_html_and_word(tmp_path: Path) -> None:
    for filename in ("config.yaml", "01_aeos.md"):
        source = Path("docs/manuscript") / filename
        (tmp_path / source).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / source, tmp_path / source)
    paper = tmp_path / "paper"
    paper.mkdir()
    for suffix in ("docx", "html"):
        filename = f"aeos-local.{suffix}"
        shutil.copyfile(ROOT / "paper" / filename, paper / filename)
    failures: list[str] = []
    check_release.check_local_credits(failures, root=tmp_path)
    assert len(failures) == 1 and "aeos-local.pdf" in failures[0]

    html = paper / "aeos-local.html"
    html.write_text(
        html.read_text(encoding="utf-8").replace(
            'content="Daniel Ari Friedman"', 'content="Active Inference Institute"'
        ),
        encoding="utf-8",
    )
    docx = paper / "aeos-local.docx"
    with zipfile.ZipFile(ROOT / "paper" / docx.name) as src, zipfile.ZipFile(docx, "w") as dest:
        for entry in src.infolist():
            body = src.read(entry)
            if entry.filename == "docProps/core.xml":
                body = body.replace(b"Daniel Ari Friedman", b"Active Inference Institute")
            dest.writestr(entry, body)
    failures.clear()
    check_release.check_local_credits(failures, root=tmp_path)
    assert any("aeos-local.docx" in issue and "creator" in issue for issue in failures)
    assert any("aeos-local.html" in issue and "creator" in issue for issue in failures)


def test_active_text_rejects_a_backlog_path_outside_a_measurement(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(check_release, "ROOT", tmp_path)
    metrics = tmp_path / "docs" / "_generated" / "gate-metrics.json"
    metrics.parent.mkdir(parents=True)
    task = "TO" + "DO"
    metrics.write_text(
        json.dumps({"path": task + ".md", "note": task}, indent=2),
        encoding="utf-8",
    )

    failures: list[str] = []
    check_release.check_active_text(failures)
    assert len(failures) == 2
    assert any("gate metrics JSON could not be scanned" in failure for failure in failures)
    assert any(f"prohibited authored term {task.lower()!r}" in failure for failure in failures)


def test_standalone_reader_binds_current_affiliation_and_paper_relative_links(tmp_path: Path) -> None:
    source = ROOT / "docs" / "manuscript" / "01_aeos.md"
    reader, _ = render_standalone.prepare_source(source)
    assert "*Affiliation* Active Inference Institute" in reader
    assert "](../docs/reference/data-contract.md)" in reader
    assert "10.5281/zenodo.7484994" in reader and "[@original]" not in reader
    with pytest.raises(FileExistsError):
        render_standalone.render(tmp_path)
    assert not list(tmp_path.iterdir())


def test_active_text_accepts_only_the_backlog_path_in_measured_input_bindings(tmp_path, monkeypatch):
    monkeypatch.setattr(check_release, "ROOT", tmp_path)
    backlog = "TO" + "DO.md"
    binding = {"files": [{"path": backlog, "sha256": "a" * 64, "mode": 420}]}
    binding["sha256"] = hashlib.sha256(json.dumps(binding, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    observation = {
        "schema": gate_metrics.OBSERVATION_SCHEMA,
        "measured_at": "2026-12-07T15:18:25+00:00",
        "source_revision": "a" * 40,
        "host": {"platform": "example", "python": "3.14", "uv": "example"},
        "input_binding": binding,
        "tests": {"collected": 1, "coverage_percent": 92},
        "arms": [{"name": arm, "seconds": 1, "status": "passed"} for arm in gate_metrics.MEASURED_ARMS],
    }
    inventory = {"schema": gate_metrics.SCHEMA, "current": gate_metrics.unmeasured(), "history": [observation]}
    report = tmp_path / "docs" / "_generated" / "gate-metrics.json"
    report.parent.mkdir(parents=True)
    report.write_text(json.dumps(inventory, indent=2), encoding="utf-8")

    failures: list[str] = []
    check_release.check_active_text(failures)
    assert failures == []

    report.write_text(json.dumps({**inventory, "unrelated": {"path": backlog}}, indent=2), encoding="utf-8")
    check_release.check_active_text(failures)
    assert len(failures) == 1 and failures[0].endswith("gate-metrics.json")

    (tmp_path / "authored.json").write_text(json.dumps(inventory, indent=2), encoding="utf-8")
    report.write_text(json.dumps({**inventory, "note": backlog}, indent=2), encoding="utf-8")
    failures.clear()
    check_release.check_active_text(failures)
    assert len(failures) == 2
    assert any(message.endswith("gate-metrics.json") for message in failures)
    assert any(message.endswith("authored.json") for message in failures)


def test_illustrated_opening_uses_the_registered_art_in_order() -> None:
    source = ROOT / "docs/manuscript/01_aeos.md"
    text, _ = render_standalone.prepare_source(source)
    registry = json.loads((source.parent / "figures/figure_registry.json").read_text())
    opening = text.split("# Publication note")[0]
    positions = []
    for figure in registry["figures"]:
        relative = "figures/" + figure["filename"]
        assert opening.count(relative) == 1
        assert figure["alt_text"] in opening
        positions.append(opening.index(relative))
    assert len(positions) == 3 and positions == sorted(positions)


def test_stale_cover_cannot_enter_the_current_editions(tmp_path: Path) -> None:
    paper = tmp_path / "manuscript"
    shutil.copytree(ROOT / "docs/manuscript", paper)
    (paper / "figures/cover.png").write_bytes(b"stale cover")
    with pytest.raises(ValueError, match="cover.png"):
        render_standalone.illustrated_opening(paper)

def test_local_word_and_html_embed_the_same_three_pngs() -> None:
    figures = ROOT / "docs/manuscript/figures"
    registered = json.loads((figures / "figure_registry.json").read_text())["figures"]
    expected = [r["png_sha256"] for r in registered]
    html = (ROOT / "paper/aeos-local.html").read_text(encoding="utf-8")
    payloads = re.findall(r'<img src="data:image/png;base64,([^"]+)"', html)
    assert [hashlib.sha256(base64.b64decode(s, validate=True)).hexdigest() for s in payloads] == expected
    with zipfile.ZipFile(ROOT / "paper/aeos-local.docx") as docx:
        media = [name for name in docx.namelist() if name.startswith("word/media/")]
        assert sorted(hashlib.sha256(docx.read(name)).hexdigest() for name in media) == sorted(expected)


def test_render_check_passes_a_symlink_free_output_dir(monkeypatch):
    calls = []

    class Done:
        returncode = 0
        stdout = ""
        stderr = ""

    def run(argv, **kwargs):
        calls.append(argv)
        return Done()

    monkeypatch.setattr(check_release.subprocess, "run", run)
    failures = []
    check_release.check_rendering(failures)

    assert failures == []
    output = Path(calls[0][calls[0].index("--output-dir") + 1])
    assert str(output) == str(output.resolve())


def test_illustration_registry_tracks_current_sources() -> None:
    registry = ROOT / "docs/manuscript/figures/figure_registry.json"
    figures = json.loads(registry.read_text(encoding="utf-8"))["figures"]
    expected = {
        name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
        for name in ("aeos.json", "scripts/manuscript_art.py")
    }
    assert figures
    for figure in figures:
        assert figure["source_sha256"] == expected, figure["filename"]
