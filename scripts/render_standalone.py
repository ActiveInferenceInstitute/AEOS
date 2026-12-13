"""Render current AEOS readers in a new directory without touching release files."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import tempfile
import zipfile
from datetime import UTC, date, datetime
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]


def illustrated_opening(manuscript: Path) -> str:
    """Use the bound template images and captions with native print page breaks."""
    config = yaml.safe_load((manuscript / "config.yaml").read_text())["paper"]
    manifest = json.loads((manuscript / "figures/figure_registry.json").read_text())
    divider = (
        "```{=latex}\n\\newpage\n```\n\n"
        '```{=openxml}\n<w:p><w:r><w:br w:type="page"/></w:r></w:p>\n```'
    )
    pages = [("", config["cover"]["image"], config["cover"]["alt"])]
    for name in config["frontmatter"]:
        if not re.fullmatch(r"front_[a-z]+\.md", name):
            raise ValueError(f"Invalid graphical abstract path: {name}")
        heading, image = (manuscript / name).read_text().strip().split("\n\n")
        (caption, relative), = re.findall(r"!\[([^\]]+)\]\((figures/[a-z]+\.png)\)", image)
        pages.append((heading, relative, caption))
    opening = []
    for (heading, relative, alt), record in zip(pages, manifest["figures"], strict=True):
        if relative != "figures/" + record["filename"] or not re.fullmatch(r"figures/[a-z]+\.png", relative):
            raise ValueError(f"Invalid figure path: {relative}")
        if alt != record["alt_text"] or hashlib.sha256((manuscript / relative).read_bytes()).hexdigest() != record["png_sha256"]:
            raise ValueError(f"Review the registered figure and its description: {relative}")
        if heading:
            opening.append(heading)
        opening.append("```{=latex}\n\\begin{center}\n```")
        opening.append(f"![{alt}]({relative}){{width=5.5in}}")
        opening.append("```{=latex}\n\\end{center}\n```")
        if heading:
            opening.append(alt)
        opening.append(divider)
    return "\n\n".join(opening)


def prepare_source(source: Path) -> tuple[str, str]:
    """Keep the creator independent of the displayed affiliation and rebase local links."""
    _, header, body = source.read_text(encoding="utf-8").split("---\n", 2)
    metadata = yaml.safe_load(header)
    published = date.fromisoformat(str(metadata["date"]))
    timestamp = datetime.combine(published, datetime.min.time(), UTC).timestamp()

    def link(match: re.Match[str]) -> str:
        target = (source.parent / match[1]).resolve(strict=True)
        return f"](../{target.relative_to(ROOT).as_posix()})"

    body = re.sub(r"\]\((\.\./[^)]+)\)", link, body)
    # The standalone reader links the original DOI directly, without a bibliography.
    body = body.replace(" [@original]", "")
    opening = illustrated_opening(source.parent)
    text = f"---\n{header}---\n\n*Affiliation* {metadata['affiliation']}\n\n{opening}\n{body}"
    return text, str(int(timestamp))


def format_word(raw: Path, destination: Path) -> None:
    """Keep native text, links and metadata while removing the Office accent palette."""
    with zipfile.ZipFile(raw) as source, zipfile.ZipFile(destination, "w") as target:
        for entry in source.infolist():
            data = source.read(entry)
            if entry.filename == "word/styles.xml":
                data = re.sub(rb"<w:color\b[^>]*/>", b'<w:color w:val="181818"/>', data)
            target.writestr(entry, data)


def render(output: Path) -> None:
    text, epoch = prepare_source(ROOT / "docs" / "manuscript" / "01_aeos.md")
    if output.exists() or output.is_symlink():
        raise FileExistsError(f"Select a new directory for the three readers: {output}")
    env = {**os.environ, "SOURCE_DATE_EPOCH": epoch}
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        work = Path(temp)
        result = work / "readers"
        result.mkdir()
        command = [
            "pandoc", "--from=markdown-implicit_figures", "--standalone", "--metadata=lang=en",
            "--syntax-highlighting=none", f"--resource-path={ROOT / 'docs/manuscript'}",
        ]
        for suffix in ("html", "docx", "pdf"):
            extra = ["--pdf-engine=xelatex", "--variable=geometry:margin=1in", "--variable=fontsize:11pt"] if suffix == "pdf" else []
            if suffix == "html":
                extra = ["--embed-resources"]
            destination = result / "aeos-local.html" if suffix == "html" else work / f"raw.{suffix}"
            subprocess.run([*command, *extra, "-o", destination], env=env, input=text.encode(), check=True)
        format_word(work / "raw.docx", result / "aeos-local.docx")
        pdf = result / "aeos-local.pdf"
        subprocess.run(
            ["qpdf", "--linearize", "--object-streams=disable", "--deterministic-id", work / "raw.pdf", pdf],
            check=True,
        )
        subprocess.run(["qpdf", "--check", pdf], check=True)
        output.mkdir()
        for reader in result.iterdir():
            reader.rename(output / reader.name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    render(parser.parse_args().output)
