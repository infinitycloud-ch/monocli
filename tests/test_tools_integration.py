#!/usr/bin/env python3
"""
Tests Intégration Tools MonoCLI
Test-Master: TOURNESOL2 - QA: RASTAPOPOULOS
Focus: Système tools.json et capacité agent à utiliser outils
"""

import sys
import os
import json
import unittest
import subprocess
from pathlib import Path

# Ajouter le chemin du projet
sys.path.append(str(Path(__file__).parent.parent))

class TestToolsIntegration(unittest.TestCase):
    """Tests du système d'outils MonoCLI"""

    def setUp(self):
        self.project_dir = Path(__file__).parent.parent
        self.tools_file = self.project_dir / "tools.json"

    def test_tools_json_exists(self):
        """Test 1: Fichier tools.json existe"""
        print("\n🔧 TEST TOOLS 1: Fichier tools.json")
        self.assertTrue(self.tools_file.exists(), "tools.json doit exister")
        print("   ✅ tools.json trouvé")

    def test_tools_json_valid(self):
        """Test 2: tools.json est un JSON valide"""
        print("\n🔧 TEST TOOLS 2: JSON valide")
        try:
            with open(self.tools_file, 'r') as f:
                tools_data = json.load(f)
            self.assertIsInstance(tools_data, dict, "tools.json doit être un objet")
            self.assertIn("tools", tools_data, "tools.json doit contenir une propriété 'tools'")
            self.assertIsInstance(tools_data["tools"], list, "La propriété 'tools' doit être une liste")
            print(f"   ✅ JSON valide avec {len(tools_data['tools'])} outils")
        except json.JSONDecodeError as e:
            self.fail(f"tools.json invalide: {e}")

    def test_tools_structure(self):
        """Test 3: Structure des outils conforme"""
        print("\n🔧 TEST TOOLS 3: Structure outils")
        with open(self.tools_file, 'r') as f:
            tools_data = json.load(f)

        for i, tool in enumerate(tools_data["tools"]):
            with self.subTest(tool_index=i):
                # Vérifier champs obligatoires
                self.assertIn("type", tool, f"Outil {i}: 'type' manquant")
                self.assertEqual(tool["type"], "function", f"Outil {i}: type doit être 'function'")

                self.assertIn("function", tool, f"Outil {i}: 'function' manquant")
                func = tool["function"]

                self.assertIn("name", func, f"Outil {i}: 'name' manquant")
                self.assertIn("description", func, f"Outil {i}: 'description' manquante")

                print(f"   ✅ Outil {i}: {func['name']} - structure OK")

    def test_essential_tools_present(self):
        """Test 4: Outils essentiels présents"""
        print("\n🔧 TEST TOOLS 4: Outils essentiels")

        with open(self.tools_file, 'r') as f:
            tools_data = json.load(f)

        tool_names = [tool["function"]["name"] for tool in tools_data["tools"]]

        # Outils essentiels attendus pour MonoCLI
        essential_tools = [
            "mono_create",
            "mono_edit",
            "mono_shell",
            "mono_ask"
        ]

        for essential in essential_tools:
            self.assertIn(essential, tool_names, f"Outil essentiel '{essential}' manquant")
            print(f"   ✅ {essential}: présent")

    def test_mono_create_tool(self):
        """Test 5: Outil mono_create bien défini"""
        print("\n🔧 TEST TOOLS 5: mono_create")

        with open(self.tools_file, 'r') as f:
            tools_data = json.load(f)

        mono_create = None
        for tool in tools_data["tools"]:
            if tool["function"]["name"] == "mono_create":
                mono_create = tool["function"]
                break

        self.assertIsNotNone(mono_create, "mono_create non trouvé")

        # Vérifier paramètres
        self.assertIn("parameters", mono_create, "mono_create: parameters manquants")
        params = mono_create["parameters"]

        self.assertIn("properties", params, "mono_create: properties manquantes")
        props = params["properties"]

        # Vérifier paramètres essentiels
        self.assertIn("path", props, "mono_create: paramètre 'path' manquant")
        self.assertIn("content", props, "mono_create: paramètre 'content' manquant")

        print("   ✅ mono_create: structure paramètres OK")

    def test_tools_executor_import(self):
        """Test 6: Executor d'outils importable"""
        print("\n🔧 TEST TOOLS 6: Import executor")

        try:
            from mono.adapters.tools.executor import ToolExecutor
            print("   ✅ ToolExecutor importé")

            # Test instanciation
            executor = ToolExecutor()
            self.assertIsNotNone(executor, "ToolExecutor doit s'instancier")
            print("   ✅ ToolExecutor instancié")

        except ImportError as e:
            self.fail(f"Import ToolExecutor échoué: {e}")

    def test_sequential_executor_import(self):
        """Test 7: Sequential executor importable"""
        print("\n🔧 TEST TOOLS 7: Import sequential executor")

        try:
            from mono.adapters.tools.sequential_executor import SequentialExecutor
            print("   ✅ SequentialExecutor importé")

            # Test instanciation
            executor = SequentialExecutor()
            self.assertIsNotNone(executor, "SequentialExecutor doit s'instancier")
            print("   ✅ SequentialExecutor instancié")

        except ImportError as e:
            self.fail(f"Import SequentialExecutor échoué: {e}")

def run_tools_tests():
    """Lance les tests d'intégration tools"""
    print("=" * 70)
    print("🔧 TESTS INTÉGRATION TOOLS - MonoCLI")
    print("👥 Test-Master: TOURNESOL2 | QA: RASTAPOPOULOS")
    print("🎯 Focus: Système tools.json et capacité outils")
    print("=" * 70)

    # Créer suite de tests
    suite = unittest.TestLoader().loadTestsFromTestCase(TestToolsIntegration)

    # Exécuter
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)

    success = len(result.failures) + len(result.errors) == 0

    print("=" * 70)
    if success:
        print("🎉 TOUS LES TESTS TOOLS PASSENT!")
        print("🔧 Système d'outils opérationnel")
    else:
        print("⚠️  CERTAINS TESTS TOOLS ÉCHOUENT")

    return success

if __name__ == "__main__":
    success = run_tools_tests()
    sys.exit(0 if success else 1)