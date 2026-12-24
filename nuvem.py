"""Modelos guardados no Google Drive do dono, na pasta Clonador_Profissional/2_MODELOS."""
import glob
import os
import shutil
import subprocess
import sys
import threading

LOCAL = "/content/models"
MEU_DRIVE = "/content/drive/MyDrive"
PASTA_BASE = "Clonador_Profissional"
PASTA = f"{MEU_DRIVE}/{PASTA_BASE}/2_MODELOS"
PRONTO = "COPIA_COMPLETA.txt"


def conectar_drive(log):
    try:
        from google.colab import drive

        drive.mount("/content/drive")
        return organizar_pasta(log)
    except Exception as exc:
        log(f"Google Drive nao conectado ({exc}). Baixando os modelos da pagina oficial.")
        return False


def organizar_pasta(log):
    """Acha a pasta do Diego (raiz ou ate 2 niveis abaixo) e prepara as subpastas."""
    global PASTA
    if not os.path.isdir(MEU_DRIVE):
        return False
    achadas = [p for nivel in ("", "*/", "*/*/") for p in sorted(glob.glob(f"{MEU_DRIVE}/{nivel}{PASTA_BASE}")) if os.path.isdir(p)]
    base = achadas[0] if achadas else f"{MEU_DRIVE}/{PASTA_BASE}"
    PASTA = f"{base}/2_MODELOS"
    antiga = f"{MEU_DRIVE}/CLONADOR_MODELOS"
    os.makedirs(f"{base}/1_NOTEBOOKS", exist_ok=True)
    if os.path.isdir(antiga) and not os.path.exists(PASTA):
        os.rename(antiga, PASTA)  # modelos guardados pela primeira versao
    os.makedirs(PASTA, exist_ok=True)
    log(f"Pasta no Drive: {base}")
    return True


def nome(repo_id):
    return repo_id.replace("/", "--")


def pasta_local(repo_id):
    return f"{LOCAL}/{nome(repo_id)}"


def no_drive(repo_id):
    return os.path.isfile(f"{PASTA}/{nome(repo_id)}/{PRONTO}")


def iniciar_download(repo_id, usar_drive=True):
    """Traz o modelo em segundo plano: do Drive se ja estiver la, senao da Hugging Face."""
    os.makedirs(LOCAL, exist_ok=True)
    destino = pasta_local(repo_id)
    if usar_drive and no_drive(repo_id):
        os.makedirs(destino, exist_ok=True)
        comando = ["cp", "-r", f"{PASTA}/{nome(repo_id)}/.", destino]
    else:
        codigo = "import sys; from huggingface_hub import snapshot_download; snapshot_download(sys.argv[1], local_dir=sys.argv[2])"
        comando = [sys.executable, "-c", codigo, repo_id, destino]
    with open(destino + ".log", "w") as registro:
        return subprocess.Popen(comando, stdout=registro, stderr=subprocess.STDOUT)


def tamanho(pasta):
    total = 0
    for raiz, pastas, nomes in os.walk(pasta):
        pastas[:] = [p for p in pastas if p != ".cache"]
        for n in nomes:
            try:
                total += os.path.getsize(os.path.join(raiz, n))
            except OSError:
                pass  # arquivo temporario que acabou de ser renomeado
    return total


def _guardar(repo_id, log):
    origem, destino = pasta_local(repo_id), f"{PASTA}/{nome(repo_id)}"
    precisa = tamanho(origem)
    if shutil.disk_usage(MEU_DRIVE).free < precisa + 500_000_000:
        log(f"Sem espaco no Drive para guardar {repo_id} ({precisa / 1e9:.1f} GB). Ele continua vindo da internet.")
        return
    shutil.copytree(origem, destino, dirs_exist_ok=True, ignore=shutil.ignore_patterns(".cache"))
    if tamanho(destino) != precisa:
        log(f"Copia de {repo_id} no Drive ficou incompleta; refaz na proxima vez.")
        return
    with open(f"{destino}/{PRONTO}", "w") as f:
        f.write("Copia conferida. Apague esta pasta para baixar de novo a versao oficial.\n")
    log(f"{repo_id} guardado no Drive.")


def guardar_no_drive(repos, log=print):
    """Copia para o Drive depois que a tela abriu, sem fazer ninguem esperar."""
    faltam = [r for r in repos if os.path.isfile(f"{pasta_local(r)}/config.json") and not no_drive(r)]

    def tudo():
        for repo_id in faltam:
            try:
                _guardar(repo_id, log)
            except Exception as exc:
                log(f"Nao guardei {repo_id} no Drive: {exc}")

    if faltam:
        threading.Thread(target=tudo, daemon=True).start()
    return faltam
