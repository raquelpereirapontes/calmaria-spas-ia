# Avaliação automatizada e priorização de casos críticos

Implementação: [`src/avaliacao_assistente.py`](../../src/avaliacao_assistente.py) · prompts: [`classificar_intencao.md`](../../prompts/classificar_intencao.md), [`juiz_calmaria.md`](../../prompts/juiz_calmaria.md), fallback [`assistente_improved.md`](../../prompts/assistente_improved.md)

## Amostra (controle de variáveis)
A mesma amostra fixa de 10 interações é usada em todas as avaliações: ids `[1, 2, 3, 4, 5, 6, 9, 22, 34, 43]`. Ela cobre as 6 intenções, as 6 categorias e os 3 perfis, e inclui casos sensíveis: remarcação ambígua (9), cabelo danificado (22), alergia (34) e gestante (43).

## Hierarquia no Langfuse
```
avaliacao-intencao
 ├─ predict-intent  (generation classificar-intencao)   × 10
 └─ evaluation-intent (score intent_match 0/1)          × 10
evaluation-{id}                                          × 10
 ├─ generate-answer-{id} (metadata: simple_score)
 └─ judge-answer-{id}    (judge_score + score_value; ERROR se o parsing falhar)
analyze-priority-cases
 ├─ evento fallback-applied (para cada caso crítico)
 └─ rejudge-answer-{id}
```

## Regras
| Regra | Valor | Ação |
|---|---|---|
| `SCORE_THRESHOLD_REVIEW` | 3 | score ≤ 3 → `review_cases` (revisão humana) |
| `SCORE_THRESHOLD_FALLBACK` | 2 | score ≤ 2 → `critical` → regenera com o prompt aprimorado usando a **pergunta original** e julga de novo |
| Erro de parsing do juiz | score 0 | span com `level=ERROR` e o texto bruto guardado em `judge_score` |

## Resultados
- **Execução real** (com as chaves): `resultados/avaliacao_resultados.md` e `.json`, gerados pelo script.
- **Simulação offline** (sem API, para validar o fluxo): [`resultados/avaliacao_resultados_offline_simulado.md`](../../resultados/avaliacao_resultados_offline_simulado.md). Ela exercita acerto e erro de intenção, notas altas e baixas, erro de parsing do juiz (id 9), 4 fallbacks e rejulgamento. **Os números da simulação não são resultados reais.**
