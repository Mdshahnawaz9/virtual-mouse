from mouse_engine import PinchMouse

cfg = dict(sensitivity=0.28, smoothing=1, margin=0.15, anchor="Palm (stable)", min_pinch=0.05, cooldown=0.3)


def hand(thumb_index_gap, cx=320, cy=240):
    pts = [(cx, cy)] * 21
    pts = list(pts)
    pts[0] = (cx, cy + 100); pts[9] = (cx, cy)          # hand size = 100
    pts[5] = (cx - 20, cy); pts[13] = (cx + 20, cy); pts[17] = (cx + 40, cy)
    pts[4] = (cx, cy - 50); pts[8] = (cx + thumb_index_gap, cy - 50)
    return pts


m = PinchMouse(); t = 0.0; log = []
for gap, x in [(80, 320), (10, 320), (10, 400), (10, 400), (80, 400), (80, 400)]:
    t += 0.2
    r = m.update(hand(gap, x), 640, 480, 1920, 1080, cfg, t, (0, 0))
    log.append((gap, r["pinching"], r["move"], r["click"]))
for l in log:
    print(l)

assert not log[0][1] and log[1][1]          # pinch starts when fingers touch
assert log[2][2][0] > log[1][2][0]          # cursor moves while pinching
assert log[4][3] and not log[5][3]          # exactly one click on release
assert "double" not in log[4]               # single-click version
r = m.update(None, 640, 480, 1920, 1080, cfg, 9, (0, 0))
assert not r["click"]                       # hand lost -> no click
print("ENGINE OK")
