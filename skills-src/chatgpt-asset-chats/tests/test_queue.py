import asyncio
import json
import sys
import tempfile
import unittest
from pathlib import Path

try:
    from playwright.async_api import async_playwright
except ImportError:  # CI does not install Playwright; these tests need a local Chromium.
    async_playwright = None

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from open_chats import Journal, dispatch, publish, read_brief, safe_name, set_manual_download_folder


class NameTest(unittest.TestCase):
    def test_original_name_then_numbered_without_overwrite(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)

            def part(data):
                path = folder / f".{data.decode()}.part"
                path.write_bytes(data)
                return path

            self.assertEqual(publish(part(b"a"), folder, "hero.png").name, "hero.png")
            self.assertEqual(publish(part(b"b"), folder, "hero.png").name, "hero (2).png")
            (folder / "map.png").write_bytes(b"theirs")  # Someone else's file is never replaced.
            self.assertEqual(publish(part(b"c"), folder, "map.png").name, "map (2).png")
            self.assertEqual([(folder / n).read_bytes() for n in ("hero.png", "hero (2).png", "map.png", "map (2).png")],
                             [b"a", b"b", b"theirs", b"c"])
            self.assertEqual(len(list(folder.iterdir())), 4)  # No temporary copy is left behind.

    def test_names_are_safe_on_windows(self):
        cases = {"..\\a/b:c?.png": "b_c_.png", " . ": "download", "report. ": "report", "NUL.png": "_NUL.png",
                 "con": "_con", "Lpt1.tar.gz": "_Lpt1.tar.gz", "COM¹.png": "_COM¹.png",
                 "nul .txt": "_nul .txt", "console.png": "console.png", "aux1.png": "aux1.png"}
        for suggested, expected in cases.items():
            with self.subTest(suggested=suggested):
                self.assertEqual(safe_name(suggested), expected)


class FakeDownload:
    def __init__(self, name, data, gate):
        self.suggested_filename, self.data, self.gate = name, data, gate

    async def save_as(self, path):
        await self.gate.wait()
        if self.data is None:
            raise RuntimeError("Target page, context or browser has been closed")
        Path(path).write_bytes(self.data)


class FakePage:
    def __init__(self):
        self.handlers = {}

    def on(self, event, handler):
        self.handlers[event] = handler


class FakeContext(FakePage):
    def __init__(self):
        super().__init__()
        self.pages = []

    def open(self):
        page = FakePage()
        self.handlers["page"](page)
        return page


class DrainTest(unittest.IsolatedAsyncioTestCase):
    """Copies cut off by closing the browser are named and fail the launcher (no browser needed)."""

    async def test_a_lost_copy_fails_the_run_and_names_the_file(self):
        with tempfile.TemporaryDirectory() as temp:
            ctx, first, later = FakeContext(), asyncio.Event(), asyncio.Event()
            downloads = await set_manual_download_folder(ctx, temp)
            page = ctx.open()
            page.handlers["download"](FakeDownload("hero.png", b"ok", first))
            page.handlers["download"](FakeDownload("NUL.png", None, first))  # The browser closed mid-copy.
            page.handlers["download"](FakeDownload("icon.png", b"x", first))
            loop = asyncio.get_running_loop()
            loop.call_later(.01, lambda: ctx.open().handlers["download"](
                FakeDownload("map.png", b"map", later)))  # Starts while the first copies drain.
            loop.call_later(.02, first.set)
            loop.call_later(.08, later.set)
            with self.assertRaises(SystemExit) as caught:  # Awaited directly, as open_chats() does.
                await downloads.finish()
            self.assertIn("_NUL.png", str(caught.exception.code))
            self.assertNotEqual(caught.exception.code, 0)
            self.assertEqual(sorted(p.name for p in Path(temp).iterdir()), ["hero.png", "icon.png", "map.png"])

    async def test_a_copy_cancelled_before_it_starts_is_named(self):
        with tempfile.TemporaryDirectory() as temp:
            ctx = FakeContext()
            downloads = await set_manual_download_folder(ctx, temp)
            ctx.open().handlers["download"](FakeDownload("hero.png", b"ok", asyncio.Event()))
            next(iter(downloads.saves)).cancel()
            with self.assertRaises(SystemExit) as caught:
                await downloads.finish()
            self.assertIn("hero.png", str(caught.exception.code))

    async def test_every_copy_saved_finishes_cleanly(self):
        with tempfile.TemporaryDirectory() as temp:
            ctx, gate = FakeContext(), asyncio.Event()
            downloads = await set_manual_download_folder(ctx, temp)
            ctx.open().handlers["download"](FakeDownload("hero.png", b"ok", gate))
            gate.set()
            self.assertIsNone(await downloads.finish())
            self.assertEqual((Path(temp) / "hero.png").read_bytes(), b"ok")


PICKER = '<button data-testid="model-switcher-dropdown-button">6 Pro</button>'
FORM = PICKER + """<textarea id="prompt-textarea"></textarea>
<button data-testid="send-button" onclick="window.sent.push(document.querySelector('textarea').value)">Send</button>
<script>window.sent = [];</script>"""


@unittest.skipUnless(async_playwright, "Playwright is not installed")
class QueueTest(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.pw = await async_playwright().start()
        self.addAsyncCleanup(self.pw.stop)
        self.browser = await self.pw.chromium.launch()
        self.addAsyncCleanup(self.browser.close)
        self.ctx = await self.browser.new_context()
        self.form = FORM
        # Every request, including the ChatGPT URL, is fulfilled in memory.
        await self.ctx.route("**/*", lambda route: route.fulfill(content_type="text/html; charset=utf-8", body=self.form))
        self.closed = asyncio.Event()
        self.state = self.root / "state.json"

    def prompts(self, count):
        path = self.root / "brief.json"
        areas = [{"name": str(i), "sample": f"Sample image {i}.", "finals": ["Night version"]} for i in range(count)]
        path.write_text(json.dumps({"style": "Watercolor", "areas": areas}), encoding="utf-8")
        return read_brief(path)

    async def wait_count(self, n):
        async with asyncio.timeout(12):
            while True:
                entries = Journal(self.state).entries.values()
                if sum(entry["status"] == "submit-clicked" for entry in entries) >= n:
                    return
                await asyncio.sleep(.02)

    async def test_five_then_two_and_resume(self):
        prompts = self.prompts(7)
        task = asyncio.create_task(dispatch(self.ctx, prompts, Journal(self.state), 5, True, self.closed))
        await self.wait_count(5)
        self.assertEqual(len(self.ctx.pages), 5)
        self.assertFalse(task.done())
        sent = [await page.evaluate("window.sent") for page in self.ctx.pages]
        self.assertEqual(sent, [[p] for p in list(prompts.values())[:5]])
        await self.ctx.pages[0].close()
        await self.wait_count(6)
        self.assertEqual(len(self.ctx.pages), 5)
        await self.ctx.pages[0].close()
        await asyncio.wait_for(task, 12)
        self.assertEqual(await self.ctx.pages[-1].evaluate("window.sent"), [prompts["6"]])
        self.assertEqual(len(self.ctx.pages), 5)
        self.assertEqual(list(Journal(self.state).pending(prompts)), [])
        await dispatch(self.ctx, prompts, Journal(self.state), 5, True, self.closed)
        self.assertEqual(len(self.ctx.pages), 5)

    async def test_single_draft(self):
        prompts = self.prompts(1)
        blank = await self.ctx.new_page()
        await dispatch(self.ctx, prompts, Journal(self.state), 5, False, self.closed)
        self.assertEqual(self.ctx.pages, [blank])
        self.assertEqual(await blank.evaluate("window.sent"), [])
        self.assertEqual(await blank.locator("textarea").input_value(), prompts["0"])
        self.assertEqual(Journal(self.state).entries["0"]["status"], "draft")

    async def test_login_stops_before_sending(self):
        self.form = '<button>로그인</button>' + FORM
        with self.assertRaisesRegex(ValueError, "로그인"):
            await dispatch(self.ctx, self.prompts(2), Journal(self.state), 5, True, self.closed)
        self.assertFalse(self.state.exists())
        self.assertEqual(len(self.ctx.pages), 1)
        self.assertEqual(await self.ctx.pages[0].evaluate("window.sent"), [])

    async def test_uncertain_click_is_not_retried(self):
        prompts = self.prompts(1)
        Journal(self.state).record("0", prompts["0"], "check-chat-before-retry")
        await dispatch(self.ctx, prompts, Journal(self.state), 5, True, self.closed)
        self.assertEqual(self.ctx.pages, [])

    async def test_selects_latest_six_pro(self):
        self.form = FORM.replace(PICKER, """
          <button id="pick" data-testid="model-picker" onclick="menu.hidden=false">High</button>
          <div id="menu" role="menu" hidden>
            <button onclick="this.hidden=true; target.hidden=false">Latest</button>
            <button id="target" hidden onclick="pick.textContent='6 Pro'; menu.hidden=true">6 Pro</button>
          </div>""")
        await dispatch(self.ctx, self.prompts(1), Journal(self.state), 5, True, self.closed)
        page = self.ctx.pages[0]
        self.assertEqual(await page.locator("#pick").inner_text(), "6 Pro")
        self.assertEqual(await page.evaluate("window.sent.length"), 1)

    async def test_older_pro_and_plan_badge_cannot_authorize_send(self):
        self.form = FORM.replace(PICKER, """
          <div>6 Pro</div><button data-testid="model-picker">GPT-5.6 Sol Pro</button>
          <div role="menu"><button>Pro</button></div>""")
        with self.assertRaisesRegex(ValueError, "GPT-6 Pro"):
            await dispatch(self.ctx, self.prompts(1), Journal(self.state), 5, True, self.closed)
        self.assertFalse(self.state.exists())
        self.assertEqual(await self.ctx.pages[0].evaluate("window.sent"), [])

    async def test_change_while_filling_blocks_send(self):
        self.form = FORM.replace('<textarea id=', """<textarea oninput="document.querySelector('[data-testid=model-switcher-dropdown-button]').textContent='High'" id=""")
        with self.assertRaisesRegex(ValueError, "모델이 바뀌었습니다"):
            await dispatch(self.ctx, self.prompts(1), Journal(self.state), 5, True, self.closed)
        self.assertEqual(await self.ctx.pages[0].evaluate("window.sent"), [])

    async def test_disabled_image_action_blocks_send(self):
        self.form = FORM + '<button disabled>Create image</button>'
        with self.assertRaisesRegex(ValueError, "비활성화"):
            await dispatch(self.ctx, self.prompts(1), Journal(self.state), 5, True, self.closed)
        self.assertEqual(await self.ctx.pages[0].evaluate("window.sent"), [])

    @staticmethod
    async def wait_file(path, data):
        # Close as soon as the file has its full size: that is when the CDP redirect lost it.
        async with asyncio.timeout(10):
            while not path.is_file() or path.stat().st_size != len(data):
                await asyncio.sleep(.005)

    async def test_user_clicked_file_survives_context_close(self):
        persistent = await self.pw.chromium.launch_persistent_context(self.root / "profile", headless=True)
        folder = self.root / "brief-images"
        try:
            await set_manual_download_folder(persistent, folder)
            page = persistent.pages[0]
            await page.set_content('<a download="asset.txt" href="data:text/plain,local-test">Save</a>')
            self.assertFalse((folder / "asset.txt").exists())
            await page.get_by_text("Save").click()
            await self.wait_file(folder / "asset.txt", b"local-test")
        finally:
            await persistent.close()
        # Closing deletes Playwright's own download copies; the user's file must stay.
        self.assertEqual((folder / "asset.txt").read_bytes(), b"local-test")

    async def test_download_from_a_later_tab_never_overwrites(self):
        persistent = await self.pw.chromium.launch_persistent_context(self.root / "profile", headless=True)
        folder = self.root / "brief-images"
        folder.mkdir()
        (folder / "asset.txt").write_bytes(b"approved earlier")
        try:
            await set_manual_download_folder(persistent, folder)
            page = await persistent.new_page()  # Opened afterwards, like a queued chat tab.
            await page.set_content('<a download="asset.txt" href="data:text/plain,local-test">Save</a>')
            await page.get_by_text("Save").click()
            await self.wait_file(folder / "asset (2).txt", b"local-test")
        finally:
            await persistent.close()
        self.assertEqual((folder / "asset.txt").read_bytes(), b"approved earlier")
        self.assertEqual((folder / "asset (2).txt").read_bytes(), b"local-test")
        self.assertEqual(sorted(p.name for p in folder.iterdir()), ["asset (2).txt", "asset.txt"])


if __name__ == "__main__":
    unittest.main()
