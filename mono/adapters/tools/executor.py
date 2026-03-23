"""
Exécuteur d'outils MonoCLI pour l'agent chat
Sprint 9 - Agent exécutant avec tools
Développeur : TOURNESOL1 - Équipe TMUX
"""

import json
import subprocess
import os
from typing import Dict, Any, List, Optional
from pathlib import Path
from mono.config.permissions import ShellPermissions


class ToolExecutor:
    """Exécuteur intelligent des outils MonoCLI via tool calls"""

    def __init__(self, mono_cli_path: Optional[str] = None):
        self.mono_cli_path = mono_cli_path or "mono"
        self.tools_spec = self._load_tools_spec()
        self.permissions = ShellPermissions()

    def _load_tools_spec(self) -> Dict[str, Any]:
        """Charger la spécification des outils depuis tools.json"""
        try:
            # Chercher tools.json dans le répertoire du projet
            project_root = Path(__file__).parent.parent.parent.parent
            tools_file = project_root / "tools.json"

            if not tools_file.exists():
                raise FileNotFoundError(f"tools.json not found at {tools_file}")

            with open(tools_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            raise Exception(f"Failed to load tools specification: {e}")

    def execute_tool_call(self, tool_call: Dict[str, Any]) -> Dict[str, Any]:
        """
        Exécuter un tool call et retourner le résultat

        Args:
            tool_call: Dict avec 'name' et 'arguments'

        Returns:
            Dict avec 'success', 'result' ou 'error'
        """
        try:
            tool_name = tool_call.get('name', '')
            arguments = tool_call.get('arguments', {})

            # Parser les arguments s'ils sont en string JSON
            if isinstance(arguments, str):
                arguments = json.loads(arguments)

            # Corriger le format si c'est une liste au lieu d'un dict
            if isinstance(arguments, list):
                # Conversion liste -> dict selon le tool
                if tool_name == 'mono_create' and len(arguments) > 0:
                    arguments = {"path": arguments[0], "directory": True}
                elif tool_name == 'mono_edit' and len(arguments) > 0:
                    arguments = {"path": arguments[0]}
                elif tool_name == 'mono_ls' and len(arguments) > 0:
                    arguments = {"path": arguments[0]}
                else:
                    # Fallback générique
                    arguments = {"path": arguments[0] if arguments else "."}

            # Mapper le tool call vers une commande MonoCLI
            command = self._build_command(tool_name, arguments)

            if not command:
                return {
                    'success': False,
                    'error': f'Unknown tool: {tool_name}'
                }

            # Direct Python handlers (no shell command)
            if command == '__DIRECT_EDIT_DIFF__':
                return self._execute_edit_diff(arguments)
            if command == '__DIRECT_WEB_FETCH__':
                return self._execute_web_fetch(arguments)

            # Vérifier les permissions pour mono_shell
            if tool_name == 'mono_shell':
                allowed, reason = self.permissions.check(command)
                if not allowed:
                    return {
                        'success': False,
                        'error': f'🚫 Commande non autorisée: {reason}'
                    }

            # Exécuter la commande
            result = subprocess.run(
                command,
                shell=True,
                capture_output=True,
                text=True,
                timeout=30
            )

            if result.returncode == 0:
                return {
                    'success': True,
                    'result': result.stdout.strip(),
                    'command': command
                }
            else:
                return {
                    'success': False,
                    'error': result.stderr.strip() or result.stdout.strip(),
                    'command': command,
                    'returncode': result.returncode
                }

        except subprocess.TimeoutExpired:
            return {
                'success': False,
                'error': 'Command timeout (30s exceeded)'
            }
        except json.JSONDecodeError as e:
            return {
                'success': False,
                'error': f'Invalid arguments JSON: {e}'
            }
        except Exception as e:
            return {
                'success': False,
                'error': f'Execution error: {e}'
            }

    def _build_command(self, tool_name: str, arguments: Dict[str, Any]) -> Optional[str]:
        """Construire la commande MonoCLI à partir du tool call"""

        if tool_name == 'mono_create':
            path = arguments.get('path', '')
            content = arguments.get('content')
            is_directory = arguments.get('directory', False)

            if is_directory:
                command = f"{self.mono_cli_path} create {self._quote_path(path)} --directory"
            else:
                command = f"{self.mono_cli_path} create {self._quote_path(path)}"
                if content:
                    # Échapper le contenu pour le shell
                    escaped_content = content.replace('\\', '\\\\').replace('"', '\\"')
                    command += f' --content "{escaped_content}"'
            return command

        elif tool_name == 'mono_edit':
            path = arguments.get('path', '')
            content = arguments.get('content', '')

            # Pour une vraie édition, on utilise une approche directe avec echo
            # car apply ne permet que des modifications basées sur des prompts
            escaped_content = content.replace('\\', '\\\\').replace('"', '\\"').replace('$', '\\$').replace('`', '\\`')
            return f"echo \"{escaped_content}\" > {self._quote_path(path)}"

        elif tool_name == 'mono_edit_diff':
            return '__DIRECT_EDIT_DIFF__'  # Handled directly in execute_tool_call

        elif tool_name == 'mono_remove':
            path = arguments.get('path', '')
            recursive = arguments.get('recursive', False)

            command = f"{self.mono_cli_path} remove {self._quote_path(path)}"
            if recursive:
                command += " --recursive"
            return command

        elif tool_name == 'mono_ls':
            path = arguments.get('path', '.')
            return f"{self.mono_cli_path} ls --path {self._quote_path(path)}"

        elif tool_name == 'mono_pwd':
            return f"{self.mono_cli_path} pwd"

        elif tool_name == 'mono_copy':
            source = arguments.get('source', '')
            destination = arguments.get('destination', '')
            recursive = arguments.get('recursive', False)

            command = f"{self.mono_cli_path} copy {self._quote_path(source)} {self._quote_path(destination)}"
            if recursive:
                command += " --recursive"
            return command

        elif tool_name == 'mono_move':
            source = arguments.get('source', '')
            destination = arguments.get('destination', '')

            return f"{self.mono_cli_path} move {self._quote_path(source)} {self._quote_path(destination)}"

        elif tool_name == 'mono_ask':
            backend = arguments.get('backend', '')
            prompt = arguments.get('prompt', '')

            # Échapper le prompt pour le shell
            escaped_prompt = prompt.replace('\\', '\\\\').replace('"', '\\"')
            return f"{self.mono_cli_path} ask --backend {backend} \"{escaped_prompt}\""

        elif tool_name == 'mono_shell':
            command = arguments.get('command', '')
            working_directory = arguments.get('working_directory', '.')

            # Pour les commandes shell, on utilise directement subprocess avec cd
            if working_directory and working_directory != '.':
                return f"cd {self._quote_path(working_directory)} && {command}"
            else:
                return command

        elif tool_name == 'mono_web_fetch':
            return '__DIRECT_WEB_FETCH__'

        elif tool_name == 'mono_plan':
            # Le plan sera géré spécialement par le moteur séquentiel
            return None

        return None

    def _execute_edit_diff(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Execute a diff edit: find old_string in file and replace with new_string"""
        path = arguments.get('path', '')
        old_string = arguments.get('old_string', '')
        new_string = arguments.get('new_string', '')

        try:
            with open(path, 'r', encoding='utf-8') as f:
                content = f.read()

            count = content.count(old_string)
            if count == 0:
                return {'success': False, 'error': f'old_string not found in {path}'}
            if count > 1:
                return {'success': False, 'error': f'old_string found {count} times in {path}, must be unique'}

            new_content = content.replace(old_string, new_string, 1)

            with open(path, 'w', encoding='utf-8') as f:
                f.write(new_content)

            return {'success': True, 'result': f'Replaced in {path} ({len(old_string)} -> {len(new_string)} chars)'}
        except Exception as e:
            return {'success': False, 'error': str(e)}

    def _execute_web_fetch(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Fetch a URL and convert HTML to readable markdown text"""
        url = arguments.get('url', '')
        if not url:
            return {'success': False, 'error': 'URL is required'}

        try:
            import requests
            import html2text

            try:
                response = requests.get(url, timeout=15, headers={
                    'User-Agent': 'MonoCLI/1.0'
                })
            except requests.exceptions.SSLError:
                # Fallback sans vérification SSL (macOS cert issue)
                response = requests.get(url, timeout=15, headers={
                    'User-Agent': 'MonoCLI/1.0'
                }, verify=False)
            response.raise_for_status()

            h = html2text.HTML2Text()
            h.ignore_links = False
            h.ignore_images = True
            h.body_width = 0  # No wrapping
            content = h.handle(response.text)

            # Truncate if too large (LLM context)
            max_chars = 8000
            if len(content) > max_chars:
                content = content[:max_chars] + f"\n\n[... tronqué à {max_chars} caractères]"

            return {
                'success': True,
                'result': content
            }

        except ImportError:
            return {'success': False, 'error': 'Missing deps: pip install requests html2text'}
        except Exception as e:
            return {'success': False, 'error': f'Fetch failed: {e}'}

    def _quote_path(self, path: str) -> str:
        """Échapper un chemin pour le shell"""
        if ' ' in path or '"' in path or "'" in path:
            return f'"{path.replace("\\", "\\\\").replace("\"", "\\\"")}"'
        return path

    def validate_tool_call(self, tool_call: Dict[str, Any]) -> Dict[str, Any]:
        """
        Valider un tool call contre la spécification

        Returns:
            Dict avec 'valid' (bool) et 'error' (str optionnel)
        """
        try:
            tool_name = tool_call.get('name', '')
            arguments = tool_call.get('arguments', {})

            # Trouver la spécification du tool
            tool_spec = None
            for tool in self.tools_spec.get('tools', []):
                if tool.get('function', {}).get('name') == tool_name:
                    tool_spec = tool['function']
                    break

            if not tool_spec:
                return {
                    'valid': False,
                    'error': f'Unknown tool: {tool_name}'
                }

            # Vérifier les paramètres requis
            required_params = tool_spec.get('parameters', {}).get('required', [])
            for param in required_params:
                if param not in arguments:
                    return {
                        'valid': False,
                        'error': f'Missing required parameter: {param}'
                    }

            return {'valid': True}

        except Exception as e:
            return {
                'valid': False,
                'error': f'Validation error: {e}'
            }

    def get_tools_for_llm(self) -> List[Dict[str, Any]]:
        """Obtenir la liste des outils formatée pour l'API LLM"""
        return self.tools_spec.get('tools', [])

    def execute_tool(self, tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """
        Méthode pour compatibilité ScenarioRunner
        Exécuter un outil avec nom et arguments
        """
        tool_call = {
            'name': tool_name,
            'arguments': arguments
        }
        result = self.execute_tool_call(tool_call)

        # Adapter le format de retour pour ScenarioRunner
        return {
            'success': result.get('success', False),
            'output': result.get('result', ''),
            'error': result.get('error', ''),
            'command': result.get('command', '')
        }

    def format_tool_result_for_llm(self, tool_call: Dict[str, Any],
                                  execution_result: Dict[str, Any]) -> str:
        """Formater le résultat d'exécution pour le LLM"""
        tool_name = tool_call.get('name', 'unknown')

        if execution_result.get('success'):
            result = execution_result.get('result', 'No output')
            return f"Tool {tool_name} executed successfully:\n{result}"
        else:
            error = execution_result.get('error', 'Unknown error')
            return f"Tool {tool_name} failed:\n{error}"