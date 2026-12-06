import json
from pathlib import Path

from django.test import SimpleTestCase

from construtor.services import conferir


CAMINHO_CASOS = Path(__file__).with_name("casos_criterios.json")


class TestCriterios(SimpleTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        with CAMINHO_CASOS.open(encoding="utf-8") as arquivo:
            cls.casos = json.load(arquivo)["casos"]

    def test_casos_compartilhados(self):
        for caso in self.casos:
            with self.subTest(caso=caso["nome"]):
                resultado = conferir(caso["criterios"], caso["tela"])
                self.assertEqual(resultado, caso["esperado"])
