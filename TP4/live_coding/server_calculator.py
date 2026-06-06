"""Démo 1 — Publication d'un objet distant simple (CalculatorService)."""

import Pyro5.api


@Pyro5.api.expose
class CalculatorService:
    """Service de calcul exposé comme objet distant."""

    def add(self, a: float, b: float) -> float:
        if not (isinstance(a, (int, float)) and isinstance(b, (int, float))):
            raise ValueError("Les arguments doivent être des nombres")
        return a + b

    def subtract(self, a: float, b: float) -> float:
        if not (isinstance(a, (int, float)) and isinstance(b, (int, float))):
            raise ValueError("Les arguments doivent être des nombres")
        return a - b

    def _internal_reset(self):
        pass


def main():
    with Pyro5.api.Daemon() as daemon:
        ns = Pyro5.api.locate_ns()
        uri = daemon.register(CalculatorService)
        ns.register("example.calculator", uri)
        print(f"CalculatorService prêt. URI: {uri}")
        daemon.requestLoop()


if __name__ == "__main__":
    main()
