# Sistema de Doações: CRUD no Jupyter Notebook

Trabalho da disciplina **Fundamentos de Bancos de Dados** (UFC), Etapa 2: projeto e implementação de um banco de dados PostgreSQL para um sistema de doações, com interfaces CRUD feitas em Python (Jupyter Notebook + Panel).

O sistema registra **doadores**, **instituições**, as **campanhas** criadas pelas instituições e as **doações** feitas pelos doadores às campanhas. As campanhas são voltadas principalmente à causa animal.

Repositório base da disciplina: https://github.com/liviaalmada/conexao-bd

# Estrutura do repositório

O sistema é formado por **três projetos independentes** do mesmo contexto (`doacoes/`, `instituicao/` e `campanhas/`), cada um em sua pasta e executável sozinho, e pela aplicação `geral/`, que os unifica. Todos usam o **mesmo banco** (`doacoes`, PostgreSQL na porta 5433), o mesmo layout de tela (tela inicial, CRUD com controles à esquerda e tabela à direita, gráficos) e o mesmo padrão de código.

| Pasta | Tabelas | Interfaces |
| --- | --- | --- |
| [`doacoes/`](doacoes) | `doador` e `doacao` | `CRUD_doador.ipynb` (doadores) e `CRUD_doador_app` (doações, com a RN5) |
| [`instituicao/`](instituicao) | `instituicao` | `CRUD_instituicao.ipynb` e `CRUD_instituicao_app` |
| [`campanhas/`](campanhas) | `campanha` | `CRUD_campanha.ipynb` e `CRUD_campanha_app` |
| [`geral/`](geral) | as quatro (pelos projetos) | `CRUD_geral_app`: unifica os três projetos, carregando as interfaces deles, com testes do CRUD de cada um (RN1 a RN8) e visão geral |

Em cada módulo, o notebook `CRUD_<tabela>.ipynb` é a versão simples (formulário único) e o `CRUD_<tabela>_app` é a versão com abas (Consultar, Cadastrar, Atualizar / Excluir), em notebook (`.ipynb`) e em script (`.py`) com o mesmo código. Cada pasta tem um README com os detalhes do módulo.

```
doacoes/
├── init.sql                  # inicializa o banco: executa os dois scripts abaixo
├── scripts/
│   ├── 01_criacao.sql        # tabelas, restrições, índices e visão
│   └── 02_povoamento.sql     # dados fictícios
├── docker-compose.yml        # PostgreSQL 16 em container (porta 5433)
├── .env-example              # modelo do arquivo .env
├── requirements.txt          # dependências Python
├── CRUD_doador.ipynb         # CRUD da tabela doador
├── CRUD_doador_app.ipynb     # CRUD da tabela doacao (verifica a RN5)
├── CRUD_doador_app.py        # mesma aplicação do CRUD_doador_app.ipynb, em script Python
└── docs/
    ├── Modelo_ER.png
    └── Modelo_Relacional.png
instituicao/                  # mesma organização: init.sql, scripts/, docker-compose.yml, CRUD_instituicao*
campanhas/                    # mesma organização: init.sql, scripts/, docker-compose.yml, CRUD_campanha*
geral/                        # CRUD_geral_app (.ipynb e .py): carrega as interfaces dos três projetos
jdbc-dao/                     # exemplo em Java (JDBC + DAO) do repositório base, não usado neste projeto
```

Os scripts `init.sql`, `01_criacao.sql` e `02_povoamento.sql` são iguais em `doacoes/`, `instituicao/` e `campanhas/`, para que cada módulo possa criar o banco sozinho. Uma alteração no esquema deve ser repetida nas três pastas.

# Pré-requisitos

1. Python 3
2. Docker com Docker Compose (ou um PostgreSQL instalado na máquina)
3. VS Code com a extensão Jupyter e o pacote `ipykernel`, caso deseje executar os notebooks pelo editor

# Passo a passo

1. Clone o repositório e acesse a pasta do módulo desejado (os passos são os mesmos em `doacoes`, `instituicao`, `campanhas` e `geral`; o exemplo usa `doacoes`):

    ```bash
    git clone https://github.com/julianascimento4/conexao-bd.git
    cd conexao-bd/doacoes
    ```

2. Crie e ative um ambiente virtual.

    Linux / macOS / WSL:

    ```bash
    python3 -m venv venv
    source venv/bin/activate
    ```

    Windows:

    ```bash
    python -m venv venv
    venv\Scripts\activate
    ```

3. Instale as dependências (as versões estão fixadas no `requirements.txt`):

    ```bash
    pip install -r requirements.txt
    ```

4. Crie o arquivo `.env` a partir do `.env-example` e informe a senha do banco:

    ```dotenv
    DB_HOST=localhost
    DB_PORT=5433
    DB_NAME=doacoes
    DB_USER=postgres
    DB_PASS=sua_senha
    ```

    O `.env` já está no `.gitignore`, para que a senha não seja enviada ao GitHub.

## Criando o banco de dados

**Com Docker (recomendado).** O container usa a porta **5433** da máquina, para não conflitar com um PostgreSQL local na porta padrão 5432:

```bash
docker compose up -d
```

Os `docker-compose.yml` de `doacoes/`, `instituicao/` e `campanhas/` têm o mesmo nome de projeto (`name: sistema_doacoes`). Por isso, o comando pode ser executado em qualquer uma dessas pastas: todas usam o mesmo container (`postgres_fbd`) e o mesmo volume (`sistema_doacoes_postgres_data`), ou seja, o mesmo banco. A pasta `geral/` não tem `docker-compose.yml` e usa esse mesmo banco.

Na primeira criação do volume, o PostgreSQL executa o `init.sql` automaticamente, criando e povoando o banco. Para recriar o banco do zero:

```bash
docker compose down -v
docker compose up -d
```

**Sem Docker.** Crie o banco e execute o `init.sql` (ajuste a porta se necessário):

```bash
createdb -h localhost -p 5433 -U postgres doacoes
psql -h localhost -p 5433 -U postgres -d doacoes -f init.sql
```

O `init.sql` inclui os dois scripts da pasta `scripts/` com o comando `\ir` do psql. Eles também podem ser executados separadamente, nesta ordem: `01_criacao.sql` e depois `02_povoamento.sql`. O script de criação apaga e recria as tabelas, então pode ser executado mais de uma vez.

## Executando as interfaces

Dentro da pasta de cada módulo, com o ambiente virtual ativado e o `.env` configurado. No módulo `doacoes/`:

```bash
panel serve CRUD_doador.ipynb --autoreload --show
panel serve CRUD_doador_app.ipynb --autoreload --show
```

A interface de doações também tem uma versão em script, com o mesmo código do notebook:

```bash
panel serve CRUD_doador_app.py --autoreload --show
```

Cada interface abre no navegador com uma tela inicial, uma tela de CRUD (formulário à esquerda e tabela à direita) e uma tela de gráficos.

Na interface de doações, as operações ficam em abas separadas:

- **Consultar**: filtros opcionais e combináveis por nº da doação, nome do doador (ou parte) e instituição;
- **Cadastrar**: dados da nova doação (a RN5 é verificada antes do INSERT);
- **Atualizar / Excluir**: carrega a doação pelo nº ou com um clique na linha da tabela; permite mudar campanha, data, valor, status e mensagem.

Valor, Status e Mensagem também podem ser editados direto na tabela: clique na célula, altere e tecle Enter. A alteração é gravada no banco na hora; se for inválida (por exemplo, valor zero), a célula volta ao valor anterior e um aviso é exibido.

Nos demais módulos, troque o nome do arquivo:

```bash
cd ../instituicao && panel serve CRUD_instituicao_app.py --autoreload --show
cd ../campanhas   && panel serve CRUD_campanha_app.py --autoreload --show
cd ../geral       && panel serve CRUD_geral_app.py --autoreload --show
```

Para usar os três projetos em uma única tela, use a aplicação **geral**: cada botão abre a interface do próprio projeto, e a tela 🧪 Testes executa o CRUD de cada projeto (com as funções dele) e as regras RN1 a RN8 em uma transação desfeita no final, sem alterar os dados.

# Modelo de dados

| Tabela | Chave primária | Chaves estrangeiras |
| --- | --- | --- |
| `doador` | `cpf` | |
| `instituicao` | `cnpj` | |
| `campanha` | `id_campanha` (SERIAL) | `cnpj` → `instituicao` |
| `doacao` | `id_doacao` (SERIAL) | `cpf` → `doador`, `id_campanha` → `campanha` |

O atributo derivado **valor arrecadado** de cada campanha não é armazenado: ele é calculado pela visão `vw_campanha_arrecadacao`.

Os diagramas estão em [docs/Modelo_ER.png](doacoes/docs/Modelo_ER.png) e [docs/Modelo_Relacional.png](doacoes/docs/Modelo_Relacional.png).

# Regras de negócio

| Regra | Descrição | Onde é garantida |
| --- | --- | --- |
| RN1 | Valor da doação maior que zero | Banco: `CHECK (valor > 0)` |
| RN2 | Meta da campanha maior que zero | Banco: `CHECK (meta_arrecadacao > 0)` |
| RN3 | Data de fim não anterior à de início | Banco: `CHECK (data_fim >= data_inicio)` |
| RN4 | CPF/CNPJ identificam doador e instituição; e-mail único | Banco: `PRIMARY KEY` e `UNIQUE` |
| RN5 | Campanha só recebe doações se estiver ativa e dentro do período | Aplicação: `doacoes/CRUD_doador_app` (também usado pela `geral/`), antes do INSERT e do UPDATE |
| RN6 | Campanhas e doações sempre ligadas a registros existentes | Banco: `FOREIGN KEY` + `NOT NULL` (`ON DELETE RESTRICT`) |
| RN7 | Status só com valores válidos | Banco: `CHECK (status IN (...))` |
| RN8 | Valor arrecadado considera apenas doações confirmadas | Banco: visão `vw_campanha_arrecadacao` |

A RN5 compara a doação com dados de outra tabela (`campanha`), o que um `CHECK` não consegue fazer. Por isso, antes de gravar, a aplicação executa:

```sql
SELECT COUNT(*)
  FROM campanha
 WHERE id_campanha = ?
   AND status = 'ativa'
   AND ? BETWEEN data_inicio AND data_fim;   -- data da doação
```

Se o resultado for zero, a doação não é registrada e o usuário é avisado. Na atualização, a verificação é refeita apenas quando a campanha ou a data mudam; alterar só o status (por exemplo, confirmar uma doação pendente) continua permitido.

# Como os notebooks funcionam

## Conexão com o banco

As credenciais são lidas do `.env` com `python-dotenv`. O `psycopg2` é usado nas escritas (INSERT, UPDATE e DELETE, com `commit` e `rollback`), e o pandas faz as consultas:

```python
load_dotenv()
DB_PORT = os.getenv('DB_PORT', '5432')

con = pg.connect(host=DB_HOST, port=DB_PORT, dbname=DB_NAME, user=DB_USER, password=DB_PASS)
cnx = f'postgresql://{DB_USER}:{DB_PASS}@{DB_HOST}:{DB_PORT}/{DB_NAME}'
```

Todas as consultas usam **parâmetros** (`%s` no psycopg2, `:nome` no SQLAlchemy), e nunca concatenam na string SQL o valor digitado pelo usuário. Isso evita SQL injection.

## Botões e tabela interativa

Os quatro botões (Consultar, Inserir, Atualizar e Excluir) são ligados à função `table_creator` com `pn.bind`. A cada clique, o Panel executa a função de novo, e o botão clicado chega como `True`:

```python
def table_creator(query, insert, update, delete, w):
    if query: return on_query(w)
    if insert: return on_insert(w)
    if update: return on_update(w)
    if delete: return on_delete(w)

pn.bind(table_creator, btn_query, btn_insert, btn_update, btn_delete, form_widgets)
```

A ordem dos botões no `pn.bind` precisa ser a mesma dos parâmetros da função. Cada `on_*` devolve uma tabela (`pn.widgets.Tabulator`) com o resultado ou um alerta (`pn.pane.Alert`) com a mensagem de erro.

# Padrão dos módulos

Padrão de código: identificadores (variáveis, funções, apelidos de SQL) em inglês; comentários e textos da interface em português. Os nomes de tabelas e colunas seguem o esquema do banco.

Os módulos `doacoes/`, `instituicao/` e `campanhas/` seguem a mesma estrutura de notebook; para criar o CRUD de uma nova tabela a partir de um deles:

| O que mudar | Onde |
| --- | --- |
| Nome do arquivo | `CRUD_<tabela>.ipynb` e `CRUD_<tabela>_app` |
| Widgets de entrada | `create_form_widgets()` (versão simples) ou `create_*_widgets()` (versão com abas): um widget por coluna |
| Queries SQL | `query_all`, `on_query`, `on_insert`, `on_update`, `on_delete`: nomes da tabela e das colunas |
| Regras da aplicação | Verificações que o banco não faz sozinho (como a RN5 em `doacao`) |
| Botões | **Não precisa mudar** |
| `table_creator` / `pn.bind` | **Não precisa mudar** |

A aplicação `geral/` não reimplementa os CRUDs: ela executa a interface de cada projeto em um módulo próprio e exibe o `main_area` dele. Para incluir um novo projeto, crie a pasta seguindo este padrão e acrescente uma entrada no dicionário `PROJECTS` do `CRUD_geral_app`. O `.servable()` ao final de cada interface só é chamado quando o arquivo é executado diretamente, o que mantém o projeto utilizável sozinho e dentro da aplicação geral.

# Dados fictícios

O `02_povoamento.sql` insere 5 instituições, 10 campanhas, 100 doadores e 74 doações. Todos os dados são fictícios:

- os nomes e CPFs dos doadores foram aproveitados do exemplo original do repositório base;
- os CPFs e CNPJs têm o formato esperado, mas os dígitos verificadores não conferem, então não correspondem a documentos reais;
- os e-mails usam o domínio `example.com`, reservado para exemplos.

# Vídeos de referência

Tutoriais do repositório base:

- https://youtu.be/ixW90j1OKSc?si=53Xc-iBEQliYYrtq
- https://youtu.be/uGx9DCFFHu0
