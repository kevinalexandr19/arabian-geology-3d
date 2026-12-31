/* Interface language: English (default) or Arabic. Loaded in <head>, so the page has its direction before it is drawn.
   English is the source language and stays in index.html and app.js. ar.js maps each English text to its Arabic
   text; a text without an entry stays in English, marked as such (lang, dir) where it is a paragraph.
   Choice: ?lang=ar or ?lang=en in the address, else the last choice made with the language button, else English. */

const LANG = (() => {
  const q = new URLSearchParams(location.search).get('lang');
  let saved = null;
  try { saved = localStorage.getItem('lang'); } catch { /* storage switched off: the address decides */ }
  return (q || saved) === 'ar' ? 'ar' : 'en';
})();
const AR = LANG === 'ar';
if (AR) { document.documentElement.lang = 'ar'; document.documentElement.dir = 'rtl'; }

const AR_TEXT = {};                 // filled by ar.js
const untranslated = new Set();     // texts asked for that have no Arabic (read by notebooks/ar_check.py)

/** Text in the language of the page. {name} in the text is replaced with vars.name. */
function t(text, vars) {
  let s = text;
  if (AR && text) {
    if (Object.hasOwn(AR_TEXT, text)) s = AR_TEXT[text]; else untranslated.add(text);
  }
  return vars ? s.replace(/\{(\w+)\}/g, (_, k) => vars[k]) : s;
}
/** Attributes for an element that holds content (not interface) text: marks it as English while it has no Arabic. */
const contentLang = (text) => {
  if (!AR || !text || Object.hasOwn(AR_TEXT, text)) return '';
  untranslated.add(text);
  return ' lang="en" dir="ltr"';
};
/** Content text as an escaped HTML element. */
const content = (tag, cls, text) =>
  `<${tag}${cls ? ` class="${cls}"` : ''}${contentLang(text)}>${esc(AR && Object.hasOwn(AR_TEXT, text) ? AR_TEXT[text] : text)}</${tag}>`;

/** Translate the texts and the spoken or hover labels of index.html. Elements marked translate="no" are left alone. */
function translatePage() {
  if (!AR) return;
  document.title = t(document.title);
  const walk = document.createTreeWalker(document.body, NodeFilter.SHOW_ELEMENT | NodeFilter.SHOW_TEXT, (n) =>
    (n.nodeType === 1 && (n.matches('script, svg, [translate="no"]')) ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT));
  while (walk.nextNode()) {
    const n = walk.currentNode;
    if (n.nodeType === 1) {
      for (const a of ['aria-label', 'title']) if (n.hasAttribute(a)) n.setAttribute(a, t(n.getAttribute(a)));
    } else if (/\p{L}|[◀▶↗]/u.test(n.data)) {
      const [, before, text, after] = /^(\s*)([^]*?)(\s*)$/.exec(n.data);
      n.data = before + t(text.replace(/\s+/g, ' ')) + after;
    }
  }
}

/** The language button: remembers the choice and reloads the page on the same view (the view is in the # part). */
function setLanguage(lang) {
  try { localStorage.setItem('lang', lang); } catch { /* not remembered */ }
  const u = new URL(location.href);
  if (lang === 'ar') u.searchParams.set('lang', 'ar'); else u.searchParams.delete('lang');
  history.replaceState(null, '', u);
  location.reload();
}
