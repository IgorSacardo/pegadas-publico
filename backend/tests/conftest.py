"""Base dos testes.

- PostgreSQL DE VERDADE (índice parcial, CHECK com regex e FK composta não existem no SQLite).
- O schema é criado pelas migrações do Alembic, então os testes passam pela migração real.
- Cada teste roda numa transação desfeita no fim: um teste não enxerga o outro.
"""

import json
import os
from collections.abc import Iterator
from pathlib import Path
from urllib.parse import urlparse

URL_TESTE = os.environ.get(
    "TS_URL_BANCO_TESTE", "postgresql+psycopg://trilha:trilha@localhost:5432/trilha_social_teste"
)
# Trava de segurança: os testes APAGAM o schema do banco. Só rodam num banco *_teste.
if not urlparse(URL_TESTE).path.rstrip("/").endswith("_teste"):
    raise RuntimeError(f"TS_URL_BANCO_TESTE precisa apontar para um banco *_teste: {URL_TESTE}")

# Precisa vir antes de importar o app (a configuração é lida na importação).
os.environ["TS_URL_BANCO"] = URL_TESTE
os.environ["TS_AMBIENTE"] = "teste"
os.environ["TS_COOKIE_SEGURO"] = "true"

import pytest  # noqa: E402
from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import Engine, create_engine, text  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from app.administracao import (  # noqa: E402
    carregar_item,
    carregar_tipo,
    conferir_trilha,
    criar_profissional,
)
from app.banco import obter_bd  # noqa: E402
from app.esquemas import DefinicaoItem, DefinicaoTipo  # noqa: E402
from app.main import app  # noqa: E402
from app.modelos import Item, Profissional  # noqa: E402
from app.seguranca import limitador_login  # noqa: E402

RAIZ = Path(__file__).resolve().parents[1]
SENHA = "senha-de-teste-123"


def config_alembic() -> Config:
    cfg = Config(str(RAIZ / "alembic.ini"))
    cfg.set_main_option("sqlalchemy.url", URL_TESTE)
    return cfg


@pytest.fixture(scope="session")
def motor() -> Iterator[Engine]:
    motor = create_engine(URL_TESTE)
    with motor.begin() as conexao:
        conexao.execute(text("DROP SCHEMA IF EXISTS public CASCADE"))
        conexao.execute(text("CREATE SCHEMA public"))
    command.upgrade(config_alembic(), "head")
    yield motor
    motor.dispose()


@pytest.fixture
def bd(motor: Engine) -> Iterator[Session]:
    conexao = motor.connect()
    transacao = conexao.begin()
    # O commit() das rotas vira SAVEPOINT, e a transação de fora é desfeita no fim.
    sessao = Session(bind=conexao, join_transaction_mode="create_savepoint", expire_on_commit=False)
    yield sessao
    sessao.close()
    transacao.rollback()
    conexao.close()


@pytest.fixture
def app_teste(bd: Session):
    app.dependency_overrides[obter_bd] = lambda: bd
    limitador_login.reiniciar()
    yield app
    app.dependency_overrides.clear()


def novo_cliente(app_) -> TestClient:
    # https porque o cookie de login é Secure e só anda em HTTPS, igual em produção.
    return TestClient(app_, base_url="https://testserver")


def entrar(cliente: TestClient, email: str, senha: str = SENHA):
    resposta = cliente.post("/api/autenticacao/entrar", json={"email": email, "senha": senha})
    assert resposta.status_code == 200, resposta.text
    return resposta


@pytest.fixture
def profissional(bd: Session) -> Profissional:
    p = criar_profissional(bd, "Profissional A", "teste@example.com", SENHA)
    bd.commit()
    return p


@pytest.fixture
def outro_profissional(bd: Session) -> Profissional:
    p = criar_profissional(bd, "Profissional B", "outro@example.com", SENHA)
    bd.commit()
    return p


@pytest.fixture
def cliente(app_teste) -> Iterator[TestClient]:
    with novo_cliente(app_teste) as c:
        yield c


@pytest.fixture
def cliente_a(app_teste, profissional: Profissional) -> Iterator[TestClient]:
    with novo_cliente(app_teste) as c:
        entrar(c, profissional.email)
        yield c


@pytest.fixture
def cliente_b(app_teste, outro_profissional: Profissional) -> Iterator[TestClient]:
    with novo_cliente(app_teste) as c:
        entrar(c, outro_profissional.email)
        yield c


def ler_conteudo() -> tuple[list[dict], list[dict]]:
    pasta = RAIZ / "conteudo"
    return (
        json.loads((pasta / "tipos.json").read_text("utf-8")),
        json.loads((pasta / "itens.json").read_text("utf-8")),
    )


@pytest.fixture
def conteudo(bd: Session) -> dict[str, Item]:
    """Os 7 tipos e os 14 itens reais de conteudo/, carregados pelo fluxo do comando."""
    tipos, itens = ler_conteudo()
    for bruto in tipos:
        carregar_tipo(bd, DefinicaoTipo.model_validate(bruto))
    for bruto in itens:
        carregar_item(bd, DefinicaoItem.model_validate(bruto))
    conferir_trilha(bd)
    bd.commit()
    return {item.codigo: item for item in bd.query(Item).filter_by(ativo=True)}


@pytest.fixture
def participante(cliente_a: TestClient) -> dict:
    resposta = cliente_a.post("/api/participantes")
    assert resposta.status_code == 201, resposta.text
    return resposta.json()


@pytest.fixture
def sessao(cliente_a: TestClient, participante: dict) -> dict:
    resposta = cliente_a.post(f"/api/participantes/{participante['id']}/sessoes")
    assert resposta.status_code == 201, resposta.text
    return resposta.json()
