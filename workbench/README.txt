Alice workbench — fresh start 2026-12-15, hardened same day.

HOW TO START
- Click the Alice icon in the apps folder. It starts the model (Ollama),
  then the bridge, then opens Alice in the browser. Works from a cold stop.
- By hand: ~/alice-workbench/launch-alice.sh
- Desktop address: http://127.0.0.1:8081 (no password on this machine)
- Phone / tablet address (home Wi-Fi): http://<this-computer-LAN-address>:8081
  First visit asks the password once, then the device is remembered.

TWO FACES, ONE SERVER
- Phone and tablet (iPad, Android tablet) get the mobile face.
- Desktop gets the desktop face.
- The device decides, every time. The corner link ("Mobile face" /
  "Desktop face") overrides for that visit if you ever want the other one.
- Explicit doors also work: /desktop/ and /mobile/

WHAT LIVES WHERE
- key/          the design system — what everything looks like. Key first.
- face-desktop/ the desktop face (index, makers, chat, assets)
- face-mobile/  the mobile face (Alice.html, single file)
- bridge/       alice_bridge.py — one small server + device filter,
                hand-rails, logs (capped ~5 MB, one old log kept)
- journal/      empty for now — long-term memory goes here
- sheets/       empty for now — character sheets go here
- archive-notes/ dated backup tar of bridge + key + faces

THE ARCHIVE
- Everything from before the fresh start lives untouched in
  ~/archive/alice-2026-12-15/ — pull from it only what we choose,
  one piece at a time. Nothing there was deleted.

KNOWN GAPS (honest, not hidden)
- Picture drawing renders only when images are in play; page
  loads and previews never trigger a render.
- Mobile chat is wired to the bridge (2026-12-18): Send and Enter
  stream replies from the model, same as desktop chat.
- Journal and sheets are empty until we pull or build them.

HEALTH CHECK
- http://127.0.0.1:8081/api/health says plainly whether the bridge
  and the model are up. "degraded" means the model is down; clicking
  the Alice icon restarts what is missing.
