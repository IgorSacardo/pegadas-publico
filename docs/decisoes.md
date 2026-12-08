# Rastreabilidade: requisito → código → teste

Este arquivo responde a uma pergunta só: **"onde isso está feito e como eu sei que funciona?"** Cada requisito da Pegadas aponta para o código que o implementa e para o que confere esse código.

Para ler as tabelas:

- `b/` = `backend/` e `f/` = `frontend/src/`.
- **test_...** = teste automatizado do backend. Roda com `pytest`, contra um PostgreSQL de verdade.
- **navegador** = roteiro automatizado (Playwright) que a gente rodou com os perfis de demonstração. Ele ficou fora do repositório.
- **decisão N** = item de [`decisoes.md`](decisoes.md).

**Sumário:** [Requisitos funcionais](#requisitos-funcionais) · [Requisitos não funcionais](#requisitos-não-funcionais) · [Trilha](#trilha) · [O que não pode existir](#o-que-não-pode-existir) · [Restrições e dados](#restrições-e-dados)

---

## Requisitos funcionais

| Req. | Onde está | Como a gente confere |
| --- | --- | --- |
| **RF01** situações ilustradas de emoção | `b/conteudo/itens.json` (E1–E8); tabela `item`; `f/componentes/participante/telas/TelaItem.tsx` | `test_conteudo_real_tem_os_14_itens_da_especificacao`, `test_item_chega_sem_gabarito`; navegador |
| **RF02** cenários ilustrados de civilidade | `itens.json` (C1–C6) | `test_gabarito_da_especificacao`; navegador (Perfil B até a conclusão) |
| **RF03** retorno imediato | `b/app/fluxo.py` (`montar_retorno`, `responder`); `CaixaRetorno.tsx` (área fixa); `BotaoResposta.tsx` (estados com rótulo) | `test_acerto_na_aprendizagem_explica_trava_e_segue_direto_para_a_proxima`, `test_primeiro_erro_da_pista_e_desabilita_a_alternativa`, `test_segundo_erro_explica_e_so_a_correta_fica_disponivel`, `test_segundo_erro_em_civilidade`, `test_civilidade_verificacao_literal`; navegador |
| **RF04** desempenho por item, atividade e tipo | tabela `tentativa` (`acertou`, `primeira_resposta`, `etapa_retorno`); `b/app/rotas/progresso.py` | `test_progresso_por_atividade_tipo_e_item` |
| **RF05** painel com os totais e a etapa de retorno atual | `f/componentes/painel/ResumoProgresso.tsx` | `test_progresso_sem_respostas_mostra_tudo_zerado`; navegador (o painel mostra Consolidação) |
| **RF06** retomar no ponto exato | `sessao.ponto_parada`, escrito só pelo servidor a cada ação; `GET /api/sessoes/{id}/tela`; "Pausar e ir ao painel" na tela da senha | `test_retomada_exatamente_no_retorno_nao_lido`; navegador (recarregar no meio da trilha e num retorno não lido; pausar pela tela da senha) |
| **RF07** esvanecimento com limites configuráveis | `b/app/esvanecimento.py` (a regra, como função pura); `preferencias.limite_*`; tabela `estado_esvanecimento` | `tests/test_esvanecimento.py` (todas as regras), `test_esvanecimento_ao_longo_da_etapa_a`, `test_erro_na_manutencao_cai_no_primeiro_erro_e_avisa_depois_do_item`, `test_aviso_da_queda_tambem_vem_depois_do_segundo_erro` |
| **RF08** registro do estado no início da sessão (resposta, pular e observação do profissional) | tela `estado` (`b/app/fluxo.py`: `registrar_estado`, `pular_estado`); tabela `registro_estado`; `PUT /api/sessoes/{id}/observacao`; `f/componentes/participante/telas/TelaEstado.tsx`; `f/componentes/painel/HistoricoSessoes.tsx` | `tests/test_registro_estado.py` (13 testes: ordem das opções, sem retorno, sem efeito na configuração, na trilha e no esvanecimento, pular, retomada, observação em sessão aberta e encerrada, exclusão em cascata); `test_profissional_nao_acessa_nada_de_outro`; navegador |

> [!NOTE]
> **RF03 mudou em relação à especificação.** A especificação pedia retorno completo em todo erro. Hoje, o 1º erro traz uma verificação e uma pista, e o retorno completo só vem no 2º erro. O motivo está na decisão 8.

## Requisitos não funcionais

| Req. | Onde está | Como a gente confere |
| --- | --- | --- |
| **RNF01** intensidade, animações e som por participante, via tokens | `preferencias`; `f/sensorial/tokens.ts` (paletas, bordas do alto contraste, saturação das ilustrações) → `ProvedorSensorial` → `globals.css` | `npm run verificar:tokens` (nenhuma cor, duração ou estilo fixo); `verificar:contraste` (3 paletas × 20 pares); `test_gravar_e_ler`; navegador (3 perfis) |
| **RNF02** sem temporizador; só avança no Continuar; ritmo configurável, sem tempo | não existe código de tempo: o verificador reprova `setTimeout`, `setInterval` e `requestAnimationFrame` em qualquer arquivo; `preferencias.ritmo` (direto ou com mapa); `fluxo._seguir_depois_do_item`; migração `0005` | `verificar:tokens`; `test_valores_invalidos_sao_recusados` (`avanco`, `limite_tempo_resposta`, `ritmo`); `test_proxima_tela_anuncia_a_tela_seguinte_em_toda_a_trilha[com_mapa]`; `test_ritmo_nao_muda_contagem_etapa_nem_registro`; navegador (a trilha não anda sozinha; mapa entre as perguntas no Perfil C) |
| **RNF03** uma tarefa por tela | `f/componentes/LayoutTarefa.tsx` (com uma checagem em modo de desenvolvimento); uma sessão aberta por participante | `test_banco_impede_duas_sessoes_abertas` |
| **RNF04** toda troca de tela e toda mudança de etapa avisadas antes | `proxima_tela` em toda tela com Continuar disponível (`fluxo._proxima_depois_do_item`); linha "Próxima: ..." acima do Continuar (`LayoutTarefa`); mapa com o título "Próxima: ..."; tela `aviso` com os textos de `ANUNCIOS` | `test_proxima_tela_anuncia_a_tela_seguinte_em_toda_a_trilha` (direto e com mapa, com aviso); `test_cada_mudanca_tem_anuncio_literal_e_sem_mudanca_nao_ha_anuncio`; `test_mapa_so_nas_viradas`; navegador (a linha não tira o Continuar do lugar) |
| **RNF05** posição, cor e comportamento sempre iguais; 3 respostas fixas | `LayoutTarefa` (3 faixas fixas com a altura da janela; Continuar sempre visível e no lugar, tracejado quando indisponível); imagem da pergunta com a altura que sobra (`TelaItem`); `BotaoResposta` (mesma medida em todo estado, largura do rótulo reservada); caixa de retorno com área reservada; link "Encerrar" sempre no mesmo lugar | navegador (as respostas não mudam de lugar); medição em 7 tamanhos × texto padrão e ampliado × leitura ligada e desligada (decisão 45) |
| **RNF06** linguagem literal e curta | textos em `fluxo.py`, `esvanecimento.py` e nas telas; conteúdo em `itens.json` | revisão humana |
| **RNF07** sem recompensa fixa; o retorno informa o desempenho | sem estrela, selo nem som de prêmio; nenhum som no retorno, só na troca de tela; resumo sem números e com todos os tipos | `test_valores_invalidos_sao_recusados` (`recompensa_sonora`); `test_resumo_lista_todos_os_tipos_sem_contagem`; navegador (resumo sem contagem) |
| **RNF08** o participante escolhe o marcador | tela `marcador` no início de cada sessão, depois do estado; `preferencias.marcador` guarda o último escolhido | `test_sessao_comeca_no_estado_e_segue_para_o_marcador_com_o_ultimo_escolhido`; navegador |
| **RNF09** leitura em voz alta, só por toque e só com voz local (decisão 44) | `preferencias.leitura_voz` (migração `0005`); `f/componentes/participante/Leitura.tsx` (`speechSynthesis`, `localService`, `voiceschanged`, `BotaoOuvir`); cancelamento na troca de tela em `ModoParticipante.tsx`; aviso nas configurações | `test_gravar_e_ler`; navegador com `speechSynthesis` simulado: nada toca sem clique; "Ouvir" não cria tentativa nem registra o estado; a troca de tela cancela; as aspas são tiradas; mesma voz e velocidade; só voz local; sem voz local, nenhum botão e o aviso nas configurações; alto contraste, texto ampliado, C5 e C6 em 390 px sem rolagem lateral |

## Trilha

| Item | Onde está | Como a gente confere |
| --- | --- | --- |
| Etapas A (E1–E8) e B (C1–C6), em ordem fixa e visível | `ORDEM_ATIVIDADES` e `ETAPA_TRILHA` (`b/app/dominio.py`); `conferir_trilha` | `test_trilha_com_buraco_e_recusada`; `test_trilha_completa_resumos_conclusao_e_nova_sessao` |
| Mapa com 14 paradas numeradas e os rótulos Emoções e Civilidade, desenhado em SVG a partir das posições do código (decisão 47); aparece nas viradas e, no ritmo com mapa, entre as perguntas | `f/componentes/participante/paradas.ts` (posições); `Trilha.tsx`; `fluxo._seguir_depois_do_item` | `test_mapa_so_nas_viradas`; `test_proxima_tela_anuncia_a_tela_seguinte_em_toda_a_trilha`; navegador (capturas de tela) |
| Progresso visível nas telas de pergunta, aviso, resumo e conclusão | `BarraProgresso.tsx` (pílulas 8 + 6, com o marcador na atual; desliza em 200 ms no retorno mínimo) | navegador (barra na 1ª pergunta, marcador andando na barra, barra completa) |
| O marcador avança uma posição por pergunta concluída | barra: concluída = preenchida; na Manutenção, avança na própria tela (`marcador_andou`) | `test_esvanecimento_ao_longo_da_etapa_a`; navegador |
| Depois da 14ª parada: resumo da Etapa B, conclusão e fim da sessão; a próxima sessão recomeça do início | `fluxo.avancar` (a conclusão encerra a sessão com `concluida = true`) | `test_trilha_completa_resumos_conclusao_e_nova_sessao` |

## O que não pode existir

A gente tirou de propósito tudo o que funciona como prêmio, pressão ou comparação.

| Elemento | Situação |
| --- | --- |
| Temporizador, contagem regressiva | não existe; o verificador de tokens reprova qualquer temporizador |
| Ranking, placar, comparação | nenhuma rota junta dados de participantes diferentes (`test_profissional_nao_acessa_nada_de_outro`) |
| Vidas, perda de pontos, penalidade | o erro gera uma pista (1º) ou a explicação (2º); nada é descontado; a alternativa errada só fica desabilitada |
| Estrelas, troféus, medalhas, recompensa fixa ou surpresa | não existem |
| Elogio à pessoa | os textos falam da resposta, não de quem respondeu: "Resposta certa.", "Isso.", "Não é ...", "É ..." |

## Restrições e dados

| Item | Onde está | Como a gente confere |
| --- | --- | --- |
| Painel em quatro telas (login, lista, progresso e configurações) | `f/app/entrar`, `f/app/painel/page.tsx`, `f/app/painel/participantes/[id]` e `/configuracoes` | `test_lista_resume_ultima_sessao_posicao_e_etapas`; navegador (as quatro telas) |
| "Esqueci a senha" sem e-mail | link na tela de login; `python -m app.cli redefinir-senha` (`administracao.redefinir_senha`, que derruba os logins) | `test_redefinir_senha_troca_a_senha_e_derruba_os_logins`; navegador |
| Sair do modo participante só com a senha do profissional | `SaidaProfissional.tsx`; `POST /api/autenticacao/confirmar-senha` | `test_autenticacao.py` (confirmar senha: certa, errada e limite de tentativas); navegador (sem senha, senha errada, Enter) |
| Participante sem dado pessoal identificável | código gerado + `CHECK` no banco; `extra="forbid"` na API | `test_criacao_recusa_qualquer_campo`; `test_banco_recusa_codigo_fora_do_formato` |
| Nenhum serviço externo além do banco | fonte Atkinson Hyperlegible servida pela própria interface (`@fontsource`); som sintetizado no navegador; "Esqueci a senha" sem e-mail; imagens servidas pela própria interface; `/api/docs` desligado em produção | inspeção do código |
| Perfis de demonstração A, B e C | `semear_demonstracao` (`b/app/administracao.py`) | `tests/test_demonstracao.py` |
| Modelo de dados da especificação | `b/app/modelos.py`; migrações `0002` (itens, trilha e esvanecimento), `0003` (`registro_estado`), `0004` (tamanho do texto) e `0005` (ritmo e leitura em voz alta) | `test_migracoes_correspondem_aos_modelos`; `test_migracao_desfaz_e_refaz` |