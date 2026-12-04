import unittest
from urllib.parse import unquote, urlsplit

from app.core.dsn import build_postgres_dsn


class BuildPostgresDsnTests(unittest.TestCase):
    def test_senha_com_caracteres_especiais_faz_ida_e_volta(self):
        senha = "p@ss:w/ord#1?&=% espaço"
        dsn = build_postgres_dsn(
            host="postgres", port=5432, db="legalone", user="legal@one", password=senha
        )
        partes = urlsplit(dsn)
        self.assertEqual(partes.hostname, "postgres")
        self.assertEqual(partes.port, 5432)
        self.assertEqual(unquote(partes.username), "legal@one")
        self.assertEqual(unquote(partes.password), senha)
        self.assertEqual(partes.path, "/legalone")

    def test_driver_customizado(self):
        dsn = build_postgres_dsn(
            host="h", port=1, db="d", user="u", password="p", driver="postgresql+psycopg"
        )
        self.assertTrue(dsn.startswith("postgresql+psycopg://"))


if __name__ == "__main__":
    unittest.main()
