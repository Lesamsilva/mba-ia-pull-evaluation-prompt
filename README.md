# Pull, Otimização e Avaliação de Prompts com LangChain e LangSmith

## 1. Objetivo do projeto

Este projeto implementa o ciclo acadêmico de Pull, Otimização e Avaliação de Prompts:

1. Recuperar o prompt original v1 do LangSmith Prompt Hub.
2. Otimizar o prompt para converter relatos de bugs em User Stories.
3. Publicar o prompt v2 com metadados no LangSmith.
4. Avaliar as duas versões com o mesmo dataset e métricas customizadas.
5. Validar estruturalmente o prompt com testes determinísticos.

O critério acadêmico exige Helpfulness, Correctness, F1-Score, Clarity, Precision e a média geral iguais ou superiores a 0,8.

## 2. Tecnologias utilizadas

- Python 3.11.18
- LangChain e LangChain Core
- LangSmith 0.13.0
- Google Gemini `gemini-3.1-flash-lite`, usado na geração e na avaliação
- PyYAML
- Pytest

O provedor Google é configurado no `.env.example`. O código preserva suporte a provedores configuráveis, mas os experimentos documentados utilizaram Gemini.

## 3. Arquitetura e fluxo de processamento

```text
LangSmith Prompt Hub
        │
        ▼
src/pull_prompts.py ──► prompts/bug_to_user_story_v1.yml
                                  │
                                  ▼
                       prompts/bug_to_user_story_v2.yml
                                  │
                                  ▼
src/push_prompts.py ──► Prompt Hub público + tags/metadados
                                  │
                                  ▼
src/evaluate.py ──────► Dataset de 15 exemplos + LLM-as-a-Judge
                                  │
                                  ▼
                 feedback no LangSmith + resultados agregados
```

Componentes principais:

- `src/pull_prompts.py`: recupera `leonanluppi/bug_to_user_story_v1` com `dangerously_pull_public_prompt=True` e salva sua representação local em YAML.
- `prompts/bug_to_user_story_v2.yml`: contém descrição, versão, técnicas, System Prompt e Human Prompt. A única variável do template é `{bug_report}`, inserida na mensagem Human.
- `src/push_prompts.py`: valida tipos, versão, técnicas e variáveis; constrói `ChatPromptTemplate`; publica o v2 com `is_public=True`, descrição e tags.
- `src/evaluate.py`: carrega os 15 exemplos, puxa o prompt público, executa o experimento e grava as cinco notas como feedback.
- `src/metrics.py`: contém as métricas base e suas regras de avaliação.
- `src/utils.py`: concentra carregamento YAML, configuração de ambiente e utilitários.
- `tests/test_prompts.py`: contém seis testes estruturais determinísticos.

O dataset original e os arquivos de produção preservados pelo desafio não foram alterados.

## 4. Técnicas Aplicadas (Fase 2)

O prompt definitivo utiliza exatamente cinco técnicas, declaradas em `techniques_applied`.

### Role Prompting

Define a atuação da LLM como especialista em análise de requisitos e elaboração de User Stories orientadas ao valor de negócio. Isso direciona a escolha de persona sem inventar cargo, permissão ou responsabilidade.

Exemplo do YAML: a instrução inicia com “Você é especialista em análise de requisitos...”.

### Few-Shot Prompting

Inclui três pares sintéticos de Input/Output, cobrindo bug funcional simples, regra quantitativa de estoque e integração técnica com informação incompleta. Os exemplos ensinam o padrão esperado sem depender de relatos do dataset de avaliação.

Exemplo: o caso de estoque informa 12 unidades por caixa e 3 caixas; a saída demonstra o cálculo `3 × 12 = 36`.

### Structured Output

Padroniza a resposta textual em `User Story`, `Critérios de aceitação`, e, apenas quando pertinentes, `Contexto técnico` e `Premissas ou pontos a confirmar`. A User Story usa:

```text
Como [persona], eu quero [objetivo], para que [benefício].
```

Os critérios usam BDD com `Dado`, `Quando`, `Então` e `E` quando necessário. Não é exigido JSON.

### Constraint-based Prompting

Restringe a resposta às evidências do relato, preservando valores, regras, volume, horário, ambiente e comportamentos incorretos informados. Proíbe metas, SLAs, requisitos de UX, causas raiz, números e restrições não fundamentados.

Também separa requisitos funcionais de contexto técnico e investigação, tratando causas técnicas como hipóteses.

### Self-Verification

Antes de responder, a própria chamada de geração verifica silenciosamente cobertura, fidelidade ao domínio, cálculos, redundâncias e requisitos inventados. Não há chamada adicional à LLM nem exposição do raciocínio interno.

## 5. Metodologia de avaliação

Foram utilizados os mesmos 15 exemplos do dataset original, o mesmo modelo de geração e avaliação (`gemini-3.1-flash-lite`) e os mesmos avaliadores nos três experimentos.

O projeto utiliza LLM-as-a-Judge: os avaliadores recebem o relato, a resposta gerada e a referência do dataset. Em `evaluate_f1_score()`, a LLM estima Precision e Recall internos; o código Python calcula o F1-Score pela média harmônica `F1 = 2 × Precision × Recall / (Precision + Recall)`. Clarity e a métrica independente Precision são obtidas por seus respectivos avaliadores (`evaluate_clarity()` e `evaluate_precision()`). A Precision interna usada no F1 não deve ser confundida com a métrica independente retornada por `evaluate_precision()`.

As métricas derivadas são calculadas por:

- `Helpfulness = (Clarity + Precision) / 2`
- `Correctness = (F1-Score + Precision) / 2`

A média geral é a média aritmética das cinco métricas agregadas. A aprovação exige cada métrica agregada e a média geral `>= 0,8`; não basta apenas atingir a média.

## 6. Resultados Finais

### Métricas

| Métrica | Baseline v1 | V2 primeira revisão | V2 segunda revisão |
|---|---:|---:|---:|
| Helpfulness | 0,8830 | 0,8677 | 0,8697 |
| Correctness | 0,8395 | 0,8421 | 0,8287 |
| F1-Score | 0,8264 | 0,8390 | 0,8114 |
| Clarity | 0,9133 | 0,8900 | 0,8933 |
| Precision | 0,8527 | 0,8453 | 0,8460 |
| Média geral | 0,8630 | 0,8568 | 0,8498 |

Os três experimentos foram aprovados em todas as métricas e na média geral.

### Indicadores operacionais do LangSmith

| Indicador | Baseline v1 | V2 primeira revisão | V2 segunda revisão |
|---|---:|---:|---:|
| Execuções | 15 | 15 | 15 |
| Input tokens | 5.503 | 20.129 | 15.599 |
| Output tokens | 5.489 | 4.570 | 5.470 |
| Total de tokens | 10.992 | 24.699 | 21.069 |
| Custo estimado em USD | 0,0097 | 0,0119 | 0,0122 |
| Latência P50 aproximada | 1,67 s | 1,40 s | 1,54 s |

Os custos exibidos pelo LangSmith são estimativas do experimento e não representam necessariamente o custo integral das chamadas dos avaliadores.

Na primeira revisão do v2, F1-Score e Correctness melhoraram em relação ao baseline, mas a média geral diminuiu. A quantidade de exemplos com F1-Score inferior a 0,8 caiu de seis no baseline para três.

A segunda revisão reduziu o System Prompt de 781 para 551 palavras, porém apresentou redução na média geral e no F1-Score em relação à primeira revisão.

## 7. Análise qualitativa dos resultados

Os três tracings selecionados mostram limites práticos da tarefa e da referência de avaliação:

- **Relatório de vendas:** houve dificuldade de cobertura integral dos requisitos e de distinção entre um timeout técnico observado e um objetivo de performance.
- **Imagens no Safari:** algumas respostas extrapolaram hipóteses técnicas e requisitos não explicitados pelo relato.
- **Cálculo de desconto no pipeline de vendas:** os valores numéricos e as regras de negócio foram preservados, mas houve limitações de cobertura.

Algumas respostas de referência introduzem requisitos que não aparecem nos relatos originais. Isso limita a interpretação das notas: a LLM não deve inventar requisitos apenas para reproduzir uma referência que extrapola as evidências disponíveis.

## 8. Justificativa da escolha do prompt definitivo

A primeira revisão do v2 foi selecionada como base definitiva por apresentar, entre as duas revisões do v2, a melhor média geral, o melhor F1-Score e o melhor Correctness, além de menor custo estimado e menor latência P50.

Revisões públicas:

- Primeira revisão: `c3332a4d`
- Segunda revisão: `c54a960f`
- Revisão definitiva restaurada: `b2470a53`

A revisão definitiva restaurada possui conteúdo idêntico ao da primeira revisão, conforme validação local e remota. Não houve um quarto experimento após a restauração; portanto, os resultados atribuídos à definitiva correspondem à avaliação histórica da primeira revisão equivalente.

Essa escolha não demonstra superioridade geral do v2 sobre o baseline. Ela representa a seleção da revisão v2 mais adequada entre as alternativas experimentadas, considerando qualidade agregada e custo operacional.

## 9. Testes automatizados

`tests/test_prompts.py` possui seis testes estruturais:

1. Presença e conteúdo não vazio do System Prompt.
2. Definição explícita de papel.
3. Formato de User Story e critérios BDD.
4. Três pares completos de Few-Shot Input/Output.
5. Ausência case-insensitive de `[TODO]`.
6. Validação das cinco técnicas, nomes, propósitos e ausência de duplicatas.

Resultado confirmado: **6 testes aprovados em 0,03 segundo**.

Esses testes são determinísticos, estruturais e não fazem chamadas externas. Eles não substituem a avaliação semântica realizada no LangSmith.

## 10. Evidências experimentais e links públicos

### Links

- Repositório: <https://github.com/Lesamsilva/mba-ia-pull-evaluation-prompt>
- Prompt original: <https://smith.langchain.com/hub/leonanluppi/bug_to_user_story_v1>
- Prompt otimizado definitivo: <https://smith.langchain.com/hub/lsamsilva/bug_to_user_story_v2>
- Dataset público com experimentos: <https://smith.langchain.com/public/896d4b97-3c1f-4df6-90bf-8800ef5e7ace/d>

### Screenshots das avaliações

![Avaliação baseline v1](docs/evidencias/01-baseline-v1-langsmith.png)

![Avaliação v2](docs/evidencias/03-avaliacao-v2-langsmith.png)

### Tracings

- [Tracing de performance — screenshot](docs/evidencias/06-tracing-performance-relatorio.png) · [JSON sanitizado](docs/evidencias/06-tracing-performance-relatorio.json)
- [Tracing de imagens no Safari — screenshot](docs/evidencias/07-tracing-imagens-safari.png) · [JSON sanitizado](docs/evidencias/07-tracing-imagens-safari.json)
- [Tracing de cálculo de desconto — screenshot](docs/evidencias/08-tracing-calculo-desconto.png) · [JSON sanitizado](docs/evidencias/08-tracing-calculo-desconto.json)

Os três JSONs são exportações sanitizadas: preservam o conteúdo acadêmico dos inputs e outputs e a hierarquia de execução, mas removem UUIDs internos, identificadores de organização/workspace, `dotted_order`, assinaturas, safety metadata e outros metadados internos desnecessários para publicação pública.

## 11. Como Executar

### Pré-requisitos

- Python 3.11.
- Conta e API key do LangSmith para pull, push e avaliação.
- API key do Google AI Studio para o Gemini.
- Handle público do LangSmith Hub para publicar o prompt.

### Ambiente virtual e dependências

```bash
python -m venv .venv
source .venv/bin/activate
# Windows (Prompt de Comando): .venv\Scripts\activate
# Windows (PowerShell): .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

### Configuração

Copie o template e preencha os valores localmente, sem versionar credenciais:

```bash
cp .env.example .env
```

Configure no `.env` as variáveis previstas pelo projeto, incluindo:

```dotenv
LANGSMITH_API_KEY=<sua-chave-langsmith>
USERNAME_LANGSMITH_HUB=<seu-handle>
GOOGLE_API_KEY=<sua-chave-google>
LLM_PROVIDER=google
LLM_MODEL=gemini-3.1-flash-lite
EVAL_MODEL=gemini-3.1-flash-lite
LANGSMITH_PROJECT=mba-ia-pull-evaluation-prompt
LANGSMITH_TRACING=true
LANGSMITH_ENDPOINT=https://api.smith.langchain.com
```

Substitua apenas os placeholders localmente; não inclua credenciais reais no repositório.

O handle público deve ser criado no LangSmith antes do push. Ele é usado no identificador `{username}/bug_to_user_story_v2`.

### Ordem de execução

1. Recuperar o prompt original:

   ```bash
   python src/pull_prompts.py
   ```

2. Revisar ou otimizar `prompts/bug_to_user_story_v2.yml`.

3. Validar e publicar o prompt v2:

   ```bash
   python src/push_prompts.py
   ```

4. Executar a avaliação no LangSmith:

   ```bash
   python src/evaluate.py
   ```

   Esse comando avalia o prompt v2 publicado em `{username}/bug_to_user_story_v2`, usando o dataset, modelo e avaliadores configurados.

### Reproduzir o baseline v1

O `main()` de `src/evaluate.py` lista o v2 por padrão. Para avaliar o prompt original sem modificar esse arquivo, reutilize suas funções públicas `create_evaluation_dataset()`, `run_experiment()` e `display_results()`:

```bash
PYTHONPATH=src python - <<'PY'
import os
from langsmith import Client
from evaluate import create_evaluation_dataset, run_experiment, display_results

client = Client()
dataset_name = f"{os.environ['LANGSMITH_PROJECT']}-eval"
create_evaluation_dataset(client, dataset_name, "datasets/bug_to_user_story.jsonl")
prompt_name = "leonanluppi/bug_to_user_story_v1"
scores, experiment_url = run_experiment(client, prompt_name, dataset_name)
display_results(prompt_name, scores)
print(experiment_url)
PY
```

Esse procedimento reutiliza o mesmo dataset, `LLM_MODEL`, `EVAL_MODEL`, provider e avaliadores do fluxo do v2. Não execute o exemplo sem necessidade: ele consome tokens da API e cria um novo experimento no LangSmith.

5. Executar os testes estruturais:

   ```bash
   python -m pytest tests/test_prompts.py -v
   ```

Os scripts de pull, push e avaliação dependem de credenciais válidas e de conexão com os serviços. Nenhuma credencial deve ser incluída no código, no YAML ou neste README.

## 12. Conclusão e limitações

O projeto implementa o fluxo completo solicitado: recuperação do prompt v1, construção do v2 com cinco técnicas, publicação pública versionada, avaliação no LangSmith, tracing e testes estruturais. Todas as configurações experimentais documentadas atingiram o critério acadêmico de aprovação.

As conclusões são limitadas por:

- Apenas 15 exemplos no dataset.
- Uma execução experimental por configuração avaliada.
- Possível variabilidade das avaliações realizadas pela LLM.
- Uso do mesmo dataset durante desenvolvimento e avaliação.
- Ausência de dataset independente de validação.
- Divergências entre relatos originais e respostas de referência.
- Três ciclos de avaliação: baseline e duas revisões experimentais do v2.
- Ausência de evidência de superioridade geral do v2 sobre o baseline.

Assim, os resultados sustentam a aprovação acadêmica das versões avaliadas, mas não uma conclusão geral de superioridade, generalização ou estabilidade fora deste dataset e desta configuração experimental.
