// Geometria de desenho em pixels. Os valores físicos vêm prontos do Python.
const LARGURA = 840;
const ESQUERDA = 64;
const DIREITA = 775;
const escalaX = comprimento => x => ESQUERDA + x / comprimento * (DIREITA - ESQUERDA);

const formato = new Intl.NumberFormat("pt-BR", { maximumSignificantDigits: 9 });
export const numero = valor => formato.format(valor || 0);
export const locais = lista => lista.map(({ inicio, fim, limites }) => {
  if (inicio === fim) {
    const lado = limites === "esquerda" || limites === "direita" ? ` (limite à ${limites})` : "";
    return `x = ${numero(inicio)} m${lado}`;
  }
  const sinal = limites === "interior" ? "<" : "≤";
  return `${numero(inicio)} ${sinal} x ${sinal} ${numero(fim)} m`;
}).join(" · ");

function linha(x1, y1, x2, y2, classe = "traco") {
  return `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" class="${classe}"/>`;
}

function texto(x, y, conteudo, classe = "", ancora = "middle") {
  return `<text x="${x}" y="${y}" text-anchor="${ancora}" class="texto-svg ${classe}">${conteudo}</text>`;
}

function hachura(id, cor) {
  return `<pattern id="${id}" patternUnits="userSpaceOnUse" width="6" height="6" patternTransform="rotate(42)">
    <path d="M0 0V6" stroke="${cor}" stroke-width="1.5" opacity=".58"/>
  </pattern>`;
}

function seta(x, inicio, fim, classe) {
  const direcao = Math.sign(fim - inicio);
  return linha(x, inicio, x, fim, classe) +
    `<path d="M${x - 4} ${fim - direcao * 7} L${x} ${fim} L${x + 4} ${fim - direcao * 7}"
      fill="none" class="${classe}" stroke-linejoin="round"/>`;
}

function cotaHorizontal(x1, x2, y, rotulo) {
  return linha(x1, y, x2, y, "eixo") + linha(x1 - 4, y + 4, x1 + 4, y - 4, "eixo") +
    linha(x2 - 4, y + 4, x2 + 4, y - 4, "eixo") + texto((x1 + x2) / 2, y - 5, rotulo, "suave");
}

function apoio(x, y, base, rolete) {
  const raio = (base - y) / 2;
  const simbolo = rolete
    ? `<circle cx="${x}" cy="${y + raio}" r="${raio}" class="traco apoio-svg"/>`
    : `<path d="M${x - 13} ${base} L${x - 5} ${y + 4}
        Q${x} ${y - 4} ${x + 5} ${y + 4} L${x + 13} ${base}Z" class="traco apoio-svg"/>
       <circle cx="${x}" cy="${y + 6}" r="2.5" class="traco"/>`;
  return `${simbolo}${linha(x - 18, base, x + 18, base)}
    <rect x="${x - 17}" y="${base + 1}" width="34" height="7" fill="url(#hachura-viga)"/>`;
}

function posicoes(entrada) {
  const { comprimento, apoio_a, apoio_b = comprimento, cargas, cargas_distribuidas = [] } = entrada;
  return [...new Set([0, apoio_a, apoio_b, comprimento, ...cargas.map(c => c.x),
    ...cargas_distribuidas.flatMap(c => [c.inicio, c.fim])])]
    .sort((a, b) => a - b);
}

function faixaDistribuida({ inicio, fim, intensidade, nome }, x, topo, base) {
  const esquerda = x(inicio);
  const direita = x(fim);
  const largura = direita - esquerda;
  const quantas = Math.max(1, Math.round(largura / 34));
  const rotulo = `${nome} = ${numero(intensidade)} kN/m`;
  const margem = Math.min(rotulo.length * 4.5 + 8, LARGURA / 2);
  const centro = Math.max(margem, Math.min(LARGURA - margem, (esquerda + direita) / 2));
  const setas = Array.from({ length: quantas }, (_, i) =>
    seta(esquerda + largura * (i + .5) / quantas, topo + 5, topo + 24, "distribuida-svg"),
  ).join("");
  return `<g class="faixa-distribuida"><title>${rotulo} · de ${numero(inicio)} a ${numero(fim)} m</title>
    ${linha(esquerda, topo + 5, esquerda, base, "auxiliar")}
    ${linha(direita, topo + 5, direita, base, "auxiliar")}
    ${linha(esquerda, topo + 5, direita, topo + 5, "distribuida-svg")}
    ${setas}${texto(centro, topo, rotulo, "distribuida")}</g>`;
}

export function desenharViga(svg, entrada, { reacoes }) {
  const { comprimento, apoio_a, apoio_b = comprimento, cargas, peso_proprio = 0, cargas_distribuidas = [] } = entrada;
  const x = escalaX(comprimento);
  const y = 93;
  const distribuidas = cargas_distribuidas.map((c, i) => ({ ...c, nome: `w${i + 1}` }));
  if (peso_proprio > 0) {
    distribuidas.unshift({ inicio: 0, fim: comprimento, intensidade: peso_proprio, nome: "Peso próprio" });
  }
  const deslocamento = distribuidas.length * 44;
  const faixasSvg = distribuidas.map((c, i) => faixaDistribuida(c, x, 20 + i * 44, y + deslocamento - 4)).join("");
  const baseApoios = y + 26;
  const a = x(apoio_a);
  const b = x(apoio_b);
  const termos = new Map();
  cargas.forEach((carga, i) => {
    const rotulos = termos.get(carga.x) ?? [];
    rotulos.push(`P${i + 1} = ${numero(carga.intensidade)} kN`);
    termos.set(carga.x, rotulos);
  });
  const vetores = [...termos.entries()].sort(([a], [b]) => a - b);
  const faixa = [-Infinity, -Infinity, -Infinity];
  const cargasSvg = vetores.map(([posicao, rotulos]) => {
    const centro = x(posicao);
    const rotulo = rotulos.length === 1 ? rotulos[0] : rotulos.map(r => r.split(" ")[0]).join(" + ");
    const largura = Math.min(rotulo.length * 9, LARGURA - 16);
    const tx = Math.max(largura / 2 + 8, Math.min(LARGURA - largura / 2 - 8, centro));
    const esquerda = tx - largura / 2;
    // Alterna alturas para manter as legendas legíveis quando as cargas se aproximam.
    const livre = faixa.findIndex(limite => esquerda > limite + 6);
    const linhaCarga = livre === -1 ? faixa.indexOf(Math.min(...faixa)) : livre;
    faixa[linhaCarga] = tx + largura / 2;
    const topo = 25 + linhaCarga * 19;
    return `<g><title>${rotulos.join(" · ")} em x = ${numero(posicao)} m</title>
      ${seta(centro, topo + 7, y - 4, "carga-svg")}
      ${texto(tx, topo, rotulo, "positivo")}</g>`;
  }).join("");

  const reacoesSvg = [[a, reacoes.ra, "Rᴀ", "end"], [b, reacoes.rb, "Rʙ", "end"]]
    .map(([centro, valor, nome, ancora], indice) => {
      const dy = indice === 0 ? 142 : 157;
      const tx = centro < 154 ? centro + 8 : centro - 9;
      const alinhamento = centro < 154 ? "start" : ancora;
      const y1 = baseApoios + 10;
      const y2 = dy + 6;
      return (valor > 0 ? seta(centro, y2, y1, "reacao-svg")
        : valor < 0 ? seta(centro, y1, y2, "reacao-svg") : "") +
        texto(tx, dy, `${nome} = ${numero(valor)} kN`, "info", alinhamento);
    }).join("");

  const guias = posicoes(entrada).map(p => linha(x(p), y + 8, x(p), 187, "auxiliar")).join("");
  const limites = [...new Set([0, Math.min(apoio_a, apoio_b), Math.max(apoio_a, apoio_b), comprimento])];
  const cotas = limites.slice(1).map((fim, i) => {
    const inicio = limites[i];
    const rotulo = `${numero(fim - inicio)} m`;
    return cotaHorizontal(x(inicio), x(fim), 176, rotulo);
  }).join("");
  const rotuloApoio = (centro, outro, nome) => centro < outro
    ? texto(centro - 24, 120, nome, "info", "end")
    : texto(centro + 24, 120, nome, "info", "start");

  svg.setAttribute("viewBox", `0 0 ${LARGURA} ${222 + deslocamento}`);
  svg.innerHTML = `<defs>${hachura("hachura-viga", "#5ce1e6")}</defs>
    ${faixasSvg}
    <g transform="translate(0 ${deslocamento})">
    ${guias}
    <path d="M${ESQUERDA} ${y} H${DIREITA} v8 H${ESQUERDA}Z" class="traco"/>
    <path d="M${ESQUERDA + 2} ${y + 3} H${DIREITA - 1}" class="esboco"/>
    ${apoio(a, y + 8, baseApoios, true)}${apoio(b, y + 8, baseApoios, false)}
    ${cargasSvg}${reacoesSvg}
    ${rotuloApoio(a, b, "A")}${rotuloApoio(b, a, "B")}
    ${cotas}
    ${cotaHorizontal(ESQUERDA, DIREITA, 201, `L = ${numero(comprimento)} m`)}
    ${texto(ESQUERDA, 218, "0", "suave")}${texto(DIREITA + 15, 218, "x (m)", "suave", "start")}
    </g>`;
}

export function desenharEsforco(svg, entrada, resultado, cortante) {
  const x = escalaX(entrada.comprimento);
  const origemY = cortante ? 87 : 83;
  const maximo = cortante ? resultado.v_max : resultado.m_max;
  const minimo = cortante ? resultado.v_min : resultado.m_min;
  const escala = Math.max(Math.abs(maximo.valor), Math.abs(minimo.valor)) || 1;
  const y = valor => origemY - (valor / escala) * 48;
  const id = cortante ? "v" : "m";
  const trechos = resultado.trechos;
  const segmentos = trechos.map(t => {
    const inicio = x(t.inicio);
    const fim = x(t.fim);
    if (cortante) return `L${inicio},${y(t.cortante)} L${fim},${y(t.cortante_fim ?? t.cortante)}`;
    const partida = `L${inicio},${y(t.momento_inicio)}`;
    const chegada = `${fim},${y(t.momento_fim)}`;
    if (!t.w) return `${partida} L${chegada}`;
    // A tangente inicial da Bézier tem inclinação dM/dx = V no começo do trecho.
    const controle = t.momento_inicio + (t.cortante / 2) * (t.fim - t.inicio);
    return `${partida} Q${(inicio + fim) / 2},${y(controle)} ${chegada}`;
  });
  const caminho = `M${ESQUERDA},${origemY} ${segmentos.join(" ")} L${DIREITA},${origemY}`;
  const marcadores = (extremo, classe, simbolo) => extremo.locais.map(local => {
    const px = x(local.inicio + (local.fim - local.inicio) / 2);
    const py = y(extremo.valor);
    const unidade = cortante ? "kN" : "kN·m";
    const rotulo = `${simbolo} ${numero(extremo.valor)}`;
    const tx = Math.max(75, Math.min(LARGURA - 85, px));
    return `<g><title>${simbolo} = ${numero(extremo.valor)} ${unidade} · ${locais([local]).replaceAll("<", "&lt;")}</title>
      ${local.inicio < local.fim ? linha(x(local.inicio), py, x(local.fim), py, `faixa-${classe}`) : ""}
      <circle cx="${px}" cy="${py}" r="4.5" class="ponto-${classe}"/>
      ${texto(tx, py + (extremo.valor < 0 ? 20 : -11), rotulo, classe === "maximo" ? "positivo" : "negativo")}
    </g>`;
  }).join("");

  const guias = posicoes(entrada).map(p => linha(x(p), 27, x(p), 148, "auxiliar")).join("");
  const zeros = cortante ? resultado.zeros_v.map(local =>
    `<g><title>V = 0 · ${locais([local]).replaceAll("<", "&lt;")}</title>
      ${local.inicio === local.fim
        ? `<circle cx="${x(local.inicio)}" cy="${origemY}" r="4" class="zero-cortante"/>`
        : linha(x(local.inicio), origemY, x(local.fim), origemY, "ciano")}</g>`
  ).join("") : "";
  const saltos = cortante ? resultado.saltos_v.map(p => {
    const px = x(p);
    return `<path d="M${px} ${origemY - 5} l5 5 -5 5 -5 -5z" class="ciano" style="fill:#0e2c4b">
      <title>Salto de sinal em x = ${numero(p)} m</title></path>`;
  }).join("") : "";
  const legendaMax = maximo.valor === minimo.valor ? "máx/mín" : "máx";
  const marcaMin = maximo.valor === minimo.valor ? "" : marcadores(minimo, "minimo", "mín");

  let anterior = ESQUERDA;
  const marcas = posicoes(entrada).map(p => {
    const px = x(p);
    if (p === 0 || p === entrada.comprimento || px - anterior < 56 || DIREITA - px < 56) return "";
    anterior = px;
    return texto(px, 168, numero(p), "suave");
  }).join("");

  svg.setAttribute("viewBox", `0 0 ${LARGURA} 178`);
  svg.innerHTML = `<defs>${hachura(`hachura-${id}`, cortante ? "#5ce1e6" : "#a6d7ff")}</defs>
    ${guias}
    ${linha(ESQUERDA, origemY, DIREITA + 19, origemY, "eixo")}
    ${linha(ESQUERDA, 21, ESQUERDA, 150, "eixo")}
    ${texto(ESQUERDA - 10, 29, cortante ? "V" : "M", "info", "end")}
    ${texto(ESQUERDA - 10, origemY + 4, "0", "suave", "end")}
    <path d="${caminho} Z" fill="url(#hachura-${id})"/>
    <path d="${caminho}" class="traco"/>
    ${marcadores(maximo, "maximo", legendaMax)}${marcaMin}
    ${zeros}${saltos}${marcas}
    ${texto(ESQUERDA, 168, "0", "suave")}
    ${texto(DIREITA, 168, numero(entrada.comprimento), "suave")}
    ${texto(DIREITA + 17, 168, "x (m)", "suave", "start")}`;
}

function corFlexao(tensao) {
  if (tensao > 0) return "flexao-tracao";
  if (tensao < 0) return "flexao-compressao";
  return "flexao-neutra";
}

function setaHorizontal(inicio, fim, y) {
  const sentido = Math.sign(fim - inicio);
  const ponta = Math.min(6, Math.abs(fim - inicio) / 2);
  const base = fim - sentido * ponta;
  return `${linha(inicio, y, fim, y, "vetor-flexao")}
    <path d="M${base} ${y - ponta * .65} L${fim} ${y} L${base} ${y + ponta * .65}" class="vetor-flexao"/>`;
}

export function desenharFlexaoLateral(svg, critica) {
  const flecha = 48 * Math.sign(critica.momento);
  const esquerda = 62;
  const direita = 358;
  const centro = (esquerda + direita) / 2;
  const ySuperior = 61;
  const yInferior = 105;
  const neutra = (ySuperior + yInferior) / 2;
  const fibras = critica.fibras.map((fibra, i) => {
    if (!fibra.tensao) return "";
    const y = i === 0 ? ySuperior : yInferior;
    const tracao = fibra.tensao > 0;
    const esquerdaExterna = esquerda - 34;
    const direitaExterna = direita + 34;
    const setas = tracao
      ? setaHorizontal(esquerda, esquerdaExterna, y) + setaHorizontal(direita, direitaExterna, y)
      : setaHorizontal(esquerdaExterna, esquerda, y) + setaHorizontal(direitaExterna, direita, y);
    return `<g class="${corFlexao(fibra.tensao)}">
      <path d="M${esquerda} ${y} Q${centro} ${y + flecha} ${direita} ${y}" class="vetor-flexao"/>
      ${setas}${texto(centro, i === 0 ? 21 : 152, tracao ? "Tração · alonga" : "Compressão · encurta", "rotulo-flexao")}
    </g>`;
  }).join("");

  svg.setAttribute("viewBox", "0 0 420 166");
  svg.setAttribute("aria-label", critica.momento === 0
    ? "Vista lateral com momento nulo e sem tração ou compressão por flexão."
    : `Vista lateral com concavidade para ${flecha > 0 ? "cima" : "baixo"}. Fibra superior em ${critica.fibras[0].tipo} e fibra inferior em ${critica.fibras[1].tipo}.`);
  svg.innerHTML = `<path d="M${esquerda} ${ySuperior} Q${centro} ${ySuperior + flecha} ${direita} ${ySuperior}
    L${direita} ${yInferior} Q${centro} ${yInferior + flecha} ${esquerda} ${yInferior}Z"
    fill="#153b5d" stroke="#b3cee3" stroke-width="1.5"/>
    <path d="M${esquerda} ${neutra} Q${centro} ${neutra + flecha} ${direita} ${neutra}" fill="none" class="auxiliar"/>
    ${fibras}`;
}

export function desenharSecao(svg, secao, critica) {
  const circular = secao.tipo === "circular";
  const largura = secao.a ?? secao.b ?? secao.d;
  const altura = secao.a ?? secao.h ?? secao.d;
  const escala = Math.max(largura, altura);
  const w = 126 * (largura / escala);
  const h = 126 * (altura / escala);
  const cx = 98;
  const cy = 111;
  const x1 = cx - w / 2;
  const y1 = cy - h / 2;
  const y2 = cy + h / 2;
  const contorno = circular
    ? `<circle cx="${cx}" cy="${cy}" r="${w / 2}" fill="url(#hachura-secao)" stroke="#ebf5ff" stroke-width="1.6"/>`
    : `<rect x="${x1}" y="${y1}" width="${w}" height="${h}" fill="url(#hachura-secao)" stroke="#ebf5ff" stroke-width="1.6"/>`;
  const dimensoes = circular ? `d = ${numero(largura)} mm`
    : secao.tipo === "quadrada" ? `a = ${numero(largura)} mm`
      : `${numero(largura)} × ${numero(altura)} mm`;
  const pontos = critica.fibras.map((fibra, i) => {
    const topo = i === 0;
    const y = topo ? y1 : y2;
    const rotuloY = topo ? 48 : 174;
    return `<g class="${corFlexao(fibra.tensao)}">
      <path d="M${cx} ${y} H162 L181 ${rotuloY}" fill="none" class="eixo"/>
      <circle cx="${cx}" cy="${y}" r="4.5" class="marca-flexao"/>
      ${texto(188, rotuloY + 5, topo ? "Topo · +c" : "Base · −c", "rotulo-flexao", "start")}
    </g>`;
  }).join("");

  svg.setAttribute("viewBox", "0 0 298 224");
  svg.innerHTML = `<defs>${hachura("hachura-secao", "#5ce1e6")}</defs>
    ${contorno}${linha(34, cy, 181, cy, "auxiliar")}
    ${seta(22, cy, 42, "reacao-svg")}${texto(22, 31, "y", "info")}
    ${pontos}${texto(184, cy + 5, "Linha neutra", "info", "start")}
    ${texto(cx, 212, dimensoes, "suave")}`;
}

function limiteEscalaTensao(magnitude) {
  if (magnitude === 0) return 1;
  const ordem = 10 ** Math.floor(Math.log10(magnitude));
  const limites = [1, 1.5, 2, 3, 5, 7.5, 10].map(fator => fator * ordem);
  return limites.find(limite => Number.isFinite(limite) && limite >= magnitude) ?? magnitude;
}

const tensaoDecimal = new Intl.NumberFormat("pt-BR", { maximumSignificantDigits: 4 });
const tensaoCientifica = new Intl.NumberFormat("pt-BR", { notation: "scientific", maximumSignificantDigits: 3 });

function rotularTensao(valor) {
  const modulo = Math.abs(valor);
  const formatoTensao = modulo >= 10000 || (modulo > 0 && modulo < .001) ? tensaoCientifica : tensaoDecimal;
  return formatoTensao.format(valor);
}

export function desenharPerfilFlexao(svg, critica) {
  const xZero = 149;
  const yZero = 111;
  const semieixo = 104;
  const limite = limiteEscalaTensao(critica.magnitude);
  const graduacoes = [-1, -.5, 0, .5, 1].map(fracao => {
    const x = xZero + fracao * semieixo;
    const guia = linha(x, 40, x, 181, fracao === 0 ? "eixo" : "auxiliar");
    const traco = linha(x, yZero - 3, x, yZero + 3, "eixo");
    const rotulo = Math.abs(fracao) === .5 ? "" : texto(x, 218, rotularTensao(fracao * limite), "suave graduacao-flexao");
    return `${guia}${traco}${rotulo}`;
  }).join("");
  const perfis = critica.fibras.map((fibra, i) => {
    if (!fibra.tensao) return "";
    const y = i === 0 ? 48 : 174;
    const largura = semieixo * (fibra.tensao / limite);
    const setas = [1, .65, .3].map(fator =>
      setaHorizontal(xZero, xZero + fator * largura, yZero + fator * (y - yZero)),
    ).join("");
    const tipo = fibra.tensao > 0 ? "Tração" : "Compressão";
    return `<g class="${corFlexao(fibra.tensao)}">
      <path d="M${xZero} ${yZero} V${y} H${xZero + largura}Z" class="area-flexao"/>
      ${setas}${texto(xZero, i === 0 ? 28 : 197,
        `${tipo} · ${rotularTensao(fibra.tensao)} MPa`, "rotulo-flexao")}
    </g>`;
  }).join("");

  svg.setAttribute("viewBox", "0 0 298 224");
  svg.setAttribute("aria-label", `Distribuição de tensão normal. No topo, ${numero(critica.fibras[0].tensao)} MPa. Na linha neutra, zero. Na base, ${numero(critica.fibras[1].tensao)} MPa.`);
  svg.innerHTML = `${linha(29, yZero, 269, yZero, "eixo")}
    ${graduacoes}
    ${perfis}
    <circle cx="${xZero}" cy="${yZero}" r="3.5" class="marca-flexao flexao-neutra"/>
    ${texto(284, yZero - 8, "σ (MPa)", "info graduacao-flexao", "end")}`;
}
