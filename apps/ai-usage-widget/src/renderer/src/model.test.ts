import { describe, expect, it } from 'vitest';
import { DEFAULT_SETTINGS } from '../../shared/settings';
import { relativeTimeText } from './format';
import { pickLocale } from './locale';
import { createTranslator } from '../../shared/i18n';
import { buildAccountView, extraUsageParts, groupTags, itemTooltip, selectWidgetRows, tagForWindow, toRow } from './model';
import { HOUR, NOW, account, quotaWindow, themeTokens, usage } from './testing/fixtures';
import { accentForeground, safeAccent } from './theme';

describe('view model', () => {
  it('missing snapshot is loading, logged-out or cli error by login state', () => {
    const settings = { ...DEFAULT_SETTINGS };
    expect(buildAccountView(account({ id: 'a' }), null, settings, NOW).state).toBe('loading');
    expect(buildAccountView(account({ id: 'a', loginState: 'logged-out' }), null, settings, NOW).state).toBe('logged-out');
    const cli = buildAccountView(account({ id: 'a', loginState: 'cli-missing' }), null, settings, NOW);
    expect([cli.state, cli.errorCode]).toEqual(['error', 'cli-not-found']);
  });

  it('tooltip names a weekly-only window as weekly', () => {
    const snapshot = usage('g', { provider: 'grok', source: 'grok-acp', windows: [quotaWindow('weekly', 40, 2 * HOUR)] });
    const view = buildAccountView(account({ id: 'g', provider: 'grok', label: 'G' }), snapshot, DEFAULT_SETTINGS, NOW);
    const ctx = { t: createTranslator('en'), locale: 'en' as const, settings: DEFAULT_SETTINGS, theme: themeTokens(), now: NOW };
    expect(itemTooltip(view, ctx)).toContain('G | Weekly: 60% left (');
  });

  it('ok snapshot without windows is shown as unavailable', () => {
    const view = buildAccountView(account({ id: 'a' }), usage('a', { windows: [] }), DEFAULT_SETTINGS, NOW);
    expect([view.state, view.errorCode]).toEqual(['unavailable', 'quota-unavailable']);
  });

  it('rows: unknown stays null, expired windows are reset', () => {
    expect(toRow(quotaWindow('session', null, HOUR), NOW, false)).toMatchObject({ status: 'unknown', shownPercent: null, level: 'unknown' });
    expect(toRow(quotaWindow('session', 50, -1), NOW, false)).toMatchObject({ status: 'reset', shownPercent: null, countdown: '--' });
    expect(toRow(quotaWindow('weekly', 30, null), NOW, false)).toMatchObject({ status: 'value', shownPercent: 70, countdown: '--' });
  });

  it('selects session then weekly, falling back to other windows', () => {
    const rows = [quotaWindow('other', 5, HOUR), quotaWindow('weekly', 10, HOUR), quotaWindow('session', 20, HOUR)].map((w) => toRow(w, NOW, true));
    expect(selectWidgetRows(rows, true).map((r) => r.kind)).toEqual(['session', 'weekly']);
    expect(selectWidgetRows(rows, false).map((r) => r.kind)).toEqual(['session']);
    expect(selectWidgetRows(rows.slice(0, 1), false).map((r) => r.tag)).toEqual(['1H']);
    expect(tagForWindow('other', 30)).toBe('30m');
    expect(tagForWindow('other', 1440)).toBe('1D');
    expect(tagForWindow('other', null)).toBe('--');
  });

  it('agy: the Argon weekly limit leads the popup and takes the first taskbar row (agy 1.4.7, 26.10.25)', () => {
    const labelled = (kind: 'session' | 'weekly', used: number, label: string) => ({ ...quotaWindow(kind, used, HOUR), label });
    const snapshot = usage('ag', { provider: 'antigravity', source: 'antigravity-cli-usage', windows: [
      labelled('session', 0, 'Gemini Models'), labelled('weekly', 0, 'Gemini Models'),
      labelled('session', 0, 'Claude and GPT models'), labelled('weekly', 0, 'Claude and GPT models'),
      labelled('weekly', 20.34, 'Gemini 4 Argon'),
    ] });
    const view = buildAccountView(account({ id: 'ag', provider: 'antigravity', label: 'AG' }), snapshot, DEFAULT_SETTINGS, NOW);
    expect(view.windows[0]?.label).toBe('Gemini 4 Argon');
    // One row per group, Argon first; the second row is the next group's tightest limit.
    expect(view.rows.map((row) => [row.tag, row.label])).toEqual([['AR', 'Gemini 4 Argon'], ['GM', 'Gemini Models']]);
    const ctx = { t: createTranslator('en'), locale: 'en' as const, settings: DEFAULT_SETTINGS, theme: themeTokens(), now: NOW };
    expect(itemTooltip(view, ctx)).toContain('AG | Antigravity quota | Gemini 4 Argon: Weekly Limit 80% left (1h 00m)');
    // A single group keeps its 5H and WK rows.
    const plain = buildAccountView(account({ id: 'ag', provider: 'antigravity' }),
      usage('ag', { provider: 'antigravity', windows: [labelled('session', 0, 'Gemini Models'), labelled('weekly', 0, 'Gemini Models')] }),
      DEFAULT_SETTINGS, NOW);
    expect(plain.rows.map((row) => row.tag)).toEqual(['5H', 'WK']);
  });

  it('a switched-off limit is "off": no number, no countdown, not 100 % left and not 0 %', () => {
    const off = toRow({ ...quotaWindow('session', null, null), disabled: true }, NOW, false);
    expect(off).toMatchObject({ status: 'disabled', usedPercent: null, shownPercent: null, level: 'unknown', countdown: '--' });
    // Even a number that slipped through stays hidden.
    expect(toRow({ ...quotaWindow('session', 0.001, HOUR), disabled: true }, NOW, false)).toMatchObject({ status: 'disabled', shownPercent: null });
  });

  // agy 1.6.1 on Google AI Ultra, 26.12.20: Gemini weekly used up (so its 5-hour bucket is off),
  // the Claude and GPT group untouched.
  const gemini = 'Gemini Models';
  const thirdParty = 'Claude and GPT models';
  const geminiModels = 'Gemini Neon, Gemini Carbon, Gemini Helium, Gemini Hydrogen, Orchestrator (Neon), Orchestrator (Carbon)';
  const measured161 = () => usage('ag', { provider: 'antigravity', source: 'antigravity-cli-usage', windows: [
    { kind: 'session', usedPercent: null, resetsAt: null, windowMinutes: 300, label: gemini, labelDetail: geminiModels, disabled: true },
    { kind: 'weekly', usedPercent: 100, resetsAt: NOW + 20 * HOUR + 43 * 60_000, windowMinutes: 10_080, label: gemini, labelDetail: geminiModels },
    { kind: 'session', usedPercent: 0, resetsAt: null, windowMinutes: 300, label: thirdParty, labelDetail: 'Claude Opus 5.5, Claude Sonnet 5.5' },
    { kind: 'weekly', usedPercent: 0, resetsAt: null, windowMinutes: 10_080, label: thirdParty, labelDetail: 'Claude Opus 5.5, Claude Sonnet 5.5' },
  ] });

  it('agy groups: one taskbar row per group with its tightest limit in force, never the switched-off 5H', () => {
    const view = buildAccountView(account({ id: 'ag', provider: 'antigravity', label: 'AG' }), measured161(), DEFAULT_SETTINGS, NOW);
    expect(view.rows.map((row) => [row.tag, row.label, row.kind, row.status, row.shownPercent, row.countdown])).toEqual([
      ['GM', gemini, 'weekly', 'value', 0, '20h 43m'],
      ['CG', thirdParty, 'session', 'value', 100, '--'],
    ]);
    // Popup keeps every window, the switched-off one included.
    expect(view.windows.map((row) => row.status)).toEqual(['disabled', 'value', 'value', 'value']);
    const ctx = { t: createTranslator('en'), locale: 'en' as const, settings: DEFAULT_SETTINGS, theme: themeTokens(), now: NOW };
    const tooltip = itemTooltip(view, ctx);
    expect(tooltip).toContain('AG | Antigravity quota | Gemini Models: 5-Hour Session Limit Off, Weekly Limit 0% left (20h 43m)');
    expect(tooltip).toContain('Claude and GPT models: 5-Hour Session Limit 100% left (--), Weekly Limit 100% left (--)');
    expect(tooltip).not.toContain('100% left (--), Weekly Limit 0%');
  });

  it('agy groups: the weekly-row setting prefers the 5-hour limit unless it is the only one in force', () => {
    const settings = { ...DEFAULT_SETTINGS, showWeeklyLimit: false };
    const view = buildAccountView(account({ id: 'ag', provider: 'antigravity' }), measured161(), settings, NOW);
    expect(view.rows.map((row) => [row.tag, row.kind])).toEqual([['GM', 'weekly'], ['CG', 'session']]);
    // The tightest limit wins inside a group: a fuller weekly beats an emptier 5-hour.
    const tight = usage('ag', { provider: 'antigravity', windows: [
      { ...quotaWindow('session', 10, HOUR), label: gemini }, { ...quotaWindow('weekly', 70, 3 * 24 * HOUR), label: gemini },
      { ...quotaWindow('session', 50, HOUR), label: thirdParty }, { ...quotaWindow('weekly', 50, 3 * 24 * HOUR), label: thirdParty },
    ] });
    expect(buildAccountView(account({ id: 'ag', provider: 'antigravity' }), tight, DEFAULT_SETTINGS, NOW).rows
      .map((row) => [row.tag, row.kind, row.usedPercent])).toEqual([['GM', 'weekly', 70], ['CG', 'session', 50]]);
  });

  it('agy groups: a group with every limit off shows "off"; one group shows 5H off beside WK', () => {
    const allOff = usage('ag', { provider: 'antigravity', windows: [
      { ...quotaWindow('session', null, null), label: gemini, disabled: true },
      { ...quotaWindow('session', 20, HOUR), label: thirdParty },
    ] });
    expect(buildAccountView(account({ id: 'ag', provider: 'antigravity' }), allOff, DEFAULT_SETTINGS, NOW).rows
      .map((row) => [row.tag, row.status])).toEqual([['GM', 'disabled'], ['CG', 'value']]);
    const single = usage('ag', { provider: 'antigravity', windows: [
      { ...quotaWindow('session', null, null), label: gemini, disabled: true }, { ...quotaWindow('weekly', 100, 20 * HOUR), label: gemini },
    ] });
    expect(buildAccountView(account({ id: 'ag', provider: 'antigravity' }), single, DEFAULT_SETTINGS, NOW).rows
      .map((row) => [row.tag, row.status, row.shownPercent])).toEqual([['5H', 'disabled', null], ['WK', 'value', 0]]);
  });

  it('agy group tags come from the group names the CLI gives, never from a fixed model list', () => {
    expect(groupTags(['Gemini Models', 'Claude and GPT models', 'Gemini 4 Argon'])).toEqual(['GM', 'CG', 'AR']);
    expect(groupTags(['gemini models', 'Gemini Max'])).toEqual(['GM', 'G2']);
    expect(groupTags(['   ', 'Pro'])).toEqual(['G1', 'PR']);
  });

  it('extra usage: purchased credits and on-demand in dollars, Codex credits as a count, nothing invented', () => {
    const t = createTranslator('en');
    expect(extraUsageParts(t, { prepaidCents: 4638 })).toEqual(['Purchased credits $46.38 left']);
    expect(extraUsageParts(t, { prepaidCents: 0, onDemandUsedCents: 0, onDemandCapCents: 0 }))
      .toEqual(['Purchased credits $0.00 left', 'On-demand off']);
    expect(extraUsageParts(t, { onDemandUsedCents: 120, onDemandCapCents: 5000 })).toEqual(['On-demand $1.20 of $50.00']);
    expect(extraUsageParts(t, { onDemandCapCents: 5000 })).toEqual(['On-demand cap $50.00']);
    expect(extraUsageParts(t, { credits: { balance: 12.5, unlimited: false } })).toEqual(['12.5 credits']);
    expect(extraUsageParts(t, { credits: { balance: null, unlimited: true } })).toEqual(['Unlimited credits']);
    expect(extraUsageParts(t, undefined)).toEqual([]);
    const snapshot = usage('g', { provider: 'grok', source: 'grok-acp', windows: [quotaWindow('weekly', 100, HOUR)],
      extraUsage: { prepaidCents: 4638 } });
    const view = buildAccountView(account({ id: 'g', provider: 'grok', label: 'G' }), snapshot, DEFAULT_SETTINGS, NOW);
    const ctx = { t, locale: 'en' as const, settings: DEFAULT_SETTINGS, theme: themeTokens(), now: NOW };
    expect(itemTooltip(view, ctx)).toContain('Purchased credits $46.38 left');
  });
});

describe('helpers', () => {
  it('pickLocale: explicit wins, auto uses main then navigator', () => {
    expect(pickLocale('en', 'ko', 'ko-KR')).toBe('en');
    expect(pickLocale('auto', 'ko', 'en-US')).toBe('ko');
    expect(pickLocale('auto', undefined, 'ko-KR')).toBe('ko');
    expect(pickLocale('auto', 'xx', 'fr-FR')).toBe('en');
  });

  it('relative time uses Intl in both locales', () => {
    expect(relativeTimeText('en', NOW - 5 * 60_000, NOW)).toBe('5 minutes ago');
    expect(relativeTimeText('ko', NOW - 5 * 60_000, NOW)).toBe('5분 전');
    expect(relativeTimeText('en', NOW - 10_000, NOW)).toBe('now');
  });

  it('accent is validated and gets a readable foreground', () => {
    expect(safeAccent('red; background:url(x)')).toBe('#0078d4');
    expect(accentForeground('#0078d4')).toBe('#ffffff');
    expect(accentForeground('#ffb900')).toBe('#000000');
  });
});
