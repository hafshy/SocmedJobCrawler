// Paste this whole file into javascript_tool once per Threads search page, then call:
//   await __jc.load(2)     scroll to load more posts (n rounds), returns post count
//   await __jc.extract()   [{i, url, handle, posted_at, text, links}]
// Read-only: it only scrolls. Each post's timestamp links to its permalink (/@user/post/<id>).
window.__jc = (() => {
  const sleep = ms => new Promise(r => setTimeout(r, ms));

  // a post = the nearest ancestor of a timestamp link that holds exactly one post timestamp
  function posts() {
    const out = [];
    for (const t of document.querySelectorAll('a[href*="/post/"] time')) {
      let c = t.closest('a').parentElement;
      while (c && c.parentElement && c.parentElement.querySelectorAll('a[href*="/post/"] time').length === 1) c = c.parentElement;
      if (c && !out.includes(c)) out.push(c);
    }
    return out;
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
    return posts().map((c, i) => {
      const time = c.querySelector('a[href*="/post/"] time');
      const link = time.closest('a');
      const handle = (link.getAttribute('href').match(/\/@([\w.]+)/) || ['', ''])[1];
      const lines = c.innerText.split('\n').map(s => s.trim()).filter(Boolean);
      // drop the header (handle, age, badges) and the action counts at the end
      const body = lines.filter(l => l !== handle && !/^\d+[smhdw]$|^\d+\/\d+\/\d+$|^(Translate|Follow|More|Like|Reply|Repost|Share)$|^\d[\d.,]*[KM]?$/.test(l));
      return {
        i,
        url: link.href.replace(/[?#].*/, ''),
        handle,
        posted_at: (time.getAttribute('datetime') || '').slice(0, 10),
        text: body.join('\n').slice(0, 2500),
        links: [...new Set([...c.querySelectorAll('a[href]')].map(a => a.href)
          .filter(h => !/threads\.(net|com)\//.test(h)))].slice(0, 8),
      };
    });
  }

  return { load, extract };
})();
'ready';
