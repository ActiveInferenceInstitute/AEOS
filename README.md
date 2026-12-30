# Active Entity Ontology for Science (AEOS)

AEOS is a portable ontology for modeling active and informational entities,
their roles, affordances, states, and interaction motifs in scientific
ecosystems. The repository is designed to be forked, edited, validated, and
consumed without access to an external application.

## Contents

- [Canonical surfaces](#canonical-surfaces)
- [Related surfaces](#related-surfaces)
- [Status](#status)
- [Quick start](#quick-start)
- [Contributing](#contributing)
- [License and attribution](#license-and-attribution)
- [InstituteOS sidecar](#instituteos-sidecar)

## Canonical surfaces

| Path | Purpose |
| --- | --- |
| [`data/aeos.yaml`](data/aeos.yaml) | Canonical human-editable ontology source. |
| [`aeos.json`](aeos.json) | Deterministic machine-readable export. |
| [`schema/aeos.schema.json`](schema/aeos.schema.json) | Structural data contract. |
| [`releases.json`](releases.json) | Release and provenance manifest. |
| [`docs/`](docs/) | Model, data, fork, curation, and publication guidance. |
| [`docs/manuscript/`](docs/manuscript/README.md) | Maintained publication source and template render instructions. |
| [`paper/`](paper/) | Retained standalone and historical publication artifacts. |
| [`archive/`](archive/) | Preserved 2022/v2 source artifacts. |

Browse the [canonical ontology source](data/aeos.yaml) for the current AEOS definitions.
The published paper is [An Active Inference Ontology for Decentralized Science](https://doi.org/10.5281/zenodo.7484994).

## Related surfaces

- [GNN](https://github.com/ActiveInferenceInstitute/Generalized_Notation_Notation) —
  the Institute's notation and 25-step pipeline for specifying, validating,
  rendering, and executing active inference generative models; see its
  [integration guides](https://github.com/ActiveInferenceInstitute/Generalized_Notation_Notation/tree/fe5f9cc0d717e71e3855e0029843da4cc98ef3d4/docs/gnn/integration)
  and the [downstream adoption guide](https://github.com/ActiveInferenceInstitute/Generalized_Notation_Notation/blob/main/docs/gnn/integration/downstream_adoption.md)
  for repositories that consume the notation.
- [Active Inference Ontology](https://github.com/ActiveInferenceInstitute/Active_Inference_Ontology) —
  controlled vocabulary of active inference concepts with a generated GNN
  vocabulary bridge.
- [ATLAS](https://github.com/ActiveInferenceInstitute/ATLAS) — question-oriented
  discovery over entity, pattern, and typed-relationship graphs.
- [docs/reference/ecosystem.md](docs/reference/ecosystem.md) — the verified cross-reference: what
  overlaps with these surfaces, what does not, and what a real integration
  would require.

## Status

Active, released as v1.0.0. Once the locked project environment is installed,
validation, deterministic exports, reporting, diffing, tests, and release
checks can run offline. The ontology commands operate on local files. On a
cold cache, setup can download locked project dependencies.

The release checks use `soffice`, `pdfinfo`, and `pdftoppm` for page images and
`qpdf` and `pdftotext` for PDF verification. Missing tools fail the release
gate.

`./run.sh gnn` provisions a separate parser environment from
`.github/gnn-pin.json` and runs the reader that revision ships. This setup can
download the pinned GNN source and its dependencies. The
[GNN conformance guide](docs/gnn-conformance.md) records the pin, pointer, and
migration from the interim local reader.

## Quick start

Use Python 3.12 or newer and **uv 0.13.6**. Every `./run.sh` command checks
for that exact uv release, including `setup`. Follow the
[pinned installation instructions](docs/RUN_GUIDE.md#prerequisites) and
confirm the version before starting.

```bash
uv --version
./run.sh setup
./run.sh gate
```

`./run.sh` is the single gate entry point; with no argument it runs `fast`
(the suite without coverage instrumentation). Hosted `validate` calls `./run.sh ci-project`; dedicated `gnn-conformance` alone owns hosted GNN. Full local `gate` and `ci` retain GNN and shared project checks.
`./run.sh list` prints every arm; [`docs/RUN_GUIDE.md`](docs/RUN_GUIDE.md)
records their commands and CI mapping.

The environment comes from `uv.lock`. To call the CLI directly:

```bash
uv run aeos validate
uv run aeos build
uv run aeos report --format json
```

`pytest` runs with the coverage gate (`--cov=src --cov-fail-under=90`), so the
suite must stay at 90% or higher. The core commands are local and deterministic:

```bash
aeos validate --input data/aeos.yaml --schema schema/aeos.schema.json
aeos build --input data/aeos.yaml --output aeos.json
aeos build --check
aeos build --check --format json
aeos report --format json
aeos diff OLD.json NEW.json --format json
```

Use `--input`, `--output`, and `--schema` to work with a fork or a separate
ontology file. The validator checks structure, IDs, references, roles,
affordances, states, relationships, and motif steps. The export includes a
derived graph for downstream search and visualization. The same commands are
available as `python -m aeos ...`; see the [command-line
reference](docs/reference/cli.md) for all options, defaults, and exit codes.

## Contributing

Edit `data/aeos.yaml`, run the validation and test commands, review the JSON
diff, and document any release-level change in `releases.json`. The current
release entry records SHA-256 digests of its source and generated files; the
release gate verifies them, so regenerate and re-record the digests whenever a
listed artifact changes. See
[`docs/guides/forking.md`](docs/guides/forking.md), [`docs/reference/data-contract.md`](docs/reference/data-contract.md),
[`docs/guides/contributing.md`](docs/guides/contributing.md), [`docs/reference/model.md`](docs/reference/model.md),
[`docs/reference/ecosystem.md`](docs/reference/ecosystem.md), and [`docs/guides/publication.md`](docs/guides/publication.md).
The complete local gate is `./run.sh ci`; hosted `validate` uses `ci-project` without repeating its dedicated GNN job. See
[`docs/guides/contributing.md`](docs/guides/contributing.md) for the required checks.

## License and attribution

Repository content is released under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
Please preserve the Active Inference Institute attribution, the ontology version,
and the source publication when redistributing or adapting AEOS.

## InstituteOS sidecar

This repository carries a committed [`.aii/`](.aii/README.md) sidecar with curated
InstituteOS metadata (`aii-sidecar/v1`): category, maturity, ecosystem relations,
key artifacts, provenance, and portable tasks. It is read by
InstituteOS tooling and
does not affect the project's build or runtime.

## Active Inference Skills

See the [repository skill bundle](skills/README.md) for portable procedures, their source revisions, and installation instructions.
