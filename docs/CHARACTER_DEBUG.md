# Character Not Appearing - Debug Steps

## Run These in Browser Console (F12)

Go to https://edu.usamif.com and run each command:

### Step 1: Check if localStorage is blocking it
```javascript
// Check what's stored
console.log('Dismissed:', localStorage.getItem('platform_character_dismissed'));

// Clear it completely
localStorage.clear();

// Reload
location.reload();
```

### Step 2: Check if component exists
```javascript
// After page loads, check if character component is in DOM
document.querySelector('[class*="platform"]');
document.querySelector('[class*="character"]');

// Check for any fixed bottom-right elements
document.querySelectorAll('.fixed');
```

### Step 3: Force trigger the character
```javascript
// Try to force it to show
window.dispatchEvent(new CustomEvent('platform:character', {
  detail: { type: 'landing_welcome' }
}));

// Wait 2 seconds, then check
setTimeout(() => {
  console.log('Character should be visible now');
}, 2000);
```

### Step 4: Check for React errors
```javascript
// Check console for errors
console.log('Any errors? Check above in console');
```

### Step 5: Check if event listener is registered
```javascript
// This should trigger character if it's listening
window.dispatchEvent(new CustomEvent('platform:character', {
  detail: { 
    type: 'course_completed', 
    data: { title: 'Test Course' } 
  }
}));
```

## If Nothing Works - Component Might Have a Bug

The character might be rendering but invisible. Check:

1. **Open DevTools (F12)**
2. **Elements tab**
3. **Press Ctrl+F** to search
4. **Search for:** `platform`
5. **Search for:** `character`
6. **Search for:** `fixed bottom`

If you find elements but they're not visible, there might be a CSS issue.

## Alternative: Check Network Tab

1. **Open DevTools (F12)**
2. **Network tab**
3. **Refresh page (Ctrl+R)**
4. **Find:** `index-DPXAfaFn.js`
5. **Click on it**
6. **Search (Ctrl+F):** `platform:character`
7. **Should find:** Multiple matches (proves code is loaded)

If code is loaded but not executing, there's a JavaScript error.
