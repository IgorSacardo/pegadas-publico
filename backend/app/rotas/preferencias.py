"""Preferências de um participante: estímulos, marcador e limites do esvanecimento."""

from fastapi import APIRouter
from sqlalchemy.orm import Session

from app.dependencias import BD, ParticipanteDoProfissional
from app.erros import RESPOSTAS_COMUNS
from app.esquemas import Preferencias
from app.modelos import Participante
from app.modelos import Preferencias as PreferenciasModelo

roteador = APIRouter(
    prefix="/api/participantes/{participante_id}/preferencias",
    tags=["preferências"],
    responses=RESPOSTAS_COMUNS,
)


def garantir_preferencias(bd: Session, participante: Participante) -> PreferenciasModelo:
    # Todo participante criado pela API já nasce com preferências. Isso aqui só cobre
    # registro inserido por fora (tipo SQL na mão), gravando os padrões.
    if participante.preferencias is None:
        participante.preferencias = PreferenciasModelo()
        bd.flush()
    return participante.preferencias


@roteador.get("", response_model=Preferencias)
def ler_preferencias(participante: ParticipanteDoProfissional, bd: BD) -> PreferenciasModelo:
    preferencias = garantir_preferencias(bd, participante)
    bd.commit()
    return preferencias


@roteador.put("", response_model=Preferencias)
def gravar_preferencias(
    dados: Preferencias, participante: ParticipanteDoProfissional, bd: BD
) -> PreferenciasModelo:
    """Substitui a configuração inteira (todos os campos são obrigatórios).

    Mudar os limites do esvanecimento não muda a etapa atual do participante: os novos
    limites valem a partir da próxima resposta.
    """
    preferencias = garantir_preferencias(bd, participante)
    for campo, valor in dados.model_dump().items():
        setattr(preferencias, campo, valor)
    bd.commit()
    return preferencias
