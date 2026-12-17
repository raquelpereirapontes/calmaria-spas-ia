"""Etapa 3: avaliação automatizada do assistente e priorização de casos críticos.

1. Avaliação objetiva de intenção   -> spans predict-intent e evaluation-intent
2. simple_score                       -> métricas simples nos metadados
3. LLM-as-Judge em batch              -> evaluation-{idx} → generate-answer-{idx} + judge-answer-{idx}
4. Priorização com threshold/fallback -> analyze-priority-cases (+ eventos fallback-applied)

Uso:
    python src/avaliacao_assistente.py
Saídas:
    resultados/avaliacao_resultados.json e resultados/avaliacao_resultados.md
"""
import json
from collections import Counter
from datetime import datetime

import pandas as pd
from langfuse import get_client, propagate_attributes

from config import (
    AMOSTRA_IDS, DATASET_PATH, MODELO_ASSISTENTE, MODELO_JUIZ, OFFLINE, RESULTADOS_DIR,
    carregar_prompt, chat, get_llm_client,
)

langfuse = get_client()
client = get_llm_client()

INTENCOES = [
    "recomendar_tratamento", "consultar_preco", "agendar_horario",
    "tirar_duvida", "cancelar_agendamento", "reclamar", "others",
]
SCORE_THRESHOLD_REVIEW = 3     # score <= 3 -> revisão humana
SCORE_THRESHOLD_FALLBACK = 2   # score <= 2 -> crítico: aplica fallback
PROMPT_ASSISTENTE = "assistente_calmaria.md"
PROMPT_FALLBACK = "assistente_improved.md"
ATRIBUTOS = dict(
    tags=["assistente-spa", "avaliacao", MODELO_ASSISTENTE, MODELO_JUIZ],
    metadata={"environment": "development", "version": "v1", "dataset_path": str(DATASET_PATH)},
)


def carregar_amostra() -> pd.DataFrame:
    df = pd.read_csv(DATASET_PATH)
    return df[df.id.isin(AMOSTRA_IDS)].reset_index(drop=True)


# ---------------------------------------------------------------------------
# 1. Avaliação objetiva de intenção
# ---------------------------------------------------------------------------
def normalizar_intencao(texto: str) -> str:
    intencao = texto.strip().lower().strip(".:'\"` ")
    return intencao if intencao in INTENCOES else "others"


def avaliar_intencoes(amostra: pd.DataFrame) -> list[dict]:
    prompt = carregar_prompt("classificar_intencao.md")
    resultados = []
    with langfuse.start_as_current_observation(as_type="span", name="avaliacao-intencao") as raiz:
        with propagate_attributes(session_id=f"avaliacao-intencao-{datetime.now():%Y%m%d-%H%M}", **ATRIBUTOS):
            for _, linha in amostra.iterrows():
                with langfuse.start_as_current_observation(as_type="span", name="predict-intent") as span:
                    bruto = chat(client, MODELO_ASSISTENTE, prompt, linha.pergunta_cliente,
                                 nome="classificar-intencao", temperature=0)
                    predicted_intent = normalizar_intencao(bruto)
                    span.update(input=linha.pergunta_cliente, output=predicted_intent,
                                metadata={"id": int(linha.id), "saida_bruta": bruto})
                with langfuse.start_as_current_observation(as_type="span", name="evaluation-intent") as span:
                    score = int(predicted_intent == linha.intencao)
                    span.update(
                        input={"predicted_intent": predicted_intent, "ground_truth": linha.intencao},
                        output={"score": score},
                        metadata={"id": int(linha.id), "categoria": linha.categoria},
                        level="DEFAULT" if score else "WARNING",
                    )
                    span.score(name="intent_match", value=score, data_type="NUMERIC")
                resultados.append({"id": int(linha.id), "pergunta": linha.pergunta_cliente,
                                   "intencao": linha.intencao, "predicted_intent": predicted_intent, "score": score})
            acuracia = sum(r["score"] for r in resultados) / len(resultados)
            raiz.update(input={"amostra_ids": AMOSTRA_IDS}, output={"acuracia_intencao": acuracia})
    return resultados


# ---------------------------------------------------------------------------
# 2. simple_score
# ---------------------------------------------------------------------------
def simple_score(answer: str, expected_answer: str) -> dict:
    """Métricas simples, sem LLM. `mentions_expected` compara palavras inteiras (em minúsculas),
    para que "a" não seja encontrado dentro de "para", por exemplo."""
    primeiras = [p.strip(".,!?;:()") for p in expected_answer.lower().split()[:5]]
    palavras_resposta = {p.strip(".,!?;:()") for p in answer.lower().split()}
    return {
        "length": len(answer),
        "expected_length": len(expected_answer),
        "is_long": len(answer) > 200,
        "mentions_expected": any(p and p in palavras_resposta for p in primeiras),
    }


# ---------------------------------------------------------------------------
# 3. LLM-as-Judge
# ---------------------------------------------------------------------------
def montar_judge_input(pergunta: str, esperada: str, gerada: str) -> str:
    return (f"Pergunta do cliente: {pergunta}\n"
            f"Resposta esperada: {esperada}\n"
            f"Resposta gerada: {gerada}")


def extrair_score(judge_score: str) -> int:
    """Extrai o número de 'SCORE: X | REASON: ...'. Lança ValueError se o formato não bater."""
    valor = int(judge_score.split("SCORE:")[1].split()[0].strip("|"))
    if not 1 <= valor <= 5:
        raise ValueError(f"score fora da escala 1-5: {valor}")
    return valor


def julgar(idx: int, pergunta: str, esperada: str, gerada: str, nome_span: str) -> dict:
    prompt_juiz = carregar_prompt("juiz_calmaria.md")
    with langfuse.start_as_current_observation(as_type="span", name=nome_span) as span:
        judge_input = montar_judge_input(pergunta, esperada, gerada)
        judge_score = chat(client, MODELO_JUIZ, prompt_juiz, judge_input, nome="juiz", temperature=0)
        try:
            score_value, erro = extrair_score(judge_score), None
            span.update(input=judge_input, output={"judge_score": judge_score, "score_value": score_value})
        except (IndexError, ValueError) as e:
            score_value, erro = 0, f"Falha no parsing do juiz: {e}"
            span.update(input=judge_input, output={"judge_score": judge_score, "score_value": 0},
                        level="ERROR", status_message=erro)
        span.score(name="judge_score", value=score_value, data_type="NUMERIC")
    return {"judge_score": judge_score, "score_value": score_value, "erro_parsing": erro}


def avaliar_respostas(amostra: pd.DataFrame) -> list[dict]:
    prompt = carregar_prompt(PROMPT_ASSISTENTE)
    resultados = []
    for _, linha in amostra.iterrows():
        idx = int(linha.id)
        with langfuse.start_as_current_observation(as_type="span", name=f"evaluation-{idx}") as raiz:
            with langfuse.start_as_current_observation(as_type="span", name=f"generate-answer-{idx}") as span:
                resposta = chat(client, MODELO_ASSISTENTE, prompt, linha.pergunta_cliente, nome="resposta-assistente")
                scores = simple_score(resposta, linha.resposta_esperada)
                span.update(input=linha.pergunta_cliente, output=resposta,
                            metadata={"simple_score": scores, "prompt": PROMPT_ASSISTENTE})
            juiz = julgar(idx, linha.pergunta_cliente, linha.resposta_esperada, resposta, f"judge-answer-{idx}")
            raiz.update(input=linha.pergunta_cliente, output={"resposta": resposta, **juiz},
                        metadata={"categoria": linha.categoria, "intencao": linha.intencao,
                                  "perfil": linha.perfil_cliente, "simple_score": scores})
        resultados.append({"id": idx, "pergunta": linha.pergunta_cliente, "categoria": linha.categoria,
                           "intencao": linha.intencao, "resposta_esperada": linha.resposta_esperada,
                           "resposta": resposta, "simple_score": scores, **juiz})
    return resultados


# ---------------------------------------------------------------------------
# 4. Priorização de casos críticos
# ---------------------------------------------------------------------------
def severidade(score: int) -> str:
    if score <= SCORE_THRESHOLD_FALLBACK:
        return "critical"
    if score <= SCORE_THRESHOLD_REVIEW:
        return "review"
    return "ok"


def analisar_prioridades(resultados: list[dict]) -> dict:
    prompt_fallback = carregar_prompt(PROMPT_FALLBACK)
    with langfuse.start_as_current_observation(as_type="span", name="analyze-priority-cases") as span:
        for r in resultados:
            r["severidade"] = severidade(r["score_value"])
        review_cases = [r for r in resultados if r["score_value"] <= SCORE_THRESHOLD_REVIEW]
        critical = [r for r in resultados if r["severidade"] == "critical"]

        fallbacks = 0
        for r in critical:
            # Fallback: a PERGUNTA ORIGINAL vai ao modelo com o prompt alternativo (não o judge_input).
            nova = chat(client, MODELO_ASSISTENTE, prompt_fallback, r["pergunta"], nome="resposta-fallback")
            rejulgamento = julgar(r["id"], r["pergunta"], r["resposta_esperada"], nova, f"rejudge-answer-{r['id']}")
            r["fallback"] = {"resposta": nova, "prompt": PROMPT_FALLBACK, **rejulgamento}
            fallbacks += 1
            span.create_event(
                name="fallback-applied",
                input={"id": r["id"], "score_original": r["score_value"], "resposta_original": r["resposta"]},
                output={"score_apos_fallback": rejulgamento["score_value"], "nova_resposta": nova},
                metadata={"categoria": r["categoria"], "prompt_fallback": PROMPT_FALLBACK},
                level="WARNING",
            )

        scores = [r["score_value"] for r in resultados]
        scores_finais = [r.get("fallback", {}).get("score_value", r["score_value"]) for r in resultados]
        resumo = {
            "score_medio": round(sum(scores) / len(scores), 2),
            "score_medio_apos_fallback": round(sum(scores_finais) / len(scores_finais), 2),
            "severidades": dict(Counter(r["severidade"] for r in resultados)),
            "review_cases": [r["id"] for r in review_cases],
            "critical_cases": [r["id"] for r in critical],
            "fallbacks_aplicados": fallbacks,
            "categorias_criticas": dict(Counter(r["categoria"] for r in critical).most_common()),
            "erros_parsing": [r["id"] for r in resultados if r["erro_parsing"]],
        }
        span.update(input={"thresholds": {"review": SCORE_THRESHOLD_REVIEW, "fallback": SCORE_THRESHOLD_FALLBACK}},
                    output=resumo)
    return resumo


# ---------------------------------------------------------------------------
# Relatório
# ---------------------------------------------------------------------------
def salvar(intencoes: list[dict], respostas: list[dict], resumo: dict) -> None:
    RESULTADOS_DIR.mkdir(exist_ok=True)
    sufixo = "_offline_simulado" if OFFLINE else ""
    base = RESULTADOS_DIR / f"avaliacao_resultados{sufixo}"
    acuracia = sum(i["score"] for i in intencoes) / len(intencoes)
    dados = {"executado_em": datetime.now().isoformat(timespec="seconds"), "modo_offline": OFFLINE,
             "modelos": {"assistente": MODELO_ASSISTENTE, "juiz": MODELO_JUIZ},
             "acuracia_intencao": acuracia, "intencoes": intencoes, "respostas": respostas, "resumo": resumo}
    base.with_suffix(".json").write_text(json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8")

    linhas = [
        f"# Resultados da avaliação do assistente{' (SIMULAÇÃO OFFLINE: não são resultados reais)' if OFFLINE else ''}",
        f"\nExecutado em {dados['executado_em']} · assistente `{MODELO_ASSISTENTE}` · juiz `{MODELO_JUIZ}` · amostra {AMOSTRA_IDS}\n",
        f"## 1. Intenção: acurácia {acuracia:.0%} ({sum(i['score'] for i in intencoes)}/{len(intencoes)})\n",
        "| id | pergunta | esperada | prevista | acerto |", "|---|---|---|---|---|",
        *[f"| {i['id']} | {i['pergunta']} | {i['intencao']} | {i['predicted_intent']} | {'✅' if i['score'] else '❌'} |"
          for i in intencoes],
        "\n## 2 e 3. simple_score e LLM-as-Judge\n",
        "| id | categoria | tamanho (esperado) | longa? | menciona esperado? | score juiz | severidade | score após fallback |",
        "|---|---|---|---|---|---|---|---|",
        *[f"| {r['id']} | {r['categoria']} | {r['simple_score']['length']} ({r['simple_score']['expected_length']}) "
          f"| {'sim' if r['simple_score']['is_long'] else 'não'} | {'sim' if r['simple_score']['mentions_expected'] else 'não'} "
          f"| {r['score_value']} | {r['severidade']} | {r.get('fallback', {}).get('score_value', '-')} |" for r in respostas],
        "\n## 4. Priorização\n",
        f"- Score médio: **{resumo['score_medio']}** (após fallback: **{resumo['score_medio_apos_fallback']}**)",
        f"- Severidades: {resumo['severidades']}",
        f"- Casos para revisão humana (score ≤ {SCORE_THRESHOLD_REVIEW}): {resumo['review_cases']}",
        f"- Casos críticos (score ≤ {SCORE_THRESHOLD_FALLBACK}): {resumo['critical_cases']}",
        f"- Fallbacks aplicados: {resumo['fallbacks_aplicados']}",
        f"- Categorias mais frequentes nos críticos: {resumo['categorias_criticas']}",
        f"- Erros de parsing do juiz: {resumo['erros_parsing']}",
        "\n## Justificativas do juiz\n",
        *[f"- **{r['id']}** ({r['score_value']}): {r['judge_score']}" for r in respostas],
    ]
    base.with_suffix(".md").write_text("\n".join(linhas), encoding="utf-8")
    print(f"\nResultados salvos em {base}.json e {base}.md")


def main():
    amostra = carregar_amostra()
    try:
        with propagate_attributes(session_id=f"avaliacao-{datetime.now():%Y%m%d-%H%M}", **ATRIBUTOS):
            intencoes = avaliar_intencoes(amostra)
            respostas = avaliar_respostas(amostra)
            resumo = analisar_prioridades(respostas)
    finally:
        langfuse.flush()

    acuracia = sum(i["score"] for i in intencoes) / len(intencoes)
    print(f"Acurácia de intenção: {acuracia:.0%}")
    for i in intencoes:
        if not i["score"]:
            print(f"  erro id {i['id']}: esperado {i['intencao']}, previsto {i['predicted_intent']}")
    print(f"Score médio do juiz: {resumo['score_medio']} (após fallback: {resumo['score_medio_apos_fallback']})")
    print(f"Severidades: {resumo['severidades']}")
    print(f"Fallbacks aplicados: {resumo['fallbacks_aplicados']}")
    print(f"Categorias mais frequentes nos casos críticos: {resumo['categorias_criticas']}")
    salvar(intencoes, respostas, resumo)


if __name__ == "__main__":
    main()
