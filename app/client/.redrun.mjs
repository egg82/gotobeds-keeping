import { build } from 'esbuild';
const f = process.argv[2];
const out = await build({ entryPoints: [`test/${f}`], bundle: true, platform: 'node', format: 'esm', write: false, logLevel: 'warning', loader: { '.css': 'empty' } });
try { await import(`data:text/javascript;base64,${Buffer.from(out.outputFiles[0].text).toString('base64')}`); console.log('PASS'); } catch (e) { console.log('RED:', String(e.message).split('\n').slice(0,3).join(' / ')); }
