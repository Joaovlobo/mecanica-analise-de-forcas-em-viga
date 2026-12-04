"""Sequência principal da análise, da entrada do formulário à tensão de flexão."""

from math import isclose, isfinite, pi

from .estatica import (
    calcular_reacoes,
    calcular_trechos,
    cargas_para_equilibrio,
    extremos_cortante,
    extremos_momento,
    preparar_viga,
    zeros_e_saltos,
)
from .relatorio import montar_passos


def analisar_entrada(dados):
    """Valida a entrada e devolve os resultados que aparecem na página."""
    # A geometria da viga e a da seção entram em partes diferentes da conta.
    # Comprimento, apoios e cargas dão os esforços. A seção entra no cálculo da tensão.
    dimensoes_secao = dados["secao"]
    viga = preparar_viga(dados)
    propriedades_secao = calcular_propriedades_secao(**dimensoes_secao)

    # 1. Equilíbrio global. Cada carga distribuída vira uma força equivalente.
    cargas_equivalentes = cargas_para_equilibrio(viga)
    reacoes = calcular_reacoes(viga["apoio_a"], viga["apoio_b"], cargas_equivalentes)

    # 2. Método das seções. Usamos as reações e as cargas para calcular V e M
    # ao longo da viga. Depois procuramos os extremos e onde V zera ou muda de sinal.
    trechos = calcular_trechos(viga, reacoes)
    cortante_maximo, cortante_minimo = extremos_cortante(trechos)
    momento_maximo, momento_minimo = extremos_momento(trechos)
    zeros_do_cortante, saltos_do_cortante = zeros_e_saltos(trechos)

    # 3. Flexão. O maior |M| indica a seção crítica para as geometrias disponíveis.
    tensoes = calcular_tensoes_criticas(momento_maximo, momento_minimo, propriedades_secao)
    resultado = {
        "reacoes": reacoes,
        "secao": propriedades_secao,
        "trechos": trechos,
        "v_max": cortante_maximo,
        "v_min": cortante_minimo,
        "m_max": momento_maximo,
        "m_min": momento_minimo,
        "zeros_v": zeros_do_cortante,
        "saltos_v": saltos_do_cortante,
        "tensoes": tensoes,
    }
    # Com os resultados em mãos, montamos as equações com os números do exercício.
    resultado["passos"] = montar_passos(viga, dimensoes_secao, cargas_equivalentes, resultado)
    return resultado


def calcular_propriedades_secao(tipo, a=None, b=None, h=None, d=None):
    """Obtém a área, o centroide, a inércia I e a distância à fibra extrema.

    As dimensões são informadas em mm. Na seção quadrada, a é o lado.
    Para o retângulo, b é a base e h é a altura. No círculo, d é o diâmetro.
    """
    # Conferimos só as medidas que a seção escolhida precisa para o cálculo.
    dimensoes_por_tipo = {"quadrada": (a,), "retangular": (b, h), "circular": (d,)}
    if tipo not in dimensoes_por_tipo:
        raise ValueError("Selecione uma seção quadrada, retangular ou circular maciça.")
    dimensoes = dimensoes_por_tipo[tipo]
    for medida in dimensoes:
        if medida is None or not isfinite(medida) or medida <= 0:
            raise ValueError("As dimensões da seção devem ser maiores que zero.")

    # Calculamos I em relação ao eixo horizontal que passa pelo centroide da seção.
    if tipo == "quadrada":
        lado = dimensoes[0]
        largura = altura = lado
        area = lado ** 2
        inercia = lado ** 4 / 12
    elif tipo == "retangular":
        largura, altura = dimensoes
        area = largura * altura
        # Em I = ∫y² dA, y mede a distância vertical até a linha neutra.
        # No retângulo, a integração ao longo da altura dá I = b·h³/12.
        inercia = largura * altura ** 3 / 12
    else:
        diametro = dimensoes[0]
        largura = altura = diametro
        area = pi * diametro ** 2 / 4
        inercia = pi * diametro ** 4 / 64

    if not (0 < inercia < float("inf") and 0 < area < float("inf")):
        raise ValueError("As dimensões da seção excedem a faixa numérica do cálculo.")

    # Nessas seções simétricas, a linha neutra passa pelo centroide. O topo e a base
    # ficam à mesma distância dela, então c vale metade da altura total.
    distancia_fibra_extrema = altura / 2
    return {
        "area": area,
        "centroide_x": largura / 2,
        "centroide_y": altura / 2,
        "inercia": inercia,
        "c": distancia_fibra_extrema,
    }


def calcular_tensao_normal(momento_kn_m, altura_fibra_mm, inercia_mm4):
    """Aplica σ = −M·y/I. A altura y é medida a partir da linha neutra."""
    # 1 kN·m equivale a 10⁶ N·mm. Com y em mm e I em mm⁴, a tensão sai em MPa.
    momento_n_mm = momento_kn_m * 1_000_000
    return -(momento_n_mm / inercia_mm4) * altura_fibra_mm


def _tensao_na_fibra(nome, altura_fibra_mm, momento, inercia):
    # O sinal é o que dá o tipo de tensão na fibra que estamos analisando.
    tensao = calcular_tensao_normal(momento, altura_fibra_mm, inercia)
    if tensao > 0:
        tipo = "tração"
    elif tensao < 0:
        tipo = "compressão"
    else:
        tipo = "nula"
    return {"nome": nome, "y": altura_fibra_mm, "tensao": tensao, "tipo": tipo}


def calcular_tensoes_criticas(momento_maximo, momento_minimo, propriedades_secao):
    """Calcula as tensões nas fibras superior e inferior das seções críticas."""
    # Como c e I são constantes ao longo da viga, o maior |M| dá o maior |σ|.
    # Se os dois extremos tiverem o mesmo módulo, os dois podem ser críticos.
    maior_modulo_momento = max(abs(momento_maximo["valor"]), abs(momento_minimo["valor"]))
    candidatos = (momento_maximo,) if momento_maximo == momento_minimo else (momento_maximo, momento_minimo)
    inercia = propriedades_secao["inercia"]
    distancia_fibra_extrema = propriedades_secao["c"]

    tensoes = []
    for extremo in candidatos:
        momento = extremo["valor"]
        if not isclose(abs(momento), maior_modulo_momento, rel_tol=1e-12):
            continue

        # Medimos y a partir da linha neutra, com +c no topo e −c na base.
        # Com M positivo, σ = −My/I dá compressão no topo e tração na base.
        fibra_superior = _tensao_na_fibra("superior", distancia_fibra_extrema, momento, inercia)
        fibra_inferior = _tensao_na_fibra("inferior", -distancia_fibra_extrema, momento, inercia)
        tensoes.append({
            "momento": momento,
            "magnitude": abs(fibra_superior["tensao"]),
            "locais": extremo["locais"],
            "fibras": (fibra_superior, fibra_inferior),
        })
    return tuple(tensoes)
