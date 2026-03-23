"""
CLI pour VLM MonoCLI — Expose robot_see / robot_see_structured en ligne de commande.
Tâche 2168 — Utilisable depuis les playbooks YAML.

Usage:
  python3 -m mono.adapters.vision_cli                         # texte brut
  python3 -m mono.adapters.vision_cli --structured            # JSON actionnable
  python3 -m mono.adapters.vision_cli --prompt 'What color?'  # prompt custom
"""

import argparse
import json
import sys


def main():
    parser = argparse.ArgumentParser(description="MonoCLI VLM — Vision robot")
    parser.add_argument("--structured", action="store_true",
                        help="Retourner un JSON actionnable (robot_see_structured)")
    parser.add_argument("--prompt", type=str, default=None,
                        help="Prompt custom pour le VLM")
    args = parser.parse_args()

    try:
        from mono.adapters.vision import robot_see, robot_see_structured

        if args.structured:
            result = robot_see_structured()
            print(json.dumps(result, ensure_ascii=False))
        elif args.prompt:
            result = robot_see(prompt=args.prompt)
            print(result)
        else:
            result = robot_see()
            print(result)

    except Exception as e:
        print(f"Erreur VLM: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
