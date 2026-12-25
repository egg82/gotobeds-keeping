// The committed client types (generated/schema.d.ts) are what openapi-typescript writes from the committed contract: the
// comparison CI's `client` job makes, into a temporary directory so the tree is left as it was. Run by `npm test`, and so
// by app/tools/gates.sh.
import { execFileSync } from 'node:child_process';
import { mkdtempSync, readFileSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import assert from 'node:assert/strict';

const CLIENT = resolve(dirname(fileURLToPath(import.meta.url)), '..');

function generated() {
  const dir = mkdtempSync(join(tmpdir(), 'schema-'));
  try {
    const out = join(dir, 'schema.d.ts');
    const cli = join(CLIENT, 'node_modules/openapi-typescript/bin/cli.js');
    execFileSync(process.execPath, [cli, 'generated/openapi.json', '-o', out], { cwd: CLIENT, stdio: 'pipe' });
    return readFileSync(out, 'utf8');
  } finally {
    rmSync(dir, { recursive: true });
  }
}

function check(committed, fresh) {
  assert.ok(committed === fresh, 'generated/schema.d.ts is not what the contract generates: run `npm run types`');
}

function controls(fresh) {
  assert.match(fresh, /"\/healthz"/, 'the generator wrote no routes: the gate would compare nothing');
  assert.throws(() => check(`${fresh}// stale\n`, fresh), /npm run types/);
}

export function run() {
  const fresh = generated();
  controls(fresh);
  check(readFileSync(join(CLIENT, 'generated/schema.d.ts'), 'utf8'), fresh);
}
