# LiaScript import: supported subset (P27-10)

Code: `backend/services/lia_import.py`. Pure parser. No database, no network, no new package.
LiaScript is BSD-3-Clause. This is our own small parser of the syntax below, not a copy of its code.
Import job and admin screen come later (P27-13). Imported content stays draft.

## Result

`parse_lia(text_or_bytes)` returns a dict: `status` (`ok` or `rejected`), `reasons`, `warnings`,
`title`, `language`, `header`, `modules`.
A rejected file has no modules. Nothing is dropped silently: every removed or unknown part is in `warnings`.
A missing language or title gives `null` plus a warning. Nothing is guessed.

## Supported

| Syntax | Result |
|---|---|
| First comment `<!-- title: / language: / author: / version: -->` | header. Other keys are warned and ignored |
| `# Name` | module (the first one is the title if the header has none) |
| `## Name` | lesson. Text before the first `##` goes in an untitled lesson |
| Plain paragraphs | `text` block (plain text) |
| `- [( )] a` and `- [(X)] b` | `single_choice` (needs exactly one X, else warning) |
| `- [[ ]] a` and `- [[X]] b` | `multiple_choice` (needs at least one X, else warning) |
| `[[answer]]` alone on a line | `text_input` |
| `[[?]] hint` after a quiz | added to that quiz's `hints` |
| `***` ... `***` after a quiz | that quiz's `solution` |
| Code fence with a language | `code` block, kept as written |

## Rejected (whole file, status `rejected`)

- `<script>`, `<iframe>`, `<object>`, `<embed>`, `<style>` outside a code fence.
- `@import` line, and `@onload` or `@input` macro blocks.
- Header keys `script`, `link`, `import`, `onload`, `macro`.
- A `javascript:` URL.
- Binary or non UTF-8 input.
- Over a limit: 200000 bytes, 5000 lines, 5000 characters per line, nesting deeper than 6,
  50 modules, 100 lessons per module, 500 blocks per lesson, 20 options per question.

## Stripped and listed in `warnings`

Other HTML tags (text kept), HTML comments, unknown `@macro` calls (this also removes a plain `@name` in text),
headings deeper than `##` (kept as text), selection `[[a|b]]` and inline `[[...]]` (kept as text),
code fence options, orphan hints and solutions (kept as text).

## Rendering rule

Output is plain text, not HTML, and is not escaped. Code inside a fence is stored as written and may
contain HTML. The renderer must escape everything.

Header values (`title`, `author`, `version`) and the snippets inside `warnings` are raw text from the
file. The renderer must escape them too. Reasons and warnings are English only. P27-13 maps them to
the learner's language.

Text is cleaned until it stops changing. After that no tag-like `<...>` is left. A lone `<` or `>`
is maths text (`x > 5`, `a < b`) and stays. The renderer escapes it. Every stripped tag adds the
warning "HTML tags removed". A forbidden tag that appears after cleaning rejects the file.
Header values go through the same rule. A line may be at most 5000 characters: exactly 5000 is
accepted, 5001 is rejected. The reject patterns run in linear time on long runs of spaces.
The `javascript:` rule applies to link targets (`](javascript:...)`, `href=`, `src=`), not to prose.
The indent-depth limit applies to list lines only. Quote marks (`>`) count on every line.

## Not supported

Tables, images with sizes, animations, TTS, scripts, `@input` forms, surveys, nested lists, formulas.
