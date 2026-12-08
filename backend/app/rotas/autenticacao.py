"""Login do profissional (o participante não faz login).

Token opaco num cookie httpOnly com SameSite=Lax:
- httpOnly: o JavaScript da página não consegue ler o token (dificulta roubo por XSS);
- SameSite=Lax: o navegador não manda o cookie num POST vindo de outro site (contra CSRF);
- o frontend chama a API pelo MESMO domínio (proxy do Next.js), então o cookie é de
  primeira parte. Funciona até no Safari, que bloqueia cookie de terceiros.
"""

from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Response
from sqlalchemy import delete, select

from app.config import NOME_COOKIE, obter_configuracoes
from app.dependencias import BD, ProfissionalAtual, TokenCookie
from app.erros import RESPOSTAS_COMUNS, erro
from app.esquemas import EntradaLogin, EntradaSenha, ProfissionalSaida, RespostaErro
from app.modelos import AGORA, Profissional, TokenAcesso
from app.seguranca import (
    gerar_hash_senha,
    gerar_token,
    hash_token,
    limitador_login,
    precisa_novo_hash,
    verificar_senha,
)

roteador = APIRouter(prefix="/api/autenticacao", tags=["autenticação"])


@roteador.post(
    "/entrar",
    response_model=ProfissionalSaida,
    responses={
        401: {"model": RespostaErro, "description": "E-mail ou senha incorretos."},
        429: {"model": RespostaErro, "description": "Muitas falhas seguidas."},
    },
)
def entrar(dados: EntradaLogin, resposta: Response, bd: BD) -> Profissional:
    cfg = obter_configuracoes()
    email = dados.email.strip().lower()
    if limitador_login.bloqueado(email):
        raise erro(429, "Muitas tentativas com senha errada. Espere 15 minutos e tente de novo.")

    profissional = bd.scalar(select(Profissional).where(Profissional.email == email))
    senha_confere = verificar_senha(profissional.senha_hash if profissional else None, dados.senha)
    # A mesma mensagem para e-mail que não existe, senha errada e conta desativada,
    # para a resposta não entregar quais e-mails estão cadastrados.
    if profissional is None or not senha_confere or not profissional.ativo:
        limitador_login.registrar_falha(email)
        raise erro(401, "E-mail ou senha incorretos.")

    limitador_login.limpar(email)
    if precisa_novo_hash(profissional.senha_hash):
        profissional.senha_hash = gerar_hash_senha(dados.senha)

    # Aproveita para apagar os logins vencidos deste profissional.
    bd.execute(
        delete(TokenAcesso).where(
            TokenAcesso.profissional_id == profissional.id, TokenAcesso.expira_em <= AGORA()
        )
    )
    token = gerar_token()
    validade = timedelta(hours=cfg.horas_validade_login)
    bd.add(
        TokenAcesso(
            profissional_id=profissional.id,
            token_hash=hash_token(token),
            expira_em=datetime.now(UTC) + validade,
        )
    )
    bd.commit()

    resposta.set_cookie(
        key=NOME_COOKIE,
        value=token,
        max_age=int(validade.total_seconds()),
        httponly=True,
        secure=cfg.cookie_seguro,
        samesite="lax",
        path="/",
    )
    return profissional


@roteador.post("/sair", status_code=204)
def sair(resposta: Response, bd: BD, token: TokenCookie) -> None:
    """Logout: apaga o token no banco (revogação imediata) e remove o cookie."""
    if token:
        bd.execute(delete(TokenAcesso).where(TokenAcesso.token_hash == hash_token(token)))
        bd.commit()
    cfg = obter_configuracoes()
    resposta.delete_cookie(
        NOME_COOKIE, path="/", secure=cfg.cookie_seguro, httponly=True, samesite="lax"
    )


@roteador.get("/eu", response_model=ProfissionalSaida, responses={401: RESPOSTAS_COMUNS[401]})
def eu(profissional: ProfissionalAtual) -> Profissional:
    """Profissional logado. O frontend usa para saber se o login ainda vale."""
    return profissional


@roteador.post(
    "/confirmar-senha",
    status_code=204,
    responses={
        **RESPOSTAS_COMUNS,
        403: {"model": RespostaErro, "description": "Senha incorreta."},
        429: {"model": RespostaErro, "description": "Muitas falhas seguidas."},
    },
)
def confirmar_senha(dados: EntradaSenha, profissional: ProfissionalAtual) -> None:
    """Confirma a senha do profissional logado antes de sair do modo participante.

    Não é uma barreira de segurança (o login já vale neste navegador): impede que o
    participante encerre a sessão por engano. Usa o mesmo limite de 5 falhas em 15 min.
    """
    chave = f"confirmar:{profissional.id}"
    if limitador_login.bloqueado(chave):
        raise erro(429, "Muitas tentativas com senha errada. Espere 15 minutos e tente de novo.")
    if not verificar_senha(profissional.senha_hash, dados.senha):
        limitador_login.registrar_falha(chave)
        raise erro(403, "Senha incorreta.")
    limitador_login.limpar(chave)
