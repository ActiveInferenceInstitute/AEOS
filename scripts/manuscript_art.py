"""Generate or stage the audited manuscript illustrations using the pinned renderer."""

import argparse
import json
import re
import shutil
from hashlib import sha256
from pathlib import Path

import yaml
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from matplotlib.patches import Circle, Rectangle

ROOT = Path(__file__).resolve().parents[1]
PAPER = ROOT / "docs/manuscript"
ART = PAPER
INK, RED, GRAY = "#171717", "#ac1717", "#454545"
MILK, WHITE, PINK = "#ededed", "#ffffff", "#ff8181"


class Plate:
    """Draw in typographic units with the origin at top left."""

    def __init__(self, tag: str, title: str, note: str, dark: bool = False) -> None:
        height = 612 if dark else 802
        self.ink = WHITE if dark else INK
        self.muted = "#cecece" if dark else GRAY
        self.red = PINK if dark else RED
        self.background = INK if dark else WHITE
        self.fig = Figure(figsize=(7, height / 100), dpi=300, facecolor=self.background)
        FigureCanvasAgg(self.fig)
        self.ax = self.fig.add_axes([0, 0, 1, 1], xlim=(0, 700), ylim=(height, 0))
        self.ax.set_axis_off()
        self.text(32, 36, tag, 10.5, self.red, True)
        self.line(32, 60, 668, 60, self.red)
        self.text(32, 100, title, 21, bold=True)
        self.text(32, 142, note, 12, self.muted)

    def text(
        self,
        x: float,
        y: float,
        label: str | int,
        size: float = 12,
        color: str | None = None,
        bold: bool = False,
        anchor: str = "left",
    ) -> None:
        self.ax.text(
            x,
            y,
            str(label),
            color=color or self.ink,
            fontsize=size,
            va="center",
            ha=anchor,
            weight="bold" if bold else "normal",
            family="DejaVu Sans",
        )

    def line(
        self,
        x: float,
        y: float,
        end: float,
        bottom: float,
        color: str | None = None,
        width: float = 1,
    ) -> None:
        self.ax.plot(
            [x, end], [y, bottom], lw=width, color=color or self.muted, zorder=0
        )

    def bar(self, x: float, y: float, width: float, height: float, color: str) -> None:
        self.ax.add_patch(
            Rectangle((x, y - height / 2), width, height, color=color, lw=0)
        )

    def dot(self, x: float, y: float, radius: float, color: str) -> None:
        self.ax.add_patch(Circle((x, y), radius, color=color, lw=0))

    def save(self, path: Path) -> None:
        self.fig.canvas.draw()
        renderer = self.fig.canvas.get_renderer()
        for t in self.ax.texts:
            bb = t.get_window_extent(renderer)
            if not (
                self.fig.bbox.contains(bb.x0, bb.y0)
                and self.fig.bbox.contains(bb.x1, bb.y1)
            ):
                raise ValueError(f"Off-page text in {path.name}: {t.get_text()}")
        self.fig.savefig(path, metadata={"Software": "Matplotlib"})


SOURCES = (Path(__file__).resolve(), ROOT / "aeos.json")


def illustrations() -> dict[str, Plate]:
    data = json.loads(SOURCES[1].read_bytes())
    motifs = {m["id"]: m["steps"] for m in data["motifs"]}
    # Only the named examples use these abbreviated display labels.
    funding = [motifs[f"motif-funding-{k}"] for k in ("cesci", "desci")]
    keys = (
        "publishes-knowledge-artifact",
        "requests-funding-from",
        "scientifically-assesses",
        "engages-in-governance",
        "sends-fungible-asset",
    )
    for i, steps in enumerate(funding):
        expected = keys if i else keys[:3] + keys[4:]
        agent = "type-dao" if i else "type-funding-agency"
        actors = ["type-team"] * 2 + [agent] * (len(expected) - 2)
        targets = (
            ["type-grant", agent] + ["type-grant"] * (len(expected) - 3) + ["type-team"]
        )
        actual = [
            (s["sequence"], s["actor"], s["affordance"], s["target"]) for s in steps
        ]
        check = [
            (j + 1, a, f"affordance-{v}", t)
            for j, (a, v, t) in enumerate(zip(actors, expected, targets))
        ]
        if actual != check or steps[-1]["object"] != "type-fungible-asset":
            raise ValueError("Review the funding plate against the changed motif")
    cover = Plate(
        "AEOS   /   TWO FUNDING MOTIFS",
        "Where governance enters",
        "The sequence numbers follow the steps encoded in AEOS.",
        True,
    )
    for x, text in [(32, "Action"), (433, "Agency"), (606, "DAO")]:
        cover.text(x, 204, text, 13, PINK, True, "left" if x == 32 else "center")
    for x in (433, 606):
        cover.line(x, 257, x, 497, WHITE, 1.5)
    for j, label in enumerate(
        (
            "Publish grant",
            "Request funding",
            "Assess grant",
            "Governance",
            "Send fungible asset",
        )
    ):
        y = 257 + j * 60
        cover.text(32, y, label, 14, PINK if j == 3 else WHITE, j == 3)
        for x, sequence in zip([433, 606], funding):
            s = next(
                (s for s in sequence if s["affordance"] == "affordance-" + keys[j]),
                None,
            )
            if s:
                cover.dot(x, y, 20, PINK if j == 3 else WHITE)
                cover.text(x, y, s["sequence"], 13, INK, True, "center")
    cover.text(
        32, 565, "DAO   /   Decentralized autonomous organization", 11.7, cover.muted
    )
    steps = motifs["motif-publishing-cesci"]
    fields = ("actor", "affordance", "target", "object")
    if [[s[k] for k in fields] for s in steps] != [
        [
            "type-journal-publisher",
            "affordance-requests-scientific-review",
            "type-research-investigator",
            "type-paper",
        ],
        [
            "type-research-investigator",
            "affordance-publishes-knowledge-artifact",
            "type-journal-publisher",
            "type-paper",
        ],
    ] or [s["sequence"] for s in steps] != [1, 2]:
        raise ValueError("Review the publishing plate against the changed motif")
    roles = Plate(
        "01   /   CENTRALIZED PUBLISHING",
        "The same paper, two steps",
        "The actor and target trade places. The object stays fixed.",
    )
    for x, h in [(32, "Field"), (319, "Step 1"), (549, "Step 2")]:
        roles.text(x, 213, h, 13, RED, True, "left" if x == 32 else "center")
    rows = [
        ("Actor", "Publisher", "Investigator"),
        ("Affordance", "Request review", "Publish artifact"),
        ("Target", "Investigator", "Publisher"),
        ("Object", "Paper", "Paper"),
    ]
    for i, (field, a, b) in enumerate(rows):
        y = 278 + 88 * i
        roles.line(32, y - 44, 668, y - 44, MILK)
        roles.text(32, y, field, 12, GRAY)
        for x, value in [(319, a), (549, b)]:
            if i == 3:
                roles.bar(x - 90, y, 180, 50, INK)
            roles.text(x, y, value, 13, WHITE if i == 3 else INK, True, "center")
    roles.line(32, 592, 668, 592, INK)
    roles.text(32, 653, "Actor  →  affordance  →  target", 17, bold=True)
    roles.text(32, 709, "The object identifies what the parties act upon.", 12.5, GRAY)
    roles.text(
        32, 757, "The field labels abbreviate the declared type names.", 12.5, GRAY
    )
    areas = sorted(data["areas_of_concern"], key=lambda a: a["label"])
    counts = {(m["area"], m["context"]): len(m["steps"]) for m in data["motifs"]}
    if len(counts) != len(motifs) or len(areas) != 6:
        raise ValueError("Check the grid for repeated motifs or new areas")
    grid = Plate(
        "02   /   MODEL INVENTORY",
        "Which examples exist?",
        "Each dot represents one ordered step in a declared motif.",
    )
    for x, h in [(32, "Area"), (408, "Centralized"), (593, "Decentralized")]:
        grid.text(x, 208, h, 11.5, RED, True, "left" if x == 32 else "center")
    for i, a in enumerate(areas):
        y = 266 + i * 67
        grid.line(32, y - 33, 668, y - 33, MILK)
        grid.text(32, y, a["label"], 12.5, bold=True)
        for x, k in [(408, "cesci"), (593, "desci")]:
            n = counts.get((a["id"], k), 0)
            for j in range(n):
                grid.dot(x + 25 * (j - (n - 1) / 2), y, 9, INK if k == "cesci" else RED)
            if not n:
                grid.line(x - 10, y, x + 10, y, GRAY, 1.5)
    grid.line(32, 644, 668, 644, INK)
    grid.text(
        32,
        701,
        f"{len(motifs)} motifs   /   {sum(counts.values())} steps",
        16,
        bold=True,
    )
    grid.text(
        32, 756, "A dash means that no motif is encoded for that area.", 12.5, GRAY
    )
    return {"cover": cover, "roles": roles, "inventory": grid}


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def prepare(draw: bool = False) -> None:
    """Bind each staged file to its source, alternative text and stored digest."""
    config = yaml.safe_load((PAPER / "config.yaml").read_text())["paper"]
    figures = ART / "figures"
    records = {}
    if config["cover"]["image"] != "figures/cover.png":
        raise ValueError("Expected the cover image first")
    pages = illustrations()
    if config["frontmatter"] != [f"front_{name}.md" for name in list(pages)[1:]]:
        raise ValueError("Graphic order differs from the manuscript")
    for name, graphic in pages.items():
        path = figures / f"{name}.png"
        if draw:
            figures.mkdir(exist_ok=True)
            graphic.save(path)
        if name == "cover":
            alt = config["cover"]["alt"]
        else:
            md = ART / f"front_{name}.md"
            (alt,) = re.findall(
                r"!\[([^\]]+)\]\(figures/" + name + r"\.png\)\{#fig:" + name + r"\}",
                md.read_text(),
            )
        if not alt.strip():
            raise ValueError(f"Missing alternative text for {name}")
        records[name] = {
            "label": f"fig:{name}",
            "filename": path.name,
            "png_sha256": digest(path),
            "alt_text": alt,
            "generated_by": "scripts/manuscript_art.py",
            "source_sha256": {str(p.relative_to(ROOT)): digest(p) for p in SOURCES},
        }
    registry = {
        "schema_version": "manuscript_figures_v1",
        "figures": list(records.values()),
    }
    manifest = figures / "figure_registry.json"
    if draw:
        manifest.write_text(
            json.dumps(registry, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
        )
        return
    if json.loads(manifest.read_text()) != registry:
        raise ValueError(
            "Illustration sources, captions or images changed. Review and redraw."
        )
    output = ROOT / "output/figures"
    output.mkdir(parents=True, exist_ok=True)
    for path in [manifest, *(figures / f"{name}.png" for name in records)]:
        shutil.copyfile(path, output / path.name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--draw", action="store_true", help="Rebuild the original artwork and registry"
    )
    prepare(parser.parse_args().draw)
