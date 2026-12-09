# Sistema de Doações: CRUD de Instituições

Projeto da disciplina **Fundamentos de Bancos de Dados** (UFC) com as interfaces CRUD da tabela **`instituicao`** do banco `doacoes` (PostgreSQL), feitas em Python (Jupyter Notebook + Panel).

As instituições são as organizações parceiras que criam as **campanhas** de doação, voltadas principalmente à causa animal. Este projeto segue o mesmo layout e a mesma padronização do projeto da pasta [`doacoes/`](../doacoes), que trata de doadores e doações. Os dois usam o **mesmo banco de dados**.

# Estrutura

```
instituicao/
├── init.sql                      # inicializa o banco: executa os dois scripts abaixo
├── scripts/
│   ├── 01_criacao.sql            # tabelas, restrições, índices e visão
│   └── 02_povoamento.sql         # dados fictícios
├── docker-compose.yml            # PostgreSQL 16 em container (porta 5433)
├── .env-example                  # modelo do arquivo .env
├── requirements.txt              # dependências Python
├── CRUD_instituicao.ipynb        # CRUD da tabela instituicao (formulário único)
├── CRUD_instituicao_app.ipynb    # CRUD da tabela instituicao (abas, edição na tabela, gráficos)
└── CRUD_instituicao_app.py       # mesma aplicação do CRUD_instituicao_app.ipynb, em script Python
```

# Passo a passo

1. Acesse a pasta do projeto:

    ```bash
    cd conexao-bd/instituicao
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

**Se o banco de outro módulo (`doacoes/` ou `campanhas/`) já estiver rodando**, não é preciso fazer nada: este projeto usa o mesmo banco `doacoes`, na porta 5433. Os `docker-compose.yml` dos módulos usam o mesmo nome de projeto (`sistema_doacoes`), então `docker compose up -d` em qualquer uma das pastas usa o mesmo container (`postgres_fbd`) e o mesmo volume de dados.

**Com Docker (recomendado).** O container usa a porta **5433** da máquina, para não conflitar com um PostgreSQL local na porta padrão 5432:

```bash
docker compose up -d
```

Na primeira criação do volume, o PostgreSQL executa o `init.sql` automaticamente, criando e povoando o banco.

**Sem Docker.** Crie o banco e execute o `init.sql` (ajuste a porta se necessário):

```bash
createdb -h localhost -p 5433 -U postgres doacoes
psql -h localhost -p 5433 -U postgres -d doacoes -f init.sql
```

Atenção: o `init.sql` apaga e recria todas as tabelas, voltando aos dados fictícios iniciais. Os dados cadastrados pelas interfaces são perdidos.

## Executando as interfaces

```bash
panel serve CRUD_instituicao.ipynb --autoreload --show
panel serve CRUD_instituicao_app.ipynb --autoreload --show
```

A aplicação também tem uma versão em script, com o mesmo código do notebook:

```bash
panel serve CRUD_instituicao_app.py --autoreload --show
```

Cada interface abre no navegador com uma tela inicial, uma tela de CRUD (controles à esquerda e tabela à direita) e uma tela de gráficos.

**`CRUD_instituicao.ipynb`**: um único formulário com os botões Consultar, Inserir, Atualizar, Excluir e Limpar campos. A consulta busca pelo CNPJ, por parte do nome ou lista todas; quando encontra uma única instituição, preenche o formulário para edição.

**`CRUD_instituicao_app`**: as operações ficam em abas separadas:

- **Consultar**: filtros opcionais e combináveis por CNPJ (ou parte), nome (ou parte) e cidade;
- **Cadastrar**: dados da nova instituição (CNPJ, nome, data de cadastro, e-mail, telefone e endereço);
- **Atualizar / Excluir**: carrega a instituição pelo CNPJ ou com um clique na linha da tabela, mostra quantas campanhas ela tem e permite alterar todos os dados, exceto o CNPJ.

A tabela mostra, para cada instituição, a quantidade de campanhas e quantas estão ativas. Nome, E-mail e Telefone também podem ser editados direto na tabela: clique na célula, altere e tecle Enter. A alteração é gravada no banco na hora; se for inválida (por exemplo, nome vazio ou e-mail repetido), a célula volta ao valor anterior e um aviso é exibido.

A tela de gráficos mostra a arrecadação por instituição (somente doações confirmadas, pela visão `vw_campanha_arrecadacao`) e as campanhas de cada instituição por status.

# Tabela `instituicao`

| Coluna | Tipo | Restrições |
| --- | --- | --- |
| `cnpj` | CHAR(14) | PK; somente 14 dígitos (`CHECK`) |
| `nome` | VARCHAR(120) | NOT NULL |
| `data_cadastro` | DATE | NOT NULL, padrão `CURRENT_DATE` |
| `email` | VARCHAR(100) | NOT NULL, UNIQUE |
| `telefone` | VARCHAR(20) | |
| `end_rua`, `end_numero`, `end_complemento`, `end_bairro`, `end_cidade` | VARCHAR | |
| `end_estado` | CHAR(2) | NULL ou duas letras maiúsculas (`CHECK`) |
| `end_cep` | CHAR(8) | NULL ou 8 dígitos (`CHECK`) |

A tabela `campanha` referencia `instituicao` pela coluna `cnpj` (`ON DELETE RESTRICT ON UPDATE CASCADE`).

# Regras de negócio aplicadas às instituições

| Regra | Descrição | Onde é garantida |
| --- | --- | --- |
| RN4 | O CNPJ identifica a instituição; o e-mail é único | Banco: `PRIMARY KEY` e `UNIQUE`; a aplicação mostra uma mensagem clara em caso de repetição |
| RN6 | Toda campanha pertence a uma instituição existente | Banco: `FOREIGN KEY` + `NOT NULL` com `ON DELETE RESTRICT`: instituição com campanhas não pode ser excluída |
| RN7 | Status da campanha só com valores válidos | Banco: `CHECK`; usado no gráfico de campanhas por status |
| RN8 | Valor arrecadado considera apenas doações confirmadas | Banco: visão `vw_campanha_arrecadacao`; usada no gráfico de arrecadação |

Antes de gravar, a aplicação também valida os campos (CNPJ com 14 dígitos, nome, e-mail e data de cadastro obrigatórios, CEP com 8 dígitos). As máscaras digitadas (`15.881.399/0001-35`, `60000-000`) são removidas, deixando só os dígitos.

# Padrão de código

Identificadores (variáveis, funções, apelidos de SQL) em inglês; comentários e textos da interface em português. Os nomes de tabelas e colunas seguem o esquema do banco.

Todas as consultas usam **parâmetros** (`%s` no psycopg2, `:nome` no SQLAlchemy) e nunca concatenam na string SQL o valor digitado pelo usuário, o que evita SQL injection.

O `CRUD_instituicao_app.py` deve ficar em sincronia com o `CRUD_instituicao_app.ipynb`: o código é o mesmo, sem a célula de pré-visualização (`df.head()`), que só tem efeito no Jupyter.

Os dados são fictícios: nomes, CNPJs e endereços foram inventados, e os e-mails usam os domínios reservados `example.com` e `example.org`.
