// Na branch gh-pages, este arquivo substitui frontend/calculo.js.
const diretorioPython = "https://cdn.jsdelivr.net/pyodide/v0.29.4/full/";
let inicializacao;

async function iniciarPython() {
  const { loadPyodide } = await import(`${diretorioPython}pyodide.mjs`);
  const python = await loadPyodide({ indexURL: diretorioPython });
  python.FS.mkdir("/mecanica");
  await Promise.all(["__init__.py", "analisador.py", "estatica.py", "relatorio.py"].map(async arquivo => {
    const resposta = await fetch(new URL(`mecanica/${arquivo}`, import.meta.url));
    if (!resposta.ok) throw new Error(`Arquivo de cálculo indisponível: ${arquivo}`);
    python.FS.writeFile(`/mecanica/${arquivo}`, await resposta.text());
  }));
  python.runPython(`
import json
import sys
sys.path.insert(0, "/")
from mecanica.analisador import analisar_entrada

def analisar_no_navegador(entrada):
    try:
        return json.dumps(analisar_entrada(json.loads(entrada)), allow_nan=False)
    except (KeyError, TypeError, AttributeError):
        return json.dumps({"erro": "Preencha os campos com números válidos."})
    except (ValueError, ArithmeticError) as erro:
        mensagem = str(erro)
        if isinstance(erro, ArithmeticError) or mensagem.startswith("Out of range"):
            mensagem = "As entradas excedem a faixa numérica do cálculo."
        return json.dumps({"erro": mensagem})
`);
  return python.globals.get("analisar_no_navegador");
}

export async function calcularViga(entrada, signal) {
  inicializacao ??= iniciarPython().catch(() => {
    inicializacao = undefined;
    throw new Error("Não foi possível carregar o Python para os cálculos. Verifique a conexão e tente novamente.");
  });
  const analisar = await inicializacao;
  signal?.throwIfAborted();
  const resultado = JSON.parse(analisar(JSON.stringify(entrada)));
  if (resultado.erro) throw new Error(resultado.erro);
  return resultado;
}
