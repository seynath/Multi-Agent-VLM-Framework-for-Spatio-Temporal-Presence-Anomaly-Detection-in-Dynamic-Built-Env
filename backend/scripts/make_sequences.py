"""Generate 8-frame synthetic multi-camera sequences (no real faces or names)."""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data" / "sequences"


def _figure(draw: ImageDraw.ImageDraw, cx: int) -> None:
    draw.ellipse([cx - 34, 118, cx + 34, 186], fill=(92, 108, 142))
    draw.rectangle([cx - 52, 186, cx + 52, 318], fill=(72, 88, 122))
    draw.rectangle([cx - 72, 200, cx - 42, 268], fill=(72, 88, 122))
    draw.rectangle([cx + 42, 200, cx + 72, 268], fill=(72, 88, 122))


def _frame(path: Path, title: str, cx: int | None) -> None:
    img = Image.new("RGB", (640, 400), (46, 50, 56))
    draw = ImageDraw.Draw(img)
    draw.rectangle([32, 32, 608, 368], outline=(170, 174, 180), width=3)
    draw.rectangle([32, 32, 608, 78], fill=(36, 40, 46))
    draw.text((44, 46), title, fill=(230, 226, 216))
    if cx is None:
        draw.text((210, 188), "NO PEOPLE VISIBLE", fill=(150, 150, 146))
    else:
        _figure(draw, cx)
        draw.text((180, 330), "synthetic figure — not a real person", fill=(190, 190, 186))
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path, format="PNG")


def _cam(seq: str, camera: str, title: str, occupied: bool) -> None:
    folder = OUT / seq / camera
    for i in range(8):
        cx = (280 + 12 * i) if occupied else None
        _frame(folder / f"f{i:03d}.png", f"{title}  t={i}", cx)


def main() -> None:
    _cam("V01", "cam_lab_a", "LAB_A  cam_lab_a", occupied=True)
    _cam("V01", "cam_cor_1", "CORRIDOR_1  cam_cor_1  EMPTY", occupied=False)
    _cam("V02", "cam_lab_a", "LAB_A  cam_lab_a  EMPTY", occupied=False)
    _cam("V02", "cam_cor_1", "CORRIDOR_1  cam_cor_1  EMPTY", occupied=False)
    _cam("V03", "cam_lab_a", "LAB_A  cam_lab_a  EMPTY", occupied=False)
    _cam("V03", "cam_cor_1", "CORRIDOR_1  cam_cor_1", occupied=True)
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
