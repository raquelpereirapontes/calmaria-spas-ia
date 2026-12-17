# Verificação da instrumentação no Langfuse

## Como executar

```bash
cp .env.example .env        # preencha OPENAI_API_KEY e as chaves LANGFUSE_*
pip install -r requirements.txt
python src/pipeline_assistente.py      # parte A (pipeline) + parte B (baseline x improved)
```

O script valida a conexão com `langfuse.auth_check()`, executa a linha 0 do dataset ("Quero uma massagem relaxante para aliviar dor nas costas"), imprime o link de cada trace e termina com `langfuse.flush()`, porque o envio é assíncrono.

## Hierarquia esperada dos traces

![Hierarquia do trace](../img/hierarquia_trace.png)

| Observação | Tipo | Input | Output | Metadata |
|---|---|---|---|---|
| `assistente-recomendacao-pipeline` | span raiz | pergunta | resposta | categoria, intenção, perfil |
| ├ `load-dataset` | span | `dataset_path`, índice | pergunta selecionada | linhas do dataset, id |
| ├ `preprocessing` | span | pergunta original | pergunta com `strip()` | `comprimento_pergunta` |
| ├ `load-prompt` | span | `prompts/assistente_calmaria.md` | texto do prompt | versão, caracteres |
| └ `resposta-assistente` | **generation** (wrapper `langfuse.openai`) | mensagens system + user | resposta | modelo, tokens de entrada e saída, custo, latência |

**Atributos propagados** com `propagate_attributes` para todas as observações do trace:
- `session_id`: `sessao-pipeline-linha-0`
- `user_id`: `cliente-linha-0`
- `tags`: `assistente-spa`, `recomendacao`, `gpt-4o-mini`
- `metadata`: `environment: development`, `version: v1`, `dataset_path`

**Experimento de prompts:** o trace `experimento-prompts` contém `load-dataset`, `preprocessing`, `run-baseline` e `run-improved`. Cada run tem seu `load-prompt` e sua generation (`resposta-baseline` e `resposta-improved`), e o span raiz guarda as duas respostas lado a lado para comparação.

## Evidências da execução (preencher após rodar com as chaves)

| Evidência | Print / valor |
|---|---|
| Lista de traces com as tags `assistente-spa` e `recomendacao` | `docs/img/langfuse_lista_traces.png` |
| Árvore do trace com span raiz, 3 spans filhos e generation | `docs/img/langfuse_trace_pipeline.png` |
| Generation: modelo, tokens de entrada/saída, custo (US$), latência (s) | modelo: ___ · tokens: ___ / ___ · custo: US$ ___ · latência: ___ s |
| Metadados propagados (session, user, tags, environment, version) | `docs/img/langfuse_metadata.png` |
| Experimento baseline x improved | `docs/img/langfuse_experimento_prompts.png` |
| Comparação qualitativa | baseline: ___ · improved: ___ |

## O que muda com a instrumentação

| Antes | Depois |
|---|---|
| Não se sabia por que uma resposta saiu inconsistente | Cada resposta tem o prompt (arquivo e versão), a entrada exata e a saída registrados |
| Custo por interação desconhecido | Tokens e custo por generation, agregáveis por sessão, usuário ou tag |
| Não se sabia qual prompt estava em produção | `load-prompt` registra o arquivo e a versão; o experimento compara versões no mesmo trace |
| Sem base para auditoria | Traces servem de evidência para o Comitê de IA e o DPO (com mascaramento de dados de saúde em produção) |

> Os scripts também rodam em `MODO_OFFLINE=1`, com um cliente simulado e sem envio ao Langfuse, apenas para testar o fluxo. Saída em [`resultados/teste_offline_simulado.txt`](../../resultados/teste_offline_simulado.txt). Esses números não são resultados reais.
