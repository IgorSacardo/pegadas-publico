"""App FastAPI do Pegadas.

Para rodar no computador:  uvicorn app.main:app --reload
Documentação da API (fora de produção): http://localhost:8000/api/docs
"""

from fastapi import FastAPI
from sqlalchemy import text

from app.config import obter_configuracoes
from app.dependencias import BD
from app.rotas import autenticacao, fluxo, participantes, preferencias, progresso, sessoes

DESCRICAO = """
API da plataforma Trilha Social.

Só o profissional faz login. O participante não tem conta: o profissional inicia
uma sessão para ele. Nenhum dado pessoal identificável de participante é aceito.
"""


def criar_app() -> FastAPI:
    cfg = obter_configuracoes()
    documentacao = cfg.ambiente != "producao"
    app = FastAPI(
        title="Trilha Social — API",
        version="0.1.0",
        description=DESCRICAO,
        # Sem redirect de barra no final: o redirect mandaria o navegador direto para o
        # domínio da API, fora do proxy do Next.js, e o cookie se perderia.
        redirect_slashes=False,
        # A tela /api/docs carrega arquivos de uma CDN, por isso só existe fora de produção.
        docs_url="/api/docs" if documentacao else None,
        redoc_url=None,
        openapi_url="/api/openapi.json" if documentacao else None,
    )
    # Sem CORS: o navegador só fala com o domínio do frontend, que repassa /api/* para cá.
    for modulo in (autenticacao, participantes, preferencias, sessoes, fluxo, progresso):
        app.include_router(modulo.roteador)

    @app.get("/api/saude", tags=["infra"])
    def saude(bd: BD) -> dict[str, str]:
        """Verificação de saúde (usada pelo Render). Confirma acesso ao banco."""
        bd.execute(text("SELECT 1"))
        return {"status": "ok"}

    return app


app = criar_app()
