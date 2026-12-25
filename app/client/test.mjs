// Runs the client's tests: each test/**/*.test.ts is bundled for node in memory and imported; a failed expectation
// throws, which fails the run. Then the structural gates in gates/. Usage: node test.mjs
import { build } from 'esbuild';
import { readdirSync } from 'node:fs';

const files = readdirSync('test', { recursive: true }).filter((f) => f.endsWith('.test.ts')).sort();
if (files.length === 0) throw new Error('no tests found in test/');
for (const file of files) {
  const out = await build({
    entryPoints: [`test/${file}`], bundle: true, platform: 'node', format: 'esm', write: false, logLevel: 'warning',
    loader: { '.css': 'empty' },  // a module's CSS import is the page's styling; node has no use for it
  });
  try {
    await import(`data:text/javascript;base64,${Buffer.from(out.outputFiles[0].text).toString('base64')}`);
  } catch (e) {
    console.error(`FAIL ${file}: ${String(e?.stack ?? e).replace(/data:text\/javascript;base64,[A-Za-z0-9+/=]+/g, '<bundle>')}`);
    process.exit(1);
  }
  console.log(`ok ${file}`);
}

const { run: functionSizeGate } = await import('./gates/function-size.mjs');
functionSizeGate();
console.log('ok gates/function-size');

const { run: noNameCutGate } = await import('./gates/no-name-cut.mjs');
noNameCutGate();
console.log('ok gates/no-name-cut');

const { run: typesDriftGate } = await import('./gates/types-drift.mjs');
typesDriftGate();
console.log('ok gates/types-drift');
