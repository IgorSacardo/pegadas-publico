"""Comandos de administração.

  python -m app.cli criar-profissional --nome "Teste" --email teste@example.com
  python -m app.cli redefinir-senha --email teste@example.com
  python -m app.cli carregar-conteudo conteudo
  python -m app.cli semear-demonstracao --email teste@example.com
  python -m app.cli exportar-openapi openapi.json

Em produção (o Render gratuito não tem terminal), rode no seu computador com o
TS_URL_BANCO apontando para a URL EXTERNA do banco de produção.
"""

import argparse
import getpass
import json
import os
import sys
from pathlib import Path

from pydantic import ValidationError


def _criar_profissional(nome: str, email: str) -> None:
    from sqlalchemy.orm import Session

    from app.administracao import ErroAdministracao, criar_profissional
    from app.banco import obter_motor

    senha = _pedir_senha()
    with Session(obter_motor()) as bd:
        try:
            profissional = criar_profissional(bd, nome, email, senha)
        except ErroAdministracao as falha:
            sys.exit(str(falha))
        bd.commit()
        print(f"Profissional criado: {profissional.email}")


def _pedir_senha() -> str:
    # Com TS_SENHA_NOVO_PROFISSIONAL dá para rodar sem digitar a senha (num script, por exemplo).
    senha = os.environ.get("TS_SENHA_NOVO_PROFISSIONAL")
    if not senha:
        senha = getpass.getpass("Senha (mínimo 10 caracteres): ")
        if getpass.getpass("Repita a senha: ") != senha:
            sys.exit("As senhas não são iguais.")
    return senha


def _redefinir_senha(email: str) -> None:
    from sqlalchemy.orm import Session

    from app.administracao import ErroAdministracao, redefinir_senha
    from app.banco import obter_motor

    senha = _pedir_senha()
    with Session(obter_motor()) as bd:
        try:
            profissional = redefinir_senha(bd, email, senha)
        except ErroAdministracao as falha:
            sys.exit(str(falha))
        bd.commit()
        print(f"Senha redefinida: {profissional.email}. Os logins abertos foram encerrados.")


def _carregar_conteudo(pasta: Path) -> None:
    from sqlalchemy.orm import Session

    from app.administracao import ErroConteudo, carregar_item, carregar_tipo, conferir_trilha
    from app.banco import obter_motor
    from app.esquemas import DefinicaoItem, DefinicaoTipo

    # Tudo ou nada: se um item falhar, nada é gravado.
    with Session(obter_motor()) as bd:
        try:
            tipos = json.loads((pasta / "tipos.json").read_text("utf-8"))
            itens = json.loads((pasta / "itens.json").read_text("utf-8"))
            for bruto in tipos:
                definicao = DefinicaoTipo.model_validate(bruto)
                print(f"{carregar_tipo(bd, definicao):>11}  tipo {definicao.codigo}")
            for bruto in itens:
                definicao = DefinicaoItem.model_validate(bruto)
                situacao = carregar_item(bd, definicao)
                print(f"{situacao:>11}  item {definicao.codigo} v{definicao.versao}")
            conferir_trilha(bd)
        except (OSError, ValueError, ValidationError, ErroConteudo) as falha:
            bd.rollback()
            sys.exit(f"{falha}\nNada foi gravado.")
        bd.commit()


def _semear_demonstracao(email: str, redefinir: bool) -> None:
    from sqlalchemy.orm import Session

    from app.administracao import PERFIS_DEMONSTRACAO, ErroAdministracao, semear_demonstracao
    from app.banco import obter_motor

    with Session(obter_motor()) as bd:
        try:
            resultado = semear_demonstracao(bd, email, redefinir)
        except ErroAdministracao as falha:
            sys.exit(str(falha))
        bd.commit()
    for codigo, situacao in resultado:
        print(f"{situacao:>10}  {codigo}  {PERFIS_DEMONSTRACAO[codigo]['descricao']}")


def _exportar_openapi(destino: Path) -> None:
    # Gerar o contrato não usa banco. Qualquer URL serve, só para a configuração não reclamar.
    os.environ.setdefault("TS_URL_BANCO", "postgresql+psycopg://nao-usado/nao-usado")
    from app.main import app

    destino.write_text(json.dumps(app.openapi(), ensure_ascii=False, indent=2) + "\n", "utf-8")
    print(f"Contrato OpenAPI salvo em {destino}")


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="python -m app.cli",
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    comandos = parser.add_subparsers(dest="comando", required=True)

    p = comandos.add_parser("criar-profissional", help="Cria a conta de um profissional.")
    p.add_argument("--nome", required=True)
    p.add_argument("--email", required=True)

    p = comandos.add_parser(
        "redefinir-senha", help="Troca a senha de um profissional (o 'Esqueci a senha')."
    )
    p.add_argument("--email", required=True)

    p = comandos.add_parser(
        "carregar-conteudo", help="Valida e grava tipos e itens (tipos.json e itens.json)."
    )
    p.add_argument("pasta", type=Path, nargs="?", default=Path("conteudo"))

    p = comandos.add_parser(
        "semear-demonstracao", help="Cria os participantes de demonstração A, B e C."
    )
    p.add_argument("--email", required=True, help="E-mail do profissional dono dos participantes.")
    p.add_argument(
        "--redefinir", action="store_true", help="Apaga e recria os 3 (some o histórico deles)."
    )

    p = comandos.add_parser("exportar-openapi", help="Salva o contrato da API em JSON.")
    p.add_argument("destino", type=Path)

    args = parser.parse_args()
    if args.comando == "criar-profissional":
        _criar_profissional(args.nome, args.email)
    elif args.comando == "redefinir-senha":
        _redefinir_senha(args.email)
    elif args.comando == "carregar-conteudo":
        _carregar_conteudo(args.pasta)
    elif args.comando == "semear-demonstracao":
        _semear_demonstracao(args.email, args.redefinir)
    elif args.comando == "exportar-openapi":
        _exportar_openapi(args.destino)


if __name__ == "__main__":
    main()
