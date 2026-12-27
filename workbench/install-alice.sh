#!/bin/bash
# Alice install — one path: gather, prep, install, fetch.
exec python3 "$(cd "$(dirname "$0")" && pwd)/install_alice.py" "$@"
