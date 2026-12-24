"""Aparencia da interface (herdada do Clonador VS Studio)."""
CSS = """
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&display=swap');
* { font-family: 'Inter', sans-serif !important; }

body, .gradio-container {
    background-color: #0b0811 !important;
    background-image: radial-gradient(circle at 50% 0%, #1e1533 0%, #0b0811 50%) !important;
    color: #ffffff !important;
}

.gradio-container .form { background: transparent !important; border: none !important; box-shadow: none !important; }
.label-wrap { display: none !important; }

#caixa-texto {
    position: relative;
    background: #15121e !important;
    border-radius: 12px !important;
    overflow: hidden;
    box-shadow: 0 10px 30px rgba(0,0,0,0.5) !important;
    height: 100% !important;
}
#caixa-texto::before {
    content: '';
    position: absolute;
    top: 0;
    left: 0;
    right: 0;
    height: 5px;
    background: linear-gradient(90deg, #4b6cb7 0%, #8b5cf6 100%);
    z-index: 10;
}
#caixa-texto textarea {
    background: transparent !important;
    border: none !important;
    color: #d1d5db !important;
    font-size: 16px !important;
    padding: 30px 25px !important;
    resize: none !important;
    box-shadow: none !important;
    min-height: 250px !important;
}
#caixa-texto textarea:focus { outline: none !important; border: none !important; }

#coluna-direita {
    display: flex !important;
    flex-direction: column !important;
    justify-content: space-between !important;
    height: 100% !important;
}

#caixa-audio { border: none !important; background: transparent !important; margin-bottom: 10px !important; }
#caixa-audio .upload-container {
    background: #0f0a17 !important;
    border: 1px solid #3c2a5c !important;
    border-radius: 4px !important;
    min-height: 130px !important;
    padding-top: 28px !important;
    display: flex;
    align-items: center;
    justify-content: center;
    transition: all 0.2s;
}
#caixa-audio .upload-container:hover { background: #1a1229 !important; }

#caixa-linguagem .wrap {
    background: #0f0a17 !important;
    border: 1px solid #201533 !important;
    border-radius: 4px !important;
    color: #d1d5db !important;
}

#botao-gerar {
    background: #0f0a17 !important;
    border: 1px solid #201533 !important;
    border-radius: 4px !important;
    color: #d1d5db !important;
    font-weight: 400 !important;
    text-transform: uppercase;
    letter-spacing: 1px;
    padding: 15px !important;
    box-shadow: none !important;
    transition: all 0.2s;
    margin-top: 15px !important;
    width: 100% !important;
}
#botao-gerar:hover { background: #1a1229 !important; border-color: #3c2a5c !important; }

#botao-gerar:disabled, button.primary:disabled {
    background: #1e1533 !important;
    border-color: #3c2a5c !important;
    color: #8b5cf6 !important;
    cursor: not-allowed !important;
    opacity: 0.8;
}

.caixa-resultado { margin-top: 20px !important; }
.caixa-resultado .wrap, .caixa-resultado audio {
    background: #7b6196 !important;
    border-radius: 40px !important;
    border: none !important;
    padding: 5px 10px !important;
}
.caixa-resultado * { color: white !important; }
.gatilho-telegram {
    display: none !important;
}
"""

HEAD = """
<script>
(() => {
  function bindDownloadLink(containerId, triggerId) {
    const container = document.getElementById(containerId);
    const triggerRoot = document.getElementById(triggerId);
    if (!container || !triggerRoot) return;
    const link = container.querySelector("a.download-link");
    if (!link || link.dataset.telegramBound === "1") return;

    link.dataset.telegramBound = "1";
    link.addEventListener("click", () => {
      const triggerButton = triggerRoot.tagName === "BUTTON" ? triggerRoot : triggerRoot.querySelector("button");
      if (triggerButton) {
        triggerButton.click();
      }
    }, true);
  }

  function attachWhenReady() {
    for (const id of ["clone-omnivoice", "clone-voxcpm2", "criar-omnivoice", "criar-voxcpm2"]) {
      bindDownloadLink("resultado-" + id, "gatilho-" + id);
    }
  }

  const observer = new MutationObserver(() => attachWhenReady());
  observer.observe(document.documentElement, { childList: true, subtree: true });

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", attachWhenReady);
  } else {
    attachWhenReady();
  }
})();
</script>
"""
