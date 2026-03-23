"""
Orchestrateur: approche du docteur avec contournement d'obstacle.
Tâche 2169 — Pipeline complet reset → goto → VLM → contournement → verdict.

Usage:
  python3 -m mono.adapters.approach_doctor [--target_x 16.0] [--target_y 3.0] [--dist_stop 0.5]

Exit: 0=PASS, 1=FAIL, 10=FALL
"""

import argparse
import math
import re
import subprocess
import sys

SPARK = "panda@<SPARK_IP>"
ADAPTERS = "/home/panda/robotics/robotics_env/adapters"


def ssh(script, args="", timeout=300):
    """Exécuter un script robot via SSH sur Spark."""
    cmd = f"ssh {SPARK} 'cd /tmp && python3 {ADAPTERS}/{script} {args}'"
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout)
    output = r.stdout.strip()
    if r.returncode != 0:
        err = r.stderr.strip() or output
        print(f"  ❌ SSH {script} failed: {err}")
    return r.returncode, output


def parse_position(sense_output):
    """Extraire X, Y depuis la sortie de mono_robot_sense."""
    mx = re.search(r'X=([-0-9]+\.[0-9]+)', sense_output)
    my = re.search(r'Y=([-0-9]+\.[0-9]+)', sense_output)
    if mx and my:
        return float(mx.group(1)), float(my.group(1))
    return None, None


def vlm_check():
    """Appeler robot_see_structured() (look + VLM)."""
    # D'abord capturer une frame
    rc, out = ssh("mono_robot_look.py")
    if rc != 0:
        return {"obstacle": False, "doctor_visible": False, "scene": "look_failed"}

    from mono.adapters.vision import robot_see_structured
    return robot_see_structured()


ROBOT_FLAG = ""


def goto(target_x, target_y, dist_stop):
    """Naviguer vers une cible."""
    args = f"--target_x {target_x} --target_y {target_y} --dist_stop {dist_stop} {ROBOT_FLAG}"
    return ssh("mono_robot_goto.py", args)


def main():
    global ROBOT_FLAG
    parser = argparse.ArgumentParser(description="Approche du docteur avec contournement")
    parser.add_argument("--target_x", type=float, default=16.0)
    parser.add_argument("--target_y", type=float, default=3.0)
    parser.add_argument("--dist_stop", type=float, default=0.5)
    parser.add_argument("--robot", type=str, default="", help="Robot type for goto gains (e.g. spot)")
    args = parser.parse_args()

    if args.robot:
        ROBOT_FLAG = f"--robot {args.robot}"
        print(f"  Robot: {args.robot}")

    # === ÉTAPE 1: Reset robot ===
    print("=== ÉTAPE 1: Reset robot ===")
    rc, out = ssh("mono_robot_reset.py")
    print(f"  {out}")
    if "FALL" in out.upper() or "chute" in out.lower():
        print("VERDICT:FALL")
        sys.exit(10)

    # === ÉTAPE 2: Sense baseline ===
    print("=== ÉTAPE 2: Sense baseline ===")
    rc, out = ssh("mono_robot_sense.py")
    print(f"  {out}")
    start_x, start_y = parse_position(out)
    print(f"  Position départ: X={start_x}, Y={start_y}")

    # === ÉTAPE 3: Look + VLM initial ===
    print("=== ÉTAPE 3: Look + VLM initial ===")
    vlm = vlm_check()
    print(f"  VLM: {vlm}")

    # === ÉTAPE 4: Multi-waypoint navigation (~4m each) ===
    # PPO fatigue after ~5m, so we split the journey into ~4m legs
    waypoints = [
        (args.target_x * 0.25, args.target_y * 0.25),
        (args.target_x * 0.50, args.target_y * 0.50),
        (args.target_x * 0.75, args.target_y * 0.75),
    ]
    for i, (wx, wy) in enumerate(waypoints, 1):
        print(f"=== ÉTAPE 4.{i}: Goto WP{i} ({wx}, {wy}) ===")
        rc, out = goto(wx, wy, 0.3)
        print(f"  {out}")
        if rc == 10:
            print("VERDICT:FALL")
            sys.exit(10)

    # === ÉTAPE 5: Look + VLM → check obstacle ===
    print("=== ÉTAPE 5: Look + VLM obstacle check ===")
    vlm = vlm_check()
    print(f"  VLM: {vlm}")

    if vlm.get("obstacle"):
        print(f"  ⚠️ Obstacle détecté: {vlm.get('obstacle_type', '?')}")

        # Sense position actuelle
        rc, out = ssh("mono_robot_sense.py")
        cur_x, cur_y = parse_position(out)
        if cur_x is None:
            cur_x = args.target_x * 0.75

        # Contournement latéral
        lateral_y = cur_y + 3.0
        print(f"  === CONTOURNEMENT: goto latéral ({cur_x}, {lateral_y}) ===")
        rc, out = goto(cur_x, lateral_y, 0.3)
        print(f"  {out}")
        if rc == 10:
            print("VERDICT:FALL")
            sys.exit(10)

        # Avancer au-delà de l'obstacle
        advance_x = cur_x + 2.0
        print(f"  === CONTOURNEMENT: avancer ({advance_x}, {lateral_y}) ===")
        rc, out = goto(advance_x, lateral_y, 0.3)
        print(f"  {out}")

        # Revenir sur l'axe cible
        print(f"  === CONTOURNEMENT: retour axe ({advance_x}, {args.target_y}) ===")
        rc, out = goto(advance_x, args.target_y, 0.3)
        print(f"  {out}")

    # === ÉTAPE 6: Goto docteur ===
    print(f"=== ÉTAPE 6: Goto docteur ({args.target_x}, {args.target_y}) ===")
    rc, out = goto(args.target_x, args.target_y, args.dist_stop)
    print(f"  {out}")
    if rc == 10:
        print("VERDICT:FALL")
        sys.exit(10)

    # === ÉTAPE 7: Look + VLM → confirmer docteur ===
    print("=== ÉTAPE 7: Look + VLM confirmation docteur ===")
    vlm = vlm_check()
    print(f"  VLM: {vlm}")
    if vlm.get("doctor_visible"):
        print("  ✅ Docteur visible!")
    else:
        print("  ⚠️ Docteur non confirmé visuellement")

    # === ÉTAPE 8: Sense finale → VERDICT ===
    print("=== ÉTAPE 8: Sense finale ===")
    rc, out = ssh("mono_robot_sense.py")
    print(f"  {out}")
    final_x, final_y = parse_position(out)
    mz = re.search(r'Z=([-0-9]+\.[0-9]+)', out)
    final_z = float(mz.group(1)) if mz else 0
    print(f"  Position finale: X={final_x}, Y={final_y}, Z={final_z}")

    # Check chute (Z trop bas = robot tombé)
    if final_z < 0.15:
        print("VERDICT:FALL")
        sys.exit(10)

    if final_x is not None:
        dist = math.sqrt((final_x - args.target_x) ** 2 +
                         (final_y - args.target_y) ** 2)
        print(f"  Distance au docteur: {dist:.2f}m")
        if dist <= args.dist_stop + 0.20:
            print("VERDICT:PASS")
            sys.exit(0)
        else:
            print(f"VERDICT:FAIL (distance {dist:.2f}m > seuil {args.dist_stop + 0.20}m)")
            sys.exit(1)
    else:
        print("VERDICT:FAIL (position non parsable)")
        sys.exit(1)


if __name__ == "__main__":
    main()
