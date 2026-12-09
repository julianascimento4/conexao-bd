# =====================================================================
# Sistema de Doações: aplicação geral com o CRUD de todas as tabelas e os testes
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
import re                               # expressões regulares: limpeza de CPF, CNPJ e CEP
from datetime import date, timedelta    # datas padrão e dados de teste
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


# Opções das listas de seleção (rótulo exibido -> valor gravado)

STATES = ['', 'AC', 'AL', 'AP', 'AM', 'BA', 'CE', 'DF', 'ES', 'GO', 'MA', 'MT', 'MS', 'MG', 'PA',
          'PB', 'PR', 'PE', 'PI', 'RJ', 'RN', 'RS', 'RO', 'RR', 'SC', 'SP', 'SE', 'TO']
CAMPAIGN_STATUS = ['ativa', 'encerrada', 'cancelada']        # RN7: mesmos valores do CHECK
DONATION_STATUS = ['pendente', 'confirmada', 'cancelada']    # RN7: mesmos valores do CHECK

def donor_options():
    # {"Nome (CPF)": cpf}
    df = pd.read_sql_query("SELECT cpf, nome FROM doador ORDER BY nome", engine)
    return {f"{r.nome} ({r.cpf})": r.cpf for r in df.itertuples()}

def institution_options():
    # {"Nome (CNPJ)": cnpj}
    df = pd.read_sql_query("SELECT cnpj, nome FROM instituicao ORDER BY nome", engine)
    return {f"{r.nome} ({r.cnpj})": r.cnpj for r in df.itertuples()}

def campaign_options():
    # {"id - título [status]": id}; ativas primeiro (FALSE < TRUE no ORDER BY)
    df = pd.read_sql_query(
        "SELECT id_campanha, titulo, status FROM campanha ORDER BY status <> 'ativa', id_campanha", engine)
    return {f"{r.id_campanha} - {r.titulo} [{r.status}]": r.id_campanha for r in df.itertuples()}


# Descrição das tabelas: cada módulo é definido uma única vez e todo o CRUD é gerado a partir daqui.
#
# field(): uma coluna do formulário
#   kind: 'text', 'textarea', 'digits' (só números, com tamanho fixo), 'date', 'money' ou 'select'
#   required: obrigatório (marcado com * na tela); rule: regra de negócio citada na validação
#   options: função que devolve as opções de um 'select' (relida ao abrir a tela)

def field(column, label, kind='text', required=False, digits=None, options=None,
          width=None, default=None, rule=None):
    return dict(column=column, label=label, kind=kind, required=required, digits=digits,
                options=options, width=width, default=default, rule=rule)

ADDRESS = [
    field('end_rua', 'Rua'),
    field('end_numero', 'Número', width=120),
    field('end_complemento', 'Complemento', width=270),
    field('end_bairro', 'Bairro'),
    field('end_cidade', 'Cidade', width=270),
    field('end_estado', 'UF', 'select', options=lambda: STATES, width=120),
    field('end_cep', 'CEP', 'digits', digits=8, width=140),
]

# Chaves de cada módulo:
#   table / pk: tabela e chave primária; serial: PK gerada pelo banco (SERIAL)
#   fields: colunas editáveis (a PK SERIAL não entra; a PK digitada, sim)
#   select: SELECT exibido na tabela (com JOINs para mostrar nomes no lugar das chaves)
#   pk_expr / search / order: coluna da PK no SELECT, colunas da busca e ordenação
#   visible: colunas visíveis na tabela (as demais ficam ocultas); titles: cabeçalhos extras
MODULES = {
    "doador": dict(
        title="Doadores", icon="🙋", table="doador", pk="cpf", serial=False,
        fields=[field('cpf', 'CPF', 'digits', True, digits=11),
                field('nome', 'Nome', required=True),
                field('data_nascimento', 'Data de nascimento', 'date'),
                field('email', 'E-mail', required=True),
                field('telefone', 'Telefone'),
                *ADDRESS],
        select="SELECT cpf, nome, data_nascimento, email, telefone, end_rua, end_numero, end_complemento, "
               "end_bairro, end_cidade, end_estado, end_cep FROM doador",
        pk_expr="cpf", search=["cpf", "nome", "email", "end_cidade"], order="nome",
        visible=["cpf", "nome", "email", "telefone", "end_cidade", "end_estado"], titles={}),
    "instituicao": dict(
        title="Instituições", icon="🏛️", table="instituicao", pk="cnpj", serial=False,
        fields=[field('cnpj', 'CNPJ', 'digits', True, digits=14),
                field('nome', 'Nome', required=True),
                field('data_cadastro', 'Data de cadastro', 'date', True, default='today'),
                field('email', 'E-mail', required=True),
                field('telefone', 'Telefone'),
                *ADDRESS],
        select="SELECT i.cnpj, i.nome, i.data_cadastro, i.email, i.telefone, i.end_rua, i.end_numero, "
               "i.end_complemento, i.end_bairro, i.end_cidade, i.end_estado, i.end_cep, "
               "(SELECT COUNT(*) FROM campanha c WHERE c.cnpj = i.cnpj) AS campanhas FROM instituicao i",
        pk_expr="i.cnpj", search=["i.cnpj", "i.nome", "i.email", "i.end_cidade"], order="i.nome",
        visible=["cnpj", "nome", "email", "telefone", "end_cidade", "campanhas"],
        titles={"campanhas": "Campanhas"}),
    "campanha": dict(
        title="Campanhas", icon="📣", table="campanha", pk="id_campanha", serial=True,
        fields=[field('cnpj', 'Instituição', 'select', True, options=institution_options),
                field('titulo', 'Título', required=True),
                field('descricao', 'Descrição', 'textarea'),
                field('data_inicio', 'Início', 'date', True, default='today', width=190),
                field('data_fim', 'Fim', 'date', True, width=190, rule='RN3'),
                field('meta_arrecadacao', 'Meta', 'money', True, rule='RN2'),
                field('status', 'Status', 'select', True, options=lambda: CAMPAIGN_STATUS)],
        select="SELECT c.id_campanha, c.titulo, i.nome AS instituicao, c.status, c.data_inicio, c.data_fim, "
               "c.meta_arrecadacao, v.valor_arrecadado, c.descricao, c.cnpj "
               "FROM campanha c JOIN instituicao i ON i.cnpj = c.cnpj "
               "JOIN vw_campanha_arrecadacao v ON v.id_campanha = c.id_campanha",
        pk_expr="c.id_campanha", search=["c.id_campanha", "c.titulo", "i.nome", "c.status"],
        order="c.status <> 'ativa', c.id_campanha DESC",
        visible=["id_campanha", "titulo", "instituicao", "status", "data_inicio", "data_fim",
                 "meta_arrecadacao", "valor_arrecadado"],
        titles={"id_campanha": "Nº", "instituicao": "Instituição", "valor_arrecadado": "Arrecadado (R$)"}),
    "doacao": dict(
        title="Doações", icon="💰", table="doacao", pk="id_doacao", serial=True,
        fields=[field('cpf', 'Doador', 'select', True, options=donor_options),
                field('id_campanha', 'Campanha', 'select', True, options=campaign_options),
                field('data', 'Data', 'date', True, default='today'),
                field('valor', 'Valor', 'money', True, rule='RN1'),
                field('status', 'Status', 'select', True, options=lambda: DONATION_STATUS),
                field('mensagem', 'Mensagem')],
        select="SELECT d.id_doacao, d.data, dr.nome AS doador, c.titulo AS campanha, d.valor, d.status, "
               "d.mensagem, d.cpf, d.id_campanha "
               "FROM doacao d JOIN doador dr ON dr.cpf = d.cpf JOIN campanha c ON c.id_campanha = d.id_campanha",
        pk_expr="d.id_doacao", search=["d.id_doacao", "dr.nome", "c.titulo", "d.status"],
        order="d.id_doacao DESC",
        visible=["id_doacao", "data", "doador", "campanha", "valor", "status", "mensagem"],
        titles={"id_doacao": "Nº", "doador": "Doador", "campanha": "Campanha"}),
}


# Botões da Home: um por módulo, mais as telas de testes e de visão geral
# (os cliques são ligados na célula de navegação, ao final)
btn_go_module = {key: pn.widgets.Button(name=f"{m['icon']} {m['title']}", button_type="primary", width=300)
                 for key, m in MODULES.items()}
btn_go_tests = pn.widgets.Button(name="🧪 Testar CRUDs e Regras de Negócio", button_type="warning", width=300)
btn_go_overview = pn.widgets.Button(name="📊 Visão Geral", button_type="success", width=300)


# Container principal: a navegação troca o conteúdo com clear() + append()
main_area = pn.Column()

def create_home_view():
    home = pn.Column(
        pn.pane.Markdown("## 🏠 Tela Inicial"),
        pn.pane.Markdown("Gerencie doadores, instituições, campanhas e doações em telas iguais, "
                         "teste os CRUDs e as regras de negócio e acompanhe a arrecadação.\n\n"
                         "Escolha uma opção abaixo:"),
        pn.Spacer(height=20),
        *btn_go_module.values(),
        pn.Spacer(height=10),
        btn_go_tests,
        btn_go_overview,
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


# Widgets gerados a partir de MODULES. Cada operação tem o seu próprio grupo (desacoplados):
# consulta (campo de busca), cadastro e atualização (uma entrada por coluna).

def make_widget(f, for_update=False):
    name = f['label'] + (' (R$)' if f['kind'] == 'money' else '') + (' *' if f['required'] else '')
    kind = f['kind']
    if kind == 'date':
        default = date.today() if f['default'] == 'today' and not for_update else None
        widget = pn.widgets.DatePicker(name=name, value=default)
    elif kind == 'money':
        widget = pn.widgets.FloatInput(name=name, value=0, start=0)
    elif kind == 'select':
        widget = pn.widgets.Select(name=name, options=f['options']())
    elif kind == 'textarea':
        widget = pn.widgets.TextAreaInput(name=name, height=80)
    else:
        widget = pn.widgets.TextInput(name=name, placeholder='somente números' if kind == 'digits' else '')
    if f['width']:
        widget.width = f['width']
    return widget

def create_forms(m):
    pk_label = 'Nº' if m['serial'] else next(f['label'] for f in m['fields'] if f['column'] == m['pk'])
    update = {"pk": (pn.widgets.IntInput(name=f"{pk_label} *", value=0, start=0) if m['serial']
                     else pn.widgets.TextInput(name=f"{pk_label} *", placeholder='somente números'))}
    update.update({f['column']: make_widget(f, for_update=True) for f in m['fields'] if f['column'] != m['pk']})
    update["confirmar"] = pn.widgets.Checkbox(name="Confirmo a exclusão deste registro")
    return {
        "query": {"busca": pn.widgets.TextInput(name="Buscar", placeholder="Parte do nome, título, documento ou nº")},
        "insert": {f['column']: make_widget(f) for f in m['fields']},
        "update": update,
    }


# Botões das operações: um conjunto por módulo (cada tela tem os seus)
def create_buttons():
    return {
        "query": pn.widgets.Button(name='Consultar', button_type='primary'),
        "insert": pn.widgets.Button(name='Inserir', button_type='success'),
        "load": pn.widgets.Button(name='Carregar', button_type='primary'),
        "update": pn.widgets.Button(name='Atualizar', button_type='warning'),
        "delete": pn.widgets.Button(name='Excluir', button_type='danger'),
    }

for m in MODULES.values():
    m["forms"] = create_forms(m)
    m["buttons"] = create_buttons()


# Operações CRUD genéricas
# Nomes de tabelas e colunas vêm de MODULES (fixos no código); todo valor do usuário é enviado
# como parâmetro (%s no psycopg2, :nome no SQLAlchemy), separado do texto SQL. Isso impede SQL injection.

class RuleError(Exception):
    """Regra verificada pela aplicação antes do banco (validação de campos e RN5)."""

def only_digits(value):
    # '529.982.247-25' -> '52998224725'
    return re.sub(r'\D', '', value or '')

def empty_to_none(value):
    # '' -> None (gravado como NULL)
    value = (value or '').strip()
    return value if value else None

def columns_of(m):
    return [f['column'] for f in m['fields']]

def insert_sql(m):
    cols = columns_of(m)
    return (f"INSERT INTO {m['table']} ({', '.join(cols)}) "
            f"VALUES ({', '.join(['%s'] * len(cols))}) RETURNING {m['pk']}")

def update_sql(m):
    cols = [c for c in columns_of(m) if c != m['pk']]
    return f"UPDATE {m['table']} SET {', '.join(c + ' = %s' for c in cols)} WHERE {m['pk']} = %s"

def delete_sql(m):
    return f"DELETE FROM {m['table']} WHERE {m['pk']} = %s"

def read_form(m, widgets):
    # Widgets -> {coluna: valor}, já convertido para o tipo gravado no banco
    data = {}
    for f in m['fields']:
        if f['column'] not in widgets:
            continue
        value = widgets[f['column']].value
        if f['kind'] == 'digits':
            value = only_digits(value) or None
        elif f['kind'] in ('text', 'textarea') or value == '':
            value = empty_to_none(value)
        elif f['kind'] == 'money':
            value = float(value) if value is not None else None
        data[f['column']] = value
    return data

def validate(m, data):
    # Validação prévia com mensagens claras; o banco repete as regras (NOT NULL, CHECK)
    missing = [f['label'] for f in m['fields'] if f['column'] in data and f['required'] and data[f['column']] is None]
    if missing:
        return 'Preencha: ' + ', '.join(missing) + '.'
    for f in m['fields']:
        value = data.get(f['column'])
        if f['kind'] == 'digits' and value and len(value) != f['digits']:
            return f"{f['label']} deve ter {f['digits']} dígitos."
        if f['kind'] == 'money' and value is not None and value <= 0:
            return f"{f['rule']}: {f['label'].lower()} deve ser maior que zero."
    if m['table'] == 'campanha' and data['data_fim'] < data['data_inicio']:
        return 'RN3: a data de fim não pode ser anterior à data de início.'
    return None

def check_rn5(cursor, campaign_id, donation_date):
    # RN5: a campanha só recebe doações se estiver ativa e se a data estiver no período.
    # Compara a doação com outra tabela (campanha), o que um CHECK não faz: por isso fica na aplicação.
    cursor.execute(
        "SELECT COUNT(*) FROM campanha WHERE id_campanha = %s AND status = 'ativa' "
        "AND %s BETWEEN data_inicio AND data_fim", (campaign_id, donation_date))
    if cursor.fetchone()[0] > 0:
        return None
    cursor.execute("SELECT status, data_inicio, data_fim FROM campanha WHERE id_campanha = %s", (campaign_id,))
    status, start, end = cursor.fetchone()
    if status != 'ativa':
        return f"RN5: a campanha {campaign_id} não está ativa (status: {status})."
    return (f"RN5: a data da doação ({donation_date:%d/%m/%Y}) está fora do período da campanha "
            f"({start:%d/%m/%Y} a {end:%d/%m/%Y}).")

def before_write(m, cursor, data, pk_value=None):
    # Regras da aplicação, executadas na mesma transação da escrita.
    # Doação: RN5 no cadastro e, na atualização, só se a campanha ou a data mudarem.
    if m['table'] != 'doacao':
        return None
    if pk_value is not None:
        cursor.execute("SELECT id_campanha, data FROM doacao WHERE id_doacao = %s", (pk_value,))
        current = cursor.fetchone()
        if current is None or current == (data['id_campanha'], data['data']):
            return None
    return check_rn5(cursor, data['id_campanha'], data['data'])

# Escritas usadas pela interface e pelos testes (mesmo código nos dois casos)

def insert_record(m, cursor, data):
    error = validate(m, data) or before_write(m, cursor, data)
    if error:
        raise RuleError(error)
    cursor.execute(insert_sql(m), [data[c] for c in columns_of(m)])
    return cursor.fetchone()[0]   # RETURNING devolve a PK (gerada pelo SERIAL ou digitada)

def update_record(m, cursor, pk_value, data):
    error = validate(m, data) or before_write(m, cursor, data, pk_value)
    if error:
        raise RuleError(error)
    cursor.execute(update_sql(m), [data[c] for c in columns_of(m) if c != m['pk']] + [pk_value])
    return cursor.rowcount        # 0 = PK inexistente

def delete_record(m, cursor, pk_value):
    cursor.execute(delete_sql(m), (pk_value,))
    return cursor.rowcount

# Mensagem por restrição violada (e.diag.constraint_name): o nome da restrição identifica a regra
CONSTRAINT_MESSAGES = {
    'pk_doador': 'RN4: já existe um doador com esse CPF.',
    'uq_doador_email': 'RN4: já existe um doador com esse e-mail.',
    'pk_instituicao': 'RN4: já existe uma instituição com esse CNPJ.',
    'uq_instituicao_email': 'RN4: já existe uma instituição com esse e-mail.',
    'ck_doador_cpf': 'O CPF deve ter 11 dígitos.',
    'ck_instituicao_cnpj': 'O CNPJ deve ter 14 dígitos.',
    'ck_doador_cep': 'O CEP deve ter 8 dígitos.',
    'ck_instituicao_cep': 'O CEP deve ter 8 dígitos.',
    'ck_doador_estado': 'UF inválida.',
    'ck_instituicao_estado': 'UF inválida.',
    'ck_doacao_valor': 'RN1: o valor da doação deve ser maior que zero.',
    'ck_campanha_meta': 'RN2: a meta de arrecadação deve ser maior que zero.',
    'ck_campanha_datas': 'RN3: a data de fim não pode ser anterior à data de início.',
    'ck_campanha_status': 'RN7: status de campanha inválido.',
    'ck_doacao_status': 'RN7: status de doação inválido.',
}
DELETE_FK_MESSAGES = {
    'fk_campanha_inst': 'RN6: a instituição possui campanhas e não pode ser excluída.',
    'fk_doacao_doador': 'RN6: o doador possui doações e não pode ser excluído.',
    'fk_doacao_campanha': 'RN6: a campanha possui doações e não pode ser excluída; altere o status para encerrada ou cancelada.',
}

def error_message(e, operation=''):
    if isinstance(e, RuleError):
        return str(e)
    constraint = getattr(getattr(e, 'diag', None), 'constraint_name', None)
    if isinstance(e, errors.ForeignKeyViolation):
        if operation == 'delete':
            return DELETE_FK_MESSAGES.get(constraint, f'RN6: registro referenciado ({constraint}).')
        return f'RN6: referência inexistente ({constraint}).'
    if isinstance(e, errors.NotNullViolation):
        return f'Preencha o campo obrigatório {e.diag.column_name}.'
    return CONSTRAINT_MESSAGES.get(constraint, str(e))

def make_alert(message, alert_type='danger'):
    return pn.pane.Alert(message, alert_type=alert_type)

def fill_update_form(m, row):
    # Copia um registro (linha do DataFrame) para a aba Atualizar/Excluir.
    # pd.isna() cobre None/NaN/NaT; strip() remove o preenchimento do CHAR(n); NUMERIC chega como Decimal.
    uw = m["forms"]["update"]
    uw["pk"].value = int(row[m['pk']]) if m['serial'] else row[m['pk']].strip()
    for f in m['fields']:
        if f['column'] == m['pk']:
            continue
        value = row[f['column']]
        value = None if pd.isna(value) else value
        if f['kind'] == 'date':
            uw[f['column']].value = value
        elif f['kind'] == 'money':
            uw[f['column']].value = float(value) if value is not None else 0
        elif f['kind'] == 'select':
            if value is None:   # UF não informada: opção vazia
                uw[f['column']].value = '' if '' in uw[f['column']].values else uw[f['column']].value
            else:
                uw[f['column']].value = value.strip() if isinstance(value, str) else int(value)
        else:
            uw[f['column']].value = str(value).strip() if value is not None else ''
    uw["confirmar"].value = False

def clear_insert_form(m):
    # Limpa os campos de texto do cadastro; listas e datas mantêm o valor
    for f in m['fields']:
        if f['kind'] in ('text', 'textarea', 'digits'):
            m["forms"]["insert"][f['column']].value = ''

def make_table(m, df):
    # Tabulator: colunas fora de 'visible' ficam ocultas; valores em R$ no formato brasileiro.
    # Selecionar uma linha carrega o registro na aba Atualizar/Excluir.
    titles = {f['column']: f['label'] for f in m['fields']}
    titles.update(m['titles'])
    money = {'type': 'money', 'decimal': ',', 'thousand': '.'}
    money_cols = [f['column'] for f in m['fields'] if f['kind'] == 'money'] + \
                 [c for c in df.columns if c == 'valor_arrecadado']
    table = pn.widgets.Tabulator(
        df, show_index=False, sizing_mode='stretch_width', height=450, titles=titles,
        hidden_columns=[c for c in df.columns if c not in m['visible']],
        formatters={c: money for c in money_cols}, disabled=True,
        selectable=1, layout='fit_data_stretch', pagination='local', page_size=12
    )
    table.param.watch(
        lambda event: fill_update_form(m, table.value.iloc[event.new[0]]) if event.new else None, 'selection')
    return table

def show_records(m, conditions=(), params=None):
    # Executa o SELECT do módulo com as condições (trechos SQL fixos) unidas por AND
    sql = m['select']
    if conditions:
        sql += " WHERE " + " AND ".join(conditions)
    sql += f" ORDER BY {m['order']}"
    df = pd.read_sql_query(text(sql), engine, params=params or {})
    return make_table(m, df)

def read_pk(m):
    value = m["forms"]["update"]["pk"].value
    return (value or 0) if m['serial'] else only_digits(value)

def on_query(m):
    # Busca única: o texto é procurado (ILIKE) em todas as colunas de 'search'; vazio lista tudo
    term = (m["forms"]["query"]["busca"].value or '').strip()
    try:
        if not term:
            return show_records(m)
        condition = "(" + " OR ".join(f"CAST({c} AS TEXT) ILIKE :term" for c in m['search']) + ")"
        table = show_records(m, [condition], {"term": f"%{term}%"})
        if table.value.empty:
            return make_alert('Nenhum registro encontrado.', 'warning')
        return table
    except Exception as e:
        return make_alert(f'Erro na consulta: {e}')

def on_insert(m):
    data = read_form(m, m["forms"]["insert"])
    try:
        with con.cursor() as cursor:
            new_pk = insert_record(m, cursor, data)
        con.commit()
        clear_insert_form(m)
        pn.state.notifications.success(f"{m['title']}: registro {new_pk} cadastrado.")
        return show_records(m)
    except Exception as e:
        con.rollback()   # após um erro, a transação fica abortada até o rollback
        return make_alert(f'Não foi possível inserir: {error_message(e)}')

def on_load(m):
    table = show_records(m, [f"{m['pk_expr']} = :pk"], {"pk": read_pk(m)})
    if table.value.empty:
        return make_alert('Nenhum registro com essa chave.', 'warning')
    fill_update_form(m, table.value.iloc[0])
    return table

def on_update(m):
    pk_value = read_pk(m)
    data = read_form(m, m["forms"]["update"])
    try:
        with con.cursor() as cursor:
            affected = update_record(m, cursor, pk_value, data)
        con.commit()
        if affected == 0:
            return make_alert('Nenhum registro com essa chave. Use Carregar ou clique em uma linha da tabela.', 'warning')
        pn.state.notifications.success(f"{m['title']}: registro {pk_value} atualizado.")
        return show_records(m, [f"{m['pk_expr']} = :pk"], {"pk": pk_value})
    except Exception as e:
        con.rollback()
        return make_alert(f'Não foi possível atualizar: {error_message(e)}')

def on_delete(m):
    uw = m["forms"]["update"]
    if not uw["confirmar"].value:
        return make_alert('Marque a confirmação para excluir o registro.', 'warning')
    pk_value = read_pk(m)
    try:
        with con.cursor() as cursor:
            affected = delete_record(m, cursor, pk_value)
        con.commit()
        uw["confirmar"].value = False
        if affected == 0:
            return make_alert('Nenhum registro com essa chave.', 'warning')
        pn.state.notifications.success(f"{m['title']}: registro {pk_value} excluído.")
        return show_records(m)
    except Exception as e:
        con.rollback()
        uw["confirmar"].value = False
        return make_alert(f"Não foi possível excluir: {error_message(e, 'delete')}")


def table_creator(query, insert, load, update, delete, m):
    # O botão clicado chega como True; a ordem segue a do pn.bind
    if query: return on_query(m)
    if insert: return on_insert(m)
    if load: return on_load(m)
    if update: return on_update(m)
    if delete: return on_delete(m)
    return show_records(m)   # primeira exibição: todos os registros


# pn.bind reexecuta table_creator quando o valor de um botão do módulo muda (clique).
# m (o dicionário do módulo) entra como argumento fixo e não dispara a função.

def refresh_options(m):
    # Relê do banco as listas (doadores, instituições, campanhas), mantendo o valor escolhido se ainda existir
    for f in m['fields']:
        if f['kind'] != 'select':
            continue
        options = f['options']()
        values = list(options.values()) if isinstance(options, dict) else options
        for group in ("insert", "update"):
            widget = m["forms"][group].get(f['column'])
            if widget is None:
                continue
            current = widget.value
            widget.options = options
            widget.value = current if current in values else (values[0] if values else None)

def create_interactive_table(m):
    b = m["buttons"]
    return pn.bind(table_creator, b["query"], b["insert"], b["load"], b["update"], b["delete"], m)


# Tela de CRUD (igual para todos os módulos): abas de operação à esquerda, tabela à direita

def form_column(m, widgets):
    # Widgets lado a lado quando os dois têm largura fixa (ex.: Número + Complemento, Início + Fim)
    items, pending = [], None
    for f in m['fields']:
        if f['column'] not in widgets:
            continue
        widget = widgets[f['column']]
        if f['width']:
            if pending is None:
                pending = widget
                continue
            items.append(pn.Row(pending, widget))
            pending = None
        else:
            if pending is not None:
                items.append(pending)
                pending = None
            items.append(widget)
    if pending is not None:
        items.append(pending)
    return items

def create_crud_view(m):
    forms, b = m["forms"], m["buttons"]
    uw = forms["update"]
    tabs = pn.Tabs(
        ("🔍 Consultar", pn.Column(
            forms["query"]["busca"],
            pn.pane.Markdown("A busca procura o texto em: " + ", ".join(c.split('.')[-1] for c in m['search']) +
                             ". Vazia, lista todos os registros."),
            b["query"])),
        ("➕ Cadastrar", pn.Column(
            *form_column(m, forms["insert"]),
            pn.pane.Markdown("* obrigatório"),
            b["insert"])),
        ("✏️ Atualizar / Excluir", pn.Column(
            pn.Row(uw["pk"], b["load"], align='end'),
            *form_column(m, uw),
            pn.pane.Markdown("Informe a chave e clique em Carregar, ou clique em uma linha da tabela."),
            pn.Row(b["update"], b["delete"]),
            uw["confirmar"])),
    )
    return pn.Row(
        pn.Column(
            pn.pane.Markdown(f"### {m['icon']} {m['title']}"),
            tabs,
            pn.Spacer(height=10),
            create_back_button(),
            width=440,   # largura fixa: o restante fica para a tabela
            margin=(20, 20, 20, 20)
        ),
        pn.Column(create_interactive_table(m), sizing_mode='stretch_both')
    )


def go_to_module(key):
    m = MODULES[key]
    refresh_options(m)   # listas sempre atualizadas ao abrir a tela
    main_area.clear()
    main_area.append(create_crud_view(m))


# Tela de Testes: ciclo CRUD de cada módulo e regras de negócio.
# Tudo roda em uma conexão própria, em uma única transação desfeita no final (ROLLBACK):
# nenhum dado é gravado. Cada caso usa um SAVEPOINT, para que um erro esperado não aborte os demais.

def outcome(action, cursor):
    # Executa um caso e descreve o resultado: 'aceito', 'bloqueado (restrição ou regra)' ou a falha
    cursor.execute("SAVEPOINT caso")
    try:
        result = action(cursor)
        cursor.execute("RELEASE SAVEPOINT caso")
        return result
    except RuleError as e:
        cursor.execute("ROLLBACK TO SAVEPOINT caso")
        return f"bloqueado ({str(e).split(':')[0]})"
    except pg.Error as e:
        cursor.execute("ROLLBACK TO SAVEPOINT caso")
        return f"bloqueado ({e.diag.constraint_name or e.pgcode})"
    except AssertionError as e:
        cursor.execute("ROLLBACK TO SAVEPOINT caso")
        return f"falhou: {e}"

def crud_cycle(m, sample, change):
    # INSERT -> SELECT -> UPDATE -> SELECT -> DELETE -> SELECT, com as mesmas funções da interface
    def action(cursor):
        pk_value = insert_record(m, cursor, dict(sample))
        cursor.execute(f"SELECT COUNT(*) FROM {m['table']} WHERE {m['pk']} = %s", (pk_value,))
        assert cursor.fetchone()[0] == 1, 'registro não encontrado após o INSERT'
        column, value = change
        updated = {c: v for c, v in sample.items() if c != m['pk']}
        updated[column] = value
        assert update_record(m, cursor, pk_value, updated) == 1, 'UPDATE não afetou o registro'
        cursor.execute(f"SELECT {column} FROM {m['table']} WHERE {m['pk']} = %s", (pk_value,))
        assert cursor.fetchone()[0] == value, 'valor não foi atualizado'
        assert delete_record(m, cursor, pk_value) == 1, 'DELETE não afetou o registro'
        cursor.execute(f"SELECT COUNT(*) FROM {m['table']} WHERE {m['pk']} = %s", (pk_value,))
        assert cursor.fetchone()[0] == 0, 'registro ainda existe após o DELETE'
        return "aceito"
    return action

def execute(sql, params=()):
    # Ação de teste que só executa um comando SQL
    def action(cursor):
        cursor.execute(sql, params)
        return "aceito"
    return action

def rn5(campaign_id, donation_date):
    def action(cursor):
        error = check_rn5(cursor, campaign_id, donation_date)
        if error:
            raise RuleError(error)
        return "aceito"
    return action

def rn8_consistent(cursor):
    # A visão deve somar apenas as doações confirmadas de cada campanha
    cursor.execute("""
        SELECT COUNT(*) FROM vw_campanha_arrecadacao v
         WHERE v.valor_arrecadado <> (SELECT COALESCE(SUM(d.valor), 0) FROM doacao d
                                       WHERE d.id_campanha = v.id_campanha AND d.status = 'confirmada')""")
    assert cursor.fetchone()[0] == 0, 'valor_arrecadado diverge da soma das doações confirmadas'
    return "aceito"

def fetch(cursor, sql):
    cursor.execute(sql)
    return cursor.fetchone()

def run_tests():
    test_con = pg.connect(host=DB_HOST, port=DB_PORT, dbname=DB_NAME, user=DB_USER, password=DB_PASS)
    rows = []
    try:
        cursor = test_con.cursor()
        today = date.today()
        # Dados existentes usados como referência pelos casos
        donor_cpf, donor_email = fetch(cursor, "SELECT cpf, email FROM doador ORDER BY cpf LIMIT 1")
        inst_cnpj, inst_email = fetch(cursor, "SELECT cnpj, email FROM instituicao i WHERE EXISTS "
                                              "(SELECT 1 FROM campanha c WHERE c.cnpj = i.cnpj) ORDER BY cnpj LIMIT 1")
        donated_campaign, = fetch(cursor, "SELECT id_campanha FROM campanha c WHERE EXISTS "
                                          "(SELECT 1 FROM doacao d WHERE d.id_campanha = c.id_campanha) LIMIT 1")
        closed_campaign, = fetch(cursor, "SELECT id_campanha FROM campanha WHERE status <> 'ativa' LIMIT 1")
        # Campanha ativa com hoje no período; se não houver, é criada nesta transação (desfeita no final)
        cursor.execute("INSERT INTO campanha (titulo, status, data_inicio, data_fim, meta_arrecadacao, cnpj) "
                       "VALUES ('Campanha de teste', 'ativa', %s, %s, 100, %s) RETURNING id_campanha",
                       (today - timedelta(days=1), today + timedelta(days=30), inst_cnpj))
        active_campaign, = cursor.fetchone()

        cases = [
            ("CRUD", "Doadores: inserir, consultar, atualizar e excluir", "aceito",
             crud_cycle(MODULES["doador"], {'cpf': '12345678900', 'nome': 'Doador Teste', 'data_nascimento': None,
                        'email': 'doador.teste@example.com', 'telefone': None, 'end_rua': None, 'end_numero': None,
                        'end_complemento': None, 'end_bairro': None, 'end_cidade': 'Fortaleza', 'end_estado': 'CE',
                        'end_cep': '60000000'}, ('nome', 'Doador Teste Alterado'))),
            ("CRUD", "Instituições: inserir, consultar, atualizar e excluir", "aceito",
             crud_cycle(MODULES["instituicao"], {'cnpj': '12345678000100', 'nome': 'Instituição Teste',
                        'data_cadastro': today, 'email': 'instituicao.teste@example.org', 'telefone': None,
                        'end_rua': None, 'end_numero': None, 'end_complemento': None, 'end_bairro': None,
                        'end_cidade': None, 'end_estado': None, 'end_cep': None}, ('nome', 'Instituição Alterada'))),
            ("CRUD", "Campanhas: inserir, consultar, atualizar e excluir", "aceito",
             crud_cycle(MODULES["campanha"], {'cnpj': inst_cnpj, 'titulo': 'Campanha Teste', 'descricao': None,
                        'data_inicio': today, 'data_fim': today + timedelta(days=30), 'meta_arrecadacao': 500.0,
                        'status': 'ativa'}, ('titulo', 'Campanha Alterada'))),
            ("CRUD", "Doações: inserir, consultar, atualizar e excluir", "aceito",
             crud_cycle(MODULES["doacao"], {'cpf': donor_cpf, 'id_campanha': active_campaign, 'data': today,
                        'valor': 25.0, 'status': 'pendente', 'mensagem': None}, ('status', 'confirmada'))),
            ("RN1", "Doação com valor zero", "bloqueado (ck_doacao_valor)",
             execute("INSERT INTO doacao (data, valor, status, cpf, id_campanha) VALUES (%s, 0, 'pendente', %s, %s)",
                     (today, donor_cpf, active_campaign))),
            ("RN2", "Campanha com meta zero", "bloqueado (ck_campanha_meta)",
             execute("UPDATE campanha SET meta_arrecadacao = 0 WHERE id_campanha = %s", (active_campaign,))),
            ("RN3", "Campanha com fim antes do início", "bloqueado (ck_campanha_datas)",
             execute("UPDATE campanha SET data_fim = data_inicio - 1 WHERE id_campanha = %s", (active_campaign,))),
            ("RN4", "Doador com CPF repetido", "bloqueado (pk_doador)",
             execute("INSERT INTO doador (cpf, nome, email) VALUES (%s, 'Repetido', 'novo.email@example.com')",
                     (donor_cpf,))),
            ("RN4", "Doador com e-mail repetido", "bloqueado (uq_doador_email)",
             execute("INSERT INTO doador (cpf, nome, email) VALUES ('12345678911', 'Repetido', %s)", (donor_email,))),
            ("RN4", "Instituição com e-mail repetido", "bloqueado (uq_instituicao_email)",
             execute("INSERT INTO instituicao (cnpj, nome, email) VALUES ('12345678000111', 'Repetida', %s)",
                     (inst_email,))),
            ("RN5", "Doação para campanha ativa, dentro do período", "aceito", rn5(active_campaign, today)),
            ("RN5", "Doação para campanha encerrada ou cancelada", "bloqueado (RN5)", rn5(closed_campaign, today)),
            ("RN5", "Doação com data fora do período da campanha", "bloqueado (RN5)",
             rn5(active_campaign, today + timedelta(days=60))),
            ("RN6", "Doação para doador inexistente", "bloqueado (fk_doacao_doador)",
             execute("INSERT INTO doacao (data, valor, status, cpf, id_campanha) VALUES (%s, 10, 'pendente', "
                     "'00000000000', %s)", (today, active_campaign))),
            ("RN6", "Excluir instituição com campanhas", "bloqueado (fk_campanha_inst)",
             execute("DELETE FROM instituicao WHERE cnpj = %s", (inst_cnpj,))),
            ("RN6", "Excluir campanha com doações", "bloqueado (fk_doacao_campanha)",
             execute("DELETE FROM campanha WHERE id_campanha = %s", (donated_campaign,))),
            ("RN7", "Campanha com status inválido", "bloqueado (ck_campanha_status)",
             execute("UPDATE campanha SET status = 'pausada' WHERE id_campanha = %s", (active_campaign,))),
            ("RN7", "Doação com status inválido", "bloqueado (ck_doacao_status)",
             execute("INSERT INTO doacao (data, valor, status, cpf, id_campanha) VALUES (%s, 10, 'estornada', %s, %s)",
                     (today, donor_cpf, active_campaign))),
            ("RN8", "Arrecadado = soma das doações confirmadas (todas as campanhas)", "aceito", rn8_consistent),
        ]
        for rule, scenario, expected, action in cases:
            obtained = outcome(action, cursor)
            rows.append({"Regra": rule, "Cenário": scenario, "Esperado": expected, "Obtido": obtained,
                         "Resultado": "✅" if obtained == expected else "❌"})
    finally:
        test_con.rollback()   # desfaz tudo: nenhum dado de teste fica no banco
        test_con.close()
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
        return make_alert(f'Erro ao executar os testes: {e}')
    passed = (df["Resultado"] == "✅").sum()
    summary = make_alert(f"{passed} de {len(df)} casos com o resultado esperado. "
                         "Nenhum dado foi alterado (ROLLBACK).",
                         'success' if passed == len(df) else 'danger')
    table = pn.widgets.Tabulator(df, show_index=False, disabled=True, sizing_mode='stretch_width',
                                 layout='fit_data_stretch', widths={'Cenário': 380, 'Resultado': 90})
    return pn.Column(summary, table, sizing_mode='stretch_width')

def create_tests_view():
    return pn.Column(
        pn.pane.Markdown("### 🧪 Testes dos CRUDs e das Regras de Negócio"),
        pn.pane.Markdown("**CRUD**: cada módulo insere, consulta, atualiza e exclui um registro de teste, "
                         "com as mesmas funções usadas nas telas. **RN1 a RN8**: cada caso tenta uma operação "
                         "e compara o resultado com o esperado (aceita ou bloqueada pela restrição ou regra indicada)."),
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


# Liga os botões da Home às funções de navegação (k=key fixa o módulo de cada botão)
for key, button in btn_go_module.items():
    button.on_click(lambda event, k=key: go_to_module(k))
btn_go_tests.on_click(lambda event: go_to_tests())
btn_go_overview.on_click(lambda event: go_to_overview())


# Exibe a Home ao iniciar
go_to_home()


# App principal: título + área dinâmica. .servable() é o objeto publicado pelo `panel serve`
pn.Column(
    pn.pane.Markdown("# 🐾 Sistema de Doações"),
    main_area
).servable()
