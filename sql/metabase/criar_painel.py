"""
Cria no Metabase o painel "Diversidade na Área de Dados" a partir das views do PostgreSQL.

O que o script faz, em ordem:
  1. Configura o Metabase na primeira execução (cria a conta de administradora).
  2. Conecta o banco PostgreSQL "diversidade".
  3. Cria uma pergunta (card) em SQL para cada indicador, numa coleção própria.
  4. Cria o painel com três abas (Visão geral, Carreira, Barreiras) e um filtro de Região.

Uso, depois de `docker compose up -d` na pasta sql/:
    pip install requests
    python metabase/criar_painel.py

Variáveis de ambiente opcionais (os padrões servem para o docker-compose do projeto):
    MB_URL, MB_EMAIL, MB_SENHA, PG_HOST, PG_PORTA, PG_BANCO, PG_USUARIO, PG_SENHA
"""

import os
import sys
import time
import uuid

import requests

MB_URL = os.getenv("MB_URL", "http://localhost:3000")
MB_EMAIL = os.getenv("MB_EMAIL", "analista@exemplo.com")
MB_SENHA = os.getenv("MB_SENHA", "Analista2026!")

PG = {
    "host": os.getenv("PG_HOST", "postgres"),          # nome do serviço no docker-compose
    "port": int(os.getenv("PG_PORTA", "5432")),
    "dbname": os.getenv("PG_BANCO", "diversidade"),
    "user": os.getenv("PG_USUARIO", "analista"),
    "password": os.getenv("PG_SENHA", "analista"),
}

REGIOES = ["Centro-oeste", "Nordeste", "Norte", "Sudeste", "Sul"]

sessao = requests.Session()


# ---------------------------------------------------------------- utilitários da API
def api(metodo, caminho, **kwargs):
    resp = sessao.request(metodo, f"{MB_URL}/api{caminho}", timeout=60, **kwargs)
    if resp.status_code >= 400:
        sys.exit(f"Erro {resp.status_code} em {metodo} {caminho}: {resp.text[:500]}")
    return resp.json() if resp.content else None


def esperar_metabase():
    for _ in range(60):
        try:
            if requests.get(f"{MB_URL}/api/health", timeout=5).json().get("status") == "ok":
                return
        except requests.RequestException:
            pass
        time.sleep(5)
    sys.exit("O Metabase não respondeu. Ele está rodando em " + MB_URL + "?")


# ---------------------------------------------------------------- 1. configuração inicial e login
def entrar():
    token = api("GET", "/session/properties").get("setup-token")
    ja_configurado = api("GET", "/session/properties").get("has-user-setup")
    if not ja_configurado:
        print("Configurando o Metabase pela primeira vez...")
        api("POST", "/setup", json={
            "token": token,
            "user": {"email": MB_EMAIL, "password": MB_SENHA,
                     "first_name": "Analista", "last_name": "de Dados", "site_name": "Diversidade"},
            "prefs": {"site_name": "Diversidade na Área de Dados", "site_locale": "pt_BR",
                      "allow_tracking": False},
        })
    sessao_id = api("POST", "/session", json={"username": MB_EMAIL, "password": MB_SENHA})["id"]
    sessao.headers["X-Metabase-Session"] = sessao_id
    # números no padrão brasileiro: 4.271 e 24,7%
    api("PUT", "/setting/custom-formatting",
        json={"value": {"type/Number": {"number_separators": ",."}}})


# ---------------------------------------------------------------- 2. conexão com o banco
def conectar_banco():
    for banco in api("GET", "/database")["data"]:
        if banco["engine"] == "postgres" and banco["details"].get("dbname") == PG["dbname"]:
            print(f"Banco já conectado (id {banco['id']}).")
            return banco["id"]
    banco = api("POST", "/database", json={
        "engine": "postgres",
        "name": "Diversidade (PostgreSQL)",
        "details": {**PG, "ssl": False},
    })
    print(f"Banco conectado (id {banco['id']}). Sincronizando tabelas...")
    time.sleep(10)
    return banco["id"]


# ---------------------------------------------------------------- 3. perguntas (cards)
def criar_card(banco_id, colecao_id, nome, sql, display, viz=None, descricao=None, variaveis=None):
    """Cria uma pergunta em SQL nativo. `variaveis` vira template-tags para filtros do painel."""
    tags = {}
    for var in variaveis or []:
        tags[var] = {"id": str(uuid.uuid4()), "name": var, "display-name": var.title(), "type": "text"}
    card = api("POST", "/card", json={
        "name": nome,
        "description": descricao,
        "collection_id": colecao_id,
        "display": display,
        "visualization_settings": viz or {},
        "dataset_query": {
            "type": "native",
            "database": banco_id,
            "native": {"query": sql.strip(), "template-tags": tags},
        },
    })
    print(f"  pergunta criada: {nome}")
    return card["id"]


def barras(dimensao, metricas, rotulos=None, cores=None, sufixo=None, prefixo=None, empilhado=False):
    """Atalho para as configurações de gráfico de barras."""
    viz = {
        "graph.dimensions": [dimensao],
        "graph.metrics": metricas,
        "graph.show_values": True,
        "graph.x_axis.labels_enabled": False,
        "graph.y_axis.labels_enabled": False,
        "series_settings": {},
        "column_settings": {},
    }
    for m in metricas:
        cfg = {}
        if rotulos and m in rotulos:
            cfg["title"] = rotulos[m]
        if cores and m in cores:
            cfg["color"] = cores[m]
        viz["series_settings"][m] = cfg
        fmt = {}
        if sufixo:
            fmt["suffix"] = sufixo
        if prefixo:
            fmt["prefix"] = prefixo
        if fmt:
            viz["column_settings"][f'["name","{m}"]'] = fmt
    if empilhado:
        viz["stackable.stack_type"] = "stacked"
    return viz


def viz_numero(coluna, sufixo=None, prefixo=None):
    cfg = {}
    if sufixo:
        cfg["suffix"] = sufixo
    if prefixo:
        cfg["prefix"] = prefixo
    return {"scalar.field": coluna, "column_settings": {f'["name","{coluna}"]': cfg}}


ROXO, CINZA = "#7B5EA7", "#A7AFB8"


def criar_cards(banco_id, colecao_id):
    c = {}
    kpi = "SELECT {col} FROM vw_kpis_gerais"

    # --- Visão geral
    c["total"] = criar_card(banco_id, colecao_id, "Total de respondentes",
                            kpi.format(col="total_pessoas"), "scalar", viz_numero("total_pessoas"))
    c["mulheres"] = criar_card(banco_id, colecao_id, "Mulheres",
                               kpi.format(col="pct_mulheres"), "scalar", viz_numero("pct_mulheres", sufixo="%"))
    c["negras"] = criar_card(banco_id, colecao_id, "Pessoas pretas e pardas",
                             kpi.format(col="pct_pessoas_negras"), "scalar",
                             viz_numero("pct_pessoas_negras", sufixo="%"))
    c["pcd"] = criar_card(banco_id, colecao_id, "Pessoas com deficiência",
                          kpi.format(col="pct_pcd"), "scalar", viz_numero("pct_pcd", sufixo="%"))
    c["gestao"] = criar_card(banco_id, colecao_id, "Mulheres em cargos de gestão",
                             kpi.format(col="pct_mulheres_na_gestao"), "scalar",
                             viz_numero("pct_mulheres_na_gestao", sufixo="%"))

    c["funil"] = criar_card(
        banco_id, colecao_id, "Participação feminina cai a partir do nível sênior",
        """
        SELECT senioridade AS "Senioridade", pct_mulheres AS "% mulheres"
        FROM vw_funil_senioridade
        ORDER BY ordem_senioridade
        """, "bar",
        barras("Senioridade", ["% mulheres"], cores={"% mulheres": ROXO}, sufixo="%"),
        descricao="Percentual de mulheres em cada nível de senioridade.")

    c["regiao"] = criar_card(
        banco_id, colecao_id, "Pessoas pretas e pardas por região",
        """
        SELECT regiao AS "Região", pct_pessoas_negras AS "% pessoas pretas e pardas"
        FROM vw_raca_por_regiao
        ORDER BY pct_pessoas_negras DESC
        """, "row",
        barras("Região", ["% pessoas pretas e pardas"], cores={"% pessoas pretas e pardas": ROXO}, sufixo="%"))

    c["qualidade"] = criar_card(
        banco_id, colecao_id, "Saúde dos dados",
        'SELECT regra AS "Regra", resultado AS "Resultado", status AS "Status" FROM vw_qualidade_dados ORDER BY ordem',
        "table",
        {"column_settings": {'["name","Status"]': {"column_title": "Status"}},
         "table.column_formatting": [
             {"columns": ["Status"], "type": "single", "operator": "=", "value": "OK",
              "color": "#84BB4C", "highlight_row": False, "id": 0},
             {"columns": ["Status"], "type": "single", "operator": "=", "value": "FALHOU",
              "color": "#ED6E6E", "highlight_row": True, "id": 1}]},
        descricao="Regras de qualidade da base tratada. Todas devem estar OK.")

    # --- Carreira
    c["gap"] = criar_card(
        banco_id, colecao_id, "Gap salarial se concentra na gestão",
        """
        SELECT senioridade AS "Senioridade",
               mediana_mulheres AS "Mulheres",
               mediana_homens AS "Homens"
        FROM vw_gap_salarial
        ORDER BY ordem_senioridade
        """, "bar",
        barras("Senioridade", ["Mulheres", "Homens"], cores={"Mulheres": ROXO, "Homens": CINZA}, prefixo="R$ "),
        descricao="Mediana salarial (R$) dentro de cada nível de senioridade.")

    c["gap_tabela"] = criar_card(
        banco_id, colecao_id, "Diferença salarial por nível",
        """
        SELECT senioridade AS "Senioridade",
               mediana_mulheres AS "Mediana mulheres (R$)",
               mediana_homens AS "Mediana homens (R$)",
               diferenca_pct AS "Diferença (%)",
               n_mulheres AS "n mulheres",
               n_homens AS "n homens"
        FROM vw_gap_salarial
        ORDER BY ordem_senioridade
        """, "table",
        {"column_settings": {'["name","Diferença (%)"]': {"suffix": "%"}},
         "table.column_formatting": [
            {"columns": ["Diferença (%)"], "type": "range", "colors": ["#ED6E6E", "#FFFFFF"],
             "min_type": None, "max_type": None, "id": 0, "highlight_row": False}]})

    c["escolaridade"] = criar_card(
        banco_id, colecao_id, "Mulheres são mais presentes nos níveis mais altos de formação",
        """
        SELECT nivel_ensino AS "Escolaridade", pct_mulheres AS "% mulheres"
        FROM vw_mulheres_por_escolaridade
        ORDER BY ordem_ensino
        """, "row",
        barras("Escolaridade", ["% mulheres"], cores={"% mulheres": ROXO}, sufixo="%"))

    c["mediana_regiao"] = criar_card(
        banco_id, colecao_id, "Mediana salarial por gênero (filtrável por região)",
        """
        SELECT genero AS "Gênero",
               ROUND(PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY salario_limpo)::numeric, 0) AS "Mediana salarial",
               COUNT(salario_limpo) AS "n"
        FROM pessoas
        WHERE salario_limpo IS NOT NULL
          AND genero IN ('Feminino', 'Masculino')
          [[AND regiao = {{regiao}}]]
        GROUP BY genero
        ORDER BY genero
        """, "bar",
        barras("Gênero", ["Mediana salarial"], cores={"Mediana salarial": ROXO}, prefixo="R$ "),
        variaveis=["regiao"],
        descricao="Use o filtro Região do painel. Sem filtro, mostra o Brasil todo.")

    c["linguagens"] = criar_card(
        banco_id, colecao_id, "Linguagens mais usadas por nível",
        """
        SELECT linguagem AS "Linguagem",
               MAX(pct_do_nivel) FILTER (WHERE senioridade = 'Júnior') AS "Júnior",
               MAX(pct_do_nivel) FILTER (WHERE senioridade = 'Pleno')  AS "Pleno",
               MAX(pct_do_nivel) FILTER (WHERE senioridade = 'Sênior') AS "Sênior"
        FROM vw_ranking_linguagens
        WHERE linguagem IN (SELECT linguagem FROM vw_ranking_linguagens WHERE posicao <= 5)
        GROUP BY linguagem
        ORDER BY MAX(pct_do_nivel) DESC
        """, "bar",
        barras("Linguagem", ["Júnior", "Pleno", "Sênior"],
               cores={"Júnior": "#C9B8E3", "Pleno": "#9E86C8", "Sênior": "#5B3F8A"}, sufixo="%"),
        descricao="% de pessoas de cada nível que usam a linguagem (top 5). Pessoas gestoras não receberam a pergunta.")

    # --- Barreiras
    c["prejuizo"] = criar_card(
        banco_id, colecao_id, "Metade das mulheres relata prejuízo na carreira",
        """
        SELECT genero AS "Gênero", pct_prejudicados AS "% que relata prejuízo", respondentes AS "Respondentes"
        FROM vw_prejuizo_por_genero
        WHERE genero IN ('Feminino', 'Masculino')
        ORDER BY genero
        """, "bar",
        barras("Gênero", ["% que relata prejuízo"], cores={"% que relata prejuízo": ROXO}, sufixo="%"),
        descricao="Base: 2.190 pessoas que receberam a pergunta (mulheres, pessoas não brancas e PCD).")

    c["aspectos"] = criar_card(
        banco_id, colecao_id, "Aspectos da carreira prejudicados, por gênero",
        """
        SELECT aspecto_curto AS "Aspecto",
               MAX(pct_que_citou) FILTER (WHERE genero = 'Feminino')  AS "Mulheres",
               MAX(pct_que_citou) FILTER (WHERE genero = 'Masculino') AS "Homens"
        FROM vw_aspectos_por_genero
        GROUP BY aspecto_curto
        ORDER BY MAX(pct_que_citou) FILTER (WHERE genero = 'Feminino') DESC NULLS LAST
        """, "row",
        barras("Aspecto", ["Mulheres", "Homens"], cores={"Mulheres": ROXO, "Homens": CINZA}, sufixo="%"),
        descricao="% de respondentes de cada gênero que citou o aspecto. Cada pessoa podia marcar vários.")

    c["prejuizo_tabela"] = criar_card(
        banco_id, colecao_id, "Prejuízo na carreira: números",
        """
        SELECT genero AS "Gênero", respondentes AS "Respondentes", prejudicados AS "Relatam prejuízo",
               pct_prejudicados AS "%"
        FROM vw_prejuizo_por_genero
        ORDER BY respondentes DESC
        """, "table", {"column_settings": {'["name","%"]': {"suffix": "%"}}})
    return c


# ---------------------------------------------------------------- 4. painel com abas e filtro
def texto(conteudo):
    return {"virtual_card": {"name": None, "display": "text", "visualization_settings": {},
                             "dataset_query": {}, "archived": False},
            "text": conteudo}


def criar_painel(colecao_id, c):
    painel = api("POST", "/dashboard", json={
        "name": "Diversidade na Área de Dados",
        "description": "State of Data Brazil 2022 · 4.271 respondentes · amostra autosselecionada.",
        "collection_id": colecao_id,
    })
    abas = [{"id": -1, "name": "Visão geral"}, {"id": -2, "name": "Carreira"}, {"id": -3, "name": "Barreiras"}]

    filtro = {"id": "filtro_regiao", "name": "Região", "slug": "regiao", "type": "string/=",
              "sectionId": "string", "values_query_type": "list",
              "values_source_type": "static-list", "values_source_config": {"values": REGIOES}}

    # (aba, card ou texto, coluna, linha, largura, altura). A grade do Metabase tem 24 colunas.
    layout = [
        (-1, texto("## Quem responde a pesquisa\nA área de dados é majoritariamente masculina, "
                   "e a desigualdade aumenta com a senioridade."), 0, 0, 24, 2),
        (-1, c["total"], 0, 2, 4, 3), (-1, c["mulheres"], 4, 2, 5, 3), (-1, c["negras"], 9, 2, 5, 3),
        (-1, c["pcd"], 14, 2, 5, 3), (-1, c["gestao"], 19, 2, 5, 3),
        (-1, c["funil"], 0, 5, 12, 7), (-1, c["regiao"], 12, 5, 12, 7),
        (-1, c["qualidade"], 0, 12, 24, 8),

        (-2, texto("## Carreira e salário\nSalários comparados pela **mediana** e **dentro de cada nível**, "
                   "para medir desigualdade e não composição da amostra."), 0, 0, 24, 2),
        (-2, c["gap"], 0, 2, 14, 7), (-2, c["gap_tabela"], 14, 2, 10, 7),
        (-2, c["escolaridade"], 0, 9, 12, 7), (-2, c["mediana_regiao"], 12, 9, 12, 7),
        (-2, c["linguagens"], 0, 16, 24, 7),

        (-3, texto("## Barreiras\nA pergunta sobre prejuízo foi feita só a mulheres, pessoas não brancas e PCD. "
                   "Base: **2.190** respondentes, não 4.271."), 0, 0, 24, 2),
        (-3, c["prejuizo"], 0, 2, 10, 7), (-3, c["prejuizo_tabela"], 10, 2, 14, 7),
        (-3, c["aspectos"], 0, 9, 24, 9),
    ]

    dashcards = []
    for i, (aba, item, col, row, w, h) in enumerate(layout, start=1):
        dc = {"id": -i, "dashboard_tab_id": aba, "col": col, "row": row, "size_x": w, "size_y": h,
              "parameter_mappings": [], "series": []}
        if isinstance(item, dict):
            dc["card_id"] = None
            dc["visualization_settings"] = item
        else:
            dc["card_id"] = item
            dc["visualization_settings"] = {}
            if item == c["mediana_regiao"]:
                dc["parameter_mappings"] = [{"parameter_id": "filtro_regiao", "card_id": item,
                                             "target": ["variable", ["template-tag", "regiao"]]}]
        dashcards.append(dc)

    api("PUT", f"/dashboard/{painel['id']}", json={
        "tabs": abas, "dashcards": dashcards, "parameters": [filtro], "width": "full",
    })
    return painel["id"]


def main():
    esperar_metabase()
    entrar()
    banco_id = conectar_banco()
    colecao = api("POST", "/collection", json={"name": "Diversidade na Área de Dados", "color": "#7B5EA7"})
    print("Criando perguntas...")
    cards = criar_cards(banco_id, colecao["id"])
    painel_id = criar_painel(colecao["id"], cards)
    print(f"\nPronto! Painel em {MB_URL}/dashboard/{painel_id}")
    print(f"Login: {MB_EMAIL} / {MB_SENHA}")


if __name__ == "__main__":
    main()
