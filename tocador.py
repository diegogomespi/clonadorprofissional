"""Tocador com o audio dentro da propria pagina.

No Colab privado o navegador nao alcanca o endereco de arquivo do Gradio
(o tocador fica em 0:00 e nao baixa). Por isso o WAV vai embutido.
"""
import base64
import html
import os


def tocador(caminho, titulo=""):
    if not caminho:
        return ""
    with open(caminho, "rb") as arq:
        dados = "data:audio/wav;base64," + base64.b64encode(arq.read()).decode()
    nome = html.escape(os.path.basename(caminho), quote=True)
    topo = f'<div style="font-weight:600;font-size:15px;margin-bottom:10px">{html.escape(titulo)}</div>' if titulo else ""
    return (
        '<div style="background:#17131f;border:1px solid #33264f;border-radius:14px;padding:16px;color:#fff">'
        f'{topo}<div style="display:flex;gap:12px;align-items:center;flex-wrap:wrap">'
        f'<audio controls preload="auto" src="{dados}" style="flex:1;min-width:220px;height:46px"></audio>'
        f'<a class="download-link" href="{dados}" download="{nome}" style="background:linear-gradient(90deg,#4f6bd8,#8b5cf6);'
        'color:#fff;font-weight:700;text-decoration:none;padding:13px 26px;border-radius:10px">BAIXAR</a></div></div>'
    )
