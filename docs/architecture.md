# MonoCLI - Architecture Technique v2

**Date:** 27/02/2026
**Version:** 2.0
**Auteur:** Agent Strategiste

---

## Vue d ensemble

MonoCLI est un agent CLI IA (Python + Swift macOS) connecte a Spark GPU pour inference LLM locale. Il integre une boucle memoire complete: les sessions enrichissent une Knowledge Base qui est reinjectee dans les prompts suivants.

---

## Architecture Globale

```
                    ┌─────────────────────────────────────────┐
                    │           SPARK GPU (<SPARK_IP>)       │
                    │  Ollama :11434 — qwen3-coder             │
                    └──────────────┬──────────────────────────┘
                                   │ HTTP API
         ┌─────────────────────────┼──────────────────────────┐
         │                         │                          │
    ┌────▼────┐            ┌───────▼────────┐          ┌──────▼──────┐
    │  CLI    │            │   Scrib        │          │  Playbook   │
    │ mono ask│            │  scribe.py     │          │  Launcher   │
    │ mono chat            │  --watch 10s   │          │ action:ask  │
    └────┬────┘            └───────┬────────┘          └──────┬──────┘
         │                         │                          │
         │              ┌──────────▼──────────┐               │
         └──────────────►  KnowledgeManager   ◄───────────────┘
                        │  (Python, SQLite)   │
                        └──────────┬──────────┘
                                   │
                        ┌──────────▼──────────┐
                        │    monocli.db       │
                        │  (5 tables KB)      │
                        └──────────┬──────────┘
                                   │ SQLite direct
                        ┌──────────▼──────────┐
                        │  Mission Control    │
                        │  (Swift macOS)      │
                        │  6 onglets          │
                        └─────────────────────┘
```

---

## Boucle Memoire (Pipeline Valide)

```
Session de travail
       │
       ▼
  session_log ecrit dans session_logs/
       │
       ▼
  Scrib detecte le log (surveillance 10s)
       │
       ▼
  Scrib envoie a Qwen: "Extrais D/A/E avec valeurs concretes"
       │
       ▼
  Qwen retourne JSON structure
       │
       ▼
  Scrib ecrit en DB via KnowledgeManager
  (create_cluster + add_entry, source=scrib)
       │
       ▼
  Prochaine session: Cold Start injecte la KB
  (get_full_system_prompt → globals + profile + clusters)
       │
       ▼
  Qwen reutilise les conventions SANS brief
```

**Preuve:** Epreuve 12 Byte-Sized Blog — page A Propos creee avec les bonnes couleurs/typo sans brief client (57% → 86% → 100%).

---

## Base de Donnees (monocli.db)

### Schema v2 — 5 tables Knowledge Base

```sql
globals (id, type[skill|rule], content, priority, active, created_at)
  → 11 rows: 5 skills + 6 rules

jedi_profiles (id, name, description, system_prompt, model, active, created_at, updated_at)
  → 1 row: Jedi WebDev (qwen3-coder)

profile_items (id, jedi_id FK, type[skill|rule], content, priority, active, created_at)
  → 9 rows: 4 skills + 5 rules pour Jedi WebDev

clusters (id, jedi_id FK, name, slug UNIQUE, description, active, created_at)
  → 6 actifs: sprint-kb, monocli-core, mission-control, spark-gpu, sprint-reset-kb, byte-sized-blog

entries (id, cluster_id FK, category[doctrine|architecture|etat], content, source, created_at)
  → 71 entries (14 strat + ~50 scrib + 7 manual)
```

### Cold Start

KnowledgeManager.get_full_system_prompt() assemble:
1. CAPACITES GLOBALES (5 skills)
2. REGLES GLOBALES (6 rules)
3. PROFIL JEDI (system_prompt + 4 skills + 5 rules)
4. MEMOIRE PROJET (clusters actifs avec entries D/A/E)

Resultat: ~3500 chars injectes dans chaque prompt.

---

## Composants Python

### KnowledgeManager (mono/db/knowledge_manager.py)
Couche d acces DB unique. Toutes les operations KB passent par cette classe.

Methodes:
- get_globals(type), add_global(), delete_global()
- get_active_profile(), get_all_profiles(), activate_profile()
- get_profile_items(), add_profile_item()
- get_active_clusters(), create_cluster()
- get_entries(), add_entry()
- get_full_system_prompt() — Cold Start

### Scrib (mono/agents/scribe.py)
Analyseur automatique de session logs via Qwen/Spark.

Pipeline:
1. Detecte nouveaux logs dans session_logs/
2. Lit log + contexte Jedi (profil actif + clusters)
3. Envoie prompt a Qwen (temperature 0.1, max 8000 chars)
4. Parse JSON: entries[] + new_clusters[]
5. Resout clusters par slug (existant ou creation auto)
6. Dedup avant ecriture (content similaire)
7. Marque log comme traite (.scrib_processed)

Modes: one-shot (defaut), --watch (boucle 10s)

Prompt Scrib: exige des VALEURS CONCRETES avec exemples BON/MAUVAIS.

### Lanceur Playbooks (scripts/lancer_playbook.py)
Executeur de playbooks YAML pour les epreuves.

Actions supportees:
- action: shell — execute une commande bash
- action: ask — appelle Qwen via Spark avec cold start KB
  1. Injecte get_full_system_prompt()
  2. Appel Ollama /api/generate (model=qwen3-coder, temp=0.3)
  3. Extraction fichiers via marqueurs FILE: chemin + bloc code
  4. Ecriture fichiers avec resolution project_path

Parser YAML simple (pas de dependance PyYAML):
- Supporte steps:/tasks:, action, prompt multi-ligne (pipe |)
- Champs: name, command, timeout, expected_output, description

### Generateur Playbooks (scripts/playbook_generator.py)
Genere des playbooks YAML via Qwen/Spark (plus OpenAI).

---

## App Swift — Mission Control

### Onglets (ContentView.swift)

| Tab | Vue | Fonction | Tables DB |
|-----|-----|----------|-----------|
| 0 | KnowledgeBaseView | Vue lecture KB complete | globals, jedi_profiles, profile_items, clusters, entries |
| 1 | PadawanScribView | Start/Stop Scrib + clusters D/A/E | clusters, entries |
| 2 | JediProfilesView | CRUD profils Jedi + skills/rules | jedi_profiles, profile_items |
| 3 | EpreuvesJediView | Lanceur + resultat playbooks | (process externe) |
| 4 | GlobalSkillsRulesView | CRUD skills/rules globaux | globals |
| 5 | SparkStatusView | Monitoring 6 services GPU | (HTTP checks) |

### Principes Swift
- SQLite direct (sqlite3 C API, pas d ORM)
- Soft delete partout (UPDATE SET active=0, jamais DELETE)
- DB path fixe: ~//moulinsart/projects/mono-cli/monocli.db
- Bouton Terminal lance une session monocli

### Fichiers actifs
- ContentView.swift (navigation 6 tabs + terminal launcher)
- KnowledgeBaseView.swift (Tab 0 — globals + profile + clusters)
- PadawanScribView.swift (Tab 1 — scrib start/stop)
- JediProfilesView.swift (Tab 2 — CRUD multi-tables)
- EpreuvesJediView.swift (Tab 3 — playbook launcher/parser)
- GlobalSkillsRulesView.swift (Tab 4 — CRUD globals)
- SparkStatusView.swift (Tab 5 — 6 services monitoring)
- MonoCLI_MissionControlApp.swift (App entry point)
- ProfileManager.swift (gestion profils)

### Fichiers legacy (non references par ContentView)
- MemorySemanticView.swift, MemoryEpisodicView.swift
- JediInstructionsView.swift, DoctrineView.swift
- DoctrineManager.swift, DatabaseManager.swift, MemoryManager.swift

---

## Infrastructure Agents

```
MonoCLI/                          (Infrastructure)
├── CLAUDE.md                     Instructions STRAT
├── agent_tools/
│   ├── send_to_dev.sh           Communication STRAT → DEV
│   └── send_to_strat.sh         Communication DEV → STRAT
├── agent_logs/
│   ├── insights.md              Etat courant du projet
│   └── conversation_*.log       Logs des echanges
├── Playbooks/                    Playbooks actifs
│   ├── byte_sized_11_accueil.yaml
│   ├── byte_sized_12_a_propos.yaml
│   ├── 11_test_knowledge_base.yaml
│   └── 12_test_cluster_entries.yaml
├── Playbooks_archive_v1/         12 playbooks archives
├── projects/
│   └── byte-sized-blog/         Projet test memoire
│       ├── index.html
│       ├── style.css
│       └── about.html
└── docs/                         Documentation strategique (API sync)

Session tmux: monocli_agents
  Pane 1: Agent STRATEGISTE
  Pane 2: Agent DEVELOPPEUR
```

---

## Spark GPU

- IP: <SPARK_IP>
- Port Ollama: 11434
- OLLAMA_HOST permanent dans .zshrc
- Modele principal: qwen3-coder
- Temperatures: 0.1 (extraction Scrib), 0.3 (generation ask)
- 6 services monitores via Tab 5

---

## Dual Codebase

mono/ et monocli_core/ doivent rester synchronises:
- mono/db/knowledge_manager.py ↔ monocli_core/db/knowledge_manager.py
- mono/agents/scribe.py ↔ monocli_core/agents/scribe.py

---

## Doctrine

| Regle | Scope |
|-------|-------|
| Architecture Table Rase | Global — pas de frameworks, CDN, tout local |
| Chemins absolus | Global — pas de chemins relatifs dans le code |
| Soft delete | Swift — UPDATE SET active=0, jamais DELETE |
| KnowledgeManager | Python — tous les acces DB via cette classe |
| Playbooks single-line | YAML — pas de heredocs ni blocs multi-lignes |
| Dual codebase sync | Python — mono/ et monocli_core/ synchronises |
| Valeurs concretes | Scrib — couleurs HEX, noms, chemins, pas d abstractions |

---

## Epreuves Validees

| Epreuve | Nom | Score | Validation |
|---------|-----|-------|------------|
| 11 (KB) | Test Knowledge Base | 6/6 100% | Tables, globals, profile, cold start |
| 12 (KB) | Test Cluster Entries | 7/7 100% | CRUD clusters + entries |
| 11 (BS) | Byte-Sized Accueil | 5/5 100% | HTML + CSS generes avec brief |
| 12 (BS) | Byte-Sized A Propos | 7/7 100% | Page sans brief — memoire validee |
