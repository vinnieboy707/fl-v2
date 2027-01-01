# fl-v2

> **Purpose (plain words):** The public download for the FlashLiquidator v2 phone bundle. `dist/fl-v2.zip` (76 KB) holds the Solidity contracts, Hardhat tests, Base v2 config, and the deploy and verify scripts.
>
> **Status, verified 2026-12-31:** **NOT READY.** Only the archive is checked (`unzip -t` reports no errors, exit 0). No test suite was run: the bundle needs `npm ci` (Hardhat), a Base RPC address and a funded deploy key. No deployment was checked.
> **Needs:** unpack, `npm ci`, run the Hardhat tests, then Chenzo's key and decision to deploy. Kept out of the USB "works" folder.
> **USB page:** https://vinnieboy707.github.io/chronos-docs/usb/out/INDEX.html

## How to use (beginner)

1. Download `dist/fl-v2.zip` from this repository (open the file and choose Download).
2. Unzip it on the phone or computer. Inside, read `DEPLOY-V2.md` first. It lists the exact deploy and check steps.
3. This repository holds no key and no secret. You need your own wallet and approval to deploy.

Public download for the FlashLiquidator v2 phone bundle (zip only).

## Checks

- File purposes: `python3 scripts/file_purposes.py --check`
- AGENTS rules: `python3 scripts/agents_rules.py --check`
- Tests: `python3 -m unittest discover -s tests`

## Words

- Vocabulary: `docs/VOCABULARY.md`. It defines `complete`: the full check ran on the current code, exited 0, and showed every test passed, with strict lint, strict TypeScript and strict Python clean (where used). fl-v2 is **not complete** until that proof exists.
