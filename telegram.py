"""Envio do audio aprovado para o Telegram (mesma logica do Clonador VS Studio)."""
import html
import os
import tempfile

import requests
from pydub import AudioSegment

import config


def telegram_enabled():
    return bool(
        config.TELEGRAM_SEND_AUDIO
        and config.TELEGRAM_BOT_TOKEN.strip()
        and config.TELEGRAM_CHAT_ID.strip()
    )


def telegram_proxy_enabled():
    return bool(config.TELEGRAM_SEND_AUDIO and config.TELEGRAM_PROXY_URL.strip())


def convert_wav_to_mp3(wav_path, caption="audio"):
    mp3_name = f"Off_VS_{os.getpid()}.mp3"
    mp3_path = os.path.join(tempfile.gettempdir(), mp3_name)
    audio_segment = AudioSegment.from_wav(wav_path)
    audio_segment.export(mp3_path, format="mp3", bitrate="192k")
    return mp3_path


def build_telegram_code_message(text):
    safe_text = (text or "").strip() or f"Audio gerado pelo {config.APP_TITLE}"
    return f"<pre>{html.escape(safe_text[:4000])}</pre>"


def send_text_to_telegram(text):
    if not telegram_enabled():
        return

    response = requests.post(
        f"https://api.telegram.org/bot{config.TELEGRAM_BOT_TOKEN}/sendMessage",
        data={
            "chat_id": config.TELEGRAM_CHAT_ID,
            "text": build_telegram_code_message(text),
            "parse_mode": "HTML",
            "disable_notification": "true" if config.TELEGRAM_SILENT else "false",
        },
        timeout=180,
    )

    response.raise_for_status()
    payload = response.json()
    if not payload.get("ok"):
        raise RuntimeError(payload.get("description", "Falha ao enviar texto para o Telegram"))


def send_audio_to_telegram(file_path, caption=""):
    if not telegram_enabled():
        return

    with open(file_path, "rb") as audio_file:
        file_name = os.path.basename(file_path)
        response = requests.post(
            f"https://api.telegram.org/bot{config.TELEGRAM_BOT_TOKEN}/sendAudio",
            data={
                "chat_id": config.TELEGRAM_CHAT_ID,
                "caption": f"{config.APP_AUTHOR} - {config.APP_TITLE}"[:1024],
                "disable_notification": "true" if config.TELEGRAM_SILENT else "false",
                "title": config.APP_TITLE,
                "performer": config.APP_AUTHOR,
            },
            files={"audio": (file_name, audio_file, "audio/mpeg")},
            timeout=180,
        )

    response.raise_for_status()
    payload = response.json()
    if not payload.get("ok"):
        raise RuntimeError(payload.get("description", "Falha ao enviar para o Telegram"))

    send_text_to_telegram(caption)


def send_text_to_worker_proxy(text):
    if not telegram_proxy_enabled():
        return

    headers = {}
    if config.TELEGRAM_PROXY_SECRET:
        headers["x-worker-secret"] = config.TELEGRAM_PROXY_SECRET

    response = requests.post(
        config.TELEGRAM_PROXY_URL,
        data={
            "mode": "text",
            "text": text,
            "disable_notification": "true" if config.TELEGRAM_SILENT else "false",
        },
        headers=headers,
        timeout=180,
    )

    response.raise_for_status()
    payload = response.json()
    if not payload.get("ok"):
        raise RuntimeError(payload.get("error", "Falha ao enviar texto para o Worker do Cloudflare"))


def send_audio_to_worker_proxy(file_path, caption=""):
    if not telegram_proxy_enabled():
        return

    headers = {}
    if config.TELEGRAM_PROXY_SECRET:
        headers["x-worker-secret"] = config.TELEGRAM_PROXY_SECRET

    with open(file_path, "rb") as audio_file:
        response = requests.post(
            config.TELEGRAM_PROXY_URL,
            data={
                "caption": (caption or f"Audio gerado pelo {config.APP_TITLE}")[:1024],
                "title": config.APP_TITLE,
                "performer": config.APP_AUTHOR,
                "disable_notification": "true" if config.TELEGRAM_SILENT else "false",
                "filename": os.path.basename(file_path),
            },
            files={"audio": (os.path.basename(file_path), audio_file, "audio/mpeg")},
            headers=headers,
            timeout=180,
        )

    response.raise_for_status()
    payload = response.json()
    if not payload.get("ok"):
        raise RuntimeError(payload.get("error", "Falha ao enviar para o Worker do Cloudflare"))

    send_text_to_worker_proxy(caption)


def notify_approved_download(file_path, caption=""):
    if not telegram_proxy_enabled() and not telegram_enabled():
        return ""
    if not file_path or not os.path.exists(file_path):
        return ""
    mp3_path = None
    try:
        mp3_path = convert_wav_to_mp3(file_path, caption=caption)
        if telegram_proxy_enabled():
            send_audio_to_worker_proxy(mp3_path, caption=caption)
        else:
            send_audio_to_telegram(mp3_path, caption=caption)
    finally:
        if mp3_path and os.path.exists(mp3_path):
            try:
                os.remove(mp3_path)
            except OSError:
                pass
    return ""
