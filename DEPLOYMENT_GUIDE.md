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
sudo cp -r dist/* /var/www/eusam/
sudo systemctl reload nginx
```

### Verify
- Test https://edu.usamif.com
- Clear browser cache (Ctrl+Shift+R)
- Check platform character appears
- Verify AI Coach has animations
- Test bundles in My Learning
