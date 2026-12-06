# Release notes

One file per release: `RELEASE_<date>.md`.

Make it with:

```
bash scripts/release_notes.sh FROM_SHA TO_SHA
```

The script fills in:

- PR number and title, from `git log --first-parent`.
- New migration files under `backend/api/*/migrations`.
- Changed `.env.example` variable names. Names only. Never a value.

You fill in by hand: staging, production sha, verified by, known issues, owner decisions.

A bad sha makes the script exit with an error and write nothing.

See `TEMPLATE.md` for the layout. Test: `bash deploy/tests/test_release_notes.sh`.
