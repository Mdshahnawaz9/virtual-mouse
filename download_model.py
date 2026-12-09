"""Optional: download hand_landmarker.task manually  ->  python download_model.py"""
import os, urllib.request
URL = ("https://storage.googleapis.com/mediapipe-models/hand_landmarker/"
       "hand_landmarker/float16/1/hand_landmarker.task")
dst = os.path.join(os.path.dirname(os.path.abspath(__file__)), "models", "hand_landmarker.task")
os.makedirs(os.path.dirname(dst), exist_ok=True)
print("Downloading...")
urllib.request.urlretrieve(URL, dst)
print("Saved:", dst)
