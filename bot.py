import asyncio
import shutil
import uuid
from pathlib import Path

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

from config import load_settings
from processors.downloader import download_public_drive_video
from processors.drive_client import upload_video_to_drive
from processors.subtitle_burner import burn_subtitles
from processors.transcriber import extract_audio, transcribe_to_srt
from processors.translator import translate_srt_file

SOURCE_LANGS = [
    ("تلقائي (Auto)", "auto"),
    ("يابانية", "ja"),
    ("إنجليزية", "en"),
    ("فرنسية", "fr"),
]

TARGET_LANGS = [
    ("العربية", "ar"),
    ("الإنجليزية", "en"),
    ("الفرنسية", "fr"),
]

DELIVERY_MODES = [
    ("داخل تيليجرام (<=50MB)", "telegram"),
    ("رابط Google Drive عام", "drive"),
]


def build_source_keyboard() -> InlineKeyboardMarkup:
    rows = [
        [InlineKeyboardButton(label, callback_data=f"src:{code}")]
        for label, code in SOURCE_LANGS
    ]
    return InlineKeyboardMarkup(rows)


def build_target_keyboard() -> InlineKeyboardMarkup:
    rows = [
        [InlineKeyboardButton(label, callback_data=f"tgt:{code}")]
        for label, code in TARGET_LANGS
    ]
    return InlineKeyboardMarkup(rows)


def build_delivery_keyboard() -> InlineKeyboardMarkup:
    rows = [
        [InlineKeyboardButton(label, callback_data=f"dlv:{mode}")]
        for label, mode in DELIVERY_MODES
    ]
    return InlineKeyboardMarkup(rows)


async def start_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    msg = (
        "أهلاً بك في بوت دمج الترجمة السينمائية.\n\n"
        "• الحد الأقصى لاستقبال الفيديو مباشرة في تيليجرام: 20MB.\n"
        "• للفيديوهات الأكبر: أرسل رابط Google Drive عام (Anyone with the link).\n"
        "• الإرسال المباشر داخل تيليجرام يدعم حتى 50MB، وما زاد يُرفع تلقائياً إلى Drive.\n"
        "• مدة الانتظار تعتمد على طول الفيديو وسرعة المعالج، وقد تتوقف المعالجة عند الضغط.\n\n"
        "اختر اللغة الأصلية للفيديو للبدء:"
    )
    await update.message.reply_text(msg, reply_markup=build_source_keyboard())


async def callback_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    data = query.data or ""

    if data.startswith("src:"):
        context.user_data["src_lang"] = data.split(":", 1)[1]
        await query.edit_message_text(
            "تم اختيار اللغة الأصلية. الآن اختر لغة الترجمة المطلوبة:",
            reply_markup=build_target_keyboard(),
        )
    elif data.startswith("tgt:"):
        context.user_data["tgt_lang"] = data.split(":", 1)[1]
        await query.edit_message_text(
            "تم اختيار لغة الترجمة. الآن اختر طريقة التسليم المفضلة:",
            reply_markup=build_delivery_keyboard(),
        )
    elif data.startswith("dlv:"):
        context.user_data["delivery"] = data.split(":", 1)[1]
        await query.edit_message_text(
            "جاهز! أرسل الآن ملف الفيديو مباشرة (بحد أقصى 20MB) أو أرسل رابط Google Drive عام."
        )


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    settings = load_settings()
    src_lang = context.user_data.get("src_lang", "auto")
    tgt_lang = context.user_data.get("tgt_lang", "ar")
    delivery = context.user_data.get("delivery", "telegram")

    job_id = uuid.uuid4().hex[:10]
    job_dir = Path(settings.temp_root) / job_id
    job_dir.mkdir(parents=True, exist_ok=True)

    status_msg = await update.message.reply_text(
        "تم استلام الطلب. جاري التحقق من المصدر وبدء المعالجة..."
    )

    try:
        video_path = job_dir / "input_video.mp4"

        if update.message.video or update.message.document:
            media = update.message.video or update.message.document
            file_size = media.file_size or 0
            if file_size > settings.max_tg_download_bytes:
                await status_msg.edit_text(
                    "حجم الفيديو يتجاوز 20MB وهو الحد الأقصى للاستقبال المباشر في تيليجرام. "
                    "يرجى رفع الفيديو إلى Google Drive وتفعيل (Anyone with the link) ثم إرسال الرابط."
                )
                return
            tg_file = await context.bot.get_file(media.file_id)
            await tg_file.download_to_drive(custom_path=str(video_path))
        else:
            text = (update.message.text or "").strip()
            if "drive.google.com" not in text:
                await status_msg.edit_text(
                    "أرسل ملف فيديو (حتى 20MB) أو رابط Google Drive عام بصلاحية Anyone with the link."
                )
                return
            video_path = await asyncio.to_thread(
                download_public_drive_video, text, str(job_dir)
            )

        await status_msg.edit_text("جاري استخراج الصوت وتوليد ملف الترجمة (.srt)...")
        audio_path = job_dir / "audio.wav"
        raw_srt = job_dir / "raw.srt"
        translated_srt = job_dir / "translated.srt"
        output_video = job_dir / "output_subtitled.mp4"

        await asyncio.to_thread(extract_audio, video_path, audio_path)
        await asyncio.to_thread(
            transcribe_to_srt,
            audio_path,
            raw_srt,
            src_lang,
            settings.transcribe_api_url,
            settings.transcribe_api_key,
        )

        await status_msg.edit_text("جاري ترجمة النص ودمج الترجمة داخل الفيديو...")
        await asyncio.to_thread(
            translate_srt_file,
            raw_srt,
            translated_srt,
            tgt_lang,
            settings.translate_api_url,
            settings.translate_api_key,
        )
        await asyncio.to_thread(
            burn_subtitles,
            video_path,
            translated_srt,
            output_video,
            settings.font_path,
        )

        out_size = output_video.stat().st_size
        force_drive = out_size > settings.max_tg_upload_bytes or delivery == "drive"

        if force_drive:
            await status_msg.edit_text(
                "حجم الفيديو يتجاوز 50MB أو اخترت Drive؛ جاري الرفع إلى Google Drive..."
            )
            link = await asyncio.to_thread(
                upload_video_to_drive,
                output_video,
                settings.drive_service_account_json,
                settings.drive_folder_id,
            )
            await update.message.reply_text(f"اكتمل الدمج! رابط الفيديو العام:\n{link}")
        else:
            await status_msg.edit_text("جاري إرسال الفيديو المترجم داخل تيليجرام...")
            with open(output_video, "rb") as f:
                await update.message.reply_video(video=f, supports_streaming=True)

        await status_msg.delete()
    except Exception as exc:
        await status_msg.edit_text(f"حدث خطأ أثناء المعالجة: {exc}")
    finally:
        shutil.rmtree(job_dir, ignore_errors=True)


def main() -> None:
    settings = load_settings()
    app = Application.builder().token(settings.bot_token).build()
    app.add_handler(CommandHandler("start", start_cmd))
    app.add_handler(CallbackQueryHandler(callback_handler))
    app.add_handler(MessageHandler(filters.ALL & ~filters.COMMAND, handle_message))
    app.run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    main()
