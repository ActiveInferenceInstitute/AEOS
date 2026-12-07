# AEOS Project Backlog

Status: Active (maintained)
Owner: Active Inference Institute (steward: Daniel Friedman)
Last reviewed: 2026-11-12 (GNN reader cutover, gate entry point, docs estate)

Review scope: deepest hostile red-team review of the full repository
(`src/`, `tests/`, `scripts/`, `docs/`, `paper/`, `data/`, `schema/`,
`.aii/`, and the release gate in `scripts/check_release.py`). Findings were
graded Minor / Medium / Major. All validated Minor, Medium, and Major
findings have now been implemented (see Completed/Closed).

## Gate entry point and documentation estate (2026-11-12)

Scope: one composable gate entry point, CI without repeated work, and the
documentation surfaces that record it. Measured arm wall times live in
[`docs/_generated/gate-metrics.md`](docs/_generated/gate-metrics.md), produced
by `./run.sh measure`.

- [x] **Single gate entry point.** `run.sh` defines `validate`, `build`,
  `lint`, `fast`, `test`, `docs`, `gnn`, `release`, `render`,
  `setup`, `lock`, `measure`, and the composite `compat`, `gate`, and `ci`
  arms. With no argument it selects `fast`; composite arms reuse the same
  command implementations, including the compatibility slice. (PR #8,
  `17e5e71`; extended by `c41e548` and `49ad17e`.)
- [x] **One locked environment.** `uv.lock` pins the runtime and test set, and
  every arm runs through `uv run --locked`, so an out-of-date lockfile fails
  the arm instead of resolving different packages; `--frozen` does not check
  freshness, so no arm uses it. `./run.sh lock` makes the same check without
  building an environment, and `tests/test_gate.py` pins the refusal against a
  bounded copy of the lockfile inputs. CI installs uv and one interpreter with
  the org's pinned `setup-python-uv` action. (PR #9, `c41e548`; the byte
  comparison of the lockfile is PR #10, `49ad17e`.)
- [x] **CI setup deduplicated.** `validate` (3.14, `./run.sh ci`) now owns
  both gate and release in one project environment. `compat` (3.11) and
  `gnn-conformance` (3.12) intentionally retain distinct runtime contracts.
  The separate `release-checks` job and its repeated setup are removed.
  (PR #10, `49ad17e`.)
- [x] **GNN conformance in one implementation.** The inline workflow Python
  moved to `scripts/check_gnn.py`, which validated the pin, its pointer, and
  the documents that restated it, and ran the pinned parser conformance under
  `--parser`. That local reader was the interim state; see the GNN–FEP cutover
  below.
- [x] **GNN–FEP cutover to the shipped reader.** `scripts/check_gnn.py` is
  deleted. The pin advances from `v5.0.3`
  (`8f293d9ba810e6eda5c09842d9c7ed9ffa5f92c1`) to `v5.1.0`
  (`75c834bd8519dc7b5adc4d24f16bf393cfd1ecdf`), the release that ships
  `src/gnn/importers.py`, and `./run.sh gnn` provisions that revision in
  `.venv-gnn` and runs
  `python -m gnn.importers check --repo . --require-pointer --workflow
  .github/workflows/aeos.yml --job gnn-conformance`. The `gnn-parser` arm is
  gone: parsing specifications is the reader's step. See
  `docs/gnn-conformance.md`. Merged as `a7e9d28` (PR #11); `./run.sh gnn`
  reports `verdict: ok` with one expected `spec-absent` warning.
- [x] **Documentation gate.** `scripts/check_docs.py` resolves every relative
  link and in-page anchor in the tracked Markdown and keeps
  `docs/documentation-index.md` in step with `docs/`. There is no published
  documentation site, so no site build applies.
- [x] **Generated before/after metrics.** The producer records every
  substantive arm, composite and default invocation, with baseline failures
  retained. JSON/Markdown, test count and arm coverage are checked together.
- [x] **Offline lock regression repaired.** The stale-lock test checks
  refusal and unchanged lock bytes, not uv's cache-dependent error wording.
- [x] **Documentation refresh.** Added `docs/RUN_GUIDE.md`,
  `docs/gnn-conformance.md`, `docs/documentation-index.md`, and
  `docs/_generated/`; updated the hub, `README.md`, `AGENTS.md`,
  `docs/guides/contributing.md`, `docs/guides/forking.md`, and the `scripts/`, `src/`, and
  `tests/` folder guides. `.aii/` is unchanged: its declared task commands and
  `docs` list still match the sidecar renderer that produced
  `.aii/docs/INTEGRATION.md`.

### Open after this pass

- [x] **Re-measure the GNN overlap at the current pin.** Done 2026-12-06 at
  `v6.0.0` (`574a43ed`): the pinned `src/gnn/ontology/act_inf_ontology_terms.json`
  is byte-identical to `v5.0.3`, and 0 of 71 AEOS records match its 64 labels
  under the documented rule; `docs/reference/ecosystem.md` names the new revision.
  Original item: `docs/reference/ecosystem.md`
  records 0 of 71 AEOS labels matching GNN's 64 declared annotation labels at
  `v5.0.3` (`8f293d9`) and says those rows have not been re-measured at the
  current pin. The pin is now `v5.1.0` (`75c834bd`); the pinned revision's
  `docs/gnn/advanced/ontology_system.md` still declares 64 labels, but the label
  set itself has not been compared. Next action: apply the documented
  normalization rule to the pinned vocabulary copy and update the revision
  column. Owner: this repository's maintainer. Blocker: none in the
  repository; it needs network access to the pinned revision.
- **Refresh the measured gate record for the cutover.**
  `docs/_generated/gate-metrics.md` was sampled at `b5e1570`, before the reader
  cutover, so its `gnn`, `gate`, and `ci` rows describe the deleted
  `scripts/check_gnn.py` arm (`gnn`: 0.57 s) rather than the pinned importer.
  `./run.sh measure` rewrites the record from the current `run.sh`;
  `./run.sh docs` only checks that the record is self-consistent, so it does not
  catch this drift. Owner: this repository's maintainer. Blocker: none; the
  `gnn` step needs network access to provision `.venv-gnn`.

## Known caveats and environment prerequisites (pass 3, 2026-11-11)

Documentation-completeness pass. No open documentation gap was found: the
`docs/` tree, `README.md`, and `AGENTS.md` already match the code, data, and
artifacts, and folder guides now exist for `scripts/`, `src/`, and `tests/`.
Three items are recorded here because they cannot be fixed inside this
repository:

- **No GNN specification to validate.** The reader shipped by the pinned
  revision reports `spec-absent` as a warning because this repository carries
  no `*.gnn.md` file. The pin and the pointer still pass, and the arm claims
  nothing about a model. A specification added later under the same pin is
  validated by the same arm, with no second gate. The former
  `GNNTypeChecker().validate_gnn_files(...)` warning-sentinel caveat belonged to
  the deleted `--parser` path and no longer applies; see
  `docs/gnn-conformance.md`.
- **Local rendering tools.** `python scripts/check_release.py` and
  `python scripts/render_artifacts.py` need `soffice` (LibreOffice), `qpdf`,
  `pdftotext`, `pdfinfo`, and `pdftoppm`. A bare environment without them fails
  those two arms instead of skipping checks; the workflow installs them
  (`.github/workflows/aeos.yml`). On the development host all five are present
  and `./run.sh release` passes.
- **Hosted CI cannot be observed.** GitHub Actions is locked for the
  organization, so no workflow run is evidence. Run `43258159526` on `main` at
  `a7e9d28` failed in 2–3 s with "The job was not started because your account
  is locked due to a billing issue", and the five most recent runs in
  `gh run list -L 5` all fail in under 10 s. Treat the workflow files as the
  contract and `./run.sh` as the proof; nothing in this backlog is closed on a
  hosted-run badge, and a red `AEOS validation` badge on `main` reflects the
  lock, not this code.

## GNN alignment and gate repair (2026-11-01)

Scope: audit of the canonical source → deterministic export → schema →
releases chain, the lint and release gates, release provenance, and the
cross-reference to the GNN and ontology vocabulary surfaces.

- [x] **Lint gate repaired (CI was red on `main` since 2026-08-01).**
  `ruff check src tests scripts` passes again: the shebang scripts are
  executable, the unused `noqa` directives and unused unpacked variable are
  gone, the sidecar parse catches `OSError`/`yaml.YAMLError` instead of
  `Exception`, and the test imports are sorted.
- [x] **Maintained PDF re-linearized across qpdf generations.**
  `qpdf --check paper/aeos-local.pdf` reported "incorrect object count in
  outline hint table" for the committed file under qpdf 12.4.2 and, after a
  plain re-linearization, under the qpdf 11.9.0 the release-checks job
  installs. The file is now written with
  `qpdf --object-streams=disable --linearize`, which qpdf 11.9.0 and 12.4.2
  both report clean; extracted text and rendered pages are byte-identical to
  the previous file, and `paper/README.md` and `docs/guides/publication.md` record
  the command and the reason.
- [x] **Release provenance bound to bytes.** `releases.json` records SHA-256
  digests for every current-release file plus the date taken, and
  `scripts/check_release.py` fails on a missing, edited, or unrecorded file;
  three regression tests cover the oracle.
- [x] **Ecosystem cross-reference added.** `docs/reference/ecosystem.md` records the
  verified overlap with ontology release v5 (2 of 71 AEOS labels by
  normalized label) and with GNN's 64 declared annotation labels (0 of 71),
  and states that no identifiers are shared or mapped. The GNN rows were
  measured at the then-current `v5.0.3`; re-measuring at `v5.1.0` is the open
  item in the 2026-11-12 section above. The sidecar's ontology
  relation note now records the same verified fact instead of an unsupported
  claim.
- [x] **Agent guide added.** Root `AGENTS.md` documents the surfaces, ground
  rules, gates, and ecosystem boundaries; the sidecar already declared the
  file, which previously did not exist.
- [x] **CI and metadata currency.** The workflow uses `actions/checkout@v7`
  and `actions/setup-python@v7`, adds least-privilege permissions and a
  Python 3.11/3.14 matrix, and `requires-python` is `>=3.11` (Python 3.10
  reached end of life on 2026-10-31). The test extra moves to
  `pytest>=9,<10`, `pytest-cov>=7,<8`, `ruff>=0.17,<1`.

Open items after this pass: none in these areas. The rendering checks still
require the LibreOffice, qpdf, and poppler binaries; they are installed on the
development host, and the workflow installs them.

## Docs-deep review (2026-08-02)

Scope: full documentation pass over `README.md`, `docs/`, `paper/`,
`archive/2022-v2/`, `.aii/`, and the CI workflow; every claim checked
against the actual code, data, and artifacts. Severity definitions: Minor =
typo, broken link, formatting; Medium = stale section rewrite, doc
restructure, added missing guide; Major = large doc system overhaul or
cross-cutting refactor.

### Minor

- [x] **MIN-1 — README quick start omits the Python requirement
  (completed).** `README.md` now states "Requires Python 3.11 or newer",
  matching `requires-python = ">=3.11"` in `pyproject.toml`. The line read
  3.10 when this item closed; `requires-python` moved to 3.11 in `57f1b2c`
  and `README.md` followed in `728ab85`.
- [x] **MIN-2 — README did not cross-link the full docs set (completed).**
  The Contributing section now links `docs/reference/model.md` and
  `docs/guides/publication.md` alongside the existing fork/data/contributing docs.
- [x] **MIN-3 — docs index omitted the CLI reference and paper notes
  (completed).** `docs/README.md` now lists the CLI reference and points to
  `paper/README.md`.

### Medium

- [x] **MED-1 — No CLI reference existed (completed).** Added
  `docs/reference/cli.md`: every command (`validate`, `build`, `report`, `diff`),
  option, default, exit code, and JSON payload, verified against
  `src/aeos/cli.py` and `src/aeos/core.py` and the live `--help` output.
- [x] **MED-2 — No CITATION.cff for GitHub citation support (completed).**
  Added `CITATION.cff` (v1.2.0) with title, entity author, DOI, license,
  version, and release date, all taken from repository metadata
  (`releases.json`, `pyproject.toml`, `data/aeos.yaml`).

### Major

- [x] **MAJ-1 — No major docs overhaul required (resolved by review).** The
  documentation set is coherent, accurate, and well cross-linked after the
  earlier red-team pass; no large restructure or new docs system is
  warranted. This is recorded rather than deferred because the review found
  no outstanding major item to scope.

### Open / deferred

- None. All scoped items from this pass are implemented; see the completed
  entries above and `REVIEW_LOG_2026-08-02.md` for the full audit trail.

## Completed / Closed — implemented (2026-08-01)

- [x] **MAJ-1 — Paper-export freshness is verified against its source
  (Major, resolved).** Added a `check_paper_freshness` oracle to
  `scripts/check_release.py` so the release gate no longer quietly certifies a
  stale maintained paper as current. It asserts that every maintained
  `paper/aeos-local.*` export contains every current `#`/`##` heading and
  identity token from `paper/aeos.md`, and that `paper/aeos-2022-v2.pdf`
  remains content-faithful to the archived 2022/v2 source PDF (extracted-text
  equality). See `scripts/check_release.py` and `tests/test_release_checks.py`,
  and the notes in `docs/guides/publication.md` / `paper/README.md`.
- [x] **Coverage gate enforced (MEDIUM).** Added `pytest-cov` to the `test`
  extra and `--cov=src --cov-fail-under=90` to pytest `addopts`, then raised
  aggregate coverage from 84% to 97% by adding real (no-`mock`) tests for the
  CLI text/json/diff/error paths, core loader and semantic error branches, and
  the `python -m aeos` / `python -m aeos.cli` entrypoints. See
  `pyproject.toml`, `tests/test_core.py`, `tests/test_cli.py`.
- [x] **Release gate no longer forbids the project backlog (MEDIUM).** Root
  `TODO.md` and the generated `aeos.json` export are exempt from the
  `check_release.py` authored-prose term scan via the new
  `ACTIVE_TEXT_EXEMPT_PATHS`, so the standard backlog file and the machine
  export cannot trip the gate. See `scripts/check_release.py`.
- [x] **Removed dead `labels` dict** in source graph construction (MINOR). See
  `src/aeos/core.py` (`graph_for`).
- [x] **Fixed `paper/README.md` factual drift** "2022/v3" -> "2022/v2" (MINOR).
- [x] **Added subprocess timeouts** to release checks (`check_pdfs`,
  `check_pdf_text`, `check_archive_pdfs`) so a hung external tool cannot hang
  the gate (MINOR). See `scripts/check_release.py`.
- [x] **Documented the coverage gate** in `README.md` and
  `docs/guides/contributing.md` (MINOR).

## Notes

- Verified on 2026-11-12: `./run.sh ci` passes end to end (68 tests, 97.13%
  coverage, 25.67 s) with `soffice`, `qpdf`, `pdftotext`, `pdfinfo`, and
  `pdftoppm` installed, so the release gate runs every check rather than
  failing on a missing tool.
- The deep review found no remaining open findings; the sole Major
  (paper-freshness) and all Minor/Medium items have been implemented and are
  recorded above.
