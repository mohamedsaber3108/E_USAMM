# E-USAM Platform - Deployment Guide

See IMPLEMENTATION_SUMMARY.md for detailed deployment instructions.

## Quick Deployment Steps

### Backend
```bash
cd backend
python manage.py migrate
sudo systemctl restart eusam-backend
```

### Frontend
```bash
cd frontend
npm run build
sudo cp -rf dist/* /var/www/eusam/
sudo systemctl reload nginx

# IMPORTANT: Users must clear browser cache after deployment
# Press Ctrl+Shift+R (Windows/Linux) or Cmd+Shift+R (Mac)
# Or: DevTools (F12) → Application → Service Workers → Unregister → Clear site data
```

### Verify
- Test https://edu.usamif.com
- Clear browser cache (Ctrl+Shift+R)
- Check platform character appears
- Verify AI Coach has animations
- Test bundles in My Learning
