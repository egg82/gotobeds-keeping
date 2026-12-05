// Bundles the page's TypeScript into one directory that holds nothing hand-written (default build/, gitignored):
// src/main.ts -> game.js, and the CSS it imports -> game.css. The image copies that directory to
// gotobeds_app/build/client, which the web server serves at /build/<build>/.
// Usage: node build.mjs [outdir]
import { build } from 'esbuild';
import { rmSync } from 'node:fs';

const outdir = process.argv[2] ?? 'build';

rmSync(outdir, { recursive: true, force: true });
await build({
  entryPoints: { game: 'src/main.ts' },
  outdir,
  bundle: true,
  format: 'esm',
  target: 'es2022',
  minify: true,
  loader: { '.woff2': 'file' }, // the pixel font stays in git (docs/engineering/shipping.md, "Assets"); the bundle's CSS names it
  assetNames: '[name]-[hash]',
  banner: { js: '// Built from src/ by build.mjs. Do not edit.' },
});
console.log(`bundled src/main.ts into ${outdir}/`);
