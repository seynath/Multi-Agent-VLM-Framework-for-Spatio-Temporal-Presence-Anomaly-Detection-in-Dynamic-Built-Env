"""Local 50-still occupancy pack. No public VAD or Kaggle ingest. No faces or names."""
from __future__ import annotations

import json
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data" / "stills" / "count50"

CAMERAS = (
    "cam_lab_a",
    "cam_lab_b",
    "cam_office",
    "cam_lobby",
    "cam_cor_1",
    "cam_server",
    "cam_storage",
    "cam_stair",
)

# 12 empty, 13 ones, 13 twos, 12 threes.
COUNTS = [0] * 12 + [1] * 13 + [2] * 13 + [3] * 12

ROOMS = {
    "cam_lab_a": {"floor": (58, 62, 70), "wall": (88, 92, 98), "accent": (70, 90, 110), "label": "LAB_A"},
    "cam_lab_b": {"floor": (54, 60, 66), "wall": (82, 88, 94), "accent": (64, 86, 104), "label": "LAB_B"},
    "cam_office": {"floor": (86, 78, 68), "wall": (140, 132, 118), "accent": (92, 74, 58), "label": "OFFICE"},
    "cam_lobby": {"floor": (120, 118, 112), "wall": (168, 166, 158), "accent": (96, 108, 120), "label": "LOBBY"},
    "cam_cor_1": {"floor": (72, 72, 74), "wall": (108, 108, 110), "accent": (90, 90, 92), "label": "CORRIDOR_1"},
    "cam_server": {"floor": (40, 44, 48), "wall": (52, 58, 64), "accent": (36, 70, 78), "label": "SERVER_ROOM"},
    "cam_storage": {"floor": (78, 70, 58), "wall": (110, 98, 80), "accent": (90, 72, 48), "label": "STORAGE"},
    "cam_stair": {"floor": (64, 64, 68), "wall": (96, 96, 100), "accent": (80, 80, 86), "label": "STAIRWELL"},
}

CLOTHES = (
    (42, 52, 78),
    (78, 48, 44),
    (48, 72, 58),
    (90, 88, 84),
    (36, 36, 42),
)
HEAD = (186, 150, 122)
LEGS = (38, 40, 48)


def _person(draw: ImageDraw.ImageDraw, cx: int, floor_y: int, scale: float, cloth: tuple[int, int, int]) -> None:
    h = int(220 * scale)
    w = int(70 * scale)
    top = floor_y - h
    head_r = int(18 * scale)
    head_cy = top + head_r + 2
    draw.ellipse([cx - head_r, head_cy - head_r, cx + head_r, head_cy + head_r], fill=HEAD)
    torso_top = head_cy + head_r
    torso_bot = top + int(h * 0.58)
    draw.rounded_rectangle([cx - w // 2, torso_top, cx + w // 2, torso_bot], radius=8, fill=cloth)
    arm_w = int(14 * scale)
    draw.rectangle([cx - w // 2 - arm_w, torso_top + 8, cx - w // 2 + 2, torso_bot - 10], fill=cloth)
    draw.rectangle([cx + w // 2 - 2, torso_top + 8, cx + w // 2 + arm_w, torso_bot - 10], fill=cloth)
    gap = int(8 * scale)
    leg_w = int(18 * scale)
    draw.rectangle([cx - gap - leg_w, torso_bot - 4, cx - gap, floor_y], fill=LEGS)
    draw.rectangle([cx + gap, torso_bot - 4, cx + gap + leg_w, floor_y], fill=LEGS)


def _room(path: Path, camera_id: str, n: int, variant: int) -> None:
    spec = ROOMS[camera_id]
    img = Image.new("RGB", (640, 400), spec["wall"])
    draw = ImageDraw.Draw(img)
    floor_y = 340
    draw.rectangle([0, floor_y, 640, 400], fill=spec["floor"])
    draw.rectangle([0, 0, 640, 48], fill=spec["accent"])
    draw.text((16, 14), f"{spec['label']}  {camera_id}", fill=(230, 226, 216))
    # Furniture blocks — not people.
    if camera_id.startswith("cam_lab"):
        draw.rectangle([40, 210, 200, floor_y], fill=(70, 74, 80))
        draw.rectangle([440, 210, 600, floor_y], fill=(70, 74, 80))
    elif camera_id == "cam_office":
        draw.rectangle([40, 250, 260, floor_y], fill=(120, 100, 80))
    elif camera_id == "cam_server":
        for x in (40, 520):
            draw.rectangle([x, 80, x + 80, floor_y], fill=(30, 50, 56))
    elif camera_id == "cam_storage":
        draw.rectangle([480, 160, 620, floor_y], fill=(100, 82, 54))
    centers = {0: [], 1: [320], 2: [240, 400], 3: [180, 320, 460]}[n]
    jitter = (variant % 5) * 6 - 12
    for i, cx in enumerate(centers):
        _person(draw, cx + jitter, floor_y, 0.92 + 0.04 * (i % 3), CLOTHES[(variant + i) % len(CLOTHES)])
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path, format="PNG")


def build_manifest() -> list[dict]:
    assert len(COUNTS) == 50
    items = []
    for i, gold in enumerate(COUNTS):
        camera_id = CAMERAS[i % len(CAMERAS)]
        name = f"c50_{i:02d}_{camera_id}_n{gold}.png"
        items.append(
            {
                "file": name,
                "gold_count": gold,
                "camera_id": camera_id,
                "source": "local_synthetic",
            }
        )
    return items


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    items = build_manifest()
    for i, item in enumerate(items):
        _room(OUT / item["file"], item["camera_id"], item["gold_count"], i)
    (OUT / "manifest.json").write_text(json.dumps(items, indent=2) + "\n")
    (OUT / "README.md").write_text(
        "Local occupancy stills for the Stage 2 person-count pack.\n\n"
        "Gold is **count** 0–3 only, not C1–C7. Featureless heads; no names; no face gallery.\n"
        "Not a Stage 6 recording. Not downloaded from UCF-Crime, XD-Violence, ShanghaiTech, or Kaggle.\n"
        "Replace with consented webcam stills (see docs/ethics.md) without changing the manifest schema.\n"
    )
    print(f"wrote {len(items)} stills under {OUT}")


if __name__ == "__main__":
    main()
