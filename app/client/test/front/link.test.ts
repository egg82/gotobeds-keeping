// A transfer code as it is read aloud and as a link carries it.
import assert from 'node:assert/strict';
import { codeFromHash, groups, joinLink, spelled, until } from '../../src/front/link';
import transferCode from './fixtures/transfer_code.json';

const code = (transferCode.body as { code: string }).code;
assert.equal(codeFromHash(`#join=${code}`), code);
assert.equal(codeFromHash('#join='), null);
assert.equal(codeFromHash('#something'), null);
assert.equal(codeFromHash(''), null);
assert.equal(codeFromHash('#join=<script>'), null, 'only a code\'s own characters pass');
assert.equal(joinLink('https://keeping.example', code), `https://keeping.example/#join=${code}`);
assert.equal(codeFromHash(joinLink('https://keeping.example', code).slice('https://keeping.example/'.length)), code, 'the link round-trips');

assert.deepEqual(groups(code), [code.slice(0, 4), code.slice(5)]);
assert.equal(spelled('ABCD-EFGH'), 'A, B, C, D, E, F, G, H');
assert.equal(until(Date.UTC(2026, 11, 1, 17, 42, 5), 'UTC'), '17:42', 'a clock time, in the zone asked for');
assert.equal(until(Date.UTC(2026, 11, 1, 0, 5), 'UTC'), '00:05');
