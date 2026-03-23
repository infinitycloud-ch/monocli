#!/usr/bin/env python3
"""
Tests d'Intégration End-to-End MonoCLI
Agent Integration & Workflow Tester
Focus: Workflows multi-étapes complexes et chaînage d'opérations
"""

import sys
import os
import subprocess
import unittest
import time
import tempfile
import shutil
import json
from pathlib import Path
from datetime import datetime

# Ajouter le chemin du projet
sys.path.append(str(Path(__file__).parent.parent))

class TestIntegrationWorkflows(unittest.TestCase):
    """Tests d'intégration pour workflows end-to-end complexes"""

    def setUp(self):
        self.project_dir = Path(__file__).parent.parent
        self.mono_cmd = [sys.executable, "-m", "mono.cli.main"]
        self.test_dir = tempfile.mkdtemp(prefix="monocli_integration_")
        self.addCleanup(shutil.rmtree, self.test_dir)

        # Métriques de performance
        self.start_time = time.time()
        self.workflow_results = []

        print(f"🧪 Integration Test Directory: {self.test_dir}")

    def run_mono_ask(self, backend, prompt, timeout=60):
        """Helper pour exécuter mono ask avec métriques"""
        start_time = time.time()
        try:
            result = subprocess.run(
                self.mono_cmd + ["ask", "--backend", backend, prompt],
                cwd=self.test_dir,
                capture_output=True,
                text=True,
                timeout=timeout
            )
            duration = time.time() - start_time
            return result.returncode, result.stdout, result.stderr, duration
        except subprocess.TimeoutExpired:
            duration = time.time() - start_time
            return -1, "", f"Timeout après {timeout}s", duration

    def execute_shell_command(self, command, timeout=30):
        """Exécute une commande shell pour comparaison"""
        start_time = time.time()
        try:
            result = subprocess.run(
                command,
                shell=True,
                cwd=self.test_dir,
                capture_output=True,
                text=True,
                timeout=timeout
            )
            duration = time.time() - start_time
            return result.returncode, result.stdout, result.stderr, duration
        except subprocess.TimeoutExpired:
            duration = time.time() - start_time
            return -1, "", f"Shell timeout après {timeout}s", duration

    def test_workflow_create_project_generate_test_deploy(self):
        """
        WORKFLOW 1: Créer projet → Générer code → Tester → Déployer
        Étapes:
        1. Créer structure projet Python
        2. Générer module principal
        3. Générer tests unitaires
        4. Créer script de déploiement
        """
        print("\n🔄 WORKFLOW 1: Create → Generate → Test → Deploy")

        workflow_start = time.time()
        steps_results = []

        # ÉTAPE 1: Créer structure projet
        print("   📁 Étape 1: Création structure projet...")
        step1_prompt = """
        Aide-moi à créer une structure de projet Python pour une calculatrice simple.
        Je veux:
        - Un dossier 'calculator_project'
        - Un fichier __init__.py
        - Un fichier main.py pour le module principal
        - Un dossier tests/ avec __init__.py

        Donne-moi les commandes exactes à exécuter.
        """

        step1_start = time.time()
        code1, stdout1, stderr1, duration1 = self.run_mono_ask("ollama", step1_prompt)
        steps_results.append({
            "step": "create_structure",
            "success": code1 == 0,
            "duration": duration1,
            "output_length": len(stdout1) if stdout1 else 0
        })

        self.assertEqual(code1, 0, f"Étape 1 échouée: {stderr1}")
        self.assertIn("mkdir", stdout1.lower(), "Doit mentionner mkdir")
        print(f"   ✅ Étape 1 réussie ({duration1:.2f}s)")

        # Créer vraiment la structure
        os.makedirs(os.path.join(self.test_dir, "calculator_project", "tests"), exist_ok=True)

        # ÉTAPE 2: Générer module principal
        print("   🐍 Étape 2: Génération module principal...")
        step2_prompt = """
        Écris le code pour calculator_project/main.py qui contient:
        - Une classe Calculator
        - Méthodes: add, subtract, multiply, divide
        - Gestion des erreurs (division par zéro)
        - Une fonction main() pour démonstration

        Code Python complet prêt à sauvegarder.
        """

        code2, stdout2, stderr2, duration2 = self.run_mono_ask("ollama", step2_prompt)
        steps_results.append({
            "step": "generate_main",
            "success": code2 == 0,
            "duration": duration2,
            "output_length": len(stdout2) if stdout2 else 0
        })

        self.assertEqual(code2, 0, f"Étape 2 échouée: {stderr2}")
        self.assertIn("class Calculator", stdout2, "Doit contenir une classe Calculator")
        self.assertIn("def add", stdout2, "Doit contenir méthode add")
        print(f"   ✅ Étape 2 réussie ({duration2:.2f}s)")

        # ÉTAPE 3: Générer tests unitaires
        print("   🧪 Étape 3: Génération tests unitaires...")
        step3_prompt = """
        Écris des tests unitaires pour la classe Calculator.
        Fichier: tests/test_calculator.py

        Utilise unittest et teste:
        - Toutes les opérations mathématiques
        - La gestion d'erreur division par zéro
        - Cas limites (nombres négatifs, zéro)

        Code de test complet prêt à sauvegarder.
        """

        code3, stdout3, stderr3, duration3 = self.run_mono_ask("ollama", step3_prompt)
        steps_results.append({
            "step": "generate_tests",
            "success": code3 == 0,
            "duration": duration3,
            "output_length": len(stdout3) if stdout3 else 0
        })

        self.assertEqual(code3, 0, f"Étape 3 échouée: {stderr3}")
        self.assertIn("import unittest", stdout3, "Doit utiliser unittest")
        self.assertIn("test_add", stdout3.lower(), "Doit tester addition")
        print(f"   ✅ Étape 3 réussie ({duration3:.2f}s)")

        # ÉTAPE 4: Créer script déploiement
        print("   🚀 Étape 4: Script de déploiement...")
        step4_prompt = """
        Crée un script bash deploy.sh pour:
        - Installer les dépendances (requirements.txt si besoin)
        - Lancer les tests unitaires
        - Créer un package distribuable
        - Afficher un message de succès

        Script bash complet prêt à sauvegarder.
        """

        code4, stdout4, stderr4, duration4 = self.run_mono_ask("ollama", step4_prompt)
        steps_results.append({
            "step": "create_deploy_script",
            "success": code4 == 0,
            "duration": duration4,
            "output_length": len(stdout4) if stdout4 else 0
        })

        workflow_duration = time.time() - workflow_start

        self.assertEqual(code4, 0, f"Étape 4 échouée: {stderr4}")
        self.assertIn("#!/bin/bash", stdout4, "Doit être un script bash")
        print(f"   ✅ Étape 4 réussie ({duration4:.2f}s)")

        # Enregistrer les résultats du workflow
        self.workflow_results.append({
            "workflow": "create_project_generate_test_deploy",
            "total_duration": workflow_duration,
            "steps": steps_results,
            "success": all(step["success"] for step in steps_results)
        })

        print(f"   🎯 WORKFLOW 1 COMPLET ({workflow_duration:.2f}s total)")

    def test_workflow_import_clean_analyze_report(self):
        """
        WORKFLOW 2: Importer données → Nettoyer → Analyser → Rapporter
        Étapes:
        1. Simuler import données CSV
        2. Script nettoyage données
        3. Analyse statistique
        4. Génération rapport
        """
        print("\n🔄 WORKFLOW 2: Import → Clean → Analyze → Report")

        workflow_start = time.time()
        steps_results = []

        # ÉTAPE 1: Script import données
        print("   📊 Étape 1: Script import données CSV...")
        step1_prompt = """
        Écris un script Python data_importer.py qui:
        - Lit un fichier CSV sales_data.csv
        - Utilise pandas pour charger les données
        - Affiche les informations de base (shape, colonnes, types)
        - Gère les erreurs de fichier manquant

        Code Python complet avec gestion d'erreurs.
        """

        code1, stdout1, stderr1, duration1 = self.run_mono_ask("ollama", step1_prompt)
        steps_results.append({
            "step": "import_data",
            "success": code1 == 0,
            "duration": duration1,
            "output_length": len(stdout1) if stdout1 else 0
        })

        self.assertEqual(code1, 0, f"Étape 1 échouée: {stderr1}")
        self.assertIn("pandas", stdout1, "Doit utiliser pandas")
        self.assertIn("read_csv", stdout1, "Doit lire CSV")
        print(f"   ✅ Étape 1 réussie ({duration1:.2f}s)")

        # ÉTAPE 2: Script nettoyage
        print("   🧹 Étape 2: Script nettoyage données...")
        step2_prompt = """
        Écris un script data_cleaner.py qui:
        - Supprime les doublons
        - Gère les valeurs manquantes (NaN)
        - Normalise les formats de dates
        - Valide les ranges de valeurs numériques
        - Sauvegarde les données nettoyées

        Code complet avec documentation.
        """

        code2, stdout2, stderr2, duration2 = self.run_mono_ask("ollama", step2_prompt)
        steps_results.append({
            "step": "clean_data",
            "success": code2 == 0,
            "duration": duration2,
            "output_length": len(stdout2) if stdout2 else 0
        })

        self.assertEqual(code2, 0, f"Étape 2 échouée: {stderr2}")
        self.assertIn("drop_duplicates", stdout2, "Doit supprimer doublons")
        print(f"   ✅ Étape 2 réussie ({duration2:.2f}s)")

        # ÉTAPE 3: Analyse statistique
        print("   📈 Étape 3: Analyse statistique...")
        step3_prompt = """
        Écris un script data_analyzer.py qui:
        - Calcule statistiques descriptives
        - Détecte outliers
        - Crée corrélations entre variables
        - Génère graphiques avec matplotlib
        - Sauvegarde résultats en JSON

        Code complet avec visualisations.
        """

        code3, stdout3, stderr3, duration3 = self.run_mono_ask("ollama", step3_prompt)
        steps_results.append({
            "step": "analyze_data",
            "success": code3 == 0,
            "duration": duration3,
            "output_length": len(stdout3) if stdout3 else 0
        })

        self.assertEqual(code3, 0, f"Étape 3 échouée: {stderr3}")
        self.assertIn("describe", stdout3, "Doit calculer statistiques")
        print(f"   ✅ Étape 3 réussie ({duration3:.2f}s)")

        # ÉTAPE 4: Génération rapport
        print("   📄 Étape 4: Génération rapport...")
        step4_prompt = """
        Écris un générateur de rapport report_generator.py qui:
        - Lit les résultats d'analyse JSON
        - Génère un rapport HTML stylé
        - Inclut graphiques et tableaux
        - Template professional avec CSS

        Code complet pour rapport HTML.
        """

        code4, stdout4, stderr4, duration4 = self.run_mono_ask("ollama", step4_prompt)
        steps_results.append({
            "step": "generate_report",
            "success": code4 == 0,
            "duration": duration4,
            "output_length": len(stdout4) if stdout4 else 0
        })

        workflow_duration = time.time() - workflow_start

        self.assertEqual(code4, 0, f"Étape 4 échouée: {stderr4}")
        self.assertIn("html", stdout4.lower(), "Doit générer HTML")
        print(f"   ✅ Étape 4 réussie ({duration4:.2f}s)")

        # Enregistrer résultats
        self.workflow_results.append({
            "workflow": "import_clean_analyze_report",
            "total_duration": workflow_duration,
            "steps": steps_results,
            "success": all(step["success"] for step in steps_results)
        })

        print(f"   🎯 WORKFLOW 2 COMPLET ({workflow_duration:.2f}s total)")

    def test_workflow_scraper_parser_transform_save(self):
        """
        WORKFLOW 3: Scraper web → Parser → Transformer → Sauvegarder
        Étapes:
        1. Script web scraping
        2. Parser de contenu
        3. Transformation données
        4. Sauvegarde formatée
        """
        print("\n🔄 WORKFLOW 3: Scrape → Parse → Transform → Save")

        workflow_start = time.time()
        steps_results = []

        # ÉTAPE 1: Web scraper
        print("   🕷️ Étape 1: Script web scraping...")
        step1_prompt = """
        Écris un script web_scraper.py qui:
        - Utilise requests et BeautifulSoup
        - Scrape les titres d'articles de news
        - Gère les headers et user-agent
        - Respecte les délais entre requêtes
        - Gestion d'erreurs réseau

        Code éthique et robuste.
        """

        code1, stdout1, stderr1, duration1 = self.run_mono_ask("ollama", step1_prompt)
        steps_results.append({
            "step": "web_scraping",
            "success": code1 == 0,
            "duration": duration1,
            "output_length": len(stdout1) if stdout1 else 0
        })

        self.assertEqual(code1, 0, f"Étape 1 échouée: {stderr1}")
        self.assertIn("requests", stdout1, "Doit utiliser requests")
        self.assertIn("beautifulsoup", stdout1.lower(), "Doit utiliser BeautifulSoup")
        print(f"   ✅ Étape 1 réussie ({duration1:.2f}s)")

        # ÉTAPE 2: Parser de contenu
        print("   🔍 Étape 2: Parser de contenu...")
        step2_prompt = """
        Écris un script content_parser.py qui:
        - Parse le HTML récupéré
        - Extrait titres, dates, auteurs
        - Nettoie le texte (whitespace, caractères spéciaux)
        - Structure en objets Python
        - Validation des données extraites

        Parser robuste avec regex.
        """

        code2, stdout2, stderr2, duration2 = self.run_mono_ask("ollama", step2_prompt)
        steps_results.append({
            "step": "content_parsing",
            "success": code2 == 0,
            "duration": duration2,
            "output_length": len(stdout2) if stdout2 else 0
        })

        self.assertEqual(code2, 0, f"Étape 2 échouée: {stderr2}")
        self.assertIn("re", stdout2, "Doit utiliser regex")
        print(f"   ✅ Étape 2 réussie ({duration2:.2f}s)")

        # ÉTAPE 3: Transformateur de données
        print("   🔄 Étape 3: Transformation données...")
        step3_prompt = """
        Écris un script data_transformer.py qui:
        - Normalise les formats de dates
        - Catégorise le contenu par thèmes
        - Calcule scores de pertinence
        - Déduplique les articles similaires
        - Enrichit avec métadonnées

        Transformations intelligentes.
        """

        code3, stdout3, stderr3, duration3 = self.run_mono_ask("ollama", step3_prompt)
        steps_results.append({
            "step": "data_transformation",
            "success": code3 == 0,
            "duration": duration3,
            "output_length": len(stdout3) if stdout3 else 0
        })

        self.assertEqual(code3, 0, f"Étape 3 échouée: {stderr3}")
        self.assertIn("datetime", stdout3, "Doit gérer les dates")
        print(f"   ✅ Étape 3 réussie ({duration3:.2f}s)")

        # ÉTAPE 4: Sauvegarde formatée
        print("   💾 Étape 4: Sauvegarde formatée...")
        step4_prompt = """
        Écris un script data_saver.py qui:
        - Sauvegarde en formats multiples (JSON, CSV, XML)
        - Compression automatique
        - Timestamping des fichiers
        - Backup des versions précédentes
        - Logs de sauvegarde

        Système de persistance robuste.
        """

        code4, stdout4, stderr4, duration4 = self.run_mono_ask("ollama", step4_prompt)
        steps_results.append({
            "step": "data_saving",
            "success": code4 == 0,
            "duration": duration4,
            "output_length": len(stdout4) if stdout4 else 0
        })

        workflow_duration = time.time() - workflow_start

        self.assertEqual(code4, 0, f"Étape 4 échouée: {stderr4}")
        self.assertIn("json", stdout4.lower(), "Doit sauvegarder en JSON")
        print(f"   ✅ Étape 4 réussie ({duration4:.2f}s)")

        # Enregistrer résultats
        self.workflow_results.append({
            "workflow": "scraper_parser_transform_save",
            "total_duration": workflow_duration,
            "steps": steps_results,
            "success": all(step["success"] for step in steps_results)
        })

        print(f"   🎯 WORKFLOW 3 COMPLET ({workflow_duration:.2f}s total)")

    def test_comparison_function_calling_vs_shell(self):
        """
        COMPARAISON: Function Calling vs Commands Shell
        Compare l'efficacité des deux approches
        """
        print("\n⚖️ COMPARAISON: Function Calling vs Shell Commands")

        # Test 1: Création de fichier
        print("   📁 Test création fichier...")

        # Méthode Function Calling (MonoCLI)
        fc_prompt = "Utilise les fonction tools pour créer un fichier hello.txt avec 'Hello World'"
        fc_code, fc_stdout, fc_stderr, fc_duration = self.run_mono_ask("ollama", fc_prompt)

        # Méthode Shell directe
        shell_cmd = "echo 'Hello World' > hello_shell.txt"
        shell_code, shell_stdout, shell_stderr, shell_duration = self.execute_shell_command(shell_cmd)

        comparison_results = {
            "function_calling": {
                "success": fc_code == 0,
                "duration": fc_duration,
                "approach": "AI-guided tool usage"
            },
            "shell_commands": {
                "success": shell_code == 0,
                "duration": shell_duration,
                "approach": "Direct shell execution"
            }
        }

        print(f"   Function Calling: {fc_duration:.2f}s ({'✅' if fc_code == 0 else '❌'})")
        print(f"   Shell Direct: {shell_duration:.2f}s ({'✅' if shell_code == 0 else '❌'})")

        # Test 2: Opérations complexes
        print("   🔧 Test opérations complexes...")

        fc_complex = "Crée une structure de projet avec dossiers src/, tests/, docs/ et fichier README.md"
        fc2_code, fc2_stdout, fc2_stderr, fc2_duration = self.run_mono_ask("ollama", fc_complex)

        shell_complex = "mkdir -p src tests docs && echo '# Project' > README.md"
        shell2_code, shell2_stdout, shell2_stderr, shell2_duration = self.execute_shell_command(shell_complex)

        comparison_results["complex_operations"] = {
            "function_calling": {
                "success": fc2_code == 0,
                "duration": fc2_duration,
                "intelligence": "High - understands intent"
            },
            "shell_commands": {
                "success": shell2_code == 0,
                "duration": shell2_duration,
                "intelligence": "Low - requires exact syntax"
            }
        }

        print(f"   Function Calling Complex: {fc2_duration:.2f}s ({'✅' if fc2_code == 0 else '❌'})")
        print(f"   Shell Complex: {shell2_duration:.2f}s ({'✅' if shell2_code == 0 else '❌'})")

        self.workflow_results.append({
            "workflow": "function_calling_vs_shell_comparison",
            "results": comparison_results
        })

    def tearDown(self):
        """Sauvegarde des résultats après chaque test"""
        # Mettre à jour le fichier de résultats JSON
        try:
            with open("/tmp/integration_results_agent10.json", "r") as f:
                results = json.load(f)

            # Ajouter les résultats de ce test
            if hasattr(self, 'workflow_results'):
                results["detailed_results"].extend(self.workflow_results)
                results["results"]["total_workflows"] += len(self.workflow_results)

                # Compter succès/échecs
                for workflow in self.workflow_results:
                    if workflow.get("success", False):
                        results["results"]["successful"] += 1
                    else:
                        results["results"]["failed"] += 1

            # Sauvegarder
            with open("/tmp/integration_results_agent10.json", "w") as f:
                json.dump(results, f, indent=2)

        except Exception as e:
            print(f"Erreur sauvegarde résultats: {e}")

def run_integration_tests():
    """Lance la suite complète de tests d'intégration"""
    print("=" * 80)
    print("🔄 TESTS INTÉGRATION END-TO-END - MonoCLI")
    print(f"📅 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("🤖 Agent: Integration & Workflow Tester")
    print("🎯 Mission: Workflows multi-étapes complexes")
    print("=" * 80)

    # Initialiser résultats
    start_time = time.time()

    # Créer suite de tests
    suite = unittest.TestLoader().loadTestsFromTestCase(TestIntegrationWorkflows)

    # Exécuter avec verbosité
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)

    total_duration = time.time() - start_time

    # Finaliser rapport JSON
    try:
        with open("/tmp/integration_results_agent10.json", "r") as f:
            final_results = json.load(f)

        final_results.update({
            "test_execution": {
                "total_duration": total_duration,
                "tests_run": result.testsRun,
                "failures": len(result.failures),
                "errors": len(result.errors),
                "completion_time": datetime.now().isoformat()
            }
        })

        with open("/tmp/integration_results_agent10.json", "w") as f:
            json.dump(final_results, f, indent=2)

    except Exception as e:
        print(f"Erreur finalisation résultats: {e}")

    print("=" * 80)
    print("📊 BILAN TESTS INTÉGRATION:")
    print(f"✅ Réussis: {result.testsRun - len(result.failures) - len(result.errors)}")
    print(f"❌ Échoués: {len(result.failures) + len(result.errors)}")
    print(f"⏱️  Durée totale: {total_duration:.2f}s")

    if result.failures:
        print("💥 ÉCHECS:")
        for test, traceback in result.failures:
            print(f"   - {test}")

    if result.errors:
        print("🚨 ERREURS:")
        for test, traceback in result.errors:
            print(f"   - {test}")

    success = len(result.failures) + len(result.errors) == 0
    if success:
        print("🎉 TOUS LES TESTS INTÉGRATION PASSENT!")
        print("🚀 Workflows end-to-end opérationnels")
    else:
        print("⚠️  CERTAINS WORKFLOWS ÉCHOUENT")

    print("=" * 80)
    print(f"📁 Résultats détaillés: /tmp/integration_results_agent10.json")
    return success

if __name__ == "__main__":
    success = run_integration_tests()
    sys.exit(0 if success else 1)