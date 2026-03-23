# MonoCLI - Decisions Log (ADR)

**Date:** 2026-02-13
**Auteur:** Agent Stratégiste

---

## ADR-001 : Duplication mono/ vs monocli_core/

**Date:** Historique (Sprint 17 "La Décapitation")
**Statut:** Actif - dette technique

**Contexte:** Le code a été dupliqué entre mono/ (CLI Click) et monocli_core/ (library pure) pour séparer les dépendances CLI.

**Décision:** Maintenir les deux copies synchronisées.

**Conséquence:** Toute modification doit être répliquée dans les deux packages. Le ToolExecutor de monocli_core a déjà divergé avec des améliorations (tools_config_path, fallback chain).

**Recommandation:** Faire de monocli_core la source de vérité et que mono/ importe depuis monocli_core.

---

## ADR-002 : Shell Interface vs Function Calling

**Date:** Historique
**Statut:** Validé (+85.2% performance)

**Contexte:** Deux approches pour l'exécution d'outils par le LLM.

**Décision:** Shell Interface (sentinelle __DIRECT_EDIT_DIFF__) plutôt que Function Calling natif.

**Résultat:** Latence 2-4s vs 8-15s. Breakthrough majeur.

---

## ADR-003 : Connexion Spark GPU via OLLAMA_HOST

**Date:** 2026-02-12
**Statut:** Implémenté (Phase 1)

**Contexte:** Offloader les inférences LLM vers le GPU Spark (<SPARK_IP>).

**Décision:** Variable d'environnement OLLAMA_HOST avec fallback localhost:11434.

**Implémentation:** os.getenv('OLLAMA_HOST', 'http://localhost:11434')

**Risque:** Pas de retry/timeout configurable. LLMBrain default qwen2.5 vs OllamaAdapter default qwen3.

---

## ADR-004 : mono_edit_diff - Python pur

**Date:** 2026-02-12
**Statut:** Implémenté (Phase 2)

**Contexte:** Besoin d'édition précise de fichiers sans passer par le shell.

**Décision:** Implémentation Python pure avec validation d'unicité de old_string.

**Avantages:** Pas d'injection shell, validation stricte, retour char count.

---

## ADR-005 : Onglet Spark GPU dans Mission Control

**Date:** 2026-02-12
**Statut:** Implémenté (Phase 3)

**Contexte:** Besoin de visualiser l'état du cluster GPU.

**Décision:** Tab 5 avec monitoring async parallèle (TaskGroup) de 6 services.

**Config:** AppStorage pour IP/port, timeout 3s par service.

---

## ADR-006 : Génération Playbooks via GPT-4o-mini

**Date:** Historique
**Statut:** Actif

**Contexte:** Besoin de générer des playbooks YAML automatiquement.

**Décision:** OpenAI GPT-4o-mini via API directe dans PlaybookGeneratorService.swift.

**Risque:** Clé API embarquée dans le code Swift. Recommandation : externaliser dans Keychain.

---

## ADR-007 : Double système DB (SQLite3 C API + GRDB)

**Date:** Historique
**Statut:** Actif - dette technique

**Contexte:** MemoryManager utilise sqlite3.h directement, DatabaseManager utilise GRDB.

**Conséquence:** Deux APIs différentes pour la même DB. Potentiel conflit de locks.

**Recommandation:** Migrer tout vers GRDB pour cohérence.

---

## Issues Identifiées (Audit 2026-02-13)

1. **Sync ToolExecutor** : monocli_core version ahead of mono version
2. **Model Selection** : LLMBrain default qwen2.5 vs OllamaAdapter prefer qwen3
3. **API Key exposée** : GPT-4o-mini key hardcodée dans Swift
4. **Double DB API** : sqlite3.h + GRDB pour la même base
5. **Pas de .env.example** : Configuration Spark GPU non documentée dans le repo