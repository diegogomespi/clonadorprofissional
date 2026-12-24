import html
import shutil
import os
import subprocess
import sys
import time
import traceback

import IPython.display as display
from IPython.display import clear_output


INSTALL_STEPS = [
    ("Preparando ambiente", 5),
    ("Instalando dependencias", 30),
    ("Baixando modelo", 55),
    ("Carregando aplicacao", 82),
    ("Publicando interface", 97),
]

INSTALL_LOGS = []
DISPLAY_HANDLE = None
LAST_UPDATE = 0.0

MODEL_DOWNLOADS = [
    {
        "name": "ASR Whisper Large V3 Turbo",
        "base_dir": "/content/models/ASR/whisper-large-v3-turbo",
        "required": ["config.json", "model.safetensors", "tokenizer.json"],
        "files": [
            ("1sRQcWhWMZ27o476c83bK-OvbtQkeaSOz", "added_tokens.json"),
            ("1yYjItrxHj3NtKRelZEL7dgWFJbkWqIlZ", "config.json"),
            ("1qG6I6imQ9k7U0fcDLtAqj6HEdc-Jf6AX", "generation_config.json"),
            ("1V3KcbMd4-cWMGr6GPqOQHXXkIhv7NlLR", "merges.txt"),
            ("1L6W1dpkYL3xBusgoiwumrT6ZznTJ2v1g", "model.safetensors"),
            ("1Tps6ziAc7R7ldW8JC27TqacjeZ3iPQKq", "normalizer.json"),
            ("1RCx4D3S1vqawZ8dtQRJMOZNkFTt8CFwc", "preprocessor_config.json"),
            ("17wnfI_wQOpM9SGeriJB6hEWYakyL33gD", "special_tokens_map.json"),
            ("1tqCpOZQQSo3SE9h4hjatIUfX25WnBYYK", "tokenizer_config.json"),
            ("17SyjSt-Ihjn1M3GeLhJvhnWv6-EPCA2D", "tokenizer.json"),
            ("15oBGi089sPyMmjfeCm5YZSoKeBgXsy8p", "vocab.json"),
        ],
    },
    {
        "name": "OmniVoice",
        "base_dir": "/content/models/OmniVoice",
        "required": ["config.json", "model.safetensors", "tokenizer.json", "audio_tokenizer/model.safetensors"],
        "files": [
            ("1qdeNiWdU_hvEpGgID57F6c0o6sf3xn_E", "audio_tokenizer/config.json"),
            ("1qnwO3-zICrbjF9A62wuVveUkWI6LI-fx", "audio_tokenizer/model.safetensors"),
            ("18mL4eJovoi6bKZYrO44894WXZnpXYGiD", "audio_tokenizer/preprocessor_config.json"),
            ("1EVY3RuvQIPAK09oUxEIIYOQKCz2YdSUd", "chat_template.jinja"),
            ("1IGsMJ9W7wgbjh5ih_LPFKvZcKfr822fk", "config.json"),
            ("1UbgN0LNbiC7RUxzY-n_gJMayOiK7P5B1", "model.safetensors"),
            ("1J1kDT1ITZL8TV1Ie66SH9sHf14dlfkcR", "tokenizer_config.json"),
            ("1jz6am42DswfayygIfCEn2CsZhetvCZo-", "tokenizer.json"),
        ],
    },
]


def append_log(message):
    if message is None:
        return
    text = str(message).replace("\r\n", "\n").replace("\r", "\n")
    for line in text.split("\n"):
        line = line.rstrip()
        if not line:
            continue
        INSTALL_LOGS.append(line)
    if len(INSTALL_LOGS) > 200:
        del INSTALL_LOGS[:-200]


def render_loading(stage, detail="", progress=0, error=None):
    safe_logs = "<br>".join(html.escape(line) for line in INSTALL_LOGS[-24:])
    full_log_text = "\n".join(INSTALL_LOGS)
    safe_log_value = html.escape(full_log_text, quote=True)
    safe_stage = html.escape(stage)
    safe_detail = html.escape(error) if error else html.escape(detail)
    color = "#ef4444" if error else "#8b5cf6"
    progress = max(0, min(100, int(progress)))
    step_cards = "".join(
        f"""
        <div style='padding:12px 14px; border-radius:14px; background:linear-gradient(180deg, #171125 0%, #120d1e 100%); border:1px solid #2b1d47; color:#d8c8f5; font-size:13px; box-shadow: inset 0 1px 0 rgba(255,255,255,0.04);'>
          <div style='opacity:0.92; margin-bottom:6px;'>{html.escape(name)}</div>
          <strong style='color:white; font-size:18px; letter-spacing:0.02em;'>{pct}%</strong>
        </div>
        """
        for name, pct in INSTALL_STEPS
    )
    return f"""
<div style='background: radial-gradient(circle at top, #130d22 0%, #09070f 58%); padding: 34px; border-radius: 22px; text-align: center; font-family: Inter, sans-serif; max-width: 920px; margin: 0 auto; border: 1px solid #221535; box-shadow: 0 24px 60px rgba(0,0,0,0.45); position:relative; overflow:hidden;'>
  <div style='position:absolute; inset:-120px auto auto -80px; width:220px; height:220px; background:rgba(139,92,246,0.10); filter:blur(40px); border-radius:50%;'></div>
  <div style='position:absolute; inset:auto -60px -80px auto; width:220px; height:220px; background:rgba(99,102,241,0.08); filter:blur(42px); border-radius:50%;'></div>
  <div style='position:relative; display:flex; align-items:center; justify-content:center; gap:12px; margin-bottom: 8px;'>
    <div style='width:18px; height:18px; border-radius:50%; background:{color}; box-shadow:0 0 20px {color};'></div>
    <h2 style='color: white; margin: 0; font-size: 2.1em; font-weight: 700; letter-spacing:-0.02em;'>Clonador VS Pro</h2>
  </div>
  <p style='color: #b9a3dd; margin: 0 0 18px 0; font-size: 15px;'>By Diego Gomes</p>
  <div style='position:relative; background:#130d1f; border:1px solid #2b1d47; border-radius:999px; overflow:hidden; height:18px; margin: 0 auto 18px auto; max-width: 700px; box-shadow: inset 0 1px 4px rgba(0,0,0,0.35);'>
    <div style='height:100%; width:{progress}%; background:linear-gradient(90deg, #6d28d9 0%, #a78bfa 100%); transition: width 0.3s ease;'></div>
  </div>
  <div style='position:relative; color:#f3edff; font-size: 2em; font-weight: 700; margin-bottom: 8px; letter-spacing:-0.02em;'>{safe_stage}</div>
  <div style='position:relative; color:#a78bfa; font-size: 15px; margin-bottom: 20px; min-height: 20px;'>{safe_detail}</div>
  <div style='display:grid; grid-template-columns: repeat(5, minmax(0, 1fr)); gap: 12px; margin: 0 auto 20px auto; max-width: 760px; position:relative;'>
    {step_cards}
  </div>
  <div style='display:flex; align-items:center; justify-content:space-between; gap:12px; margin-bottom:10px; position:relative;'>
    <div style='color:#e9ddff; font-size:15px; font-weight:600;'>Log completo da instalacao</div>
    <button onclick="navigator.clipboard.writeText(document.getElementById('log-completo').value)" style='background:linear-gradient(180deg, #221535 0%, #171024 100%); color:#ffffff; border:1px solid #3a2460; border-radius:10px; padding:9px 14px; cursor:pointer; font-weight:600;'>Copiar log</button>
  </div>
  <div style='text-align:left; background:#05030a; border:1px solid #221535; color:#d1c4eb; padding:16px; border-radius:16px; min-height:230px; max-height:340px; overflow:auto; font-family: Consolas, monospace; font-size: 12px; line-height: 1.55; box-shadow: inset 0 1px 0 rgba(255,255,255,0.03); position:relative;'>
    {safe_logs or 'Aguardando inicio da instalacao...'}
  </div>
  <textarea id='log-completo' style='position:absolute; left:-9999px; top:-9999px;'>{safe_log_value}</textarea>
</div>
"""


def update_loading(stage, detail="", progress=0, error=None, force=True):
    global DISPLAY_HANDLE, LAST_UPDATE
    # Barras de download imprimem centenas de linhas; redesenha no maximo 2x por segundo.
    if not force and time.time() - LAST_UPDATE < 0.5:
        return
    LAST_UPDATE = time.time()
    html_block = render_loading(stage, detail=detail, progress=progress, error=error)
    if DISPLAY_HANDLE is None:
        DISPLAY_HANDLE = display.display(display.HTML(html_block), display_id=True)
    else:
        DISPLAY_HANDLE.update(display.HTML(html_block))


def run_command(command, stage, detail, progress, workdir=None):
    update_loading(stage, detail, progress)
    append_log(f"> {detail}")
    process = subprocess.Popen(
        command,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
        cwd=workdir,
    )
    if process.stdout is not None:
        for line in process.stdout:
            line = line.strip()
            if not line:
                continue
            append_log(line)
            update_loading(stage, detail, progress, force=False)
    return_code = process.wait()
    if return_code != 0:
        raise RuntimeError(f"Falha na etapa: {stage} (codigo {return_code})")
    append_log(f"OK: {stage}")
    update_loading(stage, detail, progress)


def install_requirements(project_dir, atualizar, usar_vox):
    pip = [sys.executable, "-m", "pip", "install"]
    run_command(pip + ["-r", "requirements.txt"], "Instalando dependencias",
                "Instalando OmniVoice e interface...", 30, workdir=project_dir)
    if usar_vox:
        run_command(pip + ["--no-deps", "-r", "requirements-vox.txt"], "Instalando dependencias",
                    "Instalando VoxCPM2...", 40, workdir=project_dir)
    if atualizar:
        run_command(pip + ["--upgrade", "--no-deps", "omnivoice"] + (["voxcpm"] if usar_vox else []),
                    "Instalando dependencias", "Buscando a versao mais nova dos motores...", 45)


def _download_drive_file(file_id, output_path, stage_name):
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    command = [
        sys.executable,
        "-m",
        "gdown",
        file_id,
        "--output",
        output_path,
        "--no-cookies",
    ]
    process = subprocess.Popen(
        command,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
    )
    if process.stdout is not None:
        for line in process.stdout:
            clean_line = line.rstrip()
            if not clean_line:
                continue
            append_log(clean_line)
            update_loading("Baixando modelo", stage_name, 60, force=False)
    return_code = process.wait()
    if return_code != 0:
        raise RuntimeError(f"Falha ao baixar arquivo do Google Drive: {os.path.basename(output_path)}")


def _try_download_drive_file(file_id, output_path, stage_name):
    try:
        _download_drive_file(file_id, output_path, stage_name)
        return True
    except Exception as exc:
        append_log(f"Falha opcional ao baixar {os.path.basename(output_path)}: {exc}")
        return False


def _validate_download_group(base_dir, required_files):
    for relative_path in required_files:
        if not os.path.isfile(os.path.join(base_dir, relative_path)):
            return False
    return True


def baixar_huggingface(repo_id, progress):
    """Baixa a versao publicada hoje pelo autor do modelo."""
    destino = "/content/models/" + repo_id.replace("/", "--")
    codigo = "import sys; from huggingface_hub import snapshot_download; snapshot_download(sys.argv[1], local_dir=sys.argv[2])"
    run_command([sys.executable, "-c", codigo, repo_id, destino], "Baixando modelo", f"Baixando {repo_id}...", progress)
    return destino


def baixar_reserva_drive(nome):
    """Copia antiga no Google Drive do Diego, usada so se a Hugging Face falhar."""
    grupo = next(g for g in MODEL_DOWNLOADS if g["name"] == nome)
    append_log(f"> Usando a copia de reserva do Google Drive: {nome}")
    for file_id, relative_path in grupo["files"]:
        _try_download_drive_file(file_id, os.path.join(grupo["base_dir"], relative_path), f"{nome} -> {relative_path}")
    if not _validate_download_group(grupo["base_dir"], grupo["required"]):
        raise RuntimeError(f"Nao foi possivel baixar {nome} nem pela Hugging Face nem pelo Google Drive.")
    return grupo["base_dir"]


def baixar_modelos(usar_vox):
    pastas = {"VOX_LOCAL_PATH": ""}
    for variavel, repo_id, reserva, progresso in (
        ("OMNI_LOCAL_PATH", "k2-fsa/OmniVoice", "OmniVoice", 55),
        ("ASR_LOCAL_PATH", "openai/whisper-large-v3-turbo", "ASR Whisper Large V3 Turbo", 65),
    ):
        try:
            pastas[variavel] = baixar_huggingface(repo_id, progresso)
        except Exception as exc:
            append_log(f"Hugging Face falhou para {repo_id}: {exc}")
            pastas[variavel] = baixar_reserva_drive(reserva)
    if usar_vox:
        try:
            pastas["VOX_LOCAL_PATH"] = baixar_huggingface("openbmb/VoxCPM2", 78)
        except Exception as exc:
            append_log(f"VoxCPM2 nao baixou ({exc}). Seguindo so com o OmniVoice.")
            usar_vox = False
    return pastas, usar_vox


def show_success(share_url):
    clear_output(wait=True)
    html_btn = f"""
    <div style='background: #0a0812; padding: 40px; border-radius: 12px; text-align: center; font-family: Inter, sans-serif; max-width: 650px; margin: 0 auto; border: 1px solid #1e1533;'>
      <h2 style='color: white; margin: 0 0 10px 0; font-size: 1.8em; font-weight: 500;'>Sistema Online!</h2>
      <p style='color: #b9a3dd; font-size: 15px; margin: 0 0 20px 0;'>Clonador VS Pro - By Diego Gomes</p>
      <a href='{share_url}' target='_blank' style='background: #7b6196; color: #ffffff; padding: 15px 35px; border-radius: 6px; text-decoration: none; font-weight: bold; font-size: 16px; display: inline-block; margin-top: 15px; transition: opacity 0.2s;'>
        ABRIR GERADOR (NOVA ABA)
      </a>
      <p style='color: #444; font-size: 0.8em; margin: 25px 0 0 0;'>Celula em execucao. Nao feche ou pause o Colab.</p>
    </div>
    """
    display.display(display.HTML(html_btn))


def conferir_gpu():
    if shutil.which("nvidia-smi") is None or subprocess.run(["nvidia-smi"], capture_output=True).returncode != 0:
        raise RuntimeError("Sem GPU. Va em Ambiente de execucao > Alterar tipo > T4 GPU e rode de novo.")


def run_from_colab(
    project_dir,
    usar_vox=True,
    atualizar_motores=False,
    hf_token="",
    telegram_bot_token="",
    telegram_chat_id="",
    telegram_send_audio=True,
    telegram_silent=False,
    telegram_proxy_url="",
    telegram_proxy_secret="",
):
    try:
        update_loading("Preparando ambiente", "Conferindo a GPU...", 5)
        conferir_gpu()
        if hf_token.strip():
            os.environ["HF_TOKEN"] = hf_token.strip()
        install_requirements(project_dir, atualizar_motores, usar_vox)
        pastas, usar_vox = baixar_modelos(usar_vox)

        update_loading("Carregando aplicacao", "Importando arquivos do projeto...", 82)
        os.environ.update(pastas)
        os.environ["USAR_VOX"] = "true" if usar_vox else "false"
        os.environ["TELEGRAM_BOT_TOKEN"] = telegram_bot_token.strip()
        os.environ["TELEGRAM_CHAT_ID"] = telegram_chat_id.strip()
        os.environ["TELEGRAM_SEND_AUDIO"] = "true" if telegram_send_audio else "false"
        os.environ["TELEGRAM_SILENT"] = "true" if telegram_silent else "false"
        os.environ["TELEGRAM_PROXY_URL"] = telegram_proxy_url.strip()
        os.environ["TELEGRAM_PROXY_SECRET"] = telegram_proxy_secret.strip()
        if project_dir not in sys.path:
            sys.path.insert(0, project_dir)

        import app
        import motores

        def status(detalhe, progresso):
            append_log(detalhe)
            update_loading("Carregando aplicacao", detalhe, progresso)

        motores.carregar(status)
        update_loading("Publicando interface", "Subindo interface Gradio...", 97)
        _, _, share_url = app.launch_app()
        if not share_url:
            raise RuntimeError("O Gradio nao devolveu o link publico. Rode a celula de novo.")
        show_success(share_url)
        while True:
            time.sleep(1)
    except Exception as exc:
        append_log(traceback.format_exc())
        update_loading("Erro ao carregar", "Revise o log abaixo.", 100, error=str(exc))
        raise
