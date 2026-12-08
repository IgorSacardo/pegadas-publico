# Rastreabilidade — especificação → código → verificação

Caminhos: `b/` = `backend/`, `f/` = `frontend/src/`. "Navegador" = roteiro automatizado
executado na verificação (Playwright, fora do repositório) com os perfis de demonstração.

## Requisitos funcionais

| Req. | Onde | Verificação |
| --- | --- | --- |
| RF01 situações ilustradas de emoção | `b/conteudo/itens.json` (E1–E8); tabela `item`; `f/componentes/participante/telas/TelaItem.tsx` | `test_conteudo_real_tem_os_14_itens_da_especificacao`, `test_item_chega_sem_gabarito`; navegador |
| RF02 cenários ilustrados de civilidade | `itens.json` (C1–C6) | `test_gabarito_da_especificacao`; navegador (Perfil B até a conclusão) |
| RF03 retorno imediato. **Divergência:** 1º erro = verificação + pista; retorno completo só no 2º erro (decisões, item 8) | `b/app/fluxo.py` (`montar_retorno`, `responder`); `CaixaRetorno.tsx` (área fixa), `BotaoResposta.tsx` (estados com rótulo) | `test_acerto_na_aprendizagem_explica_trava_e_segue_direto_para_a_proxima`, `test_primeiro_erro_da_pista_e_desabilita_a_alternativa`, `test_segundo_erro_explica_e_so_a_correta_fica_disponivel`, `test_segundo_erro_em_civilidade`, `test_civilidade_verificacao_literal`; navegador |
| RF04 desempenho por item, atividade e tipo | tabela `tentativa` (`acertou`, `primeira_resposta`, `etapa_retorno`); `b/app/rotas/progresso.py` | `test_progresso_por_atividade_tipo_e_item` |
| RF05 painel: agregados e etapa de retorno atual | `f/componentes/painel/ResumoProgresso.tsx` | `test_progresso_sem_respostas_mostra_tudo_zerado`; navegador (painel mostra Consolidação) |
| RF06 retomar no ponto exato | `sessao.ponto_parada` escrito só pelo servidor a cada ação; `GET /api/sessoes/{id}/tela`; "Pausar e ir ao painel" na tela da senha | `test_retomada_exatamente_no_retorno_nao_lido`; navegador (recarregar na trilha e num retorno não lido; pausar pela tela da senha) |
| RF07 esvanecimento com limites configuráveis | `b/app/esvanecimento.py` (regra pura); `preferencias.limite_*`; tabela `estado_esvanecimento` | `tests/test_esvanecimento.py` (todas as regras), `test_esvanecimento_ao_longo_da_etapa_a`, `test_erro_na_manutencao_cai_no_primeiro_erro_e_avisa_depois_do_item`, `test_aviso_da_queda_tambem_vem_depois_do_segundo_erro` |
| RF08 registro do estado no início da sessão (resposta, pular, observação do profissional) | tela `estado` (`b/app/fluxo.py`: `registrar_estado`, `pular_estado`); tabela `registro_estado`; `PUT /api/sessoes/{id}/observacao`; `f/componentes/participante/telas/TelaEstado.tsx`; `f/componentes/painel/HistoricoSessoes.tsx` | `tests/test_registro_estado.py` (13 testes: ordem das opções, sem retorno, sem efeito na configuração/trilha/esvanecimento, pular, retomada, observação em sessão aberta e encerrada, exclusão em cascata); `test_profissional_nao_acessa_nada_de_outro`; navegador |

## Requisitos não funcionais

| Req. | Onde | Verificação |
| --- | --- | --- |
| RNF01 intensidade, animações e som por participante, via tokens | `preferencias`; `f/sensorial/tokens.ts` (paletas do sistema de design, bordas do alto contraste, saturação das ilustrações) → `ProvedorSensorial` → `globals.css` | `npm run verificar:tokens` (nenhuma cor/duração/estilo fixo), `verificar:contraste` (3 paletas × 20 pares); `test_gravar_e_ler`; navegador (3 perfis) |
| RNF02 sem temporizador; avança por Continuar; ritmo configurável sem tempo | não existe código de tempo; o verificador reprova `setTimeout`, `setInterval` e `requestAnimationFrame` em qualquer arquivo; `preferencias.ritmo` (direto / com mapa), `fluxo._seguir_depois_do_item`; migração `0005` | `verificar:tokens`; `test_valores_invalidos_sao_recusados` (`avanco`, `limite_tempo_resposta`, `ritmo`); `test_proxima_tela_anuncia_a_tela_seguinte_em_toda_a_trilha[com_mapa]`, `test_ritmo_nao_muda_contagem_etapa_nem_registro`; navegador (a trilha não avança sozinha; mapa entre as perguntas no Perfil C) |
| RNF03 uma tarefa por tela | `f/componentes/LayoutTarefa.tsx` (guarda em desenvolvimento); uma sessão aberta por participante | `test_banco_impede_duas_sessoes_abertas` |
| RNF04 toda troca de tela e mudança de etapa anunciadas antes | `proxima_tela` em toda tela com Continuar disponível (`fluxo._proxima_depois_do_item`), linha "Próxima: ..." acima do Continuar (`LayoutTarefa`); mapa com título "Próxima: ..."; tela `aviso` com os textos de `ANUNCIOS` | `test_proxima_tela_anuncia_a_tela_seguinte_em_toda_a_trilha` (direto e com mapa, com aviso), `test_cada_mudanca_tem_anuncio_literal_e_sem_mudanca_nao_ha_anuncio`, `test_mapa_so_nas_viradas`; navegador (`RNF04: ...`, a linha não move o Continuar) |
| RNF05 posição, cor e comportamento idênticos; 3 respostas fixas | `LayoutTarefa` (3 faixas fixas com a altura da janela; Continuar sempre visível e no lugar, indisponível tracejado); imagem do item com a altura que sobra (`TelaItem`); `BotaoResposta` (mesma medida em todo estado, largura do rótulo reservada); caixa de retorno de área reservada; link "Encerrar" sempre no mesmo lugar | navegador (`respostas não mudam de lugar`); medição em 7 tamanhos × texto padrão/ampliado × leitura (decisão 45) |
| RNF06 linguagem literal e curta | textos em `fluxo.py`, `esvanecimento.py` e nas telas; conteúdo em `itens.json` | revisão humana |
| RNF07 sem recompensa fixa; retorno informa o desempenho | sem estrela/selo/som de prêmio; nenhum som no retorno (só na troca de tela); resumo sem contagem, com todos os tipos | `test_valores_invalidos_sao_recusados` (`recompensa_sonora`), `test_resumo_lista_todos_os_tipos_sem_contagem`; navegador (`resumo sem contagem`) |
| RNF08 participante escolhe o marcador | tela `marcador` no início de cada sessão, depois do estado; `preferencias.marcador` guarda o último | `test_sessao_comeca_no_estado_e_segue_para_o_marcador_com_o_ultimo_escolhido`; navegador |
| RNF09 leitura em voz alta, por toque, só com voz local (decisões, item 44) | `preferencias.leitura_voz` (migração `0005`); `f/componentes/participante/Leitura.tsx` (`speechSynthesis`, `localService`, `voiceschanged`, `BotaoOuvir`); cancelamento na troca de tela em `ModoParticipante.tsx`; aviso nas configurações | `test_gravar_e_ler`; navegador com `speechSynthesis` simulado: nada toca sem clique, "Ouvir" não cria tentativa nem registra o estado, a troca de tela cancela, aspas retiradas, mesma voz e velocidade, só voz local, sem voz local nenhum botão e o aviso nas configurações; alto contraste, texto ampliado, C5 e C6 a 390 px sem rolagem lateral |

## Trilha

| Item | Onde | Verificação |
| --- | --- | --- |
| Etapas A (E1–E8) e B (C1–C6), ordem fixa e visível | `ORDEM_ATIVIDADES`, `ETAPA_TRILHA` (`b/app/dominio.py`); `conferir_trilha` | `test_trilha_com_buraco_e_recusada`, `test_trilha_completa_...` |
| 14 paradas (1 a 14) sobre a T1, rótulos Emoções/Civilidade, posição independente da imagem; mapa nas viradas e, no ritmo com mapa, entre as perguntas | `f/componentes/participante/paradas.ts` (posições no código), `Trilha.tsx`; `fluxo._seguir_depois_do_item` | `test_mapa_so_nas_viradas`, `test_proxima_tela_anuncia_a_tela_seguinte_em_toda_a_trilha`; navegador (capturas) |
| Progresso visível nas telas de pergunta, aviso, resumo e conclusão | `BarraProgresso.tsx` (pílulas 8 + 6, marcador na atual; desliza 200 ms no retorno mínimo) | navegador (`P1: barra`, `P4: o marcador anda na barra`, `barra completa`) |
| Marcador avança uma posição por item concluído | barra: concluída = preenchida; em Manutenção, avança na própria tela (`marcador_andou`) | `test_esvanecimento_ao_longo_da_etapa_a`; navegador |
| Depois da 14ª parada: resumo B, conclusão, fim da sessão; próxima sessão recomeça | `fluxo.avancar` (conclusão encerra com `concluida = true`) | `test_trilha_completa_resumos_conclusao_e_nova_sessao` |

## Elementos proibidos

| Item | Situação |
| --- | --- |
| Temporizador, contagem regressiva | inexistente; o verificador de tokens reprova qualquer temporizador |
| Ranking, placar, comparação | nenhuma rota agrega participantes entre si (`test_profissional_nao_acessa_nada_de_outro`) |
| Vidas, perda de pontos, penalidade | erro gera pista (1º) ou retorno completo (2º); nada é descontado; a alternativa errada só fica desabilitada |
| Estrelas, troféus, medalhas, recompensa fixa ou surpresa | inexistentes |
| Elogio à pessoa | textos falam da resposta ("Isso.", "Não é ...", "A resposta esperada é: ...") |

## Restrições e dados

| Item | Onde | Verificação |
| --- | --- | --- |
| Painel em quatro telas (login, lista, progresso, configurações) | `f/app/entrar`, `f/app/painel/page.tsx`, `f/app/painel/participantes/[id]` e `/configuracoes` | `test_lista_resume_ultima_sessao_posicao_e_etapas`; navegador (A1 a A4) |
| "Esqueci a senha" sem e-mail | link na tela de login; `python -m app.cli redefinir-senha` (`administracao.redefinir_senha`, derruba os logins) | `test_redefinir_senha_troca_a_senha_e_derruba_os_logins`; navegador |
| Saída do modo participante só com a senha do profissional | `SaidaProfissional.tsx`; `POST /api/autenticacao/confirmar-senha` | `test_autenticacao.py` (confirmar senha: certa, errada, limite); navegador (sem senha, senha errada, Enter) |
| Participante sem dado pessoal identificável | código gerado + CHECK; `extra="forbid"` | `test_criacao_recusa_qualquer_campo`, `test_banco_recusa_codigo_fora_do_formato` |
| Nenhum serviço externo além do banco | fonte Atkinson Hyperlegible servida pelo próprio frontend (`@fontsource`); som sintetizado; "Esqueci a senha" sem e-mail; imagens servidas pelo próprio frontend; `/api/docs` desligado em produção | inspeção |
| Seed: perfis A, B e C | `semear_demonstracao` (`b/app/administracao.py`) | `tests/test_demonstracao.py` |
| Modelo de dados da especificação | `b/app/modelos.py`; migrações `0002`, `0003` (`registro_estado`) e `0004` (tamanho do texto) | `test_migracoes_correspondem_aos_modelos`, `test_migracao_desfaz_e_refaz` |
