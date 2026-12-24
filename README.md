# Clonador VS Pro

[Abrir no Google Colab](https://colab.research.google.com/github/diegogomespi/clonadorprofissional/blob/main/clonador_vs_pro_colab.ipynb)

1. Selecione `T4 GPU` e rode a célula.
2. Suba de 5 a 12 segundos de fala limpa, escreva o texto e clique em **GERAR ÁUDIO**.
3. Ouça os dois motores e fique com o melhor. Em cada um já vem a tentativa mais parecida com a referência.

| Motor | Ponto forte | Licença |
|---|---|---|
| OmniVoice 0.2.1 | mais parecido em português | **CC-BY-NC: modelo só para uso não comercial** |
| VoxCPM2 2.0.3 | som de 48 kHz e menos erro de palavra | Apache 2.0, pode usar em trabalho comercial |

Os modelos vêm da página oficial. Se ela falhar, o OmniVoice e o Whisper vêm da cópia no Google Drive.

**Telegram:** no Colab, abra Secrets (ícone da chave) e crie `TELEGRAM_PROXY_SECRET`. Sem ele, só o envio ao Telegram fica desligado.

Use apenas vozes com autorização do dono.
