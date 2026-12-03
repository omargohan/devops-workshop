import { test } from 'node:test';
import assert from 'node:assert/strict';
import { mkdtemp, rm, readFile, writeFile, mkdir } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { createApp } from '../index.js';

async function fixture(t) {
  const dir = await mkdtemp(join(tmpdir(), 'food-poll-'));
  t.after(() => rm(dir, { recursive: true, force: true }));
  const dataFile = join(dir, 'votes.json');
  async function start(options) {
    const app = await createApp({ dataFile, ...options });
    const server = app.listen(0);
    t.after(() => new Promise(resolve => server.close(resolve)));
    return `http://127.0.0.1:${server.address().port}`;
  }
  return { dir, dataFile, start };
}
const vote = (base, dish = 'brik') => fetch(`${base}/api/votes`, {
  method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ dish }),
});

test('health, greetings and five dishes', async t => {
  const f = await fixture(t); const base = await f.start();
  assert.equal((await (await fetch(`${base}/api/health`)).json()).status, 'ok');
  for (const [query, name] of [['', 'world'], ['?name=Omar', 'Omar']]) {
    assert.equal((await (await fetch(`${base}/api/greeting${query}`)).json()).message, `Hello, ${name}!`);
  }
  const { dishes } = await (await fetch(`${base}/api/dishes`)).json();
  assert.deepEqual(dishes.map(d => d.id), ['couscous', 'brik', 'lablabi', 'ojja', 'slata-mechouia']);
});
test('reject invalid bodies and dish IDs without counting', async t => {
  const f = await fixture(t); const base = await f.start();
  for (const body of ['{}', 'null', '[]', '{', '{"dish":"pizza"}', '{"dish":42}', '{"dish":"brik","extra":1}']) {
    assert.equal((await fetch(`${base}/api/votes`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body })).status, 400);
  }
  assert.equal((await fetch(`${base}/api/votes`, { method: 'POST', body: 'brik' })).status, 400);
  assert.equal((await (await fetch(`${base}/api/results`)).json()).total, 0);
});
test('concurrent repeat votes survive app restart', async t => {
  const f = await fixture(t); const base = await f.start();
  const responses = await Promise.all(Array.from({ length: 60 }, (_, i) => vote(base, i % 2 ? 'brik' : 'ojja')));
  assert.ok(responses.every(r => r.status === 201));
  const expected = { total: 60, counts: { couscous: 0, brik: 30, lablabi: 0, ojja: 30, 'slata-mechouia': 0 } };
  assert.deepEqual(await (await fetch(`${base}/api/results`)).json(), expected);
  const restarted = await f.start();
  assert.deepEqual(await (await fetch(`${restarted}/api/results`)).json(), expected);
  assert.equal((await vote(restarted)).status, 201);
  assert.equal(JSON.parse(await readFile(f.dataFile, 'utf8')).brik, 31);
});
test('corrupt storage is preserved and startup refuses it', async t => {
  const f = await fixture(t);
  for (const content of ['broken JSON', '{}', 'null', '{"couscous":-1,"brik":0,"lablabi":0,"ojja":0,"slata-mechouia":0}']) {
    await writeFile(f.dataFile, content);
    await assert.rejects(createApp({ dataFile: f.dataFile }), /Cannot load vote storage/);
    assert.equal(await readFile(f.dataFile, 'utf8'), content);
  }
});
test('write failure does not count vote and later votes recover', async t => {
  const f = await fixture(t); const base = await f.start();
  await mkdir(f.dataFile);
  assert.equal((await vote(base)).status, 503);
  assert.equal((await (await fetch(`${base}/api/results`)).json()).total, 0);
  await rm(f.dataFile, { recursive: true });
  assert.equal((await vote(base)).status, 201);
  assert.equal((await (await fetch(`${base}/api/results`)).json()).total, 1);
});
test('serves the web build with an index fallback outside /api', async t => {
  const f = await fixture(t);
  await writeFile(join(f.dir, 'index.html'), '<div id="app"></div>');
  await writeFile(join(f.dir, 'favicon.svg'), '<svg/>');
  const base = await f.start({ staticDir: f.dir });
  for (const path of ['/', '/some/page', '/apiary']) {
    const response = await fetch(`${base}${path}`);
    assert.equal(response.status, 200);
    assert.equal(await response.text(), '<div id="app"></div>');
  }
  assert.equal(await (await fetch(`${base}/favicon.svg`)).text(), '<svg/>');
  assert.equal((await fetch(`${base}/api/nope`)).status, 404);
  assert.equal((await fetch(`${base}/api`)).status, 404);
});
