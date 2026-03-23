"""
Result Collector - MonoCLI Dojo
Collecteur de résultats d'exécution de scénarios
Développeur : TOURNESOL1 - Équipe TMUX
"""

import json
import time
from typing import Dict, List, Any, Optional
from datetime import datetime
from pathlib import Path


class ResultCollector:
    """Collecteur de résultats d'exécution de scénarios"""

    def __init__(self):
        self.results = {
            'scenario_name': '',
            'scenario_description': '',
            'backend': '',
            'start_time': '',
            'end_time': '',
            'duration': 0.0,
            'total_steps': 0,
            'successful_steps': 0,
            'failed_steps': 0,
            'skipped_steps': 0,
            'success_rate': 0.0,
            'overall_success': False,
            'steps': [],
            'summary': '',
            'errors': [],
            'warnings': []
        }
        self.start_timestamp = None

    def start_scenario(self, name: str, description: str, backend: str, total_steps: int):
        """Démarrer la collecte pour un scénario"""
        self.start_timestamp = time.time()
        self.results.update({
            'scenario_name': name,
            'scenario_description': description,
            'backend': backend,
            'start_time': datetime.now().isoformat(),
            'total_steps': total_steps,
            'steps': []
        })

    def add_step_result(self, step_name: str, tool: str, success: bool,
                       duration: float, result_data: Any = None,
                       error: str = None, expected: Dict = None):
        """Ajouter le résultat d'une étape"""
        step_result = {
            'step_number': len(self.results['steps']) + 1,
            'name': step_name,
            'tool': tool,
            'success': success,
            'duration': duration,
            'timestamp': datetime.now().isoformat(),
            'result': result_data,
            'error': error,
            'expected': expected,
            'expectations_met': None
        }

        # Vérifier les expectatives si définies
        if expected and result_data:
            step_result['expectations_met'] = self._check_expectations(result_data, expected)

        self.results['steps'].append(step_result)

        # Mettre à jour les compteurs
        if success:
            self.results['successful_steps'] += 1
        else:
            self.results['failed_steps'] += 1
            self.results['errors'].append(f"Étape {step_result['step_number']} ({step_name}): {error}")

    def add_skipped_step(self, step_name: str, tool: str, reason: str):
        """Ajouter une étape ignorée"""
        step_result = {
            'step_number': len(self.results['steps']) + 1,
            'name': step_name,
            'tool': tool,
            'success': False,
            'duration': 0.0,
            'timestamp': datetime.now().isoformat(),
            'result': None,
            'error': f"Étape ignorée: {reason}",
            'expected': None,
            'expectations_met': None,
            'skipped': True
        }

        self.results['steps'].append(step_result)
        self.results['skipped_steps'] += 1

    def finalize_scenario(self) -> Dict[str, Any]:
        """Finaliser la collecte et calculer les métriques finales"""
        if self.start_timestamp:
            self.results['duration'] = time.time() - self.start_timestamp
            self.results['end_time'] = datetime.now().isoformat()

        # Calculer le taux de succès
        executed_steps = self.results['successful_steps'] + self.results['failed_steps']
        if executed_steps > 0:
            self.results['success_rate'] = self.results['successful_steps'] / executed_steps
        else:
            self.results['success_rate'] = 0.0

        # Déterminer le succès global
        self.results['overall_success'] = (
            self.results['failed_steps'] == 0 and
            self.results['successful_steps'] > 0
        )

        # Générer le résumé
        self.results['summary'] = self._generate_summary()

        return self.results.copy()

    def save_to_file(self, output_path: str):
        """Sauvegarder les résultats dans un fichier JSON"""
        try:
            path = Path(output_path)
            path.parent.mkdir(parents=True, exist_ok=True)

            with open(path, 'w', encoding='utf-8') as f:
                json.dump(self.results, f, indent=2, ensure_ascii=False)

        except Exception as e:
            self.results['errors'].append(f"Erreur sauvegarde: {str(e)}")

    def get_summary_text(self) -> str:
        """Obtenir un résumé textuel des résultats"""
        return self.results.get('summary', 'Aucun résumé disponible')

    def _check_expectations(self, result: Any, expected: Dict) -> bool:
        """Vérifier si les expectatives sont respectées"""
        try:
            # Vérifier le succès attendu
            if 'success' in expected:
                if isinstance(result, dict) and 'success' in result:
                    if result['success'] != expected['success']:
                        return False

            # Vérifier les contenus attendus
            if 'contains' in expected and isinstance(expected['contains'], list):
                result_str = str(result).lower()
                for expected_content in expected['contains']:
                    if expected_content.lower() not in result_str:
                        return False

            # Vérifier les contenus à ne pas avoir
            if 'not_contains' in expected and isinstance(expected['not_contains'], list):
                result_str = str(result).lower()
                for forbidden_content in expected['not_contains']:
                    if forbidden_content.lower() in result_str:
                        return False

            # Vérifier la présence de champs
            if 'has_fields' in expected and isinstance(result, dict):
                for field in expected['has_fields']:
                    if field not in result:
                        return False

            return True

        except Exception:
            return False

    def _generate_summary(self) -> str:
        """Générer un résumé textuel des résultats"""
        total = self.results['total_steps']
        success = self.results['successful_steps']
        failed = self.results['failed_steps']
        skipped = self.results['skipped_steps']
        rate = self.results['success_rate']
        duration = self.results['duration']

        summary = f"Scénario '{self.results['scenario_name']}' "

        if self.results['overall_success']:
            summary += "✅ RÉUSSI"
        else:
            summary += "❌ ÉCHOUÉ"

        summary += f"\n📊 Résultats: {success}/{total} étapes réussies ({rate:.1%})"

        if failed > 0:
            summary += f"\n❌ {failed} étapes échouées"

        if skipped > 0:
            summary += f"\n⏭️ {skipped} étapes ignorées"

        summary += f"\n⏱️ Durée: {duration:.2f}s"
        summary += f"\n🔧 Backend: {self.results['backend']}"

        return summary