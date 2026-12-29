# Forking AEOS

1. Fork or clone the repository. Follow the [toolchain instructions](../RUN_GUIDE.md#prerequisites)
   and install the locked environment with `./run.sh setup`.
2. Choose the fork's version, for example `1.0.1`. Set the same version in
   `data/aeos.yaml` (`ontology.version`), `pyproject.toml` (`project.version`)
   and `src/aeos/__init__.py` (`__version__`). Run `uv lock` with the pinned
   uv and review the project version change in `uv.lock` before running
   locked commands again.
3. Edit `data/aeos.yaml`. Keep IDs stable when the concept is unchanged. Add a
   new ID when the concept is materially different.
4. Validate the edited source, regenerate `aeos.json` with the CLI, then check
   the export. `./run.sh build` checks freshness only.

   ```bash
   ./run.sh validate
   uv run --locked --extra test aeos build --input data/aeos.yaml --output aeos.json
   ./run.sh build
   ```

5. Review the generated JSON with `git diff -- aeos.json`. In `releases.json`
   update the current entry's counts from the export. Set its `version`,
   `currentRelease` and `.aii/config.yaml`'s `provenance.current_release` to
   the same release tag (`v1.0.1` in this example). Keep the archived release
   and its checksums intact.
6. Follow [the figure workflow](../manuscript/README.md#reading-the-opening-figures).
   In the pinned template environment, run `python scripts/manuscript_art.py --draw`
   to rebuild the artwork. Review the illustrations, source hashes, captions
   and alternative text before accepting the updated figure registry.
   If the images change, rebuild and inspect the
   [standalone editions](../../paper/README.md#rendering-the-retained-standalone-exports).
7. Record your source, version, differences and attribution in the release
   manifest. Refresh the [release digests](contributing.md#release-record)
   from the final source and generated files, including the figure registry.
8. Install the [release prerequisites](../RUN_GUIDE.md#prerequisites), then
   run `./run.sh test` and `./run.sh release` in the fork.

The build does not call Superhuman Docs, GitHub, Zenodo, or any other network
service.
Forks may keep the interactive link as an upstream reference while maintaining
their own validated local data.

Redistributions must retain CC BY 4.0 attribution, the AEOS name, the source
release, and the DOI/publication citation where the paper is included.
