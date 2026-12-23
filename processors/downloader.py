import os
import re
import urllib.request
from pathlib import Path


def extract_drive_file_id(url: str) -> str | None:
    patterns = [
        r"/file/d/([a-zA-Z0-9_-]+)",
        r"[?&]id=([a-zA-Z0-9_-]+)",
        r"/open\?id=([a-zA-Z0-9_-]+)",
    ]
    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            return match.group(1)
    return None


def download_public_drive_video(url: str, dest_dir: str) -> Path:
    file_id = extract_drive_file_id(url)
    if not file_id:
        raise ValueError("رابط Google Drive غير صالح أو لا يحتوي على معرف ملف.")

    Path(dest_dir).mkdir(parents=True, exist_ok=True)
    output_path = Path(dest_dir) / "input_video.mp4"
    download_url = f"https://drive.google.com/uc?export=download&id={file_id}"

    req = urllib.request.Request(
        download_url,
        headers={"User-Agent": "Mozilla/5.0"},
    )
    with urllib.request.urlopen(req, timeout=120) as resp, open(output_path, "wb") as out:
        content_type = resp.headers.get("Content-Type", "")
        if "text/html" in content_type.lower():
            raise RuntimeError(
                "تعذر تنزيل الفيديو مباشرة. تأكد أن صلاحية الرابط هي Anyone with the link."
            )
        while True:
            chunk = resp.read(1024 * 512)
            if not chunk:
                break
            out.write(chunk)

    if not output_path.exists() or output_path.stat().st_size == 0:
        raise RuntimeError("الملف المحمّل من Google Drive فارغ.")
    return output_path
