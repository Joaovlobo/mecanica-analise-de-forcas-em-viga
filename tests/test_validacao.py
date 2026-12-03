"""Confere os presets da interface contra soluções independentes por equilíbrio."""

import json
import unittest
from math import isclose, pi
from pathlib import Path

from mecanica.analisador import (
    analisar_entrada,
    calcular_propriedades_secao,
    calcular_tensao_normal,
)

PRESETS = Path(__file__).resolve().parents[1] / "frontend" / "exercicios.json"
SECAO_QUADRADA = {"tipo": "quadrada", "a": 100}


def carga(x, intensidade):
    return {"x": x, "intensidade": intensidade}


def carga_distribuida(inicio, fim, intensidade):
    return {"inicio": inicio, "fim": fim, "intensidade": intensidade}


def local(inicio, fim, limites="ambos"):
    return {"inicio": inicio, "fim": fim, "limites": limites}


def analisar_caso(comprimento, apoio_a, cargas=(), **opcoes):
    entrada = {"comprimento": comprimento, "apoio_a": apoio_a, "cargas": cargas, "secao": SECAO_QUADRADA}
    entrada.update(opcoes)
    return analisar_entrada(entrada)


class ValidacaoAnalitica(unittest.TestCase):
    def conferir(self, obtido, esperado):
        self.assertTrue(
            isclose(obtido, esperado, rel_tol=1e-12, abs_tol=1e-12),
            f"Valor computacional {obtido!r}, valor analítico {esperado!r}",
        )

    def conferir_extremo(self, extremo, valor, *locais):
        self.conferir(extremo["valor"], valor)
        self.assertEqual(extremo["locais"], locais)

    def analisar_exercicio(self, indice):
        entrada = json.loads(PRESETS.read_text(encoding="utf-8"))[indice]
        return analisar_entrada(entrada)

    def conferir_trechos(self, resultado, esperados):
        self.assertEqual(len(resultado["trechos"]), len(esperados))
        for trecho, valores in zip(resultado["trechos"], esperados):
            for obtido, esperado in zip(
                (trecho["inicio"], trecho["fim"], trecho["cortante"], trecho["momento_inicio"], trecho["momento_fim"]),
                valores,
            ):
                self.conferir(obtido, esperado)

    def test_exercicio_1_secao_retangular_momento_no_vao(self):
        resultado = self.analisar_exercicio(0)
        self.conferir(resultado["reacoes"]["ra"], 15.5)
        self.conferir(resultado["reacoes"]["rb"], 8.5)
        self.conferir_trechos(resultado, [
            (0, 0.5, 0, 0, 0), (0.5, 2, -4, 0, -6),
            (2, 4, 11.5, -6, 17), (4, 6, -8.5, 17, 0),
        ])
        self.conferir_extremo(resultado["v_max"], 11.5, local(2, 4, "interior"))
        self.conferir_extremo(resultado["v_min"], -8.5, local(4, 6, "interior"))
        self.conferir_extremo(resultado["m_max"], 17, local(4, 4))
        self.conferir_extremo(resultado["m_min"], -6, local(2, 2))
        self.assertEqual(resultado["zeros_v"], (local(0, 0.5, "interior"),))
        self.assertEqual(resultado["saltos_v"], (2, 4))
        self.conferir(resultado["secao"]["area"], 9600)
        self.conferir(resultado["secao"]["centroide_x"], 40)
        self.conferir(resultado["secao"]["centroide_y"], 60)
        self.conferir(resultado["secao"]["inercia"], 11_520_000)
        self.conferir(resultado["secao"]["c"], 60)
        (critica,) = resultado["tensoes"]
        self.conferir(critica["momento"], 17)
        self.conferir(critica["magnitude"], 2125 / 24)
        self.assertEqual(critica["locais"], (local(4, 4),))
        superior, inferior = critica["fibras"]
        self.assertEqual((superior["nome"], superior["tipo"]), ("superior", "compressão"))
        self.assertEqual((inferior["nome"], inferior["tipo"]), ("inferior", "tração"))
        self.conferir(superior["tensao"], -2125 / 24)
        self.conferir(inferior["tensao"], 2125 / 24)

    def test_exercicio_2_secao_circular_momento_no_apoio(self):
        resultado = self.analisar_exercicio(1)
        self.conferir(resultado["reacoes"]["ra"], 23)
        self.conferir(resultado["reacoes"]["rb"], -2)
        self.conferir_trechos(resultado, [
            (0, 2, -12, 0, -24), (2, 4, 11, -24, -2), (4, 5, 2, -2, 0),
        ])
        self.conferir_extremo(resultado["v_max"], 11, local(2, 4, "interior"))
        self.conferir_extremo(resultado["v_min"], -12, local(0, 2, "interior"))
        self.conferir_extremo(resultado["m_max"], 0, local(0, 0), local(5, 5))
        self.conferir_extremo(resultado["m_min"], -24, local(2, 2))
        self.assertEqual(resultado["zeros_v"], ())
        self.assertEqual(resultado["saltos_v"], (2,))
        self.conferir(resultado["secao"]["area"], 3600 * pi)
        self.conferir(resultado["secao"]["centroide_x"], 60)
        self.conferir(resultado["secao"]["centroide_y"], 60)
        self.conferir(resultado["secao"]["inercia"], 3_240_000 * pi)
        self.conferir(resultado["secao"]["c"], 60)
        (critica,) = resultado["tensoes"]
        self.conferir(critica["momento"], -24)
        sigma = 4000 / (9 * pi)
        self.conferir(critica["magnitude"], sigma)
        self.assertEqual(critica["locais"], (local(2, 2),))
        superior, inferior = critica["fibras"]
        self.assertEqual((superior["nome"], superior["tipo"]), ("superior", "tração"))
        self.assertEqual((inferior["nome"], inferior["tipo"]), ("inferior", "compressão"))
        self.conferir(superior["tensao"], sigma)
        self.conferir(inferior["tensao"], -sigma)

    def test_balanco_a_direita_espelha_exercicio_1(self):
        resultado = analisar_caso(
            6, 4, (carga(5.5, 4), carga(2, 20)), configuracao="direita",
            secao={"tipo": "retangular", "b": 80, "h": 120},
        )
        self.conferir(resultado["reacoes"]["ra"], 15.5)
        self.conferir(resultado["reacoes"]["rb"], 8.5)
        self.conferir_trechos(resultado, [
            (0, 2, 8.5, 0, 17), (2, 4, -11.5, 17, -6),
            (4, 5.5, 4, -6, 0), (5.5, 6, 0, 0, 0),
        ])
        self.conferir_extremo(resultado["m_max"], 17, local(2, 2))
        self.conferir_extremo(resultado["m_min"], -6, local(4, 4))

    def test_posicoes_livres_com_dois_balancos_e_pino_a_esquerda(self):
        resultado = analisar_caso(
            10, 7, (carga(0, 4), carga(5, 10), carga(10, 6)), apoio_b=2, configuracao="livre",
        )
        self.conferir(resultado["reacoes"]["ra"], 14)
        self.conferir(resultado["reacoes"]["rb"], 6)
        self.conferir_trechos(resultado, [
            (0, 2, -4, 0, -8), (2, 5, 2, -8, -2),
            (5, 7, -8, -2, -18), (7, 10, 6, -18, 0),
        ])
        self.conferir_extremo(resultado["m_min"], -18, local(7, 7))
        self.conferir(resultado["tensoes"][0]["magnitude"], 108)

    def test_posicoes_livres_nas_extremidades_pela_api(self):
        entrada = {
            "configuracao": "livre", "comprimento": 8, "apoio_a": 0, "apoio_b": 8,
            "cargas": [{"x": 2, "intensidade": 8}], "secao": {"tipo": "quadrada", "a": 100},
        }
        resultado = analisar_entrada(entrada)
        self.assertEqual(resultado["reacoes"], {"ra": 6, "rb": 2})
        self.conferir(resultado["m_max"]["valor"], 12)

    def test_peso_proprio_em_viga_biapoiada(self):
        resultado = analisar_caso(8, 0, apoio_b=8, configuracao="livre", peso_proprio=3)
        self.conferir(resultado["reacoes"]["ra"], 12)
        self.conferir(resultado["reacoes"]["rb"], 12)
        self.conferir_trechos(resultado, [(0, 8, 12, 0, 0)])
        self.conferir(resultado["trechos"][0]["cortante_fim"], -12)
        self.conferir_extremo(resultado["v_max"], 12, local(0, 0, "direita"))
        self.conferir_extremo(resultado["v_min"], -12, local(8, 8, "esquerda"))
        self.conferir_extremo(resultado["m_max"], 24, local(4, 4))
        self.assertEqual(resultado["zeros_v"], (local(4, 4),))
        self.assertEqual(resultado["tensoes"][0]["locais"], (local(4, 4),))
        self.conferir(resultado["tensoes"][0]["magnitude"], 144)

    def test_peso_proprio_com_balanco_a_esquerda(self):
        resultado = analisar_caso(6, 2, peso_proprio=2)
        self.conferir(resultado["reacoes"]["ra"], 9)
        self.conferir(resultado["reacoes"]["rb"], 3)
        self.conferir_trechos(resultado, [(0, 2, 0, 0, -4), (2, 6, 5, -4, 0)])
        self.conferir_extremo(resultado["m_min"], -4, local(2, 2))
        self.conferir_extremo(resultado["m_max"], 2.25, local(4.5, 4.5))
        self.assertEqual(resultado["zeros_v"], (local(0, 0, "direita"), local(4.5, 4.5)))
        self.assertEqual(resultado["saltos_v"], (2,))

    def test_cargas_uniformes_sobrepostas_com_forca_pontual(self):
        entrada = {
            "comprimento": 8, "apoio_a": 0, "apoio_b": 8, "configuracao": "livre",
            "peso_proprio": 1,
            "cargas": [{"x": 4, "intensidade": 2}],
            "cargas_distribuidas": [
                {"inicio": 2, "fim": 6, "intensidade": 2},
                {"inicio": 4, "fim": 8, "intensidade": 1},
            ],
            "secao": {"tipo": "quadrada", "a": 100},
        }
        resultado = analisar_entrada(entrada)
        self.assertEqual(resultado["reacoes"], {"ra": 10, "rb": 12})
        self.assertEqual([t["w"] for t in resultado["trechos"]], [1, 3, 4, 2])
        self.assertEqual([t["cortante"] for t in resultado["trechos"]], [10, 8, 0, -8])
        self.assertEqual([t["cortante_fim"] for t in resultado["trechos"]], [8, 2, -8, -12])
        self.assertEqual([t["momento_fim"] for t in resultado["trechos"]], [18, 28, 20, 0])
        self.assertEqual(resultado["m_max"]["valor"], 28)


class CasosDeBorda(unittest.TestCase):
    def test_secao_quadrada_e_linha_neutra(self):
        geo = calcular_propriedades_secao(**SECAO_QUADRADA)
        self.assertEqual((geo["area"], geo["centroide_x"], geo["centroide_y"], geo["c"]), (10000, 50, 50, 50))
        self.assertAlmostEqual(geo["inercia"], 100**4 / 12)
        self.assertEqual(calcular_tensao_normal(3, 0, geo["inercia"]), 0)

    def test_sem_cargas(self):
        resultado = analisar_caso(6, 2, ())
        self.assertEqual((resultado["reacoes"]["ra"], resultado["reacoes"]["rb"]), (0, 0))
        self.assertEqual(resultado["zeros_v"], (local(0, 6, "interior"),))
        self.assertEqual(resultado["m_max"]["locais"], (local(0, 6),))
        self.assertEqual(resultado["m_max"], resultado["m_min"])
        self.assertEqual(resultado["tensoes"][0]["magnitude"], 0)

    def test_cargas_coincidentes_nos_apoios(self):
        resultado = analisar_caso(6, 2, (carga(2, 0.1), carga(2, 0.2), carga(6, 3)))
        self.assertAlmostEqual(resultado["reacoes"]["ra"], 0.3)
        self.assertEqual(resultado["reacoes"]["rb"], 3)
        self.assertEqual(resultado["v_max"]["valor"], 0)
        self.assertEqual(resultado["v_min"]["valor"], 0)
        self.assertEqual(resultado["m_max"]["valor"], 0)
        self.assertEqual(resultado["m_max"], resultado["m_min"])

    def test_empate_de_momento_com_sinais_opostos(self):
        resultado = analisar_caso(6, 2, (carga(0, 4), carga(4, 12)))
        self.assertEqual(resultado["v_min"]["locais"], (local(0, 2, "interior"), local(4, 6, "interior")))
        positivo, negativo = resultado["tensoes"]
        self.assertEqual(positivo["magnitude"], negativo["magnitude"])
        self.assertEqual(positivo["locais"], (local(4, 4),))
        self.assertEqual(negativo["locais"], (local(2, 2),))
        self.assertEqual((positivo["fibras"][0]["tipo"], negativo["fibras"][0]["tipo"]), ("compressão", "tração"))

    def test_trecho_de_momento_constante_com_carga(self):
        resultado = analisar_caso(5, 2, (carga(0, 2), carga(4, 2)))
        self.assertEqual(resultado["reacoes"]["rb"], 0)
        self.assertEqual(resultado["zeros_v"], (local(4, 5, "interior"),))
        self.assertEqual(resultado["m_max"]["locais"], (local(0, 0), local(4, 5)))
        self.assertEqual(resultado["saltos_v"], (2,))

    def test_entradas_invalidas(self):
        for l, a in ((0, 2), (-1, 2), (6, 0), (6, 6), (6, 8), (float("nan"), 2)):
            with self.subTest(l=l, a=a), self.assertRaises(ValueError):
                analisar_caso(l, a, ())
        for x in (-1, 7):
            with self.subTest(x=x), self.assertRaises(ValueError):
                analisar_caso(6, 2, (carga(x, 1),))
        for p in (0, -1, float("inf")):
            with self.subTest(p=p), self.assertRaises(ValueError):
                analisar_caso(6, 2, (carga(0, p),))
        with self.assertRaises(ValueError):
            calcular_propriedades_secao("retangular", b=0, h=10)
        with self.assertRaises(ValueError):
            calcular_propriedades_secao("circular", d=-1)

    def test_configuracoes_de_apoios_invalidas(self):
        casos = (
            ("livre", 2, 2, "posições distintas"),
            ("livre", -1, 4, "rolete A deve ficar entre 0 e L"),
            ("livre", 2, -1, "pino B deve ficar entre 0 e L"),
            ("livre", 2, 7, "pino B deve ficar entre 0 e L"),
            ("livre", 2, None, "Informe a posição do pino B"),
            ("esquerda", 2, 5, "pino B deve ficar em x = L"),
            ("direita", 2, 1, "pino B deve ficar em x = 0"),
            ("direita", 6, 0, "rolete A deve ficar no interior"),
            ("invalida", 2, 0, "configuração de apoios válida"),
        )
        for modo, a, b, mensagem in casos:
            with self.subTest(modo=modo, a=a, b=b), self.assertRaisesRegex(ValueError, mensagem):
                analisar_caso(6, a, apoio_b=b, configuracao=modo)

    def test_rejeita_cargas_distribuidas_invalidas(self):
        for inicio, fim, w in ((3, 2, 1), (2, 2, 1), (-1, 2, 1), (1, 2, 0), (1, 2, -1)):
            with self.subTest(inicio=inicio, fim=fim, w=w), self.assertRaises(ValueError):
                analisar_caso(6, 2, cargas_distribuidas=(carga_distribuida(inicio, fim, w),))
        with self.assertRaisesRegex(ValueError, "terminar em x ≤ L"):
            analisar_caso(6, 2, (), cargas_distribuidas=(carga_distribuida(4, 7, 1),))
        with self.assertRaisesRegex(ValueError, "peso próprio"):
            analisar_caso(6, 2, (), peso_proprio=-1)


if __name__ == "__main__":
    unittest.main()
