"""Open a bounded number of visible ChatGPT conversations for an image brief."""

import argparse
import asyncio
import hashlib
import json
import os
import re
import sys
from pathlib import Path
from urllib.parse import urlsplit

from pro_model import model_picker, require_pro, selected_pro


CHAT = "https://chatgpt.com/"
MAX_TABS = 5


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


class Journal:
    def __init__(self, path):
        self.path = path
        self.entries = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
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
        scratch = self.path.with_suffix(self.path.suffix + ".tmp")
        scratch.write_text(json.dumps(self.entries, ensure_ascii=False, indent=2), encoding="utf-8")
        scratch.replace(self.path)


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
        await send.wait_for(state="visible", timeout=10000)
        if not await selected_pro(await model_picker(page)):
            raise ValueError("입력 중 모델이 바뀌었습니다. GPT-6 Pro 확인 전에는 전송하지 않습니다.")
        # Persist first: an interrupted browser click can still reach the server.
        journal.record(name, prompt, "check-chat-before-retry")
        await send.click(timeout=10000)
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


def unique_target(folder, suggested, taken):
    """folder/<original name>; ` (2)`, ` (3)` ... when that name exists or is being saved."""
    name = UNSAFE_NAME.sub("_", (suggested or "").replace("\\", "/").rsplit("/", 1)[-1]).strip(" .") or "download"
    stem, suffix = os.path.splitext(name)
    target, number = folder / name, 1
    while target.exists() or str(target).casefold() in taken:
        number += 1
        target = folder / f"{stem} ({number}){suffix}"
    taken.add(str(target).casefold())
    return target


async def set_manual_download_folder(context, folder):
    # Playwright keeps each download in its own temporary file and deletes it when the
    # context closes; redirecting Chromium's download folder over CDP raced with that and
    # lost finished files. Copy every user-clicked download out with save_as instead, from
    # every tab of the context, without overwriting an existing file.
    folder = Path(folder).resolve()
    folder.mkdir(parents=True, exist_ok=True)
    saves, taken = set(), set()

    async def keep(download, target):
        try:
            await download.save_as(target)
            print(f"다운로드 저장: {target}", flush=True)
        except Exception as exc:  # The browser can close before the copy finishes.
            print(f"다운로드 저장 실패: {target.name}: {exc}", file=sys.stderr, flush=True)
        finally:
            taken.discard(str(target).casefold())

    def on_download(download):
        # The name is reserved here, before any await, so two downloads never share it.
        task = asyncio.ensure_future(keep(download, unique_target(folder, download.suggested_filename, taken)))
        saves.add(task)
        task.add_done_callback(saves.discard)

    def watch(page):
        page.on("download", on_download)

    context.on("page", watch)
    for page in context.pages:
        watch(page)
    return saves


async def open_chats(args, prompts, journal_path):
    from playwright.async_api import Error as BrowserError, async_playwright

    # Chromium locks this private profile, including across simultaneous jobs.
    parent = Path(os.environ.get("LOCALAPPDATA") or Path.home() / ".local" / "share")
    profile = parent / "chatgpt-asset-chats" / "browser"
    async with async_playwright() as pw:
        context = await pw.chromium.launch_persistent_context(profile, headless=False)
        closed = asyncio.Event()
        context.on("close", lambda *_: closed.set())
        saves = set()
        try:
            folder = args.brief.parent / (args.brief.stem + "-images")
            saves = await set_manual_download_folder(context, folder)
            print(f"사용자가 다운로드한 이미지의 저장 위치: {folder.resolve()}", flush=True)
            journal = Journal(journal_path)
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
            if saves:  # Let copies that were already running finish or report before exit.
                await asyncio.gather(*list(saves), return_exceptions=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("brief", type=Path)
    parser.add_argument("--tabs", type=int, choices=range(1, MAX_TABS + 1), default=MAX_TABS)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--submit", action="store_true", help="첫 시안 요청을 전송합니다.")
    mode.add_argument("--check", action="store_true", help="브라우저와 상태 파일 없이 작업지를 검사합니다.")
    args = parser.parse_args()
    prompts = read_brief(args.brief)
    journal_path = args.brief.with_name(args.brief.name + ".chats.json")
    pending = list(Journal(journal_path).pending(prompts))
    print(f"영역 {len(prompts)}개 / 신규 {len(pending)}개 / 동시에 열 작업 탭 최대 {min(args.tabs, len(pending))}개", flush=True)
    if not args.check and pending:
        asyncio.run(open_chats(args, prompts, journal_path))


if __name__ == "__main__":
    try:
        main()
    except (OSError, KeyError, ValueError, ImportError) as error:
        sys.exit(str(error))
