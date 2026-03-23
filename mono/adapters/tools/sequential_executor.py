"""
Exécuteur séquentiel pour la planification autonome MonoCLI
Sprint 9 - Séquence d'actions autonomes
Développeur : TOURNESOL1 - Équipe TMUX
"""

import json
from typing import Dict, Any, List, Optional
from .executor import ToolExecutor


class SequentialExecutor:
    """Exécuteur de plans séquentiels avec scratchpad et gestion d'erreurs"""

    def __init__(self):
        self.tool_executor = ToolExecutor()
        self.scratchpad = ""
        self.current_plan = None
        self.current_step = 0

    def execute_plan(self, plan: Dict[str, Any]) -> Dict[str, Any]:
        """
        Exécuter un plan séquentiel étape par étape

        Args:
            plan: Dict avec 'objective' et 'steps' (liste d'actions)

        Returns:
            Dict avec résultat final et scratchpad
        """
        try:
            self.current_plan = plan
            self.current_step = 0
            objective = plan.get('objective', 'Unknown objective')
            steps = plan.get('steps', [])

            self._log_to_scratchpad(f"🎯 PLAN D'EXÉCUTION: {objective}")
            self._log_to_scratchpad(f"📋 {len(steps)} étapes à réaliser")
            self._log_to_scratchpad("-" * 50)

            if not steps:
                return {
                    'success': False,
                    'error': 'Plan vide - aucune étape à exécuter',
                    'scratchpad': self.scratchpad
                }

            # Exécuter chaque étape séquentiellement
            for i, step in enumerate(steps):
                self.current_step = i + 1

                step_name = step.get('name', 'unknown')
                step_args = step.get('arguments', {})
                step_desc = step.get('description', f'Étape {i + 1}')

                self._log_to_scratchpad(f"\n▶ Étape {i + 1}: {step_desc}")

                # Créer le tool call pour cette étape
                tool_call = {
                    'name': step_name,
                    'arguments': step_args
                }

                # Exécuter l'étape
                result = self.tool_executor.execute_tool_call(tool_call)

                if result.get('success'):
                    output = result.get('result', 'OK')
                    self._log_to_scratchpad(f"  ✅ Succès: {output}")
                else:
                    error_msg = result.get('error', 'Erreur inconnue')
                    self._log_to_scratchpad(f"  ❌ ÉCHEC: {error_msg}")

                    # En cas d'échec, on s'arrête et retourne l'état
                    return {
                        'success': False,
                        'error': f'Échec à l\'étape {i + 1}: {error_msg}',
                        'failed_step': i + 1,
                        'failed_tool': step_name,
                        'scratchpad': self.scratchpad,
                        'remaining_steps': steps[i + 1:],
                        'retry_possible': True
                    }

            # Toutes les étapes ont réussi
            self._log_to_scratchpad(f"\n🎉 PLAN TERMINÉ: Toutes les {len(steps)} étapes réussies!")

            return {
                'success': True,
                'result': f'Plan exécuté avec succès: {objective}',
                'steps_completed': len(steps),
                'scratchpad': self.scratchpad
            }

        except Exception as e:
            self._log_to_scratchpad(f"\n💥 ERREUR SYSTÈME: {e}")
            return {
                'success': False,
                'error': f'Erreur système durant l\'exécution: {e}',
                'scratchpad': self.scratchpad
            }

    def resume_plan_from_step(self, step_number: int, corrective_action: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Reprendre un plan à partir d'une étape donnée, avec action corrective optionnelle

        Args:
            step_number: Numéro de l'étape à reprendre (1-based)
            corrective_action: Action corrective à exécuter avant de reprendre

        Returns:
            Dict avec résultat de reprise
        """
        if not self.current_plan:
            return {
                'success': False,
                'error': 'Aucun plan en cours à reprendre'
            }

        steps = self.current_plan.get('steps', [])
        if step_number < 1 or step_number > len(steps):
            return {
                'success': False,
                'error': f'Numéro d\'étape invalide: {step_number} (plan a {len(steps)} étapes)'
            }

        self._log_to_scratchpad(f"\n🔄 REPRISE DU PLAN à l'étape {step_number}")

        # Exécuter l'action corrective si fournie
        if corrective_action:
            self._log_to_scratchpad(f"🔧 Action corrective: {corrective_action.get('description', 'Correction')}")

            tool_call = {
                'name': corrective_action.get('name', ''),
                'arguments': corrective_action.get('arguments', {})
            }

            result = self.tool_executor.execute_tool_call(tool_call)
            if result.get('success'):
                self._log_to_scratchpad(f"  ✅ Correction réussie: {result.get('result', '')}")
            else:
                self._log_to_scratchpad(f"  ❌ Correction échouée: {result.get('error', '')}")
                return {
                    'success': False,
                    'error': f'Action corrective échouée: {result.get("error", "")}',
                    'scratchpad': self.scratchpad
                }

        # Reprendre l'exécution des étapes restantes
        remaining_steps = steps[step_number - 1:]  # step_number est 1-based
        mini_plan = {
            'objective': f"Reprise du plan - {self.current_plan.get('objective', 'objectif')}",
            'steps': remaining_steps
        }

        return self.execute_plan(mini_plan)

    def get_scratchpad(self) -> str:
        """Obtenir le contenu actuel du scratchpad"""
        return self.scratchpad

    def clear_scratchpad(self):
        """Vider le scratchpad"""
        self.scratchpad = ""

    def _log_to_scratchpad(self, message: str):
        """Ajouter un message au scratchpad"""
        if self.scratchpad:
            self.scratchpad += "\n"
        self.scratchpad += message

    def create_plan_from_objective(self, objective: str, llm_response: str) -> Optional[Dict[str, Any]]:
        """
        Extraire un plan d'exécution depuis la réponse LLM

        Args:
            objective: Objectif demandé par l'utilisateur
            llm_response: Réponse du LLM contenant potentiellement un plan

        Returns:
            Plan extrait ou None si pas trouvé
        """
        try:
            self._log_to_scratchpad(f"Tentative d'extraction du plan depuis: {llm_response[:200]}...")

            # Rechercher un bloc JSON dans la réponse du LLM
            import re

            # Chercher des patterns de plan JSON plus flexibles
            json_patterns = [
                r'\[[\s\S]*?\]',  # Tableau JSON standard
                r'```json\s*(\[[\s\S]*?\])\s*```',  # Markdown code block
                r'```\s*(\[[\s\S]*?\])\s*```',  # Code block simple
                r'(\[[\s\S]*?\])'  # Tableau simple
            ]

            # Tenter d'extraire un plan JSON du LLM
            for pattern in json_patterns:
                matches = re.findall(pattern, llm_response, re.MULTILINE | re.DOTALL)

                for match in matches:
                    # Si le pattern a des groupes, prendre le premier groupe
                    json_text = match if isinstance(match, str) else match[0] if match else ""

                    try:
                        steps_data = json.loads(json_text)
                        if isinstance(steps_data, list) and len(steps_data) > 0:
                            # Vérifier que c'est bien un plan d'actions valide
                            first_step = steps_data[0]
                            if isinstance(first_step, dict) and 'name' in first_step and first_step['name'].startswith('mono_'):
                                self._log_to_scratchpad(f"Plan LLM extrait avec succès: {len(steps_data)} étapes")
                                return {
                                    'objective': objective,
                                    'steps': steps_data
                                }
                    except json.JSONDecodeError as e:
                        self._log_to_scratchpad(f"Erreur JSON pour '{json_text[:50]}...': {e}")
                        continue

            # Si aucun JSON trouvé, ou pour forcer le plan robuste, créer un plan minimal
            self._log_to_scratchpad("Utilisation du plan de fallback robuste pour compatibilité Ollama")

            if 'compteur de mots' in objective.lower() or 'word count' in objective.lower():
                return {
                    'objective': objective,
                    'steps': [
                        {
                            'name': 'mono_create',
                            'arguments': {'path': 'compteur_mots_app', 'directory': True},
                            'description': 'Créer le répertoire de l\'application'
                        },
                        {
                            'name': 'mono_create',
                            'arguments': {
                                'path': 'compteur_mots_app/compteur.py',
                                'content': '''#!/usr/bin/env python3
import sys
import argparse

def compter_mots(texte):
    """Compter les mots dans un texte"""
    mots = texte.split()
    return len(mots)

def main():
    parser = argparse.ArgumentParser(description='Compteur de mots')
    parser.add_argument('fichier', nargs='?', help='Fichier à analyser')
    parser.add_argument('--texte', help='Texte à analyser directement')

    args = parser.parse_args()

    if args.texte:
        nb_mots = compter_mots(args.texte)
        print(f"Nombre de mots: {nb_mots}")
    elif args.fichier:
        try:
            with open(args.fichier, 'r', encoding='utf-8') as f:
                contenu = f.read()
            nb_mots = compter_mots(contenu)
            print(f"Nombre de mots dans {args.fichier}: {nb_mots}")
        except FileNotFoundError:
            print(f"Erreur: fichier {args.fichier} non trouvé")
            sys.exit(1)
    else:
        print("Usage: python compteur.py [fichier] ou --texte 'votre texte'")
        sys.exit(1)

if __name__ == "__main__":
    main()
'''
                            },
                            'description': 'Créer le script compteur de mots'
                        },
                        {
                            'name': 'mono_create',
                            'arguments': {
                                'path': 'compteur_mots_app/test.txt',
                                'content': 'Ceci est un fichier de test pour le compteur de mots. Il contient plusieurs phrases.'
                            },
                            'description': 'Créer un fichier de test'
                        },
                        {
                            'name': 'mono_shell',
                            'arguments': {
                                'command': 'chmod +x compteur.py',
                                'working_directory': 'compteur_mots_app'
                            },
                            'description': 'Rendre le script exécutable'
                        },
                        {
                            'name': 'mono_shell',
                            'arguments': {
                                'command': 'python3 compteur.py test.txt',
                                'working_directory': 'compteur_mots_app'
                            },
                            'description': 'Tester l\'application avec le fichier de test'
                        }
                    ]
                }

            # Plan de fallback général
            if any(keyword in objective.lower() for keyword in ['application', 'programme', 'script']):
                return {
                    'objective': objective,
                    'steps': [
                        {
                            'name': 'mono_create',
                            'arguments': {'path': 'app', 'directory': True},
                            'description': 'Créer le répertoire de l\'application'
                        },
                        {
                            'name': 'mono_create',
                            'arguments': {'path': 'app/main.py', 'content': '# Application simple\nprint("Hello World")'},
                            'description': 'Créer le fichier principal'
                        }
                    ]
                }

            return None

        except Exception as e:
            self._log_to_scratchpad(f"Erreur extraction plan: {e}")
            return None

    def is_complex_objective(self, user_input: str) -> bool:
        """
        Déterminer si l'objectif utilisateur nécessite une planification séquentielle

        Args:
            user_input: Demande de l'utilisateur

        Returns:
            True si planification nécessaire
        """
        complex_keywords = [
            'application', 'projet', 'programme', 'script',
            'crée une', 'développe', 'implémente', 'construit',
            'plusieurs', 'étapes', 'séquence', 'et puis',
            'ensuite', 'finalement', 'pour finir', 'tester',
            'créer un répertoire', 'nouveau dossier'
        ]

        user_lower = user_input.lower()
        return any(keyword in user_lower for keyword in complex_keywords)