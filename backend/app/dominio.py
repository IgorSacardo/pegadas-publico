"""Os valores e as regras que o banco e a API usam.

Tudo sai daqui: os modelos (banco) e os esquemas (API) importam este arquivo, e o
frontend recebe os mesmos valores pelos tipos gerados do OpenAPI.

Os termos:
- atividade: reconhecimento de emoções ou civilidade;
- tipo: o que cada item trabalha dentro da atividade (alegria, cumprimentar...);
- item: uma cena ilustrada (E1 a E8, C1 a C6);
- etapa da trilha: A (emoções) e B (civilidade), sempre nessa ordem;
- etapa de retorno: aprendizagem, consolidação ou manutenção (o esvanecimento).
"""

import enum


class Atividade(enum.StrEnum):
    EMOCOES = "emocoes"  # reconhecimento de emoções
    CIVILIDADE = "civilidade"  # cumprimentar, agradecer, pedir


# Ordem fixa das atividades na trilha e a etapa da trilha de cada uma.
ORDEM_ATIVIDADES: tuple[Atividade, ...] = (Atividade.EMOCOES, Atividade.CIVILIDADE)
ETAPA_TRILHA: dict[Atividade, str] = {Atividade.EMOCOES: "A", Atividade.CIVILIDADE: "B"}
# Nome da etapa da trilha mostrado ao participante.
NOME_ETAPA: dict[Atividade, str] = {
    Atividade.EMOCOES: "Emoções",
    Atividade.CIVILIDADE: "Civilidade",
}
# Primeira letra do código do item (E1, C1) de cada atividade.
PREFIXO_CODIGO: dict[Atividade, str] = {Atividade.EMOCOES: "E", Atividade.CIVILIDADE: "C"}


class Tipo(enum.StrEnum):
    ALEGRIA = "alegria"
    TRISTEZA = "tristeza"
    RAIVA = "raiva"
    MEDO = "medo"
    CUMPRIMENTAR = "cumprimentar"
    AGRADECER = "agradecer"
    PEDIR = "pedir"


TIPOS_POR_ATIVIDADE: dict[Atividade, tuple[Tipo, ...]] = {
    Atividade.EMOCOES: (Tipo.ALEGRIA, Tipo.TRISTEZA, Tipo.RAIVA, Tipo.MEDO),
    Atividade.CIVILIDADE: (Tipo.CUMPRIMENTAR, Tipo.AGRADECER, Tipo.PEDIR),
}


# Quantos erros até mostrar a resposta. No 1º erro vem a verificação, a pista e mais uma
# chance. No 2º vem a explicação e só a alternativa certa fica liberada. O item só termina
# quando o participante escolhe a certa.
ERROS_ATE_MOSTRAR_RESPOSTA = 2


class EtapaRetorno(enum.StrEnum):
    """Etapas do esvanecimento do retorno (RF07), na ordem em que o participante avança."""

    APRENDIZAGEM = "aprendizagem"  # acerto: explicação completa
    CONSOLIDACAO = "consolidacao"  # acerto: confirmação + pista
    MANUTENCAO = "manutencao"  # acerto: só o marcador anda uma parada na trilha


ORDEM_ETAPAS_RETORNO: tuple[EtapaRetorno, ...] = (
    EtapaRetorno.APRENDIZAGEM,
    EtapaRetorno.CONSOLIDACAO,
    EtapaRetorno.MANUTENCAO,
)

# Acertos padrão para mudar de etapa. Dá para mudar por participante.
LIMITE_CONSOLIDACAO_PADRAO = 3
LIMITE_MANUTENCAO_PADRAO = 5
LIMITE_MAXIMO = 30


class StatusSessao(enum.StrEnum):
    EM_ANDAMENTO = "em_andamento"  # aberta; se o navegador fechou, é uma sessão interrompida
    PAUSADA = "pausada"  # o profissional pausou de propósito
    ENCERRADA = "encerrada"


# Status de sessão "aberta", que dá para retomar.
STATUS_ABERTOS = frozenset({StatusSessao.EM_ANDAMENTO, StatusSessao.PAUSADA})


class Tela(enum.StrEnum):
    """Telas do modo participante. A sessão guarda em qual delas o participante está (RF06)."""

    ESTADO = "estado"  # "Como você está se sentindo agora?", primeira tela da sessão
    MARCADOR = "marcador"  # escolha do marcador, no começo de cada sessão
    TRILHA = "trilha"  # mapa da trilha nas viradas (início, troca de etapa, fim)
    ITEM = "item"  # cena ilustrada, 3 respostas e o retorno
    AVISO = "aviso"  # aviso de mudança de etapa de retorno, antes de valer
    RESUMO = "resumo"  # resumo ao fim de cada etapa da trilha
    CONCLUSAO = "conclusao"  # fim da trilha; a sessão é encerrada


class Sentimento(enum.StrEnum):
    """Opções do registro do estado no início da sessão (RF08). As mesmas seis servem para
    a resposta do participante e para a observação do profissional. Não há certo ou
    errado, e a resposta não ajusta nada sozinha (configuração, trilha, esvanecimento)."""

    ALEGRE = "alegre"
    TRISTE = "triste"
    COM_RAIVA = "com_raiva"
    COM_MEDO = "com_medo"
    CALMO = "calmo"
    NAO_SEI = "nao_sei"


# Texto de cada botão, sempre nessa ordem.
ROTULO_SENTIMENTO: dict[Sentimento, str] = {
    Sentimento.ALEGRE: "Alegre",
    Sentimento.TRISTE: "Triste",
    Sentimento.COM_RAIVA: "Com raiva",
    Sentimento.COM_MEDO: "Com medo",
    Sentimento.CALMO: "Calmo",
    Sentimento.NAO_SEI: "Não sei",
}


# ----- Preferências do participante -----
# Os padrões vão para o lado mais calmo: menos estímulo, nenhuma animação, nenhum som.


class Intensidade(enum.StrEnum):
    """Saturação e contraste das cores."""

    BAIXA = "baixa"
    MEDIA = "media"


class Animacoes(enum.StrEnum):
    DESLIGADAS = "desligadas"
    REDUZIDAS = "reduzidas"


class TamanhoTexto(enum.StrEnum):
    PADRAO = "padrao"
    AMPLIADO = "ampliado"  # +20% em toda a escala; o leiaute não muda de lugar


class Ritmo(enum.StrEnum):
    """Ritmo da apresentação (RNF02). Não há tempo em nenhum dos dois: o avanço é sempre
    pelo botão Continuar. Não muda contagem, etapa de retorno nem registro de desempenho."""

    DIRETO = "direto"  # entre perguntas da mesma etapa, Continuar leva à seguinte
    COM_MAPA = "com_mapa"  # depois de cada pergunta, o mapa (aviso, se houver, vem antes)


class Marcador(enum.StrEnum):
    """Marcador de progresso na trilha, escolhido pelo participante (RNF08)."""

    PEGADA = "pegada"  # imagem M1
    FOLHA = "folha"  # imagem M2
    PEDRINHA = "pedrinha"  # imagem M3
