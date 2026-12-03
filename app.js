import { calcularViga } from "./calculo.js";
import {
  desenharEsforco, desenharFlexaoLateral, desenharPerfilFlexao, desenharSecao, desenharViga, locais, numero,
} from "./desenho.js";

const obter = id => document.getElementById(id);
const formulario = obter("entradas");
const configuracao = obter("configuracao");
const comprimento = obter("comprimento");
const apoioA = obter("apoio-a");
const apoioB = obter("apoio-b");
const pesoProprio = obter("peso-proprio");
const concentradas = { lista: obter("cargas"), botao: obter("adicionar"), modelo: obter("modelo-carga"), prefixo: "P" };
const distribuidas = {
  lista: obter("distribuidas"), botao: obter("adicionar-distribuida"), modelo: obter("modelo-distribuida"), prefixo: "w",
};
const tipoSecao = obter("tipo-secao");
const dimensoes = obter("dimensoes");
const casoCritico = obter("caso-critico");
const botoes = [...document.querySelectorAll("[data-preset]")];
const nomes = { quadrada: "Quadrada", retangular: "Retangular", circular: "Circular maciça" };
const camposSecao = {
  quadrada: [["a", "Lado a", 100]],
  retangular: [["b", "Base b", 80], ["h", "Altura h", 120]],
  circular: [["d", "Diâmetro d", 120]],
};
const medidas = {};
let exercicios = [];
let controlador;
let temporizador;
let ativo;

function avisar(mensagem, erro = false) {
  const status = obter("status");
  status.textContent = mensagem;
  status.classList.toggle("erro", erro);
  document.querySelector(".resultados").classList.toggle("desatualizados", erro);
}

function atualizarRotulos({ lista, prefixo }) {
  [...lista.children].forEach((linha, i) => {
    const nome = `${prefixo}${i + 1}`;
    linha.querySelector("strong").textContent = nome;
    linha.querySelector("button").setAttribute("aria-label", `Remover carga ${nome}`);
    for (const campo of linha.querySelectorAll("input")) {
      campo.setAttribute("aria-label", `${campo.dataset.rotulo} de ${nome} em ${campo.nextElementSibling.textContent}`);
    }
  });
}

function adicionarCarga(tipo, dados) {
  const linha = tipo.modelo.content.firstElementChild.cloneNode(true);
  for (const campo of linha.querySelectorAll("input")) campo.value = dados[campo.name];
  tipo.lista.append(linha);
  atualizarRotulos(tipo);
  return linha;
}

function lerCargas({ lista }) {
  return [...lista.children].map(linha => Object.fromEntries(
    [...linha.querySelectorAll("input")].map(campo => [campo.name, campo.valueAsNumber]),
  ));
}

function mostrarDimensoes() {
  dimensoes.replaceChildren();
  for (const [id, rotulo, valorPadrao] of camposSecao[tipoSecao.value]) {
    const label = document.createElement("label");
    label.textContent = rotulo;
    const campo = document.createElement("span");
    campo.className = "campo";
    const input = document.createElement("input");
    Object.assign(input, { type: "number", step: "any", required: true, name: id });
    input.value = medidas[id] ?? valorPadrao;
    const unidade = document.createElement("span");
    unidade.textContent = "mm";
    campo.append(input, unidade);
    label.append(campo);
    dimensoes.append(label);
  }
}

function sincronizarApoios() {
  const modo = configuracao.value;
  apoioB.readOnly = modo !== "livre";
  if (modo === "esquerda") apoioB.value = comprimento.value;
  if (modo === "direita") apoioB.value = "0";
  const ajuda = {
    esquerda: "O pino B fica em x = L. Posicione o rolete A no interior da viga.",
    direita: "O pino B fica em x = 0. Posicione o rolete A no interior da viga.",
    livre: "Escolha uma posição entre 0 e L para cada apoio. As posições devem ser distintas.",
  };
  obter("ajuda-apoios").textContent = ajuda[modo];
}

function validarGeometria() {
  const l = comprimento.valueAsNumber;
  const a = apoioA.valueAsNumber;
  const b = apoioB.valueAsNumber;
  let mensagem = "";
  let invalidos = [];
  if (!(l > 0)) {
    mensagem = "O comprimento L deve ser maior que zero.";
    invalidos = [comprimento];
  } else if (!(0 <= a && a <= l)) {
    mensagem = "Informe uma posição para o rolete A entre 0 e L.";
    invalidos = [apoioA];
  } else if (!(0 <= b && b <= l)) {
    mensagem = "Informe uma posição para o pino B entre 0 e L.";
    invalidos = [apoioB];
  } else if (a === b) {
    mensagem = "O rolete A e o pino B devem ficar em posições distintas.";
    invalidos = apoioB.readOnly ? [apoioA] : [apoioA, apoioB];
  } else if (apoioB.readOnly && (a === 0 || a === l)) {
    mensagem = "No modo balanço, o rolete A deve ficar no interior da viga (0 < x_A < L).";
    invalidos = [apoioA];
  }

  for (const campo of [comprimento, apoioA, apoioB]) {
    if (invalidos.includes(campo)) campo.setAttribute("aria-invalid", "true");
    else campo.removeAttribute("aria-invalid");
  }
  const erro = obter("erro-apoios");
  erro.textContent = mensagem;
  erro.hidden = !mensagem;
  if (mensagem) throw new Error(mensagem);
}

function entradaAtual() {
  validarGeometria();
  const cargasDistribuidas = lerCargas(distribuidas);
  validarDistribuidas(cargasDistribuidas);
  if (!formulario.checkValidity()) throw new Error("Preencha todos os campos com valores numéricos.");
  return {
    configuracao: configuracao.value,
    comprimento: comprimento.valueAsNumber,
    apoio_a: apoioA.valueAsNumber,
    apoio_b: apoioB.valueAsNumber,
    cargas: lerCargas(concentradas),
    peso_proprio: pesoProprio.valueAsNumber,
    cargas_distribuidas: cargasDistribuidas,
    secao: {
      tipo: tipoSecao.value,
      ...Object.fromEntries([...dimensoes.querySelectorAll("input")].map(input => [input.name, input.valueAsNumber])),
    },
  };
}

function validarDistribuidas(cargas) {
  const l = comprimento.valueAsNumber;
  let mensagem = "";
  pesoProprio.removeAttribute("aria-invalid");
  if (!(pesoProprio.valueAsNumber >= 0)) {
    mensagem = "Informe um peso próprio maior ou igual a zero em kN/m.";
    pesoProprio.setAttribute("aria-invalid", "true");
  }
  cargas.forEach(({ inicio, fim, intensidade }, i) => {
    const linha = distribuidas.lista.children[i];
    const faixaInvalida = !(0 <= inicio && inicio < fim && fim <= l);
    const intensidadeInvalida = !(intensidade > 0);
    for (const campo of linha.querySelectorAll("input")) {
      const invalido = campo.name === "intensidade" ? intensidadeInvalida : faixaInvalida;
      if (invalido) campo.setAttribute("aria-invalid", "true");
      else campo.removeAttribute("aria-invalid");
    }
    if (faixaInvalida) mensagem ||= `Em w${i + 1}, use 0 ≤ início < fim ≤ L.`;
    else if (intensidadeInvalida) mensagem ||= `Em w${i + 1}, informe uma intensidade maior que zero.`;
  });
  const erro = obter("erro-distribuidas");
  erro.textContent = mensagem;
  erro.hidden = !mensagem;
  if (mensagem) throw new Error(mensagem);
}

function item(rotulo, valor, local = "", classe = "") {
  const bloco = document.createElement("div");
  const termo = document.createElement("dt");
  const descricao = document.createElement("dd");
  const destaque = document.createElement("span");
  termo.textContent = rotulo;
  destaque.textContent = valor;
  destaque.className = `valor ${classe}`;
  descricao.append(destaque);
  if (local) {
    const posicao = document.createElement("span");
    posicao.className = "local";
    posicao.textContent = local;
    descricao.append(posicao);
  }
  bloco.append(termo, descricao);
  return bloco;
}

function mostrarSecao() {
  const { entrada, resultado } = ativo;
  const critica = resultado.tensoes[Number(casoCritico.value)];
  const { inercia, c } = resultado.secao;
  desenharFlexaoLateral(obter("flexao-lateral"), critica);
  desenharSecao(obter("secao"), entrada.secao, critica);
  desenharPerfilFlexao(obter("perfil-flexao"), critica);
  let efeito = "O momento é nulo nesta seção, então a tensão de flexão é zero em toda a altura.";
  if (critica.momento > 0) {
    efeito = "O momento positivo produz concavidade para cima. A parte de cima encurta e a de baixo alonga.";
  } else if (critica.momento < 0) {
    efeito = "O momento negativo produz concavidade para baixo. A parte de cima alonga e a de baixo encurta.";
  }
  obter("efeito-flexao").textContent = efeito;
  obter("fibras").replaceChildren(
    item("Seção em análise", `${numero(critica.momento)} kN·m`, locais(critica.locais)),
    ...critica.fibras.map((fibra, i) => item(
      i === 0 ? "Fibra superior · topo" : "Fibra inferior · base", `${numero(fibra.tensao)} MPa`,
      `${fibra.tipo} · y = ${numero(fibra.y)} mm`,
      fibra.tensao > 0 ? "maximo" : fibra.tensao < 0 ? "minimo" : "",
    )),
    item("Inércia da seção", `${numero(inercia)} mm⁴`, `c = ${numero(c)} mm da linha neutra`),
  );
}

function mostrarPassos(passos) {
  obter("passos").replaceChildren(...passos.map(({ titulo, linhas }) => {
    const secao = document.createElement("section");
    const heading = document.createElement("h3");
    const lista = document.createElement("ul");
    heading.textContent = titulo;
    for (const linha of linhas) {
      const li = document.createElement("li");
      li.textContent = linha;
      lista.append(li);
    }
    secao.append(heading, lista);
    return secao;
  }));
}

function mostrarResultados(entrada, resultado) {
  ativo = { entrada, resultado };
  const { reacoes, tensoes } = resultado;
  const { tipo, ...dimensoesSecao } = entrada.secao;
  const cotas = Object.entries(dimensoesSecao).map(([letra, valor]) => `${letra} = ${numero(valor)} mm`);
  obter("titulo-carimbo").textContent = configuracao.selectedOptions[0].textContent;
  obter("secao-ativa").textContent = `${nomes[tipo]} · ${cotas.join(" · ")}`;

  const reacao = (apoio, valor) => item(
    apoio, `${numero(valor)} kN`, valor > 0 ? "↑ Para cima" : valor < 0 ? "↓ Para baixo" : "Reação nula",
  );
  const resumoTensao = item(
    "Tensão máxima |σ|", `${numero(tensoes[0].magnitude)} MPa`,
    tensoes.length === 1 && tensoes[0].magnitude > 0
      ? `${locais(tensoes[0].locais)} · ${tensoes[0].fibras.find(f => f.tipo === "tração").nome} em tração`
      : tensoes.map(t => locais(t.locais)).join(" · "),
  );
  resumoTensao.classList.add("destaque");
  obter("resumo").replaceChildren(
    reacao("Rᴀ · Rolete", reacoes.ra), reacao("Rʙ · Pino", reacoes.rb), resumoTensao,
  );
  const extremos = [
    ["Cortante máxima", resultado.v_max, "kN", "maximo", "V máx"],
    ["Cortante mínima", resultado.v_min, "kN", "minimo", "V mín"],
    ["Momento máximo", resultado.m_max, "kN·m", "maximo", "M máx"],
    ["Momento mínimo", resultado.m_min, "kN·m", "minimo", "M mín"],
  ];
  obter("extremos").replaceChildren(...extremos.map(([nome, extremo, unidade, classe]) => item(
    nome, `${numero(extremo.valor)} ${unidade}`, locais(extremo.locais), classe,
  )));
  obter("resumo-esforcos").replaceChildren(...extremos.map(([, extremo, unidade, classe, simbolo]) =>
    item(simbolo, `${numero(extremo.valor)} ${unidade}`, "", classe),
  ));

  const zeros = obter("zeros");
  zeros.textContent = resultado.zeros_v.length
    ? `V = 0 em ${locais(resultado.zeros_v)}.`
    : "A cortante é diferente de zero no interior dos trechos.";
  if (resultado.zeros_v.some(local => local.inicio < local.fim)) {
    zeros.append(" M é constante nos intervalos com V = 0.");
  }
  if (resultado.saltos_v.length) {
    const saltos = resultado.saltos_v.map(numero).join(" · ");
    zeros.append(` ◇ Saltos de sinal em x = ${saltos} m.`);
  }

  desenharViga(obter("viga"), entrada, resultado);
  desenharEsforco(obter("cortante"), entrada, resultado, true);
  desenharEsforco(obter("momento"), entrada, resultado, false);
  casoCritico.replaceChildren(...tensoes.map((t, i) => new Option(locais(t.locais), i)));
  obter("seletor-critico").hidden = tensoes.length === 1;
  mostrarSecao();
  mostrarPassos(resultado.passos);
}

async function recalcular(entrada) {
  const atual = new AbortController();
  controlador = atual;
  try {
    const resultado = await calcularViga(entrada, atual.signal);
    if (atual.signal.aborted) return;
    const temCargaDistribuida = entrada.peso_proprio > 0 || entrada.cargas_distribuidas.length > 0;
    if (temCargaDistribuida && !resultado.trechos.some(trecho => trecho.w > 0)) {
      throw new Error("O servidor devolveu um cálculo sem as cargas distribuídas. Reinicie com uv run server.py.");
    }
    mostrarResultados(entrada, resultado);
    avisar("Resultados atualizados.");
  } catch (erro) {
    if (atual.signal.aborted) return;
    const mensagem = erro instanceof TypeError ? "Conexão com o servidor local indisponível." : erro.message;
    avisarErro(mensagem);
  }
}

function avisarErro(mensagem) {
  avisar(ativo ? `${mensagem} A prancha exibe o último cálculo válido.` : mensagem, true);
}

function agendar(imediato = false) {
  controlador?.abort();
  clearTimeout(temporizador);
  sincronizarApoios();
  let entrada;
  try {
    entrada = entradaAtual();
  } catch (erro) {
    avisarErro(erro.message);
    return;
  }
  if (imediato) recalcular(entrada);
  else {
    avisar("Atualizando resultados…");
    temporizador = setTimeout(() => recalcular(entrada), 160);
  }
}

function desmarcarPresets() {
  botoes.forEach(botao => botao.setAttribute("aria-pressed", "false"));
}

function selecionarPreset(indice) {
  const exercicio = exercicios[indice];
  const { apoio_a, apoio_b, cargas: dadosCargas = [], secao, peso_proprio = 0, cargas_distribuidas = [] } = exercicio;
  configuracao.value = exercicio.configuracao ?? "esquerda";
  comprimento.value = exercicio.comprimento;
  apoioA.value = apoio_a;
  apoioB.value = apoio_b ?? "";
  pesoProprio.value = peso_proprio;
  tipoSecao.value = secao.tipo;
  for (const [id] of camposSecao[secao.tipo]) medidas[id] = secao[id];
  mostrarDimensoes();
  concentradas.lista.replaceChildren();
  distribuidas.lista.replaceChildren();
  dadosCargas.forEach(carga => adicionarCarga(concentradas, carga));
  cargas_distribuidas.forEach(carga => adicionarCarga(distribuidas, carga));
  botoes.forEach((botao, i) => botao.setAttribute("aria-pressed", String(indice === i)));
  agendar(true);
}

botoes.forEach((botao, i) => botao.addEventListener("click", () => selecionarPreset(i)));
formulario.addEventListener("submit", evento => evento.preventDefault());
formulario.addEventListener("input", evento => {
  if (evento.target === tipoSecao) mostrarDimensoes();
  if (dimensoes.contains(evento.target)) medidas[evento.target.name] = evento.target.value;
  desmarcarPresets();
  agendar();
});
for (const tipo of [concentradas, distribuidas]) {
  tipo.botao.addEventListener("click", () => {
    const dados = tipo === concentradas
      ? { x: 0, intensidade: 1 }
      : { inicio: 0, fim: comprimento.valueAsNumber || 1, intensidade: 1 };
    adicionarCarga(tipo, dados).querySelector("input").focus();
    desmarcarPresets();
    agendar();
  });
  tipo.lista.addEventListener("click", evento => {
    const botao = evento.target.closest(".remover");
    if (!botao) return;
    const linha = botao.closest(".carga");
    const proxima = linha.nextElementSibling ?? linha.previousElementSibling;
    linha.remove();
    (proxima?.querySelector(".remover") ?? tipo.botao).focus();
    atualizarRotulos(tipo);
    desmarcarPresets();
    agendar();
  });
}
casoCritico.addEventListener("change", mostrarSecao);

const abasRevisao = [...document.querySelectorAll(".revisao-abas [role='tab']")];
function selecionarEtapaRevisao(selecionada) {
  for (const aba of abasRevisao) {
    const ativa = aba === selecionada;
    aba.setAttribute("aria-selected", String(ativa));
    aba.tabIndex = ativa ? 0 : -1;
    obter(aba.getAttribute("aria-controls")).hidden = !ativa;
  }
}

abasRevisao.forEach((aba, indice) => {
  aba.addEventListener("click", () => selecionarEtapaRevisao(aba));
  aba.addEventListener("keydown", evento => {
    const ultima = abasRevisao.length - 1;
    let proxima;
    switch (evento.key) {
      case "ArrowLeft": proxima = indice === 0 ? ultima : indice - 1; break;
      case "ArrowRight": proxima = indice === ultima ? 0 : indice + 1; break;
      case "Home": proxima = 0; break;
      case "End": proxima = ultima; break;
      default: return;
    }
    evento.preventDefault();
    selecionarEtapaRevisao(abasRevisao[proxima]);
    abasRevisao[proxima].focus();
  });
});

for (const botao of document.querySelectorAll("[data-alternar-revisao]")) {
  const demonstracao = botao.closest("[data-demonstracao]");
  const visual = obter(botao.getAttribute("aria-controls"));
  const descricaoInicial = visual.getAttribute("aria-label");
  botao.addEventListener("click", () => {
    const alternativo = botao.getAttribute("aria-pressed") === "false";
    const quadroAtivo = alternativo ? "alternativo" : "inicial";
    botao.setAttribute("aria-pressed", String(alternativo));
    for (const quadro of demonstracao.querySelectorAll("[data-quadro]")) {
      quadro.toggleAttribute("hidden", quadro.dataset.quadro !== quadroAtivo);
    }
    visual.setAttribute("aria-label", alternativo ? botao.dataset.descricaoAlternativa : descricaoInicial);
  });
}

try {
  const resposta = await fetch("exercicios.json");
  if (!resposta.ok) throw new Error("Exercícios indisponíveis.");
  exercicios = await resposta.json();
  selecionarPreset(0);
} catch {
  botoes.forEach(botao => { botao.disabled = true; });
  mostrarDimensoes();
  avisar("Não foi possível carregar os exercícios iniciais. Preencha os dados da viga.", true);
}
