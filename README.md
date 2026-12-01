# Automação de Pipelines de Dados na Gestão de Projetos

Solução automatizada em Python (ETL) para extração, padronização e consolidação de cronogramas nos formatos `.pod` (ProjectLibre) e `.xml` (MSPDI), desenvolvida para eliminar o tratamento manual de dados no Escritório de Gestão de Projetos (PMO) de uma indústria de alimentos sob abordagem preditiva (cascata).

O pipeline realiza o *parsing* direto de arquivos binários `.pod` sem dependência de Java (JVM) ou bibliotecas externas como MPXJ, estrutura bases relacionais planas em `.csv`, calcula os indicadores mensais do Balanced Scorecard (**ICPP**, **IPP** e **IAP**) e os disponibiliza em um dashboard interativo.

---

## Arquitetura e Fluxo do Pipeline

O processamento divide-se em três etapas sequenciais operadas de forma modular:

1. **Extração (`src/extraction/extracao.py`):** realiza varredura recursiva nos diretórios `data/raw` e `data/synthetic`. Nos arquivos binários `.pod`, isola o bloco XML embutido por meio da leitura direta de fluxos de bytes (*byte streams*) a partir da assinatura `<Project xmlns="http://schemas.microsoft.com/project">`, descartando o cabeçalho da JVM. Datas e durações MSPDI (ex.: `PT16H0M0S`) são normalizadas em dias úteis (jornada padrão de 8 horas) e consolidadas em `data/processed/consolidado_projetos.csv`.
2. **Cálculo e Consolidação (`src/bsc/`):**
   * `bsc_previsto.py`: distribui proporcionalmente os pesos das atividades ao longo dos meses por sobreposição de dias úteis (*overlap days*).
   * `bsc_realizado.py`: apura o avanço físico ponderado pela duração das tarefas (a partir do próprio cronograma ou de planilha auxiliar opcional).
   * `bsc_cons.py`: consolida os indicadores **ICPP**, **IPP** e **IAP** até a data de referência de cada projeto.
3. **Visualização Analítica (`src/dashboard/app.py`):** consome os arquivos `.csv` gerados e exibe os indicadores gerenciais em uma aplicação web interativa construída com Streamlit e Altair.

---

## Estrutura do Repositório

```text
├── data/
│   ├── raw/            # Cronogramas-modelo de entrada (.xml e .pod)
│   ├── synthetic/      # Cronogramas sintéticos gerados para testes
│   └── processed/      # Bases consolidadas e indicadores em .csv
├── docs/               # Documentação técnica e diagramas
├── src/
│   ├── bsc/            # Cálculo de previsto, realizado e consolidação (ICPP, IPP, IAP)
│   ├── dashboard/      # Interface web interativa (Streamlit + Altair)
│   ├── extraction/     # Extração e parsing de arquivos .pod e .xml
│   ├── generator/      # Gerador de cronogramas sintéticos para validação
│   └── main.py         # Orquestrador do pipeline ETL
├── tests/              # Testes unitários automatizados das regras de negócio
└── requirements.txt    # Dependências do ambiente Python
```

---

## Tecnologias Utilizadas

* **Python 3.11+**
* **`xml.etree.ElementTree`** (nativa): navegação e extração da árvore hierárquica XML dos cronogramas.
* **Pandas**: tratamento tabular, limpeza, rateio temporal e consolidação das bases em CSV.
* **Streamlit & Altair**: construção do dashboard interativo e dos gráficos declarativos.
* **`unittest`** (nativa): validação automatizada das regras de cálculo dos indicadores.
* **OpenPyXL** *(opcional)*: leitura de planilhas Excel auxiliares de acompanhamento no cálculo do BSC realizado.

---

## Como Preparar e Executar

Execute os comandos abaixo no PowerShell, a partir da raiz do repositório.

### 1. Preparar o ambiente (uma vez)

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Se o PowerShell bloquear a ativação do ambiente virtual, utilize diretamente `.\.venv\Scripts\python.exe` no lugar de `python` nos comandos seguintes.

### 2. Gerar cronogramas sintéticos

```powershell
python .\src\generator\synthetic_generator.py
```

Por padrão, gera cinco arquivos `.xml` a partir de `data/raw/Cronograma Completo XML.xml`, grava-os em `data/synthetic` e registra código, nome e data de abertura em `data/processed/lista_mestre_projetos.csv`. Para definir a quantidade e obter resultados reprodutíveis:

```powershell
python .\src\generator\synthetic_generator.py --count 5 --seed 123
```

Para especificar outro modelo, pasta de saída ou lista mestre:

```powershell
python .\src\generator\synthetic_generator.py "data\raw\Cronograma Modelo XML.xml" --count 5 --output-dir "data\synthetic" --master-list "data\processed\lista_mestre_projetos.csv" --seed 123
```

Use `--no-noise` para gerar o progresso sem atrasos aleatórios ou consulte todas as opções com `python .\src\generator\synthetic_generator.py --help`.

* **Lógica de geração:** lotes com pelo menos três cronogramas distribuem projetos nos estágios inicial (15–30% das tarefas), intermediário (40–65%) e final (75–95%), preservando hierarquia, dependências, calendários, recursos, linhas de base e recalculando o progresso ponderado das atividades-resumo.

### 3. Extração e Cálculo dos Indicadores BSC

Para executar apenas a extração dos cronogramas de `data/raw` e `data/synthetic`:

```powershell
python .\src\main.py
```

Para executar a extração e todas as etapas de cálculo do BSC de uma só vez:

```powershell
python .\src\main.py --completo
```

Caso deseje executar cada módulo do BSC separadamente:

```powershell
python .\src\bsc\bsc_previsto.py calculate
python .\src\bsc\bsc_realizado.py calculate
python .\src\bsc\bsc_cons.py calculate
```

Para informar uma planilha Excel auxiliar com percentuais realizados (requer `openpyxl`):

```powershell
python .\src\bsc\bsc_realizado.py calculate --input-excel "caminho\para\arquivo.xlsx"
```

*(Nota: a planilha auxiliar afeta apenas o cálculo do BSC realizado; os indicadores ICPP, IPP e IAP utilizam os percentuais extraídos dos cronogramas.)*

#### Indicadores Consolidados (`bsc_cons.py`)

| Arquivo gerado | Conteúdo |
|---|---|
| `indicador_icpp.csv` | **ICPP** por projeto e mês ($P_{real} / P_{prev}$) e variação de avanço físico ($\Delta AV$) |
| `indicador_atividades_mensal.csv` | Quantidade de atividades previstas vs. realizadas por projeto e mês |
| `indicador_ipp.csv` | **IPP** por mês: projetos conformes / projetos ativos $\times 100$ |
| `indicador_iap.csv` | **IAP** por setor e mês: atividades concluídas / previstas $\times 100$ |

**Regras de apuração adotadas:**

1. **Atividade prevista no mês *m*:** tarefa cujo término programado ocorre em *m* e já venceu em relação à data de referência do projeto.
2. **Atividade realizada:** atividade prevista com 100% de conclusão registrada na fotografia do cronograma.
3. **Data de referência:** informada via `--data-referencia AAAA-MM-DD` (comum a todos) ou inferida automaticamente por projeto (último término concluído ou último início em andamento). O mês da data de referência é sinalizado como parcial (`MesParcial`) no ICPP, e o dashboard exibe o último mês completo como posição atual.
4. **Escopo do IAP:** considera apenas setores internos; exclui o recurso `"Cliente"`, atividades sem recurso atribuído e linhas-resumo. Tarefas compartilhadas entre múltiplos setores contabilizam para cada setor envolvido.

### 4. Testes Automatizados

Para validar as regras de cálculo dos indicadores:

```powershell
python -m unittest discover -s tests -v
```

### 5. Dashboard Interativo (Streamlit)

Com os arquivos `.csv` atualizados em `data/processed`, inicie a aplicação a partir da raiz do repositório:

```powershell
python -m streamlit run .\src\dashboard\app.py
```

O painel disponibiliza seis telas de análise: **Lista Mestre**, **Gráficos**, **Projetos (Cronograma)**, **Atividades Mensais**, **BSC (Previsto x Realizado)** e **Indicadores (ICPP, IPP e IAP)**.

---

## Limitações Conhecidas e Trabalhos Futuros

* **Data real de conclusão:** os cronogramas extraídos não registram a data efetiva de término das tarefas, fazendo com que IPP e IAP avaliem a conclusão das atividades vencidas sem distinguir entregas no prazo de entregas concluídas com atraso.
* **Processamento em lote:** a cada execução completa, todos os arquivos de entrada são reprocessados; a detecção incremental de arquivos modificados está prevista como evolução futura.
* **Correspondência textual:** o cruzamento com planilhas auxiliares de acompanhamento exige correspondência exata por código WBS ou nome da atividade.
* **Integrações corporativas:** integração futura com ferramentas de fluxo de trabalho e BI corporativo (como TOTVS Fluig e Power BI) e unificação das etapas em processo único para reduzir o tempo de inicialização das bibliotecas.
