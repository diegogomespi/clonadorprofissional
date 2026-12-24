import html
import os
import tempfile
import time

import gradio as gr
import numpy as np
import soundfile as sf

import config
import motores
from estilo import CSS, HEAD
from telegram import notify_approved_download

IDIOMAS = [
    ("Português", "pt"), ("Detectar sozinho", ""), ("Inglês", "en"), ("Espanhol", "es"),
    ("Francês", "fr"), ("Italiano", "it"), ("Alemão", "de"), ("Japonês", "ja"),
]
COMPARAR = "Comparar os dois"
LICENCA = "Propaganda e trabalho pago: use o VoxCPM2. A licença do OmniVoice é só para uso não comercial."
ESTILOS = [
    ("Igual à referência (mais fiel)", ""),
    ("Animado", "cheerful, energetic tone"),
    ("Calmo", "calm, gentle tone"),
    ("Sério", "serious, firm tone"),
    ("Um pouco mais rápido", "slightly faster"),
    ("Um pouco mais devagar", "slightly slower"),
]
GENEROS = [("Mulher", "female"), ("Homem", "male")]
IDADES = [("Jovem adulto", "young adult"), ("Adolescente", "teenager"), ("Criança", "child"),
          ("Meia-idade", "middle-aged"), ("Idoso", "elderly")]
TONS = [("Médio", "moderate pitch"), ("Grave", "low pitch"), ("Muito grave", "very low pitch"),
        ("Agudo", "high pitch"), ("Muito agudo", "very high pitch")]

BRAND_HTML = f"""
<div style="text-align: center; margin: 20px 0 30px 0;">
    <h1 style="color: white; margin: 0; font-size: 30px; font-weight: 600;">{html.escape(config.APP_TITLE)}</h1>
    <p style="color: #a78bfa; font-size: 15px; margin: 8px 0 0 0;">By {html.escape(config.APP_AUTHOR)}</p>
</div>
"""


def salvar(resultado):
    """WAV com nome unico, para um download nunca sobrescrever o outro."""
    limite = time.time() - 6 * 3600
    pasta = tempfile.gettempdir()
    for nome in os.listdir(pasta):
        caminho = os.path.join(pasta, nome)
        if nome.startswith(("Off_VS_", "clonador-ref-")) and os.path.isfile(caminho) and os.path.getmtime(caminho) < limite:
            os.remove(caminho)
    destino = os.path.join(pasta, f"Off_VS_{resultado.motor}_{time.strftime('%H%M%S')}_{time.time_ns() % 1000:03d}.wav")
    sf.write(destino, np.clip(resultado.onda, -1.0, 1.0), resultado.taxa, subtype="PCM_16")
    return destino


def resumo(r):
    partes = [f"{r.motor}: {len(r.onda) / r.taxa:.1f} s em {r.taxa // 1000} kHz"]
    if r.semelhanca is not None:
        partes.append(f"semelhança {r.semelhanca * 100:.1f}")
    if r.erro is not None:
        partes.append(f"palavras certas {100 - r.erro * 100:.0f}%")
    if r.total > 1:
        partes.append(f"melhor foi a tentativa {r.tentativa} de {r.total}")
    return " | ".join(partes)


def executar(texto, escolha, ref_audio, ref_texto, idioma, tentativas, semente, op, clonar, progress):
    if not (texto or "").strip():
        raise gr.Error("Digite o texto que você quer transformar em áudio.")
    if clonar and not ref_audio:
        raise gr.Error("Carregue o áudio de referência.")
    lista = motores.disponiveis() if escolha == COMPARAR else [escolha]
    linhas = []
    ref = None
    if clonar:
        progress(0.02, desc="Ouvindo a referência")
        try:
            ref = motores.preparar_referencia(ref_audio, ref_texto)
        except ValueError as exc:
            raise gr.Error(str(exc))
        linhas.append(f"Texto da referência: {ref.texto}")
    saida = {}
    for n, motor in enumerate(lista):
        def andar(nome, i):
            progress((n + (i - 1) / tentativas) / len(lista), desc=f"{nome}: tentativa {i} de {int(tentativas)}")
        try:
            r = motores.gerar(motor, texto.strip(), ref, idioma or None, tentativas, semente, op, andar)
            saida[motor] = salvar(r)
            linhas.append(resumo(r))
        except Exception as exc:
            motores._limpar_gpu()
            linhas.append(f"{motor}: erro {type(exc).__name__}: {exc}")
    if not saida:
        raise gr.Error("Nenhum motor conseguiu gerar. " + " / ".join(linhas))
    omni, vox = saida.get(motores.OMNI), saida.get(motores.VOX)
    return (gr.update(value=omni, visible=bool(omni)), gr.update(value=vox, visible=bool(vox)),
            "\n".join(linhas), omni or "", vox or "", texto.strip())


def ajustes():
    with gr.Accordion("Ajustes avançados", open=False):
        tentativas = gr.Slider(1, 5, value=config.TENTATIVAS, step=1, label="Tentativas por motor (fica a melhor)")
        semente = gr.Number(value=42, precision=0, label="Semente (mude para ouvir uma versão diferente)")
        velocidade = gr.Slider(0.7, 1.4, value=1.0, step=0.05, label="Velocidade (só OmniVoice)")
        op = gr.Slider(16, 64, value=config.OMNI_PASSOS, step=1, label="OmniVoice: passos")
        og = gr.Slider(1.0, 4.0, value=config.OMNI_GUIA, step=0.1, label="OmniVoice: força da referência")
        vp = gr.Slider(6, 30, value=config.VOX_PASSOS, step=1, label="VoxCPM2: passos")
        vg = gr.Slider(1.0, 3.0, value=config.VOX_GUIA, step=0.1, label="VoxCPM2: força da referência")
    return [tentativas, semente, velocidade, op, og, vp, vg]


def montar_op(velocidade, op, og, vp, vg, **extra):
    return dict(velocidade=velocidade, omni_passos=op, omni_guia=og, vox_passos=vp, vox_guia=vg, **extra)


def resultados(prefixo):
    """Um tocador por motor; o botao escondido avisa o Telegram quando o audio e baixado."""
    legenda = gr.State("")
    tocadores, caminhos = [], []
    for motor in (motores.OMNI, motores.VOX):
        ident = f"{prefixo}-{motor.lower()}"
        tocador = gr.Audio(label=motor, type="filepath", interactive=False, visible=False,
                           elem_id=f"resultado-{ident}", elem_classes="caixa-resultado")
        caminho = gr.State("")
        gatilho = gr.Button("telegram", elem_id=f"gatilho-{ident}", elem_classes="gatilho-telegram")
        gatilho.click(notify_approved_download, [caminho, legenda], None)
        tocadores.append(tocador)
        caminhos.append(caminho)
    status = gr.Textbox(label="Resultado", lines=4, interactive=False)
    return tocadores + [status] + caminhos + [legenda]


def ligar(botao, rotulo, fn, entradas, saidas):
    botao.click(lambda: gr.update(value="GERANDO...", interactive=False), None, botao).then(
        fn, entradas, saidas
    ).then(lambda: gr.update(value=rotulo, interactive=True), None, botao)


def create_app():
    nomes = motores.disponiveis()
    escolhas = ([COMPARAR] if len(nomes) > 1 else []) + nomes
    with gr.Blocks(title=config.APP_TITLE) as demo:
        gr.HTML(BRAND_HTML)
        for aviso in motores.AVISOS:
            gr.Markdown(f"⚠️ {aviso}")
        with gr.Tabs():
            with gr.TabItem("Clonar voz"):
                with gr.Row(equal_height=True):
                    with gr.Column(scale=5):
                        texto = gr.Textbox(show_label=False, lines=9, elem_id="caixa-texto",
                                           placeholder="Digite aqui o texto que você quer transformar em áudio...")
                    with gr.Column(scale=2, elem_id="coluna-direita"):
                        ref = gr.Audio(label="Áudio de referência (5 a 12 s de fala limpa)", type="filepath", elem_id="caixa-audio")
                        motor = gr.Radio(escolhas, value=escolhas[0], label="Motor", info=LICENCA)
                        idioma = gr.Dropdown(IDIOMAS, value="pt", label="Idioma")
                        botao = gr.Button("GERAR ÁUDIO", elem_id="botao-gerar")
                saidas = resultados("clone")
                ref_texto = gr.Textbox(label="O que é dito na referência (opcional)", lines=2,
                                       placeholder="Vazio = transcreve sozinho. Se a transcrição sair errada, corrija aqui: melhora a semelhança.")
                estilo = gr.Dropdown(ESTILOS, value="", label="Estilo (só VoxCPM2)")
                aj = ajustes()

                def clonar(tx, mo, ra, rt, idi, est, te, se, ve, op, og, vp, vg, progress=gr.Progress()):
                    return executar(tx, mo, ra, rt, idi, te, se, montar_op(ve, op, og, vp, vg, estilo=est), True, progress)

                ligar(botao, "GERAR ÁUDIO", clonar, [texto, motor, ref, ref_texto, idioma, estilo] + aj, saidas)

            with gr.TabItem("Criar voz nova"):
                gr.Markdown("Cria uma voz do zero, sem áudio de referência.")
                texto2 = gr.Textbox(label="Texto", lines=4)
                with gr.Row():
                    genero = gr.Dropdown(GENEROS, value="female", label="Gênero")
                    idade = gr.Dropdown(IDADES, value="young adult", label="Idade")
                    tom = gr.Dropdown(TONS, value="moderate pitch", label="Tom")
                    motor2 = gr.Radio(escolhas, value=escolhas[0], label="Motor", info=LICENCA)
                botao2 = gr.Button("CRIAR VOZ", variant="primary")
                saidas2 = resultados("criar")
                aj2 = ajustes()

                def criar(tx, mo, ge, idd, to, te, se, ve, op, og, vp, vg, progress=gr.Progress()):
                    desc = f"{ge}, {idd}, {to}"
                    return executar(tx, mo, None, None, "pt", te, se, montar_op(ve, op, og, vp, vg, descricao=desc), False, progress)

                ligar(botao2, "CRIAR VOZ", criar, [texto2, motor2, genero, idade, tom] + aj2, saidas2)
    return demo


def launch_app(share=True):
    # No Gradio 6 o visual (css/head/theme) e passado no launch, nao no Blocks.
    return create_app().queue().launch(share=share, inline=False, quiet=True,
                                       theme=gr.themes.Base(), css=CSS, head=HEAD)


if __name__ == "__main__":
    motores.carregar(lambda msg, pct: print(f"[{pct}%] {msg}"))
    launch_app()
