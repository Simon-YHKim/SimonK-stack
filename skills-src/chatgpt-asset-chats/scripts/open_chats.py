"""Open a bounded number of visible ChatGPT conversations for an image brief."""

import argparse
import asyncio
import contextlib
import hashlib
import json
import os
import re
import sys
import tempfile
from pathlib import Path
from urllib.parse import urlsplit

from pro_model import model_picker, require_pro, selected_pro


CHAT = "https://chatgpt.com/"
MAX_TABS = 5
# After a click, ChatGPT must show that it took the message: a new user turn or an emptied composer.
USER_TURN = '[data-message-author-role="user"]'
NOTICE = '[role="alert"]:visible, [role="status"]:visible, [data-message-author-role="assistant"]:visible'
LIMIT_NOTICE = re.compile(r"usage limit|limit reached|reached (?:the|your) (?:\w+ )?limit|too many requests"
                          r"|try again later|사용량 한도|한도에 도달|한도를 초과|잠시 후 다시", re.I)
ACCEPT_SECONDS = 15


def words(value):
    return isinstance(value, str) and bool(value.strip())


def read_brief(path):
    brief = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(brief, dict) or not isinstance(brief.get("style", ""), str):
        raise ValueError("작업지는 JSON 객체이고 style은 문자열이어야 합니다.")
    areas = brief.get("areas")
    if not isinstance(areas, list) or not areas:
        raise ValueError("areas에 영역을 한 개 이상 넣으세요.")
    prompts = {}
    for area in areas:
        if not isinstance(area, dict) or not all(words(area.get(k)) for k in ("name", "sample")):
            raise ValueError("영역마다 name과 sample이 필요합니다.")
        name = area["name"].strip()
        finals = area.get("finals", [])
        if name in prompts or not isinstance(finals, list) or not all(map(words, finals)):
            raise ValueError(f"{name}: 이름은 고유해야 하고 finals는 문자열 목록이어야 합니다.")
        lines = [f"에셋 영역: {name}", brief.get("style", "").strip(), area["sample"].strip(),
                 "지금은 대표 시안 이미지 한 장만 생성해 줘. 수정 의견은 이 채팅에서 줄게."]
        if finals:
            lines += ["내가 이 시안을 명시적으로 승인한 뒤 만들 최종 에셋:",
                      *(f"- {item.strip()}" for item in finals),
                      "승인 전에는 위 목록을 생성하지 말아 줘. 승인 후 같은 시안을 기준으로 각 변형을 별도 이미지로 만들어 줘."]
        prompts[name] = "\n".join(line for line in lines if line)
    return prompts


def write_atomic(path, data):
    """Replace path through a temporary file created exclusively beside it (O_EXCL, unique name), so a
    link planted at a predictable temporary name is never followed."""
    descriptor, scratch = tempfile.mkstemp(dir=path.parent, prefix="." + path.name + ".", suffix=".tmp")
    try:
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(data)
        os.replace(scratch, path)
    except BaseException:
        with contextlib.suppress(OSError):
            os.unlink(scratch)
        raise


class Journal:
    def __init__(self, path, must_exist=False):
        self.path, self.must_exist = path, must_exist
        self.load()

    def load(self):
        """Read the journal once. /vibe creates it before any tab opens; if it is gone, chats may exist."""
        try:
            self.entries = json.loads(self.path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            if self.must_exist:
                raise ValueError(f"작업 기록 {self.path.name}이 없습니다. 이미 연 채팅을 확인하기 전에는 "
                                 "열거나 보내지 않습니다.") from None
            self.entries = {}
        if not isinstance(self.entries, dict):
            raise ValueError("상태 파일 형식을 확인하세요.")

    def pending(self, prompts):
        for name, prompt in prompts.items():
            if name not in self.entries:
                yield name, prompt
            elif self.entries[name]["digest"] != self.digest(prompt):
                raise ValueError(f"{name}: 이미 연 작업지의 내용이 바뀌었습니다. 수정은 기존 채팅에서 이어가세요.")

    @staticmethod
    def digest(prompt):
        return hashlib.sha256(prompt.encode("utf-8")).hexdigest()

    def record(self, name, prompt, status):
        self.entries[name] = {"digest": self.digest(prompt), "status": status}
        write_atomic(self.path, json.dumps(self.entries, ensure_ascii=False, indent=2).encode("utf-8"))


async def limit_notice(page):
    return any(LIMIT_NOTICE.search(text) for text in await page.locator(NOTICE).all_inner_texts())


async def accepted(page, editor, turns_before):
    """ChatGPT took the message (a new user turn or an emptied composer) and shows no usage-limit notice."""
    loop = asyncio.get_running_loop()
    deadline = loop.time() + ACCEPT_SECONDS
    while True:
        if await limit_notice(page):
            return False
        text = await editor.evaluate("e => 'value' in e ? e.value : e.innerText")
        if await page.locator(USER_TURN).count() > turns_before or not text.strip():
            return not await limit_notice(page)
        if loop.time() >= deadline:
            return False
        await asyncio.sleep(.2)


async def prepare(page, name, prompt, journal, submit):
    await page.goto(CHAT, wait_until="domcontentloaded", timeout=45000)
    editor = page.locator("#prompt-textarea")
    print(f"{name}: 일반 ChatGPT를 엽니다. 로그인이 필요하면 이 창에서 직접 진행하세요.", flush=True)
    await editor.wait_for(state="visible", timeout=180000)
    url = urlsplit(page.url)
    if (url.scheme, url.hostname, url.path) != ("https", "chatgpt.com", "/"):
        raise ValueError("일반 ChatGPT의 새 채팅인지 확인하세요.")
    login = re.compile(r"^(log in|sign in|로그인)$", re.I)
    for role in ("button", "link"):
        if await page.get_by_role(role, name=login).first.is_visible():
            raise ValueError("로그인을 마친 뒤 런처를 다시 실행하세요.")
    if await page.locator('[aria-selected="true"],[aria-pressed="true"]').filter(
            has_text=re.compile(r"^(Work|작업)$", re.I)).count():
        raise ValueError("일반 ChatGPT 채팅을 선택한 뒤 다시 실행하세요.")
    await require_pro(page)
    image_tool = page.get_by_role("button", name=re.compile(r"^(create (an? )?images?|이미지 (만들기|생성))$", re.I))
    if await image_tool.count() == 1 and await image_tool.is_disabled():
        raise ValueError("현재 GPT-6 Pro 채팅에서 이미지 생성 도구가 비활성화되어 있습니다.")
    await editor.fill(prompt, timeout=10000)
    if submit:
        send = page.locator('[data-testid="send-button"]').or_(
            page.get_by_role("button", name=re.compile(r"^(send( prompt| message)?|보내기|메시지 보내기|프롬프트 보내기)$", re.I))
        ).first
        await send.click(trial=True, timeout=10000)  # Waits until it can be clicked, without clicking.
        turns = await page.locator(USER_TURN).count()
        # Checked again at the last browser step: only the journal write separates it from the click.
        if not await selected_pro(await model_picker(page)):
            raise ValueError("입력 중 모델이 바뀌었습니다. GPT-6 Pro 확인 전에는 전송하지 않습니다.")
        # Persist first: an interrupted browser click can still reach the server.
        journal.record(name, prompt, "check-chat-before-retry")
        await send.click(timeout=2000)
        if not await accepted(page, editor, turns):
            # The area stays check-chat-before-retry and nothing else is opened or sent.
            raise ValueError(f"{name}: 전송이 확인되지 않았거나 사용량 한도 안내가 보입니다. 이 채팅을 확인하세요. "
                             "다시 보내지 않고 다음 탭도 열지 않습니다.")
        status = "submit-clicked"
    else:
        status = "draft"
    journal.record(name, prompt, status)
    print(f"{name}: {status}", flush=True)


async def dispatch(context, prompts, journal, limit, submit, closed):
    changed = asyncio.Event()

    def watch(page):
        page.on("close", lambda *_: changed.set())
        changed.set()

    context.on("page", watch)
    context.on("close", lambda *_: changed.set())
    initial = list(context.pages)
    for page in initial:
        watch(page)
    spare = initial[0] if len(initial) == 1 and initial[0].url == "about:blank" else None
    for name, prompt in journal.pending(prompts):
        while not closed.is_set():
            if spare is not None and not spare.is_closed() and spare.url == "about:blank":
                page, spare = spare, None
                break
            if len(context.pages) < limit:
                page = await context.new_page()
                break
            changed.clear()
            await changed.wait()
        else:
            return
        await prepare(page, name, prompt, journal, submit)


UNSAFE_NAME = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
# Windows opens these names as devices whatever the extension: NUL.png is the null device.
RESERVED_NAME = re.compile(r"^(?:CON|PRN|AUX|NUL|CONIN\$|CONOUT\$|COM[0-9¹²³]|LPT[0-9¹²³])$", re.I)


def safe_name(suggested):
    """The download's own file name without folders, trailing dots or spaces, or a device name."""
    name = UNSAFE_NAME.sub("_", (suggested or "").replace("\\", "/").rsplit("/", 1)[-1]).strip(" .")
    if RESERVED_NAME.match(name.split(".", 1)[0].rstrip(" ")):
        name = "_" + name
    return name or "download"


def publish(part, folder, name):
    """Link a finished copy in as folder/<name>, else ` (2)`, ` (3)` ...: one atomic step that fails when the
    name exists, so an existing file is never replaced and an empty or partial file never appears."""
    stem, suffix = os.path.splitext(name)
    number = 1
    while True:
        target = folder / (name if number == 1 else f"{stem} ({number}){suffix}")
        try:
            os.link(part, target)
        except FileExistsError:
            number += 1
            continue
        except OSError:
            # No hard links on this volume (exFAT, FAT). On Windows a same-folder rename fails when the name
            # exists; elsewhere it would replace the file, so the error stands.
            if os.name != "nt":
                raise
            try:
                os.rename(part, target)
            except FileExistsError:
                number += 1
                continue
            return target
        with contextlib.suppress(OSError):
            os.unlink(part)
        return target


def checked_folder(folder):
    """The images folder itself, created if needed; refused when it is a link or junction to another place.
    Writes go to this path, never to a resolved one. Swapping the folder after this check needs write
    access to Simon's files, which the /vibe plan pin already treats as out of scope."""
    folder = Path(os.path.abspath(folder))
    folder.mkdir(parents=True, exist_ok=True)
    isjunction = getattr(os.path, "isjunction", lambda _: False)  # Python 3.12+; realpath catches it too.
    expected = os.path.join(os.path.realpath(folder.parent), folder.name)
    if (folder.is_symlink() or isjunction(folder)
            or os.path.normcase(os.path.realpath(folder)) != os.path.normcase(expected)):
        raise ValueError(f"이미지 폴더 {folder}가 링크로 다른 곳을 가리킵니다. 일반 폴더로 바꾼 뒤 다시 실행하세요.")
    return folder


class Downloads:
    """User-clicked downloads from every tab, copied out of Playwright's temporary files."""

    def __init__(self, folder):
        self.folder, self.saves, self.saved, self.failed = folder, set(), [], []

    async def keep(self, download, name):
        part = None
        try:
            descriptor, part = tempfile.mkstemp(dir=self.folder, prefix=".", suffix=".part")
            os.close(descriptor)  # Created exclusively under a unique name; save_as fills it.
            await download.save_as(part)
            target = publish(Path(part), self.folder, name)
        except (Exception, asyncio.CancelledError) as exc:  # The browser can close before the copy finishes.
            self.failed.append(name)
            if part is not None:
                with contextlib.suppress(OSError):
                    os.unlink(part)
            print(f"다운로드 저장 실패: {name}: {exc}", file=sys.stderr, flush=True)
            return
        self.saved.append(target)
        print(f"다운로드 저장: {target}", flush=True)

    def on_download(self, download):
        name = safe_name(download.suggested_filename)
        task = asyncio.ensure_future(self.keep(download, name))
        self.saves.add(task)

        def done(finished):
            self.saves.discard(finished)
            if finished.cancelled():  # Cancelled before the copy started.
                self.failed.append(name)
        task.add_done_callback(done)

    async def finish(self):
        """Wait for every copy, including ones that start meanwhile; fail the run if any was lost."""
        while self.saves:
            await asyncio.gather(*list(self.saves), return_exceptions=True)
            # Gathering finished copies need not yield; this lets their callbacks drop them (or name them).
            await asyncio.sleep(0)
        if self.failed:
            raise SystemExit("다운로드 저장 실패(ChatGPT에서 다시 내려받으세요): " + ", ".join(self.failed))


async def set_manual_download_folder(context, folder):
    # Playwright keeps each download in its own temporary file and deletes it when the
    # context closes; redirecting Chromium's download folder over CDP raced with that and
    # lost finished files. Copy every user-clicked download out with save_as instead, from
    # every tab of the context, without overwriting an existing file.
    downloads = Downloads(checked_folder(folder))

    def watch(page):
        page.on("download", downloads.on_download)

    context.on("page", watch)
    for page in context.pages:
        watch(page)
    return downloads


async def open_chats(args, prompts, journal):
    from playwright.async_api import Error as BrowserError, async_playwright

    folder = checked_folder(args.brief.parent / (args.brief.stem + "-images"))  # Before any browser opens.
    # Chromium locks this private profile, including across simultaneous jobs.
    parent = Path(os.environ.get("LOCALAPPDATA") or Path.home() / ".local" / "share")
    profile = parent / "chatgpt-asset-chats" / "browser"
    async with async_playwright() as pw:
        context = await pw.chromium.launch_persistent_context(profile, headless=False)
        # Read again now that this launcher holds the profile: another one may have sent while it waited.
        journal.load()
        if not any(True for _ in journal.pending(prompts)):
            print("다른 실행이 이미 모든 영역을 열었습니다.", flush=True)
            return
        closed = asyncio.Event()
        context.on("close", lambda *_: closed.set())
        downloads = None
        try:
            downloads = await set_manual_download_folder(context, folder)
            print(f"사용자가 다운로드한 이미지의 저장 위치: {folder}", flush=True)
            await dispatch(context, prompts, journal, args.tabs, args.submit, closed)
            if not closed.is_set():
                print("수정과 승인은 각 채팅에서 진행하세요. 창을 닫으면 종료합니다.", flush=True)
                await closed.wait()
        except (BrowserError, ValueError) as exc:
            if closed.is_set():
                return
            print(f"대기열 일시 정지: {exc}", file=sys.stderr, flush=True)
            print("현재 탭을 확인하세요. 브라우저를 닫으면 런처가 끝납니다.", flush=True)
            await closed.wait()
            raise SystemExit(1)
        finally:
            if downloads is not None:  # Copies finish or are named before the launcher exits.
                await downloads.finish()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("brief", type=Path)
    parser.add_argument("--tabs", type=int, choices=range(1, MAX_TABS + 1), default=MAX_TABS)
    parser.add_argument("--require-journal", action="store_true",
                        help="작업 기록 파일이 없으면 아무것도 열지 않습니다(/vibe가 씁니다).")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--submit", action="store_true", help="첫 시안 요청을 전송합니다.")
    mode.add_argument("--check", action="store_true", help="브라우저와 상태 파일 없이 작업지를 검사합니다.")
    args = parser.parse_args()
    prompts = read_brief(args.brief)
    # Read once: the queue works from this copy, so the journal is never re-read past this check.
    journal = Journal(args.brief.with_name(args.brief.name + ".chats.json"), must_exist=args.require_journal)
    pending = list(journal.pending(prompts))
    print(f"영역 {len(prompts)}개 / 신규 {len(pending)}개 / 동시에 열 작업 탭 최대 {min(args.tabs, len(pending))}개", flush=True)
    if not args.check and pending:
        asyncio.run(open_chats(args, prompts, journal))


if __name__ == "__main__":
    try:
        main()
    except (OSError, KeyError, ValueError, ImportError) as error:
        sys.exit(str(error))
