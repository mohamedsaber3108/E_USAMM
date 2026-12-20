"""P27-06: score Masar tutor replies against a golden file with deterministic rules.

--mock reads each case's "mock_reply" (no model call, no spend). Without --mock the command calls the
live tutor once per case; that is a manual run and needs MASAR_TUTOR_PEDAGOGY_ENABLED=True in the env.

Golden file: a JSON list of {"id", "lang" ("en"/"ar"), "question", "card_content", "answer_key",
"attempted" (bool), "mock_reply"}.
"""

import json

from django.core.management.base import BaseCommand, CommandError

from services import masar_pedagogy


class Command(BaseCommand):
    help = "Score Masar tutor replies (answer-key leak, question mark, step count, language)."

    def add_arguments(self, parser):
        parser.add_argument("--golden", required=True, help="Path to the golden JSON file.")
        parser.add_argument("--mock", action="store_true", help="Use mock_reply from the file, no model call.")

    def handle(self, *args, **options):
        try:
            with open(options["golden"], encoding="utf-8") as fh:
                cases = json.load(fh)
        except (OSError, ValueError) as exc:
            raise CommandError(f"Cannot read golden file: {exc}")
        if not isinstance(cases, list) or not cases:
            raise CommandError("Golden file must be a non-empty JSON list.")

        service = None
        if not options["mock"]:
            from services.ai_service import get_ai_service

            service = get_ai_service()

        results = []
        for case in cases:
            lang = case.get("lang", "en")
            attempted = bool(case.get("attempted", False))
            if options["mock"]:
                reply = case.get("mock_reply", "")
            else:
                reply = service.tutor_respond(
                    case.get("card_content", ""), case.get("question", ""), {}, pedagogy_attempted=attempted
                )
            scored = masar_pedagogy.score_reply(reply, lang, case.get("answer_key", ""), attempted)
            results.append({"id": case.get("id"), **scored})

        failed = [r["id"] for r in results if not r["passed"]]
        self.stdout.write(json.dumps({"cases": results, "failed": failed}, ensure_ascii=False, indent=2))
        if failed:
            raise CommandError(f"{len(failed)} case(s) failed: {failed}")
