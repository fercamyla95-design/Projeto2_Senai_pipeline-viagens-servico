-- ============================================================================
-- 0_criar_banco.sql
-- Cria o banco de dados e as 8 tabelas da Arquitetura Medallion
-- (4 tabelas RAW + 4 tabelas SILVER) para o pipeline de Viagens a Serviço.
--
-- Escrito para MySQL 8+. Para usar em PostgreSQL, veja as observações
-- marcadas com "-- PG:" ao longo do arquivo.
-- ============================================================================

CREATE DATABASE IF NOT EXISTS viagens_servico
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE viagens_servico;

-- ============================================================================
-- CAMADA RAW
-- Cópia fiel dos CSVs de origem: todas as colunas VARCHAR, sem constraints,
-- preservando o dado exatamente como publicado no Portal da Transparência
-- (datas em DD/MM/AAAA, valores com vírgula decimal etc.)
-- ============================================================================

DROP TABLE IF EXISTS raw_viagem;
CREATE TABLE raw_viagem (
    id_viagem               VARCHAR(20),
    num_proposta            VARCHAR(20),
    situacao                VARCHAR(50),
    viagem_urgente          VARCHAR(5),
    justificativa_urgencia  VARCHAR(4000),
    cod_orgao_superior      VARCHAR(20),
    nome_orgao_superior     VARCHAR(255),
    cod_orgao_solicitante   VARCHAR(20),
    nome_orgao_solicitante  VARCHAR(255),
    cpf_viajante            VARCHAR(20),
    nome_viajante           VARCHAR(255),
    cargo                   VARCHAR(255),
    funcao                  VARCHAR(255),
    descricao_funcao        VARCHAR(255),
    data_inicio             VARCHAR(20),
    data_fim                VARCHAR(20),
    destinos                VARCHAR(4000),
    motivo                  VARCHAR(4000),
    valor_diarias           VARCHAR(30),
    valor_passagens         VARCHAR(30),
    valor_devolucao         VARCHAR(30),
    valor_outros_gastos     VARCHAR(30)
);

DROP TABLE IF EXISTS raw_pagamento;
CREATE TABLE raw_pagamento (
    id_viagem            VARCHAR(20),
    num_proposta         VARCHAR(20),
    cod_orgao_superior   VARCHAR(20),
    nome_orgao_superior  VARCHAR(255),
    cod_orgao_pagador    VARCHAR(20),
    nome_orgao_pagador   VARCHAR(255),
    cod_ug_pagadora      VARCHAR(20),
    nome_ug_pagadora     VARCHAR(255),
    tipo_pagamento       VARCHAR(50),
    valor                VARCHAR(30)
);

DROP TABLE IF EXISTS raw_passagem;
CREATE TABLE raw_passagem (
    id_viagem            VARCHAR(20),
    num_proposta         VARCHAR(20),
    meio_transporte      VARCHAR(50),
    pais_origem_ida      VARCHAR(60),
    uf_origem_ida        VARCHAR(40),
    cidade_origem_ida    VARCHAR(80),
    pais_destino_ida     VARCHAR(60),
    uf_destino_ida       VARCHAR(40),
    cidade_destino_ida   VARCHAR(80),
    pais_origem_volta    VARCHAR(60),
    uf_origem_volta      VARCHAR(40),
    cidade_origem_volta  VARCHAR(80),
    pais_destino_volta   VARCHAR(60),
    uf_destino_volta     VARCHAR(40),
    cidade_destino_volta VARCHAR(80),
    valor_passagem       VARCHAR(30),
    taxa_servico         VARCHAR(30),
    data_emissao         VARCHAR(20),
    hora_emissao         VARCHAR(20)
);

DROP TABLE IF EXISTS raw_trecho;
CREATE TABLE raw_trecho (
    id_viagem         VARCHAR(20),
    num_proposta      VARCHAR(20),
    sequencia_trecho  VARCHAR(10),
    origem_data       VARCHAR(20),
    origem_pais       VARCHAR(60),
    origem_uf         VARCHAR(40),
    origem_cidade     VARCHAR(80),
    destino_data      VARCHAR(20),
    destino_pais      VARCHAR(60),
    destino_uf        VARCHAR(40),
    destino_cidade    VARCHAR(80),
    meio_transporte   VARCHAR(50),
    numero_diarias    VARCHAR(30),
    missao            VARCHAR(10)
);

-- ============================================================================
-- CAMADA SILVER
-- Dados limpos e tipados, com PRIMARY KEY, FOREIGN KEY e constraints
-- declaradas dentro do próprio CREATE TABLE.
-- ============================================================================

DROP TABLE IF EXISTS silver_trecho;
DROP TABLE IF EXISTS silver_passagem;
DROP TABLE IF EXISTS silver_pagamento;
DROP TABLE IF EXISTS silver_viagem;

-- silver_viagem ---------------------------------------------------------
-- Constraints extras: NOT NULL em nome_orgao_superior / CHECK em valor_diarias
CREATE TABLE silver_viagem (
    id_viagem            VARCHAR(20)     NOT NULL,
    num_proposta         VARCHAR(20),
    situacao             VARCHAR(50),
    viagem_urgente       VARCHAR(5),
    cod_orgao_superior   VARCHAR(20),
    nome_orgao_superior  VARCHAR(255)    NOT NULL,
    nome_viajante        VARCHAR(255),
    cargo                VARCHAR(255),
    data_inicio          DATE,
    data_fim             DATE,
    destinos             VARCHAR(4000),
    motivo               VARCHAR(4000),
    valor_diarias        DECIMAL(10,2)   CHECK (valor_diarias >= 0),
    valor_passagens      DECIMAL(10,2),
    valor_devolucao      DECIMAL(10,2),
    valor_outros_gastos  DECIMAL(10,2),
    valor_total          DECIMAL(12,2),
    duracao_dias         INT,
    PRIMARY KEY (id_viagem)
);

-- silver_pagamento -------------------------------------------------------
-- Constraints extras: CHECK em valor / NOT NULL em tipo_pagamento
CREATE TABLE silver_pagamento (
    id_pagamento        INT AUTO_INCREMENT,       -- PG: use SERIAL / GENERATED ALWAYS AS IDENTITY
    id_viagem            VARCHAR(20)    NOT NULL,
    num_proposta         VARCHAR(20),
    nome_orgao_pagador    VARCHAR(255),
    nome_ug_pagadora      VARCHAR(255),
    tipo_pagamento        VARCHAR(50)    NOT NULL,
    valor                 DECIMAL(10,2)  CHECK (valor >= 0),
    PRIMARY KEY (id_pagamento),
    CONSTRAINT fk_pagamento_viagem
        FOREIGN KEY (id_viagem) REFERENCES silver_viagem (id_viagem)
);

-- silver_passagem ----------------------------------------------------------
-- Constraints extras: CHECK em valor_passagem / CHECK em taxa_servico
CREATE TABLE silver_passagem (
    id_passagem          INT AUTO_INCREMENT,      -- PG: use SERIAL / GENERATED ALWAYS AS IDENTITY
    id_viagem             VARCHAR(20)    NOT NULL,
    meio_transporte       VARCHAR(50),
    pais_origem_ida       VARCHAR(60),
    uf_origem_ida         VARCHAR(40),
    cidade_origem_ida     VARCHAR(80),
    pais_destino_ida      VARCHAR(60),
    uf_destino_ida        VARCHAR(40),
    cidade_destino_ida    VARCHAR(80),
    valor_passagem        DECIMAL(10,2)  CHECK (valor_passagem >= 0),
    taxa_servico          DECIMAL(10,2)  CHECK (taxa_servico >= 0),
    data_emissao          DATE,
    PRIMARY KEY (id_passagem),
    CONSTRAINT fk_passagem_viagem
        FOREIGN KEY (id_viagem) REFERENCES silver_viagem (id_viagem)
);

-- silver_trecho --------------------------------------------------------
-- Constraints extras: CHECK em numero_diarias / UNIQUE (id_viagem, sequencia_trecho)
CREATE TABLE silver_trecho (
    id_trecho          INT AUTO_INCREMENT,        -- PG: use SERIAL / GENERATED ALWAYS AS IDENTITY
    id_viagem           VARCHAR(20)    NOT NULL,
    sequencia_trecho    INT,
    origem_data         DATE,
    origem_uf           VARCHAR(40),
    origem_cidade       VARCHAR(80),
    destino_data        DATE,
    destino_uf          VARCHAR(40),
    destino_cidade      VARCHAR(80),
    meio_transporte     VARCHAR(50),
    numero_diarias      DECIMAL(10,2)  CHECK (numero_diarias >= 0),
    PRIMARY KEY (id_trecho),
    CONSTRAINT fk_trecho_viagem
        FOREIGN KEY (id_viagem) REFERENCES silver_viagem (id_viagem),
    CONSTRAINT uq_trecho_viagem_sequencia
        UNIQUE (id_viagem, sequencia_trecho)
);
