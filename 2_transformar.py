"""
2_transformar.py
-----------------
Fase 2 do pipeline (Transformação + camada Silver).

Lê as 4 tabelas RAW (texto puro, em blocos), converte os tipos
(texto -> DECIMAL, texto -> DATE), calcula as colunas derivadas
(valor_total e duracao_dias) e carrega o resultado nas 4 tabelas SILVER,
respeitando a integridade referencial com silver_viagem.

Idempotente: cada tabela SILVER é truncada antes da carga (na ordem correta,
das tabelas filhas para a tabela pai, para não violar as FKs).
"""

import sys

import pandas as pd

import banco
import config

# --------------------------------------------------------------------------
# Funções de limpeza / conversão de tipos
# --------------------------------------------------------------------------

VALORES_NULOS = {"", "nan", "None", "Sem informação", "sem informação", "-1"}


def converter_valor(serie: pd.Series) -> pd.Series:
    """Converte uma coluna de texto no padrão brasileiro ('1.272,97') para float."""
    limpo = serie.astype(str).str.strip()
    limpo = limpo.where(~limpo.isin(VALORES_NULOS), other=None)
    limpo = limpo.str.replace(".", "", regex=False)   # remove separador de milhar
    limpo = limpo.str.replace(",", ".", regex=False)  # vírgula -> ponto decimal
    return pd.to_numeric(limpo, errors="coerce")


def converter_data(serie: pd.Series) -> pd.Series:
    """Converte uma coluna de texto DD/MM/AAAA para datetime (data)."""
    limpo = serie.astype(str).str.strip()
    limpo = limpo.where(~limpo.isin(VALORES_NULOS), other=None)
    return pd.to_datetime(limpo, format="%d/%m/%Y", errors="coerce").dt.date


def limpar_texto(serie: pd.Series) -> pd.Series:
    """Normaliza colunas de texto simples, tratando marcadores de ausência de valor."""
    limpo = serie.astype(str).str.strip()
    return limpo.where(~limpo.isin(VALORES_NULOS), other=None)


# --------------------------------------------------------------------------
# silver_viagem (tabela pai)
# --------------------------------------------------------------------------

def transformar_viagem(engine) -> set:
    """
    Lê raw_viagem em blocos, deduplica por id_viagem (chave primária da Silver),
    converte tipos, calcula valor_total e duracao_dias, e carrega em silver_viagem.
    Retorna o conjunto de id_viagem válidos, usado para a integridade referencial
    das demais tabelas.
    """
    print("\n--- Transformando silver_viagem ---")
    blocos = []

    try:
        leitor = pd.read_sql(
            "SELECT * FROM raw_viagem",
            con=engine,
            chunksize=config.CHUNK_SIZE,
        )
        for bloco in leitor:
            blocos.append(bloco)
    except Exception as erro:
        print(f"[ERRO] Falha ao ler raw_viagem: {erro}")
        return set()

    if not blocos:
        print("[AVISO] raw_viagem está vazia — nada para transformar.")
        return set()

    df = pd.concat(blocos, ignore_index=True)
    df = df.dropna(subset=["id_viagem"])
    df = df[df["id_viagem"].astype(str).str.strip() != ""]
    # PRIMARY KEY (id_viagem): em caso de duplicidade no bruto, mantém a última ocorrência
    df = df.drop_duplicates(subset=["id_viagem"], keep="last")

    df["num_proposta"] = limpar_texto(df["num_proposta"])
    df["situacao"] = limpar_texto(df["situacao"])
    df["viagem_urgente"] = limpar_texto(df["viagem_urgente"])
    df["cod_orgao_superior"] = limpar_texto(df["cod_orgao_superior"])
    df["nome_orgao_superior"] = limpar_texto(df["nome_orgao_superior"])
    df["nome_viajante"] = limpar_texto(df["nome_viajante"])
    df["cargo"] = limpar_texto(df["cargo"])
    df["destinos"] = limpar_texto(df["destinos"])
    df["motivo"] = limpar_texto(df["motivo"])

    df["data_inicio"] = converter_data(df["data_inicio"])
    df["data_fim"] = converter_data(df["data_fim"])

    df["valor_diarias"] = converter_valor(df["valor_diarias"])
    df["valor_passagens"] = converter_valor(df["valor_passagens"])
    df["valor_devolucao"] = converter_valor(df["valor_devolucao"])
    df["valor_outros_gastos"] = converter_valor(df["valor_outros_gastos"])

    # Registros sem NOT NULL obrigatório (nome_orgao_superior) não podem ir para a Silver
    df = df.dropna(subset=["nome_orgao_superior"])
    # CHECK (valor_diarias >= 0): descarta valores negativos inconsistentes
    df = df[(df["valor_diarias"].isna()) | (df["valor_diarias"] >= 0)]

    # Coluna calculada: valor_total = diárias + passagens + outros gastos - devoluções
    componentes = ["valor_diarias", "valor_passagens", "valor_outros_gastos"]
    df["valor_total"] = df[componentes].fillna(0).sum(axis=1) - df["valor_devolucao"].fillna(0)
    df["valor_total"] = df["valor_total"].round(2)

    # Coluna calculada: duracao_dias = dias corridos entre início e fim (inclusive)
    duracao = (pd.to_datetime(df["data_fim"]) - pd.to_datetime(df["data_inicio"])).dt.days + 1
    df["duracao_dias"] = duracao.where(duracao >= 0)

    colunas_silver = [
        "id_viagem", "num_proposta", "situacao", "viagem_urgente",
        "cod_orgao_superior", "nome_orgao_superior", "nome_viajante", "cargo",
        "data_inicio", "data_fim", "destinos", "motivo",
        "valor_diarias", "valor_passagens", "valor_devolucao", "valor_outros_gastos",
        "valor_total", "duracao_dias",
    ]
    df_final = df[colunas_silver]

    try:
        banco.inserir_em_lote(engine, df_final, "silver_viagem", if_exists="append")
        print(f"[OK] silver_viagem: {len(df_final)} viagens carregadas.")
    except Exception as erro:
        print(f"[ERRO] Falha ao carregar silver_viagem: {erro}")
        return set()

    return set(df_final["id_viagem"])


# --------------------------------------------------------------------------
# Tabelas filhas (respeitam a FK id_viagem -> silver_viagem)
# --------------------------------------------------------------------------

def transformar_pagamento(engine, ids_validos: set):
    print("\n--- Transformando silver_pagamento ---")
    total = 0
    try:
        leitor = pd.read_sql("SELECT * FROM raw_pagamento", con=engine, chunksize=config.CHUNK_SIZE)
        for bloco in leitor:
            bloco = bloco[bloco["id_viagem"].isin(ids_validos)].copy()
            if bloco.empty:
                continue

            bloco["num_proposta"] = limpar_texto(bloco["num_proposta"])
            bloco["nome_orgao_pagador"] = limpar_texto(bloco["nome_orgao_pagador"])
            bloco["nome_ug_pagadora"] = limpar_texto(bloco["nome_ug_pagadora"])
            bloco["tipo_pagamento"] = limpar_texto(bloco["tipo_pagamento"])
            bloco["valor"] = converter_valor(bloco["valor"])

            bloco = bloco.dropna(subset=["tipo_pagamento"])          # NOT NULL
            bloco = bloco[(bloco["valor"].isna()) | (bloco["valor"] >= 0)]  # CHECK >= 0

            colunas = ["id_viagem", "num_proposta", "nome_orgao_pagador",
                       "nome_ug_pagadora", "tipo_pagamento", "valor"]
            banco.inserir_em_lote(engine, bloco[colunas], "silver_pagamento", if_exists="append")
            total += len(bloco)
        print(f"[OK] silver_pagamento: {total} pagamentos carregados.")
    except Exception as erro:
        print(f"[ERRO] Falha ao transformar silver_pagamento: {erro}")


def transformar_passagem(engine, ids_validos: set):
    print("\n--- Transformando silver_passagem ---")
    total = 0
    try:
        leitor = pd.read_sql("SELECT * FROM raw_passagem", con=engine, chunksize=config.CHUNK_SIZE)
        for bloco in leitor:
            bloco = bloco[bloco["id_viagem"].isin(ids_validos)].copy()
            if bloco.empty:
                continue

            for coluna in ["meio_transporte", "pais_origem_ida", "uf_origem_ida",
                            "cidade_origem_ida", "pais_destino_ida", "uf_destino_ida",
                            "cidade_destino_ida"]:
                bloco[coluna] = limpar_texto(bloco[coluna])

            bloco["valor_passagem"] = converter_valor(bloco["valor_passagem"])
            bloco["taxa_servico"] = converter_valor(bloco["taxa_servico"])
            bloco["data_emissao"] = converter_data(bloco["data_emissao"])

            bloco = bloco[(bloco["valor_passagem"].isna()) | (bloco["valor_passagem"] >= 0)]
            bloco = bloco[(bloco["taxa_servico"].isna()) | (bloco["taxa_servico"] >= 0)]

            colunas = ["id_viagem", "meio_transporte", "pais_origem_ida", "uf_origem_ida",
                       "cidade_origem_ida", "pais_destino_ida", "uf_destino_ida",
                       "cidade_destino_ida", "valor_passagem", "taxa_servico", "data_emissao"]
            banco.inserir_em_lote(engine, bloco[colunas], "silver_passagem", if_exists="append")
            total += len(bloco)
        print(f"[OK] silver_passagem: {total} passagens carregadas.")
    except Exception as erro:
        print(f"[ERRO] Falha ao transformar silver_passagem: {erro}")


def transformar_trecho(engine, ids_validos: set):
    print("\n--- Transformando silver_trecho ---")
    total = 0
    try:
        leitor = pd.read_sql("SELECT * FROM raw_trecho", con=engine, chunksize=config.CHUNK_SIZE)
        for bloco in leitor:
            bloco = bloco[bloco["id_viagem"].isin(ids_validos)].copy()
            if bloco.empty:
                continue

            bloco["sequencia_trecho"] = pd.to_numeric(bloco["sequencia_trecho"], errors="coerce")
            bloco["origem_data"] = converter_data(bloco["origem_data"])
            bloco["origem_uf"] = limpar_texto(bloco["origem_uf"])
            bloco["origem_cidade"] = limpar_texto(bloco["origem_cidade"])
            bloco["destino_data"] = converter_data(bloco["destino_data"])
            bloco["destino_uf"] = limpar_texto(bloco["destino_uf"])
            bloco["destino_cidade"] = limpar_texto(bloco["destino_cidade"])
            bloco["meio_transporte"] = limpar_texto(bloco["meio_transporte"])
            bloco["numero_diarias"] = converter_valor(bloco["numero_diarias"])

            bloco = bloco[(bloco["numero_diarias"].isna()) | (bloco["numero_diarias"] >= 0)]
            # UNIQUE (id_viagem, sequencia_trecho): remove duplicidades do bruto
            bloco = bloco.drop_duplicates(subset=["id_viagem", "sequencia_trecho"])

            colunas = ["id_viagem", "sequencia_trecho", "origem_data", "origem_uf",
                       "origem_cidade", "destino_data", "destino_uf", "destino_cidade",
                       "meio_transporte", "numero_diarias"]
            banco.inserir_em_lote(engine, bloco[colunas], "silver_trecho", if_exists="append")
            total += len(bloco)
        print(f"[OK] silver_trecho: {total} trechos carregados.")
    except Exception as erro:
        print(f"[ERRO] Falha ao transformar silver_trecho: {erro}")


# --------------------------------------------------------------------------

def main():
    print("=== FASE 2: TRANSFORMAÇÃO E CAMADA SILVER ===")

    try:
        engine = banco.conectar()
    except Exception as erro:
        print(f"[ABORTADO] Falha ao conectar ao banco: {erro}")
        sys.exit(1)
    # Trunca na ordem correta: das tabelas filhas para a tabela pai
    banco.executar(engine, "SET FOREIGN_KEY_CHECKS = 1;")

    for tabela in ["silver_trecho", "silver_passagem", "silver_pagamento", "silver_viagem"]:
        try:
            banco.truncar_tabela(engine, tabela)
        except Exception as erro:
            print(f"[ERRO] Falha ao truncar {tabela}: {erro}")

    banco.executar(engine, "SET FOREIGN_KEY_CHECKS = 1;")

    ids_validos = transformar_viagem(engine)
    if not ids_validos:
        print("[ABORTADO] Sem viagens válidas, as tabelas filhas não serão carregadas.")
        sys.exit(1)

    transformar_pagamento(engine, ids_validos)
    transformar_passagem(engine, ids_validos)
    transformar_trecho(engine, ids_validos)

    print("\n=== FASE 2 CONCLUÍDA ===")


if __name__ == "__main__":
    main()
