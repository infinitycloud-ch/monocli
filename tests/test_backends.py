#!/usr/bin/env python3
"""
Tests automatisés MonoCLI - Backends Ollama + Groq
Test-Master: TOURNESOL2
QA Validator: RASTAPOPOULOS
"""

import sys
import os
import unittest
import time
from datetime import datetime
from pathlib import Path

# Ajouter le chemin du projet
sys.path.append(str(Path(__file__).parent.parent))

try:
    from mono.adapters.ollama.client import OllamaAdapter
    from mono.adapters.groq.client import GroqAdapter
except ImportError as e:
    print(f"❌ IMPORT ERROR: {e}")
    sys.exit(1)

class VisualTestRunner:
    """Runner de test avec sortie visuelle style terminal"""

    def __init__(self):
        self.results = []
        self.start_time = None

    def start_test_suite(self):
        self.start_time = time.time()
        print("=" * 80)
        print("🧪 MONOCLI AUTOMATED TEST SUITE - ÉQUIPE TMUX")
        print(f"📅 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("👥 Test-Master: TOURNESOL2 | QA: RASTAPOPOULOS")
        print("=" * 80)

    def log_test(self, test_name, status, details="", duration=0):
        """Log un test avec format visuel"""
        icon = "✅" if status == "PASS" else "❌"
        result = {
            'name': test_name,
            'status': status,
            'details': details,
            'duration': duration,
            'timestamp': datetime.now()
        }
        self.results.append(result)

        print(f"{icon} {test_name:<40} [{status:<4}] ({duration:.2f}s)")
        if details and status == "FAIL":
            print(f"   💥 {details}")

    def finish_test_suite(self):
        total_time = time.time() - self.start_time
        passed = len([r for r in self.results if r['status'] == 'PASS'])
        failed = len([r for r in self.results if r['status'] == 'FAIL'])
        total = len(self.results)

        print("=" * 80)
        print(f"📊 RÉSULTATS FINAUX")
        print(f"✅ RÉUSSIS: {passed}/{total}")
        print(f"❌ ÉCHOUÉS: {failed}/{total}")
        print(f"⏱️  DURÉE TOTALE: {total_time:.2f}s")

        # Status final
        if failed == 0:
            print("🎉 TOUS LES TESTS PASSENT - PRODUCTION READY")
            return True
        else:
            print("🚨 TESTS ÉCHOUÉS - CORRECTION REQUISE")
            return False

class TestMonoCLIBackends(unittest.TestCase):
    """Tests des backends MonoCLI"""

    def setUp(self):
        self.visual = VisualTestRunner()

    def test_ollama_import(self):
        """Test import OllamaAdapter"""
        start = time.time()
        try:
            adapter = OllamaAdapter()
            duration = time.time() - start
            self.visual.log_test("Import OllamaAdapter", "PASS", duration=duration)
            self.assertIsNotNone(adapter)
        except Exception as e:
            duration = time.time() - start
            self.visual.log_test("Import OllamaAdapter", "FAIL", str(e), duration)
            raise

    def test_groq_import(self):
        """Test import GroqAdapter"""
        start = time.time()
        try:
            adapter = GroqAdapter()
            duration = time.time() - start
            self.visual.log_test("Import GroqAdapter", "PASS", duration=duration)
            self.assertIsNotNone(adapter)
        except Exception as e:
            duration = time.time() - start
            self.visual.log_test("Import GroqAdapter", "FAIL", str(e), duration)
            raise

    def test_ollama_health(self):
        """Test santé Ollama"""
        start = time.time()
        try:
            adapter = OllamaAdapter()
            # Test basique (sans vrai appel réseau)
            self.assertTrue(hasattr(adapter, 'health'))
            duration = time.time() - start
            self.visual.log_test("Ollama Health Method", "PASS", duration=duration)
        except Exception as e:
            duration = time.time() - start
            self.visual.log_test("Ollama Health Method", "FAIL", str(e), duration)
            raise

    def test_groq_health(self):
        """Test santé Groq"""
        start = time.time()
        try:
            adapter = GroqAdapter()
            self.assertTrue(hasattr(adapter, 'health'))
            duration = time.time() - start
            self.visual.log_test("Groq Health Method", "PASS", duration=duration)
        except Exception as e:
            duration = time.time() - start
            self.visual.log_test("Groq Health Method", "FAIL", str(e), duration)
            raise

def run_test_suite():
    """Lance la suite de tests complète avec sortie visuelle"""
    visual = VisualTestRunner()
    visual.start_test_suite()

    # Créer test suite
    suite = unittest.TestLoader().loadTestsFromTestCase(TestMonoCLIBackends)

    # Runner custom pour capturer résultats
    class CustomResult(unittest.TextTestResult):
        def __init__(self, stream, descriptions, verbosity):
            super().__init__(stream, descriptions, verbosity)
            self.visual = visual

        def startTest(self, test):
            super().startTest(test)
            self.test_start = time.time()

        def addSuccess(self, test):
            super().addSuccess(test)
            duration = time.time() - self.test_start
            self.visual.log_test(test._testMethodName, "PASS", duration=duration)

        def addFailure(self, test, err):
            super().addFailure(test, err)
            duration = time.time() - self.test_start
            self.visual.log_test(test._testMethodName, "FAIL", str(err[1]), duration)

        def addError(self, test, err):
            super().addError(test, err)
            duration = time.time() - self.test_start
            self.visual.log_test(test._testMethodName, "FAIL", str(err[1]), duration)

    # Exécuter tests
    runner = unittest.TextTestRunner(
        resultclass=CustomResult,
        verbosity=0,
        stream=open(os.devnull, 'w')  # Masquer sortie unittest standard
    )

    result = runner.run(suite)
    success = visual.finish_test_suite()

    return success, visual.results

if __name__ == "__main__":
    success, results = run_test_suite()
    sys.exit(0 if success else 1)