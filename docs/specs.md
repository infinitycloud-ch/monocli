# MonoCLI - Spécifications Techniques

**Date:** 2026-02-13
**Auteur:** Agent Stratégiste
**Version:** 1.0

---

## Package Python

- **Nom:** monocli-ia
- **Version:** 1.0.0
- **Python:** >= 3.8
- **Entry point:** mono=mono.cli.main:mono
- **Dépendances:**
  - click >= 8.0.0
  - requests >= 2.28.0
  - groq >= 0.31.0
  - PyYAML >= 6.0.0
  - Pillow >= 10.0.0
  - rich >= 13.0.0

## Application Swift

- **Nom:** MonoCLI-MissionControl
- **Bundle ID:** com.moulinsart.monocli.missioncontrol
- **Platform:** macOS 13.0+
- **Build:** XCGen (project.yml)
- **Team:** BFF4H6D7A5
- **Dépendances:** GRDB 6.29.3, SQLite3, SwiftUI, Combine

## Fichiers Python (41 total)

### mono/ (30 fichiers)
- cli/main.py (2515 lignes) - Point entrée CLI
- adapters/ollama/client.py (321 lignes) - Ollama backend
- adapters/groq/client.py - Groq cloud backend
- adapters/camera/client.py - Vision adapter
- adapters/camera/state.py - État caméra
- adapters/memory/session_manager.py - Persistance
- adapters/iteration/error_analyzer.py - Analyse erreurs
- adapters/iteration/retry_manager.py - Retry logic
- adapters/tools/executor.py (310 lignes) - Exécution outils
- adapters/tools/sequential_executor.py - Exécution séquentielle
- adapters/dojo/scenario_runner.py - Dojo runner
- adapters/dojo/scenario_validator.py - Validation
- adapters/dojo/mission_runner.py - Missions
- adapters/dojo/result_collector.py - Collecte résultats
- agents/scribe.py - Chroniqueur IA
- agents/strategist.py - Agent stratégique
- ui/colors.py - Styling Rich
- history.py - Historique commandes

### monocli_core/ (11 fichiers)
- adapters/ollama/client.py (321 lignes) - OllamaAdapter copie
- actions/tool_executor.py (323 lignes) - ToolExecutor amélioré
- actions/sequential_executor.py - Exécution séquentielle
- config/tools_config.py (84 lignes) - Config outils
- config/tools.json - Spec outils JSON
- utils/llm_brain.py (237 lignes) - Orchestrateur LLM

## Fichiers Swift (16 total, 5350+ lignes)

| Fichier | Lignes | Rôle |
|---------|--------|------|
| MonoCLI_MissionControlApp.swift | 23 | App init |
| ContentView.swift | 142 | Navigation 6 onglets |
| SparkStatusView.swift | 194 | Monitoring GPU |
| SettingsView.swift | 74 | Configuration |
| MemorySemanticView.swift | 325 | Mémoire sémantique |
| MemoryEpisodicView.swift | 231 | Logs sessions |
| PadawanScribView.swift | 304 | Analyse sessions |
| JediInstructionsView.swift | 440 | Éditeur agents |
| EpreuvesJediView.swift | 1560 | Framework playbooks |
| DoctrineView.swift | 466 | Ordres doctrine |
| DoctrineManager.swift | 202 | CRUD doctrine |
| MemoryManager.swift | 334 | SQLite manager |
| ProfileManager.swift | 287 | Profils projet |
| DatabaseManager.swift | 342 | GRDB wrapper |
| PlaybookGeneratorService.swift | 426 | GPT-4o-mini |
| IntelligentDropZoneView.swift | 200 | Drag & drop |

## Outils Disponibles (tools.json)

| Outil | Paramètres | Description |
|-------|-----------|-------------|
| mono_create | path, content | Créer fichier/dossier |
| mono_edit | path, content | Écrire contenu complet |
| mono_edit_diff | path, old_string, new_string | Remplacement précis |
| mono_remove | path | Supprimer fichier/dossier |
| mono_ls | path | Lister contenu |
| mono_pwd | (aucun) | Répertoire courant |
| mono_copy | source, destination | Copier |
| mono_move | source, destination | Déplacer/renommer |
| mono_ask | prompt, model, backend | Requête IA |
| mono_shell | command | Commande shell |
| mono_plan | tasks | Plan séquentiel |

## Services Spark GPU

| Service | Port | Health Path | Rôle |
|---------|------|------------|------|
| Ollama | 11434 | /api/tags | LLM local |
| Nemotron | 8000 | /health | Modèle NVIDIA |
| TTS | 8001 | /health | Text-to-Speech |
| Whisper | 8085 | /health | Speech-to-Text |
| Bot FR | 7861 | / | Chatbot français |
| ComfyUI | 8188 | / | Génération images |

## Base de données SQLite

### Tables (monocli.db)
- **strategies** : id, name, objective, status, session_log, created_at, updated_at
- **steps** : id, strategy_id, name, command, expected_output, actual_output, status, execution_time
- **entities** : id, name, type, description, context, frequency
- **best_practices** : id, category, title, description, example, success_rate, last_used
- **ordres_du_maitre** : id, categorie, instruction, description, priorite, actif, profilsCibles, auteur, version, exemples

## Tests

- test_backends.py - Validation Ollama + Groq
- test_tools_integration.py - Tests outils
- test_agent_autonomy.py - 6 scénarios autonomie
- test_cli_integration.py - Tests CLI
- Scripts : run_qa_validation.sh, quick-autonomy-check.sh, simple-autonomy-tests.sh
- **Résultats : 99.8% (389/390)**