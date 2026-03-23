"""
Epreuve B: Navigation avec evitement d'obstacle.
Strategie: 3 legs vers zone docteur, VLM check, contournement leger
si obstacle, puis goto final. Budget ~7 actions.

Usage:
  python3 -m mono.adapters.avoid_obstacle [--target_x 16.0] [--target_y 3.0] [--dist_stop 0.5]

Exit: 0=PASS, 1=FAIL, 10=FALL
"""

import argparse
import math
import re
import subprocess
import sys
import time

SPARK = "panda@<SPARK_IP>"
ADAPTERS = "/home/panda/robotics/robotics_env/adapters"


def ssh(script, args="", timeout=300):
    """Executer un script robot via SSH sur Spark."""
    cmd = f"ssh {SPARK} 'cd /tmp && python3 {ADAPTERS}/{script} {args}'"
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout)
    output = r.stdout.strip()
    if r.returncode != 0:
        err = r.stderr.strip() or output
        print(f"  SSH {script} failed: {err}")
    return r.returncode, output


def parse_position(sense_output):
    """Extraire X, Y, Z depuis la sortie de mono_robot_sense."""
    mx = re.search(r'X=([-0-9]+\.[0-9]+)', sense_output)
    my = re.search(r'Y=([-0-9]+\.[0-9]+)', sense_output)
    mz = re.search(r'Z=([-0-9]+\.[0-9]+)', sense_output)
    x = float(mx.group(1)) if mx else None
    y = float(my.group(1)) if my else None
    z = float(mz.group(1)) if mz else None
    return x, y, z


def vlm_check():
    """Appeler robot_see_structured() (look + VLM)."""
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


def stand(duration=3):
    """Stand stabilisation."""
    ssh("mono_robot_stand.py", str(duration))


def sense():
    """Sense et retourne (x, y, z)."""
    rc, out = ssh("mono_robot_sense.py")
    return parse_position(out)


def check_fall(z):
    """Exit si chute detectee."""
    if z is not None and z < 0.15:
        print("VERDICT:FALL")
        sys.exit(10)


def kb_write(content, source="avoid_obstacle"):
    """Ecrire une entry dans le cluster robotics-navigation."""
    try:
        sys.path.insert(0, '~//moulinsart/projects/mono-cli')
        from mono.db.knowledge_manager import KnowledgeManager
        km = KnowledgeManager()
        profile = km.get_active_profile()
        if profile:
            clusters = km.get_active_clusters(profile['id'])
            nav_cluster = next((c for c in clusters if 'navigation' in c['slug']), None)
            if nav_cluster:
                km.add_entry(nav_cluster['id'], 'etat', content, source=source)
                return True
    except Exception as e:
        print(f"  KB write error: {e}")
    return False


def main():
    global ROBOT_FLAG
    t0 = time.time()
    parser = argparse.ArgumentParser(description="Epreuve B: Evitement d'obstacle")
    parser.add_argument("--target_x", type=float, default=16.0)
    parser.add_argument("--target_y", type=float, default=3.0)
    parser.add_argument("--dist_stop", type=float, default=0.5)
    parser.add_argument("--robot", type=str, default="", help="Robot type for goto gains (e.g. spot)")
    args = parser.parse_args()

    if args.robot:
        ROBOT_FLAG = f"--robot {args.robot}"
        print(f"  Robot: {args.robot}")

    contournement_count = 0

    # === PHASE 1: Reset ===
    print("=== PHASE 1: Reset ===")
    rc, out = ssh("mono_robot_reset.py")
    print(f"  {out}")
    if rc == 10:
        print("VERDICT:FALL")
        sys.exit(10)

    cur_x, cur_y, cur_z = sense()
    if cur_x is None:
        cur_x, cur_y = 0.0, 0.0
    print(f"  Depart: ({cur_x:.1f}, {cur_y:.1f}), Z={cur_z}")

    # === PHASE 2: Navigation 3 legs vers zone proche docteur ===
    # Bearings ~0° ou >15° pour eviter deadzone controller tol_deg=10°
    waypoints = [
        (4.0, 0.0),
        (8.0, 0.0),
        (12.0, 1.0),
    ]
    print(f"\n=== PHASE 2: Navigation 3 legs ===")

    for i, (wx, wy) in enumerate(waypoints, 1):
        print(f"  --- Leg {i}/3: goto ({wx}, {wy}) ---")
        rc, out = goto(wx, wy, 0.5)
        lines = out.strip().split('\n')
        print(f"  {lines[-1][:80] if lines else out[:80]}")
        if rc == 10:
            print("VERDICT:FALL")
            sys.exit(10)

    # Stand 3s pour stabiliser
    print("  Stand 3s...")
    stand(3)

    cur_x, cur_y, cur_z = sense()
    if cur_x is not None:
        check_fall(cur_z)
    else:
        cur_x, cur_y = 12.0, 1.5
    print(f"  Position: ({cur_x:.1f}, {cur_y:.1f}), Z={cur_z}")

    # === PHASE 3: VLM obstacle check ===
    print(f"\n=== PHASE 3: VLM obstacle check ===")
    vlm = vlm_check()
    obstacle = vlm.get("obstacle", False)
    obstacle_type = vlm.get("obstacle_type", "none")
    scene = vlm.get("scene", "?")[:60]
    print(f"  obstacle={obstacle}, type={obstacle_type}")
    print(f"  scene: {scene}")

    # Calculer la cible du goto final
    final_target_x = args.target_x
    final_target_y = args.target_y

    if obstacle:
        # Contournement leger: decaler Y de +2m (gauche)
        contournement_count = 1
        detour_y = cur_y + 2.0
        print(f"\n=== PHASE 3b: Contournement leger Y={detour_y:.1f} ===")

        # Goto lateral+avance en un seul point (milieu entre position et cible, decale en Y)
        detour_x = (cur_x + args.target_x) / 2.0
        print(f"  Goto detour ({detour_x:.1f}, {detour_y:.1f})")
        rc, out = goto(detour_x, detour_y, 0.5)
        lines = out.strip().split('\n')
        print(f"  {lines[-1][:80] if lines else out[:80]}")
        if rc == 10:
            print("VERDICT:FALL")
            sys.exit(10)

        kb_write(f'obstacle {obstacle_type}, contournement Y+2m')

        # Stand avant goto final
        stand(2)

    # === PHASE 4: Goto docteur ===
    print(f"\n=== PHASE 4: Goto docteur ({final_target_x}, {final_target_y}) ===")
    rc, out = goto(final_target_x, final_target_y, args.dist_stop)
    lines = out.strip().split('\n')
    print(f"  {lines[-1][:80] if lines else out[:80]}")
    if rc == 10:
        print("VERDICT:FALL")
        sys.exit(10)

    # === PHASE 5: Verdict ===
    print(f"\n=== PHASE 5: Verdict ===")
    final_x, final_y, final_z = sense()
    elapsed = time.time() - t0
    print(f"  Position finale: ({final_x}, {final_y}), Z={final_z}")
    check_fall(final_z)

    if final_x is not None:
        dist = math.sqrt((final_x - args.target_x) ** 2 +
                         (final_y - args.target_y) ** 2)
        print(f"  Distance au docteur: {dist:.3f}m")
        print(f"  Contournements: {contournement_count}, Duree: {elapsed:.0f}s")

        kb_write(f'avoid_obstacle: dist={dist:.3f}m, {contournement_count} contournement(s), {elapsed:.0f}s')

        if dist <= args.dist_stop + 0.20:
            print(f"VERDICT:PASS dist={dist:.3f}m, {contournement_count} contournement(s), {elapsed:.0f}s")
            sys.exit(0)
        else:
            print(f"VERDICT:FAIL (dist={dist:.3f}m > seuil {args.dist_stop + 0.20}m)")
            sys.exit(1)
    else:
        print("VERDICT:FAIL (position non parsable)")
        sys.exit(1)


if __name__ == "__main__":
    main()
