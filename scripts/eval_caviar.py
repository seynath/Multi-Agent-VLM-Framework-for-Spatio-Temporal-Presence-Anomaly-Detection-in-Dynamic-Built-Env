"""CAVIAR real-data evaluation: YOLO person detection vs hand-annotated ground truth.

Downloads live under data/caviar/<Scenario>/<Scenario>.mpg with <gt>.xml.
For every Nth frame (stride): run YOLOv8n (person class), match to GT boxes
via IoU>=0.5, record count error and detection precision/recall.

Outputs:
  data/caviar/eval/per_frame.csv     one row per evaluated frame
  data/caviar/eval/per_clip.json     per-clip aggregates
  data/caviar/eval/annotated/        sample frames with GT(green)/YOLO(red) boxes
  data/caviar/eval/demo_<clip>.mp4   annotated demo videos
"""

import csv
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import cv2
import numpy as np
from ultralytics import YOLO

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "caviar"
EVAL = DATA / "eval"
STRIDE = 5
IOU_THRESH = 0.5
GT_MIN_BOX_H = 20  # ignore GT slivers of people barely entering frame (fair count)

CLIPS = [
    ("Walk1/Walk1.mpg", "Walk1/wk1gt.xml"),
    ("Walk2/Walk2.mpg", "Walk2/wk2gt.xml"),
    ("Walk3/Walk3.mpg", "Walk3/wk3gt.xml"),
    ("Browse1/Browse1.mpg", "Browse1/br1gt.xml"),
    ("Browse2/Browse2.mpg", "Browse2/br2gt.xml"),
    ("Meet_WalkTogether1/Meet_WalkTogether1.mpg", "Meet_WalkTogether1/mwt1gt.xml"),
    ("Meet_WalkSplit/Meet_WalkSplit.mpg", "Meet_WalkSplit/mws1gt.xml"),
    ("Meet_Crowd/Meet_Crowd.mpg", "Meet_Crowd/mc1gt.xml"),
    ("LeftBag/LeftBag.mpg", "LeftBag/lb1gt.xml"),
    ("Fight_RunAway1/Fight_RunAway1.mpg", "Fight_RunAway1/fra1gt.xml"),
    ("Rest_InChair/Rest_InChair.mpg", "Rest_InChair/ricgt.xml"),
    ("Rest_FallOnFloor/Rest_FallOnFloor.mpg", "Rest_FallOnFloor/rffgt.xml"),
]


def load_gt(xml_path: Path):
    """frame_number -> list of (x1, y1, x2, y2)."""
    tree = ET.parse(xml_path)
    gt = {}
    for frame in tree.getroot().iter("frame"):
        num = int(frame.get("number"))
        boxes = []
        for obj in frame.iter("object"):
            box = obj.find("box")
            if box is None:
                continue
            h, w = float(box.get("h")), float(box.get("w"))
            xc, yc = float(box.get("xc")), float(box.get("yc"))
            if h < GT_MIN_BOX_H:
                continue
            boxes.append((xc - w / 2, yc - h / 2, xc + w / 2, yc + h / 2))
        gt[num] = boxes
    return gt


def iou(a, b):
    x1 = max(a[0], b[0]); y1 = max(a[1], b[1])
    x2 = min(a[2], b[2]); y2 = min(a[3], b[3])
    inter = max(0.0, x2 - x1) * max(0.0, y2 - y1)
    area_a = (a[2] - a[0]) * (a[3] - a[1])
    area_b = (b[2] - b[0]) * (b[3] - b[1])
    return inter / (area_a + area_b - inter + 1e-9)


def match(gt_boxes, dt_boxes):
    """Greedy best-IoU matching. Returns (tp, fn, fp)."""
    pairs = []
    for gi, g in enumerate(gt_boxes):
        for di, d in enumerate(dt_boxes):
            v = iou(g, d)
            if v >= IOU_THRESH:
                pairs.append((v, gi, di))
    pairs.sort(reverse=True)
    used_g, used_d = set(), set()
    tp = 0
    for v, gi, di in pairs:
        if gi in used_g or di in used_d:
            continue
        used_g.add(gi); used_d.add(di); tp += 1
    return tp, len(gt_boxes) - tp, len(dt_boxes) - len(used_d)


def main():
    (EVAL / "annotated").mkdir(parents=True, exist_ok=True)
    model = YOLO(str(ROOT / "backend" / "yolov8n.pt"))
    per_frame_path = EVAL / "per_frame.csv"
    write_header = not per_frame_path.exists()
    fout = open(per_frame_path, "a", newline="")
    writer = csv.writer(fout)
    if write_header:
        writer.writerow(["clip", "frame", "n_gt", "n_dt", "count_err",
                         "tp", "fn", "fp", "precision", "recall"])

    only = sys.argv[1] if len(sys.argv) > 1 else None
    per_clip = json.loads((EVAL / "per_clip.json").read_text()) if (EVAL / "per_clip.json").exists() else {}

    for mpg_rel, xml_rel in CLIPS:
        clip_name = Path(mpg_rel).stem
        if clip_name in per_clip:
            print(f"skip {clip_name} (already done)"); continue
        if only and only != "all" and only not in clip_name:
            continue
        gt = load_gt(DATA / xml_rel)
        cap = cv2.VideoCapture(str(DATA / mpg_rel))
        if not cap.isOpened():
            print(f"cannot open {mpg_rel}"); continue

        # demo video writer (15 fps, annotated every evaluated frame duplicated x3)
        demo_path = str(EVAL / f"demo_{clip_name}.mp4")
        vw = None

        tp_t = fn_t = fp_t = 0
        count_errs = []
        n_frames = 0
        sample_idx = 0
        fno = -1
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            fno += 1
            if fno % STRIDE != 0:
                continue
            n_frames += 1
            res = model(frame, verbose=False, classes=[0], conf=0.25)[0]
            dt = [tuple(map(float, b[:4])) for b in res.boxes.xyxy.cpu().numpy()]
            gtb = gt.get(fno, [])
            tp, fn, fp = match(gtb, dt)
            tp_t += tp; fn_t += fn; fp_t += fp
            count_errs.append(len(dt) - len(gtb))
            prec = tp / (tp + fp) if tp + fp else (1.0 if not gtb else 0.0)
            rec = tp / (tp + fn) if tp + fn else 1.0
            writer.writerow([clip_name, fno, len(gtb), len(dt), len(dt) - len(gtb),
                             tp, fn, fp, round(prec, 4), round(rec, 4)])

            vis = frame.copy()
            for b in gtb:
                cv2.rectangle(vis, (int(b[0]), int(b[1])), (int(b[2]), int(b[3])), (0, 200, 0), 1)
            for b in dt:
                cv2.rectangle(vis, (int(b[0]), int(b[1])), (int(b[2]), int(b[3])), (0, 0, 255), 1)
            cv2.putText(vis, f"f{fno} GT:{len(gtb)} YOLO:{len(dt)}", (5, 15),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 255), 1)
            if vw is None:
                vw = cv2.VideoWriter(demo_path, cv2.VideoWriter_fourcc(*"mp4v"), 25.0 / STRIDE,
                                     (vis.shape[1], vis.shape[0]))
            for _ in range(STRIDE):
                vw.write(vis)
            if sample_idx % 40 == 0:
                cv2.imwrite(str(EVAL / "annotated" / f"{clip_name}_f{fno:05d}.jpg"), vis)
            sample_idx += 1
        cap.release()
        if vw:
            vw.release()

        mae = float(np.mean(np.abs(count_errs)))
        per_clip[clip_name] = {
            "frames_evaluated": n_frames,
            "person_precision": round(tp_t / (tp_t + fp_t), 4) if tp_t + fp_t else None,
            "person_recall": round(tp_t / (tp_t + fn_t), 4) if tp_t + fn_t else None,
            "count_mae": round(mae, 3),
            "tp": tp_t, "fn": fn_t, "fp": fp_t,
        }
        (EVAL / "per_clip.json").write_text(json.dumps(per_clip, indent=2))
        print(f"{clip_name}: frames={n_frames} P={per_clip[clip_name]['person_precision']} "
              f"R={per_clip[clip_name]['person_recall']} MAE={mae:.2f}")
        fout.flush()

    fout.close()
    # aggregate
    ttp = sum(v["tp"] for v in per_clip.values())
    tfn = sum(v["fn"] for v in per_clip.values())
    tfpp = sum(v["fp"] for v in per_clip.values())
    agg = {
        "clips": len(per_clip),
        "precision": round(ttp / (ttp + tfpp), 4),
        "recall": round(ttp / (ttp + tfn), 4),
        "count_mae_mean": round(float(np.mean([v["count_mae"] for v in per_clip.values()])), 3),
    }
    (EVAL / "aggregate.json").write_text(json.dumps(agg, indent=2))
    print("AGGREGATE", json.dumps(agg))


if __name__ == "__main__":
    main()
