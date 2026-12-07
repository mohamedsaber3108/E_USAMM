"""P01 A2: move legacy (structure_version=1) courses to the module/lesson/phase structure.

Default is a dry run. --apply needs --course. --revert needs --course.
Card content, CardProgress and enrollments are never touched. Rows are never deleted.
"""

import getpass

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from api.courses.models import Card, Course, CourseModule, JourneyMigrationLog, Lesson

CARDS_PER_LESSON = 8
LESSONS_PER_MODULE = 3
PHASE_BY_TYPE = {"quiz": "check", "action": "practice", "discussion": "reflect", "power": "takeaways"}


def _phase(card, seen_knowledge):
    if card.card_type == "knowledge":
        return "explain" if seen_knowledge else "hook"
    return PHASE_BY_TYPE[card.card_type]


def build_plan(course):
    """Pure read. Returns a list of lesson slots, each with its cards and phases to set."""
    cards = list(Card.objects.filter(course=course, lesson__isnull=True).order_by("order", "id"))
    chunks = [cards[i:i + CARDS_PER_LESSON] for i in range(0, len(cards), CARDS_PER_LESSON)]
    lessons = list(Lesson.objects.filter(module__course=course).order_by("module__position", "position"))
    reusable = [lsn for lsn in lessons if not lsn.cards.exists()]
    counts = {}
    for lsn in lessons:
        counts[lsn.module_id] = counts.get(lsn.module_id, 0) + 1
    modules = list(CourseModule.objects.filter(course=course).order_by("position"))
    last_module = modules[-1] if modules else None
    next_module_pos = (last_module.position if last_module else 0) + 1
    new_module_key = None  # position of the module planned for creation
    slots = []
    for i, chunk in enumerate(chunks):
        slot = {"lesson": None, "module": None, "new_module_position": None, "cards": [], "phases": {}}
        if i < len(reusable):
            slot["lesson"] = reusable[i]
        else:
            if new_module_key is None and last_module is not None and counts.get(last_module.id, 0) < LESSONS_PER_MODULE:
                slot["module"] = last_module
                counts[last_module.id] += 1
            else:
                if new_module_key is None or counts[("new", new_module_key)] >= LESSONS_PER_MODULE:
                    new_module_key = next_module_pos
                    next_module_pos += 1
                    counts[("new", new_module_key)] = 0
                counts[("new", new_module_key)] += 1
                slot["new_module_position"] = new_module_key
        seen = False
        for card in chunk:
            slot["cards"].append(card)
            if card.phase is None:
                slot["phases"][card.id] = _phase(card, seen)
            if card.card_type == "knowledge":
                seen = True
        slots.append(slot)
    return slots


class Command(BaseCommand):
    help = "Dry-run by default. --apply --course <slug> journeyizes one legacy course. --revert --course <slug> undoes it."

    def add_arguments(self, parser):
        parser.add_argument("--course", help="Course slug")
        parser.add_argument("--apply", action="store_true")
        parser.add_argument("--revert", action="store_true")
        parser.add_argument("--by", default="", help="Name recorded in the log (default: OS user)")

    def handle(self, *args, **opts):
        slug = opts["course"]
        if opts["apply"] and opts["revert"]:
            raise CommandError("Use --apply or --revert, not both.")
        if (opts["apply"] or opts["revert"]) and not slug:
            raise CommandError("--apply and --revert require --course <slug>.")
        if opts["revert"]:
            return self._revert(self._course(slug))
        if opts["apply"]:
            return self._apply(self._course(slug), opts["by"] or getpass.getuser())
        courses = [self._course(slug)] if slug else list(Course.objects.filter(structure_version=1).order_by("slug"))
        for course in courses:
            self._dry_run(course)
        self.stdout.write("DRY RUN: nothing was changed.")

    def _course(self, slug):
        try:
            return Course.objects.get(slug=slug)
        except Course.DoesNotExist:
            raise CommandError(f"No course with slug '{slug}'.")

    def _dry_run(self, course):
        if course.structure_version != 1:
            self.stdout.write(f"{course.slug}: structure_version={course.structure_version}, skipped.")
            return
        slots = build_plan(course)
        self.stdout.write(f"{course.slug}: {sum(len(s['cards']) for s in slots)} cards -> {len(slots)} lessons")
        for n, s in enumerate(slots, 1):
            if s["lesson"]:
                where = f"existing lesson #{s['lesson'].id}"
            elif s["module"]:
                where = f"new lesson in existing module #{s['module'].id}"
            else:
                where = f"new lesson in new module (position {s['new_module_position']})"
            ids = ",".join(c.card_id for c in s["cards"])
            self.stdout.write(f"  slot {n}: {where}: {len(s['cards'])} cards [{ids}]")

    def _apply(self, course, by):
        with transaction.atomic():
            course = Course.objects.select_for_update().get(pk=course.pk)
            if course.structure_version != 1:
                self.stdout.write(f"{course.slug}: already structure_version={course.structure_version}. Nothing changed.")
                return
            slots = build_plan(course)
            if not any(s["cards"] for s in slots):
                self.stdout.write(f"{course.slug}: nothing to place. Nothing changed.")
                return
            new_modules, new_lessons, card_ids, phases_set = {}, [], [], 0
            card_lessons = {}
            for s in slots:
                lesson = s["lesson"]
                if lesson is None:
                    module = s["module"]
                    if module is None:
                        pos = s["new_module_position"]
                        if pos not in new_modules:
                            new_modules[pos] = CourseModule.objects.create(
                                course=course, title=f"Module {pos}", position=pos
                            )
                        module = new_modules[pos]
                    last = module.lessons.order_by("-position").first()
                    lpos = (last.position if last else 0) + 1
                    lesson = Lesson.objects.create(module=module, title=f"Lesson {lpos}", position=lpos)
                    new_lessons.append(lesson.id)
                for card in s["cards"]:
                    # Placement only: queryset update skips Card.save() text validation,
                    # so legacy text is neither blocked nor changed.
                    values = {"lesson": lesson}
                    if card.id in s["phases"]:
                        values["phase"] = s["phases"][card.id]
                        phases_set += 1
                    Card.objects.filter(pk=card.pk).update(**values)
                    card_ids.append(card.id)
                    card_lessons[str(card.id)] = lesson.id
            course.structure_version = 2
            course.save(update_fields=["structure_version"])
            JourneyMigrationLog.objects.create(
                course=course,
                applied_by=by,
                summary={
                    "card_ids": card_ids,
                    "card_lessons": card_lessons,
                    "created_module_ids": [m.id for m in new_modules.values()],
                    "created_lesson_ids": new_lessons,
                    "phases_set": phases_set,
                },
            )
        self.stdout.write(f"{course.slug}: applied. {len(card_ids)} cards placed, structure_version=2.")

    def _revert(self, course):
        skipped = 0
        with transaction.atomic():
            course = Course.objects.select_for_update().get(pk=course.pk)
            log = JourneyMigrationLog.objects.filter(course=course, reverted=False).first()
            if log is None:
                raise CommandError(f"{course.slug}: no applied log to revert.")
            card_lessons = log.summary.get("card_lessons")
            if card_lessons is None:  # old log without lesson ids: legacy behaviour
                card_lessons = {str(i): None for i in log.summary.get("card_ids", [])}
            for card in Card.objects.filter(course=course, id__in=[int(i) for i in card_lessons]):
                expected = card_lessons[str(card.id)]
                if expected is not None and card.lesson_id != expected:
                    skipped += 1  # edited after apply: leave it
                    continue
                if card.lesson_id is not None:
                    Card.objects.filter(pk=card.pk).update(lesson=None)
            Course.objects.filter(pk=course.pk).update(structure_version=1)
            log.reverted = True
            log.save(update_fields=["reverted"])
        self.stdout.write(f"{course.slug}: reverted to structure_version=1. Created rows were kept.")
        self.stdout.write(f"{course.slug}: {skipped} edited cards skipped.")
