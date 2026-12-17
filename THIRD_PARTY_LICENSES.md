# Third-party licences

Rows for packages that P27 adds or decides against. Created by P27-01. Each item that adds a package
fills its own row in the same PR (version pinned, licence read from the package metadata, not assumed).
Decisions and reasons: `docs/decisions/ADR-P27-001-open-source-learning-science-dependencies.md`.
Rule: newest version older than 7 days and outside advisories. The Lead supplies versions (TODO).

| Package | Side | Version | Licence | Added by | Status |
|---|---|---|---|---|---|
| fsrs (py-fsrs), no `[optimizer]` extra | backend | TODO | MIT (TODO verify in metadata) | P27-02 | planned |
| h5p-standalone | frontend | TODO | MIT player; content types carry their own licences | P27-08b | planned |
| inkjs (runtime only) | frontend | TODO | MIT (TODO verify) | P27-09 | planned |
| vitest-axe | frontend dev | not used | MIT (TODO verify) | none | rejected (chat-3 12-15), axe-core used directly |
| axe-core 4.14.1, MPL-2.0, devDependency, tests only, not shipped | frontend dev | 4.14.1 | MPL-2.0 | J07a (P27-07a) | added |
| ts-fsrs | frontend | not used | MIT (TODO verify) | none | rejected (server owns due dates) |
| pyBKT | offline only | not used in the web image | MIT (TODO verify) | none | offline golden numbers only, separate venv |
| LiaScript | none | not used | BSD-3-Clause | none | own stdlib parser, no code copied |
| OATutor, Oppia, Perseus, Mathigon | none | not used | various (OATutor TODO) | none | patterns only |
| SceneryStack, PhET simulations | none | not used | GPLv3 | none | reference only, never copied or linked |

H5P content packages are data, not dependencies. Each approved package records its own licence and source
(`H5PPackage.licence`, `source_url`). GPL and AGPL content is rejected at upload.
