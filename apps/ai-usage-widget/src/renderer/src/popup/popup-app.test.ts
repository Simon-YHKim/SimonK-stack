import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { en } from '../../../shared/i18n/en';
import type { AppStateSnapshot, LoginEvent } from '../../../shared/types';
import { FakeApi, NOW, account, appState, flush, quotaWindow, usage, type AppStateOverrides } from '../testing/fixtures';
import { fromLocalDateTimeValue, toLocalDateTimeValue } from './grok-bot-card';
import { isValidPaste } from './login-panel';
import { PopupApp } from './popup-app';
import { PREVIEW_THROTTLE_MS, RANGE_COMMIT_DELAY_MS } from './settings-tab';

describe('isValidPaste', () => {
  it('requires one non-empty line within the IPC limit', () => {
    expect(isValidPaste(' abc#def ')).toBe(true);
    expect(isValidPaste('   ')).toBe(false);
    expect(isValidPaste('a\nb')).toBe(false);
    expect(isValidPaste('a\rb')).toBe(false);
    expect(isValidPaste('x'.repeat(4097))).toBe(false);
  });
});

function setup(state: AppStateSnapshot, api = new FakeApi()) {
  const root = document.createElement('div');
  document.body.replaceChildren(root);
  const app = new PopupApp({ api, root, now: () => NOW, navigatorLanguage: 'en-US' });
  app.update(state);
  return { api, root, app };
}

function loginEvent(api: FakeApi, accountId: string, sessionId: string, event: LoginEvent): void {
  api.emit('login:event', { accountId, sessionId, at: NOW, event });
}

function typeInto(input: HTMLInputElement, value: string): void {
  input.value = value;
  input.dispatchEvent(new Event('input', { bubbles: true }));
}

function submit(form: HTMLFormElement): void {
  form.dispatchEvent(new Event('submit', { bubbles: true, cancelable: true }));
}

describe('PopupApp shell', () => {
  it('Esc hides the popup', () => {
    const { api } = setup(appState());
    document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true }));
    expect(api.callsTo('window:hide-popup').length).toBeGreaterThan(0);
  });

  it('popup:show from main selects the requested tab; null keeps the current one', () => {
    const { api, app } = setup(appState({ accounts: [account({ id: 'a1' })] }));
    api.emit('popup:show', { tab: 'accounts' });
    expect(app.getActiveTab()).toBe('accounts');
    api.emit('popup:show', { tab: null });
    expect(app.getActiveTab()).toBe('accounts');
  });

  it('every popup:show replays the entry animation and refreshes a visible accounts tab (P-01)', () => {
    const api = new FakeApi().reply('claude-bridge:status', () => ({
      ok: true,
      value: { installed: false, wrapsExistingCommand: false, targetAccountId: null, lastDataAt: null },
    }));
    const { app } = setup(appState({ accounts: [account({ id: 'a1' })] }), api);
    expect(app.popupRoot.classList.contains('is-entering')).toBe(false);
    api.emit('popup:show', { tab: 'accounts' });
    expect(app.popupRoot.classList.contains('is-entering')).toBe(true);
    expect(api.callsTo('claude-bridge:status')).toHaveLength(1);
    api.emit('popup:show', { tab: null });
    expect(app.getActiveTab()).toBe('accounts');
    expect(api.callsTo('claude-bridge:status')).toHaveLength(2);
  });

  it('popup:show without a tab opens the accounts tab while there are no accounts', () => {
    const { api, app } = setup(appState());
    api.emit('popup:show', { tab: null });
    expect(app.getActiveTab()).toBe('accounts');
    api.emit('popup:show', { tab: 'settings' });
    expect(app.getActiveTab()).toBe('settings');
  });

  it('tabs follow the ARIA tab pattern with arrow keys', () => {
    const { app } = setup(appState());
    expect(app.tabs.usage.getAttribute('aria-selected')).toBe('true');
    app.tabs.usage.dispatchEvent(new KeyboardEvent('keydown', { key: 'ArrowRight', bubbles: true }));
    expect(app.getActiveTab()).toBe('accounts');
    expect(app.tabs.accounts.getAttribute('aria-selected')).toBe('true');
    expect(app.panels.accounts.hidden).toBe(false);
    expect(app.panels.usage.hidden).toBe(true);
    app.tabs.accounts.dispatchEvent(new KeyboardEvent('keydown', { key: 'End', bubbles: true }));
    expect(app.getActiveTab()).toBe('settings');
    app.tabs.settings.dispatchEvent(new KeyboardEvent('keydown', { key: 'ArrowRight', bubbles: true }));
    expect(app.getActiveTab()).toBe('usage');
  });

  it('settings tab states when model alerts were last checked and names sources that could not be read', () => {
    const { root, app } = setup(appState());
    const status = root.querySelector('.model-news-status') as HTMLElement;
    expect(status.textContent).toBe(en.modelNewsNever);
    app.update(appState({ modelNewsHealth: { checkedAt: NOW, sources: 8, failing: [] } }));
    expect(status.textContent).toContain('all 8 official sources read');
    expect(status.classList.contains('is-warning')).toBe(false);
    app.update(appState({ modelNewsHealth: { checkedAt: NOW, sources: 8, failing: [
      { provider: 'antigravity', kind: 'catalog', since: NOW, count: 3 },
      { provider: 'codex', kind: 'news', since: NOW, count: 1 },
    ] } }));
    expect(status.textContent).toContain('could not read: Antigravity model list, Codex announcements');
    expect(status.classList.contains('is-warning')).toBe(true);
  });

  it('header badge counts enabled accounts; locale follows explicit language', () => {
    const state = appState({
      accounts: [account({ id: 'a1' }), account({ id: 'a2', enabled: false })],
      settings: { language: 'ko' },
    });
    const { root } = setup(state);
    expect(root.querySelector('.popup-title-badge')?.textContent).toBe('활성 계정 1개');
    expect(document.documentElement.lang).toBe('ko');
  });
});

/** Grok Bot belongs to the Grok accounts (DECISIONS 26.12.20): its card needs one on the list. */
function grokState(overrides: AppStateOverrides = {}): AppStateSnapshot {
  return appState({ accounts: [account({ id: 'g1', provider: 'grok', label: 'Grok' })],
    usage: [usage('g1', { provider: 'grok', source: 'grok-acp' })], ...overrides });
}

describe('Usage tab', () => {
  it('shows no Grok Bot card without a Grok account, whatever the Bot lookup or a manual record says (26.12.20)', () => {
    const failing = { state: 'error' as const, usedPercent: null, resetsAt: null, measuredAt: NOW };
    const { root, app } = setup(appState({ accounts: [account({ id: 'a1' })], usage: [usage('a1')], grokBotAuto: failing,
      settings: { grokBotUsedPercent: 68, grokBotRecordedAt: NOW } }));
    expect(root.querySelector('.grok-bot-card')).toBeNull();
    expect(root.querySelectorAll('.usage-list > *')).toHaveLength(1);
    // A switched-off Grok account does not bring the card back.
    app.update(appState({ accounts: [account({ id: 'a1' }), account({ id: 'g1', provider: 'grok', enabled: false, order: 1 })],
      usage: [usage('a1')], grokBotAuto: failing }));
    expect(root.querySelector('.grok-bot-card')).toBeNull();
    // Nothing on the list at all: the empty hint, not a lone Bot card.
    app.update(appState({ grokBotAuto: failing }));
    expect(root.querySelector('.grok-bot-card')).toBeNull();
    expect(root.querySelector('.usage-empty')?.textContent).toContain(en.noActiveAccounts);
  });

  it('records the separate Grok Bot weekly meter as manual data and opens the official account page', async () => {
    const { root, api, app } = setup(grokState());
    const card = root.querySelector('.grok-bot-card') as HTMLElement;
    expect(card.textContent).toContain('SuperGrok Heavy');
    expect(card.textContent).toContain('automatic weekly usage');
    expect(card.textContent).toContain('No usage entered');
    // Where the meter is read (grok.com and the app) and why the Grok card cannot fill it.
    expect(card.textContent).toContain('Weekly Grok Bot Limit');
    expect(card.textContent).toContain('not in the Grok CLI response');
    typeInto(app.usage.grokBot.input, '68');
    app.usage.grokBot.saveButton.click();
    await flush();
    // Only touched fields are sent.
    expect(api.callsTo('settings:update')).toEqual([{ patch: { grokBotUsedPercent: 68 } }]);
    const guide = card.querySelector('.grok-bot-guide-box') as HTMLElement;
    expect(guide.parentElement).toBe(card);
    app.update(grokState({ settings: { grokBotUsedPercent: 68, grokBotRecordedAt: NOW } }));
    expect(card.textContent).toContain('68% used');
    expect(card.textContent).toContain('32% left');
    // With a current reading the where-to-read guide folds into the collapsed section.
    expect(guide.closest('.grok-bot-more')).not.toBeNull();
    app.usage.grokBot.openGrokButton.click();
    app.usage.grokBot.openCursorButton.click();
    expect(api.callsTo('shell:open-external')).toEqual([{ kind: 'link', key: 'grok-usage' }, { kind: 'link', key: 'grok-bot-usage' }]);
  });

  it('records the exact Grok Bot reset time and on-demand amounts and shows them back', async () => {
    vi.useFakeTimers({ toFake: ['Date'] });
    vi.setSystemTime(NOW);
    try {
      const { root, api, app } = setup(grokState());
      const bot = app.usage.grokBot;
      typeInto(bot.input, '100');
      const resetAt = NOW + (2 * 24 + 5) * 3_600_000;
      typeInto(bot.resetInput, toLocalDateTimeValue(resetAt));
      typeInto(bot.spentInput, '12.3');
      typeInto(bot.limitInput, '$50');
      bot.saveButton.click();
      await flush();
      expect(api.callsTo('settings:update')).toContainEqual({
        patch: { grokBotUsedPercent: 100, grokBotResetAt: resetAt, grokBotOnDemandSpentCents: 1230, grokBotOnDemandLimitCents: 5000 },
      });
      app.update(grokState({ settings: {
        grokBotUsedPercent: 100, grokBotRecordedAt: NOW, grokBotResetAt: resetAt,
        grokBotOnDemandSpentCents: 1230, grokBotOnDemandLimitCents: 5000,
      } }));
      const card = root.querySelector('.grok-bot-card') as HTMLElement;
      expect(card.querySelector('.grok-bot-reset')?.textContent).toBe('Resets in 2d 5h');
      expect(card.querySelector('.grok-bot-ondemand')?.textContent).toBe('On-demand $12.30 / monthly limit $50.00 · billed by Cursor');
      expect(card.querySelector('.grok-bot-spill')?.textContent).toBe(en.grokBotSpillOnDemand);
      expect(bot.spentInput.value).toBe('12.30');
      expect(bot.resetInput.value).toBe(toLocalDateTimeValue(resetAt));

      // The app's on-demand limit "none" (0): the week stops at the limit instead of billing.
      app.update(grokState({ settings: { grokBotUsedPercent: 100, grokBotRecordedAt: NOW, grokBotOnDemandLimitCents: 0 } }));
      expect(card.querySelector('.grok-bot-spill')?.textContent).toBe(en.grokBotSpillStop);
      expect(card.querySelector('.grok-bot-ondemand')?.textContent).toBe('On-demand monthly limit none (off)');
    } finally {
      vi.useRealTimers();
    }
  });

  it('reads the reset field as local wall-clock time and rejects impossible dates', () => {
    const at = fromLocalDateTimeValue('2026-10-03T08:11');
    expect(at).toBe(new Date(2026, 9, 3, 8, 11).getTime());
    expect(toLocalDateTimeValue(at!)).toBe('2026-10-03T08:11');
    expect(fromLocalDateTimeValue('2026-02-30T08:00')).toBeUndefined();
    expect(fromLocalDateTimeValue('2026-10-03 08:11')).toBeUndefined();
    expect(fromLocalDateTimeValue('')).toBeUndefined();
  });

  it('stops showing a Grok Bot percentage once the entered weekly reset has passed, without prefilling it for re-saving', async () => {
    const { root, api, app } = setup(grokState({ settings: {
      grokBotUsedPercent: 90, grokBotRecordedAt: NOW - 3 * 3_600_000, grokBotResetAt: NOW - 3_600_000, grokBotOnDemandSpentCents: 700,
    } }));
    const card = root.querySelector('.grok-bot-card') as HTMLElement;
    expect(card.dataset.state).toBe('reset');
    expect(card.querySelector('.grok-bot-used')?.textContent).toBe('—');
    expect(card.textContent).toContain('Weekly reset passed');
    expect((card.querySelector('.grok-bot-reset') as HTMLElement).hidden).toBe(true);
    // Last week's spend aged out with its percentage.
    expect((card.querySelector('.grok-bot-ondemand') as HTMLElement).hidden).toBe(true);
    // The old value is a hint only; one click on Record cannot turn it into a new reading.
    const bot = app.usage.grokBot;
    expect(bot.input.value).toBe('');
    expect(bot.input.getAttribute('placeholder')).toBe('last: 90%');
    bot.saveButton.click();
    await flush();
    expect(api.callsTo('settings:update')).toHaveLength(0);
    expect(app.statusEl.textContent).toBe(en.grokBotInvalid);
  });

  it('saves only the edited optional field and never re-sends the prefilled percentage', async () => {
    const { api, app } = setup(grokState({ settings: { grokBotUsedPercent: 67, grokBotRecordedAt: NOW - 30 * 3_600_000 } }));
    const bot = app.usage.grokBot;
    expect(bot.input.value).toBe('67');
    bot.saveButton.click();
    await flush();
    expect(app.statusEl.textContent).toBe(en.grokBotNoChange);
    typeInto(bot.limitInput, '0');
    bot.saveButton.click();
    await flush();
    // The stale 67% keeps its old recording time: main only re-stamps a sent percentage.
    expect(api.callsTo('settings:update')).toEqual([{ patch: { grokBotOnDemandLimitCents: 0 } }]);
  });

  it('opens the collapsed section and flags the field when a hidden field is invalid', async () => {
    const { app } = setup(grokState());
    const bot = app.usage.grokBot;
    typeInto(bot.input, '40');
    typeInto(bot.spentInput, '1.234');
    expect(bot.more.open).toBe(false);
    bot.saveButton.click();
    await flush();
    expect(bot.more.open).toBe(true);
    expect(bot.spentInput.getAttribute('aria-invalid')).toBe('true');
    expect(document.activeElement).toBe(bot.spentInput);
    typeInto(bot.spentInput, '1.23');
    expect(bot.spentInput.hasAttribute('aria-invalid')).toBe(false);
  });

  it('rejects a past or too-distant reset time or an unreadable amount without saving', async () => {
    const { api, app } = setup(grokState());
    const bot = app.usage.grokBot;
    typeInto(bot.input, '40');
    typeInto(bot.resetInput, toLocalDateTimeValue(Date.now() - 3_600_000));
    bot.saveButton.click();
    await flush();
    expect(app.statusEl.textContent).toBe(en.grokBotInvalidReset);
    typeInto(bot.resetInput, toLocalDateTimeValue(Date.now() + 9 * 24 * 3_600_000));
    bot.saveButton.click();
    await flush();
    expect(app.statusEl.textContent).toBe(en.grokBotInvalidReset);
    typeInto(bot.resetInput, '');
    typeInto(bot.spentInput, '1.234');
    bot.saveButton.click();
    await flush();
    expect(app.statusEl.textContent).toBe(en.grokBotInvalidMoney);
    expect(api.callsTo('settings:update')).toHaveLength(0);
  });

  it('shows automatically fetched Grok Bot weekly usage and reset time', () => {
    const { root } = setup(grokState({ grokBotAuto: { state: 'ok', usedPercent: 41, resetsAt: NOW + 2 * 86_400_000,
      measuredAt: NOW, plan: 'SuperGrok Heavy' } }));
    const card = root.querySelector('.grok-bot-card') as HTMLElement;
    expect(card.textContent).toContain('41% used');
    expect(card.textContent).toContain('59% left');
    expect(card.textContent).toContain('Unofficial auto');
    expect(card.textContent).toContain('2d 0h');
  });

  it('groups the separate Grok Bot meter inside the Grok popup card', () => {
    const grok = account({ id: 'g1', provider: 'grok', label: 'Grok' });
    const auto = { state: 'ok' as const, usedPercent: 41, resetsAt: NOW + 2 * 86_400_000, measuredAt: NOW };
    const { root, app } = setup(appState({ accounts: [grok], usage: [usage('g1', { provider: 'grok', source: 'grok-acp' })],
      grokBotAuto: auto }));
    const list = root.querySelector('.usage-list') as HTMLElement;
    expect(list.children).toHaveLength(1);
    expect(list.querySelector('[data-account-id="g1"] .grok-bot-card')?.textContent).toContain('41% used');
    expect(list.querySelector('.grok-bot-card')?.classList.contains('card')).toBe(false);
    // The Grok account was deleted: its Bot card goes with it.
    app.update(appState({ grokBotAuto: auto }));
    expect(list.querySelector('.grok-bot-card')).toBeNull();
    expect(list.querySelector('[data-account-id="g1"]')).toBeNull();
  });

  it('puts a unified Bot note on its Grok card and the manual Bot card on the other, separate account', () => {
    const pool = NOW + 5 * 86_400_000;
    const superGrok = account({ id: 'g1', provider: 'grok', label: 'SuperGrok', order: 0 });
    const heavy = account({ id: 'g2', provider: 'grok', label: 'Heavy', order: 1 });
    const { root } = setup(appState({ accounts: [superGrok, heavy], usage: [
      usage('g1', { provider: 'grok', source: 'grok-acp', windows: [{ kind: 'weekly', usedPercent: 37, resetsAt: NOW + 86_400_000, windowMinutes: 10_080 }] }),
      usage('g2', { provider: 'grok', source: 'grok-acp', windows: [{ kind: 'weekly', usedPercent: 100, resetsAt: pool, windowMinutes: 10_080 }],
        extraUsage: { prepaidCents: 4638 } }),
    ], grokBotAuto: { state: 'ok', usedPercent: 100, resetsAt: pool, measuredAt: NOW, unified: true } }));
    const heavyCard = root.querySelector('[data-account-id="g2"]') as HTMLElement;
    const superCard = root.querySelector('[data-account-id="g1"]') as HTMLElement;
    expect(heavyCard.querySelector('.grok-unified-note')?.textContent).toBe(en.grokUnifiedNote);
    expect(heavyCard.querySelector('.grok-bot-card')).toBeNull();
    expect(heavyCard.querySelector('.extra-usage-row')?.textContent).toContain('Purchased credits $46.38 left');
    const botCard = superCard.querySelector('.grok-bot-card') as HTMLElement;
    expect(botCard).not.toBeNull();
    // The unified account's automatic number never lands on the separate account's card.
    expect(botCard.textContent).not.toContain('Unofficial auto');
    expect(superCard.textContent).toContain(en.grokBotOtherAccount);
  });

  it('offers one Codex reset only for a fresh measured count and routes use through main', async () => {
    const api = new FakeApi().reply('usage:redeem-reset-credit', () => ({ ok: true, value: 'cancelled' }));
    const state = appState({ accounts: [account({ id: 'a1', provider: 'codex' })],
      usage: [usage('a1', { resetCreditsAvailable: 2 })] });
    const { root, app } = setup(state, api);
    expect(root.querySelector('.reset-credit-row')?.textContent).toContain('2 Codex banked resets');
    (root.querySelector('.reset-credit-button') as HTMLButtonElement).click();
    await flush();
    expect(api.callsTo('usage:redeem-reset-credit')).toEqual([{ accountId: 'a1' }]);
    expect(root.textContent).toContain('Reset use cancelled.');
    (root.querySelector('.reset-credit-link') as HTMLButtonElement).click();
    expect(api.callsTo('shell:open-external')).toContainEqual({ kind: 'link', key: 'codex-usage' });
    app.update(appState({ accounts: [account({ id: 'a1', provider: 'codex' })],
      usage: [usage('a1', { state: 'error', resetCreditsAvailable: 2, errorCode: 'network' })] }));
    expect(root.querySelector('.reset-credit-label')?.textContent).toBe('Codex banked resets unavailable');
    expect(root.querySelector('.reset-credit-button')).toBeNull();
    expect(root.querySelector('.reset-credit-link')).not.toBeNull();
  });

  it('shows zero without offering redemption, and keeps unknown distinct from zero', () => {
    const codex = account({ id: 'a1', provider: 'codex' });
    const { root, app } = setup(appState({ accounts: [codex], usage: [usage('a1', { resetCreditsAvailable: 0 })] }));
    expect(root.querySelector('.reset-credit-label')?.textContent).toBe('0 Codex banked resets');
    expect(root.querySelector('.reset-credit-button')).toBeNull();
    app.update(appState({ accounts: [codex], usage: [usage('a1')] }));
    expect(root.querySelector('.reset-credit-label')?.textContent).toBe('Codex banked resets unavailable');
    expect(root.querySelector('.reset-credit-button')).toBeNull();
    app.update(appState({ accounts: [account({ id: 'g1', provider: 'grok' })],
      usage: [usage('g1', { provider: 'grok', source: 'grok-acp' })] }));
    expect(root.querySelector('.reset-credit-row')).toBeNull();
  });

  it('shows used %, reset countdown, measured time and source per account', () => {
    const state = appState({
      accounts: [account({ id: 'a1', label: 'Work', emailMasked: 'j***@e***.com' })],
      usage: [usage('a1', { plan: 'plus' })],
    });
    const { root } = setup(state);
    const card = root.querySelector('.usage-card');
    expect(card?.querySelector('.card-account-name')?.textContent).toBe('Work');
    expect(card?.querySelector('.card-account-email')?.textContent).toBe('j***@e***.com');
    expect([...(card?.querySelectorAll('.quota-box-percent') ?? [])].map((el) => el.textContent)).toEqual(['25% used', '90% used']);
    expect(card?.querySelector('.quota-box-reset')?.textContent).toBe('Resets in 2h 07m');
    expect(card?.querySelector('.card-measured')?.textContent).toBe('Last measured now');
    expect(card?.querySelector('.card-source')?.textContent).toBe('Source: Official Codex app-server');
    expect([...(card?.querySelectorAll('.card-badge') ?? [])].map((el) => el.textContent)).toEqual(['plus', 'OK']);
  });

  it('unavailable and loading show the reason without any percentage', () => {
    const state = appState({
      accounts: [account({ id: 'a1' }), account({ id: 'a2', order: 1 })],
      usage: [usage('a1', { state: 'unavailable', windows: [], errorCode: 'bridge-no-data', measuredAt: null })],
    });
    const { root } = setup(state);
    const [unavailable, loading] = [...root.querySelectorAll('.usage-card')];
    expect(unavailable?.querySelector('.quota-box')).toBeNull();
    expect(unavailable?.textContent).not.toMatch(/\d+%/);
    expect(unavailable?.querySelector('.card-reason')?.textContent).toBe(`Error: ${en.error_bridgeNoData}`);
    expect(loading?.getAttribute('data-state')).toBe('loading');
    expect(loading?.textContent).not.toMatch(/\d+%/);
    expect(loading?.querySelector('.card-measured')?.textContent).toBe('Not measured yet');
  });

  it('error keeps last measured values dimmed with their time; unknown window says Unknown', () => {
    const state = appState({
      accounts: [account({ id: 'a1' })],
      usage: [
        usage('a1', {
          state: 'error',
          errorCode: 'network',
          measuredAt: NOW - 10 * 60_000,
          windows: [quotaWindow('session', 30, 3_600_000), quotaWindow('weekly', null, null)],
        }),
      ],
    });
    const { root } = setup(state);
    expect(root.querySelector('.card-quota-grid')?.classList.contains('is-dim')).toBe(true);
    expect([...root.querySelectorAll('.quota-box-percent')].map((el) => el.textContent)).toEqual(['30% used', 'Unknown']);
    expect(root.querySelector('.card-measured')?.textContent).toBe('Last measured 10 minutes ago');
    expect(root.querySelector('.card-reason')?.textContent).toBe('Error: Network error');
  });

  it('groups Antigravity windows under their group name and model list, rendered as text', () => {
    const evil = '<b>Claude</b> and GPT models';
    const state = appState({
      accounts: [account({ id: 'ag1', provider: 'antigravity' })],
      usage: [
        usage('ag1', {
          provider: 'antigravity',
          source: 'antigravity-cli-usage',
          windows: [
            { ...quotaWindow('session', 10, 3_600_000), label: 'Gemini Models', labelDetail: 'Gemini Neon, Gemini Carbon' },
            { ...quotaWindow('weekly', 20, 4 * 24 * 3_600_000), label: 'Gemini Models', labelDetail: 'Gemini Neon, Gemini Carbon' },
            { ...quotaWindow('session', 30, 3_600_000), label: evil, labelDetail: '<img src=x>' },
            quotaWindow('weekly', 40, 4 * 24 * 3_600_000),
          ],
        }),
      ],
    });
    const { root } = setup(state);
    const groups = [...root.querySelectorAll('.quota-group')];
    expect(groups.map((group) => group.querySelector('.quota-group-title')?.textContent ?? null)).toEqual(['Gemini Models', evil, null]);
    expect(groups.map((group) => group.querySelector('.quota-group-models')?.textContent ?? null))
      .toEqual(['Gemini Neon, Gemini Carbon', '<img src=x>', null]);
    expect(groups.map((group) => group.querySelectorAll('.quota-box').length)).toEqual([2, 1, 1]);
    expect(root.querySelector('.quota-group b, .quota-group img')).toBeNull();
    expect(root.querySelector('.card-source')?.textContent).toBe(`Source: ${en.source_antigravityCliUsage}`);
    expect(root.querySelector('.quota-scope-note')?.textContent).toBe(en.antigravityQuotaNote);
  });

  it('shows a switched-off Antigravity limit as off, and every group as measured (agy 1.6.1, 26.12.20)', () => {
    const gemini = 'Gemini Models';
    const other = 'Claude and GPT models';
    const { root } = setup(appState({
      accounts: [account({ id: 'ag1', provider: 'antigravity' })],
      usage: [usage('ag1', { provider: 'antigravity', source: 'antigravity-cli-usage', windows: [
        { kind: 'session', usedPercent: null, resetsAt: null, windowMinutes: 300, label: gemini, disabled: true },
        { kind: 'weekly', usedPercent: 100, resetsAt: NOW + 20 * 3_600_000 + 43 * 60_000, windowMinutes: 10_080, label: gemini },
        { kind: 'session', usedPercent: 0, resetsAt: null, windowMinutes: 300, label: other },
        { kind: 'weekly', usedPercent: 0, resetsAt: null, windowMinutes: 10_080, label: other },
      ] })],
    }));
    const boxes = [...root.querySelectorAll('.quota-box')];
    expect(boxes.map((box) => [box.getAttribute('data-status'), box.querySelector('.quota-box-percent')?.textContent,
      box.querySelector('.quota-box-reset')?.textContent])).toEqual([
      ['disabled', en.windowOff, en.windowOffDetail],
      ['value', '100% used', 'Resets in 20h 43m'],
      ['value', '0% used', en.resetUnknown],
      ['value', '0% used', en.resetUnknown],
    ]);
    expect((boxes[0]?.querySelector('.quota-bar-fill') as HTMLElement).style.width).toBe('0%');
  });

  it('keeps card elements across updates and renders labels as text', () => {
    const evil = '<img src=x onerror=alert(1)>';
    const state = appState({ accounts: [account({ id: 'a1', label: evil })], usage: [usage('a1')] });
    const { root, app } = setup(state);
    const card = root.querySelector('.usage-card');
    app.update(state);
    expect(root.querySelector('.usage-card')).toBe(card);
    expect(root.querySelector('[onerror]')).toBeNull();
    expect(root.querySelector('img[src="x"]')).toBeNull();
    expect(card?.querySelector('.card-account-name')?.textContent).toBe(evil);
  });
});

describe('Accounts tab', () => {
  beforeEach(() => {
    vi.useFakeTimers({ toFake: ['setTimeout', 'clearTimeout'] });
  });
  afterEach(() => {
    vi.useRealTimers();
  });

  it('adopts a login started from a Windows notification without starting another session', () => {
    const api = new FakeApi();
    const state = appState({ accounts: [account({ id: 'a1', provider: 'codex', loginState: 'logged-out' })] });
    const { app } = setup(state, api);
    app.selectTab('accounts', false);

    loginEvent(api, 'a1', 'notification-session', {
      type: 'device-code',
      userCode: 'WXYZ-9876',
      verificationUrl: 'https://auth.openai.com/codex/device',
    });

    const panel = app.accounts.sections.codex.el.querySelector<HTMLElement>('.login-panel[data-account-id="a1"]');
    expect(panel?.hidden).toBe(false);
    expect(panel?.querySelector('.login-code')?.textContent).toBe('WXYZ-9876');
    expect(api.callsTo('login:start')).toEqual([]);
  });

  it('add account -> label -> login with device code, copy target and open login page', async () => {
    const api = new FakeApi()
      .reply('accounts:add', (req) => ({ ok: true, value: account({ id: 'new1', provider: req.provider, label: req.label, loginState: 'logged-out' }) }))
      .reply('login:start', () => ({ ok: true, value: { sessionId: 'sess1' } }));
    const { app } = setup(appState(), api);
    app.selectTab('accounts', false);
    const section = app.accounts.sections.codex;
    section.addButton.click();
    expect(section.addForm.hidden).toBe(false);

    typeInto(section.addInput, '   ');
    submit(section.addForm);
    expect(section.addInput.getAttribute('aria-invalid')).toBe('true');
    expect(api.callsTo('accounts:add')).toHaveLength(0);

    typeInto(section.addInput, 'Work <b>');
    submit(section.addForm);
    await flush();
    expect(api.callsTo('accounts:add')).toEqual([{ provider: 'codex', label: 'Work <b>' }]);
    expect(api.callsTo('login:start')).toEqual([{ accountId: 'new1' }]);

    loginEvent(api, 'new1', 'sess1', { type: 'device-code', userCode: 'WXYZ-9876', verificationUrl: 'https://auth.openai.com/codex/device' });
    const panel = section.el.querySelector<HTMLElement>('.login-panel[data-account-id="new1"]');
    expect(panel?.hidden).toBe(false);
    expect(panel?.querySelector('.login-code')?.textContent).toBe('WXYZ-9876');
    expect(panel?.querySelector('.login-copy')?.getAttribute('aria-label')).toBe('Copy');
    expect(panel?.querySelector('.login-code')?.getAttribute('aria-label')).toBe('Code: WXYZ-9876');
    expect(panel?.querySelector('.login-paste-form')?.hasAttribute('hidden')).toBe(true);
    panel?.querySelector<HTMLButtonElement>('.login-open')?.click();
    expect(api.callsTo('shell:open-external')).toEqual([
      { kind: 'login', sessionId: 'sess1', url: 'https://auth.openai.com/codex/device' },
    ]);

    // Row arrives with the next snapshot; the same panel moves under it.
    app.update(appState({ accounts: [account({ id: 'new1', provider: 'codex', label: 'Work <b>', loginState: 'logging-in' })] }));
    const row = section.el.querySelector('.account-row[data-account-id="new1"]');
    expect(row?.querySelector('.login-panel')).toBe(panel);
    expect(row?.querySelector('.account-name')?.textContent).toBe('Work <b>');

    loginEvent(api, 'new1', 'sess1', { type: 'success', emailMasked: 'w***@e***.com' });
    expect(panel?.querySelector('.login-status')?.textContent).toBe('Signed in · w***@e***.com');
  });

  it('Antigravity: one account, no widget login, and a hint pointing at the CLI sign-in', async () => {
    const api = new FakeApi().reply('accounts:add', (req) => ({
      ok: true,
      value: account({ id: 'ag1', provider: req.provider, label: req.label, loginState: 'unknown' }),
    }));
    const { app } = setup(appState(), api);
    app.selectTab('accounts', false);
    const section = app.accounts.sections.antigravity;
    expect(section.loginHintEl.hidden).toBe(false);
    expect(section.loginHintEl.textContent).toBe(en.externalLoginHint.replace('{provider}', 'Antigravity'));
    expect(app.accounts.sections.codex.loginHintEl.hidden).toBe(true);

    section.addButton.click();
    typeInto(section.addInput, 'Main');
    submit(section.addForm);
    await flush();
    expect(api.callsTo('accounts:add')).toEqual([{ provider: 'antigravity', label: 'Main' }]);
    // No login panel and no login:start for a provider without a widget login.
    expect(api.callsTo('login:start')).toHaveLength(0);
    expect(section.el.querySelector('.login-panel')).toBeNull();

    app.update(appState({ accounts: [account({ id: 'ag1', provider: 'antigravity', label: 'Main', loginState: 'logged-out' })] }));
    const row = section.el.querySelector('.account-row[data-account-id="ag1"]');
    expect(row?.querySelector<HTMLButtonElement>('.btn-login')?.hidden).toBe(true);
    expect(section.addButton.hidden).toBe(true);
    // Providers without a limit keep their add button.
    expect(app.accounts.sections.codex.addButton.hidden).toBe(false);
  });

  it('Claude login: open page, paste code#state, submit', async () => {
    const api = new FakeApi().reply('login:start', () => ({ ok: true, value: { sessionId: 'c1' } }));
    const state = appState({ accounts: [account({ id: 'cl1', provider: 'claude', label: 'Claude A', loginState: 'logged-out' })] });
    const { app } = setup(state, api);
    const row = app.accounts.sections.claude.el.querySelector('.account-row[data-account-id="cl1"]');
    row?.querySelector<HTMLButtonElement>('.btn-login')?.click();
    await flush();
    loginEvent(api, 'cl1', 'c1', { type: 'url', url: 'https://claude.ai/oauth/authorize?x=1' });
    const panel = row?.querySelector<HTMLElement>('.login-panel');
    expect(panel?.querySelector('.login-hint')?.textContent).toBe('Sign in in your browser, then paste the code it shows below.');
    const form = panel?.querySelector<HTMLFormElement>('.login-paste-form');
    expect(form?.hidden).toBe(false);
    const input = panel?.querySelector<HTMLInputElement>('.login-paste');
    if (input === null || input === undefined || form === null || form === undefined) throw new Error('missing paste form');
    // <input type=text> drops newlines itself; the newline rule is covered by isValidPaste below.
    typeInto(input, '    ');
    submit(form);
    expect(api.callsTo('login:submit-paste')).toHaveLength(0);
    expect(input.getAttribute('aria-invalid')).toBe('true');
    typeInto(input, '  abc#def  ');
    submit(form);
    await flush();
    expect(api.callsTo('login:submit-paste')).toEqual([{ sessionId: 'c1', text: 'abc#def' }]);
    expect(input.value).toBe('');
    expect(panel?.querySelector('.login-status')?.textContent).toBe('Verifying...');
    panel?.querySelector<HTMLButtonElement>('.login-cancel')?.click();
    expect(api.callsTo('login:cancel')).toEqual([{ sessionId: 'c1' }]);
    expect(panel?.hidden).toBe(true);
  });

  it('login error shows the i18n reason and offers retry', async () => {
    const api = new FakeApi().reply('login:start', () => ({ ok: false, error: { code: 'internal', detail: 'cli-not-found' } }));
    const state = appState({ accounts: [account({ id: 'g1', provider: 'grok', loginState: 'logged-out' })] });
    const { app } = setup(state, api);
    app.accounts.startLogin('g1', 'grok');
    await flush();
    const panel = app.accounts.el.querySelector<HTMLElement>('.login-panel[data-account-id="g1"]');
    expect(panel?.querySelector('.login-status')?.textContent).toBe('Sign-in failed: CLI not found');
    expect(panel?.querySelector<HTMLButtonElement>('.login-retry')?.hidden).toBe(false);
  });

  it('remove asks for confirmation first; rename, toggle and reorder call IPC', async () => {
    const state = appState({
      accounts: [account({ id: 'a1', label: 'One', order: 0 }), account({ id: 'a2', label: 'Two', order: 1 })],
    });
    const api = new FakeApi().reply('accounts:rename', (req) => ({ ok: true, value: account({ id: req.accountId, label: req.label }) }));
    const { app } = setup(state, api);
    const rows = app.accounts.sections.codex.el.querySelectorAll('.account-row');
    const first = rows[0];
    const second = rows[1];
    if (first === undefined || second === undefined) throw new Error('rows missing');

    expect(first.querySelector<HTMLButtonElement>('.btn-move-up')?.disabled).toBe(true);
    expect(second.querySelector<HTMLButtonElement>('.btn-move-down')?.disabled).toBe(true);
    second.querySelector<HTMLButtonElement>('.btn-move-up')?.click();
    expect(api.callsTo('accounts:reorder')).toEqual([{ accountId: 'a2', direction: 'up' }]);

    first.querySelector<HTMLButtonElement>('.btn-delete-account')?.click();
    const confirmBox = first.querySelector<HTMLElement>('.confirm-box');
    expect(confirmBox?.hidden).toBe(false);
    expect(confirmBox?.textContent).toContain('Remove this account from the widget?');
    expect(api.callsTo('accounts:remove')).toHaveLength(0);
    first.querySelector<HTMLButtonElement>('.btn-confirm-delete')?.click();
    expect(api.callsTo('accounts:remove')).toEqual([{ accountId: 'a1' }]);

    const checkbox = first.querySelector<HTMLInputElement>('.chk-account');
    if (checkbox === null) throw new Error('checkbox missing');
    checkbox.checked = false;
    checkbox.dispatchEvent(new Event('change', { bubbles: true }));
    expect(api.callsTo('accounts:toggle')).toEqual([{ accountId: 'a1', enabled: false }]);

    first.querySelector<HTMLButtonElement>('.btn-rename')?.click();
    const renameInput = first.querySelector<HTMLInputElement>('.rename-form input');
    const renameForm = first.querySelector<HTMLFormElement>('.rename-form');
    if (renameInput === null || renameForm === null) throw new Error('rename form missing');
    expect(renameInput.value).toBe('One');
    typeInto(renameInput, 'Uno');
    submit(renameForm);
    await flush();
    expect(api.callsTo('accounts:rename')).toEqual([{ accountId: 'a1', label: 'Uno' }]);
    expect(renameForm.hidden).toBe(true);
  });

  it('shows CLI detection state and the install guide only when missing', () => {
    const { app } = setup(appState());
    const grok = app.accounts.sections.grok;
    expect(grok.el.querySelector('.provider-cli')?.textContent).toBe('CLI not found');
    expect(grok.installGuideButton.hidden).toBe(false);
    grok.installGuideButton.click();
    expect(app.accounts.sections.claude.el.querySelector('.provider-cli')?.textContent).toBe('CLI detected (2.1.270)');
    expect(app.accounts.sections.claude.installGuideButton.hidden).toBe(true);
  });

  it('re-scan button asks main to detect a missing CLI and is inert while detecting (P-06)', async () => {
    const { api, app } = setup(appState());
    const grok = app.accounts.sections.grok;
    expect(grok.redetectButton.hidden).toBe(false);
    expect(grok.redetectButton.textContent).toBe('Re-scan');
    grok.redetectButton.click();
    await flush();
    expect(api.callsTo('cli:redetect')).toEqual([{ provider: 'grok' }]);
    expect(app.accounts.sections.codex.redetectButton.hidden).toBe(true);

    const base = appState();
    app.update({ ...base, cli: { ...base.cli, grok: { state: 'unknown' } } });
    expect(grok.el.querySelector('.provider-cli')?.textContent).toBe('Checking installed CLIs...');
    expect(grok.redetectButton.disabled).toBe(true);
    grok.redetectButton.click();
    expect(api.callsTo('cli:redetect')).toHaveLength(1);
  });

  it('order buttons follow the list shown in each provider section (P-05)', () => {
    const state = appState({
      accounts: [
        account({ id: 'c1', provider: 'claude', order: 0 }),
        account({ id: 'x1', provider: 'codex', order: 1 }),
        account({ id: 'x2', provider: 'codex', order: 2 }),
      ],
    });
    const { app } = setup(state);
    const codexRows = app.accounts.sections.codex.el.querySelectorAll('.account-row');
    expect(codexRows[0]?.querySelector<HTMLButtonElement>('.btn-move-up')?.disabled).toBe(true);
    expect(codexRows[0]?.querySelector<HTMLButtonElement>('.btn-move-down')?.disabled).toBe(false);
    expect(codexRows[1]?.querySelector<HTMLButtonElement>('.btn-move-down')?.disabled).toBe(true);
    const claudeRow = app.accounts.sections.claude.el.querySelector('.account-row');
    expect(claudeRow?.querySelector<HTMLButtonElement>('.btn-move-up')?.disabled).toBe(true);
    expect(claudeRow?.querySelector<HTMLButtonElement>('.btn-move-down')?.disabled).toBe(true);
  });

  it('Claude bridge: status, confirmed install for the only account, uninstall', async () => {
    const api = new FakeApi()
      .reply('claude-bridge:status', () => ({ ok: true, value: { installed: false, wrapsExistingCommand: false, targetAccountId: null, lastDataAt: null } }))
      .reply('claude-bridge:install-default', (req) => ({
        ok: true,
        value: { installed: true, wrapsExistingCommand: true, targetAccountId: req.accountId, lastDataAt: NOW - 120_000 },
      }));
    const state = appState({ accounts: [account({ id: 'cl1', provider: 'claude', label: 'Claude A' })] });
    const { app, root } = setup(state, api);
    app.selectTab('accounts', false);
    await flush();
    const bridge = root.querySelector('.bridge-card');
    expect(bridge?.querySelector('.bridge-status')?.textContent).toBe('Not installed');
    bridge?.querySelector<HTMLButtonElement>('.bridge-install')?.click();
    expect(api.callsTo('claude-bridge:install-default')).toHaveLength(0);
    expect(bridge?.querySelector<HTMLElement>('.confirm-box')?.hidden).toBe(false);
    bridge?.querySelector<HTMLButtonElement>('.bridge-confirm')?.click();
    await flush();
    expect(api.callsTo('claude-bridge:install-default')).toEqual([{ accountId: 'cl1' }]);
    expect(bridge?.querySelector('.bridge-status')?.textContent).toBe('Installed in default profile');
    expect(bridge?.querySelector('.bridge-detail')?.textContent).toBe(
      'Wraps and keeps your existing statusline command · Last record 2 minutes ago · Receiving account: Claude A · ' +
        en.bridgeRemoveBeforeUninstall,
    );
    bridge?.querySelector<HTMLButtonElement>('.bridge-uninstall')?.click();
    expect(api.callsTo('claude-bridge:uninstall-default')).toEqual([null]);
  });

  it('Claude bridge: installed for a removed account, re-points to the remaining account without the backup prompt', async () => {
    // Real case 26.11.28: the receiving account was deleted, a new account for the same login was added.
    const api = new FakeApi()
      .reply('claude-bridge:status', () => ({
        ok: true,
        value: { installed: true, wrapsExistingCommand: true, targetAccountId: 'gone1', lastDataAt: NOW - 60_000 },
      }))
      .reply('claude-bridge:install-default', (req) => ({
        ok: true,
        value: { installed: true, wrapsExistingCommand: true, targetAccountId: req.accountId, lastDataAt: NOW - 60_000 },
      }));
    const state = appState({ accounts: [account({ id: 'cl2', provider: 'claude', label: 'Claude New' })] });
    const { app, root } = setup(state, api);
    app.selectTab('accounts', false);
    await flush();
    const bridge = root.querySelector('.bridge-card');
    const retarget = bridge?.querySelector<HTMLButtonElement>('.bridge-retarget');
    expect(bridge?.querySelector('.bridge-status')?.textContent).toBe('Installed in default profile');
    expect(bridge?.querySelector<HTMLElement>('.bridge-error')?.hidden).toBe(false);
    expect(bridge?.querySelector('.bridge-error')?.textContent).toBe(en.bridgeTargetMissing);
    expect(bridge?.querySelector('.bridge-target')?.textContent).toBe('Receiving account: Claude New');
    expect(bridge?.querySelector('.bridge-detail')?.textContent).not.toContain('Receiving account');
    expect(bridge?.querySelector<HTMLElement>('.bridge-install')?.hidden).toBe(true);
    expect(retarget?.hidden).toBe(false);
    expect(retarget?.disabled).toBe(false);
    expect(retarget?.textContent).toBe(en.bridgeRetarget);

    retarget?.click();
    await flush();
    expect(api.callsTo('claude-bridge:install-default')).toEqual([{ accountId: 'cl2' }]);
    expect(bridge?.querySelector<HTMLElement>('.confirm-box')?.hidden).toBe(true);
    expect(bridge?.querySelector<HTMLElement>('.bridge-error')?.hidden).toBe(true);
    expect(bridge?.querySelector<HTMLElement>('.bridge-target')?.hidden).toBe(true);
    expect(bridge?.querySelector('.bridge-detail')?.textContent).toContain('Receiving account: Claude New');
    expect(retarget?.hidden).toBe(true);
  });

  it('Claude bridge: installed with two accounts, the receiving account can be changed', async () => {
    const api = new FakeApi()
      .reply('claude-bridge:status', () => ({
        ok: true,
        value: { installed: true, wrapsExistingCommand: false, targetAccountId: 'cb', lastDataAt: null },
      }))
      .reply('claude-bridge:install-default', (req) => ({
        ok: true,
        value: { installed: true, wrapsExistingCommand: false, targetAccountId: req.accountId, lastDataAt: null },
      }));
    const state = appState({
      accounts: [
        account({ id: 'ca', provider: 'claude', label: 'Work', order: 0 }),
        account({ id: 'cb', provider: 'claude', label: 'Personal', order: 1 }),
      ],
    });
    const { app, root } = setup(state, api);
    app.selectTab('accounts', false);
    await flush();
    const bridge = root.querySelector('.bridge-card');
    const select = bridge?.querySelector<HTMLSelectElement>('.bridge-target-select');
    const retarget = bridge?.querySelector<HTMLButtonElement>('.bridge-retarget');
    expect(select?.hidden).toBe(false);
    expect(select?.value).toBe('cb');
    expect(bridge?.querySelector<HTMLElement>('.bridge-error')?.hidden).toBe(true);
    expect(retarget?.hidden).toBe(false);
    expect(retarget?.disabled).toBe(true);

    if (select === null || select === undefined) throw new Error('select missing');
    select.value = 'ca';
    select.dispatchEvent(new Event('change'));
    expect(retarget?.disabled).toBe(false);
    retarget?.click();
    await flush();
    expect(api.callsTo('claude-bridge:install-default')).toEqual([{ accountId: 'ca' }]);
    expect(select.value).toBe('ca');
    expect(retarget?.disabled).toBe(true);
    expect(bridge?.querySelector('.bridge-detail')?.textContent).toContain('Receiving account: Work');
  });

  it('reports IPC failures with the translated error', async () => {
    const api = new FakeApi().reply('accounts:reorder', () => ({ ok: false, error: { code: 'not-implemented' } }));
    const state = appState({ accounts: [account({ id: 'a1', order: 0 }), account({ id: 'a2', order: 1 })] });
    const { app } = setup(state, api);
    app.accounts.reorder('a2', 'up');
    await flush();
    expect(app.statusEl.hidden).toBe(false);
    expect(app.statusEl.textContent).toBe('Error: Not implemented yet');
  });
});

describe('Settings tab', () => {
  beforeEach(() => {
    vi.useFakeTimers({ toFake: ['setTimeout', 'clearTimeout'] });
  });
  afterEach(() => {
    vi.useRealTimers();
  });

  it('exposes every setting and saves choices as single-key patches', () => {
    const { api, app } = setup(appState());
    const el = app.settings.el;
    const themeButtons = [...el.querySelectorAll<HTMLButtonElement>('.choice-button')].filter((b) =>
      ['windows', '1a', '1b', '1c', '1d'].includes(b.dataset.value ?? ''),
    );
    expect(themeButtons.map((b) => b.textContent)).toEqual([
      'Windows (system theme)',
      '1a. Bar Gauge',
      '1b. Segments',
      '1c. Dual Ring',
      '1d. Ultra Compact',
    ]);
    expect(themeButtons[0]?.getAttribute('aria-pressed')).toBe('true');
    themeButtons[2]?.click();
    expect(api.callsTo('settings:update')).toEqual([{ patch: { theme: '1b' } }]);

    const settingKeys = new Set(
      [...el.querySelectorAll<HTMLElement>('[data-setting]')].map((node) => node.dataset.setting),
    );
    for (const key of ['showUsedPercent', 'showWeeklyLimit', 'colorByUsage', 'showCardBackground', 'alwaysOnTop', 'openAtLogin', 'offsetPx', 'verticalOffsetPx', 'alphaPercent', 'refreshIntervalSec', 'language']) {
      expect(settingKeys.has(key), key).toBe(true);
    }
    expect(el.textContent).toContain('Mica');
    expect(el.textContent).toContain('Shown opaque when transparency effects are off or high contrast is on.');

    const weekly = el.querySelector<HTMLInputElement>('[data-setting="showWeeklyLimit"]');
    if (weekly === null) throw new Error('switch missing');
    expect(weekly.getAttribute('role')).toBe('switch');
    weekly.checked = false;
    weekly.dispatchEvent(new Event('change', { bubbles: true }));
    expect(api.callsTo('settings:update')).toContainEqual({ patch: { showWeeklyLimit: false } });

    const select = el.querySelector<HTMLSelectElement>('[data-setting="refreshIntervalSec"]');
    if (select === null) throw new Error('select missing');
    select.value = '120';
    select.dispatchEvent(new Event('change', { bubbles: true }));
    expect(api.callsTo('settings:update')).toContainEqual({ patch: { refreshIntervalSec: 120 } });
  });

  it('always-on-top is shown whenever the widget floats, including the docked fallback (P-04)', () => {
    const { app } = setup(appState());
    const wrap = app.settings.el.querySelector('[data-setting="alwaysOnTop"]')?.closest<HTMLElement>('.form-group');
    const hint = app.settings.el.querySelector<HTMLElement>('.placement-fallback');
    expect(wrap?.hidden).toBe(true);
    expect(hint?.hidden).toBe(true);
    app.update(appState({ settings: { placementMode: 'floating' }, effectivePlacementMode: 'floating' }));
    expect(wrap?.hidden).toBe(false);
    expect(hint?.hidden).toBe(true);
    // Docked chosen, but a side or auto-hide taskbar makes it float.
    app.update(appState({ effectivePlacementMode: 'floating' }));
    expect(wrap?.hidden).toBe(false);
    expect(hint?.hidden).toBe(false);
    expect(hint?.textContent).toBe(en.placementFallbackHint);
    app.update(appState({ effectivePlacementMode: 'docked' }));
    expect(wrap?.hidden).toBe(true);
  });

  it('range input moves the widget without saving and commits once after change (P-03)', () => {
    const { api, app } = setup(appState());
    const slider = app.settings.el.querySelector<HTMLInputElement>('[data-setting="offsetPx"]');
    if (slider === null) throw new Error('slider missing');
    slider.value = '120';
    slider.dispatchEvent(new Event('input', { bubbles: true }));
    expect(slider.parentElement?.querySelector('.range-value')?.textContent).toBe('120px');
    expect(api.callsTo('settings:update')).toHaveLength(0);
    vi.advanceTimersByTime(PREVIEW_THROTTLE_MS);
    expect(api.callsTo('window:preview-placement')).toEqual([{ patch: { offsetPx: 120 } }]);
    slider.dispatchEvent(new Event('change', { bubbles: true }));
    slider.value = '121';
    slider.dispatchEvent(new Event('change', { bubbles: true }));
    expect(api.callsTo('settings:update')).toHaveLength(0);
    vi.advanceTimersByTime(RANGE_COMMIT_DELAY_MS);
    expect(api.callsTo('settings:update')).toEqual([{ patch: { offsetPx: 121 } }]);
  });

  it('a drag that ends on the saved value drops the preview instead of saving', () => {
    const { api, app } = setup(appState());
    const slider = app.settings.el.querySelector<HTMLInputElement>('[data-setting="verticalOffsetPx"]');
    if (slider === null) throw new Error('slider missing');
    const saved = slider.value;
    slider.dispatchEvent(new Event('pointerdown', { bubbles: true }));
    slider.value = '12';
    slider.dispatchEvent(new Event('input', { bubbles: true }));
    vi.advanceTimersByTime(PREVIEW_THROTTLE_MS);
    slider.value = saved;
    slider.dispatchEvent(new Event('input', { bubbles: true }));
    slider.dispatchEvent(new Event('pointerup', { bubbles: true }));
    expect(api.callsTo('window:preview-placement')).toEqual([{ patch: { verticalOffsetPx: 12 } }, { patch: null }]);
    expect(api.callsTo('settings:update')).toHaveLength(0);
  });

  it('dragging locks the popup and releases the lock on pointerup', () => {
    const { api, app } = setup(appState());
    const slider = app.settings.el.querySelector<HTMLInputElement>('[data-setting="alphaPercent"]');
    if (slider === null) throw new Error('slider missing');
    slider.dispatchEvent(new Event('pointerdown', { bubbles: true }));
    slider.value = '50';
    slider.dispatchEvent(new Event('input', { bubbles: true }));
    slider.dispatchEvent(new Event('pointerup', { bubbles: true }));
    expect(api.callsTo('window:set-popup-lock')).toEqual([{ locked: true }, { locked: false }]);
    expect(api.callsTo('settings:update')).toEqual([{ patch: { alphaPercent: 50 } }]);
    expect(api.callsTo('window:preview-placement')).toHaveLength(0);
  });

  it('reverts the control when saving fails', async () => {
    const api = new FakeApi().reply('settings:update', () => ({ ok: false, error: { code: 'invalid-request' } }));
    const { app } = setup(appState(), api);
    const toggle = app.settings.el.querySelector<HTMLInputElement>('[data-setting="colorByUsage"]');
    if (toggle === null) throw new Error('switch missing');
    toggle.checked = false;
    toggle.dispatchEvent(new Event('change', { bubbles: true }));
    await flush();
    expect(toggle.checked).toBe(true);
    expect(app.statusEl.textContent).toBe('Error: Internal error');
  });
});
