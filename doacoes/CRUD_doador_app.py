# =====================================================================
# Sistema de Doações: CRUD da tabela doacao (versão script do CRUD_doador_app.ipynb)
#
# Execução (a partir da pasta doacoes/, com o .env configurado):
#   panel serve CRUD_doador_app.py --autoreload --show
#
# Mantenha este arquivo em sincronia com o CRUD_doador_app.ipynb: o código é o mesmo,
# sem a célula de pré-visualização (df.head()), que só tem efeito no Jupyter.
# =====================================================================

# Bibliotecas
import os
from datetime import date               # data padrão do formulário
from dotenv import load_dotenv          # leitura do arquivo .env

import pandas as pd
import psycopg2 as pg
from psycopg2 import errors              # exceções por código SQLSTATE
import sqlalchemy
from sqlalchemy import text             # text(): SQL com parâmetros nomeados
import panel as pn
import matplotlib.pyplot as plt


# Carrega as variáveis do .env no ambiente do processo
load_dotenv()


# Credenciais do banco; DB_PORT usa 5432 (porta padrão do PostgreSQL) se não estiver definida
DB_HOST = os.getenv('DB_HOST')
DB_NAME = os.getenv('DB_NAME')
DB_USER = os.getenv('DB_USER')
DB_PASS = os.getenv('DB_PASS')
DB_PORT = os.getenv('DB_PORT', '5432')


# Conexão psycopg2 para escritas. A transação é aberta no primeiro comando
# e só é gravada com commit(); rollback() a desfaz.
con = pg.connect(host=DB_HOST, port=DB_PORT, dbname=DB_NAME, user=DB_USER, password=DB_PASS)


# Engine SQLAlchemy para leituras com pandas (mantém um pool de conexões)
cnx = f'postgresql://{DB_USER}:{DB_PASS}@{DB_HOST}:{DB_PORT}/{DB_NAME}'

engine = sqlalchemy.create_engine(cnx)


# Recursos do Panel: 'tabulator' (tabela interativa) e notificações
pn.extension('tabulator', notifications=True)


# Botões da Home (os cliques são ligados na célula de navegação, ao final)
btn_go_crud = pn.widgets.Button(name="📋 Registrar e Gerenciar Doações", button_type="primary", width=300)
btn_go_charts = pn.widgets.Button(name="📊 Acompanhar Campanhas", button_type="success", width=300)


# Container principal: a navegação troca o conteúdo com clear() + append()
main_area = pn.Column()

def create_home_view():
    home = pn.Column(
        pn.pane.Markdown("## 🏠 Tela Inicial"),
        pn.pane.Markdown("Registre doações para as campanhas das instituições parceiras e acompanhe "
                         "quanto cada campanha já arrecadou em relação à meta.\n\n"
                         "Escolha uma opção abaixo:"),
        pn.Spacer(height=20),
        btn_go_crud,
        btn_go_charts,
        align="center",
        sizing_mode="stretch_width",
        margin=(50,50,50,50)
    )
    return home


# Navegação: volta para a Home
def go_to_home():
    main_area.clear()
    main_area.append(create_home_view())


# Novo botão de voltar por tela; on_click recebe a função chamada no clique (e = evento)
def create_back_button():
    back_button = pn.widgets.Button(name='⬅ Voltar para Home', button_type='default')
    back_button.on_click(lambda e: go_to_home())
    return back_button


# Opções das listas de seleção (rótulo exibido -> valor gravado/filtrado)

def donor_options():
    # {"Nome (CPF)": cpf}
    df = pd.read_sql_query("SELECT cpf, nome FROM doador ORDER BY nome", engine)
    return {f"{r.nome} ({r.cpf})": r.cpf for r in df.itertuples()}

def campaign_options():
    # {"id - título [status, início a fim]": id}. Ativas primeiro (FALSE < TRUE no ORDER BY);
    # as demais continuam visíveis, e a RN5 bloqueia a doação.
    df = pd.read_sql_query(
        "SELECT id_campanha, titulo, status, data_inicio, data_fim FROM campanha "
        "ORDER BY status <> 'ativa', id_campanha", engine)
    return {f"{r.id_campanha} - {r.titulo} [{r.status}, {r.data_inicio:%d/%m/%Y} a {r.data_fim:%d/%m/%Y}]": r.id_campanha
            for r in df.itertuples()}

def institution_options():
    # {"Todas": ""} + {nome: cnpj}; "" significa sem filtro
    df = pd.read_sql_query("SELECT cnpj, nome FROM instituicao ORDER BY nome", engine)
    return {"Todas": "", **{r.nome: r.cnpj for r in df.itertuples()}}

STATUS = ["pendente", "confirmada", "cancelada"]

# Cada operação tem o seu próprio grupo de widgets (desacoplados).
# As chaves dos grupos de cadastro e atualização são os nomes das colunas da tabela doacao.

def create_query_widgets():
    # Filtros opcionais e combináveis (AND); vazio/0 = sem filtro
    return {
        "id_doacao": pn.widgets.IntInput(name="Nº da doação (0 = qualquer)", value=0, start=0),
        "doador": pn.widgets.TextInput(name="Nome do doador (ou parte)", placeholder="Ex.: Silva"),
        "instituicao": pn.widgets.Select(name="Instituição", options=institution_options()),
    }

def create_insert_widgets():
    return {
        "cpf": pn.widgets.Select(name="Doador", options=donor_options()),
        "id_campanha": pn.widgets.Select(name="Campanha", options=campaign_options()),
        "data": pn.widgets.DatePicker(name="Data da doação", value=date.today()),
        "valor": pn.widgets.FloatInput(name="Valor (R$)", value=50, start=0),
        "status": pn.widgets.RadioBoxGroup(name="Status", options=STATUS, inline=True),
        "mensagem": pn.widgets.TextInput(name="Mensagem", placeholder="Mensagem opcional do doador"),
    }

def create_update_widgets():
    # O doador não é alterado na atualização: aparece apenas como informação
    return {
        "id_doacao": pn.widgets.IntInput(name="Nº da doação", value=0, start=0),
        "doador": pn.pane.Markdown("Doador: -"),
        "id_campanha": pn.widgets.Select(name="Campanha", options=campaign_options()),
        "data": pn.widgets.DatePicker(name="Data da doação"),
        "valor": pn.widgets.FloatInput(name="Valor (R$)", value=0, start=0),
        "status": pn.widgets.RadioBoxGroup(name="Status", options=STATUS, inline=True),
        "mensagem": pn.widgets.TextInput(name="Mensagem"),
    }


# Botões das operações (cada aba tem os seus)
btn_query = pn.widgets.Button(name='Consultar', button_type='primary')
btn_insert = pn.widgets.Button(name='Inserir', button_type='success')
btn_load = pn.widgets.Button(name='Carregar', button_type='primary')
btn_update = pn.widgets.Button(name='Atualizar', button_type='warning')
btn_delete = pn.widgets.Button(name='Excluir', button_type='danger')


# Operações CRUD
# Todo valor do usuário é enviado como parâmetro (%s no psycopg2, :nome no SQLAlchemy),
# separado do texto SQL. Isso impede SQL injection.

# Doações com doador, campanha e instituição (JOINs pelas FKs).
# cpf e id_campanha são usados internamente, mas ficam ocultos na tabela.
DONATIONS_SELECT = """
    SELECT d.id_doacao, d.data, dr.nome AS doador, c.titulo AS campanha, i.nome AS instituicao,
           d.valor, d.status, d.mensagem, d.cpf, d.id_campanha
      FROM doacao d
      JOIN doador dr      ON dr.cpf = d.cpf
      JOIN campanha c     ON c.id_campanha = d.id_campanha
      JOIN instituicao i  ON i.cnpj = c.cnpj
"""

# Cabeçalhos exibidos ao usuário (coluna -> título)
TABLE_TITLES = {"id_doacao": "Nº", "data": "Data", "doador": "Doador", "campanha": "Campanha",
                "instituicao": "Instituição", "valor": "Valor (R$)", "status": "Status", "mensagem": "Mensagem"}

# Colunas editáveis direto na tabela e o UPDATE de cada uma (SQL fixo: nada do usuário vira SQL)
EDIT_SQL = {
    "valor": "UPDATE doacao SET valor = %s WHERE id_doacao = %s",
    "status": "UPDATE doacao SET status = %s WHERE id_doacao = %s",
    "mensagem": "UPDATE doacao SET mensagem = %s WHERE id_doacao = %s",
}

def make_alert(message, alert_type='danger'):
    return pn.pane.Alert(message, alert_type=alert_type)

def error_message(e):
    # Exceções do psycopg2 por SQLSTATE -> mensagem para o usuário
    if isinstance(e, errors.CheckViolation):
        return "valor inválido (o valor deve ser maior que zero e o status, válido)."
    if isinstance(e, errors.ForeignKeyViolation):
        return "doador ou campanha não encontrados."
    return str(e)

def check_rn5(cursor, campaign_id, donation_date):
    """
    RN5: a campanha só recebe doações se estiver ativa e se a data da doação
    estiver entre data_inicio e data_fim.

    A regra compara a doação com outra tabela (campanha), o que um CHECK não faz;
    por isso é verificada aqui, antes do INSERT/UPDATE.
    Retorna None se a doação é permitida, ou a mensagem de erro.
    """
    cursor.execute(
        "SELECT COUNT(*) FROM campanha "
        "WHERE id_campanha = %s AND status = 'ativa' "
        "AND %s BETWEEN data_inicio AND data_fim",
        (campaign_id, donation_date)
    )
    if cursor.fetchone()[0] > 0:
        return None

    # Não permitida: busca status e período para informar o motivo
    cursor.execute("SELECT status, data_inicio, data_fim FROM campanha WHERE id_campanha = %s",
                   (campaign_id,))
    status, start, end = cursor.fetchone()
    if status != 'ativa':
        return f"RN5: a campanha {campaign_id} não está ativa (status: {status})."
    return (f"RN5: a data da doação ({donation_date:%d/%m/%Y}) está fora do período da campanha "
            f"{campaign_id} ({start:%d/%m/%Y} a {end:%d/%m/%Y}).")

def fill_update_form(uw, row):
    # Copia uma doação (linha do DataFrame) para a aba Atualizar/Excluir
    uw["id_doacao"].value = int(row["id_doacao"])
    uw["doador"].object = f"Doador: **{row['doador']}** ({row['cpf'].strip()})"   # strip(): CHAR(11)
    uw["id_campanha"].value = int(row["id_campanha"])
    uw["data"].value = row["data"]
    uw["valor"].value = float(row["valor"])   # NUMERIC chega como Decimal
    uw["status"].value = row["status"]
    uw["mensagem"].value = row["mensagem"] or ''

def clear_update_form(uw):
    uw["id_doacao"].value = 0
    uw["doador"].object = "Doador: -"
    uw["data"].value = None
    uw["valor"].value = 0
    uw["mensagem"].value = ''

def on_table_edit(event, table, forms):
    # Grava no banco a célula editada (Valor, Status ou Mensagem).
    # Em caso de erro, devolve o valor antigo à célula (patch) e avisa o usuário.
    donation_id = int(table.value.iloc[event.row]["id_doacao"])
    value = event.value
    if event.column == "valor":
        value = float(value) if value is not None else None   # numpy.float64 -> float (o psycopg2 não converte tipos numpy)
    elif event.column == "mensagem":
        value = (value or '').strip() or None
    if event.column == "valor" and (value is None or value <= 0):
        table.patch({event.column: [(event.row, event.old)]})
        pn.state.notifications.error('RN1: o valor da doação deve ser maior que zero.')
        return
    try:
        with con.cursor() as cursor:
            cursor.execute(EDIT_SQL[event.column], (value, donation_id))
        con.commit()
        uw = forms["update"]
        if uw["id_doacao"].value == donation_id:   # mantém a aba Atualizar coerente com a tabela
            uw[event.column].value = value if value is not None else ''
        pn.state.notifications.success(f'Doação nº {donation_id}: {TABLE_TITLES[event.column]} atualizado.')
    except Exception as e:
        con.rollback()
        table.patch({event.column: [(event.row, event.old)]})
        pn.state.notifications.error(f'Não foi possível atualizar: {error_message(e)}')

def make_table(df, forms):
    # Tabulator: colunas técnicas ocultas, valor no formato brasileiro, paginação local.
    # Valor, Status e Mensagem são editáveis na própria tabela; as demais colunas não (editor None).
    # Selecionar uma linha carrega a doação na aba Atualizar/Excluir.
    table = pn.widgets.Tabulator(
        df, show_index=False, sizing_mode='stretch_width', height=450,
        titles=TABLE_TITLES, hidden_columns=['cpf', 'id_campanha'],
        formatters={'valor': {'type': 'money', 'decimal': ',', 'thousand': '.'}},
        editors={'id_doacao': None, 'data': None, 'doador': None, 'campanha': None, 'instituicao': None,
                 'valor': {'type': 'number', 'min': 0.01, 'step': 0.01},
                 'status': {'type': 'list', 'values': STATUS},
                 'mensagem': {'type': 'input'}},
        widths={'id_doacao': 50, 'data': 100, 'doador': 150, 'campanha': 210, 'instituicao': 190,
                'valor': 110, 'status': 100},
        selectable=1, layout='fit_data_stretch', pagination='local', page_size=12
    )
    table.on_edit(lambda event: on_table_edit(event, table, forms))
    table.param.watch(
        lambda event: fill_update_form(forms["update"], table.value.iloc[event.new[0]]) if event.new else None,
        'selection')
    return table

def query_donations(forms, conditions=(), params=None):
    # Executa DONATIONS_SELECT com as condições (trechos SQL fixos) unidas por AND
    sql = DONATIONS_SELECT
    if conditions:
        sql += " WHERE " + " AND ".join(conditions)
    sql += " ORDER BY d.id_doacao DESC"
    df = pd.read_sql_query(text(sql), engine, params=params or {})
    return make_table(df, forms)

def on_query(forms):
    # Consulta com filtros opcionais e combináveis: nº, nome do doador e instituição
    qw = forms["query"]
    try:
        conditions, params = [], {}
        if qw["id_doacao"].value:
            conditions.append("d.id_doacao = :id")
            params["id"] = qw["id_doacao"].value
        name = (qw["doador"].value or '').strip()
        if name:
            # ILIKE: LIKE sem distinção de maiúsculas (PostgreSQL); os % ficam no parâmetro
            conditions.append("dr.nome ILIKE :name")
            params["name"] = f"%{name}%"
        if qw["instituicao"].value:
            conditions.append("c.cnpj = :cnpj")
            params["cnpj"] = qw["instituicao"].value
        table = query_donations(forms, conditions, params)
        if table.value.empty:
            return make_alert('Nenhuma doação encontrada com esses filtros.', 'warning')
        return table
    except Exception as e:
        return make_alert(f'Erro na consulta: {str(e)}')

def validate(w):
    # Verificações antes do banco; RN1 também é garantida pelo CHECK (valor > 0)
    if not w["data"].value:
        return 'Informe a data da doação.'
    if not w["valor"].value or w["valor"].value <= 0:
        return 'RN1: o valor da doação deve ser maior que zero.'
    return None

def on_insert(forms):
    # Cadastra a doação após verificar a RN5; consulta e INSERT na mesma transação
    iw = forms["insert"]
    error = validate(iw)
    if error:
        return make_alert(error, 'warning')
    try:
        cursor = con.cursor()
        error = check_rn5(cursor, iw["id_campanha"].value, iw["data"].value)
        if error:
            con.rollback()   # encerra a transação aberta pela consulta da RN5
            cursor.close()
            return make_alert(f'Não foi possível inserir: {error}')

        cursor.execute(
            "INSERT INTO doacao(data, valor, status, mensagem, cpf, id_campanha) "
            "VALUES (%s,%s,%s,%s,%s,%s) RETURNING id_doacao",
            (iw["data"].value, iw["valor"].value, iw["status"].value,
             iw["mensagem"].value.strip() or None, iw["cpf"].value, iw["id_campanha"].value)
        )
        new_id = cursor.fetchone()[0]   # RETURNING devolve o id gerado pelo SERIAL
        con.commit()
        cursor.close()
        iw["mensagem"].value = ''
        pn.state.notifications.success(f'Doação nº {new_id} registrada.')
        return query_donations(forms)
    except Exception as e:
        con.rollback()
        cursor.close()
        return make_alert(f'Não foi possível inserir: {error_message(e)}')

def on_load(forms):
    # Carrega a doação pelo nº na aba Atualizar/Excluir e mostra só ela na tabela
    uw = forms["update"]
    table = query_donations(forms, ["d.id_doacao = :id"], {"id": uw["id_doacao"].value or 0})
    if table.value.empty:
        return make_alert('Nenhuma doação com esse número.', 'warning')
    fill_update_form(uw, table.value.iloc[0])
    return table

def on_update(forms):
    # Atualiza campanha, data, valor, status e mensagem pelo nº. A RN5 só é reverificada
    # se a campanha ou a data mudarem; alterar apenas valor, status ou mensagem é permitido.
    uw = forms["update"]
    error = validate(uw)
    if error:
        return make_alert(error, 'warning')
    try:
        cursor = con.cursor()
        donation_id = uw["id_doacao"].value or 0
        cursor.execute("SELECT id_campanha, data FROM doacao WHERE id_doacao = %s", (donation_id,))
        current = cursor.fetchone()   # (id_campanha, data) gravados, ou None
        if current is None:
            con.rollback()
            cursor.close()
            return make_alert('Nenhuma doação com esse número. Use Carregar ou clique em uma linha da tabela.', 'warning')

        if (uw["id_campanha"].value, uw["data"].value) != current:
            error = check_rn5(cursor, uw["id_campanha"].value, uw["data"].value)
            if error:
                con.rollback()
                cursor.close()
                return make_alert(f'Não foi possível atualizar: {error}')

        cursor.execute(
            "UPDATE doacao SET id_campanha=%s, data=%s, valor=%s, status=%s, mensagem=%s "
            "WHERE id_doacao=%s",
            (uw["id_campanha"].value, uw["data"].value, uw["valor"].value, uw["status"].value,
             uw["mensagem"].value.strip() or None, donation_id)
        )
        con.commit()
        cursor.close()
        pn.state.notifications.success(f'Doação nº {donation_id} atualizada.')
        return query_donations(forms, ["d.id_doacao = :id"], {"id": donation_id})
    except Exception as e:
        con.rollback()
        cursor.close()
        return make_alert(f'Não foi possível atualizar: {error_message(e)}')

def on_delete(forms):
    # Exclui pelo nº; rowcount = 0 indica nº inexistente
    uw = forms["update"]
    try:
        cursor = con.cursor()
        cursor.execute("DELETE FROM doacao WHERE id_doacao=%s", (uw["id_doacao"].value or 0,))
        deleted = cursor.rowcount
        con.commit()
        cursor.close()
        if deleted == 0:
            return make_alert('Nenhuma doação com esse número.', 'warning')
        pn.state.notifications.success(f'Doação nº {uw["id_doacao"].value} excluída.')
        clear_update_form(uw)
        return query_donations(forms)
    except Exception as e:
        con.rollback()
        cursor.close()
        return make_alert(f'Não foi possível excluir: {error_message(e)}')


def table_creator(query, insert, load, update, delete, forms):
    # O botão clicado chega como True; a ordem segue a do pn.bind
    if query:
        refresh_options(forms)
        return on_query(forms)
    if insert: return on_insert(forms)
    if load: return on_load(forms)
    if update: return on_update(forms)
    if delete: return on_delete(forms)
    return query_donations(forms)   # primeira exibição: todas as doações


# pn.bind reexecuta table_creator quando o valor de um botão muda (clique).
# forms é um dict comum: entra como argumento fixo e não dispara a função.
forms = {
    "query": create_query_widgets(),
    "insert": create_insert_widgets(),
    "update": create_update_widgets(),
}

def refresh_options(forms):
    # Relê do banco as opções das listas (instituições, doadores e campanhas).
    # Sem isso, as listas ficam com os dados do momento em que o app foi iniciado.
    # O valor escolhido é mantido se ainda existir; senão, volta para a primeira opção.
    lists = [
        (forms["query"]["instituicao"], institution_options()),
        (forms["insert"]["cpf"], donor_options()),
        (forms["insert"]["id_campanha"], campaign_options()),
        (forms["update"]["id_campanha"], campaign_options()),
    ]
    for widget, options in lists:
        current = widget.value
        widget.options = options
        widget.value = current if current in options.values() else next(iter(options.values()))

def create_interactive_table():
    return pn.bind(
        table_creator,
        btn_query,
        btn_insert,
        btn_load,
        btn_update,
        btn_delete,
        forms
    )


# Tela de CRUD: abas de operação à esquerda, tabela interativa à direita
def create_crud_view(forms):
    qw, iw, uw = forms["query"], forms["insert"], forms["update"]
    tabs = pn.Tabs(
        ("🔍 Consultar", pn.Column(
            qw["id_doacao"], qw["doador"], qw["instituicao"],
            pn.pane.Markdown("Os filtros são opcionais e podem ser combinados. Sem filtros, lista todas."),
            btn_query)),
        ("➕ Cadastrar", pn.Column(
            iw["cpf"], iw["id_campanha"], iw["data"], iw["valor"], iw["status"], iw["mensagem"],
            pn.pane.Markdown("A doação só é aceita se a campanha estiver ativa e a data "
                             "estiver dentro do período da campanha (RN5)."),
            btn_insert)),
        ("✏️ Atualizar / Excluir", pn.Column(
            pn.Row(uw["id_doacao"], btn_load, align='end'),
            uw["doador"], uw["id_campanha"], uw["data"], uw["valor"], uw["status"], uw["mensagem"],
            pn.pane.Markdown("Informe o nº e clique em Carregar, ou clique em uma linha da tabela. "
                             "Mudar a campanha ou a data passa de novo pela RN5."),
            pn.Row(btn_update, btn_delete))),
    )
    crud_layout = pn.Row(
        pn.Column(
            pn.pane.Markdown("### 📋 Registro de Doações"),
            tabs,
            pn.Spacer(height=10),
            create_back_button(),
            width=440,   # largura fixa: o restante fica para a tabela
            margin=(20, 20, 20, 20)
        ),
        pn.Column(
            pn.pane.Markdown("Valor, Status e Mensagem podem ser editados direto na tabela: "
                             "clique na célula, altere e tecle Enter."),
            create_interactive_table(),
            sizing_mode='stretch_both'
        )
    )

    return crud_layout


def go_to_crud():
    refresh_options(forms)   # listas sempre atualizadas ao abrir a tela
    main_area.clear()
    main_area.append(create_crud_view(forms))


# Tela de Gráficos
# plt.close(fig) libera a figura do pyplot (o Panel mantém a referência), evitando acúmulo de memória.

STATUS_COLORS = {'ativa': '#1f77b4', 'encerrada': '#7f7f7f', 'cancelada': '#d62728',
                 'pendente': '#ff7f0e', 'confirmada': '#2ca02c'}

def chart_campaign_funding():
    # RN8: percentual da meta atingido por campanha (só doações confirmadas), cor pelo status.
    # O percentual permite comparar campanhas com metas muito diferentes.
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
    ax.legend(handles=[plt.Rectangle((0, 0), 1, 1, color=STATUS_COLORS[s]) for s in ('ativa', 'encerrada', 'cancelada')],
              labels=['Ativa', 'Encerrada', 'Cancelada'], loc='lower right')
    plt.close(fig)
    return pn.pane.Matplotlib(fig, tight=True, sizing_mode='stretch_width')

def chart_donations_by_status():
    # Total em R$ por status da doação
    df = pd.read_sql_query(
        "SELECT status, SUM(valor) AS total FROM doacao GROUP BY status ORDER BY total DESC", engine)
    fig, ax = plt.subplots(figsize=(8, 3.5))
    ax.bar(df["status"].str.capitalize(), df["total"], color=[STATUS_COLORS[s] for s in df["status"]])
    for x, total in enumerate(df["total"]):
        ax.text(x, total, f'R$ {total:,.2f}'.replace(',', '_').replace('.', ',').replace('_', '.'),
                ha='center', va='bottom', fontsize=9)
    ax.set_ylim(0, df["total"].max() * 1.15)   # espaço para os rótulos
    ax.set_title("Valor total das doações por status")
    ax.set_ylabel("R$")
    plt.close(fig)
    return pn.pane.Matplotlib(fig, tight=True, sizing_mode='stretch_width')


# As funções de gráfico são passadas sem (): o Panel as executa ao exibir a tela
def create_charts_view():
    charts_layout = pn.Column(
        pn.pane.Markdown("### 📊 Acompanhamento das Campanhas"),
        chart_campaign_funding,
        chart_donations_by_status,
        create_back_button(),
        sizing_mode='stretch_width',
        margin=(20,20,20,20)
    )

    return charts_layout


def go_to_charts():
    main_area.clear()
    main_area.append(create_charts_view())


# Liga os botões da Home às funções de navegação
btn_go_crud.on_click(lambda event: go_to_crud())
btn_go_charts.on_click(lambda event: go_to_charts())


# Exibe a Home ao iniciar
go_to_home()


# App principal: título + área dinâmica.
# .servable() publica o app quando este arquivo é executado diretamente: no `panel serve`
# o módulo se chama 'bokeh_app_...' e no Jupyter, '__main__'. Quando a aplicação geral (geral/)
# carrega este arquivo, o app não é publicado de novo: ela exibe apenas o main_area.
app = pn.Column(
    pn.pane.Markdown("# 🐾 Sistema de Doações"),
    main_area
)
if __name__ == '__main__' or __name__.startswith('bokeh_app'):
    app.servable()
app   # no Jupyter, exibe o app como saída da célula
