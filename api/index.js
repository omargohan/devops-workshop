import express from 'express';
import { fileURLToPath } from 'node:url';
import { existsSync, writeFileSync, renameSync, rmSync } from 'node:fs';
import { mkdir, readFile } from 'node:fs/promises';
import { resolve, dirname } from 'node:path';
import { randomUUID } from 'node:crypto';

// Normally this comes from a database
export const dishes = [
  { id: 'couscous', name: 'Couscous', description: 'Steamed semolina with vegetables and a rich broth.' },
  { id: 'brik', name: 'Brik', description: 'Crisp pastry filled with egg, tuna and parsley.' },
  { id: 'lablabi', name: 'Lablabi', description: 'A warming chickpea soup with bread and cumin.' },
  { id: 'ojja', name: 'Ojja', description: 'Eggs simmered in a spicy tomato and pepper sauce.' },
  { id: 'slata-mechouia', name: 'Slata mechouia', description: 'Smoky grilled pepper and tomato salad.' },
];

// One application process owns this file. Never run multiple writers against it.
export async function createApp({
  dataFile = process.env.VOTES_FILE || resolve('data/votes.json'),
  staticDir = fileURLToPath(new URL('public', import.meta.url)),
} = {}) {
  await mkdir(dirname(dataFile), { recursive: true });
  let counts = Object.fromEntries(dishes.map(({ id }) => [id, 0]));
  try {
    const parsed = JSON.parse(await readFile(dataFile, 'utf8'));
    if (!parsed || typeof parsed !== 'object' || Array.isArray(parsed)
      || Object.keys(parsed).length !== dishes.length
      || dishes.some(({ id }) => !Number.isSafeInteger(parsed[id]) || parsed[id] < 0)) {
      throw new Error('Invalid vote counts');
    }
    counts = parsed;
  } catch (error) {
    if (error.code !== 'ENOENT') throw new Error(`Cannot load vote storage ${dataFile}; preserve and repair the file before starting`, { cause: error });
  }
  const app = express();
  app.use(express.json({ limit: '1kb' }));
  const results = () => ({ total: Object.values(counts).reduce((a, b) => a + b, 0), counts: { ...counts } });
  app.get('/api/health', (_req, res) => res.json({ status: 'ok', uptime: process.uptime(), version: process.env.APP_VERSION || 'dev' }));
  app.get('/api/greeting', (req, res) => res.json({ message: `Hello, ${(req.query.name || 'world').toString().trim().slice(0, 100)}!` }));
  app.get('/api/dishes', (_req, res) => res.json({ dishes }));
  app.get('/api/results', (_req, res) => { res.set('Cache-Control', 'no-store'); res.json(results()); });
  app.post('/api/votes', (req, res) => {
    if (!req.is('application/json') || !req.body || typeof req.body !== 'object' || Array.isArray(req.body)
      || Object.keys(req.body).length !== 1 || !dishes.some(({ id }) => id === req.body.dish)) {
      return res.status(400).json({ error: 'Send a JSON object with one valid dish field.' });
    }
    const dish = req.body.dish;
    // Synchronous on purpose: votes are saved one at a time, no queue needed.
    const temporary = `${dataFile}.${randomUUID()}.tmp`;
    try {
      if (!Number.isSafeInteger(counts[dish] + 1)) throw new Error('Vote count limit reached');
      const next = { ...counts, [dish]: counts[dish] + 1 };
      writeFileSync(temporary, `${JSON.stringify(next)}\n`, { flag: 'wx', mode: 0o600, flush: true });
      renameSync(temporary, dataFile);
      counts = next;
      res.status(201).json(results());
    } catch (error) {
      console.error('Vote persistence failed:', error.message);
      res.status(503).json({ error: 'Vote could not be saved. Please try again later.' });
      // Drop a half-written file; if even that fails, the vote is already refused.
      try { rmSync(temporary, { force: true }); } catch {}
    }
  });
  // The image ships the Vue build in public/; local dev has none and uses the Vite proxy.
  const indexFile = resolve(staticDir, 'index.html');
  if (existsSync(indexFile)) {
    app.use(express.static(staticDir));
    app.get(/^(?!\/api(\/|$))/i, (_req, res) => res.sendFile(indexFile));
  }
  app.use((error, _req, res, _next) => {
    res.status(error.status === 413 ? 413 : 400).json({ error: 'Invalid JSON request body.' });
  });
  return app;
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  try {
    const app = await createApp();
    const port = process.env.PORT || 3000;
    app.listen(port, () => console.log(`api listening on ${port}`));
  } catch (error) { console.error(error); process.exitCode = 1; }
}
