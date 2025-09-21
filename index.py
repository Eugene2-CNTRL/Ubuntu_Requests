import os
import requests
from urllib.parse import urlparse
import uuid
import hashlib

def get_filename_from_url(url, content_type):
    path = urlparse(url).path
    filename = os.path.basename(path)
    # If filename empty or no extension, use content-type to guess extension
    if not filename or '.' not in filename:
        ext = content_type.split('/')[-1] if '/' in content_type else 'jpg'
        filename = f"image_{uuid.uuid4().hex}.{ext}"
    return filename

def calculate_hash(content):
    return hashlib.sha256(content).hexdigest()

def file_exists_with_hash(folder, content_hash):
    # Check if a file with this hash already exists in folder (e.g. via .sha256 sidecar file)
    hash_file = os.path.join(folder, f"{content_hash}.sha256")
    return os.path.exists(hash_file)

def save_hash_file(folder, content_hash):
    hash_file = os.path.join(folder, f"{content_hash}.sha256")
    with open(hash_file, 'w') as f:
        f.write(content_hash)

def main():
    urls_input = input("Enter image URLs separated by commas: ").strip()
    urls = [u.strip() for u in urls_input.split(',') if u.strip()]

    folder = "Fetched_Images"
    os.makedirs(folder, exist_ok=True)

    MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB max size

    for url in urls:
        try:
            # Use HEAD request first to check headers without downloading full content
            head_resp = requests.head(url, allow_redirects=True, timeout=10)
            head_resp.raise_for_status()

            content_type = head_resp.headers.get('Content-Type', '')
            content_length = head_resp.headers.get('Content-Length')

            # Check if content type is an image
            if not content_type.startswith('image/'):
                print(f"Skipping {url}: Content-Type {content_type} is not an image.")
                continue

            # Check file size if provided
            if content_length and int(content_length) > MAX_FILE_SIZE:
                print(f"Skipping {url}: File size {content_length} bytes exceeds limit.")
                continue

            # Now GET the full content
            response = requests.get(url, timeout=15)
            response.raise_for_status()

            content = response.content
            # Double check content size if HEAD did not provide length
            if len(content) > MAX_FILE_SIZE:
                print(f"Skipping {url}: Downloaded file size exceeds limit.")
                continue

            content_hash = calculate_hash(content)
            if file_exists_with_hash(folder, content_hash):
                print(f"Duplicate image detected for URL {url}, skipping download.")
                continue

            filename = get_filename_from_url(url, content_type)
            filepath = os.path.join(folder, filename)

            # If filename already exists, append hash to filename to avoid overwriting
            if os.path.exists(filepath):
                name, ext = os.path.splitext(filename)
                filename = f"{name}_{content_hash[:8]}{ext}"
                filepath = os.path.join(folder, filename)

            with open(filepath, 'wb') as f:
                f.write(content)

            # Save hash record
            save_hash_file(folder, content_hash)

            print(f"Downloaded and saved: {filepath}")

        except requests.exceptions.RequestException as e:
            print(f"Error fetching {url}: {e}")

if __name__ == "__main__":
    main()
