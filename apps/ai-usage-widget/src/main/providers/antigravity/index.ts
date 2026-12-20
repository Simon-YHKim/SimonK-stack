// Antigravity provider (DECISIONS 26.09.19 11:42): one account that reuses the user's own
// `agy` sign-in. Usage comes only from the official CLI: the `agy usage --json` subcommand
// ("Show account quota usage", no model call, DECISIONS 26.12.20), or on an agy without that
// subcommand the `/usage` slash command in print mode. The adapter never reads the Windows
// credential store, never calls Google endpoints and never talks to the IDE's local language
// server.

import { mkdir, rm } from 'node:fs/promises';
import path from 'node:path';
import { maskSecrets } from '../../../shared/mask';
import type { Account, ErrorCode, LoginEvent, UsageSnapshot } from '../../../shared/types';
import { createEmptySnapshot } from '../../../shared/usage';
import { defaultResolveDeps, resolveCommand, type ResolveDeps } from '../../cli/resolve';
import { BASE_ENV_ALLOW, SpawnError, run, type EnvPolicy, type ResolvedCommand } from '../../cli/spawn';
import { stripAnsi } from '../../cli/text';
import { isPathInside } from '../../paths';
import { ProviderError, type CliInfo, type ProviderAdapter, type ProviderDeps, type ProviderIdentity } from '../types';
import { parseAgyUsage } from './usage';

export interface AntigravityTimeouts {
  /** `agy --version` and the one-time `agy usage --help` check. */
  versionMs: number;
  /** Hard kill limit of one usage run (11 s measured for `agy usage --json` on 1.6.1); agy's own `--print-timeout` of the legacy path is set below it. */
  usageMs: number;
  printTimeoutSec: number;
  /** Pause before the single retry after the quota service answered 5xx. */
  serverRetryDelayMs: number;
}

export const DEFAULT_ANTIGRAVITY_TIMEOUTS: AntigravityTimeouts = {
  versionMs: 20_000,
  usageMs: 45_000,
  printTimeoutSec: 30,
  serverRetryDelayMs: 3_000,
};

export type AgyCliResolution = { ok: true; command: ResolvedCommand; source: string } | { ok: false; code: ErrorCode };

export interface AntigravityAdapterOptions {
  /** Test hook: replaces CLI discovery. */
  resolveCli?: () => AgyCliResolution;
  resolveDeps?: ResolveDeps;
  timeouts?: Partial<AntigravityTimeouts>;
  /** How long a result from getIdentity may be reused by the next fetchUsage (and vice versa). */
  primeTtlMs?: number;
}

/** Credential and endpoint overrides that must never reach the child (defence in depth over the whitelist). */
export const AGY_ENV_REMOVE: readonly string[] = [
  'GEMINI_API_KEY',
  'GOOGLE_API_KEY',
  'GOOGLE_APPLICATION_CREDENTIALS',
  'GOOGLE_CLOUD_PROJECT',
  'AGY_ADC_AUTH',
  'ANTIGRAVITY_EXECUTABLE_DATA_DIR',
  'ANTIGRAVITY_CSRF_TOKEN',
];

/**
 * The updater is off so a background refresh can never raise a UAC elevation prompt or open a
 * console window. The value must be the literal `true`: agy 1.3.3 ignores `1` and then spawns a
 * detached `agy --bg-updater` every 15 minutes, whose `agy --version` child gets a visible
 * console that takes the foreground (measured 26.10.12, DECISIONS 26.10.12 11:42).
 */
export const AGY_ENV_POLICY: EnvPolicy = {
  allow: BASE_ENV_ALLOW,
  remove: AGY_ENV_REMOVE,
  set: { AGY_CLI_DISABLE_AUTO_UPDATE: 'true', NO_COLOR: '1' },
};

/** PATH first, then the managed install `%LOCALAPPDATA%\agy\bin\agy.exe`. */
export function resolveAgyCli(env: NodeJS.ProcessEnv, resolveDeps: ResolveDeps): AgyCliResolution {
  const onPath = resolveCommand('agy', resolveDeps);
  if (onPath.ok) return { ok: true, command: onPath.command, source: onPath.source };
  const localAppData = env.LOCALAPPDATA;
  if (resolveDeps.platform === 'win32' && typeof localAppData === 'string' && localAppData !== '') {
    const managed = resolveCommand(path.win32.join(localAppData, 'agy', 'bin', 'agy.exe'), resolveDeps);
    if (managed.ok) return { ok: true, command: managed.command, source: managed.source };
  }
  if (onPath.code === 'node-not-found') return { ok: false, code: 'node-not-found' };
  return { ok: false, code: onPath.code === 'unsupported-shim' ? 'cli-unsupported-install' : 'cli-not-found' };
}

/** `1.2.6` or `agy 1.2.6` -> `1.2.6`. */
export function parseAgyVersion(output: string): string | undefined {
  return /\b(\d+\.\d+\.\d+(?:[-+][0-9A-Za-z.-]+)?)\b/.exec(stripAnsi(output))?.[1];
}

/** Sign-in wording of a CLI that has no account; anything else stays "unknown", never "logged out". */
const SIGNED_OUT_PATTERN = /\b(not (?:logged|signed) in|sign in required|login required|please (?:log|sign) in|unauthenticated)\b/i;

/** Connectivity wording; shown as a network error and retried with the normal back-off. */
const NETWORK_PATTERN = /\b(network|dns|econn\w*|enotfound|etimedout|timed? ?out|connection (?:refused|reset|closed)|unreachable|tls|socket hang up|offline)\b/i;

/**
 * `/usage` itself ran but Google's quota service answered 5xx (seen 7 times 26.09.20–26 as
 * "/usage failed: … UNKNOWN (code 500) …", each time fine on the next refresh). The usage command
 * spends no request (`num_turns:0`), so one short retry inside the same refresh is free. The
 * wording of the same failure from `agy usage` was not captured yet; the slash is optional.
 */
const SERVER_ERROR_PATTERN = /\/?usage failed:[^\n]*\(code 5\d\d\)/i;

/** The subcommand that prints quota usage without a model call (agy 1.6.1 `agy usage --help`). */
export const AGY_USAGE_ARGS: readonly string[] = ['usage', '--json'];

/**
 * First line of `agy usage --help` on an agy that has the subcommand: "Usage: agy.exe usage
 * [flags]" (1.6.1). An agy without it prints its root help or refuses the argument; `--help`
 * never runs a model either way.
 */
export const USAGE_SUBCOMMAND_HELP = /^\s*usage:\s+\S*?\bagy(?:\.exe)?\s+usage(?:\s|$)/i;

type UsageMode = 'subcommand' | 'legacy';

function pause(ms: number, signal: AbortSignal): Promise<boolean> {
  return new Promise((resolve) => {
    if (signal.aborted) {
      resolve(false);
      return;
    }
    const onAbort = (): void => {
      clearTimeout(timer);
      resolve(false);
    };
    const timer = setTimeout(() => {
      signal.removeEventListener('abort', onAbort);
      resolve(true);
    }, ms);
    signal.addEventListener('abort', onAbort, { once: true });
  });
}

type ProbeResult =
  | { kind: 'ok'; windows: UsageSnapshot['windows'] }
  | { kind: 'failed'; state: 'error' | 'unavailable' | 'logged-out'; code: ErrorCode };

interface Primed {
  at: number;
  result: ProbeResult;
}

export function createAntigravityAdapter(deps: ProviderDeps, options: AntigravityAdapterOptions = {}): ProviderAdapter {
  const { logger } = deps;
  const timeouts: AntigravityTimeouts = { ...DEFAULT_ANTIGRAVITY_TIMEOUTS, ...options.timeouts };
  const primeTtlMs = options.primeTtlMs ?? 15_000;
  const profilesRoot = path.join(deps.profilesRoot, 'antigravity');
  const primedForUsage = new Map<string, Primed>();
  const primedForIdentity = new Map<string, Primed>();
  const inFlight = new Map<string, Promise<ProbeResult>>();
  /**
   * Set when a usage run came back as something other than a zero-turn command result, i.e. the
   * CLI treated it as an AI prompt or spent tokens. Further runs could spend the user's quota on
   * every refresh, so the adapter stops calling agy until the app restarts.
   */
  let slashCommandUnsupported = false;
  /** Which usage command this agy has; checked once per app run with `agy usage --help`. */
  let usageMode: UsageMode | null = null;

  const resolveCli = (): AgyCliResolution =>
    options.resolveCli?.() ?? resolveAgyCli(deps.env, options.resolveDeps ?? { ...defaultResolveDeps(), env: deps.env });

  const profileDirOf = (account: Account): string => {
    if (account.provider !== 'antigravity' || !isPathInside(profilesRoot, account.profileDir)) {
      throw new ProviderError('internal', 'antigravity profile dir is outside the profiles root');
    }
    return path.resolve(account.profileDir);
  };

  const fail = (state: 'error' | 'unavailable' | 'logged-out', code: ErrorCode): ProbeResult => ({ kind: 'failed', state, code });

  const spawnFailure = (error: unknown, signal: AbortSignal): ProbeResult => {
    if (signal.aborted) return fail('error', 'cancelled');
    return fail('error', error instanceof SpawnError && error.code === 'cli-not-found' ? 'cli-not-found' : 'spawn-failed');
  };

  /**
   * `agy usage` where it exists (no model call, no conversation); otherwise the older `/usage`
   * slash command, which kept the zero-turn guard since 26.09.19. A check that does not finish
   * is reported as a failure of this refresh and repeated on the next one.
   */
  const detectUsageMode = async (cli: ResolvedCommand, dir: string, signal: AbortSignal): Promise<UsageMode | ProbeResult> => {
    if (usageMode !== null) return usageMode;
    let result;
    try {
      result = await run(cli, ['usage', '--help'], { env: AGY_ENV_POLICY, parentEnv: deps.env, cwd: dir, timeoutMs: timeouts.versionMs, signal });
    } catch (error) {
      return spawnFailure(error, signal);
    }
    if (result.aborted) return fail('error', 'cancelled');
    if (result.timedOut) return fail('error', 'timeout');
    const firstLine = stripAnsi(`${result.stdout}\n${result.stderr}`).split(/\r?\n/).find((line) => line.trim() !== '') ?? '';
    usageMode = USAGE_SUBCOMMAND_HELP.test(firstLine) ? 'subcommand' : 'legacy';
    logger.info('agy usage subcommand', { supported: usageMode === 'subcommand', exitCode: result.exitCode });
    return usageMode;
  };

  const probeOnce = async (account: Account, signal: AbortSignal): Promise<ProbeResult> => {
    if (slashCommandUnsupported) return fail('unavailable', 'cli-unsupported-version');
    let dir: string;
    try {
      dir = profileDirOf(account);
      await mkdir(dir, { recursive: true });
    } catch (error) {
      logger.error('antigravity working dir unusable', { accountId: account.id, error });
      return fail('error', 'internal');
    }
    const cli = resolveCli();
    if (!cli.ok) return fail('error', cli.code);
    const mode = await detectUsageMode(cli.command, dir, signal);
    if (typeof mode !== 'string') return mode;
    const args = mode === 'subcommand' ? [...AGY_USAGE_ARGS] :
      ['-p', '/usage', '--output-format', 'json', '--print-timeout', `${timeouts.printTimeoutSec}s`];

    for (let attempt = 1; ; attempt += 1) {
      let result;
      try {
        // An empty widget-owned cwd: agy must not pick up a project from wherever the app started.
        result = await run(cli.command, args, { env: AGY_ENV_POLICY, parentEnv: deps.env, cwd: dir, timeoutMs: timeouts.usageMs, signal });
      } catch (error) {
        return spawnFailure(error, signal);
      }
      if (result.aborted) return fail('error', 'cancelled');
      if (result.timedOut) return fail('error', 'timeout');

      const parsed = parseAgyUsage(result.stdout);
      if (parsed.kind === 'ok') {
        if (parsed.windows.length === 0) return fail('unavailable', 'quota-unavailable');
        return { kind: 'ok', windows: parsed.windows };
      }
      if (parsed.kind === 'not-usage-command') {
        slashCommandUnsupported = true;
        logger.warn('agy usage answer was not a zero-turn usage command; antigravity polling is off until restart', { accountId: account.id, mode });
        return fail('unavailable', 'cli-unsupported-version');
      }
      const text = stripAnsi(`${result.stdout}\n${result.stderr}`);
      if (SIGNED_OUT_PATTERN.test(text)) return fail('logged-out', 'not-logged-in');
      // Output may name the account, so only the status, a masked short reason, the key it came
      // from and the first stderr line are kept.
      // Connectivity wording wins over a 5xx code: those are not retried (DECISIONS 26.09.30, commit 51aee9b).
      const serverError = parsed.kind === 'failed' && SERVER_ERROR_PATTERN.test(text) && !NETWORK_PATTERN.test(text);
      const retry = serverError && attempt === 1;
      const stderrLine = stripAnsi(result.stderr).split(/\r?\n/).find((line) => line.trim() !== '');
      logger.info('agy usage run failed', {
        accountId: account.id,
        mode,
        attempt,
        exitCode: result.exitCode,
        parse: parsed.kind,
        status: parsed.kind === 'failed' ? parsed.status : undefined,
        reason: parsed.kind === 'failed' && parsed.reason !== undefined ? maskSecrets(parsed.reason) : undefined,
        reasonField: parsed.kind === 'failed' ? parsed.reasonField : undefined,
        stderr: stderrLine === undefined ? undefined : maskSecrets(stderrLine.trim().slice(0, 160)),
        durationMs: result.durationMs,
        serverError: serverError || undefined,
        retry: retry || undefined,
      });
      if (retry) {
        if (!(await pause(timeouts.serverRetryDelayMs, signal))) return fail('error', 'cancelled');
        continue;
      }
      if (NETWORK_PATTERN.test(text)) return fail('error', 'network');
      return fail('error', parsed.kind === 'failed' ? 'provider-error' : 'parse-error');
    }
  };

  /** One agy process per account at a time; concurrent callers share the run. */
  const probe = (account: Account, signal: AbortSignal): Promise<ProbeResult> => {
    const running = inFlight.get(account.id);
    if (running !== undefined) return running;
    const promise = probeOnce(account, signal).finally(() => {
      if (inFlight.get(account.id) === promise) inFlight.delete(account.id);
    });
    inFlight.set(account.id, promise);
    return promise;
  };

  const prime = (map: Map<string, Primed>, accountId: string, result: ProbeResult): void => {
    if (result.kind === 'failed' && result.code === 'cancelled') return;
    map.set(accountId, { at: deps.now(), result });
  };

  const takePrimed = (map: Map<string, Primed>, accountId: string): ProbeResult | undefined => {
    const entry = map.get(accountId);
    map.delete(accountId);
    if (entry === undefined || deps.now() - entry.at > primeTtlMs) return undefined;
    return entry.result;
  };

  const toSnapshot = (account: Account, result: ProbeResult): UsageSnapshot => {
    const base = { accountId: account.id, provider: 'antigravity' as const, source: 'antigravity-cli-usage' as const };
    if (result.kind === 'failed') return createEmptySnapshot({ ...base, state: result.state, errorCode: result.code });
    const now = deps.now();
    return { ...base, state: 'ok', windows: result.windows.map((w) => ({ ...w })), measuredAt: now, lastSuccessAt: now };
  };

  return {
    id: 'antigravity',
    // Sign-in happens in the user's own terminal; the widget never opens a login URL for it.
    loginUrlHosts: [],

    async detectCli(signal) {
      const cli = resolveCli();
      if (!cli.ok) return { found: false, errorCode: cli.code };
      try {
        const result = await run(cli.command, ['--version'], {
          env: AGY_ENV_POLICY,
          parentEnv: deps.env,
          timeoutMs: timeouts.versionMs,
          signal,
        });
        const info: CliInfo = { found: true, path: cli.source };
        const version = parseAgyVersion(`${result.stdout}\n${result.stderr}`);
        if (version !== undefined) info.version = version;
        if (result.timedOut) info.errorCode = 'timeout';
        else if (result.aborted) info.errorCode = 'cancelled';
        return info;
      } catch (error) {
        const code: ErrorCode = error instanceof SpawnError && error.code === 'cli-not-found' ? 'cli-not-found' : 'spawn-failed';
        return { found: false, errorCode: code };
      }
    },

    async ensureProfileDir(account) {
      await mkdir(profileDirOf(account), { recursive: true });
    },

    /** No widget-driven login exists (PROVIDER_TRAITS.antigravity.widgetLogin is false); answer instead of hanging. */
    startLogin(_account, emit: (event: LoginEvent) => void) {
      try {
        emit({ type: 'error', code: 'not-implemented' });
      } catch (error) {
        logger.warn('login event listener threw', error);
      }
      return Promise.resolve();
    },

    async getIdentity(account, signal): Promise<ProviderIdentity> {
      const result = takePrimed(primedForIdentity, account.id) ?? (await probe(account, signal));
      prime(primedForUsage, account.id, result);
      // `/usage` only answers for a signed-in CLI; it reports neither e-mail nor plan.
      if (result.kind === 'ok') return { loggedIn: true };
      if (result.state === 'logged-out') return { loggedIn: false };
      throw new ProviderError(result.code, 'antigravity login state could not be determined');
    },

    async fetchUsage(account, signal) {
      const result = takePrimed(primedForUsage, account.id) ?? (await probe(account, signal));
      prime(primedForIdentity, account.id, result);
      return toSnapshot(account, result);
    },

    async removeProfile(account) {
      const dir = profileDirOf(account);
      primedForUsage.delete(account.id);
      primedForIdentity.delete(account.id);
      await inFlight.get(account.id)?.catch(() => undefined);
      // Only the widget-owned working dir; the user's agy sign-in is untouched.
      await rm(dir, { recursive: true, force: true, maxRetries: 10, retryDelay: 200 });
    },
  };
}
