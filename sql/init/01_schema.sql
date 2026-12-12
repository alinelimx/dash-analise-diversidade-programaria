-- 01_schema.sql
-- Cria as tabelas do projeto. Executado automaticamente pelo Postgres na primeira subida do container.
-- Nomes de colunas em minúsculas (o Postgres converte identificadores sem aspas).

-- origem: aba fFonte da base_diversidade_tratada.xlsx
CREATE TABLE pessoas (
    indice                         INTEGER PRIMARY KEY,
    id_original                    TEXT,
    idade                          NUMERIC(3,0),
    faixa_idade                    TEXT,
    ordem_faixa_idade              INTEGER,
    geracao                        TEXT,
    genero                         TEXT,
    mulher_sn                      TEXT,
    cor_raca_etnia                 TEXT,
    grupo_racial                   TEXT,
    negra_sn                       TEXT,
    pcd                            TEXT,
    pcd_sn                         TEXT,
    respondeu_prejuizo             TEXT,
    prejudicado_sn                 TEXT,
    prejuizo_motivo                TEXT,
    aspectos_prejudicados_texto    TEXT,
    vive_no_brasil                 TEXT,
    estado                         TEXT,
    uf                             TEXT,
    regiao                         TEXT,
    mudou_de_estado                TEXT,
    regiao_origem                  TEXT,
    nivel_ensino                   TEXT,
    ordem_ensino                   INTEGER,
    area_formacao                  TEXT,
    situacao_trabalho              TEXT,
    setor                          TEXT,
    porte_empresa                  TEXT,
    ordem_porte                    INTEGER,
    gestor_flag                    TEXT,
    gestora_sn                     TEXT,
    cargo_gestor                   TEXT,
    cargo                          TEXT,
    atuacao                        TEXT,
    senioridade                    TEXT,
    ordem_senioridade              INTEGER,
    faixa_salarial                 TEXT,
    ordem_faixa_salarial           INTEGER,
    salario_limpo                  NUMERIC(12,2),
    tempo_experiencia_dados        TEXT,
    ordem_tempo_dados              INTEGER,
    tempo_experiencia_ti_antes     TEXT,
    satisfeito                     TEXT,
    motivo_insatisfacao_texto      TEXT,
    entrevistas_6m                 TEXT,
    pretende_mudar                 TEXT,
    em_busca                       TEXT,
    aberto_oportunidades           TEXT,
    criterios_texto                TEXT,
    trabalho_atual                 TEXT,
    trabalho_ideal                 TEXT,
    atitude_se_presencial          TEXT,
    layoff_2022                    TEXT,
    linguagens_texto               TEXT
);

-- origem: aba fAspectos da base_diversidade_tratada.xlsx
CREATE TABLE aspectos_prejudicados (
    indice                         INTEGER NOT NULL REFERENCES pessoas (indice),
    aspecto                        TEXT,
    aspecto_agrupado               TEXT,
    resposta_livre                 TEXT,
    aspecto_curto                  TEXT
);

-- origem: aba fCriterios da base_diversidade_tratada.xlsx
CREATE TABLE criterios_escolha (
    indice                         INTEGER NOT NULL REFERENCES pessoas (indice),
    criterio                       TEXT,
    criterio_agrupado              TEXT,
    resposta_livre                 TEXT,
    criterio_curto                 TEXT
);

-- origem: aba fLinguagens da base_diversidade_tratada.xlsx
CREATE TABLE linguagens (
    indice                         INTEGER NOT NULL REFERENCES pessoas (indice),
    linguagem                      TEXT,
    linguagem_agrupado             TEXT,
    resposta_livre                 TEXT
);

-- origem: aba fMotivos da base_diversidade_tratada.xlsx
CREATE TABLE motivos_insatisfacao (
    indice                         INTEGER NOT NULL REFERENCES pessoas (indice),
    motivo                         TEXT,
    motivo_agrupado                TEXT,
    resposta_livre                 TEXT,
    motivo_curto                   TEXT
);

CREATE INDEX ON aspectos_prejudicados (indice);
CREATE INDEX ON criterios_escolha (indice);
CREATE INDEX ON linguagens (indice);
CREATE INDEX ON motivos_insatisfacao (indice);
