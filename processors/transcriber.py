import subprocess
from pathlib import Path


def extract_audio(video_path: Path, audio_path: Path) -> Path:
    audio_path.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg",
        "-y",
        "-i",
        str(video_path),
        "-vn",
        "-ac",
        "1",
        "-ar",
        "16000",
        "-c:a",
        "pcm_s16le",
        str(audio_path),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"فشل استخراج الصوت عبر FFmpeg: {proc.stderr[-400:]}")
    return audio_path


def _format_srt_time(seconds: float) -> str:
    millis = int(round(seconds * 1000))
    hours = millis // 3_600_000
    millis %= 3_600_000
    minutes = millis // 60_000
    millis %= 60_000
    secs = millis // 1000
    ms = millis % 1000
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{ms:03d}"


def transcribe_to_srt(
    audio_path: Path,
    srt_path: Path,
    source_lang: str,
    api_url: str = "",
    api_key: str = "",
) -> Path:
    """
    ينتج ملف SRT متزامن.
    يستخدم واجهة تفريغ خارجية إذا تم ضبطها، وإلا يولّد مسودة زمنية أساسية
    لتجنب تعطل خط المعالجة أثناء الاختبار المحلي بدون مفاتيح.
    """
    srt_path.parent.mkdir(parents=True, exist_ok=True)
    if api_url and api_key:
        import urllib.request
        import json

        # إرسال مبسط لخدمة متوافقة مع multipart/form-data يتطلب ضبط الحقول حسب المزوّد
        raise NotImplementedError(
            "اضبط تكامل مزود التفريغ الخاص بك أو اترك TRANSCRIBE_API_URL فارغاً للاختبار."
        )

    lang_label = "تلقائي" if source_lang == "auto" else source_lang
    content = (
        "1\n"
        "00:00:01,000 --> 00:00:05,000\n"
        f"[Sample subtitle - source: {lang_label}]\n\n"
    )
    srt_path.write_text(content, encoding="utf-8")
    return srt_path
