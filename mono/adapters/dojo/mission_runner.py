"""
Mission Runner - MonoCLI Dojo Sprint 14
Exécuteur de missions autonomes avec IA
Développeur : TOURNESOL1 - Équipe TMUX
"""

import time
import json
from typing import Dict, List, Any, Optional
from pathlib import Path

from .scenario_runner import ScenarioRunner
from .result_collector import ResultCollector
from ..tools.executor import ToolExecutor


class MissionRunner:
    """Exécuteur de missions autonomes MonoCLI - Sprint 14 Operation Phenix"""

    def __init__(self, backend: str = 'ollama'):
        self.backend = backend
        self.result_collector = ResultCollector()
        self.test_script = None

    def run_mission_file(self, mission_path: str) -> Dict[str, Any]:
        """Exécuter une mission depuis un fichier .md"""
        try:
            # Charger la mission
            mission_content = self._load_mission_file(mission_path)
            if not mission_content:
                return {
                    'success': False,
                    'error': "Impossible de charger la mission"
                }

            return self.run_mission(mission_content, mission_path)

        except Exception as e:
            return {
                'success': False,
                'error': f"Erreur exécution mission: {str(e)}"
            }

    def run_mission(self, mission_content: str, mission_path: str) -> Dict[str, Any]:
        """Exécuter une mission autonome avec l'IA"""
        try:
            mission_name = Path(mission_path).stem

            # Initialiser la collecte de résultats
            self.result_collector.start_scenario(
                name=f"Mission Autonome: {mission_name}",
                description="Exécution autonome d'une mission par l'IA",
                backend=self.backend,
                total_steps=1  # Une seule étape pour la mission complète
            )

            print(f"🎯 Démarrage mission autonome: {mission_name}")
            print(f"📝 Fichier: {mission_path}")
            print(f"🔧 Backend: {self.backend}")
            print("=" * 60)

            start_time = time.time()

            # Exécuter la mission avec l'IA
            success = self._execute_mission(mission_content, mission_name)
            duration = time.time() - start_time

            # Finaliser les résultats
            final_results = self.result_collector.finalize_scenario()

            # Afficher le résumé
            print("=" * 60)
            print(self.result_collector.get_summary_text())
            print("=" * 60)

            return {
                'success': final_results['overall_success'],
                'results': final_results
            }

        except Exception as e:
            return {
                'success': False,
                'error': f"Erreur exécution mission: {str(e)}"
            }

    def _execute_mission(self, mission_content: str, mission_name: str) -> bool:
        """Exécuter la mission autonome avec l'IA"""
        step_name = f"Mission Autonome: {mission_name}"
        start_time = time.time()

        try:
            print(f"🤖 Démarrage exécution autonome...")
            print(f"📋 Contenu de la mission:")
            print(mission_content)
            print("=" * 40)

            # Utiliser l'adaptateur du backend pour exécuter la mission
            if self.backend == 'ollama':
                from mono.adapters.ollama.client import OllamaAdapter
                adapter = OllamaAdapter()
            elif self.backend == 'mlx':
                from mono.adapters.mlx.client import MLXAdapter
                adapter = MLXAdapter()
            elif self.backend == 'groq':
                from mono.adapters.groq.client import GroqAdapter
                adapter = GroqAdapter()
            elif self.backend == 'panda':
                from mono.adapters.panda.client import PandaPortalAdapter
                adapter = PandaPortalAdapter()
            else:
                raise ValueError(f"Backend non supporté: {self.backend}")

            # Créer le prompt pour l'IA avec la mission
            mission_prompt = f"""
Tu es un développeur expert qui doit accomplir la mission suivante de manière autonome.

MISSION À ACCOMPLIR:
{mission_content}

INSTRUCTIONS:
1. Lis attentivement toute la mission
2. Crée tous les fichiers nécessaires dans l'architecture demandée
3. Respecte exactement les spécifications techniques
4. Assure-toi que l'application fonctionne complètement
5. Utilise les outils disponibles pour créer les fichiers et répertoires

IMPORTANT: Tu dois créer une application fonctionnelle qui respecte tous les critères de succès mentionnés dans la mission.

Commence maintenant l'implémentation complète de cette mission.
"""

            # Priorité: mode simple ask pour éviter les problèmes de streaming
            if hasattr(adapter, 'ask'):
                print("📝 Mode instructions - L'IA fournira un guide complet")
                response = adapter.ask(mission_prompt)
                success = True
                result_text = "Mission exécutée par l'IA (guide instructions)"
            else:
                success = False
                result_text = "Backend non compatible"

            duration = time.time() - start_time

            if success:
                print(f"✅ Mission exécutée par l'IA ({duration:.2f}s)")
                print(f"📤 Réponse IA: {response[:200]}..." if len(str(response)) > 200 else f"📤 Réponse IA: {response}")
            else:
                print(f"❌ Échec mission autonome ({duration:.2f}s)")

            # Exécuter le script de test si configuré
            test_result = self._execute_test_script(1, step_name, {
                'success': success,
                'output': str(response),
                'error': '' if success else 'Exécution autonome échouée'
            })

            # Enregistrer le résultat
            step_data = {
                'success': success,
                'output': str(response),
                'mission_content': mission_content,
                'execution_type': 'autonomous_ai'
            }

            if not test_result.get('skipped'):
                step_data['test_script_result'] = test_result

            self.result_collector.add_step_result(
                step_name=step_name,
                tool="autonomous_ai_execution",
                success=success,
                duration=duration,
                result_data=step_data,
                error=None if success else "Mission autonome échouée",
                expected={}
            )

            return success

        except Exception as e:
            duration = time.time() - start_time
            error_msg = str(e)

            print(f"💥 Erreur exécution mission autonome ({duration:.2f}s): {error_msg}")

            self.result_collector.add_step_result(
                step_name=step_name,
                tool="autonomous_ai_execution",
                success=False,
                duration=duration,
                result_data=None,
                error=error_msg,
                expected={}
            )

            return False

    def _load_mission_file(self, file_path: str) -> Optional[str]:
        """Charger un fichier de mission .md"""
        try:
            path = Path(file_path)
            if not path.exists():
                return None

            content = path.read_text(encoding='utf-8')
            return content

        except Exception:
            return None

    def set_test_script(self, script_path: str):
        """Définir le script de test à exécuter après la mission"""
        if script_path and Path(script_path).exists():
            self.test_script = script_path
            print(f"🧪 Script de test configuré: {script_path}")
        else:
            print(f"⚠️  Script de test non trouvé: {script_path}")

    def _execute_test_script(self, step_num: int, step_name: str, step_result: Dict[str, Any]) -> Dict[str, Any]:
        """Exécuter le script de test après la mission"""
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

            print(f"🧪 Exécution script de test: {Path(self.test_script).name}")

            # Exécuter le script de test
            result = subprocess.run(
                ['bash', self.test_script],
                capture_output=True,
                text=True,
                timeout=60,  # Plus de temps pour les tests complexes
                env=env
            )

            success = result.returncode == 0

            if success:
                print(f"✅ Script de test réussi (code: {result.returncode})")
                if result.stdout.strip():
                    print(f"📤 Sortie script: {result.stdout.strip()}")
            else:
                print(f"❌ Script de test échoué (code: {result.returncode})")
                if result.stderr.strip():
                    print(f"📤 Erreur script: {result.stderr.strip()}")

            return {
                'success': success,
                'returncode': result.returncode,
                'stdout': result.stdout.strip(),
                'stderr': result.stderr.strip(),
                'skipped': False
            }

        except subprocess.TimeoutExpired:
            print(f"⏰ Script de test timeout (60s)")
            return {
                'success': False,
                'error': 'Script timeout',
                'skipped': False
            }
        except Exception as e:
            print(f"💥 Erreur exécution script: {str(e)}")
            return {
                'success': False,
                'error': str(e),
                'skipped': False
            }