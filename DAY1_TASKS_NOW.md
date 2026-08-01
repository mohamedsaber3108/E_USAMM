# 📅 DAY 1 TASKS - EXECUTE NOW

**Date:** August 1, 2026  
**Time Required:** 2 hours  
**Goal:** Complete setup and run test translation

---

## ✅ TASK 1: GET ANTHROPIC API KEY [15 minutes]

### Step 1.1: Sign up or log in
1. Go to https://console.anthropic.com/
2. Sign up with email or continue with Google/GitHub
3. Verify your email if needed

### Step 1.2: Add payment method
1. Click "Settings" → "Billing"
2. Add credit card
3. Add $50-100 initial credits (you can add more later)
4. **Note:** Translation will cost $2-4K total, but start small for testing

### Step 1.3: Create API key
1. Go to "API Keys" section
2. Click "Create Key"
3. Name it: "E-USAM Translation"
4. Copy the key (starts with `sk-ant-api...`)
5. **IMPORTANT:** Save it securely - you can't see it again!

### Step 1.4: Set environment variable

**Windows (PowerShell):**
```powershell
# Temporary (current session only)
$env:ANTHROPIC_API_KEY = "sk-ant-your-key-here"

# Permanent (system-wide)
[System.Environment]::SetEnvironmentVariable("ANTHROPIC_API_KEY", "sk-ant-your-key-here", "User")

# Verify
echo $env:ANTHROPIC_API_KEY
```

**Windows (Command Prompt):**
```cmd
setx ANTHROPIC_API_KEY "sk-ant-your-key-here"
# Restart terminal after this
```

**Mac/Linux:**
```bash
# Add to ~/.bashrc or ~/.zshrc
echo 'export ANTHROPIC_API_KEY="sk-ant-your-key-here"' >> ~/.bashrc
source ~/.bashrc

# Verify
echo $ANTHROPIC_API_KEY
```

---

## ✅ TASK 2: INSTALL ANTHROPIC PACKAGE [5 minutes]

```bash
# Navigate to backend
cd m:/E-USAM/backend

# Activate virtual environment
.venv/Scripts/activate  # Windows
# source .venv/bin/activate  # Mac/Linux

# Install anthropic package
pip install anthropic

# Verify installation
python -c "import anthropic; print(anthropic.__version__)"
```

Expected output: `0.40.0` or similar

---

## ✅ TASK 3: RUN TEST SCRIPT [5 minutes]

```bash
# Still in backend directory with venv activated
python scripts/test_translation.py
```

**Expected output:**
```
🔍 E-USAM Translation Test
==================================================

✓ Step 1: Checking Anthropic API key...
✅ API key found: sk-ant-api03-...

✓ Step 2: Checking anthropic package...
✅ anthropic package installed (version 0.40.0)

✓ Step 3: Testing API connection...
✅ API connection successful!
   Test translation: 'Hello, World!' → 'مرحباً بالعالم!'

✓ Step 4: Checking course files...
✅ Found 50 course files

✓ Step 5: Checking main translation script...
✅ Translation script found at: ...

==================================================
🎉 ALL CHECKS PASSED!

You're ready to translate. Next steps:

1. Test on one course (5 minutes):
   python scripts/translate_courses_to_arabic.py --file seed_c26.py

2. If quality looks good, translate all 50 courses:
   python scripts/translate_courses_to_arabic.py --all --execute

⚠️  WARNING: Step 2 will cost $2-4K in API credits
    Only run after approval!
```

**If you see errors:**
- API key not found: Go back to Task 1.4
- Package not installed: Go back to Task 2
- API connection failed: Check your API key and internet connection

---

## ✅ TASK 4: TEST TRANSLATION ON ONE COURSE [30 minutes]

### Step 4.1: Translate one course
```bash
python scripts/translate_courses_to_arabic.py --file seed_c26.py
```

**What happens:**
- Script loads "REST API Design Best Practices" course
- Translates course metadata (title, description, learning outcomes)
- Translates all 10 cards (titles, content, details)
- Saves to: `api/courses/management/commands/seed_c26_translated.json`
- Takes ~5 minutes
- Costs ~$2-4 in API credits

**Expected output:**
```
🌍 E-USAM Arabic Translation Script
==================================================

Processing: seed_c26.py
Course: REST API Design Best Practices

  Translating course metadata...
    ✓ title_ar: أفضل ممارسات تصميم REST API
    ✓ subtitle_ar: ابنِ واجهات برمجية يحبها المطورون
    ✓ description_ar: ...
    ✓ learning_outcomes_ar (5 items)

  Translating cards...
    Card 1/10: k1 (knowledge)
      ✓ title_ar
      ✓ content_ar
      ✓ details_ar (explanation, example, whyItMatters)
    
    Card 2/10: k2 (knowledge)
      ✓ title_ar
      ✓ content_ar
      ✓ details_ar
    
    [... continues for all 10 cards ...]

✅ Translation complete!
   Saved to: api/courses/management/commands/seed_c26_translated.json
   Cost: ~$2.50
   Time: 4min 32sec
```

### Step 4.2: Review translation quality
```bash
# Open the translated file
code api/courses/management/commands/seed_c26_translated.json

# Or view in terminal
cat api/courses/management/commands/seed_c26_translated.json | head -100
```

**What to check:**
1. ✅ Arabic text displays correctly (not garbled)
2. ✅ Technical terms preserved (REST, API, HTTP, GET, POST, etc.)
3. ✅ Professional educational tone
4. ✅ Natural Arabic (not machine-translated feel)
5. ✅ Structure matches original (all fields present)

**Example of good translation:**
```json
{
  "course": {
    "title": "REST API Design Best Practices",
    "title_ar": "أفضل ممارسات تصميم REST API",
    "subtitle": "Build APIs Developers Actually Love to Use",
    "subtitle_ar": "ابنِ واجهات برمجية يحبها المطورون فعلاً",
    "description": "A well-designed API is a joy to use...",
    "description_ar": "واجهة برمجية مصممة بشكل جيد هي متعة في الاستخدام..."
  }
}
```

### Step 4.3: Share with stakeholders
1. Take screenshots of a few cards (English vs Arabic)
2. Share with team for feedback
3. If anyone speaks Arabic, have them review quality
4. Get approval to proceed with all 50 courses

---

## ✅ TASK 5: POST ARABIC REVIEWER JOB [30 minutes]

### Step 5.1: Prepare job posting

**Platform options:**
1. **Upwork** (https://www.upwork.com/) - Best for professional freelancers
2. **Fiverr** (https://www.fiverr.com/) - Quick turnaround
3. **LinkedIn** (https://www.linkedin.com/jobs/) - Professional network
4. **Arabic platforms:**
   - Bahr (https://bahr.com/) - Gulf region
   - Mostaql (https://mostaql.com/) - MENA region
   - Khamsat (https://khamsat.com/) - Micro-services

### Step 5.2: Job posting template

**Title:** Native Arabic Speaker - AI-Translated E-Learning Content Review

**Description:**
```
🎓 E-Learning Content Review - Arabic Translation

We have 50 professional courses (648+ cards, ~107,000 words) that have been translated from English to Arabic using AI (Claude).

Your role: Review and refine the translations to ensure they sound natural and professional to native Arabic speakers.

📋 Scope:
- 50 courses on technology, business, and soft skills
- Content already translated by AI
- You will review, fix terminology, improve flow
- Focus: natural Arabic (not machine-translated feel)
- Technical education domain

✅ Requirements:
- Native Arabic speaker (Egypt, Gulf, or Levant)
- Strong English proficiency (to compare with originals)
- Experience in educational content (preferred)
- Attention to detail
- Available to start immediately

⏰ Timeline:
- Start: August 4, 2026
- End: August 8, 2026
- 5 days total (40 hours)

💰 Budget: $800-1,200 ($20-30/hour)

📦 Deliverables:
- Reviewed and refined Arabic translations
- List of terminology choices (for consistency)
- Quality report with any issues found

To apply:
1. Share 2-3 samples of content you've reviewed/translated
2. Your hourly rate
3. Confirm availability August 4-8
4. One paragraph on your approach to this work

Bonus: If you have experience with technical/educational content, mention it!
```

### Step 5.3: Post the job
1. Choose platform (Upwork recommended)
2. Post the job with above description
3. Set budget: $800-1,200
4. Mark as "urgent" if available
5. Review applications as they come in
6. Shortlist 2-3 candidates
7. Interview briefly (15 min call)
8. Hire by end of Day 3 (need them ready for Day 4)

---

## ✅ TASK 6: DECISION POINT [15 minutes]

### Review and decide:

**Question 1: Is the translation quality acceptable?**
- [ ] Yes - natural Arabic, professional tone, good terminology
- [ ] No - needs improvement (adjust prompts in script)
- [ ] Unsure - need native speaker to review

**Question 2: Approve $2-4K budget for full translation?**
- [ ] Yes - proceed with all 50 courses
- [ ] No - translate only top 20-30 courses first
- [ ] Hold - need more budget approval

**Question 3: Timeline realistic?**
- [ ] Yes - can complete in 2 weeks
- [ ] No - need 3-4 weeks
- [ ] Adjust - launch with partial content first

### Next steps based on decisions:

**If ALL YES:**
- ✅ Ready for Days 2-3: Run full translation
- ✅ Confirm Arabic reviewer will be ready for Day 4
- ✅ Prepare staging environment for Week 2

**If PARTIAL YES:**
- ⚠️ Adjust plan (translate top courses only)
- ⚠️ Revise timeline (add 1-2 weeks)
- ⚠️ Get additional approvals needed

**If ANY NO:**
- 🛑 Pause and resolve blocker
- 🛑 Re-evaluate approach (professional translation?)
- 🛑 Consider English-only launch

---

## 📊 DAY 1 CHECKLIST

- [ ] ✅ Task 1: Got Anthropic API key (15 min)
- [ ] ✅ Task 2: Installed anthropic package (5 min)
- [ ] ✅ Task 3: Ran test script successfully (5 min)
- [ ] ✅ Task 4: Translated one course and reviewed (30 min)
- [ ] ✅ Task 5: Posted Arabic reviewer job (30 min)
- [ ] ✅ Task 6: Made decisions and got approvals (15 min)

**Total time: ~2 hours**

---

## 🚨 TROUBLESHOOTING

### Error: "ANTHROPIC_API_KEY not found"
**Solution:** 
1. Check you set the environment variable
2. Restart your terminal
3. Verify: `echo $ANTHROPIC_API_KEY` (Mac/Linux) or `echo %ANTHROPIC_API_KEY%` (Windows)

### Error: "No module named 'anthropic'"
**Solution:**
1. Activate virtual environment first
2. Run `pip install anthropic`
3. Verify: `pip list | grep anthropic`

### Error: "API connection failed"
**Solution:**
1. Check internet connection
2. Verify API key is correct (starts with `sk-ant-`)
3. Check API key has credits in Anthropic console
4. Try again in a few minutes (could be temporary issue)

### Error: "Permission denied" when running script
**Solution:**
1. Make script executable: `chmod +x scripts/test_translation.py`
2. Or run with python explicitly: `python scripts/test_translation.py`

### Translation looks garbled
**Solution:**
1. Check your terminal supports UTF-8
2. View in VS Code or browser instead
3. Use `cat` with proper encoding: `cat -v file.json`

---

## 📞 NEED HELP?

1. **Technical issues:** Check `scripts/translate_courses_to_arabic.py` code
2. **API errors:** Visit https://console.anthropic.com/docs
3. **Quality concerns:** Share samples with native Arabic speaker
4. **Budget questions:** Review cost breakdown in START_HERE_2WEEK_LAUNCH.md

---

## 🎉 AFTER DAY 1

If all tasks complete successfully, you're ready for **Day 2-3: Full Translation**.

Tomorrow (or when approved):
```bash
# This runs the full translation (all 50 courses)
# Cost: $2-4K, Time: 2-3 hours
python scripts/translate_courses_to_arabic.py --all --execute
```

**DO NOT run this until:**
1. ✅ Test translation quality approved
2. ✅ Budget approved ($2-4K)
3. ✅ Arabic reviewer hired (will start Day 4)
4. ✅ Stakeholders signed off

---

**Status:** Ready to execute ✅  
**Next:** Run Task 1 and work through checklist
