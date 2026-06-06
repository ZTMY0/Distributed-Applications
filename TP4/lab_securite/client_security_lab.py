"""Démonstration des scénarios de menace — lab sécurité."""

import Pyro5.api

NAIVE_SERVICE = "lab.naive.documents"
DEFENSIVE_SERVICE = "lab.defensive.documents"
VALID_TOKEN = "lab-secret-2024"


def section(title: str):
    print(f"\n{'=' * 60}")
    print(title)
    print("=" * 60)


def try_call(label: str, callback):
    print(f"\n→ {label}")
    try:
        result = callback()
        print(f"  Résultat : {result}")
    except Exception as exc:
        print(f"  Exception : {type(exc).__name__}: {exc}")


def demo_naive_vulnerabilities():
    section("Scénarios sur service NAÏF (vulnérable)")
    ns = Pyro5.api.locate_ns()
    uri = ns.lookup(NAIVE_SERVICE)

    with Pyro5.api.Proxy(uri) as svc:
        svc._pyroTimeout = 5

        try_call("Accès sans authentification", lambda: svc.get("doc_a"))

        try_call(
            "Argument malformé (dict au lieu de str)",
            lambda: svc.get({"key": "val"}),
        )

        try_call("Document inexistant — KeyError brute", lambda: svc.get("inexistant"))

        try_call(
            "Méthode admin exposée — reset()",
            lambda: svc.reset() or "Cache vidé",
        )


def demo_defensive_mitigations():
    section("Mêmes scénarios sur service DÉFENSIF (durci)")
    ns = Pyro5.api.locate_ns()
    uri = ns.lookup(DEFENSIVE_SERVICE)

    with Pyro5.api.Proxy(uri) as svc:
        svc._pyroTimeout = 5

        try_call(
            "Accès avec token valide",
            lambda: svc.get("doc_a", VALID_TOKEN),
        )

        try_call(
            "Accès sans token",
            lambda: svc.get("doc_a", "mauvais-token"),
        )

        try_call(
            "Argument malformé (dict)",
            lambda: svc.get({"key": "val"}, VALID_TOKEN),
        )

        try_call(
            "Document inexistant — message générique",
            lambda: svc.get("inexistant", VALID_TOKEN),
        )

        try_call(
            "Tentative reset() — méthode non exposée",
            lambda: svc.reset(),
        )


def main():
    print("Lab Sécurité — Démonstration des menaces et corrections")
    demo_naive_vulnerabilities()
    demo_defensive_mitigations()
    print("\n✅ Démonstration terminée.")


if __name__ == "__main__":
    main()
