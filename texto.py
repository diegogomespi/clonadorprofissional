"""Preparo do texto em portugues e comparacao com a transcricao."""
import re
import unicodedata

from num2words import num2words


def _ext(n):
    return num2words(int(n), lang="pt_BR").replace(",", "")


def _limpo(n):
    return n.replace(".", "")


def _dinheiro(m):
    reais, centavos = int(_limpo(m.group(1))), int((m.group(2) or "0").ljust(2, "0"))
    partes = []
    if reais or not centavos:
        de = " de" if reais >= 1_000_000 and reais % 1_000_000 == 0 else ""
        partes.append(f"{_ext(reais)}{de} {'real' if reais == 1 else 'reais'}")
    if centavos:
        partes.append(f"{_ext(centavos)} {'centavo' if centavos == 1 else 'centavos'}")
    return " e ".join(partes)


def _hora(m):
    h, mi = int(m.group(1)), int(m.group(2) or 0)
    if h > 23 or mi > 59:
        return m.group(0)
    fem = {1: "uma", 2: "duas", 21: "vinte e uma", 22: "vinte e duas"}
    base = f"{fem.get(h, _ext(h))} {'hora' if h == 1 else 'horas'}"
    return f"{base} e {_ext(mi)}" if mi else base


def _decimal(m):
    casas = m.group(2)
    zeros = "zero " * (len(casas) - len(casas.lstrip("0")))
    resto = casas.lstrip("0")
    return f"{_ext(_limpo(m.group(1)))} vírgula {zeros}{_ext(resto) if resto else ''}".strip()


NUM = r"(\d{1,3}(?:\.\d{3})+|\d+)"


def numeros_por_extenso(texto):
    """R$ 13,50 -> treze reais e cinquenta centavos. Telefones saem digito a digito."""
    t = re.sub(r"R\$\s*" + NUM + r"(?:,(\d{1,2}))?(?!\d)", _dinheiro, texto)
    t = re.sub(r"\(?\b\d{2}\)?\s?\d{4,5}-\d{4}\b|\b\d{4,5}-\d{4}\b|\b\d{8,}\b",
               lambda m: " ".join(_ext(d) for d in re.sub(r"\D", "", m.group(0))), t)
    t = re.sub(r"\b(\d{1,2})(?:h|:)([0-5]\d)(?:min|h)?\b", _hora, t)
    t = re.sub(r"\b(\d{1,2})h()\b", _hora, t)
    t = re.sub(r"(?<=\d)\s?%", " por cento", t)
    t = re.sub(r"\b" + NUM + r",(\d+)\b", _decimal, t)
    return re.sub(r"(?<![\w])" + NUM + r"(?!\w)", lambda m: _ext(_limpo(m.group(1))), t)


def dividir(texto, limite=220):
    """Divide texto longo em trechos, sempre em fim de frase quando possivel."""
    texto = re.sub(r"\s+", " ", texto).strip()
    trechos, atual = [], ""
    for frase in re.split(r"(?<=[.!?…;])\s+", texto):
        while len(frase) > limite:
            corte = max(frase.rfind(", ", 0, limite) + 1, 0) or frase.rfind(" ", 0, limite)
            corte = corte if corte > 0 else limite
            if atual:
                trechos.append(atual)
                atual = ""
            trechos.append(frase[:corte].strip())
            frase = frase[corte:].strip()
        if atual and len(atual) + len(frase) + 1 > limite:
            trechos.append(atual)
            atual = frase
        else:
            atual = f"{atual} {frase}".strip()
    if atual:
        trechos.append(atual)
    return trechos


def _palavras(t):
    t = unicodedata.normalize("NFD", t.lower())
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    return re.findall(r"[a-z0-9]+", t)


def erro_de_palavras(esperado, ouvido):
    """0.0 = falou tudo certo; 1.0 = nada bateu."""
    a, b = _palavras(esperado), _palavras(ouvido)
    if not a:
        return 0.0
    linha = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        nova = [i]
        for j, y in enumerate(b, 1):
            nova.append(min(linha[j] + 1, nova[-1] + 1, linha[j - 1] + (x != y)))
        linha = nova
    return min(1.0, linha[-1] / len(a))
