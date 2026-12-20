// Adapter tests against test-fixtures/fake-agy.cjs (a fake agy binary run with node).
// No real agy.exe, Windows credential store or Google account is involved.
import { mkdtemp, readFile, rm, stat } from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { afterEach, beforeEach, describe, expect, it } from 'vitest';
import type { Account, LoginEvent } from '../../../shared/types';
import { createLogger } from '../../log';
import { profileDirFor } from '../../paths';
import { ProviderError, type ProviderDeps } from '../types';
import { createAntigravityAdapter, parseAgyVersion, resolveAgyCli, type AntigravityAdapterOptions } from './index';

const FIXTURE = fileURLToPath(new URL('./test-fixtures/fake-agy.cjs', import.meta.url));
const NOW = Date.parse('2026-09-19T03:00:00Z');
const LEAK_KEY = 'gemini-test-key-must-not-leak-000000';
const TEST_TIMEOUT = 30_000;

let root: string;
let logLines: string[];
let clock: number;

beforeEach(async () => {
  root = await mkdtemp(path.join(os.tmpdir(), 'agy-adapter-test-'));
  logLines = [];
  clock = NOW;
});

afterEach(async () => {
  await rm(root, { recursive: true, force: true, maxRetries: 10, retryDelay: 200 });
});

function makeDeps(): ProviderDeps {
  const localDataRoot = path.join(root, 'local');
  return {
    logger: createLogger({ sinks: [{ write: (line) => logLines.push(line) }], minLevel: 'debug', scope: 'test' }),
    now: () => clock,
    appVersion: '2.0.0-test',
    localDataRoot,
    profilesRoot: path.join(localDataRoot, 'profiles'),
    bridgeRoot: path.join(localDataRoot, 'bridge'),
    resourcesDir: path.join(root, 'resources'),
    homeDir: path.join(root, 'home'),
    env: { ...process.env, GEMINI_API_KEY: LEAK_KEY },
  };
}

function makeAccount(deps: ProviderDeps, id = 'acct-1'): Account {
  return {
    id,
    provider: 'antigravity',
    label: 'Antigravity test',
    enabled: true,
    order: 0,
    profileDir: profileDirFor(deps.profilesRoot, 'antigravity', id),
    createdAt: NOW,
  };
}

interface Call {
  args: string[];
  cwd: string;
  autoUpdateOff: string | null;
  leakedKey: string | null;
}

function setup(scenario: string, options: AntigravityAdapterOptions = {}) {
  const deps = makeDeps();
  const account = makeAccount(deps);
  const callLog = path.join(root, 'calls.jsonl');
  const adapter = createAntigravityAdapter(deps, {
    resolveCli: () => ({ ok: true, command: { file: process.execPath, prefixArgs: [FIXTURE, scenario, callLog] }, source: 'fake-agy' }),
    ...options,
  });
  const calls = async (): Promise<Call[]> => {
    const text = await readFile(callLog, 'utf8').catch(() => '');
    return text
      .split('\n')
      .filter((line) => line !== '')
      .map((line) => JSON.parse(line) as Call);
  };
  return { deps, account, adapter, calls };
}

const never = new AbortController().signal;

const isHelpProbe = (call: Call): boolean => call.args[0] === 'usage' && call.args.includes('--help');
/** Runs that asked for quota numbers (not the `--help` capability probe). */
const usageRuns = (all: Call[]): Call[] => all.filter((call) => !isHelpProbe(call) && call.args[0] !== '--version');

describe('antigravity adapter', () => {
  it(
    'reads usage through the `agy usage --json` subcommand in its own empty folder with the updater off',
    async () => {
      const { adapter, account, calls } = setup('ok');
      const snapshot = await adapter.fetchUsage(account, never);

      expect(snapshot).toMatchObject({
        accountId: account.id,
        provider: 'antigravity',
        source: 'antigravity-cli-usage',
        state: 'ok',
        measuredAt: NOW,
        lastSuccessAt: NOW,
      });
      expect(snapshot.windows.map((w) => `${w.label}:${w.kind}:${w.disabled === true ? 'off' : w.usedPercent}`)).toEqual([
        'Gemini Models:session:off',
        'Gemini Models:weekly:100',
        'Claude and GPT models:session:0',
        'Claude and GPT models:weekly:0',
      ]);

      // The subcommand is checked once with `--help` (no model call), then asked for JSON.
      const all = await calls();
      expect(all.map((call) => call.args)).toEqual([['usage', '--help'], ['usage', '--json']]);
      for (const call of all) {
        expect(path.resolve(call.cwd)).toBe(path.resolve(account.profileDir));
        // agy only honours the literal `true`; with `1` its background updater still runs.
        expect(call.autoUpdateOff).toBe('true');
        expect(call.leakedKey).toBeNull();
      }
      expect(all.some((call) => call.args.includes('-p'))).toBe(false);
      expect(logLines.join('\n')).not.toContain(LEAK_KEY);
    },
    TEST_TIMEOUT,
  );

  it(
    'checks for the subcommand once per run and then only asks for usage',
    async () => {
      const { adapter, account, calls } = setup('ok');
      await adapter.fetchUsage(account, never);
      clock += 60_000;
      await adapter.fetchUsage(account, never);
      const all = await calls();
      expect(all.filter(isHelpProbe)).toHaveLength(1);
      expect(usageRuns(all).map((call) => call.args)).toEqual([['usage', '--json'], ['usage', '--json']]);
    },
    TEST_TIMEOUT,
  );

  it(
    'falls back to `agy -p /usage` only when the installed agy has no usage subcommand',
    async () => {
      const { adapter, account, calls } = setup('legacy');
      const snapshot = await adapter.fetchUsage(account, never);
      expect(snapshot.state).toBe('ok');
      expect(snapshot.windows.map((w) => `${w.label}:${w.kind}`)).toEqual([
        'Gemini Models:session',
        'Gemini Models:weekly',
        'Claude and GPT models:session',
        'Claude and GPT models:weekly',
      ]);
      clock += 60_000;
      await adapter.fetchUsage(account, never);
      const all = await calls();
      expect(all.filter(isHelpProbe)).toHaveLength(1);
      // `agy usage --json` is never tried on an agy whose help does not list it.
      expect(usageRuns(all).map((call) => call.args)).toEqual([
        ['-p', '/usage', '--output-format', 'json', '--print-timeout', '30s'],
        ['-p', '/usage', '--output-format', 'json', '--print-timeout', '30s'],
      ]);
      const line = logLines.find((entry) => entry.includes('agy usage subcommand')) ?? '';
      expect(line).toContain('"supported":false');
    },
    TEST_TIMEOUT,
  );

  it(
    'reports a help probe that does not finish as a timeout, runs no usage command, and probes again next time',
    async () => {
      const { adapter, account, calls } = setup('help-hang', { timeouts: { versionMs: 1_000 } });
      expect(await adapter.fetchUsage(account, never)).toMatchObject({ state: 'error', errorCode: 'timeout', windows: [] });
      expect(usageRuns(await calls())).toHaveLength(0);
      clock += 60_000;
      await adapter.fetchUsage(account, never);
      expect((await calls()).filter(isHelpProbe)).toHaveLength(2);
    },
    TEST_TIMEOUT,
  );

  it(
    'shares one agy run between getIdentity and the following fetchUsage',
    async () => {
      const { adapter, account, calls } = setup('ok');
      await expect(adapter.getIdentity(account, never)).resolves.toEqual({ loggedIn: true });
      const snapshot = await adapter.fetchUsage(account, never);
      expect(snapshot.state).toBe('ok');
      expect(usageRuns(await calls())).toHaveLength(1);

      clock += 60_000;
      await adapter.fetchUsage(account, never);
      expect(usageRuns(await calls())).toHaveLength(2);
    },
    TEST_TIMEOUT,
  );

  it.each(['prompt', 'tokens', 'legacy-prompt'])(
    'stops calling agy for the rest of the run once the answer is not a zero-turn usage command (%s)',
    async (scenario) => {
      const { adapter, account, calls } = setup(scenario);
      const first = await adapter.fetchUsage(account, never);
      expect(first).toMatchObject({ state: 'unavailable', errorCode: 'cli-unsupported-version', windows: [] });

      clock += 60_000;
      const second = await adapter.fetchUsage(account, never);
      expect(second).toMatchObject({ state: 'unavailable', errorCode: 'cli-unsupported-version' });
      await expect(adapter.getIdentity(account, never)).rejects.toMatchObject({ code: 'cli-unsupported-version' });
      // One spent request at most: the later refreshes never reached the CLI.
      expect(usageRuns(await calls())).toHaveLength(1);
    },
    TEST_TIMEOUT,
  );

  it(
    'reports a signed-out CLI as logged-out and unparseable output as an error with no values',
    async () => {
      const signedOut = setup('signed-out');
      await expect(signedOut.adapter.getIdentity(signedOut.account, never)).resolves.toEqual({ loggedIn: false });
      clock += 60_000;
      expect(await signedOut.adapter.fetchUsage(signedOut.account, never)).toMatchObject({
        state: 'logged-out',
        errorCode: 'not-logged-in',
        windows: [],
        measuredAt: null,
      });

      const garbage = setup('garbage');
      expect(await garbage.adapter.fetchUsage(garbage.account, never)).toMatchObject({ state: 'error', errorCode: 'parse-error', windows: [] });
      clock += 60_000;
      const identity = garbage.adapter.getIdentity(garbage.account, never);
      await expect(identity).rejects.toBeInstanceOf(ProviderError);
      await expect(identity).rejects.toMatchObject({ code: 'parse-error' });
    },
    TEST_TIMEOUT,
  );

  it(
    'classifies a connectivity failure as network and logs a masked reason for the next diagnosis',
    async () => {
      const { adapter, account, calls } = setup('network-error');
      expect(await adapter.fetchUsage(account, never)).toMatchObject({ state: 'error', errorCode: 'network', windows: [] });
      const line = logLines.find((entry) => entry.includes('agy usage run failed')) ?? '';
      expect(line).toContain('"status":"ERROR"');
      expect(line).toContain('"reasonField":"error"');
      expect(line).toContain('connection reset by peer');
      expect(line).not.toContain('someone@example.com');
      // Only a quota-service 5xx is retried.
      expect(usageRuns(await calls())).toHaveLength(1);
    },
    TEST_TIMEOUT,
  );

  it(
    'retries once inside the same refresh when the quota service answered 5xx',
    async () => {
      const { adapter, account, calls } = setup('server-error-once', { timeouts: { serverRetryDelayMs: 20 } });
      const snapshot = await adapter.fetchUsage(account, never);
      expect(snapshot).toMatchObject({ state: 'ok', lastSuccessAt: NOW });
      expect(snapshot.windows.length).toBeGreaterThan(0);
      expect(usageRuns(await calls())).toHaveLength(2);
      const line = logLines.find((entry) => entry.includes('agy usage run failed')) ?? '';
      expect(line).toContain('"attempt":1');
      expect(line).toContain('"serverError":true');
      expect(line).toContain('"retry":true');
    },
    TEST_TIMEOUT,
  );

  it(
    'gives up after one retry and reports a service error',
    async () => {
      const { adapter, account, calls } = setup('server-error', { timeouts: { serverRetryDelayMs: 20 } });
      expect(await adapter.fetchUsage(account, never)).toMatchObject({ state: 'error', errorCode: 'provider-error', windows: [] });
      expect(usageRuns(await calls())).toHaveLength(2);
      expect(logLines.filter((entry) => entry.includes('"retry":true'))).toHaveLength(1);
      expect(logLines.filter((entry) => entry.includes('"attempt":2'))).toHaveLength(1);
    },
    TEST_TIMEOUT,
  );

  it(
    'cancels without a second run when aborted during the retry pause',
    async () => {
      const { adapter, account, calls } = setup('server-error', { timeouts: { serverRetryDelayMs: 20_000 } });
      const controller = new AbortController();
      const pending = adapter.fetchUsage(account, controller.signal);
      for (let i = 0; i < 200 && !logLines.some((entry) => entry.includes('"retry":true')); i += 1) {
        await new Promise((resolve) => setTimeout(resolve, 50));
      }
      const abortedAt = Date.now();
      controller.abort();
      expect(await pending).toMatchObject({ state: 'error', errorCode: 'cancelled' });
      // The pause itself ends on abort: nowhere near the 20 s delay.
      expect(Date.now() - abortedAt).toBeLessThan(5_000);
      expect(usageRuns(await calls())).toHaveLength(1);
    },
    TEST_TIMEOUT,
  );

  it(
    'kills a hanging agy at the timeout and honours abort',
    async () => {
      const slow = setup('hang', { timeouts: { usageMs: 1_500 } });
      expect(await slow.adapter.fetchUsage(slow.account, never)).toMatchObject({ state: 'error', errorCode: 'timeout' });

      const aborted = setup('hang');
      const controller = new AbortController();
      const pending = aborted.adapter.fetchUsage(aborted.account, controller.signal);
      setTimeout(() => controller.abort(), 300);
      expect(await pending).toMatchObject({ state: 'error', errorCode: 'cancelled' });
    },
    TEST_TIMEOUT,
  );

  it(
    'has no widget login: startLogin answers not-implemented without starting agy',
    async () => {
      const { adapter, account, calls } = setup('ok');
      const events: LoginEvent[] = [];
      await adapter.startLogin(account, (event) => events.push(event), never);
      expect(events).toEqual([{ type: 'error', code: 'not-implemented' }]);
      expect(adapter.loginUrlHosts).toEqual([]);
      expect(await calls()).toHaveLength(0);
    },
    TEST_TIMEOUT,
  );

  it(
    'detects the CLI version and reports a missing CLI without throwing',
    async () => {
      const found = setup('ok');
      await expect(found.adapter.detectCli()).resolves.toMatchObject({ found: true, version: '1.2.6', path: 'fake-agy' });

      const missing = setup('ok', { resolveCli: () => ({ ok: false, code: 'cli-not-found' }) });
      await expect(missing.adapter.detectCli()).resolves.toEqual({ found: false, errorCode: 'cli-not-found' });
      expect(await missing.adapter.fetchUsage(missing.account, never)).toMatchObject({ state: 'error', errorCode: 'cli-not-found' });
    },
    TEST_TIMEOUT,
  );

  it(
    'creates and removes only the widget-owned folder and refuses paths outside the profiles root',
    async () => {
      const { adapter, account, deps } = setup('ok');
      await adapter.ensureProfileDir(account);
      expect((await stat(account.profileDir)).isDirectory()).toBe(true);
      await adapter.removeProfile(account);
      await expect(stat(account.profileDir)).rejects.toMatchObject({ code: 'ENOENT' });

      const outside: Account = { ...account, profileDir: path.join(deps.homeDir, '.gemini') };
      await expect(adapter.ensureProfileDir(outside)).rejects.toBeInstanceOf(ProviderError);
      await expect(adapter.removeProfile(outside)).rejects.toBeInstanceOf(ProviderError);
      const wrongProvider: Account = { ...account, provider: 'grok' };
      await expect(adapter.removeProfile(wrongProvider)).rejects.toBeInstanceOf(ProviderError);
    },
    TEST_TIMEOUT,
  );
});

describe('parseAgyVersion', () => {
  it('accepts the bare and the prefixed form', () => {
    expect(parseAgyVersion('1.2.6\n')).toBe('1.2.6');
    expect(parseAgyVersion('agy 1.3.0-beta.1')).toBe('1.3.0-beta.1');
    expect(parseAgyVersion('no version here')).toBeUndefined();
  });
});

describe('resolveAgyCli', () => {
  const managed = 'C:\\Users\\u\\AppData\\Local\\agy\\bin\\agy.exe';
  const env = { PATH: 'C:\\nowhere', PATHEXT: '.EXE', LOCALAPPDATA: 'C:\\Users\\u\\AppData\\Local' };

  it('falls back to the managed install folder when agy is not on PATH', () => {
    const result = resolveAgyCli(env, { platform: 'win32', env, isFile: (file) => file === managed, readText: () => '' });
    expect(result).toMatchObject({ ok: true, command: { file: managed, prefixArgs: [] } });
  });

  it('reports cli-not-found when agy is neither on PATH nor in the managed install folder', () => {
    const result = resolveAgyCli(env, { platform: 'win32', env, isFile: () => false, readText: () => '' });
    expect(result).toEqual({ ok: false, code: 'cli-not-found' });
  });
});
