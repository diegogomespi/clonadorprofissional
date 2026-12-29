"""Traz os modelos da pasta 2_MODELOS do Drive do Diego, pelo link e sem login.

Funciona em qualquer computador e conta. Se a pasta falhar, vem da pagina oficial.
Quem enche a pasta e o notebook "Guardar modelos no Drive".
"""
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

LOCAL = "/content/models"
PASTA_DRIVE = "1YFrLdefj6ytf8YOP5kW1TEd5dukdIPiO"
PRONTO = "COPIA_COMPLETA.json"  # nome e tamanho de cada arquivo


def nome(repo_id):
    return repo_id.replace("/", "--")


def pasta_local(repo_id):
    return f"{LOCAL}/{nome(repo_id)}"


def iniciar_download(repo_id, usar_drive=True):
    """Baixa em segundo plano; o processo termina com 0 quando o modelo esta inteiro."""
    os.makedirs(LOCAL, exist_ok=True)
    comando = [sys.executable, os.path.abspath(__file__), "drive" if usar_drive else "oficial", repo_id, pasta_local(repo_id)]
    with open(pasta_local(repo_id) + ".log", "w") as registro:
        return subprocess.Popen(comando, stdout=registro, stderr=subprocess.STDOUT)


def origem(repo_id):
    try:
        with open(pasta_local(repo_id) + ".origem") as f:
            return f.read()
    except OSError:
        return ""


def tamanho(pasta, tudo=False):
    """tudo=True conta tambem a .cache, onde a pagina oficial guarda o que ainda esta chegando."""
    total = 0
    for raiz, pastas, nomes in os.walk(pasta):
        if not tudo:
            pastas[:] = [p for p in pastas if p != ".cache"]
        for n in nomes:
            try:
                total += os.path.getsize(os.path.join(raiz, n))
            except OSError:
                pass  # arquivo temporario que acabou de ser renomeado
    return total


def do_drive(repo_id, destino):
    import gdown

    itens = gdown.download_folder(id=PASTA_DRIVE, output=LOCAL + "/lista/", skip_download=True, quiet=True) or []
    prefixo = nome(repo_id) + "/"
    ids = {i.path.replace("\\", "/")[len(prefixo):]: i.id for i in itens if i.path.replace("\\", "/").startswith(prefixo)}
    if PRONTO not in ids:
        raise RuntimeError("modelo ainda nao esta completo na pasta do Drive")

    def baixar(arquivo):
        caminho = os.path.join(destino, arquivo)
        os.makedirs(os.path.dirname(caminho), exist_ok=True)
        if not gdown.download(id=ids[arquivo], output=caminho, quiet=True):
            raise RuntimeError(f"o Drive nao entregou {arquivo}")
        return caminho

    with open(baixar(PRONTO)) as f:
        esperado = json.load(f)
    with ThreadPoolExecutor(4) as grupo:
        for arquivo, caminho in zip(esperado, grupo.map(baixar, esperado)):
            if os.path.getsize(caminho) != esperado[arquivo]:
                raise RuntimeError(f"{arquivo} veio incompleto do Drive")


def oficial(repo_id, destino):
    from huggingface_hub import snapshot_download

    snapshot_download(repo_id, local_dir=destino)


def principal(modo, repo_id, destino):
    if os.path.isfile(destino + ".origem"):
        return  # ja baixou inteiro nesta maquina: rodar a celula de novo nao baixa outra vez
    veio = "Drive"
    try:
        if modo != "drive":
            raise RuntimeError("pagina oficial pedida")
        do_drive(repo_id, destino)
    except Exception as exc:
        print(f"Drive: {exc}. Usando a pagina oficial.", flush=True)
        oficial(repo_id, destino)
        veio = "pagina oficial"
    with open(destino + ".origem", "w") as f:
        f.write(veio)


if __name__ == "__main__":
    principal(*sys.argv[1:4])
