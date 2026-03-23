# MonoCLI - Vision Produit

**Date:** 2026-02-13
**Auteur:** Agent Stratégiste
**Version:** 1.0

---

## Mission

MonoCLI est un **agent CLI intelligent** Python couplé à une **application macOS native** (Mission Control) qui permet aux développeurs d'interagir avec des LLM locaux et cloud pour automatiser des tâches de développement.

## Objectifs

### 1. Agent CLI Autonome
- Interface ligne de commande basée sur Click
- Exécution de commandes via outils (create, edit, remove, shell, etc.)
- Support dual-backend : Ollama (local/Spark GPU) + Groq (cloud)
- Mémoire persistante via session logs et distillation

### 2. Mission Control (macOS)
- Observatoire temps réel de l'agent
- 6 onglets : Mémoire Sémantique, Padawan Scrib, Instructions Jedi, Épreuves, Doctrine, Spark GPU
- Gestion de playbooks YAML avec génération IA (GPT-4o-mini)
- Monitoring du cluster GPU Spark

### 3. Connexion GPU Spark
- Offloading LLM vers le serveur GPU (<SPARK_IP>)
- Support qwen3-coder / qwen2.5-coder
- Monitoring 6 services : Ollama, Nemotron, TTS, Whisper, Bot FR, ComfyUI

## Périmètre

| Inclus | Exclu |
|--------|-------|
| CLI Python (mono/) | Déploiement cloud |
| Core library (monocli_core/) | Multi-utilisateur |
| App Swift (MissionControl) | API REST publique |
| Playbooks YAML | Mobile (iOS) |
| Connexion Spark GPU | Windows/Linux GUI |

## Stack Technique

- **Python** >= 3.8 : Click, requests, groq, rich, PyYAML, Pillow
- **Swift/SwiftUI** : macOS 13+, GRDB 6.29.3, SQLite
- **LLM** : Ollama (local), Groq (cloud), OpenAI GPT-4o-mini (génération playbooks)
- **Infra** : Spark GPU (<SPARK_IP>), Kanban API (<MAC_IP>:3010)

## KPIs

- Taux de succès QA : 99.8% (389/390 tests)
- Latence shell interface : 2-4s (vs 8-15s function calling)
- 390 logs d'exécution documentés
- 10 outils fonctionnels
- 6 services GPU monitorés

## Innovations (Breakthroughs)

1. **Shell Interface** : +85.2% performance (14.2s → 2.1s)
2. **Session.log > Session.state** : Mémoire illimitée via distillation IA
3. **Cumulative Distilled Memory** : Apprentissage progressif inter-sprints
4. **Dual-Level Data Management** : Suppression globale/individuelle temps réel