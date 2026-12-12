-- 03_views.sql
-- Views de indicadores. Cada view alimenta um cartão ou gráfico do painel no Metabase.
-- As regras de cálculo seguem as mesmas decisões do dashboard em Power BI:
--   * salário comparado pela MEDIANA e dentro de cada nível de senioridade;
--   * perguntas sobre prejuízo na carreira usam como denominador só quem recebeu a pergunta (2.190 pessoas);
--   * nas tabelas de múltipla resposta, o denominador é o número de PESSOAS, não de linhas.


-- 1. KPIs gerais (cartões do topo do painel) -------------------------------------------------
CREATE VIEW vw_kpis_gerais AS
WITH base AS (
    SELECT
        COUNT(*)                                                    AS total_pessoas,
        COUNT(*) FILTER (WHERE genero = 'Feminino')                 AS mulheres,
        COUNT(*) FILTER (WHERE grupo_racial = 'Negra')              AS pessoas_negras,
        COUNT(*) FILTER (WHERE pcd_sn = 'Sim')                      AS pessoas_pcd,
        COUNT(*) FILTER (WHERE senioridade = 'Pessoa Gestora')      AS gestores,
        COUNT(*) FILTER (WHERE senioridade = 'Pessoa Gestora'
                           AND genero = 'Feminino')                 AS mulheres_gestoras,
        PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY salario_limpo)  AS mediana_salarial
    FROM pessoas
)
SELECT
    total_pessoas,
    ROUND(100.0 * mulheres          / total_pessoas, 1) AS pct_mulheres,
    ROUND(100.0 * pessoas_negras    / total_pessoas, 1) AS pct_pessoas_negras,
    ROUND(100.0 * pessoas_pcd       / total_pessoas, 1) AS pct_pcd,
    ROUND(100.0 * mulheres_gestoras / NULLIF(gestores, 0), 1) AS pct_mulheres_na_gestao,
    ROUND(mediana_salarial::numeric, 0)                 AS mediana_salarial
FROM base;


-- 2. Funil de senioridade: participação feminina por nível -----------------------------------
CREATE VIEW vw_funil_senioridade AS
SELECT
    senioridade,
    ordem_senioridade,
    COUNT(*)                                                        AS total_pessoas,
    COUNT(*) FILTER (WHERE genero = 'Feminino')                     AS mulheres,
    ROUND(100.0 * COUNT(*) FILTER (WHERE genero = 'Feminino') / COUNT(*), 1) AS pct_mulheres
FROM pessoas
WHERE senioridade IS NOT NULL
GROUP BY senioridade, ordem_senioridade;


-- 3. Gap salarial por senioridade (mediana dentro de cada nível) -----------------------------
CREATE VIEW vw_gap_salarial AS
WITH medianas AS (
    SELECT
        senioridade,
        ordem_senioridade,
        genero,
        COUNT(salario_limpo) AS n_salarios,
        PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY salario_limpo) AS mediana
    FROM pessoas
    WHERE senioridade IS NOT NULL
      AND genero IN ('Feminino', 'Masculino')
      AND salario_limpo IS NOT NULL
    GROUP BY senioridade, ordem_senioridade, genero
)
SELECT
    f.senioridade,
    f.ordem_senioridade,
    ROUND(f.mediana::numeric, 0)                          AS mediana_mulheres,
    ROUND(m.mediana::numeric, 0)                          AS mediana_homens,
    ROUND((100.0 * (f.mediana / m.mediana - 1))::numeric, 1) AS diferenca_pct,
    f.n_salarios                                          AS n_mulheres,
    m.n_salarios                                          AS n_homens
FROM medianas f
JOIN medianas m
  ON m.senioridade = f.senioridade
 AND m.genero = 'Masculino'
WHERE f.genero = 'Feminino';


-- 4. Proporção de mulheres por nível de escolaridade -----------------------------------------
CREATE VIEW vw_mulheres_por_escolaridade AS
SELECT
    nivel_ensino,
    ordem_ensino,
    COUNT(*) AS total_pessoas,
    ROUND(100.0 * COUNT(*) FILTER (WHERE genero = 'Feminino') / COUNT(*), 1) AS pct_mulheres
FROM pessoas
WHERE nivel_ensino <> 'Prefiro não informar'
GROUP BY nivel_ensino, ordem_ensino;


-- 5. Prejuízo na carreira por gênero (só quem recebeu a pergunta) ----------------------------
CREATE VIEW vw_prejuizo_por_genero AS
SELECT
    genero,
    COUNT(*)                                          AS respondentes,
    COUNT(*) FILTER (WHERE prejudicado_sn = 'Sim')    AS prejudicados,
    ROUND(100.0 * COUNT(*) FILTER (WHERE prejudicado_sn = 'Sim') / COUNT(*), 1) AS pct_prejudicados
FROM pessoas
WHERE respondeu_prejuizo = 'Respondeu'
GROUP BY genero;


-- 6. Aspectos prejudicados por gênero (tabela de múltipla resposta) --------------------------
-- O denominador é o número de pessoas de cada gênero que recebeu a pergunta,
-- então a soma dos percentuais passa de 100% (cada pessoa podia marcar vários aspectos).
CREATE VIEW vw_aspectos_por_genero AS
WITH respondentes AS (
    SELECT genero, COUNT(*) AS total
    FROM pessoas
    WHERE respondeu_prejuizo = 'Respondeu'
      AND genero IN ('Feminino', 'Masculino')
    GROUP BY genero
),
citacoes AS (
    SELECT
        a.aspecto_curto,
        p.genero,
        COUNT(DISTINCT a.indice) AS pessoas_que_citaram
    FROM aspectos_prejudicados a
    JOIN pessoas p ON p.indice = a.indice
    WHERE p.genero IN ('Feminino', 'Masculino')
    GROUP BY a.aspecto_curto, p.genero
)
SELECT
    c.aspecto_curto,
    c.genero,
    c.pessoas_que_citaram,
    r.total                                                  AS respondentes_do_genero,
    ROUND(100.0 * c.pessoas_que_citaram / r.total, 1)        AS pct_que_citou
FROM citacoes c
JOIN respondentes r ON r.genero = c.genero;


-- 7. Composição racial por região ------------------------------------------------------------
CREATE VIEW vw_raca_por_regiao AS
SELECT
    regiao,
    COUNT(*) AS total_pessoas,
    ROUND(100.0 * COUNT(*) FILTER (WHERE grupo_racial = 'Negra') / COUNT(*), 1) AS pct_pessoas_negras
FROM pessoas
WHERE regiao IS NOT NULL
GROUP BY regiao;


-- 8. Ranking de linguagens por senioridade (função de janela) --------------------------------
-- A pergunta sobre linguagens não foi feita a pessoas gestoras, por isso esse nível não aparece.
CREATE VIEW vw_ranking_linguagens AS
WITH pessoas_por_nivel AS (
    SELECT senioridade, ordem_senioridade, COUNT(*) AS total
    FROM pessoas
    WHERE senioridade IS NOT NULL
    GROUP BY senioridade, ordem_senioridade
),
uso AS (
    SELECT
        p.senioridade,
        l.linguagem_agrupado      AS linguagem,
        COUNT(DISTINCT l.indice)  AS pessoas
    FROM linguagens l
    JOIN pessoas p ON p.indice = l.indice
    WHERE p.senioridade IS NOT NULL
      AND l.linguagem_agrupado <> 'Não utilizo nenhuma das linguagens listadas'
    GROUP BY p.senioridade, l.linguagem_agrupado
)
SELECT
    u.senioridade,
    n.ordem_senioridade,
    u.linguagem,
    u.pessoas,
    ROUND(100.0 * u.pessoas / n.total, 1) AS pct_do_nivel,
    DENSE_RANK() OVER (PARTITION BY u.senioridade ORDER BY u.pessoas DESC) AS posicao
FROM uso u
JOIN pessoas_por_nivel n ON n.senioridade = u.senioridade;
