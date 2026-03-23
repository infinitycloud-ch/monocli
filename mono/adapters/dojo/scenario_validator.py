"""
Scenario Validator - MonoCLI Dojo
Validateur de scénarios de test YAML/JSON
Développeur : TOURNESOL1 - Équipe TMUX
"""

import json
import yaml
from typing import Dict, List, Any, Optional, Tuple
from pathlib import Path


class ScenarioValidator:
    """Validateur de scénarios de test MonoCLI"""

    VALID_TOOLS = {
        'mono_create', 'mono_edit', 'mono_remove', 'mono_ls',
        'mono_pwd', 'mono_copy', 'mono_move', 'mono_ask',
        'mono_shell', 'mono_plan'
    }

    REQUIRED_FIELDS = ['name', 'description', 'steps']
    STEP_REQUIRED_FIELDS = ['name', 'tool']

    def __init__(self):
        self.errors = []
        self.warnings = []

    def validate_file(self, file_path: str) -> Tuple[bool, List[str], List[str]]:
        """Valider un fichier de scénario"""
        self.errors = []
        self.warnings = []

        try:
            scenario_data = self._load_scenario_file(file_path)
            if scenario_data is None:
                return False, self.errors, self.warnings

            self._validate_scenario_structure(scenario_data)
            self._validate_steps(scenario_data.get('steps', []))

            return len(self.errors) == 0, self.errors, self.warnings

        except Exception as e:
            self.errors.append(f"Erreur validation: {str(e)}")
            return False, self.errors, self.warnings

    def _load_scenario_file(self, file_path: str) -> Optional[Dict[str, Any]]:
        """Charger et parser un fichier de scénario"""
        path = Path(file_path)

        if not path.exists():
            self.errors.append(f"Fichier non trouvé: {file_path}")
            return None

        try:
            content = path.read_text(encoding='utf-8')

            if path.suffix.lower() in ['.yaml', '.yml']:
                return yaml.safe_load(content)
            elif path.suffix.lower() == '.json':
                return json.loads(content)
            else:
                self.errors.append(f"Format non supporté: {path.suffix}. Utilisez .yaml, .yml ou .json")
                return None

        except yaml.YAMLError as e:
            self.errors.append(f"Erreur YAML: {str(e)}")
            return None
        except json.JSONDecodeError as e:
            self.errors.append(f"Erreur JSON: {str(e)}")
            return None
        except Exception as e:
            self.errors.append(f"Erreur lecture fichier: {str(e)}")
            return None

    def _validate_scenario_structure(self, scenario: Dict[str, Any]):
        """Valider la structure principale du scénario"""
        for field in self.REQUIRED_FIELDS:
            if field not in scenario:
                self.errors.append(f"Champ obligatoire manquant: {field}")

        # Validation des types
        if 'name' in scenario and not isinstance(scenario['name'], str):
            self.errors.append("Le champ 'name' doit être une chaîne")

        if 'description' in scenario and not isinstance(scenario['description'], str):
            self.errors.append("Le champ 'description' doit être une chaîne")

        if 'steps' in scenario and not isinstance(scenario['steps'], list):
            self.errors.append("Le champ 'steps' doit être une liste")

        # Validation optionnelle du backend
        if 'backend' in scenario:
            valid_backends = ['ollama', 'mlx', 'groq', 'panda']
            if scenario['backend'] not in valid_backends:
                self.errors.append(f"Backend invalide: {scenario['backend']}. Valides: {valid_backends}")

    def _validate_steps(self, steps: List[Dict[str, Any]]):
        """Valider chaque étape du scénario"""
        if not steps:
            self.errors.append("Le scénario doit contenir au moins une étape")
            return

        for i, step in enumerate(steps):
            step_num = i + 1

            # Vérifier que c'est un dictionnaire
            if not isinstance(step, dict):
                self.errors.append(f"Étape {step_num}: doit être un objet")
                continue

            # Champs obligatoires
            for field in self.STEP_REQUIRED_FIELDS:
                if field not in step:
                    self.errors.append(f"Étape {step_num}: champ obligatoire manquant '{field}'")

            # Validation du tool
            if 'tool' in step:
                tool = step['tool']
                if tool not in self.VALID_TOOLS:
                    self.errors.append(f"Étape {step_num}: outil invalide '{tool}'. Valides: {sorted(self.VALID_TOOLS)}")

            # Validation des arguments (optionnel mais doit être un dict)
            if 'args' in step and not isinstance(step['args'], dict):
                self.errors.append(f"Étape {step_num}: 'args' doit être un objet")

            # Validation des expectatives (optionnel mais doit être un dict)
            if 'expect' in step and not isinstance(step['expect'], dict):
                self.errors.append(f"Étape {step_num}: 'expect' doit être un objet")

            # Avertissements
            if 'expect' not in step:
                self.warnings.append(f"Étape {step_num}: pas d'expectatives définies")

    def validate_scenario_dict(self, scenario: Dict[str, Any]) -> Tuple[bool, List[str], List[str]]:
        """Valider un dictionnaire de scénario directement"""
        self.errors = []
        self.warnings = []

        try:
            self._validate_scenario_structure(scenario)
            self._validate_steps(scenario.get('steps', []))

            return len(self.errors) == 0, self.errors, self.warnings

        except Exception as e:
            self.errors.append(f"Erreur validation: {str(e)}")
            return False, self.errors, self.warnings