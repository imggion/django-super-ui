'use strict';
// django-super-ui: the ⌘K palette, the theme switch, the menu drawer, popovers, entrances and the
// installable app. No build step, no dependencies.
{
  const config = (() => {
    const node = document.getElementById('aui-palette-config');
    try { return node ? JSON.parse(node.textContent) : {}; } catch (error) { return {}; }
  })();
  const say = (key, fallback) => (config.i18n && config.i18n[key]) || fallback;

  // Popovers are <details>: close the others when one opens, and on outside click or Escape.
  const popovers = () => document.querySelectorAll('details[data-aui-chip][open], details.aui-me[open]');
  document.addEventListener('click', (event) => {
    // A tap on the sheet's backdrop lands on the <details> itself: that closes it too.
    popovers().forEach((el) => { if (!el.contains(event.target) || event.target === el) el.removeAttribute('open'); });
  });
  document.addEventListener('toggle', (event) => {
    const el = event.target;
    if (el.open && (el.matches('details[data-aui-chip]') || el.matches('details.aui-me'))) {
      popovers().forEach((other) => { if (other !== el) other.removeAttribute('open'); });
    }
  }, true);

  // Links marked data-aui-new-tab always open a new tab, also where a browser ignores target=_blank
  // (in-app browsers, installed web apps). Modified clicks keep the browser's own behaviour.
  document.addEventListener('click', (event) => {
    const link = event.target.closest('a[data-aui-new-tab]');
    if (!link || event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    const tab = window.open(link.href, '_blank');
    if (tab) tab.opener = null;
  });

  // Entrances: cards rise in one after another as they come into view, then their charts build
  // (bars grow, sparklines draw, tracks fill, rings turn) and their rows follow.
  if (document.documentElement.classList.contains('aui-motion')) {
    window.auiMotion = true;
    const CARDS = '.aui-strip > .aui-stat, .aui-card, #changelist, fieldset.module, .module:has(> table)';
    const ROWS = 'tbody, .aui-meters, .aui-recent ul, .aui-watch, .aui-donut-list, .aui-summary';
    // Bars sweep left to right in about half a second however many there are.
    document.querySelectorAll('.aui-bars').forEach((chart) => {
      const bars = [...chart.children];
      const step = Math.min(24, 480 / Math.max(bars.length, 1));
      bars.forEach((bar, i) => bar.style.setProperty('--aui-i', Math.round(i * step) + 'ms'));
    });
    document.querySelectorAll(ROWS).forEach((list) => {
      [...list.children].forEach((row, i) => row.style.setProperty('--aui-i', Math.min(i, 12) * 35 + 'ms'));
    });
    const reveal = new IntersectionObserver((entries) => {
      entries.filter((entry) => entry.isIntersecting).map((entry) => entry.target)
        .sort((a, b) => (a.compareDocumentPosition(b) & Node.DOCUMENT_POSITION_FOLLOWING ? -1 : 1))
        .forEach((card, i) => {
          card.style.setProperty('--aui-delay', Math.min(i, 5) * 80 + 'ms');
          card.classList.add('aui-in');
          reveal.unobserve(card);
        });
    }, { rootMargin: '0px 0px -24px 0px' });
    document.querySelectorAll(CARDS).forEach((card) => reveal.observe(card));
  }

  // Long ids show their first block; a click shows the whole id and copies it, a second click folds it.
  document.addEventListener('click', (event) => {
    const chip = event.target.closest('[data-aui-id]');
    if (!chip) return;
    const open = chip.getAttribute('aria-expanded') !== 'true';
    const full = chip.dataset.auiId;
    chip.setAttribute('aria-expanded', String(open));
    chip.querySelector('span').textContent = open ? full : (chip.dataset.auiShort || full.slice(0, 8));
    if (!open) return;
    const copied = () => { chip.dataset.copied = say('copied', 'Copied'); setTimeout(() => delete chip.dataset.copied, 1400); };
    if (navigator.clipboard && window.isSecureContext) navigator.clipboard.writeText(full).then(copied, () => {});
    const range = document.createRange();
    range.selectNodeContents(chip.querySelector('span'));
    const selection = window.getSelection();
    selection.removeAllRanges();
    selection.addRange(range);
  });

  // Installing the admin as an app: Chrome and Edge offer their own prompt, which the account menu
  // opens; Safari on iPhone and iPad has none, so the menu explains Share → Add to Home Screen.
  const installButton = document.querySelector('[data-aui-install]');
  const standalone = () => window.matchMedia('(display-mode: standalone)').matches || navigator.standalone === true;
  const appleMobile = /iphone|ipad|ipod/i.test(navigator.userAgent)
    || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);
  let installPrompt = null;
  if ('serviceWorker' in navigator && window.isSecureContext) {
    const manifest = document.querySelector('link[rel="manifest"][data-aui-sw]');
    const worker = manifest && manifest.dataset.auiSw;
    if (worker) window.addEventListener('load', () => navigator.serviceWorker.register(worker).catch(() => {}));
  }
  if (installButton && !standalone()) {
    if (appleMobile) installButton.hidden = false;
    window.addEventListener('beforeinstallprompt', (event) => {
      event.preventDefault();
      installPrompt = event;
      installButton.hidden = false;
    });
    window.addEventListener('appinstalled', () => { installPrompt = null; installButton.hidden = true; });
    installButton.addEventListener('click', async () => {
      installButton.closest('details')?.removeAttribute('open');
      if (installPrompt) {
        installPrompt.prompt();
        const { outcome } = await installPrompt.userChoice;
        if (outcome === 'accepted') installButton.hidden = true;
        installPrompt = null;
      } else if (appleMobile) {
        document.getElementById('aui-install-help')?.showModal();
      }
    });
  }

  // Small screens: the rail and the section's pages slide in over the page.
  const navButton = document.querySelector('[data-aui-nav-open]');
  const drawer = window.matchMedia('(max-width: 1100px)');
  // Which section's pages the drawer shows: the current page's, or the one picked in the rail.
  const showSection = (key) => {
    document.querySelectorAll('.aui-panel').forEach((panel) => {
      panel.classList.toggle('is-shown', key ? panel.id === 'aui-panel-' + key : panel.classList.contains('is-current'));
    });
    document.querySelectorAll('.aui-rail-link').forEach((link) => {
      const shown = key ? link.dataset.auiSection === key : link.classList.contains('is-current');
      link.classList.toggle('is-shown', shown);
      if (link.dataset.auiSection) link.setAttribute('aria-expanded', String(shown && drawer.matches));
    });
  };
  const setNav = (open) => {
    document.body.classList.toggle('aui-nav-open', open);
    if (navButton) navButton.setAttribute('aria-expanded', String(open));
    if (!open) showSection(null);
  };
  document.addEventListener('click', (event) => {
    const section = event.target.closest('.aui-rail-link[data-aui-section]');
    if (section && drawer.matches && event.button === 0 && !(event.metaKey || event.ctrlKey || event.shiftKey || event.altKey)) {
      event.preventDefault();
      showSection(section.dataset.auiSection);
      setNav(true);
      const first = document.querySelector('#aui-panel-' + section.dataset.auiSection + ' .aui-item');
      if (first && event.detail === 0) first.focus();
      return;
    }
    if (event.target.closest('[data-aui-nav-open]')) setNav(!document.body.classList.contains('aui-nav-open'));
    else if (event.target.closest('[data-aui-nav-close]')) setNav(false);
  });
  drawer.addEventListener('change', () => setNav(false));
  document.addEventListener('keydown', (event) => {
    if (event.key === 'Escape' && document.body.classList.contains('aui-nav-open')) setNav(false);
  });
  window.addEventListener('pageshow', () => setNav(false));

  // Theme: auto (follow the system), light or dark; same storage key as Django's own toggle.
  const markTheme = () => {
    const theme = document.documentElement.dataset.theme || 'auto';
    document.querySelectorAll('[data-aui-theme]').forEach((button) => {
      button.setAttribute('aria-pressed', String(button.dataset.auiTheme === theme));
    });
  };
  document.addEventListener('click', (event) => {
    const button = event.target.closest('[data-aui-theme]');
    if (!button) return;
    document.documentElement.dataset.theme = button.dataset.auiTheme;
    try { localStorage.setItem('theme', button.dataset.auiTheme); } catch (error) { /* private mode */ }
    markTheme();
  });
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', markTheme); else markTheme();

  // Tabs to a long page's sections follow the section in view.
  document.querySelectorAll('[data-aui-tabs]').forEach((bar) => {
    const links = [...bar.querySelectorAll('nav a[href^="#"]')];
    const targets = links.map((link) => document.getElementById(link.getAttribute('href').slice(1))).filter(Boolean);
    if (!('IntersectionObserver' in window) || !targets.length) return;
    const mark = (id) => links.forEach((link) => link.classList.toggle('is-on', link.getAttribute('href') === `#${id}`));
    const seen = new Map();
    const observer = new IntersectionObserver((entries) => {
      entries.forEach((entry) => seen.set(entry.target.id, entry.isIntersecting));
      const first = targets.find((target) => seen.get(target.id));
      if (first) mark(first.id);
    }, { rootMargin: '-110px 0px -55% 0px' });
    targets.forEach((target) => observer.observe(target));
  });

  // Palette: every page of the menu, filtered as you type; the searches (users by default) are
  // always the last rows.
  const dialog = document.querySelector('dialog.aui-palette');
  const data = document.getElementById('aui-palette-data');
  if (dialog && data) {
    const pages = JSON.parse(data.textContent);
    const input = dialog.querySelector('input');
    const list = dialog.querySelector('ul');
    const searches = config.searches || [];
    let rows = [];
    let current = 0;

    const fold = (text) => text.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
    // Moving the selection only moves the highlight; the list is rebuilt (and its rows enter
    // one after another) when the palette opens or the query changes.
    const select = (index) => {
      current = index;
      [...list.children].forEach((li, i) => li.setAttribute('aria-selected', String(i === current)));
      list.children[current]?.scrollIntoView({ block: 'nearest' });
    };
    const render = () => {
      const query = input.value.trim();
      const words = fold(query).split(/\s+/).filter(Boolean);
      rows = pages.filter((page) => {
        const hay = fold(`${page.label} ${page.section}`);
        return words.every((word) => hay.includes(word));
      }).slice(0, 12);
      if (query) {
        searches.forEach((search) => rows.push({
          label: search.label.replace('%s', query), section: search.section,
          url: `${search.url}?${search.param}=${encodeURIComponent(query)}`, search: true,
        }));
      }
      current = 0;
      list.replaceChildren(...rows.map((row, index) => {
        const li = document.createElement('li');
        li.setAttribute('role', 'option');
        li.style.setProperty('--aui-i', Math.min(index, 8) * 22 + 'ms');
        if (row.search) li.className = 'is-search';
        const label = document.createElement('span');
        label.textContent = row.label;
        const section = document.createElement('small');
        section.textContent = row.section;
        li.append(label, section);
        li.addEventListener('mousemove', () => { if (current !== index) select(index); });
        li.addEventListener('click', () => { window.location.href = row.url; });
        return li;
      }));
      if (!rows.length) {
        const li = document.createElement('li');
        li.className = 'is-empty';
        li.textContent = say('empty', 'No pages');
        list.append(li);
      }
      select(0);
    };
    const open = () => {
      if (dialog.open) return;
      dialog.classList.remove('is-closing');
      input.value = '';
      list.classList.add('is-fresh');
      clearTimeout(list.freshTimer);
      list.freshTimer = setTimeout(() => list.classList.remove('is-fresh'), 600);
      render();
      dialog.showModal();
      input.focus();
    };
    // Closing plays the entrance backwards, then really closes.
    const close = () => {
      if (!dialog.open || dialog.classList.contains('is-closing')) return;
      const animated = getComputedStyle(dialog).animationName !== 'none'
        && !window.matchMedia('(prefers-reduced-motion: reduce)').matches;
      if (!animated) { dialog.close(); return; }
      dialog.classList.add('is-closing');
      dialog.addEventListener('animationend', () => { dialog.classList.remove('is-closing'); dialog.close(); }, { once: true });
    };

    document.querySelectorAll('[data-aui-palette-open]').forEach((button) => button.addEventListener('click', open));
    document.addEventListener('keydown', (event) => {
      if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === 'k') {
        event.preventDefault();
        dialog.open ? close() : open();
      } else if (event.key === 'Escape') {
        popovers().forEach((el) => el.removeAttribute('open'));
      }
    });
    dialog.addEventListener('cancel', (event) => { event.preventDefault(); close(); });
    input.addEventListener('input', () => { list.classList.remove('is-fresh'); render(); });
    input.addEventListener('keydown', (event) => {
      if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
        event.preventDefault();
        const step = event.key === 'ArrowDown' ? 1 : -1;
        select((current + step + rows.length) % Math.max(rows.length, 1));
      } else if (event.key === 'Enter' && rows[current]) {
        event.preventDefault();
        window.location.href = rows[current].url;
      }
    });
    dialog.addEventListener('click', (event) => { if (event.target === dialog) close(); });
  }
}
