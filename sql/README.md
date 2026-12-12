# Camada SQL + painel no Metabase

Versão do projeto em **PostgreSQL + Metabase**, construída sobre a mesma base tratada do dashboard em Power BI.
Os indicadores são calculados em SQL (views) e as regras de tratamento viraram **testes de qualidade** que rodam a cada carga.

## Estrutura

```
sql/
├── docker-compose.yml        # PostgreSQL 16 + Metabase
├── dados/                    # CSVs exportados de base_diversidade_tratada.xlsx
└── init/                     # executados em ordem na primeira subida do banco
    ├── 01_schema.sql         # tabelas, chave primária, chaves estrangeiras e índices
    ├── 02_carga.sql          # COPY dos CSVs
    ├── 03_views.sql          # 8 views de indicadores
    └── 04_qualidade.sql      # view com 9 checagens de qualidade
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

## Montando o painel no Metabase

1. Acesse http://localhost:3000 e crie sua conta de administradora.
2. **Adicionar banco de dados → PostgreSQL**, com host `postgres`, porta `5432`, banco `diversidade`, usuária `analista` e senha `analista`.
3. Crie uma pergunta para cada view (**Novo → Pergunta**, escolha a view) e salve com a visualização sugerida:

| Cartão | View | Visualização |
|---|---|---|
| Total de respondentes, % mulheres, % negras, % mulheres na gestão | `vw_kpis_gerais` | Número (um cartão por coluna) |
| Funil de senioridade | `vw_funil_senioridade` | Barras, ordenadas por `ordem_senioridade` |
| Gap salarial por nível | `vw_gap_salarial` | Barras agrupadas (mulheres × homens) |
| Mulheres por escolaridade | `vw_mulheres_por_escolaridade` | Barras horizontais |
| Prejuízo na carreira | `vw_prejuizo_por_genero` | Barras |
| Aspectos prejudicados | `vw_aspectos_por_genero` | Barras agrupadas por gênero |
| Pessoas negras por região | `vw_raca_por_regiao` | Barras ou mapa por região |
| Saúde dos dados | `vw_qualidade_dados` | Tabela, com formatação condicional em `status` |

4. Crie o painel (**Novo → Painel**), adicione os cartões e organize em três abas: *Visão geral*, *Carreira* e *Barreiras*, como no Power BI.
5. Para um filtro interativo, crie uma **pergunta SQL nativa** com variável, por exemplo:

```sql
-- Mediana salarial por gênero, filtrável por região no painel
SELECT
    genero,
    COUNT(salario_limpo) AS n,
    ROUND(PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY salario_limpo)::numeric, 0) AS mediana_salarial
FROM pessoas
WHERE salario_limpo IS NOT NULL
  AND genero IN ('Feminino', 'Masculino')
  [[AND regiao = {{regiao}}]]
GROUP BY genero;
```

   Defina `regiao` como variável de texto e ligue-a a um filtro do painel.

<!-- Depois de montar o painel, adicione prints aqui:
## Prévia do painel
![visao-geral](...)
-->

## Ferramentas

PostgreSQL 16 · SQL · Metabase · Docker
