"""Executa a ferramenta local com a biblioteca padrão do Python."""

import argparse
import json
from functools import partial
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from mecanica.analisador import analisar_entrada

FRONTEND = Path(__file__).resolve().parent / "frontend"


class Aplicacao(SimpleHTTPRequestHandler):
    """Entrega os arquivos da interface e encaminha a análise ao motor Python."""

    def do_POST(self) -> None:
        if self.path != "/api/analisar":
            self.send_error(HTTPStatus.NOT_FOUND)
            return

        status = HTTPStatus.OK
        try:
            tamanho = int(self.headers.get("Content-Length", "0"))
            if not 0 < tamanho <= 64_000:
                raise ValueError("O formulário enviado tem tamanho inválido.")
            dados = json.loads(self.rfile.read(tamanho))
            resultado = analisar_entrada(dados)
            resposta = json.dumps(resultado, ensure_ascii=False, allow_nan=False)
        except (KeyError, TypeError, AttributeError, json.JSONDecodeError):
            status = HTTPStatus.BAD_REQUEST
            resposta = json.dumps({"erro": "Preencha os campos com números válidos."})
        except (ValueError, ArithmeticError) as erro:
            status = HTTPStatus.BAD_REQUEST
            mensagem = str(erro)
            if isinstance(erro, ArithmeticError) or mensagem.startswith("Out of range"):
                mensagem = "As entradas excedem a faixa numérica do cálculo."
            resposta = json.dumps({"erro": mensagem})

        corpo = resposta.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(corpo)))
        self.end_headers()
        self.wfile.write(corpo)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--porta", type=int, default=8000, help="porta local (padrão 8000)")
    args = parser.parse_args()
    handler = partial(Aplicacao, directory=str(FRONTEND))
    with ThreadingHTTPServer(("127.0.0.1", args.porta), handler) as servidor:
        print(f"Abra http://127.0.0.1:{servidor.server_port} no navegador.", flush=True)
        try:
            servidor.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
