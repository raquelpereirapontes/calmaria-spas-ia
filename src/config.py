"""Configurações compartilhadas: caminhos, modelos, amostra e clientes.

Variáveis do .env:
    OPENAI_API_KEY, LANGFUSE_SECRET_KEY, LANGFUSE_PUBLIC_KEY, LANGFUSE_BASE_URL
    MODELO_ASSISTENTE (padrão gpt-4o-mini), MODELO_JUIZ (padrão gpt-4.1-mini)
    MODO_OFFLINE=1 -> usa um cliente simulado (sem API) apenas para testar o fluxo.
"""
import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

RAIZ = Path(__file__).resolve().parent.parent
DATASET_PATH = RAIZ / "data" / "calmaria_interacoes.csv"
PROMPTS_DIR = RAIZ / "prompts"
RESULTADOS_DIR = RAIZ / "resultados"

MODELO_ASSISTENTE = os.getenv("MODELO_ASSISTENTE", "gpt-4o-mini")
MODELO_JUIZ = os.getenv("MODELO_JUIZ", "gpt-4.1-mini")
OFFLINE = os.getenv("MODO_OFFLINE", "0") == "1"

# Amostra fixa de 10 interações (controle de variáveis: a mesma em todas as avaliações).
# Cobre as 6 intenções, as 6 categorias, os 3 perfis e casos sensíveis:
#   9 = "remarcar" (ambíguo entre agendar e cancelar), 22 e 34 = reclamações com dano/alergia,
#   43 = gestante (risco à saúde).
AMOSTRA_IDS = [1, 2, 3, 4, 5, 6, 9, 22, 34, 43]


def carregar_prompt(nome_arquivo: str) -> str:
    return (PROMPTS_DIR / nome_arquivo).read_text(encoding="utf-8")


def get_llm_client():
    """Cliente OpenAI instrumentado pelo Langfuse (gera 'generations' automaticamente).
    Importante: importar de langfuse.openai, e não do módulo openai padrão."""
    if OFFLINE:
        from offline import FakeOpenAI

        return FakeOpenAI()
    from langfuse.openai import OpenAI

    return OpenAI()


def chat(client, modelo: str, system_prompt: str, mensagem: str, nome: str, temperature: float = 0.3) -> str:
    """Chamada ao modelo. O parâmetro `name` vira o nome da generation no Langfuse."""
    resposta = client.chat.completions.create(
        model=modelo,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": mensagem},
        ],
        temperature=temperature,
        name=nome,
    )
    return resposta.choices[0].message.content.strip()
