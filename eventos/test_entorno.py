import secrets
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.test import SimpleTestCase
from dotenv import dotenv_values
import preparar_entorno


class EntornoTests(SimpleTestCase):
    def test_escritura_y_lectura_de_secretos(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp)
            shutil.copy2(preparar_entorno.root / ".env.example", path)
            key = secrets.token_urlsafe(30) + "#'!\\c " + secrets.token_urlsafe(3)
            with patch.object(preparar_entorno, "root", path), \
                    patch.object(preparar_entorno.getpass, "getpass", return_value=key), \
                    patch("builtins.print"):
                preparar_entorno.crear()
                valores = dotenv_values(path / ".env", interpolate=False)
                self.assertTrue(valores["DB_PASSWORD"] == key)
                self.assertGreaterEqual(len(valores["SECRET_KEY"]), 50)
                self.assertEqual(valores["DEBUG"], "1")
                with self.assertRaises(SystemExit):
                    preparar_entorno.crear()
