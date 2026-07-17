# scripts/download_freesound.py
# Downloads cough sounds from Freesound
# No API key needed for preview files
#
# Run: python scripts/download_freesound.py

import requests
from pathlib import Path
from tqdm import tqdm

SAVE_DIR = Path("datasets/raw/freesound_coughs")
SAVE_DIR.mkdir(parents=True, exist_ok=True)

# Direct preview URLs - these work without API key
COUGH_URLS = [
    "https://freesound.org/data/previews/531/531947_9497060-lq.mp3",
    "https://freesound.org/data/previews/414/414530_5121236-lq.mp3",
    "https://freesound.org/data/previews/414/414531_5121236-lq.mp3",
    "https://freesound.org/data/previews/235/235911_4019029-lq.mp3",
    "https://freesound.org/data/previews/207/207382_1575395-lq.mp3",
    "https://freesound.org/data/previews/370/370415_6880084-lq.mp3",
    "https://freesound.org/data/previews/370/370416_6880084-lq.mp3",
    "https://freesound.org/data/previews/209/209578_3616281-lq.mp3",
    "https://freesound.org/data/previews/113/113612_1771379-lq.mp3",
    "https://freesound.org/data/previews/113/113613_1771379-lq.mp3",
    "https://freesound.org/data/previews/531/531944_9497060-lq.mp3",
    "https://freesound.org/data/previews/531/531945_9497060-lq.mp3",
    "https://freesound.org/data/previews/531/531946_9497060-lq.mp3",
    "https://freesound.org/data/previews/404/404389_5121236-lq.mp3",
    "https://freesound.org/data/previews/404/404390_5121236-lq.mp3",
]

downloaded = 0
for url in tqdm(COUGH_URLS, desc="Downloading cough sounds"):
    filename = url.split("/")[-1]
    save_path = SAVE_DIR / filename

    if save_path.exists():
        downloaded += 1
        continue

    try:
        resp = requests.get(url, timeout=10)
        if resp.status_code == 200:
            with open(save_path, 'wb') as f:
                f.write(resp.content)
            downloaded += 1
    except Exception as e:
        print(f"Failed: {url} — {e}")

print(f"\nDownloaded {downloaded} cough sound files")
print(f"   Saved to: {SAVE_DIR}")