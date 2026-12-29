# Gate and CI run guide

`./run.sh` is the single entry point. With no argument it runs `fast`, the
existing full test selection without coverage instrumentation. `gate` explicitly
runs the coverage-enforced development gate; `ci` adds the release checks.
Commands are implemented once in the runner, including the compatibility slice.
There is no configured static type checker, so there is no types arm.

The project environment comes from `uv.lock`. Project commands use
`uv run --locked --extra test`; a stale lock fails instead of silently resolving
a new environment. After changing dependencies, refresh with `uv lock` in the
same change. `lock` checks freshness without installing packages.

```bash
./run.sh setup         # install the locked project environment
./run.sh               # default: fast tests, no coverage instrumentation
./run.sh ci-project    # hosted validate: shared project checks plus release, no duplicate GNN
./run.sh compat        # supported Python floor in a separate environment
./run.sh gnn           # pin, pointer and specs via the pinned reader; network required
./run.sh list          # all runnable arms
```

## Prerequisites

| Tool | Needed by | Notes |
| --- | --- | --- |
| `uv` 0.13.6 (the exact release the gate tests) | every arm | The gate refuses any other uv version before running; `UV_GATE_VERSION` in `run.sh` holds the tested release. The workflow installs it through the pinned setup action. |
| Python 3.12 or newer | project arms | The project declares `requires-python = ">=3.12"`. |
| Python 3.12 by default | `gnn` | The pinned parser requires `>=3.12,<3.15`. `GNN_PYTHON` selects its own `.venv-gnn` interpreter. |
| Python 3.14 or newer | [Template manuscript render](manuscript/README.md) | The pinned template has its own Python requirement. |
| Network access | initial setup, `gnn` | Project arms are offline after setup; `.venv-gnn` is provisioned from the revision the pin names, which needs network. |
| `soffice` (LibreOffice), `pdfinfo`, `pdftoppm` | `release`, `render` | Generate and count page images from the maintained PDF and DOCX artifacts. |
| `qpdf`, `pdftotext` | `release` | Validate PDF structure and published text. |

To install the exact [uv](https://docs.astral.sh/uv/) release in a separate
tooling environment, run these commands in the shell you will use for the gate.
Keep that environment separate from the project’s `.venv`, which `setup` manages.

```bash
python3 -m venv "$HOME/.venvs/aeos-tools"
"$HOME/.venvs/aeos-tools/bin/python" -m pip install 'uv==0.13.6'
export PATH="$HOME/.venvs/aeos-tools/bin:$PATH"
uv --version
```

Before any arm runs, `./run.sh` checks `uv` and exits with a distinct code:
`127` when no `uv` is on `PATH`, `3` when `uv --version` fails or prints no
version (its output is shown on stderr), and `2` when a different version is
found.

## Arms

| Arm | Command or composition | Notes |
| --- | --- | --- |
| `setup` | `uv sync --locked --extra test` | Reuses an existing environment. |
| `lock` | `uv lock --check` | Refuses a stale project/lock pair without rewriting the lock. |
| `validate` | `aeos validate --format json` | Schema and semantic validation. |
| `build` | `aeos build --check` | Deterministic export freshness; does not rewrite the export. |
| `lint` | `ruff check src tests scripts` | One lint implementation. |
| `fast` | `pytest -q --no-cov` | Default; same test selection as `test`, without coverage. |
| `test` | `pytest` | Coverage instrumentation and the configured coverage threshold. |
| `docs` | `python scripts/check_docs.py`, then `python scripts/gate_metrics.py --check` | Relative links, anchors, flat-index completeness and generated-metrics consistency. |
| `gnn` | `python -m gnn.importers check --repo . --require-pointer --workflow .github/workflows/aeos.yml --job gnn-conformance` in `.venv-gnn` | Provisions the pinned parser revision first, then runs the reader that revision ships; see [GNN conformance](gnn-conformance.md). |
| `release` | `python scripts/check_release.py` | Release, ontology, digest, archive, accessibility, freshness and rendering checks. |
| `render` | `python scripts/render_artifacts.py` | Page images under ignored `qa/rendered/`; does not regenerate publication binaries. |
| `compat` | `lock`, `validate`, `build`, `fast` | Calls the same arm functions with `.venv-compat` and Python 3.12 (`COMPAT_PYTHON` overrides). |
| `gate` | Shared project gate plus `gnn` | Full local development gate retains GNN. |
| `ci` | Full local gate plus `release` | Full local qualification retains GNN. |
| `ci-project` | Shared project checks plus `release`, excluding GNN | Hosted `validate`; dedicated `gnn-conformance` alone owns hosted GNN. |
| `measure` | `python scripts/gate_metrics.py --measure` | Single sample of every substantive arm and the default invocation; not recursively itself. |

`help` and `list` are discovery commands, not gates. The measurement producer
accepts `--baseline PATH` to retain an earlier JSON snapshot and `--output-dir
PATH` to write evidence outside the source tree. `--record PATH` renders an
already measured snapshot without rerunning its arms. All commands above are
owned by `run.sh`, not repeated in workflow shell blocks.

## CI jobs

**Hosted CI is currently unavailable.** GitHub Actions is turned off for the
ActiveInferenceInstitute organization, so these jobs do not run and a hosted
run is not evidence. The evidence for a change is a local `./run.sh ci` (or
`./run.sh gate` when the release tools are absent). The table stays as the
contract for when hosted CI returns.

Each job uses
`ActiveInferenceInstitute/.github/.github/actions/setup-python-uv@7159e67315330aac8e414aebae0ad1e999a41448`.

| Job key | Display name | Arm | Interpreter |
| --- | --- | --- | --- |
| `validate` | `validate` | `./run.sh ci-project` | 3.14 |
| `compat` | `compat` | `./run.sh compat` | 3.12 |
| `gnn-conformance` | `gnn conformance (pinned)` | `./run.sh gnn` | 3.12 |

The former separate `release-checks` job is folded into `validate`. Its artifact
validators (`libreoffice`, `poppler-utils`, `qpdf`) are installed there, and gate
and release reuse the same interpreter, lock and project environment. The other
jobs intentionally exercise different interpreter/package contracts; no job
repeats lint or the coverage-enforced suite. The standalone release arm retains
its own ontology integrity checks so it remains independently runnable.

GitHub Actions is organization billing-locked for this estate pass. Local runs
are the acceptance gate; neither this guide nor a PR claims hosted CI passed.

## Measured wall times

Generated v3 metrics separate current evidence from complete retained v2 observations. Content, membership, command/environment identity and runner implementation bind current observations; HEAD is descriptive, host Python names the measurement driver, and generated outputs do not fingerprint themselves.

`--record PATH --historical --output-dir PATH` preserves old observations without executing or promoting them. `ci-project` can be explicitly null/unmeasured. Actual current measurements require final source/docs plus all admitted tools/network/runtime; missing evidence and failures are not speedups. See [the generated evidence contract](_generated/README.md).

### Publishing a measurement

A *current* observation binds the content of the whole tree, so it stays valid
only until the next commit: after that `./run.sh docs` reports source drift.
Publish routine measurements as **historical** observations instead:

```bash
# 1. Commit the change you want to measure; start from a clean tree.
out="$(mktemp -d)"
# 2. Measure every arm, writing the snapshot outside docs/_generated/.
python scripts/gate_metrics.py --measure --output-dir "$out"
# 3. Append it to the tracked history without relabelling it as current.
python scripts/gate_metrics.py --record "$out/gate-metrics.json" --historical
# 4. Confirm the docs gate still passes, then commit docs/_generated/gate-metrics.{json,md}.
./run.sh docs
```

Keep a current observation (step 2 with the default output directory) only on
a release commit that nothing else will follow before the tag.
