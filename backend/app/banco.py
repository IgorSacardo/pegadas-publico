"""Conexão com o PostgreSQL.

SQLAlchemy síncrono, de propósito: com poucos profissionais atendendo ao mesmo tempo, o
modo assíncrono só traria complicação. O FastAPI roda rotas síncronas em threads, sem
travar o servidor.
"""

from collections.abc import Iterator
from functools import lru_cache

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session

from app.config import obter_configuracoes


@lru_cache
def obter_motor() -> Engine:
    # pool_pre_ping: joga fora as conexões que o provedor derrubou por ficarem paradas.
    return create_engine(obter_configuracoes().url_banco, pool_pre_ping=True)


def obter_bd() -> Iterator[Session]:
    """Dependência do FastAPI: uma sessão de banco por requisição.

    Cuidado com o nome: "sessão de banco" (a Session do SQLAlchemy, aqui chamada de `bd`)
    não tem nada a ver com a "sessão de atendimento" (modelo `Sessao`).
    """
    with Session(obter_motor(), expire_on_commit=False) as bd:
        yield bd
