import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { describe, expect, it } from 'vitest';
import { MAX_GROUP_DETAIL_LENGTH, MAX_GROUP_LABEL_LENGTH, parseAgyUsage, sanitizeGroupLabel } from './usage';

// Captured from `agy -p "/usage" --output-format json` (agy 1.2.6, 26.09.19); holds no account data.
const MEASURED = readFileSync(fileURLToPath(new URL('./test-fixtures/usage-1.2.6.json', import.meta.url)), 'utf8');
// Captured from `agy usage --json` (agy 1.6.1, Google AI Ultra, 26.12.20): Gemini weekly used up,
// so its 5-hour bucket is `disabled`; the Claude and GPT group is untouched. No account data.
const MEASURED_161 = readFileSync(fileURLToPath(new URL('./test-fixtures/usage-1.6.1.json', import.meta.url)), 'utf8');

function withBuckets(buckets: unknown[], extra: Record<string, unknown> = {}): string {
  return JSON.stringify({
    status: 'SUCCESS',
    num_turns: 0,
    command: { name: 'usage', data: { groups: [{ name: 'G', buckets }] } },
    ...extra,
  });
}

describe('parseAgyUsage (agy 1.6.1 `agy usage --json`)', () => {
  it('keeps every group, reads a disabled bucket as off (never 100 % left) and keeps the model list for display', () => {
    const parsed = parseAgyUsage(MEASURED_161);
    expect(parsed.kind).toBe('ok');
    if (parsed.kind !== 'ok') return;
    expect(parsed.windows.map((w) => [w.label, w.kind, w.usedPercent, w.disabled ?? false])).toEqual([
      ['Gemini Models', 'session', null, true],
      ['Gemini Models', 'weekly', 100, false],
      ['Claude and GPT models', 'session', 0, false],
      ['Claude and GPT models', 'weekly', 0, false],
    ]);
    const [geminiSession, geminiWeekly, otherSession] = parsed.windows;
    // remaining_fraction 0.99998 of a disabled bucket means nothing: no number, no reset.
    expect(geminiSession).toMatchObject({ usedPercent: null, resetsAt: null, windowMinutes: 300 });
    expect(geminiWeekly?.resetsAt).toBe(Date.parse('2026-12-20T23:46:04Z'));
    // A bucket without reset_time keeps its number; the reset stays unknown.
    expect(otherSession).toMatchObject({ usedPercent: 0, resetsAt: null });
    expect(parsed.windows.map((w) => w.labelDetail)).toEqual([
      'Gemini Neon, Gemini Carbon, Gemini Helium, Gemini Hydrogen, Orchestrator (Neon), Orchestrator (Carbon)',
      'Gemini Neon, Gemini Carbon, Gemini Helium, Gemini Hydrogen, Orchestrator (Neon), Orchestrator (Carbon)',
      'Claude Opus 5.5, Claude Sonnet 5.5',
      'Claude Opus 5.5, Claude Sonnet 5.5',
    ]);
  });

  it('keeps a disabled bucket even without a fraction or reset, and never turns its fraction into a number', () => {
    for (const remaining of [undefined, 0, 0.5, 1]) {
      expect(parseAgyUsage(withBuckets([{ window: '5h', disabled: true, remaining_fraction: remaining }]))).toEqual({
        kind: 'ok',
        windows: [{ kind: 'session', usedPercent: null, resetsAt: null, windowMinutes: 300, label: 'G', disabled: true }],
      });
    }
    // `disabled: false` is an ordinary limit.
    expect(parseAgyUsage(withBuckets([{ window: '5h', disabled: false, remaining_fraction: 0.25 }]))).toMatchObject({
      kind: 'ok',
      windows: [{ kind: 'session', usedPercent: 75 }],
    });
  });

  it('treats an unreadable disabled flag as an unknown limit, not as off and not as its fraction', () => {
    const parsed = parseAgyUsage(withBuckets([
      { window: 'weekly', disabled: 'yes', remaining_fraction: 0.5, reset_time: '2026-12-21T00:00:00Z' },
      { window: '5h', disabled: 1, remaining_fraction: 0.5 },
    ]));
    expect(parsed).toEqual({
      kind: 'ok',
      windows: [{ kind: 'weekly', usedPercent: null, resetsAt: Date.parse('2026-12-21T00:00:00Z'), windowMinutes: 10_080, label: 'G' }],
    });
  });

  it('reads the model list only from the "Models within this group:" description', () => {
    const groups = (description: unknown) => JSON.stringify({
      status: 'SUCCESS', num_turns: 0,
      command: { name: 'usage', data: { groups: [{ name: 'G', description, buckets: [{ window: 'weekly', remaining_fraction: 1 }] }] } },
    });
    expect(parseAgyUsage(groups('Models within this group:  A,\u0000 B\u202e '))).toMatchObject({ windows: [{ labelDetail: 'A, B' }] });
    for (const other of ['Some other text', '', 42, undefined, 'Models within this group:   ']) {
      const parsed = parseAgyUsage(groups(other));
      expect(parsed.kind === 'ok' && parsed.windows[0]?.labelDetail).toBeFalsy();
    }
    const long = parseAgyUsage(groups(`Models within this group: ${'Model X, '.repeat(40)}`));
    expect(long.kind === 'ok' && [...(long.windows[0]?.labelDetail ?? '')].length).toBe(MAX_GROUP_DETAIL_LENGTH);
  });

  it('accepts only a zero-turn command answer: no conversation, no tokens, status SUCCESS', () => {
    const base = JSON.parse(MEASURED_161) as Record<string, unknown>;
    const variant = (patch: Record<string, unknown>) => JSON.stringify({ ...base, ...patch });
    expect(parseAgyUsage(variant({ conversation_id: undefined })).kind).toBe('ok');
    expect(parseAgyUsage(variant({ usage: undefined })).kind).toBe('ok');
    expect(parseAgyUsage(variant({ conversation_id: 'c-123' }))).toEqual({ kind: 'not-usage-command' });
    expect(parseAgyUsage(variant({ conversation_id: 7 }))).toEqual({ kind: 'not-usage-command' });
    for (const key of ['input_tokens', 'output_tokens', 'thinking_tokens', 'cache_read_tokens', 'total_tokens']) {
      const usage = { ...(base.usage as Record<string, number>), [key]: 12 };
      expect(parseAgyUsage(variant({ usage }))).toEqual({ kind: 'not-usage-command' });
    }
    expect(parseAgyUsage(variant({ usage: 'lots' }))).toEqual({ kind: 'not-usage-command' });
    expect(parseAgyUsage(variant({ usage: { total_tokens: '0' } }))).toEqual({ kind: 'not-usage-command' });
    expect(parseAgyUsage(variant({ status: undefined }))).toEqual({ kind: 'malformed' });
  });
});

describe('parseAgyUsage', () => {
  it('reads the measured 1.2.6 output: two groups, session before weekly, labelled by group', () => {
    const parsed = parseAgyUsage(MEASURED);
    expect(parsed.kind).toBe('ok');
    if (parsed.kind !== 'ok') return;
    expect(parsed.windows.map((w) => [w.label, w.kind, w.windowMinutes])).toEqual([
      ['Gemini Models', 'session', 300],
      ['Gemini Models', 'weekly', 10_080],
      ['Claude and GPT models', 'session', 300],
      ['Claude and GPT models', 'weekly', 10_080],
    ]);
    const [geminiSession, , , thirdPartyWeekly] = parsed.windows;
    expect(geminiSession?.usedPercent).toBeCloseTo(0.0678, 3);
    expect(geminiSession?.resetsAt).toBe(Date.parse('2026-09-19T05:48:24Z'));
    expect(thirdPartyWeekly?.usedPercent).toBe(0);
    expect(thirdPartyWeekly?.resetsAt).toBe(Date.parse('2026-09-26T02:40:37Z'));
  });

  it('turns remaining_fraction into used percent', () => {
    const parsed = parseAgyUsage(withBuckets([{ window: '5h', remaining_fraction: 0.25, reset_time: '2026-09-19T05:00:00Z' }]));
    expect(parsed).toMatchObject({ kind: 'ok', windows: [{ kind: 'session', usedPercent: 75 }] });
  });

  it('keeps an unknown fraction unknown instead of 0 % or 100 %', () => {
    for (const remaining of [undefined, null, 'half', Number.NaN, -0.1, 1.5]) {
      const parsed = parseAgyUsage(withBuckets([{ window: 'weekly', remaining_fraction: remaining, reset_time: '2026-09-26T00:00:00Z' }]));
      expect(parsed).toMatchObject({ kind: 'ok', windows: [{ kind: 'weekly', usedPercent: null }] });
    }
  });

  it('drops a bucket with neither a fraction nor a reset time', () => {
    expect(parseAgyUsage(withBuckets([{ window: '5h' }, 'text', null]))).toEqual({ kind: 'ok', windows: [] });
  });

  it('files an unrecognised window under "other" with unknown length', () => {
    const parsed = parseAgyUsage(withBuckets([{ window: 'monthly', remaining_fraction: 0.5, reset_time: 'not a date' }]));
    expect(parsed).toMatchObject({ kind: 'ok', windows: [{ kind: 'other', windowMinutes: null, usedPercent: 50, resetsAt: null }] });
  });

  it('reports a prompt-style answer as not-usage-command', () => {
    expect(parseAgyUsage(JSON.stringify({ status: 'SUCCESS', num_turns: 1, response: 'hello' }))).toEqual({ kind: 'not-usage-command' });
    expect(parseAgyUsage(withBuckets([], { num_turns: 2 }))).toEqual({ kind: 'not-usage-command' });
    expect(parseAgyUsage(JSON.stringify({ status: 'SUCCESS', num_turns: 0, command: { name: 'help', data: {} } }))).toEqual({
      kind: 'not-usage-command',
    });
  });

  it('reports a non-success status as failed and bad shapes as malformed', () => {
    expect(parseAgyUsage(JSON.stringify({ status: 'ERROR' }))).toEqual({ kind: 'failed', status: 'ERROR' });
    expect(parseAgyUsage(JSON.stringify({ status: 'ERROR', error: { message: 'boom  now' } }))).toEqual({
      kind: 'failed',
      status: 'ERROR',
      reason: 'boom now',
      reasonField: 'error.message',
    });
    expect(parseAgyUsage(JSON.stringify({ status: 'ERROR', response: 'x (code 500)' }))).toMatchObject({ reasonField: 'response' });
    expect(parseAgyUsage('<<not json>>')).toEqual({ kind: 'malformed' });
    expect(parseAgyUsage('[]')).toEqual({ kind: 'malformed' });
    expect(parseAgyUsage(JSON.stringify({ status: 'SUCCESS', num_turns: 0, command: { name: 'usage', data: { groups: 'x' } } }))).toEqual({
      kind: 'malformed',
    });
  });
});

describe('sanitizeGroupLabel', () => {
  it('collapses whitespace and control characters and caps the length', () => {
    expect(sanitizeGroupLabel('  Gemini\u0000\tModels\n')).toBe('Gemini Models');
    expect(sanitizeGroupLabel('x'.repeat(200))).toHaveLength(MAX_GROUP_LABEL_LENGTH);
    expect(sanitizeGroupLabel('   ')).toBeUndefined();
    expect(sanitizeGroupLabel(42)).toBeUndefined();
  });
});
