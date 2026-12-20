// Parser for agy's usage answer: `agy usage --json` (agy 1.6.1, DECISIONS 26.12.20) or, on an agy
// without that subcommand, `agy -p "/usage" --output-format json` (agy 1.2.6, DECISIONS 26.09.19
// 11:42). Both print the same JSON. Only structured fields are read; the human-readable `response`
// text is ignored.

import type { QuotaWindow } from '../../../shared/types';
import { SESSION_WINDOW_MINUTES, WEEKLY_WINDOW_MINUTES, normalizePercent } from '../../../shared/usage';
import { normalizeDetail } from '../../../shared/validate';

export const MAX_GROUP_LABEL_LENGTH = 40;
export const MAX_GROUP_DETAIL_LENGTH = 120;

export type AgyUsageParse =
  | { kind: 'ok'; windows: QuotaWindow[] }
  /**
   * Valid JSON that is not a zero-turn usage command result (the slash command was not expanded,
   * a conversation was opened or tokens were spent). The caller stops calling agy.
   */
  | { kind: 'not-usage-command' }
  /**
   * The CLI answered but reported a failure status. `reason` is the CLI's own short text, for masked
   * logging only; `reasonField` names the JSON key it came from so the real failure shape can be pinned.
   */
  | { kind: 'failed'; status: string; reason?: string; reasonField?: string }
  | { kind: 'malformed' };

const WINDOW_MINUTES: Readonly<Record<string, number>> = {
  '5h': SESSION_WINDOW_MINUTES,
  weekly: WEEKLY_WINDOW_MINUTES,
};

/** agy 1.6.1 group description: "Models within this group: Gemini Neon, Gemini Carbon, …". */
const GROUP_MODELS_PATTERN = /^\s*Models within this group:\s*([\s\S]+)$/i;

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value);
}

/** Group names come from the CLI; keep them short and free of control characters before they reach the UI. */
export function sanitizeGroupLabel(value: unknown): string | undefined {
  if (typeof value !== 'string') return undefined;
  // eslint-disable-next-line no-control-regex
  const cleaned = value.replace(/[\u0000-\u001f\u007f]/g, ' ').replace(/\s+/g, ' ').trim();
  if (cleaned === '') return undefined;
  return cleaned.length > MAX_GROUP_LABEL_LENGTH ? `${cleaned.slice(0, MAX_GROUP_LABEL_LENGTH - 1)}…` : cleaned;
}

/** The model list of a group, for display only; any other description is not shown. */
export function groupModels(description: unknown): string | undefined {
  if (typeof description !== 'string') return undefined;
  const match = GROUP_MODELS_PATTERN.exec(description);
  return (match?.[1] === undefined ? null : normalizeDetail(match[1], MAX_GROUP_DETAIL_LENGTH)) ?? undefined;
}

function parseResetTime(value: unknown): number | null {
  if (typeof value !== 'string') return null;
  const ms = Date.parse(value);
  return Number.isFinite(ms) && ms > 0 ? ms : null;
}

function toWindow(bucket: unknown, label: string | undefined, labelDetail: string | undefined): QuotaWindow | null {
  if (!isRecord(bucket)) return null;
  const windowMinutes = typeof bucket.window === 'string' ? (WINDOW_MINUTES[bucket.window] ?? null) : null;
  const kind: QuotaWindow['kind'] =
    windowMinutes === SESSION_WINDOW_MINUTES ? 'session' : windowMinutes === WEEKLY_WINDOW_MINUTES ? 'weekly' : 'other';
  const resetsAt = parseResetTime(bucket.reset_time);
  const named = (window: QuotaWindow): QuotaWindow => {
    if (label !== undefined) window.label = label;
    if (labelDetail !== undefined) window.labelDetail = labelDetail;
    return window;
  };
  // agy 1.6.1: a disabled bucket is not a limit right now. Its fraction (0.99998 measured) means
  // nothing, so it never becomes a number; the window is kept so the UI can say it is off.
  if (bucket.disabled === true) return named({ kind, usedPercent: null, resetsAt, windowMinutes, disabled: true });
  const remaining = bucket.remaining_fraction;
  // A missing or non-numeric fraction stays unknown (null); it is never read as 0 % or 100 %. So
  // does any fraction next to a `disabled` flag that is neither true nor false (unknown shape).
  const usedPercent =
    (bucket.disabled === undefined || bucket.disabled === false) &&
    typeof remaining === 'number' && Number.isFinite(remaining) && remaining >= 0 && remaining <= 1
      ? normalizePercent((1 - remaining) * 100)
      : null;
  if (usedPercent === null && resetsAt === null) return null;
  return named({ kind, usedPercent, resetsAt, windowMinutes });
}

/** Session before weekly inside a group; groups keep the order the CLI reported. */
const KIND_ORDER: Readonly<Record<QuotaWindow['kind'], number>> = { session: 0, weekly: 1, other: 2 };

/**
 * The answer of a usage command that ran no model: no turn, no conversation and no token spent
 * (measured on 1.2.6 and 1.6.1: `num_turns:0`, `conversation_id:""`, every token count 0).
 */
function isZeroTurnUsageCommand(root: Record<string, unknown>): boolean {
  const command = root.command;
  if (!isRecord(command) || command.name !== 'usage' || root.num_turns !== 0) return false;
  if (root.conversation_id !== undefined && root.conversation_id !== '') return false;
  const usage = root.usage;
  if (usage === undefined) return true;
  return isRecord(usage) && Object.values(usage).every((count) => count === 0);
}

export function parseAgyUsage(stdout: string): AgyUsageParse {
  let root: unknown;
  try {
    root = JSON.parse(stdout.trim());
  } catch {
    return { kind: 'malformed' };
  }
  if (!isRecord(root)) return { kind: 'malformed' };
  if (typeof root.status === 'string' && root.status !== 'SUCCESS') {
    const failed: { kind: 'failed'; status: string; reason?: string; reasonField?: string } = { kind: 'failed', status: root.status.slice(0, 40) };
    // Seen 7 times (26.09.20–26): status "ERROR" with "/usage failed: … UNKNOWN (code 500) …". Which key
    // carried that text was not recorded, so take the first short text and report the key with it.
    for (const key of ['error', 'message', 'response']) {
      const field = root[key];
      const value = isRecord(field) ? field.message : field;
      if (typeof value === 'string' && value.trim() !== '') {
        failed.reason = value.replace(/\s+/g, ' ').trim().slice(0, 160);
        failed.reasonField = isRecord(field) ? `${key}.message` : key;
        break;
      }
    }
    return failed;
  }
  if (root.status !== 'SUCCESS') return { kind: 'malformed' };

  if (!isZeroTurnUsageCommand(root)) return { kind: 'not-usage-command' };
  const data = (root.command as Record<string, unknown>).data;
  if (!isRecord(data) || !Array.isArray(data.groups)) return { kind: 'malformed' };

  const windows: QuotaWindow[] = [];
  for (const group of data.groups) {
    if (!isRecord(group) || !Array.isArray(group.buckets)) continue;
    const label = sanitizeGroupLabel(group.name);
    const models = groupModels(group.description);
    const parsed = group.buckets.map((bucket) => toWindow(bucket, label, models)).filter((w): w is QuotaWindow => w !== null);
    parsed.sort((a, b) => KIND_ORDER[a.kind] - KIND_ORDER[b.kind]);
    windows.push(...parsed);
  }
  return { kind: 'ok', windows };
}
