#!/usr/bin/env bash
# Helper pour lancer les scripts avec Pyro5 depuis vendor/
export PYTHONPATH="$(cd "$(dirname "$0")/vendor" && pwd):${PYTHONPATH:-}"
exec python3 "$@"
