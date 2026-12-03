#!/usr/bin/env bash
# Read-only deployment checks. Never cast votes or reset the poll.
set -euo pipefail
URL="${1:?usage: smoke-test.sh https://your.domain}"
URL="${URL%/}"
echo "checking $URL ..."
curl -fsS "$URL/" | grep -q '<div id="app">' && echo "PASS / (web UI)" || { echo "FAIL / (web UI)"; exit 1; }
curl -fsS "$URL/api/health" | grep -q '"status":"ok"' && echo "PASS /api/health" || { echo "FAIL /api/health"; exit 1; }
curl -fsS "$URL/api/greeting?name=Workshop" | grep -q 'Hello, Workshop!' && echo "PASS /api/greeting" || { echo "FAIL /api/greeting"; exit 1; }
# Node is a presenter-laptop prerequisite. Validate JSON, not just HTTP status.
curl -fsS "$URL/api/dishes" | node --input-type=module -e '
import assert from "node:assert/strict";
let raw = ""; for await (const chunk of process.stdin) raw += chunk;
const { dishes } = JSON.parse(raw);
const ids = ["couscous", "brik", "lablabi", "ojja", "slata-mechouia"];
assert.equal(dishes.length, 5);
assert.deepEqual(dishes.map(d => d.id).sort(), ids.sort());
assert(dishes.every(d => typeof d.name === "string" && d.name && typeof d.description === "string" && d.description));
console.log("PASS /api/dishes (five dishes)");
'
curl -fsS "$URL/api/results" | node --input-type=module -e '
import assert from "node:assert/strict";
let raw = ""; for await (const chunk of process.stdin) raw += chunk;
const { total, counts } = JSON.parse(raw);
assert.deepEqual(Object.keys(counts).sort(), ["couscous", "brik", "lablabi", "ojja", "slata-mechouia"].sort());
assert(Object.values(counts).every(n => Number.isSafeInteger(n) && n >= 0));
assert(Number.isSafeInteger(total) && total >= 0);
assert.equal(total, Object.values(counts).reduce((a, b) => a + b, 0));
console.log("PASS /api/results (valid counts and total)");
'
echo "PASS $URL is live (read-only checks)"
