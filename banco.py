"""
banco.py
--------
Funções utilitárias de conexão e escrita no banco de dados (MySQL ou PostgreSQL),
usadas por 1_extrair.py e 2_transformar.py.

Usa SQLAlchemy para que o mesmo código funcione tanto em MySQL quanto em
PostgreSQL, bastando trocar DB_ENGINE no .env.
"""

from sqlalchemy import create_engine, text
import pandas as pd

import config


def _url_conexao() -> str:
    """Monta a URL de conexão de acordo com o DB_ENGINE configurado no .env."""
    if config.DB_ENGINE == "mysql":
        driver = "mysql+pymysql"
        porta = config.DB_PORT or "3306"
    elif config.DB_ENGINE == "postgresql":
        driver = "postgresql+psycopg2"
        porta = config.DB_PORT or "5432"
    else:
        raise ValueError(f"DB_ENGINE inválido: {config.DB_ENGINE!r} (use 'mysql' ou 'postgresql')")

    return (
        f"{driver}://{config.DB_USER}:{config.DB_PASSWORD}"
        f"@{config.DB_HOST}:{porta}/{config.DB_NAME}"
    )


def conectar():
    """Cria e retorna uma engine SQLAlchemy conectada ao banco configurado."""
    engine = create_engine(_url_conexao(), pool_pre_ping=True)
    return engine


def executar(engine, sql: str, params: dict | None = None):
    """Executa um comando SQL (DDL/DML) que não retorna resultado tabular."""
    with engine.begin() as conexao:
        conexao.execute(text(sql), params or {})


def truncar_tabela(engine, nome_tabela: str):
    """Esvazia a tabela antes de uma nova carga, garantindo idempotência."""
    executar(engine, f"TRUNCATE TABLE {nome_tabela}")


def inserir_em_lote(engine, df: pd.DataFrame, nome_tabela: str, if_exists: str = "append"):
    """Insere um DataFrame inteiro em lote em uma tabela do banco."""
    df.to_sql(
        nome_tabela,
        con=engine,
        if_exists=if_exists,
        index=False,
        method="multi",
        chunksize=config.CHUNK_SIZE,
    )


def consultar(engine, sql: str, params: dict | None = None) -> pd.DataFrame:
    """Executa uma consulta SQL e retorna o resultado como DataFrame."""
    with engine.connect() as conexao:
        return pd.read_sql(text(sql), conexao, params=params or {})
