"""Erros da API sempre no mesmo formato: {"detail": {"mensagem": "...", ...}}.

As mensagens são diretas e dizem o que fazer, também para o profissional.
"""

from typing import Any

from fastapi import HTTPException

from app.esquemas import RespostaErro

# Para documentar os erros no contrato OpenAPI (e nos tipos gerados do frontend).
RESPOSTAS_COMUNS: dict[int | str, dict[str, Any]] = {
    401: {"model": RespostaErro, "description": "Sem login válido."},
    404: {
        "model": RespostaErro,
        "description": "Não encontrado (ou pertence a outro profissional).",
    },
}
RESPOSTA_CONFLITO: dict[int | str, dict[str, Any]] = {
    409: {"model": RespostaErro, "description": "Operação incompatível com o estado atual."}
}


def erro(status: int, mensagem: str, **extras: object) -> HTTPException:
    detalhe: dict[str, object] = {"mensagem": mensagem}
    detalhe.update({chave: str(valor) for chave, valor in extras.items() if valor is not None})
    return HTTPException(status_code=status, detail=detalhe)
