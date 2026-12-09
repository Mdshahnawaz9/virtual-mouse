# 🖱️ Virtual Mouse (MediaPipe + Streamlit)

Touch thumb + index finger to move the cursor. Release the fingers to click.

## Run steps
1. Install Python 3.9–3.12.
2. Open a terminal in this folder:
   - Windows: `pip install -r requirements.txt` then `streamlit run app.py`
3. In the browser sidebar, turn on **▶ Start Virtual Mouse**.

## Model file
`models/hand_landmarker.task` is downloaded automatically on first run (internet needed).
If that fails, run `python download_model.py`, or download it from the link below and put it in `models/`:
https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task

## Rules
| Gesture | Action |
|---|---|
| Thumb + index touching (pinch) | Cursor moves with your hand |
| Release the pinch | One left click at the cursor position |
| No pinch | Cursor is free, normal mouse works |
| Hand leaves the camera view | Nothing happens (no accidental click) |

## Tips
- Keep your hand 40-60 cm from the camera, in good light.
- Cursor shaking → increase **Smoothness**.
- Pinch not detected → increase **Pinch sensitivity**.
- Can't reach screen corners → increase **Edge margin**.
- Mac: allow Camera and Accessibility permissions in System Settings → Privacy.
- To only test, turn **Real mouse control** OFF.

## Files
- `app.py` – Streamlit UI + camera loop
- `mouse_engine.py` – pinch/release logic
- `test_engine.py` – logic test (`python test_engine.py`)
