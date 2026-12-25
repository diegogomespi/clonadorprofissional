"""Tocador com o audio dentro da propria pagina, ondas sonoras e nome do arquivo.

No Colab privado o navegador nao alcanca o endereco de arquivo do Gradio
(o tocador fica em 0:00 e nao baixa). Por isso o WAV vai embutido e as ondas
sao desenhadas aqui. Os comandos ficam no proprio HTML: o Gradio nao roda <script>.
"""
import base64
import html
import os
import re

import numpy as np
import soundfile as sf

BARRAS = 180
PROIBIDOS = r'[\\/:*?"<>|\x00-\x1f]+'


def limpar_nome(nome):
    """Nome que o Windows aceita, sem a extensao."""
    nome = re.sub(PROIBIDOS, " ", nome or "")
    nome = re.sub(r"\.(wav|mp3)$", "", nome.strip(), flags=re.I)
    return re.sub(r"\s+", " ", nome).strip(" .")[:100].strip(" .")


def ondas(caminho, cor):
    onda, _ = sf.read(caminho, dtype="float32", always_2d=True)
    picos = np.array([np.abs(p).max() if len(p) else 0.0 for p in np.array_split(onda[:, 0], BARRAS)])
    alturas = np.maximum(picos / max(float(picos.max()), 1e-6) * 60, 2)
    traco = "".join(f"M{i * 4 + 2} {32 - a / 2:.1f}v{a:.1f}" for i, a in enumerate(alturas))
    return (f'<svg viewBox="0 0 {BARRAS * 4} 64" preserveAspectRatio="none" style="display:block;width:100%;height:72px">'
            f'<path d="{traco}" stroke="{cor}" stroke-width="2.4" fill="none"/></svg>')


def tocador(caminho, titulo="", nome=""):
    if not caminho:
        return ""
    with open(caminho, "rb") as arq:
        dados = "data:audio/wav;base64," + base64.b64encode(arq.read()).decode()
    nome = html.escape(limpar_nome(nome) or limpar_nome(os.path.basename(caminho)) or "audio", quote=True)
    topo = f'<div style="font-weight:600;font-size:15px;margin-bottom:10px">{html.escape(titulo)}</div>' if titulo else ""
    caixa = "this.closest('.tocador-vs')"
    andar = f"{caixa}.querySelector('.tocado').style.clipPath='inset(0 '+(100-100*this.currentTime/(this.duration||1))+'% 0 0)'"
    pular = (f"var a={caixa}.querySelector('audio'),r=this.getBoundingClientRect();"
             "if(a.duration){a.currentTime=a.duration*(event.clientX-r.left)/r.width;a.play()}")
    renomear = (f"{caixa}.querySelector('a').download=(this.value.replace(/[\\\\/:*?\"<>|]+/g,' ')"
                ".replace(/\\.(wav|mp3)$/i,'').replace(/\\s+/g,' ').replace(/^[ .]+|[ .]+$/g,'')||this.defaultValue)+'.wav'")
    renomear, pular, andar = (html.escape(x, quote=True) for x in (renomear, pular, andar))
    return (
        '<div class="tocador-vs" style="background:#17131f;border:1px solid #33264f;border-radius:14px;padding:16px;color:#fff">'
        f'{topo}<div onclick="{pular}" title="Clique para ouvir a partir daqui" style="position:relative;cursor:pointer;margin-bottom:12px">'
        f'{ondas(caminho, "#4a3d66")}<div class="tocado" style="position:absolute;inset:0;clip-path:inset(0 100% 0 0);'
        f'transition:clip-path .25s linear">{ondas(caminho, "#a78bfa")}</div></div>'
        f'<audio controls preload="auto" src="{dados}" ontimeupdate="{andar}" onseeked="{andar}" '
        'style="display:block;width:100%;height:46px;margin-bottom:12px"></audio>'
        '<div style="display:flex;gap:12px;align-items:center;flex-wrap:wrap">'
        f'<input type="text" value="{nome}" maxlength="100" aria-label="Nome do arquivo" title="Nome do arquivo" oninput="{renomear}" '
        'style="flex:1;min-width:200px;height:46px;box-sizing:border-box;background:#0f0c16;border:1px solid #33264f;'
        'border-radius:10px;color:#fff;font-size:15px;padding:0 14px">'
        f'<a class="download-link" href="{dados}" download="{nome}.wav" style="background:linear-gradient(90deg,#4f6bd8,#8b5cf6);'
        'color:#fff;font-weight:700;text-decoration:none;padding:13px 26px;border-radius:10px">BAIXAR</a></div></div>'
    )
