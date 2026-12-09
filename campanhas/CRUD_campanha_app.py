# =====================================================================
# Sistema de Doações: CRUD da tabela campanha (versão script do CRUD_campanha_app.ipynb)
#
# Execução (a partir da pasta campanhas/, com o .env configurado):
#   panel serve CRUD_campanha_app.py --autoreload --show
#
# Mantenha este arquivo em sincronia com o CRUD_campanha_app.ipynb: o código é o mesmo,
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
btn_go_crud = pn.widgets.Button(name="📣 Cadastrar e Gerenciar Campanhas", button_type="primary", width=300)
btn_go_charts = pn.widgets.Button(name="📊 Acompanhar Campanhas", button_type="success", width=300)


# Container principal: a navegação troca o conteúdo com clear() + append()
main_area = pn.Column()

def create_home_view():
    home = pn.Column(
        pn.pane.Markdown("## 🏠 Tela Inicial"),
        pn.pane.Markdown("Cadastre as campanhas de arrecadação das instituições parceiras e acompanhe "
                         "quanto cada uma já arrecadou em relação à meta.\n\n"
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

STATUS = ["ativa", "encerrada", "cancelada"]   # RN7: mesmos valores do CHECK do banco

def institution_options():
    # {"Nome (CNPJ)": cnpj}
    df = pd.read_sql_query("SELECT cnpj, nome FROM instituicao ORDER BY nome", engine)
    return {f"{r.nome} ({r.cnpj})": r.cnpj for r in df.itertuples()}

def institution_filter_options():
    # {"Todas": ""} + {nome: cnpj}; "" significa sem filtro
    df = pd.read_sql_query("SELECT cnpj, nome FROM instituicao ORDER BY nome", engine)
    return {"Todas": "", **{r.nome: r.cnpj for r in df.itertuples()}}

# Cada operação tem o seu próprio grupo de widgets (desacoplados).
# As chaves dos grupos de cadastro e atualização são os nomes das colunas da tabela campanha.

def create_query_widgets():
    # Filtros opcionais e combináveis (AND); vazio/0 = sem filtro
    return {
        "id_campanha": pn.widgets.IntInput(name="Nº da campanha (0 = qualquer)", value=0, start=0),
        "titulo": pn.widgets.TextInput(name="Título (ou parte)", placeholder="Ex.: Natal"),
        "instituicao": pn.widgets.Select(name="Instituição", options=institution_filter_options()),
        "status": pn.widgets.Select(name="Status", options={"Todos": "", **{s.capitalize(): s for s in STATUS}}),
    }

def create_insert_widgets():
    return {
        "cnpj": pn.widgets.Select(name="Instituição responsável", options=institution_options()),
        "titulo": pn.widgets.TextInput(name="Título (obrigatório)", placeholder="Ex.: Campanha do Agasalho Animal"),
        "descricao": pn.widgets.TextAreaInput(name="Descrição", placeholder="Objetivo da campanha", height=90),
        "data_inicio": pn.widgets.DatePicker(name="Início", value=date.today(), width=190),
        "data_fim": pn.widgets.DatePicker(name="Fim", width=190),
        "meta_arrecadacao": pn.widgets.FloatInput(name="Meta (R$)", value=1000, start=0),
        "status": pn.widgets.RadioBoxGroup(name="Status", options=STATUS, inline=True),
    }

def create_update_widgets():
    # A instituição não é alterada na atualização: aparece apenas como informação,
    # junto com o resumo da arrecadação (visão vw_campanha_arrecadacao, RN8).
    return {
        "id_campanha": pn.widgets.IntInput(name="Nº da campanha", value=0, start=0),
        "instituicao": pn.pane.Markdown("Instituição: -"),
        "arrecadacao": pn.pane.Markdown("Arrecadado: -"),
        "titulo": pn.widgets.TextInput(name="Título (obrigatório)"),
        "descricao": pn.widgets.TextAreaInput(name="Descrição", height=90),
        "data_inicio": pn.widgets.DatePicker(name="Início", width=190),
        "data_fim": pn.widgets.DatePicker(name="Fim", width=190),
        "meta_arrecadacao": pn.widgets.FloatInput(name="Meta (R$)", value=0, start=0),
        "status": pn.widgets.RadioBoxGroup(name="Status", options=STATUS, inline=True),
        "confirmar": pn.widgets.Checkbox(name="Confirmo a exclusão desta campanha"),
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

# Campanhas com a instituição e a arrecadação. O valor arrecadado é um atributo derivado:
# não é armazenado, vem da visão vw_campanha_arrecadacao (soma das doações confirmadas, RN8).
# cnpj é usado internamente, mas fica oculto na tabela.
CAMPAIGNS_SELECT = """
    SELECT c.id_campanha, c.titulo, i.nome AS instituicao, c.status, c.data_inicio, c.data_fim,
           c.meta_arrecadacao, v.valor_arrecadado, v.percentual_meta, v.qtd_doacoes_confirmadas,
           c.descricao, c.cnpj
      FROM campanha c
      JOIN instituicao i              ON i.cnpj = c.cnpj
      JOIN vw_campanha_arrecadacao v  ON v.id_campanha = c.id_campanha
"""

# Cabeçalhos exibidos ao usuário (coluna -> título)
TABLE_TITLES = {"id_campanha": "Nº", "titulo": "Título", "instituicao": "Instituição", "status": "Status",
                "data_inicio": "Início", "data_fim": "Fim", "meta_arrecadacao": "Meta (R$)",
                "valor_arrecadado": "Arrecadado", "percentual_meta": "% da meta",
                "qtd_doacoes_confirmadas": "Doações"}

# Colunas editáveis direto na tabela e o UPDATE de cada uma (SQL fixo: nada do usuário vira SQL)
EDIT_SQL = {
    "titulo": "UPDATE campanha SET titulo = %s WHERE id_campanha = %s",
    "status": "UPDATE campanha SET status = %s WHERE id_campanha = %s",
    "meta_arrecadacao": "UPDATE campanha SET meta_arrecadacao = %s WHERE id_campanha = %s",
}

def brl(value):
    # 1234.5 -> 'R$ 1.234,50' (formato brasileiro)
    return f'R$ {value:,.2f}'.replace(',', '_').replace('.', ',').replace('_', '.')

def pct(value):
    # 12.5 -> '12,5%'
    return f'{float(value):.1f}%'.replace('.', ',')

def make_alert(message, alert_type='danger'):
    return pn.pane.Alert(message, alert_type=alert_type)

def error_message(e):
    # Exceções do psycopg2 por SQLSTATE -> mensagem para o usuário
    if isinstance(e, errors.CheckViolation):
        return "dados inválidos (meta maior que zero, fim não anterior ao início e status válido)."
    if isinstance(e, errors.ForeignKeyViolation):
        return ("a campanha possui doações registradas e não pode ser excluída (RN6). "
                "Para encerrá-la, altere o status para encerrada ou cancelada.")
    if isinstance(e, errors.NotNullViolation):
        return "preencha os campos obrigatórios."
    return str(e)

def validate(w):
    # Verificações antes do banco; RN2 e RN3 também são garantidas pelos CHECKs
    if not (w["titulo"].value or '').strip():
        return 'Informe o título da campanha.'
    if not w["data_inicio"].value or not w["data_fim"].value:
        return 'Informe as datas de início e de fim.'
    if w["data_fim"].value < w["data_inicio"].value:
        return 'RN3: a data de fim não pode ser anterior à data de início.'
    if not w["meta_arrecadacao"].value or w["meta_arrecadacao"].value <= 0:
        return 'RN2: a meta de arrecadação deve ser maior que zero.'
    return None

def fill_update_form(uw, row):
    # Copia uma campanha (linha do DataFrame) para a aba Atualizar/Excluir
    uw["id_campanha"].value = int(row["id_campanha"])
    uw["instituicao"].object = f"Instituição: **{row['instituicao']}** ({row['cnpj'].strip()})"   # strip(): CHAR(14)
    uw["arrecadacao"].object = (f"Arrecadado: **{brl(float(row['valor_arrecadado']))}** de "
                                f"{brl(float(row['meta_arrecadacao']))} ({pct(row['percentual_meta'])} da meta, "
                                f"{int(row['qtd_doacoes_confirmadas'])} doação(ões) confirmada(s))")
    uw["titulo"].value = row["titulo"]
    uw["descricao"].value = row["descricao"] or ''
    uw["data_inicio"].value = row["data_inicio"]
    uw["data_fim"].value = row["data_fim"]
    uw["meta_arrecadacao"].value = float(row["meta_arrecadacao"])   # NUMERIC chega como Decimal
    uw["status"].value = row["status"]
    uw["confirmar"].value = False

def clear_update_form(uw):
    uw["id_campanha"].value = 0
    uw["instituicao"].object = "Instituição: -"
    uw["arrecadacao"].object = "Arrecadado: -"
    uw["titulo"].value = ''
    uw["descricao"].value = ''
    uw["data_inicio"].value = None
    uw["data_fim"].value = None
    uw["meta_arrecadacao"].value = 0
    uw["confirmar"].value = False

def on_table_edit(event, table, forms):
    # Grava no banco a célula editada (Título, Status ou Meta).
    # Em caso de erro, devolve o valor antigo à célula (patch) e avisa o usuário.
    campaign_id = int(table.value.iloc[event.row]["id_campanha"])
    value = event.value
    if event.column == "meta_arrecadacao":
        value = float(value) if value is not None else None   # numpy.float64 -> float (o psycopg2 não converte tipos numpy)
        if value is None or value <= 0:
            table.patch({event.column: [(event.row, event.old)]})
            pn.state.notifications.error('RN2: a meta de arrecadação deve ser maior que zero.')
            return
    elif event.column == "titulo":
        value = (value or '').strip()
        if not value:
            table.patch({event.column: [(event.row, event.old)]})
            pn.state.notifications.error('O título é obrigatório.')
            return
    try:
        with con.cursor() as cursor:
            cursor.execute(EDIT_SQL[event.column], (value, campaign_id))
        con.commit()
        uw = forms["update"]
        if uw["id_campanha"].value == campaign_id:   # mantém a aba Atualizar coerente com a tabela
            uw[event.column].value = value
        pn.state.notifications.success(f'Campanha nº {campaign_id}: {TABLE_TITLES[event.column]} atualizado.')
    except Exception as e:
        con.rollback()
        table.patch({event.column: [(event.row, event.old)]})
        pn.state.notifications.error(f'Não foi possível atualizar: {error_message(e)}')

def make_table(df, forms):
    # Tabulator: valores no formato brasileiro, % da meta como barra de progresso, paginação local.
    # Período e descrição ficam ocultos (aparecem na aba Atualizar e nos cartões de acompanhamento).
    # Título, Status e Meta são editáveis na própria tabela; as demais colunas não (editor None).
    # Selecionar uma linha carrega a campanha na aba Atualizar/Excluir.
    money = {'type': 'money', 'decimal': ',', 'thousand': '.'}
    table = pn.widgets.Tabulator(
        df, show_index=False, sizing_mode='stretch_width', height=450,
        titles=TABLE_TITLES, hidden_columns=['data_inicio', 'data_fim', 'descricao', 'cnpj'],
        formatters={'meta_arrecadacao': money, 'valor_arrecadado': money,
                    'percentual_meta': {'type': 'progress', 'max': 100, 'legend': True, 'color': '#2ca02c'}},
        editors={'id_campanha': None, 'instituicao': None, 'data_inicio': None, 'data_fim': None,
                 'valor_arrecadado': None, 'percentual_meta': None, 'qtd_doacoes_confirmadas': None,
                 'titulo': {'type': 'input'},
                 'status': {'type': 'list', 'values': STATUS},
                 'meta_arrecadacao': {'type': 'number', 'min': 0.01, 'step': 0.01}},
        widths={'id_campanha': 55, 'titulo': 220, 'instituicao': 190, 'status': 95, 'meta_arrecadacao': 110,
                'valor_arrecadado': 140, 'percentual_meta': 115, 'qtd_doacoes_confirmadas': 95},
        selectable=1, layout='fit_data_stretch', pagination='local', page_size=12
    )
    table.on_edit(lambda event: on_table_edit(event, table, forms))
    table.param.watch(
        lambda event: fill_update_form(forms["update"], table.value.iloc[event.new[0]]) if event.new else None,
        'selection')
    return table

def query_campaigns(forms, conditions=(), params=None):
    # Executa CAMPAIGNS_SELECT com as condições (trechos SQL fixos) unidas por AND.
    # Ordem: ativas primeiro (FALSE < TRUE no ORDER BY), depois pela data de início mais recente.
    sql = CAMPAIGNS_SELECT
    if conditions:
        sql += " WHERE " + " AND ".join(conditions)
    sql += " ORDER BY c.status <> 'ativa', c.data_inicio DESC"
    df = pd.read_sql_query(text(sql), engine, params=params or {})
    return make_table(df, forms)

def on_query(forms):
    # Consulta com filtros opcionais e combináveis: nº, título, instituição e status
    qw = forms["query"]
    try:
        conditions, params = [], {}
        if qw["id_campanha"].value:
            conditions.append("c.id_campanha = :id")
            params["id"] = qw["id_campanha"].value
        title = (qw["titulo"].value or '').strip()
        if title:
            # ILIKE: LIKE sem distinção de maiúsculas (PostgreSQL); os % ficam no parâmetro
            conditions.append("c.titulo ILIKE :title")
            params["title"] = f"%{title}%"
        if qw["instituicao"].value:
            conditions.append("c.cnpj = :cnpj")
            params["cnpj"] = qw["instituicao"].value
        if qw["status"].value:
            conditions.append("c.status = :status")
            params["status"] = qw["status"].value
        table = query_campaigns(forms, conditions, params)
        if table.value.empty:
            return make_alert('Nenhuma campanha encontrada com esses filtros.', 'warning')
        return table
    except Exception as e:
        return make_alert(f'Erro na consulta: {str(e)}')

def on_insert(forms):
    # Cadastra a campanha; o nº é gerado pelo SERIAL e devolvido pelo RETURNING
    iw = forms["insert"]
    error = validate(iw)
    if error:
        return make_alert(error, 'warning')
    try:
        with con.cursor() as cursor:   # o with fecha o cursor ao final
            cursor.execute(
                "INSERT INTO campanha(titulo, descricao, status, data_inicio, data_fim, meta_arrecadacao, cnpj) "
                "VALUES (%s,%s,%s,%s,%s,%s,%s) RETURNING id_campanha",
                (iw["titulo"].value.strip(), iw["descricao"].value.strip() or None, iw["status"].value,
                 iw["data_inicio"].value, iw["data_fim"].value, iw["meta_arrecadacao"].value, iw["cnpj"].value)
            )
            new_id = cursor.fetchone()[0]
        con.commit()
        iw["titulo"].value = ''
        iw["descricao"].value = ''
        pn.state.notifications.success(f'Campanha nº {new_id} cadastrada.')
        return query_campaigns(forms)
    except Exception as e:
        # Após um erro, a transação fica abortada até o rollback
        con.rollback()
        return make_alert(f'Não foi possível inserir: {error_message(e)}')

def on_load(forms):
    # Carrega a campanha pelo nº na aba Atualizar/Excluir e mostra só ela na tabela
    uw = forms["update"]
    table = query_campaigns(forms, ["c.id_campanha = :id"], {"id": uw["id_campanha"].value or 0})
    if table.value.empty:
        return make_alert('Nenhuma campanha com esse número.', 'warning')
    fill_update_form(uw, table.value.iloc[0])
    return table

def on_update(forms):
    # Atualiza título, descrição, período, meta e status pelo nº.
    # Encerrar ou cancelar a campanha faz com que ela deixe de receber doações (RN5).
    uw = forms["update"]
    error = validate(uw)
    if error:
        return make_alert(error, 'warning')
    campaign_id = uw["id_campanha"].value or 0
    try:
        with con.cursor() as cursor:
            cursor.execute(
                "UPDATE campanha SET titulo=%s, descricao=%s, data_inicio=%s, data_fim=%s, "
                "meta_arrecadacao=%s, status=%s WHERE id_campanha=%s",
                (uw["titulo"].value.strip(), uw["descricao"].value.strip() or None, uw["data_inicio"].value,
                 uw["data_fim"].value, uw["meta_arrecadacao"].value, uw["status"].value, campaign_id)
            )
            affected = cursor.rowcount   # linhas afetadas; 0 = nº inexistente
        con.commit()
        if affected == 0:
            return make_alert('Nenhuma campanha com esse número. Use Carregar ou clique em uma linha da tabela.', 'warning')
        pn.state.notifications.success(f'Campanha nº {campaign_id} atualizada.')
        return query_campaigns(forms, ["c.id_campanha = :id"], {"id": campaign_id})
    except Exception as e:
        con.rollback()
        return make_alert(f'Não foi possível atualizar: {error_message(e)}')

def on_delete(forms):
    # Exclui pelo nº, após a confirmação. Campanha com doações: a FK doacao.id_campanha
    # (ON DELETE RESTRICT) bloqueia a exclusão (RN6) e preserva o histórico de doações.
    uw = forms["update"]
    if not uw["confirmar"].value:
        return make_alert('Marque a confirmação para excluir a campanha.', 'warning')
    campaign_id = uw["id_campanha"].value or 0
    try:
        with con.cursor() as cursor:
            cursor.execute("DELETE FROM campanha WHERE id_campanha = %s", (campaign_id,))   # (id,): tupla de 1 elemento
            affected = cursor.rowcount
        con.commit()
        if affected == 0:
            return make_alert('Nenhuma campanha com esse número.', 'warning')
        pn.state.notifications.success(f'Campanha nº {campaign_id} excluída.')
        clear_update_form(uw)
        return query_campaigns(forms)
    except Exception as e:
        con.rollback()
        uw["confirmar"].value = False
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
    return query_campaigns(forms)   # primeira exibição: todas as campanhas


# pn.bind reexecuta table_creator quando o valor de um botão muda (clique).
# forms é um dict comum: entra como argumento fixo e não dispara a função.
forms = {
    "query": create_query_widgets(),
    "insert": create_insert_widgets(),
    "update": create_update_widgets(),
}

def refresh_options(forms):
    # Relê do banco as listas de instituições (filtro da consulta e cadastro).
    # Sem isso, as listas ficam com os dados do momento em que o app foi iniciado.
    # O valor escolhido é mantido se ainda existir; senão, volta para a primeira opção.
    lists = [
        (forms["query"]["instituicao"], institution_filter_options()),
        (forms["insert"]["cnpj"], institution_options()),
    ]
    for widget, options in lists:
        current = widget.value
        widget.options = options
        widget.value = current if current in options.values() else next(iter(options.values()), None)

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
            qw["id_campanha"], qw["titulo"], qw["instituicao"], qw["status"],
            pn.pane.Markdown("Os filtros são opcionais e podem ser combinados. Sem filtros, lista todas."),
            btn_query)),
        ("➕ Cadastrar", pn.Column(
            iw["cnpj"], iw["titulo"], iw["descricao"],
            pn.Row(iw["data_inicio"], iw["data_fim"]),
            iw["meta_arrecadacao"], iw["status"],
            pn.pane.Markdown("A meta deve ser maior que zero (RN2) e o fim não pode ser anterior "
                             "ao início (RN3)."),
            btn_insert)),
        ("✏️ Atualizar / Excluir", pn.Column(
            pn.Row(uw["id_campanha"], btn_load, align='end'),
            uw["instituicao"], uw["arrecadacao"],
            uw["titulo"], uw["descricao"],
            pn.Row(uw["data_inicio"], uw["data_fim"]),
            uw["meta_arrecadacao"], uw["status"],
            pn.pane.Markdown("Informe o nº e clique em Carregar, ou clique em uma linha da tabela. "
                             "Campanhas com doações não podem ser excluídas (RN6): "
                             "altere o status para encerrada ou cancelada."),
            pn.Row(btn_update, btn_delete),
            uw["confirmar"])),
    )
    crud_layout = pn.Row(
        pn.Column(
            pn.pane.Markdown("### 📣 Cadastro de Campanhas"),
            tabs,
            pn.Spacer(height=10),
            create_back_button(),
            width=440,   # largura fixa: o restante fica para a tabela
            margin=(20, 20, 20, 20)
        ),
        pn.Column(
            pn.pane.Markdown("Título, Status e Meta podem ser editados direto na tabela: "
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


# Tela de Acompanhamento
# plt.close(fig) libera a figura do pyplot (o Panel mantém a referência), evitando acúmulo de memória.

STATUS_COLORS = {'ativa': '#1f77b4', 'encerrada': '#7f7f7f', 'cancelada': '#d62728'}

def campaign_cards():
    # Um cartão por campanha com instituição, período, status e barra de progresso da meta (RN8).
    # Ativas primeiro; a barra é limitada a 100%, mas o texto mostra o percentual real.
    df = pd.read_sql_query(
        "SELECT v.id_campanha, v.titulo, v.instituicao, v.status, v.meta_arrecadacao, "
        "       v.valor_arrecadado, v.percentual_meta, c.data_inicio, c.data_fim "
        "FROM vw_campanha_arrecadacao v JOIN campanha c ON c.id_campanha = v.id_campanha "
        "ORDER BY v.status <> 'ativa', v.percentual_meta DESC", engine)
    cards = []
    for r in df.itertuples():
        percent = float(r.percentual_meta)
        cards.append(pn.Column(
            pn.pane.Markdown(f"**{r.id_campanha} - {r.titulo}**\n\n"
                             f"{r.instituicao}\n\n"
                             f"<span style='color:{STATUS_COLORS[r.status]}'>● {r.status.capitalize()}</span> · "
                             f"{r.data_inicio:%d/%m/%Y} a {r.data_fim:%d/%m/%Y}\n\n"
                             f"Arrecadado: **{brl(float(r.valor_arrecadado))}** de {brl(float(r.meta_arrecadacao))} "
                             f"({pct(r.percentual_meta)})", margin=(0, 5)),
            pn.indicators.Progress(value=int(min(percent, 100)), max=100, width=300, height=14,
                                   bar_color='success' if percent >= 100 else 'primary'),
            width=330, styles={'border': '1px solid #ddd', 'border-radius': '6px', 'padding': '6px'},
            margin=(5, 5)
        ))
    return pn.FlexBox(*cards)

def chart_campaigns_by_status():
    # Quantidade de campanhas e meta total por status (RN7)
    df = pd.read_sql_query(
        "SELECT status, COUNT(*) AS qty FROM campanha GROUP BY status ORDER BY qty DESC", engine)
    fig, ax = plt.subplots(figsize=(8, 3))
    ax.bar(df["status"].str.capitalize(), df["qty"], color=[STATUS_COLORS[s] for s in df["status"]])
    for x, qty in enumerate(df["qty"]):
        ax.text(x, qty, str(qty), ha='center', va='bottom', fontsize=9)
    ax.set_ylim(0, df["qty"].max() * 1.2)   # espaço para os rótulos
    ax.set_title("Campanhas por status")
    ax.set_ylabel("Quantidade")
    plt.close(fig)
    return pn.pane.Matplotlib(fig, tight=True, sizing_mode='stretch_width')


# As funções são passadas sem (): o Panel as executa ao exibir a tela, com os dados atuais
def create_charts_view():
    charts_layout = pn.Column(
        pn.pane.Markdown("### 📊 Acompanhamento das Campanhas"),
        campaign_cards,
        chart_campaigns_by_status,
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
