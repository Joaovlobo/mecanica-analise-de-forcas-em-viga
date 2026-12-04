"""Formata os resultados para o painel Passo a passo dos cálculos.

As fórmulas abaixo mostram as substituições numéricas. Os valores
de esforço e tensão são recebidos do motor de cálculo.
"""


def formatar_numero(valor):
    """Mostra um número arredondado para leitura, com vírgula decimal."""
    return f"{valor or 0:.8g}".replace(".", ",")


def descrever_locais(locais):
    """Descreve posições em m e intervalos com V ou M constante."""
    rotulos = []
    for local in locais:
        inicio = formatar_numero(local["inicio"])
        fim = formatar_numero(local["fim"])
        limites = local["limites"]
        # Num ponto de salto, indicamos de qual lado veio o valor. Num patamar,
        # usamos < quando o valor vale só no interior do intervalo.
        if local["inicio"] == local["fim"]:
            lado = f" (limite à {limites})" if limites in ("esquerda", "direita") else ""
            rotulos.append(f"x = {inicio} m{lado}")
        else:
            sinal = "<" if limites == "interior" else "≤"
            rotulos.append(f"{inicio} {sinal} x {sinal} {fim} m")
    return " · ".join(rotulos)


def _linhas_equilibrio(viga, reacoes, cargas_equivalentes):
    reacao_a = formatar_numero(reacoes["ra"])
    reacao_b = formatar_numero(reacoes["rb"])
    apoio_a = formatar_numero(viga["apoio_a"])
    apoio_b = formatar_numero(viga["apoio_b"])
    distribuidas = viga["cargas_distribuidas"]

    # Montamos os termos de cada equação como na resolução no papel.
    # A soma de forças usa só P. As somas de momentos usam P vezes o braço com sinal.
    termos_das_cargas = []
    termos_em_a = []
    termos_em_b = []
    for carga in cargas_equivalentes:
        intensidade = formatar_numero(carga["intensidade"])
        posicao = formatar_numero(carga["x"])
        termos_das_cargas.append(intensidade)
        termos_em_a.append(f"{intensidade}·({posicao} − {apoio_a})")
        termos_em_b.append(f"{intensidade}·({apoio_b} − {posicao})")
    soma_cargas = " + ".join(termos_das_cargas) or "0"
    momentos_para_reacao_b = " + ".join(termos_em_a) or "0"
    momentos_para_reacao_a = " + ".join(termos_em_b) or "0"

    equilibrio = [
        "Considere as forças para cima e os momentos anti-horários positivos.",
        "ΣFₓ = 0 ⇒ Bₓ = 0 kN",
    ]
    if distribuidas:
        equilibrio.append(
            "No equilíbrio global, cada carga uniforme equivale a P = w·(fim − início) no centro do trecho."
        )
        # A lista tem primeiro as cargas pontuais e depois as resultantes das faixas,
        # na mesma ordem em que as faixas aparecem na viga.
        equivalentes_distribuidas = cargas_equivalentes[len(viga["cargas_concentradas"]):]
        for carga, equivalente in zip(distribuidas, equivalentes_distribuidas):
            intensidade = formatar_numero(carga["intensidade"])
            inicio = formatar_numero(carga["inicio"])
            fim = formatar_numero(carga["fim"])
            equilibrio.append(
                f"{carga['nome']} · P = {intensidade}·({fim} − {inicio}) "
                f"= {formatar_numero(equivalente['intensidade'])} kN em x = {formatar_numero(equivalente['x'])} m."
            )
    # Depois de mostrar como cada reação saiu da soma de momentos, substituímos
    # as duas na soma de forças verticais para apresentar a conferência do equilíbrio.
    equilibrio.extend([
        "ΣM_A = R_B·(x_B − x_A) − Σ[Pᵢ·(xᵢ − x_A)] = 0",
        f"R_B = ({momentos_para_reacao_b}) / ({apoio_b} − {apoio_a}) = {reacao_b} kN",
        "ΣM_B = R_A·(x_A − x_B) − Σ[Pᵢ·(xᵢ − x_B)] = 0",
        f"R_A = ({momentos_para_reacao_a}) / ({apoio_b} − {apoio_a}) = {reacao_a} kN",
        f"ΣFᵧ = R_A + R_B − ΣPᵢ = ({reacao_a}) + ({reacao_b}) − ({soma_cargas}) = 0",
    ])
    if reacoes["ra"] < 0:
        equilibrio.append("R_A tem sinal negativo e aponta para baixo no rolete idealizado.")
    if reacoes["rb"] < 0:
        equilibrio.append("R_B tem sinal negativo e aponta para baixo no pino.")
    return equilibrio


def _linhas_cortes(viga, trechos):
    cortes = [
        "V positivo aponta para baixo na face direita do corte e M positivo é côncavo para cima.",
        "V = ΣFᵧ à esquerda ou −ΣFᵧ à direita. No corte, some apenas a parte da carga que atua no lado isolado.",
    ]
    if viga["cargas_distribuidas"]:
        cortes.append("Com s = x − início do trecho, V(x) = V₀ − w·s e M(x) = M₀ + V₀·s − w·s²/2.")
    for trecho in trechos:
        inicio = formatar_numero(trecho["inicio"])
        fim = formatar_numero(trecho["fim"])
        # A distância usada nas fórmulas começa em zero no início de cada trecho.
        # Sem w, V fica constante e M varia com inclinação igual a V.
        distancia_desde_inicio = f"(x − {inicio})"
        expressao_v = formatar_numero(trecho["cortante"])
        expressao_m = f"{formatar_numero(trecho['momento_inicio'])} + ({expressao_v})·{distancia_desde_inicio}"
        if trecho["w"] > 0:
            intensidade = formatar_numero(trecho["w"])
            expressao_v += f" − {intensidade}·{distancia_desde_inicio}"
            expressao_m += f" − {intensidade}·{distancia_desde_inicio}²/2"
        cortes.append(
            f"{inicio} < x < {fim} m → "
            f"V(x) = {expressao_v} kN · M(x) = {expressao_m} kN·m"
        )
    return cortes


def _linhas_extremos(resultado):
    extremos = ["Nos trechos, dM/dx = V e dV/dx = −w. Nos saltos, leia V pelos limites laterais."]
    for nome, extremo, unidade in (
        ("Vₘₐₓ", resultado['v_max'], "kN"),
        ("Vₘᵢₙ", resultado['v_min'], "kN"),
        ("Mₘₐₓ", resultado['m_max'], "kN·m"),
        ("Mₘᵢₙ", resultado['m_min'], "kN·m"),
    ):
        extremos.append(
            f"{nome} = {formatar_numero(extremo['valor'])} {unidade} em {descrever_locais(extremo['locais'])}."
        )
    if resultado['zeros_v']:
        extremos.append(f"V = 0 em {descrever_locais(resultado['zeros_v'])}.")
        extremos.append(
            "M é constante nos intervalos com V = 0. Se V muda de sinal continuamente, há um extremo de M no zero."
        )
    if resultado['saltos_v']:
        saltos = ", ".join(formatar_numero(x) for x in resultado['saltos_v'])
        extremos.append(f"V troca de sinal por salto em x = {saltos} m.")
    return extremos


def _linhas_geometria(dimensoes_secao, propriedades_secao):
    # Escolhemos como escrever as fórmulas de I e c para cada formato.
    # Os resultados numéricos já vieram do cálculo das propriedades da seção.
    if dimensoes_secao["tipo"] == "quadrada":
        lado = formatar_numero(dimensoes_secao["a"])
        formula_inercia = f"a⁴/12 = {lado}⁴/12"
        formula_distancia = f"a/2 = {lado}/2"
    elif dimensoes_secao["tipo"] == "retangular":
        base = formatar_numero(dimensoes_secao["b"])
        altura = formatar_numero(dimensoes_secao["h"])
        formula_inercia = f"bh³/12 = {base}·{altura}³/12"
        formula_distancia = f"h/2 = {altura}/2"
    else:
        diametro = formatar_numero(dimensoes_secao["d"])
        formula_inercia = f"πd⁴/64 = π·{diametro}⁴/64"
        formula_distancia = f"d/2 = {diametro}/2"

    area = formatar_numero(propriedades_secao["area"])
    centroide_x = formatar_numero(propriedades_secao["centroide_x"])
    centroide_y = formatar_numero(propriedades_secao["centroide_y"])
    inercia = formatar_numero(propriedades_secao["inercia"])
    distancia = formatar_numero(propriedades_secao["c"])
    return [
        f"A = {area} mm² · Centroide = ({centroide_x}, {centroide_y}) mm",
        f"I = {formula_inercia} = {inercia} mm⁴",
        f"c = {formula_distancia} = {distancia} mm",
    ]


def _linhas_flexao(resultado):
    propriedades_secao = resultado["secao"]
    inercia = formatar_numero(propriedades_secao["inercia"])
    distancia = formatar_numero(propriedades_secao["c"])
    flexao = ["σ(y) = −My/I, com y positivo acima da LN. 1 kN·m = 10⁶ N·mm e 1 N/mm² = 1 MPa."]
    for critica in resultado["tensoes"]:
        # Primeiro mostramos o módulo da tensão máxima. Depois, mostramos os sinais
        # no topo e na base para identificar onde há tração e compressão.
        momento = formatar_numero(critica["momento"])
        flexao.append(
            f"Em {descrever_locais(critica['locais'])}, M = {momento} kN·m "
            f"⇒ |σ|ₘₐₓ = |{momento}|·10⁶·{distancia}/{inercia} "
            f"= {formatar_numero(critica['magnitude'])} MPa."
        )
        flexao.extend(
            f"Fibra {fibra['nome']} (y = {formatar_numero(fibra['y'])} mm) "
            f"· σ = {formatar_numero(fibra['tensao'])} MPa ({fibra['tipo']})."
            for fibra in critica["fibras"]
        )
    return flexao


def montar_passos(viga, dimensoes_secao, cargas_equivalentes, resultado):
    """Monta o passo a passo na mesma ordem usada na resolução em aula."""
    return [
        {"titulo": "Equilíbrio da viga", "linhas": _linhas_equilibrio(viga, resultado["reacoes"], cargas_equivalentes)},
        {"titulo": "Método das seções", "linhas": _linhas_cortes(viga, resultado["trechos"])},
        {"titulo": "Extremos e cortante nula", "linhas": _linhas_extremos(resultado)},
        {"titulo": "Propriedades da seção", "linhas": _linhas_geometria(dimensoes_secao, resultado["secao"])},
        {"titulo": "Tensão normal de flexão", "linhas": _linhas_flexao(resultado)},
    ]
