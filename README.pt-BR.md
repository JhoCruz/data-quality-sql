# Qualidade de dados com SQL

![Consultas SQL transformam dados operacionais em uma fila para revisão](docs/images/project-banner.pt-BR.svg)

[![Testes](https://github.com/JhoCruz/data-quality-sql/actions/workflows/tests.yml/badge.svg)](https://github.com/JhoCruz/data-quality-sql/actions/workflows/tests.yml)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-3776AB.svg)](https://www.python.org/)
[![SQLite](https://img.shields.io/badge/database-SQLite-4169A1.svg)](https://www.sqlite.org/)

Este projeto demonstra como uma equipe de operações poderia conferir uma fila de solicitações. Ele usa **240 registros inventados**, carrega os dados em SQLite e gera relatórios para encontrar atrasos e inconsistências. Nenhum dado pessoal ou de uma organização real foi usado.

[Read in English](README.md) · [Executar](#executar) · [Painel](#prévia-do-painel) · [Resultados](docs/findings.md) · [Testes](tests/)

| Base de exemplo | Motor | Saídas |
| --- | --- | --- |
| 240 solicitações fictícias | SQLite + biblioteca padrão do Python | 6 CSVs, resumo e painel HTML local |

## Executar

Com **Python 3.10 ou mais recente**, rode o comando na raiz do projeto. Ele usa o CSV que já vem na pasta.

```bash
python run.py --overdue-cutoff 2026-09-30
```

Os relatórios aparecem na pasta `reports/`. O arquivo `summary.md` resume os números; os arquivos CSV guardam os resultados das consultas; `dashboard.pt-BR.html` é o painel visual em português (`dashboard.html` traz a versão em inglês). O arquivo `request_features.csv` traz as 240 solicitações com as regras marcadas, pronto para importar em uma ferramenta de BI. A base é um retrato fixo de 30 de setembro de 2026. Mudar a data de corte altera apenas a contagem de atrasos.

Para recriar o CSV e rodar os testes, use os comandos abaixo.

```bash
python scripts/generate_data.py
python -m unittest discover -s tests -v
```

## Prévia do painel

![Painel em português com quatro indicadores da fila e gráficos de qualidade e volume mensal](docs/dashboard-preview.pt-BR.jpg)

Salve uma cópia do [painel de exemplo em português](docs/dashboard.pt-BR.html) e abra o arquivo HTML no navegador para experimentar a busca.

## O que o projeto faz

O projeto mostra consultas SQL para medir a fila de trabalho, localizar referências repetidas, campos sem equipe, documentos faltantes e datas contraditórias. Também gera uma lista de casos para revisão humana. Ele não altera nem une registros automaticamente.

No exemplo gerado, há 240 solicitações, 158 abertas e 138 abertas em atraso na data de referência. Há 10 grupos com referência repetida, 21 solicitações com documentos faltantes, 14 sem equipe e 64 com pelo menos um problema de qualidade. Algumas solicitações aparecem em mais de uma regra, então os números das regras não devem ser somados.

A [análise dos resultados](docs/findings.md), em inglês, explica a sobreposição entre problemas de qualidade e atrasos e mostra por que quatro solicitações aparecem no início da fila de revisão.

O projeto também gera um painel HTML que abre no navegador, sem instalar bibliotecas extras. Você pode ver os indicadores, comparar equipes e pesquisar os casos da fila de revisão.

## Limitações

O projeto é uma demonstração local de SQL com um painel HTML. Os dados são fictícios e os resultados não representam uma operação real. Não há arquivo de Power BI.

Leia o [README em inglês](README.md) para a descrição técnica e as limitações das métricas.
