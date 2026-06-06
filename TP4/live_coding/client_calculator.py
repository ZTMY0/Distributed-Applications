"""Client pour CalculatorService — démo live coding."""

import Pyro5.api


def main():
    ns = Pyro5.api.locate_ns()
    uri = ns.lookup("example.calculator")

    with Pyro5.api.Proxy(uri) as calc:
        result_add = calc.add(10, 5)
        result_sub = calc.subtract(10, 3)
        print(f"10 + 5 = {result_add}")
        print(f"10 - 3 = {result_sub}")


if __name__ == "__main__":
    main()
