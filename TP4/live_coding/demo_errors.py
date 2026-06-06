"""Démo 3 — Comparaison erreurs naïves vs défensives."""

import logging

import Pyro5.api

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)


class ServiceError(Exception):
    """Exception métier générique pour le client distant."""


@Pyro5.api.expose
class NaiveService:
    """Version naïve — fuite d'informations via exceptions brutes."""

    def get_data(self, key):
        data = self._load_from_db(key)
        return data

    def _load_from_db(self, key):
        raise FileNotFoundError("/data/docs/secret/internal.db — accès refusé")


@Pyro5.api.expose
class SecureService:
    """Version défensive — messages génériques, logs détaillés en interne."""

    _DATA = {"abc123": {"title": "Rapport", "value": 42}}

    def get_data(self, key: str) -> dict:
        if not isinstance(key, str) or not key.isalnum():
            logger.warning(f"Clé invalide reçue: {key!r}")
            raise ValueError("Paramètre invalide")

        try:
            return self._DATA[key]
        except KeyError:
            logger.info(f"Ressource non trouvée: {key}")
            raise KeyError("Ressource introuvable") from None
        except Exception as exc:
            logger.error(f"Erreur interne get_data({key!r}): {exc}", exc_info=True)
            raise RuntimeError("Erreur de service. Contactez l'administrateur.") from None


def main():
    with Pyro5.api.Daemon() as daemon:
        ns = Pyro5.api.locate_ns()
        naive_uri = daemon.register(NaiveService, "demo.naive")
        secure_uri = daemon.register(SecureService, "demo.secure")
        ns.register("demo.naive.service", naive_uri)
        ns.register("demo.secure.service", secure_uri)
        print("Services NaiveService et SecureService prêts.")
        daemon.requestLoop()


if __name__ == "__main__":
    main()
