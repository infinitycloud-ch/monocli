#!/usr/bin/env python3
"""
🧠 AGENT STRATÈGE - MonoCLI
Agent principal pour les interactions terminal - Mode Direct
"""

import sys
import time
import sqlite3
from datetime import datetime

def main():
    """Boucle principale de l'agent stratège"""
    print("🧠 Agent Stratège MonoCLI démarré - Mode Direct")
    print("   Tapez 'help' pour voir les commandes disponibles")
    print("   Session loggée automatiquement")
    print()

    session_id = create_session_log()

    while True:
        try:
            # Prompt coloré
            user_input = input("🎯 MonoCLI> ").strip()

            if not user_input:
                continue

            # Logger la commande
            log_interaction(session_id, "USER", user_input)

            # Traiter les commandes
            response = process_command(user_input)

            # Répondre via stdout
            print(f"🤖 {response}")

            # Logger la réponse
            log_interaction(session_id, "BOT", response)

            # Vérifier si on doit quitter
            if user_input.lower() in ["quit", "exit"]:
                break

            print()  # Ligne vide pour la lisibilité
            sys.stdout.flush()

        except EOFError:
            print("\n🛑 Agent Stratège arrêté")
            break
        except KeyboardInterrupt:
            print("\n🛑 Interruption reçue")
            break
        except Exception as e:
            print(f"❌ Erreur Agent: {e}")

def process_command(command):
    """Traiter une commande utilisateur"""
    command = command.lower()

    if command == "hello":
        return "Bonjour ! Je suis votre Agent Stratège MonoCLI."

    elif command == "help":
        return """🧠 Commandes disponibles:
  hello     - Saluer l'agent
  status    - État du système Observatoire
  memory    - Statistiques mémoire SQLite
  doctrine  - Ordres du Maître (Table Rase)
  logs      - Lister les sessions disponibles
  observ    - Ouvrir l'Observatoire Swift
  quit      - Quitter
  help      - Cette aide"""

    elif command == "status":
        return "✅ Observatoire MonoCLI opérationnel - Architecture Table Rase"

    elif command == "memory":
        # Compter les entrées réelles dans la base
        try:
            conn = sqlite3.connect("monocli.db")
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM strategies")
            strategies_count = cursor.fetchone()[0]
            cursor.execute("SELECT COUNT(*) FROM ordres_du_maitre")
            ordres_count = cursor.fetchone()[0]
            conn.close()
            return f"🧠 Base SQLite: {strategies_count} stratégies | {ordres_count} ordres du Maître"
        except:
            return "🧠 Base SQLite: Connexion en cours..."

    elif command == "logs":
        import glob
        session_files = glob.glob("session_*.log")
        if session_files:
            files_list = "\n".join([f"  📄 {f}" for f in sorted(session_files, reverse=True)[:10]])
            return f"📄 Sessions disponibles:\n{files_list}"
        else:
            return "📄 Aucune session trouvée"

    elif command == "observ":
        import subprocess
        try:
            subprocess.run(["open", "~//moulinsart/projects/mono-cli/MonoCLI-MissionControl/MonoCLI-MissionControl.xcodeproj"], check=True)
            return "📱 Observatoire ouvert dans Xcode"
        except:
            return "❌ Impossible d'ouvrir l'Observatoire"

    elif command == "doctrine":
        return """🎯 DOCTRINE TABLE RASE:
  1. Terminal = Interface d'action directe
  2. Observatoire = Lecture seule SQLite
  3. Aucune dépendance WebSocket/réseau
  4. Prisma = Outils de développement uniquement
  5. Rafraîchissement = Manuel via boutons"""

    elif command in ["quit", "exit"]:
        return "🛑 Au revoir ! Session terminée."

    else:
        return f"🤔 Commande inconnue: '{command}' (tapez 'help' pour l'aide)"

def create_session_log():
    """Créer un nouveau fichier de log de session"""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    session_id = f"session_{timestamp}.log"

    with open(session_id, 'w', encoding='utf-8') as f:
        f.write(f"=== MONOCLI SESSION DÉMARRÉE: {datetime.now().isoformat()} ===\n")

    return session_id

def log_interaction(session_id, source, content):
    """Logger une interaction dans le fichier de session"""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    with open(session_id, 'a', encoding='utf-8') as f:
        f.write(f"[{timestamp}] {source}: {content}\n")

    # Aussi enregistrer en base de données si disponible
    save_to_database(source, content)

def save_to_database(source, content):
    """Sauvegarder l'interaction dans la base SQLite"""
    try:
        conn = sqlite3.connect("monocli.db")
        cursor = conn.cursor()

        # Créer une stratégie simple pour tracer l'interaction
        if source == "USER":
            cursor.execute("""
                INSERT INTO strategies (name, objective, status, created_at, updated_at)
                VALUES (?, ?, 'SUCCESS', ?, ?)
            """, (
                f"Interaction-{datetime.now().strftime('%H%M%S')}",
                f"Commande utilisateur: {content}",
                datetime.now().isoformat(),
                datetime.now().isoformat()
            ))

        conn.commit()
        conn.close()
    except Exception as e:
        # Ne pas interrompre la session pour des erreurs DB
        pass

if __name__ == "__main__":
    main()