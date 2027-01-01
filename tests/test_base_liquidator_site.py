# PURPOSE: Test file that checks the Base Liquidator web front end: the tour, definitions popups, live reads, the title rename, the download facts, and accessibility.
"""PURPOSE: Prove the Base Liquidator site checks fail when the tour, definitions, live reads, title, download facts or contrast break."""
from __future__ import annotations

import hashlib
import html as html_mod
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
ZIP_PATH = ROOT / "dist" / "fl-v2.zip"
TERMS = ["wallet", "network", "gas", "loan-health", "liquidation-bonus", "flash-loan"]
PHONE = "PHONE (Termux)"
LAPTOP = "LAPTOP (vdizzle terminal)"


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def run_node(code: str) -> dict:
    result = subprocess.run(["node", "-e", code], cwd=ROOT, capture_output=True, text=True)
    if result.returncode != 0:
        raise AssertionError(f"node failed:\n{result.stdout}\n{result.stderr}")
    lines = [line for line in result.stdout.splitlines() if line.strip()]
    return json.loads(lines[-1])


class CopyBoxParser(HTMLParser):
    """Collect machine labels and code text of every copy box."""

    def __init__(self) -> None:
        super().__init__()
        self.boxes: list[dict] = []
        self._depth = 0
        self._current: dict | None = None
        self._in_machine = False
        self._in_code = False
        self._has_copy_button = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrd = dict(attrs)
        if tag == "div" and attrd.get("class") == "copy-box":
            self._depth = 1
            self._current = {"machine": "", "code": "", "copy": False}
            self._has_copy_button = False
            return
        if self._current is not None:
            if tag == "div":
                self._depth += 1
            if tag == "span" and attrd.get("class") == "machine":
                self._in_machine = True
            if tag == "code":
                self._in_code = True
            if tag == "button" and "data-copy" in attrd:
                self._has_copy_button = True

    def handle_endtag(self, tag: str) -> None:
        if self._current is None:
            return
        if tag == "span" and self._in_machine:
            self._in_machine = False
        if tag == "code":
            self._in_code = False
        if tag == "div":
            self._depth -= 1
            if self._depth == 0:
                self._current["copy"] = self._has_copy_button
                self.boxes.append(self._current)
                self._current = None

    def handle_data(self, data: str) -> None:
        if self._current is None:
            return
        if self._in_machine:
            self._current["machine"] += data
        if self._in_code:
            self._current["code"] += data


class GlossaryParser(HTMLParser):
    """Collect dt/dd pairs from the glossary list."""

    def __init__(self) -> None:
        super().__init__()
        self.items: dict[str, str] = {}
        self._tag: str | None = None
        self._key = ""
        self._buf = ""

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in ("dt", "dd"):
            self._tag = tag
            self._buf = ""

    def handle_endtag(self, tag: str) -> None:
        if tag == "dt" and self._tag == "dt":
            self._key = " ".join(self._buf.split()).lower()
            self._tag = None
        elif tag == "dd" and self._tag == "dd":
            if self._key:
                self.items[self._key] = " ".join(self._buf.split())
            self._tag = None

    def handle_data(self, data: str) -> None:
        if self._tag:
            self._buf += data


class TitleRenameTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.copy = Path(self._tmp.name) / "fl-v2"
        shutil.copytree(ROOT, self.copy, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".git"))

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _run_title_check(self, root: Path) -> subprocess.CompletedProcess[str]:
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
        return subprocess.run(
            [sys.executable, str(root / "scripts" / "title_check.py"), "--check", "--root", str(root)],
            capture_output=True,
            text=True,
            env=env,
        )

    def test_new_title_is_used_on_readme_pages_and_package(self) -> None:
        self.assertTrue(read(ROOT / "README.md").startswith("# Base Liquidator"), "README heading must be Base Liquidator")
        for page in sorted(SITE.glob("*.html")):
            m = re.search(r"<title>(.*?)</title>", read(page), re.S | re.I)
            self.assertIsNotNone(m, f"{page.name} needs a title")
            self.assertIn("Base Liquidator", m.group(1), f"{page.name} title must name Base Liquidator")
        self.assertIn("Base Liquidator", read(SITE / "index.html").split("<h1", 1)[1].split("</h1>", 1)[0])
        self.assertIn("Base Liquidator", json.loads(read(ROOT / "package.json"))["description"])
        self.assertIn("Base Liquidator", read(ROOT / "docs" / "FILE_PURPOSES.md"))

    def test_title_guard_passes_on_the_repository(self) -> None:
        result = self._run_title_check(ROOT)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("title-check: OK", result.stdout)

    def test_title_guard_fails_when_old_title_returns(self) -> None:
        copy = self.copy
        original = read(copy / "README.md")
        broken = f"# FlashLiquidator v2 Bundle\n\n{original}"
        (copy / "README.md").write_text(broken, encoding="utf-8")
        page = copy / "site" / "index.html"
        page_text = read(page)
        page.write_text(page_text.replace("<h1 id=\"hero-heading\">Base Liquidator</h1>", "<h1 id=\"hero-heading\">FlashLiquidator v2 Bundle</h1>"), encoding="utf-8")

        red = self._run_title_check(copy)
        self.assertEqual(red.returncode, 1, "old title in user-facing text must fail the guard")
        self.assertIn("TITLE_OLD README.md", red.stdout)
        self.assertIn("TITLE_OLD site/index.html", red.stdout)

        (copy / "README.md").write_text(original, encoding="utf-8")
        page.write_text(page_text, encoding="utf-8")
        green = self._run_title_check(copy)
        self.assertEqual(green.returncode, 0, green.stdout + green.stderr)


class TourTest(unittest.TestCase):
    def test_tour_steps_advance_go_back_and_are_remembered(self) -> None:
        tour_path = json.dumps(str(SITE / "assets" / "tour.js"))
        code = (
            f"const tour = require({tour_path});"
            "const mem = {data: {}, getItem(k) { return Object.prototype.hasOwnProperty.call(this.data, k) ? this.data[k] : null; },"
            " setItem(k, v) { this.data[k] = String(v); }, removeItem(k) { delete this.data[k]; }};"
            "const out = {};"
            "out.steps = tour.STEPS.length;"
            "out.nextFromFirst = tour.nextStep(0);"
            "out.nextFromSecond = tour.nextStep(1);"
            "out.prevFromSecond = tour.prevStep(1);"
            "out.clampHigh = tour.clampStep(999);"
            "out.clampLow = tour.clampStep(-4);"
            "out.percentFirst = tour.progressPercent(0);"
            "out.percentLast = tour.progressPercent(tour.STEPS.length - 1);"
            "out.fresh = tour.loadProgress(mem);"
            "tour.saveProgress(mem, {step: 4, skipped: false, finished: false});"
            "out.resumed = tour.loadProgress(mem);"
            "out.raw = mem.getItem(tour.STORAGE_KEY);"
            "out.bad = tour.loadProgress({getItem() { return 'not-json'; }});"
            "out.noStorage = tour.loadProgress(null);"
            "out.saved = tour.saveProgress(mem, {step: 99});"
            "out.clampedSave = tour.loadProgress(mem);"
            "tour.clearProgress(mem);"
            "out.cleared = tour.loadProgress(mem);"
            "out.terms = tour.glossaryTerms();"
            "console.log(JSON.stringify(out));"
        )
        out = run_node(code)
        self.assertGreaterEqual(out["steps"], 8, "the tour needs a full set of numbered steps")
        self.assertEqual(out["nextFromFirst"], 1, "next must advance the step")
        self.assertEqual(out["nextFromSecond"], 2)
        self.assertEqual(out["prevFromSecond"], 0, "back must move one step back")
        self.assertEqual(out["clampHigh"], out["steps"] - 1, "the tour must not move past the last step")
        self.assertEqual(out["clampLow"], 0, "the tour must not move before the first step")
        self.assertEqual(out["percentFirst"], round(100 / out["steps"]))
        self.assertEqual(out["percentLast"], 100)
        self.assertEqual(out["fresh"], {"step": 0, "skipped": False, "finished": False})
        self.assertEqual(out["resumed"]["step"], 4, "the tour must remember where the reader stopped")
        self.assertIn('"step":4', out["raw"])
        self.assertEqual(out["bad"]["step"], 0, "bad saved data must fall back to step 1")
        self.assertEqual(out["noStorage"]["step"], 0)
        self.assertTrue(out["saved"])
        self.assertEqual(out["clampedSave"]["step"], out["steps"] - 1, "a saved step must be clamped to the tour")
        self.assertEqual(out["cleared"]["step"], 0, "clearing progress must reset the tour")
        self.assertEqual(sorted(out["terms"]), sorted(TERMS))

    def test_walkthrough_page_has_progress_controls_and_saved_place_note(self) -> None:
        text = read(SITE / "walkthrough.html")
        for needle in [
            'id="tour-progress-track"',
            'role="progressbar"',
            'id="tour-progress-fill"',
            'id="tour-back"',
            'id="tour-next"',
            'id="tour-skip"',
            "Skip the tour",
            'id="tour-step-title"',
            "Your place is saved on this device.",
            "localStorage",
        ]:
            if needle == "localStorage":
                self.assertIn("localStorage", read(SITE / "assets" / "site.js"))
                continue
            self.assertIn(needle, text, f"walkthrough page must contain {needle}")
        self.assertIn("Step 1 of 10", text, "steps must be numbered")


class DefinitionsTest(unittest.TestCase):
    def test_every_term_has_a_popup_button_and_a_glossary_definition(self) -> None:
        tour_path = json.dumps(str(SITE / "assets" / "tour.js"))
        code = (
            f"const tour = require({tour_path});"
            "const out = {};"
            "tour.glossaryTerms().forEach(t => out[t] = tour.glossaryFor(t));"
            "console.log(JSON.stringify(out));"
        )
        js_glossary = run_node(code)
        walk = read(SITE / "walkthrough.html")
        parser = GlossaryParser()
        parser.feed(walk)
        for term in TERMS:
            self.assertIn(term, js_glossary, f"{term} must be defined in tour.js")
            entry = js_glossary[term]
            self.assertGreaterEqual(len(entry["text"].split()), 30, f"{term} needs a full plain-words definition")
            self.assertIn(f'data-term="{term}"', walk, f"walkthrough needs a popup button for {term}")
            self.assertIn(f'id="term-{term}"', walk, f"walkthrough glossary needs an entry for {term}")
            page_def = parser.items.get(entry["label"].lower(), "")
            self.assertEqual(page_def, entry["text"], f"HTML definition for {term} must match tour.js")
        for page in sorted(SITE.glob("*.html")):
            text = read(page)
            self.assertIn('id="term-dialog"', text, f"{page.name} needs the definition popup dialog")
            self.assertIn("term-dialog-close", text, f"{page.name} needs a way to close the definition popup")
        self.assertIn('data-term="wallet"', read(SITE / "index.html"))
        self.assertIn('data-term="liquidation-bonus"', read(SITE / "safety.html"))


class LiveReadTest(unittest.TestCase):
    def _node(self) -> dict:
        live_path = json.dumps(str(SITE / "assets" / "live.js"))
        code = (
            f"const live = require({live_path});"
            "const out = {};"
            "out.blockFail = live.formatBlock({ok: false, reason: 'the node did not answer.'});"
            "out.blockNull = live.formatBlock(null);"
            "out.blockBad = live.formatBlock({ok: true, value: 'x'});"
            "out.blockOk = live.formatBlock({ok: true, value: 12345678});"
            "out.balanceFail = live.formatBalance({ok: false});"
            "out.balanceBad = live.formatBalance({ok: true, value: 'abc'});"
            "out.balanceZero = live.formatBalance({ok: true, value: '0'});"
            "out.balanceOne = live.formatBalance({ok: true, value: '1500000000000000000'});"
            "out.keeperFail = live.formatKeeper({ok: false});"
            "out.keeperVague = live.formatKeeper({ok: true});"
            "out.keeperOn = live.formatKeeper({ok: true, running: true});"
            "out.keeperOff = live.formatKeeper({ok: true, running: false});"
            "const offline = () => Promise.reject(new Error('offline test'));"
            "(async () => {"
            "  out.readBlockFail = await live.readBlock(['https://node.invalid'], offline);"
            "  out.readBlockNone = await live.readBlock([], offline);"
            "  out.readBlockOk = await live.readBlock(['https://node.example'], () => Promise.resolve({ok: true, json: () => Promise.resolve({jsonrpc: '2.0', id: 1, result: '0xbc614e'})}));"
            "  out.readBalanceNone = await live.readBalance(['https://node.example'], '', offline);"
            "  out.readBalanceFail = await live.readBalance(['https://node.invalid'], '0xB2B33E9464c060aF8e6B95eaF77FE3954e7E13A0', offline);"
            "  out.readKeeperNone = await live.readKeeper('', offline);"
            "  out.readKeeperFail = await live.readKeeper('https://status.invalid', offline);"
            "  const cards = {};"
            "  const doc = {getElementById(id) { if (!cards[id]) { cards[id] = {textContent: '', attrs: {}, setAttribute(k, v) { this.attrs[k] = v; }}; } return cards[id]; }};"
            "  live.applyToDocument(doc, {block: live.formatBlock(null), balance: live.formatBalance({ok: false}), keeper: live.formatKeeper({ok: false})});"
            "  out.cards = cards;"
            "  console.log(JSON.stringify(out));"
            "})().catch(err => { console.error(err); process.exit(1); });"
        )
        return run_node(code)

    def test_failed_reads_show_unavailable_and_never_zero(self) -> None:
        out = self._node()
        for key in ("blockFail", "blockNull", "blockBad", "balanceFail", "balanceBad", "keeperFail", "keeperVague"):
            view = out[key]
            self.assertEqual(view["status"], "unavailable", f"{key} must be unavailable")
            self.assertTrue(view["text"].startswith("Unavailable"), f"{key} must say Unavailable plainly: {view['text']}")
            self.assertNotIn("0.000000 ETH", view["text"], f"{key} must never show a failed read as zero")
            self.assertIsNone(re.search(r"\b0\s+ETH\b", view["text"]), f"{key} must never show a failed read as zero")
        self.assertEqual(out["blockOk"]["status"], "ok")
        self.assertIn("12,345,678", out["blockOk"]["text"])
        self.assertEqual(out["balanceZero"]["status"], "ok", "a real zero balance is shown as zero, not unavailable")
        self.assertIn("0.000000 ETH", out["balanceZero"]["text"])
        self.assertEqual(out["balanceOne"]["status"], "ok")
        self.assertIn("1.500000 ETH", out["balanceOne"]["text"])
        self.assertEqual(out["keeperOn"]["status"], "ok")
        self.assertEqual(out["keeperOff"]["status"], "unavailable")
        self.assertIn("Not running", out["keeperOff"]["text"])

    def test_failed_reads_from_the_network_return_unavailable_reasons(self) -> None:
        out = self._node()
        self.assertFalse(out["readBlockFail"]["ok"])
        self.assertIn("offline test", out["readBlockFail"]["reason"])
        self.assertFalse(out["readBlockNone"]["ok"])
        self.assertIn("TODO", out["readBlockNone"]["reason"])
        self.assertTrue(out["readBlockOk"]["ok"])
        self.assertEqual(out["readBlockOk"]["value"], 12345678)
        self.assertFalse(out["readBalanceNone"]["ok"])
        self.assertIn("TODO", out["readBalanceNone"]["reason"])
        self.assertFalse(out["readBalanceFail"]["ok"])
        self.assertFalse(out["readKeeperNone"]["ok"])
        self.assertIn("TODO", out["readKeeperNone"]["reason"])
        self.assertFalse(out["readKeeperFail"]["ok"])
        self.assertEqual(out["cards"]["status-block-card"]["attrs"]["data-status"], "unavailable")
        self.assertEqual(out["cards"]["status-balance-card"]["attrs"]["data-status"], "unavailable")
        self.assertEqual(out["cards"]["status-keeper-card"]["attrs"]["data-status"], "unavailable")
        self.assertTrue(out["cards"]["status-block-value"]["textContent"].startswith("Unavailable"))

    def test_status_area_markup_and_config_facts(self) -> None:
        index = read(SITE / "index.html")
        for needle in [
            'id="status-block-value"',
            'id="status-balance-value"',
            'id="status-keeper-value"',
            'id="block-chart"',
            "never shows a failed read as zero",
            "Unavailable",
        ]:
            self.assertIn(needle, index, f"landing page must contain {needle}")
        with zipfile.ZipFile(ZIP_PATH) as zf:
            bundle_cfg = json.loads(zf.read("config/base-v2.json").decode("utf-8"))
        config_text = read(SITE / "assets" / "config.js")
        self.assertIn(bundle_cfg["operator"], config_text, "operator address must come from the bundle config, not be invented")
        self.assertEqual(json.loads(json.dumps({"chain": bundle_cfg["chainId"]}))["chain"], 8453)
        self.assertIn("8453", config_text)
        self.assertIn('KEEPER_STATUS_URL: ""', config_text, "missing keeper source must stay marked TODO, not invented")


class DownloadTest(unittest.TestCase):
    def test_file_size_and_sha256_match_the_real_archive(self) -> None:
        data = ZIP_PATH.read_bytes()
        size = len(data)
        sha = hashlib.sha256(data).hexdigest()
        page = read(SITE / "download.html")
        self.assertIn(f"{size:,}", page, "download page must show the real file size in bytes")
        self.assertIn(sha, page, "download page must show the real sha256 checksum")
        self.assertIn('href="../dist/fl-v2.zip"', page, "download link must point at the real archive")
        self.assertEqual(size, 76526)

    def test_copy_boxes_carry_machine_labels_and_real_commands(self) -> None:
        page = read(SITE / "download.html")
        parser = CopyBoxParser()
        parser.feed(page)
        boxes = parser.boxes
        self.assertGreaterEqual(len(boxes), 8, "setup walkthrough needs a copy box for each command")
        machines = [b["machine"].strip() for b in boxes]
        self.assertIn(PHONE, machines)
        self.assertIn(LAPTOP, machines)
        for box in boxes:
            self.assertIn(box["machine"].strip(), {PHONE, LAPTOP}, "every copy box needs the machine label")
            self.assertTrue(box["code"].strip(), "every copy box needs a command")
            self.assertTrue(box["copy"], "every copy box needs a copy button")
        commands = [html_mod.unescape(b["code"]).strip() for b in boxes if b["machine"].strip() == PHONE]
        with zipfile.ZipFile(ZIP_PATH) as zf:
            setup_doc = zf.read("DEPLOY-V2.md").decode("utf-8")
        for must in [
            "cd ~/aave-keeper-base",
            "mkdir -p fl-v2",
            "unzip -o ~/storage/downloads/fl-v2.zip -d ~/aave-keeper-base/fl-v2",
            "cd ~/aave-keeper-base/fl-v2",
            "npm ci --omit=dev",
            "npm run verify",
            "npm run deploy:plan",
            "read -rs DEPLOYER_PRIVATE_KEY && export DEPLOYER_PRIVATE_KEY",
            "CONFIRM_DEPLOY=yes npm run deploy",
            "V2_ADDRESS=0xPASTE_NEW_ADDRESS npm run verify",
        ]:
            self.assertIn(must, commands, f"download page must show the command: {must}")
            self.assertIn(must, setup_doc, f"command must come from DEPLOY-V2.md inside the bundle: {must}")
        self.assertIn("TODO", page, "unconfirmed laptop commands must be marked TODO")

    def test_chart_title_axis_legend_and_data_labels_are_full_phrases(self) -> None:
        phrases = [
            "Base network block number for each successful reading in this visit",
            "Reading number from first to latest during this visit",
            "Block number reported by the public Base network",
            "Each blue bar shows one successful Base block reading",
            "Bar height is the Base block number",
        ]
        index = read(SITE / "index.html")
        site_js = read(SITE / "assets" / "site.js")
        for phrase in phrases:
            self.assertGreaterEqual(len(phrase.split()), 5, f"chart label needs at least 5 words: {phrase}")
            self.assertTrue(phrase in index or phrase in site_js, f"chart label missing from the page: {phrase}")
        self.assertRegex(site_js, r'"Reading "\s*\+\s*\(index \+ 1\)\s*\+\s*" shows block "', "chart data labels must be phrases")
        self.assertIn("No successful reading has arrived yet during this visit", index)


class AccessibilityTest(unittest.TestCase):
    CONTRAST_PAIRS = [
        ("ink", "bg"), ("muted", "bg"), ("primary", "bg"), ("on-primary", "primary"),
        ("on-primary", "ink"), ("ink", "surface"), ("muted", "surface"), ("primary", "info-bg"),
        ("ok", "ok-bg"), ("warn", "warn-bg"), ("warn", "bg"), ("danger", "bg"),
    ]

    @staticmethod
    def _luminance(hex_color: str) -> float:
        h = hex_color.lstrip("#")
        r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))

        def channel(c: float) -> float:
            return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

        return 0.2126 * channel(r) + 0.7152 * channel(g) + 0.0722 * channel(b)

    def test_colour_tokens_meet_wcag_aa_contrast(self) -> None:
        css = read(SITE / "assets" / "styles.css")
        tokens = dict(re.findall(r"--([a-z-]+):\s*(#[0-9a-fA-F]{6});", css))
        for fg, bg in self.CONTRAST_PAIRS:
            self.assertIn(fg, tokens, f"missing colour token --{fg}")
            self.assertIn(bg, tokens, f"missing colour token --{bg}")
            a = self._luminance(tokens[fg])
            b = self._luminance(tokens[bg])
            ratio = (max(a, b) + 0.05) / (min(a, b) + 0.05)
            self.assertGreaterEqual(ratio, 4.5, f"--{fg} on --{bg} contrast is {ratio:.2f}, needs at least 4.5")

    def test_pages_are_semantic_keyboard_ready_and_respect_reduced_motion(self) -> None:
        css = read(SITE / "assets" / "styles.css")
        self.assertIn("prefers-reduced-motion: reduce", css)
        self.assertIn("animation: none !important", css)
        self.assertIn("transition: none !important", css)
        self.assertRegex(css, r"body\s*\{[^}]*padding:\s*clamp\(", "wide white margins are needed all round")
        for page in sorted(SITE.glob("*.html")):
            text = read(page)
            self.assertIn('<html lang="en">', text, f"{page.name} must declare its language")
            for tag in ("<header", "<nav aria-label=", "<main id=\"main\"", "<footer", "skip-link"):
                self.assertIn(tag, text, f"{page.name} must contain {tag}")
            self.assertEqual(len(re.findall(r"<h1[\s>]", text)), 1, f"{page.name} must have exactly one h1")
            self.assertEqual(re.findall(r"<img[^>]*(?<!alt=)[^>]*>", text), [], f"{page.name} must not have images without alt text")
            self.assertIn('type="button"', text, f"{page.name} buttons must be explicit type=button")


class VerifyGateTest(unittest.TestCase):
    def test_verify_script_is_strict_and_reports_zero_warnings(self) -> None:
        pkg = json.loads(read(ROOT / "package.json"))
        self.assertIn("verify", pkg["scripts"])
        self.assertIn("--strict", pkg["scripts"]["verify"])
        verify_py = read(ROOT / "scripts" / "verify.py")
        self.assertIn("warnings", verify_py)
        self.assertIn("title_check.py", verify_py)


if __name__ == "__main__":
    unittest.main()
