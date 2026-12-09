import os
import time
import urllib.request

import cv2
import mediapipe as mp
import pyautogui
import streamlit as st
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision

from mouse_engine import HAND_CONNECTIONS, INDEX_TIP, THUMB_TIP, PinchMouse

# ------------------------------------------------------------------ setup
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH = os.path.join(BASE_DIR, "models", "hand_landmarker.task")
MODEL_URL = (
    "https://storage.googleapis.com/mediapipe-models/hand_landmarker/"
    "hand_landmarker/float16/1/hand_landmarker.task"
)

pyautogui.FAILSAFE = False
pyautogui.PAUSE = 0

st.set_page_config(page_title="Virtual Mouse", page_icon="🖱️", layout="wide")

st.markdown(
    """
<style>
.stApp {background: radial-gradient(circle at 20% 0%, #1b2440 0%, #0b1020 55%);}
header[data-testid="stHeader"] {background: transparent;}
.hero {padding: 6px 0 14px 0;}
.hero h1 {font-size: 2.3rem; margin: 0; color: #fff;}
.hero .grad {background: linear-gradient(90deg, #7cf7d4, #6aa8ff, #c58bff);
  -webkit-background-clip: text; -webkit-text-fill-color: transparent;}
.hero p {color: #9fb0d0; margin: 4px 0 0 0;}
.card {background: rgba(255,255,255,0.06); border: 1px solid rgba(255,255,255,0.10);
  border-radius: 16px; padding: 14px 16px; text-align: center; backdrop-filter: blur(6px);}
.card .lbl {color: #9fb0d0; font-size: 0.78rem; letter-spacing: .08em; text-transform: uppercase;}
.card .val {color: #fff; font-size: 1.55rem; font-weight: 700; margin-top: 4px;}
.green {color: #5dffb0 !important;} .red {color: #ff7b7b !important;}
.yellow {color: #ffd166 !important;} .grey {color: #8391ad !important;}
.guide {background: rgba(255,255,255,0.05); border-left: 4px solid #6aa8ff;
  border-radius: 10px; padding: 12px 16px; color: #d6e0f5; margin-top: 12px;}
section[data-testid="stSidebar"] {background: #0d1326;}
section[data-testid="stSidebar"] label, section[data-testid="stSidebar"] p,
section[data-testid="stSidebar"] span, section[data-testid="stSidebar"] h1,
section[data-testid="stSidebar"] h2, section[data-testid="stSidebar"] h3,
section[data-testid="stSidebar"] [data-testid="stWidgetLabel"] * {color: #eef3ff !important; opacity: 1 !important;}
section[data-testid="stSidebar"] [data-testid="stTickBarMin"],
section[data-testid="stSidebar"] [data-testid="stTickBarMax"] {color: #9fb0d0 !important;}
div[data-testid="stAlert"] {background: rgba(106,168,255,0.12) !important; border: 1px solid rgba(106,168,255,0.35);
  border-radius: 12px;}
div[data-testid="stAlert"] * {color: #eef3ff !important;}
</style>
""",
    unsafe_allow_html=True,
)

st.markdown(
    '<div class="hero"><h1>🖱️ <span class="grad">Virtual Mouse</span></h1>'
    "<p>Control your mouse with hand gestures &mdash; MediaPipe Hand Landmarker</p></div>",
    unsafe_allow_html=True,
)


@st.cache_resource(show_spinner="Downloading hand model (first run only)...")
def ensure_model():
    if not os.path.exists(MODEL_PATH):
        os.makedirs(os.path.dirname(MODEL_PATH), exist_ok=True)
        urllib.request.urlretrieve(MODEL_URL, MODEL_PATH)
    return MODEL_PATH


def card(label, value, cls=""):
    return f'<div class="card"><div class="lbl">{label}</div><div class="val {cls}">{value}</div></div>'


# ------------------------------------------------------------------ sidebar
with st.sidebar:
    st.header("⚙️ Controls")
    run = st.toggle("▶ Start Virtual Mouse", value=False)
    control = st.toggle("🖱️ Real mouse control ON", value=True,
                        help="When OFF, you only get a preview and the cursor will not move.")
    st.divider()
    sensitivity = st.slider("Pinch sensitivity", 0.15, 0.50, 0.28, 0.01,
                            help="Higher = a pinch is detected even when the fingers are farther apart.")
    smoothing = st.slider("Smoothness", 1, 12, 4,
                          help="Higher = smoother cursor but a bit slower.")
    margin = st.slider("Edge margin (%)", 5, 35, 15,
                       help="Ignores the edge of the camera frame so you can reach the screen corners easily.") / 100
    anchor = st.radio("Cursor follows", ["Palm (stable)", "Pinch point"],
                      help="Palm = cursor does not shift while clicking (recommended).")
    cooldown = st.slider("Click cooldown (sec)", 0.1, 1.0, 0.3, 0.05)
    st.divider()
    cam_index = st.number_input("Camera index", 0, 5, 0)
    show_box = st.checkbox("Show active area box", True)

cfg = dict(sensitivity=sensitivity, smoothing=smoothing, margin=margin,
           anchor=anchor, min_pinch=0.05, cooldown=cooldown)

# ------------------------------------------------------------------ layout
stat_cols = st.columns(4)
stat_ph = [c.empty() for c in stat_cols]
video_ph = st.empty()
st.markdown(
    '<div class="guide"><b>How to use:</b><br>'
    "👌 <b>Touch thumb + index finger (pinch)</b> → the cursor follows your hand<br>"
    "🖐️ <b>Separate your fingers (release)</b> → a <b>click</b> happens at that spot<br>"
    "✋ No pinch → the cursor is free, you can use your normal mouse too.</div>",
    unsafe_allow_html=True,
)


def draw_overlay(frame, pts, pinching, ratio, margin, show_box, click_flash, click_text="CLICK!"):
    h, w = frame.shape[:2]
    if show_box:
        x1, y1, x2, y2 = int(w * margin), int(h * margin), int(w * (1 - margin)), int(h * (1 - margin))
        cv2.rectangle(frame, (x1, y1), (x2, y2), (255, 200, 120), 2)
    if pts:
        ipts = [(int(x), int(y)) for x, y in pts]
        for a, b in HAND_CONNECTIONS:
            cv2.line(frame, ipts[a], ipts[b], (255, 255, 255), 2, cv2.LINE_AA)
        for p in ipts:
            cv2.circle(frame, p, 4, (255, 120, 80), -1, cv2.LINE_AA)
        col = (90, 255, 160) if pinching else (110, 110, 255)
        cv2.line(frame, ipts[THUMB_TIP], ipts[INDEX_TIP], col, 4, cv2.LINE_AA)
        cv2.circle(frame, ipts[THUMB_TIP], 10, col, -1, cv2.LINE_AA)
        cv2.circle(frame, ipts[INDEX_TIP], 10, col, -1, cv2.LINE_AA)
    label = "PINCH - moving" if pinching else "OPEN"
    cv2.putText(frame, label, (16, 36), cv2.FONT_HERSHEY_DUPLEX, 0.9,
                (90, 255, 160) if pinching else (230, 230, 230), 2, cv2.LINE_AA)
    if click_flash:
        cv2.putText(frame, click_text, (w // 2 - 200, h // 2), cv2.FONT_HERSHEY_DUPLEX, 2.0,
                    (80, 220, 255), 4, cv2.LINE_AA)
    return frame


def render_stats(ph, hand, pinching, ratio, fps, last_action):
    ph[0].markdown(card("Hand", "Detected" if hand else "Not found", "green" if hand else "red"), unsafe_allow_html=True)
    ph[1].markdown(card("Pinch", "TOUCH" if pinching else "OPEN", "green" if pinching else "grey"), unsafe_allow_html=True)
    ph[2].markdown(card("Distance", f"{ratio:.2f}" if ratio is not None else "--", "yellow"), unsafe_allow_html=True)
    ph[3].markdown(card("FPS · Last", f"{fps:.0f} · {last_action}"), unsafe_allow_html=True)


# ------------------------------------------------------------------ main loop
if not run:
    video_ph.info("Turn on **▶ Start Virtual Mouse** from the sidebar.")
    render_stats(stat_ph, False, False, None, 0, "-")
else:
    try:
        model_path = ensure_model()
    except Exception as e:
        st.error(f"Model download failed: {e}\n\nPlace `models/hand_landmarker.task` manually (see README).")
        st.stop()

    cap = cv2.VideoCapture(int(cam_index), cv2.CAP_DSHOW) if os.name == "nt" else cv2.VideoCapture(int(cam_index))
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
    if not cap.isOpened():
        st.error("Could not open the camera. Try another camera index or close other apps using it.")
        st.stop()

    options = vision.HandLandmarkerOptions(
        base_options=mp_python.BaseOptions(model_asset_path=model_path),
        running_mode=vision.RunningMode.VIDEO,
        num_hands=1,
        min_hand_detection_confidence=0.6,
        min_hand_presence_confidence=0.6,
        min_tracking_confidence=0.6,
    )
    landmarker = vision.HandLandmarker.create_from_options(options)
    engine = PinchMouse()
    screen_w, screen_h = pyautogui.size()

    t0 = time.time()
    last_ts = -1
    last_action, flash_until = "-", 0.0
    prev, fps, frame_no = time.time(), 0.0, 0

    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                st.warning("No frame received from the camera.")
                break
            frame = cv2.flip(frame, 1)
            frame = cv2.resize(frame, (960, 540))
            h, w = frame.shape[:2]

            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            ts = int((time.time() - t0) * 1000)
            ts = max(ts, last_ts + 1)
            last_ts = ts
            result = landmarker.detect_for_video(
                mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb), ts)

            pts = None
            if result.hand_landmarks:
                pts = [(lm.x * w, lm.y * h) for lm in result.hand_landmarks[0]]

            now = time.time()
            out = engine.update(pts, w, h, screen_w, screen_h, cfg, now,
                                pyautogui.position() if control else (screen_w // 2, screen_h // 2))

            if control:
                if out["move"]:
                    pyautogui.moveTo(out["move"][0], out["move"][1], _pause=False)
                if out["click"]:
                    pyautogui.click(_pause=False)
            if out["click"]:
                last_action, flash_until = "Click", now + 0.5
            elif out["pinching"]:
                last_action = "Move"

            frame = draw_overlay(frame, pts, out["pinching"], out["ratio"], margin, show_box, now < flash_until)
            video_ph.image(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB), output_format="JPEG")

            fps = 0.9 * fps + 0.1 * (1.0 / max(now - prev, 1e-3))
            prev = now
            frame_no += 1
            if frame_no % 4 == 0:
                render_stats(stat_ph, out["hand"], out["pinching"], out["ratio"], fps, last_action)
    finally:
        cap.release()
        landmarker.close()
