"""Senha, token de login e limite de tentativas."""

import hashlib
import secrets
import threading
import time
from collections import deque

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError

from app.modelos import ALFABETO_CODIGO

# Argon2id com a configuração padrão da biblioteca, que já segue a recomendação atual.
_hasher = PasswordHasher()

# Hash de uma senha qualquer. Se o e-mail não existe, a gente compara com ele mesmo assim:
# a resposta demora o mesmo tempo e ninguém descobre quais e-mails estão cadastrados.
_HASH_FICTICIO = _hasher.hash(secrets.token_urlsafe(16))

TAMANHO_MINIMO_SENHA = 10


def gerar_hash_senha(senha: str) -> str:
    return _hasher.hash(senha)


def verificar_senha(senha_hash: str | None, senha: str) -> bool:
    """Só dá True se o hash existe e bate. A verificação roda inteira sempre."""
    try:
        _hasher.verify(senha_hash or _HASH_FICTICIO, senha)
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        return False
    return senha_hash is not None


def precisa_novo_hash(senha_hash: str) -> bool:
    """Se a configuração do Argon2 mudar, o hash é refeito no próximo login."""
    return _hasher.check_needs_rehash(senha_hash)


def gerar_token() -> str:
    return secrets.token_urlsafe(32)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def gerar_codigo_participante() -> str:
    """Código aleatório tipo K7M-4QZ. Dá uns 887 milhões de combinações."""
    caracteres = "".join(secrets.choice(ALFABETO_CODIGO) for _ in range(6))
    return f"{caracteres[:3]}-{caracteres[3:]}"


class LimitadorLogin:
    """Bloqueia o e-mail depois de N senhas erradas num intervalo de tempo.

    O contador fica na memória. Dá certo porque a API roda numa instância só.
    Se um dia tiver mais de uma, ele precisa ir para o banco.
    """

    def __init__(self, maximo_falhas: int = 5, janela_segundos: int = 15 * 60) -> None:
        self.maximo_falhas = maximo_falhas
        self.janela_segundos = janela_segundos
        self._falhas: dict[str, deque[float]] = {}
        self._trava = threading.Lock()

    def _descartar_antigas(self, chave: str, agora: float) -> deque[float]:
        falhas = self._falhas.setdefault(chave, deque())
        while falhas and agora - falhas[0] > self.janela_segundos:
            falhas.popleft()
        return falhas

    def bloqueado(self, chave: str) -> bool:
        with self._trava:
            return len(self._descartar_antigas(chave, time.monotonic())) >= self.maximo_falhas

    def registrar_falha(self, chave: str) -> None:
        with self._trava:
            agora = time.monotonic()
            self._descartar_antigas(chave, agora).append(agora)

    def limpar(self, chave: str) -> None:
        with self._trava:
            self._falhas.pop(chave, None)

    def reiniciar(self) -> None:
        with self._trava:
            self._falhas.clear()


limitador_login = LimitadorLogin()
