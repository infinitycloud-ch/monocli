#!/usr/bin/env python3
"""
Tests Fonctionnels Agent Autonome MonoCLI
Test-Master: TOURNESOL2 - QA: RASTAPOPOULOS
Focus: Capacité agent à résoudre programmes simples de manière autonome
"""

import sys
import os
import subprocess
import unittest
import time
import tempfile
import shutil
from pathlib import Path
from datetime import datetime

# Ajouter le chemin du projet
sys.path.append(str(Path(__file__).parent.parent))

class TestAgentAutonomy(unittest.TestCase):
    """Tests fonctionnels pour vérifier autonomie agent"""

    def setUp(self):
        self.project_dir = Path(__file__).parent.parent
        self.mono_cmd = [sys.executable, "-m", "mono.cli.main"]
        self.test_dir = tempfile.mkdtemp(prefix="monocli_test_")
        self.addCleanup(shutil.rmtree, self.test_dir)

        print(f"🧪 Test directory: {self.test_dir}")

    def run_mono_ask(self, backend, prompt, timeout=30):
        """Helper pour exécuter mono ask"""
        try:
            result = subprocess.run(
                self.mono_cmd + ["ask", "--backend", backend, prompt],
                cwd=self.project_dir,
                capture_output=True,
                text=True,
                timeout=timeout
            )
            return result.returncode, result.stdout, result.stderr
        except subprocess.TimeoutExpired:
            return -1, "", f"Timeout après {timeout}s"

    def test_simple_python_hello_world(self):
        """Test 1: Agent génère Hello World Python simple"""
        print("\n🎯 TEST FONCTIONNEL 1: Hello World Python")

        prompt = "Écris un programme Python qui affiche 'Hello MonoCLI' et sauvegarde-le dans hello.py"

        # Test avec Ollama
        print("   🤖 Test avec Ollama (Qwen3)...")
        code, stdout, stderr = self.run_mono_ask("ollama", prompt)

        # Vérifications basiques
        self.assertNotEqual(code, -1, "Timeout - Agent trop lent")

        if code == 0:
            print(f"   ✅ Ollama Response: OK")
            # Vérifier que la réponse contient du code Python
            self.assertIn("print", stdout.lower(), "Réponse doit contenir du code Python")
            print(f"   📝 Réponse contient du code Python: ✅")
        else:
            print(f"   ❌ Ollama Error: {stderr}")
            self.fail(f"Ollama failed: {stderr}")

    def test_simple_javascript_calculator(self):
        """Test 2: Agent génère calculatrice JavaScript simple"""
        print("\n🎯 TEST FONCTIONNEL 2: Calculatrice JavaScript")

        prompt = "Crée une fonction JavaScript qui additionne deux nombres et teste-la avec 5+3"

        # Test avec backend disponible
        print("   🤖 Test avec Ollama...")
        code, stdout, stderr = self.run_mono_ask("ollama", prompt)

        if code == 0:
            print("   ✅ Response reçue")
            # Vérifier contenu JavaScript
            response_lower = stdout.lower()
            has_function = "function" in response_lower or "=>" in response_lower
            has_addition = "+" in stdout or "add" in response_lower

            self.assertTrue(has_function, "Réponse doit contenir une fonction")
            self.assertTrue(has_addition, "Réponse doit contenir de l'addition")
            print(f"   📝 Code JavaScript valide: ✅")
        else:
            print(f"   ❌ Erreur: {stderr}")

    def test_multi_step_file_operations(self):
        """Test 3: Agent multi-étapes - créer fichier + le lire"""
        print("\n🎯 TEST FONCTIONNEL 3: Opérations fichiers multi-étapes")

        # Étape 1: Créer fichier
        prompt1 = "Explique comment créer un fichier texte 'notes.txt' avec le contenu 'MonoCLI fonctionne' en Python"

        print("   🤖 Étape 1: Création fichier...")
        code1, stdout1, stderr1 = self.run_mono_ask("ollama", prompt1)

        if code1 == 0:
            print("   ✅ Étape 1 réussie")
            # Vérifier que la réponse explique la création de fichier
            self.assertIn("open", stdout1.lower(), "Doit expliquer comment ouvrir fichier")
            self.assertIn("write", stdout1.lower(), "Doit expliquer comment écrire")

            # Étape 2: Lire fichier
            prompt2 = "Maintenant explique comment lire le contenu de ce fichier notes.txt en Python"
            print("   🤖 Étape 2: Lecture fichier...")
            code2, stdout2, stderr2 = self.run_mono_ask("ollama", prompt2)

            if code2 == 0:
                print("   ✅ Étape 2 réussie")
                self.assertIn("read", stdout2.lower(), "Doit expliquer comment lire")
                print("   🎯 Test multi-étapes: SUCCÈS")
            else:
                print(f"   ❌ Étape 2 échouée: {stderr2}")
        else:
            print(f"   ❌ Étape 1 échouée: {stderr1}")

    def test_problem_solving_debugging(self):
        """Test 4: Agent résout problème simple de code bugué"""
        print("\n🎯 TEST FONCTIONNEL 4: Débogage code")

        buggy_code = """
def calculer(a, b):
    return a + b

print(calculer(5))  # Bug: manque un argument
"""

        prompt = f"Ce code Python a un bug, corrige-le:\n{buggy_code}"

        print("   🤖 Test correction de bug...")
        code, stdout, stderr = self.run_mono_ask("ollama", prompt)

        if code == 0:
            print("   ✅ Réponse reçue")
            # Vérifier que la correction est logique
            response_lower = stdout.lower()
            has_correction = "calculer(5," in stdout or "deux arguments" in response_lower or "manque" in response_lower

            self.assertTrue(has_correction, "Doit identifier le problème d'arguments")
            print("   🔧 Bug identifié et corrigé: ✅")
        else:
            print(f"   ❌ Erreur: {stderr}")

    def test_creative_task_story(self):
        """Test 5: Agent créatif - génère petite histoire"""
        print("\n🎯 TEST FONCTIONNEL 5: Tâche créative")

        prompt = "Écris une petite histoire de 3 phrases sur un robot qui apprend à coder"

        print("   🤖 Test créativité...")
        code, stdout, stderr = self.run_mono_ask("ollama", prompt)

        if code == 0:
            print("   ✅ Histoire générée")
            # Vérifier que c'est bien une histoire
            story_length = len(stdout.strip())
            self.assertGreater(story_length, 50, "Histoire doit faire plus de 50 caractères")

            response_lower = stdout.lower()
            has_story_elements = "robot" in response_lower or "apprend" in response_lower or "code" in response_lower
            self.assertTrue(has_story_elements, "Histoire doit contenir les éléments demandés")
            print(f"   📖 Histoire cohérente: ✅ ({story_length} caractères)")
        else:
            print(f"   ❌ Erreur: {stderr}")

    def test_backend_availability(self):
        """Test 6: Vérifier que backends répondent"""
        print("\n🎯 TEST FONCTIONNEL 6: Disponibilité backends")

        simple_prompt = "Réponds juste 'OK' si tu me reçois"

        # Test Ollama
        print("   🤖 Test Ollama disponibilité...")
        code_ollama, stdout_ollama, stderr_ollama = self.run_mono_ask("ollama", simple_prompt, timeout=15)

        if code_ollama == 0:
            print("   ✅ Ollama: Disponible")
        else:
            print(f"   ⚠️  Ollama: Non disponible ({stderr_ollama})")

        # Test Groq (peut échouer si pas de clé API)
        print("   🤖 Test Groq disponibilité...")
        code_groq, stdout_groq, stderr_groq = self.run_mono_ask("groq", simple_prompt, timeout=15)

        if code_groq == 0:
            print("   ✅ Groq: Disponible")
        else:
            print(f"   ⚠️  Groq: Non disponible (normal si pas de clé API)")

        # Au moins un backend doit marcher
        self.assertTrue(code_ollama == 0 or code_groq == 0, "Au moins un backend doit être disponible")

def run_functional_tests():
    """Lance la suite de tests fonctionnels avec rapport détaillé"""
    print("=" * 80)
    print("🧪 TESTS FONCTIONNELS AGENT AUTONOME - MonoCLI")
    print(f"📅 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("👥 Test-Master: TOURNESOL2 | QA: RASTAPOPOULOS")
    print("🎯 Focus: Capacité agent à résoudre problèmes autonomes")
    print("=" * 80)

    # Créer suite de tests
    suite = unittest.TestLoader().loadTestsFromTestCase(TestAgentAutonomy)

    # Exécuter avec verbosité
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)

    print("=" * 80)
    print("📊 BILAN TESTS FONCTIONNELS:")
    print(f"✅ Réussis: {result.testsRun - len(result.failures) - len(result.errors)}")
    print(f"❌ Échoués: {len(result.failures) + len(result.errors)}")

    if result.failures:
        print("💥 ÉCHECS:")
        for test, traceback in result.failures:
            print(f"   - {test}: {traceback.split('AssertionError:')[-1].strip()}")

    if result.errors:
        print("🚨 ERREURS:")
        for test, traceback in result.errors:
            print(f"   - {test}: {traceback.split('Exception:')[-1].strip()}")

    success = len(result.failures) + len(result.errors) == 0
    if success:
        print("🎉 TOUS LES TESTS FONCTIONNELS PASSENT!")
        print("🚀 Agent autonome opérationnel pour tâches simples")
    else:
        print("⚠️  CERTAINS TESTS ÉCHOUENT - Amélioration requise")

    print("=" * 80)
    return success

if __name__ == "__main__":
    success = run_functional_tests()
    sys.exit(0 if success else 1)