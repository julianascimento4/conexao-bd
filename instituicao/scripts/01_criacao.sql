-- =====================================================================
-- Sistema de Doações — Script de criação do banco de dados
-- Fundamentos de Bancos de Dados — Etapa 2 (UFC)
-- SGBD: PostgreSQL
--
-- Execução a partir de uma instalação limpa:
--   createdb doacoes
--   psql -d doacoes -f 01_criacao.sql
--   psql -d doacoes -f 02_povoamento.sql
-- (com o docker-compose deste projeto, acrescente: -h localhost -p 5433 -U postgres)
-- =====================================================================

-- Remove estruturas anteriores (permite reexecutar o script).
-- ATENÇÃO: apaga as tabelas e todos os seus dados.
-- A ordem é a inversa das dependências: primeiro quem referencia, depois quem é referenciado.
DROP VIEW  IF EXISTS vw_campanha_arrecadacao;
DROP TABLE IF EXISTS doacao;
DROP TABLE IF EXISTS campanha;
DROP TABLE IF EXISTS instituicao;
DROP TABLE IF EXISTS doador;

-- ---------------------------------------------------------------------
-- DOADOR
-- ---------------------------------------------------------------------
CREATE TABLE doador (
    cpf               CHAR(11)      NOT NULL,
    nome              VARCHAR(100)  NOT NULL,
    data_nascimento   DATE,
    email             VARCHAR(100)  NOT NULL,
    telefone          VARCHAR(20),
    end_rua           VARCHAR(100),
    end_numero        VARCHAR(10),
    end_complemento   VARCHAR(50),
    end_bairro        VARCHAR(60),
    end_cidade        VARCHAR(60),
    end_estado        CHAR(2),
    end_cep           CHAR(8),

    CONSTRAINT pk_doador          PRIMARY KEY (cpf),
    CONSTRAINT uq_doador_email    UNIQUE (email),                          -- RN4
    CONSTRAINT ck_doador_cpf      CHECK (cpf ~ '^[0-9]{11}$'),
    CONSTRAINT ck_doador_cep      CHECK (end_cep IS NULL OR end_cep ~ '^[0-9]{8}$'),
    CONSTRAINT ck_doador_estado   CHECK (end_estado IS NULL OR end_estado ~ '^[A-Z]{2}$')
);

-- ---------------------------------------------------------------------
-- INSTITUICAO
-- ---------------------------------------------------------------------
CREATE TABLE instituicao (
    cnpj              CHAR(14)      NOT NULL,
    nome              VARCHAR(120)  NOT NULL,
    data_cadastro     DATE          NOT NULL DEFAULT CURRENT_DATE,
    email             VARCHAR(100)  NOT NULL,
    telefone          VARCHAR(20),
    end_rua           VARCHAR(100),
    end_numero        VARCHAR(10),
    end_complemento   VARCHAR(50),
    end_bairro        VARCHAR(60),
    end_cidade        VARCHAR(60),
    end_estado        CHAR(2),
    end_cep           CHAR(8),

    CONSTRAINT pk_instituicao         PRIMARY KEY (cnpj),
    CONSTRAINT uq_instituicao_email   UNIQUE (email),                      -- RN4
    CONSTRAINT ck_instituicao_cnpj    CHECK (cnpj ~ '^[0-9]{14}$'),
    CONSTRAINT ck_instituicao_cep     CHECK (end_cep IS NULL OR end_cep ~ '^[0-9]{8}$'),
    CONSTRAINT ck_instituicao_estado  CHECK (end_estado IS NULL OR end_estado ~ '^[A-Z]{2}$')
);

-- ---------------------------------------------------------------------
-- CAMPANHA
-- ---------------------------------------------------------------------
CREATE TABLE campanha (
    id_campanha       SERIAL,
    titulo            VARCHAR(120)  NOT NULL,
    descricao         TEXT,
    status            VARCHAR(10)   NOT NULL DEFAULT 'ativa',
    data_inicio       DATE          NOT NULL,
    data_fim          DATE          NOT NULL,
    meta_arrecadacao  NUMERIC(12,2) NOT NULL,
    cnpj              CHAR(14)      NOT NULL,                              -- participação total em "cria"

    CONSTRAINT pk_campanha        PRIMARY KEY (id_campanha),
    CONSTRAINT fk_campanha_inst   FOREIGN KEY (cnpj)
        REFERENCES instituicao (cnpj)
        ON DELETE RESTRICT ON UPDATE CASCADE,                              -- RN6
    CONSTRAINT ck_campanha_status CHECK (status IN ('ativa', 'encerrada', 'cancelada')),  -- RN7
    CONSTRAINT ck_campanha_meta   CHECK (meta_arrecadacao > 0),            -- RN2
    CONSTRAINT ck_campanha_datas  CHECK (data_fim >= data_inicio)          -- RN3
);

-- ---------------------------------------------------------------------
-- DOACAO
-- ---------------------------------------------------------------------
CREATE TABLE doacao (
    id_doacao         SERIAL,
    data              DATE          NOT NULL DEFAULT CURRENT_DATE,
    valor             NUMERIC(12,2) NOT NULL,
    status            VARCHAR(10)   NOT NULL DEFAULT 'pendente',
    mensagem          VARCHAR(255),
    cpf               CHAR(11)      NOT NULL,                              -- participação total em "realiza"
    id_campanha       INTEGER       NOT NULL,                              -- participação total em "destina-se a"

    CONSTRAINT pk_doacao          PRIMARY KEY (id_doacao),
    CONSTRAINT fk_doacao_doador   FOREIGN KEY (cpf)
        REFERENCES doador (cpf)
        ON DELETE RESTRICT ON UPDATE CASCADE,                              -- RN6
    CONSTRAINT fk_doacao_campanha FOREIGN KEY (id_campanha)
        REFERENCES campanha (id_campanha)
        ON DELETE RESTRICT ON UPDATE CASCADE,                              -- RN6
    CONSTRAINT ck_doacao_status   CHECK (status IN ('pendente', 'confirmada', 'cancelada')),  -- RN7
    CONSTRAINT ck_doacao_valor    CHECK (valor > 0)                        -- RN1
);

-- Índices nas chaves estrangeiras: o PostgreSQL cria índice para PK e UNIQUE,
-- mas não para FK. Eles aceleram as junções e as buscas por doador/campanha.
CREATE INDEX ix_campanha_cnpj        ON campanha (cnpj);
CREATE INDEX ix_doacao_cpf           ON doacao (cpf);
CREATE INDEX ix_doacao_id_campanha   ON doacao (id_campanha);

-- ---------------------------------------------------------------------
-- RN5: uma campanha só recebe doações enquanto estiver ativa
--      e com a data da doação dentro do período da campanha.
-- Um CHECK só enxerga a própria linha da tabela; esta regra compara a
-- doação com dados da campanha (outra tabela). Por isso ela é verificada
-- pela aplicação antes de inserir a doação, com uma consulta como:
--
--   SELECT COUNT(*)
--     FROM campanha
--    WHERE id_campanha = <id da campanha>
--      AND status = 'ativa'
--      AND <data da doação> BETWEEN data_inicio AND data_fim;
--
-- Se o resultado for 0, a doação não deve ser registrada.
-- ---------------------------------------------------------------------

-- ---------------------------------------------------------------------
-- RN8: valor arrecadado (atributo derivado) = soma das doações confirmadas.
-- O LEFT JOIN mantém as campanhas sem doações confirmadas (valor 0).
-- ---------------------------------------------------------------------
CREATE VIEW vw_campanha_arrecadacao AS
SELECT c.id_campanha,
       c.titulo,
       c.status,
       i.nome                                                   AS instituicao,
       c.meta_arrecadacao,
       COALESCE(SUM(d.valor), 0)                                AS valor_arrecadado,
       ROUND(100 * COALESCE(SUM(d.valor), 0) / c.meta_arrecadacao, 1) AS percentual_meta,
       COUNT(d.id_doacao)                                       AS qtd_doacoes_confirmadas
  FROM campanha c
  JOIN instituicao i ON i.cnpj = c.cnpj
  LEFT JOIN doacao d ON d.id_campanha = c.id_campanha
                    AND d.status = 'confirmada'
 GROUP BY c.id_campanha, c.titulo, c.status, i.nome, c.meta_arrecadacao;
