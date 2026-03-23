#!/usr/bin/env python3
"""
MonoCLI UI Colors - Thème Moulinsart
Couleurs: Orange, Rouge, Blanc
Sprint 16 - Rich CLI Interface
"""

from rich.console import Console
from rich.theme import Theme
from rich.text import Text
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TaskProgressColumn
from rich.table import Table
from rich import print as rprint

# Thème Moulinsart - Couleurs officielles
MOULINSART_THEME = Theme({
    "primary": "bold bright_red",      # Rouge Moulinsart
    "secondary": "bold bright_yellow", # Orange Moulinsart
    "accent": "bright_white",          # Blanc
    "success": "bold green",
    "warning": "bold yellow",
    "error": "bold red",
    "info": "bright_blue",
    "muted": "dim white"
})

# Console globale avec thème
console = Console(theme=MOULINSART_THEME)

def print_banner():
    """Affiche le banner MonoCLI avec couleurs Moulinsart"""
    banner = """
[primary]
 ███╗   ███╗ ██████╗ ███╗   ██╗ ██████╗  ██████╗██╗     ██╗
 ████╗ ████║██╔═══██╗████╗  ██║██╔═══██╗██╔════╝██║     ██║
 ██╔████╔██║██║   ██║██╔██╗ ██║██║   ██║██║     ██║     ██║
 ██║╚██╔╝██║██║   ██║██║╚██╗██║██║   ██║██║     ██║     ██║
 ██║ ╚═╝ ██║╚██████╔╝██║ ╚████║╚██████╔╝╚██████╗███████╗██║
 ╚═╝     ╚═╝ ╚═════╝ ╚═╝  ╚═══╝ ╚═════╝  ╚═════╝╚══════╝╚═╝[/primary]
[secondary]                Agent IA - Couleurs Moulinsart[/secondary]
    """
    console.print(banner)

def print_success(message: str):
    """Affiche un message de succès"""
    console.print(f"[success]✅ {message}[/success]")

def print_error(message: str):
    """Affiche un message d'erreur"""
    console.print(f"[error]❌ {message}[/error]")

def print_info(message: str):
    """Affiche un message informatif"""
    console.print(f"[info]ℹ️  {message}[/info]")

def print_warning(message: str):
    """Affiche un avertissement"""
    console.print(f"[warning]⚠️  {message}[/warning]")

def create_progress_bar(description: str = "Processing..."):
    """Crée une barre de progression avec le thème Moulinsart"""
    return Progress(
        SpinnerColumn(),
        TextColumn("[primary]{task.description}[/primary]"),
        BarColumn(bar_width=40),
        TaskProgressColumn(),
        console=console
    )

def create_response_panel(content: str, title: str = "Réponse"):
    """Crée un panel pour afficher les réponses avec le thème"""
    return Panel(
        content,
        title=f"[secondary]{title}[/secondary]",
        border_style="primary",
        padding=(1, 2)
    )

def create_backend_table():
    """Crée un tableau des backends disponibles"""
    table = Table(title="[primary]Backends Disponibles[/primary]")
    table.add_column("Backend", style="secondary")
    table.add_column("Modèle", style="accent")
    table.add_column("Type", style="muted")
    table.add_column("Statut", style="success")

    table.add_row("ollama", "Qwen3", "Local", "✅ Actif")
    table.add_row("groq", "Mixtral", "Cloud", "✅ Actif")

    return table

def style_prompt(prompt: str, backend: str) -> str:
    """Style le prompt avec les couleurs"""
    return f"[secondary]🤖 {backend.upper()}[/secondary] [accent]▶[/accent] {prompt}"

def style_streaming_chunk(chunk: str) -> str:
    """Style les chunks de streaming"""
    return f"[accent]{chunk}[/accent]"