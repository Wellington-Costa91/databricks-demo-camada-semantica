# Databricks notebook source
# MAGIC %md
# MAGIC # Demo · Camada semântica e Unity Ontology no Genie One (Contabilidade)
# MAGIC
# MAGIC Genial Investimentos · sessão Ontology e Camada Semântica, 2026-12-17 · roteiro da demo, ~25 min · dados fictícios
# MAGIC
# MAGIC > ▶️ **Como usar:** rode a primeira célula de código (qualquer compute). Cada caixa cinza imprime embaixo o texto para colar na UI. Cada etapa começa com 🎯 **Objetivo** e ✅ **Pronto quando**.
# MAGIC
# MAGIC **Sumário**
# MAGIC
# MAGIC 1. [Visão geral](#visao)
# MAGIC 2. [Etapa 0 · O teste do antes (Genie One)](#e0)
# MAGIC 3. [Etapa 1 · Domínio: a área de negócio e quem cuida dela](#e1)
# MAGIC 4. [Etapa 2 · Metric view: o resultado com fórmula única](#e2)
# MAGIC 5. [Etapa 3 · Certificar a fonte oficial](#e3)
# MAGIC 6. [Etapa 4 · Pages: os termos do negócio](#e5)
# MAGIC 7. [Etapa 5 · Ativos no domínio](#e6)
# MAGIC 8. [Etapa 6 · O teste do depois (Genie One)](#e7)
# MAGIC 9. [O que levar desta demo](#fim)

# COMMAND ----------

# MAGIC %md
# MAGIC <a id="visao"></a>
# MAGIC ## Visão geral
# MAGIC
# MAGIC Em uma frase: a mesma pergunta, feita no Genie One antes e depois, mostra que o conhecimento modelado no Unity Catalog (domínio, metric view, certificação e Pages) muda a resposta, e que a resposta passa a **citar a fonte**.
# MAGIC
# MAGIC Pergunta da demo: **“Qual foi o resultado líquido do Núcleo no último fechamento?”**. Ela usa o caso de fechamento contábil do mês, com um jargão interno que nenhum dado explica.
# MAGIC
# MAGIC | O que o Genie One não sabe | Onde se ensina | Componente |
# MAGIC |---|---|---|
# MAGIC | “Núcleo” = Genial Corretora + Genial Banco (jargão interno) | Conceito governado do domínio | **Page** Núcleo |
# MAGIC | “Último fechamento” = último mês FECHADO; o mês corrente é parcial | Regra de negócio governada | **Page** Último fechamento contábil |
# MAGIC | Resultado = movimento do mês (crédito − débito, grupos 7 e 8), sem contas de compensação; margem = razão das somas | Fórmula única | **Metric view** |
# MAGIC | Qual é a fonte oficial do número | Selo de endosso | **Certificação** |
# MAGIC | Onde tudo isso vive e quem cuida | Área de negócio com curador | **Domínio** Operações Financeiras |
# MAGIC
# MAGIC Resposta esperada (dados fictícios): novembro/2026, **R$ 53,5 milhões** (Corretora R$ 29,1 mi + Banco R$ 24,4 mi), margem de 21,0%. As armadilhas: R$ 56,1 mi (grupo todo), R$ 12,9 mi (dezembro, ainda aberto) e R$ 383,7 mi (saldo acumulado no ano).
# MAGIC
# MAGIC > **Nomes novos (anúncio de 2026-12-16):** a antiga Genie Ontology agora é **Unity Ontology**, e o **Ontology Manager** (GA) fica em *Discover › Ontology*. No Genie One, a citação aparece como **Unity Ontology (n)**. Genie Search virou **Unity Search**.
# MAGIC
# MAGIC | Etapa | O que fazer | Resultado esperado |
# MAGIC |---|---|---|
# MAGIC | 0 | Perguntar no Genie One (antes) | Não sabe o que é o Núcleo; o cálculo “é dele” |
# MAGIC | 1 | Domínio Operações Financeiras | Domínio publicado, com curador |
# MAGIC | 2 | Metric view `mv_fechamento_contabil` | 4 medidas, 5 campos, 3 joins |
# MAGIC | 3 | Certificar a metric view | Selo azul |
# MAGIC | 4 | 2 Pages (Núcleo, Último fechamento) | Publicadas no domínio |
# MAGIC | 5 | Ativos no domínio | Metric view, tabelas e agente no domínio |
# MAGIC | 6 | Perguntar no Genie One (depois) | R$ 53,5 mi, citando as 2 Pages |
# MAGIC

# COMMAND ----------

# MAGIC %md
# MAGIC <a id="config"></a>
# MAGIC ## Configuração
# MAGIC Rode a célula abaixo (qualquer compute; serverless serve). Se usou outro catálogo ou schema no setup, ajuste os campos no topo do notebook. Depois, rode cada célula de trecho (ou *Run all*): o texto sai pronto para copiar.

# COMMAND ----------

# Rode esta célula: as caixas abaixo imprimem o texto pronto para copiar.
# Se o setup usou outro catálogo ou schema, ajuste os campos no topo do notebook.
dbutils.widgets.text("catalogo", "main", "1. Catálogo")
dbutils.widgets.text("schema", "genial_contabilidade_demo", "2. Schema")
DESTINO = f'{dbutils.widgets.get("catalogo").strip()}.{dbutils.widgets.get("schema").strip()}'
def trecho(texto):
    print(texto.strip('\n').replace("main.genial_contabilidade_demo", DESTINO))
print('ok ·', DESTINO)


# COMMAND ----------

# MAGIC %md
# MAGIC <a id="e0"></a>
# MAGIC ## Etapa 0 · O teste do antes (Genie One)
# MAGIC
# MAGIC > 🎯 **Objetivo:** mostrar como o Genie One responde sem o conhecimento modelado.
# MAGIC >
# MAGIC > ✅ **Pronto quando:** o Genie One diz que **não achou o Núcleo**, chuta quais empresas são e avisa que **não achou regra oficial**.
# MAGIC
# MAGIC ### Passo 1 · Perguntar
# MAGIC
# MAGIC Abra o **Genie One** (seletor de apps, canto superior direito), clique em **New chat** e pergunte:
# MAGIC
# MAGIC #### Pergunta (cole no chat)
# MAGIC

# COMMAND ----------

# Pergunta (cole no chat) · copie o texto que aparece embaixo desta caixa
trecho("""Qual foi o resultado líquido do Núcleo no último fechamento?""")

# COMMAND ----------

# MAGIC %md
# MAGIC ### Passo 2 · Comentar o que ele fez
# MAGIC
# MAGIC O Genie One achou as tabelas da contabilidade e até o último mês fechado (o calendário de fechamento ajuda), mas: (1) **não sabe o que é o Núcleo** e sugere “Corretora, Banco e Gestora” (errado); (2) diz que o cálculo é dele, **sem regra oficial**. É um cenário comum nas empresas hoje: tabelas sem contexto e regras de negócio que ficam com as pessoas ou dentro de um agente específico.
# MAGIC
# MAGIC ![Antes: “Não achei nenhuma entidade chamada Núcleo… Esse cálculo é meu… Não achei nenhuma regra oficial”.](./images/00.jpg)
# MAGIC
# MAGIC *Antes: “Não achei nenhuma entidade chamada Núcleo… Esse cálculo é meu… Não achei nenhuma regra oficial”.*
# MAGIC

# COMMAND ----------

# MAGIC %md
# MAGIC <a id="e1"></a>
# MAGIC ## Etapa 1 · Domínio: a área de negócio e quem cuida dela
# MAGIC
# MAGIC > 🎯 **Objetivo:** deixar o domínio Operações Financeiras publicado, com descrição e responsáveis.
# MAGIC >
# MAGIC > ✅ **Pronto quando:** o domínio aparece publicado em *Discover › Ontology*.
# MAGIC
# MAGIC Um **domínio** agrupa ativos e conhecimento de uma área de negócio. É ligado a uma **governed tag** e tem curadores: `MANAGE DISCOVER` (conta) ou `MANAGE DOMAIN` (só aquele domínio). O botão **Create** só aparece para quem tem essas permissões ([documentação](https://docs.databricks.com/aws/en/uc-semantics/domains)).
# MAGIC
# MAGIC ### Passo 1 · Criar
# MAGIC
# MAGIC Em **Discover › Ontology**, clique em **Add**. As opções são **Domain**, **Domain with Genie** (o Genie Code propõe a estrutura de domínios) e **Page**:
# MAGIC
# MAGIC ![Discover › Ontology › Add: Domain, Domain with Genie e Page; ao lado, a cobertura da ontologia.](./images/01.jpg)
# MAGIC
# MAGIC *Discover › Ontology › Add: Domain, Domain with Genie e Page; ao lado, a cobertura da ontologia.*
# MAGIC
# MAGIC ### Passo 2 · O formulário
# MAGIC
# MAGIC *Source* é a governed tag (nova ou existente); depois *Display name*, *Subtitle*, *Description* e os contatos técnico e de negócio. O domínio nasce como rascunho, visível só para curadores. Em *Source*, crie a governed tag `operacoes-financeiras` (é a tag usada na Etapa 5) e clique em **Create**.
# MAGIC
# MAGIC ![Create domain: tag, nome de exibição, subtítulo, descrição e contatos.](./images/02.jpg)
# MAGIC
# MAGIC *Create domain: tag, nome de exibição, subtítulo, descrição e contatos.*
# MAGIC
# MAGIC ### Passo 3 · Preencher o domínio
# MAGIC
# MAGIC No formulário (ou depois, em **Operações Financeiras** › **Edit › Edit domain**), cole:
# MAGIC
# MAGIC #### Display name
# MAGIC

# COMMAND ----------

# Display name · copie o texto que aparece embaixo desta caixa
trecho("""Operações Financeiras""")

# COMMAND ----------

# MAGIC %md
# MAGIC #### Subtitle
# MAGIC

# COMMAND ----------

# Subtitle · copie o texto que aparece embaixo desta caixa
trecho("""Operações financeiras da Genial. Piloto: Contabilidade (fechamento mensal, dados fictícios da demo).""")

# COMMAND ----------

# MAGIC %md
# MAGIC #### Campo: Description
# MAGIC

# COMMAND ----------

# Campo: Description · copie o texto que aparece embaixo desta caixa
trecho("""Domínio das operações financeiras da Genial. Começa pela Contabilidade: os ativos oficiais do fechamento mensal (metric view certificada, tabelas do balancete e o agente da área) e as Pages com os termos internos da equipe, como Núcleo e último fechamento. Dados fictícios da demo.""")

# COMMAND ----------

# MAGIC %md
# MAGIC ![Edit domain com os textos colados.](./images/03.jpg)
# MAGIC
# MAGIC *Edit domain com os textos colados.*
# MAGIC
# MAGIC ### Passo 4 · Publicar
# MAGIC
# MAGIC Clique em **Save and publish**.
# MAGIC
# MAGIC ![Domínio publicado; o painel convida a adicionar ativos (Etapa 5).](./images/04.jpg)
# MAGIC
# MAGIC *Domínio publicado; o painel convida a adicionar ativos (Etapa 5).*
# MAGIC

# COMMAND ----------

# MAGIC %md
# MAGIC <a id="e2"></a>
# MAGIC ## Etapa 2 · Metric view: o resultado com fórmula única
# MAGIC
# MAGIC > 🎯 **Objetivo:** criar `mv_fechamento_contabil` com as medidas oficiais do fechamento.
# MAGIC >
# MAGIC > ✅ **Pronto quando:** o modo **UI** mostra **4 medidas**, **5 campos** e **3 joins**, e a metric view está salva.
# MAGIC
# MAGIC ### Por que
# MAGIC
# MAGIC O balancete tem três armadilhas que qualquer pessoa (ou agente) pode cair ao calcular o resultado: usar `vl_saldo_atual`, que nas contas de resultado é **acumulado no ano**; somar **contas de compensação** (custódia de clientes, valores enormes); e calcular margem como **média de margens** em vez de razão das somas. A metric view define cada medida **uma vez**, e o SQL editor, dashboards, Genie Agents e ferramentas de BI passam a usar a mesma conta ([documentação](https://docs.databricks.com/aws/en/uc-semantics/metric-views/)). Funciona como as medidas de um modelo semântico de BI, só que dentro do Unity Catalog.
# MAGIC
# MAGIC ### Passo 1 · Criar
# MAGIC
# MAGIC Em **Catalog**, abra o schema e clique em **Create › Metric view**:
# MAGIC
# MAGIC #### Schema
# MAGIC

# COMMAND ----------

# Schema · copie o texto que aparece embaixo desta caixa
trecho("""main.genial_contabilidade_demo""")

# COMMAND ----------

# MAGIC %md
# MAGIC ![Create › Metric view no schema da demo.](./images/05.jpg)
# MAGIC
# MAGIC *Create › Metric view no schema da demo.*
# MAGIC
# MAGIC ### Passo 2 · Nome
# MAGIC
# MAGIC Em **Name**, cole e clique em **Create**:
# MAGIC
# MAGIC #### Campo: Name
# MAGIC

# COMMAND ----------

# Campo: Name · copie o texto que aparece embaixo desta caixa
trecho("""mv_fechamento_contabil""")

# COMMAND ----------

# MAGIC %md
# MAGIC ![Nome e local da metric view.](./images/06.jpg)
# MAGIC
# MAGIC *Nome e local da metric view.*
# MAGIC
# MAGIC ### Passo 3 · Fonte
# MAGIC
# MAGIC Clique em **Select source**, busque a tabela de saldos (a tabela fato) e clique em **Add**:
# MAGIC
# MAGIC #### Source
# MAGIC

# COMMAND ----------

# Source · copie o texto que aparece embaixo desta caixa
trecho("""saldos_contabeis_mensais""")

# COMMAND ----------

# MAGIC %md
# MAGIC ![A tabela de saldos como fonte.](./images/07.jpg)
# MAGIC
# MAGIC *A tabela de saldos como fonte.*
# MAGIC
# MAGIC ### Passo 4 · Modo YAML
# MAGIC
# MAGIC O editor abre no modo UI com uma medida `Count`. Clique em `< >` para ir ao YAML:
# MAGIC
# MAGIC ![YAML inicial gerado pela UI.](./images/08.jpg)
# MAGIC
# MAGIC *YAML inicial gerado pela UI.*
# MAGIC
# MAGIC ### Passo 5 · Colar a definição
# MAGIC
# MAGIC Clique no editor, **Cmd/Ctrl + A** (substitui o YAML inicial) e cole. Vale comentar ao vivo: `filter` tira as contas de compensação; as medidas usam o **movimento** do mês; `synonyms` e `display_name` ensinam o vocabulário; o comentário da dimensão Empresa já diz o que é o Núcleo.
# MAGIC
# MAGIC #### YAML
# MAGIC

# COMMAND ----------

# YAML · copie o texto que aparece embaixo desta caixa
trecho("""
version: 1.1
comment: "Indicadores oficiais do fechamento contábil mensal: receitas, despesas, resultado líquido e margem. Exclui contas de compensação. Dados fictícios."
source: main.genial_contabilidade_demo.saldos_contabeis_mensais
filter: conta.cd_grupo NOT IN (3, 9)
joins:
  - name: conta
    source: main.genial_contabilidade_demo.plano_contas
    "on": source.cd_conta = conta.cd_conta
  - name: empresa
    source: main.genial_contabilidade_demo.empresas
    "on": source.cd_empresa = empresa.cd_empresa
  - name: fechamento
    source: main.genial_contabilidade_demo.calendario_fechamento
    "on": source.dt_competencia = fechamento.dt_competencia
dimensions:
  - name: competencia
    expr: source.dt_competencia
    display_name: Competência
    synonyms: [mês contábil, mês de referência, mês]
  - name: status_fechamento
    expr: fechamento.ds_status_fechamento
    display_name: Status do fechamento
    comment: "FECHADO = mês contábil encerrado. ABERTO = mês corrente, com números parciais."
  - name: empresa
    expr: empresa.nm_empresa
    display_name: Empresa
    comment: "Empresa do grupo. O Núcleo = Genial Corretora + Genial Banco."
    synonyms: [entidade, companhia]
  - name: grupo_contabil
    expr: conta.nm_grupo
    display_name: Grupo contábil
  - name: conta_contabil
    expr: conta.ds_conta
    display_name: Conta contábil
    synonyms: [conta, rubrica]
measures:
  - name: receitas
    expr: SUM(CASE WHEN conta.cd_grupo = 7 THEN source.vl_credito - source.vl_debito END)
    display_name: Receitas do mês
    comment: "Movimento do mês (crédito − débito) das contas de receita. Não usar vl_saldo_atual, que é acumulado no ano."
    synonyms: [receita, receita líquida, faturamento]
    format: {type: currency, currency_code: BRL, decimal_places: {type: exact, places: 0}}
  - name: despesas
    expr: SUM(CASE WHEN conta.cd_grupo = 8 THEN source.vl_debito - source.vl_credito END)
    display_name: Despesas do mês
    comment: "Movimento do mês (débito − crédito) das contas de despesa."
    synonyms: [despesa, custos]
    format: {type: currency, currency_code: BRL, decimal_places: {type: exact, places: 0}}
  - name: resultado_liquido
    expr: SUM(CASE WHEN conta.cd_grupo IN (7, 8) THEN source.vl_credito - source.vl_debito END)
    display_name: Resultado líquido do mês
    comment: "Receitas − despesas do mês (inclui IR/CSLL). É o resultado do fechamento."
    synonyms: [resultado, lucro líquido, lucro, resultado do fechamento]
    format: {type: currency, currency_code: BRL, decimal_places: {type: exact, places: 0}}
  - name: margem_liquida
    expr: SUM(CASE WHEN conta.cd_grupo IN (7, 8) THEN source.vl_credito - source.vl_debito END) / SUM(CASE WHEN conta.cd_grupo = 7 THEN source.vl_credito - source.vl_debito END)
    display_name: Margem líquida
    comment: "Resultado líquido ÷ receitas (razão das somas, nunca média de margens)."
    synonyms: [margem]
    format: {type: percentage, decimal_places: {type: exact, places: 1}}
""")

# COMMAND ----------

# MAGIC %md
# MAGIC ![A definição colada (sem sublinhados vermelhos: se aparecer “Map keys must be unique”, sobrou o YAML inicial).](./images/09.jpg)
# MAGIC
# MAGIC *A definição colada (sem sublinhados vermelhos: se aparecer “Map keys must be unique”, sobrou o YAML inicial).*
# MAGIC
# MAGIC ### Passo 6 · Conferir e salvar
# MAGIC
# MAGIC Volte ao modo **UI**: 4 medidas, 5 campos e 3 joins, com os nomes de negócio. Clique em **Save**.
# MAGIC
# MAGIC ![Measures (4), Fields (5), 3 joins e a prévia.](./images/10.jpg)
# MAGIC
# MAGIC *Measures (4), Fields (5), 3 joins e a prévia.*
# MAGIC
# MAGIC ### Opcional · Conferir no SQL editor
# MAGIC
# MAGIC (novembro deve dar R$ 53.535.786 e 21,0%):
# MAGIC
# MAGIC #### SQL (opcional)
# MAGIC

# COMMAND ----------

# SQL (opcional) · copie o texto que aparece embaixo desta caixa
trecho("""
SELECT competencia, status_fechamento,
       MEASURE(resultado_liquido) AS resultado,
       MEASURE(margem_liquida)    AS margem
FROM main.genial_contabilidade_demo.mv_fechamento_contabil
WHERE empresa IN ('Genial Corretora (fictícia)', 'Genial Banco (fictício)')
  AND competencia >= '2026-09-01'
GROUP BY ALL ORDER BY 1
""")

# COMMAND ----------

# MAGIC %md
# MAGIC <a id="e3"></a>
# MAGIC ## Etapa 3 · Certificar a fonte oficial
# MAGIC
# MAGIC > 🎯 **Objetivo:** marcar a metric view como fonte oficial.
# MAGIC >
# MAGIC > ✅ **Pronto quando:** aparece o **selo azul** ao lado do nome.
# MAGIC
# MAGIC A certificação diz às pessoas e aos agentes qual ativo a empresa endossa; o oposto é **Deprecated** ([documentação](https://docs.databricks.com/aws/en/data-governance/unity-catalog/certify-deprecate-data)).
# MAGIC
# MAGIC ### Passo 1 · Abrir o menu
# MAGIC
# MAGIC Na página da metric view, clique em **⋮** (ao lado do nome) › **Assign certification**:
# MAGIC
# MAGIC ![Menu ⋮ › Assign certification.](./images/11.jpg)
# MAGIC
# MAGIC *Menu ⋮ › Assign certification.*
# MAGIC
# MAGIC ### Passo 2 · Certificar
# MAGIC
# MAGIC Marque **Certified** e clique em **Save**.
# MAGIC
# MAGIC ![Certified, Deprecated ou None.](./images/12.jpg)
# MAGIC
# MAGIC *Certified, Deprecated ou None.*
# MAGIC
# MAGIC ![Selo azul ao lado do nome; medidas e campos com os comentários do YAML.](./images/13.jpg)
# MAGIC
# MAGIC *Selo azul ao lado do nome; medidas e campos com os comentários do YAML.*
# MAGIC

# COMMAND ----------

# MAGIC %md
# MAGIC <a id="e5"></a>
# MAGIC ## Etapa 4 · Pages: os termos do negócio
# MAGIC
# MAGIC > 🎯 **Objetivo:** criar e publicar as Pages **Núcleo** e **Último fechamento contábil** no domínio.
# MAGIC >
# MAGIC > ✅ **Pronto quando:** as 2 Pages aparecem publicadas.
# MAGIC
# MAGIC Uma **Page** define um conceito de negócio em texto governado, dentro de um domínio. Quando a pergunta envolve o conceito, o Genie One consulta a Unity Ontology, **prioriza a Page** sobre o conhecimento aprendido e a cita na resposta. Publicada vale para todos; rascunho, só para o dono ([documentação](https://docs.databricks.com/aws/en/uc-semantics/pages)). Comentar: o jargão vira Page, não comentário de coluna; uma instrução dentro de um agente vale só para aquele agente.
# MAGIC
# MAGIC ### Page 1 de 2 · Núcleo
# MAGIC
# MAGIC ### Passo 1 · Criar
# MAGIC
# MAGIC Em *Discover › Ontology*, **Add › Page**. Clique em *Click to set page name* e cole:
# MAGIC
# MAGIC #### Campo: Nome
# MAGIC

# COMMAND ----------

# Campo: Nome · copie o texto que aparece embaixo desta caixa
trecho("""Núcleo""")

# COMMAND ----------

# MAGIC %md
# MAGIC ### Passo 2 · Domain
# MAGIC
# MAGIC Em *Select a domain*, busque e escolha **Operações Financeiras**.
# MAGIC
# MAGIC ### Passo 3 · Synonyms
# MAGIC
# MAGIC Clique no **+** e adicione um por vez (3), confirmando com **Enter**:
# MAGIC
# MAGIC #### Synonyms (um por linha)
# MAGIC

# COMMAND ----------

# Synonyms (um por linha) · copie o texto que aparece embaixo desta caixa
trecho("""
visão Núcleo
Núcleo financeiro
Corretora + Banco
""")

# COMMAND ----------

# MAGIC %md
# MAGIC ### Passo 4 · Description
# MAGIC
# MAGIC #### Campo: Description
# MAGIC

# COMMAND ----------

# Campo: Description · copie o texto que aparece embaixo desta caixa
trecho("""Nome interno da visão consolidada da Genial Corretora com o Genial Banco, usado pela Contabilidade (dados fictícios).""")

# COMMAND ----------

# MAGIC %md
# MAGIC ### Passo 5 · Definition
# MAGIC
# MAGIC Clique na linha abaixo do título *Definition* e cole:
# MAGIC
# MAGIC #### Campo: Definition
# MAGIC

# COMMAND ----------

# Campo: Definition · copie o texto que aparece embaixo desta caixa
trecho("""O Núcleo é a visão consolidada das duas empresas reguladas do grupo: Genial Corretora (cd_empresa = 1) e Genial Banco (cd_empresa = 2). Não inclui a Genial Gestora nem a Comercializadora de Energia. Para qualquer indicador do Núcleo, somar as duas empresas; na metric view certificada mv_fechamento_contabil, filtrar a dimensão Empresa por essas duas.""")

# COMMAND ----------

# MAGIC %md
# MAGIC ### Passo 6 · Business use
# MAGIC
# MAGIC Clique na linha abaixo do título *Business use* e cole:
# MAGIC
# MAGIC #### Campo: Business use
# MAGIC

# COMMAND ----------

# Campo: Business use · copie o texto que aparece embaixo desta caixa
trecho("""Usado pela Contabilidade e pela diretoria nas reuniões de fechamento mensal, por exemplo: “resultado do Núcleo no último fechamento”.""")

# COMMAND ----------

# MAGIC %md
# MAGIC ### Passo 7 · Related Assets
# MAGIC
# MAGIC **Add related asset**, um de cada vez:
# MAGIC
# MAGIC #### Related Assets
# MAGIC

# COMMAND ----------

# Related Assets · copie o texto que aparece embaixo desta caixa
trecho("""
mv_fechamento_contabil
empresas
""")

# COMMAND ----------

# MAGIC %md
# MAGIC ![Page Núcleo preenchida: domínio, sinônimos, descrição, Definition, Business use e Related Assets.](./images/14.jpg)
# MAGIC
# MAGIC *Page Núcleo preenchida: domínio, sinônimos, descrição, Definition, Business use e Related Assets.*
# MAGIC
# MAGIC ### Passo 8 · Publicar
# MAGIC
# MAGIC Clique em **Publish**.
# MAGIC
# MAGIC ![Page Núcleo publicada no domínio Operações Financeiras.](./images/15.jpg)
# MAGIC
# MAGIC *Page Núcleo publicada no domínio Operações Financeiras.*
# MAGIC
# MAGIC ### Page 2 de 2 · Último fechamento contábil
# MAGIC
# MAGIC ### Passo 1 · Criar
# MAGIC
# MAGIC Em *Discover › Ontology*, **Add › Page**. Clique em *Click to set page name* e cole:
# MAGIC
# MAGIC #### Campo: Nome
# MAGIC

# COMMAND ----------

# Campo: Nome · copie o texto que aparece embaixo desta caixa
trecho("""Último fechamento contábil""")

# COMMAND ----------

# MAGIC %md
# MAGIC ### Passo 2 · Domain
# MAGIC
# MAGIC Em *Select a domain*, busque e escolha **Operações Financeiras**.
# MAGIC
# MAGIC ### Passo 3 · Synonyms
# MAGIC
# MAGIC Clique no **+** e adicione um por vez (4), confirmando com **Enter**:
# MAGIC
# MAGIC #### Synonyms (um por linha)
# MAGIC

# COMMAND ----------

# Synonyms (um por linha) · copie o texto que aparece embaixo desta caixa
trecho("""
último fechamento
fechamento do mês
mês fechado
balanço do mês
""")

# COMMAND ----------

# MAGIC %md
# MAGIC ### Passo 4 · Description
# MAGIC
# MAGIC #### Campo: Description
# MAGIC

# COMMAND ----------

# Campo: Description · copie o texto que aparece embaixo desta caixa
trecho("""A competência mais recente com o fechamento contábil concluído (status FECHADO). O mês corrente fica em aberto até o fechamento (dados fictícios).""")

# COMMAND ----------

# MAGIC %md
# MAGIC ### Passo 5 · Definition
# MAGIC
# MAGIC Clique na linha abaixo do título *Definition* e cole:
# MAGIC
# MAGIC #### Campo: Definition
# MAGIC

# COMMAND ----------

# Campo: Definition · copie o texto que aparece embaixo desta caixa
trecho("""Fechamento contábil é a competência (mês) com ds_status_fechamento = FECHADO na tabela calendario_fechamento. O último fechamento é a competência FECHADO mais recente, não o mês corrente: o mês corrente fica ABERTO, com números parciais, até o fechamento (cerca de 5 dias úteis após o fim do mês). O resultado de um fechamento é a medida Resultado líquido do mês da metric view certificada mv_fechamento_contabil (movimento do mês, não o saldo acumulado no ano).""")

# COMMAND ----------

# MAGIC %md
# MAGIC ### Passo 6 · Business use
# MAGIC
# MAGIC Clique na linha abaixo do título *Business use* e cole:
# MAGIC
# MAGIC #### Campo: Business use
# MAGIC

# COMMAND ----------

# Campo: Business use · copie o texto que aparece embaixo desta caixa
trecho("""Perguntas como “qual foi o balanço deste mês?” ou “resultado no último fechamento” referem-se ao último mês FECHADO. Números do mês em aberto só com o aviso de que são parciais.""")

# COMMAND ----------

# MAGIC %md
# MAGIC ### Passo 7 · Related Assets
# MAGIC
# MAGIC **Add related asset**, um de cada vez:
# MAGIC
# MAGIC #### Related Assets
# MAGIC

# COMMAND ----------

# Related Assets · copie o texto que aparece embaixo desta caixa
trecho("""
mv_fechamento_contabil
calendario_fechamento
""")

# COMMAND ----------

# MAGIC %md
# MAGIC ![Page Último fechamento contábil, com a metric view e o calendário como Related Assets.](./images/16.jpg)
# MAGIC
# MAGIC *Page Último fechamento contábil, com a metric view e o calendário como Related Assets.*
# MAGIC
# MAGIC ### Passo 8 · Publicar
# MAGIC
# MAGIC Clique em **Publish**.
# MAGIC

# COMMAND ----------

# MAGIC %md
# MAGIC <a id="e6"></a>
# MAGIC ## Etapa 5 · Ativos no domínio
# MAGIC
# MAGIC > 🎯 **Objetivo:** associar a metric view, as tabelas e o agente ao domínio.
# MAGIC >
# MAGIC > ✅ **Pronto quando:** a página do domínio lista o agente e a metric view certificada.
# MAGIC
# MAGIC Associar ativos ao domínio diz aos agentes **em quais fontes confiar** para aquela área. Pela UI é um ativo por vez; aplicar a governed tag do domínio (num schema, por exemplo) tem o mesmo efeito e passa para as tabelas. Exige permissão de aplicar a tag.
# MAGIC
# MAGIC ### Passo 1 · Metric view
# MAGIC
# MAGIC No domínio, **Add assets** › aba **Catalog**, busque `mv_fechamento_contabil`, selecione e **Add to domain**:
# MAGIC
# MAGIC ![Add asset › Catalog › a metric view.](./images/17.jpg)
# MAGIC
# MAGIC *Add asset › Catalog › a metric view.*
# MAGIC
# MAGIC ### Passo 2 · Agente
# MAGIC
# MAGIC **Add assets** › aba **Workspace**, busque o agente e **Add to domain** (se já estiver no domínio, só mostre):
# MAGIC
# MAGIC #### Agente
# MAGIC

# COMMAND ----------

# Agente · copie o texto que aparece embaixo desta caixa
trecho("""Contabilidade · Fechamento mensal (demo)""")

# COMMAND ----------

# MAGIC %md
# MAGIC ![Add asset › Workspace › o Genie Agent da contabilidade.](./images/18.jpg)
# MAGIC
# MAGIC *Add asset › Workspace › o Genie Agent da contabilidade.*
# MAGIC
# MAGIC ### Passo 3 · Tabelas
# MAGIC
# MAGIC Repita o Passo 1 para cada tabela: **Add assets** › aba **Catalog**, busque o nome, selecione e **Add to domain** (um ativo por vez, são 4):
# MAGIC
# MAGIC #### Tabelas (uma por vez)
# MAGIC

# COMMAND ----------

# Tabelas (uma por vez) · copie o texto que aparece embaixo desta caixa
trecho("""
saldos_contabeis_mensais
plano_contas
empresas
calendario_fechamento
""")

# COMMAND ----------

# MAGIC %md
# MAGIC ### Passo 4 · Ver o domínio
# MAGIC
# MAGIC Em *Discover › Browse* filtrado pelo domínio aparecem o agente e a metric view com o selo:
# MAGIC
# MAGIC ![Domínio Operações Financeiras com o agente e a metric view certificada.](./images/19.jpg)
# MAGIC
# MAGIC *Domínio Operações Financeiras com o agente e a metric view certificada.*
# MAGIC

# COMMAND ----------

# MAGIC %md
# MAGIC <a id="e7"></a>
# MAGIC ## Etapa 6 · O teste do depois (Genie One)
# MAGIC
# MAGIC > 🎯 **Objetivo:** refazer a pergunta numa conversa nova.
# MAGIC >
# MAGIC > ✅ **Pronto quando:** a resposta traz **R$ 53,5 milhões** (novembro/2026) e cita **Unity Ontology (2)**.
# MAGIC
# MAGIC ### Passo 1 · Perguntar de novo
# MAGIC
# MAGIC Genie One › **New chat** › a mesma pergunta:
# MAGIC
# MAGIC #### Pergunta (cole no chat)
# MAGIC

# COMMAND ----------

# Pergunta (cole no chat) · copie o texto que aparece embaixo desta caixa
trecho("""Qual foi o resultado líquido do Núcleo no último fechamento?""")

# COMMAND ----------

# MAGIC %md
# MAGIC ![Depois: R$ 53,54 milhões em novembro/2026, com receitas, despesas, margem e a composição Corretora + Banco.](./images/20.jpg)
# MAGIC
# MAGIC *Depois: R$ 53,54 milhões em novembro/2026, com receitas, despesas, margem e a composição Corretora + Banco.*
# MAGIC
# MAGIC ### Passo 2 · Mostrar o raciocínio
# MAGIC
# MAGIC Abra **Thought process**: o Genie One leu as duas Pages e a metric view antes de rodar o SQL.
# MAGIC
# MAGIC ![Read page: Núcleo · Read page: Último fechamento contábil · Read info for: mv_fechamento_contabil.](./images/21.jpg)
# MAGIC
# MAGIC *Read page: Núcleo · Read page: Último fechamento contábil · Read info for: mv_fechamento_contabil.*
# MAGIC
# MAGIC ### Passo 3 · Ver a fonte
# MAGIC
# MAGIC Clique em **Unity Ontology (2)**: as Pages citadas, com o domínio na frente do nome.
# MAGIC
# MAGIC ![Citações: operacoes-financeiras.Núcleo e operacoes-financeiras.Último fechamento contábil.](./images/22.jpg)
# MAGIC
# MAGIC *Citações: operacoes-financeiras.Núcleo e operacoes-financeiras.Último fechamento contábil.*
# MAGIC
# MAGIC > **Se não citar as Pages:** confira se estão **publicadas**, espere alguns minutos e use **New chat**. Depois da sessão, apague esta conversa antes de repetir a demo (o Genie One lê conversas anteriores).
# MAGIC

# COMMAND ----------

# MAGIC %md
# MAGIC <a id="fim"></a>
# MAGIC ## O que levar desta demo
# MAGIC
# MAGIC - **A sala ensina uma área; a camada semântica ensina a empresa.** O que está no Unity Catalog vale para todos os agentes, dashboards e o Genie One.
# MAGIC - **Metric view** para o número (fórmula única); **Page** para o conceito e o jargão; **certificação** para a fonte oficial; **domínio** para organizar e dar dono.
# MAGIC - **Validar é perguntar:** a mesma pergunta antes e depois, com a fonte citada.
# MAGIC - **Para começar:** definir os curadores de domínio (`MANAGE DISCOVER`/`MANAGE DOMAIN`) e escolher uma área piloto como primeiro domínio.
# MAGIC - Referência: [Unity Catalog semantics](https://docs.databricks.com/aws/en/uc-semantics/) · [Domains](https://docs.databricks.com/aws/en/uc-semantics/domains) · [Metric views](https://docs.databricks.com/aws/en/uc-semantics/metric-views/) · [Pages](https://docs.databricks.com/aws/en/uc-semantics/pages) · [Unity Ontology](https://docs.databricks.com/aws/en/unity-ontology/) · [Ontology Manager](https://docs.databricks.com/aws/en/unity-ontology/ontology-manager).
# MAGIC