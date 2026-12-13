# Active Entity Ontology for Science (AEOS)

**Daniel Ari Friedman**

Active Inference Institute

The [maintained Markdown source](01_aeos.md) describes the AEOS ontology,
its explicit model of scientific entities, and reproducible use of the
versioned source and export. The published 2022/v2 paper remains identified
by [DOI 10.5281/zenodo.7484994](https://doi.org/10.5281/zenodo.7484994).
The [publication artifact notes](../../paper/README.md) describe the historical
files and the retained standalone exports. The [documentation hub](../README.md)
links to the operating guides.

The author and affiliation in [config.yaml](config.yaml) must match the front
matter in the Markdown source. The release gate checks both sources against
the visible opening and creator metadata of each [standalone edition](../../paper/README.md).

## Reading the opening figures

The cover follows the two funding sequences in [the ontology export](../../aeos.json). The graphical abstracts decode the centralized publishing
example and compare ordered step counts across all areas. Both the combined and
standalone readers use the same opening artwork.

The [drawing script](../../scripts/manuscript_art.py) checks the
[figure registry](./figures/figure_registry.json) and stages the
three original illustrations in the disposable checkout. Run the same script
with `--draw` in the pinned template environment to rebuild the artwork
after reviewing changes. Inspect the images, source hashes, captions and
alternative text before accepting a new registry.

## Render and validate

Run from a disposable checkout of this repository with Git, uv, a supported Python,
Pandoc, XeLaTeX, latexmk, and the [template TeX dependencies](https://github.com/docxology/template/blob/87704feae0a4490ef7dad9c931d268e8c30273c2/docs/guides/startup-and-setup.md).
The [pinned renderer](https://github.com/docxology/template/tree/87704feae0a4490ef7dad9c931d268e8c30273c2)
discovers this `docs/manuscript/` and writes reports under `output/`.

```bash
source_checkout="$(pwd -P)"
project="$(basename "$source_checkout")"
renderer_checkout="$(mktemp -d)/template"
git clone https://github.com/docxology/template.git "$renderer_checkout"
git -C "$renderer_checkout" checkout --detach 87704feae0a4490ef7dad9c931d268e8c30273c2
cd "$renderer_checkout"
uv sync --locked --no-default-groups
mkdir -p projects/working
ln -s "$source_checkout" "projects/working/$project"
uv run --no-sync python "$source_checkout/scripts/manuscript_art.py"
uv run --no-sync python scripts/pipeline/stage_03_render.py --project "working/$project"
uv run --no-sync python scripts/pipeline/stage_04_validate.py --project "working/$project"
```

Review `output/pdf/<project>_combined.pdf`, the combined HTML under
`output/web/`, and the verdict and provenance under `output/reports/`.
The renderer's output is derived from these sources.
