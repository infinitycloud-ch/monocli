# MonoCLI

<p align="center">
  <img src="assets/cover.png" width="700" alt="MonoCLI">
</p>

A persistent brain for robots. Python CLI + Swift macOS app that gives quadruped robots memory, structured missions, and measurable cognitive evolution — because nothing existed to do this.

![Python](https://img.shields.io/badge/Python-3.11-blue)
![Swift](https://img.shields.io/badge/Swift-SwiftUI-orange)
![Groq](https://img.shields.io/badge/LLM-Groq_llama--3.3--70b-green)
![Isaac Sim](https://img.shields.io/badge/Isaac_Sim-5.1.0-76B900?logo=nvidia)
![Tests](https://img.shields.io/badge/Tests-99.8%25_pass-brightgreen)
![License](https://img.shields.io/badge/license-MIT-green)

## Why MonoCLI Exists

Every robotics framework resets between sessions. The robot that helped you yesterday has no idea who you are today. There was no tool to give a robot:
- **Persistent memory** that survives across sessions
- **Structured missions** (not just prompts — executable YAML playbooks)
- **Certified competence levels** (not just "it works" — formally tested ranks)
- **Continuous learning** from its own experience

MonoCLI was built because this tool didn't exist. It is original, not a wrapper.

## How It Works

Two components form an ecosystem — the CLI executes, the app visualizes and controls:

```
┌──────────────────────────────────────────────────────┐
│  MISSION CONTROL (Swift macOS App)                    │
│  6 tabs: Memory | Scribe | Jedi | Epreuves |        │
│          Doctrine | Spark GPU                         │
│  Monitors KB state, launches playbooks, controls GPU  │
└──────────────────────┬───────────────────────────────┘
                       │ SQLite (monocli.db)
┌──────────────────────┴───────────────────────────────┐
│  MONO CLI (Python)                                    │
│  11 tools: create/edit/shell/ask/plan/move/sense/... │
│  Backends: Groq (cloud) | Ollama (Spark GPU) |       │
│            Nemotron (DGX)                             │
│  Scribe: automatic knowledge distillation             │
└──────────────────────┬───────────────────────────────┘
                       │ SSH + ROS2
┌──────────────────────┴───────────────────────────────┐
│  ROBOT (Unitree Go2 in Isaac Sim)                     │
│  7 scripts: sense/move/turn/stand/goto/look/reset    │
│  RL PPO locomotion | Camera + VLM perception          │
└──────────────────────────────────────────────────────┘
```

## Playbooks — The Core Innovation

Playbooks are executable YAML files that orchestrate complete robotic missions. Think CI/CD pipelines, but for robots:

```yaml
# Rang_I_Va_voir_le_docteur.yaml — Padawan Certification
name: "Rang I — Go see the doctor"
description: "Navigate 16.3m across 4 waypoints to reach the doctor"
jedi: jedi-spark
steps:
  - name: "Reset robot"
    action: shell
    command: "python3 mono_robot_reset.py"
    timeout: 15

  - name: "Sense initial position"
    action: shell
    command: "python3 mono_robot_sense.py"
    timeout: 10

  - name: "Navigate to waypoint 1 (4.0, 0.75)"
    action: shell
    command: "python3 mono_robot_goto.py --target_x 4.0 --target_y 0.75 --dist_stop 0.5"
    timeout: 60

  # ... 4 more waypoints ...

  - name: "Verdict"
    action: shell
    command: "python3 mono_robot_sense.py"
    expected_output: "PASS"
    timeout: 10
```

### Available Playbooks

| Playbook | Steps | Focus | Pass Criteria |
|----------|-------|-------|---------------|
| `Go2_First_Steps.yaml` | 6 | Basic locomotion test | Robot walks and stands |
| `Go2_Doctor_Approach_UseCase01.yaml` | 14 | Full navigation + VLM | dist ≤ 0.7m, Z > 0.15 |
| `Rang_I_Va_voir_le_docteur.yaml` | 8 | 16.3m navigation | dist ≤ 0.9m |
| `Rang_II_Regarde_et_comprends.yaml` | 14 | Navigation + camera + VLM | dist ≤ 0.9m + 3 VLM cycles |
| `Rang_III_Ou_est_le_docteur.yaml` | 10 | 360° scan + find doctor | Detect + navigate |
| `Rang_III_Obstacle_sur_le_chemin.yaml` | 12 | Obstacle detection + contour | Avoid + reach goal |
| `Epreuve_Jedi_Spark.yaml` | 7 | Infrastructure validation | All 7 checks pass |

## Jedi Rank System

Each rank is a **formal certification level**. The robot must pass all tests to advance:

| Rank | Title | What It Proves | Key Metric |
|------|-------|---------------|------------|
| **I** | Padawan | Basic navigation (16.3m, 4 waypoints) | 0.112m final accuracy, 0 falls |
| **II** | Apprentice | Navigation + camera perception (VLM) | 0.348m accuracy, 28 cycles |
| **III-A** | Knight (Search) | Find doctor dynamically (360° scan) | 0.640m, KB fallback works |
| **III-B** | Knight (Avoid) | Obstacle detection + planned contour | 0.398m, reproducible path |
| **IV** | Master | Multi-robot coordination, companion care | *Planned* |

All ranks I through III-B: **PASSED** (March 2026, 0 falls across 13+ runs).

## Knowledge Base (Gen2)

Five-table SQLite database with automatic learning:

```
monocli.db
├── globals          → 11 rows (5 skills + 6 rules)
├── jedi_profiles    → Project-specific agent configs
├── profile_items    → Skills/rules per Jedi profile
├── clusters         → Knowledge zones (navigation, perception, safety)
└── entries          → 71+ D/A/E entries (doctrine/architecture/state)
```

### Cold Start Injection

Every session starts with context assembled from the KB:
1. Global skills and rules
2. Active Jedi profile (system prompt + project skills)
3. Active cluster entries (doctrine, architecture, state)

Result: ~3,500 chars of accumulated knowledge injected into the LLM. The robot reuses conventions from past sessions **without being briefed again**.

### Memory Loop (Proven)

| Iteration | Context Available | Task Success |
|-----------|------------------|-------------|
| Session 1 | None (cold start) | 57% |
| Session 2 | Scribe distilled Session 1 | 86% |
| Session 3 | Full KB injected | **100%** |

Three iterations to convergence. The Scribe extracts concrete doctrine from each session:
- **Good:** "Waypoints ≤ 4m because PPO fatigues after 5m"
- **Bad:** "Waypoints should be small" *(rejected — no concrete value)*

## Scribe — Continuous Learning

The Padawan Scribe watches sessions and automatically distills knowledge:

```
Session execution → Transcript captured → Scribe analyzes (Qwen, temp=0.1)
    → Extracts JSON entries (doctrine/architecture/state)
    → Writes to KB (source='scrib')
    → Next session: Cold Start injects updated knowledge
    → LLM reuses learned conventions automatically
```

Categories:
- **Doctrine (D):** Rules learned from experience
- **Architecture (A):** Technical decisions
- **State (E):** Runtime observations with concrete values

## Mission Control (Swift macOS App)

Native SwiftUI application with 6 tabs:

| Tab | View | Purpose |
|-----|------|---------|
| Memory | `MemorySemanticView` + `MemoryEpisodicView` | Visualize KB state + session logs |
| Scribe | `PadawanScribView` | Start/stop Scribe, monitor learning |
| Jedi | `JediInstructionsView` | Edit agent profiles, skills, rules |
| Epreuves | `EpreuvesJediView` (1,560 LOC) | Launch playbooks, track step-by-step results |
| Doctrine | `DoctrineView` | Manage doctrine rules, priority, categories |
| Spark | `SparkStatusView` | Monitor 6 GPU services (Ollama, Nemotron, TTS, Whisper, ComfyUI) |

## CLI Tools

11 execution tools available to the LLM:

| Tool | Purpose | Example |
|------|---------|---------|
| `mono_create` | Create file/directory | `mono_create path=app.py content="..."` |
| `mono_edit` | Replace file content | `mono_edit path=app.py content="..."` |
| `mono_edit_diff` | Surgical text replacement | `mono_edit_diff path=app.py old="x" new="y"` |
| `mono_shell` | Execute bash command | `mono_shell command="python3 test.py"` |
| `mono_ask` | Query LLM (Groq/Ollama) | `mono_ask backend=groq prompt="..."` |
| `mono_plan` | Multi-step task decomposition | `mono_plan objective="..." steps=[...]` |
| `mono_ls` | List directory | `mono_ls path=./src` |
| `mono_pwd` | Current directory | — |
| `mono_copy` | Copy files | `mono_copy source=a.py destination=b.py` |
| `mono_move` | Move/rename | `mono_move source=old.py destination=new.py` |
| `mono_remove` | Delete file | `mono_remove path=temp.py` |

**Performance:** Shell interface executes in 2-4s (vs 8-15s with traditional JSON function calling — **85% faster**, ADR-002).

## VLM Perception Pipeline

Camera perception via Groq Maverick VLM with local fallback:

```python
# Robot captures frame → Groq Maverick VLM analyzes → Structured JSON
{
  "doctor_visible": true,
  "doctor_direction": "ahead-right",
  "obstacle": false,
  "obstacle_type": null,
  "scene": "hospital corridor with medical equipment"
}
```

- **Primary:** Groq Maverick (meta-llama/llama-4-maverick-17b, ~1s)
- **Fallback:** Qwen3-VL on Spark Ollama (~9s)
- Used in Rank II+ playbooks for perception-aware navigation

## Tech Stack

| Component | Technology |
|-----------|------------|
| CLI | Python 3.11, Click, Rich |
| App | Swift, SwiftUI, GRDB 6.29.3 |
| Database | SQLite (5 tables, cold start injection) |
| Cloud LLM | Groq (llama-3.3-70b-versatile, <200ms) |
| Local LLM | Ollama on Spark GPU (qwen3-coder) |
| Vision | Groq Maverick VLM + Qwen3-VL fallback |
| Robot | Unitree Go2 EDU (12 DOF, Isaac Sim 5.1.0) |
| Middleware | ROS2 Jazzy + FastDDS |
| GPU | NVIDIA DGX Spark (Blackwell, 128GB) |

## Project Structure

```
monocli/
├── README.md
├── tools.json                           # 11 CLI tool definitions
├── setup.py                             # Python package
├── Playbooks/                           # 16 executable YAML missions
│   ├── Rang_I_Va_voir_le_docteur.yaml   # Padawan certification
│   ├── Rang_II_Regarde_et_comprends.yaml# Navigation + VLM
│   ├── Rang_III_Ou_est_le_docteur.yaml  # Search (360° scan)
│   ├── Rang_III_Obstacle_sur_le_chemin.yaml # Obstacle avoidance
│   ├── Go2_Doctor_Approach_UseCase01.yaml   # Full use case (14 steps)
│   ├── Epreuve_Jedi_Spark.yaml          # Infrastructure validation
│   └── ...
├── mono/                                # Python CLI package
│   ├── cli/main.py                      # Entry point (2,550 LOC)
│   ├── adapters/
│   │   ├── groq/client.py               # Cloud LLM backend
│   │   ├── ollama/client.py             # Local LLM (Spark GPU)
│   │   ├── vision.py                    # VLM pipeline
│   │   ├── camera/client.py             # Robot camera
│   │   ├── approach_doctor.py           # Multi-waypoint navigation
│   │   ├── search_doctor.py             # 360° scan + detect
│   │   ├── avoid_obstacle.py            # Obstacle contournement
│   │   └── tools/executor.py            # Tool execution engine
│   ├── agents/scribe.py                 # Padawan Scribe (learning)
│   └── db/knowledge_manager.py          # KB access layer
├── MissionControl/                      # Swift macOS app sources
│   ├── ContentView.swift                # 6-tab navigator
│   ├── EpreuvesJediView.swift           # Playbook launcher (1,560 LOC)
│   ├── MemorySemanticView.swift         # KB visualization
│   ├── SparkStatusView.swift            # GPU monitoring
│   ├── PlaybookGeneratorService.swift   # Mission generation
│   └── ...                             # 18 Swift files total
├── tests/                               # Unit + integration tests
└── docs/                                # Architecture, specs, evidence
    ├── monocli-knowledge-base-jedi-spec-v2.md  # KB design (34KB)
    ├── architecture.md
    └── MONOCLI_TECHNICAL_EVIDENCE.md    # IEEE-format evidence
```

## Results

| Metric | Value |
|--------|-------|
| QA pass rate | **99.8%** (389/390) |
| Jedi Ranks passed | **4/4** (I, II, III-A, III-B) |
| Navigation falls | **0** across 13+ runs |
| Memory convergence | **3 iterations** (57% → 86% → 100%) |
| CLI latency (Groq) | **0.33s** (TTI: 0.125s, TPS: 220) |
| Tool execution | **2-4s** (vs 8-15s traditional, +85%) |
| KB entries | **71+** (14 STRAT + ~50 Scribe-auto + 7 manual) |

## License

MIT License. See [LICENSE](LICENSE) for details.

## Author

Built by **Mr D** — Founder of [Infinity Cloud](https://infinitycloud.ch), Switzerland.

Part of the **Ferme Agentique** ecosystem. See also: [RoboticProgramAI](https://github.com/infinitycloud-ch/roboticprogramai) (the robot framework MonoCLI controls) and [La Poste de Moulinsart](https://github.com/infinitycloud-ch/la-poste-de-moulinsart) (the agent orchestration system).
