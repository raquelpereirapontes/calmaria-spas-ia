# Plano de rollout e monitoramento: recomendação personalizada de pacotes

> Funcionalidade: **"Recomendação personalizada de pacotes de spa baseada em histórico e preferências do cliente"**.
> Planilha de apoio: [`estrategia_produto_calmaria.xlsx`](estrategia_produto_calmaria.xlsx) (abas *Rollout controlado* e *Cadência de monitoramento*).

## 1. Rollout controlado

O lançamento é feito com **feature flag**, permitindo voltar ao modelo anterior em até 15 minutos.

| Fase | % do tráfego | Duração mínima | Perfil do grupo | Critério de estabilização para avançar |
|---|---|---|---|---|
| **0. Shadow mode** | 0% (roda em paralelo, sem aparecer) | **1 a 2 semanas** | Todo o tráfego; o cliente vê só o modelo antigo | Precision@5 ≥ baseline; cobertura do catálogo ≥ 30%; latência p95 < 300 ms; **zero** sugestões contra restrições declaradas |
| **1. Canário** | **1%** | 3 dias | Colaboradores e clientes VIP que aceitaram o beta | CTR ≥ baseline por **3 dias consecutivos**; erros < 0,5%; nenhum incidente de saúde ou dados; dislike < 10% |
| **2. Expansão inicial** | **5%** | 5 dias | Clientes recorrentes (com histórico) em 2 unidades | CTR ≥ baseline + 5% por 3 dias consecutivos; latência p95 < 300 ms; taxa de fallback < 30% |
| **3. Teste A/B** | **10%** | 2 semanas | Amostra aleatória estratificada (novo, recorrente, VIP) | Conversão maior que o controle com significância estatística (p < 0,05); receita por sessão ≥ controle |
| **4. Expansão ampla** | **20%** | 1 semana | Todas as unidades, incluindo clientes novos (cold start) | Métricas do A/B mantidas; nenhuma categoria acima de 50% das recomendações; custo dentro do orçamento |
| **5. Lançamento** | **100%** | Contínuo | Todos os clientes | Cadência de monitoramento abaixo |

**Regras gerais:**
- Não se avança de fase sem **todos** os critérios cumpridos. Se um critério falhar, a fase continua por mais um ciclo; se falhar duas vezes, volta à fase anterior.
- Qualquer incidente de saúde (recomendação contrária a uma restrição declarada) ou de dados leva ao **rollback imediato** e à comunicação ao Comitê de IA.
- Clientes novos entram só na fase 4, porque o cold start é o maior risco do modelo. Antes disso, recebem o fallback (mais populares com diversidade e quiz de preferências).

## 2. Cadência de monitoramento

| Frequência | Métricas | Gatilho de alerta | Responsável |
|---|---|---|---|
| **Diária** | Taxa de clique (CTR) nas recomendações | Queda > 15% vs. média de 7 dias | Produto |
| | Zero results / taxa de fallback | > 30% das sessões | Engenharia de IA |
| | Latência p95 (vitrine e assistente) | > 300 ms / > 3 s | Engenharia |
| | Erros (API, parsing do juiz) | > 1% | Engenharia de IA |
| **Semanal** | Conversão por sessão **com IA x sem IA** | Diferença negativa por 2 semanas | Produto |
| | Feedback explícito (like/dislike) | Dislike > 20% | Produto + CX |
| | Categorias mais recomendadas x mais agendadas | Uma categoria > 50% (viés de popularidade) | Ciência de dados |
| | Score médio do LLM-as-Judge e casos críticos do assistente | Média < 4 ou críticos > 10% | Engenharia de IA |
| **Mensal** | Drift de dados (perfis, categorias, sazonalidade) | PSI > 0,2 em variável-chave | Ciência de dados |
| | Custo por inferência e custo total | Acima do orçamento | Engenharia + Financeiro |
| | Necessidade de retreinamento (precision@5 em dados recentes) | Queda > 10% | Ciência de dados |
| **Trimestral** | **North Star Metric**: agendamentos personalizados concluídos por cliente ativo | Abaixo da meta | Diretoria + Produto |
| | Receita incremental atribuída à IA (com IA x controle) | Retorno < custo | Diretoria |
| | Retenção em 90 dias e NPS | Queda vs. trimestre anterior | Diretoria + CX |

## 3. Ciclo de ação para degradação

![Ciclo de degradação](../img/ciclo_degradacao.png)

```mermaid
flowchart LR
    A["⚠️ Alerta de degradação<br/>(CTR, score, drift, incidente)"] --> B["1. Fallback<br/>mais populares com diversidade<br/>ou modelo anterior via feature flag"]
    B --> C["2. Coleta de dados novos<br/>traces do Langfuse, feedback,<br/>agendamentos recentes"]
    C --> D["3. Ajuste<br/>retreino, prompt, regras,<br/>features ou thresholds"]
    D --> E["4. Shadow mode<br/>novo modelo em paralelo,<br/>sem exibir"]
    E --> F["5. Teste A/B<br/>novo x atual"]
    F --> G["6. Rollout gradual<br/>1% → 5% → 10% → 20% → 100%"]
    G --> H["Monitoramento contínuo"]
    H -- nova degradação --> A
    F -- não superou o atual --> D
```

1. **Fallback:** protege o cliente na hora. A vitrine volta para os mais populares (com diversidade de categorias) ou para o modelo anterior. No assistente, respostas com score ≤ 2 são regeneradas com o prompt aprimorado.
2. **Coleta de dados novos:** reúne traces, feedback e comportamento recente para entender a causa (sazonalidade, novo público, mudança de catálogo ou de preços).
3. **Ajuste:** retreino, mudança de prompt, regras de negócio ou thresholds, documentados e versionados.
4. **Shadow mode:** o modelo ajustado roda em paralelo, sem afetar clientes.
5. **Teste A/B:** compara com o modelo atual em métricas de produto.
6. **Rollout gradual:** repete as fases da seção 1.

## 4. Conexão com a governança

O monitoramento é a forma de a governança **acompanhar na prática** o que a política promete:

| Elemento técnico | Papel na governança |
|---|---|
| **Traces do Langfuse** | **Evidência para auditoria.** Cada interação fica registrada com entrada, prompt usado (versão), saída, modelo, custo e latência. Isso permite responder a uma reclamação ("o que o assistente disse a esta cliente e por quê?"), investigar incidentes e demonstrar conformidade à diretoria, ao DPO ou a um regulador. Os dados de saúde são mascarados e a retenção é limitada (política, princípio de privacidade). |
| **Scores (LLM-as-Judge, intenção, simple_score, feedback)** | **Indicadores de conformidade.** Transformam princípios em números: o "tom acolhedor" e a "aderência ao contexto" viram score de 1 a 5, e a acurácia de intenção mostra se o fluxo certo é acionado. As metas (ex.: média ≥ 4, críticos ≤ 10%) entram no relatório mensal ao Comitê de IA. |
| **Threshold de fallback (score ≤ 2) e de revisão (score ≤ 3)** | **Controle de risco automático.** Respostas abaixo do limite não chegam ao cliente sem correção, e casos de revisão vão para uma pessoa, cumprindo a regra de supervisão humana em temas sensíveis. O threshold é o "apetite de risco" da política em forma de código, e mudá-lo exige aprovação do Comitê. |
| **Alertas e cadência** | **Gatilho do processo de aprovação.** Degradação ou incidente devolve a solução à etapa de avaliação do fluxo de aprovação (laço de monitoramento contínuo). |
| **Rollout por fases** | **Aprovação com condições.** Soluções de risco alto só avançam com critérios cumpridos, como exige a política. |
