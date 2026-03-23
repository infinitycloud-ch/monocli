"""
MonoCLI Vision — Pipeline VLM pour perception visuelle robot
Directive VLM Nuage Supreme — 3 Mars 2026

Principal: Groq Maverick (meta-llama/llama-4-maverick-17b-128e-instruct)
Fallback: Qwen3-VL via Ollama sur Spark (<SPARK_IP>)
"""

import base64
import json
import re
import urllib.request

CAMERA_URL = "http://<SPARK_IP>:8080/camera/latest.jpg"


def vision_local(image_base64: str,
                 prompt: str = "Describe this scene.") -> str:
    """Fallback local via Qwen3-VL sur Ollama (Spark)"""
    payload = json.dumps({
        "model": "qwen3-vl",
        "messages": [{
            "role": "user",
            "content": prompt,
            "images": [image_base64]
        }],
        "stream": False
    }).encode()
    req = urllib.request.Request(
        "http://<SPARK_IP>:11434/api/chat",
        data=payload,
        headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.loads(resp.read())
    return data["message"]["content"]


def robot_see(prompt: str = "Describe this scene. Where is the robot? Any obstacles?") -> str:
    """Pipeline complet : capture frame -> VLM -> description"""
    # 1. Télécharger l'image caméra
    with urllib.request.urlopen(CAMERA_URL, timeout=10) as resp:
        image_bytes = resp.read()
    image_b64 = base64.b64encode(image_bytes).decode()

    # 2. Essayer Groq Maverick (cloud, ~0.92s)
    try:
        from mono.adapters.groq.client import GroqAdapter
        adapter = GroqAdapter()
        return adapter.vision(image_b64, prompt)
    except Exception as e:
        print(f"Groq VLM failed: {e}, falling back to local")

    # 3. Fallback Qwen3-VL (local, ~9.15s)
    return vision_local(image_b64, prompt)


_STRUCTURED_PROMPT = (
    'Analyze this robot camera view. Respond ONLY with JSON: '
    '{"doctor_visible": true/false, "doctor_direction": "ahead"/"left"/"right"/"not_visible", '
    '"obstacle": true/false, "obstacle_type": "description or none", '
    '"scene": "brief 1-line description"}'
)

_DEFAULT_RESULT = {
    "doctor_visible": False,
    "doctor_direction": "not_visible",
    "obstacle": False,
    "obstacle_type": "none",
    "scene": "parsing_error",
}

# Regex pour extraire un bloc JSON (accolades imbriquées possibles)
_JSON_RE = re.compile(r'\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}')


def robot_see_structured() -> dict:
    """Pipeline VLM structuré : capture frame -> VLM -> dict actionnable.

    Returns:
        dict avec: doctor_visible, doctor_direction, obstacle,
                   obstacle_type, scene (+ raw si parsing échoue)
    """
    raw = robot_see(prompt=_STRUCTURED_PROMPT)

    # Tenter le parse JSON direct
    try:
        data = json.loads(raw)
        return _validate_result(data)
    except (json.JSONDecodeError, ValueError):
        pass

    # Extraire un bloc JSON embarqué dans du texte
    match = _JSON_RE.search(raw)
    if match:
        try:
            data = json.loads(match.group())
            return _validate_result(data)
        except (json.JSONDecodeError, ValueError):
            pass

    # Échec total — retourner le défaut avec le texte brut
    return {**_DEFAULT_RESULT, "raw": raw}


def _validate_result(data: dict) -> dict:
    """S'assurer que les 5 champs attendus sont présents."""
    return {
        "doctor_visible": bool(data.get("doctor_visible", False)),
        "doctor_direction": data.get("doctor_direction", "not_visible"),
        "obstacle": bool(data.get("obstacle", False)),
        "obstacle_type": data.get("obstacle_type", "none"),
        "scene": data.get("scene", "unknown"),
    }


# --- Test rapide ---
# from mono.adapters.vision import robot_see_structured
# result = robot_see_structured()
# print(result)
# Attendu: {"doctor_visible": False, "doctor_direction": "not_visible",
#            "obstacle": False, "obstacle_type": "none", "scene": "..."}
