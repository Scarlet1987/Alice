# Alice

A local-first character-chat app. You author the main character, the AI writes the supporting cast, and everything runs on your machine.

Free in beta ($25 one-time from v2.0), no cloud, no account. Your characters, worlds, and chats stay on your machine.

Web home: https://scarlet1987.github.io — the redesigned GitHub homepage, and the web home for this repo.

## Get Alice

**[Download Alice v1.1.0-beta — free beta (ZIP, 2.7 MB)](https://github.com/Scarlet1987/Alice/releases/download/v1.1.0-beta/Alice-v1.1.0-beta.zip)**

Windows or Linux. No account, no cloud; your characters and chats stay
on your machine. Alice needs Python 3. The first install fetches a model
that fits your graphics card, several GB, checksum-verified — after that,
Alice runs offline.

SHA256: `c641191f5885d9eb788bb3d8a98ec2737b8a3b40c4086d9b5685d349f08b8ab6`

Prefer the newest code instead? Click the green **Code** button above,
then **Download ZIP**.

1. Unzip the download.
2. Open the unzipped folder, then open the `workbench` folder inside it.
3. **Windows:** double-click `install-alice.bat`. When it finishes, double-click `launch-alice.bat`.
   **Linux:** run `./install-alice.sh`, then `~/alice-workbench/launch-alice.sh`.
4. Open http://127.0.0.1:8081 in your browser.

The installer asks where your models live, identifies your graphics
card, recommends a model that fits it, and fetches what is missing,
checksum-verified. Alice needs Python 3. Your saves and password file
are never overwritten by an install.

## Screenshots

Desktop home — model, reply length, and this computer.

![Alice desktop home](docs/screenshots/alice-desktop-home.png)

Mobile party selection.

![Alice mobile party selection](docs/screenshots/alice-mobile-party.png)

Mobile story — Speak, Act, Narrate.

![Alice mobile story](docs/screenshots/alice-mobile-story.png)

Desktop Gear Forge.

![Alice desktop Gear Forge](docs/screenshots/alice-desktop-gear-forge.png)

## Install with git instead

```bash
git clone https://github.com/Scarlet1987/Alice.git
cd Alice/workbench
./install-alice.sh --check   # gather + prep only, changes nothing
./install-alice.sh           # installs to ~/alice-workbench and fetches the rest
~/alice-workbench/launch-alice.sh
```

The installer fetches what is missing, checksum-verified: Ollama
(portable build), a starter model sized to your graphics card (AMD or
NVIDIA), the sd.cpp Vulkan image engine, and a starter image model.

## How Alice splits the work

New here? Start with [HOW-ALICE-SPLITS-THE-WORK.md](HOW-ALICE-SPLITS-THE-WORK.md) — a plain-language guide to how text, pictures, voices, and music are split between processor, graphics card, and memory, and how the "When last we left our heroes…" recap is capped. Feedback on that guide is welcome at this repo.

## Working previews

Open these HTML files in Firefox. The chat preview pane strips scripts, so jump buttons, collapsibles, and the Kardashev selector will look dead there — that is the pane, not the files.

- `previews/home-sketch-preview.html` — Home, the master template
- `previews/creator-from-notes-preview.html` — Creator, built from the notes structure

## What's in this repo

`workbench/` is Alice: the desktop and mobile HTML faces and the bridge
that serves them. The earlier Flutter app was archived on 2026-12-26
(move, not delete) and no longer lives in this tree.

## Feedback

File it at this repo, or on the Guide & Feedback page.

## Credits

Front Porch AI was created by linux4life1. Alice is an independent edition, and its updates are published from Scarlet1987's repository.

Scarlet1987 — design lead, Alice edition.
Hardware & drivers — Vulkan (RADV on AMD, NVIDIA's Vulkan driver on GeForce), the open stack Alice's engines run on; the RX 580 recipe proven by AI Visions Lab.

Follow the white rabbit.
