/**
 * Deck offline bundle rules (A5-T6). Plain script: sw.js loads it with importScripts,
 * the app and the tests read the same functions.
 *
 * Held offline: ONE deck the presenter opened (its present JSON, stored by the page
 * under a bare URL key, no headers) and that deck's same-origin images/static files.
 * Never held: auth data, any other /api/ response, other users' content.
 * shortcut: only same-origin media is saved; cross-origin images are skipped.
 */
(function (root) {
  var DECK_CACHE_PREFIX = 'eusam-deck-offline-';
  var DECK_CACHE_VERSION = 'v1';
  var DECK_CACHE = DECK_CACHE_PREFIX + DECK_CACHE_VERSION;
  var IMAGE_RE = /\.(jpe?g|png|gif|webp|svg|avif)$/i;

  function pathOf(url, origin) {
    try {
      var u = new URL(url, origin);
      if (origin && u.origin !== new URL(origin).origin) return null;
      return u.pathname;
    } catch (e) {
      return null;
    }
  }

  /** The one API URL that may be served from the deck cache: GET .../decks/<id>/present/ */
  function isDeckPresentPath(pathname) {
    return typeof pathname === 'string' && /^\/api\/(v\d+\/)?decks\/\d+\/present\/$/.test(pathname);
  }

  /** Same-origin static files a deck may keep: images and built assets. Never /api/ or /admin/. */
  function isAllowedDeckAsset(url, origin) {
    var p = pathOf(url, origin);
    if (!p || p.indexOf('/api/') === 0 || p.indexOf('/admin') === 0) return false;
    return IMAGE_RE.test(p) || p.indexOf('/assets/') === 0;
  }

  /** Keeps only allowed URLs, once each. */
  function filterDeckUrls(urls, origin) {
    var seen = {};
    var out = [];
    (urls || []).forEach(function (u) {
      if (typeof u === 'string' && !seen[u] && isAllowedDeckAsset(u, origin)) {
        seen[u] = true;
        out.push(u);
      }
    });
    return out;
  }

  /** SPA routes that may open from the cached app shell when offline. */
  function isDeckRoute(pathname) {
    return typeof pathname === 'string' && /^\/present\/\d+(\/console)?\/?$/.test(pathname);
  }

  /** A saved deck is kept 7 days, then dropped. The page stamps the saved-at time in a header. */
  var DECK_TTL_MS = 7 * 24 * 60 * 60 * 1000;
  var SAVED_AT_HEADER = 'X-Deck-Saved-At';

  /** True when the stamp is missing, unreadable, in the future, or older than the TTL. */
  function isExpired(savedAt, now) {
    var t = Number(savedAt);
    if (!isFinite(t) || t <= 0) return true;
    var age = (now === undefined ? Date.now() : now) - t;
    return age < 0 || age > DECK_TTL_MS;
  }

  var api = {
    DECK_CACHE_PREFIX: DECK_CACHE_PREFIX,
    DECK_CACHE: DECK_CACHE,
    DECK_TTL_MS: DECK_TTL_MS,
    SAVED_AT_HEADER: SAVED_AT_HEADER,
    isExpired: isExpired,
    isDeckPresentPath: isDeckPresentPath,
    isAllowedDeckAsset: isAllowedDeckAsset,
    filterDeckUrls: filterDeckUrls,
    isDeckRoute: isDeckRoute,
  };
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  root.DeckOfflinePolicy = api;
})(typeof self !== 'undefined' ? self : this);
