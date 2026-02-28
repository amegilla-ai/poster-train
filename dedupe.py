import os
import hashlib

def remove_duplicates(folder_path):
    unique_hashes = set()
    duplicates_count = 0
    
    # Get all files in the folder
    files = [f for f in os.listdir(folder_path) if os.path.isfile(os.path.join(folder_path, f))]
    
    print(f"Scanning {len(files)} files for duplicates...")

    for filename in files:
        file_path = os.path.join(folder_path, filename)
        
        # 1. Create a hash of the file content
        hasher = hashlib.md5()
        with open(file_path, 'rb') as f:
            # Read in chunks to handle large files without crashing RAM
            for chunk in iter(lambda: f.read(4096), b""):
                hasher.update(chunk)
        
        file_hash = hasher.hexdigest()

        # 2. Check if we've seen this 'fingerprint' before
        if file_hash in unique_hashes:
            print(f"Duplicate found: {filename} - Deleting...")
            os.remove(file_path)
            duplicates_count += 1
        else:
            unique_hashes.add(file_hash)

    print(f"Cleanup complete. Removed {duplicates_count} duplicate files.")

if __name__ == "__main__":
    input_dir = '/home/haidij/Projects/poster-images4training/National_Parks_WPA'
    remove_duplicates(input_dir)