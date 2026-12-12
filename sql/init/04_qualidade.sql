-- 04_qualidade.sql
-- Checagens de qualidade da base tratada. Cada linha é uma regra; status = 'OK' quando a regra é respeitada.
-- Transforma em teste os três problemas encontrados nos dados originais (ver README),
-- para garantir que a correção continua valendo se a base for recarregada.
-- Uso: SELECT * FROM vw_qualidade_dados;  (também pode virar um cartão "Saúde dos dados" no Metabase)

CREATE VIEW vw_qualidade_dados AS
WITH checagens AS (

    -- Problema 1: salários imputados com a média não podem ter voltado
    SELECT 1 AS ordem,
           'Nenhum salário igual ao valor imputado (R$ 7.625,50 ou R$ 53.127,85)' AS regra,
           COUNT(*)::text AS resultado,
           COUNT(*) = 0   AS ok
    FROM pessoas
    WHERE salario_limpo IN (7625.50, 53127.85)

    UNION ALL
    SELECT 2,
           'Quem não informou faixa salarial não tem salário',
           COUNT(*)::text,
           COUNT(*) = 0
    FROM pessoas
    WHERE faixa_salarial IS NULL AND salario_limpo IS NOT NULL

    -- Problema 2: a pergunta sobre prejuízo só foi feita a parte das pessoas
    UNION ALL
    SELECT 3,
           'Quem não recebeu a pergunta de prejuízo não tem resposta preenchida',
           COUNT(*)::text,
           COUNT(*) = 0
    FROM pessoas
    WHERE respondeu_prejuizo = 'Não perguntado' AND prejudicado_sn IS NOT NULL

    UNION ALL
    SELECT 4,
           'Denominador da pergunta de prejuízo = 2.190 pessoas',
           COUNT(*)::text,
           COUNT(*) = 2190
    FROM pessoas
    WHERE respondeu_prejuizo = 'Respondeu'

    -- Problema 3: coluna "mudou de estado" estava invertida
    UNION ALL
    SELECT 5,
           'Toda pessoa com região de origem declarada aparece como "Mudou de estado"',
           COUNT(*)::text,
           COUNT(*) = 0
    FROM pessoas
    WHERE regiao_origem IS NOT NULL AND mudou_de_estado <> 'Mudou de estado'

    -- Integridade geral
    UNION ALL
    SELECT 6,
           'Nenhuma pessoa removida da base original (4.271 linhas)',
           COUNT(*)::text,
           COUNT(*) = 4271
    FROM pessoas

    UNION ALL
    SELECT 7,
           'Idades dentro de um intervalo plausível (16 a 80 anos)',
           COUNT(*)::text,
           COUNT(*) = 0
    FROM pessoas
    WHERE idade NOT BETWEEN 16 AND 80

    UNION ALL
    SELECT 8,
           'Tabelas de múltipla resposta sem registros órfãos',
           COUNT(*)::text,
           COUNT(*) = 0
    FROM (
        SELECT indice FROM aspectos_prejudicados
        UNION ALL SELECT indice FROM criterios_escolha
        UNION ALL SELECT indice FROM linguagens
        UNION ALL SELECT indice FROM motivos_insatisfacao
    ) aux
    LEFT JOIN pessoas p USING (indice)
    WHERE p.indice IS NULL

    UNION ALL
    SELECT 9,
           'Aspectos prejudicados só para quem respondeu "Sim"',
           COUNT(DISTINCT a.indice)::text,
           COUNT(DISTINCT a.indice) = 0
    FROM aspectos_prejudicados a
    JOIN pessoas p USING (indice)
    WHERE p.prejudicado_sn IS DISTINCT FROM 'Sim'
)
SELECT
    ordem,
    regra,
    resultado,
    CASE WHEN ok THEN 'OK' ELSE 'FALHOU' END AS status
FROM checagens
ORDER BY ordem;
