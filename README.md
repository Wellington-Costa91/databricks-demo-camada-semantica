# Demo · Camada semântica e Unity Ontology no Genie One (Contabilidade)

Notebooks da demo apresentada na sessão **Ontology e Camada Semântica** (Genial Investimentos, 2026-12-17). Todos os dados são **fictícios** e gerados pelo próprio notebook de setup.

| Notebook | O que faz |
|---|---|
| `00-setup-demo-contabilidade.py` | Cria o schema com 4 tabelas fictícias de fechamento contábil mensal e um Genie Agent base, sem contexto de negócio. Parâmetros: catálogo, schema, reset e atalho com a metric view certificada. |
| `01-tutorial-demo-camada-semantica.py` | Roteiro passo a passo da demo (~25 min): domínio, metric view, certificação, Pages, ativos no domínio e o teste de antes e depois no Genie One. |

## Como usar

1. Traga os notebooks para o workspace por uma das opções:
   - **Git folder:** *Workspace › Create › Git folder* com a URL deste repositório ([Git folders](https://docs.databricks.com/aws/en/repos/)).
   - **Importação:** baixe os arquivos `.py` e use *Import* no workspace ([importar notebooks](https://docs.databricks.com/aws/en/notebooks/notebook-export-import)).
2. Rode o `00-setup-demo-contabilidade.py`, ajustando o catálogo e o schema nos widgets.
3. Siga o `01-tutorial-demo-camada-semantica.py`. Cada etapa traz o objetivo, o texto para colar na UI e o critério de pronto.

Os recursos de Unity Ontology, domínios e Pages podem estar em Preview, conforme a documentação vigente; confira a disponibilidade no workspace antes de usar.
