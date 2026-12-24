"""Motores de voz: OmniVoice e VoxCPM2, mais a medicao de semelhanca com a referencia."""
import gc
import os
import tempfile
import traceback
from dataclasses import dataclass

import numpy as np
import soundfile as sf
import torch

import config
from texto import dividir, erro_de_palavras, numeros_por_extenso

OMNI = "OmniVoice"
VOX = "VoxCPM2"

_omni = None
_vox = None
_sim = None
AVISOS = []


@dataclass
class Referencia:
    caminho: str
    texto: str


@dataclass
class Resultado:
    motor: str
    onda: np.ndarray
    taxa: int
    semelhanca: float | None
    erro: float | None
    tentativa: int
    total: int

    @property
    def nota(self):
        # A semelhanca manda; so desconta quando o audio troca ou engole palavras.
        return (self.semelhanca or 0.0) - 0.5 * max(0.0, (self.erro or 0.0) - 0.05)


def disponiveis():
    return [n for n, m in ((OMNI, _omni), (VOX, _vox)) if m is not None]


def _limpar_gpu():
    gc.collect()
    if torch.cuda.is_available():
        torch.cuda.empty_cache()


def _importar_vox():
    # O voxcpm 2.0.3 usa @torch.jit.script so para acelerar uma conta; o torch 2.16 removeu isso.
    if not hasattr(torch.jit, "script"):
        torch.jit.script = lambda funcao, *a, **k: funcao
    from voxcpm import VoxCPM

    return VoxCPM


def _carregar_vox():
    VoxCPM = _importar_vox()

    def abrir():
        # optimize=False: torch.compile demora minutos na T4 e nao muda a qualidade.
        return VoxCPM.from_pretrained(config.VOX_MODEL, load_denoiser=False, optimize=False, device="cuda")

    try:
        # Monta o modelo direto na GPU. O padrao monta ~9 GB na memoria comum,
        # perto do limite do Colab gratis.
        with torch.device("cuda"):
            return abrir()
    except Exception as exc:
        print(f"Carga direta na GPU falhou ({exc}); tentando a carga padrao.")
    _limpar_gpu()
    return abrir()


def _carregar_omni():
    from omnivoice import OmniVoice

    return OmniVoice.from_pretrained(
        config.OMNI_MODEL,
        device_map="cuda:0",
        dtype=torch.float16,
        load_asr=True,
        asr_model_name=config.ASR_MODEL,
    )


def _carregar_sim():
    from transformers import AutoFeatureExtractor, WavLMForXVector

    extrator = AutoFeatureExtractor.from_pretrained(config.SIM_MODEL)
    return extrator, WavLMForXVector.from_pretrained(config.SIM_MODEL).eval().to("cuda")


def carregar(status=lambda *_: None):
    """O VoxCPM2 vem primeiro: o pico de memoria dele acontece com a GPU vazia."""
    global _omni, _vox, _sim
    if config.USAR_VOX and _vox is None:
        status("Carregando VoxCPM2 na GPU...", 86)
        try:
            _vox = _carregar_vox()
        except Exception as exc:
            traceback.print_exc()
            AVISOS.append(f"VoxCPM2 nao carregou ({type(exc).__name__}: {exc}). Usando so o OmniVoice.")
        _limpar_gpu()
    if _omni is None:
        status("Carregando OmniVoice e Whisper na GPU...", 91)
        _omni = _carregar_omni()
        _limpar_gpu()
    if _sim is None:
        status("Carregando medidor de semelhanca...", 95)
        try:
            _sim = _carregar_sim()
        except Exception as exc:
            AVISOS.append(f"Medidor de semelhanca indisponivel ({exc}). Escolha pelo ouvido.")
    for aviso in AVISOS:
        status(aviso, 96)


def _cortar_no_silencio(onda, taxa, maximo):
    """Corta a referencia longa na pausa mais silenciosa entre a metade e o limite."""
    if len(onda) <= maximo * taxa:
        return onda
    janela = int(0.2 * taxa)
    inicio, fim = int(maximo / 2 * taxa), int(maximo * taxa) - janela
    pontos = range(inicio, fim, max(1, janela // 4))
    melhor = min(pontos, key=lambda p: float(np.mean(onda[p:p + janela] ** 2)))
    return onda[:melhor + janela // 2]


def _transcrever(onda, taxa):
    partes = [onda[i:i + 28 * taxa] for i in range(0, len(onda), 28 * taxa)]
    return " ".join(_omni.transcribe((p, taxa)) for p in partes if len(p) > 0.3 * taxa).strip()


def preparar_referencia(caminho, texto=None):
    import librosa

    # librosa abre WAV/MP3/OGG e, via ffmpeg, M4A do celular.
    onda, taxa = librosa.load(caminho, sr=None, mono=True)
    if texto and texto.strip():
        texto = texto.strip()  # com transcricao digitada nao corta, senao deixam de bater
    else:
        onda = _cortar_no_silencio(onda, taxa, config.REFERENCIA_MAX_SEGUNDOS)
        texto = _transcrever(onda, taxa)
    if len(onda) < 2 * taxa:
        raise ValueError("O áudio de referência é curto demais. Use de 5 a 12 segundos de fala limpa.")
    if not texto:
        raise ValueError("Não encontrei fala no áudio de referência.")
    pico = float(np.max(np.abs(onda)))
    if pico > 0:
        onda = onda * min(0.95 / pico, 10.0)
    fd, destino = tempfile.mkstemp(prefix="clonador-ref-", suffix=".wav")
    os.close(fd)
    sf.write(destino, onda, taxa)
    return Referencia(destino, texto)


def _vetor(onda, taxa):
    import torchaudio

    extrator, modelo = _sim
    t = torch.from_numpy(np.asarray(onda, dtype=np.float32))
    t = torchaudio.functional.resample(t, taxa, 16000)[: 16000 * 30]
    entrada = extrator(t.numpy(), sampling_rate=16000, return_tensors="pt").to(modelo.device)
    with torch.inference_mode():
        return torch.nn.functional.normalize(modelo(**entrada).embeddings, dim=-1)[0]


def _omni_gerar(texto, ref, idioma, op):
    from omnivoice import OmniVoiceGenerationConfig

    kw = dict(
        text=texto,
        language=idioma,
        generation_config=OmniVoiceGenerationConfig(num_step=int(op["omni_passos"]), guidance_scale=float(op["omni_guia"])),
    )
    if op["velocidade"] != 1.0:
        kw["speed"] = float(op["velocidade"])
    if ref:
        kw["voice_clone_prompt"] = _omni.create_voice_clone_prompt(ref_audio=ref.caminho, ref_text=ref.texto)
    elif op.get("descricao"):
        kw["instruct"] = op["descricao"]
    return np.asarray(_omni.generate(**kw)[0]).squeeze(), _omni.sampling_rate


def _vox_gerar(texto, ref, op):
    estilo = op.get("estilo") or ("" if ref else op.get("descricao", ""))
    kw = dict(cfg_value=float(op["vox_guia"]), inference_timesteps=int(op["vox_passos"]))
    if ref:
        kw["reference_wav_path"] = ref.caminho
        if not estilo:
            # Clonagem maxima. Nao combina com estilo: a instrucao seria lida em voz alta.
            kw.update(prompt_wav_path=ref.caminho, prompt_text=ref.texto)
    taxa = _vox.tts_model.sample_rate
    # Sem referencia cada chamada sorteia uma voz; por isso vai tudo de uma vez.
    trechos = dividir(texto) if ref else [texto]
    ondas = []
    for i, trecho in enumerate(trechos):
        if i:
            ondas.append(np.zeros(int(0.18 * taxa), dtype=np.float32))
        ondas.append(np.asarray(_vox.generate(text=f"({estilo}){trecho}" if estilo else trecho, **kw)).squeeze())
    return np.concatenate(ondas), taxa


def gerar(motor, texto, ref, idioma, tentativas, semente, op, progresso=lambda *_: None):
    """Gera varias tentativas e devolve a de maior nota."""
    if idioma in (None, "pt"):
        texto = numeros_por_extenso(texto)
    vetor_ref = None
    if ref and _sim:
        onda_ref, taxa_ref = sf.read(ref.caminho, dtype="float32")
        vetor_ref = _vetor(onda_ref, taxa_ref)
    melhor = None
    for i in range(int(tentativas)):
        progresso(motor, i + 1)
        torch.manual_seed(int(semente) + i)
        if motor == VOX:
            onda, taxa = _vox_gerar(texto, ref, op)
        else:
            onda, taxa = _omni_gerar(texto, ref, idioma, op)
        onda = np.asarray(onda, dtype=np.float32)
        sim = float(torch.dot(vetor_ref, _vetor(onda, taxa))) if vetor_ref is not None else None
        erro = erro_de_palavras(texto, numeros_por_extenso(_transcrever(onda, taxa)))
        r = Resultado(motor, onda, taxa, sim, erro, i + 1, int(tentativas))
        if melhor is None or r.nota > melhor.nota:
            melhor = r
    return melhor
