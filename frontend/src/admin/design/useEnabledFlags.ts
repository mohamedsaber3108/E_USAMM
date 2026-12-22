import { useEffect, useState } from 'react';
import { adminApi } from '@/api/admin';

export interface EnabledFlags {
  loaded: boolean;
  /** True only when the server lists the flag and it is on. Unknown or failed lookups mean off. */
  isOn: (key?: string) => boolean;
}

// PROGRAMS_CERT_RULES_ENABLED is a server setting, not a module switch, so the flag list never shows it.
// Its staff API answers 404 while the flag is off, so a successful answer means on (RQ-082).
const CERT_RULES_FLAG = 'PROGRAMS_CERT_RULES_ENABLED';

// E6: DECKS_ENABLED is also a setting. The staff deck list answers 404 while it is off.
const DECKS_FLAG = 'DECKS_ENABLED';
// PROGRAMS_ASSIGNMENTS_ENABLED (WG-1, grader queue) works the same way: the queue answers 404 while it is off.
const ASSIGNMENTS_FLAG = 'PROGRAMS_ASSIGNMENTS_ENABLED';

let certProbe: Promise<string[]> | null = null;
let decksProbe: Promise<string[]> | null = null;
let assignmentsProbe: Promise<string[]> | null = null;

/** Tests only: forget the cached probe answers. */
export function resetCertRulesProbe() {
  certProbe = null;
  decksProbe = null;
  assignmentsProbe = null;
  builderProbe = null;
  rewardsProbe = null;
}

// Partner rewards: PARTNER_REWARDS_ENABLED is a setting too. The staff claims list answers 404 while it is off.
const REWARDS_FLAG = 'PARTNER_REWARDS_ENABLED';
let rewardsProbe: Promise<string[]> | null = null;

// B2: PROGRAM_BUILDER_ENABLED is also a server setting. Its staff API answers 404 while off.
const BUILDER_FLAG = 'PROGRAM_BUILDER_ENABLED';
let builderProbe: Promise<string[]> | null = null;

/** Flag keys the server reports as on (admin feature-flags list). On any error: every flag is off. */
export function useEnabledFlags(enabled = true): EnabledFlags {
  const [on, setOn] = useState<string[]>([]);
  const [loaded, setLoaded] = useState(false);
  useEffect(() => {
    if (!enabled) return;
    let alive = true;
    // Probed once per page session (module cache), not on every admin page load.
    certProbe ??= Promise.resolve()
      .then(() => adminApi.certRulesProbe())
      .then(() => [CERT_RULES_FLAG], () => [] as string[]);
    decksProbe ??= Promise.resolve()
      .then(() => adminApi.decksProbe())
      .then(() => [DECKS_FLAG], () => [] as string[]);
    const certRules = certProbe;
    builderProbe ??= Promise.resolve()
      .then(() => adminApi.builderProbe())
      .then(() => [BUILDER_FLAG], () => [] as string[]);
    const builder = builderProbe;
    assignmentsProbe ??= Promise.resolve()
      .then(() => adminApi.assignmentsProbe())
      .then(() => [ASSIGNMENTS_FLAG], () => [] as string[]);
    const assignments = assignmentsProbe;
    rewardsProbe ??= Promise.resolve()
      .then(() => adminApi.partnerRewardsProbe())
      .then(() => [REWARDS_FLAG], () => [] as string[]);
    const rewards = rewardsProbe;
    const decks = decksProbe;
    Promise.resolve()
      .then(() => adminApi.featureFlags.list())
      .then(async (res) => {
        const extra = [...(await certRules), ...(await decks), ...(await assignments), ...(await builder), ...(await rewards)];
        if (alive) setOn([...res.data.modules.filter((m) => m.enabled).map((m) => m.key.toUpperCase()), ...extra]);
      })
      .catch(() => {
        /* keep every gated item hidden */
      })
      .finally(() => {
        if (alive) setLoaded(true);
      });
    return () => {
      alive = false;
    };
  }, [enabled]);
  return { loaded, isOn: (key) => !key || on.includes(key.toUpperCase()) };
}
