"""Service naïf — point de départ du lab sécurité (vulnérable)."""

import Pyro5.api

SERVICE_NAME = "lab.naive.documents"


@Pyro5.api.expose
class NaiveDocumentService:
    """Service documentaire naïf avec plusieurs failles de sécurité."""

    def __init__(self):
        self.docs = {"doc_a": "Doc A — contenu public", "doc_b": "Doc B — interne"}
        self.secret_key = "sk-1234567890abcdef"

    def get(self, key):
        """Retourne un document sans validation ni gestion d'erreur."""
        return self.docs[key]

    @Pyro5.api.expose
    def reset(self):
        """Méthode d'administration exposée par erreur."""
        self.docs = {}
        print(f"Reset effectué — clé secrète: {self.secret_key}")


def main():
    with Pyro5.api.Daemon() as daemon:
        ns = Pyro5.api.locate_ns()
        uri = daemon.register(NaiveDocumentService)
        ns.register(SERVICE_NAME, uri)
        print(f"NaiveDocumentService prêt (VULNÉRABLE) — URI: {uri}")
        daemon.requestLoop()


if __name__ == "__main__":
    main()
