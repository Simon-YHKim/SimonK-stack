// Fake `agy` run with node in adapter tests: `node fake-agy.cjs <scenario> <callLog> ...agyArgs`.
// Every run is appended to <callLog> so tests can count calls and inspect argv, cwd and the
// environment the adapter passed.
//
// `agy usage --help` / `agy usage --json` behave like agy 1.6.1 (DECISIONS 26.12.20). Scenarios
// starting with `legacy` behave like an agy without the `usage` subcommand: its help is the root
// help and `agy usage --json` is refused, so only `agy -p /usage` (agy 1.2.6 fixture) answers.
const fs = require('node:fs');
const path = require('node:path');

const [scenario, callLog, ...args] = process.argv.slice(2);
fs.appendFileSync(
  callLog,
  `${JSON.stringify({
    args,
    cwd: process.cwd(),
    autoUpdateOff: process.env.AGY_CLI_DISABLE_AUTO_UPDATE ?? null,
    leakedKey: process.env.GEMINI_API_KEY ?? null,
  })}\n`,
);

if (args[0] === '--version') {
  process.stdout.write('1.2.6\n');
  process.exit(0);
}

const legacy = scenario.startsWith('legacy');
const mode = legacy ? scenario.replace(/^legacy-?/, '') || 'ok' : scenario;

function main() {
if (args[0] === 'usage' && args.includes('--help')) {
  if (mode === 'help-hang') {
    setInterval(() => undefined, 1_000);
  } else if (legacy) {
    // Root help of an agy that has no `usage` subcommand (assumed shape: no help text captured).
    process.stdout.write('Usage: agy.exe [flags]\n\nFlags:\n  -p, --print  Run a prompt and print the answer\n');
  } else {
    process.stdout.write('Usage: agy.exe usage [flags]\n\nShow account quota usage\n\nFlags:\n  --json  Shorthand for --output-format json\n');
  }
  return;
}

if (args[0] === 'usage' && legacy) {
  // Wording of agy 1.6.1 for an unknown argument (measured 26.12.20).
  process.stderr.write('Error: unexpected argument "usage".\n');
  process.exitCode = 2;
  return;
}

const fixtureName = args[0] === 'usage' ? 'usage-1.6.1.json' : 'usage-1.2.6.json';
const fixture = fs.readFileSync(path.join(__dirname, fixtureName), 'utf8');
switch (mode) {
  case 'ok':
    process.stdout.write(fixture);
    break;
  case 'prompt': {
    // The answer is an AI turn (slash command not expanded, or a conversation was started).
    const parsed = JSON.parse(fixture);
    delete parsed.command;
    parsed.num_turns = 1;
    parsed.conversation_id = 'conversation-1';
    parsed.response = 'I cannot show usage.';
    process.stdout.write(JSON.stringify(parsed));
    break;
  }
  case 'tokens': {
    // Looks like the usage command, but tokens were spent: never trusted.
    const parsed = JSON.parse(fixture);
    parsed.usage.total_tokens = 120;
    process.stdout.write(JSON.stringify(parsed));
    break;
  }
  case 'signed-out':
    process.stderr.write('Error: not logged in. Run agy to sign in.\n');
    process.exitCode = 1;
    break;
  case 'network-error':
    // Shape assumed (no real failure captured yet): a non-success status with a short error text.
    process.stdout.write(JSON.stringify({ status: 'ERROR', error: 'request failed for someone@example.com: connection reset by peer' }));
    process.exitCode = 1;
    break;
  case 'server-error':
  case 'server-error-once': {
    // Wording seen in the widget log 26.09.20–26 (stderr line and reason text). The JSON key that
    // carried the reason was not recorded; `error` is a stand-in.
    const text = '/usage failed: retrieving quota summary: failed to retrieve user quota summary: UNKNOWN (code 500): Unknown Error.';
    const usageRuns = fs.readFileSync(callLog, 'utf8').split('\n')
      .filter((line) => line.includes('"/usage"') || line.includes('"--json"')).length;
    if (mode === 'server-error-once' && usageRuns > 1) {
      process.stdout.write(fixture);
      break;
    }
    process.stdout.write(JSON.stringify({ status: 'ERROR', error: text }));
    process.stderr.write(`error: ${text}\n`);
    process.exitCode = 1;
    break;
  }
  case 'garbage':
    process.stdout.write('<<not json>>');
    break;
  case 'hang':
    setInterval(() => undefined, 1_000);
    break;
  default:
    process.exitCode = 2;
}
}

main();
