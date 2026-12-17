// WT-08: build-time switch for index.html. Same way as WT-05b: the real switch is a build variable
// (VITE_WT_SHARE_ASSETS=1 turns it on; anything else is off). The server flag WT_SHARE_ASSETS_ENABLED
// is the name in the admin flag list; the deploy sets both together.
// Blocks between <!-- NAME:on --> and <!-- /NAME:on --> are kept only when on; :off blocks only when off.

export function applyHtmlFlag(html, name, on) {
  const drop = on ? "off" : "on";
  const keep = on ? "on" : "off";
  const dropRe = new RegExp(`[ \\t]*<!-- ${name}:${drop} -->[\\s\\S]*?<!-- /${name}:${drop} -->\\r?\\n?`, "g");
  const keepRe = new RegExp(`[ \\t]*<!-- /?${name}:${keep} -->\\r?\\n?`, "g");
  return html.replace(dropRe, "").replace(keepRe, "");
}

export function wtHtmlFlags(env) {
  return {
    name: "wt-html-flags",
    transformIndexHtml(html) {
      return applyHtmlFlag(html, "WT_SHARE_ASSETS", env.VITE_WT_SHARE_ASSETS === "1");
    },
  };
}
