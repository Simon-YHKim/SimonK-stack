import { mkdtemp, readFile, rm } from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import { afterEach, describe, expect, it } from 'vitest';
import type { EventChannel, EventContract, PlacementPreview, ResizeWidgetRequest } from '../../shared/ipc';
import type { Settings } from '../../shared/settings';
import type {
  Account,
  AppStateSnapshot,
  LoginEvent,
  LoginEventMessage,
  ProviderId,
  ThemeTokens,
  UsageSnapshot,
} from '../../shared/types';
import { nullLogger } from '../log';
import { profileDirFor } from '../paths';
import { createAutostart, type LoginItemApi } from '../platform/autostart';
import { createProviderRegistry } from '../providers/registry';
import { ProviderError, type ClaudeProviderAdapter, type ProviderAdapter } from '../providers/types';
import { SOURCE_BY_PROVIDER } from '../scheduler';
import { openStore } from '../store';
import { createAppController, type WindowsPort } from './controller';
import { sanitizeSnapshot } from './sanitize';

const THEME: ThemeTokens = {
  scheme: 'light',
  taskbarScheme: 'dark',
  highContrast: false,
  accent: '#0078d4',
  reducedTransparency: false,
  effectiveMaterial: 'none',
};

interface FakeOptions {
  found?: boolean;
  loggedIn?: boolean;
  usage?: (account: Account, call: number) => UsageSnapshot;
  removeFails?: boolean;
  loginHosts?: string[];
}

interface Harness {
  controller: ReturnType<typeof createAppController>;
  windows: ReturnType<typeof fakeWindows>;
  calls: string[];
  authRequired: { id: string; provider: ProviderId; label: string }[];
  logins: { emit: (event: LoginEvent) => void; signal: AbortSignal }[];
  opened: string[];
  writes: unknown[];
  profilesRoot: string;
  dir: string;
  store: Awaited<ReturnType<typeof openStore>>;
  /** Every on/off the controller sent to the Grok Bot lookup, and how often it asked for a refresh. */
  grokBot: { active: boolean[]; refreshes: number };
}

const dirs: string[] = [];
const controllers: Harness['controller'][] = [];

afterEach(async () => {
  for (const controller of controllers.splice(0)) controller.stop();
  await Promise.all(dirs.splice(0).map((dir) => rm(dir, { recursive: true, force: true })));
});

function okUsage(account: Account, at = Date.now()): UsageSnapshot {
  return {
    accountId: account.id,
    provider: account.provider,
    state: 'ok',
    windows: [{ kind: 'session', usedPercent: 42, resetsAt: at + 3_600_000, windowMinutes: 300 }],
    plan: 'pro',
    measuredAt: at,
    lastSuccessAt: at,
    source: SOURCE_BY_PROVIDER[account.provider],
  };
}

function fakeWindows() {
  const events: { channel: EventChannel; payload: unknown }[] = [];
  const applied: { settings: Settings; theme: ThemeTokens }[] = [];
  const resized: ResizeWidgetRequest[] = [];
  const previews: (PlacementPreview | null)[] = [];
  const port: WindowsPort = {
    togglePopup: () => undefined,
    showPopup: () => undefined,
    hidePopup: () => undefined,
    setPopupLock: () => undefined,
    resizeWidget: (size) => resized.push(size),
    previewPlacement: (patch) => previews.push(patch),
    showWidget: () => undefined,
    applySettings: (settings, theme) => applied.push({ settings, theme }),
    broadcast: <E extends EventChannel>(channel: E, payload: EventContract[E]) => events.push({ channel, payload }),
  };
  const states = (): AppStateSnapshot[] =>
    events.filter((e) => e.channel === 'state:changed').map((e) => e.payload as AppStateSnapshot);
  return { port, events, applied, resized, previews, states, last: () => states().at(-1) };
}

function fakeAdapter(id: ProviderId, calls: string[], logins: Harness['logins'], options: FakeOptions): ProviderAdapter {
  let usageCalls = 0;
  const adapter: ProviderAdapter = {
    id,
    loginUrlHosts: options.loginHosts ?? [],
    detectCli: () =>
      Promise.resolve(options.found === false ? { found: false, errorCode: 'cli-not-found' } : { found: true, version: '1.2.3', path: 'C:\\secret\\cli.exe' }),
    ensureProfileDir: (account) => {
      calls.push(`${id}:ensure:${account.id}:${account.profileDir}`);
      return Promise.resolve();
    },
    startLogin: (_account, emit, signal) =>
      new Promise<void>((resolve) => {
        logins.push({ emit, signal });
        signal.addEventListener('abort', () => resolve());
        const wrapped = (event: LoginEvent): void => {
          emit(event);
          if (event.type === 'success' || event.type === 'error') resolve();
        };
        logins[logins.length - 1]!.emit = wrapped;
      }),
    getIdentity: (account) => {
      calls.push(`${id}:identity:${account.id}`);
      if (options.loggedIn === false) return Promise.resolve({ loggedIn: false });
      // A raw address from a misbehaving adapter must still reach the renderer masked.
      const emailMasked = account.id === 'raw1' ? 'someone@example.com' : 'a***@b***.com';
      return Promise.resolve({ loggedIn: true, emailMasked, plan: 'pro' });
    },
    fetchUsage: (account) => {
      calls.push(`${id}:usage:${account.id}`);
      usageCalls += 1;
      return Promise.resolve(options.usage ? options.usage(account, usageCalls) : okUsage(account));
    },
    removeProfile: (account) => {
      calls.push(`${id}:remove:${account.id}`);
      return options.removeFails === true ? Promise.reject(new ProviderError('internal')) : Promise.resolve();
    },
  };
  return adapter;
}

async function until(condition: () => boolean, timeoutMs = 2_000): Promise<void> {
  const started = Date.now();
  while (!condition()) {
    if (Date.now() - started > timeoutMs) throw new Error('condition not met in time');
    await new Promise((resolve) => setTimeout(resolve, 5));
  }
}

async function setup(
  config: {
    accounts?: { id: string; provider: ProviderId; enabled?: boolean }[];
    adapters?: Partial<Record<ProviderId, FakeOptions>>;
    loginItems?: { name: string; enabled: boolean }[];
    autostartSupported?: boolean;
    /** Saved `openAtLogin` before the controller starts. */
    savedOpenAtLogin?: boolean;
    /** Other saved settings before the controller starts. */
    settings?: Partial<Settings>;
  } = {},
): Promise<Harness> {
  const dir = await mkdtemp(path.join(os.tmpdir(), 'aiuw-ctrl-'));
  dirs.push(dir);
  const profilesRoot = path.join(dir, 'local', 'profiles');
  const store = await openStore({ dir, profilesRoot, logger: nullLogger });
  if (config.accounts !== undefined) {
    await store.saveAccounts(
      config.accounts.map((a, order) => ({
        id: a.id,
        provider: a.provider,
        label: a.id.toUpperCase(),
        enabled: a.enabled ?? true,
        order,
        profileDir: profileDirFor(profilesRoot, a.provider, a.id),
        createdAt: 1,
      })),
    );
  }
  if (config.savedOpenAtLogin !== undefined) await store.saveSettings({ ...store.getSettings(), openAtLogin: config.savedOpenAtLogin });
  if (config.settings !== undefined) await store.saveSettings({ ...store.getSettings(), ...config.settings });
  const grokBot: Harness['grokBot'] = { active: [], refreshes: 0 };
  const calls: string[] = [];
  const authRequired: Harness['authRequired'] = [];
  const logins: Harness['logins'] = [];
  const bridgeCalls: string[] = [];
  const registry = createProviderRegistry(
    {
      logger: nullLogger,
      now: Date.now,
      appVersion: '0.0.0-test',
      localDataRoot: path.join(dir, 'local'),
      profilesRoot,
      bridgeRoot: path.join(dir, 'local', 'bridge'),
      resourcesDir: dir,
      homeDir: dir,
      env: {},
    },
    {
      claude: (): ClaudeProviderAdapter => ({
        ...fakeAdapter('claude', calls, logins, config.adapters?.claude ?? {}),
        id: 'claude',
        bridge: {
          status: () => Promise.resolve({ installed: false, wrapsExistingCommand: false, targetAccountId: null, lastDataAt: null }),
          installDefault: (target) => {
            bridgeCalls.push(target.id);
            calls.push(`claude:bridge-install:${target.id}`);
            return Promise.resolve({ installed: true, wrapsExistingCommand: false, targetAccountId: target.id, lastDataAt: null });
          },
          uninstallDefault: () => Promise.reject(new ProviderError('bridge-not-installed')),
        },
      }),
      codex: () => fakeAdapter('codex', calls, logins, config.adapters?.codex ?? {}),
      grok: () => fakeAdapter('grok', calls, logins, config.adapters?.grok ?? {}),
      antigravity: () => fakeAdapter('antigravity', calls, logins, config.adapters?.antigravity ?? {}),
    },
  );
  const writes: unknown[] = [];
  const api: LoginItemApi = {
    setLoginItemSettings: (settings) => writes.push(settings),
    getLoginItemSettings: () => ({ openAtLogin: false, launchItems: config.loginItems ?? [] }),
  };
  const windows = fakeWindows();
  const opened: string[] = [];
  let counter = 0;
  const controller = createAppController({
    store,
    registry,
    windows: windows.port,
    theme: { current: () => THEME, setMaterial: (material) => ({ ...THEME, effectiveMaterial: material }) },
    autostart: createAutostart({ api, execPath: 'C:\\app.exe', supported: config.autostartSupported ?? false, logger: nullLogger }),
    openExternal: (url) => {
      opened.push(url);
      return Promise.resolve();
    },
    systemLocale: 'ko-KR',
    profilesRoot,
    logger: nullLogger,
    externalLinks: {},
    onAuthRequired: (account) => authRequired.push(account),
    newAccountId: () => `n${(counter += 1)}`,
    scheduler: { manualMinIntervalMs: 0, random: () => 0.5, timeoutMs: 2_000 },
    setGrokBotActive: (active) => grokBot.active.push(active),
    refreshGrokBot: () => {
      grokBot.refreshes += 1;
      return Promise.resolve();
    },
  });
  controllers.push(controller);
  return { controller, windows, calls, authRequired, logins, opened, writes, profilesRoot, dir, store, grokBot };
}

describe('sanitizeSnapshot', () => {
  const account: Account = { id: 'a1', provider: 'grok', label: 'x', enabled: true, order: 0, profileDir: 'C:\\p', createdAt: 1 };

  it('rebuilds snapshots from contract fields only and keeps unknown values null', () => {
    const dirty = {
      accountId: 'other',
      provider: 'codex',
      state: 'ok',
      windows: [
        { kind: 'weekly', usedPercent: null, resetsAt: 'soon', windowMinutes: 10_080, token: 'secret' },
        { kind: 'bogus', usedPercent: 140, resetsAt: 5, windowMinutes: -1, label: 'bucket\u202e' },
        'junk',
      ],
      measuredAt: 10,
      lastSuccessAt: 10,
      source: 'grok-acp',
      profileDir: 'C:\\Users\\x',
      accessToken: 'eyJ...',
    } as unknown as UsageSnapshot;
    expect(sanitizeSnapshot(account, dirty)).toEqual({
      accountId: 'a1',
      provider: 'grok',
      state: 'ok',
      windows: [
        { kind: 'weekly', usedPercent: null, resetsAt: null, windowMinutes: 10_080 },
        { kind: 'other', usedPercent: 100, resetsAt: 5, windowMinutes: null, label: 'bucket' },
      ],
      measuredAt: 10,
      lastSuccessAt: 10,
      source: 'grok-acp',
    });
  });

  it('passes a switched-off limit through without a number and keeps only clean display text about its label', () => {
    const agy = { ...account, provider: 'antigravity' as const };
    const dirty = {
      ...okUsage(agy),
      windows: [
        { kind: 'session', usedPercent: 0.001, resetsAt: null, windowMinutes: 300, label: 'Gemini Models', disabled: true,
          labelDetail: `Models\u202e A,\u0000 B${' C'.repeat(200)}` },
        { kind: 'weekly', usedPercent: 40, resetsAt: 5, windowMinutes: 10_080, disabled: 'yes', labelDetail: 42 },
      ],
    } as unknown as UsageSnapshot;
    const [off, on] = sanitizeSnapshot(agy, dirty).windows;
    expect(off).toMatchObject({ kind: 'session', usedPercent: null, disabled: true, label: 'Gemini Models' });
    expect(off?.labelDetail?.startsWith('Models A, B C')).toBe(true);
    expect([...(off?.labelDetail ?? '')]).toHaveLength(160);
    expect(on).toEqual({ kind: 'weekly', usedPercent: 40, resetsAt: 5, windowMinutes: 10_080 });
  });

  it('turns unknown states into error with a code', () => {
    const bad = { state: 'ready', windows: 'nope', source: 'mock' } as unknown as UsageSnapshot;
    expect(sanitizeSnapshot(account, bad)).toMatchObject({ state: 'error', errorCode: 'internal', windows: [], source: 'grok-acp' });
  });

  it('keeps only a bounded Codex banked reset count', () => {
    const codex = { ...account, provider: 'codex' as const };
    expect(sanitizeSnapshot(codex, { ...okUsage(codex), resetCreditsAvailable: 2 }).resetCreditsAvailable).toBe(2);
    expect(sanitizeSnapshot(codex, { ...okUsage(codex), resetCreditsAvailable: -1 }).resetCreditsAvailable).toBeUndefined();
    expect(sanitizeSnapshot(account, { ...okUsage(account), resetCreditsAvailable: 2 }).resetCreditsAvailable).toBeUndefined();
  });

  it('keeps only whole, bounded cent amounts and a well-formed credit balance in extraUsage', () => {
    const extra = (extraUsage: unknown) =>
      sanitizeSnapshot(account, { ...okUsage(account), extraUsage } as unknown as UsageSnapshot).extraUsage;
    expect(extra({ prepaidCents: 4638, onDemandUsedCents: 0, onDemandCapCents: 0, token: 'secret' }))
      .toEqual({ prepaidCents: 4638, onDemandUsedCents: 0, onDemandCapCents: 0 });
    expect(extra({ prepaidCents: -1, onDemandUsedCents: 1.5, onDemandCapCents: 1e12 })).toBeUndefined();
    expect(extra({ credits: { balance: 12.5, unlimited: false } })).toEqual({ credits: { balance: 12.5, unlimited: false } });
    expect(extra({ credits: { balance: 'lots', unlimited: true } })).toEqual({ credits: { balance: null, unlimited: true } });
    expect(extra({ credits: { balance: 3 } })).toBeUndefined();
    expect(extra('junk')).toBeUndefined();
  });
});

describe('app controller', () => {
  it('starts: detects CLIs, resolves identity, fetches usage and broadcasts renderer-safe state', async () => {
    const h = await setup({ accounts: [{ id: 'a1', provider: 'codex' }, { id: 'g1', provider: 'grok', enabled: false }] });
    await h.controller.start();
    await until(() => h.windows.last()?.usage.find((u) => u.accountId === 'a1')?.state === 'ok');
    const state = h.windows.last()!;
    expect(state.locale).toBe('ko');
    expect(state.accounts).toEqual([
      { id: 'a1', provider: 'codex', label: 'A1', enabled: true, order: 0, loginState: 'logged-in', emailMasked: 'a***@b***.com', plan: 'pro' },
      { id: 'g1', provider: 'grok', label: 'G1', enabled: false, order: 1, loginState: 'unknown' },
    ]);
    expect(state.cli.codex).toEqual({ state: 'found', version: '1.2.3' });
    expect(JSON.stringify(state)).not.toMatch(/profile|secret|cli\.exe/i);
    expect(h.calls.filter((c) => c.includes(':usage:'))).toEqual(['codex:usage:a1']);
    expect(h.calls).toContain(`codex:ensure:a1:${path.resolve(h.profilesRoot, 'codex', 'a1')}`);
  });

  it('re-masks identity strings before they reach the renderer', async () => {
    const h = await setup({ accounts: [{ id: 'raw1', provider: 'grok' }] });
    await h.controller.start();
    await until(() => h.windows.last()?.accounts[0]?.loginState === 'logged-in');
    expect(h.windows.last()?.accounts[0]?.emailMasked).toBe('s***@e***.com');
    expect(JSON.stringify(h.windows.states())).not.toContain('someone@example.com');
  });

  it('reports a missing CLI without spawning fetches and refuses login', async () => {
    const h = await setup({ accounts: [{ id: 'a1', provider: 'codex' }], adapters: { codex: { found: false } } });
    await h.controller.start();
    await until(() => h.windows.last()?.usage[0]?.state === 'unavailable');
    expect(h.windows.last()?.usage[0]).toMatchObject({ errorCode: 'cli-not-found', windows: [] });
    expect(h.windows.last()?.accounts[0]?.loginState).toBe('cli-missing');
    expect(h.calls.some((c) => c.includes(':usage:') || c.includes(':identity:'))).toBe(false);
    expect(() => h.controller.startLogin('a1')).toThrow(expect.objectContaining({ code: 'conflict', detail: 'cli-not-found' }));
  });

  it('keeps the last measured values when a fetch fails (no fake numbers)', async () => {
    const h = await setup({
      accounts: [{ id: 'a1', provider: 'grok' }],
      adapters: {
        grok: {
          usage: (account, call) =>
            call === 1
              ? okUsage(account)
              : { ...okUsage(account), state: 'error', windows: [], measuredAt: null, lastSuccessAt: null, errorCode: 'parse-error' },
        },
      },
    });
    await h.controller.start();
    await until(() => h.windows.last()?.usage[0]?.state === 'ok');
    await h.controller.refreshNow('a1');
    await until(() => h.windows.last()?.usage[0]?.state === 'error');
    const failed = h.windows.last()!.usage[0]!;
    expect(failed.errorCode).toBe('parse-error');
    expect(failed.windows[0]?.usedPercent).toBe(42);
    expect(failed.lastSuccessAt).not.toBeNull();
  });

  it('rides out a one-off transient failure after a fresh reading, but not after an old one', async () => {
    let failures = 0;
    const h = await setup({
      accounts: [{ id: 'x1', provider: 'codex' }, { id: 'x2', provider: 'codex' }],
      adapters: {
        codex: {
          usage: (account, call) => {
            // x1: fresh reading, then a timeout. x2: a reading older than the stale window, then a timeout.
            const first = account.id === 'x1' ? okUsage(account) : okUsage(account, Date.now() - 60 * 60_000);
            if (call <= 2) return first;
            failures += 1;
            return { ...okUsage(account), state: 'error', windows: [], measuredAt: null, lastSuccessAt: null, errorCode: 'timeout' };
          },
        },
      },
    });
    await h.controller.start();
    await until(() => h.windows.last()?.usage.length === 2 && h.windows.last()!.usage.every((u) => u.state !== 'loading'));
    const before = h.windows.last()!.usage.find((u) => u.accountId === 'x1')!;
    await h.controller.refreshNow(null);
    await until(() => failures >= 2 && h.windows.last()!.usage.some((u) => u.accountId === 'x2' && u.state === 'error'));
    const [x1, x2] = ['x1', 'x2'].map((id) => h.windows.last()!.usage.find((u) => u.accountId === id)!);
    expect(x1).toMatchObject({ state: 'ok', measuredAt: before.measuredAt, lastSuccessAt: before.lastSuccessAt });
    expect(x1?.errorCode).toBeUndefined();
    expect(x2).toMatchObject({ state: 'error', errorCode: 'timeout' });
    expect(x2?.windows[0]?.usedPercent).toBe(42);
  });

  it('skips usage for logged-out accounts and marks old successes stale', async () => {
    const h = await setup({
      accounts: [{ id: 'c1', provider: 'claude' }, { id: 'x1', provider: 'codex' }],
      adapters: {
        claude: { loggedIn: false },
        codex: { usage: (account) => okUsage(account, Date.now() - 10 * 60_000) },
      },
    });
    await h.controller.start();
    await until(() => h.windows.last()?.usage.length === 2 && h.windows.last()!.usage.every((u) => u.state !== 'loading'));
    expect(h.windows.last()?.usage[0]).toMatchObject({ accountId: 'c1', state: 'logged-out', errorCode: 'not-logged-in' });
    expect(h.calls).not.toContain('claude:usage:c1');
    h.controller.markStale();
    await until(() => h.windows.last()?.usage[1]?.state === 'stale');
  });

  it('alerts once per confirmed signed-out account across providers', async () => {
    const providers: ProviderId[] = ['claude', 'codex', 'grok', 'antigravity'];
    const h = await setup({
      accounts: providers.map((provider) => ({ id: provider, provider })),
      adapters: Object.fromEntries(providers.map((provider) => [provider, { loggedIn: false }])),
    });
    await h.controller.start();
    await until(() => h.authRequired.length === providers.length);
    expect(h.authRequired.map(({ provider }) => provider)).toEqual(providers);

    await h.controller.refreshNow(null);
    await until(() => h.calls.filter((call) => call.endsWith(':identity:antigravity')).length >= 2);
    await until(() => h.windows.last()?.refresh.inFlight === false);
    expect(h.authRequired).toHaveLength(providers.length);
  });

  it('alerts again only after an account recovers and later signs out', async () => {
    const h = await setup({
      accounts: [{ id: 'a1', provider: 'codex' }],
      adapters: {
        codex: {
          usage: (account, call) =>
            call === 2 ? okUsage(account) : { ...okUsage(account), state: 'logged-out', windows: [], errorCode: 'login-expired' },
        },
      },
    });
    await h.controller.start();
    await until(() => h.authRequired.length === 1);
    await h.controller.refreshNow('a1');
    await until(() => h.windows.last()?.usage[0]?.state === 'ok');
    await h.controller.refreshNow('a1');
    await until(() => h.authRequired.length === 2);
    expect(h.authRequired.map(({ id }) => id)).toEqual(['a1', 'a1']);
  });

  it('adds and removes accounts through the adapters, persisting without profile paths', async () => {
    const h = await setup();
    await h.controller.start();
    const dto = await h.controller.addAccount('grok', 'Home');
    expect(dto).toEqual({ id: 'n1', provider: 'grok', label: 'Home', enabled: true, order: 0, loginState: 'unknown' });
    expect(h.calls).toContain(`grok:ensure:n1:${path.resolve(h.profilesRoot, 'grok', 'n1')}`);
    expect(await readFile(path.join(h.dir, 'accounts.json'), 'utf8')).not.toContain('profile');
    await until(() => h.windows.last()?.usage[0]?.state === 'ok');

    await h.controller.removeAccount('n1');
    expect(h.calls).toContain('grok:remove:n1');
    await until(() => h.windows.last()?.accounts.length === 0);
    expect(h.windows.last()?.usage).toEqual([]);
    await expect(h.controller.removeAccount('n1')).rejects.toMatchObject({ code: 'not-found' });
  });

  // Grok Bot belongs to the Grok accounts (DECISIONS 26.12.20). A Bot reading that outlived its
  // deleted Grok account kept a "Bot — automatic refresh failed" tile on the taskbar.
  const botError = { state: 'error' as const, usedPercent: null, resetsAt: null, measuredAt: 1 };

  it('runs the Grok Bot lookup only while an enabled Grok account exists, and drops its reading with the account', async () => {
    const h = await setup({ accounts: [{ id: 'c1', provider: 'codex' }] });
    await h.controller.start();
    expect(h.grokBot.active).toEqual([]);
    h.controller.setGrokBotAuto(botError);
    expect(h.controller.snapshot().grokBotAuto).toBeUndefined();
    await h.controller.refreshNow(null);
    expect(h.grokBot.refreshes).toBe(0);

    const grok = await h.controller.addAccount('grok', 'G');
    expect(h.grokBot.active).toEqual([true]);
    h.controller.setGrokBotAuto(botError);
    expect(h.controller.snapshot().grokBotAuto).toMatchObject({ state: 'error' });
    await h.controller.refreshNow(null);
    expect(h.grokBot.refreshes).toBe(1);

    await h.controller.toggleAccount(grok.id, false);
    expect(h.grokBot.active).toEqual([true, false]);
    expect(h.controller.snapshot().grokBotAuto).toBeUndefined();
    await h.controller.toggleAccount(grok.id, true);
    h.controller.setGrokBotAuto(botError);
    expect(h.grokBot.active).toEqual([true, false, true]);

    await h.controller.removeAccount(grok.id);
    expect(h.grokBot.active).toEqual([true, false, true, false]);
    expect(h.controller.snapshot().grokBotAuto).toBeUndefined();
    await until(() => h.windows.last()?.accounts.length === 1);
    expect(h.windows.last()?.grokBotAuto).toBeUndefined();
    // A late answer from the stopped lookup does not bring the reading back.
    h.controller.setGrokBotAuto(botError);
    expect(h.controller.snapshot().grokBotAuto).toBeUndefined();
  });

  it('forgets the manual Grok Bot record with the last Grok account, but not while one is only switched off', async () => {
    const h = await setup({ accounts: [{ id: 'g1', provider: 'grok' }, { id: 'g2', provider: 'grok' }] });
    await h.controller.start();
    expect(h.grokBot.active).toEqual([true]);
    await h.controller.updateSettings({ grokBotUsedPercent: 68, grokBotOnDemandLimitCents: 5000 });
    await h.controller.toggleAccount('g1', false);
    await h.controller.toggleAccount('g2', false);
    expect(h.grokBot.active).toEqual([true, false]);
    expect(h.controller.getSettings().grokBotUsedPercent).toBe(68);

    await h.controller.removeAccount('g1');
    expect(h.controller.getSettings().grokBotUsedPercent).toBe(68);
    await h.controller.removeAccount('g2');
    const cleared = { grokBotUsedPercent: null, grokBotRecordedAt: null, grokBotResetAt: null,
      grokBotOnDemandSpentCents: null, grokBotOnDemandLimitCents: null };
    expect(h.controller.getSettings()).toMatchObject(cleared);
    expect(h.store.getSettings()).toMatchObject(cleared);
    expect(h.grokBot.active).toEqual([true, false]);
  });

  it('cleans a Grok Bot record left without any Grok account at startup and never starts the lookup', async () => {
    const stale = { grokBotUsedPercent: 12, grokBotRecordedAt: 5, grokBotOnDemandLimitCents: 0 };
    const h = await setup({ accounts: [{ id: 'c1', provider: 'codex' }], settings: stale });
    await h.controller.start();
    expect(h.grokBot.active).toEqual([]);
    expect(h.controller.getSettings()).toMatchObject({ grokBotUsedPercent: null, grokBotRecordedAt: null, grokBotOnDemandLimitCents: null });
    expect(h.store.getSettings().grokBotUsedPercent).toBeNull();
    await until(() => h.windows.last() !== undefined);
    expect(h.windows.last()?.settings.grokBotUsedPercent).toBeNull();

    // A switched-off Grok account keeps its record; the lookup still waits for it to be on.
    const k = await setup({ accounts: [{ id: 'g1', provider: 'grok', enabled: false }], settings: stale });
    await k.controller.start();
    expect(k.grokBot.active).toEqual([]);
    expect(k.controller.getSettings().grokBotUsedPercent).toBe(12);
  });

  it('switches the Grok Bot lookup off when the controller stops', async () => {
    const h = await setup({ accounts: [{ id: 'g1', provider: 'grok' }] });
    await h.controller.start();
    h.controller.stop();
    expect(h.grokBot.active).toEqual([true, false]);
  });

  it('accepts one Antigravity account only, while other providers stay unlimited', async () => {
    const h = await setup();
    await h.controller.start();
    await h.controller.addAccount('antigravity', 'Main');
    await expect(h.controller.addAccount('antigravity', 'Second')).rejects.toMatchObject({ code: 'conflict' });
    expect(h.calls.filter((call) => call.startsWith('antigravity:ensure:'))).toHaveLength(1);
    await h.controller.addAccount('grok', 'G1');
    await h.controller.addAccount('grok', 'G2');
    expect(h.store.getAccounts().map((a) => a.provider)).toEqual(['antigravity', 'grok', 'grok']);

    // Removing it frees the slot again.
    const [first] = h.store.getAccounts();
    await h.controller.removeAccount(first!.id);
    await expect(h.controller.addAccount('antigravity', 'Again')).resolves.toMatchObject({ provider: 'antigravity' });
  });

  it('keeps an account when its profile cannot be removed', async () => {
    const h = await setup({ accounts: [{ id: 'a1', provider: 'codex' }], adapters: { codex: { removeFails: true } } });
    await h.controller.start();
    await expect(h.controller.removeAccount('a1')).rejects.toMatchObject({ code: 'internal', detail: 'internal' });
    expect(h.controller.listAccounts().map((a) => a.id)).toEqual(['a1']);
  });

  it('renames, toggles and reorders accounts (within the same provider)', async () => {
    const h = await setup({
      accounts: [{ id: 'a1', provider: 'codex' }, { id: 'a2', provider: 'grok' }, { id: 'a3', provider: 'codex' }],
    });
    await h.controller.start();
    expect((await h.controller.reorderAccount('a2', 'up')).map((a) => a.id)).toEqual(['a1', 'a2', 'a3']);
    expect((await h.controller.reorderAccount('a3', 'up')).map((a) => a.id)).toEqual(['a3', 'a2', 'a1']);
    expect((await h.controller.renameAccount('a1', 'Renamed')).label).toBe('Renamed');
    expect((await h.controller.toggleAccount('a2', false)).enabled).toBe(false);
    await expect(h.controller.reorderAccount('zz', 'up')).rejects.toMatchObject({ code: 'not-found' });
  });

  it('runs a login session, opens only its URLs and updates identity on success', async () => {
    const h = await setup({ accounts: [{ id: 'a1', provider: 'codex' }], adapters: { codex: { loginHosts: ['openai.com'] } } });
    await h.controller.start();
    const { sessionId } = h.controller.startLogin('a1');
    await until(() => h.windows.last()?.accounts[0]?.loginState === 'logging-in');
    await expect(Promise.resolve().then(() => h.controller.startLogin('a1'))).rejects.toMatchObject({ code: 'busy' });

    const login = h.logins[0]!;
    login.emit({ type: 'device-code', userCode: 'WXYZ-1234', verificationUrl: 'https://auth.openai.com/codex/device' });
    login.emit({ type: 'url', url: 'https://evil.test/phish' });
    const loginEvents = h.windows.events.filter((e) => e.channel === 'login:event').map((e) => e.payload as LoginEventMessage);
    expect(loginEvents.map((m) => [m.sessionId, m.event.type])).toEqual([
      [sessionId, 'device-code'],
      [sessionId, 'url'],
    ]);
    await h.controller.openExternal({ kind: 'login', sessionId, url: 'https://auth.openai.com/codex/device' });
    await expect(h.controller.openExternal({ kind: 'login', sessionId, url: 'https://evil.test/phish' })).rejects.toMatchObject({
      code: 'invalid-request',
    });
    await expect(h.controller.openExternal({ kind: 'link', key: 'codex-cli-install' })).rejects.toMatchObject({ code: 'not-found' });
    expect(h.opened).toEqual(['https://auth.openai.com/codex/device']);

    login.emit({ type: 'success', emailMasked: 'n***@e***.com', plan: 'plus' });
    await until(() => h.windows.last()?.accounts[0]?.loginState === 'logged-in');
    // Identity is re-read from the CLI after login; the adapter stays authoritative.
    await until(() => h.calls.filter((c) => c === 'codex:identity:a1').length >= 2);
    await expect(h.controller.openExternal({ kind: 'login', sessionId, url: 'https://auth.openai.com/codex/device' })).rejects.toMatchObject({
      code: 'invalid-request',
    });
  });

  it('marks the previous reading stale on a new sign-in so a failing follow-up read cannot ride it out', async () => {
    const h = await setup({ accounts: [{ id: 'a1', provider: 'codex' }], adapters: { codex: { loginHosts: ['openai.com'] } } });
    await h.controller.start();
    await until(() => h.windows.last()?.usage[0]?.state === 'ok');
    h.controller.startLogin('a1');
    await until(() => h.logins.length === 1);
    h.logins[0]!.emit({ type: 'success', emailMasked: 'n***@e***.com', plan: 'plus' });
    await until(() => h.windows.states().some((s) => s.usage[0]?.state === 'stale'));
    // The refresh the login triggers brings a fresh reading back.
    await until(() => h.windows.last()?.usage[0]?.state === 'ok');
  });

  it('passes model-news health to the renderer snapshot', async () => {
    const h = await setup();
    await h.controller.start();
    expect(h.controller.snapshot().modelNewsHealth).toEqual({ checkedAt: null, sources: 0, failing: [] });
    const health = { checkedAt: 1_800_000_000_000, sources: 8, failing: [{ provider: 'antigravity' as const, kind: 'catalog' as const, since: 1_799_990_000_000, count: 2 }] };
    h.controller.setModelNewsHealth(health);
    await until(() => h.windows.last()?.modelNewsHealth.failing.length === 1);
    expect(h.windows.last()?.modelNewsHealth).toEqual(health);
    // A copy: later changes to the service's object do not leak into the broadcast state.
    health.failing[0]!.count = 99;
    expect(h.controller.snapshot().modelNewsHealth.failing[0]?.count).toBe(2);
  });

  it('applies settings: persistence, autostart registration, locale, windows and material', async () => {
    const h = await setup({ autostartSupported: true });
    await h.controller.start();
    const next = await h.controller.updateSettings({ openAtLogin: true, language: 'en', material: 'mica', offsetPx: 40 });
    expect(next).toMatchObject({ openAtLogin: true, language: 'en', material: 'mica', offsetPx: 40 });
    expect(h.writes).toEqual([
      { openAtLogin: true, path: 'C:\\app.exe', args: ['--autostart'], name: 'AIUsageWidgetV2', enabled: true },
    ]);
    expect(h.windows.applied.at(-1)?.settings.offsetPx).toBe(40);
    expect(h.windows.applied.at(-1)?.theme.effectiveMaterial).toBe('mica');
    await until(() => h.windows.last()?.locale === 'en');
    const saved = JSON.parse(await readFile(path.join(h.dir, 'settings.json'), 'utf8')) as Settings;
    expect(saved.offsetPx).toBe(40);

    h.controller.resizeWidget({ width: 5000, height: 1 });
    expect(h.windows.resized).toEqual([{ width: 3840, height: 24 }]);

    h.controller.previewPlacement({ offsetPx: 20 });
    h.controller.previewPlacement(null);
    expect(h.windows.previews).toEqual([{ offsetPx: 20 }, null]);
    h.controller.setEffectivePlacementMode('floating');
    await until(() => h.windows.last()?.effectivePlacementMode === 'floating');
  });

  it('timestamps a manually entered Grok Bot percentage in main and preserves it through other settings changes', async () => {
    const h = await setup();
    await h.controller.start();
    const recorded = await h.controller.updateSettings({ grokBotUsedPercent: 68 });
    expect(recorded.grokBotUsedPercent).toBe(68);
    expect(recorded.grokBotRecordedAt).toBeTypeOf('number');
    const changed = await h.controller.updateSettings({ language: 'en' });
    expect(changed.grokBotRecordedAt).toBe(recorded.grokBotRecordedAt);
    await expect(h.controller.updateSettings({ grokBotRecordedAt: 1 })).rejects.toMatchObject({ code: 'invalid-request' });
    const saved = JSON.parse(await readFile(path.join(h.dir, 'settings.json'), 'utf8')) as Settings;
    expect(saved.grokBotUsedPercent).toBe(68);
    expect(saved.grokBotRecordedAt).toBe(recorded.grokBotRecordedAt);
  });

  it('accepts a Grok Bot reset only within the next weekly window, keeps a pending one and clears it with the reading', async () => {
    const h = await setup();
    await h.controller.start();
    const hour = 3_600_000;
    await expect(h.controller.updateSettings({ grokBotUsedPercent: 10, grokBotResetAt: Date.now() - 2 * hour }))
      .rejects.toMatchObject({ code: 'invalid-request' });
    await expect(h.controller.updateSettings({ grokBotUsedPercent: 10, grokBotResetAt: Date.now() + 9 * 24 * hour }))
      .rejects.toMatchObject({ code: 'invalid-request' });

    const resetAt = Date.now() + 30 * hour;
    const first = await h.controller.updateSettings({ grokBotUsedPercent: 40, grokBotResetAt: resetAt, grokBotOnDemandSpentCents: 250 });
    expect(first).toMatchObject({ grokBotResetAt: resetAt, grokBotOnDemandSpentCents: 250 });
    // A new percentage without a new countdown keeps a reset that is still ahead.
    expect((await h.controller.updateSettings({ grokBotUsedPercent: 55 })).grokBotResetAt).toBe(resetAt);
    // Clearing the reading clears its reset too.
    const cleared = await h.controller.updateSettings({ grokBotUsedPercent: null });
    expect(cleared).toMatchObject({ grokBotUsedPercent: null, grokBotRecordedAt: null, grokBotResetAt: null });
  });

  it('serializes settings updates so back-to-back changes all persist (RR-02)', async () => {
    const h = await setup({ autostartSupported: true });
    await h.controller.start();
    const [first, second] = await Promise.all([
      h.controller.updateSettings({ openAtLogin: true }),
      h.controller.updateSettings({ language: 'en' }),
    ]);
    expect(first).toMatchObject({ openAtLogin: true, language: 'auto' });
    expect(second).toMatchObject({ openAtLogin: true, language: 'en' });
    expect(h.controller.getSettings()).toMatchObject({ openAtLogin: true, language: 'en' });
    expect(h.writes).toHaveLength(1);
    const saved = JSON.parse(await readFile(path.join(h.dir, 'settings.json'), 'utf8')) as Settings;
    expect(saved).toMatchObject({ openAtLogin: true, language: 'en' });
  });

  it('rolls the autostart registration back when settings cannot be saved', async () => {
    const h = await setup({ autostartSupported: true });
    await h.controller.start();
    const save = h.store.saveSettings.bind(h.store);
    h.store.saveSettings = () => Promise.reject(new Error('disk full'));
    await expect(h.controller.updateSettings({ openAtLogin: true })).rejects.toMatchObject({ code: 'internal' });
    expect(h.writes.map((w) => (w as { openAtLogin: boolean }).openAtLogin)).toEqual([true, false]);
    expect(h.controller.getSettings().openAtLogin).toBe(false);
    // The queue keeps working after a failed change.
    h.store.saveSettings = save;
    await expect(h.controller.updateSettings({ language: 'en' })).resolves.toMatchObject({ language: 'en', openAtLogin: false });
  });

  it('keeps a confirmed logged-out account logged-out even when usage would read ok (CR-02)', async () => {
    const h = await setup({ accounts: [{ id: 'c1', provider: 'claude' }], adapters: { claude: { loggedIn: false } } });
    await h.controller.start();
    await until(() => h.windows.last()?.usage[0]?.state === 'logged-out');
    for (let round = 2; round <= 4; round += 1) {
      await h.controller.refreshNow('c1');
      await until(() => h.calls.filter((c) => c === 'claude:identity:c1').length >= round);
      await until(() => h.windows.last()?.refresh.inFlight === false);
    }
    expect(h.calls).not.toContain('claude:usage:c1');
    expect(h.windows.states().some((s) => s.usage[0]?.state === 'ok')).toBe(false);
    expect(h.windows.last()?.usage[0]?.state).toBe('logged-out');
  });

  it('serializes account changes so concurrent adds and renames all persist (CR-04)', async () => {
    const h = await setup({ accounts: [{ id: 'a1', provider: 'codex' }] });
    await h.controller.start();
    await Promise.all([
      h.controller.addAccount('grok', 'G'),
      h.controller.addAccount('claude', 'C'),
      h.controller.renameAccount('a1', 'Renamed'),
    ]);
    expect(h.controller.listAccounts().map((a) => [a.id, a.label, a.order])).toEqual([
      ['a1', 'Renamed', 0],
      ['n1', 'G', 1],
      ['n2', 'C', 2],
    ]);
    const saved = JSON.parse(await readFile(path.join(h.dir, 'accounts.json'), 'utf8')) as { accounts: { id: string }[] };
    expect(saved.accounts.map((a) => a.id)).toEqual(['a1', 'n1', 'n2']);
  });

  it('does not start the scheduler when stopped while start() is pending (CR-05)', async () => {
    const h = await setup({ accounts: [{ id: 'a1', provider: 'codex' }] });
    const starting = h.controller.start();
    h.controller.stop();
    await starting;
    await new Promise((resolve) => setTimeout(resolve, 50));
    expect(h.calls.filter((c) => c.includes(':usage:') || c.includes(':identity:'))).toEqual([]);
  });

  it('re-detects a CLI on request and reports detection in progress (P-06)', async () => {
    const h = await setup({ adapters: { grok: { found: false } } });
    await h.controller.start();
    await until(() => h.windows.last()?.cli.grok.state === 'missing');
    const before = h.windows.states().length;
    h.controller.redetectCli('grok');
    await until(() => h.windows.states().length > before + 1);
    expect(h.windows.states().slice(before).map((s) => s.cli.grok.state)).toEqual(['unknown', 'missing']);
    expect(h.windows.last()?.cli.codex.state).toBe('found');
  });

  it('adopts an externally changed autostart registration without re-registering', async () => {
    const h = await setup({ autostartSupported: true, loginItems: [{ name: 'AIUsageWidgetV2', enabled: true }] });
    await h.controller.start();
    expect(h.controller.getSettings().openAtLogin).toBe(true);
    expect(h.writes).toEqual([]);
  });

  it('re-registers autostart for this executable when the saved "on" has no entry for it', async () => {
    // What an install after a dev run looks like: Electron lists no entry for the new path.
    const h = await setup({ autostartSupported: true, savedOpenAtLogin: true, loginItems: [] });
    await h.controller.start();
    expect(h.writes).toEqual([
      { openAtLogin: true, path: 'C:\\app.exe', args: ['--autostart'], name: 'AIUsageWidgetV2', enabled: true },
    ]);
    expect(h.controller.getSettings().openAtLogin).toBe(true);
  });

  it('leaves an entry that Task Manager switched off alone and adopts "off"', async () => {
    const h = await setup({
      autostartSupported: true,
      savedOpenAtLogin: true,
      loginItems: [{ name: 'AIUsageWidgetV2', enabled: false }],
    });
    await h.controller.start();
    expect(h.writes).toEqual([]);
    expect(h.controller.getSettings().openAtLogin).toBe(false);
  });

  it('registers nothing when autostart is off and no entry exists', async () => {
    const h = await setup({ autostartSupported: true, savedOpenAtLogin: false, loginItems: [] });
    await h.controller.start();
    expect(h.writes).toEqual([]);
    expect(h.controller.getSettings().openAtLogin).toBe(false);
  });

  it('routes the Claude bridge only for Claude accounts', async () => {
    const h = await setup({ accounts: [{ id: 'c1', provider: 'claude' }, { id: 'x1', provider: 'codex' }] });
    await h.controller.start();
    await expect(h.controller.bridgeInstallDefault('x1')).rejects.toMatchObject({ code: 'invalid-request' });
    await expect(h.controller.bridgeInstallDefault('c1')).resolves.toMatchObject({ installed: true, targetAccountId: 'c1' });
    await expect(h.controller.bridgeUninstallDefault()).rejects.toMatchObject({ code: 'internal', detail: 'bridge-not-installed' });
  });
});
