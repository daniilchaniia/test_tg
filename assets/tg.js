/* Shared Telegram Mini App glue: theme, back button, start_param router, sharing. */
(function () {
  'use strict';

  var cfg = window.MRD_CONFIG || {};
  var wa = (window.Telegram && window.Telegram.WebApp) || null;

  function hashQuery() {
    var h = location.hash || '';
    var i = h.indexOf('?');
    return new URLSearchParams(i === -1 ? '' : h.slice(i + 1));
  }

  function startParam() {
    if (wa && wa.initDataUnsafe && wa.initDataUnsafe.start_param) {
      return String(wa.initDataUnsafe.start_param);
    }
    var q = new URLSearchParams(location.search);
    return q.get('startapp') || q.get('tgWebAppStartParam') ||
           hashQuery().get('tgWebAppStartParam') || '';
  }

  function inTelegram() {
    return !!(wa && (wa.initData || (wa.initDataUnsafe && wa.initDataUnsafe.user)));
  }

  // Repo root (issue pages live in <root>/issues/, so step one level up there).
  function siteUrl() {
    if (cfg.siteUrl) return cfg.siteUrl.replace(/\/?$/, '/');
    var dir = location.pathname.replace(/[^/]*$/, '');
    dir = dir.replace(/issues\/$/, '');
    return location.origin + dir;
  }

  function issueUrl(slug, article) {
    var base = siteUrl();
    // issues live one directory down: <root>/issues/<slug>.html
    var url = base + 'issues/' + slug + '.html';
    if (article) url += '#' + article;
    return url;
  }

  function miniAppLink(slug, article) {
    var bot = (cfg.botUsername || '').replace(/^@/, '');
    if (!bot) return issueUrl(slug, article);
    var p = slug ? slug + (article ? '~' + article : '') : '';
    return 'https://t.me/' + bot + '?startapp' + (p ? '=' + encodeURIComponent(p) : '');
  }

  function telegramShare(url, text) {
    return 'https://t.me/share/url?url=' + encodeURIComponent(url) +
           (text ? '&text=' + encodeURIComponent(text) : '');
  }

  function openLink(url) {
    if (wa && wa.openTelegramLink && /^https:\/\/t\.me\//.test(url)) {
      wa.openTelegramLink(url);
    } else {
      window.open(url, '_blank', 'noopener');
    }
  }

  function applyTheme() {
    var dark = false;
    if (wa && wa.colorScheme) dark = wa.colorScheme === 'dark';
    document.documentElement.setAttribute('data-tg-theme', dark ? 'dark' : 'light');
  }

  function currentIssueSlug() {
    var m = location.pathname.match(/issues\/([\w.-]+)\.html/);
    return m ? m[1] : '';
  }

  function wireBackButton() {
    if (!wa || !wa.BackButton) return;
    function sync() {
      if (location.hash && location.hash !== '#overview') {
        wa.BackButton.show();
      } else {
        wa.BackButton.hide();
      }
    }
    wa.BackButton.onClick(function () {
      if (location.hash) {
        history.pushState('', document.title, location.pathname + location.search);
        window.scrollTo(0, 0);
        sync();
      } else {
        wa.close();
      }
    });
    window.addEventListener('hashchange', sync);
    sync();
  }

  function addShareLink(story) {
    if (story.dataset.tgShare) return;
    story.dataset.tgShare = '1';
    var titleEl = story.querySelector('.story-title, h2');
    var title = titleEl ? titleEl.textContent.trim() : '';
    var slug = currentIssueSlug();
    var url = issueUrl(slug, story.id);
    var a = document.createElement('a');
    a.className = 'tg-share';
    a.href = telegramShare(url, title);
    a.target = '_blank';
    a.rel = 'noopener';
    a.textContent = 'Поделиться';
    a.addEventListener('click', function (ev) {
      if (wa && wa.openTelegramLink) {
        ev.preventDefault();
        openLink(telegramShare(url, title));
      }
    });
    var anchor = story.querySelector('a[href="#overview"]');
    if (anchor && anchor.parentNode === story) {
      var wrap = document.createElement('span');
      wrap.appendChild(document.createTextNode(' · '));
      wrap.appendChild(a);
      anchor.insertAdjacentElement('afterend', wrap);
    } else if (titleEl) {
      titleEl.insertAdjacentElement('afterend', a);
    }
  }

  function wireShares() {
    document.querySelectorAll('article.story').forEach(addShareLink);
  }

  function wireIssueShare() {
    var nav = document.querySelector('nav[aria-label="Разделы"]');
    if (!nav || nav.querySelector('.tg-issue-share')) return;
    var a = document.createElement('a');
    a.className = 'tg-issue-share';
    a.href = telegramShare(issueUrl(currentIssueSlug()), document.title);
    a.target = '_blank';
    a.rel = 'noopener';
    a.textContent = 'Поделиться выпуском ↗';
    a.addEventListener('click', function (ev) {
      if (wa && wa.openTelegramLink) {
        ev.preventDefault();
        openLink(a.href);
      }
    });
    nav.appendChild(a);
  }

  function init() {
    applyTheme();
    if (wa) {
      if (wa.ready) wa.ready();
      if (wa.expand) wa.expand();
      if (wa.disableVerticalSwipes) wa.disableVerticalSwipes();
      if (wa.onEvent) wa.onEvent('themeChanged', applyTheme);
      wireBackButton();
    }
    wireShares();
    wireIssueShare();
  }

  window.TG = {
    init: init,
    startParam: startParam,
    inTelegram: inTelegram,
    siteUrl: siteUrl,
    issueUrl: issueUrl,
    miniAppLink: miniAppLink,
    telegramShare: telegramShare,
    openLink: openLink,
    wa: wa
  };

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
