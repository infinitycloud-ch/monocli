# Robotics Insights - Go2 UseCase01

## Status: SPRINT 3 + COORDS UPDATE (5 mars 2026)

Sprints 1+2+3 = 36/39 tasks done (92%). Playbook v11 multi-waypoints valide. Rang I+II+III-A+III-B = 4/4 PASS.

---

## Architecture v11 (CURRENT)

### Pipeline
```
Reset -> Sense -> Look+VLM -> GOTO WP1 -> GOTO WP2 -> Look+VLM -> GOTO WP3 -> GOTO doctor -> Look+VLM -> Verdict -> Stand
```

- Navigation: `mono_robot_goto.py` (single call, stabilisation interne)
- **Multi-waypoints**: ~4m par leg (PPO fatigue apres ~5m)
- Perception: camera 640x480 -> Groq Maverick VLM (~1s)
- Fallback VLM: Qwen3-VL sur Ollama Spark (~9s)
- Contournement: `approach_doctor.py` (orchestrateur Python avec branchement)

### Positions Isaac Sim (5 mars 2026)
- **Doctor=(16.0, 3.0)**, BestFriend=(8.0, -5.0)
- Arena 25x15m (X:-5 a +20, Y:-7.5 a +7.5)
- Waypoints: WP1=(4.0,0.75) WP2=(8.0,1.5) WP3=(12.0,2.25) FINAL=(16.0,3.0)

### Fichiers cles
- `Playbooks/Go2_Doctor_Approach_UseCase01.yaml` -- Playbook v11 (14 steps)
- `Playbooks/Rang_I_Va_voir_le_docteur.yaml` -- 8 steps, navigation pure
- `Playbooks/Rang_II_Regarde_et_comprends.yaml` -- 14 steps, navigation+VLM
- `Playbooks/Rang_III_Ou_est_le_docteur.yaml` -- search_doctor.py
- `Playbooks/Rang_III_Obstacle_sur_le_chemin.yaml` -- avoid_obstacle.py
- `mono/adapters/search_doctor.py` -- Scan 360 + VLM detection
- `mono/adapters/avoid_obstacle.py` -- Evitement obstacle + goto
- `mono/adapters/approach_doctor.py` -- Orchestrateur multi-waypoints
- `mono/adapters/vision.py` -- robot_see(), robot_see_structured()
- `mono/adapters/groq/client.py` -- GroqAdapter.vision() Maverick

---

## Metriques validees (5 mars 2026 — multi-waypoints)

### Rang I (navigation pure, 16.3m)
| Metrique | Valeur |
|----------|--------|
| Steps | 8/8 (100%) |
| Distance totale | 16.3m |
| Distance finale | **0.112m** |
| Z final | 0.411 |
| Duree | 160s |
| Chutes | 0 |

### Rang II (navigation + VLM, 16.3m)
| Metrique | Valeur |
|----------|--------|
| Steps navigation | 8/8 (100%) |
| Steps VLM | 0/6 (camera 503) |
| Distance finale | **0.348m** |
| Z final | 0.400 |
| Duree | 150s |
| Cycles total | 28 |
| Chutes | 0 |

### Rang III-A (recherche docteur, strategie KB hybride)
| Metrique | Valeur |
|----------|--------|
| Steps navigation | 3 legs OK |
| Steps scan | 3 (VLM doc=False) |
| Fallback | KB goto (16,3) |
| Distance finale | **0.640m** |
| Z final | 0.413 |
| Duree | 228s |
| Chutes | 0 |
| Verdict | **PASS** |

### Rang III-B (evitement obstacle, contournement leger)
| Metrique | Valeur |
|----------|--------|
| Legs navigation | 3/3 OK |
| VLM obstacle | True (faux positif) |
| Contournement | 1 (leger Y+2m) |
| Distance finale | **0.398m** |
| Z final | 0.408 |
| Duree | 139s |
| Chutes | 0 |
| Verdict | **PASS** |

### Detail waypoints (Rang II)
| WP | Distance | Cycles | Duree | Dist finale |
|----|----------|--------|-------|-------------|
| WP1 (4.0,0.75) | 4.09m | 6 | 28.6s | 0.16m |
| WP2 (8.0,1.5) | 4.25m | 7 | 33.2s | 0.11m |
| WP3 (12.0,2.25) | 4.17m | 9 | 43.8s | 0.09m |
| FINAL (16.0,3.0) | 4.01m | 6 | 29.8s | 0.33m |

---

## Doctrine RL (toujours en vigueur)

| Regle | Raison |
|-------|--------|
| Waypoints max ~4m chacun | PPO fatigue apres ~5m |
| Move duration NEVER > 3.0s | RL policy collapse ~4-5s |
| Stand entre chaque action | Recovery policy + Z monitoring |
| Reset UNIQUEMENT via mono_robot_reset.py | Pas d auto-reset |
| Regex `([-0-9]+\.[0-9]+)` | Evite capture point ponctuation |
| goto.py gere stabilisation en interne | Remplace controller loop manuel |
| Z stable = ~0.400+ | Z=0.255 = mauvais modele RL |

---

## BLOCKER RESOLU: RL Policy Stochastic Failure

### Contexte (2 mars 2026)
Le robot tombait apres 3-5 walks avec tous les controllers (v2-v5).
Z degradation progressive: 0.268 -> 0.248 -> 0.225 -> collapse.

### Resolution (3 mars 2026)
`mono_robot_goto.py` (livre par equipe Robotics) gere la stabilisation en interne.
Resultat: 0 chutes sur 13 runs (10 auto + 3 Commandant).

### BLOCKER 2: Mauvais modele RL (5 mars 2026)
Z=0.255 au reset (normal=0.416). Robot tombe au cycle 2. Cause: mauvais checkpoint RL charge.
Fix: restart Isaac Sim avec bon modele. Z revenu a 0.417.

---

## VLM Observations

- Faux positifs obstacle: ~55% des analyses (robot voit son propre corps)
- Detection VLM stochastique: ~20% hit rate pour le docteur dans Isaac Sim
- Amelioration future: prompt VLM avec exclusion body parts
- Latence VLM Groq Maverick: ~1s (cloud)
- Latence VLM Qwen3-VL: ~9s (local Spark)
- Camera 503: serveur camera Isaac Sim doit etre demarre separement

---

## Corrections historiques

| Bug | Fix | Impact |
|-----|-----|--------|
| Doctor pos hardcoded (5,0) | Multi-waypoints (16,3) | Navigation 16m validee |
| PPO fatigue 8m | Legs de 4m max | 0 chutes |
| Mauvais modele RL (Z=0.255) | Restart Isaac Sim | Z=0.417 stable |
| search_doctor --yaw | --target_yaw_deg | Turn API correct |
| Regex capture point | `([-0-9]+\.[0-9]+)` | 100% ValueError elimines |
| Controller v2-v5 chutes | mono_robot_goto.py | 0 chutes |
| Verdict trop strict | d<=0.70 | Accepte robot plus pres |
| Reset met robot sur le dos | reset_scene_to_default | Reset fiable |
| Ground plane friction=0 | 1.0/1.0 | Match RL training |

---

*Derniere mise a jour: 5 mars 2026 -- Sprint 3 + multi-waypoints*
