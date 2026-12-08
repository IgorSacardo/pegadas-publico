"""Autenticação do profissional."""

from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import select

from app.administracao import ErroAdministracao, redefinir_senha
from app.modelos import TokenAcesso
from app.seguranca import gerar_token, hash_token
from tests.conftest import SENHA, entrar


def test_login_define_cookie_httponly_seguro_e_lax(cliente, profissional):
    resposta = entrar(cliente, profissional.email)
    cookie = resposta.headers["set-cookie"].lower()
    assert cookie.startswith("ts_acesso=")
    assert "httponly" in cookie and "secure" in cookie and "samesite=lax" in cookie
    assert resposta.json() == {
        "id": str(profissional.id),
        "nome": "Profissional A",
        "email": "teste@example.com",
    }
    assert "senha" not in resposta.text


def test_email_e_normalizado(cliente, profissional):
    entrar(cliente, "  TESTE@Example.COM ")
    assert cliente.get("/api/autenticacao/eu").status_code == 200


def test_senha_errada_e_email_inexistente_tem_a_mesma_resposta(cliente, profissional):
    errada = cliente.post(
        "/api/autenticacao/entrar", json={"email": profissional.email, "senha": "errada"}
    )
    inexistente = cliente.post(
        "/api/autenticacao/entrar", json={"email": "ninguem@example.com", "senha": SENHA}
    )
    assert errada.status_code == inexistente.status_code == 401
    assert (
        errada.json()
        == inexistente.json()
        == {"detail": {"mensagem": "E-mail ou senha incorretos."}}
    )


def test_profissional_desativado_nao_entra(cliente, profissional, bd):
    profissional.ativo = False
    bd.commit()
    resposta = cliente.post(
        "/api/autenticacao/entrar", json={"email": profissional.email, "senha": SENHA}
    )
    assert resposta.status_code == 401


def test_rotas_exigem_login(cliente):
    for rota in ("/api/autenticacao/eu", "/api/participantes"):
        resposta = cliente.get(rota)
        assert resposta.status_code == 401, rota
        assert resposta.json()["detail"]["mensagem"] == "Faça login para continuar."


def test_banco_guarda_so_o_hash_do_token(cliente, profissional, bd):
    entrar(cliente, profissional.email)
    token = cliente.cookies["ts_acesso"]
    registros = bd.scalars(select(TokenAcesso)).all()
    assert len(registros) == 1
    assert registros[0].token_hash == hash_token(token) != token


def test_sair_revoga_o_token_na_hora(cliente_a):
    token = cliente_a.cookies["ts_acesso"]
    assert cliente_a.post("/api/autenticacao/sair").status_code == 204
    cliente_a.cookies.set("ts_acesso", token)  # mesmo reaproveitando o token antigo...
    assert cliente_a.get("/api/autenticacao/eu").status_code == 401  # ...ele não vale mais


def test_token_vencido_nao_vale(cliente, profissional, bd):
    token = gerar_token()
    bd.add(
        TokenAcesso(
            profissional_id=profissional.id,
            token_hash=hash_token(token),
            expira_em=datetime.now(UTC) - timedelta(minutes=1),
        )
    )
    bd.commit()
    cliente.cookies.set("ts_acesso", token)
    resposta = cliente.get("/api/autenticacao/eu")
    assert resposta.status_code == 401
    assert resposta.json()["detail"]["mensagem"] == "Seu login expirou. Entre de novo."


def test_bloqueia_apos_cinco_falhas(cliente, profissional):
    for _ in range(5):
        cliente.post("/api/autenticacao/entrar", json={"email": profissional.email, "senha": "x"})
    # Mesmo com a senha certa, fica bloqueado durante a janela.
    resposta = cliente.post(
        "/api/autenticacao/entrar", json={"email": profissional.email, "senha": SENHA}
    )
    assert resposta.status_code == 429


def test_saude(cliente):
    assert cliente.get("/api/saude").json() == {"status": "ok"}


def test_confirmar_senha_para_sair_do_modo_participante(cliente_a):
    assert (
        cliente_a.post("/api/autenticacao/confirmar-senha", json={"senha": SENHA}).status_code
        == 204
    )
    errada = cliente_a.post("/api/autenticacao/confirmar-senha", json={"senha": "errada"})
    assert errada.status_code == 403
    assert errada.json()["detail"]["mensagem"] == "Senha incorreta."


def test_confirmar_senha_bloqueia_apos_cinco_falhas(cliente_a):
    for _ in range(5):
        cliente_a.post("/api/autenticacao/confirmar-senha", json={"senha": "errada"})
    bloqueada = cliente_a.post("/api/autenticacao/confirmar-senha", json={"senha": SENHA})
    assert bloqueada.status_code == 429


def test_confirmar_senha_exige_login(cliente):
    assert cliente.post("/api/autenticacao/confirmar-senha", json={"senha": "x"}).status_code == 401


def test_redefinir_senha_troca_a_senha_e_derruba_os_logins(cliente_a, profissional, bd):
    """O "Esqueci a senha" é resolvido pelo comando redefinir-senha (sem e-mail)."""
    assert cliente_a.get("/api/autenticacao/eu").status_code == 200
    redefinir_senha(bd, profissional.email, "outra-senha-longa")
    bd.commit()
    assert cliente_a.get("/api/autenticacao/eu").status_code == 401
    antiga = {"email": profissional.email, "senha": SENHA}
    assert cliente_a.post("/api/autenticacao/entrar", json=antiga).status_code == 401
    entrar(cliente_a, profissional.email, "outra-senha-longa")
    with pytest.raises(ErroAdministracao):
        redefinir_senha(bd, profissional.email, "curta")
    with pytest.raises(ErroAdministracao):
        redefinir_senha(bd, "ninguem@example.com", "outra-senha-longa")
