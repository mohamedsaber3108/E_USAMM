# ⚡ v2.0 Quick Deployment Reference

**5-Minute Guide** | **Last Updated**: 2026-07-24

---

## 🎯 One-Line Deploy

```bash
cd ~/.openclaw/workspace-architect/E-USAM && bash SERVER_DEPLOY_V2.0.sh
```

That's it! The script handles everything.

---

## 📋 Manual Steps (If Needed)

### 1. Pull & Verify
```bash
cd ~/.openclaw/workspace-architect/E-USAM
git pull origin main
git log --oneline -3
# Should show: 661dd79, 5718627, 8ce20ae
```

### 2. Deploy Phase 2 + 3
```bash
cd backend
source .venv/bin/activate
python enhance_ai_configs.py  # Phase 2
python manage.py seed_diverse_types  # Phase 3
```

### 3. Verify & Restart
```bash
# Quick check
python manage.py shell -c "from api.simulations.models import SimulationTemplate; print(f'Total: {SimulationTemplate.objects.filter(is_active=True).count()}')"
# Should output: Total: 152

# Restart
cd ..
pm2 restart all
```

---

## ✅ Success Criteria

Deploy is **successful** when:
- ✅ Total simulations = 152
- ✅ New types visible (debug, mission, case, build)
- ✅ No errors in `pm2 logs`
- ✅ UI loads at https://edu.usamif.com/simulations

---

## 🧪 Quick Tests

1. **Browse simulations**: https://edu.usamif.com/simulations
2. **Check new types**: Filter by Programming → See "Debug Challenge" badge
3. **Test AI feedback**: Start any sim → Make decision → Check feedback quality
4. **Switch to Arabic**: Toggle language → Verify translations

---

## 🆘 Troubleshooting

### Problem: "Total simulations = 140"
**Fix**: Run `python manage.py seed_diverse_types` again

### Problem: PM2 won't restart
**Fix**: 
```bash
pm2 stop all
pm2 start all
```

### Problem: UI not loading
**Fix**: Check `pm2 logs` for backend errors

### Problem: New simulations not visible
**Fix**: Clear browser cache + hard refresh (Ctrl+Shift+R)

---

## 📊 What v2.0 Adds

- **+12 simulations** (diverse types)
- **Enhanced AI** (domain-specific rubrics)
- **Quality validated** (88-95/100 scores)
- **Arabic audited** (improvements prioritized)
- **Type diversity** (40% non-scenario)

---

## 📚 Full Documentation

- **Automated Script**: `SERVER_DEPLOY_V2.0.sh`
- **Detailed Guide**: `V2.0_DEPLOYMENT_GUIDE.md` (500 lines)
- **Complete Summary**: `V2.0_COMPLETE_SUMMARY.md` (650 lines)
- **Phase Reports**: 9 validation/quality/analysis reports

---

## 🚀 Deploy Now!

```bash
# SSH to server
ssh user@your-server.com

# Navigate and deploy
cd ~/.openclaw/workspace-architect/E-USAM
bash SERVER_DEPLOY_V2.0.sh

# Wait 5-10 minutes
# Test UI
# Done! 🎉
```

---

**Deployment Time**: 5-10 minutes  
**Risk Level**: Low  
**Rollback**: Available (see V2.0_DEPLOYMENT_GUIDE.md)

---

*Quick reference for v2.0 deployment*  
*For details, see V2.0_DEPLOYMENT_GUIDE.md*
