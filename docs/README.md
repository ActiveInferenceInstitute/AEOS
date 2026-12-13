# AEOS Documentation

Hub for everything outside the code. Start with the [documentation
index](documentation-index.md) for a flat list, or go straight to a page below.

**Quick reference:** [Documentation index](documentation-index.md) |
[Gate and CI run guide](RUN_GUIDE.md) | [Generated gate metrics](_generated/gate-metrics.md) |
[GNN conformance](gnn-conformance.md)

| Document | Use it for |
| --- | --- |
| [Model](reference/model.md) | The conceptual entities, states, roles, affordances, and motifs. |
| [Data contract](reference/data-contract.md) | Source fields, IDs, references, and export stability. |
| [CLI reference](reference/cli.md) | Every command, option, default, exit code, and JSON payload. |
| [Forking](guides/forking.md) | Creating an independent, validated AEOS derivative. |
| [Contributing](guides/contributing.md) | Curation, review, validation, and release steps. |
| [Gate and CI run guide](RUN_GUIDE.md) | Fast default, explicit full gates, shared CI environment and local acceptance. |
| [Publication](guides/publication.md) | Source paper, archived artifacts, and rendering rules. |
| [Ecosystem cross-reference](reference/ecosystem.md) | How AEOS relates to GNN, the Active Inference Ontology, and ATLAS; verified overlaps only. |
| [GNN conformance](gnn-conformance.md) | The importer pin, the `.github/GNN.md` pointer, and the arm that runs the pinned reader. |
| [Documentation index](documentation-index.md) | The flat index of long-lived documents. |
| [Generated metrics](_generated/gate-metrics.md) | Scripted before/after arm wall times, results, collected tests and coverage. |

Measured facts live in one place: [`_generated/`](_generated/README.md). Guides
link it instead of repeating a count or a duration, and its files come from a
script rather than an edit.

The [tracked ontology source](../data/aeos.yaml) is authoritative for repository
builds. The [archived DOI](https://doi.org/10.5281/zenodo.7484994) identifies the
published paper. See the [rendering notes](../paper/README.md) and the
[release and accessibility script guide](../scripts/README.md).

## Manuscript

[Paper source and template render instructions](manuscript/README.md).

## Which ontology edition defines this entity?

Find an entity in the [maintained ontology description](manuscript/01_aeos.md), then
use the [edition record](manuscript/README.md) to distinguish the current export from
the archived paper. Follow a relation by its endpoint identifiers. A matching display
label alone cannot establish that the same entity was retained.
