#!/bin/bash
# Run this on SERVER to verify what's actually deployed

echo "🔍 CHECKING SERVER DEPLOYMENT"
echo "========================================"
echo ""

cd ~/.openclaw/workspace-architect/E-USAM

echo "1️⃣ Current Git Commit:"
git log --oneline -1
echo ""

echo "2️⃣ Is PlatformCharacter.tsx present?"
if [ -f "frontend/src/components/PlatformCharacter.tsx" ]; then
    echo "✅ YES - File exists"
    wc -l frontend/src/components/PlatformCharacter.tsx
else
    echo "❌ NO - File missing!"
fi
echo ""

echo "3️⃣ Is it imported in App.tsx?"
grep -n "PlatformCharacter" frontend/src/App.tsx
echo ""

echo "4️⃣ Production bundle info:"
ls -lh /var/www/eusam/assets/index-*.js
echo ""

echo "5️⃣ Does bundle contain character code?"
grep -c "platform:character" /var/www/eusam/assets/index-*.js
echo "^ Should be 5+ matches"
echo ""

echo "6️⃣ Does bundle contain FAQ scenarios?"
grep -c "Welcome to E-USAM" /var/www/eusam/assets/index-*.js
echo "^ Should be 1+ match"
echo ""

echo "7️⃣ Check index.html:"
cat /var/www/eusam/index.html | grep "index-"
echo ""

echo "========================================"
echo "✅ If all checks pass, code IS deployed!"
echo "❌ If checks fail, need to rebuild"
