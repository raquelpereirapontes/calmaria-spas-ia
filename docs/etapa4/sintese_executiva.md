# Síntese executiva: IA responsável e evolução do assistente da Calmaria Spas

**Para:** Diretoria · **De:** Equipe de Governança e Dados de IA · **Assunto:** Diagnóstico, controles implantados e proposta de evolução

> **Mensagem central:** o assistente virtual tem potencial, mas hoje opera "no escuro". Estruturamos governança, instrumentamos o assistente e passamos a avaliar a qualidade de forma automática. Com essa base, propomos lançar a recomendação personalizada de pacotes de forma gradual e mensurável. Cada etapa sustenta a próxima: **a governança define as regras, a observabilidade gera evidências, a avaliação transforma evidências em decisões, e a estratégia de produto usa essas decisões para crescer com segurança.**

## (a) Diagnóstico do assistente atual

A análise das **50 interações** de referência (`calmaria_interacoes.csv`) mostra por que as queixas de respostas genéricas e inconsistentes surgem:

- **Demanda diversa:** 6 categorias (spa day 22%, massagem 20%, corporal 16%, facial, capilar e terapias alternativas 14% cada) e 6 intenções bem distribuídas. Um prompt genérico não dá conta dessa variedade, e foi exatamente isso que o experimento *baseline x improved* evidenciou.
- **Dados de saúde em 1 de cada 5 perguntas:** 10 das 50 interações citam dor, gestação, alergia, acne, pele sensível, hematomas ou doença. Isso torna o assistente uma solução de **risco alto** pela classificação adotada (dados sensíveis, LGPD art. 11).
- **Regras que variam entre respostas:** a política de cancelamento aparece de quatro formas (taxa de 30% com menos de 24 horas, isenção com mais de 24 ou de 48 horas, isenção por motivo de saúde), e o desconto VIP é citado só em um caso. Sem uma fonte única de regras, o modelo tende a responder de forma **inconsistente**.
- **Intenções ambíguas:** "remarcar" e "trocar sessão" são rotuladas como `agendar_horario`, mas podem ser confundidas com cancelamento ou recomendação.
- **40% dos clientes são novos**, ou seja, sem histórico, o que anuncia o desafio de *cold start* para a personalização.

**Resultados da avaliação (3ª etapa)**, amostra fixa de 10 interações:

| Indicador | Resultado | Meta |
|---|---|---|
| Acurácia de intenção | `[preencher: resultados/avaliacao_resultados.md]` | ≥ 90% |
| Score médio do juiz (1 a 5) | `[preencher]` | ≥ 4,0 |
| Score médio após fallback | `[preencher]` | ≥ 4,0 |
| Casos críticos (≤ 2) / revisão (≤ 3) | `[preencher]` | ≤ 10% críticos |
| Categorias mais frequentes nos críticos | `[preencher]` | |

## (b) Estrutura de governança (1ª etapa)

- **Inventário** de 5 soluções de IA, com dono, status e risco: o assistente é de risco **alto**; recomendação, análise de sentimento e precificação dinâmica são de risco **médio**; a previsão de demanda é de risco **baixo**.
- **Política de uso responsável**, escrita para áreas não técnicas, com 4 princípios (transparência, equidade, accountability e privacidade), regras do que pode e do que não pode, e papéis definidos (Comitê de IA, Governança de IA, IA Champions, equipe de dados e DPO).
- **Matriz de riscos** do assistente, com 9 riscos operacionais, reputacionais, legais e de dados, 5 deles de nível alto (alucinação de preços e regras, orientação de saúde sem ressalva, dados de saúde nos logs, tom em reclamações e recomendações genéricas), cada um com mitigação e responsável.
- **Fluxo de aprovação** proposta → avaliação → aprovação → monitoramento, com etapa obrigatória de Segurança de dados e DPO quando há dados pessoais ou de saúde.

**Como sustenta o resto:** a matriz de riscos definiu **o que** monitorar, e a política definiu **quanto risco** é aceitável, o que se traduziu nos thresholds da avaliação.

## (c) Observabilidade implantada (2ª etapa)

O assistente passou a ser **rastreável de ponta a ponta** com o Langfuse. Cada interação gera um trace com os passos `load-dataset`, `preprocessing` e `load-prompt` e com a chamada ao modelo (tokens, custo e latência), além de sessão, usuário, tags e versão. O experimento entre duas versões de prompt (*baseline* genérico x *improved* com clareza, resposta direta, próximo passo e tom acolhedor) roda no mesmo trace, para comparação direta.

**Ganhos:** é possível explicar qualquer resposta (que prompt, que entrada), medir o custo por interação e comparar versões. Esses traces são a **evidência** que alimenta a avaliação e a auditoria.

## (d) Avaliação automatizada e casos críticos (3ª etapa)

Sobre os traces, montamos três camadas de avaliação:
1. **Objetiva:** a intenção prevista comparada com o gabarito (score 0 ou 1).
2. **Simples:** o `simple_score` mede tamanho, respostas longas (> 200 caracteres, quando as referências têm de 72 a 156) e menção à resposta esperada. É barato, mas limitado: palavras comuns como "para" geram falsos positivos, por isso não basta sozinho.
3. **Subjetiva (LLM-as-Judge):** nota de 1 a 5 em correção, clareza, utilidade, tom acolhedor e aderência ao contexto de spa.

**Priorização automática:** score ≤ 3 vai para **revisão humana**, e score ≤ 2 é **crítico**, com **fallback** (a resposta é regenerada com o prompt aprimorado e julgada de novo) e um evento `fallback-applied` registrado para auditoria. Falhas de formato do juiz viram score 0 com nível ERROR, nunca passam despercebidas.

**Casos críticos identificados:** `[preencher com ids, categorias e motivos do juiz]`. A amostra inclui de propósito casos sensíveis (alergia, gestante, cabelo danificado, remarcação ambígua), que são onde um erro custa mais.

## (e) Proposta de evolução: recomendação personalizada de pacotes

**AI Project Canvas**, começando pelo problema e não pela tecnologia:
- **Problema:** clientes navegam sem converter e recebem sugestões genéricas. Evidências: CTR e conversão das recomendações e concentração de agendamentos em poucos tratamentos.
- **Dados:** temos histórico, avaliações, navegação e perfil. Faltam preferências e restrições declaradas e feedback das sugestões. Os riscos a controlar são o **viés de popularidade** (sempre "massagem relaxante") e o **viés de perfil** (VIPs dominam os dados).
- **IA:** recomendação **híbrida** (similaridade de perfil + comportamento individual), com custo baixo e resposta em menos de 300 ms na vitrine. O risco principal é o *cold start* dos 40% de clientes novos.
- **Experiência:** vitrine "Para você", sugestões após a busca, like/dislike, selo "Sugestão personalizada por IA" e **fallback** com os mais populares, com diversidade, quando a confiança é baixa.

**Lançamento seguro:** shadow mode de 1 a 2 semanas, depois 1% → 5% → 10% (teste A/B) → 20% → 100%, avançando só com critérios cumpridos (ex.: CTR ≥ baseline por 3 dias consecutivos) e com rollback em 15 minutos. O monitoramento é diário, semanal, mensal e trimestral, com um ciclo definido para degradação: fallback → dados novos → ajuste → shadow → A/B → rollout.

**Público-alvo de referência:** proto-persona *Marina, 35 anos, profissional de TI, busca relaxamento semanal*, que quer sugestões confiáveis sem precisar pesquisar.

## (f) North Star Metric e KPIs de negócio

**North Star Metric:** **agendamentos personalizados concluídos por cliente ativo por mês**, ou seja, agendamentos originados de uma recomendação ou do assistente.

Ela captura, ao mesmo tempo, se a IA **acertou** (o cliente aceitou), se gerou **valor** (houve agendamento) e se o cliente **voltou**.

| KPI de negócio | Como a NSM se conecta | Indicadores de apoio |
|---|---|---|
| **Receita** | Mais agendamentos e pacotes por cliente aumentam a receita por cliente | Receita incremental (com IA x controle), ticket médio, adesão a pacotes |
| **Retenção** | Recomendações relevantes aumentam a frequência de visitas | Retenção em 90 dias, intervalo entre visitas |
| **Satisfação** | Respostas corretas e acolhedoras reduzem frustração | NPS, score médio do juiz, dislike < 20%, reclamações resolvidas |

## Decisões solicitadas à diretoria

1. **Aprovar** a Política de Uso Responsável de IA e a criação do Comitê de IA.
2. **Aprovar** a correção imediata do assistente atual: adotar o prompt aprimorado e criar uma **fonte única** de preços e regras (cancelamento, descontos).
3. **Autorizar** o piloto da recomendação personalizada, em shadow mode, com meta de North Star definida no primeiro trimestre.
