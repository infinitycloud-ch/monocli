"""
MonoCLI IA - Setup script
Sprint 1 MVP Ollama
Développeur : TOURNESOL1 - Équipe TMUX
"""

from setuptools import setup, find_packages

setup(
    name="monocli-ia",
    version="1.0.0",
    description="CLI simple pour modèles IA via backend unique",
    author="Équipe TMUX - TOURNESOL1",
    author_email="tournesol1@moulinsart.local",
    packages=find_packages(),
    python_requires=">=3.8",
    install_requires=[
        "click>=8.0.0",
        "requests>=2.28.0",
        "groq>=0.31.0",
        "PyYAML>=6.0.0",
        "Pillow>=10.0.0",
        "rich>=13.0.0",
    ],
    entry_points={
        "console_scripts": [
            "mono=mono.cli.main:mono",
        ],
    },
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Programming Language :: Python :: 3.13",
    ],
)