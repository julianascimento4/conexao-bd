# =====================================================================
# Sistema de Doações: aplicação geral que unifica os projetos doacoes, instituicao e campanhas
# (versão script do CRUD_geral_app.ipynb)
#
# Execução (a partir da pasta geral/, com o .env configurado):
#   panel serve CRUD_geral_app.py --autoreload --show
#
# Mantenha este arquivo em sincronia com o CRUD_geral_app.ipynb: o código é o mesmo,
# sem a célula de pré-visualização (df.head()), que só tem efeito no Jupyter.
# =====================================================================

# Bibliotecas
import os
import json                             # leitura dos notebooks (.ipynb) dos projetos
import types                            # ModuleType: namespace próprio para cada projeto carregado
from dotenv import load_dotenv          # leitura do arquivo .env

import pandas as pd
import sqlalchemy
import panel as pn
import matplotlib.pyplot as plt


# Carrega as variáveis do .env no ambiente do processo.
# Os projetos carregados leem as mesmas variáveis (load_dotenv não sobrescreve as já definidas).
load_dotenv()


# Credenciais do banco; DB_PORT usa 5432 (porta padrão do PostgreSQL) se não estiver definida
DB_HOST = os.getenv('DB_HOST')
DB_NAME = os.getenv('DB_NAME')
DB_USER = os.getenv('DB_USER')
DB_PASS = os.getenv('DB_PASS')
DB_PORT = os.getenv('DB_PORT', '5432')


# Engine SQLAlchemy para as leituras da Visão Geral (as escritas ficam nos projetos)
cnx = f'postgresql://{DB_USER}:{DB_PASS}@{DB_HOST}:{DB_PORT}/{DB_NAME}'

engine = sqlalchemy.create_engine(cnx)


# Recursos do Panel: 'tabulator' (tabela interativa) e notificações
pn.extension('tabulator', notifications=True)


# Projetos unificados: pasta e interface de cada um.
# As pastas ficam ao lado de geral/ (conexao-bd/doacoes, conexao-bd/instituicao, conexao-bd/campanhas).
try:
    HERE = os.path.dirname(os.path.abspath(__file__))   # panel serve: pasta deste arquivo
except NameError:
    HERE = os.getcwd()                                  # Jupyter: pasta do notebook
PROJECTS_DIR = os.path.dirname(HERE)

PROJECTS = {
    "doadores": dict(title="Doadores", icon="🙋", folder="doacoes", file="CRUD_doador.ipynb"),
    "doacoes": dict(title="Doações", icon="💰", folder="doacoes", file="CRUD_doador_app.py"),
    "instituicoes": dict(title="Instituições", icon="🏛️", folder="instituicao", file="CRUD_instituicao_app.py"),
    "campanhas": dict(title="Campanhas", icon="📣", folder="campanhas", file="CRUD_campanha_app.py"),
}

def load_project(key):
    """
    Executa a interface de um projeto em um módulo próprio e devolve o módulo.

    Cada projeto tem o seu namespace (widgets, conexão, funções), sem conflito com os demais.
    O nome do módulo não começa com 'bokeh_app', então o .servable() do projeto não é chamado:
    a aplicação geral usa apenas o main_area. Notebooks (.ipynb) têm as células de código unidas.
    """
    p = PROJECTS[key]
    path = os.path.join(PROJECTS_DIR, p["folder"], p["file"])
    if path.endswith('.ipynb'):
        with open(path, encoding='utf-8') as fh:
            nb = json.load(fh)
        code = '\n\n'.join(''.join(c['source']) for c in nb['cells'] if c['cell_type'] == 'code')
    else:
        with open(path, encoding='utf-8') as fh:
            code = fh.read()
    module = types.ModuleType(f"projeto_{key}")
    module.__file__ = path
    # compile() com o caminho real: o load_dotenv() do projeto procura o .env na pasta dele
    exec(compile(code, path, 'exec'), module.__dict__)
    return module

# Projetos já carregados nesta sessão (cada sessão do navegador tem os seus widgets)
loaded = {}

def get_project(key):
    if key not in loaded:
        loaded[key] = load_project(key)
    return loaded[key]


# Botões da Home: um por projeto, mais a tela de visão geral
# (os cliques são ligados na célula de navegação, ao final)
btn_go_project = {key: pn.widgets.Button(name=f"{p['icon']} {p['title']}", button_type="primary", width=300)
                  for key, p in PROJECTS.items()}
btn_go_overview = pn.widgets.Button(name="📊 Visão Geral", button_type="success", width=300)


# Container principal: a navegação troca o conteúdo com clear() + append()
main_area = pn.Column(sizing_mode='stretch_width')

def create_home_view():
    home = pn.Column(
        pn.pane.Markdown("## 🏠 Painel Geral"),
        pn.pane.Markdown("Acesse os projetos do Sistema de Doações (doadores e doações, instituições e campanhas), "
                         "e acompanhe a arrecadação.\n\n"
                         "Escolha uma opção abaixo:"),
        pn.Spacer(height=20),
        *btn_go_project.values(),
        pn.Spacer(height=10),
        btn_go_overview,
        align="center",
        sizing_mode="stretch_width",
        margin=(50,50,50,50)
    )
    return home


# Navegação: volta para a Home do painel geral
def go_to_home():
    main_area.clear()
    main_area.append(create_home_view())


# Novo botão de voltar por tela; on_click recebe a função chamada no clique (e = evento)
def create_back_button():
    back_button = pn.widgets.Button(name='⬅ Voltar ao Painel Geral', button_type='default')
    back_button.on_click(lambda e: go_to_home())
    return back_button


# Tela de um projeto: barra do painel geral + a área principal do próprio projeto.
# Dentro dela valem as telas e os botões do projeto (inclusive o "Voltar para Home" dele).
def create_project_view(key):
    p = PROJECTS[key]
    try:
        module = get_project(key)
    except Exception as e:
        return pn.Column(pn.pane.Alert(f"Não foi possível carregar {p['folder']}/{p['file']}: {e}",
                                       alert_type='danger'), create_back_button())
    return pn.Column(
        pn.Row(create_back_button(),
               pn.pane.Markdown(f"Projeto **`{p['folder']}/`** · interface `{p['file']}` "
                                "(também executável separadamente)", margin=(12, 10))),
        module.main_area,
        sizing_mode='stretch_width'
    )

def go_to_project(key):
    main_area.clear()
    main_area.append(create_project_view(key))


# Tela de Visão Geral
# plt.close(fig) libera a figura do pyplot (o Panel mantém a referência), evitando acúmulo de memória.

STATUS_COLORS = {'ativa': '#1f77b4', 'encerrada': '#7f7f7f', 'cancelada': '#d62728'}

def brl(value):
    # 1234.5 -> 'R$ 1.234,50' (formato brasileiro)
    return f'R$ {value:,.2f}'.replace(',', '_').replace('.', ',').replace('_', '.')

def overview_numbers():
    # Totais gerais; arrecadado considera apenas doações confirmadas (RN8)
    df = pd.read_sql_query("""
        SELECT (SELECT COUNT(*) FROM doador) AS doadores,
               (SELECT COUNT(*) FROM instituicao) AS instituicoes,
               (SELECT COUNT(*) FROM campanha WHERE status = 'ativa') AS ativas,
               (SELECT COUNT(*) FROM doacao) AS doacoes,
               (SELECT COALESCE(SUM(valor_arrecadado), 0) FROM vw_campanha_arrecadacao) AS arrecadado
    """, engine).iloc[0]
    # int(): a linha mistura inteiros e NUMERIC, e o pandas converte tudo para float
    cards = [("🙋 Doadores", f"{int(df.doadores)}"), ("🏛️ Instituições", f"{int(df.instituicoes)}"),
             ("📣 Campanhas ativas", f"{int(df.ativas)}"), ("💰 Doações", f"{int(df.doacoes)}"),
             ("✅ Arrecadado", brl(float(df.arrecadado)))]
    return pn.FlexBox(*[pn.Column(pn.pane.Markdown(f"{label}\n\n## {value}"), width=200,
                                  styles={'border': '1px solid #ddd', 'border-radius': '6px', 'padding': '4px'},
                                  margin=(5, 5)) for label, value in cards])

def chart_campaign_funding():
    # RN8: percentual da meta atingido por campanha, cor pelo status
    df = pd.read_sql_query(
        "SELECT titulo AS title, status, percentual_meta AS percent "
        "FROM vw_campanha_arrecadacao ORDER BY percentual_meta DESC", engine)
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.barh(df["title"], df["percent"], color=[STATUS_COLORS[s] for s in df["status"]])
    ax.axvline(100, color='black', linestyle='--', linewidth=1)   # linha da meta
    for y, pct in enumerate(df["percent"]):
        ax.text(pct + 1, y, f'{pct:.0f}%', va='center', fontsize=9)
    ax.set_xlim(0, max(df["percent"].max(), 100) * 1.12)   # espaço para os rótulos
    ax.invert_yaxis()   # maior percentual no topo
    ax.set_title("Meta atingida por campanha (doações confirmadas)")
    ax.set_xlabel("% da meta")
    ax.legend(handles=[plt.Rectangle((0, 0), 1, 1, color=c) for c in STATUS_COLORS.values()],
              labels=[s.capitalize() for s in STATUS_COLORS], loc='lower right')
    plt.close(fig)
    return pn.pane.Matplotlib(fig, tight=True, sizing_mode='stretch_width')


# As funções são passadas sem (): o Panel as executa ao exibir a tela, com os dados atuais
def create_overview_view():
    return pn.Column(
        pn.pane.Markdown("### 📊 Visão Geral"),
        overview_numbers,
        chart_campaign_funding,
        create_back_button(),
        sizing_mode='stretch_width',
        margin=(20,20,20,20)
    )


def go_to_overview():
    main_area.clear()
    main_area.append(create_overview_view())


# Liga os botões da Home às funções de navegação (k=key fixa o projeto de cada botão)
for key, button in btn_go_project.items():
    button.on_click(lambda event, k=key: go_to_project(k))
btn_go_overview.on_click(lambda event: go_to_overview())


# Exibe a Home ao iniciar
go_to_home()


# App principal: título + área dinâmica. .servable() é o objeto publicado pelo `panel serve`
pn.Column(
    pn.pane.Markdown("# 🐾 Sistema de Doações"),
    main_area
).servable()
