/*
 * H5P player page (P27-08b). It runs inside a sealed iframe: sandbox="allow-scripts" with no allow-same-origin,
 * so this document has an opaque origin and cannot read the app's cookies, storage or tokens.
 * It only plays content from the own-site /h5p-content/<sha256>/<token>/ path. Anything else is refused.
 * The parent page checks event.source before it trusts a message from here.
 */
(function () {
  var SRC_RE = /^\/h5p-content\/[0-9a-f]{64}\/[0-9]+-[0-9]+-[0-9a-f]{64}\/$/;
  var src = new URLSearchParams(window.location.search).get('src') || '';

  function tell(type, extra) {
    var msg = { source: 'usam-h5p-player', type: type };
    if (extra) for (var k in extra) msg[k] = extra[k];
    window.parent.postMessage(msg, '*'); // opaque origin: '*' is the only target; the message holds no secret
  }

  if (!SRC_RE.test(src)) {
    tell('error', { code: 'bad_src' });
    return;
  }
  if (!window.H5PStandalone || !window.H5PStandalone.H5P) {
    tell('error', { code: 'no_player' });
    return;
  }

  var base = window.location.origin;
  if (!base || base === 'null') base = new URL(window.location.href).origin;
  var container = document.getElementById('h5p-container');
  new window.H5PStandalone.H5P(container, {
    h5pJsonPath: base + src.slice(0, -1),
    frameJs: base + '/h5p-player/lib/frame.bundle.js',
    frameCss: base + '/h5p-player/lib/styles/h5p.css',
    frame: false, // no H5P buttons (no export, embed or fullscreen); the host shows the attribution
  }).then(function () {
    tell('ready');
    if (window.ResizeObserver) {
      // Measure the container, not documentElement.scrollHeight: scrollHeight never drops below the frame's own
      // height, so the frame could grow but never shrink.
      new ResizeObserver(function () {
        tell('height', { value: Math.ceil(container.getBoundingClientRect().height) });
      }).observe(container);
    }
  }, function () {
    tell('error', { code: 'load_failed' });
  });
})();
