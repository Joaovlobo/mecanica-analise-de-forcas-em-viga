"""Equilíbrio da viga e método das seções.

As posições estão em m, as forças em kN, as cargas distribuídas em kN/m
e os momentos em kN·m. O eixo x cresce da esquerda para a direita.
Usamos fsum para somar parcelas com menor erro de arredondamento.
"""

from math import fsum, isclose, isfinite


def _carga_concentrada(posicao, intensidade):
    """Valida uma força vertical para baixo, informada como magnitude positiva."""
    if not isfinite(posicao):
        raise ValueError("Informe uma posição válida para cada carga.")
    if not isfinite(intensidade) or intensidade <= 0:
        raise ValueError("A intensidade de cada carga deve ser maior que zero.")
    return {"x": posicao, "intensidade": intensidade}


def _carga_distribuida(inicio, fim, intensidade):
    """Valida a faixa e a intensidade constante de um carregamento retangular."""
    if not (isfinite(inicio) and isfinite(fim) and 0 <= inicio < fim):
        raise ValueError("A carga distribuída deve ter posições com 0 ≤ início < fim ≤ L.")
    if not isfinite(intensidade) or intensidade <= 0:
        raise ValueError("A intensidade w da carga distribuída deve ser maior que zero.")
    return {"inicio": inicio, "fim": fim, "intensidade": intensidade}


def _posicao_pino(dados, comprimento, apoio_a):
    """Resolve a posição de B e confere as condições de contorno."""
    apoio_b = dados.get("apoio_b")
    modo = dados.get("configuracao")
    if modo is None:
        modo = "esquerda" if apoio_b is None else "livre"
    if modo not in ("esquerda", "direita", "livre"):
        raise ValueError("Escolha uma configuração de apoios válida.")
    if modo == "livre" and apoio_b is None:
        raise ValueError("Informe a posição do pino B no modo posições livres.")
    if apoio_b is None:
        apoio_b = 0.0 if modo == "direita" else comprimento

    if not 0 <= apoio_a <= comprimento:
        raise ValueError("O rolete A deve ficar entre 0 e L.")
    if not 0 <= apoio_b <= comprimento:
        raise ValueError("O pino B deve ficar entre 0 e L.")
    if apoio_a == apoio_b:
        raise ValueError("O rolete A e o pino B devem ficar em posições distintas.")
    if modo != "livre" and not 0 < apoio_a < comprimento:
        raise ValueError("No modo balanço, o rolete A deve ficar no interior da viga (0 < x_A < L).")
    if modo == "esquerda" and apoio_b != comprimento:
        raise ValueError("No balanço à esquerda, o pino B deve ficar em x = L.")
    if modo == "direita" and apoio_b != 0:
        raise ValueError("No balanço à direita, o pino B deve ficar em x = 0.")
    return apoio_b


def preparar_viga(dados):
    """Valida a entrada e organiza a geometria e os carregamentos em um dicionário."""
    cargas_concentradas = []
    for carga in dados.get("cargas", ()):
        cargas_concentradas.append(_carga_concentrada(carga["x"], carga["intensidade"]))

    cargas_distribuidas = []
    for numero, carga in enumerate(dados.get("cargas_distribuidas", ()), 1):
        faixa = _carga_distribuida(**carga)
        faixa["nome"] = f"w{numero}"
        cargas_distribuidas.append(faixa)

    comprimento = dados["comprimento"]
    apoio_a = dados["apoio_a"]
    if not isfinite(comprimento) or comprimento <= 0:
        raise ValueError("O comprimento L deve ser maior que zero.")
    apoio_b = _posicao_pino(dados, comprimento, apoio_a)

    for numero, carga in enumerate(cargas_concentradas, 1):
        if not 0 <= carga["x"] <= comprimento:
            raise ValueError(f"A carga P{numero} deve ficar entre 0 e L.")
    peso_proprio = dados.get("peso_proprio", 0.0)
    if not isfinite(peso_proprio) or peso_proprio < 0:
        raise ValueError("O peso próprio em kN/m deve ser maior ou igual a zero.")
    for faixa in cargas_distribuidas:
        if faixa["fim"] > comprimento:
            raise ValueError(f"A carga {faixa['nome']} deve terminar em x ≤ L.")

    # O peso próprio é uma carga uniforme que ocupa toda a viga.
    if peso_proprio > 0:
        cargas_distribuidas.insert(0, {
            "nome": "Peso próprio", "inicio": 0.0, "fim": comprimento, "intensidade": peso_proprio,
        })

    return {
        "comprimento": comprimento,
        "apoio_a": apoio_a,
        "apoio_b": apoio_b,
        "cargas_concentradas": cargas_concentradas,
        "cargas_distribuidas": cargas_distribuidas,
    }


def cargas_para_equilibrio(viga):
    """Reúne forças pontuais e resultantes das cargas distribuídas."""
    cargas = list(viga["cargas_concentradas"])
    for faixa in viga["cargas_distribuidas"]:
        comprimento_carregado = faixa["fim"] - faixa["inicio"]
        # A resultante é a área do retângulo de carga e age no centro dele.
        posicao_resultante = faixa["inicio"] + comprimento_carregado / 2
        forca_resultante = faixa["intensidade"] * comprimento_carregado
        cargas.append(_carga_concentrada(posicao_resultante, forca_resultante))
    return cargas


def calcular_reacoes(apoio_a, apoio_b, cargas_equivalentes):
    """Obtém as reações verticais pelo equilíbrio de momentos em A e em B."""
    braco_entre_apoios = apoio_b - apoio_a

    # Use braços com sinal. Tomar momentos em A elimina a reação em A.
    # ΣM_A = R_B·(x_B − x_A) − Σ[P_i·(x_i − x_A)] = 0.
    momentos_em_a = fsum(
        carga["intensidade"] * (carga["x"] - apoio_a) for carga in cargas_equivalentes
    )
    reacao_b = momentos_em_a / braco_entre_apoios

    # Momentos em B eliminam R_B e ajudam a evitar cancelamento numérico.
    # ΣM_B = −R_A·(x_B − x_A) + Σ[P_i·(x_B − x_i)] = 0.
    momentos_em_b = fsum(
        carga["intensidade"] * (apoio_b - carga["x"]) for carga in cargas_equivalentes
    )
    reacao_a = momentos_em_b / braco_entre_apoios
    return {"ra": reacao_a, "rb": reacao_b}


def _parcelas_distribuidas(cargas_distribuidas, posicao_corte, lado_esquerdo):
    """Encontra a força e o braço de cada parcela no lado isolado."""
    parcelas = []
    for faixa in cargas_distribuidas:
        inicio = faixa["inicio"]
        fim = faixa["fim"]
        if lado_esquerdo:
            fim = min(fim, posicao_corte)
            distancia_ate_faixa = posicao_corte - fim
        else:
            inicio = max(inicio, posicao_corte)
            distancia_ate_faixa = inicio - posicao_corte

        # Se o corte cruza uma faixa, só a parte do lado isolado entra na soma.
        if inicio < fim:
            comprimento_carregado = fim - inicio
            forca_vertical = -faixa["intensidade"] * comprimento_carregado
            braco = distancia_ate_faixa + comprimento_carregado / 2
            parcelas.append((forca_vertical, braco))
    return parcelas


def _momento_na_fronteira(posicao_corte, forcas_pontuais, cargas_distribuidas, lado_esquerdo):
    """Soma os momentos das forças externas do lado isolado em torno do corte."""
    if lado_esquerdo:
        parcelas = [
            forca * (posicao_corte - posicao)
            for posicao, forca in forcas_pontuais if posicao < posicao_corte
        ]
    else:
        parcelas = [
            forca * (posicao - posicao_corte)
            for posicao, forca in forcas_pontuais if posicao > posicao_corte
        ]

    for forca, braco in _parcelas_distribuidas(cargas_distribuidas, posicao_corte, lado_esquerdo):
        parcelas.append(forca * braco)
    return fsum(parcelas)


def _cortantes_no_trecho(inicio, fim, forcas_pontuais, cargas_distribuidas, lado_esquerdo):
    """Obtém V logo após o início e logo antes do fim do trecho."""
    # Um corte interno inclui as forças pontuais na fronteira do lado isolado.
    if lado_esquerdo:
        forcas_do_lado = [forca for posicao, forca in forcas_pontuais if posicao <= inicio]
        sinal = 1
    else:
        forcas_do_lado = [forca for posicao, forca in forcas_pontuais if posicao >= fim]
        sinal = -1

    cortantes = []
    for posicao_corte in (inicio, fim):
        parcelas = _parcelas_distribuidas(cargas_distribuidas, posicao_corte, lado_esquerdo)
        forcas_distribuidas = [forca for forca, _ in parcelas]
        cortantes.append(sinal * fsum(forcas_do_lado + forcas_distribuidas))
    return cortantes[0], cortantes[1]


def calcular_trechos(viga, reacoes):
    """Aplica o método das seções entre posições consecutivas da viga.

    Com força para cima positiva, V = ΣF_y no corte pelo lado esquerdo
    e V = −ΣF_y pelo direito. M positivo produz concavidade para cima.
    """
    # No diagrama de corpo livre, cada força pontual é um par (x, F_y).
    forcas_pontuais = [(carga["x"], -carga["intensidade"]) for carga in viga["cargas_concentradas"]]
    forcas_pontuais.append((viga["apoio_a"], reacoes["ra"]))
    forcas_pontuais.append((viga["apoio_b"], reacoes["rb"]))
    cargas_distribuidas = viga["cargas_distribuidas"]

    # Cada força pontual, apoio e limite de faixa pode mudar a expressão de V e M.
    fronteiras = {0.0, viga["comprimento"]}
    fronteiras.update(posicao for posicao, _ in forcas_pontuais)
    for faixa in cargas_distribuidas:
        fronteiras.update((faixa["inicio"], faixa["fim"]))
    posicoes = sorted(fronteiras)

    # Nos balanços, escolha o lado que contém apenas cargas. Dentro do vão,
    # escolha o balanço mais curto para reduzir subtrações de forças grandes.
    apoio_esquerdo, apoio_direito = sorted((viga["apoio_a"], viga["apoio_b"]))
    if apoio_esquerdo >= viga["comprimento"] - apoio_direito:
        troca_de_lado = apoio_esquerdo
    else:
        troca_de_lado = apoio_direito

    # M é contínuo em cada fronteira, mesmo onde V sofre um salto.
    momentos_nas_fronteiras = []
    for posicao in posicoes:
        lado_esquerdo = posicao <= apoio_esquerdo or posicao < troca_de_lado
        momento = _momento_na_fronteira(posicao, forcas_pontuais, cargas_distribuidas, lado_esquerdo)
        momentos_nas_fronteiras.append(momento)

    trechos = []
    for indice, (inicio, fim) in enumerate(zip(posicoes, posicoes[1:])):
        cortante_inicio, cortante_fim = _cortantes_no_trecho(
            inicio, fim, forcas_pontuais, cargas_distribuidas, lado_esquerdo=inicio < troca_de_lado,
        )
        # As cargas que cobrem o trecho se somam. Assim, w é constante nele.
        intensidade_total = fsum(
            faixa["intensidade"] for faixa in cargas_distribuidas
            if faixa["inicio"] <= inicio and fim <= faixa["fim"]
        )
        # Com s = x − início, V = V_início − w·s e M = M_início + V_início·s − w·s²/2.
        trechos.append({
            "inicio": inicio,
            "fim": fim,
            "cortante": cortante_inicio,
            "momento_inicio": momentos_nas_fronteiras[indice],
            "momento_fim": momentos_nas_fronteiras[indice + 1],
            "cortante_fim": cortante_fim,
            "w": intensidade_total,
        })
    return tuple(trechos)


def _local(inicio, fim, limites="ambos"):
    """Registra uma posição ou intervalo e, quando importa, seu lado de leitura."""
    return {"inicio": inicio, "fim": fim, "limites": limites}


def _unir_locais(locais):
    """Reúne posições adjacentes que representam o mesmo valor de V ou M."""
    unidos = []
    for local in sorted(locais, key=lambda item: (item["inicio"], item["fim"])):
        if not unidos or local["inicio"] > unidos[-1]["fim"]:
            unidos.append(local)
            continue

        # Preserve os limites do intervalo. Em um ponto, dois lados
        # coincidentes podem ser descritos como um único valor.
        anterior = unidos[-1]
        if anterior["inicio"] < anterior["fim"] or anterior == local:
            limites = anterior["limites"]
        elif local["inicio"] < local["fim"]:
            limites = local["limites"]
        else:
            limites = "ambos"
        unidos[-1] = _local(anterior["inicio"], max(anterior["fim"], local["fim"]), limites)
    return tuple(unidos)


def _selecionar_extremos(candidatos):
    """Retorna o maior e o menor valor, com todos os locais empatados."""
    valores = [valor for valor, _ in candidatos]
    extremos = []
    for valor_extremo in (max(valores), min(valores)):
        # Uma tolerância pequena mantém os empates afetados pelo arredondamento.
        locais = [local for valor, local in candidatos if isclose(valor, valor_extremo, rel_tol=1e-12)]
        extremos.append({"valor": valor_extremo, "locais": _unir_locais(locais)})
    return extremos[0], extremos[1]


def extremos_cortante(trechos):
    """Compara patamares e limites dos trechos inclinados do cortante."""
    candidatos = []
    for trecho in trechos:
        inicio, fim = trecho["inicio"], trecho["fim"]
        if trecho["w"] == 0:
            candidatos.append((trecho["cortante"], _local(inicio, fim, "interior")))
        else:
            # V é linear sob carga uniforme. Os extremos ficam nas pontas do trecho.
            candidatos.append((trecho["cortante"], _local(inicio, inicio, "direita")))
            candidatos.append((trecho["cortante_fim"], _local(fim, fim, "esquerda")))
    return _selecionar_extremos(candidatos)


def zero_interno(trecho):
    """Encontra a posição em que V cruza zero dentro do trecho."""
    if trecho["w"] > 0 and trecho["cortante"] > 0 > trecho["cortante_fim"]:
        # V(x) = V_início − w·(x − início). Isole x com V(x) = 0.
        posicao_zero = trecho["inicio"] + trecho["cortante"] / trecho["w"]
        if trecho["inicio"] < posicao_zero < trecho["fim"]:
            return posicao_zero
    return None


def extremos_momento(trechos):
    """Compara fronteiras, zeros isolados de V e patamares de M."""
    candidatos = []
    for trecho in trechos:
        inicio, fim = trecho["inicio"], trecho["fim"]
        momento_inicio = trecho["momento_inicio"]
        candidatos.append((momento_inicio, _local(inicio, inicio)))

        posicao_zero = zero_interno(trecho)
        if posicao_zero is not None:
            # ΔM é a área assinada do triângulo do DEC até o zero de V.
            variacao_momento = (posicao_zero - inicio) * (trecho["cortante"] / 2)
            momento_no_zero = fsum((momento_inicio, variacao_momento))
            candidatos.append((momento_no_zero, _local(posicao_zero, posicao_zero)))
        if trecho["w"] == 0 and trecho["cortante"] == 0:
            candidatos.append((momento_inicio, _local(inicio, fim)))

    ultimo = trechos[-1]
    candidatos.append((ultimo["momento_fim"], _local(ultimo["fim"], ultimo["fim"])))
    return _selecionar_extremos(candidatos)


def zeros_e_saltos(trechos):
    """Encontra onde V é zero e onde ele muda de sinal por um salto."""
    zeros = []
    for trecho in trechos:
        inicio, fim = trecho["inicio"], trecho["fim"]
        if trecho["w"] == 0:
            if trecho["cortante"] == 0:
                zeros.append(_local(inicio, fim, "interior"))
            continue

        posicao_zero = zero_interno(trecho)
        if posicao_zero is not None:
            zeros.append(_local(posicao_zero, posicao_zero))
        if trecho["cortante"] == 0:
            zeros.append(_local(inicio, inicio, "direita"))
        if trecho["cortante_fim"] == 0:
            zeros.append(_local(fim, fim, "esquerda"))

    saltos = []
    for esquerda, direita in zip(trechos, trechos[1:]):
        antes = esquerda["cortante_fim"]
        depois = direita["cortante"]
        if antes < 0 < depois or depois < 0 < antes:
            saltos.append(direita["inicio"])
    return _unir_locais(zeros), tuple(saltos)
