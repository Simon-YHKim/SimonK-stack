"""Verify the model in the Chat composer, without using account-plan labels."""

import re


PRO = re.compile(r"^(?:GPT[ -]?)?6\s*(?:Pro|프로)$", re.I)
FAMILY = re.compile(r"^GPT[ -]?6$", re.I)
LATEST = re.compile(r"^(?:Latest|최신(?: 모델)?)$", re.I)
EFFORT = re.compile(r"^(?:(?:GPT[ -]?)?\d+(?:\.\d+)?(?:\s+Sol)?\s*)?(?:Instant|Medium|High|Extra High|Thinking|Pro|보통|높음|매우 높음|즉시|생각 중|프로)?$", re.I)
MENU = '[role="menu"]:visible, [role="listbox"]:visible, [role="dialog"]:visible'


async def model_picker(page):
    known = page.locator(
        'button[data-testid="model-switcher-dropdown-button"]:visible, '
        'button[data-testid="model-picker"]:visible, button[data-testid="model-selector"]:visible'
    )
    if await known.count() == 1:
        return known
    controls = page.locator('form button[aria-haspopup]:visible, header button[aria-haspopup]:visible')
    candidates = []
    for button in await controls.all():
        label = " ".join((await button.inner_text()).split())
        if label and (PRO.fullmatch(label) or EFFORT.fullmatch(label)):
            candidates.append(button)
    if len(candidates) == 1:
        return candidates[0]
    raise ValueError("채팅 모델 선택기를 식별할 수 없습니다. GPT-6 Pro 확인 전 전송을 멈춥니다.")


async def selected_pro(picker):
    labels = [await picker.inner_text(), await picker.get_attribute("aria-label"),
              await picker.get_attribute("title")]
    for label in filter(None, labels):
        label = " ".join(label.split())
        label = re.sub(r"^(?:model selector, current model is|current model:|현재 모델:)\s*", "", label, flags=re.I)
        if PRO.fullmatch(label):
            return True
    return False


async def option(page, pattern):
    entry = page.locator(MENU).get_by_text(pattern).filter(visible=True)
    if await entry.count() == 1 and await entry.is_enabled():
        return entry
    return None


async def require_pro(page):
    picker = await model_picker(page)
    if await selected_pro(picker):
        return
    await picker.click(timeout=3500)
    choice = await option(page, PRO)
    if choice is None:
        family = await option(page, LATEST)
        gpt6_group = False
        if family is None:
            family = await option(page, FAMILY)
            gpt6_group = family is not None
        if family is not None:
            await family.click(timeout=3500)
            choice = await option(page, PRO)
            if choice is None and gpt6_group:
                choice = await option(page, re.compile(r"^(?:Pro|프로)$", re.I))
    if choice is None:
        raise ValueError("이 채팅에 GPT-6 Pro 선택지가 확인되지 않아 전송을 멈췄습니다.")
    await choice.click(timeout=3500)
    if not await selected_pro(await model_picker(page)):
        raise ValueError("선택 후에도 현재 모델을 GPT-6 Pro로 확인할 수 없어 전송을 멈췄습니다.")
