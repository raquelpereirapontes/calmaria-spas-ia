# Fluxo de aprovação de novas soluções de IA da Calmaria Spas

![Fluxo de aprovação](../img/fluxo_aprovacao_ia.png)

```mermaid
flowchart TD
    A([Início: ideia de uso de IA<br/>em uma área]) --> B["1. PROPOSTA<br/>Área demandante + IA Champion<br/>preenchem o formulário"]
    B --> C{"Checklist de documentação mínima<br/>☐ Objetivo e métrica de sucesso<br/>☐ Dados: origem, tipo, dados pessoais/saúde<br/>☐ Qualidade: como testar, desempenho mínimo<br/>☐ Riscos: o quê, para quem, mitigação"}
    C -- incompleta --> B
    C -- completa --> D["2. AVALIAÇÃO<br/>Governança de IA classifica o risco<br/>(o que faz · para quem · impactos)"]
    D --> E["Avaliação técnica<br/>Equipe de dados: viabilidade,<br/>qualidade e custo"]
    D --> F{"Usa dados pessoais<br/>ou de saúde?"}
    F -- sim --> G["🔒 Segurança de dados + DPO<br/>LGPD: base legal, consentimento,<br/>minimização, retenção, mascaramento nos logs"]
    F -- não --> H["Jurídico / consumidor<br/>(quando aplicável)"]
    G --> H
    E --> I{"Nível de risco"}
    H --> I
    I -- baixo --> J["3. APROVAÇÃO<br/>Governança de IA"]
    I -- médio --> K["3. APROVAÇÃO<br/>Comitê de IA"]
    I -- alto --> L["3. APROVAÇÃO<br/>Comitê de IA + piloto controlado,<br/>rollout gradual e revisão humana obrigatória"]
    J --> M{"Decisão"}
    K --> M
    L --> M
    M -- devolvida para ajustes --> B
    M -- reprovada --> Z([Fim: arquivada com justificativa])
    M -- aprovada / aprovada com condições --> N["Registro no inventário de IA<br/>(dono, risco, status)"]
    N --> O["Lançamento gradual<br/>shadow mode → 1% → ... → 100%"]
    O --> P["4. MONITORAMENTO CONTÍNUO<br/>traces e scores no Langfuse, qualidade,<br/>custo, incidentes, satisfação"]
    P --> Q{"Indicadores dentro<br/>dos limites?"}
    Q -- sim --> R["Revisão periódica<br/>(trimestral; anual para risco baixo)"]
    R --> P
    Q -- não / incidente --> S["Fallback ou pausa da solução<br/>+ comunicação ao Comitê"]
    S --> D
```

## Legenda
- **Ovais:** início e fim · **Retângulos:** atividades · **Losangos:** decisões.
- A etapa **🔒 Segurança de dados + DPO** é obrigatória para qualquer solução com dados pessoais e, em especial, com dados de saúde, como o assistente virtual, que recebe relatos de gestação, alergia e dor.
- O laço do monitoramento devolve a solução para a avaliação quando há degradação ou incidente.
