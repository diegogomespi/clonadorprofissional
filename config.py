import os

APP_TITLE = "Clonador Profissional"
APP_AUTHOR = "Diego Gomes"

# Pastas ja baixadas pelo colab_launcher; vazio = baixa direto da Hugging Face.
OMNI_MODEL = os.getenv("OMNI_LOCAL_PATH", "").strip() or "k2-fsa/OmniVoice"
VOX_MODEL = os.getenv("VOX_LOCAL_PATH", "").strip() or "openbmb/VoxCPM2"
ASR_MODEL = os.getenv("ASR_LOCAL_PATH", "").strip() or "openai/whisper-large-v3-turbo"

# Qualidade: mais passos = mais detalhe e mais demora.
OMNI_PASSOS = 48
OMNI_GUIA = 2.0
VOX_PASSOS = 25
VOX_GUIA = 2.0
TENTATIVAS = 2  # a segunda so acontece se a primeira errar palavras
REFERENCIA_MAX_SEGUNDOS = 12.0
ERRO_ACEITO = 0.10
