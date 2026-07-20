# Pipeline de Dados — Viagens de Serviço 2025

## 📌 Descrição do Projeto

Este projeto implementa um pipeline de dados completo para processamento e análise de informações de viagens de serviço realizadas em 2025.

O objetivo é aplicar conceitos de Engenharia e Análise de Dados, estruturando os dados em camadas **Raw**, **Silver** e **Gold**, permitindo a extração, tratamento, transformação e análise de informações para responder perguntas de negócio.

---

## 🏗️ Arquitetura do Pipeline

O projeto segue uma arquitetura de dados em camadas:
Dados CSV
|
↓
Camada Raw
|
↓
Camada Silver
|
↓
Camada Gold
|
↓
Análises e Insights

---

# 🔹 Camada Raw

A camada Raw recebe os dados brutos sem alterações.

Processo realizado:

- Download automático do arquivo disponibilizado no Google Drive;
- Extração dos arquivos CSV;
- Preservação dos arquivos originais;
- Carga dos dados no banco MySQL.

Tabelas criadas:

- `raw_viagem`
- `raw_pagamento`
- `raw_passagem`
- `raw_trecho`

Script responsável:
1_extrair.py

---

# 🔹 Camada Silver

A camada Silver realiza a limpeza e padronização dos dados.

Processos realizados:

- Conversão de tipos de dados;
- Tratamento de valores numéricos;
- Conversão de datas;
- Remoção de duplicidades;
- Cálculo de valores totais;
- Cálculo da duração das viagens;
- Validação das chaves de relacionamento.

Tabelas criadas:

- `silver_viagem`
- `silver_pagamento`
- `silver_passagem`
- `silver_trecho`

Script responsável:
2_transformar.py

---

# 🔹 Camada Gold

A camada Gold contém as análises voltadas ao negócio.

Foram realizadas consultas SQL para responder perguntas como:

- Quais órgãos possuem maior volume de gastos?
- Quais destinos apresentam maiores custos?
- Como estão distribuídas as viagens?
- Quais estados concentram maior quantidade de trechos?
- Qual o comportamento dos gastos no período analisado?

Arquivo responsável:
3_analise.ipynb

---

# 🛠️ Tecnologias Utilizadas

- Python
- Pandas
- NumPy
- MySQL
- SQLAlchemy
- Jupyter Notebook
- Git e GitHub

---

# 📂 Estrutura do Projeto
Projeto2/
│
├── 0_criar_banco.sql
├── 1_extrair.py
├── 2_transformar.py
├── 3_analise.ipynb
├── banco.py
├── config.py
├── requirements.txt
├── README.md
│
└── data/

---

# 📊 Resultados da Carga

Após a execução da etapa Raw:

| Tabela | Registros |
|---|---:|
| raw_viagem | 341.860 |
| raw_pagamento | 606.916 |
| raw_passagem | 167.260 |
| raw_trecho | 763.349 |

Após transformação para Silver:

| Tabela | Registros |
|---|---:|
| silver_viagem | 327.092 |
| silver_pagamento | 591.088 |
| silver_passagem | 163.505 |
| silver_trecho | 722.498 |

---

# 📈 Conclusões e Insights

A análise dos dados permitiu identificar padrões relacionados às viagens de serviço, como distribuição dos gastos, quantidade de viagens realizadas e comportamento dos deslocamentos.

Os resultados obtidos demonstram como a organização dos dados em camadas facilita a análise e permite transformar grandes volumes de dados em informações úteis para tomada de decisão.

---

# 👩‍💻 Autora

Camyla K. Fernandes

Projeto desenvolvido como parte da formação em Análise de Dados.
