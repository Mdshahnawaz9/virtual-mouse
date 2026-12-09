"""Core pinch-to-move / release-to-click logic (no UI, no OS calls)."""
import math

# Landmark ids (MediaPipe Hand)
WRIST, THUMB_TIP, INDEX_MCP, INDEX_TIP, MIDDLE_MCP, RING_MCP, PINKY_MCP = 0, 4, 5, 8, 9, 13, 17

HAND_CONNECTIONS = [
    (0, 1), (1, 2), (2, 3), (3, 4), (0, 5), (5, 6), (6, 7), (7, 8),
    (5, 9), (9, 10), (10, 11), (11, 12), (9, 13), (13, 14), (14, 15),
    (15, 16), (13, 17), (17, 18), (18, 19), (19, 20), (0, 17),
]


def _dist(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


class PinchMouse:
    """
    State machine:
      OPEN  --(thumb+index touch)-->  PINCH   : cursor follows hand
      PINCH --(fingers release)---->  OPEN    : ONE click is fired
    Hysteresis (touch < release threshold) avoids flicker.
    """

    def __init__(self):
        self.pinching = False
        self.pinch_start = 0.0
        self.last_click = 0.0
        self.sx = None  # smoothed cursor position
        self.sy = None

    def reset(self):
        self.pinching = False
        self.sx = self.sy = None

    def update(self, pts, frame_w, frame_h, screen_w, screen_h, cfg, now, cursor_pos):
        """
        pts        : list of 21 (x_px, y_px) or None if no hand
        cfg        : dict(sensitivity, smoothing, margin, anchor, min_pinch, cooldown)
        cursor_pos : current OS cursor (x, y) - used to start smoothing without jumps
        returns dict(ratio, pinching, move(x,y)|None, click(bool))
        """
        out = {"ratio": None, "pinching": False, "move": None, "click": False, "hand": pts is not None}

        # hand lost -> cancel silently (no accidental click)
        if pts is None:
            self.pinching = False
            self.sx = self.sy = None
            return out

        hand_size = max(_dist(pts[WRIST], pts[MIDDLE_MCP]), 1e-6)
        ratio = _dist(pts[THUMB_TIP], pts[INDEX_TIP]) / hand_size
        out["ratio"] = ratio

        touch_th = cfg["sensitivity"]
        release_th = touch_th * 1.35

        if not self.pinching and ratio < touch_th:
            self.pinching = True
            self.pinch_start = now
            self.sx, self.sy = float(cursor_pos[0]), float(cursor_pos[1])
        elif self.pinching and ratio > release_th:
            self.pinching = False
            held = now - self.pinch_start
            if held >= cfg["min_pinch"] and (now - self.last_click) >= cfg["cooldown"]:
                out["click"] = True
                self.last_click = now

        out["pinching"] = self.pinching

        if self.pinching:
            if cfg["anchor"] == "Palm (stable)":
                ids = (WRIST, INDEX_MCP, MIDDLE_MCP, RING_MCP, PINKY_MCP)
                ax = sum(pts[i][0] for i in ids) / len(ids)
                ay = sum(pts[i][1] for i in ids) / len(ids)
            else:  # pinch point
                ax = (pts[THUMB_TIP][0] + pts[INDEX_TIP][0]) / 2
                ay = (pts[THUMB_TIP][1] + pts[INDEX_TIP][1]) / 2

            m = cfg["margin"]
            nx = min(max((ax / frame_w - m) / (1 - 2 * m), 0.0), 1.0)
            ny = min(max((ay / frame_h - m) / (1 - 2 * m), 0.0), 1.0)
            tx, ty = nx * (screen_w - 1), ny * (screen_h - 1)

            k = max(cfg["smoothing"], 1.0)
            self.sx += (tx - self.sx) / k
            self.sy += (ty - self.sy) / k
            out["move"] = (int(self.sx), int(self.sy))

        return out
