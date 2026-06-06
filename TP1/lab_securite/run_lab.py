#!/usr/bin/env python3
"""
Menu interactif — Lab Sécurité Séance 5.
Lance les démos STRIDE, Zero Trust et réponse à incident.
"""

import subprocess
import sys
from pathlib import Path

LAB_DIR = Path(__file__).parent

DEMOS = {
    "1": ("Rate limiter (DoS)", "rate_limiter.py"),
    "2": ("Masquage des logs (Information Disclosure)", "masquage_logs.py"),
    "3": ("Journal d'audit (Repudiation)", "audit_log.py"),
    "4": ("Simulation incident Stockage", "simulation_incident.py"),
    "5": ("Attaques JWT (Spoofing / Elevation)", "client_attaque.py"),
}


def run_script(name: str):
    script = LAB_DIR / name
    subprocess.run([sys.executable, str(script)], cwd=LAB_DIR)


def print_menu():
    print("\n" + "=" * 55)
    print("  🔒 LAB SÉCURITÉ — Séance 5 (SGDD)")
    print("=" * 55)
    for key, (label, _) in DEMOS.items():
        print(f"  [{key}] {label}")
    print("  [s] Démarrer serveur VULNÉRABLE (port 8770)")
    print("  [S] Démarrer serveur SÉCURISÉ (port 8771)")
    print("  [q] Quitter")
    print("=" * 55)


def main():
    print("Bienvenue dans le lab sécurité.")
    print("Pour l'attaque JWT [5], lancez d'abord les serveurs [s] et [S] dans d'autres terminaux.")

    while True:
        print_menu()
        choice = input("\nChoix : ").strip().lower()

        if choice == "q":
            print("Au revoir.")
            break
        elif choice == "s":
            print("Démarrage serveur vulnérable (Ctrl+C pour arrêter)...")
            run_script("serveur_vulnerable.py")
        elif choice == "S":
            print("Démarrage serveur sécurisé (Ctrl+C pour arrêter)...")
            run_script("serveur_secure.py")
        elif choice in DEMOS:
            _, script = DEMOS[choice]
            run_script(script)
        else:
            print("Choix invalide.")


if __name__ == "__main__":
    main()
