import html
import shutil
import os
import subprocess
import sys
import time
import traceback

import IPython.display as display
from IPython.display import clear_output

import nuvem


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
    <h2 style='color: white; margin: 0; font-size: 2.1em; font-weight: 700; letter-spacing:-0.02em;'>Clonador Profissional</h2>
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


def install_requirements(project_dir):
    pip = [sys.executable, "-m", "pip", "install", "-q"]
    run_command(pip + ["-r", "requirements.txt"], "Instalando dependencias",
                "Instalando os motores (os modelos ja estao baixando junto)...", 30, workdir=project_dir)
    run_command(pip + ["--no-deps", "-r", "requirements-vox.txt"], "Instalando dependencias",
                "Instalando VoxCPM2...", 45, workdir=project_dir)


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


MODELOS = {
    "VOX_LOCAL_PATH": ("openbmb/VoxCPM2", None),
    "OMNI_LOCAL_PATH": ("k2-fsa/OmniVoice", "OmniVoice"),
    "ASR_LOCAL_PATH": ("openai/whisper-large-v3-turbo", "ASR Whisper Large V3 Turbo"),
}


def baixar_reserva_drive(nome):
    """Copia antiga no Google Drive do Diego, usada so se a Hugging Face falhar."""
    grupo = next(g for g in MODEL_DOWNLOADS if g["name"] == nome)
    append_log(f"> Usando a copia de reserva do Google Drive: {nome}")
    for file_id, relative_path in grupo["files"]:
        _try_download_drive_file(file_id, os.path.join(grupo["base_dir"], relative_path), f"{nome} -> {relative_path}")
    if not _validate_download_group(grupo["base_dir"], grupo["required"]):
        raise RuntimeError(f"Nao foi possivel baixar {nome} nem pela Hugging Face nem pelo Google Drive.")
    return grupo["base_dir"]


SEM_ANDAR = 120  # segundos sem chegar nada = download travado


def _parar(processos):
    for p in processos:
        if p.poll() is None:
            p.kill()
            p.wait()


def _esperar(processos):
    """Mostra o andamento. Download travado e encerrado, e quem chamou tenta a outra fonte."""
    processos = list(processos)
    ultimo, mudou = -1, time.time()
    try:
        while any(p.poll() is None for p in processos):
            agora = nuvem.tamanho(nuvem.LOCAL, tudo=True)
            if agora != ultimo:
                ultimo, mudou = agora, time.time()
            elif time.time() - mudou > SEM_ANDAR:
                append_log("Download parado; trocando de fonte.")
                _parar(processos)
                break
            update_loading("Baixando modelo", f"{nuvem.tamanho(nuvem.LOCAL) / 1e9:.1f} GB prontos...", 65)
            time.sleep(2)
    except KeyboardInterrupt:
        _parar(processos)  # sem isto, o download antigo continua e briga com o proximo
        raise


def concluir_downloads(processos):
    _esperar(processos.values())
    pastas = {}
    for variavel, processo in processos.items():
        repo_id, reserva = MODELOS[variavel]
        if processo.returncode != 0:
            append_log(f"Tentando de novo pela pagina oficial: {repo_id}")
            processo = nuvem.iniciar_download(repo_id, usar_drive=False)
            _esperar([processo])
        if processo.returncode == 0:
            pastas[variavel] = nuvem.pasta_local(repo_id)
        elif reserva:
            pastas[variavel] = baixar_reserva_drive(reserva)
        else:
            append_log(f"{repo_id} nao baixou agora; o sistema tenta mais uma vez ao carregar.")
            pastas[variavel] = ""
    return pastas


def mostrar_cabecalho():
    clear_output(wait=True)
    origens = sorted({nuvem.origem(r) for r, _ in MODELOS.values()} - {""})
    extra = f"Modelos: {' e '.join(origens)}." if origens else ""
    display.display(display.HTML(
        f"<p style='font-family:sans-serif;color:#8b5cf6;margin:8px 0'>Sistema no ar, privado na sua conta. {extra}</p>"
    ))


def conferir_gpu():
    if shutil.which("nvidia-smi") is None or subprocess.run(["nvidia-smi"], capture_output=True).returncode != 0:
        raise RuntimeError("Sem GPU. Va em Ambiente de execucao > Alterar tipo > T4 GPU e rode de novo.")


def run_from_colab(project_dir, hf_token=""):
    try:
        update_loading("Preparando ambiente", "Conferindo a GPU...", 5)
        conferir_gpu()
        if hf_token.strip():
            os.environ["HF_TOKEN"] = hf_token.strip()
        update_loading("Preparando ambiente", "Trazendo os modelos do Drive...", 8)
        processos = {variavel: nuvem.iniciar_download(repo_id) for variavel, (repo_id, _) in MODELOS.items()}
        install_requirements(project_dir)
        os.environ.update(concluir_downloads(processos))

        update_loading("Carregando aplicacao", "Importando arquivos do projeto...", 82)
        if project_dir not in sys.path:
            sys.path.insert(0, project_dir)

        import app
        import motores

        def status(detalhe, progresso):
            append_log(detalhe)
            update_loading("Carregando aplicacao", detalhe, progresso)

        motores.carregar(status)
        update_loading("Publicando interface", "Abrindo a tela privada...", 97)
        mostrar_cabecalho()
        app.launch_app()
    except Exception as exc:
        append_log(traceback.format_exc())
        update_loading("Erro ao carregar", "Revise o log abaixo.", 100, error=str(exc))
        raise
