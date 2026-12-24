"""Abre o gerador pelo endereco privado do Colab: em outra pagina ou aqui mesmo."""

TELA = """
<div id="cx-gerador" style="font-family:Inter,Arial,sans-serif;background:#0b0812;border:1px solid #33264f;border-radius:16px;padding:30px;text-align:center;margin:12px 0">
  <a id="abrir-gerador" target="_blank" style="display:inline-block;background:linear-gradient(90deg,#4f6bd8,#8b5cf6);color:#fff;font-size:20px;font-weight:700;letter-spacing:1px;padding:18px 44px;border-radius:12px;text-decoration:none;opacity:.5;pointer-events:none">PREPARANDO...</a>
  <p style="color:#a99fc2;font-size:14px;margin:18px 0 10px">Abre em outra página, só para a sua conta. Deixe esta aba do Colab aberta enquanto usa.</p>
  <button id="abrir-aqui" style="display:none;background:none;border:1px solid #4a3d68;color:#cfc6e6;font-size:13px;padding:8px 16px;border-radius:8px;cursor:pointer">Não abriu? Usar aqui mesmo</button>
  <div id="gerador-aqui" style="margin-top:14px"></div>
</div>
<script>
(async () => {
  const botao = document.getElementById("abrir-gerador");
  const aqui = document.getElementById("abrir-aqui");
  try {
    // cache: false e obrigatorio; com true o Google responde 403.
    const url = await google.colab.kernel.proxyPort(__PORTA__, {cache: false});
    botao.href = url;
    botao.textContent = "ABRIR GERADOR";
    botao.style.opacity = 1;
    botao.style.pointerEvents = "auto";
    aqui.style.display = "inline-block";
    aqui.onclick = () => {
      const tela = document.createElement("iframe");
      tela.src = url;
      tela.allow = "autoplay; microphone; clipboard-read; clipboard-write;";
      tela.style.cssText = "width:100%;height:1000px;border:0;border-radius:10px";
      document.getElementById("gerador-aqui").replaceChildren(tela);
      aqui.style.display = "none";
    };
  } catch (erro) {
    botao.textContent = "Não consegui abrir. Rode a célula de novo.";
  }
})();
</script>
"""


def abrir(demo, **opcoes):
    """Liga o gerador sem link publico e mostra o botao."""
    resultado = demo.launch(share=False, inline=False, quiet=True, **opcoes)
    porta = demo.server_port
    if getattr(demo, "_node_is_proxy", False) and getattr(demo, "node_port", None):
        porta = demo.node_port
    from IPython.display import HTML, display
    display(HTML(TELA.replace("__PORTA__", str(int(porta)))))
    return resultado
