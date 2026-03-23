"""
Adaptateur Ollama pour MonoCLI IA
Sprint 1 MVP - Backend local
Développeur : TOURNESOL1 - Équipe TMUX
"""

import os
import requests
import json
from typing import List, Dict, Optional, Any


class OllamaAdapter:
    """Client pour l'API Ollama locale"""

    def __init__(self, base_url: str = None):
        self.base_url = base_url or os.getenv('OLLAMA_HOST', 'http://localhost:11434')
        self.session = requests.Session()
        self.session.timeout = 120

    def health(self) -> bool:
        """Vérifier si Ollama est disponible"""
        try:
            response = self.session.get(f"{self.base_url}/api/tags")
            return response.status_code == 200
        except requests.RequestException:
            return False

    def models(self) -> List[str]:
        """Récupérer la liste des modèles disponibles"""
        try:
            response = self.session.get(f"{self.base_url}/api/tags")
            response.raise_for_status()

            data = response.json()
            if 'models' in data:
                return [model.get('name', 'unknown') for model in data['models']]
            return []
        except requests.RequestException as e:
            raise Exception(f"Impossible de récupérer les modèles: {e}")
        except json.JSONDecodeError:
            raise Exception("Réponse invalide de l'API Ollama")

    def ask(self, prompt: str, model: Optional[str] = None) -> str:
        """Envoyer un prompt et récupérer la réponse"""
        # Utiliser qwen3-coder par défaut, sinon le premier modèle disponible
        if not model:
            available_models = self.models()
            if not available_models:
                raise Exception("Aucun modèle disponible sur Ollama")
            # Prioriser qwen3-coder (puissant sur Spark GPU), puis qwen2.5-coder:3b (fallback)
            if "qwen3-coder:latest" in available_models:
                model = "qwen3-coder:latest"
            elif "qwen2.5-coder:3b" in available_models:
                model = "qwen2.5-coder:3b"
            else:
                model = available_models[0]

        try:
            payload = {
                "model": model,
                "prompt": prompt,
                "stream": False
            }

            response = self.session.post(
                f"{self.base_url}/api/generate",
                json=payload,
                headers={"Content-Type": "application/json"},
                timeout=120
            )
            response.raise_for_status()

            data = response.json()
            if 'response' in data:
                return data['response']
            else:
                raise Exception("Réponse manquante dans la réponse Ollama")

        except requests.RequestException as e:
            raise Exception(f"Erreur communication Ollama: {e}")
        except json.JSONDecodeError:
            raise Exception("Réponse JSON invalide de Ollama")

    def ask_stream(self, prompt: str, model: Optional[str] = None):
        """Alias pour compatibilité avec l'interface streaming uniforme"""
        return self.chat_stream(prompt, model)

    def chat_stream(self, prompt: str, model: Optional[str] = None):
        """Envoyer un prompt et streamer la réponse en temps réel"""
        # Utiliser le premier modèle disponible si aucun n'est spécifié
        if not model:
            available_models = self.models()
            if not available_models:
                raise Exception("Aucun modèle disponible sur Ollama")
            model = available_models[0]

        try:
            payload = {
                "model": model,
                "prompt": prompt,
                "stream": True
            }

            response = self.session.post(
                f"{self.base_url}/api/generate",
                json=payload,
                headers={"Content-Type": "application/json"},
                stream=True
            )
            response.raise_for_status()

            for line in response.iter_lines():
                if line:
                    try:
                        data = json.loads(line.decode('utf-8'))
                        if 'response' in data:
                            yield data['response']
                        if data.get('done', False):
                            break
                    except json.JSONDecodeError:
                        continue

        except requests.RequestException as e:
            raise Exception(f"Erreur communication Ollama: {e}")

    def chat_stream_with_tools(self, messages: List[Dict[str, str]],
                               tools: Optional[List[Dict[str, Any]]] = None,
                               model: Optional[str] = None):
        """Streamer la réponse avec simulation du support des tools via prompt engineering"""
        # Utiliser le premier modèle disponible si aucun n'est spécifié
        if not model:
            available_models = self.models()
            if not available_models:
                raise Exception("Aucun modèle disponible sur Ollama")
            model = available_models[0]

        try:
            # Construire le contexte de conversation
            conversation = self._build_conversation_context(messages)

            # Si des tools sont fournis, enrichir le prompt
            if tools:
                tools_prompt = self._build_tools_prompt(tools, conversation, model)

                # Analyser si le LLM veut utiliser un tool
                tool_detection_response = ""
                for chunk in self._stream_generate(tools_prompt, model):
                    tool_detection_response += chunk

                # Parser pour détecter les tool calls
                tool_calls = self._parse_tool_calls_from_response(tool_detection_response)

                if tool_calls:
                    # Yielder les tool calls détectés
                    for tool_call in tool_calls:
                        yield {
                            'type': 'tool_call',
                            'data': tool_call
                        }
                else:
                    # Pas de tool call, streamer la réponse normale
                    for chunk in self._stream_generate(conversation, model):
                        if chunk:
                            yield {'type': 'content', 'data': chunk}
            else:
                # Mode sans tools - streaming normal
                for chunk in self._stream_generate(conversation, model):
                    if chunk:
                        yield {'type': 'content', 'data': chunk}

        except Exception as e:
            raise Exception(f"Erreur chat_stream_with_tools Ollama: {e}")

    def _build_conversation_context(self, messages: List[Dict[str, str]]) -> str:
        """Construire le contexte de conversation à partir des messages"""
        system_prefix = ""
        context_parts = []
        first_user = True
        for msg in messages:
            role = msg.get('role', 'user')
            content = msg.get('content', '')
            if content:
                if role == 'system':
                    system_prefix = content
                elif role == 'user':
                    if first_user and system_prefix:
                        context_parts.append(f"INSTRUCTIONS:\n{system_prefix}\n---\nUtilisateur: {content}")
                        first_user = False
                    else:
                        context_parts.append(f"Utilisateur: {content}")
                        first_user = False
                elif role == 'assistant':
                    context_parts.append(f"Assistant: {content}")
                elif role == 'tool':
                    context_parts.append(f"Résultat outil: {content}")

        return "\n".join(context_parts)

    def _build_tools_prompt(self, tools: List[Dict[str, Any]], conversation: str, model: str = "") -> str:
        """Construire un prompt enrichi avec les tools disponibles"""
        tools_descriptions = []
        for tool in tools:
            func = tool.get('function', {})
            name = func.get('name', '')
            description = func.get('description', '')
            parameters = func.get('parameters', {}).get('properties', {})

            param_desc = []
            for param_name, param_info in parameters.items():
                param_type = param_info.get('type', 'string')
                param_desc.append(f"  - {param_name} ({param_type}): {param_info.get('description', '')}")

            tool_desc = f"**{name}**: {description}"
            if param_desc:
                tool_desc += f"\n  Paramètres:\n" + "\n".join(param_desc)

            tools_descriptions.append(tool_desc)

        # Prompt spécialisé pour qwen3-coder (plus strict)
        if model and "qwen3-coder" in model:
            return f"""Tu es un assistant de conversation. Tu ne dois JAMAIS utiliser d'outils sauf si explicitement demandé.

Conversation actuelle:
{conversation}

RÈGLES ABSOLUES:
- Pour salutations/questions: RÉPONDS EN TEXTE SEULEMENT
- N'utilise JAMAIS d'outils pour "qui es-tu", "hello", "comment ça va"
- Outils = SEULEMENT si l'utilisateur dit "crée", "fais un fichier", "écris du code"

Outils (NE PAS UTILISER sauf demande explicite):
{chr(10).join(tools_descriptions)}

RÉPONDS EN TEXTE MAINTENANT:"""
        else:
            return f"""Tu es un assistant conversationnel. Tu peux utiliser des outils MonoCLI SEULEMENT si l'utilisateur te demande EXPLICITEMENT de créer, modifier ou manipuler des fichiers/dossiers.

Conversation:
{conversation}

Outils disponibles UNIQUEMENT si demandé:
{chr(10).join(tools_descriptions)}

RÈGLES STRICTES:
- Réponds normalement en texte pour les salutations, questions, conversations
- N'utilise les outils QUE si l'utilisateur demande EXPLICITEMENT une action sur des fichiers
- Exemples d'actions: "crée un fichier", "fais un dossier", "écris du code"
- Pour les outils: format JSON exact: [{{"name": "mono_create", "arguments": {{"path": "...", "directory": true/false}}, "description": "..."}}]

Réponds maintenant (texte normal OU JSON d'outils si action demandée):"""

    def _stream_generate(self, prompt: str, model: str):
        """Génération streaming interne"""
        try:
            payload = {
                "model": model,
                "prompt": prompt,
                "stream": True
            }

            response = self.session.post(
                f"{self.base_url}/api/generate",
                json=payload,
                headers={"Content-Type": "application/json"},
                stream=True
            )
            response.raise_for_status()

            for line in response.iter_lines():
                if line:
                    try:
                        data = json.loads(line.decode('utf-8'))
                        if 'response' in data:
                            yield data['response']
                        if data.get('done', False):
                            break
                    except json.JSONDecodeError:
                        continue

        except requests.RequestException as e:
            raise Exception(f"Erreur streaming Ollama: {e}")

    def _parse_tool_calls_from_response(self, response: str) -> List[Dict[str, Any]]:
        """Parser les tool calls depuis une réponse Ollama"""
        import re

        # Chercher des patterns JSON dans la réponse
        json_patterns = [
            r'\[[\s\S]*?\]',  # Tableau JSON
            r'```json\s*(\[[\s\S]*?\])\s*```',  # Code block JSON
            r'```\s*(\[[\s\S]*?\])\s*```'  # Code block simple
        ]

        for pattern in json_patterns:
            matches = re.findall(pattern, response, re.MULTILINE | re.DOTALL)

            for match in matches:
                json_text = match if isinstance(match, str) else match[0] if match else ""

                try:
                    tool_calls_data = json.loads(json_text)
                    if isinstance(tool_calls_data, list):
                        valid_calls = []
                        for call in tool_calls_data:
                            if isinstance(call, dict) and 'name' in call:
                                # Ajouter un ID unique pour chaque tool call
                                call['id'] = f"call_{len(valid_calls)}"
                                valid_calls.append(call)

                        if valid_calls:
                            return valid_calls

                except json.JSONDecodeError:
                    continue

        return []

    def get_model_info(self, model_name: str) -> Dict:
        """Obtenir des informations détaillées sur un modèle"""
        try:
            payload = {"name": model_name}
            response = self.session.post(
                f"{self.base_url}/api/show",
                json=payload
            )
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            raise Exception(f"Impossible d'obtenir les infos du modèle {model_name}: {e}")