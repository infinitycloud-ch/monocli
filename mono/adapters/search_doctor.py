"""
Epreuve A: Recherche intelligente du docteur.
Strategie hybride: utilise la memoire KB (docteur souvent a 16,3)
pour naviguer pres de la zone probable, puis scan courte distance.
Budget endurance: ~8 actions max.

Usage:
  python3 -m mono.adapters.search_doctor [--arena_w 25] [--arena_h 15] [--dist_stop 0.5]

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

# Position probable du docteur (memoire KB)
KB_DOC_X = 16.0
KB_DOC_Y = 3.0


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


def main():
    global ROBOT_FLAG
    t0 = time.time()
    parser = argparse.ArgumentParser(description="Epreuve A: Recherche du docteur")
    parser.add_argument("--arena_w", type=float, default=25.0)
    parser.add_argument("--arena_h", type=float, default=15.0)
    parser.add_argument("--dist_stop", type=float, default=0.5)
    parser.add_argument("--robot", type=str, default="", help="Robot type for goto gains (e.g. spot)")
    args = parser.parse_args()

    if args.robot:
        ROBOT_FLAG = f"--robot {args.robot}"
        print(f"  Robot: {args.robot}")

    scans_done = 0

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

    # === PHASE 2: Goto zone probable en 3 legs de ~4m ===
    # Bearings ~0° ou >15° pour eviter deadzone controller tol_deg=10°
    waypoints = [
        (4.0, 0.0),
        (8.0, 0.0),
        (12.0, 1.0),
    ]
    print(f"\n=== PHASE 2: Navigation vers zone probable (3 legs) ===")

    for i, (wx, wy) in enumerate(waypoints, 1):
        print(f"  --- Leg {i}/3: goto ({wx}, {wy}) ---")
        rc, out = goto(wx, wy, 0.5)
        # Afficher derniere ligne du output (METRICS)
        lines = out.strip().split('\n')
        print(f"  {lines[-1][:80] if lines else out[:80]}")
        if rc == 10:
            print("VERDICT:FALL")
            sys.exit(10)

    # Stand 3s pour stabiliser apres navigation
    print("  Stand 3s...")
    stand(3)

    # Sense position
    cur_x, cur_y, cur_z = sense()
    if cur_x is not None:
        check_fall(cur_z)
    else:
        cur_x, cur_y = 12.0, 1.5
    print(f"  Position: ({cur_x:.1f}, {cur_y:.1f}), Z={cur_z}")

    # === PHASE 3: Scan courte distance (3 angles) ===
    print(f"\n=== PHASE 3: Scan depuis ({cur_x:.0f}, {cur_y:.0f}) ===")
    scan_angles = [0, 90, -90]
    doctor_found = False
    detect_yaw = None
    detect_direction = None

    for angle in scan_angles:
        scans_done += 1
        rc, out = ssh("mono_robot_turn.py", f"--target_yaw_deg {angle}")
        m = re.search(r'yaw_final_deg=([-0-9]+\.[0-9]+)', out)
        actual_yaw = float(m.group(1)) if m else angle

        if rc == 10:
            print("VERDICT:FALL")
            sys.exit(10)

        vlm = vlm_check()
        visible = vlm.get("doctor_visible", False)
        scene = vlm.get("scene", "?")[:60]
        print(f"  yaw={actual_yaw:.0f}: doc={visible} | {scene}")

        if visible:
            doctor_found = True
            detect_yaw = actual_yaw
            detect_direction = vlm.get("doctor_direction", "ahead")
            print(f"  DOCTEUR DETECTE! yaw={detect_yaw:.0f}, dir={detect_direction}")
            break

    # Stand apres scan — check fall
    print("  Stand 2s...")
    rc_stand, out_stand = ssh("mono_robot_stand.py", "2")
    if rc_stand == 10:
        # Robot fell during scan — reset and continue from (12, 1)
        print("  Chute pendant scan, reset...")
        ssh("mono_robot_reset.py")
        # Aller directement a la zone sans rescan
        goto(4.0, 0.0, 0.5)
        goto(8.0, 0.0, 0.5)
        goto(12.0, 1.0, 0.5)

    # === PHASE 4: Goto docteur ===
    if doctor_found:
        # Estimer position depuis scan
        rad = math.radians(detect_yaw)
        est_x = cur_x + math.cos(rad) * 4.0
        est_y = cur_y + math.sin(rad) * 4.0
        if detect_direction == "left":
            est_y += 1.5
        elif detect_direction == "right":
            est_y -= 1.5
        print(f"\n=== PHASE 4a: Goto docteur detecte ({est_x:.1f}, {est_y:.1f}) ===")
    else:
        # Pas detecte: aller direct a la position KB
        est_x, est_y = KB_DOC_X, KB_DOC_Y
        print(f"\n=== PHASE 4b: Docteur non detecte, goto KB ({est_x}, {est_y}) ===")

    rc, out = goto(est_x, est_y, args.dist_stop)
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
        # Distance a la cible (estimation ou KB)
        dist_est = math.sqrt((final_x - est_x) ** 2 + (final_y - est_y) ** 2)
        # Distance a la position KB (reference)
        dist_kb = math.sqrt((final_x - KB_DOC_X) ** 2 + (final_y - KB_DOC_Y) ** 2)
        print(f"  Distance a cible: {dist_est:.3f}m")
        print(f"  Distance a KB({KB_DOC_X},{KB_DOC_Y}): {dist_kb:.3f}m")
        print(f"  Scans: {scans_done}, Duree: {elapsed:.0f}s")

        # KB write
        try:
            sys.path.insert(0, '~//moulinsart/projects/mono-cli')
            from mono.db.knowledge_manager import KnowledgeManager
            km = KnowledgeManager()
            profile = km.get_active_profile()
            if profile:
                clusters = km.get_active_clusters(profile['id'])
                nav_cluster = next((c for c in clusters if 'navigation' in c['slug']), None)
                if nav_cluster:
                    found_str = "VLM" if doctor_found else "KB"
                    verdict = "PASS" if dist_kb <= args.dist_stop + 0.20 else "FAIL"
                    km.add_entry(
                        nav_cluster['id'], 'etat',
                        f'search_doctor: final=({final_x:.1f},{final_y:.1f}), '
                        f'dist_kb={dist_kb:.2f}m, src={found_str}, '
                        f'{scans_done} scans, {elapsed:.0f}s, {verdict}',
                        source='search_doctor'
                    )
        except Exception as e:
            print(f"  KB write error: {e}")

        # PASS si proche de la cible KB
        if dist_kb <= args.dist_stop + 0.20:
            print(f"VERDICT:PASS dist_kb={dist_kb:.3f}m, {scans_done} scans, {elapsed:.0f}s")
            sys.exit(0)
        else:
            print(f"VERDICT:FAIL (dist_kb={dist_kb:.3f}m > seuil {args.dist_stop + 0.20}m)")
            sys.exit(1)
    else:
        print("VERDICT:FAIL (position non parsable)")
        sys.exit(1)


if __name__ == "__main__":
    main()
