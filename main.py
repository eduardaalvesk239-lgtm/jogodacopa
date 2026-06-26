import streamlit as st
import json
import os
import random
import io
import re

from openai import OpenAI
from PIL import Image, ImageFilter

# =====================================================
# CONFIGURAÇÃO
# =====================================================

st.set_page_config(
    page_title="Jogo das Dicas",
    layout="wide"
)

try:
    client = OpenAI(
    api_key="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")
    
except Exception:
    st.error(
        "Configure sua chave OpenAI em .streamlit/secrets.toml"
    )
    st.stop()

IMAGES_FOLDER = "imagens"

VALORES_BLUR = [80, 30, 20, 10]
NUM_DICAS = 3

# =====================================================
# VERIFICAÇÕES
# =====================================================

if not os.path.exists(IMAGES_FOLDER):
    st.error("Pasta 'imagens' não encontrada.")
    st.stop()

imagens = [
    os.path.join(IMAGES_FOLDER, arquivo)
    for arquivo in os.listdir(IMAGES_FOLDER)
    if arquivo.lower().endswith(
        (".png", ".jpg", ".jpeg", ".webp")
    )
]

if not imagens:
    st.error("Nenhuma imagem encontrada na pasta.")
    st.stop()

# =====================================================
# SESSION STATE
# =====================================================

estado_inicial = {
    "jogo_iniciado": False,
    "imagens_usadas": [],
    "imagem_atual": None,
    "dicas": None,
    "resposta_correta": "",
    "indice_dica": 0,
    "blur_atual": VALORES_BLUR[0],
    "acertou": False,
    "revelada": False,
    "botao_jogar_novamente": False,
    "tentativas": 0,
}

for chave, valor in estado_inicial.items():
    if chave not in st.session_state:
        st.session_state[chave] = valor

# =====================================================
# FUNÇÕES
# =====================================================

def normalizar(texto):
    return (
        texto.lower()
        .replace("_", " ")
        .replace("-", " ")
        .strip()
    )


def gerar_dicas(nome_arquivo):
    nome_objeto = os.path.splitext(nome_arquivo)[0]
    nome_objeto = (
        nome_objeto
        .replace("_", " ")
        .replace("-", " ")
        .title()
    )

    prompt = f"""
Baseado no objeto "{nome_objeto}", gere exatamente 3 dicas.

Regras:
- Não revele o nome do objeto.
- Seja progressivo: difícil → médio → fácil.
- Responda SOMENTE em JSON.

Formato:

{{
  "dica1":"...",
  "dica2":"...",
  "dica3":"..."
}}
"""

    try:
        resposta = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            response_format={
                "type": "json_object"
            }
        )

        conteudo = resposta.choices[0].message.content

        if conteudo:
            return json.loads(conteudo)

        raise ValueError("Resposta vazia")

    except Exception as erro:
        print(f"Erro OpenAI: {erro}")

        palavras = nome_objeto.split()

        return {
            "dica1": "É um objeto bastante conhecido.",
            "dica2": f"Seu nome começa com '{nome_objeto[0].upper()}'.",
            "dica3": f"Está relacionado a '{palavras[-1]}'."
        }


def aplicar_desfoque(caminho, blur):
    img = Image.open(caminho)

    # Converte para RGB para garantir compatibilidade com o filtro
    if img.mode in ("RGBA", "P", "LA", "L"):
        img = img.convert("RGB")

    img.thumbnail((1200, 1200))

    if blur > 0:
        img = img.filter(
            ImageFilter.GaussianBlur(blur)
        )

    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    buffer.seek(0)

    return buffer


def escolher_nova_imagem():
    restantes = [
        img
        for img in imagens
        if img not in st.session_state.imagens_usadas
    ]

    if not restantes:
        st.session_state.imagens_usadas = []
        restantes = imagens.copy()

    escolha = random.choice(restantes)

    st.session_state.imagem_atual = escolha
    st.session_state.imagens_usadas.append(escolha)

    st.session_state.indice_dica = 0
    st.session_state.blur_atual = VALORES_BLUR[0]
    st.session_state.acertou = False
    st.session_state.revelada = False
    st.session_state.tentativas = 0

    resposta = os.path.splitext(
        os.path.basename(escolha)
    )[0]

    st.session_state.resposta_correta = resposta

    st.session_state.dicas = gerar_dicas(
        os.path.basename(escolha)
    )

# =====================================================
# NOVA RODADA
# =====================================================

if st.session_state.botao_jogar_novamente:
    st.session_state.botao_jogar_novamente = False
    escolher_nova_imagem()

# =====================================================
# TELA INICIAL
# =====================================================

if not st.session_state.jogo_iniciado:

    st.title("🎯 Jogo das Dicas")

    st.write(
        """
Tente descobrir o que existe na imagem.

- Peça dicas para ajudar.
- Cada dica reduz o desfoque.
- Você possui até 4 tentativas.
        """
    )

    if st.button(
        "Iniciar Jogo",
        use_container_width=True
    ):
        st.session_state.jogo_iniciado = True
        escolher_nova_imagem()
        st.rerun()

    st.stop()

# =====================================================
# EXIBIÇÃO
# =====================================================

blur = (
    0
    if st.session_state.acertou
    or st.session_state.revelada
    else st.session_state.blur_atual
)

imagem = aplicar_desfoque(
    st.session_state.imagem_atual,
    blur
)

col_img, col_lateral = st.columns([2, 1])

# =====================================================
# IMAGEM
# =====================================================

with col_img:
    st.image(imagem)

# =====================================================
# LATERAL
# =====================================================

with col_lateral:

    st.subheader("💡 Dicas")

    if st.session_state.dicas:

        for i in range(
            st.session_state.indice_dica
        ):
            st.markdown(
                f"- {st.session_state.dicas.get(f'dica{i+1}', '')}"
            )

    if (
        not st.session_state.acertou
        and not st.session_state.revelada
    ):
        if st.button("Pedir Dica"):

            if (
                st.session_state.indice_dica
                < NUM_DICAS
            ):

                st.session_state.indice_dica += 1

                st.session_state.blur_atual = (
                    VALORES_BLUR[
                        st.session_state.indice_dica
                    ]
                )

                st.rerun()

            else:
                st.warning(
                    "Não há mais dicas."
                )

    # ==========================================
    # FORMULÁRIO
    # ==========================================

    if (
        not st.session_state.acertou
        and not st.session_state.revelada
    ):

        with st.form("form_resposta"):

            palpite = st.text_input(
                "Digite sua resposta:"
            )

            enviar = st.form_submit_button(
                "Enviar"
            )

            if enviar:

                if not palpite.strip():

                    st.warning(
                        "Digite uma resposta."
                    )

                else:

                    correto = normalizar(
                        st.session_state.resposta_correta
                    )

                    resposta_usuario = normalizar(
                        palpite
                    )

                    if (
                        resposta_usuario
                        == correto
                    ):

                        st.session_state.acertou = True

                        st.session_state.blur_atual = 0

                        st.rerun()

                    else:

                        st.session_state.tentativas += 1

                        if (
                            st.session_state.tentativas
                            >= 4
                        ):

                            st.session_state.revelada = True
                            st.session_state.blur_atual = 0

                            st.rerun()

                        else:

                            st.error(
                                f"Resposta incorreta. "
                                f"Tentativas restantes: "
                                f"{4 - st.session_state.tentativas}"
                            )

# =====================================================
# RESULTADOS
# =====================================================

if st.session_state.acertou:

    st.success(
        "🎉 Parabéns! Você acertou!"
    )

    st.balloons()

    if st.button(
        "Jogar Novamente",
        use_container_width=True
    ):
        st.session_state.botao_jogar_novamente = True
        st.rerun()

elif st.session_state.revelada:

    st.error(
        "❌ Você não acertou."
    )

    st.info(
        f"Resposta correta: "
        f"**{normalizar(st.session_state.resposta_correta).title()}**"
    )

    if st.button(
        "Jogar Novamente",
        use_container_width=True
    ):
        st.session_state.botao_jogar_novamente = True
        st.rerun()

else:

    if st.button(
        "Pular Imagem",
        use_container_width=True
    ):
        st.session_state.botao_jogar_novamente = True
        st.rerun()