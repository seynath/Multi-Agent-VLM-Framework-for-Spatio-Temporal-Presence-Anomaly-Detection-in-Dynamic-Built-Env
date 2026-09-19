"""Generate synthetic indoor stills (no real faces or names)."""
from __future__ import annotations

import json
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data" / "stills"

MANIFEST = [
    {"file": "lab_a_empty.png", "gold_count": 0, "camera_id": "cam_lab_a", "title": "LAB_A  cam_lab_a  EMPTY"},
    {"file": "lab_a_occupied.png", "gold_count": 1, "camera_id": "cam_lab_a", "title": "LAB_A  cam_lab_a"},
    {"file": "office_occupied.png", "gold_count": 1, "camera_id": "cam_office", "title": "OFFICE  cam_office"},
    {"file": "lab_a_two.png", "gold_count": 2, "camera_id": "cam_lab_a", "title": "LAB_A  cam_lab_a  TWO"},
    {"file": "lab_a_three.png", "gold_count": 3, "camera_id": "cam_lab_a", "title": "LAB_A  cam_lab_a  THREE"},
]


def _figure(draw: ImageDraw.ImageDraw, cx: int) -> None:
    draw.ellipse([cx - 34, 118, cx + 34, 186], fill=(92, 108, 142))
    draw.rectangle([cx - 52, 186, cx + 52, 318], fill=(72, 88, 122))
    draw.rectangle([cx - 72, 200, cx - 42, 268], fill=(72, 88, 122))
    draw.rectangle([cx + 42, 200, cx + 72, 268], fill=(72, 88, 122))


def _room(path: Path, title: str, n: int) -> None:
    img = Image.new("RGB", (640, 400), (46, 50, 56))
    draw = ImageDraw.Draw(img)
    draw.rectangle([32, 32, 608, 368], outline=(170, 174, 180), width=3)
    draw.rectangle([32, 32, 608, 78], fill=(36, 40, 46))
    draw.text((44, 46), title, fill=(230, 226, 216))
    if n <= 0:
        draw.text((210, 188), "NO PEOPLE VISIBLE", fill=(150, 150, 146))
    else:
        centers = {1: [320], 2: [220, 420], 3: [160, 320, 480]}[n]
        for cx in centers:
            _figure(draw, cx)
        draw.text((180, 330), "synthetic figures — not real people", fill=(190, 190, 186))
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path, format="PNG")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for item in MANIFEST:
        _room(OUT / item["file"], item["title"], item["gold_count"])
    (OUT / "manifest.json").write_text(json.dumps(MANIFEST, indent=2) + "\n")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
