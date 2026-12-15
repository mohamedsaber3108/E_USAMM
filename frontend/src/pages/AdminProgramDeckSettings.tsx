import { useEffect, useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Link, useParams } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import SEO from '@/components/SEO';
import { pageDir } from '@/lib/pageDir';
import { programDeckSettingsApi, type ProgramDeckSettings } from '@/api/programDeckSettings';
import e1En from '@/i18n/modules/e1.en.json';
import e1Ar from '@/i18n/modules/e1.ar.json';

// E1 (P21-A1-T4). The server decides access: 403 without programs.program.configure, 404 while DECKS_ENABLED is off.
// shortcut: strings come straight from the e1 side files because the side-file loader (AR2) is not merged; switch to t('e1.*') then.

const httpStatus = (e: unknown) => (e as { response?: { status?: number } } | null)?.response?.status;
const field = 'rounded-md border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-900 px-3 py-2 text-sm';
const primary = 'px-3 py-1.5 text-sm rounded-md bg-teal-700 text-white hover:bg-teal-800 disabled:opacity-50';

type Num = 'lectures_count' | 'lecture_minutes' | 'cards_per_lecture';
const NUMBERS: [Num, keyof typeof e1En.e1][] = [
  ['lectures_count', 'lecturesCount'],
  ['lecture_minutes', 'lectureMinutes'],
  ['cards_per_lecture', 'cardsPerLecture'],
];

export default function AdminProgramDeckSettings() {
  const { i18n } = useTranslation();
  const s = ({ ar: e1Ar, en: e1En }[i18n.language as 'ar' | 'en'] ?? e1En).e1;
  const programId = Number(useParams().id);
  const qc = useQueryClient();
  const [draft, setDraft] = useState<ProgramDeckSettings | null>(null);
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');

  const q = useQuery({
    queryKey: ['program-deck-settings', programId],
    queryFn: async () => (await programDeckSettingsApi.get(programId)).data,
    enabled: Number.isInteger(programId) && programId > 0,
    retry: false,
  });
  useEffect(() => { if (q.data) setDraft(q.data); }, [q.data]);

  const save = useMutation({
    mutationFn: () => programDeckSettingsApi.save(programId, draft!),
    onSuccess: () => {
      setError('');
      setMessage(s.saved);
      qc.invalidateQueries({ queryKey: ['program-deck-settings', programId] });
    },
    onError: () => { setMessage(''); setError(s.saveError); },
  });

  const st = httpStatus(q.error);
  const toggleLang = (code: string, on: boolean) => {
    if (!draft) return;
    const next = on ? [...draft.languages, code] : draft.languages.filter((l) => l !== code);
    setDraft({ ...draft, languages: Array.from(new Set(next)) });
  };

  return (
    <div className="container mx-auto px-4 py-8" dir={pageDir(i18n.language)} data-testid="e1-page">
      <SEO title={s.title} description={s.title} url={`/admin/programs/${programId}/deck-settings`} />
      <div className="flex flex-wrap items-center justify-between gap-2 mb-2">
        <h1 className="text-2xl font-bold">{s.title}</h1>
        <Link to="/admin/programs" className="text-teal-700 underline">{s.back}</Link>
      </div>
      <p className="text-sm mb-4">{s.hint}</p>

      {q.isLoading ? (
        <p>{s.loading}</p>
      ) : st === 404 ? (
        <p data-testid="e1-off">{s.notOn}</p>
      ) : st === 403 ? (
        <p data-testid="e1-denied">{s.noAccess}</p>
      ) : q.error ? (
        <p role="alert" className="text-red-600">{s.loadError}</p>
      ) : draft && (
        <form className="space-y-4 max-w-md" onSubmit={(e) => { e.preventDefault(); save.mutate(); }}>
          {NUMBERS.map(([k, key]) => (
            <div key={k}>
              <label htmlFor={`e1-${k}`} className="block text-sm font-medium mb-1">{s[key]}</label>
              <input id={`e1-${k}`} dir="ltr" inputMode="numeric" className={`${field} w-28`} value={draft[k]}
                onChange={(e) => setDraft({ ...draft, [k]: Number(e.target.value.replace(/\D/g, '')) || 0 })} />
            </div>
          ))}
          <div>
            <label htmlFor="e1-density" className="block text-sm font-medium mb-1">{s.density}</label>
            <select id="e1-density" className={field} value={draft.density}
              onChange={(e) => setDraft({ ...draft, density: e.target.value as ProgramDeckSettings['density'] })}>
              {(['light', 'standard', 'dense'] as const).map((v) => <option key={v} value={v}>{s[v]}</option>)}
            </select>
          </div>
          <div>
            <label htmlFor="e1-interaction" className="block text-sm font-medium mb-1">{s.interactionLevel}</label>
            <select id="e1-interaction" className={field} value={draft.interaction_level}
              onChange={(e) => setDraft({ ...draft, interaction_level: e.target.value as ProgramDeckSettings['interaction_level'] })}>
              {(['low', 'medium', 'high'] as const).map((v) => <option key={v} value={v}>{s[v]}</option>)}
            </select>
          </div>
          <fieldset>
            <legend className="block text-sm font-medium mb-1">{s.languages}</legend>
            {([['en', 'english'], ['ar', 'arabic']] as const).map(([code, key]) => (
              <label key={code} className="flex items-center gap-2 text-sm">
                <input type="checkbox" checked={draft.languages.includes(code)} onChange={(e) => toggleLang(code, e.target.checked)} />
                {s[key]}
              </label>
            ))}
          </fieldset>
          {message && <p role="status" className="text-sm text-green-700 dark:text-green-300" data-testid="e1-message">{message}</p>}
          {error && <p role="alert" className="text-sm text-red-600" data-testid="e1-error">{error}</p>}
          <button type="submit" className={primary} disabled={save.isPending} data-testid="e1-save">{s.save}</button>
        </form>
      )}
    </div>
  );
}
