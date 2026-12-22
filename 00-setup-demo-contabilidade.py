# Databricks notebook source
# /// script
# [tool.databricks.environment]
# environment_version = "6"
# ///
# MAGIC %md
# MAGIC # Demo camada semântica · Contabilidade (Genial) — setup
# MAGIC
# MAGIC Cria o **ponto de partida** da demo: 4 tabelas **fictícias** de fechamento contábil mensal (no formato das views de *delivery*:
# MAGIC um `SELECT *` da camada curated, com `dt_partition`) e um **Genie Agent base** com essas tabelas, **sem** contexto de negócio.
# MAGIC Toda a camada semântica (domínio, metric view, certificação, Pages e Wiki) é construída **na UI durante a demo**, seguindo o tutorial.
# MAGIC
# MAGIC | Tabela | Conteúdo |
# MAGIC |---|---|
# MAGIC | `empresas` | 4 empresas fictícias do grupo |
# MAGIC | `plano_contas` | plano de contas simplificado (inspirado no COSIF) |
# MAGIC | `saldos_contabeis_mensais` | balancete mensal por empresa e conta, jan/2025 a dez/2026 |
# MAGIC | `calendario_fechamento` | status do fechamento de cada competência (dez/2026 **aberto**) |
# MAGIC
# MAGIC **Campos:** `resetar` = `sim` apaga o que a demo cria (metric view, as 2 Pages do domínio Operações Financeiras; Wiki, tags e certificação somem com a recriação das tabelas). O domínio é mantido.
# MAGIC `gabarito` = `sim` cria a metric view já certificada (atalho para quem quiser pular essa etapa).
# MAGIC
# MAGIC > Todos os valores são **fictícios** e gerados de forma determinística; não representam números da Genial.

# COMMAND ----------

import json, random, datetime, re
from decimal import Decimal
from databricks.sdk import WorkspaceClient

dbutils.widgets.text("catalogo", "main", "1. Catálogo")
dbutils.widgets.text("schema", "genial_contabilidade_demo", "2. Schema")
dbutils.widgets.dropdown("resetar", "sim", ["sim", "nao"], "3. Apagar o que a demo cria (MV, Pages, Wiki)")
dbutils.widgets.dropdown("gabarito", "nao", ["nao", "sim"], "4. Criar a metric view certificada (atalho)")
dbutils.widgets.text("warehouse_id", "", "5. SQL warehouse do agente (vazio = automático)")

CAT = dbutils.widgets.get("catalogo").strip()
SCH = dbutils.widgets.get("schema").strip()
FQ = f"`{CAT}`.`{SCH}`"
T = lambda t: f"{CAT}.{SCH}.{t}"
RESETAR = dbutils.widgets.get("resetar") == "sim"
GABARITO = dbutils.widgets.get("gabarito") == "sim"

# Nomes usados no tutorial (o reset procura exatamente estes)
MV = "mv_fechamento_contabil"
DOMINIO = "Operações Financeiras"   # domínio criado na UI (tag operacoes-financeiras)
PAGES = ["Núcleo", "Último fechamento contábil"]
AGENTE = "Contabilidade · Fechamento mensal (demo)"

w = WorkspaceClient()
print(f"Destino: {CAT}.{SCH}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## 1. Reset (opcional): apaga o que a demo cria

# COMMAND ----------

def paginar(path, chave, **q):
    out, token = [], None
    for _ in range(100):
        r = w.api_client.do("GET", path, query={**q, **({"page_token": token} if token else {})})
        out += r.get(chave, []); token = r.get("next_page_token")
        if not token:
            break
    return out

if RESETAR:
    spark.sql(f"DROP VIEW IF EXISTS {FQ}.`{MV}`")
    # O domínio NÃO é apagado (é criado na UI e pode ser reaproveitado).
    dominios = [d["name"] for d in paginar("/api/2.0/domains", "domains", page_size=100) if d.get("display_name") == DOMINIO]
    # A API de Pages ignora o filtro de domínio: filtrar pelo campo "domain" de cada Page antes de apagar.
    for st in ("PUBLISHED", "DRAFT"):
        for p in paginar("/api/2.0/knowledge/pages", "pages", page_size=100, state=st):
            if p.get("domain") in dominios and p.get("display_name") in PAGES:
                w.api_client.do("DELETE", f"/api/2.0/knowledge/{p['name']}"); print("Page apagada:", p.get("display_name"))
    print("Reset concluído (Wiki, tags e certificação somem com a recriação das tabelas abaixo).")

# COMMAND ----------

# MAGIC %md
# MAGIC ## 2. Tabelas (recriadas a cada execução)

# COMMAND ----------

spark.sql(f"CREATE SCHEMA IF NOT EXISTS {FQ} COMMENT 'Demo camada semântica: contabilidade (dados fictícios)'")
for t in ("saldos_contabeis_mensais", "calendario_fechamento", "plano_contas", "empresas"):
    spark.sql(f"DROP TABLE IF EXISTS {FQ}.`{t}`")

EMPRESAS = [  # cd_empresa, nome, segmento
    (1, "Genial Corretora (fictícia)", "Intermediação"),
    (2, "Genial Banco (fictício)", "Bancário"),
    (3, "Genial Gestora (fictícia)", "Gestão de recursos"),
    (4, "Genial Comercializadora de Energia (fictícia)", "Energia"),
]
CONTAS = [  # cd_conta, descrição, grupo, nome do grupo, natureza
    ("1.1.1", "Disponibilidades", 1, "Ativo", "D"),
    ("1.2.1", "Aplicações interfinanceiras de liquidez", 1, "Ativo", "D"),
    ("1.3.1", "Títulos e valores mobiliários", 1, "Ativo", "D"),
    ("1.8.1", "Negociação e intermediação de valores a receber", 1, "Ativo", "D"),
    ("3.0.1", "Custódia de títulos de clientes", 3, "Compensação ativa", "D"),
    ("4.1.1", "Depósitos a prazo (CDB)", 4, "Passivo", "C"),
    ("4.9.1", "Negociação e intermediação de valores a pagar", 4, "Passivo", "C"),
    ("4.9.4", "Obrigações fiscais e previdenciárias", 4, "Passivo", "C"),
    ("6.1.1", "Capital social", 6, "Patrimônio líquido", "C"),
    ("6.1.8", "Lucros ou prejuízos acumulados", 6, "Patrimônio líquido", "C"),
    ("7.1.5", "Resultado com títulos e valores mobiliários", 7, "Receitas", "C"),
    ("7.1.7", "Rendas de corretagem e intermediação", 7, "Receitas", "C"),
    ("7.1.8", "Rendas de tarifas e taxa de administração", 7, "Receitas", "C"),
    ("7.3.1", "Receita de comercialização de energia", 7, "Receitas", "C"),
    ("8.1.1", "Despesas de captação", 8, "Despesas", "D"),
    ("8.1.7", "Despesas de pessoal", 8, "Despesas", "D"),
    ("8.1.8", "Despesas administrativas", 8, "Despesas", "D"),
    ("8.1.9", "Despesas tributárias", 8, "Despesas", "D"),
    ("8.3.1", "Custo da energia comprada", 8, "Despesas", "D"),
    ("8.9.4", "Imposto de renda e contribuição social", 8, "Despesas", "D"),
    ("9.0.1", "Responsabilidade por custódia de títulos", 9, "Compensação passiva", "C"),
]
GRUPO = {c[0]: c[2] for c in CONTAS}
NAT = {c[0]: c[4] for c in CONTAS}

# Movimento mensal base (R$) das contas de resultado, por empresa
RESULTADO = {
    1: {"7.1.7": 62e6, "7.1.5": 18e6, "7.1.8": 6e6, "8.1.7": 24e6, "8.1.8": 21e6, "8.1.9": 7e6, "8.9.4": 9e6},
    2: {"7.1.5": 95e6, "7.1.8": 4e6, "8.1.1": 71e6, "8.1.7": 9e6, "8.1.8": 8e6, "8.1.9": 3e6, "8.9.4": 3e6},
    3: {"7.1.8": 14e6, "8.1.7": 5e6, "8.1.8": 3e6, "8.1.9": 1.2e6, "8.9.4": 1.6e6},
    4: {"7.3.1": 48e6, "8.3.1": 43e6, "8.1.7": 1.5e6, "8.1.9": 1.8e6, "8.9.4": 0.5e6},
}
# Saldo inicial (jan/2025, R$) das contas patrimoniais e de compensação
PATRIMONIAL = {
    1: {"1.1.1": 120e6, "1.2.1": 850e6, "1.3.1": 1.4e9, "1.8.1": 380e6, "4.9.1": 1.1e9, "4.9.4": 60e6, "6.1.1": 900e6, "3.0.1": 38e9},
    2: {"1.1.1": 90e6, "1.2.1": 1.6e9, "1.3.1": 4.8e9, "4.1.1": 5.9e9, "4.9.4": 25e6, "6.1.1": 400e6, "3.0.1": 6e9},
    3: {"1.1.1": 30e6, "1.3.1": 85e6, "4.9.4": 8e6, "6.1.1": 60e6},
    4: {"1.1.1": 22e6, "1.8.1": 55e6, "4.9.4": 6e6, "6.1.1": 40e6},
}

rnd = random.Random(20261217)
meses = [datetime.date(2025 + (m // 12), m % 12 + 1, 1) for m in range(24)]   # jan/2025 .. dez/2026
ABERTO = meses[-1]                                                                # dez/2026: fechamento em aberto
fim_mes = lambda d: (d.replace(day=28) + datetime.timedelta(days=4)).replace(day=1) - datetime.timedelta(days=1)
dinheiro = lambda v: Decimal(str(round(v, 2)))

linhas = []
for emp, _, _ in EMPRESAS:
    saldo = dict(PATRIMONIAL[emp])
    saldo.setdefault("9.0.1", saldo.get("3.0.1", 0))
    acum = {c: 0.0 for c in RESULTADO[emp]}
    for i, mes in enumerate(meses):
        if mes.month == 1:                                    # contas de resultado zeram no início do ano
            acum = {c: 0.0 for c in acum}
        fator = (1 + 0.012 * i) * (1 + 0.06 * ((mes.month % 6) - 2.5) / 2.5) * (0.45 if mes == ABERTO else 1)
        resultado_mes = 0.0
        mov = {}
        for c, base in RESULTADO[emp].items():
            bruto = base * fator * rnd.uniform(0.9, 1.1)
            estorno = bruto * rnd.uniform(0.005, 0.03)
            if NAT[c] == "C":
                deb, cre = estorno, bruto
            else:
                deb, cre = bruto, estorno
            mov[c] = (deb, cre)
            resultado_mes += cre - deb
        # mês com evento pontual: provisão extraordinária no Banco em set/2026
        if emp == 2 and mes == datetime.date(2026, 9, 1):
            d, c_ = mov["8.1.8"]; mov["8.1.8"] = (d + 22e6, c_); resultado_mes -= 22e6
        for c, (deb, cre) in mov.items():
            ant = acum[c]
            acum[c] += (cre - deb) if NAT[c] == "C" else (deb - cre)
            linhas.append((mes, emp, c, ant, deb, cre, acum[c]))
        # contas patrimoniais: o caixa absorve o resultado; demais variam
        for c in [k for k in PATRIMONIAL[emp] if k not in ("6.1.1",)] + (["9.0.1"] if "3.0.1" in PATRIMONIAL[emp] else []):
            ant = saldo[c]
            if c in ("3.0.1", "9.0.1"):
                var = PATRIMONIAL[emp]["3.0.1"] * 0.015 * (1 if mes == ABERTO else 1) * (1 + 0.3 * ((i % 5) - 2) / 2)
            elif c == "1.1.1":
                var = resultado_mes * 0.6 + ant * rnd.uniform(-0.02, 0.02)
            else:
                var = ant * rnd.uniform(-0.03, 0.045)
            novo = max(ant + var, 0)
            entrada, saida = abs(var) * 1.8 + ant * 0.3, 0
            saida = entrada - (novo - ant)
            if NAT[c] == "D":
                deb, cre = entrada, saida
            else:
                deb, cre = saida, entrada
            saldo[c] = novo
            linhas.append((mes, emp, c, ant, deb, cre, novo))
        # capital fixo; lucros acumulados fecha o balancete: Ativo = Passivo + PL + resultado do ano
        ativo = sum(v for k, v in saldo.items() if GRUPO[k] == 1)
        passivo = sum(v for k, v in saldo.items() if GRUPO[k] == 4)
        res_ano = sum(v if NAT[k] == "C" else -v for k, v in acum.items())
        lucros_ant = saldo.get("6.1.8", ativo - passivo - saldo["6.1.1"] - res_ano)
        lucros = ativo - passivo - saldo["6.1.1"] - res_ano
        saldo["6.1.8"] = lucros
        linhas.append((mes, emp, "6.1.1", saldo["6.1.1"], 0.0, 0.0, saldo["6.1.1"]))
        dlt = lucros - lucros_ant
        linhas.append((mes, emp, "6.1.8", lucros_ant, max(-dlt, 0), max(dlt, 0), lucros))

hoje = datetime.date(2026, 12, 16)
dados = [(m, e, c, dinheiro(a), dinheiro(d), dinheiro(cr), dinheiro(s),
          hoje if m == ABERTO else fim_mes(m) + datetime.timedelta(days=7)) for m, e, c, a, d, cr, s in linhas]

spark.createDataFrame(EMPRESAS, "cd_empresa INT, nm_empresa STRING, ds_segmento STRING") \
     .write.saveAsTable(f"{CAT}.{SCH}.empresas")
spark.createDataFrame(CONTAS, "cd_conta STRING, ds_conta STRING, cd_grupo INT, nm_grupo STRING, ds_natureza STRING") \
     .write.saveAsTable(f"{CAT}.{SCH}.plano_contas")
spark.createDataFrame(dados, "dt_competencia DATE, cd_empresa INT, cd_conta STRING, vl_saldo_anterior DECIMAL(18,2), "
                             "vl_debito DECIMAL(18,2), vl_credito DECIMAL(18,2), vl_saldo_atual DECIMAL(18,2), dt_partition DATE") \
     .write.saveAsTable(f"{CAT}.{SCH}.saldos_contabeis_mensais")
cal = [(m, "ABERTO" if m == ABERTO else "FECHADO", None if m == ABERTO else fim_mes(m) + datetime.timedelta(days=7)) for m in meses]
spark.createDataFrame(cal, "dt_competencia DATE, ds_status_fechamento STRING, dt_fechamento DATE") \
     .write.saveAsTable(f"{CAT}.{SCH}.calendario_fechamento")

# Chaves (ajudam o Genie a montar os joins); sem comentários de negócio, como as views de delivery hoje
spark.sql(f"ALTER TABLE {FQ}.empresas ALTER COLUMN cd_empresa SET NOT NULL")
spark.sql(f"ALTER TABLE {FQ}.empresas ADD CONSTRAINT empresas_pk PRIMARY KEY (cd_empresa)")
spark.sql(f"ALTER TABLE {FQ}.plano_contas ALTER COLUMN cd_conta SET NOT NULL")
spark.sql(f"ALTER TABLE {FQ}.plano_contas ADD CONSTRAINT plano_contas_pk PRIMARY KEY (cd_conta)")
spark.sql(f"ALTER TABLE {FQ}.calendario_fechamento ALTER COLUMN dt_competencia SET NOT NULL")
spark.sql(f"ALTER TABLE {FQ}.calendario_fechamento ADD CONSTRAINT calendario_fechamento_pk PRIMARY KEY (dt_competencia)")
spark.sql(f"ALTER TABLE {FQ}.saldos_contabeis_mensais ADD CONSTRAINT saldos_empresa_fk FOREIGN KEY (cd_empresa) REFERENCES {FQ}.empresas (cd_empresa)")
spark.sql(f"ALTER TABLE {FQ}.saldos_contabeis_mensais ADD CONSTRAINT saldos_conta_fk FOREIGN KEY (cd_conta) REFERENCES {FQ}.plano_contas (cd_conta)")
spark.sql(f"ALTER TABLE {FQ}.saldos_contabeis_mensais ADD CONSTRAINT saldos_competencia_fk FOREIGN KEY (dt_competencia) REFERENCES {FQ}.calendario_fechamento (dt_competencia)")
print("Linhas no balancete:", len(dados))

# COMMAND ----------

# MAGIC %md
# MAGIC ## 3. Respostas esperadas (para conferir)

# COMMAND ----------

display(spark.sql(f"""
SELECT s.dt_competencia, c.ds_status_fechamento,
       ROUND(SUM(CASE WHEN p.cd_grupo IN (7, 8) AND s.cd_empresa IN (1, 2) THEN s.vl_credito - s.vl_debito END) / 1e6, 1) AS resultado_nucleo_mi,
       ROUND(SUM(CASE WHEN p.cd_grupo IN (7, 8) THEN s.vl_credito - s.vl_debito END) / 1e6, 1) AS resultado_grupo_mi
FROM {FQ}.saldos_contabeis_mensais s
JOIN {FQ}.plano_contas p USING (cd_conta)
JOIN {FQ}.calendario_fechamento c USING (dt_competencia)
WHERE s.dt_competencia >= '2026-09-01'
GROUP BY ALL ORDER BY 1"""))

# COMMAND ----------

# MAGIC %md
# MAGIC ## 4. Genie Agent base (sem contexto de negócio)
# MAGIC Representa a "sala" da contabilidade: as tabelas e instruções gerais. **Não** sabe o que é "Núcleo", nem qual é o último mês fechado.

# COMMAND ----------

wh_id = dbutils.widgets.get("warehouse_id").strip()
if not wh_id:
    whs = sorted(w.warehouses.list(), key=lambda x: (not bool(x.enable_serverless_compute), str(x.state) != "State.RUNNING"))
    wh_id = whs[0].id
nb = dbutils.notebook.entry_point.getDbutils().notebook().getContext().notebookPath().get()
pasta = ("/Workspace" + nb if not nb.startswith("/Workspace") else nb).rsplit("/", 1)[0]

def novo_id():
    t = int((datetime.datetime.now() - datetime.datetime(1582, 10, 15)).total_seconds() * 1e7)
    return f"{(t & 0xFFFFFFFFFFFF0000) | (1 << 12) | ((t & 0xFFFF) >> 4):016x}{random.getrandbits(62) | 0x8000000000000000:016x}"
ids = iter(sorted(novo_id() for _ in range(10)))

espaco = {
    "version": 2,
    "config": {"sample_questions": [{"id": next(ids), "question": [q]} for q in (
        "Qual foi a receita de corretagem por mês em 2026?",
        "Quais são as maiores despesas da Genial Banco no ano?")]},
    "data_sources": {"tables": sorted([{"identifier": T(t)} for t in
                     ("empresas", "plano_contas", "saldos_contabeis_mensais", "calendario_fechamento")], key=lambda t: t["identifier"])},
    "instructions": {"text_instructions": [{"id": next(ids), "content": [
        "Você apoia a área de Contabilidade. Responda em português do Brasil. Valores em reais (R$), em milhões com 1 casa decimal."]}]},
}
corpo = {"title": AGENTE, "description": "Balancete mensal das empresas do grupo (dados fictícios da demo).",
         "warehouse_id": wh_id, "serialized_space": json.dumps(espaco, ensure_ascii=False)}
existente = [s for s in paginar("/api/2.0/genie/spaces", "spaces", page_size=100) if s.get("title") == AGENTE]
if existente:
    space_id = existente[0]["space_id"]; w.api_client.do("PATCH", f"/api/2.0/genie/spaces/{space_id}", body=corpo); acao = "atualizado"
else:
    space_id = w.api_client.do("POST", "/api/2.0/genie/spaces", body=dict(corpo, parent_path=pasta))["space_id"]; acao = "criado"
print(f"Agente {acao}: {AGENTE} · {space_id}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## 5. Atalho (opcional): metric view certificada
# MAGIC Só roda com `gabarito` = `sim`: cria a metric view certificada. Domínio, Pages e Wiki ficam na UI (ver tutorial).

# COMMAND ----------

YAML_MV = f"""version: 1.1
comment: "Indicadores oficiais do fechamento contábil mensal: receitas, despesas, resultado líquido e margem. Exclui contas de compensação. Dados fictícios."
source: {T('saldos_contabeis_mensais')}
filter: conta.cd_grupo NOT IN (3, 9)
joins:
  - name: conta
    source: {T('plano_contas')}
    "on": source.cd_conta = conta.cd_conta
  - name: empresa
    source: {T('empresas')}
    "on": source.cd_empresa = empresa.cd_empresa
  - name: fechamento
    source: {T('calendario_fechamento')}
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
    format: {{type: currency, currency_code: BRL, decimal_places: {{type: exact, places: 0}}}}
  - name: despesas
    expr: SUM(CASE WHEN conta.cd_grupo = 8 THEN source.vl_debito - source.vl_credito END)
    display_name: Despesas do mês
    comment: "Movimento do mês (débito − crédito) das contas de despesa."
    synonyms: [despesa, custos]
    format: {{type: currency, currency_code: BRL, decimal_places: {{type: exact, places: 0}}}}
  - name: resultado_liquido
    expr: SUM(CASE WHEN conta.cd_grupo IN (7, 8) THEN source.vl_credito - source.vl_debito END)
    display_name: Resultado líquido do mês
    comment: "Receitas − despesas do mês (inclui IR/CSLL). É o resultado do fechamento."
    synonyms: [resultado, lucro líquido, lucro, resultado do fechamento]
    format: {{type: currency, currency_code: BRL, decimal_places: {{type: exact, places: 0}}}}
  - name: margem_liquida
    expr: SUM(CASE WHEN conta.cd_grupo IN (7, 8) THEN source.vl_credito - source.vl_debito END) / SUM(CASE WHEN conta.cd_grupo = 7 THEN source.vl_credito - source.vl_debito END)
    display_name: Margem líquida
    comment: "Resultado líquido ÷ receitas (razão das somas, nunca média de margens)."
    synonyms: [margem]
    format: {{type: percentage, decimal_places: {{type: exact, places: 1}}}}
"""

if GABARITO:
    spark.sql(f"CREATE OR REPLACE VIEW {FQ}.`{MV}` WITH METRICS LANGUAGE YAML AS $$\n{YAML_MV}$$")
    spark.sql(f"ALTER VIEW {FQ}.`{MV}` SET TAGS ('system.certification_status' = 'certified')")
    print("Metric view criada e certificada:", T(MV))
else:
    print("Atalho não executado (gabarito = nao).")
