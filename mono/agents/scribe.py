#!/usr/bin/env python3
"""
📝 PADAWAN SCRIBE - MonoCLI
Surveillance des logs de session et enrichissement automatique de la mémoire
"""

import asyncio
import websockets
import sqlite3
import json
import os
import time
import glob
from datetime import datetime
from pathlib import Path

class PadawanScribe:
    def __init__(self):
        self.db_path = "monocli.db"
        self.websocket_uri = "ws://localhost:8765"
        self.websocket = None
        self.session_dir = "."
        self.processed_sessions = set()

        # Dernière vérification des sessions
        self.last_check = time.time()

    async def connect_websocket(self):
        """Se connecter au WebSocket pour notifier Mission Control"""
        try:
            self.websocket = await websockets.connect(self.websocket_uri)
            print("📡 Scribe connecté au WebSocket")

            # Notifier de l'activation du Scribe
            await self.send_websocket_message(
                "STATUS",
                "SYSTEM",
                "📝 Padawan Scribe activé - surveillance des sessions"
            )
            return True
        except Exception as e:
            print(f"⚠️  Scribe: WebSocket non disponible - {e}")
            return False

    async def send_websocket_message(self, msg_type, source, content, data=None):
        """Envoyer une notification à Mission Control"""
        if self.websocket:
            try:
                message = {
                    "type": msg_type,
                    "timestamp": datetime.now().isoformat(),
                    "source": source,
                    "content": content,
                    "data": data
                }
                await self.websocket.send(json.dumps(message))
            except Exception as e:
                print(f"❌ Erreur envoi WebSocket: {e}")

    def get_session_files(self):
        """Récupérer les fichiers de session non traités"""
        session_files = glob.glob("session_*.log")
        new_sessions = []

        for session_file in session_files:
            # Vérifier si le fichier a été modifié récemment et n'est pas déjà traité
            stat = os.stat(session_file)
            if (session_file not in self.processed_sessions and
                stat.st_mtime > self.last_check and
                stat.st_size > 0):
                new_sessions.append(session_file)

        return new_sessions

    def analyze_session(self, session_file):
        """Analyser une session et extraire les leçons"""
        try:
            with open(session_file, 'r', encoding='utf-8') as f:
                content = f.read()

            if not content.strip():
                return None

            # Extraire les interactions USER/BOT
            interactions = []
            lines = content.split('\n')

            for line in lines:
                if '] USER:' in line or '] BOT:' in line:
                    try:
                        # Parser la ligne : [timestamp] SOURCE: content
                        parts = line.split('] ', 1)
                        if len(parts) == 2:
                            timestamp_part = parts[0] + ']'
                            content_part = parts[1]

                            if ': ' in content_part:
                                source, message = content_part.split(': ', 1)
                                interactions.append({
                                    'timestamp': timestamp_part,
                                    'source': source,
                                    'message': message.strip()
                                })
                    except:
                        continue

            if len(interactions) < 2:  # Session trop courte
                return None

            # Analyser les patterns
            analysis = self.extract_patterns(interactions)
            analysis['session_file'] = session_file
            analysis['total_interactions'] = len(interactions)

            return analysis

        except Exception as e:
            print(f"❌ Erreur analyse session {session_file}: {e}")
            return None

    def extract_patterns(self, interactions):
        """Extraire les patterns et leçons d'une session"""
        user_commands = [i['message'] for i in interactions if i['source'] == 'USER']
        bot_responses = [i['message'] for i in interactions if i['source'] == 'BOT']

        # Commandes les plus utilisées
        command_freq = {}
        for cmd in user_commands:
            first_word = cmd.split()[0].lower() if cmd.split() else cmd
            command_freq[first_word] = command_freq.get(first_word, 0) + 1

        # Réponses types
        successful_patterns = []
        if any('bonjour' in resp.lower() for resp in bot_responses):
            successful_patterns.append('salutation_successful')

        if any('help' in cmd.lower() for cmd in user_commands):
            successful_patterns.append('help_requested')

        # Analyse de la session
        return {
            'command_frequency': command_freq,
            'successful_patterns': successful_patterns,
            'session_length': len(interactions),
            'most_used_command': max(command_freq.items(), key=lambda x: x[1])[0] if command_freq else None
        }

    def save_to_database(self, analysis):
        """Sauvegarder l'analyse dans la base de données"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            # Enregistrer comme stratégie réussie
            strategy_name = f"Session-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
            objective = f"Interaction utilisateur: {analysis.get('most_used_command', 'diverses commandes')}"

            cursor.execute("""
                INSERT INTO strategies (name, objective, status, created_at, updated_at)
                VALUES (?, ?, 'SUCCESS', ?, ?)
            """, (
                strategy_name,
                objective,
                datetime.now().isoformat(),
                datetime.now().isoformat()
            ))

            strategy_id = cursor.lastrowid

            # Ajouter les étapes de la stratégie
            for cmd, freq in analysis.get('command_frequency', {}).items():
                cursor.execute("""
                    INSERT INTO steps (strategy_id, name, command, expected_output, status)
                    VALUES (?, ?, ?, ?, 'SUCCESS')
                """, (
                    strategy_id,
                    f"Commande {cmd}",
                    cmd,
                    f"Utilisé {freq} fois avec succès"
                ))

            # Ajouter comme bonne pratique si pertinent
            if analysis.get('session_length', 0) > 3:
                cursor.execute("""
                    INSERT INTO best_practices (category, title, description, example, success_rate, last_used)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (
                    "interaction",
                    f"Pattern {analysis.get('most_used_command', 'interaction')}",
                    f"Session réussie avec {analysis.get('session_length')} interactions",
                    f"Commandes: {list(analysis.get('command_frequency', {}).keys())}",
                    0.9,
                    datetime.now().isoformat()
                ))

            conn.commit()
            conn.close()

            print(f"✅ Session analysée et sauvée: {analysis['session_file']}")
            return True

        except Exception as e:
            print(f"❌ Erreur sauvegarde DB: {e}")
            return False

    async def notify_db_update(self, analysis):
        """Notifier Mission Control de la mise à jour DB"""
        await self.send_websocket_message(
            "DB_UPDATE",
            "SYSTEM",
            f"🧠 Nouvelle stratégie apprise de {analysis['session_file']}",
            {
                "interactions": str(analysis.get('session_length', 0)),
                "patterns": str(len(analysis.get('successful_patterns', []))),
                "top_command": analysis.get('most_used_command', 'unknown')
            }
        )

    async def watch_sessions(self):
        """Surveiller les nouveaux fichiers de session"""
        print("👁️  Surveillance des sessions activée...")

        while True:
            try:
                new_sessions = self.get_session_files()

                for session_file in new_sessions:
                    print(f"📖 Analyse de {session_file}...")

                    analysis = self.analyze_session(session_file)
                    if analysis:
                        # Sauvegarder en DB
                        if self.save_to_database(analysis):
                            # Notifier Mission Control
                            await self.notify_db_update(analysis)

                        self.processed_sessions.add(session_file)

                self.last_check = time.time()
                await asyncio.sleep(10)  # Vérifier toutes les 10 secondes

            except Exception as e:
                print(f"❌ Erreur surveillance: {e}")
                await asyncio.sleep(5)

    async def run(self):
        """Boucle principale du Scribe"""
        print("📝 PADAWAN SCRIBE - MonoCLI")
        print("=" * 30)

        # Connexion WebSocket optionnelle
        await self.connect_websocket()

        # Surveillance des sessions
        await self.watch_sessions()

async def main():
    """Point d'entrée principal"""
    scribe = PadawanScribe()
    await scribe.run()

if __name__ == "__main__":
    asyncio.run(main())