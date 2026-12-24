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
        if nome.startswith(("Clonador_", "clonador-ref-")) and os.path.isfile(caminho) and os.path.getmtime(caminho) < limite:
            os.remove(caminho)
    destino = os.path.join(pasta, f"Clonador_{resultado.motor}_{time.strftime('%H%M%S')}_{time.time_ns() % 1000:03d}.wav")
    sf.write(destino, np.clip(resultado.onda, -1.0, 1.0), resultado.taxa, subtype="PCM_16")
    return destino


def resumo(r):
    return f"{r.motor}: {len(r.onda) / r.taxa:.1f} s | palavras certas {100 - r.erro * 100:.0f}%"


def executar(texto, escolha, ref_audio, ref_texto, idioma, op, clonar, progress):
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
        progress((n + 0.1) / len(lista), desc=f"Gerando no {motor}")
        try:
            r = motores.gerar(motor, texto.strip(), ref, idioma or None, op)
            saida[motor] = salvar(r)
            linhas.append(resumo(r))
        except Exception as exc:
            motores._limpar_gpu()
            linhas.append(f"{motor}: erro {type(exc).__name__}: {exc}")
    if not saida:
        raise gr.Error("Nenhum motor conseguiu gerar. " + " / ".join(linhas))
    omni, vox = saida.get(motores.OMNI), saida.get(motores.VOX)
    return (gr.update(value=omni, visible=bool(omni)), gr.update(value=vox, visible=bool(vox)),
            "\n".join(linhas))


def resultados():
    """Um tocador por motor."""
    tocadores = [gr.Audio(label=motor, type="filepath", interactive=False, visible=False, elem_classes="caixa-resultado")
                 for motor in (motores.VOX, motores.OMNI)]
    return tocadores[::-1] + [gr.Textbox(label="Resultado", lines=3, interactive=False)]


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
                        ref = gr.Audio(label="Referência (usa os primeiros 15 s)", type="filepath", elem_id="caixa-audio")
                        motor = gr.Radio(escolhas, value=escolhas[0], label="Motor", info=LICENCA)
                        idioma = gr.Dropdown(IDIOMAS, value="pt", label="Idioma")
                        botao = gr.Button("GERAR ÁUDIO", elem_id="botao-gerar")
                saidas = resultados()
                with gr.Accordion("Ajustes (opcional)", open=False):
                    ref_texto = gr.Textbox(label="O que é dito na referência", lines=2,
                                           placeholder="Vazio = transcreve sozinho. Se sair errado, escreva aqui.")
                    estilo = gr.Dropdown(ESTILOS, value="", label="Estilo (só VoxCPM2)")
                    velocidade = gr.Slider(0.7, 1.4, value=1.0, step=0.05, label="Velocidade (só OmniVoice)")

                def clonar(tx, mo, ra, rt, idi, est, ve, progress=gr.Progress()):
                    return executar(tx, mo, ra, rt, idi, {"velocidade": ve, "estilo": est}, True, progress)

                ligar(botao, "GERAR ÁUDIO", clonar, [texto, motor, ref, ref_texto, idioma, estilo, velocidade], saidas)

            with gr.TabItem("Criar voz nova"):
                gr.Markdown("Cria uma voz do zero, sem áudio de referência.")
                texto2 = gr.Textbox(label="Texto", lines=4)
                with gr.Row():
                    genero = gr.Dropdown(GENEROS, value="female", label="Gênero")
                    idade = gr.Dropdown(IDADES, value="young adult", label="Idade")
                    tom = gr.Dropdown(TONS, value="moderate pitch", label="Tom")
                    motor2 = gr.Radio(escolhas, value=escolhas[0], label="Motor", info=LICENCA)
                botao2 = gr.Button("CRIAR VOZ", variant="primary")
                saidas2 = resultados()

                def criar(tx, mo, ge, idd, to, progress=gr.Progress()):
                    op = {"velocidade": 1.0, "descricao": f"{ge}, {idd}, {to}"}
                    return executar(tx, mo, None, None, "pt", op, False, progress)

                ligar(botao2, "CRIAR VOZ", criar, [texto2, motor2, genero, idade, tom], saidas2)
    return demo


def launch_app():
    # share=False: no Colab a tela abre dentro do notebook, so para a conta logada.
    return create_app().queue().launch(share=False, inline=True, height=1000, quiet=True,
                                       theme=gr.themes.Base(), css=CSS, head=HEAD)


if __name__ == "__main__":
    motores.carregar(lambda msg, pct: print(f"[{pct}%] {msg}"))
    launch_app()
