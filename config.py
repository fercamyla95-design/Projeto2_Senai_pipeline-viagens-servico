"""
config.py
---------
Parâmetros centrais do pipeline e leitura das credenciais do arquivo .env.
Nenhuma credencial deve ficar escrita diretamente no código-fonte.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Carrega o arquivo .env que está na raiz do projeto
load_dotenv()

# --------------------------------------------------------------------------
# Banco de dados
# --------------------------------------------------------------------------
DB_ENGINE = os.getenv("DB_ENGINE", "mysql")          # "mysql" ou "postgresql"
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "3306")
DB_NAME = os.getenv("DB_NAME", "viagens_servico")
DB_USER = os.getenv("DB_USER", "root")
DB_PASSWORD = os.getenv("DB_PASSWORD", "")

# --------------------------------------------------------------------------
# Origem dos dados (Google Drive)
# --------------------------------------------------------------------------
# ID do arquivo .zip publicado no Google Drive (parte da URL de compartilhamento)
# Ex.: https://drive.google.com/file/d/<DRIVE_FILE_ID>/view
DRIVE_FILE_ID = os.getenv("DRIVE_FILE_ID", "COLE_AQUI_O_ID_DO_ARQUIVO")

# --------------------------------------------------------------------------
# Diretórios locais (nenhum é versionado no Git — ver .gitignore)
# --------------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DOWNLOAD_DIR = DATA_DIR / "download"        # zip baixado do Drive
RAW_DIR = DATA_DIR / "raw"                  # csvs extraídos, preservados por data de execução

ZIP_PATH = DOWNLOAD_DIR / "viagens_servico.zip"

# --------------------------------------------------------------------------
# Arquivos de origem dentro do .zip do Portal da Transparência
# --------------------------------------------------------------------------
ARQUIVOS_CSV = {
    "viagem": "2025_Viagem.csv",
    "pagamento": "2025_Pagamento.csv",
    "passagem": "2025_Passagem.csv",
    "trecho": "2025_Trecho.csv",
}

# Parâmetros de leitura dos CSVs de origem (Portal da Transparência)
CSV_SEP = ";"
CSV_ENCODING = "latin-1"

# Tamanho do lote usado tanto na leitura (chunksize) quanto na carga em lote no banco
CHUNK_SIZE = 20_000

# --------------------------------------------------------------------------
# Mapeamento das tabelas RAW -> colunas (na ordem exata do CSV de origem)
# Usado por 1_extrair.py para nomear as colunas ao carregar a camada Raw.
# --------------------------------------------------------------------------
COLUNAS_RAW = {
    "raw_viagem": [
        "id_viagem", "num_proposta", "situacao", "viagem_urgente",
        "justificativa_urgencia", "cod_orgao_superior", "nome_orgao_superior",
        "cod_orgao_solicitante", "nome_orgao_solicitante", "cpf_viajante",
        "nome_viajante", "cargo", "funcao", "descricao_funcao",
        "data_inicio", "data_fim", "destinos", "motivo",
        "valor_diarias", "valor_passagens", "valor_devolucao", "valor_outros_gastos",
    ],
    "raw_pagamento": [
        "id_viagem", "num_proposta", "cod_orgao_superior", "nome_orgao_superior",
        "cod_orgao_pagador", "nome_orgao_pagador", "cod_ug_pagadora",
        "nome_ug_pagadora", "tipo_pagamento", "valor",
    ],
    "raw_passagem": [
        "id_viagem", "num_proposta", "meio_transporte",
        "pais_origem_ida", "uf_origem_ida", "cidade_origem_ida",
        "pais_destino_ida", "uf_destino_ida", "cidade_destino_ida",
        "pais_origem_volta", "uf_origem_volta", "cidade_origem_volta",
        "pais_destino_volta", "uf_destino_volta", "cidade_destino_volta",
        "valor_passagem", "taxa_servico", "data_emissao", "hora_emissao",
    ],
    "raw_trecho": [
        "id_viagem", "num_proposta", "sequencia_trecho",
        "origem_data", "origem_pais", "origem_uf", "origem_cidade",
        "destino_data", "destino_pais", "destino_uf", "destino_cidade",
        "meio_transporte", "numero_diarias", "missao",
    ],
}

# Relação arquivo CSV de origem -> tabela raw de destino
CSV_PARA_TABELA = {
    "viagem": "raw_viagem",
    "pagamento": "raw_pagamento",
    "passagem": "raw_passagem",
    "trecho": "raw_trecho",
}
