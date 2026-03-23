# MonoCLI Knowledge Base + Jedi Profiles — Spec v2

**Date :** 20 Février 2026
**Auteur :** Agent STRAT
**Status :** VALIDÉE — Prête pour implémentation

---

## 1. Architecture Conceptuelle

```
Cold Start Injection (système prompt LLM)
═══════════════════════════════════════════
│
├── GLOBAL SKILLS (5)          ← Capacités permanentes, tous projets
├── GLOBAL RULES (6)           ← Règles permanentes, tous projets
│
├── JEDI ACTIF                 ← Profil projet activé
│   ├── System Prompt          ← Prompt spécifique au projet
│   ├── Profile Skills (4)     ← Compétences projet
│   └── Profile Rules (5)      ← Règles projet
│
└── CLUSTERS ACTIFS            ← Mémoire vivante du projet
    ├── Cluster "sprint-1"
    │   ├── Doctrine (D)       ← Règles apprises
    │   ├── Architecture (A)   ← Décisions techniques
    │   └── État (E)           ← Observations runtime
    └── Cluster "spark-gpu"
        ├── Doctrine (D)
        ├── Architecture (A)
        └── État (E)
```

### Glossaire
- **Jedi** = Profil Projet (déconnectable, toute sa mémoire dort en DB)
- **Épreuve** = Chapitre du projet (playbook rejouable)
- **Cluster** = Zone mémoire (créée par Scrib automatiquement)
- **Global** = S'applique à TOUS les projets, toujours injecté
- **Profile** = S'applique uniquement au Jedi actif

---

## 2. Schéma Base de Données (5 tables)

### Table `globals`
Skills et rules qui s'appliquent à TOUS les projets.

```sql
CREATE TABLE globals (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    type TEXT NOT NULL CHECK(type IN ('skill', 'rule')),
    content TEXT NOT NULL,
    priority INTEGER NOT NULL DEFAULT 3,
    active BOOLEAN NOT NULL DEFAULT 1,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX idx_globals_type ON globals(type);
CREATE INDEX idx_globals_active ON globals(active);
```

### Table `jedi_profiles`
Profils projet. Un seul actif à la fois.

```sql
CREATE TABLE jedi_profiles (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    description TEXT,
    system_prompt TEXT NOT NULL DEFAULT '',
    model TEXT NOT NULL DEFAULT 'qwen3-coder',
    active BOOLEAN NOT NULL DEFAULT 0,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX idx_jedi_active ON jedi_profiles(active);
```

### Table `profile_items`
Skills et rules spécifiques à un Jedi.

```sql
CREATE TABLE profile_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    jedi_id INTEGER NOT NULL,
    type TEXT NOT NULL CHECK(type IN ('skill', 'rule')),
    content TEXT NOT NULL,
    priority INTEGER NOT NULL DEFAULT 3,
    active BOOLEAN NOT NULL DEFAULT 1,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (jedi_id) REFERENCES jedi_profiles(id) ON DELETE CASCADE
);
CREATE INDEX idx_profile_items_jedi ON profile_items(jedi_id);
CREATE INDEX idx_profile_items_type ON profile_items(type);
```

### Table `clusters`
Zones mémoire par projet. Créées par le Scrib automatiquement.

```sql
CREATE TABLE clusters (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    jedi_id INTEGER NOT NULL,
    name TEXT NOT NULL,
    slug TEXT NOT NULL,
    description TEXT,
    active BOOLEAN NOT NULL DEFAULT 1,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (jedi_id) REFERENCES jedi_profiles(id) ON DELETE CASCADE,
    UNIQUE(jedi_id, slug)
);
CREATE INDEX idx_clusters_jedi ON clusters(jedi_id);
```

### Table `entries`
Entrées D/A/E dans les clusters.

```sql
CREATE TABLE entries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    cluster_id INTEGER NOT NULL,
    category TEXT NOT NULL CHECK(category IN ('doctrine', 'architecture', 'etat')),
    content TEXT NOT NULL,
    source TEXT DEFAULT 'manual',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (cluster_id) REFERENCES clusters(id) ON DELETE CASCADE
);
CREATE INDEX idx_entries_cluster ON entries(cluster_id);
CREATE INDEX idx_entries_category ON entries(category);
```

---

## 3. Données Initiales

### 3.1 Global Skills (5)

| # | Contenu | Priorité |
|---|---------|----------|
| 1 | Opérations fichier : mono_create, mono_edit, mono_edit_diff, mono_remove, mono_copy, mono_move | 1 |
| 2 | Recherche et lecture : mono_glob, mono_grep, mono_read, mono_ls, mono_pwd | 1 |
| 3 | Exécution shell : mono_shell (confirmation requise pour commandes destructives) | 2 |
| 4 | Requêtes LLM : mono_ask via Spark GPU (OLLAMA_HOST=http://<SPARK_IP>:11434) | 2 |
| 5 | Planification : mono_plan pour décomposer les tâches complexes en étapes | 3 |

### 3.2 Global Rules (6)

| # | Contenu | Priorité |
|---|---------|----------|
| 1 | Toujours logger les sessions dans session_logs/ avec horodatage | 1 |
| 2 | Architecture Table Rase : pas de frameworks, pas de dépendances externes | 1 |
| 3 | Réponses courtes, précises, en français | 2 |
| 4 | Pas de commandes destructives (rm -rf, drop) sans confirmation explicite | 1 |
| 5 | Utiliser Spark GPU via OLLAMA_HOST quand le service est disponible | 2 |
| 6 | Sauvegarder les résultats et apprentissages dans monocli.db | 3 |

### 3.3 Jedi WebDev (1 profil actif)

```
name: "Jedi WebDev"
description: "Développement web front/back - sites et applications"
model: "qwen3-coder"
active: true
system_prompt: |
  Tu es un développeur web expert. Tu maîtrises HTML5, CSS3, JavaScript vanilla et Python.
  Tu construis des sites et applications web en respectant l'Architecture Table Rase :
  pas de frameworks lourds, pas de CDN, tout en local.
  Tu écris du code propre, sémantique et accessible.
```

### 3.4 Profile Skills WebDev (4)

| # | Contenu | Priorité |
|---|---------|----------|
| 1 | HTML5 sémantique + CSS3 custom properties + responsive mobile-first | 1 |
| 2 | JavaScript ES6+ vanilla - pas de framework sauf si explicitement demandé | 2 |
| 3 | Python Flask/FastAPI pour les backends API REST | 2 |
| 4 | SQLite pour le stockage local, requêtes paramétrées obligatoires | 3 |

### 3.5 Profile Rules WebDev (5)

| # | Contenu | Priorité |
|---|---------|----------|
| 1 | Mobile-first responsive design obligatoire | 1 |
| 2 | Accessibilité WCAG 2.1 niveau AA minimum | 1 |
| 3 | Pas de CDN : tout en local (fonts, libs, assets) | 2 |
| 4 | Couleurs et typo dans des CSS custom properties (:root) | 2 |
| 5 | Tester dans Safari + Chrome avant livraison | 3 |

---

## 4. Cold Start — Assemblage du System Prompt

Fonction `get_full_system_prompt()` qui assemble le prompt injecté au LLM :

```
=== CAPACITÉS GLOBALES ===
{pour chaque global skill actif, ordonné par priorité}
- {content}

=== RÈGLES GLOBALES ===
{pour chaque global rule actif, ordonné par priorité}
- [{priorité_emoji}] {content}

=== PROFIL ACTIF : {jedi.name} ===
{jedi.system_prompt}

--- Compétences Projet ---
{pour chaque profile skill actif du jedi}
- {content}

--- Règles Projet ---
{pour chaque profile rule actif du jedi}
- [{priorité_emoji}] {content}

=== MÉMOIRE PROJET ===
{pour chaque cluster actif du jedi}
## {cluster.name}
### Doctrine
{entries de catégorie doctrine, max 5}
### Architecture
{entries de catégorie architecture, max 5}
```

**Priorité emoji :**
- 1 = 🔴 (critique)
- 2 = 🟡 (important)
- 3 = 🟢 (normal)

**Note :** Les entries de catégorie "etat" ne sont PAS injectées dans le cold start (trop volatile). Seules doctrine + architecture sont injectées.

---

## 5. Maquettes Swift

### Tab 0 — Knowledge Base (remplace Mission Control)

```
┌──────────────────────────────────────────────────────────┐
│  🧠 Knowledge Base              [Refresh] [Jedi: WebDev]│
├──────────────────────────────────────────────────────────┤
│                                                          │
│  ═══ CAPACITÉS GLOBALES ═══                    (cyan)    │
│  ┌─────────────────────────────────────────────────────┐ │
│  │ 🔴 Opérations fichier : mono_create, mono_edit...  │ │
│  │ 🔴 Recherche et lecture : mono_glob, mono_grep...  │ │
│  │ 🟡 Exécution shell : mono_shell (confirmation...)  │ │
│  │ 🟡 Requêtes LLM : mono_ask via Spark GPU...       │ │
│  │ 🟢 Planification : mono_plan pour décomposer...    │ │
│  └─────────────────────────────────────────────────────┘ │
│                                                          │
│  ═══ RÈGLES GLOBALES ═══                      (orange)   │
│  ┌─────────────────────────────────────────────────────┐ │
│  │ 🔴 Toujours logger les sessions...                 │ │
│  │ 🔴 Architecture Table Rase...                      │ │
│  │ 🔴 Pas de commandes destructives...                │ │
│  │ 🟡 Réponses courtes, précises, en français         │ │
│  │ 🟡 Utiliser Spark GPU via OLLAMA_HOST...           │ │
│  │ 🟢 Sauvegarder les résultats dans monocli.db      │ │
│  └─────────────────────────────────────────────────────┘ │
│                                                          │
│  ═══ PROFIL: Jedi WebDev ═══                  (purple)   │
│  ┌──────────────────────┬──────────────────────────────┐ │
│  │ Compétences Projet   │ Règles Projet               │ │
│  │ • HTML5 sémantique   │ 🔴 Mobile-first responsive  │ │
│  │ • JavaScript ES6+    │ 🔴 Accessibilité WCAG 2.1   │ │
│  │ • Python Flask/Fast  │ 🟡 Pas de CDN, tout local   │ │
│  │ • SQLite local       │ 🟡 CSS custom properties    │ │
│  │                      │ 🟢 Tester Safari + Chrome   │ │
│  └──────────────────────┴──────────────────────────────┘ │
│                                                          │
│  ═══ CLUSTERS ═══                             (green)    │
│  ▶ sprint-1 (3D, 2A, 1E)         [cluster pliable]     │
│  ▶ spark-gpu (1D, 3A, 0E)        [cluster pliable]     │
│                                                          │
└──────────────────────────────────────────────────────────┘
```

### Tab 2 — Jedi Profiles (remplace Instructions Jedi)

```
┌──────────────────────────────────────────────────────────┐
│  🎯 Jedi Profiles                          [+ Nouveau]  │
├──────────────────────────────────────────────────────────┤
│                                                          │
│  ┌─────────────────────┐  ┌─────────────────────┐       │
│  │  🟢 Jedi WebDev     │  │  ⚪ Jedi DevOps     │       │
│  │  ━━━━━━━━━━━━━━━━━  │  │  ━━━━━━━━━━━━━━━━━  │       │
│  │  ACTIF              │  │  Inactif            │       │
│  │  qwen3-coder        │  │  qwen3-coder        │       │
│  │  4 skills, 5 rules  │  │  0 skills, 0 rules  │       │
│  │  2 clusters         │  │  0 clusters         │       │
│  │                     │  │                     │       │
│  │  [Modifier]         │  │  [Activer ce Jedi]  │       │
│  └─────────────────────┘  └─────────────────────┘       │
│                                                          │
│  ═══ DÉTAIL: Jedi WebDev ═══                             │
│  ┌─────────────────────────────────────────────────────┐ │
│  │ System Prompt:                        [Éditer]      │ │
│  │ ┌─────────────────────────────────────────────────┐ │ │
│  │ │ Tu es un développeur web expert...              │ │ │
│  │ └─────────────────────────────────────────────────┘ │ │
│  │                                                     │ │
│  │ Modèle: [qwen3-coder ▾]                            │ │
│  │                                                     │ │
│  │ Skills Projet:              Rules Projet:           │ │
│  │ [+] HTML5 sémantique...    [+] 🔴 Mobile-first... │ │
│  │ [+] JavaScript ES6+...     [+] 🔴 Accessibilité.. │ │
│  │ [+] Python Flask/Fast...   [+] 🟡 Pas de CDN...   │ │
│  │ [+] SQLite local...        [+] 🟡 CSS custom...   │ │
│  │                             [+] 🟢 Tester Safari.. │ │
│  └─────────────────────────────────────────────────────┘ │
│                                                          │
└──────────────────────────────────────────────────────────┘
```

### Tab 4 — Global Skills & Rules (remplace Doctrine)

```
┌──────────────────────────────────────────────────────────┐
│  ⚡ Global Skills & Rules           [+ Skill] [+ Rule]  │
├──────────────────────────────────────────────────────────┤
│                                                          │
│  ═══ SKILLS (capacités permanentes) ═══        (cyan)    │
│  ┌─────────────────────────────────────────────────────┐ │
│  │ 🔴 Opérations fichier...              [✏️] [🗑️]   │ │
│  │ 🔴 Recherche et lecture...            [✏️] [🗑️]   │ │
│  │ 🟡 Exécution shell...                [✏️] [🗑️]   │ │
│  │ 🟡 Requêtes LLM...                   [✏️] [🗑️]   │ │
│  │ 🟢 Planification...                  [✏️] [🗑️]   │ │
│  └─────────────────────────────────────────────────────┘ │
│                                                          │
│  ═══ RULES (règles permanentes) ═══          (orange)    │
│  ┌─────────────────────────────────────────────────────┐ │
│  │ 🔴 Toujours logger les sessions...   [✏️] [🗑️]   │ │
│  │ 🔴 Architecture Table Rase...        [✏️] [🗑️]   │ │
│  │ 🔴 Pas de commandes destructives...  [✏️] [🗑️]   │ │
│  │ 🟡 Réponses courtes, précises...     [✏️] [🗑️]   │ │
│  │ 🟡 Utiliser Spark GPU...             [✏️] [🗑️]   │ │
│  │ 🟢 Sauvegarder les résultats...      [✏️] [🗑️]   │ │
│  └─────────────────────────────────────────────────────┘ │
│                                                          │
│  ─── Formulaire ───────────────────────────────────────  │
│  │ Type: [Skill ▾ / Rule ▾]                            │ │
│  │ Contenu: [____________________________________]     │ │
│  │ Priorité: [1🔴] [2🟡] [3🟢]                        │ │
│  │                                    [Enregistrer]    │ │
│  └─────────────────────────────────────────────────────┘ │
└──────────────────────────────────────────────────────────┘
```

---

## 6. Python Backend — Fonctions requises

Fichier : `mono/db/knowledge_manager.py` (nouveau)

```python
import sqlite3
import os

DB_PATH = "~//moulinsart/projects/mono-cli/monocli.db"

class KnowledgeManager:
    def __init__(self, db_path=DB_PATH):
        self.db_path = db_path

    def _connect(self):
        return sqlite3.connect(self.db_path)

    # --- Globals ---
    def get_globals(self, type):
        """Retourne les skills ou rules globaux actifs, triés par priorité."""
        conn = self._connect()
        cur = conn.execute(
            "SELECT id, content, priority FROM globals WHERE type=? AND active=1 ORDER BY priority ASC",
            (type,)
        )
        rows = cur.fetchall()
        conn.close()
        return [{"id": r[0], "content": r[1], "priority": r[2]} for r in rows]

    def add_global(self, type, content, priority=3):
        conn = self._connect()
        conn.execute(
            "INSERT INTO globals (type, content, priority) VALUES (?, ?, ?)",
            (type, content, priority)
        )
        conn.commit()
        conn.close()

    def delete_global(self, id):
        conn = self._connect()
        conn.execute("DELETE FROM globals WHERE id=?", (id,))
        conn.commit()
        conn.close()

    # --- Jedi Profiles ---
    def get_active_profile(self):
        """Retourne le Jedi actif."""
        conn = self._connect()
        cur = conn.execute(
            "SELECT id, name, description, system_prompt, model FROM jedi_profiles WHERE active=1 LIMIT 1"
        )
        row = cur.fetchone()
        conn.close()
        if row:
            return {"id": row[0], "name": row[1], "description": row[2],
                    "system_prompt": row[3], "model": row[4]}
        return None

    def get_all_profiles(self):
        conn = self._connect()
        cur = conn.execute("SELECT id, name, description, system_prompt, model, active FROM jedi_profiles ORDER BY active DESC, name ASC")
        rows = cur.fetchall()
        conn.close()
        return [{"id": r[0], "name": r[1], "description": r[2],
                 "system_prompt": r[3], "model": r[4], "active": bool(r[5])} for r in rows]

    def activate_profile(self, jedi_id):
        """Active un Jedi et désactive tous les autres."""
        conn = self._connect()
        conn.execute("UPDATE jedi_profiles SET active=0, updated_at=CURRENT_TIMESTAMP")
        conn.execute("UPDATE jedi_profiles SET active=1, updated_at=CURRENT_TIMESTAMP WHERE id=?", (jedi_id,))
        conn.commit()
        conn.close()

    # --- Profile Items ---
    def get_profile_items(self, jedi_id, type):
        """Retourne les skills ou rules du profil, triés par priorité."""
        conn = self._connect()
        cur = conn.execute(
            "SELECT id, content, priority FROM profile_items WHERE jedi_id=? AND type=? AND active=1 ORDER BY priority ASC",
            (jedi_id, type)
        )
        rows = cur.fetchall()
        conn.close()
        return [{"id": r[0], "content": r[1], "priority": r[2]} for r in rows]

    def add_profile_item(self, jedi_id, type, content, priority=3):
        conn = self._connect()
        conn.execute(
            "INSERT INTO profile_items (jedi_id, type, content, priority) VALUES (?, ?, ?, ?)",
            (jedi_id, type, content, priority)
        )
        conn.commit()
        conn.close()

    # --- Clusters ---
    def get_active_clusters(self, jedi_id):
        """Retourne les clusters actifs du Jedi avec le count D/A/E."""
        conn = self._connect()
        cur = conn.execute(
            """SELECT c.id, c.name, c.slug, c.description,
                      (SELECT COUNT(*) FROM entries WHERE cluster_id=c.id AND category='doctrine') as d_count,
                      (SELECT COUNT(*) FROM entries WHERE cluster_id=c.id AND category='architecture') as a_count,
                      (SELECT COUNT(*) FROM entries WHERE cluster_id=c.id AND category='etat') as e_count
               FROM clusters c WHERE c.jedi_id=? AND c.active=1 ORDER BY c.created_at DESC""",
            (jedi_id,)
        )
        rows = cur.fetchall()
        conn.close()
        return [{"id": r[0], "name": r[1], "slug": r[2], "description": r[3],
                 "d_count": r[4], "a_count": r[5], "e_count": r[6]} for r in rows]

    def create_cluster(self, jedi_id, name, slug, description=""):
        conn = self._connect()
        conn.execute(
            "INSERT OR IGNORE INTO clusters (jedi_id, name, slug, description) VALUES (?, ?, ?, ?)",
            (jedi_id, name, slug, description)
        )
        conn.commit()
        conn.close()

    # --- Entries ---
    def get_entries(self, cluster_id, category=None):
        """Retourne les entries d'un cluster, optionnellement filtrées par catégorie."""
        conn = self._connect()
        if category:
            cur = conn.execute(
                "SELECT id, category, content, source, created_at FROM entries WHERE cluster_id=? AND category=? ORDER BY created_at DESC",
                (cluster_id, category)
            )
        else:
            cur = conn.execute(
                "SELECT id, category, content, source, created_at FROM entries WHERE cluster_id=? ORDER BY category, created_at DESC",
                (cluster_id,)
            )
        rows = cur.fetchall()
        conn.close()
        return [{"id": r[0], "category": r[1], "content": r[2], "source": r[3], "created_at": r[4]} for r in rows]

    def add_entry(self, cluster_id, category, content, source="manual"):
        conn = self._connect()
        conn.execute(
            "INSERT INTO entries (cluster_id, category, content, source) VALUES (?, ?, ?, ?)",
            (cluster_id, category, content, source)
        )
        conn.commit()
        conn.close()

    # --- Cold Start ---
    def get_full_system_prompt(self):
        """Assemble le prompt complet pour cold start."""
        lines = []

        # Global Skills
        skills = self.get_globals('skill')
        if skills:
            lines.append("=== CAPACITÉS GLOBALES ===")
            for s in skills:
                lines.append(f"- {s['content']}")
            lines.append("")

        # Global Rules
        rules = self.get_globals('rule')
        if rules:
            lines.append("=== RÈGLES GLOBALES ===")
            for r in rules:
                emoji = {1: "🔴", 2: "🟡", 3: "🟢"}.get(r['priority'], "⚪")
                lines.append(f"- [{emoji}] {r['content']}")
            lines.append("")

        # Active Profile
        profile = self.get_active_profile()
        if profile:
            lines.append(f"=== PROFIL ACTIF : {profile['name']} ===")
            lines.append(profile['system_prompt'])
            lines.append("")

            # Profile Skills
            p_skills = self.get_profile_items(profile['id'], 'skill')
            if p_skills:
                lines.append("--- Compétences Projet ---")
                for s in p_skills:
                    lines.append(f"- {s['content']}")
                lines.append("")

            # Profile Rules
            p_rules = self.get_profile_items(profile['id'], 'rule')
            if p_rules:
                lines.append("--- Règles Projet ---")
                for r in p_rules:
                    emoji = {1: "🔴", 2: "🟡", 3: "🟢"}.get(r['priority'], "⚪")
                    lines.append(f"- [{emoji}] {r['content']}")
                lines.append("")

            # Active Clusters (doctrine + architecture only)
            clusters = self.get_active_clusters(profile['id'])
            if clusters:
                lines.append("=== MÉMOIRE PROJET ===")
                for cluster in clusters:
                    lines.append(f"\n## {cluster['name']}")

                    # Doctrine entries (max 5)
                    d_entries = self.get_entries(cluster['id'], 'doctrine')
                    if d_entries:
                        lines.append("### Doctrine")
                        for e in d_entries[:5]:
                            lines.append(f"- {e['content']}")

                    # Architecture entries (max 5)
                    a_entries = self.get_entries(cluster['id'], 'architecture')
                    if a_entries:
                        lines.append("### Architecture")
                        for e in a_entries[:5]:
                            lines.append(f"- {e['content']}")

        return "\n".join(lines)
```

---

## 7. Script Reset DB

Fichier : `scripts/reset_monocli_db.sh`

```bash
#!/bin/bash
# Reset MonoCLI DB — Knowledge Base + Jedi Profiles v2
# Usage: bash scripts/reset_monocli_db.sh

DB="~//moulinsart/projects/mono-cli/monocli.db"
BACKUP="${DB}.backup_$(date +%Y%m%d_%H%M%S)"

echo "=== RESET MONOCLI DB v2 ==="
echo ""

# 1. Backup
echo "[1/4] Backup..."
cp "$DB" "$BACKUP"
echo "  → $BACKUP"

# 2. Drop anciennes tables
echo "[2/4] Drop anciennes tables..."
sqlite3 "$DB" <<'SQL'
DROP TABLE IF EXISTS strategies;
DROP TABLE IF EXISTS steps;
DROP TABLE IF EXISTS entities;
DROP TABLE IF EXISTS best_practices;
DROP TABLE IF EXISTS ordres_du_maitre;
DROP TABLE IF EXISTS clusters;
DROP TABLE IF EXISTS entries;
SQL
echo "  → 7 tables supprimées"

# 3. Créer nouvelles tables
echo "[3/4] Création des 5 nouvelles tables..."
sqlite3 "$DB" <<'SQL'
CREATE TABLE globals (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    type TEXT NOT NULL CHECK(type IN ('skill', 'rule')),
    content TEXT NOT NULL,
    priority INTEGER NOT NULL DEFAULT 3,
    active BOOLEAN NOT NULL DEFAULT 1,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX idx_globals_type ON globals(type);
CREATE INDEX idx_globals_active ON globals(active);

CREATE TABLE jedi_profiles (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    description TEXT,
    system_prompt TEXT NOT NULL DEFAULT '',
    model TEXT NOT NULL DEFAULT 'qwen3-coder',
    active BOOLEAN NOT NULL DEFAULT 0,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX idx_jedi_active ON jedi_profiles(active);

CREATE TABLE profile_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    jedi_id INTEGER NOT NULL,
    type TEXT NOT NULL CHECK(type IN ('skill', 'rule')),
    content TEXT NOT NULL,
    priority INTEGER NOT NULL DEFAULT 3,
    active BOOLEAN NOT NULL DEFAULT 1,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (jedi_id) REFERENCES jedi_profiles(id) ON DELETE CASCADE
);
CREATE INDEX idx_profile_items_jedi ON profile_items(jedi_id);
CREATE INDEX idx_profile_items_type ON profile_items(type);

CREATE TABLE clusters (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    jedi_id INTEGER NOT NULL,
    name TEXT NOT NULL,
    slug TEXT NOT NULL,
    description TEXT,
    active BOOLEAN NOT NULL DEFAULT 1,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (jedi_id) REFERENCES jedi_profiles(id) ON DELETE CASCADE,
    UNIQUE(jedi_id, slug)
);
CREATE INDEX idx_clusters_jedi ON clusters(jedi_id);

CREATE TABLE entries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    cluster_id INTEGER NOT NULL,
    category TEXT NOT NULL CHECK(category IN ('doctrine', 'architecture', 'etat')),
    content TEXT NOT NULL,
    source TEXT DEFAULT 'manual',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (cluster_id) REFERENCES clusters(id) ON DELETE CASCADE
);
CREATE INDEX idx_entries_cluster ON entries(cluster_id);
CREATE INDEX idx_entries_category ON entries(category);
SQL
echo "  → globals, jedi_profiles, profile_items, clusters, entries"

# 4. Injection données initiales
echo "[4/4] Injection des données initiales..."
sqlite3 "$DB" <<'SQL'
-- Global Skills (5)
INSERT INTO globals (type, content, priority) VALUES
('skill', 'Opérations fichier : mono_create, mono_edit, mono_edit_diff, mono_remove, mono_copy, mono_move', 1),
('skill', 'Recherche et lecture : mono_glob, mono_grep, mono_read, mono_ls, mono_pwd', 1),
('skill', 'Exécution shell : mono_shell (confirmation requise pour commandes destructives)', 2),
('skill', 'Requêtes LLM : mono_ask via Spark GPU (OLLAMA_HOST=http://<SPARK_IP>:11434)', 2),
('skill', 'Planification : mono_plan pour décomposer les tâches complexes en étapes', 3);

-- Global Rules (6)
INSERT INTO globals (type, content, priority) VALUES
('rule', 'Toujours logger les sessions dans session_logs/ avec horodatage', 1),
('rule', 'Architecture Table Rase : pas de frameworks, pas de dépendances externes', 1),
('rule', 'Réponses courtes, précises, en français', 2),
('rule', 'Pas de commandes destructives (rm -rf, drop) sans confirmation explicite', 1),
('rule', 'Utiliser Spark GPU via OLLAMA_HOST quand le service est disponible', 2),
('rule', 'Sauvegarder les résultats et apprentissages dans monocli.db', 3);

-- Jedi WebDev (actif)
INSERT INTO jedi_profiles (name, description, system_prompt, model, active) VALUES
('Jedi WebDev',
 'Développement web front/back - sites et applications',
 'Tu es un développeur web expert. Tu maîtrises HTML5, CSS3, JavaScript vanilla et Python.
Tu construis des sites et applications web en respectant l''Architecture Table Rase :
pas de frameworks lourds, pas de CDN, tout en local.
Tu écris du code propre, sémantique et accessible.',
 'qwen3-coder',
 1);

-- Profile Skills WebDev (4)
INSERT INTO profile_items (jedi_id, type, content, priority) VALUES
(1, 'skill', 'HTML5 sémantique + CSS3 custom properties + responsive mobile-first', 1),
(1, 'skill', 'JavaScript ES6+ vanilla - pas de framework sauf si explicitement demandé', 2),
(1, 'skill', 'Python Flask/FastAPI pour les backends API REST', 2),
(1, 'skill', 'SQLite pour le stockage local, requêtes paramétrées obligatoires', 3);

-- Profile Rules WebDev (5)
INSERT INTO profile_items (jedi_id, type, content, priority) VALUES
(1, 'rule', 'Mobile-first responsive design obligatoire', 1),
(1, 'rule', 'Accessibilité WCAG 2.1 niveau AA minimum', 1),
(1, 'rule', 'Pas de CDN : tout en local (fonts, libs, assets)', 2),
(1, 'rule', 'Couleurs et typo dans des CSS custom properties (:root)', 2),
(1, 'rule', 'Tester dans Safari + Chrome avant livraison', 3);
SQL

echo ""
echo "=== VÉRIFICATION ==="
echo "Tables:"
sqlite3 "$DB" ".tables"
echo ""
echo "Counts:"
sqlite3 "$DB" "SELECT 'globals' as tbl, COUNT(*) FROM globals UNION ALL SELECT 'jedi_profiles', COUNT(*) FROM jedi_profiles UNION ALL SELECT 'profile_items', COUNT(*) FROM profile_items UNION ALL SELECT 'clusters', COUNT(*) FROM clusters UNION ALL SELECT 'entries', COUNT(*) FROM entries;"
echo ""
echo "=== DONE ==="
```

---

## 8. Séquence d'Implémentation

| Phase | Durée | Description | Fichiers |
|-------|-------|-------------|----------|
| A | 5 min | Reset DB (script section 7) | `scripts/reset_monocli_db.sh` |
| B | 30 min | Python Backend KnowledgeManager | `mono/db/knowledge_manager.py` (nouveau) |
| C | 30 min | Swift Tab 0 Knowledge Base | `KnowledgeBaseView.swift` (nouveau, remplace MemorySemanticView+EpisodicView) |
| D | 20 min | Swift Tab 2 Jedi Profiles | `JediProfilesView.swift` (nouveau, remplace JediInstructionsView) |
| E | 15 min | Swift Tab 4 Global Skills & Rules | `GlobalSkillsRulesView.swift` (nouveau, remplace DoctrineView) |
| F | 15 min | Fixes Tab 1 + Tab 3 | `PadawanScribView.swift`, `EpreuvesJediView.swift` |
| G | 15 min | Validation avec Épreuves 11 + 12 | Playbooks YAML |

### Mapping des Tabs (avant → après)

| Tab | Avant | Après |
|-----|-------|-------|
| 0 | Mission Control (MemorySemanticView + MemoryEpisodicView) | **Knowledge Base** (KnowledgeBaseView) |
| 1 | Padawan Scrib | Padawan Scrib (queries mises à jour) |
| 2 | Instructions Jedi (JediInstructionsView) | **Jedi Profiles** (JediProfilesView) |
| 3 | Épreuves | Épreuves (generator → Qwen/Spark) |
| 4 | Doctrine (DoctrineView) | **Global Skills & Rules** (GlobalSkillsRulesView) |
| 5 | Spark GPU | Spark GPU (inchangé) |

### ContentView.swift — Mise à jour des labels

```swift
case 0: KnowledgeBaseView()          // était: HSplitView { MemorySemanticView + MemoryEpisodicView }
case 1: PadawanScribView()           // inchangé
case 2: JediProfilesView()           // était: JediInstructionsView
case 3: EpreuvesJediView()           // inchangé
case 4: GlobalSkillsRulesView()      // était: DoctrineView
case 5: SparkStatusView()            // inchangé
```

---

## 9. Tables Prisma conservées (ne pas toucher)

Les tables suivantes sont conservées car gérées par Prisma ou indépendantes :

- `_prisma_migrations` — historique migrations Prisma
- `test_executions` — résultats de tests
- `test_scenarios` — scénarios de test
- `test_metrics` — métriques de test
- `method_comparisons` — comparaisons de méthodes
- `memory_sessions` — sessions mémoire
- `sqlite_sequence` — auto-increment tracking

---

*Fin de la spec v2*
