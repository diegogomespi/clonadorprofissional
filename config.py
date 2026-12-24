import os

APP_TITLE = "Clonador VS Pro"
APP_AUTHOR = "Diego Gomes"

# Pastas ja baixadas pelo colab_launcher; vazio = baixa direto da Hugging Face.
OMNI_MODEL = os.getenv("OMNI_LOCAL_PATH", "").strip() or "k2-fsa/OmniVoice"
VOX_MODEL = os.getenv("VOX_LOCAL_PATH", "").strip() or "openbmb/VoxCPM2"
ASR_MODEL = os.getenv("ASR_LOCAL_PATH", "").strip() or "openai/whisper-large-v3-turbo"
SIM_MODEL = "microsoft/wavlm-base-plus-sv"
USAR_VOX = os.getenv("USAR_VOX", "true").strip().lower() == "true"

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "").strip()
TELEGRAM_SEND_AUDIO = os.getenv("TELEGRAM_SEND_AUDIO", "true").strip().lower() == "true"
TELEGRAM_SILENT = os.getenv("TELEGRAM_SILENT", "false").strip().lower() == "true"
TELEGRAM_PROXY_URL = os.getenv("TELEGRAM_PROXY_URL", "").strip()
TELEGRAM_PROXY_SECRET = os.getenv("TELEGRAM_PROXY_SECRET", "").strip()

# Qualidade: mais passos = mais detalhe e mais demora.
OMNI_PASSOS = 48
OMNI_GUIA = 2.0
VOX_PASSOS = 15
VOX_GUIA = 2.0
TENTATIVAS = 2
REFERENCIA_MAX_SEGUNDOS = 12.0
