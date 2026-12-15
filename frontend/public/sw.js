/**
 * E-USAM Service Worker
 * Provides offline support and caching for PWA
 * 
 * Caching Strategies:
 * - Static assets (JS, CSS, fonts): Cache-first
 * - Course thumbnails: Stale-while-revalidate
 * - API responses: Network-first with 5s timeout fallback
 */

// The deck rules are optional. If the file fails to load, the deck offline feature is off
// (DeckPolicy is null) and everything else in this worker runs as before.
try {
  importScripts('/sw-deck-policy.js');
} catch (error) {
  console.error('[SW] Deck policy not loaded, deck offline is off:', error);
}
const DeckPolicy = self.DeckOfflinePolicy || null;

const CACHE_VERSION = 'v3';
const STATIC_CACHE = `eusam-static-${CACHE_VERSION}`;
const IMAGE_CACHE = `eusam-images-${CACHE_VERSION}`;
const API_CACHE = `eusam-api-${CACHE_VERSION}`;
const OFFLINE_URL = '/offline.html';

// Static assets to precache on install
const PRECACHE_ASSETS = [
  '/',
  '/offline.html',
  '/manifest.json',
  '/icon-192.png',
  '/icon-512.png',
];

// File extensions for static assets
const STATIC_EXTENSIONS = ['.js', '.css', '.woff', '.woff2', '.ttf', '.eot', '.otf'];

// Image extensions for thumbnail caching
const IMAGE_EXTENSIONS = ['.jpg', '.jpeg', '.png', '.gif', '.webp', '.svg', '.avif'];

// API paths to cache
const API_PATHS = ['/api/courses', '/api/categories', '/api/gamification'];

// Network timeout for API requests (5 seconds)
const API_TIMEOUT = 5000;

/**
 * Check if URL matches static asset patterns
 */
function isStaticAsset(url) {
  const pathname = new URL(url).pathname.toLowerCase();
  return STATIC_EXTENSIONS.some(ext => pathname.endsWith(ext)) ||
         pathname.includes('/assets/') ||
         pathname.includes('/static/');
}

/**
 * Check if URL is a course thumbnail or image
 */
function isCourseImage(url) {
  const urlObj = new URL(url);
  const pathname = urlObj.pathname.toLowerCase();
  
  // Check for image extensions
  const isImage = IMAGE_EXTENSIONS.some(ext => pathname.endsWith(ext));
  
  // Check if it's a thumbnail/media URL
  const isThumbnail = pathname.includes('/thumbnails/') ||
                      pathname.includes('/media/') ||
                      pathname.includes('/course-images/') ||
                      urlObj.hostname.includes('cloudinary') ||
                      urlObj.hostname.includes('imgix') ||
                      urlObj.hostname.includes('cdn');
  
  return isImage || isThumbnail;
}

/**
 * Check if URL is an API request we should cache
 */
function isApiRequest(url) {
  try {
    const pathname = new URL(url).pathname;
    return API_PATHS.some(path => pathname.startsWith(path));
  } catch {
    return false;
  }
}

/**
 * Timeout wrapper for fetch requests
 */
function fetchWithTimeout(request, timeout) {
  return Promise.race([
    fetch(request),
    new Promise((_, reject) => 
      setTimeout(() => reject(new Error('Timeout')), timeout)
    )
  ]);
}

// Install event - precache essential assets
self.addEventListener('install', (event) => {
  console.log('[SW] Installing service worker...');
  
  event.waitUntil(
    Promise.all([
      // Precache static assets
      caches.open(STATIC_CACHE).then((cache) => {
        console.log('[SW] Precaching app shell');
        return cache.addAll(PRECACHE_ASSETS);
      }),
      // Pre-open other caches
      caches.open(IMAGE_CACHE),
      caches.open(API_CACHE),
    ])
      .then(() => {
        console.log('[SW] Skip waiting on install');
        return self.skipWaiting();
      })
      .catch((error) => {
        console.error('[SW] Precache failed:', error);
      })
  );
});

// Activate event - clean up old caches
self.addEventListener('activate', (event) => {
  console.log('[SW] Activating service worker...');
  
  // Older eusam-deck-offline-* versions are not listed, so they are deleted below.
  const currentCaches = [STATIC_CACHE, IMAGE_CACHE, API_CACHE];
  if (DeckPolicy) currentCaches.push(DeckPolicy.DECK_CACHE);
  
  event.waitUntil(
    purgeExpiredDeck()
      .then(() => caches.keys())
      .then((cacheNames) => {
        return Promise.all(
          cacheNames
            .filter((cacheName) => {
              // Delete old versions of our caches
              return cacheName.startsWith('eusam-') && 
                     !currentCaches.includes(cacheName);
            })
            .map((cacheName) => {
              console.log('[SW] Deleting old cache:', cacheName);
              return caches.delete(cacheName);
            })
        );
      })
      .then(() => {
        console.log('[SW] Claiming clients');
        return self.clients.claim();
      })
  );
});

// Fetch event - route requests to appropriate caching strategy
self.addEventListener('fetch', (event) => {
  const { request } = event;
  const url = request.url;

  // Skip non-GET requests
  if (request.method !== 'GET') {
    return;
  }

  // Skip Chrome extension and other non-http(s) requests
  if (!url.startsWith('http')) {
    return;
  }

  const { pathname } = new URL(url);

  // Deck offline bundle: the presenter's own deck is network-first, then the saved copy.
  if (DeckPolicy && DeckPolicy.isDeckPresentPath(pathname)) {
    event.respondWith(handleDeckPresent(request));
    return;
  }
  // Any other API call is never cached here (learner data, tokens, other users' content).
  if (pathname.startsWith('/api/') && !isApiRequest(url)) {
    return;
  }
  if (DeckPolicy && request.mode === 'navigate' && DeckPolicy.isDeckRoute(pathname)) {
    event.respondWith(handleDeckNavigation(request));
    return;
  }

  // Route to appropriate handler based on request type
  if (isApiRequest(url)) {
    // API requests: Network-first with 5s timeout
    event.respondWith(handleApiRequest(request));
  } else if (isStaticAsset(url)) {
    // Static assets: Cache-first
    event.respondWith(handleStaticRequest(request));
  } else if (isCourseImage(url)) {
    // Images: Stale-while-revalidate
    event.respondWith(handleImageRequest(request));
  } else if (request.mode === 'navigate') {
    // Navigation: Network-first with offline fallback
    event.respondWith(handleNavigationRequest(request));
  } else {
    // Other requests: Network with cache fallback
    event.respondWith(handleOtherRequest(request));
  }
});

/**
 * Deck present API: network first. The page itself saves the copy (no headers, no tokens);
 * this only reads it when the network fails. Nothing is written here.
 */
async function handleDeckPresent(request) {
  try {
    return await fetch(request);
  } catch (error) {
    await purgeExpiredDeck();
    const cache = await caches.open(DeckPolicy.DECK_CACHE);
    const saved = await cache.match(new URL(request.url).pathname);
    return saved || new Response(null, { status: 503 });
  }
}

/**
 * Drops the saved deck once its saved-at stamp is older than 7 days (or missing).
 * Never throws: a failure here must not break a request.
 */
async function purgeExpiredDeck() {
  if (!DeckPolicy) return;
  try {
    const names = (await caches.keys()).filter((n) => n.startsWith(DeckPolicy.DECK_CACHE_PREFIX));
    for (const name of names) {
      const cache = await caches.open(name);
      const keys = await cache.keys();
      const present = [];
      for (const k of keys) {
        if (DeckPolicy.isDeckPresentPath(new URL(k.url).pathname)) present.push(k);
      }
      let fresh = false;
      for (const k of present) {
        const res = await cache.match(k);
        if (res && !DeckPolicy.isExpired(res.headers.get(DeckPolicy.SAVED_AT_HEADER))) fresh = true;
      }
      if (!fresh) await caches.delete(name);
    }
  } catch (error) {
    console.error('[SW] Deck expiry check failed:', error);
  }
}

/** A saved deck's image or asset, read only when the network failed. */
async function matchDeckAsset(request) {
  if (!DeckPolicy || !DeckPolicy.isAllowedDeckAsset(request.url, self.location.origin)) return undefined;
  await purgeExpiredDeck();
  const cache = await caches.open(DeckPolicy.DECK_CACHE);
  return cache.match(request);
}

/** Deck page route: network first, then the app shell, only when a deck is saved. */
async function handleDeckNavigation(request) {
  try {
    return await fetch(request);
  } catch (error) {
    await purgeExpiredDeck();
    const saved = await caches.open(DeckPolicy.DECK_CACHE).then((c) => c.keys());
    const shell = saved.length ? await caches.match('/') : null;
    return shell || (await caches.match(OFFLINE_URL)) || new Response('Offline', { status: 503 });
  }
}

/**
 * Handle API requests - Network-first with 5s timeout fallback to cache
 */
async function handleApiRequest(request) {
  const cache = await caches.open(API_CACHE);
  
  try {
    // Try network with timeout
    const networkResponse = await fetchWithTimeout(request, API_TIMEOUT);
    
    if (networkResponse.ok) {
      // Cache successful response
      cache.put(request, networkResponse.clone());
      return networkResponse;
    }
    
    // If not ok, try cache
    const cachedResponse = await cache.match(request);
    if (cachedResponse) {
      return cachedResponse;
    }
    
    return networkResponse;
  } catch (error) {
    console.log('[SW] API request failed or timed out, trying cache:', request.url);
    
    // Network failed or timed out - try cache
    const cachedResponse = await cache.match(request);
    if (cachedResponse) {
      return cachedResponse;
    }
    
    // Return offline response
    return new Response(
      JSON.stringify({ 
        error: 'offline', 
        message: 'You are offline and no cached data is available' 
      }),
      { 
        status: 503,
        headers: { 'Content-Type': 'application/json' }
      }
    );
  }
}

/**
 * Handle static asset requests - Network-first (ensures fresh code after deployments)
 */
async function handleStaticRequest(request) {
  const cache = await caches.open(STATIC_CACHE);

  // Always try network first to get latest code
  try {
    const networkResponse = await fetch(request);

    if (networkResponse.ok) {
      // Cache for offline use
      cache.put(request, networkResponse.clone());
    }

    return networkResponse;
  } catch (error) {
    // Network failed - fall back to cache
    const cachedResponse = await cache.match(request);
    if (cachedResponse) {
      return cachedResponse;
    }
    const deckCopy = await matchDeckAsset(request);
    if (deckCopy) return deckCopy;
    console.error('[SW] Static asset fetch failed:', request.url);
    return new Response(null, { status: 503 });
  }
}

/**
 * Handle image requests - Stale-while-revalidate
 * Returns cached version immediately, updates cache in background
 */
async function handleImageRequest(request) {
  const cache = await caches.open(IMAGE_CACHE);
  
  // Check cache first
  const cachedResponse = await cache.match(request);
  
  // Start network fetch in background (don't await)
  const networkFetch = fetch(request)
    .then((response) => {
      if (response.ok) {
        cache.put(request, response.clone());
      }
      return response;
    })
    .catch(() => null);
  
  // Return cached version immediately if available
  if (cachedResponse) {
    return cachedResponse;
  }
  
  // No cache - wait for network
  const networkResponse = await networkFetch;
  
  if (networkResponse) {
    return networkResponse;
  }
  
  // Network failed and no cache - try the saved deck, then give an error
  const deckCopy = await matchDeckAsset(request);
  if (deckCopy) return deckCopy;
  return new Response(null, { status: 503 });
}

/**
 * Handle navigation requests - Network-first with offline page fallback
 */
async function handleNavigationRequest(request) {
  try {
    const networkResponse = await fetch(request);
    return networkResponse;
  } catch (error) {
    console.log('[SW] Navigation request failed, showing offline page');
    const cachedResponse = await caches.match(OFFLINE_URL);
    return cachedResponse || new Response('Offline', { status: 503 });
  }
}

/**
 * Handle other requests - Network with cache fallback
 */
async function handleOtherRequest(request) {
  const cache = await caches.open(STATIC_CACHE);
  
  try {
    const networkResponse = await fetch(request);
    
    if (networkResponse.ok && request.url.startsWith(self.location.origin)) {
      cache.put(request, networkResponse.clone());
    }
    
    return networkResponse;
  } catch (error) {
    // Try cache
    const cachedResponse = await cache.match(request);
    if (cachedResponse) {
      return cachedResponse;
    }
    
    // Check if HTML request
    if (request.headers.get('accept')?.includes('text/html')) {
      return caches.match(OFFLINE_URL);
    }
    
    return new Response(null, { status: 503 });
  }
}

// Handle push notifications
self.addEventListener('push', (event) => {
  const data = event.data?.json() || {};
  
  const options = {
    body: data.body || 'New notification from E-USAM',
    icon: '/icon-192.png',
    badge: '/icon-192.png',
    vibrate: [100, 50, 100],
    data: {
      url: data.url || '/',
    },
    actions: [
      { action: 'open', title: 'Open' },
      { action: 'close', title: 'Close' },
    ],
  };

  event.waitUntil(
    self.registration.showNotification(data.title || 'E-USAM', options)
  );
});

// Handle notification click
self.addEventListener('notificationclick', (event) => {
  event.notification.close();

  if (event.action === 'close') {
    return;
  }

  const url = event.notification.data?.url || '/';
  
  event.waitUntil(
    clients.matchAll({ type: 'window', includeUncontrolled: true })
      .then((clientList) => {
        // Focus existing window if available
        for (const client of clientList) {
          if (client.url.includes(self.location.origin) && 'focus' in client) {
            return client.focus();
          }
        }
        // Open new window if no existing window
        if (clients.openWindow) {
          return clients.openWindow(url);
        }
      })
  );
});

// Background sync for offline actions
self.addEventListener('sync', (event) => {
  if (event.tag === 'sync-progress') {
    event.waitUntil(syncProgress());
  }
});

async function syncProgress() {
  // Get pending progress from IndexedDB and sync
  console.log('[SW] Syncing offline progress...');
  // Implementation would sync with backend when online
}

// Message handling for communication with main app
self.addEventListener('message', (event) => {
  if (event.data === 'skipWaiting') {
    self.skipWaiting();
  }
  
  if (event.data.type === 'CACHE_URLS') {
    const targetCache = event.data.cacheType === 'image' ? IMAGE_CACHE : STATIC_CACHE;
    event.waitUntil(
      caches.open(targetCache)
        .then((cache) => cache.addAll(event.data.urls))
    );
  }
  
  // Clear all caches
  if (event.data.type === 'CLEAR_CACHES') {
    event.waitUntil(
      caches.keys().then((cacheNames) => {
        return Promise.all(
          cacheNames.map((cacheName) => caches.delete(cacheName))
        );
      })
    );
  }
});