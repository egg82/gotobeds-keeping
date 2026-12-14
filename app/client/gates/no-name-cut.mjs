// The page never cuts a person's name down itself: what a villager is called comes from the API's `called` (the server
// decides, the page draws). A call that splits or searches a value named `name` (`p.name.split(' ')`, `who?.name.indexOf(' ')`)
// fails here. Functions are found with the TypeScript compiler's own parser. Run by `npm test`, and so by app/tools/gates.sh.
import ts from 'typescript';
import { readdirSync, readFileSync } from 'node:fs';
import { dirname, join, relative, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import assert from 'node:assert/strict';

const CLIENT = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const SRC = join(CLIENT, 'src');
const CUTS = new Set(['split', 'indexOf', 'lastIndexOf', 'search', 'match', 'substring', 'substr']);

// `line: text` for every call in one file's source that cuts a value named `name`.
export function cuts(source, fileName = 'x.ts') {
  const sf = ts.createSourceFile(fileName, source, ts.ScriptTarget.ES2022, true);
  const out = [];
  const visit = (node) => {
    const callee = ts.isCallExpression(node) ? node.expression : null;
    if (callee !== null && ts.isPropertyAccessExpression(callee) && CUTS.has(callee.name.text)) {
      const target = callee.expression;
      const named = ts.isIdentifier(target) ? target.text : ts.isPropertyAccessExpression(target) ? target.name.text : '';
      if (named === 'name') out.push(`${sf.getLineAndCharacterOfPosition(node.getStart(sf)).line + 1}: ${node.getText(sf)}`);
    }
    ts.forEachChild(node, visit);
  };
  visit(sf);
  return out;
}

function walk(dir) {
  return readdirSync(dir, { withFileTypes: true }).flatMap((e) =>
    e.isDirectory() ? walk(join(dir, e.name)) : e.name.endsWith('.ts') ? [join(dir, e.name)] : []);
}

function controls() {
  assert.deepEqual(cuts("const a = p.name.split(' ')[0];"), ["1: p.name.split(' ')"]);
  assert.deepEqual(cuts("const a = who?.name.split(' ')[0] ?? '';"), ["1: who?.name.split(' ')"]);
  assert.deepEqual(cuts("function first(name: string) {\n  return name.split(' ')[0];\n}"), ["2: name.split(' ')"]);
  assert.deepEqual(cuts("const i = view.name.indexOf(' ');"), ["1: view.name.indexOf(' ')"]);
  assert.deepEqual(cuts("const a = p.called.split(' ');\nconst b = p.name.toLowerCase();\nconst c = line.split('\\n');"), []);
}

export function run() {
  controls();
  const paths = walk(SRC).sort();
  assert.ok(paths.some((p) => p.endsWith('main.ts')), 'no main.ts under src/: the gate would pass on nothing');
  const found = paths.flatMap((p) => cuts(readFileSync(p, 'utf8'), p).map((c) => `${relative(CLIENT, p)}:${c}`));
  assert.deepEqual(found, [], `the page cut a name itself (say the API's \`called\`):\n${found.join('\n')}`);
}
