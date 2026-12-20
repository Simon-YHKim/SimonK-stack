// View model: turns the snapshot into per-account rows. Never invents a number:
// unknown percentages stay null and are rendered as markers, not as 0%.

import {
  ERROR_MESSAGE_KEYS,
  USAGE_STATE_KEYS,
  type MessageKey,
  type Translator,
} from '../../shared/i18n';
import type { Settings } from '../../shared/settings';
import type {
  AccountDTO,
  AppStateSnapshot,
  ErrorCode,
  ExtraUsage,
  Locale,
  ProviderId,
  QuotaWindow,
  QuotaWindowKind,
  ThemeTokens,
  UsageSnapshot,
  UsageSource,
  UsageState,
} from '../../shared/types';
import { deriveDisplayState, displayPercent, isWindowExpired, usageLevel, type UsageLevel } from '../../shared/usage';
import { formatUsdCents } from '../../shared/grok-bot';
import { countdownText, percentText, relativeTimeText } from './format';

export interface RenderContext {
  t: Translator;
  locale: Locale;
  settings: Settings;
  theme: ThemeTokens;
  now: number;
}

/** 'disabled' = the provider reports the limit as switched off right now: no number, shown as off. */
export type RowStatus = 'value' | 'unknown' | 'reset' | 'disabled';

export interface RowView {
  kind: QuotaWindowKind;
  /** Compact widget tag (v1 '5H' / 'WK'); not a translated string. */
  tag: string;
  status: RowStatus;
  usedPercent: number | null;
  /** used% or left% per settings; null unless status is 'value'. */
  shownPercent: number | null;
  level: UsageLevel;
  countdown: string;
  resetsAt: number | null;
  windowMinutes: number | null;
  /** Provider qualifier (bucket id or model group) that tells same-kind windows apart; popup only. */
  label: string | null;
  /** Longer display text about the label (agy: the group's model list); popup only. */
  labelDetail?: string;
  /** Dims an individual row when another quota in the same widget item is still current. */
  isStale?: boolean;
}

export interface AccountView {
  account: AccountDTO;
  state: UsageState;
  errorCode?: ErrorCode;
  /** Every window in provider order (popup). */
  windows: RowView[];
  /** At most two rows for the widget bar. */
  rows: RowView[];
  measuredAt: number | null;
  source: UsageSource | null;
  plan?: string;
  resetCreditsAvailable?: number;
  extraUsage?: ExtraUsage;
}

/** States whose windows hold current (or dimmed recent) measurements. */
export function isMeasuredState(state: UsageState): state is 'ok' | 'stale' | 'reset' {
  return state === 'ok' || state === 'stale' || state === 'reset';
}

export function tagForWindow(kind: QuotaWindowKind, windowMinutes: number | null): string {
  if (kind === 'session') return '5H';
  if (kind === 'weekly') return 'WK';
  if (windowMinutes === null || windowMinutes <= 0) return '--';
  if (windowMinutes < 60) return `${windowMinutes}m`;
  if (windowMinutes < 1440) return `${Math.round(windowMinutes / 60)}H`;
  return `${Math.round(windowMinutes / 1440)}D`;
}

export function toRow(window: QuotaWindow, now: number, showUsed: boolean): RowView {
  const expired = isWindowExpired(window, now);
  const known = window.usedPercent !== null && Number.isFinite(window.usedPercent);
  // A switched-off limit never shows a number, not even one that slipped through (DECISIONS 26.12.20).
  const status: RowStatus = window.disabled === true ? 'disabled' : expired ? 'reset' : known ? 'value' : 'unknown';
  const used = status === 'value' ? window.usedPercent : null;
  return {
    kind: window.kind,
    tag: tagForWindow(window.kind, window.windowMinutes),
    status,
    usedPercent: used,
    shownPercent: displayPercent(used, showUsed),
    level: usageLevel(used),
    countdown: status === 'reset' || status === 'disabled' ? '--' : countdownText(window.resetsAt, now),
    resetsAt: window.resetsAt,
    windowMinutes: window.windowMinutes,
    label: window.label ?? null,
    ...(window.labelDetail === undefined ? {} : { labelDetail: window.labelDetail }),
  };
}

/** Session first, then weekly (hidden by showWeeklyLimit unless it is the only limit), else the first other window. */
export function selectWidgetRows(windows: readonly RowView[], showWeeklyLimit: boolean): RowView[] {
  const session = windows.find((w) => w.kind === 'session');
  const weekly = windows.find((w) => w.kind === 'weekly');
  const rows: RowView[] = [];
  if (session !== undefined) rows.push(session);
  if (weekly !== undefined && (showWeeklyLimit || session === undefined)) rows.push(weekly);
  if (rows.length === 0) {
    const other = windows.find((w) => w.kind === 'other');
    if (other !== undefined) rows.push(other);
  }
  return rows;
}

/**
 * agy's Argon group ("Gemini 4 Argon", agy 1.4.7): on Pro plans its own weekly limit, separate
 * from the Gemini Flash/Pro bucket. It is the agy quota that runs out first, so it leads the
 * popup and takes the first taskbar row (DECISIONS 26.10.25).
 */
const ARGON_LABEL_RE = /\bargon\b/i;
export const ARGON_TAG = 'AR';

export function isArgonRow(row: Pick<RowView, 'label'>): boolean {
  return row.label !== null && ARGON_LABEL_RE.test(row.label);
}

function argonFirst(windows: readonly RowView[]): RowView[] {
  return [...windows.filter(isArgonRow), ...windows.filter((row) => !isArgonRow(row))];
}

/** Words left out of a group tag ("Claude and GPT models" → CG). */
const TAG_CONNECTORS = new Set(['and', 'or', 'of', 'the', '&', '+']);

function initialsOf(label: string): string {
  const words = label.split(/[\s/_-]+/).filter((word) => word !== '' && !TAG_CONNECTORS.has(word.toLowerCase()));
  const chars = (words.length === 1 ? [...(words[0] ?? '')].slice(0, 2) : words.slice(0, 2).map((word) => [...word][0] ?? ''));
  return chars.join('').toUpperCase();
}

/**
 * Two-character taskbar tags for agy model groups, made from the group names the CLI reports
 * (no fixed model list): Argon is AR, otherwise the initials of the first two words ("Gemini
 * Models" → GM, "Claude and GPT models" → CG). A clash or an empty name gets first letter + position.
 */
export function groupTags(labels: readonly string[]): string[] {
  const tags: string[] = [];
  labels.forEach((label, index) => {
    let tag = ARGON_LABEL_RE.test(label) ? ARGON_TAG : initialsOf(label);
    if (tag === '' || tags.includes(tag)) tag = `${(tag[0] ?? 'G')}${index + 1}`;
    tags.push(tag);
  });
  return tags;
}

/** Windows per group label, in the order the groups first appear. */
function windowGroups(windows: readonly RowView[]): { label: string | null; rows: RowView[] }[] {
  const groups: { label: string | null; rows: RowView[] }[] = [];
  for (const row of windows) {
    const group = groups.find((entry) => entry.label === row.label);
    if (group === undefined) groups.push({ label: row.label, rows: [row] });
    else group.rows.push(row);
  }
  return groups;
}

/**
 * The limit of one group that binds first: among the limits in force (not switched off), the most
 * used one; with weekly rows hidden the 5-hour one unless weekly is the only one in force. Ties go
 * to the 5-hour limit. A group whose limits are all off shows its first, as "off".
 */
function bindingRow(rows: readonly RowView[], showWeeklyLimit: boolean): RowView | undefined {
  const live = rows.filter((row) => row.status !== 'disabled');
  if (live.length === 0) return rows[0];
  const preferred = showWeeklyLimit ? live : live.filter((row) => row.kind !== 'weekly');
  const pool = preferred.length > 0 ? preferred : live;
  let best: RowView | undefined;
  for (const row of pool) {
    if (row.status !== 'value' || row.usedPercent === null) continue;
    if (best === undefined || (best.usedPercent ?? 0) < row.usedPercent) best = row;
  }
  return best ?? pool[0];
}

/**
 * agy rows (DECISIONS 26.12.20). One group: its 5H and WK rows; a switched-off 5H keeps WK on the
 * bar even with weekly rows hidden, since WK is then the limit in force. Several groups (agy 1.6.1
 * "Gemini Models" / "Claude and GPT models", 1.4.7 Argon): one row per group, Argon first, tagged
 * with the group (GM, CG, AR) and showing the group's binding limit; at most two rows, the popup
 * shows every group in full.
 */
export function selectAntigravityRows(windows: readonly RowView[], showWeeklyLimit: boolean): RowView[] {
  const groups = windowGroups(windows);
  if (groups.length <= 1) {
    const sessionOff = windows.some((row) => row.kind === 'session' && row.status === 'disabled');
    return selectWidgetRows(windows, showWeeklyLimit || sessionOff);
  }
  const tags = groupTags(groups.map((group) => group.label ?? ''));
  const rows: RowView[] = [];
  groups.forEach((group, index) => {
    const row = bindingRow(group.rows, showWeeklyLimit);
    if (row === undefined) return;
    rows.push(group.label === null ? row : { ...row, tag: tags[index] ?? row.tag });
  });
  return rows.slice(0, 2);
}

export function buildAccountView(
  account: AccountDTO,
  snapshot: UsageSnapshot | null,
  settings: Settings,
  now: number,
): AccountView {
  if (snapshot === null) {
    const view: AccountView = { account, state: 'loading', windows: [], rows: [], measuredAt: null, source: null };
    if (account.loginState === 'logged-out') view.state = 'logged-out';
    if (account.loginState === 'cli-missing') {
      view.state = 'error';
      view.errorCode = 'cli-not-found';
    }
    if (account.plan !== undefined) view.plan = account.plan;
    return view;
  }
  let state = deriveDisplayState(snapshot, now, settings.refreshIntervalSec);
  const agy = account.provider === 'antigravity';
  const measuredRows = snapshot.windows.map((w) => toRow(w, now, settings.showUsedPercent));
  const windows = agy ? argonFirst(measuredRows) : measuredRows;
  // A failed fetch keeps the last measured windows (DECISIONS 01:36); the widget shows them dimmed.
  const keepsLastValues = state === 'error' && snapshot.measuredAt !== null;
  const select = agy ? selectAntigravityRows : selectWidgetRows;
  let rows = isMeasuredState(state) || keepsLastValues ? select(windows, settings.showWeeklyLimit) : [];
  let errorCode = snapshot.errorCode;
  if (isMeasuredState(state) && rows.length === 0) {
    state = 'unavailable';
    errorCode = errorCode ?? 'quota-unavailable';
    rows = [];
  }
  const view: AccountView = {
    account,
    state,
    windows,
    rows,
    measuredAt: snapshot.measuredAt,
    source: snapshot.source,
  };
  if (errorCode !== undefined) view.errorCode = errorCode;
  const plan = snapshot.plan ?? account.plan;
  if (plan !== undefined) view.plan = plan;
  if (state === 'ok' && account.provider === 'codex' && snapshot.resetCreditsAvailable !== undefined) {
    view.resetCreditsAvailable = snapshot.resetCreditsAvailable;
  }
  if ((isMeasuredState(state) || keepsLastValues) && snapshot.extraUsage !== undefined) view.extraUsage = snapshot.extraUsage;
  return view;
}

/** One short phrase per reported extra-usage amount; empty when nothing was reported. */
export function extraUsageParts(t: Translator, extra: ExtraUsage | undefined): string[] {
  if (extra === undefined) return [];
  const parts: string[] = [];
  if (extra.prepaidCents !== undefined) parts.push(t('extraUsagePrepaid', { amount: formatUsdCents(extra.prepaidCents) }));
  if (extra.onDemandCapCents === 0) parts.push(t('extraUsageOnDemandOff'));
  else if (extra.onDemandCapCents !== undefined) {
    // An unreported spend is not a $0 spend.
    parts.push(extra.onDemandUsedCents === undefined ? t('extraUsageOnDemandCap', { cap: formatUsdCents(extra.onDemandCapCents) }) :
      t('extraUsageOnDemand', { used: formatUsdCents(extra.onDemandUsedCents), cap: formatUsdCents(extra.onDemandCapCents) }));
  } else if (extra.onDemandUsedCents !== undefined && extra.onDemandUsedCents > 0) {
    parts.push(t('extraUsageOnDemandUsed', { used: formatUsdCents(extra.onDemandUsedCents) }));
  }
  if (extra.credits !== undefined) {
    parts.push(extra.credits.unlimited ? t('extraUsageCreditsUnlimited') :
      extra.credits.balance === null ? t('extraUsageCreditsUnknown') :
      t('extraUsageCredits', { count: Number(extra.credits.balance.toFixed(2)) }));
  }
  return parts;
}

export function sortedAccounts(accounts: readonly AccountDTO[]): AccountDTO[] {
  return [...accounts].sort((a, b) => a.order - b.order);
}

/**
 * Accounts of one vendor sit next to each other, in their own order; vendors keep the position
 * of their first account (DECISIONS 26.10.25 "벤더가 같다면 순서대로 배치").
 */
export function groupByProvider<T extends Pick<AccountDTO, 'provider'>>(accounts: readonly T[]): T[] {
  const providers: ProviderId[] = [];
  for (const account of accounts) if (!providers.includes(account.provider)) providers.push(account.provider);
  return providers.flatMap((provider) => accounts.filter((account) => account.provider === provider));
}

/** Grok Bot belongs to the Grok accounts (DECISIONS 26.12.20): it shows only while one is enabled. */
export function hasEnabledGrokAccount(state: Pick<AppStateSnapshot, 'accounts'>): boolean {
  return state.accounts.some((account) => account.provider === 'grok' && account.enabled);
}

export function buildEnabledViews(state: AppStateSnapshot, now: number): AccountView[] {
  return groupByProvider(sortedAccounts(state.accounts).filter((account) => account.enabled))
    .map((account) => {
      const snapshot =
        state.usage.find((u) => u.accountId === account.id && u.provider === account.provider) ?? null;
      return buildAccountView(account, snapshot, state.settings, now);
    });
}

// ---------------------------------------------------------------------------
// Colors (single monochrome / threshold rule for every theme, V1-22 / V1-33)

export const V1_COLORS = {
  critical: '#F43F5E',
  warn: '#F97316',
  normal: '#10B981',
  monoPrimary: '#D1D5DB',
  monoSecondary: '#9CA3AF',
  secondaryFallback: '#9CA3AF',
  muted: '#6b7280',
  segmentOff: 'rgba(255, 255, 255, 0.14)',
} as const;

export const PROVIDER_BRAND: Readonly<Record<ProviderId, string>> = {
  claude: '#D97757',
  codex: '#6366F1',
  grok: '#D4D4D8',
  antigravity: '#4285F4',
};

export function v1RowColor(row: RowView, index: number, settings: Settings, provider: ProviderId): string {
  if (row.status !== 'value' || row.usedPercent === null) return V1_COLORS.muted;
  if (settings.iconStyle === 'monochrome') return index === 0 ? V1_COLORS.monoPrimary : V1_COLORS.monoSecondary;
  if (settings.colorByUsage) {
    if (row.level === 'critical') return V1_COLORS.critical;
    if (row.level === 'warn') return V1_COLORS.warn;
    return V1_COLORS.normal;
  }
  return index === 0 ? PROVIDER_BRAND[provider] : V1_COLORS.secondaryFallback;
}

export type WindowsLevel = 'unknown' | 'mono' | 'normal' | 'warn' | 'critical';

/** Level attribute for CSS-driven colors in the 'windows' theme. */
export function windowsRowLevel(row: RowView, settings: Settings): WindowsLevel {
  if (row.status !== 'value') return 'unknown';
  if (settings.iconStyle === 'monochrome') return 'mono';
  if (!settings.colorByUsage) return 'normal';
  return row.level === 'unknown' ? 'normal' : row.level;
}

// ---------------------------------------------------------------------------
// Text

export function windowTitle(t: Translator, row: Pick<RowView, 'kind' | 'windowMinutes'>): string {
  if (row.kind === 'session') return t('sessionLimit5h');
  if (row.kind === 'weekly') return t('weeklyLimit');
  return row.windowMinutes === null ? t('otherWindowsTitle') : t('windowOtherMinutes', { minutes: row.windowMinutes });
}

export function stateText(t: Translator, state: UsageState): string {
  return t(USAGE_STATE_KEYS[state]);
}

export function errorText(t: Translator, code: ErrorCode): string {
  return t(ERROR_MESSAGE_KEYS[code]);
}

export function measuredText(ctx: RenderContext, measuredAt: number | null): string {
  return measuredAt === null
    ? ctx.t('neverMeasured')
    : ctx.t('lastMeasured', { time: relativeTimeText(ctx.locale, measuredAt, ctx.now) });
}

function rowValueText(t: Translator, row: RowView, unitKey: MessageKey): string {
  if (row.status === 'value' && row.shownPercent !== null) {
    return `${percentText(row.shownPercent)} ${t(unitKey)} (${row.countdown})`;
  }
  if (row.status === 'disabled') return t('windowOff');
  return row.status === 'reset' ? t('state_reset') : t('percentUnknown');
}

/** agy hover text: every group with all of its windows, labelled as Antigravity quota. */
function antigravityTooltip(view: AccountView, t: Translator, unitKey: MessageKey): string {
  const groups = windowGroups(view.windows).map((group) => {
    const parts = group.rows.map((row) => `${windowTitle(t, row)} ${rowValueText(t, row, unitKey)}`).join(', ');
    return group.label === null ? parts : `${group.label}: ${parts}`;
  });
  return [view.account.label, t('antigravityQuotaScope'), ...groups].join(' | ');
}

/** Hover text for a widget item. Always states the condition; numbers only when measured. */
export function itemTooltip(view: AccountView, ctx: RenderContext): string {
  const { t, settings } = ctx;
  const name = view.account.label;
  const unitKey: MessageKey = settings.showUsedPercent ? 'unitUsed' : 'unitLeft';
  const unit = t(unitKey);
  const suffix: string[] = [];
  if (view.state === 'stale') suffix.push(stateText(t, 'stale'), measuredText(ctx, view.measuredAt));
  if (view.state === 'reset') suffix.push(stateText(t, 'reset'));
  suffix.push(...extraUsageParts(t, view.extraUsage));

  if (isMeasuredState(view.state) && view.rows.length > 0) {
    const [a, b] = view.rows;
    let main: string;
    const valueRow = (row: RowView | undefined): row is RowView & { shownPercent: number } =>
      row !== undefined && row.status === 'value' && row.shownPercent !== null;
    // The fixed "5h | weekly" templates cannot name agy groups; spell every group out instead.
    if (view.account.provider === 'antigravity' && view.windows.some((row) => row.label !== null)) {
      main = antigravityTooltip(view, t, unitKey);
    } else if (valueRow(a) && valueRow(b)) {
      main = t('widgetTooltip', {
        name,
        p: Math.round(a.shownPercent),
        unit,
        pr: a.countdown,
        w: Math.round(b.shownPercent),
        wr: b.countdown,
      });
    } else if (valueRow(a) && b === undefined) {
      const key: MessageKey = a.kind === 'weekly' ? 'widgetTooltipWeeklyOnly' : 'widgetTooltipNoWeekly';
      main = t(key, { name, p: Math.round(a.shownPercent), unit, pr: a.countdown });
    } else {
      main = [name, ...view.rows.map((row) => `${windowTitle(t, row)}: ${rowValueText(t, row, unitKey)}`)].join(
        ' | ',
      );
    }
    return [main, ...suffix].join(' | ');
  }

  const parts = [name, stateText(t, view.state)];
  if (view.errorCode !== undefined) parts.push(errorText(t, view.errorCode));
  if (view.state === 'error' && view.measuredAt !== null) parts.push(measuredText(ctx, view.measuredAt));
  return parts.join(' | ');
}
