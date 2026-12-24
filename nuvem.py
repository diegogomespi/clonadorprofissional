"""Modelos guardados no Google Drive do dono, em pasta privada (MyDrive/CLONADOR_MODELOS)."""
import os
import shutil
import subprocess
import sys
import threading

LOCAL = "/content/models"
MEU_DRIVE = "/content/drive/MyDrive"
PASTA = MEU_DRIVE + "/CLONADOR_MODELOS"
PRONTO = "COPIA_COMPLETA.txt"


def conectar_drive(log):
    try:
        from google.colab import drive

        drive.mount("/content/drive")
        return os.path.isdir(MEU_DRIVE)
    except Exception as exc:
        log(f"Google Drive nao conectado ({exc}). Baixando os modelos da pagina oficial.")
        return False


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
