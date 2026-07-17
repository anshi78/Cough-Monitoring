# scripts/download_coughvid_partial.py
# Downloads only first 500 files from COUGHVID
# instead of the full 20GB dataset
#
# Run: python scripts/download_coughvid_partial.py

import requests
import pandas as pd
from pathlib import Path
from tqdm import tqdm
import time
import io
import zipfile

class RemoteZipFile(io.RawIOBase):
    def __init__(self, url):
        self.url = url
        self.position = 0
        
        # Try HEAD first to get file size and final redirected URL
        print("Connecting to Zenodo and checking dataset size...")
        resp = requests.head(url, allow_redirects=True)
        if resp.status_code != 200:
            # Fallback to GET with Range request for a single byte
            resp = requests.get(url, headers={'Range': 'bytes=0-0'}, allow_redirects=True)
            if 'Content-Range' in resp.headers:
                self.size = int(resp.headers['Content-Range'].split('/')[-1])
            else:
                self.size = int(resp.headers.get('Content-Length', 0))
        else:
            self.size = int(resp.headers.get('Content-Length', 0))
            
        self.url = resp.url
        print(f"Dataset URL resolved to: {self.url}")
        print(f"Dataset total size: {self.size / (1024*1024*1024):.2f} GB")

    def seekable(self):
        return True

    def readable(self):
        return True

    def seek(self, offset, whence=io.SEEK_SET):
        if whence == io.SEEK_SET:
            self.position = offset
        elif whence == io.SEEK_CUR:
            self.position += offset
        elif whence == io.SEEK_END:
            self.position = self.size + offset
        return self.position

    def tell(self):
        return self.position

    def readinto(self, b):
        length = len(b)
        if self.position >= self.size:
            return 0
        end = min(self.position + length - 1, self.size - 1)
        headers = {'Range': f'bytes={self.position}-{end}'}
        resp = requests.get(self.url, headers=headers)
        data = resp.content
        b[:len(data)] = data
        self.position += len(data)
        return len(data)

SAVE_DIR = Path("datasets/raw/coughvid")
SAVE_DIR.mkdir(parents=True, exist_ok=True)

MAX_FILES = 500  # Change this if you want more

# Step 1: Initialize remote zip file
zip_url = "https://zenodo.org/api/records/4498364/files/public_dataset.zip/content"
rz = RemoteZipFile(zip_url)

meta_path = SAVE_DIR / "metadata_compiled.csv"

# Step 2: Extract just the metadata CSV first (tiny file)
print("Extracting COUGHVID metadata from ZIP...")
with zipfile.ZipFile(rz) as z:
    metadata_content = z.read("public_dataset/metadata_compiled.csv")
    with open(meta_path, 'wb') as f:
        f.write(metadata_content)
print(f"Success: Metadata saved to {meta_path}")

# Step 3: Read metadata and get list of UUIDs
meta = pd.read_csv(meta_path)
print(f"Total entries in metadata: {len(meta)}")

# Take first MAX_FILES entries
subset = meta.head(MAX_FILES)
print(f"Will extract first {MAX_FILES} files")

# Step 4: Extract audio files one by one from remote ZIP
downloaded = 0
failed = 0

print("Extracting audio files from remote ZIP...")
with zipfile.ZipFile(rz) as z:
    zip_files = set(z.namelist())
    
    for _, row in tqdm(subset.iterrows(), total=len(subset), desc="Extracting"):
        uuid = row.get('uuid', '')
        if not uuid:
            continue

        found = False
        # Try webm format first (most common in COUGHVID), then ogg
        for ext in ['.webm', '.ogg']:
            zip_filename = f"public_dataset/{uuid}{ext}"
            save_path = SAVE_DIR / f"{uuid}{ext}"

            # Skip if already downloaded
            if save_path.exists():
                downloaded += 1
                found = True
                break

            if zip_filename in zip_files:
                try:
                    content = z.read(zip_filename)
                    with open(save_path, 'wb') as f:
                        f.write(content)
                    downloaded += 1
                    found = True
                    break
                except Exception as e:
                    continue
        
        if not found:
            failed += 1

print(f"\nExtraction complete!")
print(f"   Extracted: {downloaded} files")
print(f"   Failed/Missing: {failed} files")
print(f"   Saved to: {SAVE_DIR}")