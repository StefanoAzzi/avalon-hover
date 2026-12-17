from pathlib import Path

import cv2
import numpy as np

ICONS_DIR = Path(__file__).parent / "icones"
REFERENCE_WIDTH = 1015
GROUPS = {
    "CHEST": ["chest_gold", "chest_green", "chest_blue"],
    "COTTON": ["cotton_a", "cotton_b"],
    "LOGS": ["logs"],
    "ORE": ["ore"],
    "ROCK": ["rock"],
    "HIDE": ["hide"],
    "DUNGEON": ["dungeon"],
}
THRESHOLDS = {"CHEST": 0.7, "DUNGEON": 0.7}
DEFAULT_THRESHOLD = 0.78
SCALES = [0.9, 1.0, 1.1]


def find_diamond(img):
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    beige = cv2.inRange(hsv, (8, 50, 140), (24, 175, 255))
    beige = cv2.morphologyEx(beige, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    contours, _ = cv2.findContours(beige, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    best = None
    for contour in contours:
        x, y, w, h = cv2.boundingRect(contour)
        if w > img.shape[1] * 0.3 and 0.45 < h / w < 0.85 and (best is None or w * h > best[2] * best[3]):
            best = (x, y, w, h)
    if best is None:
        return None
    x, y, w, h = best
    cx, cy = x + w / 2, y + h / 2
    k = 0.88
    corners = [(cx, cy - h / 2 * k), (cx + w / 2 * k, cy), (cx, cy + h / 2 * k), (cx - w / 2 * k, cy)]
    return [(int(a), int(b)) for a, b in corners], w


def _peaks(result, threshold, radius):
    found = []
    result = result.copy()
    while True:
        _, value, _, loc = cv2.minMaxLoc(result)
        if value < threshold:
            break
        found.append((value, loc))
        x, y = loc
        result[max(0, y - radius):y + radius, max(0, x - radius):x + radius] = -1
    return found


def _chest_color(img, x, y, scale):
    r = max(6, int(28 * scale))
    patch = img[max(0, y - r):y + r // 3, max(0, x - r):x + r]
    hsv = cv2.cvtColor(patch, cv2.COLOR_BGR2HSV)
    bright = (hsv[:, :, 1] > 120) & (hsv[:, :, 2] > 170)
    if bright.sum() < 5:
        return "GOLD"
    hues = hsv[:, :, 0][bright]
    votes = {
        "GOLD": int(((hues >= 12) & (hues < 33)).sum()),
        "GREEN": int(((hues >= 33) & (hues < 80)).sum()),
        "BLUE": int(((hues >= 80) & (hues < 130)).sum()),
    }
    return max(votes, key=votes.get)


def detect(img):
    diamond = find_diamond(img)
    if diamond is None:
        return {}
    corners, width = diamond
    scale = width / REFERENCE_WIDTH
    mask = np.zeros(img.shape[:2], np.uint8)
    cv2.fillPoly(mask, [np.array(corners, np.int32)], 255)
    found = []
    for group, names in GROUPS.items():
        threshold = THRESHOLDS.get(group, DEFAULT_THRESHOLD)
        for name in names:
            template = cv2.imread(str(ICONS_DIR / f"{name}.png"))
            if template is None:
                continue
            for k in SCALES:
                t = cv2.resize(template, None, fx=scale * k, fy=scale * k, interpolation=cv2.INTER_AREA)
                th, tw = t.shape[:2]
                if th >= img.shape[0] or tw >= img.shape[1] or th < 6 or tw < 6:
                    continue
                center = np.zeros((th, tw), np.uint8)
                cv2.ellipse(center, (tw // 2, th // 2), (int(tw * 0.36), int(th * 0.36)), 0, 0, 360, 255, -1)
                result = cv2.matchTemplate(img, t, cv2.TM_CCOEFF_NORMED, mask=cv2.merge([center] * 3))
                result = np.nan_to_num(result, nan=-1, posinf=-1, neginf=-1)
                for value, (x, y) in _peaks(result, threshold, max(6, int(min(th, tw) * 0.6))):
                    cx, cy = x + tw // 2, y + th // 2
                    if mask[cy, cx]:
                        found.append((value, group, cx, cy))
    found.sort(reverse=True)
    kept = []
    radius = 26 * scale
    for value, group, cx, cy in found:
        if all((cx - kx) ** 2 + (cy - ky) ** 2 > radius ** 2 for _, _, kx, ky in kept):
            kept.append((value, group, cx, cy))
    counts = {}
    for _, group, cx, cy in kept:
        kind = _chest_color(img, cx, cy, scale) if group == "CHEST" else group
        counts[kind] = counts.get(kind, 0) + 1
    return counts
