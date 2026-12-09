# Sistema de Doações: Aplicação Geral

Aplicação que **unifica os três projetos** do Sistema de Doações ([`doacoes/`](../doacoes), [`instituicao/`](../instituicao) e [`campanhas/`](../campanhas)) em uma única tela, sem duplicar o código deles. Cada projeto continua independente e pode ser executado sozinho; a aplicação geral apenas carrega as interfaces de cada um, testa o CRUD de todos de forma uniforme e mostra uma visão geral da arrecadação.

# Estrutura

```
geral/
├── .env-example          # modelo do arquivo .env
├── requirements.txt      # dependências Python
├── CRUD_geral_app.ipynb  # aplicação geral (projetos, testes e visão geral)
└── CRUD_geral_app.py     # mesma aplicação, em script Python
```

Esta pasta não tem scripts SQL nem interfaces de CRUD próprias: o banco é o mesmo dos projetos, e as telas vêm das pastas deles. Por isso `doacoes/`, `instituicao/` e `campanhas/` devem estar ao lado de `geral/`, como no repositório.

# Projetos unificados

| Botão | Projeto | Interface carregada | Tabela |
| --- | --- | --- | --- |
| 🙋 Doadores | `doacoes/` | `CRUD_doador.ipynb` | `doador` |
| 💰 Doações | `doacoes/` | `CRUD_doador_app.py` | `doacao` |
| 🏛️ Instituições | `instituicao/` | `CRUD_instituicao_app.py` | `instituicao` |
| 📣 Campanhas | `campanhas/` | `CRUD_campanha_app.py` | `campanha` |

Para incluir outro projeto (ou trocar a interface usada), basta editar o dicionário `PROJECTS`.

# Execução

1. Banco de dados: se ele ainda não existir, crie-o a partir da pasta de qualquer projeto (Docker ou `psql`), conforme o README principal:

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

**Painel Geral**: um botão por projeto (🙋 Doadores, 💰 Doações, 🏛️ Instituições, 📣 Campanhas), mais 🧪 Testes e 📊 Visão Geral.

**Projeto**: a área principal do próprio projeto, igual à que ele mostra quando executado sozinho (Home, CRUD e gráficos), com o botão **⬅ Voltar ao Painel Geral** acima. Alterações feitas no projeto aparecem aqui sem mudar a aplicação geral.

**🧪 Testes**: com um clique, executa 23 casos usando as funções de cada projeto e mostra o esperado, o obtido e o resultado:

| Projeto | Casos |
| --- | --- |
| `doacoes/` (doador) | Inserir, atualizar e excluir; CPF repetido (RN4); excluir doador com doações (RN6) |
| `doacoes/` (doação) | Inserir em campanha ativa e no período, atualizar e excluir; campanha encerrada (RN5); valor zero (RN1) |
| `instituicao/` | Inserir, atualizar e excluir; e-mail repetido (RN4); excluir instituição com campanhas (RN6) |
| `campanhas/` | Inserir, atualizar e excluir; meta zero (RN2); fim antes do início (RN3); excluir campanha com doações (RN6) |
| banco | Status de campanha inválido (RN7, `ck_campanha_status`); arrecadado da visão igual à soma das doações confirmadas (RN8) |

Os testes não alteram dados: tudo roda em uma única transação, desfeita no final (`ROLLBACK`).

**📊 Visão Geral**: totais de doadores, instituições, campanhas ativas, doações e valor arrecadado, e o percentual da meta atingido por campanha.

# Como funciona

**Carregamento dos projetos** (`load_project`): o arquivo da interface (`.py`, ou as células de código do `.ipynb`) é executado em um módulo próprio (`types.ModuleType`). Assim cada projeto tem os seus widgets, conexão e funções, sem conflito de nomes com os demais. A aplicação geral exibe o `main_area` do módulo. O carregamento ocorre na primeira vez que o projeto é aberto em cada sessão do navegador.

**Projetos independentes**: o `.servable()` de cada projeto só é chamado quando o arquivo é executado diretamente (no `panel serve` o módulo se chama `bokeh_app_...`; no Jupyter, `__main__`). Quando a aplicação geral carrega o projeto, o módulo tem outro nome, e o app dele não é publicado de novo.

**Testes** (`run_tests`): cada projeto é carregado em uma instância nova, separada das telas abertas. A conexão do projeto é trocada por `TestConnection`, que repassa os comandos a uma conexão de teste: o `commit()` do projeto vira um `SAVEPOINT` e o `rollback()` volta a ele. Os casos preenchem os formulários e chamam `on_insert`, `on_update` e `on_delete`, como um clique nos botões. Um `Alert` como resposta significa operação bloqueada (a mensagem é comparada com a regra esperada); caso contrário, o registro é conferido por `SELECT` na mesma transação. As notificações dos projetos são desligadas durante os testes.

Padrão de código: identificadores em inglês; comentários e textos da interface em português. O `CRUD_geral_app.py` deve ficar em sincronia com o `CRUD_geral_app.ipynb`.
