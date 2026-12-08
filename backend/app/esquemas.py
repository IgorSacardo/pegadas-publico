"""O que a API recebe e devolve (Pydantic).

As entradas usam extra="forbid": qualquer campo a mais é recusado com 422. Na prática,
ninguém consegue mandar "nome" ou "data_nascimento" de um participante, nem sem querer.
"""

import uuid
from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.dominio import (
    LIMITE_MAXIMO,
    PREFIXO_CODIGO,
    TIPOS_POR_ATIVIDADE,
    Animacoes,
    Atividade,
    EtapaRetorno,
    Intensidade,
    Marcador,
    Ritmo,
    Sentimento,
    StatusSessao,
    TamanhoTexto,
    Tela,
    Tipo,
)


class Entrada(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Saida(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# ----- Login -----


class EntradaLogin(Entrada):
    email: str = Field(min_length=3, max_length=254)
    senha: str = Field(min_length=1, max_length=256)


class ProfissionalSaida(Saida):
    id: uuid.UUID
    nome: str
    email: str


# ----- Participantes -----


class CriacaoParticipante(Entrada):
    """Corpo vazio de propósito: o sistema gera o código. Não há nada a informar."""


class AtualizacaoParticipante(Entrada):
    ativo: bool


class SessaoResumo(Saida):
    id: uuid.UUID
    status: StatusSessao
    atualizada_em: datetime


class PosicaoTrilha(BaseModel):
    """Onde a última sessão parou. `nome_etapa`/`numero`/`total` nulos = ainda antes da
    primeira pergunta (estado ou marcador)."""

    concluida: bool
    nome_etapa: str | None
    numero: int | None
    total: int | None


class EtapasAtuais(BaseModel):
    """Etapa de retorno atual por atividade; null = nunca respondeu nesta atividade."""

    emocoes: EtapaRetorno | None
    civilidade: EtapaRetorno | None


class ParticipanteSaida(Saida):
    id: uuid.UUID
    codigo: str
    ativo: bool
    criado_em: datetime
    # Sessão aberta (em andamento ou pausada), se tiver. É o que faz o painel mostrar "Retomar".
    sessao_aberta: SessaoResumo | None = None
    # Para a lista do painel: última sessão, onde parou e as etapas de retorno.
    ultima_sessao_em: datetime | None = None
    posicao_trilha: PosicaoTrilha | None = None
    etapas: EtapasAtuais | None = None


# ----- Preferências -----


class Preferencias(Entrada):
    """Usado na leitura e na gravação (PUT substitui tudo; todos os campos são obrigatórios).

    Não existe campo de tempo: a plataforma não tem temporizador, contagem regressiva
    nem avanço automático (RNF02).
    """

    model_config = ConfigDict(extra="forbid", from_attributes=True)

    intensidade: Intensidade
    animacoes: Animacoes
    alto_contraste: bool
    tamanho_texto: TamanhoTexto
    som_ativo: bool
    volume: int = Field(ge=0, le=100)
    # Ritmo: direto ou com o mapa entre as perguntas. Nenhum dos dois usa tempo.
    ritmo: Ritmo
    # Leitura em voz alta quando tocam no botão, com a voz do próprio aparelho.
    leitura_voz: bool
    # Último marcador escolhido. Quem escolhe é o participante, no início de cada sessão.
    marcador: Marcador
    limite_consolidacao: int = Field(ge=1, le=LIMITE_MAXIMO - 1)
    limite_manutencao: int = Field(ge=2, le=LIMITE_MAXIMO)

    @model_validator(mode="after")
    def limites_coerentes(self) -> "Preferencias":
        if self.limite_consolidacao >= self.limite_manutencao:
            raise ValueError(
                "O limite da manutenção precisa ser maior que o limite da consolidação."
            )
        return self


# ----- Conteúdo (arquivos de conteudo/, que o comando carregar-conteudo grava) -----

TextoCurto = Annotated[str, Field(min_length=1, max_length=200)]
TextoRetorno = Annotated[str, Field(min_length=1, max_length=300)]


class DefinicaoTipo(Entrada):
    codigo: Tipo
    atividade: Atividade
    rotulo: str = Field(min_length=1, max_length=40)
    justificativa: TextoRetorno

    @model_validator(mode="after")
    def tipo_da_atividade(self) -> "DefinicaoTipo":
        if self.codigo not in TIPOS_POR_ATIVIDADE[self.atividade]:
            raise ValueError(f"O tipo '{self.codigo}' não pertence à atividade '{self.atividade}'.")
        return self


class DefinicaoItem(Entrada):
    # Pergunta e retornos ao pé da letra: sem metáfora, ironia ou elogio à pessoa.
    # Isso não dá para validar no código, fica com quem escreve o conteúdo.
    codigo: str = Field(pattern=r"^[EC][1-9][0-9]?$")
    versao: int = Field(ge=1)
    atividade: Atividade
    tipo: Tipo
    ordem: int = Field(ge=1, le=99)
    imagem: str = Field(pattern=r"^/estimulos/[A-Z][0-9]+[.]png$", max_length=40)
    enunciado: TextoCurto
    alternativas: list[TextoCurto] = Field(min_length=3, max_length=3)
    indice_correto: int = Field(ge=1, le=3)
    explicacao_acerto: TextoRetorno
    pista: TextoCurto
    explicacao_erro: TextoRetorno

    @field_validator("alternativas")
    @classmethod
    def alternativas_distintas(cls, alternativas: list[str]) -> list[str]:
        if len({a.strip() for a in alternativas}) != 3:
            raise ValueError("As 3 alternativas precisam ser diferentes.")
        return alternativas

    @model_validator(mode="after")
    def coerente(self) -> "DefinicaoItem":
        if not self.codigo.startswith(PREFIXO_CODIGO[self.atividade]):
            raise ValueError(
                f"O código '{self.codigo}' não corresponde à atividade '{self.atividade}'."
            )
        if self.tipo not in TIPOS_POR_ATIVIDADE[self.atividade]:
            raise ValueError(f"O tipo '{self.tipo}' não pertence à atividade '{self.atividade}'.")
        if self.imagem != f"/estimulos/{self.codigo}.png":
            raise ValueError(
                f"A imagem do item {self.codigo} precisa ser /estimulos/{self.codigo}.png."
            )
        return self


# ----- Sessões e "como você está" -----


class RegistroEstadoSaida(Saida):
    """Registro do estado da sessão. `registrado_em` nulo = o participante não passou pela
    tela; preenchido com `resposta_participante` nula = a tela foi pulada."""

    resposta_participante: Sentimento | None
    observacao_profissional: Sentimento | None
    registrado_em: datetime | None


class SessaoSaida(Saida):
    id: uuid.UUID
    participante_id: uuid.UUID
    status: StatusSessao
    concluida: bool
    iniciada_em: datetime
    atualizada_em: datetime
    encerrada_em: datetime | None
    # Item onde a sessão está ou parou (tipo "E5"). Fica null antes da 1ª pergunta.
    item_atual_codigo: str | None = None
    # null quando não tem registro: sessão de antes dessa tela existir ou ainda sem resposta.
    registro_estado: RegistroEstadoSaida | None = None


class EntradaObservacao(Entrada):
    """Observação do profissional sobre o estado do participante; null apaga."""

    observacao_profissional: Sentimento | None


# ----- Progresso (sempre de um participante só, sem comparar com os outros) -----


class Contagem(BaseModel):
    """Contagem de respostas. "Primeira resposta" é a primeira vez que o item foi respondido
    na sessão. As tentativas depois de um erro só contam em `respostas`."""

    respostas: int
    acertos: int
    erros: int
    primeiras_respostas: int
    acertos_na_primeira: int


class ProgressoPorAtividade(Contagem):
    atividade: Atividade
    etapa_trilha: str


class ProgressoPorTipo(Contagem):
    tipo: Tipo
    atividade: Atividade
    rotulo: str


class ProgressoPorItem(Contagem):
    codigo: str
    atividade: Atividade
    tipo: Tipo
    ultima_resposta_em: datetime | None


class EstadoEsvanecimentoSaida(BaseModel):
    """Etapa atual de retorno numa atividade (RF05, RF07)."""

    atividade: Atividade
    etapa: EtapaRetorno
    contagem: int
    limite_consolidacao: int
    limite_manutencao: int


class ProgressoParticipante(BaseModel):
    participante_id: uuid.UUID
    por_atividade: list[ProgressoPorAtividade]
    por_tipo: list[ProgressoPorTipo]
    por_item: list[ProgressoPorItem]
    esvanecimento: list[EstadoEsvanecimentoSaida]


class TentativaDetalhe(BaseModel):
    id: uuid.UUID
    sessao_id: uuid.UUID
    criado_em: datetime
    codigo_item: str
    atividade: Atividade
    tipo: Tipo
    resposta: int
    texto_resposta: str
    acertou: bool
    primeira_resposta: bool
    etapa_retorno: EtapaRetorno


# ----- Modo participante: a tela atual da sessão -----


class Parada(BaseModel):
    """Uma parada da trilha (uma por item). As posições no mapa ficam no frontend."""

    codigo: str
    etapa_trilha: str
    # Nome mostrado ao participante: "Emoções" ou "Civilidade".
    nome_etapa: str
    concluida: bool


class SituacaoTrilha(BaseModel):
    """O que a trilha mostra em toda tela: paradas, etapas concluídas e a próxima."""

    paradas: list[Parada]
    # Quantas paradas o marcador já percorreu (itens concluídos nesta sessão).
    posicao: int
    etapas_concluidas: list[str]
    total_etapas: int
    proxima_etapa: str | None
    marcador: Marcador


class ItemPublico(BaseModel):
    """O que o navegador recebe ANTES da resposta: sem a correta e sem os retornos."""

    id: uuid.UUID
    codigo: str
    etapa_trilha: str
    nome_etapa: str
    numero_na_etapa: int
    total_na_etapa: int
    imagem: str
    enunciado: str
    alternativas: list[str]


class Retorno(BaseModel):
    """Retorno imediato à resposta (RF03), com o detalhamento da etapa de retorno (RF07).

    - acerto na primeira resposta: conforme a etapa ("Resposta certa." e a explicação
      completa; "Resposta certa." e a pista; em Manutenção, nenhum texto: só o marcador
      anda uma posição na barra);
    - 1º erro no item: verificação literal e pista ("Não é tristeza. Repare no sorriso.");
      a alternativa escolhida fica desabilitada e o participante tenta de novo;
    - 2º erro no item: "É tristeza.", a explicação e "Escolha a opção destacada para
      continuar."; só a alternativa correta fica disponível (`resposta_esperada`), em
      destaque, sem Continuar;
    - acerto depois de um erro: "Isso." e Continuar (não soma na contagem).
    """

    tentativa_id: uuid.UUID
    acertou: bool
    resposta: int
    # Alternativa certa, destacada no 2º erro. É a única que fica liberada.
    resposta_esperada: int | None
    etapa_retorno: EtapaRetorno
    # As frases, na ordem em que aparecem.
    linhas: list[str]
    # True quando o item terminou: as respostas travam e Continuar fica disponível.
    final: bool
    # Retorno mínimo (Manutenção): o marcador só anda uma posição na barra, na mesma tela.
    marcador_andou: bool


class LinhaResumo(BaseModel):
    """Um tipo da atividade no resumo. Sem contagem: os números ficam no painel."""

    tipo: Tipo
    rotulo: str
    justificativa: str


class TelaBase(BaseModel):
    sessao_id: uuid.UUID
    status: StatusSessao
    trilha: SituacaoTrilha
    # Anúncio da tela que vem depois do Continuar, calculado pelo servidor, tipo
    # "Próxima: pergunta 2 de 8 de Emoções.". É null quando não tem Continuar, no mapa (que
    # já tem o título "Próxima: ...") e na conclusão.
    proxima_tela: str | None = None


class OpcaoSentimento(BaseModel):
    valor: Sentimento
    rotulo: str


class TelaEstado(TelaBase):
    """ "Como você está se sentindo agora?" (RF08). Sem certo ou errado e sem retorno: depois
    da escolha, só "Registrado." e Continuar."""

    tela: Literal[Tela.ESTADO] = Tela.ESTADO
    pergunta: str
    # As seis opções, sempre na mesma ordem dos botões.
    opcoes: list[OpcaoSentimento]
    # O que o participante escolheu. null se ainda não respondeu.
    registrado: Sentimento | None


class TelaMarcador(TelaBase):
    tela: Literal[Tela.MARCADOR] = Tela.MARCADOR


class TelaTrilha(TelaBase):
    tela: Literal[Tela.TRILHA] = Tela.TRILHA
    # Anúncio da próxima tela, tipo "Próxima: pergunta 3 de 8 de Emoções".
    anuncio: str
    # Depois da última resposta certa, o marcador anda desta parada até `trilha.posicao`.
    posicao_anterior: int


class TelaItem(TelaBase):
    tela: Literal[Tela.ITEM] = Tela.ITEM
    item: ItemPublico
    # Alternativas já tentadas e erradas neste item. Ficam bloqueadas.
    tentadas: list[int]
    # null enquanto espera a primeira resposta.
    retorno: Retorno | None


class TelaAviso(TelaBase):
    """Mudança de etapa de retorno, em tela própria, antes da pergunta seguinte (RNF04).
    Ex.: "A partir de agora, a confirmação vai ser mais curta." """

    tela: Literal[Tela.AVISO] = Tela.AVISO
    anuncio: str
    # Rótulo da barra para a próxima pergunta ("Emoções — pergunta 7 de 8"). É null quando
    # a próxima tela não é pergunta.
    rotulo_barra: str | None


class TelaResumo(TelaBase):
    tela: Literal[Tela.RESUMO] = Tela.RESUMO
    etapa_trilha: str
    nome_etapa: str
    # "Nesta etapa, você viu estas emoções:" / "Nesta etapa, você praticou:"
    introducao: str
    # Todos os tipos da atividade, sempre na mesma ordem, com a justificativa.
    linhas: list[LinhaResumo]


class TelaConclusao(TelaBase):
    tela: Literal[Tela.CONCLUSAO] = Tela.CONCLUSAO


TelaSessao = Annotated[
    TelaEstado | TelaMarcador | TelaTrilha | TelaItem | TelaAviso | TelaResumo | TelaConclusao,
    Field(discriminator="tela"),
]


class EntradaEstado(Entrada):
    resposta: Sentimento


class EntradaMarcador(Entrada):
    marcador: Marcador


class EntradaAvancar(Entrada):
    """A tela de onde o participante está saindo. Se não for a tela atual (clique duplo,
    outra aba), nada muda e a API responde com a tela atual."""

    de: Tela


class EntradaSenha(Entrada):
    senha: str = Field(min_length=1, max_length=256)


class EntradaResposta(Entrada):
    item_id: uuid.UUID
    resposta: int = Field(ge=1, le=3)


# ----- Erros -----


class DetalheErro(BaseModel):
    mensagem: str
    sessao_id: uuid.UUID | None = None


class RespostaErro(BaseModel):
    """Formato dos erros da própria API: {"detail": {"mensagem": "..."}}."""

    detail: DetalheErro
