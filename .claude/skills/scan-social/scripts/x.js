// Paste this whole file into javascript_tool once per X search page, then call:
//   await __jc.load(2)     scroll to load more posts (n rounds), returns post count
//   await __jc.extract()   [{i, url, handle, name, age, posted_at, text, links}]
// If javascript_tool is refused on the page, use the no-script fallback in references/x.md.
// Read-only: it only scrolls. The permalink is the post's date link (/<handle>/status/<id>), so no clicks.
// ponytail: X markup (Dec 2026) has no data-testid and no <time>; each post is an <article> and the
// date shows as link text ("5h", "Dec 1", "Nov 24, 2025"). If extract() returns [] the markup changed again.
window.__jc = (() => {
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  const posts = () => [...document.querySelectorAll('main article, article')].filter((a, i, all) => !all.some(b => b !== a && b.contains(a)));
  const MONTHS = 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split(' ');

  function toDate(age, now = new Date()) {
    const d = new Date(now);
    let m;
    if ((m = age.match(/^(\d+)\s?(s|m|h)$/))) return d.toISOString().slice(0, 10);
    if ((m = age.match(/^(\d+)\s?d$/))) { d.setDate(d.getDate() - +m[1]); return d.toISOString().slice(0, 10); }
    if ((m = age.match(/^([A-Z][a-z]{2}) (\d{1,2})(?:, (\d{4}))?$/))) {
      const y = m[3] ? +m[3] : d.getFullYear();
      const out = new Date(Date.UTC(y, MONTHS.indexOf(m[1]), +m[2]));
      if (!m[3] && out > d) out.setUTCFullYear(y - 1); // "Dec 30" seen in early January
      return out.toISOString().slice(0, 10);
    }
    return '';
  }

  async function load(rounds = 2) {
    for (let k = 0; k < rounds; k++) {
      const last = posts().at(-1);
      if (!last) break;
      last.scrollIntoView({ block: 'end' });
      await sleep(2500 + Math.random() * 1500);
    }
    return posts().length;
  }

  async function extract() {
    // X unmounts posts far off-screen, so call this right after load()
    return posts().map((a, i) => {
      const links = [...a.querySelectorAll('a[href]')];
      const handleLink = links.find(x => /^@\w+$/.test((x.innerText || '').trim()));
      const handle = handleLink ? handleLink.innerText.trim() : '';
      const own = new RegExp(`^/${handle.slice(1)}/status/\\d+$`, 'i');
      const dateLink = links.find(x => own.test(x.getAttribute('href'))) || links.find(x => /^\/\w+\/status\/\d+$/.test(x.getAttribute('href')));
      const age = dateLink ? (dateLink.innerText || '').trim() : '';
      const lines = a.innerText.split('\n').map(s => s.trim()).filter(Boolean);
      const start = lines.indexOf(age);
      const body = lines.slice(start + 1);
      while (body.length && /^[\d.,]+[KM]?$/.test(body.at(-1))) body.pop(); // reply/like/view counts
      return {
        i,
        url: dateLink ? new URL(dateLink.getAttribute('href'), location.origin).href : '',
        name: lines[0] || '',
        handle,
        age,
        posted_at: toDate(age),
        text: body.join('\n').slice(0, 2500),
        links: [...new Set(links.map(x => x.href).filter(h => !/^https:\/\/(x|twitter)\.com\//.test(h)))].slice(0, 8),
      };
    }).filter(p => p.url);
  }

  return { load, extract, toDate };
})();
'ready';
