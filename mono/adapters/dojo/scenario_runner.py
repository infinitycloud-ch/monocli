"""
Scenario Runner - MonoCLI Dojo
Exécuteur de scénarios de test automatisés
Développeur : TOURNESOL1 - Équipe TMUX
"""

import time
import json
from typing import Dict, List, Any, Optional
from pathlib import Path

from .scenario_validator import ScenarioValidator
from .result_collector import ResultCollector
from ..tools.executor import ToolExecutor


class ScenarioRunner:
    """Exécuteur de scénarios de test MonoCLI"""

    def __init__(self, backend: str = 'ollama'):
        self.backend = backend
        self.validator = ScenarioValidator()
        self.result_collector = ResultCollector()
        self.tool_executor = ToolExecutor()
        self.test_script = None

    def run_scenario_file(self, scenario_path: str) -> Dict[str, Any]:
        """Exécuter un scénario depuis un fichier"""
        try:
            # Valider le scénario
            is_valid, errors, warnings = self.validator.validate_file(scenario_path)

            if not is_valid:
                return {
                    'success': False,
                    'error': f"Scénario invalide: {'; '.join(errors)}",
                    'warnings': warnings
                }

            # Charger le scénario
            scenario = self._load_scenario_file(scenario_path)
            if not scenario:
                return {
                    'success': False,
                    'error': "Impossible de charger le scénario"
                }

            return self.run_scenario(scenario)

        except Exception as e:
            return {
                'success': False,
                'error': f"Erreur exécution scénario: {str(e)}"
            }

    def run_scenario(self, scenario: Dict[str, Any]) -> Dict[str, Any]:
        """Exécuter un scénario depuis un dictionnaire"""
        try:
            # Initialiser la collecte de résultats
            name = scenario.get('name', 'Scénario sans nom')
            description = scenario.get('description', '')
            backend = scenario.get('backend', self.backend)
            steps = scenario.get('steps', [])

            self.result_collector.start_scenario(name, description, backend, len(steps))

            print(f"🚀 Démarrage du scénario: {name}")
            print(f"📝 Description: {description}")
            print(f"🔧 Backend: {backend}")
            print(f"📊 {len(steps)} étapes à exécuter\n")

            # Exécuter chaque étape
            for i, step in enumerate(steps):
                step_num = i + 1
                print(f"▶️ Étape {step_num}/{len(steps)}: {step.get('name', 'Sans nom')}")

                success = self._execute_step(step, step_num)

                if not success and step.get('critical', True):
                    print(f"💥 Arrêt du scénario - étape critique échouée")
                    break

                print()  # Ligne vide entre les étapes

            # Finaliser les résultats
            final_results = self.result_collector.finalize_scenario()

            # Afficher le résumé
            print("="*60)
            print(self.result_collector.get_summary_text())
            print("="*60)

            return {
                'success': final_results['overall_success'],
                'results': final_results
            }

        except Exception as e:
            return {
                'success': False,
                'error': f"Erreur exécution: {str(e)}"
            }

    def _execute_step(self, step: Dict[str, Any], step_num: int) -> bool:
        """Exécuter une étape individuelle"""
        step_name = step.get('name', f'Étape {step_num}')
        tool = step.get('tool')
        args = step.get('args', {})
        expected = step.get('expect', {})

        start_time = time.time()

        try:
            # Exécuter l'outil
            print(f"  🔧 Outil: {tool}")
            if args:
                print(f"  📋 Arguments: {json.dumps(args, ensure_ascii=False)}")

            result = self.tool_executor.execute_tool(tool, args)
            duration = time.time() - start_time

            success = result.get('success', False)

            if success:
                print(f"  ✅ Succès ({duration:.2f}s)")
                if result.get('output'):
                    print(f"  📤 Sortie: {result['output']}")
            else:
                print(f"  ❌ Échec ({duration:.2f}s)")
                if result.get('error'):
                    print(f"  📤 Erreur: {result['error']}")

            # Vérifier les expectatives
            if expected:
                expectations_met = self._check_expectations(result, expected)
                if not expectations_met:
                    print(f"  ⚠️ Expectatives non respectées")
                    success = False

            # Exécuter le script de test si configuré
            test_result = self._execute_test_script(step_num, step_name, result)

            # Enregistrer le résultat avec les données du script de test
            step_data = result.copy()
            if not test_result.get('skipped'):
                step_data['test_script_result'] = test_result

            self.result_collector.add_step_result(
                step_name=step_name,
                tool=tool,
                success=success,
                duration=duration,
                result_data=step_data,
                error=result.get('error') if not success else None,
                expected=expected
            )

            return success

        except Exception as e:
            duration = time.time() - start_time
            error_msg = str(e)

            print(f"  💥 Erreur d'exécution ({duration:.2f}s): {error_msg}")

            self.result_collector.add_step_result(
                step_name=step_name,
                tool=tool,
                success=False,
                duration=duration,
                result_data=None,
                error=error_msg,
                expected=expected
            )

            return False

    def _check_expectations(self, result: Dict[str, Any], expected: Dict[str, Any]) -> bool:
        """Vérifier les expectatives d'une étape"""
        try:
            # Vérifier le succès attendu
            if 'success' in expected:
                if result.get('success') != expected['success']:
                    return False

            # Vérifier les contenus attendus dans la sortie
            if 'contains' in expected and isinstance(expected['contains'], list):
                output = str(result.get('output', '')).lower()
                for expected_content in expected['contains']:
                    if expected_content.lower() not in output:
                        return False

            # Vérifier les contenus à ne pas avoir
            if 'not_contains' in expected and isinstance(expected['not_contains'], list):
                output = str(result.get('output', '')).lower()
                for forbidden_content in expected['not_contains']:
                    if forbidden_content.lower() in output:
                        return False

            return True

        except Exception:
            return False

    def _load_scenario_file(self, file_path: str) -> Optional[Dict[str, Any]]:
        """Charger un fichier de scénario"""
        try:
            path = Path(file_path)
            content = path.read_text(encoding='utf-8')

            if path.suffix.lower() in ['.yaml', '.yml']:
                import yaml
                return yaml.safe_load(content)
            elif path.suffix.lower() == '.json':
                return json.loads(content)
            else:
                return None

        except Exception:
            return None

    def list_scenarios(self, scenarios_dir: str = None) -> List[str]:
        """Lister les scénarios disponibles"""
        if not scenarios_dir:
            # Chercher dans le répertoire scenarios à la racine du projet
            current_file = Path(__file__)
            project_root = current_file.parent.parent.parent.parent
            scenarios_dir = project_root / 'scenarios'

        scenarios = []
        scenarios_path = Path(scenarios_dir)

        if scenarios_path.exists():
            for file_path in scenarios_path.rglob('*.yaml'):
                scenarios.append(str(file_path.relative_to(scenarios_path)))
            for file_path in scenarios_path.rglob('*.yml'):
                scenarios.append(str(file_path.relative_to(scenarios_path)))
            for file_path in scenarios_path.rglob('*.json'):
                scenarios.append(str(file_path.relative_to(scenarios_path)))

        return sorted(scenarios)

    def set_test_script(self, script_path: str):
        """Définir le script de test à exécuter après chaque étape"""
        if script_path and Path(script_path).exists():
            self.test_script = script_path
            print(f"🧪 Script de test configuré: {script_path}")
        else:
            print(f"⚠️  Script de test non trouvé: {script_path}")

    def _execute_test_script(self, step_num: int, step_name: str, step_result: Dict[str, Any]) -> Dict[str, Any]:
        """Exécuter le script de test après une étape"""
        if not self.test_script:
            return {'success': True, 'skipped': True}

        try:
            import subprocess
            import os

            # Préparer les variables d'environnement pour le script
            env = os.environ.copy()
            env.update({
                'DOJO_STEP_NUMBER': str(step_num),
                'DOJO_STEP_NAME': step_name,
                'DOJO_STEP_SUCCESS': 'true' if step_result.get('success') else 'false',
                'DOJO_STEP_OUTPUT': step_result.get('output', ''),
                'DOJO_STEP_ERROR': step_result.get('error', ''),
                'DOJO_BACKEND': self.backend
            })

            print(f"  🧪 Exécution script de test: {Path(self.test_script).name}")

            # Exécuter le script de test
            result = subprocess.run(
                ['bash', self.test_script],
                capture_output=True,
                text=True,
                timeout=30,
                env=env
            )

            success = result.returncode == 0

            if success:
                print(f"  ✅ Script de test réussi (code: {result.returncode})")
                if result.stdout.strip():
                    print(f"  📤 Sortie script: {result.stdout.strip()}")
            else:
                print(f"  ❌ Script de test échoué (code: {result.returncode})")
                if result.stderr.strip():
                    print(f"  📤 Erreur script: {result.stderr.strip()}")

            return {
                'success': success,
                'returncode': result.returncode,
                'stdout': result.stdout.strip(),
                'stderr': result.stderr.strip(),
                'skipped': False
            }

        except subprocess.TimeoutExpired:
            print(f"  ⏰ Script de test timeout (30s)")
            return {
                'success': False,
                'error': 'Script timeout',
                'skipped': False
            }
        except Exception as e:
            print(f"  💥 Erreur exécution script: {str(e)}")
            return {
                'success': False,
                'error': str(e),
                'skipped': False
            }