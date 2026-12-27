#!/bin/bash
# Alice cold start: model, bridge, browser.
exec python3 "$(cd "$(dirname "$0")" && pwd)/launch_alice.py" "$@"
