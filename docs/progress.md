# Progress — MonoCLI
**Derniere MAJ:** 2026-02-28

---

## Sprint 1 — Fondations (77% — 10/13)
### DONE
- OLLAMA_HOST permanent dans .zshrc
- 10 playbooks progressifs (63 etapes)
- 3 outils: mono_glob, mono_grep, mono_read
- Scribe branche sur Qwen/Spark + prompt optimise (valeurs concretes)
- Mission Control (6 tabs Swift fonctionnels)
- Padawan Scrib (scribe.py --watch + PadawanScribView)
- Instructions Jedi (boutons test/restart)
- Epreuves (lanceur + action:ask + 10 playbooks)
- Doctrine (clusters KB + regles dans ordres_du_maitre)
- Spark GPU monitoring (6 services valide)

### RESTANT
- Systeme de permissions basique (id:1811)
- Instructions projet type CLAUDE.md au demarrage CLI (id:1812)
- mono_web_fetch (id:1813)

---

## Integration Robotique — Le Souffle de Vie (VALIDE PAR CEO 28/02/2026)

### RESULTAT FINAL
Le robot Go2 marche dans Isaac Sim, pilote par MonoCLI + Groq.
Chaine complete: Reset -> Sense -> Groq raisonne -> Move -> Robot marche -> Sense -> Groq analyse.
Valide manuellement par le CEO depuis l app Swift (onglet Epreuves).

### LIVRABLES
- **Jedi Spark** profile en DB (id=2, model llama-3.3-70b-versatile)
- 3 skills: mono_robot_sense, mono_robot_move, mono_robot_emergency_stop
- 5 rules (3 critiques securite + 2 operationnelles)
- **API CONTRACT v2.1** : 3 wrapper scripts CLI (sense, move, reset) via UDP 9872
- tools.json a 17 tools (14 existants + 3 robotiques)
- CLI: robot-sense, robot-move via _run_on_spark helper
- Groq function calling operationnel (chat_stream_with_tools)
- **Playbook Go2_First_Steps.yaml** : 9 steps (reset + sense + groq + move + verify + groq)
- **Epreuve_Jedi_Spark.yaml** : 7/7 (100%) infrastructure validee
- **App Swift** : bouton Lancer sur Spark + bouton Reset Robot
- **Deploye sur Spark** : main.py + tool_executor.py + tools.json synces

### BUGS RESOLUS (session 28/02)
- SimAdapter direct causait surplace -> migre vers wrapper scripts UDP (API CONTRACT v2)
- Robot tombait apres reset -> EventCfg vide dans go2_env.py (fix: reset_scene_to_default)
- Ground plane friction=0 -> mis a 1.0/1.0 (match RL training config)
- Pied enfonce dans sol -> contact processing active
- InferenceMode tensor conflict -> corrige par equipe Robotics

---

## Memory Loop — VALIDE
- Pipeline: Session -> Scrib (Qwen temp 0.1) -> Cluster KB -> Cold Start -> LLM reutilise
- Epreuve 12 (Byte-Sized Blog): 57% -> 86% -> 100% en 3 iterations

---

## KB State
| Cluster | Entries | Role |
|---------|---------|------|
| Sprint | 6 | Contexte sprint courant |
| MonoCLI Core | 38 | Doctrine + architecture technique |
| Mission Control | 5+ | App Swift |
| Spark GPU | 5 | Infrastructure DGX Spark |
| Missions | 27+ | Doctrine + architecture + robotique |
| Byte Sized Blog | 16 | Conventions web validees par memory loop |
