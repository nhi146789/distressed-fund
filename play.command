#!/bin/bash
# The pixel office. Double-click this file.
cd "$(dirname "$0")" || exit 1
clear
echo "=============================================="
echo "  Distressed - the office"
echo "=============================================="
echo

fail() { echo; echo "$1"; echo; echo "Press any key to close."; read -n 1 -s; exit 1; }

command -v python3 >/dev/null 2>&1 || fail \
  "Python 3 is not installed. Get it from https://www.python.org/downloads/"

# The engine needs numpy and pandas, which live in the project's own environment.
# Use it if it is there; build it if it is not. Never fall back to the system Python,
# because that is the version that cannot import the engine.
if [ ! -d .venv ]; then
  echo "First run: setting up. This takes a couple of minutes."
  python3 -m venv .venv || fail "Could not create the environment."
  source .venv/bin/activate
  python -m pip install --quiet --upgrade pip >/dev/null 2>&1
  python -m pip install --quiet -r requirements.txt || fail \
    "Install failed. Check your internet connection."
else
  source .venv/bin/activate
fi

# Fail here, visibly, rather than leaving the browser to say it cannot connect.
python -c "import sys; sys.path.insert(0,'.'); import career.actions, situations.procedural" \
  2>/tmp/distressed_office_import.log || {
  echo "The engine would not load:"; echo; cat /tmp/distressed_office_import.log; 
  fail "Nothing was started."; }

PORT=8777
while lsof -ti tcp:$PORT >/dev/null 2>&1; do PORT=$((PORT+1)); done

# Wait for the port to actually answer before opening the browser. A fixed sleep is how
# you get "Safari cannot connect to the server" on a slow morning.
(
  for _ in $(seq 1 60); do
    if curl -s -o /dev/null "http://localhost:$PORT/api/state"; then
      open "http://localhost:$PORT"; exit 0
    fi
    sleep 0.5
  done
  echo "The server did not come up. Open http://localhost:$PORT yourself."
) &

echo "Opening at http://localhost:$PORT"
echo "To stop, press Control+C in this window."
echo
exec python web/server.py "$PORT" --reload
