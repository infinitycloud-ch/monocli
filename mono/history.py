#!/usr/bin/env python3
"""
MonoCLI IA - Module d'historique et mémoire des actions
Sprint 8 : Instructions & Memoire - Intégration Sessions
Développeur : TOURNESOL1 - Équipe TMUX (refactor Sprint 8)
"""

import os
import json
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Optional

# Import du nouveau système de mémoire par session
try:
    from mono.adapters.memory.session_manager import SessionManager
    SESSION_MEMORY_AVAILABLE = True
except ImportError:
    SESSION_MEMORY_AVAILABLE = False

# Import du système d'itération automatique
try:
    from mono.adapters.iteration.retry_manager import RetryManager
    from mono.adapters.iteration.error_analyzer import ErrorAnalyzer
    RETRY_SYSTEM_AVAILABLE = True
except ImportError:
    RETRY_SYSTEM_AVAILABLE = False


class ActionLogger:
    """Gestionnaire d'historique des actions MonoCLI avec mémoire par session"""

    def __init__(self):
        self.history_dir = Path.home() / ".mono"
        self.history_file = self.history_dir / "history.log"
        self._ensure_directory()

        # Initialiser le gestionnaire de session si disponible
        self.session_manager = None
        if SESSION_MEMORY_AVAILABLE:
            try:
                self.session_manager = SessionManager()
                # Auto-créer une session si aucune n'est active
                if not self.session_manager.get_current_session():
                    self.session_manager.start_new_session()
            except Exception as e:
                import sys
                print(f"Warning: Session memory not available - {e}", file=sys.stderr)
                self.session_manager = None

        # Initialiser le gestionnaire de retry si disponible
        self.retry_manager = None
        self.error_analyzer = None
        if RETRY_SYSTEM_AVAILABLE:
            try:
                self.retry_manager = RetryManager()
                self.error_analyzer = ErrorAnalyzer()
            except Exception as e:
                import sys
                print(f"Warning: Retry system not available - {e}", file=sys.stderr)
                self.retry_manager = None
                self.error_analyzer = None

    def _ensure_directory(self):
        """Assurer que le répertoire ~/.mono existe"""
        self.history_dir.mkdir(exist_ok=True)

    def log_action(self, command: str, backend: Optional[str] = None,
                   prompt: Optional[str] = None, response: Optional[str] = None,
                   success: bool = True, error: Optional[str] = None, **kwargs):
        """
        Enregistrer une action dans le journal et la mémoire par session

        Args:
            command: Nom de la commande (ask, health, models, chat, bench, etc.)
            backend: Backend utilisé (ollama, mlx, groq)
            prompt: Prompt utilisé (pour ask, chat)
            response: Réponse IA (pour ask, chat)
            success: Statut de l'exécution
            error: Message d'erreur si échec
            **kwargs: Paramètres additionnels
        """
        try:
            # === LOGGING TRADITIONNEL (history.log) ===
            # Préparer l'entrée de journal
            log_entry = {
                "timestamp": datetime.now().isoformat(),
                "command": command,
                "success": success
            }

            # Ajouter les paramètres optionnels
            if backend:
                log_entry["backend"] = backend
            if prompt:
                # Limiter la taille du prompt pour éviter les logs trop volumineux
                log_entry["prompt"] = prompt[:200] + "..." if len(prompt) > 200 else prompt
            if response:
                # Limiter la taille de la réponse
                log_entry["response"] = response[:300] + "..." if len(response) > 300 else response
            if error:
                log_entry["error"] = error
            if kwargs:
                log_entry.update(kwargs)

            # Écrire dans le fichier de log traditionnel
            with open(self.history_file, 'a', encoding='utf-8') as f:
                f.write(json.dumps(log_entry, ensure_ascii=False) + '\n')

            # === NOUVEAU SYSTÈME DE MÉMOIRE PAR SESSION ===
            if self.session_manager:
                try:
                    self.session_manager.log_command(
                        command=command,
                        backend=backend,
                        success=success,
                        response=response,  # Réponse complète dans la session
                        error=error,
                        **kwargs
                    )
                except Exception as session_error:
                    import sys
                    print(f"Warning: Session logging failed - {session_error}", file=sys.stderr)

        except Exception as e:
            # En cas d'erreur de journalisation, ne pas interrompre l'exécution
            import sys
            print(f"Warning: Could not log action - {e}", file=sys.stderr)

    def get_history(self, limit: int = 50) -> list:
        """
        Récupérer l'historique des actions

        Args:
            limit: Nombre maximum d'entrées à retourner

        Returns:
            Liste des actions récentes
        """
        if not self.history_file.exists():
            return []

        try:
            entries = []
            with open(self.history_file, 'r', encoding='utf-8') as f:
                lines = f.readlines()
                # Prendre les dernières lignes
                for line in lines[-limit:]:
                    line = line.strip()
                    if line:
                        entries.append(json.loads(line))
            return entries
        except Exception as e:
            import sys
            print(f"Warning: Could not read history - {e}", file=sys.stderr)
            return []

    def clear_history(self):
        """Vider l'historique des actions"""
        try:
            if self.history_file.exists():
                self.history_file.unlink()
        except Exception as e:
            import sys
            print(f"Warning: Could not clear history - {e}", file=sys.stderr)


# Instance globale du logger
action_logger = ActionLogger()


def log_command(command: str, **kwargs):
    """Helper function pour logger une commande"""
    action_logger.log_action(command, **kwargs)


def get_session_manager():
    """Obtenir le gestionnaire de session actuel"""
    return action_logger.session_manager


def get_current_session_id():
    """Obtenir l'ID de la session courante"""
    if action_logger.session_manager:
        return action_logger.session_manager.get_current_session()
    return None


def start_new_session():
    """Démarrer une nouvelle session"""
    if action_logger.session_manager:
        return action_logger.session_manager.start_new_session()
    return None


def get_session_summary(session_id=None):
    """Obtenir un résumé de session"""
    if action_logger.session_manager:
        return action_logger.session_manager.get_session_summary(session_id)
    return None


def list_sessions(limit=10):
    """Lister les sessions disponibles"""
    if action_logger.session_manager:
        return action_logger.session_manager.list_sessions(limit)
    return []


# === FONCTIONS SYSTÈME DE RETRY ===

def execute_with_retry(command_func, command_name, *args, **kwargs):
    """Exécuter une commande avec retry automatique"""
    if action_logger.retry_manager:
        context = kwargs.pop('_retry_context', {})
        return action_logger.retry_manager.execute_with_retry(
            command_func, command_name, args, kwargs, context
        )
    else:
        # Fallback sans retry
        try:
            result = command_func(*args, **kwargs)
            return {'success': True, 'result': result, 'attempts': 1}
        except Exception as e:
            return {'success': False, 'error': str(e), 'attempts': 1}


def get_retry_suggestion(error_msg, command_name=None, context=None):
    """Obtenir une suggestion de retry pour une erreur"""
    if action_logger.error_analyzer:
        return action_logger.error_analyzer.analyze_error(error_msg, command_name, context)
    return None


def analyze_error(error_msg, command_name=None, context=None):
    """Analyser une erreur et proposer des solutions"""
    if action_logger.error_analyzer:
        return action_logger.error_analyzer.analyze_error(error_msg, command_name, context)
    return None


def format_retry_report(retry_result):
    """Formater un rapport de retry pour affichage"""
    if action_logger.retry_manager:
        return action_logger.retry_manager.format_retry_report(retry_result)
    return str(retry_result)


def get_retry_manager():
    """Obtenir l'instance du retry manager"""
    return action_logger.retry_manager


def is_retry_available():
    """Vérifier si le système de retry est disponible"""
    return RETRY_SYSTEM_AVAILABLE and action_logger.retry_manager is not None