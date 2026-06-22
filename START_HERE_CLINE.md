# 🚀 START HERE - CLINE QUICK START

## Step 1: Read Your Checkpoint (2 mins)

```bash
cd m:/E-USAM
cat .progress/CURRENT_TASK.json
```

This tells you where you left off.

---

## Step 2: Read Your Instructions (5 mins)

```bash
cat CLINE_SMART_EXECUTION.md
```

This has ALL tasks with complete code examples.

---

## Step 3: Do ONE Task (15-60 mins)

Pick the "next_task" from checkpoint file.

Follow the instructions EXACTLY in CLINE_SMART_EXECUTION.md

---

## Step 4: Test Your Work (5 mins)

**Backend changes?**
```bash
cd backend
python manage.py check
python manage.py shell
# test your code
```

**Frontend changes?**
```bash
cd frontend
npm run build
```

---

## Step 5: Update Checkpoint (1 min)

```bash
python update_checkpoint.py "Task X completed" "Next task name" 30
```

Or manually edit `.progress/CURRENT_TASK.json`

---

## Step 6: Report & Move On

Say: "✅ Task X complete. Moving to Task Y."

Then repeat from Step 3.

---

## ⚠️ RULES

1. **ONE task at a time** - Never multitask
2. **Always test** - Don't skip testing
3. **Update checkpoint** - After EVERY task
4. **Small changes** - 100 lines max, then test
5. **Read checkpoint first** - When chat resets

---

## 🆘 If Lost

1. Read checkpoint file
2. Check what's completed in MASTER_CHECKLIST.md
3. Verify by testing (run server, check files)
4. Resume from next uncompleted task

---

## 📍 Current Status

**What's Done:**
- ✅ Frontend build fixed
- ✅ Gmail email service
- ✅ 10 ViewSets fixed
- ✅ NotificationService integrated

**Next 3 Tasks:**
1. Complete GamificationService (5 methods) - 30 mins
2. Integrate gamification into cards - 20 mins
3. Add rate limiting - 15 mins

**Start with:** Task 1 in CLINE_SMART_EXECUTION.md

---

## 🎯 Quick Command Reference

```bash
# Check Django errors
cd backend && python manage.py check

# Test Python import
cd backend && python manage.py shell
>>> from services.gamification_service import GamificationService
>>> gs = GamificationService()

# Build frontend
cd frontend && npm run build

# Update checkpoint
python update_checkpoint.py "task done" "next task" 30

# View current task
cat .progress/CURRENT_TASK.json

# View master checklist
cat .progress/MASTER_CHECKLIST.md
```

---

**GO TO:** `CLINE_SMART_EXECUTION.md` → Task 1
