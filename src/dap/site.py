"""Assemble the project website in _site/ for GitHub Pages.

Standard library only, so the Pages workflow can run it with the runner's python3 and no dependencies:
    python3 src/dap/site.py        (or `make site`)

Layout (all from committed files; nothing is rebuilt here):
    _site/index.html            site/index.html, the landing page
    _site/report/index.html     report/index.html, the rendered report (`make report`)
    _site/explorer/             app/index.html + app/data.json, the state explorer (`make app`)
    _site/data/                 dataset/, the release dataset and its page (`make dataset`)
    _site/figures/              figures the landing page uses
"""

from __future__ import annotations

import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "_site"

COPIES = [
    ("site/index.html", "index.html"),
    ("report/index.html", "report/index.html"),
    ("app/index.html", "explorer/index.html"),
    ("app/data.json", "explorer/data.json"),
    ("reports/figures/hero_approval_curves.png", "figures/hero_approval_curves.png"),
]
DATASET = ["index.html", "README.md", "LICENSE", "codebook.csv", "declared_requests.csv", "declared_requests.parquet"]


def build(out: Path = OUT) -> list[Path]:
    if out.exists():
        shutil.rmtree(out)
    pairs = COPIES + [(f"dataset/{f}", f"data/{f}") for f in DATASET]
    missing = [src for src, _ in pairs if not (ROOT / src).exists()]
    if missing:
        raise FileNotFoundError(f"build these first (make report / app / dataset): {missing}")
    written = []
    for src, dst in pairs:
        target = out / dst
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / src, target)
        written.append(target)
    (out / ".nojekyll").touch()
    return written


if __name__ == "__main__":
    files = build()
    size = sum(f.stat().st_size for f in files) / 1e6
    print(f"{len(files)} files, {size:.1f} MB -> {OUT}")
