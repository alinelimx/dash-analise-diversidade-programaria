# Camada SQL + painel no Metabase

Versão do projeto em **PostgreSQL + Metabase**, construída sobre a mesma base tratada do dashboard em Power BI.
Os indicadores são calculados em SQL (views) e as regras de tratamento viraram **testes de qualidade** que rodam a cada carga.

## Estrutura

```
sql/
├── docker-compose.yml        # PostgreSQL 16 + Metabase
├── dados/                    # CSVs exportados de base_diversidade_tratada.xlsx
├── init/                     # executados em ordem na primeira subida do banco
│   ├── 01_schema.sql         # tabelas, chave primária, chaves estrangeiras e índices
│   ├── 02_carga.sql          # COPY dos CSVs
│   ├── 03_views.sql          # 8 views de indicadores
│   └── 04_qualidade.sql      # view com 9 checagens de qualidade
└── metabase/
    ├── criar_painel.py       # cria o painel inteiro pela API do Metabase
    └── prints/               # capturas das três abas do painel
```

## Como rodar

Pré-requisito: [Docker Desktop](https://www.docker.com/products/docker-desktop/).

```bash
cd sql
docker compose up -d
```

Na primeira subida, o Postgres cria as tabelas, carrega os dados e cria as views sozinho.
Para recomeçar do zero: `docker compose down -v` e `docker compose up -d`.

Para conferir a base:

```bash
docker exec -it diversidade_postgres psql -U analista -d diversidade -c "SELECT * FROM vw_qualidade_dados;"
```

## Modelo

| Tabela | Linhas | Grão |
|---|---|---|
| `pessoas` | 4.271 | uma linha por pessoa (chave `indice`) |
| `aspectos_prejudicados` | 2.777 | pessoa × aspecto prejudicado |
| `criterios_escolha` | 10.272 | pessoa × critério de escolha de emprego |
| `linguagens` | 4.377 | pessoa × linguagem |
| `motivos_insatisfacao` | 1.920 | pessoa × motivo de insatisfação |

As quatro tabelas de múltipla resposta têm chave estrangeira para `pessoas(indice)`.

## Views de indicadores

| View | O que responde | Técnicas SQL |
|---|---|---|
| `vw_kpis_gerais` | % mulheres, % pessoas negras, % PCD, % mulheres na gestão, mediana salarial | CTE, `FILTER`, `PERCENTILE_CONT` |
| `vw_funil_senioridade` | participação feminina em cada nível | agregação condicional |
| `vw_gap_salarial` | mediana de mulheres × homens dentro de cada nível | CTE + self-join |
| `vw_mulheres_por_escolaridade` | % de mulheres por escolaridade | agregação condicional |
| `vw_prejuizo_por_genero` | % que relata prejuízo na carreira (denominador: 2.190) | filtro de denominador |
| `vw_aspectos_por_genero` | aspectos prejudicados por gênero | duas CTEs, join com tabela de múltipla resposta, `COUNT(DISTINCT)` |
| `vw_raca_por_regiao` | % de pessoas negras por região | agregação condicional |
| `vw_ranking_linguagens` | linguagens mais usadas em cada nível | CTEs, join, `DENSE_RANK() OVER (PARTITION BY ...)` |

Os resultados batem com os números do dashboard em Power BI (ver README principal).

## Qualidade dos dados

`vw_qualidade_dados` transforma os problemas encontrados na base original em regras verificáveis.
Cada linha retorna `OK` ou `FALHOU`:

1. Nenhum salário igual aos valores imputados com a média
2. Quem não informou faixa salarial não tem salário
3. Quem não recebeu a pergunta de prejuízo não tem resposta
4. Denominador da pergunta de prejuízo = 2.190
5. Coluna "mudou de estado" coerente com a região de origem
6. Nenhuma linha removida (4.271)
7. Idades em intervalo plausível
8. Nenhum registro órfão nas tabelas de múltipla resposta
9. Aspectos prejudicados só para quem respondeu "Sim"

## Painel no Metabase

Painel **Diversidade na Área de Dados**, com 16 perguntas em SQL organizadas em três abas e um filtro de Região.

### Visão geral
![Visão geral](metabase/prints/1-visao-geral.png)

### Carreira
![Carreira](metabase/prints/2-carreira.png)

### Barreiras
![Barreiras](metabase/prints/3-barreiras.png)

### Como recriar o painel

Com o `docker compose up -d` rodando, um script cria tudo pela API do Metabase (conta, conexão com o banco, perguntas, abas e filtro):

```bash
pip install requests
python metabase/criar_painel.py
```

Depois acesse http://localhost:3000 com `analista@exemplo.com` / `Analista2026!` (só para uso local).

| Aba | Cartões |
|---|---|
| Visão geral | 5 KPIs, funil de senioridade, pessoas pretas e pardas por região, saúde dos dados |
| Carreira | gap salarial por nível (gráfico e tabela), mulheres por escolaridade, mediana salarial por gênero com filtro de Região, linguagens por nível |
| Barreiras | prejuízo na carreira por gênero (gráfico e tabela), aspectos prejudicados por gênero |

O filtro **Região** usa uma variável na pergunta SQL (`[[AND regiao = {{regiao}}]]`): sem filtro, a condição some e a consulta mostra o Brasil todo.

### Montando manualmente

Para criar à mão: **Adicionar banco de dados → PostgreSQL** (host `postgres`, porta `5432`, banco `diversidade`, usuária e senha `analista`), depois **Novo → Pergunta → SQL nativo** para cada view e **Novo → Painel** para organizar os cartões.

## Ferramentas

PostgreSQL 16 · SQL · Metabase · Docker · Python (API do Metabase)
