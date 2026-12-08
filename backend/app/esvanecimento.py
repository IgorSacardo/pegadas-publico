"""Esvanecimento do retorno: a ajuda vai diminuindo conforme a pessoa acerta.

Para cada participante e cada atividade, guarda a etapa de retorno e uma contagem.

Acertou de primeira: contagem + 1. Quando chega no limite da etapa seguinte, sobe UMA
etapa:
  Aprendizagem → Consolidação  quando contagem ≥ limite_consolidacao (padrão 3)
  Consolidação → Manutenção    quando contagem ≥ limite_manutencao   (padrão 5)

Errou de primeira, em qualquer etapa: desce UMA etapa, e a contagem vira o valor de
entrada da etapa de destino:
  Manutenção   → Consolidação, contagem = limite_consolidacao
  Consolidação → Aprendizagem, contagem = 0
  Aprendizagem → continua em Aprendizagem, contagem = 0

Tentativa nova depois de um erro no mesmo item (acerto ou erro): não muda nada.

Toda mudança de etapa é avisada antes de valer: o aviso aparece numa tela só dele,
depois do item que causou a mudança, e a etapa nova vale a partir da próxima pergunta.
"""

import uuid
from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.dominio import Atividade, EtapaRetorno
from app.modelos import EstadoEsvanecimento

APRENDIZAGEM, CONSOLIDACAO, MANUTENCAO = (
    EtapaRetorno.APRENDIZAGEM,
    EtapaRetorno.CONSOLIDACAO,
    EtapaRetorno.MANUTENCAO,
)

# Frases curtas e ao pé da letra que avisam cada mudança de etapa.
ANUNCIOS: dict[tuple[EtapaRetorno, EtapaRetorno], str] = {
    (APRENDIZAGEM, CONSOLIDACAO): "A partir de agora, a confirmação vai ser mais curta.",
    (CONSOLIDACAO, MANUTENCAO): (
        "A partir de agora, depois de cada acerto, o marcador só anda uma parada na trilha."
    ),
    (MANUTENCAO, CONSOLIDACAO): "A partir de agora, a confirmação vai ter uma pista.",
    (CONSOLIDACAO, APRENDIZAGEM): "A partir de agora, a confirmação vai ter a explicação completa.",
}


@dataclass(frozen=True)
class Estado:
    etapa: EtapaRetorno
    contagem: int


ESTADO_INICIAL = Estado(APRENDIZAGEM, 0)


def aplicar_resposta(
    estado: Estado,
    *,
    acertou: bool,
    primeira_resposta: bool,
    limite_consolidacao: int,
    limite_manutencao: int,
) -> Estado:
    """Próximo estado depois de uma resposta. Função pura: não lê nem grava nada."""
    if not primeira_resposta:
        return estado

    if acertou:
        contagem = estado.contagem + 1
        if estado.etapa == APRENDIZAGEM and contagem >= limite_consolidacao:
            return Estado(CONSOLIDACAO, contagem)
        if estado.etapa == CONSOLIDACAO and contagem >= limite_manutencao:
            return Estado(MANUTENCAO, contagem)
        return Estado(estado.etapa, contagem)

    if estado.etapa == MANUTENCAO:
        return Estado(CONSOLIDACAO, limite_consolidacao)
    return Estado(APRENDIZAGEM, 0)


def anuncio_da_mudanca(antes: Estado, depois: Estado) -> str | None:
    """Frase que anuncia a mudança de etapa, ou None se a etapa não mudou."""
    if antes.etapa == depois.etapa:
        return None
    return ANUNCIOS[(antes.etapa, depois.etapa)]


def estado_atual(
    bd: Session, participante_id: uuid.UUID, atividade: Atividade
) -> EstadoEsvanecimento:
    """O estado gravado. Se o participante nunca respondeu nesta atividade, devolve o
    inicial (Aprendizagem, contagem 0) sem gravar nada."""
    estado = bd.get(EstadoEsvanecimento, (participante_id, atividade))
    if estado is None:
        return EstadoEsvanecimento(
            participante_id=participante_id,
            atividade=atividade,
            etapa=ESTADO_INICIAL.etapa,
            contagem=ESTADO_INICIAL.contagem,
        )
    return estado


def gravar_estado(
    bd: Session, participante_id: uuid.UUID, atividade: Atividade, estado: Estado
) -> None:
    registro = bd.get(EstadoEsvanecimento, (participante_id, atividade))
    if registro is None:
        bd.add(
            EstadoEsvanecimento(
                participante_id=participante_id,
                atividade=atividade,
                etapa=estado.etapa,
                contagem=estado.contagem,
            )
        )
    else:
        registro.etapa = estado.etapa
        registro.contagem = estado.contagem
    bd.flush()
