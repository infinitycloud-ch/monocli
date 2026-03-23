"""
Gestionnaire de retry automatique pour MonoCLI
Sprint 9 - Boucle d'itération automatique
Développeur : TOURNESOL1 - Équipe TMUX
"""

import time
import threading
import logging
from datetime import datetime
from typing import Dict, Any, Optional, Callable, List, Tuple
from pathlib import Path

from .error_analyzer import ErrorAnalyzer


class RetryManager:
    """Gestionnaire intelligent de retry avec analyse d'erreur"""

    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.error_analyzer = ErrorAnalyzer()
        self.retry_history_dir = Path.home() / ".mono" / "retry_logs"
        self.retry_history_dir.mkdir(parents=True, exist_ok=True)
        self.lock = threading.Lock()

        # Configuration globale
        self.global_config = {
            'max_total_retries': 5,
            'max_retry_duration': 300,  # 5 minutes max
            'enable_logging': True,
            'auto_adjust_parameters': True
        }

    def execute_with_retry(self, command_func: Callable, command_name: str,
                          args: tuple = (), kwargs: dict = None,
                          context: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Exécuter une commande avec retry automatique intelligent

        Args:
            command_func: Fonction à exécuter
            command_name: Nom de la commande pour logging
            args: Arguments positionnels
            kwargs: Arguments nommés
            context: Contexte additionnel pour l'analyse

        Returns:
            Résultat d'exécution avec métadonnées de retry
        """
        if kwargs is None:
            kwargs = {}
        if context is None:
            context = {}

        start_time = datetime.now()
        attempt = 0
        retry_log = []
        total_delay = 0.0

        self.logger.info(f"Début exécution avec retry: {command_name}")

        while attempt < self.global_config['max_total_retries']:
            attempt += 1

            try:
                # Exécuter la commande
                attempt_start = time.time()
                result = command_func(*args, **kwargs)
                execution_time = time.time() - attempt_start

                # Succès !
                success_result = {
                    'success': True,
                    'result': result,
                    'attempts': attempt,
                    'total_delay': total_delay,
                    'execution_time': execution_time,
                    'retry_log': retry_log,
                    'command': command_name,
                    'timestamp': start_time.isoformat()
                }

                self._log_retry_success(command_name, success_result)
                self.logger.info(f"Commande {command_name} réussie après {attempt} tentative(s)")

                return success_result

            except Exception as e:
                error_msg = str(e)
                self.logger.warning(f"Tentative {attempt} échouée: {error_msg}")

                # Analyser l'erreur
                error_analysis = self.error_analyzer.analyze_error(
                    error_msg, command_name, context
                )

                retry_entry = {
                    'attempt': attempt,
                    'error': error_msg,
                    'error_analysis': error_analysis,
                    'timestamp': datetime.now().isoformat()
                }

                # Déterminer si on doit réessayer
                should_retry, delay = self.error_analyzer.should_retry(
                    error_analysis, attempt - 1
                )

                # Vérifier les limites globales
                elapsed = (datetime.now() - start_time).total_seconds()
                if elapsed + delay > self.global_config['max_retry_duration']:
                    should_retry = False
                    retry_entry['skip_reason'] = 'Durée maximale dépassée'

                retry_entry['should_retry'] = should_retry
                retry_entry['delay'] = delay
                retry_log.append(retry_entry)

                if not should_retry:
                    # Échec définitif
                    failure_result = {
                        'success': False,
                        'error': error_msg,
                        'error_analysis': error_analysis,
                        'attempts': attempt,
                        'total_delay': total_delay,
                        'retry_log': retry_log,
                        'command': command_name,
                        'timestamp': start_time.isoformat(),
                        'final_failure': True
                    }

                    self._log_retry_failure(command_name, failure_result)
                    self.logger.error(f"Échec définitif pour {command_name} après {attempt} tentative(s)")

                    return failure_result

                # Attendre avant retry
                if delay > 0:
                    self.logger.info(f"Attente {delay:.1f}s avant retry {attempt + 1}")
                    time.sleep(delay)
                    total_delay += delay

        # Trop de tentatives
        timeout_result = {
            'success': False,
            'error': f"Nombre maximum de tentatives atteint ({attempt})",
            'attempts': attempt,
            'total_delay': total_delay,
            'retry_log': retry_log,
            'command': command_name,
            'timestamp': start_time.isoformat(),
            'timeout_failure': True
        }

        self._log_retry_failure(command_name, timeout_result)
        self.logger.error(f"Timeout retry pour {command_name}")

        return timeout_result

    def get_retry_suggestion(self, error_msg: str, command_name: str = None,
                           context: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Obtenir une suggestion de retry sans exécution

        Returns:
            Analyse et recommandations
        """
        error_analysis = self.error_analyzer.analyze_error(
            error_msg, command_name, context
        )

        should_retry, delay = self.error_analyzer.should_retry(error_analysis, 0)

        return {
            'error_analysis': error_analysis,
            'recommendation': {
                'should_retry': should_retry,
                'suggested_delay': delay,
                'summary': self.error_analyzer.get_retry_summary(error_analysis)
            },
            'timestamp': datetime.now().isoformat()
        }

    def format_retry_report(self, retry_result: Dict[str, Any]) -> str:
        """Formater un rapport de retry pour affichage"""
        if retry_result.get('success'):
            return self._format_success_report(retry_result)
        else:
            return self._format_failure_report(retry_result)

    def _format_success_report(self, result: Dict[str, Any]) -> str:
        """Formater un rapport de succès"""
        attempts = result.get('attempts', 1)
        delay = result.get('total_delay', 0)

        if attempts == 1:
            return "✅ Succès du premier coup"
        else:
            return f"✅ Succès après {attempts} tentatives (délai total: {delay:.1f}s)"

    def _format_failure_report(self, result: Dict[str, Any]) -> str:
        """Formater un rapport d'échec avec suggestions"""
        attempts = result.get('attempts', 0)
        error_analysis = result.get('error_analysis', {})

        report = f"❌ Échec après {attempts} tentative(s)\n"

        if error_analysis:
            severity = error_analysis.get('severity', 'unknown')
            category = error_analysis.get('category', 'unknown')

            report += f"📊 Type: {category} (gravité: {severity})\n"

            suggestions = error_analysis.get('suggestions', [])
            if suggestions:
                report += "💡 Suggestions:\n"
                for i, suggestion in enumerate(suggestions[:3], 1):
                    report += f"   {i}. {suggestion}\n"

        return report.rstrip()

    def get_retry_stats(self, command_name: str = None,
                       last_hours: int = 24) -> Dict[str, Any]:
        """Obtenir des statistiques de retry"""
        # Implémentation basique - peut être étendue
        return {
            'total_retries': 0,
            'success_rate': 0.0,
            'average_attempts': 0.0,
            'command_filter': command_name,
            'period_hours': last_hours,
            'note': 'Statistiques détaillées à implémenter'
        }

    def _log_retry_success(self, command_name: str, result: Dict[str, Any]):
        """Logger un succès de retry"""
        if not self.global_config['enable_logging']:
            return

        log_file = self.retry_history_dir / f"retry_success_{datetime.now().strftime('%Y-%m-%d')}.log"

        try:
            with open(log_file, 'a', encoding='utf-8') as f:
                f.write(f"{datetime.now().isoformat()} SUCCESS {command_name} "
                       f"attempts={result['attempts']} delay={result['total_delay']:.1f}s\n")
        except Exception as e:
            self.logger.warning(f"Could not log retry success: {e}")

    def _log_retry_failure(self, command_name: str, result: Dict[str, Any]):
        """Logger un échec de retry"""
        if not self.global_config['enable_logging']:
            return

        log_file = self.retry_history_dir / f"retry_failure_{datetime.now().strftime('%Y-%m-%d')}.log"

        try:
            with open(log_file, 'a', encoding='utf-8') as f:
                error = result.get('error', 'Unknown error')[:100]
                f.write(f"{datetime.now().isoformat()} FAILURE {command_name} "
                       f"attempts={result['attempts']} error=\"{error}\"\n")
        except Exception as e:
            self.logger.warning(f"Could not log retry failure: {e}")

    def configure(self, **config):
        """Configurer le gestionnaire de retry"""
        self.global_config.update(config)
        self.logger.info(f"Retry manager configured: {config}")


# Instance globale
retry_manager = RetryManager()