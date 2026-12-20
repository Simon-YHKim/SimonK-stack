import { randomBytes } from 'node:crypto';
import { resolveLocale } from '../../shared/i18n';
import {
  clampWidgetSize,
  type EventChannel,
  type EventContract,
  type ExternalLinkKey,
  type OpenExternalRequest,
  type PlacementPreview,
  type RendererReadyRequest,
  type ResetCreditResult,
  type ResizeWidgetRequest,
  type ShowPaceBubbleRequest,
} from '../../shared/ipc';
import { GROK_BOT_MAX_RESET_AHEAD_MS } from '../../shared/grok-bot';
import { applySettingsPatch, type Material, type PlacementMode, type Settings } from '../../shared/settings';
import {
  PROVIDER_IDS,
  PROVIDER_TRAITS,
  toAccountDTO,
  type Account,
  type AccountDTO,
  type AccountIdentityInfo,
  type AppStateSnapshot,
  type ClaudeBridgeStatus,
  type CliStatusDTO,
  type ErrorCode,
  type Locale,
  type LoginState,
  type ModelNewsHealth,
  type ModelNotice,
  type PopupTab,
  type ProviderId,
  type RefreshStatus,
  type ThemeTokens,
  type UsageSnapshot,
} from '../../shared/types';
import { maskSecrets } from '../../shared/mask';
import type { GrokBotAutoUsage } from '../../shared/grok-bot';
import { applyFetchFailure, createEmptySnapshot, staleAfterMs } from '../../shared/usage';
import { IpcHandlerError } from '../ipc/dispatch';
import type { Logger } from '../log';
import { createLoginManager, type LoginManager } from '../login';
import { profileDirFor } from '../paths';
import type { Autostart } from '../platform/autostart';
import type { ProviderRegistry } from '../providers/registry';
import { ProviderError, type CliInfo } from '../providers/types';
import { SOURCE_BY_PROVIDER, createScheduler, type FetchOutcome, type Scheduler, type SchedulerOptions } from '../scheduler';
import type { AppStore } from '../store';
import { moveAccount, renumberAccounts } from '../store/accounts';
import { sanitizeSnapshot } from './sanitize';

export const MAX_ACCOUNTS = 24;
export const CLI_DETECT_TIMEOUT_MS = 15_000;
export const REDETECT_MIN_INTERVAL_MS = 30_000;
export const IDENTITY_MAX_AGE_MS = 30 * 60_000;
export const STALE_CHECK_INTERVAL_MS = 30_000;

/** Failures that normally clear on the next refresh (DECISIONS 26.09.30 16:50, commit 1d70eba). */
export const TRANSIENT_ERROR_CODES: ReadonlySet<ErrorCode> = new Set<ErrorCode>(['timeout', 'network', 'provider-error', 'rate-limited']);

/**
 * Transient failures while the last good reading is still fresh keep that reading untouched instead
 * of flipping the account to an error (26.09.28: 34 one-off Codex timeouts, each fine 30–60 s later,
 * each shown as a dimmed ⚠ card). Every such failure inside the freshness window is ridden out, not
 * only the first. Nothing new is claimed: the values, measuredAt and lastSuccessAt stay the real
 * last measurement; once it ages past staleAfterMs markStale shows it as stale and the next failure
 * shows the error. A used reset or a new sign-in marks the reading stale first, so it never
 * qualifies.
 */
export function keepsReadingThroughBlip(
  previous: UsageSnapshot | undefined,
  failed: UsageSnapshot,
  now: number,
  refreshIntervalSec: number,
): boolean {
  return (
    previous !== undefined &&
    previous.accountId === failed.accountId &&
    previous.state === 'ok' &&
    previous.windows.length > 0 &&
    previous.lastSuccessAt !== null &&
    failed.errorCode !== undefined &&
    TRANSIENT_ERROR_CODES.has(failed.errorCode) &&
    now - previous.lastSuccessAt <= staleAfterMs(refreshIntervalSec)
  );
}

/** The manual Grok Bot record in settings; it belongs to a Grok account (DECISIONS 26.12.20). */
const GROK_BOT_SETTING_KEYS = [
  'grokBotUsedPercent',
  'grokBotRecordedAt',
  'grokBotResetAt',
  'grokBotOnDemandSpentCents',
  'grokBotOnDemandLimitCents',
] as const satisfies readonly (keyof Settings)[];

/** Providers without isolated profiles accept a limited number of accounts (PROVIDER_TRAITS). */
export function providerIsFull(accounts: readonly Account[], provider: ProviderId): boolean {
  const max = PROVIDER_TRAITS[provider].maxAccounts;
  return max !== null && accounts.filter((a) => a.provider === provider).length >= max;
}

export interface WindowsPort {
  togglePopup(): void;
  showPopup(tab: PopupTab | null, focus: boolean): void;
  hidePopup(): void;
  setPopupLock(locked: boolean): void;
  resizeWidget(size: ResizeWidgetRequest): void;
  showPaceBubble?(alert: ShowPaceBubbleRequest & { label: string }): void;
  /** Re-places the widget with unsaved offsets; null returns to the saved settings. */
  previewPlacement(patch: PlacementPreview | null): void;
  showWidget(): void;
  applySettings(settings: Settings, theme: ThemeTokens): void;
  broadcast<E extends EventChannel>(channel: E, payload: EventContract[E]): void;
}

export interface ThemePort {
  current(): ThemeTokens;
  setMaterial(material: Material): ThemeTokens;
}

export interface AppControllerDeps {
  store: AppStore;
  registry: ProviderRegistry;
  windows: WindowsPort;
  theme: ThemePort;
  autostart: Autostart;
  openExternal(url: string): Promise<void>;
  systemLocale: string;
  profilesRoot: string;
  logger: Logger;
  externalLinks: Readonly<Partial<Record<ExternalLinkKey, string>>>;
  now?: () => number;
  newAccountId?: () => string;
  onRendererReady?(request: RendererReadyRequest): void;
  onSnapshot?(snapshot: AppStateSnapshot): void;
  onAuthRequired?(account: Pick<Account, 'id' | 'provider' | 'label'>): void;
  confirmResetCredit?(input: { label: string; emailMasked?: string; availableCount: number; expiresAt: number | null; locale: Locale }): Promise<boolean>;
  dismissModelNotice?(provider: ProviderId): Promise<void>;
  refreshGrokBot?(): Promise<void>;
  /**
   * Starts (true) or stops (false) the Grok Bot lookup. The controller keeps it on only while an
   * enabled Grok account exists (DECISIONS 26.12.20).
   */
  setGrokBotActive?(active: boolean): void;
  scheduler?: Partial<Pick<SchedulerOptions, 'timeoutMs' | 'manualMinIntervalMs' | 'resumeDelayMs' | 'random'>>;
  loginTimeoutMs?: number;
}

export interface CliSummary {
  found: boolean;
  version?: string;
  errorCode?: ErrorCode;
}

export type AppController = ReturnType<typeof createAppController>;

function errorCodeOf(error: unknown): ErrorCode {
  return error instanceof ProviderError ? error.code : 'internal';
}

export function createAppController(deps: AppControllerDeps) {
  const { store, registry, windows, logger } = deps;
  const now = deps.now ?? Date.now;
  const newAccountId = deps.newAccountId ?? (() => randomBytes(9).toString('base64url'));

  let settings: Settings = store.getSettings();
  let locale: Locale = resolveLocale(settings.language, deps.systemLocale);
  let theme: ThemeTokens = deps.theme.current();
  let refresh: RefreshStatus = { inFlight: false, accountIds: [], lastRunAt: null, nextRunAt: null };
  const usage = new Map<string, UsageSnapshot>();
  const identities = new Map<string, AccountIdentityInfo & { at: number }>();
  const needsIdentity = new Set<string>();
  const authAlerted = new Set<string>();
  const redeeming = new Set<string>();
  const cli: Record<ProviderId, CliInfo | null> = { claude: null, codex: null, grok: null, antigravity: null };
  const lastDetectAt: Record<ProviderId, number> = { claude: 0, codex: 0, grok: 0, antigravity: 0 };
  const detecting = new Set<ProviderId>();
  let effectivePlacementMode: PlacementMode | null = null;
  let modelNotices: ModelNotice[] = [];
  let modelNewsHealth: ModelNewsHealth = { checkedAt: null, sources: 0, failing: [] };
  let grokBotAuto: GrokBotAutoUsage | undefined;
  /** Whether the Grok Bot lookup was told to run (setGrokBotActive). */
  let grokBotActive = false;
  let broadcastPending = false;
  let stopped = false;
  /** Set by stop() and never cleared: a start() still awaiting must not revive the scheduler. */
  let disposed = false;
  let staleTimer: ReturnType<typeof setInterval> | null = null;
  /** Runs tasks one at a time so none works from state another already replaced. */
  const serialQueue = () => {
    let tail: Promise<unknown> = Promise.resolve();
    return <T>(task: () => Promise<T>): Promise<T> => {
      const next = tail.then(task, task);
      tail = next.catch(() => undefined);
      return next;
    };
  };
  /** Account list changes. */
  const serialized = serialQueue();
  /** Settings changes: a patch is applied to the settings the previous change committed. */
  const settingsQueue = serialQueue();

  // -------------------------------------------------------------------------
  // Snapshot + broadcast

  const loginStateFor = (account: Account): LoginState => {
    if (login.isActive(account.id)) return 'logging-in';
    const info = cli[account.provider];
    if (info !== null && !info.found) return 'cli-missing';
    return identities.get(account.id)?.loginState ?? 'unknown';
  };

  const dtoFor = (account: Account): AccountDTO => {
    const identity = identities.get(account.id);
    const info: AccountIdentityInfo = { loginState: loginStateFor(account) };
    if (identity?.emailMasked !== undefined) info.emailMasked = identity.emailMasked;
    if (identity?.plan !== undefined) info.plan = identity.plan;
    return toAccountDTO(account, info);
  };

  const cliDto = (provider: ProviderId): CliStatusDTO => {
    const info = cli[provider];
    if (info === null || detecting.has(provider)) return { state: 'unknown' };
    if (!info.found) return { state: 'missing' };
    return info.version === undefined ? { state: 'found' } : { state: 'found', version: info.version };
  };

  const snapshot = (): AppStateSnapshot => {
    const accounts = store.getAccounts();
    return {
      locale,
      settings: { ...settings },
      accounts: accounts.map(dtoFor),
      usage: accounts
        .map((account) => usage.get(account.id))
        .filter((entry): entry is UsageSnapshot => entry !== undefined)
        .map((entry) => ({ ...entry, windows: entry.windows.map((w) => ({ ...w })) })),
      refresh: { ...refresh, accountIds: [...refresh.accountIds] },
      theme: { ...theme },
      cli: { claude: cliDto('claude'), codex: cliDto('codex'), grok: cliDto('grok'), antigravity: cliDto('antigravity') },
      modelNotices: modelNotices.map((notice) => ({ ...notice })),
      modelNewsHealth: { ...modelNewsHealth, failing: modelNewsHealth.failing.map((entry) => ({ ...entry })) },
      ...(grokBotAuto === undefined ? {} : { grokBotAuto: { ...grokBotAuto } }),
      effectivePlacementMode,
    };
  };

  /** Coalesces changes made in the same tick into one state:changed (V1-39). */
  const scheduleBroadcast = (): void => {
    if (broadcastPending || stopped) return;
    broadcastPending = true;
    queueMicrotask(() => {
      broadcastPending = false;
      if (stopped) return;
      const snap = snapshot();
      windows.broadcast('state:changed', snap);
      deps.onSnapshot?.(snap);
    });
  };

  // -------------------------------------------------------------------------
  // CLI detection, identity, usage

  const detectProvider = async (provider: ProviderId): Promise<void> => {
    lastDetectAt[provider] = now();
    try {
      const info = await registry.get(provider).detectCli(AbortSignal.timeout(CLI_DETECT_TIMEOUT_MS));
      const clean: CliInfo = { found: info.found === true };
      if (typeof info.version === 'string') clean.version = info.version.slice(0, 64);
      if (info.errorCode !== undefined) clean.errorCode = info.errorCode;
      cli[provider] = clean;
    } catch (error) {
      logger.warn('detectCli failed', { provider, error });
      cli[provider] = { found: false, errorCode: errorCodeOf(error) };
    }
  };

  const redetectMissing = async (providers: readonly ProviderId[]): Promise<void> => {
    const due = providers.filter(
      (provider) => cli[provider]?.found !== true && now() - lastDetectAt[provider] >= REDETECT_MIN_INTERVAL_MS,
    );
    if (due.length === 0) return;
    await Promise.all(due.map(detectProvider));
    scheduleBroadcast();
  };

  /** Adapters already mask; masking again is a cheap guard against a raw address slipping through. */
  const setIdentity = (accountId: string, info: AccountIdentityInfo): void => {
    const safe: AccountIdentityInfo = { loginState: info.loginState };
    if (typeof info.emailMasked === 'string') safe.emailMasked = maskSecrets(info.emailMasked).slice(0, 128);
    if (typeof info.plan === 'string') safe.plan = maskSecrets(info.plan).slice(0, 64);
    identities.set(accountId, { ...safe, at: now() });
  };

  const fetchFor = async (account: Account, signal: AbortSignal): Promise<FetchOutcome> => {
    const info = cli[account.provider];
    const base = { accountId: account.id, provider: account.provider, source: SOURCE_BY_PROVIDER[account.provider] };
    // A running login owns the profile; never start a second CLI process against it.
    if (login.isActive(account.id)) {
      return { snapshot: createEmptySnapshot({ ...base, state: 'loading' }), skipped: true };
    }
    if (info !== null && !info.found) {
      return { snapshot: createEmptySnapshot({ ...base, state: 'unavailable', errorCode: info.errorCode ?? 'cli-not-found' }) };
    }
    const adapter = registry.get(account.provider);
    const identity = identities.get(account.id);
    // Identity runs inside the scheduler slot so a provider never has two CLI processes at once.
    if (needsIdentity.has(account.id) || identity === undefined || now() - identity.at > IDENTITY_MAX_AGE_MS) {
      try {
        const result = await adapter.getIdentity({ ...account }, signal);
        const next: AccountIdentityInfo = { loginState: result.loggedIn ? 'logged-in' : 'logged-out' };
        if (result.emailMasked !== undefined) next.emailMasked = result.emailMasked;
        if (result.plan !== undefined) next.plan = result.plan;
        setIdentity(account.id, next);
        needsIdentity.delete(account.id);
        scheduleBroadcast();
      } catch (error) {
        if (signal.aborted) throw error;
        logger.warn('getIdentity failed', { provider: account.provider, error });
        setIdentity(account.id, { loginState: 'unknown' });
      }
    }
    // Identity is the one source of truth for sign-in: a confirmed logged-out account stays
    // logged-out until identity is re-read (age, login, manual refresh), whatever usage would say.
    if (identities.get(account.id)?.loginState === 'logged-out') {
      return { snapshot: createEmptySnapshot({ ...base, state: 'logged-out', errorCode: 'not-logged-in' }) };
    }
    return { snapshot: await adapter.fetchUsage({ ...account }, signal) };
  };

  const onResult = (account: Account, raw: UsageSnapshot): void => {
    if (store.getAccount(account.id) === undefined) return;
    const clean = sanitizeSnapshot(account, raw);
    const previous = usage.get(account.id);
    if (clean.state === 'error' && keepsReadingThroughBlip(previous, clean, now(), settings.refreshIntervalSec)) {
      // The last good reading is still fresh; the next refresh (with back-off) retries. Stale
      // marking takes over if the failures outlast the freshness window.
      scheduleBroadcast();
      return;
    }
    const merged = clean.state === 'error' ? applyFetchFailure(previous, clean) : clean;
    usage.set(account.id, merged);
    const identity = identities.get(account.id);
    if (clean.state === 'logged-out' && identity?.loginState !== 'logged-out') {
      setIdentity(account.id, { loginState: 'logged-out' });
    } else if (clean.state === 'ok' && identity?.loginState !== 'logged-in') {
      needsIdentity.add(account.id);
    }
    if (clean.state === 'ok') authAlerted.delete(account.id);
    if (clean.state === 'logged-out' && !stopped && !authAlerted.has(account.id) && deps.onAuthRequired !== undefined) {
      authAlerted.add(account.id);
      try {
        deps.onAuthRequired({ id: account.id, provider: account.provider, label: account.label });
      } catch (error) {
        logger.warn('auth-required alert failed', { provider: account.provider, error });
      }
    }
    scheduleBroadcast();
  };

  const markStale = (): void => {
    const threshold = staleAfterMs(settings.refreshIntervalSec);
    const at = now();
    let changed = false;
    for (const [id, entry] of usage) {
      if (entry.state === 'ok' && entry.lastSuccessAt !== null && at - entry.lastSuccessAt > threshold) {
        usage.set(id, { ...entry, state: 'stale' });
        changed = true;
      }
    }
    if (changed) scheduleBroadcast();
  };

  const scheduler: Scheduler = createScheduler({
    listAccounts: () => store.getAccounts(),
    intervalSec: () => settings.refreshIntervalSec,
    fetch: fetchFor,
    onResult,
    onStatus: (status) => {
      refresh = status;
      scheduleBroadcast();
    },
    logger: logger.child('scheduler'),
    now,
    ...deps.scheduler,
  });

  const login: LoginManager = createLoginManager({
    getAccount: (id) => store.getAccount(id),
    adapterFor: (provider) => registry.get(provider),
    emit: (message) => windows.broadcast('login:event', message),
    onStarted: () => scheduleBroadcast(),
    onSettled: ({ accountId, event }) => {
      if (event.type === 'success') {
        authAlerted.delete(accountId);
        // A new sign-in may be a different account: earlier readings no longer count as fresh.
        const previous = usage.get(accountId);
        if (previous?.state === 'ok') usage.set(accountId, { ...previous, state: 'stale' });
        const info: AccountIdentityInfo = { loginState: 'logged-in' };
        if (event.emailMasked !== undefined) info.emailMasked = event.emailMasked;
        if (event.plan !== undefined) info.plan = event.plan;
        setIdentity(accountId, info);
        needsIdentity.add(accountId);
        void scheduler.refreshNow(accountId);
      }
      scheduleBroadcast();
    },
    allowedHosts: (provider) => registry.get(provider).loginUrlHosts,
    logger: logger.child('login'),
    now,
    ...(deps.loginTimeoutMs === undefined ? {} : { timeoutMs: deps.loginTimeoutMs }),
  });

  // -------------------------------------------------------------------------
  // Helpers for handlers

  const requireAccount = (accountId: string): Account => {
    const account = store.getAccount(accountId);
    if (account === undefined) throw new IpcHandlerError('not-found');
    return account;
  };

  const persistAccounts = async (next: readonly Account[]): Promise<void> => {
    try {
      await store.saveAccounts(next);
    } catch (error) {
      logger.error('saving accounts failed', { error });
      throw new IpcHandlerError('internal');
    }
  };

  const applySettings = async (next: Settings): Promise<Settings> => {
    const previous = settings;
    if (next.openAtLogin !== previous.openAtLogin) {
      try {
        deps.autostart.setEnabled(next.openAtLogin);
      } catch (error) {
        logger.error('autostart registration failed', { error });
        throw new IpcHandlerError('internal');
      }
    }
    try {
      await store.saveSettings(next);
    } catch (error) {
      logger.error('saving settings failed', { error });
      if (next.openAtLogin !== previous.openAtLogin) {
        // Keep the registration matching the settings that stay in effect.
        try {
          deps.autostart.setEnabled(previous.openAtLogin);
        } catch (rollbackError) {
          logger.error('autostart rollback failed', { error: rollbackError });
        }
      }
      throw new IpcHandlerError('internal');
    }
    settings = store.getSettings();
    locale = resolveLocale(settings.language, deps.systemLocale);
    if (settings.material !== previous.material) theme = deps.theme.setMaterial(settings.material);
    if (settings.refreshIntervalSec !== previous.refreshIntervalSec) scheduler.reschedule();
    windows.applySettings(settings, theme);
    scheduleBroadcast();
    return { ...settings };
  };

  // -------------------------------------------------------------------------
  // Grok Bot binding (DECISIONS 26.12.20): the Bot meter belongs to the Grok accounts. Without an
  // enabled Grok account there is no lookup and no reading, so nothing can keep a Bot tile alive.

  const setGrokBotActive = (active: boolean): void => {
    if (active === grokBotActive) return;
    grokBotActive = active;
    deps.setGrokBotActive?.(active);
  };

  const syncGrokBot = (): void => {
    const bound = !disposed && store.getAccounts().some((account) => account.provider === 'grok' && account.enabled);
    if (!bound && grokBotAuto !== undefined) {
      grokBotAuto = undefined;
      scheduleBroadcast();
    }
    setGrokBotActive(bound);
  };

  /**
   * The manual Bot record (percent, reset, on-demand amounts) belongs to a Grok account too. Once
   * no Grok account is left at all it is cleared; a switched-off account keeps it.
   */
  const clearOrphanGrokBotRecord = (reason: 'startup' | 'account-removed'): Promise<void> =>
    settingsQueue(async () => {
      if (store.getAccounts().some((account) => account.provider === 'grok')) return;
      if (GROK_BOT_SETTING_KEYS.every((key) => settings[key] === null)) return;
      const cleared: Settings = { ...settings };
      for (const key of GROK_BOT_SETTING_KEYS) cleared[key] = null;
      await applySettings(cleared);
      logger.info('grok bot record cleared without a grok account', { reason });
    }).catch((error: unknown) => logger.warn('clearing the grok bot record failed', { reason, error }));

  const bridgeCall = async (run: () => Promise<ClaudeBridgeStatus>): Promise<ClaudeBridgeStatus> => {
    try {
      return await run();
    } catch (error) {
      logger.warn('claude bridge call failed', { error });
      throw new IpcHandlerError('internal', errorCodeOf(error));
    }
  };

  // -------------------------------------------------------------------------
  // Public surface

  return {
    async start(): Promise<void> {
      if (disposed) return;
      const accounts = store.getAccounts();
      await Promise.all(
        accounts.map(async (account) => {
          try {
            await registry.get(account.provider).ensureProfileDir({ ...account });
          } catch (error) {
            logger.warn('ensureProfileDir failed', { provider: account.provider, error });
          }
        }),
      );
      if (disposed) return;
      await Promise.all(PROVIDER_IDS.map(detectProvider));
      if (disposed) return;
      for (const account of accounts) {
        if (account.enabled && !usage.has(account.id)) {
          usage.set(
            account.id,
            createEmptySnapshot({
              accountId: account.id,
              provider: account.provider,
              source: SOURCE_BY_PROVIDER[account.provider],
              state: 'loading',
            }),
          );
        }
      }
      if (deps.autostart.supported) {
        await settingsQueue(async () => {
          const entry = deps.autostart.entryState();
          if (entry === null) return;
          if (entry === 'absent' && settings.openAtLogin) {
            // The saved "on" has no entry for this executable: it still names another copy (dev
            // build, previous install folder) or was never written. Register this one; an entry
            // switched off in Task Manager reads as 'disabled' and is left alone below.
            try {
              deps.autostart.setEnabled(true);
              logger.info('autostart re-registered for this executable');
            } catch (error) {
              logger.warn('autostart re-registration failed', { error });
            }
            return;
          }
          const registered = entry === 'enabled';
          if (registered === settings.openAtLogin) return;
          // The registry (e.g. Task Manager) is the truth; never re-enable a switched-off entry.
          settings = { ...settings, openAtLogin: registered };
          await store.saveSettings(settings).catch((error: unknown) => logger.warn('saving settings failed', { error }));
        });
      }
      if (disposed) return;
      await clearOrphanGrokBotRecord('startup');
      if (disposed) return;
      stopped = false;
      scheduler.start();
      staleTimer = setInterval(markStale, STALE_CHECK_INTERVAL_MS);
      syncGrokBot();
      scheduleBroadcast();
    },

    stop(): void {
      disposed = true;
      stopped = true;
      setGrokBotActive(false);
      login.cancelAll();
      scheduler.stop();
      if (staleTimer !== null) clearInterval(staleTimer);
      staleTimer = null;
    },

    snapshot,
    setModelNotices(notices: ModelNotice[]): void {
      modelNotices = notices.map((notice) => ({ ...notice }));
      scheduleBroadcast();
    },
    setModelNewsHealth(health: ModelNewsHealth): void {
      modelNewsHealth = { ...health, failing: health.failing.map((entry) => ({ ...entry })) };
      scheduleBroadcast();
    },
    async openModelNotice(provider: ProviderId): Promise<void> {
      const notice = modelNotices.find((item) => item.provider === provider);
      if (notice === undefined) return;
      await deps.openExternal(notice.url);
      await deps.dismissModelNotice?.(provider);
    },
    showPaceBubble(request: ShowPaceBubbleRequest): null {
      const account = store.getAccounts().find((entry) => entry.id === request.accountId && entry.enabled);
      const reading = usage.get(request.accountId);
      if (account !== undefined && reading?.state === 'ok' && reading.measuredAt !== null &&
        now() - reading.measuredAt <= 5 * 60_000) {
        windows.showPaceBubble?.({ ...request, label: account.label });
      }
      return null;
    },
    markStale,
    getSettings: (): Settings => ({ ...settings }),
    getLocale: (): Locale => locale,
    setGrokBotAuto(value: GrokBotAutoUsage): void {
      // A late answer from a lookup that was switched off belongs to no Grok account.
      if (!grokBotActive) return;
      grokBotAuto = { ...value };
      scheduleBroadcast();
    },
    cliSummary: (): Record<ProviderId, CliSummary | null> => ({
      claude: cli.claude === null ? null : { ...cli.claude },
      codex: cli.codex === null ? null : { ...cli.codex },
      grok: cli.grok === null ? null : { ...cli.grok },
      antigravity: cli.antigravity === null ? null : { ...cli.antigravity },
    }),

    suspend: (): void => scheduler.suspend(),
    resume: (): void => scheduler.resume(),
    setOnBattery: (onBattery: boolean): void => scheduler.setOnBattery(onBattery),

    onThemeChanged(tokens: ThemeTokens): void {
      const materialChanged = tokens.effectiveMaterial !== theme.effectiveMaterial;
      theme = tokens;
      if (materialChanged) windows.applySettings(settings, theme);
      windows.broadcast('theme:changed', { ...tokens });
    },

    onRendererReady(request: RendererReadyRequest): null {
      deps.onRendererReady?.(request);
      return null;
    },

    updateSettings(patch: Partial<Settings>): Promise<Settings> {
      return settingsQueue(() => {
        if ('grokBotRecordedAt' in patch) throw new IpcHandlerError('invalid-request');
        const at = now();
        const resetAt = patch.grokBotResetAt;
        // The entered weekly reset must lie ahead, within the longest possible weekly window.
        if (resetAt !== undefined && resetAt !== null && (resetAt < at - 60_000 || resetAt - at > GROK_BOT_MAX_RESET_AHEAD_MS)) {
          throw new IpcHandlerError('invalid-request');
        }
        // A manual quota entry is timestamped by main, so the UI cannot present an old
        // reading as a fresh automatic measurement. Other settings preserve its timestamp.
        let next: Partial<Settings> = patch;
        if ('grokBotUsedPercent' in patch) {
          const cleared = patch.grokBotUsedPercent === null;
          next = { ...patch, grokBotRecordedAt: cleared ? null : at };
          // A reset that has already passed belonged to the previous reading.
          if (cleared || (!('grokBotResetAt' in patch) && settings.grokBotResetAt !== null && settings.grokBotResetAt <= at)) {
            next.grokBotResetAt = null;
          }
        }
        return applySettings(applySettingsPatch(settings, next));
      });
    },

    listAccounts: (): AccountDTO[] => store.getAccounts().map(dtoFor),

    addAccount: (provider: ProviderId, label: string): Promise<AccountDTO> =>
      serialized(async () => {
        if (store.getAccounts().length >= MAX_ACCOUNTS || providerIsFull(store.getAccounts(), provider)) {
          throw new IpcHandlerError('conflict');
        }
        const id = newAccountId();
        if (store.getAccount(id) !== undefined) throw new IpcHandlerError('conflict');
        let profileDir: string;
        try {
          profileDir = profileDirFor(deps.profilesRoot, provider, id);
        } catch {
          throw new IpcHandlerError('internal');
        }
        const account: Account = { id, provider, label, enabled: true, order: Number.MAX_SAFE_INTEGER, profileDir, createdAt: now() };
        try {
          await registry.get(provider).ensureProfileDir({ ...account });
        } catch (error) {
          logger.error('ensureProfileDir failed', { provider, error });
          throw new IpcHandlerError('internal', errorCodeOf(error));
        }
        // Re-read after the await: the list on disk is the one to extend.
        const accounts = store.getAccounts();
        if (accounts.length >= MAX_ACCOUNTS || providerIsFull(accounts, provider) || accounts.some((a) => a.id === id)) {
          throw new IpcHandlerError('conflict');
        }
        await persistAccounts(renumberAccounts([...accounts, account]));
        needsIdentity.add(id);
        usage.set(id, createEmptySnapshot({ accountId: id, provider, source: SOURCE_BY_PROVIDER[provider], state: 'loading' }));
        scheduler.sync();
        syncGrokBot();
        scheduleBroadcast();
        return dtoFor(requireAccount(id));
      }),

    removeAccount: (accountId: string): Promise<null> =>
      serialized(async () => {
        const account = requireAccount(accountId);
        if (redeeming.has(accountId)) throw new IpcHandlerError('busy');
        login.cancelForAccount(accountId);
        scheduler.cancel(accountId);
        try {
          await registry.get(account.provider).removeProfile({ ...account });
        } catch (error) {
          logger.error('removeProfile failed', { provider: account.provider, error });
          throw new IpcHandlerError('internal', errorCodeOf(error));
        }
        // If this save fails the account stays listed (store memory follows disk) and removal can be retried.
        await persistAccounts(renumberAccounts(store.getAccounts().filter((a) => a.id !== accountId)));
        usage.delete(accountId);
        identities.delete(accountId);
        needsIdentity.delete(accountId);
        authAlerted.delete(accountId);
        scheduler.sync();
        // Everything bound to a deleted Grok account goes with it: the Bot lookup and reading,
        // and the manual Bot record once no Grok account is left.
        syncGrokBot();
        if (account.provider === 'grok') await clearOrphanGrokBotRecord('account-removed');
        scheduleBroadcast();
        return null;
      }),

    renameAccount: (accountId: string, label: string): Promise<AccountDTO> =>
      serialized(async () => {
        requireAccount(accountId);
        await persistAccounts(store.getAccounts().map((a) => (a.id === accountId ? { ...a, label } : a)));
        scheduleBroadcast();
        return dtoFor(requireAccount(accountId));
      }),

    toggleAccount: (accountId: string, enabled: boolean): Promise<AccountDTO> =>
      serialized(async () => {
        const account = requireAccount(accountId);
        if (account.enabled !== enabled) {
          if (!enabled) scheduler.cancel(accountId);
          await persistAccounts(store.getAccounts().map((a) => (a.id === accountId ? { ...a, enabled } : a)));
          if (enabled && !usage.has(accountId)) {
            usage.set(
              accountId,
              createEmptySnapshot({ accountId, provider: account.provider, source: SOURCE_BY_PROVIDER[account.provider], state: 'loading' }),
            );
          }
          scheduler.sync();
          syncGrokBot();
          scheduleBroadcast();
        }
        return dtoFor(requireAccount(accountId));
      }),

    /** Moves an account past its neighbour of the same provider (the accounts tab groups by provider). */
    reorderAccount: (accountId: string, direction: 'up' | 'down'): Promise<AccountDTO[]> =>
      serialized(async () => {
        const moved = moveAccount(store.getAccounts(), accountId, direction, { sameProvider: true });
        if (moved === null) throw new IpcHandlerError('not-found');
        await persistAccounts(moved);
        scheduleBroadcast();
        return store.getAccounts().map(dtoFor);
      }),

    startLogin(accountId: string): { sessionId: string } {
      const account = requireAccount(accountId);
      const info = cli[account.provider];
      if (info !== null && !info.found) throw new IpcHandlerError('conflict', info.errorCode ?? 'cli-not-found');
      scheduler.cancel(accountId);
      return login.start(accountId);
    },

    cancelLogin(sessionId: string): null {
      if (!login.cancel(sessionId)) throw new IpcHandlerError('not-found');
      return null;
    },

    async submitLoginPaste(sessionId: string, text: string): Promise<null> {
      try {
        await login.submitPaste(sessionId, text);
      } catch (error) {
        if (error instanceof IpcHandlerError) throw error;
        logger.warn('submitPaste failed', { error });
        throw new IpcHandlerError('internal', errorCodeOf(error));
      }
      return null;
    },

    refreshNow(accountId: string | null): Promise<null> {
      const accounts = store.getAccounts();
      if (accountId !== null && !accounts.some((a) => a.id === accountId)) {
        return Promise.reject(new IpcHandlerError('not-found'));
      }
      const targets = accounts.filter((a) => a.enabled && (accountId === null || a.id === accountId));
      // A manual refresh re-checks sign-in for accounts the gate keeps logged-out.
      for (const account of targets) {
        if (identities.get(account.id)?.loginState === 'logged-out') needsIdentity.add(account.id);
      }
      const providers = [...new Set(targets.map((a) => a.provider))];
      // Respond immediately; progress shows through refresh status in state:changed.
      void redetectMissing(providers)
        .catch((error: unknown) => logger.warn('redetect failed', { error }))
        .then(() => scheduler.refreshNow(accountId));
      if (accountId === null && grokBotActive) void deps.refreshGrokBot?.();
      return Promise.resolve(null);
    },

    async redeemResetCredit(accountId: string): Promise<ResetCreditResult> {
      const account = store.getAccounts().find((item) => item.id === accountId);
      if (account === undefined || account.provider !== 'codex' || !account.enabled) throw new IpcHandlerError('not-found');
      if (redeeming.has(accountId)) throw new IpcHandlerError('busy');
      const adapter = registry.get('codex');
      if (adapter.redeemResetCredit === undefined || deps.confirmResetCredit === undefined) return 'unavailable';
      redeeming.add(accountId);
      scheduler.cancel(accountId);
      try {
        const result = await adapter.redeemResetCredit({ ...account }, (offer) => {
          const current = store.getAccounts().find((item) => item.id === accountId);
          if (current === undefined || !current.enabled || current.provider !== 'codex') return Promise.resolve(false);
          return deps.confirmResetCredit!({ label: current.label, emailMasked: identities.get(accountId)?.emailMasked,
            availableCount: offer.availableCount, expiresAt: offer.expiresAt, locale });
        }, new AbortController().signal);
        if (result === 'reset' || result === 'noCredit' || result === 'alreadyRedeemed') {
          const previous = usage.get(accountId);
          if (previous !== undefined) {
            const next = { ...previous };
            delete next.resetCreditsAvailable;
            // A used reset makes the stored windows wrong: show them as stale, which also keeps
            // a failing follow-up read from riding them out as a fresh 'ok' (keepsReadingThroughBlip).
            if (result === 'reset' && next.state === 'ok') next.state = 'stale';
            usage.set(accountId, next);
            scheduleBroadcast();
          }
          void scheduler.refreshNow(accountId);
        }
        return result;
      } catch (error) {
        logger.warn('codex reset redemption failed', { accountId, code: errorCodeOf(error) });
        throw new IpcHandlerError('internal', errorCodeOf(error));
      } finally {
        redeeming.delete(accountId);
      }
    },

    async openExternal(request: OpenExternalRequest): Promise<null> {
      let url: string | undefined;
      if (request.kind === 'link') {
        url = deps.externalLinks[request.key];
        if (url === undefined) throw new IpcHandlerError('not-found');
      } else {
        if (!login.isOpenableUrl(request.sessionId, request.url)) throw new IpcHandlerError('invalid-request');
        url = request.url;
      }
      try {
        await deps.openExternal(url);
      } catch (error) {
        logger.warn('openExternal failed', { error });
        throw new IpcHandlerError('internal');
      }
      return null;
    },

    togglePopup: (): null => (windows.togglePopup(), null),
    showPopup: (tab: PopupTab | null): null => (windows.showPopup(tab, true), null),
    hidePopup: (): null => (windows.hidePopup(), null),
    setPopupLock: (locked: boolean): null => (windows.setPopupLock(locked), null),
    resizeWidget: (request: ResizeWidgetRequest): null => (windows.resizeWidget(clampWidgetSize(request)), null),
    previewPlacement: (patch: PlacementPreview | null): null => (windows.previewPlacement(patch), null),

    /** Called by the window manager whenever the placement in use changes. */
    setEffectivePlacementMode(mode: PlacementMode | null): void {
      if (mode === effectivePlacementMode) return;
      effectivePlacementMode = mode;
      scheduleBroadcast();
    },

    /** User-requested CLI detection (e.g. installed after launch); shows 'detecting' meanwhile. */
    redetectCli(provider: ProviderId | null): null {
      const providers = (provider === null ? [...PROVIDER_IDS] : [provider]).filter((p) => !detecting.has(p));
      if (providers.length === 0) return null;
      for (const p of providers) detecting.add(p);
      scheduleBroadcast();
      void Promise.all(providers.map(detectProvider))
        .catch((error: unknown) => logger.warn('redetect failed', { error }))
        .finally(() => {
          for (const p of providers) detecting.delete(p);
          scheduler.sync();
          scheduleBroadcast();
        });
      return null;
    },

    bridgeStatus: (): Promise<ClaudeBridgeStatus> => bridgeCall(() => registry.claude.bridge.status()),
    async bridgeInstallDefault(accountId: string): Promise<ClaudeBridgeStatus> {
      const account = requireAccount(accountId);
      if (account.provider !== 'claude') throw new IpcHandlerError('invalid-request');
      const status = await bridgeCall(() => registry.claude.bridge.installDefault({ ...account }));
      void scheduler.refreshNow(accountId);
      return status;
    },
    bridgeUninstallDefault: (): Promise<ClaudeBridgeStatus> => bridgeCall(() => registry.claude.bridge.uninstallDefault()),

    /** Tray / second-instance helpers. */
    revealFromSecondInstance(): void {
      windows.showWidget();
      windows.showPopup(null, true);
    },
    isLoginActive: (accountId: string): boolean => login.isActive(accountId),
  };
}
