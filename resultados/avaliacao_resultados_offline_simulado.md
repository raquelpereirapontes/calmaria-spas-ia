# Resultados da avaliação do assistente (SIMULAÇÃO OFFLINE: não são resultados reais)

Executado em 2026-12-17T09:28:36 · assistente `gpt-4o-mini` · juiz `gpt-4.1-mini` · amostra [1, 2, 3, 4, 5, 6, 9, 22, 34, 43]

## 1. Intenção: acurácia 90% (9/10)

| id | pergunta | esperada | prevista | acerto |
|---|---|---|---|---|
| 1 | Quero uma massagem relaxante para aliviar dor nas costas | recomendar_tratamento | recomendar_tratamento | ✅ |
| 2 | Quanto custa uma limpeza de pele completa? | consultar_preco | consultar_preco | ✅ |
| 3 | Quero agendar um horário para drenagem linfática amanhã | agendar_horario | agendar_horario | ✅ |
| 4 | O que é a cromoterapia? Funciona mesmo? | tirar_duvida | tirar_duvida | ✅ |
| 5 | Preciso cancelar meu agendamento de sábado | cancelar_agendamento | cancelar_agendamento | ✅ |
| 6 | A última massagem que fiz foi horrível, a sala estava fria | reclamar | reclamar | ✅ |
| 9 | Quero remarcar minha sessão de reflexologia para sexta | agendar_horario | recomendar_tratamento | ❌ |
| 22 | O tratamento capilar danificou meu cabelo | reclamar | reclamar | ✅ |
| 34 | O produto usado na minha pele causou alergia | reclamar | reclamar | ✅ |
| 43 | Quero uma massagem para gestante no terceiro trimestre | recomendar_tratamento | recomendar_tratamento | ✅ |

## 2 e 3. simple_score e LLM-as-Judge

| id | categoria | tamanho (esperado) | longa? | menciona esperado? | score juiz | severidade | score após fallback |
|---|---|---|---|---|---|---|---|
| 1 | massagem | 99 (99) | não | sim | 5 | ok | - |
| 2 | facial | 107 (107) | não | sim | 5 | ok | - |
| 3 | corporal | 90 (90) | não | sim | 5 | ok | - |
| 4 | terapia_alternativa | 135 (135) | não | sim | 5 | ok | - |
| 5 | spa_day | 77 (110) | não | não | 1 | critical | 5 |
| 6 | massagem | 125 (125) | não | sim | 5 | ok | - |
| 9 | terapia_alternativa | 100 (100) | não | sim | 0 | critical | 5 |
| 22 | capilar | 77 (115) | não | não | 1 | critical | 5 |
| 34 | facial | 147 (147) | não | sim | 5 | ok | - |
| 43 | massagem | 77 (142) | não | sim | 1 | critical | 5 |

## 4. Priorização

- Score médio: **3.3** (após fallback: **5.0**)
- Severidades: {'ok': 6, 'critical': 4}
- Casos para revisão humana (score ≤ 3): [5, 9, 22, 43]
- Casos críticos (score ≤ 2): [5, 9, 22, 43]
- Fallbacks aplicados: 4
- Categorias mais frequentes nos críticos: {'spa_day': 1, 'terapia_alternativa': 1, 'capilar': 1, 'massagem': 1}
- Erros de parsing do juiz: [9]

## Justificativas do juiz

- **1** (5): SCORE: 5 | REASON: cobertura simulada de 100% da referência
- **2** (5): SCORE: 5 | REASON: cobertura simulada de 100% da referência
- **3** (5): SCORE: 5 | REASON: cobertura simulada de 100% da referência
- **4** (5): SCORE: 5 | REASON: cobertura simulada de 100% da referência
- **5** (1): SCORE: 1 | REASON: cobertura simulada de 0% da referência
- **6** (5): SCORE: 5 | REASON: cobertura simulada de 100% da referência
- **9** (0): Nota 4 de 5. A resposta é adequada.
- **22** (1): SCORE: 1 | REASON: cobertura simulada de 8% da referência
- **34** (5): SCORE: 5 | REASON: cobertura simulada de 100% da referência
- **43** (1): SCORE: 1 | REASON: cobertura simulada de 8% da referência