"""
Chargement automatique des instructions projet (CLAUDE.md / .mono/instructions.md)
Tâche 1812 - Instructions projet au démarrage CLI
"""

import os

# Fichiers recherchés, par ordre de priorité
INSTRUCTION_FILES = ["CLAUDE.md", ".mono/instructions.md"]

# Nombre max de niveaux parents à remonter
MAX_PARENT_LEVELS = 5


def find_project_instructions(start_dir=None):
    """Cherche un fichier d'instructions projet dans le CWD et ses parents.

    Recherche CLAUDE.md puis .mono/instructions.md en remontant
    jusqu'à 5 niveaux de répertoires parents.

    Returns:
        tuple: (chemin_relatif, contenu) ou (None, None) si non trouvé
    """
    current = os.path.abspath(start_dir or os.getcwd())

    for _ in range(MAX_PARENT_LEVELS + 1):  # +1 pour inclure le CWD
        for filename in INSTRUCTION_FILES:
            filepath = os.path.join(current, filename)
            if os.path.isfile(filepath):
                try:
                    with open(filepath, "r", encoding="utf-8") as f:
                        content = f.read().strip()
                    if content:
                        # Chemin relatif depuis le CWD pour l'affichage
                        rel = os.path.relpath(filepath, start_dir or os.getcwd())
                        return rel, content
                except (IOError, OSError):
                    pass

        # Remonter d'un niveau
        parent = os.path.dirname(current)
        if parent == current:  # Racine atteinte
            break
        current = parent

    return None, None
