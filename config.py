import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    bot_token: str
    max_tg_download_bytes: int = 20 * 1024 * 1024
    max_tg_upload_bytes: int = 50 * 1024 * 1024
    temp_root: str = "/tmp/tg_sub_jobs"
    font_path: str = "/app/assets/fonts/NotoSansArabic-Regular.ttf"
    drive_folder_id: str = ""
    drive_service_account_json: str = ""
    transcribe_api_url: str = ""
    transcribe_api_key: str = ""
    translate_api_url: str = ""
    translate_api_key: str = ""


def load_settings() -> Settings:
    token = os.getenv("BOT_TOKEN", "").strip()
    if not token:
        raise RuntimeError("BOT_TOKEN is required in environment variables.")
    return Settings(
        bot_token=token,
        temp_root=os.getenv("TEMP_ROOT", "/tmp/tg_sub_jobs").strip(),
        font_path=os.getenv("FONT_PATH", "/app/assets/fonts/NotoSansArabic-Regular.ttf").strip(),
        drive_folder_id=os.getenv("DRIVE_FOLDER_ID", "").strip(),
        drive_service_account_json=os.getenv("DRIVE_SERVICE_ACCOUNT_JSON", "").strip(),
        transcribe_api_url=os.getenv("TRANSCRIBE_API_URL", "").strip(),
        transcribe_api_key=os.getenv("TRANSCRIBE_API_KEY", "").strip(),
        translate_api_url=os.getenv("TRANSLATE_API_URL", "").strip(),
        translate_api_key=os.getenv("TRANSLATE_API_KEY", "").strip(),
    )
