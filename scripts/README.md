# `scripts/` — gate, release, rendering, and accessibility helpers

Standalone maintenance scripts for AEOS. They are not part of the installable
`aeos` package; run them from the repository root, normally through
`./run.sh`, which supplies the locked environment.

| Script | Purpose | Needs |
| --- | --- | --- |
| [`check_release.py`](check_release.py) | Full release gate: validates the source and export, verifies the release manifest and SHA-256 digests, the sidecar, archive checksums, PDF/DOCX/HTML accessibility and paper freshness, and renders the maintained artifacts to page images. | `soffice` (LibreOffice), `qpdf`, `pdftotext`, `pdfinfo`, `pdftoppm` for the rendering/freshness checks; the rest run without them. |
| [`check_docs.py`](check_docs.py) | Documentation gate: resolves every relative link and in-page anchor in every Markdown file, and keeps `docs/documentation-index.md` in step with `docs/`. | Standard library only. |
| [`gate_metrics.py`](gate_metrics.py) | v3 current/history evidence with complete retained observations and input/command/environment identity. `--record --historical` preserves history without execution or promotion; current measurements require final inputs. | Existing measurement driver; all actual arm prerequisites for measurement. |
| [`manuscript_art.py`](manuscript_art.py) | Check the publishing and funding examples against the ontology and stage the registered figures for the [illustrated paper](../docs/manuscript/README.md). | Pinned template environment with Matplotlib and PyYAML. |
| [`render_standalone.py`](render_standalone.py) | Create the three current editions in a new directory, with a separate author and affiliation. See the [reproduction steps](../paper/README.md). | Pandoc, XeLaTeX and qpdf. |
| [`render_artifacts.py`](render_artifacts.py) | Renders every maintained PDF and DOCX page to PNG for manual inspection and asserts complete page coverage. | `soffice`, `pdftoppm`. |
| [`add_docx_alt_text.py`](add_docx_alt_text.py) | Adds descriptive figure alt text and core document properties to a DOCX package without changing its visible content. | Python standard library only. |

The GNN pin, pointer and specification checks live upstream, in
`gnn.importers` as shipped by the revision `.github/gnn-pin.json` names;
`./run.sh gnn` provisions `.venv-gnn` and runs it.

Arms: `./run.sh docs`, `./run.sh gnn`, `./run.sh release`, `./run.sh render`,
and `./run.sh measure`. The release
script is also the `release-check` task in [`.aii/config.yaml`](../.aii/config.yaml)
and runs in hosted `validate` through `./run.sh ci-project`
([`.github/workflows/aeos.yml`](../.github/workflows/aeos.yml)); see
[`docs/RUN_GUIDE.md`](../docs/RUN_GUIDE.md) for every arm and the exact command
it runs.

Rendering validates inputs and output paths before mutation. Repository/input
overlaps, symlinks and unknown output contents are refused rather than removed.
New pages are staged before replacing renderer-owned page images; a custom
`--output-dir` is not permission to recursively delete caller-owned content.

`check_release.py` is the oracle for the digests recorded in
[`releases.json`](../releases.json): when a listed file changes, re-record its
digest in the same change or the gate fails.

See [`docs/guides/publication.md`](../docs/guides/publication.md) for the artifact rendering
rules and [`docs/guides/contributing.md`](../docs/guides/contributing.md) for the required
checks.
