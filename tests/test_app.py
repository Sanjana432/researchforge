import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from streamlit.testing.v1 import AppTest


class AppTests(unittest.TestCase):
    def test_demo_run_and_exports(self):
        with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ, {"RESEARCHFORGE_DATA_DIR": folder}):
            app = AppTest.from_file(str(Path(__file__).resolve().parents[1]/"app.py"), default_timeout=30).run()
            self.assertFalse(app.exception)
            next(b for b in app.button if b.label == "Load demo question").click().run()
            next(b for b in app.button if b.label == "Start research").click().run()
            self.assertFalse(app.exception)
            result = app.session_state["result"]
            self.assertTrue(result["review"]["passed"])
            self.assertEqual(len(result["trace"]), 5)
            self.assertEqual(len(list((Path(folder)/"runs").glob("*.json"))), 1)
