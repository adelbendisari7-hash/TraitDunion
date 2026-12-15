import { defineConfig } from 'vite';
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';

// Après la construction : écrit dist/sw.js (service worker du mode hors ligne) avec la liste de tous les
// fichiers du site et une version (empreinte) qui change à chaque construction.
function offlineWorker() {
  return {
    name: 'mode-hors-ligne',
    apply: 'build',
    closeBundle() {
      const dist = path.resolve('dist');
      const files = [];
      const walk = (d) => fs.readdirSync(d, { withFileTypes: true }).forEach((e) => {
        const p = path.join(d, e.name);
        if (e.isDirectory()) walk(p);
        else if (!/\.(pdf|blend)$/i.test(e.name) && e.name !== 'sw.js') files.push(path.relative(dist, p).split(path.sep).join('/'));
      });
      walk(dist);
      const hash = crypto.createHash('sha1');
      for (const f of files) { const st = fs.statSync(path.join(dist, f)); hash.update(`${f}:${st.size}:${st.mtimeMs}`); }
      const tpl = fs.readFileSync(path.resolve('src/sw-template.js'), 'utf8');
      fs.writeFileSync(path.join(dist, 'sw.js'), tpl
        .replace('__VERSION__', hash.digest('hex').slice(0, 10))
        .replace('__FILES__', JSON.stringify(files)));
    },
  };
}

export default defineConfig({
  base: './',
  plugins: [offlineWorker()],
  build: {
    target: 'es2022', chunkSizeWarningLimit: 2000,
    rollupOptions: { input: { main: 'index.html', residence: 'residence.html', brochure: 'brochure.html', panneau: 'panneau.html' } },
  },
  server: { port: 5199, strictPort: true },
});
