"""
Adaptateur Groq Cloud API pour MonoCLI IA
Sprint 2 - Backend cloud ultra-rapide
Développeur : TOURNESOL2 - Équipe TMUX
API Key secured by HADDOCK
"""

import os
import json
from typing import List, Dict, Optional, Any
from groq import Groq
from groq import APIConnectionError, RateLimitError, APIStatusError


class GroqAdapter:
    """Client pour l'API Groq Cloud - Performance 400+ tokens/sec"""

    def __init__(self, api_key: Optional[str] = None):
        # Fallback API key secured by HADDOCK for QA testing
        fallback_key = "YOUR_GROQ_API_KEY"
        self.api_key = api_key or os.environ.get("GROQ_API_KEY") or fallback_key
        if not self.api_key:
            raise ValueError("GROQ_API_KEY requis - contact HADDOCK")

        self.client = Groq(api_key=self.api_key)
        self.default_model = "llama-3.3-70b-versatile"

    def health(self) -> Dict[str, Any]:
        """Vérifier si Groq API est disponible"""
        try:
            # Test connexion via listing modèles avec timeout
            models_response = self.client.models.list()
            models_count = len(models_response.data) if models_response.data else 0

            return {
                "status": "healthy",
                "api_accessible": True,
                "models_count": models_count,
                "service": "groq-cloud",
                "api_key_valid": True
            }
        except APIConnectionError as e:
            return {
                "status": "unhealthy",
                "api_accessible": False,
                "error": f"Connection error: {e.__cause__}",
                "service": "groq-cloud",
                "api_key_valid": "unknown"
            }
        except APIStatusError as e:
            # Différencier 401 (auth) de autres erreurs HTTP
            error_msg = f"API Status {e.status_code}"
            api_key_valid = False if e.status_code == 401 else "unknown"
            return {
                "status": "unhealthy",
                "api_accessible": True,
                "error": error_msg,
                "service": "groq-cloud",
                "api_key_valid": api_key_valid,
                "status_code": e.status_code
            }
        except RateLimitError as e:
            return {
                "status": "rate_limited",
                "api_accessible": True,
                "error": f"Rate limit exceeded: {e}",
                "service": "groq-cloud",
                "api_key_valid": True
            }
        except Exception as e:
            return {
                "status": "unhealthy",
                "api_accessible": False,
                "error": str(e),
                "service": "groq-cloud",
                "api_key_valid": "unknown"
            }

    def models(self) -> List[str]:
        """Récupérer la liste des modèles Groq disponibles"""
        try:
            models_response = self.client.models.list()
            return [model.id for model in models_response.data]
        except APIConnectionError as e:
            raise Exception(f"Impossible de récupérer les modèles: {e.__cause__}")
        except APIStatusError as e:
            raise Exception(f"Erreur API Groq: {e.status_code}")
        except Exception as e:
            raise Exception(f"Erreur modèles Groq: {e}")

    def ask(self, prompt: str, model: Optional[str] = None) -> str:
        """Envoyer un prompt et récupérer la réponse ultra-rapide"""
        selected_model = model or self.default_model

        try:
            response = self.client.chat.completions.create(
                messages=[
                    {"role": "user", "content": prompt}
                ],
                model=selected_model,
                temperature=0.7,
                max_tokens=1024
            )

            if response.choices and len(response.choices) > 0:
                return response.choices[0].message.content
            else:
                raise Exception("Réponse vide de Groq API")

        except RateLimitError as e:
            raise Exception(f"Rate limit dépassé Groq - retry after: {e}")
        except APIConnectionError as e:
            raise Exception(f"Erreur connexion Groq: {e.__cause__}")
        except APIStatusError as e:
            raise Exception(f"Erreur API Groq {e.status_code}: {e}")
        except Exception as e:
            raise Exception(f"Erreur ask() Groq: {e}")

    def ask_stream(self, prompt: str, model: Optional[str] = None):
        """Envoyer un prompt et récupérer la réponse en streaming"""
        selected_model = model or self.default_model

        try:
            stream = self.client.chat.completions.create(
                messages=[
                    {"role": "user", "content": prompt}
                ],
                model=selected_model,
                temperature=0.7,
                max_tokens=1024,
                stream=True  # Activer le streaming
            )

            for chunk in stream:
                if chunk.choices[0].delta.content is not None:
                    yield chunk.choices[0].delta.content

        except RateLimitError as e:
            raise Exception(f"Rate limit dépassé Groq - retry after: {e}")
        except APIConnectionError as e:
            raise Exception(f"Erreur connexion Groq: {e.__cause__}")
        except APIStatusError as e:
            raise Exception(f"Erreur API Groq {e.status_code}: {e}")
        except Exception as e:
            raise Exception(f"Erreur ask_stream() Groq: {e}")

    def get_model_info(self, model_name: str) -> Dict[str, Any]:
        """Obtenir des informations sur un modèle Groq spécifique"""
        try:
            models_response = self.client.models.list()
            for model in models_response.data:
                if model.id == model_name:
                    return {
                        "id": model.id,
                        "object": model.object,
                        "created": model.created,
                        "owned_by": model.owned_by,
                        "active": model.active,
                        "context_window": getattr(model, 'context_window', 'unknown'),
                        "public_apps": getattr(model, 'public_apps', 'unknown')
                    }
            raise Exception(f"Modèle {model_name} non trouvé")
        except Exception as e:
            raise Exception(f"Impossible d'obtenir les infos du modèle {model_name}: {e}")

    def chat_stream(self, prompt: str, model: Optional[str] = None):
        """Streamer la réponse en temps réel avec Groq (compatible OpenAI)"""
        selected_model = model or self.default_model

        try:
            response = self.client.chat.completions.create(
                messages=[
                    {"role": "user", "content": prompt}
                ],
                model=selected_model,
                temperature=0.7,
                max_tokens=1024,
                stream=True  # Streaming activé
            )

            # Stream OpenAI-compatible
            for chunk in response:
                if chunk.choices and len(chunk.choices) > 0:
                    delta = chunk.choices[0].delta
                    if hasattr(delta, 'content') and delta.content:
                        yield delta.content

        except RateLimitError as e:
            raise Exception(f"Rate limit dépassé Groq - retry after: {e}")
        except APIConnectionError as e:
            raise Exception(f"Erreur connexion Groq streaming: {e.__cause__}")
        except APIStatusError as e:
            raise Exception(f"Erreur API Groq streaming {e.status_code}: {e}")
        except Exception as e:
            raise Exception(f"Erreur chat_stream() Groq: {e}")

    def chat_stream_with_tools(self, messages: List[Dict[str, str]],
                              tools: Optional[List[Dict[str, Any]]] = None,
                              model: Optional[str] = None):
        """Streamer la réponse avec support des tools (function calling)"""
        selected_model = model or self.default_model

        try:
            # Paramètres de base
            params = {
                "messages": messages,
                "model": selected_model,
                "temperature": 0.7,
                "max_tokens":1024,
                "stream": True
            }

            # Ajouter les tools si fournis
            if tools:
                params["tools"] = tools
                params["tool_choice"] = "auto"

            response = self.client.chat.completions.create(**params)

            # Stream OpenAI-compatible avec support tool_calls
            accumulated_tool_calls = {}

            for chunk in response:
                if chunk.choices and len(chunk.choices) > 0:
                    delta = chunk.choices[0].delta

                    # Yielder le contenu texte normal
                    if hasattr(delta, 'content') and delta.content:
                        yield {'type': 'content', 'data': delta.content}

                    # Accumuler les tool calls (ils peuvent arriver en chunks)
                    if hasattr(delta, 'tool_calls') and delta.tool_calls:
                        for tool_call in delta.tool_calls:
                            if tool_call.function:
                                tool_id = tool_call.id or f"call_{tool_call.index}"

                                if tool_id not in accumulated_tool_calls:
                                    accumulated_tool_calls[tool_id] = {
                                        'id': tool_id,
                                        'name': tool_call.function.name or '',
                                        'arguments': tool_call.function.arguments or ''
                                    }
                                else:
                                    # Accumuler les arguments
                                    if tool_call.function.name:
                                        accumulated_tool_calls[tool_id]['name'] = tool_call.function.name
                                    if tool_call.function.arguments:
                                        accumulated_tool_calls[tool_id]['arguments'] += tool_call.function.arguments

            # Yielder les tool calls complets à la fin
            for tool_call in accumulated_tool_calls.values():
                if tool_call['name'] and tool_call['arguments']:
                    yield {
                        'type': 'tool_call',
                        'data': tool_call
                    }

        except RateLimitError as e:
            raise Exception(f"Rate limit dépassé Groq - retry after: {e}")
        except APIConnectionError as e:
            raise Exception(f"Erreur connexion Groq streaming: {e.__cause__}")
        except APIStatusError as e:
            raise Exception(f"Erreur API Groq streaming {e.status_code}: {e}")
        except Exception as e:
            raise Exception(f"Erreur chat_stream_with_tools() Groq: {e}")

    def vision(self, image_base64: str,
               prompt: str = "Describe this scene. Where is the robot? Any obstacles?",
               model: str = "meta-llama/llama-4-scout-17b-16e-instruct") -> str:
        """Envoyer une image + prompt au VLM Groq Scout"""
        try:
            response = self.client.chat.completions.create(
                messages=[{
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {"type": "image_url", "image_url": {
                            "url": f"data:image/jpeg;base64,{image_base64}"
                        }}
                    ]
                }],
                model=model,
                max_tokens=200,
                temperature=0.3
            )
            if response.choices:
                return response.choices[0].message.content
            raise Exception("Reponse vide Groq VLM")
        except Exception as e:
            raise Exception(f"Erreur vision() Groq: {e}")

    def get_usage_stats(self) -> Dict[str, Any]:
        """Obtenir les statistiques d'usage (rate limits)"""
        # Note: Groq fournit les headers de rate limiting dans les réponses
        # Pour un monitoring basique, on retourne les modèles disponibles
        try:
            models = self.models()
            health = self.health()
            return {
                "available_models": len(models),
                "service_status": health["status"],
                "models_list": models[:5]  # Premiers 5 modèles
            }
        except Exception as e:
            return {
                "error": str(e),
                "service_status": "error"
            }