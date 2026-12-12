-- 02_carga.sql
-- Carrega os CSVs exportados da base tratada. No Docker, a pasta sql/dados é montada em /dados.

COPY pessoas FROM '/dados/fFonte.csv' WITH (FORMAT csv, HEADER true);
COPY aspectos_prejudicados FROM '/dados/fAspectos.csv' WITH (FORMAT csv, HEADER true);
COPY criterios_escolha FROM '/dados/fCriterios.csv' WITH (FORMAT csv, HEADER true);
COPY linguagens FROM '/dados/fLinguagens.csv' WITH (FORMAT csv, HEADER true);
COPY motivos_insatisfacao FROM '/dados/fMotivos.csv' WITH (FORMAT csv, HEADER true);
