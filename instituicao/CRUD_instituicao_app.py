# =====================================================================
# Sistema de Doações: CRUD da tabela instituicao (versão script do CRUD_instituicao_app.ipynb)
#
# Execução (a partir da pasta instituicao/, com o .env configurado):
#   panel serve CRUD_instituicao_app.py --autoreload --show
#
# Mantenha este arquivo em sincronia com o CRUD_instituicao_app.ipynb: o código é o mesmo,
# sem a célula de pré-visualização (df.head()), que só tem efeito no Jupyter.
# =====================================================================

# Bibliotecas
import os
import re                               # expressões regulares: limpeza de CNPJ e CEP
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
btn_go_crud = pn.widgets.Button(name="🏛️ Cadastrar e Gerenciar Instituições", button_type="primary", width=300)
btn_go_charts = pn.widgets.Button(name="📊 Acompanhar Instituições", button_type="success", width=300)


# Container principal: a navegação troca o conteúdo com clear() + append()
main_area = pn.Column()

def create_home_view():
    home = pn.Column(
        pn.pane.Markdown("## 🏠 Tela Inicial"),
        pn.pane.Markdown("Cadastre as instituições parceiras, responsáveis pelas campanhas de doação, "
                         "e acompanhe as campanhas e a arrecadação de cada uma.\n\n"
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


# Opções das listas de seleção

# Opções de UF; '' representa "não informado" e é gravado como NULL
STATES = ['', 'AC', 'AL', 'AP', 'AM', 'BA', 'CE', 'DF', 'ES', 'GO', 'MA', 'MT', 'MS', 'MG', 'PA',
          'PB', 'PR', 'PE', 'PI', 'RJ', 'RN', 'RS', 'RO', 'RR', 'SC', 'SP', 'SE', 'TO']

def city_options():
    # {"Todas": ""} + {cidade: cidade}; "" significa sem filtro
    df = pd.read_sql_query(
        "SELECT DISTINCT end_cidade FROM instituicao WHERE end_cidade IS NOT NULL ORDER BY end_cidade", engine)
    return {"Todas": "", **{c: c for c in df["end_cidade"]}}

# Cada operação tem o seu próprio grupo de widgets (desacoplados).
# As chaves dos grupos de cadastro e atualização são os nomes das colunas da tabela instituicao,
# o que permite usar o dicionário lido do formulário direto nos parâmetros do SQL.

def create_data_widgets():
    # Campos comuns ao cadastro e à atualização (todas as colunas, exceto o CNPJ)
    return {
        "nome": pn.widgets.TextInput(name="Nome (obrigatório)", placeholder="Nome da instituição"),
        "data_cadastro": pn.widgets.DatePicker(name="Data de cadastro (obrigatório)", value=date.today()),
        "email": pn.widgets.TextInput(name="E-mail (obrigatório)", placeholder="contato@example.org"),
        "telefone": pn.widgets.TextInput(name="Telefone", placeholder="(85) 3333-3333"),
        "end_rua": pn.widgets.TextInput(name="Rua"),
        "end_numero": pn.widgets.TextInput(name="Número", width=120),
        "end_complemento": pn.widgets.TextInput(name="Complemento"),
        "end_bairro": pn.widgets.TextInput(name="Bairro"),
        "end_cidade": pn.widgets.TextInput(name="Cidade"),
        "end_estado": pn.widgets.Select(name="UF", options=STATES, width=80),
        "end_cep": pn.widgets.TextInput(name="CEP", placeholder="00000-000", width=140),
    }

def create_query_widgets():
    # Filtros opcionais e combináveis (AND); vazio = sem filtro
    return {
        "cnpj": pn.widgets.TextInput(name="CNPJ (completo ou parte)", placeholder="Somente números ou 00.000.000/0000-00"),
        "nome": pn.widgets.TextInput(name="Nome da instituição (ou parte)", placeholder="Ex.: Patinhas"),
        "cidade": pn.widgets.Select(name="Cidade", options=city_options()),
    }

def create_insert_widgets():
    return {
        "cnpj": pn.widgets.TextInput(name="CNPJ (obrigatório)", placeholder="Somente números ou 00.000.000/0000-00"),
        **create_data_widgets(),
    }

def create_update_widgets():
    # O CNPJ (PK) identifica a instituição e não é alterado na atualização.
    # "campanhas" é apenas informativo: resumo das campanhas da instituição.
    return {
        "cnpj": pn.widgets.TextInput(name="CNPJ", placeholder="Somente números"),
        "campanhas": pn.pane.Markdown("Campanhas: -"),
        **create_data_widgets(),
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

COLUMNS = ["cnpj", "nome", "data_cadastro", "email", "telefone", "end_rua", "end_numero",
           "end_complemento", "end_bairro", "end_cidade", "end_estado", "end_cep"]

# Instituições com a quantidade de campanhas (LEFT JOIN: inclui instituições sem campanha).
# As condições da consulta entram entre o FROM e o GROUP BY (ver query_institutions).
INSTITUTIONS_SELECT = """
    SELECT i.cnpj, i.nome, i.data_cadastro, i.email, i.telefone,
           i.end_rua, i.end_numero, i.end_complemento, i.end_bairro, i.end_cidade, i.end_estado, i.end_cep,
           COUNT(c.id_campanha) AS campanhas,
           SUM(CASE WHEN c.status = 'ativa' THEN 1 ELSE 0 END) AS campanhas_ativas
      FROM instituicao i
      LEFT JOIN campanha c ON c.cnpj = i.cnpj
"""
INSTITUTIONS_GROUP = " GROUP BY i.cnpj ORDER BY i.nome"   # cnpj é a PK: as demais colunas de i dependem dela

# Cabeçalhos exibidos ao usuário (coluna -> título)
TABLE_TITLES = {"cnpj": "CNPJ", "nome": "Nome", "data_cadastro": "Cadastro", "email": "E-mail",
                "telefone": "Telefone", "end_cidade": "Cidade", "end_estado": "UF",
                "campanhas": "Campanhas", "campanhas_ativas": "Ativas"}

# Colunas editáveis direto na tabela e o UPDATE de cada uma (SQL fixo: nada do usuário vira SQL)
EDIT_SQL = {
    "nome": "UPDATE instituicao SET nome = %s WHERE cnpj = %s",
    "email": "UPDATE instituicao SET email = %s WHERE cnpj = %s",
    "telefone": "UPDATE instituicao SET telefone = %s WHERE cnpj = %s",
}

def only_digits(value):
    # Remove tudo que não é dígito (\D): '15.881.399/0001-35' -> '15881399000135'.
    # Atende ao CHECK (cnpj ~ '^[0-9]{14}$') do banco.
    return re.sub(r'\D', '', value or '')

def empty_to_none(value):
    # Campo vazio -> None, convertido em NULL pelo psycopg2.
    # Evita gravar '' (o CHECK do CEP aceita apenas NULL ou 8 dígitos).
    value = (value or '').strip()
    return value if value else None

def make_alert(message, alert_type='danger'):
    return pn.pane.Alert(message, alert_type=alert_type)

def error_message(e):
    # Exceções do psycopg2 por SQLSTATE:
    #   23505 unique_violation, 23503 foreign_key_violation,
    #   23514 check_violation,  23502 not_null_violation
    if isinstance(e, errors.UniqueViolation):
        return "já existe uma instituição com esse CNPJ ou e-mail (RN4)."
    if isinstance(e, errors.ForeignKeyViolation):
        return "a instituição possui campanhas cadastradas e não pode ser excluída (RN6)."
    if isinstance(e, errors.CheckViolation):
        return "algum campo está em formato inválido (CNPJ, CEP ou UF)."
    if isinstance(e, errors.NotNullViolation):
        return "preencha os campos obrigatórios."
    return str(e)

def read_form(w):
    # Widgets -> dicionário {coluna: valor}, usado com os placeholders %(coluna)s
    return {
        "cnpj": only_digits(w["cnpj"].value),
        "nome": empty_to_none(w["nome"].value),
        "data_cadastro": w["data_cadastro"].value,   # datetime.date ou None
        "email": empty_to_none(w["email"].value),
        "telefone": empty_to_none(w["telefone"].value),
        "end_rua": empty_to_none(w["end_rua"].value),
        "end_numero": empty_to_none(w["end_numero"].value),
        "end_complemento": empty_to_none(w["end_complemento"].value),
        "end_bairro": empty_to_none(w["end_bairro"].value),
        "end_cidade": empty_to_none(w["end_cidade"].value),
        "end_estado": empty_to_none(w["end_estado"].value),
        "end_cep": empty_to_none(only_digits(w["end_cep"].value)),
    }

def validate(inst):
    # Validação prévia para mensagens claras; o banco repete as regras (NOT NULL, CHECK).
    if len(inst["cnpj"]) != 14:
        return "O CNPJ deve ter 14 dígitos."
    if not inst["nome"] or not inst["email"]:
        return "Nome e e-mail são obrigatórios."
    if not inst["data_cadastro"]:
        return "Informe a data de cadastro."
    if inst["end_cep"] and len(inst["end_cep"]) != 8:
        return "O CEP deve ter 8 dígitos."
    return None

def fill_update_form(uw, row):
    # Copia uma instituição (linha do DataFrame) para a aba Atualizar/Excluir.
    # pd.isna() cobre None/NaN/NaT; strip() remove o preenchimento à direita do CHAR(n).
    for column in COLUMNS:
        value = row[column]
        if pd.isna(value):
            value = None
        if column == "data_cadastro":
            uw[column].value = value
        else:
            uw[column].value = str(value).strip() if value is not None else ''
    uw["campanhas"].object = (f"Campanhas: **{int(row['campanhas'])}** "
                              f"({int(row['campanhas_ativas'])} ativa(s))")

def clear_form(w):
    # Limpa um grupo de widgets; a data de cadastro volta para hoje
    for column in COLUMNS:
        w[column].value = date.today() if column == "data_cadastro" else ''
    if "campanhas" in w:
        w["campanhas"].object = "Campanhas: -"

def on_table_edit(event, table, forms):
    # Grava no banco a célula editada (Nome, E-mail ou Telefone).
    # Em caso de erro, devolve o valor antigo à célula (patch) e avisa o usuário.
    cnpj = table.value.iloc[event.row]["cnpj"]
    value = (event.value or '').strip() or None
    if event.column in ("nome", "email") and value is None:
        table.patch({event.column: [(event.row, event.old)]})
        pn.state.notifications.error(f'{TABLE_TITLES[event.column]} é obrigatório.')
        return
    try:
        with con.cursor() as cursor:
            cursor.execute(EDIT_SQL[event.column], (value, cnpj))
        con.commit()
        uw = forms["update"]
        if only_digits(uw["cnpj"].value) == cnpj:   # mantém a aba Atualizar coerente com a tabela
            uw[event.column].value = value or ''
        pn.state.notifications.success(f'Instituição {cnpj}: {TABLE_TITLES[event.column]} atualizado.')
    except Exception as e:
        con.rollback()
        table.patch({event.column: [(event.row, event.old)]})
        pn.state.notifications.error(f'Não foi possível atualizar: {error_message(e)}')

def make_table(df, forms):
    # Tabulator: data de cadastro e endereço detalhado ocultos (aparecem na aba Atualizar), paginação local.
    # Nome, E-mail e Telefone são editáveis na própria tabela; as demais colunas não (editor None).
    # Selecionar uma linha carrega a instituição na aba Atualizar/Excluir.
    table = pn.widgets.Tabulator(
        df, show_index=False, sizing_mode='stretch_width', height=450,
        titles=TABLE_TITLES,
        hidden_columns=['data_cadastro', 'end_rua', 'end_numero', 'end_complemento', 'end_bairro', 'end_cep'],
        editors={'cnpj': None, 'data_cadastro': None, 'end_cidade': None, 'end_estado': None,
                 'campanhas': None, 'campanhas_ativas': None,
                 'nome': {'type': 'input'}, 'email': {'type': 'input'}, 'telefone': {'type': 'input'}},
        widths={'cnpj': 125, 'nome': 210, 'email': 200, 'telefone': 120,
                'end_cidade': 90, 'end_estado': 55, 'campanhas': 110, 'campanhas_ativas': 75},
        selectable=1, layout='fit_data_stretch', pagination='local', page_size=12
    )
    table.on_edit(lambda event: on_table_edit(event, table, forms))
    table.param.watch(
        lambda event: fill_update_form(forms["update"], table.value.iloc[event.new[0]]) if event.new else None,
        'selection')
    return table

def query_institutions(forms, conditions=(), params=None):
    # Executa INSTITUTIONS_SELECT com as condições (trechos SQL fixos) unidas por AND
    sql = INSTITUTIONS_SELECT
    if conditions:
        sql += " WHERE " + " AND ".join(conditions)
    sql += INSTITUTIONS_GROUP
    df = pd.read_sql_query(text(sql), engine, params=params or {})
    return make_table(df, forms)

def on_query(forms):
    # Consulta com filtros opcionais e combináveis: CNPJ (ou parte), nome e cidade
    qw = forms["query"]
    try:
        conditions, params = [], {}
        cnpj = only_digits(qw["cnpj"].value)
        if cnpj:
            conditions.append("i.cnpj LIKE :cnpj")
            params["cnpj"] = f"%{cnpj}%"
        name = (qw["nome"].value or '').strip()
        if name:
            # ILIKE: LIKE sem distinção de maiúsculas (PostgreSQL); os % ficam no parâmetro
            conditions.append("i.nome ILIKE :name")
            params["name"] = f"%{name}%"
        if qw["cidade"].value:
            conditions.append("i.end_cidade = :city")
            params["city"] = qw["cidade"].value
        table = query_institutions(forms, conditions, params)
        if table.value.empty:
            return make_alert('Nenhuma instituição encontrada com esses filtros.', 'warning')
        return table
    except Exception as e:
        return make_alert(f'Erro na consulta: {str(e)}')

def on_insert(forms):
    # Cadastra a instituição; PK, UNIQUE e CHECKs são garantidos também pelo banco
    iw = forms["insert"]
    inst = read_form(iw)
    error = validate(inst)
    if error:
        return make_alert(error, 'warning')
    try:
        with con.cursor() as cursor:   # o with fecha o cursor ao final
            cursor.execute(
                f"INSERT INTO instituicao ({', '.join(COLUMNS)}) VALUES "
                "(%(cnpj)s, %(nome)s, %(data_cadastro)s, %(email)s, %(telefone)s, %(end_rua)s, "
                "%(end_numero)s, %(end_complemento)s, %(end_bairro)s, %(end_cidade)s, %(end_estado)s, %(end_cep)s)",
                inst
            )
        con.commit()
        clear_form(iw)
        pn.state.notifications.success(f'Instituição {inst["nome"]} cadastrada.')
        return query_institutions(forms)
    except Exception as e:
        # Após um erro, a transação fica abortada até o rollback
        con.rollback()
        return make_alert(f'Não foi possível inserir: {error_message(e)}')

def on_load(forms):
    # Carrega a instituição pelo CNPJ na aba Atualizar/Excluir e mostra só ela na tabela
    uw = forms["update"]
    table = query_institutions(forms, ["i.cnpj = :cnpj"], {"cnpj": only_digits(uw["cnpj"].value)})
    if table.value.empty:
        return make_alert('Nenhuma instituição com esse CNPJ.', 'warning')
    fill_update_form(uw, table.value.iloc[0])
    return table

def on_update(forms):
    # Atualiza todas as colunas pelo CNPJ (PK); o CNPJ em si não é alterado
    uw = forms["update"]
    inst = read_form(uw)
    error = validate(inst)
    if error:
        return make_alert(error, 'warning')
    try:
        with con.cursor() as cursor:
            cursor.execute(
                "UPDATE instituicao SET nome = %(nome)s, data_cadastro = %(data_cadastro)s, "
                "email = %(email)s, telefone = %(telefone)s, end_rua = %(end_rua)s, "
                "end_numero = %(end_numero)s, end_complemento = %(end_complemento)s, "
                "end_bairro = %(end_bairro)s, end_cidade = %(end_cidade)s, "
                "end_estado = %(end_estado)s, end_cep = %(end_cep)s "
                "WHERE cnpj = %(cnpj)s",
                inst
            )
            affected = cursor.rowcount   # linhas afetadas; 0 = CNPJ inexistente
        con.commit()
        if affected == 0:
            return make_alert('Nenhuma instituição com esse CNPJ. Use Carregar ou clique em uma linha da tabela.', 'warning')
        pn.state.notifications.success(f'Instituição {inst["nome"]} atualizada.')
        return query_institutions(forms, ["i.cnpj = :cnpj"], {"cnpj": inst["cnpj"]})
    except Exception as e:
        con.rollback()
        return make_alert(f'Não foi possível atualizar: {error_message(e)}')

def on_delete(forms):
    # Instituição com campanhas: a FK campanha.cnpj (ON DELETE RESTRICT) bloqueia a exclusão (RN6)
    uw = forms["update"]
    cnpj = only_digits(uw["cnpj"].value)
    if len(cnpj) != 14:
        return make_alert('Informe o CNPJ (14 dígitos) da instituição a excluir.', 'warning')
    try:
        with con.cursor() as cursor:
            cursor.execute("DELETE FROM instituicao WHERE cnpj = %s", (cnpj,))   # (cnpj,): tupla de 1 elemento
            affected = cursor.rowcount
        con.commit()
        if affected == 0:
            return make_alert('Nenhuma instituição com esse CNPJ.', 'warning')
        pn.state.notifications.success(f'Instituição {cnpj} excluída.')
        clear_form(uw)
        return query_institutions(forms)
    except Exception as e:
        con.rollback()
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
    return query_institutions(forms)   # primeira exibição: todas as instituições


# pn.bind reexecuta table_creator quando o valor de um botão muda (clique).
# forms é um dict comum: entra como argumento fixo e não dispara a função.
forms = {
    "query": create_query_widgets(),
    "insert": create_insert_widgets(),
    "update": create_update_widgets(),
}

def refresh_options(forms):
    # Relê do banco as cidades do filtro de consulta.
    # Sem isso, a lista fica com os dados do momento em que o app foi iniciado.
    # O valor escolhido é mantido se ainda existir; senão, volta para "Todas".
    widget, options = forms["query"]["cidade"], city_options()
    current = widget.value
    widget.options = options
    widget.value = current if current in options.values() else ""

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

def address_fields(w):
    # Bloco de endereço, igual nas abas Cadastrar e Atualizar
    return [pn.pane.Markdown("Endereço"),
            w["end_rua"],
            pn.Row(w["end_numero"], w["end_complemento"]),
            w["end_bairro"],
            pn.Row(w["end_cidade"], w["end_estado"]),
            w["end_cep"]]

def create_crud_view(forms):
    qw, iw, uw = forms["query"], forms["insert"], forms["update"]
    tabs = pn.Tabs(
        ("🔍 Consultar", pn.Column(
            qw["cnpj"], qw["nome"], qw["cidade"],
            pn.pane.Markdown("Os filtros são opcionais e podem ser combinados. Sem filtros, lista todas."),
            btn_query)),
        ("➕ Cadastrar", pn.Column(
            iw["cnpj"], iw["nome"], iw["data_cadastro"], iw["email"], iw["telefone"],
            *address_fields(iw),
            pn.pane.Markdown("CNPJ e e-mail não podem se repetir (RN4)."),
            btn_insert)),
        ("✏️ Atualizar / Excluir", pn.Column(
            pn.Row(uw["cnpj"], btn_load, align='end'),
            uw["campanhas"],
            uw["nome"], uw["data_cadastro"], uw["email"], uw["telefone"],
            *address_fields(uw),
            pn.pane.Markdown("Informe o CNPJ e clique em Carregar, ou clique em uma linha da tabela. "
                             "Instituições com campanhas não podem ser excluídas (RN6)."),
            pn.Row(btn_update, btn_delete))),
    )
    crud_layout = pn.Row(
        pn.Column(
            pn.pane.Markdown("### 🏛️ Cadastro de Instituições"),
            tabs,
            pn.Spacer(height=10),
            create_back_button(),
            width=440,   # largura fixa: o restante fica para a tabela
            margin=(20, 20, 20, 20)
        ),
        pn.Column(
            pn.pane.Markdown("Nome, E-mail e Telefone podem ser editados direto na tabela: "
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

STATUS_COLORS = {'ativa': '#1f77b4', 'encerrada': '#7f7f7f', 'cancelada': '#d62728'}

def brl(value):
    # 1234.5 -> 'R$ 1.234,50' (formato brasileiro)
    return f'R$ {value:,.2f}'.replace(',', '_').replace('.', ',').replace('_', '.')

def chart_funding_by_institution():
    # RN8: total arrecadado (doações confirmadas) por instituição, somando as suas campanhas.
    # Instituições sem campanha aparecem com zero (LEFT JOIN).
    df = pd.read_sql_query(
        "SELECT i.nome AS name, COALESCE(SUM(v.valor_arrecadado), 0) AS total "
        "FROM instituicao i LEFT JOIN vw_campanha_arrecadacao v ON v.instituicao = i.nome "
        "GROUP BY i.nome ORDER BY total DESC", engine)
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.barh(df["name"], df["total"], color='#2ca02c')
    for y, total in enumerate(df["total"]):
        ax.text(total, y, ' ' + brl(total), va='center', fontsize=9)
    ax.set_xlim(0, max(df["total"].max(), 1) * 1.25)   # espaço para os rótulos
    ax.invert_yaxis()   # maior valor no topo
    ax.set_title("Arrecadação por instituição (doações confirmadas)")
    ax.set_xlabel("R$")
    plt.close(fig)
    return pn.pane.Matplotlib(fig, tight=True, sizing_mode='stretch_width')

def chart_campaigns_by_institution():
    # Quantidade de campanhas por instituição, empilhadas por status (RN7)
    df = pd.read_sql_query(
        "SELECT i.nome AS name, c.status, COUNT(c.id_campanha) AS qty "
        "FROM instituicao i LEFT JOIN campanha c ON c.cnpj = i.cnpj "
        "GROUP BY i.nome, c.status", engine)
    # pivot: uma linha por instituição, uma coluna por status (NaN -> 0)
    pivot = df.pivot_table(index="name", columns="status", values="qty", aggfunc="sum", fill_value=0)
    pivot = pivot.reindex(columns=list(STATUS_COLORS), fill_value=0)
    pivot = pivot.loc[pivot.sum(axis=1).sort_values().index]   # maior total no topo
    fig, ax = plt.subplots(figsize=(8, 3.5))
    left = pd.Series(0, index=pivot.index)
    for status, color in STATUS_COLORS.items():
        ax.barh(pivot.index, pivot[status], left=left, color=color, label=status.capitalize())
        left += pivot[status]
    ax.set_title("Campanhas por instituição e status")
    ax.set_xlabel("Quantidade de campanhas")
    ax.xaxis.get_major_locator().set_params(integer=True)   # eixo só com inteiros
    ax.legend(loc='lower right')
    plt.close(fig)
    return pn.pane.Matplotlib(fig, tight=True, sizing_mode='stretch_width')


# As funções de gráfico são passadas sem (): o Panel as executa ao exibir a tela
def create_charts_view():
    charts_layout = pn.Column(
        pn.pane.Markdown("### 📊 Acompanhamento das Instituições"),
        chart_funding_by_institution,
        chart_campaigns_by_institution,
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
