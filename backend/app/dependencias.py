"""Dependências do FastAPI: banco, profissional logado e de quem é cada registro.

Toda rota que recebe id de participante ou de sessão passa por aqui. A consulta já filtra
pelo profissional logado, então não tem como ler dado de outro profissional. E a resposta
é 404 (não 403) para não entregar que o registro existe.
"""

import uuid
from typing import Annotated

from fastapi import Depends, Security
from fastapi.security import APIKeyCookie
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.banco import obter_bd
from app.config import NOME_COOKIE
from app.erros import erro
from app.modelos import AGORA, Participante, Profissional, Sessao, TokenAcesso
from app.seguranca import hash_token

BD = Annotated[Session, Depends(obter_bd)]

esquema_cookie = APIKeyCookie(
    name=NOME_COOKIE,
    auto_error=False,
    description="Cookie httpOnly definido por POST /api/autenticacao/entrar.",
)
TokenCookie = Annotated[str | None, Security(esquema_cookie)]


def obter_profissional_atual(bd: BD, token: TokenCookie) -> Profissional:
    if not token:
        raise erro(401, "Faça login para continuar.")
    registro = bd.scalar(
        select(TokenAcesso).where(
            TokenAcesso.token_hash == hash_token(token), TokenAcesso.expira_em > AGORA()
        )
    )
    if registro is None or not registro.profissional.ativo:
        raise erro(401, "Seu login expirou. Entre de novo.")
    return registro.profissional


ProfissionalAtual = Annotated[Profissional, Depends(obter_profissional_atual)]


def obter_participante(
    participante_id: uuid.UUID, bd: BD, profissional: ProfissionalAtual
) -> Participante:
    participante = bd.scalar(
        select(Participante).where(
            Participante.id == participante_id,
            Participante.profissional_id == profissional.id,
        )
    )
    if participante is None:
        raise erro(404, "Participante não encontrado.")
    return participante


ParticipanteDoProfissional = Annotated[Participante, Depends(obter_participante)]


def obter_sessao(sessao_id: uuid.UUID, bd: BD, profissional: ProfissionalAtual) -> Sessao:
    sessao = bd.scalar(
        select(Sessao)
        .join(Participante, Participante.id == Sessao.participante_id)
        .where(Sessao.id == sessao_id, Participante.profissional_id == profissional.id)
    )
    if sessao is None:
        raise erro(404, "Sessão não encontrada.")
    return sessao


SessaoDoProfissional = Annotated[Sessao, Depends(obter_sessao)]
