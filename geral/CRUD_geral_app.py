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
from datetime import date, timedelta    # dados dos testes
from dotenv import load_dotenv          # leitura do arquivo .env

import pandas as pd
import psycopg2 as pg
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


# Botões da Home: um por projeto, mais as telas de testes e de visão geral
# (os cliques são ligados na célula de navegação, ao final)
btn_go_project = {key: pn.widgets.Button(name=f"{p['icon']} {p['title']}", button_type="primary", width=300)
                  for key, p in PROJECTS.items()}
btn_go_tests = pn.widgets.Button(name="🧪 Testar Projetos e Regras de Negócio", button_type="warning", width=300)
btn_go_overview = pn.widgets.Button(name="📊 Visão Geral", button_type="success", width=300)


# Container principal: a navegação troca o conteúdo com clear() + append()
main_area = pn.Column(sizing_mode='stretch_width')

def create_home_view():
    home = pn.Column(
        pn.pane.Markdown("## 🏠 Painel Geral"),
        pn.pane.Markdown("Acesse os projetos do Sistema de Doações (doadores e doações, instituições e campanhas), "
                         "teste o CRUD de cada um e as regras de negócio e acompanhe a arrecadação.\n\n"
                         "Escolha uma opção abaixo:"),
        pn.Spacer(height=20),
        *btn_go_project.values(),
        pn.Spacer(height=10),
        btn_go_tests,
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


# Tela de Testes
# Cada projeto é carregado de novo (instância própria, separada das telas abertas) e tem a sua
# conexão trocada por TestConnection. As funções do projeto rodam sem alteração; os registros
# gravados são conferidos por SELECT na mesma transação, desfeita no final.

class TestConnection:
    """
    Repassa os comandos à conexão de teste, mas não grava nada.
    commit() vira um ponto de restauração (SAVEPOINT) e rollback() volta a ele; a transação
    inteira é desfeita com rollback() da conexão real ao final dos testes.
    """
    def __init__(self, real):
        self.real = real
        self.real.cursor().execute("SAVEPOINT teste")

    def cursor(self):
        return self.real.cursor()

    def commit(self):
        cursor = self.real.cursor()
        cursor.execute("RELEASE SAVEPOINT teste")
        cursor.execute("SAVEPOINT teste")

    def rollback(self):
        self.real.cursor().execute("ROLLBACK TO SAVEPOINT teste")

class QuietPanel:
    """Panel sem notificações: evita avisos dos testes na tela; o restante é o próprio pn."""
    class state:
        class notifications:
            success = error = warning = info = staticmethod(lambda *args, **kwargs: None)

    def __getattr__(self, name):
        return getattr(pn, name)

def set_select(widget, value):
    # Seleciona um valor, incluindo-o nas opções se ainda não estiver (ex.: registro criado no teste)
    options = widget.options
    if value not in (options.values() if isinstance(options, dict) else options):
        widget.options = {**options, str(value): value} if isinstance(options, dict) else [*options, value]
    widget.value = value

def outcome(result, check=None):
    # Resultado de uma operação do projeto: Alert = bloqueada (com a mensagem); senão, confere o banco
    if isinstance(result, pn.pane.Alert):
        return f"bloqueado: {result.object}"
    if check is not None and not check():
        return "falhou: o banco não reflete a operação"
    return "gravado"

def run_tests():
    test_con = pg.connect(host=DB_HOST, port=DB_PORT, dbname=DB_NAME, user=DB_USER, password=DB_PASS)
    cursor = test_con.cursor()
    modules, rows = [], []

    def one(sql, params=()):
        cursor.execute(sql, params)
        return cursor.fetchone()

    def case(project, rule, scenario, expected, run):
        # expected: 'gravado' ou um trecho da mensagem de bloqueio (ex.: 'RN5')
        try:
            obtained = run()
        except Exception as e:
            obtained = f"erro: {e}"
        ok = obtained == "gravado" if expected == "gravado" else (obtained.startswith("bloqueado") and expected in obtained)
        rows.append({"Projeto": project, "Regra": rule, "Cenário": scenario,
                     "Esperado": "aceito" if expected == "gravado" else f"bloqueado ({expected})",
                     "Obtido": "aceito" if obtained == "gravado" else obtained,
                     "Resultado": "✅" if ok else "❌"})

    try:
        for key in PROJECTS:
            module = load_project(key)
            module.con.close()            # a conexão própria do projeto não é usada no teste
            module.pn = QuietPanel()
            modules.append(module)
        D, A, I, C = modules               # doadores, doações, instituições, campanhas
        today = date.today()

        # Referências existentes no banco
        donor_with_donations, = one("SELECT cpf FROM doador d WHERE EXISTS (SELECT 1 FROM doacao o WHERE o.cpf = d.cpf) LIMIT 1")
        inst_cnpj, inst_email = one("SELECT cnpj, email FROM instituicao i WHERE EXISTS "
                                    "(SELECT 1 FROM campanha c WHERE c.cnpj = i.cnpj) ORDER BY cnpj LIMIT 1")
        donated_campaign, = one("SELECT id_campanha FROM campanha c WHERE EXISTS "
                                "(SELECT 1 FROM doacao d WHERE d.id_campanha = c.id_campanha) LIMIT 1")
        closed_campaign, = one("SELECT id_campanha FROM campanha WHERE status <> 'ativa' LIMIT 1")
        # Campanha ativa com hoje no período, criada na transação de teste (desfeita no final)
        active_campaign, = one("INSERT INTO campanha (titulo, status, data_inicio, data_fim, meta_arrecadacao, cnpj) "
                               "VALUES ('Campanha de apoio aos testes', 'ativa', %s, %s, 100, %s) RETURNING id_campanha",
                               (today - timedelta(days=1), today + timedelta(days=30), inst_cnpj))

        # Todos os projetos escrevem na mesma transação de teste (criada após os dados de apoio)
        test_connection = TestConnection(test_con)
        for module in modules:
            module.con = test_connection

        # ---- doacoes/CRUD_doador.ipynb (doador) ----
        w = D.form_widgets
        def donor_insert():
            D.clear_form(w)
            w["cpf"].value, w["nome"].value, w["email"].value = '123.456.789-00', 'Doador Teste', 'doador.teste@example.com'
            return outcome(D.on_insert(w), lambda: one("SELECT COUNT(*) FROM doador WHERE cpf = '12345678900'")[0] == 1)
        def donor_duplicate():
            w["email"].value = 'outro.email@example.com'
            return outcome(D.on_insert(w))
        def donor_update():
            w["email"].value, w["nome"].value = 'doador.teste@example.com', 'Doador Teste Alterado'
            return outcome(D.on_update(w), lambda: one("SELECT nome FROM doador WHERE cpf = '12345678900'")[0] == 'Doador Teste Alterado')
        def donor_delete():
            return outcome(D.on_delete(w), lambda: one("SELECT COUNT(*) FROM doador WHERE cpf = '12345678900'")[0] == 0)
        def donor_delete_with_donations():
            w["cpf"].value = donor_with_donations
            return outcome(D.on_delete(w))
        case("doacoes", "CRUD", "Doador: inserir", "gravado", donor_insert)
        case("doacoes", "RN4", "Doador: CPF repetido", "Já existe", donor_duplicate)
        case("doacoes", "CRUD", "Doador: atualizar nome", "gravado", donor_update)
        case("doacoes", "CRUD", "Doador: excluir", "gravado", donor_delete)
        case("doacoes", "RN6", "Doador: excluir doador com doações", "possui doações", donor_delete_with_donations)

        # ---- doacoes/CRUD_doador_app.py (doacao) ----
        iw, uw = A.forms["insert"], A.forms["update"]
        def new_donation_id():
            return one("SELECT MAX(id_doacao) FROM doacao WHERE id_campanha = %s", (active_campaign,))[0]
        def donation_insert():
            set_select(iw["cpf"], donor_with_donations)
            set_select(iw["id_campanha"], active_campaign)
            iw["data"].value, iw["valor"].value, iw["status"].value = today, 25.0, 'pendente'
            return outcome(A.on_insert(A.forms), lambda: new_donation_id() is not None)
        def donation_closed_campaign():
            set_select(iw["id_campanha"], closed_campaign)
            return outcome(A.on_insert(A.forms))
        def donation_zero():
            set_select(iw["id_campanha"], active_campaign)
            iw["valor"].value = 0
            return outcome(A.on_insert(A.forms))
        def donation_update():
            donation = new_donation_id()
            uw["id_doacao"].value = donation
            set_select(uw["id_campanha"], active_campaign)
            uw["data"].value, uw["valor"].value, uw["status"].value, uw["mensagem"].value = today, 30.0, 'confirmada', ''
            return outcome(A.on_update(A.forms),
                           lambda: one("SELECT valor, status FROM doacao WHERE id_doacao = %s", (donation,)) == (30, 'confirmada'))
        def donation_delete():
            donation = uw["id_doacao"].value
            return outcome(A.on_delete(A.forms),
                           lambda: one("SELECT COUNT(*) FROM doacao WHERE id_doacao = %s", (donation,))[0] == 0)
        case("doacoes", "CRUD", "Doação: inserir em campanha ativa, no período", "gravado", donation_insert)
        case("doacoes", "RN5", "Doação: campanha encerrada ou cancelada", "RN5", donation_closed_campaign)
        case("doacoes", "RN1", "Doação: valor zero", "RN1", donation_zero)
        case("doacoes", "CRUD", "Doação: atualizar valor e status", "gravado", donation_update)
        case("doacoes", "CRUD", "Doação: excluir", "gravado", donation_delete)

        # ---- instituicao/CRUD_instituicao_app.py (instituicao) ----
        iw, uw = I.forms["insert"], I.forms["update"]
        def institution_insert():
            iw["cnpj"].value, iw["nome"].value, iw["email"].value = '12.345.678/0001-00', 'Instituição Teste', 'instituicao.teste@example.org'
            iw["data_cadastro"].value = today
            return outcome(I.on_insert(I.forms),
                           lambda: one("SELECT COUNT(*) FROM instituicao WHERE cnpj = '12345678000100'")[0] == 1)
        def institution_duplicate_email():
            iw["cnpj"].value, iw["nome"].value, iw["email"].value = '12345678000111', 'Repetida', inst_email
            iw["data_cadastro"].value = today
            return outcome(I.on_insert(I.forms))
        def institution_update():
            uw["cnpj"].value, uw["nome"].value, uw["email"].value = '12345678000100', 'Instituição Teste', 'instituicao.teste@example.org'
            uw["data_cadastro"].value, uw["telefone"].value = today, '(85) 3000-0000'
            return outcome(I.on_update(I.forms),
                           lambda: one("SELECT telefone FROM instituicao WHERE cnpj = '12345678000100'")[0] == '(85) 3000-0000')
        def institution_delete():
            return outcome(I.on_delete(I.forms),
                           lambda: one("SELECT COUNT(*) FROM instituicao WHERE cnpj = '12345678000100'")[0] == 0)
        def institution_delete_with_campaigns():
            uw["cnpj"].value = inst_cnpj
            return outcome(I.on_delete(I.forms))
        case("instituicao", "CRUD", "Instituição: inserir", "gravado", institution_insert)
        case("instituicao", "RN4", "Instituição: e-mail repetido", "RN4", institution_duplicate_email)
        case("instituicao", "CRUD", "Instituição: atualizar telefone", "gravado", institution_update)
        case("instituicao", "CRUD", "Instituição: excluir", "gravado", institution_delete)
        case("instituicao", "RN6", "Instituição: excluir instituição com campanhas", "RN6", institution_delete_with_campaigns)

        # ---- campanhas/CRUD_campanha_app.py (campanha) ----
        iw, uw = C.forms["insert"], C.forms["update"]
        def new_campaign_id():
            return one("SELECT MAX(id_campanha) FROM campanha WHERE titulo = 'Campanha Teste'")[0]
        def campaign_fill(widgets, title, end, goal):
            widgets["titulo"].value, widgets["descricao"].value = title, ''
            widgets["data_inicio"].value, widgets["data_fim"].value = today, end
            widgets["meta_arrecadacao"].value, widgets["status"].value = goal, 'ativa'
        def campaign_insert():
            set_select(iw["cnpj"], inst_cnpj)
            campaign_fill(iw, 'Campanha Teste', today + timedelta(days=30), 500.0)
            return outcome(C.on_insert(C.forms), lambda: new_campaign_id() is not None)
        def campaign_zero_goal():
            campaign_fill(iw, 'Campanha Inválida', today + timedelta(days=30), 0)
            return outcome(C.on_insert(C.forms))
        def campaign_bad_dates():
            campaign_fill(iw, 'Campanha Inválida', today - timedelta(days=1), 500.0)
            return outcome(C.on_insert(C.forms))
        def campaign_update():
            campaign = new_campaign_id()
            uw["id_campanha"].value = campaign
            campaign_fill(uw, 'Campanha Teste', today + timedelta(days=30), 800.0)
            uw["status"].value = 'encerrada'
            return outcome(C.on_update(C.forms),
                           lambda: one("SELECT meta_arrecadacao, status FROM campanha WHERE id_campanha = %s",
                                       (campaign,)) == (800, 'encerrada'))
        def campaign_delete():
            campaign = uw["id_campanha"].value
            uw["confirmar"].value = True
            return outcome(C.on_delete(C.forms),
                           lambda: one("SELECT COUNT(*) FROM campanha WHERE id_campanha = %s", (campaign,))[0] == 0)
        def campaign_delete_with_donations():
            uw["id_campanha"].value, uw["confirmar"].value = donated_campaign, True
            return outcome(C.on_delete(C.forms))
        case("campanhas", "CRUD", "Campanha: inserir", "gravado", campaign_insert)
        case("campanhas", "RN2", "Campanha: meta zero", "RN2", campaign_zero_goal)
        case("campanhas", "RN3", "Campanha: fim antes do início", "RN3", campaign_bad_dates)
        case("campanhas", "CRUD", "Campanha: atualizar meta e status", "gravado", campaign_update)
        case("campanhas", "CRUD", "Campanha: excluir", "gravado", campaign_delete)
        case("campanhas", "RN6", "Campanha: excluir campanha com doações", "RN6", campaign_delete_with_donations)

        # ---- Regras garantidas só pelo banco (as telas oferecem apenas valores válidos) ----
        def invalid_status():
            cursor.execute("SAVEPOINT rn7")
            try:
                cursor.execute("UPDATE campanha SET status = 'pausada' WHERE id_campanha = %s", (active_campaign,))
                return "gravado"
            except pg.errors.CheckViolation as e:
                cursor.execute("ROLLBACK TO SAVEPOINT rn7")
                return f"bloqueado: {e.diag.constraint_name}"
        def funding_view():
            mismatches, = one("""
                SELECT COUNT(*) FROM vw_campanha_arrecadacao v
                 WHERE v.valor_arrecadado <> (SELECT COALESCE(SUM(d.valor), 0) FROM doacao d
                                               WHERE d.id_campanha = v.id_campanha AND d.status = 'confirmada')""")
            return "gravado" if mismatches == 0 else f"falhou: {mismatches} campanha(s) com valor divergente"
        case("banco", "RN7", "Status de campanha inválido", "ck_campanha_status", invalid_status)
        case("banco", "RN8", "Arrecadado = soma das doações confirmadas", "gravado", funding_view)
    finally:
        test_con.rollback()   # desfaz tudo: nenhum dado de teste fica no banco
        test_con.close()
        for module in modules:
            module.engine.dispose()   # fecha o pool de conexões de leitura do projeto
    return pd.DataFrame(rows)

btn_run_tests = pn.widgets.Button(name='▶ Executar testes', button_type='warning', width=200)

def tests_result(run):
    # Executa ao clicar; antes do primeiro clique, mostra apenas a orientação
    if not run:
        return pn.pane.Markdown("Clique em **Executar testes**. Os casos rodam em uma transação desfeita "
                                "no final: nenhum dado é alterado.")
    try:
        df = run_tests()
    except Exception as e:
        return pn.pane.Alert(f'Erro ao executar os testes: {e}', alert_type='danger')
    passed = (df["Resultado"] == "✅").sum()
    summary = pn.pane.Alert(f"{passed} de {len(df)} casos com o resultado esperado. "
                            "Nenhum dado foi alterado (ROLLBACK).",
                            alert_type='success' if passed == len(df) else 'danger')
    table = pn.widgets.Tabulator(df, show_index=False, disabled=True, sizing_mode='stretch_width',
                                 layout='fit_data_stretch', widths={'Cenário': 330, 'Obtido': 420})
    return pn.Column(summary, table, sizing_mode='stretch_width')

def create_tests_view():
    return pn.Column(
        pn.pane.Markdown("### 🧪 Testes dos Projetos e das Regras de Negócio"),
        pn.pane.Markdown("Cada caso preenche os formulários do projeto e chama as funções dele "
                         "(`on_insert`, `on_update`, `on_delete`), como um clique nos botões. O resultado "
                         "é comparado com o esperado: **aceito** (conferido no banco) ou **bloqueado** pela "
                         "regra indicada."),
        btn_run_tests,
        pn.bind(tests_result, btn_run_tests),
        create_back_button(),
        sizing_mode='stretch_width',
        margin=(20, 20, 20, 20)
    )


def go_to_tests():
    main_area.clear()
    main_area.append(create_tests_view())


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
btn_go_tests.on_click(lambda event: go_to_tests())
btn_go_overview.on_click(lambda event: go_to_overview())


# Exibe a Home ao iniciar
go_to_home()


# App principal: título + área dinâmica. .servable() é o objeto publicado pelo `panel serve`
pn.Column(
    pn.pane.Markdown("# 🐾 Sistema de Doações"),
    main_area
).servable()
