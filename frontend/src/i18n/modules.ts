type Dict = Record<string, unknown>;

/**
 * Side files: src/i18n/modules/<item-id>.en.json and .ar.json. Each file adds top-level keys.
 * A top-level key that already exists (in en.json, ar.json or another side file) throws.
 * Never a silent override.
 */
export function mergeModules(base: Dict, files: Record<string, Dict>, lang: string): Dict {
  const out: Dict = { ...base };
  const owner: Record<string, string> = {};
  for (const [path, content] of Object.entries(files)) {
    for (const key of Object.keys(content)) {
      if (key in out) {
        throw new Error(
          `[i18n] duplicate top-level key "${key}" (${lang}) in ${path}` +
            (owner[key] ? ` and ${owner[key]}` : ' and the base json file'),
        );
      }
      out[key] = content[key];
      owner[key] = path;
    }
  }
  return out;
}

function pick(globbed: Record<string, unknown>): Record<string, Dict> {
  const files: Record<string, Dict> = {};
  for (const [path, mod] of Object.entries(globbed)) {
    files[path] = ((mod as { default?: Dict }).default ?? mod) as Dict;
  }
  return files;
}

const enFiles = pick(import.meta.glob('./modules/*.en.json', { eager: true }));
const arFiles = pick(import.meta.glob('./modules/*.ar.json', { eager: true }));

export const moduleFiles = { en: enFiles, ar: arFiles };

export function loadModules(en: Dict, ar: Dict): { en: Dict; ar: Dict } {
  return { en: mergeModules(en, enFiles, 'en'), ar: mergeModules(ar, arFiles, 'ar') };
}
