// Langue du site : français (source) ou arabe (?lang=ar, mémorisé).
// Les textes restent écrits en français dans index.html et dans le code. En arabe, chaque texte affiché
// (nœuds de texte, attributs alt / aria-label / title / placeholder) est remplacé par sa traduction tirée
// de i18n-ar.js, y compris le contenu ajouté plus tard par le site (observateur de mutations).
// Les éléments contenant du balisage (ex. 1<sup>er</sup>) portent data-i18n : leur HTML entier sert de clé.
import AR, { PATTERNS } from './i18n-ar.js';

const params = new URLSearchParams(location.search);
const asked = params.get('lang');
try { if (asked === 'ar' || asked === 'fr') localStorage.setItem('tdu-lang', asked); } catch {}
let stored = null;
try { stored = localStorage.getItem('tdu-lang'); } catch {}
export const LANG = (asked || stored) === 'ar' ? 'ar' : 'fr';
export const isAR = LANG === 'ar';

const norm = (s) => s.replace(/\s+/g, ' ').trim();
const missing = new Set();
function lookup(fr) {
  const k = norm(fr);
  if (!k) return null;
  if (AR[k] != null) return AR[k];
  for (const [re, rep] of PATTERNS) if (re.test(k)) return k.replace(re, (...g) => rep(lookup, ...g));
  if (/[A-Za-zÀ-ÿ]{2}/.test(k) && !/[\u0600-\u06FF]/.test(k)) missing.add(k);
  return null;
}
export function t(fr, vars) {
  let s = fr;
  if (isAR) s = lookup(fr) ?? fr;
  if (vars) s = s.replace(/\{(\w+)\}/g, (_, k) => vars[k] ?? '');
  return s;
}
window.__i18nMissing = () => [...missing];

export const numLocale = isAR ? 'ar-DZ-u-nu-latn' : 'fr-FR';
export const fmtNum = (n) => n.toLocaleString(numLocale);

const SKIP = new Set(['SCRIPT', 'STYLE', 'NOSCRIPT', 'svg:style']);
const ATTRS = ['alt', 'aria-label', 'title', 'placeholder'];
const done = new WeakSet();
const written = new WeakMap(); // dernière valeur écrite par la traduction (évite de se re-traduire en boucle)
function translateText(node) {
  if (done.has(node) || written.get(node) === node.nodeValue) return;
  const v = node.nodeValue;
  const r = lookup(v);
  if (r != null) {
    const next = v.match(/^\s*/)[0] + r + v.match(/\s*$/)[0];
    done.add(node);
    written.set(node, next);
    if (next !== v) node.nodeValue = next;
  }
}
function translateEl(el) {
  if (el.hasAttribute?.('data-i18n') && !done.has(el)) {
    done.add(el);
    const r = lookup(el.innerHTML);
    if (r != null) { if (r !== el.innerHTML) el.innerHTML = r; return; }
  }
  for (const a of ATTRS) {
    const v = el.getAttribute?.(a);
    if (v) { const r = lookup(v); if (r != null && r !== v) el.setAttribute(a, r); }
  }
}
function walk(root) {
  if (root.nodeType === 3) { if (!SKIP.has(root.parentNode?.nodeName)) translateText(root); return; }
  if (root.nodeType !== 1 || SKIP.has(root.nodeName)) return;
  translateEl(root);
  const tw = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT | NodeFilter.SHOW_TEXT, {
    acceptNode: (n) => (n.nodeType === 1 && SKIP.has(n.nodeName) ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT),
  });
  let n;
  while ((n = tw.nextNode())) {
    if (n.nodeType === 3) translateText(n);
    else translateEl(n);
  }
}

/** Applique la langue au document ; en arabe, traduit la page puis tout ce qui y est ajouté ensuite. */
export function applyDocument() {
  document.documentElement.lang = LANG;
  document.documentElement.dir = isAR ? 'rtl' : 'ltr';
  if (!isAR) return;
  const title = lookup(document.title); if (title) document.title = title;
  const meta = document.querySelector('meta[name="description"]');
  if (meta) { const r = lookup(meta.content); if (r) meta.content = r; }
  walk(document.body);
  new MutationObserver((list) => {
    for (const m of list) {
      if (m.type === 'characterData') { if (written.get(m.target) !== m.target.nodeValue) { done.delete(m.target); translateText(m.target); } }
      else if (m.type === 'attributes') translateEl(m.target);
      else m.addedNodes.forEach((n) => walk(n));
    }
  }).observe(document.body, { childList: true, subtree: true, characterData: true, attributes: true, attributeFilter: ATTRS });
}

/** Adresse de la même page dans l'autre langue. */
export const otherLangHref = () => {
  const u = new URL(location.href);
  u.searchParams.set('lang', isAR ? 'fr' : 'ar');
  return u.pathname + u.search + u.hash;
};
