# Sistema de Doações: CRUD de Campanhas

Projeto da disciplina **Fundamentos de Bancos de Dados** (UFC) com as interfaces CRUD da tabela **`campanha`** do banco `doacoes` (PostgreSQL), feitas em Python (Jupyter Notebook + Panel).

As campanhas são criadas pelas **instituições** parceiras, têm um período e uma meta de arrecadação e recebem **doações**, voltadas principalmente à causa animal. Este projeto segue o mesmo layout e a mesma padronização dos projetos [`doacoes/`](../doacoes) e [`instituicao/`](../instituicao). Os três usam o **mesmo banco de dados**.

# Estrutura

```
campanhas/
├── init.sql                    # inicializa o banco: executa os dois scripts abaixo
├── scripts/
│   ├── 01_criacao.sql          # tabelas, restrições, índices e visão
│   └── 02_povoamento.sql       # dados fictícios
├── docker-compose.yml          # PostgreSQL 16 em container (porta 5433)
├── .env-example                # modelo do arquivo .env
├── requirements.txt            # dependências Python
├── CRUD_campanha.ipynb         # CRUD da tabela campanha (formulário único)
├── CRUD_campanha_app.ipynb     # CRUD da tabela campanha (abas, edição na tabela, acompanhamento)
└── CRUD_campanha_app.py        # mesma aplicação do CRUD_campanha_app.ipynb, em script Python
```

# Passo a passo

1. Acesse a pasta do projeto:

    ```bash
    cd conexao-bd/campanhas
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

**Se o banco de outro módulo (`doacoes/` ou `instituicao/`) já estiver rodando**, não é preciso fazer nada: este projeto usa o mesmo banco `doacoes`, na porta 5433. Os `docker-compose.yml` dos módulos usam o mesmo nome de projeto (`sistema_doacoes`), então `docker compose up -d` em qualquer uma das pastas usa o mesmo container (`postgres_fbd`) e o mesmo volume de dados.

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
panel serve CRUD_campanha.ipynb --autoreload --show
panel serve CRUD_campanha_app.ipynb --autoreload --show
```

A aplicação também tem uma versão em script, com o mesmo código do notebook:

```bash
panel serve CRUD_campanha_app.py --autoreload --show
```

Cada interface abre no navegador com uma tela inicial, uma tela de CRUD (controles à esquerda e tabela à direita) e uma tela de gráficos.

**`CRUD_campanha.ipynb`**: um único formulário com os botões Consultar, Inserir, Atualizar, Excluir e Limpar campos. A consulta busca pelo nº, por parte do título ou lista todas; quando encontra uma única campanha, preenche o formulário para edição. No cadastro, o nº é gerado pelo banco e preenchido no formulário.

**`CRUD_campanha_app`**: as operações ficam em abas separadas:

- **Consultar**: filtros opcionais e combináveis por nº, título (ou parte), instituição e status;
- **Cadastrar**: instituição responsável, título, descrição, período, meta e status;
- **Atualizar / Excluir**: carrega a campanha pelo nº ou com um clique na linha da tabela, mostra a instituição e o resumo da arrecadação e permite alterar título, descrição, período, meta e status. A exclusão exige marcar a confirmação.

A tabela mostra, para cada campanha, a meta, o valor arrecadado, o percentual da meta (em barra) e a quantidade de doações confirmadas, com as campanhas ativas primeiro. Título, Status e Meta também podem ser editados direto na tabela: clique na célula, altere e tecle Enter. A alteração é gravada no banco na hora; se for inválida (por exemplo, meta zero ou título vazio), a célula volta ao valor anterior e um aviso é exibido.

A tela de acompanhamento mostra um cartão por campanha (instituição, status, período, arrecadado x meta e barra de progresso) e um gráfico de campanhas por status.

# Tabela `campanha`

| Coluna | Tipo | Restrições |
| --- | --- | --- |
| `id_campanha` | SERIAL | PK, gerado pelo banco |
| `titulo` | VARCHAR(120) | NOT NULL |
| `descricao` | TEXT | |
| `status` | VARCHAR(10) | NOT NULL, padrão `'ativa'`; `ativa`, `encerrada` ou `cancelada` (`CHECK`) |
| `data_inicio`, `data_fim` | DATE | NOT NULL; `data_fim >= data_inicio` (`CHECK`) |
| `meta_arrecadacao` | NUMERIC(12,2) | NOT NULL; maior que zero (`CHECK`) |
| `cnpj` | CHAR(14) | NOT NULL; FK para `instituicao` (`ON DELETE RESTRICT ON UPDATE CASCADE`) |

O **valor arrecadado** não é uma coluna: é um atributo derivado, calculado pela visão `vw_campanha_arrecadacao` como a soma das doações confirmadas.

# Regras de negócio aplicadas às campanhas

| Regra | Descrição | Onde é garantida |
| --- | --- | --- |
| RN2 | Meta de arrecadação maior que zero | Banco: `CHECK`; a aplicação valida antes de gravar |
| RN3 | Data de fim não anterior à de início | Banco: `CHECK`; a aplicação valida antes de gravar |
| RN5 | Campanha só recebe doações se estiver ativa e dentro do período | Aplicação de doações (`doacoes/CRUD_doador_app`); aqui, encerrar ou cancelar a campanha faz com que ela deixe de receber doações |
| RN6 | Toda campanha pertence a uma instituição existente; doações apontam para campanhas existentes | Banco: `FOREIGN KEY` + `NOT NULL` com `ON DELETE RESTRICT`: campanha com doações não pode ser excluída |
| RN7 | Status só com valores válidos | Banco: `CHECK`; na interface, o status é escolhido em uma lista |
| RN8 | Valor arrecadado considera apenas doações confirmadas | Banco: visão `vw_campanha_arrecadacao`, usada na tabela, nos cartões e nos gráficos |

# Adaptação da versão original

Este projeto partiu de uma primeira versão do CRUD de campanhas, feita em Tkinter (`banco.py` e `crudFrancilene.py`), que não está no repositório: ela seguia um esquema diferente do banco atual e tinha a senha do banco escrita no código. A tabela abaixo resume as adaptações:

| Versão original | Projeto atual |
| --- | --- |
| Senha do banco escrita no código | Credenciais lidas do `.env` (fora do repositório) |
| Colunas `meta_valor`, `situacao`, `cnpj_instituicao` | Colunas `meta_arrecadacao`, `status`, `cnpj` do esquema |
| Nº da campanha gerado pelo horário (`"C" + timestamp`) | `SERIAL`, gerado pelo banco e devolvido com `RETURNING` |
| Situação gravada como `"ATIVA"` | Status `ativa`, `encerrada` ou `cancelada` (RN7), escolhido em lista |
| Sem período da campanha | `data_inicio` e `data_fim`, validadas pela RN3 |
| Arrecadado somando todas as doações | Somente doações confirmadas, pela visão `vw_campanha_arrecadacao` (RN8) |
| Excluir campanha apagava também as doações | Exclusão bloqueada se houver doações (RN6), preservando o histórico; a campanha é encerrada ou cancelada |
| Cartões com barra de progresso (Tkinter) | Cartões com `pn.indicators.Progress` na tela de acompanhamento e coluna "% da meta" em barra na tabela |
| Editar título e meta; confirmar antes de excluir | Título, Status e Meta editáveis na tabela; aba Atualizar com todos os campos; caixa de confirmação para excluir |
| Instituição escolhida em lista (Combobox) | Instituição escolhida em lista (`Select`), com o CNPJ gravado como FK |

O cadastro de doadores e instituições e o registro de doações, presentes na versão original, ficam nos projetos próprios: `doacoes/` (doadores e doações) e `instituicao/` (instituições).

# Padrão de código

Identificadores (variáveis, funções, apelidos de SQL) em inglês; comentários e textos da interface em português. Os nomes de tabelas e colunas seguem o esquema do banco.

Todas as consultas usam **parâmetros** (`%s` no psycopg2, `:nome` no SQLAlchemy) e nunca concatenam na string SQL o valor digitado pelo usuário, o que evita SQL injection.

O `CRUD_campanha_app.py` deve ficar em sincronia com o `CRUD_campanha_app.ipynb`: o código é o mesmo, sem a célula de pré-visualização (`df.head()`), que só tem efeito no Jupyter.

Os dados são fictícios: nomes, CNPJs e endereços foram inventados, e os e-mails usam os domínios reservados `example.com` e `example.org`.
