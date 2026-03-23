#!/usr/bin/env python3
"""
MonoCLI IA - Interface principale
Sprint 1 : MVP Ollama (ask, health, models)
Développeur : TOURNESOL1 - Équipe TMUX
"""

import click
import sys
import os
import time
import json
import yaml
from pathlib import Path
from datetime import datetime
from mono.adapters.ollama.client import OllamaAdapter
from mono.config.project_instructions import find_project_instructions
from mono.adapters.camera.client import CameraAdapter
from mono.ui.colors import (
    console, print_banner, print_success, print_error,
    print_info, print_warning, create_progress_bar,
    create_response_panel, style_prompt, style_streaming_chunk
)

# Import conditionnel pour Groq
try:
    from mono.adapters.groq.client import GroqAdapter
    GROQ_AVAILABLE = True
except ImportError:
    GROQ_AVAILABLE = False
    class GroqAdapter:
        def __init__(self): pass
        def health(self): return False

# Import conditionnel pour Nemotron
try:
    from mono.adapters.nemotron.client import NemotronAdapter
    NEMOTRON_AVAILABLE = True
except ImportError:
    NEMOTRON_AVAILABLE = False
    class NemotronAdapter:
        def __init__(self): pass
        def health(self): return {"status": "unavailable"}
from mono.history import log_command


@click.group()
@click.version_option(version="1.0.0")
def mono():
    """MonoCLI IA - CLI simple pour modèles IA via backend unique"""
    pass


@mono.command()
@click.option('--backend', required=True, type=click.Choice(['ollama', 'groq', 'nemotron']),
              help='Backend à utiliser (ollama=Qwen3 local, groq=Groq Cloud, nemotron=DGX Spark)')
@click.option('--streaming', is_flag=True, help='Activer le streaming temps réel')
@click.option('--model', help='Modèle spécifique à utiliser (ex: qwen2.5-coder:3b, qwen3-coder:latest)')
@click.argument('prompt')
def ask(backend, prompt, streaming, model):
    """Interroger un modèle IA avec un prompt"""
    try:
        # Afficher le banner et le prompt stylé
        print_banner()
        console.print(style_prompt(prompt, backend))
        console.print()

        # Logger le début de l'action
        log_command("ask", backend=backend, prompt=prompt, success=True)

        # Progress bar pendant l'initialisation
        with create_progress_bar("Initialisation backend...") as progress:
            task = progress.add_task("Loading...", total=100)

            if backend == 'ollama':
                progress.update(task, advance=50)
                adapter = OllamaAdapter()
                progress.update(task, advance=50)
            elif backend == 'groq':
                progress.update(task, advance=50)
                adapter = GroqAdapter()
                progress.update(task, advance=50)

        # Génération de la réponse avec affichage stylé
        if streaming:
            print_info("Mode streaming activé")
            response = ""
            # Vérifier si streaming disponible
            if hasattr(adapter, 'ask_stream'):
                for chunk in adapter.ask_stream(prompt, model=model):
                    console.print(style_streaming_chunk(chunk), end="")
                    response += chunk
                console.print()
            else:
                print_warning("Streaming non supporté par ce backend, mode normal utilisé")
                response = adapter.ask(prompt, model=model)
                panel = create_response_panel(response, f"Réponse {backend.upper()}")
                console.print(panel)
        else:
            with create_progress_bar("Génération réponse...") as progress:
                task = progress.add_task("Thinking...", total=100)
                progress.update(task, advance=30)
                try:
                    response = adapter.ask(prompt, model=model)
                    progress.update(task, advance=70)
                except Exception as e:
                    progress.update(task, advance=100)
                    raise e

        # Afficher la réponse dans un panel stylé
        console.print()
        panel = create_response_panel(response, f"Réponse {backend.upper()}")
        console.print(panel)

        # Logger le succès avec la longueur de la réponse
        log_command("ask", backend=backend, prompt=prompt, success=True, response_length=len(response))
    except Exception as e:
        # Logger l'échec
        log_command("ask", backend=backend, prompt=prompt, success=False, error=str(e))
        click.echo(f"Erreur: {e}", err=True)
        sys.exit(1)


@mono.command()
@click.option('--backend', required=True, type=click.Choice(['ollama', 'groq']),
              help='Backend à vérifier')
def health(backend):
    """Vérifier l'état du backend"""
    try:
        print_banner()

        with create_progress_bar(f"Vérification {backend}...") as progress:
            task = progress.add_task("Checking...", total=100)

            if backend == 'ollama':
                progress.update(task, advance=50)
                adapter = OllamaAdapter()
                backend_name = "Ollama"
                progress.update(task, advance=50)
            elif backend == 'groq':
                progress.update(task, advance=50)
                adapter = GroqAdapter()
                backend_name = "Groq Cloud"
                progress.update(task, advance=50)


        status = adapter.health()

        console.print()
        if backend == 'groq':
            # Groq health returns dict
            if status.get('status') == 'healthy':
                print_success(f"Backend {backend_name} : OK - {status.get('models_count', 0)} modèles")
                log_command("health", backend=backend, success=True, models_count=status.get('models_count', 0))
            else:
                print_error(f"Backend {backend_name} : Indisponible - {status.get('error', 'Unknown')}")
                log_command("health", backend=backend, success=False, error=status.get('error', 'Unknown'))
                sys.exit(1)
        else:
            # Ollama health returns boolean
            if status:
                print_success(f"Backend {backend_name} : OK")
                log_command("health", backend=backend, success=True)
            else:
                print_error(f"Backend {backend_name} : Indisponible")
                log_command("health", backend=backend, success=False, error="Backend indisponible")
                sys.exit(1)
    except Exception as e:
        log_command("health", backend=backend, success=False, error=str(e))
        print_error(f"Erreur santé backend: {e}")
        sys.exit(1)


@mono.command()
@click.option('--backend', required=True, type=click.Choice(['ollama', 'groq']),
              help='Backend dont lister les modèles')
def models(backend):
    """Lister les modèles disponibles"""
    try:
        if backend == 'ollama':
            adapter = OllamaAdapter()
            backend_name = "Ollama"
        elif backend == 'groq':
            adapter = GroqAdapter()
            backend_name = "Groq Cloud"


        models_list = adapter.models()
        if models_list:
            click.echo(f"📋 Modèles disponibles ({backend_name}):")
            for model in models_list:
                click.echo(f"  • {model}")
            log_command("models", backend=backend, success=True, models_count=len(models_list))
        else:
            click.echo("ℹ️  Aucun modèle disponible")
            log_command("models", backend=backend, success=True, models_count=0)
    except Exception as e:
        log_command("models", backend=backend, success=False, error=str(e))
        click.echo(f"❌ Erreur listage modèles: {e}", err=True)
        sys.exit(1)


@mono.command()
@click.option('--backend', required=True, type=click.Choice(['ollama', 'groq', 'nemotron']),
              help='Backend à utiliser (ollama=Qwen3 local, groq=Groq Cloud, nemotron=DGX Spark)')
@click.option('--model', help='Modèle spécifique à utiliser')
@click.option('--system', help='Fichier système (markdown) à charger')
@click.option('--max-tokens', default=512, help='Nombre maximum de tokens (défaut: 512)')
@click.option('--temperature', default=0.7, help='Température de génération (défaut: 0.7)')
@click.option('--json', 'output_json', is_flag=True, help='Mode JSON avec événements structurés')
@click.option('--tools', is_flag=True, default=True, help='Activer les outils MonoCLI (défaut: activé)')
def chat(backend, model, system, max_tokens, temperature, output_json, tools):
    """Mode chat interactif avec streaming temps réel et support des outils MonoCLI"""
    try:
        # Logger le démarrage de la session chat
        log_command("chat", backend=backend, success=True,
                   model=model, max_tokens=max_tokens, temperature=temperature,
                   system_file=system, json_mode=output_json, tools_enabled=tools)

        # Initialiser l'adaptateur
        if backend == 'ollama':
            adapter = OllamaAdapter()
            backend_name = "Ollama"
        elif backend == 'groq':
            adapter = GroqAdapter()
            backend_name = "Groq Cloud"
        elif backend == 'nemotron':
            adapter = NemotronAdapter()
            backend_name = "Nemotron Spark"


        # Vérifier que le backend est disponible
        if backend in ['groq', 'nemotron']:
            health_status = adapter.health()
            if health_status.get('status') != 'healthy':
                click.echo(f"❌ Backend {backend_name} indisponible", err=True)
                sys.exit(1)
        else:
            if not adapter.health():
                click.echo(f"❌ Backend {backend_name} indisponible", err=True)
                sys.exit(1)

        # Initialiser le système de tools si activé
        tool_executor = None
        sequential_executor = None
        available_tools = None
        if tools and backend in ['groq', 'ollama', 'nemotron']:  # Groq, Ollama, Nemotron supportent les tools
            try:
                from mono.adapters.tools import ToolExecutor
                from mono.adapters.tools.sequential_executor import SequentialExecutor
                tool_executor = ToolExecutor()
                sequential_executor = SequentialExecutor()
                available_tools = tool_executor.get_tools_for_llm()
                click.echo(f"🛠️  Agent Mode: {len(available_tools)} outils MonoCLI disponibles")
                click.echo("🧠 Planification séquentielle activée")
            except Exception as e:
                click.echo(f"⚠️  Tools non disponibles: {e}")
                tools = False

        # Charger les instructions projet
        system_content = None
        instructions_source = None
        if system:
            # --system explicite: lire le fichier fourni
            try:
                with open(system, "r", encoding="utf-8") as f:
                    system_content = f.read().strip()
                instructions_source = system
            except (IOError, OSError) as e:
                click.echo(f"⚠️  Impossible de lire {system}: {e}")
        else:
            # Auto-détection: CLAUDE.md ou .mono/instructions.md
            instructions_source, system_content = find_project_instructions()

        click.echo(f"🚀 Chat MonoCLI - {backend_name}")
        if system_content:
            click.echo(f"📋 Instructions projet chargées depuis {instructions_source}")
        if tools and tool_executor:
            click.echo("🤖 Mode Agent: peut exécuter des commandes MonoCLI")
        click.echo("Commandes: /reset (vider historique), /save (sauvegarder transcript), /quit (quitter)")
        click.echo("-" * 50)

        # Historique de conversation pour l'API
        messages = []
        if system_content:
            messages.append({"role": "system", "content": system_content})

        while True:
            try:
                # Prompt utilisateur
                user_input = input("\n> ").strip()

                if not user_input:
                    continue

                # Commandes spéciales
                if user_input == "/quit":
                    click.echo("👋 Au revoir!")
                    break
                elif user_input == "/reset":
                    messages.clear()
                    if system_content:
                        messages.append({"role": "system", "content": system_content})
                    click.echo("🔄 Historique vidé")
                    continue
                elif user_input.startswith("/save"):
                    filename = user_input.split(" ", 1)[1] if " " in user_input else "transcript.md"
                    _save_transcript(messages, filename)
                    click.echo(f"💾 Transcript sauvegardé: {filename}")
                    continue

                # Ajouter le message utilisateur
                messages.append({"role": "user", "content": user_input})

                # Détecter si l'objectif nécessite une planification séquentielle
                if tools and sequential_executor and sequential_executor.is_complex_objective(user_input):
                    click.echo("🧠 Objectif complexe détecté - Génération du plan...")

                    # Demander au LLM de créer un plan
                    planning_prompt = f"""
Analyse cet objectif et crée un plan d'exécution séquentiel avec les outils MonoCLI disponibles.

Objectif: {user_input}

Outils disponibles:
- mono_create: Créer un fichier ou répertoire
- mono_edit: Modifier un fichier existant
- mono_remove: Supprimer fichier/répertoire
- mono_ls: Lister contenu répertoire
- mono_pwd: Afficher répertoire courant
- mono_copy: Copier fichier/répertoire
- mono_move: Déplacer/renommer
- mono_ask: Interroger un autre modèle IA
- mono_shell: Exécuter commande shell

Réponds UNIQUEMENT avec un tableau JSON d'étapes au format:
[
  {{
    "name": "nom_outil",
    "arguments": {{arguments}},
    "description": "Description de l'étape"
  }}
]

Plan séquentiel:"""

                    try:
                        plan_response = adapter.ask(planning_prompt)
                        extracted_plan = sequential_executor.create_plan_from_objective(user_input, plan_response)

                        if extracted_plan:
                            click.echo(f"📋 Plan généré: {len(extracted_plan.get('steps', []))} étapes")

                            # Exécuter le plan
                            click.echo("⚡ Exécution du plan...")
                            execution_result = sequential_executor.execute_plan(extracted_plan)

                            if execution_result.get('success'):
                                click.echo("🎉 Plan exécuté avec succès!")
                                click.echo(f"📝 Scratchpad:")
                                click.echo(sequential_executor.get_scratchpad())

                                response_text = f"Plan exécuté avec succès: {execution_result.get('result', '')}"
                            else:
                                click.echo(f"❌ Échec du plan: {execution_result.get('error', '')}")
                                click.echo(f"📝 Scratchpad:")
                                click.echo(sequential_executor.get_scratchpad())

                                response_text = f"Échec d'exécution: {execution_result.get('error', '')}"
                        else:
                            click.echo("⚠️ Impossible d'extraire un plan - mode normal")
                            # Fallback vers mode normal sans planification
                            response_text = "Je n'ai pas pu créer un plan pour cette demande. Pouvez-vous reformuler ou être plus spécifique ?"
                    except Exception as e:
                        click.echo(f"⚠️ Erreur planification: {e} - mode normal")
                        # Fallback vers mode normal sans planification
                        response_text = f"Erreur de planification: {e}. Pouvez-vous reformuler votre demande ?"

                elif tools and tool_executor and backend in ['groq', 'ollama', 'nemotron']:
                    # Mode normal: streaming de la réponse avec support tools
                    click.echo("🤖 ", nl=False)
                    response_text = ""
                    tool_calls_buffer = []
                    # Utiliser la nouvelle méthode avec tools
                    for chunk in adapter.chat_stream_with_tools(messages, available_tools, model):
                        if chunk.get('type') == 'content':
                            content = chunk.get('data', '')
                            click.echo(content, nl=False)
                            response_text += content
                            sys.stdout.flush()
                        elif chunk.get('type') == 'tool_call':
                            tool_call = chunk.get('data', {})
                            tool_calls_buffer.append(tool_call)

                    # Exécuter les tool calls si présents
                    if tool_calls_buffer:
                        click.echo("\n🔧 Exécution des outils...")

                        for tool_call in tool_calls_buffer:
                            click.echo(f"   ▶ {tool_call.get('name', 'unknown')}...")

                            # Exécuter le tool
                            execution_result = tool_executor.execute_tool_call(tool_call)

                            if execution_result.get('success'):
                                result_text = execution_result.get('result', '')
                                click.echo(f"   ✅ {result_text}")

                                # Ajouter le résultat au contexte pour le LLM
                                messages.append({
                                    "role": "assistant",
                                    "content": None,
                                    "tool_calls": [{
                                        "id": tool_call.get('id', 'unknown'),
                                        "type": "function",
                                        "function": {
                                            "name": tool_call.get('name', ''),
                                            "arguments": tool_call.get('arguments', '{}')
                                        }
                                    }]
                                })
                                messages.append({
                                    "role": "tool",
                                    "content": result_text,
                                    "tool_call_id": tool_call.get('id', 'unknown')
                                })

                                # Faire un second appel pour obtenir la réponse finale
                                click.echo("🤖 ", nl=False)
                                final_response = ""
                                for chunk in adapter.chat_stream_with_tools(messages, available_tools, model):
                                    if chunk.get('type') == 'content':
                                        content = chunk.get('data', '')
                                        click.echo(content, nl=False)
                                        final_response += content
                                        sys.stdout.flush()

                                response_text = final_response

                            else:
                                error_msg = execution_result.get('error', 'Unknown error')
                                click.echo(f"   ❌ {error_msg}")
                                response_text += f"\n❌ Erreur d'exécution: {error_msg}"

                else:
                    # Mode traditionnel sans tools
                    context = "\n".join([
                        f"{msg['role']}: {msg['content']}" for msg in messages[-6:]
                    ])

                    for chunk in adapter.chat_stream(context):
                        if chunk:
                            click.echo(chunk, nl=False)
                            response_text += chunk
                            sys.stdout.flush()

                click.echo()  # Nouvelle ligne après le streaming

                # Ajouter la réponse à l'historique
                if response_text.strip():
                    messages.append({
                        "role": "assistant",
                        "content": response_text.strip()
                    })

            except KeyboardInterrupt:
                click.echo("\n👋 Au revoir!")
                break
            except EOFError:
                click.echo("\n👋 Au revoir!")
                break
            except Exception as e:
                click.echo(f"\n❌ Erreur: {e}", err=True)

    except Exception as e:
        log_command("chat", backend=backend, success=False, error=str(e))
        click.echo(f"❌ Erreur initialisation chat: {e}", err=True)
        sys.exit(1)


@mono.command()
@click.option('--backend', required=True, type=click.Choice(['ollama', 'groq']),
              help='Backend à benchmarker')
@click.option('--json', 'output_json', is_flag=True,
              help='Exporter les résultats en JSON')
def bench(backend, output_json):
    """Benchmarker les performances d'un backend (TTI, TPS, tokens)"""
    try:
        # Logger le démarrage du benchmark
        log_command("bench", backend=backend, success=True, json_export=output_json)

        if backend == 'ollama':
            adapter = OllamaAdapter()
            backend_name = "Ollama"
        elif backend == 'groq':
            adapter = GroqAdapter()
            backend_name = "Groq Cloud"

        # Vérifier que le backend est disponible
        if backend == 'groq':
            health_status = adapter.health()
            if health_status.get('status') != 'healthy':
                click.echo(f"❌ Backend {backend_name} indisponible", err=True)
                sys.exit(1)
        else:
            if not adapter.health():
                click.echo(f"❌ Backend {backend_name} indisponible", err=True)
                sys.exit(1)

        # Prompt de test standard
        test_prompt = "Écris exactement 50 mots sur l'intelligence artificielle."

        if not output_json:
            click.echo(f"🏃 Benchmark {backend_name}...")
            click.echo(f"Prompt: {test_prompt}")
            click.echo("-" * 50)

        # Mesurer TTI (Time To First Token) et génération complète
        start_time = time.time()
        first_token_time = None
        response_text = ""
        token_count = 0

        # Utiliser streaming si disponible pour mesurer TTI
        if hasattr(adapter, 'chat_stream'):
            try:
                for chunk in adapter.chat_stream(test_prompt):
                    if chunk and first_token_time is None:
                        first_token_time = time.time() - start_time
                    if chunk:
                        response_text += chunk
                        token_count += 1  # Approximation simple par chunk
            except:
                # Fallback vers ask() si streaming échoue
                response_text = adapter.ask(test_prompt)
                token_count = len(response_text.split())  # Approximation par mots
        else:
            # Backend sans streaming
            response_text = adapter.ask(test_prompt)
            token_count = len(response_text.split())  # Approximation par mots

        end_time = time.time()
        total_time = end_time - start_time

        # Calculer métriques
        tti = first_token_time if first_token_time else total_time  # Si pas de streaming, TTI = temps total
        tps = token_count / total_time if total_time > 0 else 0

        # Préparer résultats
        results = {
            "backend": backend_name,
            "timestamp": datetime.now().isoformat(),
            "tti_seconds": round(tti, 3),
            "tps": round(tps, 2),
            "total_time_seconds": round(total_time, 3),
            "tokens_out": token_count,
            "prompt": test_prompt,
            "response_length": len(response_text)
        }

        if output_json:
            # Output JSON
            click.echo(json.dumps(results, indent=2))
        else:
            # Output humain
            click.echo(f"✅ Benchmark terminé!")
            click.echo(f"⏱️  TTI (Time To First Token): {tti:.3f}s")
            click.echo(f"🚀 TPS (Tokens Per Second): {tps:.2f}")
            click.echo(f"⏳ Temps total: {total_time:.3f}s")
            click.echo(f"📊 Tokens générés: {token_count}")
            click.echo(f"📝 Longueur réponse: {len(response_text)} caractères")

        # Logger les résultats du benchmark
        log_command("bench", backend=backend, success=True,
                   tti_seconds=tti, tps=tps, total_time=total_time,
                   tokens_generated=token_count, response_length=len(response_text))

    except Exception as e:
        log_command("bench", backend=backend, success=False, error=str(e))
        click.echo(f"❌ Erreur benchmark: {e}", err=True)
        sys.exit(1)


@mono.command()
def init():
    """Initialiser la configuration MonoCLI RAW"""
    try:
        # Logger le démarrage de l'initialisation
        log_command("init", success=True)

        # Créer répertoire ~/.mono s'il n'existe pas
        config_dir = Path.home() / ".mono"
        config_dir.mkdir(exist_ok=True)

        config_file = config_dir / "mono.yaml"

        if config_file.exists():
            click.echo(f"⚠️  Configuration existante trouvée: {config_file}")
            if not click.confirm("Écraser la configuration existante?"):
                click.echo("❌ Initialisation annulée")
                return

        # Configuration RAW selon PRD
        config = {
            "mode": "raw",
            "default_backend": "ollama",
            "logging": "minimal",
            "prewarm": True
        }

        # Écrire configuration
        with open(config_file, 'w', encoding='utf-8') as f:
            yaml.dump(config, f, default_flow_style=False)

        click.echo(f"✅ Configuration MonoCLI initialisée: {config_file}")
        click.echo("📋 Configuration par défaut:")
        click.echo(f"   • Mode: {config['mode']}")
        click.echo(f"   • Backend: {config['default_backend']}")
        click.echo(f"   • Logging: {config['logging']}")
        click.echo(f"   • Prewarm: {config['prewarm']}")

        # Logger le succès de l'initialisation
        log_command("init", success=True, config_file=str(config_file),
                   mode=config['mode'], default_backend=config['default_backend'])

    except Exception as e:
        log_command("init", success=False, error=str(e))
        click.echo(f"❌ Erreur initialisation config: {e}", err=True)
        sys.exit(1)


@mono.command()
@click.option('--path', required=True, help='Chemin du fichier à analyser')
@click.option('--prompt', required=True, help='Instructions de modification')
@click.option('--backend', default='ollama', type=click.Choice(['ollama', 'groq']),
              help='Backend à utiliser (défaut: ollama)')
def diff(path, prompt, backend):
    """Générer un patch unifié pour un fichier"""
    try:
        # Vérifier que le fichier existe
        file_path = Path(path)
        if not file_path.exists():
            click.echo(f"❌ Fichier non trouvé: {path}", err=True)
            sys.exit(1)

        # Lire le contenu original
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                original_content = f.read()
        except Exception as e:
            click.echo(f"❌ Erreur lecture fichier: {e}", err=True)
            sys.exit(1)

        # Initialiser l'adapteur
        if backend == 'ollama':
            adapter = OllamaAdapter()
        elif backend == 'groq':
            adapter = GroqAdapter()

        # Vérifier que le backend est disponible
        if backend == 'groq':
            health_status = adapter.health()
            if health_status.get('status') != 'healthy':
                click.echo(f"❌ Backend {backend} indisponible", err=True)
                sys.exit(1)
        else:
            if not adapter.health():
                click.echo(f"❌ Backend {backend} indisponible", err=True)
                sys.exit(1)

        # Construire le prompt pour générer le code modifié
        modification_prompt = f"""Voici le contenu d'un fichier:

```
{original_content}
```

Instructions: {prompt}

Retourne UNIQUEMENT le nouveau contenu complet du fichier avec les modifications appliquées. N'ajoute aucune explication, juste le code modifié."""

        # Générer le nouveau contenu
        click.echo(f"🔄 Génération des modifications pour {file_path.name}...")
        modified_content = adapter.ask(modification_prompt)

        # Nettoyer la réponse (enlever les marqueurs de code si présents)
        if modified_content.startswith('```'):
            lines = modified_content.split('\n')
            if len(lines) > 2:
                modified_content = '\n'.join(lines[1:-1])

        # Générer le patch unifié
        import difflib
        diff_lines = list(difflib.unified_diff(
            original_content.splitlines(keepends=True),
            modified_content.splitlines(keepends=True),
            fromfile=f"a/{path}",
            tofile=f"b/{path}",
            lineterm=""
        ))

        if not diff_lines:
            click.echo("ℹ️  Aucune modification détectée")
            return

        # Afficher le patch
        click.echo(f"📋 Patch unifié pour {path}:")
        click.echo("-" * 50)
        for line in diff_lines:
            # Coloriser le diff (optionnel, basique)
            if line.startswith('+++') or line.startswith('---'):
                click.echo(click.style(line.rstrip(), fg='blue'))
            elif line.startswith('+'):
                click.echo(click.style(line.rstrip(), fg='green'))
            elif line.startswith('-'):
                click.echo(click.style(line.rstrip(), fg='red'))
            elif line.startswith('@@'):
                click.echo(click.style(line.rstrip(), fg='cyan'))
            else:
                click.echo(line.rstrip())

    except Exception as e:
        click.echo(f"❌ Erreur génération diff: {e}", err=True)
        sys.exit(1)


@mono.command()
@click.option('--path', required=True, help='Chemin du fichier à modifier')
@click.option('--prompt', required=True, help='Instructions de modification')
@click.option('--backend', default='ollama', type=click.Choice(['ollama', 'groq']),
              help='Backend à utiliser (défaut: ollama)')
def apply(path, prompt, backend):
    """Appliquer des modifications directement à un fichier"""
    try:
        # Vérifier que le fichier existe
        file_path = Path(path)
        if not file_path.exists():
            click.echo(f"❌ Fichier non trouvé: {path}", err=True)
            sys.exit(1)

        # Lire le contenu original
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                original_content = f.read()
        except Exception as e:
            click.echo(f"❌ Erreur lecture fichier: {e}", err=True)
            sys.exit(1)

        # Initialiser l'adapteur
        if backend == 'ollama':
            adapter = OllamaAdapter()
        elif backend == 'groq':
            adapter = GroqAdapter()

        # Vérifier que le backend est disponible
        if backend == 'groq':
            health_status = adapter.health()
            if health_status.get('status') != 'healthy':
                click.echo(f"❌ Backend {backend} indisponible", err=True)
                sys.exit(1)
        else:
            if not adapter.health():
                click.echo(f"❌ Backend {backend} indisponible", err=True)
                sys.exit(1)

        # Construire le prompt pour générer le code modifié
        modification_prompt = f"""Voici le contenu d'un fichier:

```
{original_content}
```

Instructions: {prompt}

Retourne UNIQUEMENT le nouveau contenu complet du fichier avec les modifications appliquées. N'ajoute aucune explication, juste le code modifié."""

        # Générer le nouveau contenu
        click.echo(f"🔄 Application des modifications à {file_path.name}...")
        modified_content = adapter.ask(modification_prompt)

        # Nettoyer la réponse (enlever les marqueurs de code si présents)
        if modified_content.startswith('```'):
            lines = modified_content.split('\n')
            if len(lines) > 2:
                modified_content = '\n'.join(lines[1:-1])

        # Écrire directement le nouveau contenu (sans confirmation)
        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(modified_content)
            click.echo(f"✅ Fichier {path} modifié avec succès")
        except Exception as e:
            click.echo(f"❌ Erreur écriture fichier: {e}", err=True)
            sys.exit(1)

    except Exception as e:
        click.echo(f"❌ Erreur application modifications: {e}", err=True)
        sys.exit(1)


def _save_transcript(conversation_history, filename):
    """Sauvegarder le transcript de conversation en Markdown"""
    try:
        with open(filename, 'w', encoding='utf-8') as f:
            f.write(f"# Transcript MonoCLI\n")
            f.write(f"Généré le: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")

            for msg in conversation_history:
                timestamp = msg['timestamp'].strftime('%H:%M:%S')
                if msg['role'] == 'user':
                    f.write(f"## [{timestamp}] Utilisateur\n\n{msg['content']}\n\n")
                else:
                    f.write(f"## [{timestamp}] Assistant\n\n{msg['content']}\n\n")
    except Exception as e:
        raise Exception(f"Erreur sauvegarde transcript: {e}")


# === COMMANDES SYSTÈME : NAVIGATION ===

@mono.command()
@click.option('--path', help='Chemin du répertoire à lister (défaut: répertoire courant)')
def ls(path):
    """Lister le contenu d'un répertoire"""
    try:
        target_path = Path(path) if path else Path.cwd()

        if not target_path.exists():
            log_command("ls", success=False, path=str(target_path), error="Chemin non trouvé")
            click.echo(f"❌ Chemin non trouvé: {target_path}", err=True)
            sys.exit(1)

        if not target_path.is_dir():
            log_command("ls", success=False, path=str(target_path), error="Le chemin n'est pas un répertoire")
            click.echo(f"❌ Le chemin n'est pas un répertoire: {target_path}", err=True)
            sys.exit(1)

        click.echo(f"📂 Contenu de {target_path}:")
        items = list(target_path.iterdir())
        items.sort(key=lambda x: (not x.is_dir(), x.name.lower()))

        for item in items:
            if item.is_dir():
                click.echo(f"  📁 {item.name}/")
            else:
                size = item.stat().st_size
                size_str = _format_size(size)
                click.echo(f"  📄 {item.name} ({size_str})")

        # Logger le succès avec le nombre d'éléments
        log_command("ls", success=True, path=str(target_path), items_count=len(items))

    except Exception as e:
        log_command("ls", success=False, path=path or "current_dir", error=str(e))
        click.echo(f"❌ Erreur listage: {e}", err=True)
        sys.exit(1)


@mono.command()
def pwd():
    """Afficher le répertoire de travail courant"""
    try:
        current_path = Path.cwd()
        click.echo(f"📍 {current_path}")
        log_command("pwd", success=True, current_path=str(current_path))
    except Exception as e:
        log_command("pwd", success=False, error=str(e))
        click.echo(f"❌ Erreur: {e}", err=True)
        sys.exit(1)


@mono.command()
@click.argument('path')
def cd(path):
    """Changer de répertoire de travail"""
    try:
        old_path = Path.cwd()
        target_path = Path(path).expanduser().resolve()

        if not target_path.exists():
            log_command("cd", success=False, target_path=path, error="Chemin non trouvé")
            click.echo(f"❌ Chemin non trouvé: {path}", err=True)
            sys.exit(1)

        if not target_path.is_dir():
            log_command("cd", success=False, target_path=path, error="Le chemin n'est pas un répertoire")
            click.echo(f"❌ Le chemin n'est pas un répertoire: {path}", err=True)
            sys.exit(1)

        os.chdir(target_path)
        click.echo(f"📍 Répertoire changé vers: {target_path}")
        log_command("cd", success=True, old_path=str(old_path), new_path=str(target_path))

    except Exception as e:
        log_command("cd", success=False, target_path=path, error=str(e))
        click.echo(f"❌ Erreur changement répertoire: {e}", err=True)
        sys.exit(1)



# === COMMANDES SYSTÈME : GESTION FICHIERS ===

@mono.command()
@click.argument('path')
@click.option('--directory', is_flag=True, help='Créer un répertoire au lieu d\'un fichier')
@click.option('--content', help='Contenu initial du fichier (ignoré pour les répertoires)')
def create(path, directory, content):
    """Créer un fichier ou un répertoire"""
    try:
        target_path = Path(path)

        if target_path.exists():
            log_command("create", success=False, path=path, error="Le chemin existe déjà")
            click.echo(f"❌ Le chemin existe déjà: {path}", err=True)
            sys.exit(1)

        if directory:
            # Créer un répertoire
            target_path.mkdir(parents=True, exist_ok=False)
            click.echo(f"📁✅ Répertoire créé: {target_path}")
            log_command("create", success=True, path=str(target_path), type="directory")
        else:
            # Créer un fichier
            target_path.parent.mkdir(parents=True, exist_ok=True)
            target_path.write_text(content or "", encoding='utf-8')
            click.echo(f"📄✅ Fichier créé: {target_path}")
            log_command("create", success=True, path=str(target_path), type="file", content_length=len(content or ""))

    except Exception as e:
        log_command("create", success=False, path=path, error=str(e))
        click.echo(f"❌ Erreur création: {e}", err=True)
        sys.exit(1)


@mono.command()
@click.argument('path')
@click.option('--recursive', is_flag=True, help='Supprimer récursivement un répertoire et son contenu')
def remove(path, recursive):
    """Supprimer un fichier ou un répertoire"""
    try:
        target_path = Path(path)

        if not target_path.exists():
            log_command("remove", success=False, path=path, error="Chemin non trouvé")
            click.echo(f"❌ Chemin non trouvé: {path}", err=True)
            sys.exit(1)

        if target_path.is_dir():
            if not recursive:
                log_command("remove", success=False, path=path, error="Utilisez --recursive pour supprimer un répertoire")
                click.echo(f"❌ Utilisez --recursive pour supprimer un répertoire: {path}", err=True)
                sys.exit(1)

            import shutil
            shutil.rmtree(target_path)
            click.echo(f"📁🗑️  Répertoire supprimé: {target_path}")
            log_command("remove", success=True, path=str(target_path), type="directory")
        else:
            target_path.unlink()
            click.echo(f"📄🗑️  Fichier supprimé: {target_path}")
            log_command("remove", success=True, path=str(target_path), type="file")

    except Exception as e:
        log_command("remove", success=False, path=path, error=str(e))
        click.echo(f"❌ Erreur suppression: {e}", err=True)
        sys.exit(1)


@mono.command()
@click.argument('source')
@click.argument('destination')
@click.option('--recursive', is_flag=True, help='Copier récursivement un répertoire')
def copy(source, destination, recursive):
    """Copier un fichier ou un répertoire"""
    try:
        source_path = Path(source)
        dest_path = Path(destination)

        if not source_path.exists():
            log_command("copy", success=False, source=source, destination=destination, error="Source non trouvée")
            click.echo(f"❌ Source non trouvée: {source}", err=True)
            sys.exit(1)

        if source_path.is_dir():
            if not recursive:
                log_command("copy", success=False, source=source, destination=destination, error="Utilisez --recursive pour copier un répertoire")
                click.echo(f"❌ Utilisez --recursive pour copier un répertoire: {source}", err=True)
                sys.exit(1)

            import shutil
            shutil.copytree(source_path, dest_path)
            click.echo(f"📁📋 Répertoire copié: {source_path} → {dest_path}")
            log_command("copy", success=True, source=str(source_path), destination=str(dest_path), type="directory")
        else:
            import shutil
            dest_path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source_path, dest_path)
            click.echo(f"📄📋 Fichier copié: {source_path} → {dest_path}")
            log_command("copy", success=True, source=str(source_path), destination=str(dest_path), type="file")

    except Exception as e:
        log_command("copy", success=False, source=source, destination=destination, error=str(e))
        click.echo(f"❌ Erreur copie: {e}", err=True)
        sys.exit(1)


@mono.command()
@click.argument('source')
@click.argument('destination')
def move(source, destination):
    """Déplacer/renommer un fichier ou un répertoire"""
    try:
        source_path = Path(source)
        dest_path = Path(destination)

        if not source_path.exists():
            log_command("move", success=False, source=source, destination=destination, error="Source non trouvée")
            click.echo(f"❌ Source non trouvée: {source}", err=True)
            sys.exit(1)

        is_directory = source_path.is_dir()
        import shutil
        dest_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(source_path), str(dest_path))

        if is_directory:
            click.echo(f"📁➡️  Répertoire déplacé: {source_path} → {dest_path}")
            log_command("move", success=True, source=str(source_path), destination=str(dest_path), type="directory")
        else:
            click.echo(f"📄➡️  Fichier déplacé: {source_path} → {dest_path}")
            log_command("move", success=True, source=str(source_path), destination=str(dest_path), type="file")

    except Exception as e:
        log_command("move", success=False, source=source, destination=destination, error=str(e))
        click.echo(f"❌ Erreur déplacement: {e}", err=True)
        sys.exit(1)


# === COMMANDES SYSTÈME : INSTALLATEURS NPM/YARN ===

@mono.command()
@click.argument('package', required=False)
@click.option('--manager', type=click.Choice(['npm', 'yarn']), default='npm', help='Gestionnaire de paquets à utiliser (défaut: npm)')
@click.option('--global', 'is_global', is_flag=True, help='Installation globale')
@click.option('--dev', is_flag=True, help='Installation en tant que dépendance de développement')
@click.option('--save', is_flag=True, help='Sauvegarder dans package.json')
def install(package, manager, is_global, dev, save):
    """Installer un package via npm ou yarn"""
    try:
        import subprocess
        
        # Vérifier que le gestionnaire de paquets est disponible
        try:
            result = subprocess.run([manager, '--version'], capture_output=True, text=True, timeout=10)
            if result.returncode != 0:
                log_command("install", success=False, manager=manager, error=f"{manager} non disponible")
                click.echo(f"❌ {manager} n'est pas disponible ou installé", err=True)
                sys.exit(1)
            
            manager_version = result.stdout.strip()
            click.echo(f"📦 Utilisation de {manager} version {manager_version}")
        except subprocess.TimeoutExpired:
            log_command("install", success=False, manager=manager, error="Timeout lors de la vérification de version")
            click.echo(f"❌ Timeout lors de la vérification de {manager}", err=True)
            sys.exit(1)
        except FileNotFoundError:
            log_command("install", success=False, manager=manager, error=f"{manager} non trouvé")
            click.echo(f"❌ {manager} n'est pas installé sur le système", err=True)
            sys.exit(1)

        if not package:
            # Installation des dépendances du projet
            click.echo(f"🔄 Installation des dépendances avec {manager}...")
            cmd = [manager, 'install']
            log_command("install", manager=manager, package="dependencies", is_global=is_global, dev=dev, success=True)
        else:
            # Installation d'un package spécifique
            click.echo(f"🔄 Installation de {package} avec {manager}...")
            cmd = [manager]
            
            if manager == 'npm':
                cmd.append('install')
                if is_global:
                    cmd.append('--global')
                if dev:
                    cmd.append('--save-dev')
                elif save:
                    cmd.append('--save')
            elif manager == 'yarn':
                if is_global:
                    cmd.extend(['global', 'add'])
                else:
                    cmd.append('add')
                if dev:
                    cmd.append('--dev')
            
            cmd.append(package)
            log_command("install", manager=manager, package=package, is_global=is_global, dev=dev, success=True)

        # Exécuter la commande d'installation
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)  # 5 min timeout
        
        if result.returncode == 0:
            click.echo(f"✅ Installation terminée avec succès")
            if result.stdout:
                click.echo("📋 Sortie:")
                click.echo(result.stdout)
            log_command("install", manager=manager, package=package or "dependencies", 
                       is_global=is_global, dev=dev, success=True)
        else:
            click.echo(f"❌ Erreur lors de l'installation", err=True)
            if result.stderr:
                click.echo("📋 Erreur:")
                click.echo(result.stderr, err=True)
            log_command("install", manager=manager, package=package or "dependencies", 
                       is_global=is_global, dev=dev, success=False, error=result.stderr)
            sys.exit(1)

    except subprocess.TimeoutExpired:
        log_command("install", success=False, manager=manager, package=package or "dependencies", error="Installation timeout")
        click.echo("❌ Timeout lors de l'installation (5 min dépassées)", err=True)
        sys.exit(1)
    except Exception as e:
        log_command("install", success=False, manager=manager, package=package or "dependencies", error=str(e))
        click.echo(f"❌ Erreur installation: {e}", err=True)
        sys.exit(1)


@mono.command()
@click.option('--manager', type=click.Choice(['npm', 'yarn', 'node']), default='npm', help='Outil à vérifier')
def version(manager):
    """Vérifier la version des outils Node.js"""
    try:
        import subprocess
        
        click.echo(f"🔍 Vérification de la version de {manager}...")
        
        try:
            result = subprocess.run([manager, '--version'], capture_output=True, text=True, timeout=10)
            if result.returncode == 0:
                version_str = result.stdout.strip()
                click.echo(f"✅ {manager}: {version_str}")
                log_command("version", success=True, manager=manager, version=version_str)
            else:
                click.echo(f"❌ Erreur lors de la vérification de {manager}", err=True)
                if result.stderr:
                    click.echo(result.stderr, err=True)
                log_command("version", success=False, manager=manager, error=result.stderr)
                sys.exit(1)
        except subprocess.TimeoutExpired:
            log_command("version", success=False, manager=manager, error="Timeout")
            click.echo(f"❌ Timeout lors de la vérification de {manager}", err=True)
            sys.exit(1)
        except FileNotFoundError:
            log_command("version", success=False, manager=manager, error="Non trouvé")
            click.echo(f"❌ {manager} n'est pas installé sur le système", err=True)
            sys.exit(1)

    except Exception as e:
        log_command("version", success=False, manager=manager, error=str(e))
        click.echo(f"❌ Erreur: {e}", err=True)
        sys.exit(1)


@mono.command()
@click.option('--manager', type=click.Choice(['npm', 'yarn']), default='npm', help='Gestionnaire de paquets à utiliser')
def init_project(manager):
    """Initialiser un nouveau projet Node.js"""
    try:
        import subprocess
        
        # Vérifier que le gestionnaire est disponible
        try:
            result = subprocess.run([manager, '--version'], capture_output=True, text=True, timeout=10)
            if result.returncode != 0:
                log_command("init_project", success=False, manager=manager, error=f"{manager} non disponible")
                click.echo(f"❌ {manager} n'est pas disponible", err=True)
                sys.exit(1)
        except FileNotFoundError:
            log_command("init_project", success=False, manager=manager, error=f"{manager} non trouvé")
            click.echo(f"❌ {manager} n'est pas installé", err=True)
            sys.exit(1)

        click.echo(f"🚀 Initialisation d'un nouveau projet avec {manager}...")
        
        if manager == 'npm':
            cmd = ['npm', 'init', '-y']
        else:  # yarn
            cmd = ['yarn', 'init', '-y']
        
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        
        if result.returncode == 0:
            click.echo(f"✅ Projet initialisé avec succès")
            if result.stdout:
                click.echo(result.stdout)
            log_command("init_project", success=True, manager=manager)
        else:
            click.echo(f"❌ Erreur lors de l'initialisation", err=True)
            if result.stderr:
                click.echo(result.stderr, err=True)
            log_command("init_project", success=False, manager=manager, error=result.stderr)
            sys.exit(1)

    except subprocess.TimeoutExpired:
        log_command("init_project", success=False, manager=manager, error="Timeout")
        click.echo("❌ Timeout lors de l'initialisation", err=True)
        sys.exit(1)
    except Exception as e:
        log_command("init_project", success=False, manager=manager, error=str(e))
        click.echo(f"❌ Erreur: {e}", err=True)
        sys.exit(1)


# === COMMANDES SYSTÈME : SERVICES ===

@mono.command()
@click.argument('service_name')
@click.option('--method', type=click.Choice(['launchctl', 'brew']), default='launchctl', help='Méthode pour gérer le service (défaut: launchctl)')
def start(service_name, method):
    """Démarrer un service système"""
    try:
        import subprocess
        
        click.echo(f"🚀 Démarrage du service {service_name} via {method}...")
        
        if method == 'launchctl':
            # Utiliser launchctl pour les services système macOS
            cmd = ['launchctl', 'load', '-w', service_name]
        elif method == 'brew':
            # Utiliser brew services pour les services Homebrew
            cmd = ['brew', 'services', 'start', service_name]
        
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        
        if result.returncode == 0:
            click.echo(f"✅ Service {service_name} démarré avec succès")
            if result.stdout.strip():
                click.echo(f"📋 Sortie: {result.stdout.strip()}")
            log_command("start", success=True, service=service_name, method=method)
        else:
            click.echo(f"❌ Erreur lors du démarrage du service {service_name}", err=True)
            if result.stderr.strip():
                click.echo(f"📋 Erreur: {result.stderr.strip()}", err=True)
            log_command("start", success=False, service=service_name, method=method, error=result.stderr.strip())
            sys.exit(1)
            
    except subprocess.TimeoutExpired:
        log_command("start", success=False, service=service_name, method=method, error="Timeout")
        click.echo(f"❌ Timeout lors du démarrage de {service_name}", err=True)
        sys.exit(1)
    except Exception as e:
        log_command("start", success=False, service=service_name, method=method, error=str(e))
        click.echo(f"❌ Erreur: {e}", err=True)
        sys.exit(1)


@mono.command()
@click.argument('service_name')
@click.option('--method', type=click.Choice(['launchctl', 'brew']), default='launchctl', help='Méthode pour gérer le service (défaut: launchctl)')
def stop(service_name, method):
    """Arrêter un service système"""
    try:
        import subprocess
        
        click.echo(f"🛑 Arrêt du service {service_name} via {method}...")
        
        if method == 'launchctl':
            # Utiliser launchctl pour les services système macOS
            cmd = ['launchctl', 'unload', '-w', service_name]
        elif method == 'brew':
            # Utiliser brew services pour les services Homebrew
            cmd = ['brew', 'services', 'stop', service_name]
        
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        
        if result.returncode == 0:
            click.echo(f"✅ Service {service_name} arrêté avec succès")
            if result.stdout.strip():
                click.echo(f"📋 Sortie: {result.stdout.strip()}")
            log_command("stop", success=True, service=service_name, method=method)
        else:
            click.echo(f"❌ Erreur lors de l'arrêt du service {service_name}", err=True)
            if result.stderr.strip():
                click.echo(f"📋 Erreur: {result.stderr.strip()}", err=True)
            log_command("stop", success=False, service=service_name, method=method, error=result.stderr.strip())
            sys.exit(1)
            
    except subprocess.TimeoutExpired:
        log_command("stop", success=False, service=service_name, method=method, error="Timeout")
        click.echo(f"❌ Timeout lors de l'arrêt de {service_name}", err=True)
        sys.exit(1)
    except Exception as e:
        log_command("stop", success=False, service=service_name, method=method, error=str(e))
        click.echo(f"❌ Erreur: {e}", err=True)
        sys.exit(1)


@mono.command()
@click.argument('service_name', required=False)
@click.option('--method', type=click.Choice(['launchctl', 'brew', 'all']), default='all', help='Méthode pour vérifier les services (défaut: all)')
@click.option('--list', 'list_all', is_flag=True, help='Lister tous les services disponibles')
def status(service_name, method, list_all):
    """Vérifier le statut d'un service ou lister tous les services"""
    try:
        import subprocess
        
        if list_all:
            click.echo("📋 Services disponibles:")
            click.echo("=" * 50)
            
            # Lister les services launchctl
            if method in ['launchctl', 'all']:
                click.echo("📁 Services launchctl:")
                try:
                    result = subprocess.run(['launchctl', 'list'], capture_output=True, text=True, timeout=10)
                    if result.returncode == 0:
                        lines = result.stdout.strip().split('\n')[1:]  # Skip header
                        for line in lines[:10]:  # Show first 10
                            if line.strip():
                                parts = line.split()
                                if len(parts) >= 3:
                                    pid, status, label = parts[0], parts[1], parts[2]
                                    status_icon = "🟢" if pid != "-" else "🔴"
                                    click.echo(f"  {status_icon} {label}")
                        if len(lines) > 10:
                            click.echo(f"  ... et {len(lines)-10} autres services")
                except:
                    click.echo("  ❌ Erreur lors de la lecture des services launchctl")
            
            # Lister les services brew
            if method in ['brew', 'all']:
                click.echo("\n🍺 Services Homebrew:")
                try:
                    result = subprocess.run(['brew', 'services', 'list'], capture_output=True, text=True, timeout=10)
                    if result.returncode == 0:
                        lines = result.stdout.strip().split('\n')[1:]  # Skip header
                        for line in lines:
                            if line.strip() and 'Name' not in line:
                                parts = line.split()
                                if len(parts) >= 2:
                                    name, status = parts[0], parts[1]
                                    status_icon = "🟢" if "started" in status.lower() else "🔴"
                                    click.echo(f"  {status_icon} {name} - {status}")
                except:
                    click.echo("  ❌ Erreur lors de la lecture des services brew (brew non installé ?)")
            
            log_command("status", success=True, service="list_all", method=method)
            return
        
        if not service_name:
            click.echo("❌ Nom du service requis (ou utilisez --list pour lister tous les services)", err=True)
            sys.exit(1)
        
        click.echo(f"🔍 Vérification du statut de {service_name}...")
        service_found = False
        
        # Vérifier via launchctl
        if method in ['launchctl', 'all']:
            try:
                result = subprocess.run(['launchctl', 'list', service_name], capture_output=True, text=True, timeout=10)
                if result.returncode == 0:
                    click.echo(f"📋 Status launchctl pour {service_name}:")
                    click.echo(result.stdout.strip())
                    service_found = True
                else:
                    if method == 'launchctl':
                        click.echo(f"❌ Service {service_name} non trouvé via launchctl", err=True)
            except Exception as e:
                if method == 'launchctl':
                    click.echo(f"❌ Erreur launchctl: {e}", err=True)
        
        # Vérifier via brew services
        if method in ['brew', 'all']:
            try:
                result = subprocess.run(['brew', 'services', 'list'], capture_output=True, text=True, timeout=10)
                if result.returncode == 0:
                    lines = result.stdout.strip().split('\n')
                    for line in lines:
                        if service_name in line:
                            click.echo(f"🍺 Status brew pour {service_name}:")
                            click.echo(line.strip())
                            service_found = True
                            break
                    else:
                        if method == 'brew':
                            click.echo(f"❌ Service {service_name} non trouvé via brew services", err=True)
            except Exception as e:
                if method == 'brew':
                    click.echo(f"❌ Erreur brew services: {e}", err=True)
        
        if service_found:
            log_command("status", success=True, service=service_name, method=method)
        else:
            log_command("status", success=False, service=service_name, method=method, error="Service non trouvé")
            if method == 'all':
                click.echo(f"❌ Service {service_name} non trouvé via launchctl ni brew services", err=True)
            sys.exit(1)
            
    except Exception as e:
        log_command("status", success=False, service=service_name or "unknown", method=method, error=str(e))
        click.echo(f"❌ Erreur: {e}", err=True)
        sys.exit(1)

# === COMMANDES SYSTÈME : HISTORIQUE ===

@mono.command()
@click.option('--limit', default=20, help='Nombre d\'entrées à afficher (défaut: 20)')
@click.option('--json', 'output_json', is_flag=True, help='Afficher au format JSON')
def history(limit, output_json):
    """Afficher l'historique des actions MonoCLI"""
    try:
        from mono.history import action_logger
        entries = action_logger.get_history(limit)

        if not entries:
            click.echo("📝 Aucune action dans l'historique")
            return

        if output_json:
            click.echo(json.dumps(entries, indent=2, ensure_ascii=False))
        else:
            click.echo(f"📝 Historique des actions (dernières {len(entries)} entrées):")
            click.echo("-" * 60)
            for entry in entries:
                timestamp = entry.get('timestamp', 'N/A')
                command = entry.get('command', 'N/A')
                success = "✅" if entry.get('success', True) else "❌"
                backend = f" [{entry.get('backend')}]" if entry.get('backend') else ""

                click.echo(f"{success} {timestamp} - mono {command}{backend}")

                # Afficher des détails supplémentaires si disponibles
                if entry.get('error'):
                    click.echo(f"    Erreur: {entry['error']}")
                elif command == 'bench' and 'tps' in entry:
                    click.echo(f"    TPS: {entry['tps']}, TTI: {entry.get('tti_seconds')}s")
                elif command in ['ask', 'chat'] and 'prompt' in entry:
                    prompt_preview = entry['prompt'][:50] + "..." if len(entry['prompt']) > 50 else entry['prompt']
                    click.echo(f"    Prompt: {prompt_preview}")

        log_command("history", success=True, limit=limit, entries_returned=len(entries))

    except Exception as e:
        log_command("history", success=False, error=str(e))
        click.echo(f"❌ Erreur lecture historique: {e}", err=True)
        sys.exit(1)


@mono.command()
def clear_history():
    """Vider l'historique des actions MonoCLI"""
    try:
        from mono.history import action_logger

        if click.confirm("Êtes-vous sûr de vouloir vider l'historique ?"):
            action_logger.clear_history()
            click.echo("🗑️  Historique vidé avec succès")
            log_command("clear_history", success=True)
        else:
            click.echo("❌ Opération annulée")
            log_command("clear_history", success=False, error="Opération annulée par l'utilisateur")

    except Exception as e:
        log_command("clear_history", success=False, error=str(e))
        click.echo(f"❌ Erreur vidage historique: {e}", err=True)
        sys.exit(1)


# === COMMANDES SYSTÈME : CONFIGURATION ===

@mono.command()
@click.argument('config_file')
@click.option('--format', type=click.Choice(['yaml', 'env', 'auto']), default='auto', help='Format du fichier de configuration (défaut: auto)')
@click.option('--key', help='Clé spécifique à afficher')
def config_read(config_file, format, key):
    """Lire et afficher un fichier de configuration (.yaml ou .env)"""
    try:
        import subprocess

        config_path = Path(config_file)
        if not config_path.exists():
            click.echo(f"❌ Fichier de configuration non trouvé: {config_file}", err=True)
            sys.exit(1)

        # Détection automatique du format
        if format == 'auto':
            if config_path.suffix.lower() in ['.yaml', '.yml']:
                format = 'yaml'
            elif config_path.suffix.lower() in ['.env']:
                format = 'env'
            elif config_path.name.startswith('.env'):
                format = 'env'
            else:
                # Essayer de détecter par contenu
                with open(config_path, 'r', encoding='utf-8') as f:
                    first_line = f.readline().strip()
                    if first_line.startswith('#') or '=' in first_line:
                        format = 'env'
                    else:
                        format = 'yaml'

        click.echo(f"📖 Lecture du fichier de configuration: {config_file}")
        click.echo(f"📋 Format détecté: {format.upper()}")
        click.echo("=" * 50)

        if format == 'yaml':
            with open(config_path, 'r', encoding='utf-8') as f:
                config_data = yaml.safe_load(f)

            if key:
                # Afficher une clé spécifique
                keys = key.split('.')
                value = config_data
                for k in keys:
                    if isinstance(value, dict) and k in value:
                        value = value[k]
                    else:
                        click.echo(f"❌ Clé '{key}' non trouvée", err=True)
                        sys.exit(1)
                click.echo(f"🔑 {key}: {value}")
            else:
                # Afficher tout le contenu
                click.echo(yaml.dump(config_data, default_flow_style=False, allow_unicode=True))

        elif format == 'env':
            with open(config_path, 'r', encoding='utf-8') as f:
                lines = f.readlines()

            env_vars = {}
            for line_num, line in enumerate(lines, 1):
                line = line.strip()
                if line and not line.startswith('#'):
                    if '=' in line:
                        k, v = line.split('=', 1)
                        env_vars[k.strip()] = v.strip()
                    else:
                        click.echo(f"⚠️  Ligne {line_num} ignorée (format invalide): {line}")

            if key:
                if key in env_vars:
                    click.echo(f"🔑 {key}={env_vars[key]}")
                else:
                    click.echo(f"❌ Variable '{key}' non trouvée", err=True)
                    sys.exit(1)
            else:
                # Afficher toutes les variables
                for k, v in env_vars.items():
                    click.echo(f"{k}={v}")

        log_command("config_read", success=True, file=config_file, format=format, key=key)

    except Exception as e:
        log_command("config_read", success=False, error=str(e))
        click.echo(f"❌ Erreur lecture configuration: {e}", err=True)
        sys.exit(1)


@mono.command()
@click.option('--show-env', is_flag=True, help='Afficher aussi les variables d\'environnement pertinentes')
@click.option('--format', type=click.Choice(['yaml', 'json']), default='yaml', help='Format d\'affichage')
def config_show(show_env, format):
    """Afficher la configuration MonoCLI actuelle"""
    try:
        config_dir = Path.home() / ".mono"
        config_file = config_dir / "mono.yaml"

        if not config_file.exists():
            click.echo("❌ Aucune configuration MonoCLI trouvée. Utilisez 'mono init' pour en créer une.")
            sys.exit(1)

        click.echo(f"📋 Configuration MonoCLI: {config_file}")
        click.echo("=" * 50)

        with open(config_file, 'r', encoding='utf-8') as f:
            config_data = yaml.safe_load(f)

        if format == 'yaml':
            click.echo(yaml.dump(config_data, default_flow_style=False, allow_unicode=True))
        elif format == 'json':
            click.echo(json.dumps(config_data, indent=2, ensure_ascii=False))

        if show_env:
            click.echo("\n🌍 Variables d'environnement pertinentes:")
            click.echo("-" * 40)
            env_vars = ['GROQ_API_KEY', 'MLX_MODEL_PATH', 'OLLAMA_HOST']
            for var in env_vars:
                value = os.getenv(var)
                if value:
                    # Masquer les clés API pour la sécurité
                    if 'API_KEY' in var and len(value) > 8:
                        display_value = f"{value[:4]}...{value[-4:]}"
                    else:
                        display_value = value
                    click.echo(f"{var}={display_value}")
                else:
                    click.echo(f"{var}=(non défini)")

        log_command("config_show", success=True, format=format, show_env=show_env)

    except Exception as e:
        log_command("config_show", success=False, error=str(e))
        click.echo(f"❌ Erreur affichage configuration: {e}", err=True)
        sys.exit(1)


@mono.command()
@click.argument('key')
@click.argument('value')
@click.option('--type', type=click.Choice(['string', 'int', 'float', 'bool']), default='string', help='Type de la valeur (défaut: string)')
@click.option('--create', is_flag=True, help='Créer le fichier de configuration s\'il n\'existe pas')
def config_set(key, value, type, create):
    """Définir une valeur dans la configuration MonoCLI"""
    try:
        config_dir = Path.home() / ".mono"
        config_file = config_dir / "mono.yaml"

        # Vérifier si le fichier existe
        if not config_file.exists():
            if create:
                config_dir.mkdir(exist_ok=True)
                config_data = {}
                click.echo(f"📝 Création du fichier de configuration: {config_file}")
            else:
                click.echo("❌ Aucune configuration MonoCLI trouvée. Utilisez --create pour en créer une ou 'mono init'.")
                sys.exit(1)
        else:
            # Charger la configuration existante
            with open(config_file, 'r', encoding='utf-8') as f:
                config_data = yaml.safe_load(f) or {}

        # Convertir la valeur selon le type
        if type == 'int':
            value = int(value)
        elif type == 'float':
            value = float(value)
        elif type == 'bool':
            value = value.lower() in ['true', '1', 'yes', 'on']

        # Naviguer dans la structure imbriquée
        keys = key.split('.')
        current = config_data

        # Créer la structure imbriquée si nécessaire
        for k in keys[:-1]:
            if k not in current:
                current[k] = {}
            elif not isinstance(current[k], dict):
                click.echo(f"❌ Impossible de définir '{key}': '{k}' n'est pas un dictionnaire", err=True)
                sys.exit(1)
            current = current[k]

        # Définir la valeur finale
        old_value = current.get(keys[-1], "(non défini)")
        current[keys[-1]] = value

        # Sauvegarder
        with open(config_file, 'w', encoding='utf-8') as f:
            yaml.dump(config_data, f, default_flow_style=False, allow_unicode=True)

        click.echo(f"✅ Configuration mise à jour:")
        click.echo(f"🔑 {key}: {old_value} → {value}")

        log_command("config_set", success=True, key=key, value=str(value), type=type)

    except (ValueError, TypeError) as e:
        log_command("config_set", success=False, error=f"Erreur de conversion: {e}")
        click.echo(f"❌ Erreur de conversion pour '{value}' en type '{type}': {e}", err=True)
        sys.exit(1)
    except Exception as e:
        log_command("config_set", success=False, error=str(e))
        click.echo(f"❌ Erreur modification configuration: {e}", err=True)
        sys.exit(1)


@mono.command()
@click.argument('key')
def config_get(key):
    """Obtenir une valeur de la configuration MonoCLI"""
    try:
        config_dir = Path.home() / ".mono"
        config_file = config_dir / "mono.yaml"

        if not config_file.exists():
            click.echo("❌ Aucune configuration MonoCLI trouvée. Utilisez 'mono init' pour en créer une.")
            sys.exit(1)

        # Charger la configuration
        with open(config_file, 'r', encoding='utf-8') as f:
            config_data = yaml.safe_load(f) or {}

        # Naviguer dans la structure imbriquée
        keys = key.split('.')
        current = config_data

        for k in keys:
            if isinstance(current, dict) and k in current:
                current = current[k]
            else:
                click.echo(f"❌ Clé '{key}' non trouvée dans la configuration", err=True)
                sys.exit(1)

        click.echo(f"🔑 {key}: {current}")
        log_command("config_get", success=True, key=key, value=str(current))

    except Exception as e:
        log_command("config_get", success=False, error=str(e))
        click.echo(f"❌ Erreur lecture configuration: {e}", err=True)
        sys.exit(1)


@mono.command()
@click.argument('key')
@click.option('--confirm', is_flag=True, help='Demander confirmation avant suppression')
def config_unset(key, confirm):
    """Supprimer une clé de la configuration MonoCLI"""
    try:
        config_dir = Path.home() / ".mono"
        config_file = config_dir / "mono.yaml"

        if not config_file.exists():
            click.echo("❌ Aucune configuration MonoCLI trouvée. Utilisez 'mono init' pour en créer une.")
            sys.exit(1)

        # Charger la configuration
        with open(config_file, 'r', encoding='utf-8') as f:
            config_data = yaml.safe_load(f) or {}

        # Naviguer dans la structure imbriquée
        keys = key.split('.')
        current = config_data

        # Trouver le parent de la clé à supprimer
        for k in keys[:-1]:
            if isinstance(current, dict) and k in current:
                current = current[k]
            else:
                click.echo(f"❌ Clé '{key}' non trouvée dans la configuration", err=True)
                sys.exit(1)

        final_key = keys[-1]
        if not isinstance(current, dict) or final_key not in current:
            click.echo(f"❌ Clé '{key}' non trouvée dans la configuration", err=True)
            sys.exit(1)

        old_value = current[final_key]

        # Demander confirmation si nécessaire
        if confirm and not click.confirm(f"Supprimer '{key}' (valeur: {old_value}) ?"):
            click.echo("❌ Suppression annulée")
            sys.exit(1)

        # Supprimer la clé
        del current[final_key]

        # Nettoyer les dictionnaires vides
        def cleanup_empty_dicts(data, path=None):
            if path is None:
                path = []
            if isinstance(data, dict):
                # Nettoyer récursivement
                for k, v in list(data.items()):
                    cleanup_empty_dicts(v, path + [k])
                    if isinstance(v, dict) and len(v) == 0:
                        del data[k]

        cleanup_empty_dicts(config_data)

        # Sauvegarder
        with open(config_file, 'w', encoding='utf-8') as f:
            yaml.dump(config_data, f, default_flow_style=False, allow_unicode=True)

        click.echo(f"✅ Clé supprimée de la configuration:")
        click.echo(f"🗑️  {key}: {old_value}")

        log_command("config_unset", success=True, key=key, old_value=str(old_value))

    except Exception as e:
        log_command("config_unset", success=False, error=str(e))
        click.echo(f"❌ Erreur suppression configuration: {e}", err=True)
        sys.exit(1)


def _format_size(size_bytes):
    """Formater la taille en octets en format lisible"""
    if size_bytes == 0:
        return "0 B"
    size_names = ["B", "KB", "MB", "GB"]
    import math
    i = int(math.floor(math.log(size_bytes, 1024)))
    p = math.pow(1024, i)
    s = round(size_bytes / p, 2)
    return f"{s} {size_names[i]}"


# === COMMANDES CAMÉRA MOCK MVP ===

@mono.command()
@click.option('--filename', help='Nom du fichier image (défaut: frame_timestamp.png)')
@click.option('--show-path', is_flag=True, help='Afficher le chemin complet de l\'image générée')
def cam_capture(filename, show_path):
    """Générer une image mock (frame.png) sous ~/.mono/capture/"""
    try:
        camera = CameraAdapter()
        result = camera.capture(filename)

        if result['success']:
            click.echo(f"📸 Image capturée: {result['filename']}")
            click.echo(f"📐 Dimensions: {result['dimensions']}")
            click.echo(f"📦 Taille: {_format_size(result['size'])}")

            if show_path:
                click.echo(f"📂 Chemin: {result['image_path']}")

            # Afficher l'état de la caméra
            state = result['camera_state']
            click.echo(f"📹 État caméra: Pan {state['pan']:.1f}°, Tilt {state['tilt']:.1f}°, Zoom {state['zoom']:.1f}x")

            log_command("cam_capture", success=True, filename=result['filename'],
                       image_path=result['image_path'])
        else:
            click.echo(f"❌ Erreur capture: {result['error']}", err=True)
            log_command("cam_capture", success=False, error=result['error'])
            sys.exit(1)

    except Exception as e:
        log_command("cam_capture", success=False, error=str(e))
        click.echo(f"❌ Erreur caméra: {e}", err=True)
        sys.exit(1)


@mono.command()
@click.argument('degrees', type=float)
def cam_pan(degrees):
    """Ajuster l'angle de panoramique de la caméra (mock)"""
    try:
        camera = CameraAdapter()
        result = camera.pan(degrees)

        if result['success']:
            click.echo(f"📐 {result['message']}")
            log_command("cam_pan", success=True, old_angle=result['old_angle'],
                       new_angle=result['new_angle'])
        else:
            click.echo(f"❌ Erreur pan: {result['error']}", err=True)
            log_command("cam_pan", success=False, error=result['error'])
            sys.exit(1)

    except Exception as e:
        log_command("cam_pan", success=False, error=str(e))
        click.echo(f"❌ Erreur caméra: {e}", err=True)
        sys.exit(1)


@mono.command()
@click.argument('degrees', type=float)
def cam_tilt(degrees):
    """Ajuster l'angle d'inclinaison de la caméra (mock)"""
    try:
        camera = CameraAdapter()
        result = camera.tilt(degrees)

        if result['success']:
            click.echo(f"📐 {result['message']}")
            log_command("cam_tilt", success=True, old_angle=result['old_angle'],
                       new_angle=result['new_angle'])
        else:
            click.echo(f"❌ Erreur tilt: {result['error']}", err=True)
            log_command("cam_tilt", success=False, error=result['error'])
            sys.exit(1)

    except Exception as e:
        log_command("cam_tilt", success=False, error=str(e))
        click.echo(f"❌ Erreur caméra: {e}", err=True)
        sys.exit(1)


@mono.command()
@click.argument('factor', type=float)
def cam_zoom(factor):
    """Ajuster le facteur de zoom de la caméra (mock)"""
    try:
        camera = CameraAdapter()
        result = camera.zoom(factor)

        if result['success']:
            click.echo(f"🔍 {result['message']}")
            log_command("cam_zoom", success=True, old_factor=result['old_factor'],
                       new_factor=result['new_factor'])
        else:
            click.echo(f"❌ Erreur zoom: {result['error']}", err=True)
            log_command("cam_zoom", success=False, error=result['error'])
            sys.exit(1)

    except Exception as e:
        log_command("cam_zoom", success=False, error=str(e))
        click.echo(f"❌ Erreur caméra: {e}", err=True)
        sys.exit(1)


@mono.command()
@click.argument('mode', type=click.Choice(['start', 'stop', 'pause', 'resume']))
def cam_record(mode):
    """Contrôler l'enregistrement vidéo (mock)"""
    try:
        camera = CameraAdapter()
        result = camera.record(mode)

        if result['success']:
            click.echo(f"🎬 {result['message']}")
            if result['recording']:
                click.echo(f"📹 Mode: {result['recording_mode']}")
            log_command("cam_record", success=True, mode=mode, recording=result['recording'],
                       recording_mode=result['recording_mode'])
        else:
            click.echo(f"❌ Erreur record: {result['error']}", err=True)
            log_command("cam_record", success=False, error=result['error'])
            sys.exit(1)

    except Exception as e:
        log_command("cam_record", success=False, error=str(e))
        click.echo(f"❌ Erreur caméra: {e}", err=True)
        sys.exit(1)


@mono.command()
@click.option('--json', 'output_json', is_flag=True, help='Afficher l\'état au format JSON formaté')
@click.option('--full', is_flag=True, help='Afficher le statut complet avec informations sur le fichier d\'état')
def cam_status(output_json, full):
    """Afficher l'état actuel de la caméra avec informations persistantes"""
    try:
        camera = CameraAdapter()

        if full:
            status = camera.get_full_status()
        else:
            status = camera.status()

        if output_json:
            click.echo(json.dumps(status, indent=2, ensure_ascii=False))
        else:
            if full:
                # Affichage complet avec infos sur le fichier d'état
                camera_state = status.get('camera_state', {})
                file_info = status.get('file_info', {})

                click.echo("📹 État complet de la caméra:")
                click.echo(f"📐 Pan: {camera_state.get('pan_angle', 0.0):.1f}°")
                click.echo(f"📐 Tilt: {camera_state.get('tilt_angle', 0.0):.1f}°")
                click.echo(f"🔍 Zoom: {camera_state.get('zoom_factor', 1.0):.1f}x")
                click.echo(f"🎬 Enregistrement: {'✅' if camera_state.get('recording', False) else '❌'}")
                if camera_state.get('recording_mode'):
                    click.echo(f"📹 Mode: {camera_state.get('recording_mode')}")

                # Informations sur l'état persistant
                if file_info:
                    click.echo("\n📄 Fichier d'état:")
                    click.echo(f"📂 Chemin: {file_info.get('file_path', 'N/A')}")
                    click.echo(f"📦 Taille: {_format_size(file_info.get('file_size', 0))}")
                    click.echo(f"🕐 Modifié: {file_info.get('file_modified', 'N/A')}")
                    click.echo(f"🕐 Créé: {camera_state.get('created_at', 'N/A')}")
                    click.echo(f"🕐 MAJ: {camera_state.get('last_updated', 'N/A')}")
                    click.echo(f"📋 Version: {status.get('schema_version', '1.0.0')}")
            else:
                # Affichage standard
                click.echo("📹 État de la caméra:")
                click.echo(f"📐 Pan: {status['pan_angle']:.1f}°")
                click.echo(f"📐 Tilt: {status['tilt_angle']:.1f}°")
                click.echo(f"🔍 Zoom: {status['zoom_factor']:.1f}x")
                click.echo(f"🎬 Enregistrement: {'✅' if status['recording'] else '❌'}")
                if status['recording_mode']:
                    click.echo(f"📹 Mode: {status['recording_mode']}")
                click.echo(f"📂 Répertoire: {status['capture_dir']}")

                # Informations sur l'état persistant
                if 'state_file_info' in status:
                    info = status['state_file_info']
                    if info.get('last_updated'):
                        click.echo(f"🕐 Dernière MAJ: {info['last_updated']}")

                if status.get('last_capture'):
                    last = status['last_capture']
                    click.echo(f"📸 Dernière capture: {last['filename']} ({_format_size(last['size'])})")

        log_command("cam_status", success=True, full_status=full)

    except Exception as e:
        log_command("cam_status", success=False, error=str(e))
        click.echo(f"❌ Erreur caméra: {e}", err=True)
        sys.exit(1)


@mono.command()
@click.option('--confirm', is_flag=True, help='Demander confirmation avant la remise à zéro')
def cam_reset(confirm):
    """Remettre l'état de la caméra à l'état neutre par défaut"""
    try:
        camera = CameraAdapter()

        if confirm:
            current_state = camera.status()
            click.echo("📹 État actuel de la caméra:")
            click.echo(f"   Pan: {current_state['pan_angle']:.1f}°")
            click.echo(f"   Tilt: {current_state['tilt_angle']:.1f}°")
            click.echo(f"   Zoom: {current_state['zoom_factor']:.1f}x")
            click.echo(f"   Enregistrement: {'Oui' if current_state['recording'] else 'Non'}")

            if not click.confirm("\n🔄 Confirmer la remise à zéro de l'état caméra ?"):
                click.echo("❌ Remise à zéro annulée")
                return

        result = camera.reset()

        if result['success']:
            click.echo(f"✅ {result['message']}")
            if result.get('state'):
                new_state = result['state']
                click.echo("📹 Nouvel état:")
                click.echo(f"   Pan: {new_state.get('pan_angle', 0.0):.1f}°")
                click.echo(f"   Tilt: {new_state.get('tilt_angle', 0.0):.1f}°")
                click.echo(f"   Zoom: {new_state.get('zoom_factor', 1.0):.1f}x")
                click.echo(f"   Enregistrement: {'Oui' if new_state.get('recording', False) else 'Non'}")

            log_command("cam_reset", success=True)
        else:
            click.echo(f"❌ {result.get('message', 'Erreur inconnue')}", err=True)
            if 'error' in result:
                click.echo(f"   Détails: {result['error']}", err=True)
            log_command("cam_reset", success=False, error=result.get('error', 'Reset failed'))
            sys.exit(1)

    except Exception as e:
        log_command("cam_reset", success=False, error=str(e))
        click.echo(f"❌ Erreur caméra: {e}", err=True)
        sys.exit(1)


# === COMMANDES MÉMOIRE DE SESSION ===

@mono.command()
@click.option('--json', 'output_json', is_flag=True, help='Afficher les informations au format JSON')
@click.option('--limit', default=10, help='Nombre maximum de sessions à afficher')
def sessions(output_json, limit):
    """Lister les sessions de mémoire disponibles"""
    try:
        from mono.history import list_sessions, get_current_session_id

        sessions_list = list_sessions(limit)
        current_session = get_current_session_id()

        if output_json:
            click.echo(json.dumps({
                'current_session': current_session,
                'sessions': sessions_list,
                'total_shown': len(sessions_list)
            }, indent=2, ensure_ascii=False))
        else:
            if current_session:
                click.echo(f"📋 Session courante: {current_session}")
            else:
                click.echo("📋 Aucune session active")

            if sessions_list:
                click.echo(f"\n📚 Sessions disponibles (dernières {len(sessions_list)}):")
                for i, session in enumerate(sessions_list, 1):
                    status = "🟢 Courante" if session.get('is_current') else "📄"
                    click.echo(f"{i:2d}. {status} {session['session_id']}")
                    click.echo(f"    📅 Créé: {session.get('created', 'N/A')[:19]}")
                    click.echo(f"    🔢 Commandes: {session.get('command_count', 0)}")
                    click.echo(f"    📦 Taille: {_format_size(session.get('file_size', 0))}")
            else:
                click.echo("\n📭 Aucune session trouvée")

        log_command("sessions", success=True, limit=limit)

    except Exception as e:
        log_command("sessions", success=False, error=str(e))
        click.echo(f"❌ Erreur sessions: {e}", err=True)
        sys.exit(1)


@mono.command()
@click.argument('session_id', required=False)
@click.option('--json', 'output_json', is_flag=True, help='Afficher les informations au format JSON')
def session_info(session_id, output_json):
    """Afficher les informations détaillées d'une session"""
    try:
        from mono.history import get_session_summary, get_current_session_id

        if not session_id:
            session_id = get_current_session_id()
            if not session_id:
                click.echo("❌ Aucune session active et aucun ID spécifié", err=True)
                sys.exit(1)

        summary = get_session_summary(session_id)

        if 'error' in summary:
            click.echo(f"❌ {summary['error']}", err=True)
            sys.exit(1)

        if output_json:
            click.echo(json.dumps(summary, indent=2, ensure_ascii=False))
        else:
            click.echo(f"📋 Session: {summary['session_id']}")
            click.echo(f"📂 Fichier: {summary['file_path']}")
            click.echo(f"📅 Créé: {summary.get('created', 'N/A')}")
            click.echo(f"🕐 Modifié: {summary.get('modified', 'N/A')}")
            click.echo(f"🔢 Commandes: {summary.get('command_count', 0)}")
            click.echo(f"📦 Taille: {_format_size(summary.get('file_size', 0))}")

            if summary.get('is_current'):
                click.echo("🟢 Statut: Session courante")
            else:
                click.echo("📄 Statut: Session archivée")

            if summary.get('content_preview'):
                click.echo(f"\n📝 Aperçu:")
                preview_lines = summary['content_preview'].split('\n')[:5]
                for line in preview_lines:
                    if line.strip():
                        click.echo(f"    {line}")

        log_command("session_info", success=True, session_id=session_id)

    except Exception as e:
        log_command("session_info", success=False, error=str(e))
        click.echo(f"❌ Erreur session-info: {e}", err=True)
        sys.exit(1)


@mono.command()
def session_new():
    """Démarrer une nouvelle session de mémoire"""
    try:
        from mono.history import start_new_session

        session_id = start_new_session()

        if session_id:
            click.echo(f"✅ Nouvelle session créée: {session_id}")
            click.echo(f"📂 Fichier: ~/.mono/sessions/{session_id}.md")
            log_command("session_new", success=True, session_id=session_id)
        else:
            click.echo("❌ Impossible de créer une nouvelle session", err=True)
            sys.exit(1)

    except Exception as e:
        log_command("session_new", success=False, error=str(e))
        click.echo(f"❌ Erreur session-new: {e}", err=True)
        sys.exit(1)


@mono.command()
@click.argument('session_id')
def session_load(session_id):
    """Charger une session existante"""
    try:
        from mono.history import get_session_manager

        session_manager = get_session_manager()
        if not session_manager:
            click.echo("❌ Système de mémoire par session non disponible", err=True)
            sys.exit(1)

        if session_manager.load_session(session_id):
            click.echo(f"✅ Session {session_id} chargée")

            # Afficher un résumé
            summary = session_manager.get_session_summary(session_id)
            if 'error' not in summary:
                click.echo(f"🔢 {summary.get('command_count', 0)} commandes dans cette session")

            log_command("session_load", success=True, session_id=session_id)
        else:
            click.echo(f"❌ Impossible de charger la session {session_id}", err=True)
            sys.exit(1)

    except Exception as e:
        log_command("session_load", success=False, error=str(e))
        click.echo(f"❌ Erreur session-load: {e}", err=True)
        sys.exit(1)


@mono.command()
@click.argument('query')
@click.option('--limit', default=5, help='Nombre maximum de résultats à afficher')
def session_search(query, limit):
    """Rechercher dans les sessions par contenu"""
    try:
        from mono.history import get_session_manager

        session_manager = get_session_manager()
        if not session_manager:
            click.echo("❌ Système de mémoire par session non disponible", err=True)
            sys.exit(1)

        results = session_manager.search_sessions(query, limit)

        if results:
            click.echo(f"🔍 {len(results)} session(s) trouvée(s) pour '{query}':")

            for i, result in enumerate(results, 1):
                click.echo(f"\n{i}. 📄 {result['session_id']}")
                click.echo(f"   📅 {result.get('modified', 'N/A')[:19]}")

                if result.get('matches'):
                    click.echo("   🎯 Correspondances:")
                    for match in result['matches'][:2]:  # Premières 2 correspondances
                        if match.strip():
                            click.echo(f"      {match.strip()[:80]}...")
        else:
            click.echo(f"🔍 Aucune session trouvée pour '{query}'")

        log_command("session_search", success=True, query=query, results_count=len(results))

    except Exception as e:
        log_command("session_search", success=False, error=str(e))
        click.echo(f"❌ Erreur session-search: {e}", err=True)
        sys.exit(1)


@mono.command()
@click.argument('session_id', required=False)
def session_show(session_id):
    """Afficher le contenu complet d'une session"""
    try:
        from mono.history import get_session_manager, get_current_session_id

        session_manager = get_session_manager()
        if not session_manager:
            click.echo("❌ Système de mémoire par session non disponible", err=True)
            sys.exit(1)

        if not session_id:
            session_id = get_current_session_id()
            if not session_id:
                click.echo("❌ Aucune session active et aucun ID spécifié", err=True)
                sys.exit(1)

        content = session_manager.get_session_content(session_id)

        if content:
            click.echo(content)
            log_command("session_show", success=True, session_id=session_id)
        else:
            click.echo(f"❌ Session {session_id} non trouvée ou vide", err=True)
            sys.exit(1)

    except Exception as e:
        log_command("session_show", success=False, error=str(e))
        click.echo(f"❌ Erreur session-show: {e}", err=True)
        sys.exit(1)


# === COMMANDES SYSTÈME DE RETRY ===

@mono.command()
@click.argument('error_text')
@click.option('--command', '-c', help='Nom de la commande qui a échoué')
@click.option('--json', 'output_json', is_flag=True, help='Sortie en JSON')
def retry_analyze(error_text, command, output_json):
    """Analyser une erreur et obtenir des suggestions de retry"""
    try:
        from mono.history import analyze_error, is_retry_available

        if not is_retry_available():
            click.echo("❌ Système de retry non disponible", err=True)
            sys.exit(1)

        analysis = analyze_error(error_text, command)

        if output_json:
            import json
            click.echo(json.dumps(analysis, indent=2, ensure_ascii=False))
        else:
            click.echo(f"🔍 Analyse d'erreur pour: {command or 'commande inconnue'}")
            click.echo(f"📊 Type: {analysis.get('category', 'unknown')} (gravité: {analysis.get('severity', 'unknown')})")

            if analysis.get('is_retryable'):
                retry_config = analysis.get('retry_config', {})
                click.echo(f"🔄 Retry possible: {retry_config.get('max_retries', 0)} tentatives, délai {retry_config.get('retry_delay', 0)}s")
            else:
                click.echo("❌ Erreur non récupérable automatiquement")

            suggestions = analysis.get('suggestions', [])
            if suggestions:
                click.echo("\n💡 Suggestions:")
                for i, suggestion in enumerate(suggestions, 1):
                    click.echo(f"   {i}. {suggestion}")

        log_command("retry_analyze", success=True, analyzed_command=command, error_analyzed=True)

    except Exception as e:
        log_command("retry_analyze", success=False, error=str(e))
        click.echo(f"❌ Erreur analyse: {e}", err=True)
        sys.exit(1)


@mono.command()
@click.argument('command_name')
@click.argument('command_args', nargs=-1)
@click.option('--max-retries', '-r', default=3, help='Nombre maximum de tentatives')
@click.option('--delay', '-d', default=1.0, help='Délai initial entre tentatives')
@click.option('--verbose', '-v', is_flag=True, help='Affichage détaillé')
def retry_exec(command_name, command_args, max_retries, delay, verbose):
    """Exécuter une commande MonoCLI avec retry automatique"""
    try:
        from mono.history import execute_with_retry, is_retry_available, get_retry_manager
        import subprocess

        if not is_retry_available():
            click.echo("❌ Système de retry non disponible", err=True)
            sys.exit(1)

        # Configurer le retry manager
        retry_manager = get_retry_manager()
        retry_manager.configure(
            max_total_retries=max_retries,
            enable_logging=verbose
        )

        # Construire la commande
        full_command = ['mono', command_name] + list(command_args)

        if verbose:
            click.echo(f"🔄 Exécution avec retry: {' '.join(full_command)}")

        def run_command():
            result = subprocess.run(full_command, capture_output=True, text=True)
            if result.returncode != 0:
                raise Exception(f"Command failed: {result.stderr or result.stdout}")
            return result.stdout

        # Exécuter avec retry
        retry_result = execute_with_retry(
            run_command,
            f"retry_exec_{command_name}",
            _retry_context={'full_command': full_command}
        )

        if retry_result['success']:
            if verbose and retry_result['attempts'] > 1:
                click.echo(f"✅ Succès après {retry_result['attempts']} tentative(s)")
            if 'result' in retry_result:
                click.echo(retry_result['result'])
        else:
            click.echo(f"❌ Échec après {retry_result['attempts']} tentative(s)", err=True)
            if retry_result.get('error'):
                click.echo(f"Erreur: {retry_result['error']}", err=True)
            sys.exit(1)

        log_command("retry_exec", success=retry_result['success'],
                   executed_command=command_name, attempts=retry_result['attempts'])

    except Exception as e:
        log_command("retry_exec", success=False, error=str(e))
        click.echo(f"❌ Erreur retry-exec: {e}", err=True)
        sys.exit(1)


@mono.command()
@click.option('--last-hours', default=24, help='Heures à considérer pour les statistiques')
@click.option('--command', help='Filtrer par nom de commande')
@click.option('--json', 'output_json', is_flag=True, help='Sortie en JSON')
def retry_stats(last_hours, command, output_json):
    """Afficher les statistiques du système de retry"""
    try:
        from mono.history import get_retry_manager, is_retry_available

        if not is_retry_available():
            click.echo("❌ Système de retry non disponible", err=True)
            sys.exit(1)

        retry_manager = get_retry_manager()
        stats = retry_manager.get_retry_stats(command, last_hours)

        if output_json:
            import json
            click.echo(json.dumps(stats, indent=2, ensure_ascii=False))
        else:
            click.echo(f"📊 Statistiques retry (dernières {last_hours}h)")
            if command:
                click.echo(f"🎯 Filtre: {command}")

            click.echo(f"📈 Total retries: {stats.get('total_retries', 0)}")
            click.echo(f"✅ Taux de succès: {stats.get('success_rate', 0):.1%}")
            click.echo(f"🔄 Tentatives moyennes: {stats.get('average_attempts', 0):.1f}")

            if stats.get('note'):
                click.echo(f"📝 {stats['note']}")

        log_command("retry_stats", success=True, last_hours=last_hours, command_filter=command)

    except Exception as e:
        log_command("retry_stats", success=False, error=str(e))
        click.echo(f"❌ Erreur retry-stats: {e}", err=True)
        sys.exit(1)


# === COMMANDES DOJO : TESTS AUTOMATISÉS ===

@mono.command()
@click.option('--backend', required=True, type=click.Choice(['ollama', 'groq']),
              help='Backend à utiliser pour exécuter les scénarios')
@click.option('--scenario', '-s', help='Fichier de scénario à exécuter (.yaml ou .json)')
@click.option('--list-scenarios', is_flag=True, help='Lister les scénarios disponibles')
@click.option('--validate', is_flag=True, help='Valider un scénario sans l\'exécuter')
@click.option('--output', help='Fichier de sortie pour les résultats (JSON)')
@click.option('--scenarios-dir', help='Répertoire des scénarios (défaut: ./scenarios)')
@click.option('--script-de-test', help='Script shell à exécuter après chaque tentative de l\'agent (.sh)')
@click.option('--mission', help='Fichier de mission (.md) pour exécution autonome avec l\'IA')
def dojo(backend, scenario, list_scenarios, validate, output, scenarios_dir, script_de_test, mission):
    """Exécuter des scénarios de test automatisés - Sprint 11 Operation Harness"""
    try:
        from mono.adapters.dojo import ScenarioRunner, ScenarioValidator

        # Lister les scénarios disponibles
        if list_scenarios:
            runner = ScenarioRunner(backend)
            scenarios = runner.list_scenarios(scenarios_dir)

            if scenarios:
                click.echo("📋 Scénarios disponibles:")
                for scenario_file in scenarios:
                    click.echo(f"  📄 {scenario_file}")
            else:
                click.echo("❌ Aucun scénario trouvé")
                if scenarios_dir:
                    click.echo(f"   Répertoire: {scenarios_dir}")
                else:
                    click.echo("   Répertoire par défaut: ./scenarios")

            log_command("dojo", subcommand="list", success=True, scenarios_count=len(scenarios))
            return

        # Valider un scénario
        if validate:
            if not scenario:
                click.echo("❌ Option --scenario requise pour la validation", err=True)
                sys.exit(1)

            validator = ScenarioValidator()
            is_valid, errors, warnings = validator.validate_file(scenario)

            if is_valid:
                click.echo(f"✅ Scénario {scenario} est valide")
                if warnings:
                    click.echo("⚠️ Avertissements:")
                    for warning in warnings:
                        click.echo(f"  - {warning}")
            else:
                click.echo(f"❌ Scénario {scenario} invalide")
                for error in errors:
                    click.echo(f"  - {error}")
                sys.exit(1)

            log_command("dojo", subcommand="validate", scenario=scenario,
                       success=is_valid, errors=len(errors), warnings=len(warnings))
            return

        # Exécuter une mission autonome
        if mission:
            click.echo(f"🎯 MonoCLI Dojo - Sprint 14 Mission Autonome")
            click.echo(f"📝 Mission: {mission}")
            click.echo(f"🔧 Backend: {backend}")
            if script_de_test:
                click.echo(f"🧪 Script de test: {script_de_test}")
            click.echo("="*60)

            # Créer et exécuter un scénario dynamique basé sur la mission
            from mono.adapters.dojo import MissionRunner
            mission_runner = MissionRunner(backend)

            # Passer le script de test au runner
            if script_de_test:
                mission_runner.set_test_script(script_de_test)

            result = mission_runner.run_mission_file(mission)

            # Sauvegarder les résultats si demandé
            if output and result.get('results'):
                mission_runner.result_collector.save_to_file(output)
                click.echo(f"💾 Résultats sauvegardés: {output}")

            # Logger le résultat
            log_command("dojo", subcommand="mission", mission=mission,
                       backend=backend, success=result.get('success', False))

            if not result.get('success'):
                click.echo(f"\n❌ Erreur: {result.get('error', 'Erreur inconnue')}", err=True)
                sys.exit(1)

            return

        # Exécuter un scénario
        if not scenario:
            click.echo("❌ Option --scenario requise pour l'exécution", err=True)
            click.echo("💡 Utilisez --list-scenarios pour voir les scénarios disponibles")
            sys.exit(1)

        scenario_path = Path(scenario)
        if not scenario_path.exists():
            # Essayer dans le répertoire des scénarios
            if scenarios_dir:
                alt_path = Path(scenarios_dir) / scenario
            else:
                alt_path = Path("scenarios") / scenario

            if alt_path.exists():
                scenario_path = alt_path
            else:
                click.echo(f"❌ Scénario non trouvé: {scenario}", err=True)
                sys.exit(1)

        click.echo(f"🚀 MonoCLI Dojo - Sprint 13 Système Test Automatisé")
        click.echo(f"📄 Scénario: {scenario_path}")
        click.echo(f"🔧 Backend: {backend}")
        if script_de_test:
            click.echo(f"🧪 Script de test: {script_de_test}")
        click.echo("="*60)

        # Exécuter le scénario
        runner = ScenarioRunner(backend)

        # Passer le script de test au runner
        if script_de_test:
            runner.set_test_script(script_de_test)

        result = runner.run_scenario_file(str(scenario_path))

        # Sauvegarder les résultats si demandé
        if output and result.get('results'):
            runner.result_collector.save_to_file(output)
            click.echo(f"💾 Résultats sauvegardés: {output}")

        # Logger le résultat
        log_command("dojo", subcommand="run", scenario=str(scenario_path),
                   backend=backend, success=result.get('success', False))

        if not result.get('success'):
            click.echo(f"\n❌ Erreur: {result.get('error', 'Erreur inconnue')}", err=True)
            sys.exit(1)

    except Exception as e:
        log_command("dojo", success=False, error=str(e))
        click.echo(f"❌ Erreur dojo: {e}", err=True)
        sys.exit(1)


if __name__ == '__main__':
    mono()