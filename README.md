# Base Liquidator

> **Purpose (plain words):** The public download and web front end for Base Liquidator, a phone tool that watches loan positions on the Base network and can act when a loan becomes unsafe. `dist/fl-v2.zip` (76 KB) holds the Solidity contracts, Hardhat tests, Base v2 config, and the deploy and verify scripts.
>
> **Status, verified 2026-12-31:** **NOT READY.** Only the archive is checked (`unzip -t` reports no errors, exit 0). No test suite was run: the bundle needs `npm ci` (Hardhat), a Base RPC address and a funded deploy key. No deployment was checked. The web front end was added on 2027-01-01; its checks are listed below.
> **Needs:** unpack, `npm ci`, run the Hardhat tests, then Chenzo's key and decision to deploy. Kept out of the USB "works" folder.
> **USB page:** https://vinnieboy707.github.io/chronos-docs/usb/out/INDEX.html

## Web front end

The `site/` folder is the Base Liquidator web front end. It is plain HTML, CSS and JavaScript with no build step.

- Landing page: `site/index.html`. Plain words on what the tool does, the read-only live status area, and a Base block chart.
- Guided tour: `site/walkthrough.html`. Numbered steps, a progress bar, next and back, it remembers where the reader stopped, skippable, and plain-words definitions for every term.
- Download and setup: `site/download.html`. The file size, the sha256 checksum, and the exact setup commands, each in a copy box with the machine label `PHONE (Termux)` or `LAPTOP (vdizzle terminal)`.
- Risk and safety: `site/safety.html`. What the tool will never do, what needs Chenzo's key and decision, and the limits.

Serve it from the repository root:

```sh
python3 scripts/serve_site.py --port 8000
```

Then open `http://localhost:8000/site/index.html`.

## How to use (beginner)

1. Download `dist/fl-v2.zip` from this repository (open the file and choose Download).
2. Unzip it on the phone or computer. Inside, read `DEPLOY-V2.md` first. It lists the exact deploy and check steps.
3. This repository holds no key and no secret. You need your own wallet and approval to deploy.

Public download for the Base Liquidator phone tool (zip only).

## Checks

- File purposes: `python3 scripts/file_purposes.py --check`
- AGENTS rules: `python3 scripts/agents_rules.py --check`
- Title guard: `python3 scripts/title_check.py --check`
- Tests: `python3 -m unittest discover -s tests`
- All of the above in strict mode: `npm run verify` (zero failures, zero warnings)

## Words

- Vocabulary: `docs/VOCABULARY.md`. It defines `complete`: the full check ran on the current code, exited 0, and showed every test passed, with strict lint, strict TypeScript and strict Python clean (where used). The bundle is **not complete** until that proof exists.
