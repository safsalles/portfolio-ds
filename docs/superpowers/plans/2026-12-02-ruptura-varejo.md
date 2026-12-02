# Painel de ruptura no varejo Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Construir o painel Power BI de ruptura da Vasco Mercados: vendas e preços reais do M5, estoque de loja, CD, pedidos e fornecedores simulados, e cada ruptura atribuída a uma causa com dono.

**Architecture:** Um pacote Python (`ruptura/`) carrega o M5, cria o cadastro simulado, calcula curva ABC e estoque ideal, simula 150 dias de operação com falhas injetadas e classifica cada ruptura do último dia por regras que só leem o estado (estoque, pedidos, trânsito). Um exportador grava o modelo estrela em CSV; o painel é um PBIP feito pela skill `powerbi-pbip`. Um script `refazer.py` reproduz tudo e testes conferem cada número do README.

**Tech Stack:** Python 3.12, numpy, pytest, Power BI (PBIP/PBIR + MCP de modelagem), DAX.

**Spec:** `portfolio-ds/docs/superpowers/specs/2026-12-02-ruptura-varejo-design.md`

## Global Constraints

- Base real: M5, CC BY 4.0, https://zenodo.org/records/12636070, arquivo `m5-forecasting-accuracy.zip` (48 MB). Citar a fonte no README e no painel. Dados brutos ficam em `ruptura-varejo/data/raw/` fora do git (`.gitignore`); só o que o pipeline exporta é versionado.
- 10 lojas, 3.049 produtos, 30.490 séries, 1.941 dias; **"hoje" = dia 1941 = 22/05/2016**. Região = estado (CA, TX, WI), um CD por região.
- Simulação: 150 dias terminando em "hoje" (60 de aquecimento, 90 exibidos); semente fixa em `config.py`.
- Curva ABC por loja, faturamento dos últimos 90 dias (unidades × preço), corte acumulado 80% / 15% / 5%; sem faturamento = C.
- Nível de serviço A 98% (Z 2,05), B 95% (Z 1,65), C 90% (Z 1,28). Estoque de segurança = Z × σ × √(LT + R); ideal = μ × (LT + R) + segurança, em caixas, arredondado para cima, **mínimo 1 caixa**. LT por loja entre 1 e 3 dias; R = 2 dias; μ, σ da venda diária dos últimos 90 dias.
- Nível de serviço da logística = LT da loja. Cerca de 24 fornecedores com prazo verdadeiro entre 5 e 25 dias; prazo usado no painel = média dos pedidos entregues. Sem tolerância sobre o prazo médio.
- Ordem das causas por par produto × loja zerada: trânsito (idade > nível de serviço = Logística/*Trânsito demorado*; senão Supply/*Pedido tardio*) → CD com estoque e pedido sem trânsito = Logística/*Sem despacho* → CD com estoque sem pedido = Supply/*Sem pedido* → CD zerado e excedente ≥ 1 caixa em outra loja da região = Desbalanceamento → pedido de compra além do prazo = Fornecedor → resto = Compra (*Sem pedido* ou *Pedido tardio*).
- Pedidos de reposição só são digitados em dias úteis; despacho de segunda a sábado.
- Marca: Vasco Mercados, preto e branco com detalhe em `#D62828`. Aviso "dados simulados" e crédito ao M5 visíveis no painel e no README. README em PT e EN.
- Nada de commit sem o Sérgio pedir: este plano não tem passos de commit.

## Review Focus

- Produto ativo sem nenhuma venda nos 90 dias (σ = 0, μ = 0): ideal = 1 caixa, e zero vira ruptura. Testado na Task 3.
- Produto sem preço registrado na semana: usa o último preço conhecido; se nunca teve preço, curva C. Testado na Task 3.
- Fornecedor sem nenhum pedido entregue no histórico: prazo médio cai para o prazo verdadeiro configurado, nunca divide por zero. Testado na Task 5.
- Loja zerada em região onde nenhuma outra loja tem excedente: nunca vira Desbalanceamento. Testado na Task 4.
- Dois pedidos de compra abertos do mesmo produto: vale o mais antigo para decidir Fornecedor. Testado na Task 4.

---

## Estrutura de arquivos (`portfolio-ds/ruptura-varejo/`)

- `baixar_m5.py`: baixa e extrai o M5 em `data/raw/`.
- `ruptura/config.py`: constantes e taxas de falha, semente.
- `ruptura/carga.py`: lê o M5 em arrays numpy.
- `ruptura/cadastro.py`: situação de compra, caixa, LT, fornecedores.
- `ruptura/estoque_ideal.py`: curva ABC e estoque ideal.
- `ruptura/estado.py`: dataclass `Estado` e enums de causa.
- `ruptura/metricas.py`: ruptura por produto e total.
- `ruptura/classificador.py`: regras de causa.
- `ruptura/simulacao.py`: loop diário e causa injetada.
- `ruptura/fornecedores.py`: prazo médio calculado do histórico.
- `ruptura/exportar.py`: modelo estrela em CSV.
- `refazer.py`: pipeline completo.
- `tests/`: um arquivo por módulo, mais `test_readme.py`.
- `powerbi/`: PBIP. `README.md`, `README.en.md`, `requirements.txt`, `.gitignore`.

---

### Task 1: Esqueleto, download e carga do M5

**Files:**
- Create: `ruptura-varejo/baixar_m5.py`, `ruptura/__init__.py`, `ruptura/config.py`, `ruptura/carga.py`, `requirements.txt`, `.gitignore`, `tests/test_carga.py`

**Interfaces:**
- Produces: `config.HOJE_DIA = 1941`, `config.SEMENTE`, `carga.carregar(raw_dir: Path) -> DadosM5`.
- `DadosM5`: `series: pandas-free structured` com `item_id: np.ndarray[str]`, `dept_id`, `cat_id`, `loja_id`, `estado_id` (todos shape `(30490,)`), `vendas: np.ndarray[int16] (30490, 1941)`, `preco: np.ndarray[float32] (30490, 1941)` (preço diário, NaN se sem preço), `datas: np.ndarray[datetime64[D]] (1941,)`.

- [ ] **Step 1: Teste** `test_carga_formato` em `tests/test_carga.py`: com os dados reais, `d.vendas.shape == (30490, 1941)`, `d.datas[-1] == np.datetime64("2016-05-22")`, `len(set(d.loja_id)) == 10`, `set(d.estado_id) == {"CA","TX","WI"}`. Teste `test_carga_amostra` com um mini M5 sintético (3 séries, 10 dias) criado em `tmp_path`: `carregar` devolve preço expandido por dia da semana `wm_yr_wk`.
- [ ] **Step 2:** Rodar `pytest tests/test_carga.py -v`; esperado: FAIL (módulo inexistente).
- [ ] **Step 3: `baixar_m5.py`** baixa `https://zenodo.org/api/records/12636070/files/m5-forecasting-accuracy.zip/content` em `data/raw/`, confere tamanho 48.009.163 bytes e extrai. Implementar `carregar` com `csv`/numpy (a base cabe em memória); expandir `sell_prices.csv` para dias via `calendar.csv` (`wm_yr_wk`).
- [ ] **Step 4:** Rodar `python baixar_m5.py` e `pytest tests/test_carga.py -v`; esperado: PASS.

### Task 2: Cadastro simulado

**Files:**
- Create: `ruptura/cadastro.py`, `tests/test_cadastro.py`

**Interfaces:**
- Consumes: `DadosM5`.
- Produces: `criar_cadastro(d: DadosM5, cfg: Config) -> Cadastro` com `ativo: np.ndarray[bool] (S,)`, `un_caixa: np.ndarray[int] (S,)` (valores em {6,12,24}), `fornecedor: np.ndarray[int] (S,)` (0..23), `lt_loja: dict[str, int]` (1..3), `prazo_verdadeiro: np.ndarray[float] (24,)` (5..25).

- [ ] **Step 1: Testes** em `tests/test_cadastro.py`: `test_ativo_ancorado_na_venda` (toda série com venda nos últimos 90 dias é ativa em ≥ 90% dos casos; nenhuma série sem venda em 12 meses é ativa), `test_ativo_sem_venda_existe` (há séries ativas sem venda nos últimos 90 dias), `test_cadastro_deterministico` (duas chamadas com a mesma semente dão arrays iguais), `test_faixas` (caixa em {6,12,24}, `lt_loja` entre 1 e 3, 24 fornecedores com prazo entre 5 e 25).
- [ ] **Step 2:** Rodar; esperado FAIL.
- [ ] **Step 3: Implementar `criar_cadastro`** com `np.random.default_rng(cfg.semente)`. Fornecedor por hash do `item_id`, estável entre execuções.
- [ ] **Step 4:** Rodar; esperado PASS.

### Task 3: Curva ABC e estoque ideal

**Files:**
- Create: `ruptura/estoque_ideal.py`, `tests/test_estoque_ideal.py`

**Interfaces:**
- Consumes: `DadosM5`, `Cadastro`.
- Produces: `curva_abc(d, hoje: int) -> np.ndarray[str] (S,)` (valores "A","B","C"); `estoque_ideal(d, cad, curva, hoje: int, cfg) -> np.ndarray[int] (S,)` em caixas.

- [ ] **Step 1: Testes:** `test_curva_por_loja` (em cada loja, o faturamento acumulado das séries A cobre ≥ 80% e A+B ≥ 95% do faturamento da loja), `test_sem_faturamento_e_C`, `test_preco_ausente_usa_ultimo_conhecido` (série sintética com NaN no meio usa o último preço; sem preço algum fica C), `test_ideal_minimo_uma_caixa` (série ativa, venda zero nos 90 dias, ideal == 1), `test_ideal_formula` (série sintética μ=10, σ=2, LT=2, R=2, curva A, un_caixa=12: ideal == ceil((10×4 + 2.05×2×2) / 12) == 4).
- [ ] **Step 2:** Rodar; esperado FAIL.
- [ ] **Step 3: Implementar** `curva_abc` (ordena por faturamento 90 dias dentro de cada `loja_id`; cortes 80/15/5) e `estoque_ideal` (μ, σ da venda diária 90 dias; Z por curva; `LT` de `cad.lt_loja`).
- [ ] **Step 4:** Rodar; esperado PASS.

### Task 4: Estado, métricas e classificador de causa

**Files:**
- Create: `ruptura/estado.py`, `ruptura/metricas.py`, `ruptura/classificador.py`, `tests/test_metricas.py`, `tests/test_classificador.py`

**Interfaces:**
- Produces em `estado.py`: `Causa(IntEnum)`: `NENHUMA, COMPRA, SUPPLY, LOGISTICA, FORNECEDOR, DESBALANCEAMENTO`; `Subtipo(IntEnum)`: `NENHUM, SEM_PEDIDO, PEDIDO_TARDIO, TRANSITO_DEMORADO, SEM_DESPACHO`; `@dataclass Estado` com `estoque_loja_un (S,)`, `un_caixa (S,)`, `ideal_cx (S,)`, `ativo (S,)`, `regiao (S,)`, `produto (S,)` (índice do item), `estoque_cd_un (R, P)`, `transito_idade (S,)` (-1 se não há trânsito, senão dias desde o pedido), `reposicao_aberta (S,)` (bool), `compra_aberta_idade (R, P)` (-1 se não há pedido de compra, senão idade do mais antigo), `prazo_medio_fornecedor (R, P)` (dias), `sla_logistica (S,)` (dias).
- `metricas.ruptura_por_produto(estado) -> np.ndarray[float] (P,)`; `metricas.ruptura_total(estado) -> float`.
- `classificador.classificar(estado) -> tuple[np.ndarray[int8], np.ndarray[int8]]` (causa, subtipo), `NENHUMA` onde a série não está zerada ou não é ativa.

- [ ] **Step 1: Testes de métricas** (`test_metricas.py`): `test_dois_de_dez_e_20_porcento` (produto ativo em 10 lojas, zerado em 2: 0,20); `test_ruptura_total` (4 produtos ativos, 1 zerado em ao menos uma loja: 0,25); `test_inativo_nao_conta`.
- [ ] **Step 2: Testes do classificador** (`test_classificador.py`), um por linha da tabela de causas, com estados mínimos montados à mão: `test_transito_acima_do_sla_e_logistica_demorado`, `test_transito_dentro_do_sla_e_supply_tardio`, `test_cd_com_estoque_pedido_sem_transito_e_logistica_sem_despacho`, `test_cd_com_estoque_sem_pedido_e_supply_sem_pedido`, `test_cd_zerado_com_excedente_e_desbalanceamento` (outra loja com `estoque − ideal ≥ 1 caixa`), `test_excedente_so_conta_na_mesma_regiao`, `test_sem_excedente_nunca_desbalanceia` (Review Focus), `test_pedido_alem_do_prazo_e_fornecedor`, `test_pedido_dentro_do_prazo_e_compra_tardio`, `test_sem_pedido_e_compra_sem_pedido`, `test_dois_pedidos_vale_o_mais_antigo` (Review Focus; a coluna `compra_aberta_idade` já traz o mais antigo, o teste cobre o montador em `simulacao`/`exportar` quando existir), `test_loja_nao_zerada_e_nenhuma`.
- [ ] **Step 3:** Rodar; esperado FAIL.
- [ ] **Step 4: Implementar** `metricas` e `classificar` vetorizados; o excedente de uma loja só pode ser doado se ela não for a própria loja zerada e estiver na mesma `regiao`.
- [ ] **Step 5:** Rodar `pytest tests/test_metricas.py tests/test_classificador.py -v`; esperado PASS.

### Task 5: Simulação diária e fornecedores

**Files:**
- Create: `ruptura/simulacao.py`, `ruptura/fornecedores.py`, `tests/test_simulacao.py`, `tests/test_fornecedores.py`

**Interfaces:**
- Consumes: `DadosM5`, `Cadastro`, `ideal_cx`, `Config`.
- Produces: `simular(d, cad, ideal_cx, cfg) -> Resultado` com `estado: Estado` (do dia 1941), `historico: np.ndarray` com colunas `(dia, loja, categoria, causa, ativos, zerados)` para os 90 últimos dias, `entregas: list[dict]` (`fornecedor, produto, regiao, data_pedido, data_entrega`), `causa_injetada: np.ndarray[int8] (S,)`, `subtipo_injetado (S,)`.
- `fornecedores.prazo_medio(entregas, prazo_verdadeiro: np.ndarray) -> np.ndarray[float] (24,)`.

- [ ] **Step 1: Testes:** `test_simulacao_deterministica` (duas execuções com mesma semente dão `estado.estoque_loja_un` iguais), `test_estoque_nunca_negativo`, `test_pedido_reposicao_so_em_dia_util` (todo pedido de reposição registrado tem dia da semana de segunda a sexta), `test_historico_90_dias`, `test_prazo_medio_das_entregas` (entregas sintéticas de 4, 6 e 8 dias: 6,0), `test_fornecedor_sem_entregas_usa_prazo_verdadeiro` (Review Focus).
- [ ] **Step 2:** Rodar; esperado FAIL.
- [ ] **Step 3: Implementar `simular`** conforme a seção 7 do spec (lojas vendem `min(demanda real, estoque)`, reposição só em dia útil com `cfg.p_esquece`, despacho com `cfg.p_despacho` e fração travada, CD pede ao fornecedor com `cfg.p_compra`, entrega com o prazo do fornecedor mais atraso eventual). Cada falha injetada grava `causa_injetada` e `subtipo_injetado` da série.
- [ ] **Step 4: Implementar `prazo_medio`**; rodar `pytest tests/test_simulacao.py tests/test_fornecedores.py -v`; esperado PASS.

### Task 6: Calibração e teste de ouro

**Files:**
- Modify: `ruptura/config.py` (taxas)
- Create: `tests/test_calibracao.py`

**Interfaces:**
- Consumes: `simular`, `classificar`, `ruptura_total`.

- [ ] **Step 1: Testes:** `test_ruptura_total_entre_4_e_8_porcento`, `test_cada_causa_tem_pelo_menos_5_porcento` (inclui Desbalanceamento; se ficar abaixo, ajustar as taxas em `config.py`, e se mesmo assim não passar, reduzir o limite de Desbalanceamento para 2% e registrar no README que há só 3 a 4 lojas por região), `test_ouro_classificacao_bate_com_causa_injetada` (para as séries zeradas com causa injetada: igual ao classificador, exceto quando existe excedente em outra loja da região, caso em que o classificador devolve `DESBALANCEAMENTO`; o teste exige ≥ 95% de acerto e imprime a matriz de confusão).
- [ ] **Step 2:** Rodar; esperado FAIL com os valores iniciais.
- [ ] **Step 3:** Ajustar `p_esquece`, `p_despacho`, fração travada, `p_compra`, probabilidade de atraso do fornecedor em `config.py` até os testes passarem; anotar os valores finais e os resultados no cabeçalho de `config.py`.
- [ ] **Step 4:** Rodar `pytest tests/test_calibracao.py -v`; esperado PASS.

### Task 7: Exportação do modelo estrela

**Files:**
- Create: `ruptura/exportar.py`, `tests/test_exportar.py`
- Output: `ruptura-varejo/powerbi/dados/*.csv`

**Interfaces:**
- Produces: `exportar(res: Resultado, d, cad, ideal_cx, curva, cls, saida: Path) -> None`, que grava `dim_data.csv`, `dim_loja.csv`, `dim_produto.csv`, `dim_fornecedor.csv`, `dim_causa.csv`, `fato_estoque_hoje.csv`, `fato_estoque_cd.csv`, `fato_pedido_compra_aberto.csv`, `fato_ruptura_diaria.csv`, `entregas_fornecedor.csv`, conforme a seção 8 do spec.

- [ ] **Step 1: Testes:** `test_arquivos_gerados` (os 10 CSV existem), `test_chaves_unicas` (dimensões sem duplicata na chave), `test_integridade_referencial` (toda loja, produto e fornecedor das fatos existe nas dimensões), `test_ruptura_diaria_soma_com_hoje` (zerados do último dia em `fato_ruptura_diaria` == zerados em `fato_estoque_hoje`).
- [ ] **Step 2:** Rodar; esperado FAIL.
- [ ] **Step 3: Implementar `exportar`** com `csv` da biblioteca padrão, UTF-8, separador `,`, ponto decimal.
- [ ] **Step 4:** Rodar; esperado PASS.

### Task 8: Pipeline `refazer.py`

**Files:**
- Create: `ruptura-varejo/refazer.py`, `tests/test_refazer.py`

- [ ] **Step 1: Teste** `test_refazer_idempotente`: rodar duas vezes gera CSV idênticos (hash SHA-256 iguais).
- [ ] **Step 2: Implementar `main()`** encadeando baixar (se faltar), `carregar`, `criar_cadastro`, `curva_abc`, `estoque_ideal`, `simular`, `classificar`, `exportar`; imprime um resumo com os números do README (ruptura total, por causa, por região, prazo médio por fornecedor).
- [ ] **Step 3:** Rodar `python refazer.py` e `pytest tests/test_refazer.py -v`; esperado PASS.

### Task 9: Modelo semântico e medidas no Power BI

**Files:**
- Create: `ruptura-varejo/powerbi/ruptura.pbip` e pastas geradas pela skill; tema `powerbi/tema-vasco.json`.

**Interfaces:**
- Consumes: os 10 CSV de `powerbi/dados/`.
- Produces: medidas DAX `Ruptura Total %`, `Itens Zerados`, `Itens Ativos`, `Ruptura por Causa %`, `Prazo Médio Fornecedor`, `Pedidos Atrasados`, `Ruptura Média por Dia da Semana`.

- [ ] **Step 1:** Carregar a skill `powerbi-pbip` e seguir o fluxo dela (MCP de modelagem para o modelo, PBIR para os visuais). Criar o PBIP com as tabelas, os relacionamentos da estrela e a tabela de datas.
- [ ] **Step 2:** Escrever as medidas; para cada uma, conferir com consulta DAX o valor contra o que o `refazer.py` imprimiu (`Ruptura Total %` deve bater com o resumo, a menos de arredondamento).
- [ ] **Step 3:** Aplicar `tema-vasco.json` (preto, branco, `#D62828`).

### Task 10: Telas do painel

**Files:**
- Modify: arquivos PBIR da página, dentro de `powerbi/`.

- [ ] **Step 1: Montar as 5 telas** da seção 9 do spec: Visão geral, Ações por área, Lojas e regiões, Fornecedores, Detalhe produto × loja. Aviso "dados simulados" e crédito ao M5 no rodapé de todas as telas.
- [ ] **Step 2:** Abrir o painel pela skill (Power BI Desktop via controle da máquina), fotografar cada tela e conferir: cartões batem com o resumo do `refazer.py`, a lista de ação de cada área só traz as causas do seu dono, filtros de região e dia da semana funcionam.
- [ ] **Step 3:** Salvar os prints em `ruptura-varejo/docs/telas/` para o README.

### Task 11: README e teste dos números

**Files:**
- Create: `ruptura-varejo/README.md`, `README.en.md`, `tests/test_readme.py`

- [ ] **Step 1: Teste** `test_readme_confere_numeros`: extrai do README os números marcados com `<!-- n:chave -->` e compara, com a saída de `refazer.py`, ruptura total, % por causa e região, e prazo médio dos 24 fornecedores (tolerância de arredondamento de 0,1 p.p.).
- [ ] **Step 2:** Rodar; esperado FAIL.
- [ ] **Step 3: Escrever os READMEs** (PT e EN) com: o que é real e o que é simulado (primeiro parágrafo), as regras das causas, a fórmula do estoque ideal, os resultados com os marcadores, os prints, como reproduzir (`python baixar_m5.py`, `python refazer.py`) e a atribuição do M5. Dizer que o padrão por dia da semana é premissa do modelo.
- [ ] **Step 4:** Rodar `pytest -v` na pasta inteira; esperado: todos PASS.

---

## Self-review

- **Cobertura do spec:** definições (seção 5) nas Tasks 3 e 4; decisões (6) na Task 2; simulação (7) na Task 5 e calibração na 6; modelo de dados (8) na Task 7; telas (9) na Task 10; reprodutibilidade (10) nas Tasks 8 e 11; restrição de licença na Task 1 e no README.
- **Consistência:** `Estado`, `Causa`, `Subtipo`, `classificar` e `simular` têm as mesmas assinaturas nas tasks que os usam.
- **Proporção:** o plano não traz corpos de função; cada passo de código dá assinatura, arquivo e os valores do spec.
