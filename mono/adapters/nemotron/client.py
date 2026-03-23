"""
Adaptateur Nemotron (DGX Spark) pour MonoCLI IA
API OpenAI-compatible via vLLM/NIM — pas de SDK externe, requests uniquement
Sprint 4 - Multi-Robot Jedi
"""

import os
import re
import json
import requests
from typing import List, Dict, Optional, Any


class NemotronAdapter:
    """Client pour Nemotron sur DGX Spark — API OpenAI-compatible"""

    BASE_URL = "http://<SPARK_IP>:8080"

    def __init__(self):
        self.default_model = "nemotron"
        self.system_prompt = self._load_system_prompt()

    def _load_system_prompt(self) -> str:
        """Charger le system prompt depuis le fichier Markdown du Nuage"""
        prompt_path = "~//Nuage Supreme Strategiste/docs/system-prompt-jedi-nemotron.md"
        try:
            with open(prompt_path, 'r', encoding='utf-8') as f:
                content = f.read()
            # Extraire le contenu entre les premiers triple backticks
            match = re.search(r'```\n(.*?)```', content, re.DOTALL)
            if match:
                return match.group(1).strip()
            return ""
        except Exception:
            return ""

    def health(self) -> Dict[str, Any]:
        """Vérifier si Nemotron est disponible"""
        try:
            resp = requests.get(f"{self.BASE_URL}/v1/models", timeout=5)
            if resp.status_code == 200:
                data = resp.json()
                models = data.get('data', [])
                return {
                    "status": "healthy",
                    "api_accessible": True,
                    "models_count": len(models),
                    "service": "nemotron-spark",
                    "api_key_valid": True
                }
            return {
                "status": "unhealthy",
                "api_accessible": True,
                "error": f"HTTP {resp.status_code}",
                "service": "nemotron-spark",
                "api_key_valid": "unknown"
            }
        except requests.ConnectionError:
            return {
                "status": "unhealthy",
                "api_accessible": False,
                "error": "Connection refused — DGX Spark inaccessible",
                "service": "nemotron-spark",
                "api_key_valid": "unknown"
            }
        except Exception as e:
            return {
                "status": "unhealthy",
                "api_accessible": False,
                "error": str(e),
                "service": "nemotron-spark",
                "api_key_valid": "unknown"
            }

    def ask(self, prompt: str, model: Optional[str] = None) -> str:
        """Envoyer un prompt et récupérer la réponse"""
        selected_model = model or self.default_model

        payload = {
            "model": selected_model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.3,
            "max_tokens": 4096
        }

        try:
            resp = requests.post(
                f"{self.BASE_URL}/v1/chat/completions",
                json=payload,
                headers={"Content-Type": "application/json", "Authorization": "Bearer dummy"},
                timeout=120
            )
            resp.raise_for_status()
            data = resp.json()

            if data.get('choices') and len(data['choices']) > 0:
                return data['choices'][0]['message']['content']
            raise Exception("Réponse vide de Nemotron")

        except requests.ConnectionError:
            raise Exception("Nemotron inaccessible — vérifier DGX Spark <SPARK_IP>:8080")
        except requests.HTTPError as e:
            raise Exception(f"Erreur HTTP Nemotron: {e}")
        except Exception as e:
            raise Exception(f"Erreur ask() Nemotron: {e}")

    def chat_stream_with_tools(self, messages: List[Dict[str, str]],
                               tools: Optional[List[Dict[str, Any]]] = None,
                               model: Optional[str] = None):
        """
        Chat avec support des tools (function calling).
        Non-streaming v1: POST complet, parse JSON, yield chunks compatibles GroqAdapter.
        """
        selected_model = model or self.default_model

        # Injecter le system prompt si absent
        if messages and messages[0].get('role') != 'system' and self.system_prompt:
            messages = [{"role": "system", "content": self.system_prompt}] + messages

        payload = {
            "model": selected_model,
            "messages": messages,
            "temperature": 0.3,
            "max_tokens": 4096
        }

        if tools:
            payload["tools"] = tools
            payload["tool_choice"] = "auto"

        try:
            resp = requests.post(
                f"{self.BASE_URL}/v1/chat/completions",
                json=payload,
                headers={"Content-Type": "application/json", "Authorization": "Bearer dummy"},
                timeout=120
            )
            resp.raise_for_status()
            data = resp.json()

            if not data.get('choices') or len(data['choices']) == 0:
                yield {'type': 'content', 'data': '[Nemotron: réponse vide]'}
                return

            message = data['choices'][0]['message']

            # Yield content text
            content = message.get('content')
            if content:
                yield {'type': 'content', 'data': content}

            # Yield tool calls (same format as GroqAdapter)
            tool_calls = message.get('tool_calls', [])
            for tc in tool_calls:
                func = tc.get('function', {})
                tool_id = tc.get('id', f"call_{id(tc)}")
                yield {
                    'type': 'tool_call',
                    'data': {
                        'id': tool_id,
                        'name': func.get('name', ''),
                        'arguments': func.get('arguments', '{}')
                    }
                }

        except requests.ConnectionError:
            raise Exception("Nemotron inaccessible — vérifier DGX Spark <SPARK_IP>:8080")
        except requests.HTTPError as e:
            raise Exception(f"Erreur HTTP Nemotron: {e}")
        except Exception as e:
            raise Exception(f"Erreur chat_stream_with_tools() Nemotron: {e}")
