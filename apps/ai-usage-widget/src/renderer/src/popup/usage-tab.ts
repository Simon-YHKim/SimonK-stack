import { PROVIDER_NAME_KEYS, USAGE_SOURCE_KEYS, type Translator } from '../../../shared/i18n';
import { h, setStyles } from '../dom';
import { clampPercent } from '../format';
import { providerIcon } from '../icons';
import {
  errorText,
  extraUsageParts,
  isMeasuredState,
  measuredText,
  stateText,
  v1RowColor,
  windowTitle,
  windowsRowLevel,
  type AccountView,
  type RenderContext,
  type RowView,
} from '../model';
import { syncChildren } from './keyed';
import type { Api } from '../api';
import type { Settings } from '../../../shared/settings';
import { grokBotReading, type GrokBotAutoUsage } from '../../../shared/grok-bot';
import { linkGrokBot, type GrokBotLink } from '../grok-link';
import { GrokBotCard } from './grok-bot-card';

function quotaBox(view: AccountView, row: RowView, index: number, ctx: RenderContext, showLabel = true): HTMLElement {
  const { t, settings } = ctx;
  // The popup always shows used % (v1 SPEC §1-2).
  const percent =
    row.status === 'value' && row.usedPercent !== null
      ? `${Math.round(clampPercent(row.usedPercent))}% ${t('unitUsed')}`
      : row.status === 'reset'
        ? t('state_reset')
        : row.status === 'disabled'
          ? t('windowOff')
          : t('percentUnknown');
  const percentEl = h('div', { class: 'quota-box-percent' }, [percent]);
  const fill = h('div', { class: 'quota-bar-fill' });
  const width = row.status === 'value' && row.usedPercent !== null ? clampPercent(row.usedPercent) : 0;
  setStyles(fill, { width: `${width}%` });
  if (settings.theme !== 'windows') {
    const color = v1RowColor(row, index, settings, view.account.provider);
    setStyles(percentEl, { color });
    setStyles(fill, { 'background-color': color });
  }
  const reset =
    row.status === 'disabled' ? t('windowOffDetail') :
      row.status !== 'reset' && row.resetsAt !== null ? t('resetLabel', { time: row.countdown }) : t('resetUnknown');
  return h(
    'div',
    { class: 'quota-box', 'data-status': row.status, 'data-level': windowsRowLevel(row, settings), 'data-kind': row.kind },
    [
      h('div', { class: 'quota-box-title' }, [
        windowTitle(t, row),
        row.label === null || !showLabel ? null : h('span', { class: 'quota-box-label' }, [row.label]),
      ]),
      percentEl,
      h('div', { class: 'quota-bar', 'aria-hidden': 'true' }, [fill]),
      h('div', { class: 'quota-box-reset' }, [reset]),
    ],
  );
}

/**
 * agy windows under their model group (DECISIONS 26.12.20): the group name and its model list as
 * a heading, then that group's limits. Names and model lists come from the CLI and stay text.
 */
function antigravityGroups(view: AccountView, ctx: RenderContext): HTMLElement[] {
  const groups: { label: string | null; detail: string | null; boxes: HTMLElement[] }[] = [];
  view.windows.forEach((row, index) => {
    let group = groups.find((entry) => entry.label === row.label);
    if (group === undefined) {
      group = { label: row.label, detail: row.labelDetail ?? null, boxes: [] };
      groups.push(group);
    }
    group.boxes.push(quotaBox(view, row, index, ctx, false));
  });
  return groups.map((group) => h('section', { class: 'quota-group' }, [
    group.label === null ? null : h('div', { class: 'quota-group-head' }, [
      h('span', { class: 'quota-group-title' }, [group.label]),
      group.detail === null ? null : h('span', { class: 'quota-group-models' }, [group.detail]),
    ]),
    h('div', { class: 'card-quota-grid' }, group.boxes),
  ]));
}

export function cardContent(view: AccountView, ctx: RenderContext): HTMLElement[] {
  const { t, settings } = ctx;
  const providerName = t(PROVIDER_NAME_KEYS[view.account.provider]);
  const badges: HTMLElement[] = [];
  if (view.plan !== undefined) badges.push(h('span', { class: 'card-badge is-plan' }, [view.plan]));
  badges.push(h('span', { class: 'card-badge is-state', 'data-state': view.state }, [stateText(t, view.state)]));

  const header = h('div', { class: 'card-header' }, [
    h('div', { class: 'card-account-info' }, [
      providerIcon(view.account.provider, 24, settings.iconStyle === 'monochrome', providerName),
      h('div', { class: 'card-account-text' }, [
        h('div', { class: 'card-account-name' }, [view.account.label]),
        h('div', { class: 'card-account-email' }, [view.account.emailMasked ?? providerName]),
      ]),
    ]),
    h('div', { class: 'card-badges' }, badges),
  ]);

  // Error keeps the last real values visible but dimmed with their measurement time (DECISIONS 01:36).
  const showWindows = isMeasuredState(view.state) || (view.state === 'error' && view.measuredAt !== null);
  const parts: HTMLElement[] = [header];
  const groupedAgy = view.account.provider === 'antigravity' && view.windows.some((row) => row.label !== null);
  if (showWindows && view.windows.length > 0) {
    const dim = view.state === 'stale' || view.state === 'error';
    if (groupedAgy) {
      parts.push(h('div', { class: `card-quota-groups${dim ? ' is-dim' : ''}` }, antigravityGroups(view, ctx)));
    } else {
      parts.push(
        h(
          'div',
          { class: `card-quota-grid${dim ? ' is-dim' : ''}` },
          view.windows.map((row, index) => quotaBox(view, row, index, ctx)),
        ),
      );
    }
  }
  if (view.account.provider === 'antigravity' && view.source !== null) {
    parts.push(h('p', { class: 'quota-scope-note' }, [t('antigravityQuotaNote')]));
  }
  const extra = extraUsageParts(t, view.extraUsage);
  if (extra.length > 0) {
    parts.push(h('div', { class: 'extra-usage-row' }, [
      h('span', { class: 'extra-usage-title' }, [t('extraUsageTitle')]),
      ...extra.map((text) => h('span', { class: 'extra-usage-item' }, [text])),
    ]));
  }
  const meta: HTMLElement[] = [h('span', { class: 'card-measured' }, [measuredText(ctx, view.measuredAt)])];
  if (view.source !== null) {
    meta.push(h('span', { class: 'card-source' }, [t('sourceLabel', { source: t(USAGE_SOURCE_KEYS[view.source]) })]));
  }
  parts.push(h('div', { class: 'card-meta' }, meta));
  if (view.errorCode !== undefined) {
    parts.push(h('p', { class: 'card-reason' }, [t('errorDetail', { error: errorText(t, view.errorCode) })]));
  }
  return parts;
}

/** The automatic Grok Bot reading in one line: its number, or why there is none. */
function automaticBotLine(t: Translator, automatic: GrokBotAutoUsage | undefined, showUsed: boolean): string {
  if (automatic?.state === 'ok' && automatic.usedPercent !== null) {
    const shown = showUsed ? automatic.usedPercent : 100 - automatic.usedPercent;
    return `${t('grokBotTitle')} · ${shown}% ${t(showUsed ? 'unitUsed' : 'unitLeft')} · ${t('grokBotAutomatic')}`;
  }
  const key = automatic?.state === 'login-expired' ? 'grokBotAutoExpired' :
    automatic?.state === 'unavailable' ? 'grokBotAutoUnavailable' : 'grokBotAutoError';
  return `${t('grokBotTitle')} · ${t(key)}`;
}

export class UsageTab {
  readonly el: HTMLElement;
  private readonly listEl: HTMLElement;
  private readonly cards = new Map<string, HTMLElement>();
  private readonly pending = new Set<string>();
  private latestViews: readonly AccountView[] = [];
  private latestContext: RenderContext | null = null;
  private latestAutomatic?: GrokBotAutoUsage;
  private grokBotLink: GrokBotLink | null = null;
  readonly grokBot: GrokBotCard;

  constructor(private readonly deps: { api: Api; report(message: string): void }) {
    this.grokBot = new GrokBotCard(deps);
    this.listEl = h('div', { class: 'usage-list' });
    this.el = h('div', { class: 'usage-tab' }, [this.listEl]);
  }

  update(views: readonly AccountView[], ctx: RenderContext, settings: Settings = ctx.settings, automatic?: GrokBotAutoUsage): void {
    this.latestViews = views;
    this.latestContext = ctx;
    this.latestAutomatic = automatic;
    const { t } = ctx;
    if (views.length === 0) {
      // Nothing enabled: say so, and never show a lone Grok Bot card (DECISIONS 26.12.20).
      this.grokBotLink = null;
      this.cards.clear();
      syncChildren(this.listEl, [h('div', { class: 'usage-empty' }, [
        h('p', {}, [t('noActiveAccounts')]),
        h('p', {}, [t('addAccountHint')]),
      ])]);
      return;
    }
    // Grok Bot belongs to the Grok accounts: with none shown, there is no Bot card at all.
    const grokShown = views.some((view) => view.account.provider === 'grok');
    const link: GrokBotLink = grokShown ?
      linkGrokBot(views, grokBotReading(settings, ctx.now, automatic), this.grokBotLink) :
      { accountId: null, unified: false, manualAccountId: null };
    this.grokBotLink = grokShown ? link : null;
    // A unified Bot is the host account's weekly pool: a note replaces the Bot card there. When
    // another Grok account owns the manual slot (grok-link.ts), the card always sits on that
    // account with manual entry only, and the host gets a one-line automatic reading instead
    // (same rule as the taskbar). Otherwise the card follows the Bot's account as before.
    const manualId = link.manualAccountId ?? undefined;
    const hostOk = views.find((view) => view.account.id === link.accountId)?.state === 'ok';
    const unifiedShown = link.unified && hostOk;
    const groupAccountId = manualId ?? (unifiedShown ? undefined : link.accountId ?? undefined);
    const unifiedAccountId = unifiedShown ? link.accountId ?? undefined : undefined;
    const autoNoteAccountId = manualId !== undefined && !unifiedShown ? link.accountId ?? undefined : undefined;
    this.grokBot.update(settings, ctx, manualId !== undefined ? undefined : automatic);
    const standalone = groupAccountId === undefined && unifiedAccountId === undefined;
    this.grokBot.el.classList.toggle('is-grouped', !standalone);
    this.grokBot.el.classList.toggle('card', standalone);
    const seen = new Set<string>();
    const cards = views.map((view) => {
      seen.add(view.account.id);
      let card = this.cards.get(view.account.id);
      if (card === undefined) {
        card = h('article', { class: 'card usage-card', 'data-account-id': view.account.id });
        this.cards.set(view.account.id, card);
      }
      card.dataset.state = view.state;
      const content = cardContent(view, ctx);
      if (view.account.provider === 'codex') {
        const count = view.resetCreditsAvailable;
        const resetControls: HTMLElement[] = [
          h('span', { class: 'reset-credit-label' }, [
            count === undefined ? t('resetCreditUnknown') : t('resetCreditCount', { count }),
          ]),
        ];
        if (count !== undefined && count > 0) {
          const use = h('button', { type: 'button', class: 'reset-credit-button' }, [t('resetCreditUse')]);
          use.disabled = this.pending.has(view.account.id);
          use.addEventListener('click', () => this.redeem(view.account.id, use));
          resetControls.push(use);
        }
        const official = h('button', { type: 'button', class: 'reset-credit-link' }, [t('resetCreditUsagePage')]);
        official.addEventListener('click', () => {
          void this.deps.api.invoke('shell:open-external', { kind: 'link', key: 'codex-usage' });
        });
        resetControls.push(official);
        content.push(h('div', { class: 'reset-credit-row' }, resetControls));
      }
      if (view.account.id === groupAccountId) {
        content.push(this.grokBot.el);
        if (manualId !== undefined) content.push(h('p', { class: 'grok-unified-note' }, [t('grokBotOtherAccount')]));
      }
      if (view.account.id === autoNoteAccountId) {
        content.push(h('p', { class: 'grok-unified-note' }, [automaticBotLine(t, automatic, settings.showUsedPercent)]));
      }
      if (view.account.id === unifiedAccountId) content.push(h('p', { class: 'grok-unified-note' }, [t('grokUnifiedNote')]));
      card.replaceChildren(...content);
      return card;
    });
    for (const id of [...this.cards.keys()]) if (!seen.has(id)) this.cards.delete(id);
    syncChildren(this.listEl, standalone && grokShown ? [this.grokBot.el, ...cards] : cards);
  }

  private redeem(accountId: string, button: HTMLButtonElement): void {
    if (this.pending.has(accountId)) return;
    this.pending.add(accountId);
    button.disabled = true;
    void this.deps.api.invoke('usage:redeem-reset-credit', { accountId }).then((result) => {
      const t = this.latestContext?.t;
      if (t === undefined) return;
      if (!result.ok) { this.deps.report(t('resetCreditUnavailable')); return; }
      const key = {
        reset: 'resetCreditSuccess', cancelled: 'resetCreditCancelled', unavailable: 'resetCreditUnavailable',
        nothingToReset: 'resetCreditNothingToReset', noCredit: 'resetCreditNoCredit', alreadyRedeemed: 'resetCreditAlreadyRedeemed',
      } as const;
      this.deps.report(t(key[result.value]));
    }).catch(() => this.deps.report(this.latestContext?.t('resetCreditUnavailable') ?? '')).finally(() => {
      this.pending.delete(accountId);
      if (this.latestContext !== null) this.update(this.latestViews, this.latestContext, this.latestContext.settings, this.latestAutomatic);
    });
  }
}
