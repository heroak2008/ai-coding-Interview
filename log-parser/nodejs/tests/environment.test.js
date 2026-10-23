const test = require('node:test');
const assert = require('node:assert/strict');
const path = require('node:path');
const { LogStore } = require('../storage/logstore');
const { parseArgs } = require('../index');

const sample = path.join(__dirname, '../sample-data/app.log');

test('provided reader preserves invalid lines', () => {
  const entries = new LogStore(sample).load();
  assert.equal(entries.filter(entry => entry.valid).length, 4);
  assert.equal(entries.filter(entry => !entry.valid).length, 1);
});

test('provided stats exclude invalid lines and preserve zero levels', () => {
  assert.deepEqual(new LogStore(sample).getStats().map(item => [item.level, item.count]),
    [['DEBUG', 1], ['ERROR', 2], ['INFO', 1], ['WARN', 0]]);
});

test('provided helpers normalize UUID before numbers and floor buckets', () => {
  assert.equal(LogStore.normalizeMessage('request 123e4567-e89b-12d3-a456-426614174000 id 42'), 'request <UUID> id <N>');
  assert.equal(LogStore.floorDt(LogStore.parseTimestamp('2024-01-15 09:59:59'), 60000).toISOString(), '2024-01-15T09:59:00.000Z');
});

test('CLI validates options without implementing business commands', () => {
  assert.equal(parseArgs(['errors', sample, '--pattern', 'Query failed', '--limit', '1']).pattern, 'Query failed');
  assert.throws(() => parseArgs(['timeline', sample, '--interval', '2h']));
  assert.throws(() => parseArgs(['errors', sample, '--limit', 'abc']));
});
