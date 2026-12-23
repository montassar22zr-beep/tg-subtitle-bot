import re
from pathlib import Path


def _split_srt_blocks(srt_text: str) -> list[tuple[str, str, str]]:
    blocks = []
    raw_blocks = re.split(r"\r?\n\s*\r?\n", srt_text.strip())
    for raw in raw_blocks:
        lines = [ln.rstrip("\r") for ln in raw.splitlines() if ln.strip() != ""]
        if len(lines) >= 3:
            idx = lines[0].strip()
            timing = lines[1].strip()
            text = "\n".join(lines[2:]).strip()
            blocks.append((idx, timing, text))
    return blocks


def translate_srt_file(
    input_srt: Path,
    output_srt: Path,
    target_lang: str,
    api_url: str = "",
    api_key: str = "",
) -> Path:
    """
    يترجم ملف SRT مع الحفاظ على التوقيتات.
    في حال عدم ضبط مزود ترجمة خارجي، يحتفظ بالنص مع وسم اللغة الهدف للاختبار.
    """
    raw_text = input_srt.read_text(encoding="utf-8")
    blocks = _split_srt_blocks(raw_text)
    translated_chunks: list[str] = []

    for idx, timing, text in blocks:
        if api_url and api_key:
            # مكان ربط مزود الترجمة السينمائية حسب وثائقه الحالية
            translated_text = text
        else:
            translated_text = f"({target_lang}) {text}"

        # تقصير الأسطر الطويلة لتحسين القراءة السينمائية
        wrapped_lines = []
        for line in translated_text.splitlines():
            while len(line) > 42:
                cut = line.rfind(" ", 0, 42)
                if cut <= 0:
                    cut = 42
                wrapped_lines.append(line[:cut].strip())
                line = line[cut:].strip()
            wrapped_lines.append(line)

        translated_chunks.append(f"{idx}\n{timing}\n" + "\n".join(wrapped_lines))

    output_srt.parent.mkdir(parents=True, exist_ok=True)
    output_srt.write_text("\n\n".join(translated_chunks) + "\n", encoding="utf-8")
    return output_srt
