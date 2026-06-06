#!/usr/bin/env python3
"""Démarre le pipeline de sérialisation du TP guidé."""

import sys
import threading
import time

from gateway import run_server as run_gateway
from services.wire import run_server as run_wire


def start_in_thread(target, name: str):
    thread = threading.Thread(target=target, name=name, daemon=True)
    thread.start()
    return thread


def main():
    print("=" * 50)
    print("  Pipeline Sérialisation Distribué")
    print("  TP Guidé — Séance 7")
    print("=" * 50)

    start_in_thread(run_wire, "wire")
    time.sleep(0.4)
    start_in_thread(run_gateway, "gateway")
    time.sleep(0.3)

    print("\n✅ Services démarrés.")
    print("   Gateway : http://127.0.0.1:8190")
    print("   Wire    : http://127.0.0.1:8121")
    print("   Token   : Bearer secret-token-tp7")
    print("\n   python demo.py   → démo TP 7.1–7.4 + lab HMAC")
    print("   python client.py → test rapide")
    print("   python -m tests.test_models → tests validation")
    print("\nCtrl+C pour arrêter.\n")

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\nArrêt.")
        sys.exit(0)


if __name__ == "__main__":
    main()
