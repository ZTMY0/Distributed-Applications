#!/usr/bin/env python3
"""
Menu interactif — Live Coding Séance 5.
Guide les 3 exemples Python du cours.
"""

import subprocess
import sys
from pathlib import Path

LIVE_DIR = Path(__file__).parent

STEPS = [
    ("1", "Démarrer le serveur de documents", "serveur.py", True),
    ("2", "Client avec timeout (5 appels)", "client.py", False),
    ("3", "Retry + backoff exponentiel", "retry_backoff.py", False),
    ("4", "Appels séquentiels vs parallèles (asyncio)", "appels_async.py", False),
]


def run_script(name: str, blocking: bool = False):
    script = LIVE_DIR / name
    if blocking:
        subprocess.run([sys.executable, str(script)], cwd=LIVE_DIR)
    else:
        subprocess.run([sys.executable, str(script)], cwd=LIVE_DIR)


def print_guide():
    print("\n" + "=" * 55)
    print("  🐍 LIVE CODING — Séance 5")
    print("=" * 55)
    print("\nOrdre recommandé en cours :")
    print("  1. Terminal A : lancer [1] le serveur")
    print("  2. Terminal B : lancer [2] puis [3] le client et retry")
    print("  3. Terminal B : lancer [4] asyncio (pas besoin du serveur)")
    print()
    for key, label, _, _ in STEPS:
        print(f"  [{key}] {label}")
    print("  [q] Quitter")
    print("=" * 55)


def main():
    print_guide()
    while True:
        choice = input("\nChoix : ").strip().lower()
        if choice == "q":
            break
        found = False
        for key, label, script, blocking in STEPS:
            if choice == key:
                found = True
                if key == "1":
                    print("Serveur sur http://127.0.0.1:8000 — Ctrl+C pour arrêter")
                run_script(script, blocking)
                break
        if not found:
            print("Choix invalide.")


if __name__ == "__main__":
    main()
