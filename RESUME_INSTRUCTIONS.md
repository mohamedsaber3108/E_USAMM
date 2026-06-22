# RESUME INSTRUCTIONS FOR GLM-5/CLINE

## 🔄 How to Resume After a Blocker

If GLM-5/Cline stops due to a blocker and you've resolved it, use this prompt to continue:

---

## 📋 **CONTINUATION PROMPT (Copy-Paste to Cline)**

```
The blocker has been resolved. Here's what was fixed:

[DESCRIBE WHAT YOU FIXED - Example: "Docker Desktop is now running"]

Please continue from where you stopped:

1. Review what you completed before the blocker
2. Confirm the blocker is resolved by testing it
3. Continue with the remaining tasks in the current phase
4. Follow the task-by-task execution protocol
5. Run quality gate checks when the phase completes
6. Report completion and wait for approval to proceed to next phase

Your working files:
- Project root: M:\E-USAM\
- Backend: M:\E-USAM\backend\
- Frontend: M:\E-USAM\frontend\
- Plan files: M:\E-USAM\PLAN*.md

Continue execution now.
```

---

## 🎯 **Specific Resume Scenarios**

### After Docker Issue (Current Situation)
```
Docker Desktop is now running. I verified with "docker ps" and it works.

You were in Phase 0: Pre-Flight Checks, Task 0.2 (Dependency Check).

Please continue from Task 0.2 and complete the remaining Phase 0 tasks:
- Task 0.2: Dependency check
- Task 0.3: Database backup
- Task 0.4: Git safety net
- Task 0.5: API key validation
- Task 0.6: Baseline documentation

Then run Phase 0 quality gate checks and report completion.
```

### After Environment Setup
```
[WHAT WAS FIXED: Python installed / Node installed / Redis started / etc.]

Please verify the fix works, then continue with the current task.

Current phase: [Phase X]
Current task: [Task X.Y]
Remaining tasks: [List them]

Continue execution.
```

### After Migration Issue
```
The migration issue has been resolved: [EXPLAIN WHAT WAS FIXED]

Please verify migrations work by running:
python manage.py migrate --plan

Then continue with remaining Phase 1 tasks.
```

### After API/Frontend Issue
```
The [API/frontend] issue is resolved: [EXPLAIN FIX]

Please test the fix by [SPECIFIC TEST], then continue with remaining tasks in Phase [X].
```

---

## 📊 **Progress Tracking Template**

When resuming, Cline should report:

```
RESUME REPORT:
✅ Completed before blocker: [List tasks]
✅ Blocker resolved: [Confirm what was fixed]
⏳ Resuming at: Phase [X], Task [X.Y]
⏳ Remaining in phase: [N] tasks
📋 Next steps: [List next 3 tasks]

Continuing execution now...
```

---

## 🚫 **Common Blockers & Solutions**

| Blocker | Quick Fix | Resume Command |
|---------|-----------|----------------|
| Docker not running | Start Docker Desktop | "Docker is ready, continue Phase 0" |
| Redis not running | `redis-server` | "Redis is running, continue from Task X.Y" |
| Missing API key | Add to .env | "API key added, continue from Task X.Y" |
| Python/Node not installed | Install them | "Python/Node installed, continue Phase 0" |
| Disk space full | Free up space | "10GB freed on C:, continue from Task X.Y" |
| Migration error | Fix migration file | "Migration fixed, continue Phase 1" |
| Import error | Install package | "Package installed, continue from Task X.Y" |
| Port already in use | Kill process | "Port freed, continue from Task X.Y" |

---

## 🔍 **How to Check Current Progress**

Ask Cline:
```
What is your current progress?

Please report:
1. Current phase and task
2. Tasks completed in this phase
3. Tasks remaining in this phase
4. Last successful action taken
5. Any pending validations
```

Cline will respond with status summary.

---

## 💡 **Pro Tips for Smooth Resumption**

1. **Always verify the fix** before telling Cline to continue
2. **Be specific** about what phase/task to resume at
3. **Mention what was fixed** so Cline can validate it
4. **Let Cline re-test** the fix before continuing
5. **Don't skip quality gates** - let Cline run them

---

## 📝 **Phase Completion Checklist**

Before moving to next phase, confirm with Cline:

```
Before proceeding to Phase [X+1], please confirm:

✅ All tasks in Phase [X] completed
✅ Quality gate checks passed
✅ No errors or warnings
✅ Validation tests successful
✅ Documentation updated
✅ Git committed (if applicable)

Report phase completion summary, then wait for approval to proceed.
```

---

## 🎯 **Quick Resume (If Cline Forgets Context)**

If Cline seems confused after resuming:

```
You are GLM-5/Cline implementing the E-USAM platform transformation.

Quick context refresh:
- Mission: Transform E-USAM MVP to full Career & Learning Platform
- Plan location: M:\E-USAM\PLAN*.md
- Current phase: [X]
- Current task: [X.Y]
- Last completed: [describe]
- Current blocker: [RESOLVED - describe what was fixed]

Read PLAN_SECTION_3_4.md Section for Phase [X] details, then continue from Task [X.Y].

Execute task-by-task, validate each, report completion.
```

---

## ✅ **Current Status Template**

For tracking where you are:

```
IMPLEMENTATION STATUS:

Phase 0: Pre-Flight Checks
- Task 0.1: Environment validation ✅ DONE
- Task 0.2: Dependency check ⏸️ BLOCKED (Docker) → ✅ RESOLVED
- Task 0.3: Database backup ⏳ NEXT
- Task 0.4: Git safety net ⏳ PENDING
- Task 0.5: API key validation ⏳ PENDING
- Task 0.6: Baseline documentation ⏳ PENDING

Phase 1-10: NOT STARTED

Current action: Resume from Task 0.2
```

---

## 🚀 **Ready to Resume**

Use the prompts above based on your situation. The key is:
1. State what was fixed
2. Tell Cline where to resume
3. Let Cline validate the fix
4. Continue task-by-task execution

That's it! 🎉
