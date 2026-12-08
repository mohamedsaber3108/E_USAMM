import { useEffect } from 'react';
import client from '@/api/client';

export const HEARTBEAT_MS = 60_000;

/**
 * P20-A1: tell the server the learner is here, once a minute, only while the
 * tab is visible and the user is signed in. The server answers 404 while
 * OPS_LIVE_TRACKING_ENABLED is off; the hook then stops for good, so with the
 * flag off it sends one request per page load. No body, errors are ignored.
 */
export function useHeartbeat(active: boolean) {
  useEffect(() => {
    if (!active) return;
    let stopped = false;
    let id: ReturnType<typeof setInterval> | undefined;

    const beat = async () => {
      if (stopped || document.visibilityState !== 'visible') return;
      try {
        await client.post('/analytics/heartbeat/');
      } catch (err) {
        if ((err as { response?: { status?: number } })?.response?.status === 404) {
          stopped = true;
          if (id) clearInterval(id);
        }
      }
    };

    const onVisible = () => {
      if (document.visibilityState === 'visible') void beat();
    };

    void beat();
    id = setInterval(() => void beat(), HEARTBEAT_MS);
    document.addEventListener('visibilitychange', onVisible);
    return () => {
      stopped = true;
      if (id) clearInterval(id);
      document.removeEventListener('visibilitychange', onVisible);
    };
  }, [active]);
}
