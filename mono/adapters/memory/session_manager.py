"""
Gestionnaire de mémoire par session pour MonoCLI
Sprint 8 - Instructions & Memoire
Développeur : TOURNESOL1 - Équipe TMUX
"""

import os
import threading
import uuid
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, Optional, List
import logging


class SessionManager:
    """Gestionnaire de mémoire par session avec journaux locaux"""

    def __init__(self):
        self.sessions_dir = Path.home() / ".mono" / "sessions"
        self.sessions_dir.mkdir(parents=True, exist_ok=True)
        self.logger = logging.getLogger(__name__)
        self.lock = threading.Lock()

        # Session actuelle
        self.current_session_id = None
        self.current_session_file = None

    def _generate_session_id(self) -> str:
        """Générer un ID de session unique"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        short_uuid = str(uuid.uuid4())[:8]
        return f"{timestamp}_{short_uuid}"

    def _get_session_file_path(self, session_id: str) -> Path:
        """Obtenir le chemin du fichier de session"""
        return self.sessions_dir / f"{session_id}.md"

    def start_new_session(self) -> str:
        """Démarrer une nouvelle session et retourner l'ID"""
        with self.lock:
            session_id = self._generate_session_id()
            session_file = self._get_session_file_path(session_id)

            # Créer le fichier de session avec header Markdown
            session_content = f"""# Session MonoCLI - {session_id}

**Créé**: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
**Session ID**: `{session_id}`
**Statut**: Actif

---

## Historique des Commandes

"""

            try:
                with open(session_file, 'w', encoding='utf-8') as f:
                    f.write(session_content)

                self.current_session_id = session_id
                self.current_session_file = session_file

                self.logger.info(f"Nouvelle session créée: {session_id}")
                return session_id

            except Exception as e:
                self.logger.error(f"Erreur création session {session_id}: {e}")
                raise

    def get_current_session(self) -> Optional[str]:
        """Obtenir l'ID de la session courante"""
        return self.current_session_id

    def log_command(self, command: str, backend: Optional[str] = None,
                   success: bool = True, response: Optional[str] = None,
                   error: Optional[str] = None, **kwargs):
        """Enregistrer une commande et sa réponse dans la session courante"""
        with self.lock:
            if not self.current_session_id:
                # Auto-créer une session si aucune n'est active
                self.start_new_session()

            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            # Format Markdown pour l'entrée de log
            log_entry = f"\n### {timestamp} - `{command}`\n\n"

            if backend:
                log_entry += f"**Backend**: {backend}  \n"

            log_entry += f"**Statut**: {'✅ Succès' if success else '❌ Erreur'}  \n"

            # Ajouter les paramètres additionnels
            if kwargs:
                log_entry += "**Paramètres**:  \n"
                for key, value in kwargs.items():
                    log_entry += f"- {key}: `{value}`  \n"
                log_entry += "\n"

            # Ajouter la réponse si présente
            if response:
                log_entry += f"**Réponse**:\n```\n{response}\n```\n\n"

            # Ajouter l'erreur si présente
            if error:
                log_entry += f"**Erreur**:\n```\n{error}\n```\n\n"

            log_entry += "---\n"

            try:
                with open(self.current_session_file, 'a', encoding='utf-8') as f:
                    f.write(log_entry)

                self.logger.debug(f"Commande logged: {command}")

            except Exception as e:
                self.logger.error(f"Erreur logging commande {command}: {e}")

    def get_session_summary(self, session_id: Optional[str] = None) -> Dict[str, Any]:
        """Obtenir un résumé de la session"""
        target_session = session_id or self.current_session_id
        if not target_session:
            return {
                'error': 'Aucune session active ou spécifiée',
                'session_id': None
            }

        session_file = self._get_session_file_path(target_session)

        if not session_file.exists():
            return {
                'error': f'Session {target_session} non trouvée',
                'session_id': target_session
            }

        try:
            # Lire le fichier et analyser
            with open(session_file, 'r', encoding='utf-8') as f:
                content = f.read()

            # Compter les commandes (sections ### )
            command_count = content.count('###') - content.count('#### ')  # Éviter sous-sections

            # Informations sur le fichier
            stat = session_file.stat()

            return {
                'session_id': target_session,
                'file_path': str(session_file),
                'file_size': stat.st_size,
                'created': datetime.fromtimestamp(stat.st_ctime).isoformat(),
                'modified': datetime.fromtimestamp(stat.st_mtime).isoformat(),
                'command_count': command_count,
                'content_preview': content[:500] + '...' if len(content) > 500 else content,
                'is_current': target_session == self.current_session_id
            }

        except Exception as e:
            self.logger.error(f"Erreur analyse session {target_session}: {e}")
            return {
                'error': f'Erreur lecture session: {e}',
                'session_id': target_session
            }

    def list_sessions(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Lister les sessions disponibles"""
        try:
            session_files = list(self.sessions_dir.glob("*.md"))
            session_files.sort(key=lambda f: f.stat().st_mtime, reverse=True)  # Plus récent en premier

            sessions = []
            for session_file in session_files[:limit]:
                session_id = session_file.stem
                summary = self.get_session_summary(session_id)
                if 'error' not in summary:
                    sessions.append(summary)

            return sessions

        except Exception as e:
            self.logger.error(f"Erreur listage sessions: {e}")
            return []

    def load_session(self, session_id: str) -> bool:
        """Charger une session existante comme session courante"""
        session_file = self._get_session_file_path(session_id)

        if not session_file.exists():
            self.logger.warning(f"Session {session_id} non trouvée")
            return False

        with self.lock:
            # Fermer la session courante si elle existe
            if self.current_session_id:
                self._close_current_session()

            self.current_session_id = session_id
            self.current_session_file = session_file

            # Ajouter une entrée pour indiquer la reprise de session
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            resume_entry = f"\n### {timestamp} - Session Reprise\n\n**Statut**: 🔄 Session rechargée  \n\n---\n"

            try:
                with open(session_file, 'a', encoding='utf-8') as f:
                    f.write(resume_entry)

                self.logger.info(f"Session {session_id} chargée")
                return True

            except Exception as e:
                self.logger.error(f"Erreur rechargement session {session_id}: {e}")
                return False

    def _close_current_session(self):
        """Fermer la session courante (usage interne)"""
        if self.current_session_id and self.current_session_file:
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            close_entry = f"\n### {timestamp} - Session Fermée\n\n**Statut**: 🔚 Session terminée  \n\n---\n"

            try:
                with open(self.current_session_file, 'a', encoding='utf-8') as f:
                    f.write(close_entry)
            except Exception as e:
                self.logger.error(f"Erreur fermeture session {self.current_session_id}: {e}")

    def close_session(self) -> bool:
        """Fermer la session courante explicitement"""
        with self.lock:
            if not self.current_session_id:
                return False

            self._close_current_session()

            old_session = self.current_session_id
            self.current_session_id = None
            self.current_session_file = None

            self.logger.info(f"Session {old_session} fermée")
            return True

    def get_session_content(self, session_id: Optional[str] = None) -> Optional[str]:
        """Obtenir le contenu complet d'une session"""
        target_session = session_id or self.current_session_id
        if not target_session:
            return None

        session_file = self._get_session_file_path(target_session)

        if not session_file.exists():
            return None

        try:
            with open(session_file, 'r', encoding='utf-8') as f:
                return f.read()
        except Exception as e:
            self.logger.error(f"Erreur lecture session {target_session}: {e}")
            return None

    def search_sessions(self, query: str, limit: int = 5) -> List[Dict[str, Any]]:
        """Rechercher dans les sessions par contenu"""
        try:
            results = []
            session_files = list(self.sessions_dir.glob("*.md"))

            for session_file in session_files:
                try:
                    with open(session_file, 'r', encoding='utf-8') as f:
                        content = f.read()

                    if query.lower() in content.lower():
                        session_id = session_file.stem
                        summary = self.get_session_summary(session_id)
                        if 'error' not in summary:
                            # Ajouter contexte de correspondance
                            lines = content.split('\n')
                            matching_lines = [line for line in lines if query.lower() in line.lower()]
                            summary['matches'] = matching_lines[:3]  # Premières 3 correspondances
                            results.append(summary)

                            if len(results) >= limit:
                                break

                except Exception as e:
                    self.logger.debug(f"Erreur recherche dans {session_file}: {e}")
                    continue

            # Trier par date de modification (plus récent en premier)
            results.sort(key=lambda x: x.get('modified', ''), reverse=True)
            return results

        except Exception as e:
            self.logger.error(f"Erreur recherche sessions: {e}")
            return []