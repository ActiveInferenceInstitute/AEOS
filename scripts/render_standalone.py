"""Render current AEOS readers in a new directory without touching release files."""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import tempfile
import zipfile
from datetime import UTC, date, datetime
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]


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
    text = f"---\n{header}---\n\n*Affiliation* {metadata['affiliation']}\n{body}"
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
        command = ["pandoc", "--from=gfm", "--standalone", "--metadata=lang=en", "--syntax-highlighting=none"]
        for suffix in ("html", "docx", "pdf"):
            extra = ["--pdf-engine=xelatex", "--variable=geometry:margin=1in"] if suffix == "pdf" else []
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
