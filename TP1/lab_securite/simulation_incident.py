#!/usr/bin/env python3
"""
Simulation interactive — réponse à incident (compromission du service Stockage).
Guide pas à pas : Containment → Eradication → Recovery → Post-mortem.
"""

import time


PHASES = [
    {
        "name": "CONTAINMENT (0-15 min)",
        "actions": [
            "Isoler le pod Stockage (NetworkPolicy deny-all)",
            "Révoquer credentials MongoDB et clés MinIO",
            "Bloquer /documents/* au Gateway (mode dégradé)",
            "Alerter l'équipe sécurité",
        ],
        "objectif": "Stopper la propagation latérale",
    },
    {
        "name": "ÉRADICATION (1-24 h)",
        "actions": [
            "Analyser les logs : quand, comment, quelles données exfiltrées",
            "Identifier la CVE ou le vecteur d'attaque",
            "Scanner les autres services (même image Docker ?)",
            "Vérifier l'intégrité MongoDB/MinIO",
        ],
        "objectif": "Supprimer la cause racine",
    },
    {
        "name": "RECOVERY (1-3 jours)",
        "actions": [
            "Redéployer depuis image PROPRE (pas l'instance compromise)",
            "Rotation EXHAUSTIVE : JWT, mTLS, DB passwords, API keys",
            "Restaurer backup antérieur à la compromission si besoin",
            "Réouverture progressive + monitoring renforcé 48-72h",
        ],
        "objectif": "Remettre en service de manière sûre",
    },
    {
        "name": "POST-MORTEM",
        "actions": [
            "Timeline incident + données affectées",
            "Notification CNIL si PII (délai 72h RGPD)",
            "Actions correctives : WAF, SAST, segmentation",
            "Mise à jour du runbook incident",
        ],
        "objectif": "Apprendre et renforcer la posture",
    },
]


def run_simulation(pause: float = 0.8):
    print("🚨 SIMULATION — Compromission du service Stockage (SGDD)\n")
    print("Scénario : un attaquant exécute du code arbitraire sur Stockage.")
    print("Il peut lire tous les documents, accéder à MongoDB, appeler les services internes.\n")

    for i, phase in enumerate(PHASES, 1):
        print(f"\n{'─' * 50}")
        print(f"PHASE {i} — {phase['name']}")
        print(f"Objectif : {phase['objectif']}")
        print(f"{'─' * 50}")
        for j, action in enumerate(phase["actions"], 1):
            time.sleep(pause)
            print(f"  [{i}.{j}] ✓ {action}")

    print(f"\n{'═' * 50}")
    print("🔐 RAPPEL CRITIQUE — Rotation des secrets")
    print("Sans rotation, l'attaquant réutilise les credentials volés")
    print("même après patch du code. Rotation = immédiate et exhaustive.")
    print(f"{'═' * 50}\n")


if __name__ == "__main__":
    run_simulation()
