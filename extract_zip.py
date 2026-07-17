# scripts/extract_zip.py
import zipfile
from pathlib import Path
from tqdm import tqdm

def extract_zips(directory):
    directory = Path(directory)
    zip_files = list(directory.glob("*.zip"))
    
    if not zip_files:
        print(f"No .zip files found in {directory}")
        return

    for zip_path in zip_files:
        # Create a directory with the same name as the zip (without the .zip extension)
        dest_dir = zip_path.parent / zip_path.stem
        dest_dir.mkdir(parents=True, exist_ok=True)
        
        print(f"Connecting to ZIP archive: {zip_path.name}")
        with zipfile.ZipFile(zip_path, 'r') as zip_ref:
            members = zip_ref.namelist()
            total_files = len(members)
            
            print(f"Extracting {total_files} files to {dest_dir}...")
            # Extract with a progress bar using tqdm
            for member in tqdm(members, desc="Extracting"):
                try:
                    zip_ref.extract(member, path=dest_dir)
                except Exception as e:
                    print(f"\nError extracting {member}: {e}")
                    
        print(f"Success: Extracted {zip_path.name} to {dest_dir}\n")

if __name__ == "__main__":
    extract_zips("datasets/raw")
