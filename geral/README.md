# Sistema de Doações: Aplicação Geral

Aplicação que reúne o CRUD das quatro tabelas do banco `doacoes` (**doadores**, **instituições**, **campanhas** e **doações**) em telas iguais, com o mesmo layout dos módulos [`doacoes/`](../doacoes), [`instituicao/`](../instituicao) e [`campanhas/`](../campanhas). Serve para testar todos os CRUDs e as regras de negócio de forma uniforme e direta.

# Estrutura

```
geral/
├── .env-example          # modelo do arquivo .env
├── requirements.txt      # dependências Python
├── CRUD_geral_app.ipynb  # aplicação geral (CRUD de todas as tabelas, testes e visão geral)
└── CRUD_geral_app.py     # mesma aplicação, em script Python
```

Esta pasta não tem scripts SQL próprios: o banco é o mesmo dos módulos e é criado pelo `init.sql` do projeto `doacoes/`.

# Execução

1. Banco de dados: se ele ainda não existir, crie-o a partir da pasta `doacoes/` (Docker ou `psql`), conforme o README principal:

    ```bash
    cd conexao-bd/doacoes
    docker compose up -d
    # ou, sem Docker:
    psql -h localhost -p 5433 -U postgres -d doacoes -f init.sql
    ```

2. Ambiente virtual, dependências e `.env`:

    ```bash
    cd conexao-bd/geral
    python3 -m venv venv
    source venv/bin/activate        # Windows: venv\Scripts\activate
    pip install -r requirements.txt
    cp .env-example .env            # e informe a senha em DB_PASS
    ```

3. Aplicação:

    ```bash
    panel serve CRUD_geral_app.py --autoreload --show
    # ou
    panel serve CRUD_geral_app.ipynb --autoreload --show
    ```

# Telas

**Tela inicial**: um botão por módulo (🙋 Doadores, 🏛️ Instituições, 📣 Campanhas, 💰 Doações), mais 🧪 Testes e 📊 Visão Geral.

**CRUD (igual nos quatro módulos)**: abas à esquerda e tabela à direita.

- **Consultar**: um único campo de busca, procurado em várias colunas (por exemplo, nome, CPF, e-mail e cidade do doador). Vazio, lista todos os registros.
- **Cadastrar**: uma entrada por coluna; campos obrigatórios marcados com `*`. Chaves estrangeiras são escolhidas em listas (doador, instituição, campanha).
- **Atualizar / Excluir**: carrega o registro pela chave (CPF, CNPJ ou nº) ou com um clique na linha da tabela. A exclusão exige marcar a confirmação.

**🧪 Testes**: com um clique, executa 19 casos e mostra o esperado, o obtido e o resultado de cada um:

| Grupo | Casos |
| --- | --- |
| CRUD | Para cada módulo: inserir, consultar, atualizar, consultar, excluir e consultar um registro de teste |
| RN1 a RN3 | Valor zero, meta zero e fim antes do início: bloqueados pelos `CHECK`s |
| RN4 | CPF repetido, e-mail de doador repetido e e-mail de instituição repetido: bloqueados por `PRIMARY KEY` e `UNIQUE` |
| RN5 | Doação aceita em campanha ativa e no período; bloqueada em campanha encerrada ou fora do período |
| RN6 | Doação para doador inexistente e exclusão de instituição com campanhas ou de campanha com doações: bloqueadas pelas FKs |
| RN7 | Status inválido de campanha e de doação: bloqueados pelos `CHECK`s |
| RN8 | Valor arrecadado da visão igual à soma das doações confirmadas, em todas as campanhas |

Os testes usam uma conexão própria e uma única transação, desfeita no final (`ROLLBACK`): **nenhum dado é alterado**. Cada caso roda em um `SAVEPOINT`, para que um erro esperado não interrompa os demais.

**📊 Visão Geral**: totais de doadores, instituições, campanhas ativas, doações e valor arrecadado, e o percentual da meta atingido por campanha.

# Como funciona

Cada tabela é descrita uma única vez no dicionário `MODULES`: colunas, tipos de entrada, campos obrigatórios, chave primária, `SELECT` exibido e colunas da busca. Widgets, telas e comandos SQL (`INSERT`, `UPDATE`, `DELETE`) são gerados a partir dessa descrição. Por isso os quatro módulos se comportam da mesma forma, e incluir uma tabela nova exige apenas uma nova entrada em `MODULES`.

As escritas passam sempre por `insert_record`, `update_record` e `delete_record`, usadas tanto pelas telas quanto pelos testes. Antes do banco, essas funções validam os campos e, nas doações, verificam a RN5. As demais regras ficam no banco, e o erro é traduzido pelo nome da restrição violada (`e.diag.constraint_name`): por exemplo, `ck_doacao_valor` vira "RN1: o valor da doação deve ser maior que zero".

Nomes de tabelas e colunas vêm de `MODULES`, fixos no código; todo valor digitado é enviado como parâmetro (`%s` no psycopg2, `:nome` no SQLAlchemy), o que evita SQL injection.

Padrão de código: identificadores em inglês; comentários e textos da interface em português. O `CRUD_geral_app.py` deve ficar em sincronia com o `CRUD_geral_app.ipynb`.
