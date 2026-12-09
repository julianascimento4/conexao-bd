-- =====================================================================
-- Sistema de Doações — Script de povoamento
-- Pré-requisito: 01_criacao.sql executado logo antes (tabelas vazias,
-- para que os ids SERIAL das campanhas comecem em 1).
--
-- Todos os dados são FICTÍCIOS:
--   * nomes, CPFs e datas de nascimento dos doadores foram aproveitados
--     do exemplo original do projeto-base (antiga tabela pessoa);
--   * endereços, telefones e instituições foram inventados;
--   * e-mails usam o domínio example.com/example.org, reservado para exemplos;
--   * CPFs e CNPJs têm o formato correto (11 e 14 dígitos), mas os dígitos
--     verificadores não conferem: não são documentos válidos e, por isso,
--     não pertencem a nenhuma pessoa ou empresa real.
-- Data de referência dos dados: 08/12/2026.
-- =====================================================================

BEGIN;

-- ---------------------------------------------------------------------
-- INSTITUICAO (5 registros — 4 de proteção animal)
-- ---------------------------------------------------------------------
INSERT INTO instituicao (cnpj, nome, data_cadastro, email, telefone, end_rua, end_numero, end_complemento, end_bairro, end_cidade, end_estado, end_cep) VALUES
  ('15881399000135', 'Instituto Patinhas do Sertão', '2021-03-15', 'contato@patinhas.example.org', '(85) 3000-1001', 'Rua dos Girassóis', '145', 'Sala 3', 'Aldeota', 'Fortaleza', 'CE', '60135000'),
  ('86987973000182', 'Associação Focinho Amigo', '2022-07-02', 'adocao@focinhoamigo.example.org', '(85) 3000-1002', 'Avenida das Palmeiras', '512', NULL, 'Damas', 'Fortaleza', 'CE', '60425000'),
  ('09114170000172', 'ONG Asas Livres', '2020-11-20', 'resgate@asaslivres.example.org', '(85) 3000-1003', 'Rua do Bem-te-vi', '88', NULL, 'Benfica', 'Fortaleza', 'CE', '60020000'),
  ('75364556000167', 'Grupo de Resgate Animal do Litoral', '2023-01-09', 'sos@resgatelitoral.example.org', '(85) 3000-1004', 'Avenida Beira-Mar do Sol', '230', 'Galpão B', 'Centro', 'Caucaia', 'CE', '61600000'),
  ('81518844000121', 'Associação Comunitária Horizonte Verde', '2024-05-27', 'horizonteverde@example.org', '(85) 90000-1005', 'Rua das Acácias', '77', NULL, 'Messejana', 'Fortaleza', 'CE', '60871000');

-- ---------------------------------------------------------------------
-- DOADOR (100 registros)
-- Nomes, CPFs e datas de nascimento foram aproveitados do exemplo original
-- do projeto-base (antiga tabela pessoa, removida). Lá o CPF tinha 12 dígitos
-- ('900000000001'); aqui o 9 inicial foi removido para caber nos 11 dígitos
-- de doador ('00000000001').
-- Apenas 14 doadores têm doações; os demais ainda não doaram.
-- ---------------------------------------------------------------------
INSERT INTO doador (cpf, nome, data_nascimento, email, telefone, end_rua, end_numero, end_complemento, end_bairro, end_cidade, end_estado, end_cep) VALUES
  ('00000000001', 'Ana Silva', '1995-03-10', 'ana.silva@example.com', '(85) 90000-0001', 'Rua das Mangueiras', '3008', NULL, 'Benfica', 'Fortaleza', 'CE', '60015000'),
  ('00000000002', 'João Santos', '1990-08-22', 'joao.santos@example.com', '(85) 90000-0002', 'Rua do Sabiá', '338', 'Casa', 'Papicu', 'Fortaleza', 'CE', '60175000'),
  ('00000000003', 'Maria Lima', '1988-12-05', 'maria.lima@example.com', '(85) 90000-0003', 'Rua das Jangadas', '950', NULL, 'Centro', 'Maracanaú', 'CE', '61900000'),
  ('00000000004', 'Carlos Rocha', '1992-01-15', 'carlos.rocha@example.com', '(85) 90000-0004', 'Rua das Bromélias', '3667', NULL, 'Parangaba', 'Fortaleza', 'CE', '60720000'),
  ('00000000005', 'Fernanda Alves', '1997-07-19', 'fernanda.alves@example.com', '(85) 90000-0005', 'Rua das Mangueiras', '3926', NULL, 'Papicu', 'Fortaleza', 'CE', '60175000'),
  ('00000000006', 'Pedro Costa', '1985-05-03', 'pedro.costa@example.com', '(85) 90000-0006', 'Rua dos Cajueiros', '3518', 'Apto 903', 'Centro', 'Maracanaú', 'CE', '61900000'),
  ('00000000007', 'Juliana Pires', '1999-11-30', 'juliana.pires@example.com', '(81) 90000-0007', 'Rua das Orquídeas', '2478', NULL, 'Boa Vista', 'Recife', 'PE', '50050000'),
  ('00000000008', 'Lucas Martins', '1993-04-12', 'lucas.martins@example.com', '(85) 90000-0008', 'Rua dos Cajueiros', '3455', NULL, 'Centro', 'Caucaia', 'CE', '61600000'),
  ('00000000009', 'Patricia Gomes', '1987-09-25', 'patricia.gomes@example.com', '(85) 90000-0009', 'Rua das Mangueiras', '528', 'Apto 1102', 'Meireles', 'Fortaleza', 'CE', '60120000'),
  ('00000000010', 'Rafael Nogueira', '1991-02-18', 'rafael.nogueira@example.com', '(88) 90000-0010', 'Avenida dos Coqueiros', '2948', 'Casa', 'Centro', 'Quixadá', 'CE', '63900000'),
  ('00000000011', 'Bruna Azevedo', '1996-06-21', 'bruna.azevedo@example.com', '(88) 90000-0011', 'Rua das Jangadas', '2173', 'Casa', 'Centro', 'Quixadá', 'CE', '63900000'),
  ('00000000012', 'Diego Farias', '1989-10-09', 'diego.farias@example.com', '(81) 90000-0012', 'Rua das Mangueiras', '3129', 'Apto 603', 'Boa Vista', 'Recife', 'PE', '50050000'),
  ('00000000013', 'Camila Rangel', '1994-04-01', 'camila.rangel@example.com', '(85) 90000-0013', 'Rua das Andorinhas', '992', 'Apto 203', 'Meireles', 'Fortaleza', 'CE', '60120000'),
  ('00000000014', 'Thiago Moreira', '1986-12-14', 'thiago.moreira@example.com', '(85) 90000-0014', 'Rua das Andorinhas', '612', 'Casa', 'Centro', 'Caucaia', 'CE', '61600000'),
  ('00000000015', 'Larissa Cunha', '1998-08-27', 'larissa.cunha@example.com', '(85) 90000-0015', 'Avenida dos Ipês', '3097', NULL, 'Meireles', 'Fortaleza', 'CE', '60120000'),
  ('00000000016', 'Eduardo Pacheco', '1984-02-11', 'eduardo.pacheco@example.com', '(85) 90000-0016', 'Avenida dos Coqueiros', '3638', NULL, 'Parangaba', 'Fortaleza', 'CE', '60720000'),
  ('00000000017', 'Renata Barros', '1992-05-30', 'renata.barros@example.com', '(85) 90000-0017', 'Rua dos Beija-flores', '1377', 'Casa', 'Parangaba', 'Fortaleza', 'CE', '60720000'),
  ('00000000018', 'Felipe Torres', '1990-09-03', 'felipe.torres@example.com', '(85) 90000-0018', 'Rua das Bromélias', '3377', 'Apto 101', 'Centro', 'Maracanaú', 'CE', '61900000'),
  ('00000000019', 'Vanessa Ribeiro', '1987-07-16', 'vanessa.ribeiro@example.com', '(88) 90000-0019', 'Rua das Mangueiras', '2979', NULL, 'Centro', 'Sobral', 'CE', '62010000'),
  ('00000000020', 'Gustavo Neves', '1993-11-08', 'gustavo.neves@example.com', '(85) 90000-0020', 'Rua das Acácias', '3838', 'Casa', 'Aldeota', 'Fortaleza', 'CE', '60115000'),
  ('00000000021', 'Aline Batista', '1996-01-19', 'aline.batista@example.com', '(88) 90000-0021', 'Avenida dos Ipês', '3281', NULL, 'Centro', 'Sobral', 'CE', '62010000'),
  ('00000000022', 'Marcos Teixeira', '1988-03-25', 'marcos.teixeira@example.com', '(85) 90000-0022', 'Rua dos Cajueiros', '396', NULL, 'Centro', 'Maracanaú', 'CE', '61900000'),
  ('00000000023', 'Paula Fonseca', '1991-06-12', 'paula.fonseca@example.com', '(85) 90000-0023', 'Rua do Sabiá', '1040', NULL, 'Meireles', 'Fortaleza', 'CE', '60120000'),
  ('00000000024', 'Bruno Macedo', '1985-04-02', 'bruno.macedo@example.com', '(85) 90000-0024', 'Avenida dos Flamboyants', '1952', NULL, 'Aldeota', 'Fortaleza', 'CE', '60115000'),
  ('00000000025', 'Tatiane Lopes', '1999-09-14', 'tatiane.lopes@example.com', '(85) 90000-0025', NULL, NULL, NULL, NULL, 'Maracanaú', 'CE', NULL),
  ('00000000026', 'Leonardo Rios', '1992-12-29', 'leonardo.rios@example.com', '(85) 90000-0026', 'Avenida das Gaivotas', '3395', 'Apto 1003', 'Messejana', 'Fortaleza', 'CE', '60871000'),
  ('00000000027', 'Simone Guedes', '1986-10-07', 'simone.guedes@example.com', '(85) 90000-0027', 'Rua das Andorinhas', '1651', 'Casa', 'Messejana', 'Fortaleza', 'CE', '60871000'),
  ('00000000028', 'Andre Freitas', '1994-08-18', 'andre.freitas@example.com', '(85) 90000-0028', 'Avenida dos Coqueiros', '203', NULL, 'Parangaba', 'Fortaleza', 'CE', '60720000'),
  ('00000000029', 'Debora Moraes', '1990-02-05', 'debora.moraes@example.com', '(85) 90000-0029', 'Rua dos Pescadores', '164', NULL, 'Centro', 'Caucaia', 'CE', '61600000'),
  ('00000000030', 'Rodrigo Paiva', '1987-05-23', 'rodrigo.paiva@example.com', NULL, 'Rua das Mangueiras', '49', NULL, 'Meireles', 'Fortaleza', 'CE', '60120000'),
  ('00000000031', 'Natalia Queiroz', '1995-07-11', 'natalia.queiroz@example.com', '(81) 90000-0031', 'Rua das Orquídeas', '3505', NULL, 'Boa Vista', 'Recife', 'PE', '50050000'),
  ('00000000032', 'Vinicius Prado', '1991-01-09', 'vinicius.prado@example.com', '(85) 90000-0032', 'Rua dos Girassóis', '148', NULL, 'Aldeota', 'Fortaleza', 'CE', '60115000'),
  ('00000000033', 'Carolina Siqueira', '1989-06-17', 'carolina.siqueira@example.com', '(85) 90000-0033', 'Rua dos Beija-flores', '3475', 'Casa', 'Benfica', 'Fortaleza', 'CE', '60015000'),
  ('00000000034', 'Fabio Rezende', '1984-09-28', 'fabio.rezende@example.com', '(88) 90000-0034', 'Rua das Orquídeas', '2891', NULL, 'Centro', 'Sobral', 'CE', '62010000'),
  ('00000000035', 'Bianca Tavares', '1997-03-06', 'bianca.tavares@example.com', '(85) 90000-0035', 'Rua das Mangueiras', '1575', NULL, 'Papicu', 'Fortaleza', 'CE', '60175000'),
  ('00000000036', 'Caio Lacerda', '1993-10-15', 'caio.lacerda@example.com', '(85) 90000-0036', 'Rua das Andorinhas', '309', NULL, 'Centro', 'Maracanaú', 'CE', '61900000'),
  ('00000000037', 'Luciana Peixoto', '1988-12-01', 'luciana.peixoto@example.com', '(81) 90000-0037', 'Rua do Sabiá', '2678', 'Apto 802', 'Boa Vista', 'Recife', 'PE', '50050000'),
  ('00000000038', 'Renan Duarte', '1996-04-22', 'renan.duarte@example.com', '(85) 90000-0038', 'Avenida dos Coqueiros', '203', 'Casa', 'Parangaba', 'Fortaleza', 'CE', '60720000'),
  ('00000000039', 'Monica Vianna', '1985-11-09', 'monica.vianna@example.com', '(85) 90000-0039', 'Rua das Margaridas', '294', NULL, 'Centro', 'Caucaia', 'CE', '61600000'),
  ('00000000040', 'Igor Sampaio', '1992-02-27', 'igor.sampaio@example.com', '(85) 90000-0040', 'Avenida das Gaivotas', '1978', NULL, 'Meireles', 'Fortaleza', 'CE', '60120000'),
  ('00000000041', 'Priscila Melo', '1994-05-13', 'priscila.melo@example.com', '(85) 90000-0041', 'Rua do Sabiá', '2283', NULL, 'Aldeota', 'Fortaleza', 'CE', '60115000'),
  ('00000000042', 'Alexandre Pinto', '1986-07-01', 'alexandre.pinto@example.com', '(88) 90000-0042', 'Avenida das Gaivotas', '707', 'Casa', 'Centro', 'Quixadá', 'CE', '63900000'),
  ('00000000043', 'Rita Carvalho', '1990-08-19', 'rita.carvalho@example.com', '(85) 90000-0043', 'Rua das Acácias', '3460', NULL, 'Papicu', 'Fortaleza', 'CE', '60175000'),
  ('00000000044', 'Daniel Moura', '1989-03-08', 'daniel.moura@example.com', '(85) 90000-0044', 'Avenida dos Coqueiros', '3034', NULL, 'Papicu', 'Fortaleza', 'CE', '60175000'),
  ('00000000045', 'Sabrina Nunes', '1998-10-30', 'sabrina.nunes@example.com', '(85) 90000-0045', 'Avenida dos Coqueiros', '2085', NULL, 'Papicu', 'Fortaleza', 'CE', '60175000'),
  ('00000000046', 'Henrique Sales', '1991-12-16', 'henrique.sales@example.com', '(85) 90000-0046', 'Rua das Acácias', '2594', NULL, 'Aldeota', 'Fortaleza', 'CE', '60115000'),
  ('00000000047', 'Elaine Portela', '1987-01-26', 'elaine.portela@example.com', '(85) 90000-0047', 'Rua das Acácias', '843', NULL, 'Meireles', 'Fortaleza', 'CE', '60120000'),
  ('00000000048', 'Mateus Braga', '1995-09-04', 'mateus.braga@example.com', '(85) 90000-0048', 'Rua do Sabiá', '2830', NULL, 'Centro', 'Maracanaú', 'CE', '61900000'),
  ('00000000049', 'Cristina Amaral', '1984-06-20', 'cristina.amaral@example.com', '(85) 90000-0049', 'Rua das Orquídeas', '476', 'Apto 102', 'Benfica', 'Fortaleza', 'CE', '60015000'),
  ('00000000050', 'Paulo Henriques', '1988-11-11', 'paulo.henriques@example.com', '(85) 90000-0050', NULL, NULL, NULL, NULL, 'Fortaleza', 'CE', NULL),
  ('00000000051', 'Kelly Rocha', '1996-02-14', 'kelly.rocha@example.com', '(81) 90000-0051', 'Rua dos Pescadores', '3621', NULL, 'Boa Vista', 'Recife', 'PE', '50050000'),
  ('00000000052', 'Samuel Antunes', '1992-04-07', 'samuel.antunes@example.com', '(85) 90000-0052', 'Rua das Margaridas', '651', NULL, 'Centro', 'Maracanaú', 'CE', '61900000'),
  ('00000000053', 'Flavia Pimentel', '1989-07-29', 'flavia.pimentel@example.com', '(85) 90000-0053', 'Avenida dos Flamboyants', '345', NULL, 'Papicu', 'Fortaleza', 'CE', '60175000'),
  ('00000000054', 'Adriano Bittencourt', '1985-10-03', 'adriano.bittencourt@example.com', '(85) 90000-0054', 'Rua das Andorinhas', '634', NULL, 'Aldeota', 'Fortaleza', 'CE', '60115000'),
  ('00000000055', 'Milena Correa', '1997-12-21', 'milena.correa@example.com', '(81) 90000-0055', 'Rua das Bromélias', '3732', NULL, 'Boa Vista', 'Recife', 'PE', '50050000'),
  ('00000000056', 'Rogerio Cunha', '1990-06-09', 'rogerio.cunha@example.com', '(88) 90000-0056', 'Avenida dos Ipês', '3423', 'Casa', 'Centro', 'Sobral', 'CE', '62010000'),
  ('00000000057', 'Helena Godoy', '1986-03-18', 'helena.godoy@example.com', '(88) 90000-0057', 'Rua das Margaridas', '2046', NULL, 'Centro', 'Sobral', 'CE', '62010000'),
  ('00000000058', 'Otavio Paredes', '1994-08-01', 'otavio.paredes@example.com', '(85) 90000-0058', 'Rua das Bromélias', '1795', NULL, 'Meireles', 'Fortaleza', 'CE', '60120000'),
  ('00000000059', 'Lucio Brandao', '1987-05-06', 'lucio.brandao@example.com', '(85) 90000-0059', 'Rua das Bromélias', '3912', NULL, 'Benfica', 'Fortaleza', 'CE', '60015000'),
  ('00000000060', 'Beatriz Rangel', '1999-09-28', 'beatriz.rangel@example.com', NULL, 'Rua das Jangadas', '122', NULL, 'Parangaba', 'Fortaleza', 'CE', '60720000'),
  ('00000000061', 'Vitor Leal', '1993-01-20', 'vitor.leal@example.com', '(85) 90000-0061', 'Avenida dos Flamboyants', '390', NULL, 'Parangaba', 'Fortaleza', 'CE', '60720000'),
  ('00000000062', 'Raquel Silveira', '1991-11-13', 'raquel.silveira@example.com', '(85) 90000-0062', 'Rua das Acácias', '1526', 'Casa', 'Papicu', 'Fortaleza', 'CE', '60175000'),
  ('00000000063', 'Danilo Furtado', '1988-04-24', 'danilo.furtado@example.com', '(85) 90000-0063', 'Rua das Orquídeas', '1920', 'Apto 1102', 'Messejana', 'Fortaleza', 'CE', '60871000'),
  ('00000000064', 'Isabela Torres', '1996-07-02', 'isabela.torres@example.com', '(85) 90000-0064', 'Avenida dos Ipês', '3248', 'Apto 103', 'Papicu', 'Fortaleza', 'CE', '60175000'),
  ('00000000065', 'Jonas Abreu', '1985-02-17', 'jonas.abreu@example.com', '(85) 90000-0065', 'Rua dos Girassóis', '2366', NULL, 'Aldeota', 'Fortaleza', 'CE', '60115000'),
  ('00000000066', 'Cintia Pacheco', '1992-06-05', 'cintia.pacheco@example.com', '(88) 90000-0066', 'Rua das Mangueiras', '1499', 'Casa', 'Centro', 'Quixadá', 'CE', '63900000'),
  ('00000000067', 'Wesley Monteiro', '1990-09-19', 'wesley.monteiro@example.com', '(85) 90000-0067', 'Rua das Jangadas', '2030', NULL, 'Papicu', 'Fortaleza', 'CE', '60175000'),
  ('00000000068', 'Daniela Salles', '1989-12-08', 'daniela.salles@example.com', '(85) 90000-0068', 'Rua das Acácias', '3060', NULL, 'Centro', 'Caucaia', 'CE', '61600000'),
  ('00000000069', 'Murilo Afonso', '1994-03-26', 'murilo.afonso@example.com', '(85) 90000-0069', 'Rua das Margaridas', '1016', NULL, 'Aldeota', 'Fortaleza', 'CE', '60115000'),
  ('00000000070', 'Sueli Andrade', '1986-10-14', 'sueli.andrade@example.com', '(85) 90000-0070', 'Avenida dos Coqueiros', '3872', 'Apto 103', 'Aldeota', 'Fortaleza', 'CE', '60115000'),
  ('00000000071', 'Thiago Guimaraes', '1991-04-18', 'thiago.guimaraes@example.com', '(85) 90000-0071', 'Rua das Andorinhas', '1960', 'Casa', 'Papicu', 'Fortaleza', 'CE', '60175000'),
  ('00000000072', 'Fabiana Coelho', '1997-01-31', 'fabiana.coelho@example.com', '(85) 90000-0072', 'Rua dos Pescadores', '3538', NULL, 'Papicu', 'Fortaleza', 'CE', '60175000'),
  ('00000000073', 'Cristiano Lemos', '1984-07-07', 'cristiano.lemos@example.com', '(88) 90000-0073', 'Rua dos Pescadores', '966', NULL, 'Centro', 'Quixadá', 'CE', '63900000'),
  ('00000000074', 'Leticia Figueiredo', '1995-08-23', 'leticia.figueiredo@example.com', '(85) 90000-0074', 'Rua das Andorinhas', '3871', NULL, 'Centro', 'Caucaia', 'CE', '61600000'),
  ('00000000075', 'Renato Beltrao', '1989-02-12', 'renato.beltrao@example.com', '(85) 90000-0075', NULL, NULL, NULL, NULL, 'Fortaleza', 'CE', NULL),
  ('00000000076', 'Michele Franca', '1993-06-29', 'michele.franca@example.com', '(81) 90000-0076', 'Rua das Andorinhas', '3037', 'Casa', 'Boa Vista', 'Recife', 'PE', '50050000'),
  ('00000000077', 'Allan Medeiros', '1990-11-17', 'allan.medeiros@example.com', '(81) 90000-0077', 'Rua dos Pescadores', '756', 'Apto 901', 'Boa Vista', 'Recife', 'PE', '50050000'),
  ('00000000078', 'Roberta Xavier', '1987-09-03', 'roberta.xavier@example.com', '(85) 90000-0078', 'Rua das Bromélias', '2179', 'Casa', 'Aldeota', 'Fortaleza', 'CE', '60115000'),
  ('00000000079', 'Bruno Esteves', '1994-05-10', 'bruno.esteves@example.com', '(85) 90000-0079', 'Avenida dos Ipês', '1629', 'Apto 602', 'Aldeota', 'Fortaleza', 'CE', '60115000'),
  ('00000000080', 'Claudia Rezende', '1985-12-26', 'claudia.rezende@example.com', '(85) 90000-0080', 'Avenida dos Flamboyants', '3448', 'Casa', 'Papicu', 'Fortaleza', 'CE', '60175000'),
  ('00000000081', 'Igor Lima', '1992-08-04', 'igor.lima@example.com', '(85) 90000-0081', 'Rua dos Beija-flores', '3966', 'Apto 1101', 'Messejana', 'Fortaleza', 'CE', '60871000'),
  ('00000000082', 'Tatiana Lopes', '1996-03-15', 'tatiana.lopes@example.com', '(85) 90000-0082', 'Rua dos Girassóis', '3370', NULL, 'Meireles', 'Fortaleza', 'CE', '60120000'),
  ('00000000083', 'Felipe Guedes', '1988-06-28', 'felipe.guedes@example.com', '(88) 90000-0083', 'Rua das Acácias', '2615', 'Apto 502', 'Centro', 'Quixadá', 'CE', '63900000'),
  ('00000000084', 'Renata Vilela', '1991-10-06', 'renata.vilela@example.com', '(88) 90000-0084', 'Rua das Bromélias', '3378', NULL, 'Centro', 'Sobral', 'CE', '62010000'),
  ('00000000085', 'Douglas Neri', '1986-01-22', 'douglas.neri@example.com', '(81) 90000-0085', 'Rua das Orquídeas', '1652', NULL, 'Boa Vista', 'Recife', 'PE', '50050000'),
  ('00000000086', 'Julio Cesar Moraes', '1993-09-09', 'julio.moraes@example.com', '(85) 90000-0086', 'Avenida dos Coqueiros', '3404', NULL, 'Aldeota', 'Fortaleza', 'CE', '60115000'),
  ('00000000087', 'Patricia Abreu', '1989-04-30', 'patricia.abreu@example.com', '(85) 90000-0087', 'Rua dos Pescadores', '2158', NULL, 'Centro', 'Maracanaú', 'CE', '61900000'),
  ('00000000088', 'Leonardo Cunha', '1995-07-18', 'leonardo.cunha@example.com', '(85) 90000-0088', 'Rua das Acácias', '485', 'Casa', 'Centro', 'Caucaia', 'CE', '61600000'),
  ('00000000089', 'Carla Pinheiro', '1997-12-02', 'carla.pinheiro@example.com', '(88) 90000-0089', 'Avenida dos Ipês', '93', NULL, 'Centro', 'Sobral', 'CE', '62010000'),
  ('00000000090', 'Rodney Vieira', '1984-11-21', 'rodney.vieira@example.com', NULL, 'Avenida dos Coqueiros', '93', 'Apto 704', 'Centro', 'Sobral', 'CE', '62010000'),
  ('00000000091', 'Elaine Matos', '1990-05-08', 'elaine.matos@example.com', '(85) 90000-0091', 'Rua das Andorinhas', '1278', 'Apto 202', 'Aldeota', 'Fortaleza', 'CE', '60115000'),
  ('00000000092', 'Victor Hugo Pires', '1987-02-14', 'victor.pires@example.com', '(88) 90000-0092', 'Rua das Acácias', '3839', 'Casa', 'Centro', 'Sobral', 'CE', '62010000'),
  ('00000000093', 'Daniela Porto', '1994-08-27', 'daniela.porto@example.com', '(88) 90000-0093', 'Rua dos Beija-flores', '1680', NULL, 'Centro', 'Quixadá', 'CE', '63900000'),
  ('00000000094', 'Sandro Pecanha', '1989-06-01', 'sandro.pecanha@example.com', '(85) 90000-0094', 'Rua das Mangueiras', '11', NULL, 'Parangaba', 'Fortaleza', 'CE', '60720000'),
  ('00000000095', 'Ariane Valente', '1998-10-12', 'ariane.valente@example.com', '(85) 90000-0095', 'Rua das Acácias', '1696', NULL, 'Parangaba', 'Fortaleza', 'CE', '60720000'),
  ('00000000096', 'Bruno Quevedo', '1991-01-05', 'bruno.quevedo@example.com', '(85) 90000-0096', 'Rua dos Beija-flores', '1205', 'Apto 802', 'Parangaba', 'Fortaleza', 'CE', '60720000'),
  ('00000000097', 'Luciana Fontes', '1986-03-24', 'luciana.fontes@example.com', '(85) 90000-0097', 'Rua das Mangueiras', '3624', NULL, 'Meireles', 'Fortaleza', 'CE', '60120000'),
  ('00000000098', 'Ramon Brito', '1993-04-16', 'ramon.brito@example.com', '(85) 90000-0098', 'Avenida dos Ipês', '172', NULL, 'Messejana', 'Fortaleza', 'CE', '60871000'),
  ('00000000099', 'Elisa Montenegro', '1995-09-20', 'elisa.montenegro@example.com', '(85) 90000-0099', 'Rua das Orquídeas', '3753', NULL, 'Aldeota', 'Fortaleza', 'CE', '60115000'),
  ('00000000100', 'Fabricio Dornelles', '1988-12-31', 'fabricio.dornelles@example.com', '(85) 90000-0100', NULL, NULL, NULL, NULL, 'Fortaleza', 'CE', NULL);

-- ---------------------------------------------------------------------
-- CAMPANHA (10 registros — 9 ligadas à causa animal)
-- id_campanha é gerado pelo SERIAL na ordem abaixo (1 a 10).
-- ---------------------------------------------------------------------
INSERT INTO campanha (titulo, descricao, status, data_inicio, data_fim, meta_arrecadacao, cnpj) VALUES
  /*  1 */ ('Inverno Quentinho no Abrigo', 'Compra de mantas, caminhas e cobertores para os cães e gatos do abrigo durante a quadra chuvosa.', 'encerrada', '2026-05-01', '2026-07-31', 3500.00, '15881399000135'),
  /*  2 */ ('Natal Sem Abandono 2026', 'Ração, vacinas e vermífugos para os 120 animais do abrigo durante as festas de fim de ano.', 'ativa', '2026-11-01', '2026-12-24', 5000.00, '15881399000135'),
  /*  3 */ ('Viveiro de Reabilitação de Aves', 'Construção de um viveiro para reabilitar aves silvestres resgatadas do tráfico antes da soltura.', 'ativa', '2026-09-01', '2027-02-28', 8000.00, '09114170000172'),
  /*  4 */ ('Mutirão de Castração Solidária', 'Custeio de castrações de cães e gatos de tutores de baixa renda em parceria com clínicas veterinárias.', 'ativa', '2026-10-01', '2027-01-31', 3000.00, '86987973000182'),
  /*  5 */ ('Educação Ambiental nas Escolas', 'Oficinas sobre guarda responsável e proteção da fauna silvestre para 100 alunos de escolas públicas.', 'ativa', '2026-12-01', '2027-02-15', 4000.00, '09114170000172'),
  /*  6 */ ('SOS Enchentes: Resgate de Animais', 'Resgate, atendimento veterinário e abrigo temporário para animais ilhados pelas chuvas em Caucaia.', 'encerrada', '2026-03-10', '2026-04-30', 10000.00, '75364556000167'),
  /*  7 */ ('Feira de Adoção de Páscoa', 'Vacinas, vermífugos e microchips para os animais apresentados na feira de adoção da Páscoa.', 'encerrada', '2026-02-15', '2026-04-05', 1500.00, '15881399000135'),
  /*  8 */ ('Clínica Veterinária Comunitária', 'Construção de uma clínica veterinária popular no bairro Messejana. Cancelada por falta de autorização do terreno.', 'cancelada', '2026-06-01', '2026-12-31', 60000.00, '81518844000121'),
  /*  9 */ ('Horta Comunitária Escolar', 'Implantação de horta agroecológica em escola municipal, com oficinas para alunos e famílias.', 'ativa', '2026-12-05', '2027-03-31', 5000.00, '81518844000121'),
  /* 10 */ ('Abrigo Temporário para Cães Resgatados', 'Ração, vacinas e manutenção do abrigo temporário de cães resgatados das ruas.', 'encerrada', '2026-04-01', '2026-08-31', 2000.00, '86987973000182');

-- ---------------------------------------------------------------------
-- DOACAO (74 registros)
-- ---------------------------------------------------------------------
INSERT INTO doacao (data, valor, status, mensagem, cpf, id_campanha) VALUES
  ('2026-02-17', 200.00, 'confirmada', NULL, '00000000049', 7),
  ('2026-02-25', 200.00, 'confirmada', NULL, '00000000079', 7),
  ('2026-02-28', 300.00, 'confirmada', NULL, '00000000049', 7),
  ('2026-03-14', 100.00, 'confirmada', 'Força a todos!', '00000000037', 7),
  ('2026-03-15', 500.00, 'confirmada', 'Pelos peludinhos!', '00000000073', 7),
  ('2026-03-16', 100.00, 'confirmada', 'Parabéns pelo trabalho!', '00000000001', 6),
  ('2026-03-16', 150.00, 'confirmada', NULL, '00000000055', 7),
  ('2026-03-16', 150.00, 'confirmada', NULL, '00000000019', 7),
  ('2026-03-18', 1500.00, 'confirmada', 'Força a todos!', '00000000025', 6),
  ('2026-03-22', 75.00, 'confirmada', NULL, '00000000001', 7),
  ('2026-03-24', 100.00, 'confirmada', NULL, '00000000019', 7),
  ('2026-04-01', 100.00, 'confirmada', 'Doação em nome da minha família.', '00000000031', 6),
  ('2026-04-01', 100.00, 'confirmada', NULL, '00000000001', 6),
  ('2026-04-01', 200.00, 'confirmada', 'Contem comigo.', '00000000001', 7),
  ('2026-04-13', 1000.00, 'confirmada', 'Doação em nome da minha família.', '00000000055', 6),
  ('2026-04-18', 1500.00, 'confirmada', 'Parabéns pelo trabalho!', '00000000025', 6),
  ('2026-04-22', 1000.00, 'confirmada', 'Pelos peludinhos!', '00000000031', 6),
  ('2026-04-23', 500.00, 'confirmada', NULL, '00000000007', 6),
  ('2026-04-25', 500.00, 'confirmada', NULL, '00000000019', 10),
  ('2026-04-28', 1000.00, 'confirmada', NULL, '00000000067', 6),
  ('2026-04-29', 150.00, 'confirmada', 'Em memória da minha gata Mel.', '00000000067', 10),
  ('2026-04-30', 1500.00, 'confirmada', NULL, '00000000073', 6),
  ('2026-05-01', 150.00, 'confirmada', 'Pequena ajuda, de coração.', '00000000007', 1),
  ('2026-05-01', 100.00, 'confirmada', NULL, '00000000073', 10),
  ('2026-05-10', 50.00, 'confirmada', 'Doação mensal.', '00000000037', 10),
  ('2026-05-13', 100.00, 'confirmada', 'Parabéns pelo trabalho!', '00000000001', 1),
  ('2026-05-14', 1000.00, 'confirmada', 'Doação em nome da minha família.', '00000000019', 1),
  ('2026-05-16', 50.00, 'confirmada', 'Parabéns pelo trabalho!', '00000000049', 1),
  ('2026-05-17', 20.00, 'confirmada', NULL, '00000000031', 10),
  ('2026-06-10', 50.00, 'confirmada', 'Doação mensal.', '00000000037', 10),
  ('2026-06-14', 1000.00, 'confirmada', 'Doação mensal.', '00000000031', 1),
  ('2026-07-02', 300.00, 'confirmada', NULL, '00000000073', 1),
  ('2026-07-02', 200.00, 'confirmada', NULL, '00000000031', 1),
  ('2026-07-10', 50.00, 'confirmada', 'Doação mensal.', '00000000037', 10),
  ('2026-07-11', 75.00, 'confirmada', 'Pequena ajuda, de coração.', '00000000073', 1),
  ('2026-07-26', 200.00, 'confirmada', 'Em memória da minha gata Mel.', '00000000031', 10),
  ('2026-08-07', 100.00, 'cancelada', 'Em memória da minha gata Mel.', '00000000043', 8),
  ('2026-08-18', 30.00, 'cancelada', NULL, '00000000031', 8),
  ('2026-08-22', 200.00, 'confirmada', NULL, '00000000055', 10),
  ('2026-08-23', 100.00, 'cancelada', 'Pelos peludinhos!', '00000000043', 8),
  ('2026-08-24', 250.00, 'confirmada', 'Doação em nome da minha família.', '00000000019', 10),
  ('2026-09-15', 50.00, 'cancelada', NULL, '00000000043', 8),
  ('2026-09-17', 500.00, 'confirmada', 'Contem comigo.', '00000000001', 3),
  ('2026-09-19', 100.00, 'confirmada', NULL, '00000000019', 3),
  ('2026-10-02', 20.00, 'confirmada', 'Doação em nome da minha família.', '00000000013', 4),
  ('2026-10-22', 75.00, 'confirmada', NULL, '00000000019', 3),
  ('2026-10-26', 50.00, 'confirmada', 'Contem comigo.', '00000000067', 4),
  ('2026-11-03', 100.00, 'confirmada', 'Pequena ajuda, de coração.', '00000000013', 4),
  ('2026-11-05', 100.00, 'confirmada', 'Doação mensal.', '00000000001', 2),
  ('2026-11-07', 50.00, 'confirmada', NULL, '00000000043', 4),
  ('2026-11-09', 50.00, 'confirmada', NULL, '00000000049', 3),
  ('2026-11-10', 300.00, 'confirmada', 'Pelos peludinhos!', '00000000061', 3),
  ('2026-11-20', 20.00, 'confirmada', NULL, '00000000079', 2),
  ('2026-11-20', 100.00, 'confirmada', 'Doação mensal.', '00000000001', 2),
  ('2026-11-20', 250.00, 'confirmada', 'Doação mensal.', '00000000043', 3),
  ('2026-11-25', 25.00, 'confirmada', 'Pelos peludinhos!', '00000000067', 3),
  ('2026-11-26', 250.00, 'confirmada', 'Contem comigo.', '00000000067', 4),
  ('2026-11-28', 100.00, 'confirmada', 'Doação em nome da minha família.', '00000000073', 2),
  ('2026-11-28', 300.00, 'confirmada', NULL, '00000000049', 4),
  ('2026-11-30', 30.00, 'confirmada', 'Doação em nome da minha família.', '00000000061', 2),
  ('2026-11-30', 75.00, 'confirmada', 'Doação em nome da minha família.', '00000000007', 2),
  ('2026-12-02', 75.00, 'confirmada', 'Força a todos!', '00000000049', 2),
  ('2026-12-02', 20.00, 'confirmada', 'Pequena ajuda, de coração.', '00000000043', 5),
  ('2026-12-02', 150.00, 'confirmada', NULL, '00000000073', 5),
  ('2026-12-03', 200.00, 'confirmada', NULL, '00000000007', 2),
  ('2026-12-03', 300.00, 'confirmada', NULL, '00000000037', 4),
  ('2026-12-04', 300.00, 'confirmada', 'Em memória da minha gata Mel.', '00000000001', 2),
  ('2026-12-06', 100.00, 'pendente', NULL, '00000000025', 2),
  ('2026-12-06', 100.00, 'pendente', NULL, '00000000079', 2),
  ('2026-12-07', 1000.00, 'pendente', 'Contem comigo.', '00000000043', 2),
  ('2026-12-07', 100.00, 'pendente', 'Doação mensal.', '00000000001', 2),
  ('2026-12-07', 30.00, 'pendente', NULL, '00000000043', 5),
  ('2026-12-08', 25.00, 'pendente', NULL, '00000000061', 5),
  ('2026-12-08', 50.00, 'pendente', NULL, '00000000007', 5);

COMMIT;

-- Conferência rápida:
-- SELECT * FROM vw_campanha_arrecadacao ORDER BY id_campanha;
