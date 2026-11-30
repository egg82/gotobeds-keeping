// No function in src/ grows past LIMIT lines: large functions are where bugs hide. Nothing is held: a long function is
// split, never let through. Functions are found with the TypeScript compiler's own parser. Run by `npm test`, and so
// by app/tools/gates.sh.
import ts from 'typescript';
import { readdirSync, readFileSync } from 'node:fs';
import { dirname, join, relative, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import assert from 'node:assert/strict';

const CLIENT = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const SRC = join(CLIENT, 'src');
export const LIMIT = 80;

const FUNCTION_KINDS = new Set([
  ts.SyntaxKind.FunctionDeclaration, ts.SyntaxKind.FunctionExpression, ts.SyntaxKind.ArrowFunction,
  ts.SyntaxKind.MethodDeclaration, ts.SyntaxKind.Constructor, ts.SyntaxKind.GetAccessor, ts.SyntaxKind.SetAccessor,
]);

function nameOf(node) {
  if (ts.isConstructorDeclaration(node)) return 'constructor';
  if (node.name) return node.name.getText();
  const p = node.parent;
  if (ts.isVariableDeclaration(p) || ts.isPropertyAssignment(p) || ts.isPropertyDeclaration(p)) return p.name.getText();
  return '<anon>';
}

// `name: lines` for every function over LIMIT in one file's source.
export function over(source, fileName = 'x.ts') {
  const sf = ts.createSourceFile(fileName, source, ts.ScriptTarget.ES2022, true);
  const out = [];
  const visit = (node) => {
    if (FUNCTION_KINDS.has(node.kind)) {
      const start = sf.getLineAndCharacterOfPosition(node.getStart(sf)).line;
      const lines = sf.getLineAndCharacterOfPosition(node.getEnd()).line - start + 1;
      if (lines > LIMIT) out.push(`${nameOf(node)}: ${lines}`);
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
  const body = (n) => Array.from({ length: n }, (_, i) => `  const x${i} = ${i};\n`).join('');
  const fn = (name, n) => `function ${name}() {\n${body(n - 2)}}\n`; // exactly n lines
  assert.deepEqual(over(fn('f', LIMIT + 1)), [`f: ${LIMIT + 1}`]);
  assert.deepEqual(over(fn('f', LIMIT)), []);
  assert.deepEqual(over(`const g = () => {\n${body(LIMIT)}};\n`), [`g: ${LIMIT + 2}`]);
  assert.deepEqual(over(`class V {\n  plan() {\n${body(LIMIT)}  }\n}\n`), [`plan: ${LIMIT + 2}`]);
}

export function run() {
  controls();
  const paths = walk(SRC).sort();
  assert.ok(paths.some((p) => p.endsWith('main.ts')), 'no main.ts under src/: the gate would pass on nothing');
  const found = paths.flatMap((p) => over(readFileSync(p, 'utf8'), p).map((f) => `${relative(CLIENT, p)} ${f}`));
  assert.deepEqual(found, [], `over ${LIMIT} lines (split it):\n${found.join('\n')}`);
}
