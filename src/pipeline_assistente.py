"""Etapa 2: pipeline do assistente virtual instrumentado com Langfuse.

Parte A (itens 1 a 3): um trace com span raiz `assistente-recomendacao-pipeline`
    ├── load-dataset   (input: path do dataset · output: pergunta selecionada)
    ├── preprocessing  (input/output da pergunta · metadata: comprimento)
    ├── load-prompt    (arquivo prompts/assistente_calmaria.md)
    └── generation     (chamada ao modelo via wrapper langfuse.openai: tokens, custo, latência)

Parte B (item 4): experimento com duas versões de prompt, em um trace
`experimento-prompts` com spans `run-baseline` e `run-improved`.

Uso:
    python src/pipeline_assistente.py            # linha 0 do dataset
    python src/pipeline_assistente.py 34         # outra linha (índice)
"""
import sys

import pandas as pd
from langfuse import get_client, propagate_attributes

from config import DATASET_PATH, MODELO_ASSISTENTE, carregar_prompt, chat, get_llm_client

langfuse = get_client()
client = get_llm_client()

PROMPT_PADRAO = "assistente_calmaria.md"
PROMPT_FILES = {
    "baseline": "assistente_baseline.md",
    "improved": "assistente_improved.md",
}


def validar_conexao() -> None:
    """Item 1: valida as chaves do Langfuse antes de rodar."""
    if langfuse.auth_check():
        print("Conexão com o Langfuse validada.")
    else:
        print("ATENÇÃO: Langfuse sem autenticação (verifique o .env). Os traces não serão enviados.")


def carregar_interacao(idx: int) -> tuple[pd.Series, str]:
    with langfuse.start_as_current_observation(as_type="span", name="load-dataset") as span:
        df = pd.read_csv(DATASET_PATH)
        linha = df.iloc[idx]
        span.update(
            input={"dataset_path": str(DATASET_PATH), "indice": idx},
            output={"pergunta": linha.pergunta_cliente},
            metadata={"linhas_dataset": len(df), "id_interacao": int(linha.id)},
        )
    return linha, linha.pergunta_cliente


def preprocessar(pergunta: str) -> str:
    with langfuse.start_as_current_observation(as_type="span", name="preprocessing") as span:
        limpa = pergunta.strip()
        span.update(
            input=pergunta,
            output=limpa,
            metadata={"comprimento_original": len(pergunta), "comprimento_pergunta": len(limpa)},
        )
    return limpa


def carregar_prompt_span(nome_arquivo: str, versao: str = "v1") -> str:
    with langfuse.start_as_current_observation(as_type="span", name="load-prompt") as span:
        prompt = carregar_prompt(nome_arquivo)
        span.update(
            input={"arquivo": f"prompts/{nome_arquivo}"},
            output=prompt,
            metadata={"versao_prompt": versao, "caracteres": len(prompt)},
        )
    return prompt


def executar_pipeline(idx: int = 0) -> str:
    """Parte A: trace completo de uma interação."""
    with langfuse.start_as_current_observation(as_type="span", name="assistente-recomendacao-pipeline") as raiz:
        with propagate_attributes(
            session_id=f"sessao-pipeline-linha-{idx}",
            user_id=f"cliente-linha-{idx}",
            tags=["assistente-spa", "recomendacao", MODELO_ASSISTENTE],
            metadata={"environment": "development", "version": "v1", "dataset_path": str(DATASET_PATH)},
        ):
            linha, pergunta = carregar_interacao(idx)
            pergunta = preprocessar(pergunta)
            prompt = carregar_prompt_span(PROMPT_PADRAO)
            resposta = chat(client, MODELO_ASSISTENTE, prompt, pergunta, nome="resposta-assistente")
            raiz.update(
                input=pergunta,
                output=resposta,
                metadata={"categoria": linha.categoria, "intencao": linha.intencao, "perfil": linha.perfil_cliente},
            )
            trace_id = langfuse.get_current_trace_id()
    print(f"\n[Parte A] Pergunta: {pergunta}\nResposta: {resposta}")
    if trace_id:
        print(f"Trace: {langfuse.get_trace_url(trace_id=trace_id)}")
    return resposta


def experimentar_prompts(idx: int = 0) -> dict[str, str]:
    """Parte B: mesma pergunta respondida por duas versões de prompt, no mesmo trace."""
    resultados: dict[str, str] = {}
    with langfuse.start_as_current_observation(as_type="span", name="experimento-prompts") as raiz:
        with propagate_attributes(
            session_id=f"sessao-experimento-linha-{idx}",
            user_id=f"cliente-linha-{idx}",
            tags=["assistente-spa", "recomendacao", "experimento-prompt", MODELO_ASSISTENTE],
            metadata={"environment": "development", "version": "v1", "dataset_path": str(DATASET_PATH)},
        ):
            linha, pergunta = carregar_interacao(idx)
            pergunta = preprocessar(pergunta)
            for versao, arquivo in PROMPT_FILES.items():
                with langfuse.start_as_current_observation(as_type="span", name=f"run-{versao}") as run:
                    prompt = carregar_prompt_span(arquivo, versao=versao)
                    resposta = chat(client, MODELO_ASSISTENTE, prompt, pergunta, nome=f"resposta-{versao}")
                    run.update(
                        input=pergunta,
                        output=resposta,
                        metadata={"versao_prompt": versao, "arquivo": arquivo, "tamanho_resposta": len(resposta)},
                    )
                resultados[versao] = resposta
            raiz.update(
                input=pergunta,
                output=resultados,
                metadata={"resposta_esperada": linha.resposta_esperada, "versoes": list(PROMPT_FILES)},
            )
            trace_id = langfuse.get_current_trace_id()
    print(f"\n[Parte B] Pergunta: {pergunta}")
    for versao, resposta in resultados.items():
        print(f"- {versao}: {resposta}")
    if trace_id:
        print(f"Trace: {langfuse.get_trace_url(trace_id=trace_id)}")
    return resultados


if __name__ == "__main__":
    indice = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    validar_conexao()
    try:
        executar_pipeline(indice)
        experimentar_prompts(indice)
    finally:
        langfuse.flush()  # o envio é assíncrono: sem flush, spans se perdem quando o script termina
