# Job Finder para todos: plano de implementação

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Um `.exe` de duplo clique, sem instalar Python, em que cada pessoa configura cargos e filtros por modelo (Remoto, Híbrido, Presencial) e vê as vagas numa página local.

**Architecture:** Um pacote novo `job-finder/app/` ao lado do bot atual, que não é alterado. Ele reaproveita `fontes/`, `afinidade.py`, `util.py` e `hibrido_rj.dias_presenciais`. Um servidor HTTP local (stdlib) serve uma página única e uma API JSON. Perfil e estado ficam em `%APPDATA%\JobFinder`. PyInstaller empacota tudo, com o Chromium do Playwright junto.

**Tech Stack:** Python 3, `http.server` (stdlib), HTML/JS sem framework, Playwright 1.64.1 (já em `requirements.txt`), PyInstaller, pytest (padrão dos `tests/` atuais).

**Spec:** `docs/superpowers/specs/2026-11-17-job-finder-para-todos-design.md`

## Global Constraints

- Só Windows. Sem hospedagem, sem e-mail, sem agendamento (botão "Atualizar").
- Nenhum dado do usuário sai do computador dele; o servidor escuta só em `127.0.0.1`.
- O usuário nunca edita arquivo: tudo pela interface.
- Três modelos: `remoto`, `hibrido`, `presencial`, cada um com `ativo` e a sua própria lista `cargos`; sem lista comum e sem perfis múltiplos.
- Fontes da primeira versão: LinkedIn (sem login), Gupy, Glassdoor, InfoJobs, Vagas.com, Remotar. Futebol, Jobs In Football e filtros PcD/minorias/engenharia de dados ficam fora.
- O bot atual (`job_finder.py` e módulos que ele usa) continua funcionando sem mudança de comportamento; testes existentes em `tests/` seguem passando.
- Comparação de texto sempre via `util.normalizar` (sem acento, sem maiúscula).

## Review Focus

1. Modelo ligado com lista de cargos vazia, ou todos desligados: nenhuma busca roda e a tela diz o que falta.
2. Fonte bloqueada ou fora do ar (LinkedIn pede verificação, Playwright sem Chromium): as outras seguem e a tela mostra qual falhou.
3. Cargo com acento/maiúscula diferente do título ("Designer Gráfico" vs "designer grafico") casa igual.
4. Vaga sem modelo informado e sem pista na descrição: não aparece em nenhuma aba (decisão: descartar), mas conta nos cortes mostrados.
5. Arquivo de perfil corrompido ou ausente, clique duplo em "Atualizar" durante uma busca, porta ocupada ao abrir: perfil volta ao padrão com aviso, segunda busca é recusada, o programa tenta a porta seguinte.

---

### Task 1: Perfil de busca

**Files:**
- Create: `job-finder/app/__init__.py`, `job-finder/app/perfil.py`
- Test: `job-finder/tests/test_app_perfil.py`

**Interfaces:**
- Produces: `PASTA_DADOS: str` (`%APPDATA%\JobFinder`); `perfil_padrao() -> dict`; `carregar(caminho=None) -> tuple[dict, str | None]` (perfil, aviso); `salvar(perfil, caminho=None) -> None`; `validar(perfil) -> list[str]` (problemas em português; vazio = ok); `modelos_ativos(perfil) -> list[str]`.
- Formato: `{"ferramentas": [str], "empresas_evitar": [str], "remoto": {"ativo": bool, "cargos": [str], "palavras_excluir": [str], "aceita_exterior": bool}, "hibrido": {"ativo", "cargos", "palavras_excluir", "cidades": [str], "max_dias_escritorio": int}, "presencial": {"ativo", "cargos", "palavras_excluir", "cidades"}}`.

- [ ] **Step 1: Escrever os testes** (`test_padrao_tem_tres_modelos_desligados_sem_cargos`, `test_salvar_e_carregar_ida_e_volta`, `test_arquivo_corrompido_volta_ao_padrao_com_aviso`, `test_arquivo_ausente_volta_ao_padrao_sem_aviso`, `test_validar_modelo_ativo_sem_cargos_aponta_o_modelo`, `test_validar_hibrido_ativo_sem_cidades_aponta`, `test_modelos_ativos_na_ordem_remoto_hibrido_presencial`). Todos usam `tmp_path`.
- [ ] **Step 2: Rodar** `pytest job-finder/tests/test_app_perfil.py -v`; esperado: FAIL (módulo inexistente).
- [ ] **Step 3: Implementar** as funções acima em `app/perfil.py`. `max_dias_escritorio` padrão 2. Escrita atômica (arquivo temporário + `os.replace`).
- [ ] **Step 4: Rodar** o mesmo comando; esperado: PASS.
- [ ] **Step 5: Commit** `feat(app): perfil de busca por modelo`.

### Task 2: Estado local (candidatei, descartar, nunca mais)

**Files:**
- Create: `job-finder/app/estado.py`
- Test: `job-finder/tests/test_app_estado.py`

**Interfaces:**
- Consumes: `memoria.chaves(vaga)` (chaves de identidade da vaga, já existe).
- Produces: `carregar(caminho=None) -> dict`; `marcar(estado, vaga, acao: "candidatei"|"descartada"|"nunca_empresa", hoje=None) -> dict`; `esconder(vagas, estado, hoje=None) -> list[dict]` (tira descartadas, candidatadas há mais de 30 dias e empresas "nunca mais"); `salvar(estado, caminho=None)`.
- Regra: candidatadas ficam visíveis por 30 dias com a data (campo `candidatei_em` na vaga devolvida); empresa "nunca mais" é comparada por `util.empresa_base`.
- Histórico: `historico(estado) -> list[dict]` devolve todas as candidaturas de sempre (`titulo`, `empresa`, `link`, `modelo`, `candidatei_em`), mais recentes primeiro. `marcar(..., "candidatei")` guarda esses campos.
- Novidades: `marcar_novas(vagas, estado, hoje=None) -> list[dict]` põe `nova: True` nas vagas cuja chave (`memoria.chaves`) não estava em `estado["vistas"]` e depois registra todas como vistas (com data). Chaves vistas há mais de `memoria.DIAS_PARA_ESQUECER` dias voltam a contar como novas. Na primeira coleta de todas (estado sem `vistas`) nenhuma vaga é marcada nova.

- [ ] **Step 1: Testes** `test_descartada_some_para_sempre`, `test_candidatei_fica_30_dias_e_depois_some`, `test_nunca_mais_empresa_some_todas_as_vagas_dela`, `test_arquivo_corrompido_devolve_estado_vazio`, `test_historico_guarda_candidaturas_de_sempre_mais_recentes_primeiro`, `test_vaga_vista_na_coleta_anterior_nao_e_nova`, `test_primeira_coleta_nao_marca_nada_como_nova`, `test_vaga_vista_ha_mais_de_120_dias_volta_como_nova`.
- [ ] **Step 2: Rodar**; esperado: FAIL.
- [ ] **Step 3: Implementar** em `app/estado.py`.
- [ ] **Step 4: Rodar**; esperado: PASS.
- [ ] **Step 5: Commit** `feat(app): estado local de candidaturas`.

### Task 3: Filtro por modelo

**Files:**
- Create: `job-finder/app/filtro.py`
- Test: `job-finder/tests/test_app_filtro.py`

**Interfaces:**
- Consumes: formato de vaga de `util.nova_vaga`; `classificacao.modelo_pela_descricao(titulo, local, descricao) -> str`; `hibrido_rj.dias_presenciais(texto) -> int | None`; `util.normalizar`; `util.empresa_base`.
- Produces: `filtrar(vagas: list[dict], perfil: dict) -> tuple[dict[str, list[dict]], dict[str, int]]`, devolvendo vagas por modelo (`{"remoto": [...], "hibrido": [...], "presencial": [...]}`) e a contagem de cortes por motivo. Cada vaga ganha `modelo` (preenchido via `modelo_pela_descricao` quando vazio), `cargo_casado` (o cargo do perfil que casou) e, no híbrido, `dias_escritorio` (int ou None).

Regras (cada uma vira teste):
- Cargo casa quando todas as palavras dele aparecem no título normalizado (ordem livre). Usa só a lista de cargos do modelo da vaga.
- `palavras_excluir` do modelo cortam por título.
- Empresa em `empresas_evitar` (por `empresa_base`) é cortada.
- Híbrido/presencial: o `local` precisa conter alguma das `cidades` (normalizadas). Híbrido: se `dias_presenciais` > `max_dias_escritorio`, corta; se não achar dias, mantém com `dias_escritorio=None`.
- Remoto: se `aceita_exterior` é falso e a descrição casa com `classificacao.PADRAO_RESTRITO` sem o local citar Brasil, corta.
- Modelo desligado: vagas dele são cortadas. Modelo vazio mesmo após inferência: cortada, motivo `"modelo não informado"`.

- [ ] **Step 1: Testes** `test_cargo_casa_sem_acento_e_fora_de_ordem`, `test_assistente_administrativo_so_passa_no_modelo_que_o_tem`, `test_palavra_excluida_corta`, `test_empresa_evitar_corta`, `test_hibrido_corta_tres_dias_e_mantem_dois`, `test_hibrido_sem_dias_mantem_com_none`, `test_presencial_so_nas_cidades_do_perfil`, `test_remoto_exterior_respeita_aceita_exterior`, `test_modelo_desligado_corta`, `test_modelo_nao_informado_corta_e_conta`.
- [ ] **Step 2: Rodar**; esperado: FAIL.
- [ ] **Step 3: Implementar** as funções, uma função auxiliar por regra.
- [ ] **Step 4: Rodar**; esperado: PASS.
- [ ] **Step 5: Commit** `feat(app): filtro por modelo com cargos próprios`.

### Task 4: Afinidade com ferramentas livres

**Files:**
- Modify: `job-finder/afinidade.py` (ler antes: `ITENS`, `calcular`, `completar`)
- Test: `job-finder/tests/test_app_afinidade.py`

**Interfaces:**
- Produces: `afinidade.itens_de_design() -> dict[str, str]` com padrões para Figma, Photoshop, Illustrator, InDesign, After Effects, Premiere, Sketch, Adobe XD, Canva, Blender, "design system", prototipagem, UX research, Webflow; `afinidade.minhas_do_perfil(ferramentas: list[str]) -> set[str]` converte o texto livre do perfil em nomes de item (ferramenta desconhecida vira item novo com padrão literal).
- `ITENS` passa a incluir os de design sem alterar o resultado das vagas de dados atuais.

- [ ] **Step 1: Testes** `test_vaga_de_design_cita_figma_e_photoshop`, `test_ferramenta_livre_do_perfil_vira_item`, `test_afinidade_de_dados_nao_mudou` (vaga com SQL/Power BI mantém o mesmo %).
- [ ] **Step 2: Rodar** os testes novos e `tests/` existente de afinidade, se houver; esperado: novos FAIL.
- [ ] **Step 3: Implementar** os itens e `minhas_do_perfil`.
- [ ] **Step 4: Rodar** `pytest job-finder/tests -v`; esperado: tudo PASS.
- [ ] **Step 5: Commit** `feat(afinidade): itens de design e ferramentas livres`.

### Task 5: Coleta guiada pelo perfil

**Files:**
- Create: `job-finder/app/coleta.py`
- Test: `job-finder/tests/test_app_coleta.py`

**Interfaces:**
- Consumes: `perfil` (Task 1), `filtro.filtrar` (Task 3), `afinidade.completar(vagas, minhas)` (ler a assinatura real), fontes `gupy.buscar(termos)`, `gupy.buscar_cidade(cidade)`, `linkedin.buscar(buscas)` e `linkedin.buscar_cidade(local)`, `glassdoor.buscar(termos, browser)`, `infojobs.buscar(termos, browser)`, `vagas_com.buscar(termos)`, `remotar.buscar(palavras_chave, browser)`. Ler cada assinatura antes de chamar.
- Produces: `coletar(perfil, fontes=None, progresso=None) -> dict` com `{"vagas": {"remoto": [...], "hibrido": [...], "presencial": [...]}, "cortes": dict, "falhas": {fonte: mensagem}}`. `fontes` é um dict nome → função `(termos, cidades, modelos) -> list[dict]`, injetável nos testes; o padrão monta as fontes reais. `progresso(texto)` é chamado ao iniciar cada fonte.
- Termos de busca = união dos cargos dos modelos ativos; cidades = união de `hibrido.cidades` e `presencial.cidades`; Remotar só roda se `remoto.ativo`. Duplicadas removidas por `memoria.chaves`.
- Se `perfil_validar` (Task 1) apontar problemas, `coletar` levanta `ValueError` com a lista, sem chamar nenhuma fonte.
- Cada fonte roda em `try/except`; erro vira entrada em `falhas` e a coleta segue. O navegador Playwright é aberto uma vez e só se alguma fonte dele estiver em uso; se não abrir, as fontes dele entram em `falhas`.

- [ ] **Step 1: Testes** com fontes falsas: `test_perfil_invalido_levanta_sem_chamar_fontes`, `test_fonte_que_falha_nao_derruba_as_outras`, `test_termos_sao_a_uniao_dos_cargos_dos_modelos_ativos`, `test_remotar_so_com_remoto_ativo`, `test_duplicadas_sao_removidas`, `test_afinidade_e_preenchida`.
- [ ] **Step 2: Rodar**; esperado: FAIL.
- [ ] **Step 3: Implementar** `coletar` e `fontes_reais()`; adaptar o formato de cada fonte real para a função `(termos, cidades, modelos)`.
- [ ] **Step 4: Rodar**; esperado: PASS (testes não tocam a rede).
- [ ] **Step 5: Commit** `feat(app): coleta guiada pelo perfil`.

### Task 6: Servidor local e API

**Files:**
- Create: `job-finder/app/servidor.py`
- Test: `job-finder/tests/test_app_servidor.py`

**Interfaces:**
- Consumes: `perfil`, `estado`, `coleta.coletar`.
- Produces: `criar_servidor(pasta_dados: str, coletor=coleta.coletar, porta_inicial=8765) -> http.server.ThreadingHTTPServer` (tenta até 20 portas seguintes se ocupada; só `127.0.0.1`).
- Rotas: `GET /` (serve `app/web/index.html`); `GET /api/perfil` → `{perfil, aviso}`; `PUT /api/perfil` (400 com `problemas` se `validar` falhar); `POST /api/atualizar` (inicia a coleta em thread; 409 se já houver uma rodando); `GET /api/status` → `{rodando, etapa, falhas}`; `GET /api/vagas` → vagas por modelo já filtradas por `estado.esconder`, mais `cortes`; ao terminar cada coleta o servidor chama `estado.marcar_novas` uma vez (não a cada `GET`); `GET /api/candidaturas` → `estado.historico`; `POST /api/acao` com `{link, acao}` aplica `estado.marcar`. A última coleta fica em `pasta_dados/ultima_coleta.json` para a tela abrir já preenchida.

- [ ] **Step 1: Testes** (servidor em porta livre, `coletor` falso, `urllib`): `test_perfil_invalido_devolve_400_com_problemas`, `test_atualizar_duas_vezes_devolve_409`, `test_vagas_descartadas_nao_voltam`, `test_porta_ocupada_usa_a_proxima`, `test_ultima_coleta_sobrevive_a_reinicio`, `test_candidaturas_lista_o_historico`, `test_vaga_nova_vem_marcada_so_na_coleta_em_que_apareceu`.
- [ ] **Step 2: Rodar**; esperado: FAIL.
- [ ] **Step 3: Implementar** o servidor.
- [ ] **Step 4: Rodar**; esperado: PASS.
- [ ] **Step 5: Commit** `feat(app): servidor local e API`.

### Task 7: Interface (página única)

**Files:**
- Create: `job-finder/app/web/index.html` (HTML, CSS e JS inline)

Sem teste automatizado; verificação manual no navegador (tarefa de interface).

- Tela de perfil: três blocos (Remoto, Híbrido, Presencial) com interruptor "ativo", campos de cargos e de palavras a evitar (campos de etiquetas: Enter adiciona, × remove), `cidades` e `máx. dias no escritório` só onde se aplicam, "aceita vaga de outro país" no remoto; mais "Suas ferramentas" e "Empresas a evitar". Botão "Buscar vagas" salva (`PUT /api/perfil`) e dispara `POST /api/atualizar`. Problemas devolvidos pela API aparecem junto do bloco citado.
- Tela de resultados: abas Remoto / Híbrido / Presencial (só as ativas), contagem por aba, lista com título, empresa, local, afinidade, dias no escritório (híbrido) e link; botões "Já me candidatei", "Descartar", "⛔ Nunca mais essa empresa"; botão "Atualizar" com a etapa atual (`/api/status`) e as falhas por fonte em aviso discreto; botão "Editar perfil". Vagas com `nova: True` mostram o selo 🆕. Uma aba extra "Candidaturas" (`GET /api/candidaturas`) lista o histórico: empresa, cargo, modelo, data e link.
- Primeira abertura (sem cargos em nenhum modelo): abre direto na tela de perfil.
- Tema claro/escuro por `prefers-color-scheme`; funciona a 360 px de largura.

- [ ] **Step 1:** Criar a página.
- [ ] **Step 2:** Rodar `python -m app.main` (Task 8 ou um stub que chama `criar_servidor`), abrir `http://127.0.0.1:8765` no navegador e conferir: perfil vazio abre na tela de perfil; salvar sem cargos mostra o problema; com perfil válido e coletor real/falso, as abas mostram vagas e os botões somem com a vaga.
- [ ] **Step 3: Commit** `feat(app): interface de perfil e resultados`.

### Task 8: Ponto de entrada e `.exe`

**Files:**
- Create: `job-finder/app/main.py`, `job-finder/build_exe.ps1`, `job-finder/job_finder_app.spec`, `job-finder/requirements-app.txt`
- Test: `job-finder/tests/test_app_main.py`

**Interfaces:**
- Produces: `app.main.main() -> None` (cria a pasta de dados, sobe o servidor, abre o navegador padrão na URL; mensagem em português se tudo falhar; a janela do console fica aberta com o endereço e "feche esta janela para sair").
- `build_exe.ps1`: instala o Chromium com `PLAYWRIGHT_BROWSERS_PATH=0`, roda PyInstaller com o `.spec` (inclui `app/web`, `empresas_grandes.txt` se usada, e o Chromium) e produz `dist/JobFinder.exe` (ou pasta `dist/JobFinder/` se onefile ficar grande demais; decisão do construtor, registrada no README).

- [ ] **Step 1: Teste** `test_main_cria_pasta_e_sobe_servidor` (servidor e navegador falsos; confere que a pasta de dados existe e que `webbrowser.open` recebe a URL).
- [ ] **Step 2: Rodar**; esperado: FAIL.
- [ ] **Step 3: Implementar** `main.py` e os arquivos de build.
- [ ] **Step 4: Rodar** `pytest job-finder/tests -v`; esperado: tudo PASS.
- [ ] **Step 5: Construir** com `powershell job-finder/build_exe.ps1`; abrir `dist/JobFinder.exe` numa pasta limpa, sem Python no PATH se possível; conferir que a página abre, o perfil salva e uma busca real com um cargo devolve vagas ou falhas legíveis. Registrar o tamanho do arquivo.
- [ ] **Step 6: Commit** `feat(app): ponto de entrada e empacotamento .exe`.

### Task 9: Paridade com o perfil do Sérgio e README

**Files:**
- Create: `job-finder/app/perfil_sergio_exemplo.json`
- Modify: `job-finder/README.md`, `job-finder/README.en.md`
- Test: `job-finder/tests/test_app_paridade.py`

- [ ] **Step 1: Teste** `test_perfil_do_sergio_valida_e_filtra_vagas_conhecidas`: perfil com remoto (dados, BI, administrativo), híbrido (RJ, `max_dias_escritorio` 2) e presencial (Campos dos Goytacazes, São João da Barra, Macaé); vagas de exemplo fixas aceitas/recusadas conforme as regras atuais do bot (híbrido com 3 dias cortado, administrativo aceito só no remoto).
- [ ] **Step 2: Rodar**; esperado: FAIL; ajustar o JSON/filtro até PASS.
- [ ] **Step 3:** Documentar nos dois READMEs: o que é o app, como baixar/abrir, onde ficam os dados (`%APPDATA%\JobFinder`), limites (só Windows, aviso do antivírus, sem e-mail), e como gerar o `.exe`.
- [ ] **Step 4: Rodar** `pytest job-finder/tests -v`; esperado: tudo PASS.
- [ ] **Step 5: Commit** `docs(app): paridade com o perfil do Sérgio e README`.

---

## Auto-revisão

- **Cobertura da spec:** `.exe` (T8), três modelos com cargos próprios (T1, T3), interface (T7), estado sem e-mail (T2, T6), fontes reduzidas (T5), perfil do Sérgio como prova (T9), motor atual intacto (restrição global + T4 roda a suíte inteira).
- **Consistência de tipos:** `perfil` (T1) é consumido em T3, T5, T6; `filtrar` devolve `(por_modelo, cortes)` e `coletar` o repassa; `estado.esconder` só em T6.
- **Risco aberto:** as assinaturas reais de `afinidade.completar` e das fontes devem ser lidas pelo implementador (T4, T5); o plano fixa só o contrato novo.
