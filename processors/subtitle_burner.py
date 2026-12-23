import shutil
import subprocess
from pathlib import Path


def _escape_ffmpeg_path(path: Path) -> str:
    s = str(path.resolve())
    s = s.replace("\\", "/").replace(":", "\\:").replace("'", "\\'")
    return s


def burn_subtitles(
    video_path: Path,
    srt_path: Path,
    output_video_path: Path,
    font_path: str,
) -> Path:
    if shutil.which("ffmpeg") is None:
        raise RuntimeError("FFmpeg غير مثبت في بيئة التشغيل.")

    output_video_path.parent.mkdir(parents=True, exist_ok=True)
    escaped_srt = _escape_ffmpeg_path(srt_path)

    # ضبط ASS/Subtitles لدمج الترجمة في الأسفل مع خلفية شبه شفافة ومنع تقطّع الحروف العربية
    force_style = (
        "FontName=Noto Sans Arabic,"
        "FontSize=20,"
        "PrimaryColour=&H00FFFFFF,"
        "BackColour=&H80000000,"
        "BorderStyle=4,"
        "Outline=0,"
        "Shadow=0,"
        "Alignment=2,"
        "MarginV=28"
    )

    vf_filter = f"subtitles='{escaped_srt}':force_style='{force_style}'"
    font_file = Path(font_path)
    if font_file.exists():
        vf_filter = f"subtitles='{escaped_srt}':fontsdir='{_escape_ffmpeg_path(font_file.parent)}':force_style='{force_style}'"

    cmd = [
        "ffmpeg",
        "-y",
        "-i",
        str(video_path),
        "-vf",
        vf_filter,
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-crf",
        "23",
        "-c:a",
        "aac",
        "-b:a",
        "128k",
        "-movflags",
        "+faststart",
        str(output_video_path),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"فشل دمج الترجمة عبر FFmpeg: {proc.stderr[-500:]}")
    return output_video_path
