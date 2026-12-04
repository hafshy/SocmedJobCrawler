// Paste this whole file into javascript_tool once per LinkedIn search page, then call:
//   await __jc.load(2)        scroll to load more results (n rounds), returns post count
//   await __jc.extract()      expand "… more" and return [{i, profile, headline, age, text, links}]
//   await __jc.copyLink(i)    permalink (https://lnkd.in/p/...) of post i, or null
// Read-only: it only scrolls, expands truncated text and uses the post menu's "Copy link to post".
// The clipboard write is intercepted, so the user's clipboard is never touched.
// ponytail: LinkedIn has no post URNs in this markup (Dec 2026); if extract() returns [] the markup changed.
window.__jc = (() => {
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  const MENU = 'button[aria-label^="Open control menu for post"]';

  function posts() {
    const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    const out = [];
    let n;
    while ((n = w.nextNode())) {
      if (n.nodeValue.trim() !== 'Feed post') continue;
      let c = n.parentElement;
      while (c && !(c.hasAttribute('componentkey') && c.querySelector(MENU))) c = c.parentElement;
      if (c && !out.includes(c)) out.push(c);
    }
    return out;
  }

  async function load(rounds = 2) {
    // results scroll inside a container, not the window: bring the last post into view to load more
    for (let k = 0; k < rounds; k++) {
      const last = [...document.querySelectorAll(MENU)].at(-1);
      if (!last) break;
      last.scrollIntoView({ block: 'end' });
      await sleep(2500 + Math.random() * 1500);
    }
    return posts().length;
  }

  async function extract() {
    for (const b of document.querySelectorAll('button')) if ((b.innerText || '').trim() === '… more') b.click();
    await sleep(800);
    return posts().map((c, i) => {
      const lines = c.innerText.split('\n').map(s => s.trim()).filter(Boolean);
      const prof = c.querySelector('a[href*="/in/"], a[href*="/company/"]');
      const t = lines.findIndex(l => /^\d+\s?(s|m|h|d|w|mo|yr)\b/.test(l));
      const body = lines.slice(t + 1).filter((l, k) => !(k === 0 && l === 'Follow')).join('\n')
        .replace(/\n(Like|Comment|Repost|Send|\d+ reactions?)\b[\s\S]*$/, '');
      return {
        i,
        profile: prof ? prof.href.replace(/[?#].*/, '') : '',
        headline: lines.slice(2, t).filter(l => !/^•|^(1st|2nd|3rd\+?)$|Follow|Premium|Verified/.test(l)).join(' ').slice(0, 160),
        age: t >= 0 ? lines[t].split(' ')[0] : '',
        text: body.slice(0, 2500),
        links: [...new Set([...c.querySelectorAll('a[href]')].map(a => a.href.replace(/[?#].*/, ''))
          .filter(h => !/linkedin\.com\/(in|company|search|feed\/hashtag)/.test(h)))].slice(0, 8),
      };
    });
  }

  async function copyLink(i) {
    const c = posts()[i];
    if (!c) return null;
    const got = [];
    const orig = navigator.clipboard.writeText;
    navigator.clipboard.writeText = t => { got.push(t); return Promise.resolve(); };
    try {
      for (let tries = 0; tries < 2 && !got.length; tries++) {
        document.body.click();
        await sleep(300);
        c.querySelector(MENU).click();
        let item;
        for (let k = 0; k < 10 && !item; k++) {
          await sleep(200);
          item = [...document.querySelectorAll('[role="menuitem"], [role="menu"] li')]
            .find(e => (e.innerText || '').trim() === 'Copy link to post');
        }
        if (item) { item.click(); await sleep(600); }
      }
    } finally {
      document.body.click();
      navigator.clipboard.writeText = orig;
    }
    return got[0] || null;
  }

  return { load, extract, copyLink };
})();
'ready';
