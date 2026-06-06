#!/usr/bin/env python3
"""Démarre tous les micro-services du TP guidé."""

import sys
import threading
import time

from gateway import run_server as run_gateway
from services.auth import run_server as run_auth
from services.documents import run_server as run_documents
from services.search import run_server as run_search


def start_in_thread(target, name: str):
    thread = threading.Thread(target=target, name=name, daemon=True)
    thread.start()
    return thread


def main():
    print("=" * 50)
    print("  Système de Gestion Documentaire Distribué")
    print("  TP Guidé — Séance 6")
    print("=" * 50)

    start_in_thread(run_auth, "auth")
    start_in_thread(run_documents, "documents")
    start_in_thread(run_search, "search")
    time.sleep(0.5)
    start_in_thread(run_gateway, "gateway")
    time.sleep(0.3)

    print("\n✅ Tous les services sont démarrés.")
    print("   Gateway : http://127.0.0.1:8190")
    print("   Utilisateurs : editor/editorpass, admin/adminpass1, reader/readerpass")
    print("\n   python demo.py   → démo complète + scénarios S1/S2/S3")
    print("   python client.py → test client rapide")
    print("\nCtrl+C pour arrêter.\n")

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\nArrêt.")
        sys.exit(0)


if __name__ == "__main__":
    main()
