# Calmaria Spas · Governança, observabilidade, avaliação e estratégia de produto com IA

> Checkpoint Especialista em IA, Nível 3 (Alura). Dados fictícios.

## O problema

A Calmaria Spas tem um assistente virtual baseado em LLM que recomenda tratamentos de bem-estar. Os clientes reclamam de **recomendações genéricas** e **respostas inconsistentes**, e a equipe **não enxerga** o que o modelo faz em produção: qual prompt foi usado, quanto custa cada interação, por que uma resposta saiu errada. Ao mesmo tempo, a empresa está expandindo o uso de IA e lida com **dados de saúde**: 1 em cada 5 perguntas do dataset cita dor, gestação, alergia ou condição de pele.

## A solução, em quatro frentes conectadas

```
Governança ──define regras e riscos──► Observabilidade ──gera evidências──► Avaliação ──orienta──► Estratégia de produto
     ▲                                                                                                  │
     └──────────────────────── monitoramento contínuo realimenta a governança ─────────────────────────┘
```

| Etapa | Entregáveis |
|---|---|
| **1. Governança** | [Inventário de soluções e matriz de riscos](docs/etapa1/governanca_calmaria.xlsx) · [Política de uso responsável](docs/etapa1/politica_uso_responsavel_ia.md) · [Fluxo de aprovação](docs/etapa1/fluxo_aprovacao_ia.md) |
| **2. Observabilidade** | [`src/pipeline_assistente.py`](src/pipeline_assistente.py) · [prompts](prompts/) · [Verificação no Langfuse](docs/etapa2/verificacao_langfuse.md) |
| **3. Avaliação** | [`src/avaliacao_assistente.py`](src/avaliacao_assistente.py) · [Documentação](docs/etapa3/avaliacao_automatizada.md) · resultados em [`resultados/`](resultados/) |
| **4. Produto** | [AI Project Canvas, Matriz CSD, proto-persona, rollout e cadência](docs/etapa4/estrategia_produto_calmaria.xlsx) · [Plano de rollout e monitoramento](docs/etapa4/plano_rollout_monitoramento.md) · [Síntese executiva](docs/etapa4/sintese_executiva.md) |

### 1. Governança
- Inventário de 5 soluções de IA com classificação de risco no estilo do AI Act: o assistente é de risco **alto**, por tratar dados de saúde e interagir com o público.
- Política escrita para áreas não técnicas, com 4 princípios, regras do que pode e do que não pode, um processo de aprovação proporcional ao risco e papéis definidos (Comitê de IA, IA Champions, equipe de dados, DPO).
- Matriz com 9 riscos do assistente (operacionais, reputacionais, legais e de dados), cada um com mitigação e responsável.

![Fluxo de aprovação](docs/img/fluxo_aprovacao_ia.png)

### 2. Observabilidade com Langfuse
- Trace com span raiz `assistente-recomendacao-pipeline` e spans `load-dataset`, `preprocessing`, `load-prompt`, além da **generation** automática pelo wrapper `langfuse.openai` (tokens, custo e latência).
- `propagate_attributes` com `session_id`, `user_id`, tags e metadata (`environment`, `version`, `dataset_path`).
- Experimento `baseline` x `improved` com o dicionário `PROMPT_FILES` e spans `run-baseline` e `run-improved`.

![Hierarquia do trace](docs/img/hierarquia_trace.png)

### 3. Avaliação automatizada
- **Intenção:** classificação fechada com 7 opções, comparada ao gabarito (score 0 ou 1) e registrada como `intent_match`.
- **`simple_score`:** tamanho, resposta longa e menção às 5 primeiras palavras da resposta esperada.
- **LLM-as-Judge:** nota de 1 a 5 em 5 critérios, no formato `SCORE: X | REASON: ...`, com parsing protegido (score 0 e nível `ERROR` em caso de falha).
- **Priorização:** score ≤ 3 vai para revisão humana, e score ≤ 2 é crítico, com fallback pelo prompt aprimorado, rejulgamento e evento `fallback-applied`. O resumo traz score médio, severidades, fallbacks e categorias críticas (`Counter`).

### 4. Estratégia de produto
- AI Project Canvas da **recomendação personalizada de pacotes**, começando pelo problema e não pela IA, com atenção a viés de popularidade, viés de perfil e cold start.
- Rollout com shadow mode → 1% → 5% → 10% → 20% → 100%, com critérios de estabilização, cadência de monitoramento e ciclo de degradação.
- North Star Metric: **agendamentos personalizados concluídos por cliente ativo por mês**.

![Ciclo de degradação](docs/img/ciclo_degradacao.png)

## Tecnologias
Python 3.10+ · Langfuse SDK (Python) · OpenAI (gpt-4o-mini como assistente, gpt-4.1-mini como juiz) · pandas · python-dotenv · `collections.Counter` · Mermaid · Google Sheets (planilhas `.xlsx`)

## Como executar

```bash
python -m venv venv && source venv/bin/activate     # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                                 # preencha as chaves OpenAI e Langfuse

python src/pipeline_assistente.py      # 2ª etapa: trace do pipeline + experimento de prompts
python src/avaliacao_assistente.py     # 3ª etapa: intenção, simple_score, juiz e fallback
```

Sem chaves, `MODO_OFFLINE=1` usa um cliente simulado para testar o fluxo de ponta a ponta (sem envio ao Langfuse). Saídas em [`resultados/teste_offline_simulado.txt`](resultados/teste_offline_simulado.txt). **Os números do modo offline são simulados e não representam a qualidade real do assistente.**

## Desafios e aprendizados
- **Envio assíncrono:** sem `langfuse.flush()` no fim do script, spans se perdem. O flush fica num bloco `finally`, para rodar mesmo se houver erro.
- **Wrapper certo:** a generation só é registrada automaticamente quando o cliente vem de `langfuse.openai`.
- **O juiz também erra o formato:** o parsing de `SCORE: X` precisa de `try/except`. Uma falha vira score 0 com nível `ERROR`, para entrar na revisão em vez de passar despercebida.
- **Métricas simples enganam:** o `simple_score` marca "menciona o esperado" quando a resposta genérica contém palavras como "para". Ele serve como sinal barato, mas não substitui o juiz.
- **O fallback usa a pergunta original**, não o `judge_input`, e a nova resposta é julgada de novo.
- **Controle de variáveis:** uma amostra fixa e deliberada (todas as intenções e categorias, mais casos sensíveis) torna as comparações entre versões justas.
- **Governança é o que dá sentido às métricas:** os thresholds de revisão e de fallback são o apetite de risco da política, traduzido em código.

## Estrutura
```
├── data/calmaria_interacoes.csv
├── prompts/            assistente (v1, baseline, improved), classificação de intenção, juiz
├── src/                config, pipeline instrumentado, avaliação e cliente offline simulado
├── docs/
│   ├── etapa1/         governança: planilha, política e fluxo de aprovação
│   ├── etapa2/         verificação no Langfuse
│   ├── etapa3/         avaliação automatizada
│   ├── etapa4/         canvas, CSD, persona, rollout, monitoramento e síntese executiva
│   └── img/            diagramas (PNG e fonte .mmd)
└── resultados/         saídas das execuções
```
