#!/usr/bin/env python3
"""
Tests d'intégration CLI MonoCLI
Test-Master: TOURNESOL2
Focus: Commandes CLI et intégration backends
"""

import sys
import subprocess
import unittest
import time
from pathlib import Path

# Ajouter le chemin du projet
sys.path.append(str(Path(__file__).parent.parent))

class TestCLIIntegration(unittest.TestCase):
    """Tests d'intégration CLI"""

    def setUp(self):
        self.project_dir = Path(__file__).parent.parent
        self.mono_cmd = [sys.executable, "-m", "mono.cli.main"]

    def test_cli_help(self):
        """Test commande help CLI"""
        try:
            result = subprocess.run(
                self.mono_cmd + ["--help"],
                cwd=self.project_dir,
                capture_output=True,
                text=True,
                timeout=10
            )
            self.assertEqual(result.returncode, 0)
            self.assertIn("MonoCLI", result.stdout)
            print("✅ CLI --help: PASS")
        except Exception as e:
            print(f"❌ CLI --help: FAIL - {e}")
            raise

    def test_cli_version(self):
        """Test commande version CLI"""
        try:
            result = subprocess.run(
                self.mono_cmd + ["--version"],
                cwd=self.project_dir,
                capture_output=True,
                text=True,
                timeout=10
            )
            self.assertEqual(result.returncode, 0)
            print("✅ CLI --version: PASS")
        except Exception as e:
            print(f"❌ CLI --version: FAIL - {e}")
            raise

    def test_cli_ask_help(self):
        """Test commande ask help"""
        try:
            result = subprocess.run(
                self.mono_cmd + ["ask", "--help"],
                cwd=self.project_dir,
                capture_output=True,
                text=True,
                timeout=10
            )
            self.assertEqual(result.returncode, 0)
            self.assertIn("backend", result.stdout.lower())
            print("✅ CLI ask --help: PASS")
        except Exception as e:
            print(f"❌ CLI ask --help: FAIL - {e}")
            raise

    def test_cli_health_help(self):
        """Test commande health help"""
        try:
            result = subprocess.run(
                self.mono_cmd + ["health", "--help"],
                cwd=self.project_dir,
                capture_output=True,
                text=True,
                timeout=10
            )
            self.assertEqual(result.returncode, 0)
            print("✅ CLI health --help: PASS")
        except Exception as e:
            print(f"❌ CLI health --help: FAIL - {e}")
            raise

    def test_backends_available(self):
        """Test backends disponibles dans CLI"""
        try:
            result = subprocess.run(
                self.mono_cmd + ["ask", "--help"],
                cwd=self.project_dir,
                capture_output=True,
                text=True,
                timeout=10
            )
            self.assertEqual(result.returncode, 0)

            # Vérifier que seuls ollama et groq sont disponibles
            help_text = result.stdout
            self.assertIn("ollama", help_text)
            self.assertIn("groq", help_text)

            # Vérifier que mlx et panda ne sont plus là
            self.assertNotIn("mlx", help_text)
            self.assertNotIn("panda", help_text)

            print("✅ Backends disponibles: PASS (ollama + groq seulement)")
        except Exception as e:
            print(f"❌ Backends disponibles: FAIL - {e}")
            raise

if __name__ == "__main__":
    print("🧪 TESTS INTÉGRATION CLI - TOURNESOL2")
    print("=" * 50)

    unittest.main(verbosity=2, exit=False)

    print("=" * 50)
    print("🏁 Tests CLI intégration terminés")