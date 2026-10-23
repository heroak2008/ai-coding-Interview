const commands = require('./commands/parse');

const USAGE = `Usage: node index.js <command> <file> [options]
Commands:
  parse    <file>
  stats    <file> [--level LEVEL]
  errors   <file> [--pattern REGEX] [--limit N]
  timeline <file> [--interval 1m|1h|1d]`;

function parseArgs(argv) {
  if (!argv.length || argv.includes('--help') || argv.includes('-h')) return null;
  const [command, ...rest] = argv;
  const allowed = { parse: [], stats: ['level'], errors: ['pattern', 'limit'], timeline: ['interval'] };
  if (!Object.hasOwn(allowed, command)) throw new Error(`Unknown command: ${command}`);
  const result = { command, file: null, level: null, pattern: null, limit: null, interval: '1h' };
  for (let i = 0; i < rest.length; i++) {
    const token = rest[i];
    if (token.startsWith('--')) {
      const equal = token.indexOf('=');
      const key = token.slice(2, equal < 0 ? undefined : equal);
      if (!allowed[command].includes(key)) throw new Error(`Unknown option: ${token}`);
      const value = equal < 0 ? rest[++i] : token.slice(equal + 1);
      if (value === undefined) throw new Error(`Missing value: --${key}`);
      if (key === 'limit') {
        if (!/^[+-]?\d+$/.test(value) || !Number.isSafeInteger(Number(value))) throw new Error('limit must be an integer');
        result.limit = Number(value);
      } else result[key] = value;
    } else {
      if (result.file !== null) throw new Error('Only one input file is allowed');
      result.file = token;
    }
  }
  if (!result.file) throw new Error('An input file is required');
  if (!['1m', '1h', '1d'].includes(result.interval)) throw new Error('Invalid interval');
  return result;
}

function main(argv) {
  const args = parseArgs(argv);
  if (!args) { console.log(USAGE); return; }
  const dispatch = { parse: commands.cmdParse, stats: commands.cmdStats, errors: commands.cmdErrors, timeline: commands.cmdTimeline };
  dispatch[args.command](args);
}

if (require.main === module) {
  try { main(process.argv.slice(2)); }
  catch (error) { console.error(`错误: ${error.message}`); process.exitCode = 1; }
}

module.exports = { main, parseArgs };
