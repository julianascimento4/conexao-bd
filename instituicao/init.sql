-- =====================================================================
-- Sistema de Doações — Inicialização completa do banco de dados
--
-- Executa, em ordem, os scripts de criação e de povoamento da pasta scripts/.
-- O comando \ir (include relative) do psql inclui outro arquivo usando um
-- caminho relativo à pasta deste init.sql.
--
-- Uso manual (a partir da pasta instituicao/):
--   psql -h localhost -p 5433 -U postgres -d doacoes -f init.sql
--
-- Uso com Docker: o docker-compose.yml monta este arquivo e a pasta scripts/
-- em /docker-entrypoint-initdb.d/, e o PostgreSQL o executa automaticamente
-- na primeira criação do volume.
-- =====================================================================

\echo 'Criando tabelas, restrições e visão (01_criacao.sql)...'
\ir scripts/01_criacao.sql

\echo 'Inserindo dados fictícios (02_povoamento.sql)...'
\ir scripts/02_povoamento.sql

\echo 'Banco de doações pronto.'
