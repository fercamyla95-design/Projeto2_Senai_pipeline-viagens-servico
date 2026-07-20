"""
1_extrair.py
------------
Fase 1 do pipeline (Extração + camada Raw).

1. Baixa o arquivo .zip do Google Drive (sem intervenção manual).
2. Preserva o histórico original: guarda os CSVs extraídos em uma pasta
   com carimbo de data/hora, sem qualquer alteração de conteúdo.
3. Lê os 4 CSVs em blocos (chunks) e carrega o conteúdo, sem transformação,
   nas 4 tabelas RAW do banco.
4. Processo idempotente: cada tabela RAW é truncada antes da carga, então
   reexecuções não duplicam dados.
5. Processo resiliente: cada etapa crítica está protegida por try/except,
   registrando o erro sem derrubar o pipeline inteiro sem necessidade.
"""

import shutil
import sys
import zipfile
from datetime import datetime

import gdown
import pandas as pd

import banco
import config


def baixar_zip() -> bool:
    """Baixa o .zip do Google Drive para data/download/, sobrescrevendo o anterior."""
    config.DOWNLOAD_DIR.mkdir(parents=True, exist_ok=True)
    try:
        url = f"https://drive.google.com/uc?id={config.DRIVE_FILE_ID}"
        gdown.download(url, str(config.ZIP_PATH), quiet=False)
        if not config.ZIP_PATH.exists():
            raise FileNotFoundError("Download não gerou o arquivo esperado.")
        print(f"[OK] Download concluído: {config.ZIP_PATH}")
        return True
    except Exception as erro:
        print(f"[ERRO] Falha ao baixar o arquivo do Google Drive: {erro}")
        return False


def extrair_preservando_historico() -> "pathlib.Path | None":
    """
    Extrai o .zip para uma pasta carimbada com a data/hora da execução,
    preservando fielmente o histórico de cada carga já realizada.
    """
    try:
        carimbo = datetime.now().strftime("%Y-%m-%d_%H%M%S")
        destino = config.RAW_DIR / carimbo
        destino.mkdir(parents=True, exist_ok=True)

        with zipfile.ZipFile(config.ZIP_PATH, "r") as arquivo_zip:
            arquivo_zip.extractall(destino)

        print(f"[OK] Arquivos extraídos e preservados em: {destino}")
        return destino
    except Exception as erro:
        print(f"[ERRO] Falha ao extrair o arquivo .zip: {erro}")
        return None


def carregar_tabela_raw(engine, caminho_csv, nome_tabela: str, colunas: list[str]) -> bool:
    """
    Lê um CSV de origem em blocos (chunks) e carrega, sem qualquer alteração
    de conteúdo, na tabela RAW correspondente. A tabela é truncada antes,
    garantindo que reexecuções não dupliquem registros (idempotência).
    """
    try:
        banco.truncar_tabela(engine, nome_tabela)
        print(f"[OK] Tabela {nome_tabela} truncada antes da carga.")
    except Exception as erro:
        print(f"[ERRO] Falha ao truncar {nome_tabela}: {erro}")
        return False

    total_linhas = 0
    try:
        leitor = pd.read_csv(
            caminho_csv,
            sep=config.CSV_SEP,
            encoding=config.CSV_ENCODING,
            dtype=str,
            header=0,          # descarta a linha de cabeçalho original do CSV
            names=colunas,     # e a substitui pelos nomes padronizados do projeto
            chunksize=config.CHUNK_SIZE,
        )

        for numero_bloco, bloco in enumerate(leitor, start=1):
            try:
                banco.inserir_em_lote(engine, bloco, nome_tabela, if_exists="append")
                total_linhas += len(bloco)
                print(f"  -> {nome_tabela}: bloco {numero_bloco} carregado ({len(bloco)} linhas)")
            except Exception as erro_bloco:
                print(f"[ERRO] Falha ao carregar bloco {numero_bloco} de {nome_tabela}: {erro_bloco}")
                continue

        print(f"[OK] {nome_tabela}: carga concluída com {total_linhas} linhas.")
        return True
    except Exception as erro:
        print(f"[ERRO] Falha ao ler/carregar o CSV de {nome_tabela}: {erro}")
        return False


def main():
    print("=== FASE 1: EXTRAÇÃO E CAMADA RAW ===")

    if not baixar_zip():
        print("[ABORTADO] Não foi possível obter o arquivo de origem.")
        sys.exit(1)

    pasta_csvs = extrair_preservando_historico()
    if pasta_csvs is None:
        print("[ABORTADO] Não foi possível extrair os CSVs.")
        sys.exit(1)

    try:
        engine = banco.conectar()
    except Exception as erro:
        print(f"[ABORTADO] Falha ao conectar ao banco: {erro}")
        sys.exit(1)

    resultado = {}
    for chave_csv, nome_arquivo in config.ARQUIVOS_CSV.items():
        caminho_csv = pasta_csvs / nome_arquivo
        nome_tabela = config.CSV_PARA_TABELA[chave_csv]
        colunas = config.COLUNAS_RAW[nome_tabela]

        print(f"\n--- Carregando {nome_arquivo} -> {nome_tabela} ---")
        if not caminho_csv.exists():
            print(f"[ERRO] Arquivo não encontrado: {caminho_csv}")
            resultado[nome_tabela] = False
            continue

        resultado[nome_tabela] = carregar_tabela_raw(engine, caminho_csv, nome_tabela, colunas)

    print("\n=== RESUMO DA CARGA RAW ===")
    for tabela, sucesso in resultado.items():
        status = "OK" if sucesso else "FALHOU"
        print(f"  {tabela}: {status}")

    # Mantém apenas a última pasta de histórico do zip baixado (o histórico dos
    # CSVs extraídos por execução fica preservado em data/raw/<carimbo>/).
    shutil.rmtree(config.DOWNLOAD_DIR, ignore_errors=True)


if __name__ == "__main__":
    main()
