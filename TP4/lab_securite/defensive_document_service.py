"""Service défensif — version durcie du lab sécurité."""

import logging
import re
import time
from collections import deque

import Pyro5.api

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)

SERVICE_NAME = "lab.defensive.documents"
_VALID_TOKEN = "lab-secret-2024"
_DOC_ID_PATTERN = re.compile(r"^[a-zA-Z0-9_]{3,32}$")
_RATE_LIMIT = 50
_RATE_WINDOW = 60


class _SecureConfig:
    """Secrets hors de l'instance exposée."""

    API_KEY = "sk-1234567890abcdef"


@Pyro5.api.expose
class DefensiveDocumentService:
    """Service documentaire durci selon la checklist Remote Object Security Baseline."""

    def __init__(self):
        self._docs = {
            "doc_a": "Doc A — contenu public",
            "doc_b": "Doc B — interne",
        }
        self._call_timestamps: deque[float] = deque()

    def get(self, key: str, token: str) -> str:
        """Retourne un document après authentification et validation."""
        self._enforce_rate_limit()
        self._check_token(token)
        self._validate_key(key)

        try:
            return self._docs[key]
        except KeyError:
            logger.info(f"Document introuvable: {key}")
            raise KeyError("Document introuvable") from None
        except Exception as exc:
            logger.error(f"Erreur interne get({key!r}): {exc}", exc_info=True)
            raise RuntimeError("Erreur de service. Contactez l'administrateur.") from None

    def list_documents(self, token: str) -> list[str]:
        """Liste les identifiants disponibles."""
        self._enforce_rate_limit()
        self._check_token(token)
        logger.info("Appel list_documents()")
        return list(self._docs.keys())

    def _check_token(self, token: str) -> None:
        if not isinstance(token, str) or token != _VALID_TOKEN:
            logger.warning("Tentative d'accès avec token invalide")
            raise PermissionError("Accès refusé")

    def _validate_key(self, key) -> None:
        if not isinstance(key, str):
            logger.warning(f"Type invalide pour key: {type(key)} — {key!r}")
            raise TypeError("Paramètre invalide")
        if not _DOC_ID_PATTERN.match(key):
            logger.warning(f"Format key invalide: {key!r}")
            raise ValueError("Identifiant invalide")

    def _enforce_rate_limit(self) -> None:
        now = time.monotonic()
        while self._call_timestamps and now - self._call_timestamps[0] > _RATE_WINDOW:
            self._call_timestamps.popleft()
        if len(self._call_timestamps) >= _RATE_LIMIT:
            logger.warning("Rate limit dépassé")
            raise RuntimeError("Service temporairement indisponible.")
        self._call_timestamps.append(now)

    def _reset(self):
        """Administration — non exposée."""

    def _get_secret_config(self):
        """Accès config — jamais exposé."""
        return _SecureConfig.API_KEY


def main():
    with Pyro5.api.Daemon() as daemon:
        ns = Pyro5.api.locate_ns()
        uri = daemon.register(DefensiveDocumentService)
        ns.register(SERVICE_NAME, uri)
        print(f"DefensiveDocumentService prêt — URI: {uri}")
        daemon.requestLoop()


if __name__ == "__main__":
    main()
