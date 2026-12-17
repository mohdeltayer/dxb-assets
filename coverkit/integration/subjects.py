"""Subjects in a picture (cover kit A, fourth pass, 17 Dec 2026): people, animals and vehicles found by YOLOX-S
(OpenCV model zoo, Apache-2.0, run by OpenCV's DNN; downloaded once to ~/.cache/framepick). The replays showed scene
covers pass the independent viewer only about 3 times in 10; a scene now needs a subject the detector can see.
detect(im) -> [{'box': [x, y, w, h] in source pixels, 'cls': name, 'score'}], largest first; [] when the model is
unavailable (the caller then keeps its old rule, never a stop)."""
import os
import urllib.request
from pathlib import Path

import numpy as np

URL = 'https://huggingface.co/opencv/object_detection_yolox/resolve/main/object_detection_yolox_2022nov.onnx'
MODEL = Path(os.environ.get('SUBJECT_MODEL', Path.home() / '.cache' / 'framepick' / 'yolox_s.onnx'))
COCO = ['person', 'bicycle', 'car', 'motorcycle', 'airplane', 'bus', 'train', 'truck', 'boat'] + [''] * 5 + [
    'bird', 'cat', 'dog', 'horse', 'sheep', 'cow', 'elephant', 'bear', 'zebra', 'giraffe']
KEEP = {i for i, n in enumerate(COCO) if n}
_NET = {}


def _net():
    if 'n' not in _NET:
        import cv2
        if not MODEL.exists():
            MODEL.parent.mkdir(parents=True, exist_ok=True)
            urllib.request.urlretrieve(URL, MODEL)
        _NET['n'] = cv2.dnn.readNetFromONNX(str(MODEL))
    return _NET['n']


def available():
    try:
        _net()
        return True
    except Exception:   # noqa: BLE001
        return False


def detect(im, conf=0.45):
    import cv2
    try:
        net = _net()
    except Exception:   # noqa: BLE001
        return []
    a = np.asarray(im.convert('RGB'))[:, :, ::-1]
    h, w = a.shape[:2]
    r = min(640 / w, 640 / h)
    pad = np.full((640, 640, 3), 114, np.uint8)
    pad[:int(h * r), :int(w * r)] = cv2.resize(a, (int(w * r), int(h * r)))
    blob = cv2.dnn.blobFromImage(pad.astype(np.float32), 1.0, (640, 640), swapRB=False)
    net.setInput(blob)
    out = net.forward()[0]
    grids, strides = [], []
    for s in (8, 16, 32):
        g = 640 // s
        yv, xv = np.meshgrid(np.arange(g), np.arange(g), indexing='ij')
        grids.append(np.stack((xv, yv), 2).reshape(-1, 2))
        strides.append(np.full((g * g, 1), s))
    grids, strides = np.concatenate(grids), np.concatenate(strides)
    xy = (out[:, :2] + grids) * strides
    wh = np.exp(out[:, 2:4]) * strides
    score = out[:, 4:5] * out[:, 5:]
    cls = score.argmax(1)
    best = score.max(1)
    keep = [i for i in np.where(best >= conf)[0] if cls[i] in KEEP]
    if not keep:
        return []
    boxes = [[float((xy[i, 0] - wh[i, 0] / 2) / r), float((xy[i, 1] - wh[i, 1] / 2) / r),
              float(wh[i, 0] / r), float(wh[i, 1] / r)] for i in keep]
    idx = cv2.dnn.NMSBoxes(boxes, [float(best[i]) for i in keep], conf, 0.45)
    res = [{'box': boxes[j], 'cls': COCO[cls[keep[j]]], 'score': float(best[keep[j]])} for j in np.array(idx).flatten()]
    return sorted(res, key=lambda d: -d['box'][2] * d['box'][3])
