"""
Analyseur d'erreurs intelligent pour MonoCLI
Sprint 9 - Boucle d'itération automatique
Développeur : TOURNESOL1 - Équipe TMUX
"""

import re
import logging
from typing import Dict, Any, Optional, List, Tuple
from datetime import datetime


class ErrorAnalyzer:
    """Analyseur intelligent d'erreurs avec suggestions de correction"""

    def __init__(self):
        self.logger = logging.getLogger(__name__)

        # Patterns d'erreurs communes et leurs solutions
        self.error_patterns = {
            'connection_error': {
                'patterns': [
                    r'connection.*refused',
                    r'connection.*timeout',
                    r'unable to connect',
                    r'network.*unreachable',
                    r'no route to host'
                ],
                'category': 'connectivity',
                'severity': 'high',
                'retry_delay': 5.0,
                'max_retries': 3,
                'suggestions': [
                    'Vérifier la connectivité réseau',
                    'Vérifier que le service est démarré',
                    'Attendre et réessayer'
                ]
            },
            'timeout_error': {
                'patterns': [
                    r'timeout',
                    r'timed out',
                    r'request.*timeout',
                    r'read.*timeout'
                ],
                'category': 'timeout',
                'severity': 'medium',
                'retry_delay': 2.0,
                'max_retries': 2,
                'suggestions': [
                    'Augmenter le timeout',
                    'Vérifier la charge système',
                    'Réessayer avec délai'
                ]
            },
            'permission_error': {
                'patterns': [
                    r'permission denied',
                    r'access denied',
                    r'unauthorized',
                    r'forbidden',
                    r'not allowed'
                ],
                'category': 'permission',
                'severity': 'high',
                'retry_delay': 0,
                'max_retries': 0,
                'suggestions': [
                    'Vérifier les permissions',
                    'Exécuter avec privilèges administrateur',
                    'Configurer les droits d\'accès'
                ]
            },
            'file_not_found': {
                'patterns': [
                    r'file not found',
                    r'no such file',
                    r'fichier.*introuvable',
                    r'path.*not.*exist'
                ],
                'category': 'filesystem',
                'severity': 'medium',
                'retry_delay': 1.0,
                'max_retries': 1,
                'suggestions': [
                    'Vérifier le chemin du fichier',
                    'Créer le fichier manquant',
                    'Corriger le chemin d\'accès'
                ]
            },
            'command_not_found': {
                'patterns': [
                    r'command not found',
                    r'commande.*introuvable',
                    r'is not recognized',
                    r'not found.*command'
                ],
                'category': 'command',
                'severity': 'high',
                'retry_delay': 0,
                'max_retries': 0,
                'suggestions': [
                    'Installer la commande manquante',
                    'Vérifier le PATH',
                    'Utiliser le chemin absolu'
                ]
            },
            'backend_unavailable': {
                'patterns': [
                    r'backend.*indisponible',
                    r'backend.*unavailable',
                    r'service.*not.*running',
                    r'ollama.*not.*running'
                ],
                'category': 'service',
                'severity': 'high',
                'retry_delay': 3.0,
                'max_retries': 2,
                'suggestions': [
                    'Démarrer le service backend',
                    'Vérifier la configuration',
                    'Changer de backend'
                ]
            },
            'rate_limit': {
                'patterns': [
                    r'rate limit',
                    r'too many requests',
                    r'quota exceeded',
                    r'limit.*exceeded'
                ],
                'category': 'rate_limit',
                'severity': 'medium',
                'retry_delay': 10.0,
                'max_retries': 3,
                'suggestions': [
                    'Attendre avant de réessayer',
                    'Réduire la fréquence des requêtes',
                    'Utiliser un autre backend'
                ]
            },
            'invalid_syntax': {
                'patterns': [
                    r'syntax error',
                    r'invalid syntax',
                    r'parsing error',
                    r'malformed'
                ],
                'category': 'syntax',
                'severity': 'high',
                'retry_delay': 0,
                'max_retries': 0,
                'suggestions': [
                    'Corriger la syntaxe',
                    'Vérifier le format',
                    'Utiliser des guillemets appropriés'
                ]
            }
        }

    def analyze_error(self, error_msg: str, command: str = None,
                     context: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Analyser une erreur et proposer des solutions

        Args:
            error_msg: Message d'erreur
            command: Commande qui a échoué
            context: Contexte additionnel

        Returns:
            Analyse détaillée avec suggestions
        """
        if not error_msg:
            return self._create_analysis(
                'unknown', 'unknown', 'low', 0, 0,
                ['Erreur inconnue'], []
            )

        error_lower = error_msg.lower()

        # Analyser chaque pattern
        for error_type, config in self.error_patterns.items():
            for pattern in config['patterns']:
                if re.search(pattern, error_lower):
                    self.logger.debug(f"Error pattern matched: {error_type}")

                    # Ajouter des suggestions contextuelles
                    suggestions = config['suggestions'].copy()
                    suggestions.extend(self._get_contextual_suggestions(
                        error_type, command, context
                    ))

                    return self._create_analysis(
                        error_type,
                        config['category'],
                        config['severity'],
                        config['retry_delay'],
                        config['max_retries'],
                        suggestions,
                        self._extract_details(error_msg, error_type)
                    )

        # Erreur non reconnue
        return self._create_analysis(
            'generic_error', 'unknown', 'medium', 2.0, 1,
            ['Erreur générique - vérifier les logs'],
            [f"Message: {error_msg[:100]}"]
        )

    def _create_analysis(self, error_type: str, category: str, severity: str,
                        retry_delay: float, max_retries: int,
                        suggestions: List[str], details: List[str]) -> Dict[str, Any]:
        """Créer le résultat d'analyse formaté"""
        return {
            'timestamp': datetime.now().isoformat(),
            'error_type': error_type,
            'category': category,
            'severity': severity,
            'is_retryable': max_retries > 0,
            'retry_config': {
                'max_retries': max_retries,
                'retry_delay': retry_delay,
                'backoff_multiplier': 1.5 if retry_delay > 0 else 1.0
            },
            'suggestions': suggestions,
            'details': details,
            'confidence': self._calculate_confidence(error_type, suggestions)
        }

    def _get_contextual_suggestions(self, error_type: str, command: str = None,
                                  context: Dict[str, Any] = None) -> List[str]:
        """Obtenir des suggestions contextuelles selon la commande"""
        suggestions = []

        if not command:
            return suggestions

        if error_type == 'backend_unavailable':
            if 'ollama' in command:
                suggestions.append('Exécuter: brew services start ollama')
            elif 'groq' in command:
                suggestions.append('Vérifier la clé API Groq')

        elif error_type == 'connection_error':
            if 'health' in command:
                suggestions.append('Utiliser mono health --backend <autre>')
            elif 'ask' in command:
                suggestions.append('Essayer avec un autre backend')

        elif error_type == 'file_not_found':
            if context and 'path' in context:
                suggestions.append(f"Créer le répertoire: mkdir -p {context['path']}")

        elif error_type == 'timeout_error':
            if 'ask' in command or 'chat' in command:
                suggestions.append('Utiliser un prompt plus court')
                suggestions.append('Essayer avec MLX pour plus de rapidité')

        return suggestions

    def _extract_details(self, error_msg: str, error_type: str) -> List[str]:
        """Extraire des détails spécifiques selon le type d'erreur"""
        details = []

        # Extraire des informations utiles selon le type
        if error_type == 'connection_error':
            # Extraire port/host si présent
            port_match = re.search(r':(\d+)', error_msg)
            if port_match:
                details.append(f"Port: {port_match.group(1)}")

        elif error_type == 'file_not_found':
            # Extraire le chemin de fichier
            path_match = re.search(r'[\'"]([^\'"]*/[^\'"]*)[\'"]', error_msg)
            if path_match:
                details.append(f"Chemin: {path_match.group(1)}")

        elif error_type == 'timeout_error':
            # Extraire la durée si présente
            time_match = re.search(r'(\d+\.?\d*)\s*(s|sec|second|minute)', error_msg.lower())
            if time_match:
                details.append(f"Timeout: {time_match.group(1)}{time_match.group(2)}")

        return details

    def _calculate_confidence(self, error_type: str, suggestions: List[str]) -> float:
        """Calculer un score de confiance pour l'analyse"""
        if error_type == 'generic_error':
            return 0.3
        elif error_type in ['permission_error', 'command_not_found', 'invalid_syntax']:
            return 0.9
        elif len(suggestions) > 3:
            return 0.8
        else:
            return 0.7

    def should_retry(self, error_analysis: Dict[str, Any],
                    current_attempt: int) -> Tuple[bool, float]:
        """
        Déterminer si on doit réessayer et avec quel délai

        Returns:
            (should_retry, delay_seconds)
        """
        if not error_analysis.get('is_retryable'):
            return False, 0.0

        retry_config = error_analysis.get('retry_config', {})
        max_retries = retry_config.get('max_retries', 0)

        if current_attempt >= max_retries:
            return False, 0.0

        base_delay = retry_config.get('retry_delay', 1.0)
        backoff_multiplier = retry_config.get('backoff_multiplier', 1.0)

        # Backoff exponentiel
        delay = base_delay * (backoff_multiplier ** current_attempt)

        return True, delay

    def get_retry_summary(self, error_analysis: Dict[str, Any]) -> str:
        """Obtenir un résumé de la stratégie de retry"""
        if not error_analysis.get('is_retryable'):
            return "❌ Erreur non récupérable - intervention manuelle requise"

        retry_config = error_analysis.get('retry_config', {})
        max_retries = retry_config.get('max_retries', 0)
        base_delay = retry_config.get('retry_delay', 1.0)

        return f"🔄 Retry automatique: {max_retries} tentatives, délai {base_delay}s"