"""
Système de permissions shell pour MonoCLI
Tâche 1811 - Whitelist commandes shell
"""

import os
import re
import shlex

# Whitelist par défaut
DEFAULT_ALLOWED = [
    "ls", "cat", "pwd", "echo", "grep", "find", "wc",
    "head", "tail", "mkdir", "cp", "mv", "touch",
    "python3", "git", "which", "file", "sort", "uniq",
    "diff", "date", "env", "printenv",
]

# Patterns toujours bloqués (vérifiés sur la commande complète)
DEFAULT_BLOCKED_PATTERNS = [
    r"\brm\s+-[^\s]*r[^\s]*f",   # rm -rf, rm -fr, etc.
    r"\brm\s+-rf\b",              # rm -rf explicite
    r"\bsudo\b",                   # sudo
    r"\bchmod\s+777\b",           # chmod 777
    r"\|\s*bash\b",               # curl|bash, wget|bash
    r"\|\s*sh\b",                  # curl|sh
    r"\beval\b",                   # eval
    r">\s*/etc/",                  # écriture dans /etc
]

# Séparateurs de commandes shell
_CMD_SPLIT_RE = re.compile(r"\s*(?:\|{1,2}|&&|;)\s*")


class ShellPermissions:
    """Contrôle d'accès pour les commandes shell exécutées par mono_shell"""

    def __init__(self, project_dir=None):
        self.allowed = set(DEFAULT_ALLOWED)
        self.blocked_patterns = [re.compile(p) for p in DEFAULT_BLOCKED_PATTERNS]
        # Charger la config projet si elle existe
        config = self._find_config(project_dir)
        if config:
            self._apply_config(config)

    def check(self, command_string):
        """Vérifie si une commande shell est autorisée.

        Returns:
            tuple: (allowed: bool, reason: str)
        """
        if not command_string or not command_string.strip():
            return False, "Commande vide"

        # 1. Vérifier les patterns dangereux sur la commande complète
        for pattern in self.blocked_patterns:
            if pattern.search(command_string):
                return False, f"pattern interdit détecté: {pattern.pattern}"

        # 2. Extraire chaque sous-commande (split par |, &&, ||, ;)
        sub_commands = _CMD_SPLIT_RE.split(command_string)

        for sub_cmd in sub_commands:
            sub_cmd = sub_cmd.strip()
            if not sub_cmd:
                continue

            # Ignorer les "cd ..." qui précèdent (cd /tmp && ...)
            if sub_cmd.startswith("cd "):
                continue

            # Extraire le programme de base (premier token)
            base_cmd = self._extract_base_command(sub_cmd)
            if not base_cmd:
                continue

            if base_cmd not in self.allowed:
                return False, f"commande '{base_cmd}' non autorisée"

        return True, ""

    def _extract_base_command(self, sub_cmd):
        """Extrait le nom du programme depuis une sous-commande.

        Gère: VAR=val cmd, /usr/bin/cmd, cmd args...
        """
        try:
            tokens = shlex.split(sub_cmd)
        except ValueError:
            # shlex échoue sur des quotes mal fermées, fallback simple
            tokens = sub_cmd.split()

        for token in tokens:
            # Ignorer les assignations de variables (VAR=value)
            if "=" in token and not token.startswith("-"):
                continue
            # Prendre le basename (pour /usr/bin/ls → ls)
            return os.path.basename(token)

        return None

    def _find_config(self, start_dir=None):
        """Cherche .mono/permissions.yaml en remontant 5 niveaux."""
        try:
            import yaml
        except ImportError:
            return None

        current = os.path.abspath(start_dir or os.getcwd())
        for _ in range(6):
            config_path = os.path.join(current, ".mono", "permissions.yaml")
            if os.path.isfile(config_path):
                try:
                    with open(config_path, "r", encoding="utf-8") as f:
                        return yaml.safe_load(f)
                except (IOError, yaml.YAMLError):
                    return None
            parent = os.path.dirname(current)
            if parent == current:
                break
            current = parent
        return None

    def _apply_config(self, config):
        """Applique une config YAML sur les permissions."""
        shell_conf = config.get("shell", {})
        if "allowed" in shell_conf:
            self.allowed = set(shell_conf["allowed"])
        if "extra_allowed" in shell_conf:
            self.allowed.update(shell_conf["extra_allowed"])
        if "blocked_patterns" in shell_conf:
            for p in shell_conf["blocked_patterns"]:
                self.blocked_patterns.append(re.compile(p))
