import json
import unittest

from app.core.health_checks import ComponentResult, aggregate, run_check

SEGREDO = "segredo-que-nao-pode-vazar-123"


def _ok():
    return None


def _falha():
    raise RuntimeError(f"falha com {SEGREDO}")


class RunCheckTests(unittest.TestCase):
    def test_check_ok(self):
        self.assertEqual(run_check("x", _ok), ComponentResult("x", True))

    def test_check_com_excecao_retorna_down_sem_propagar(self):
        with self.assertLogs("legalone.health", level="WARNING") as logs:
            resultado = run_check("postgres", _falha)
        self.assertEqual(resultado, ComponentResult("postgres", False))
        saida_log = "\n".join(logs.output)
        self.assertIn("RuntimeError", saida_log)  # só a classe
        self.assertNotIn(SEGREDO, saida_log)  # nunca a mensagem


class AggregateTests(unittest.TestCase):
    def test_todos_ok_retorna_200(self):
        codigo, corpo = aggregate([ComponentResult("a", True), ComponentResult("b", True)])
        self.assertEqual(codigo, 200)
        self.assertEqual(corpo["status"], "ok")
        self.assertEqual(corpo["components"], {"a": "up", "b": "up"})

    def test_um_down_retorna_503(self):
        codigo, corpo = aggregate([ComponentResult("a", True), ComponentResult("b", False)])
        self.assertEqual(codigo, 503)
        self.assertEqual(corpo["status"], "unavailable")
        self.assertEqual(corpo["components"], {"a": "up", "b": "down"})

    def test_corpo_nao_contem_detalhes_da_excecao(self):
        with self.assertLogs("legalone.health", level="WARNING"):
            resultado = run_check("redis", _falha)
        _, corpo = aggregate([resultado])
        self.assertNotIn(SEGREDO, json.dumps(corpo))


if __name__ == "__main__":
    unittest.main()
