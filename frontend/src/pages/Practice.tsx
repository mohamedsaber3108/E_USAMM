import { useState, lazy, Suspense } from 'react';
import { useQuery, useMutation } from '@tanstack/react-query';
import { useTranslation } from 'react-i18next';
import { motion } from 'framer-motion';
import { Dumbbell, Search, Sparkles, Trophy, CheckCircle2, RotateCcw, X } from 'lucide-react';
import {
  practiceApi,
  drillApi,
  type PracticeProblemListItem,
  type PracticeProblemDetail,
  type PracticeAttempt,
  type PracticeDifficulty,
  type PracticeProblemType,
} from '@/api';
import { useAuth } from '@/contexts/AuthContext';
import SEO from '@/components/SEO';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Textarea } from '@/components/ui/textarea';
import { toast } from 'sonner';
import { isAiUnavailable } from '@/lib/aiUnavailable';
import PracticeStandardPanel from '@/components/practice/PracticeStandardPanel';
import DrillTab from '@/components/practice/DrillTab';

const CodeSandbox = lazy(() => import('@/components/CodeSandbox'));

const DIFFICULTY_TINT: Record<PracticeDifficulty, string> = {
  beginner: 'bg-success/10 text-success',
  intermediate: 'bg-warning/10 text-warning',
  advanced: 'bg-destructive/10 text-destructive',
};

function unwrap<T>(data: { results: T[] } | T[]): T[] {
  return Array.isArray(data) ? data : data.results;
}

export default function Practice() {
  const { t } = useTranslation();
  const { isAuthenticated } = useAuth();

  const [difficulty, setDifficulty] = useState<PracticeDifficulty | ''>('');
  const [problemType, setProblemType] = useState<PracticeProblemType | ''>('');
  const [search, setSearch] = useState('');
  const [activeId, setActiveId] = useState<number | null>(null);

  const { data, isLoading } = useQuery({
    queryKey: ['practice-problems', difficulty, problemType, search],
    queryFn: async () => {
      const res = await practiceApi.fetchProblems({
        difficulty: difficulty || undefined,
        problem_type: problemType || undefined,
        search: search || undefined,
      });
      return unwrap<PracticeProblemListItem>(res.data);
    },
  });

  const problems = data ?? [];

  // The Drill tab exists only when the v2 templates route answers. A 404 (flag off) or 401 keeps it hidden.
  const [tab, setTab] = useState<'library' | 'drill'>('library');
  const { data: drillTemplates } = useQuery({
    queryKey: ['drill-templates'],
    queryFn: async () => (await drillApi.templates()).data,
    enabled: isAuthenticated,
    retry: false,
  });
  const showDrill = Array.isArray(drillTemplates);
  const activeTab = showDrill ? tab : 'library';
  const tabClass = (on: boolean) =>
    `px-4 py-2 text-sm font-semibold border-b-2 transition-colors ${
      on ? 'border-primary text-primary' : 'border-transparent text-muted-foreground hover:text-foreground'
    }`;

  return (
    <div className="min-h-screen">
      <SEO title={t('practice.seoTitle')} description={t('practice.seoDesc')} url="/practice" />

      {/* Hero */}
      <section className="relative overflow-hidden border-b border-border">
        <div className="pointer-events-none absolute inset-0 bg-gradient-to-b from-primary/[0.06] to-transparent" aria-hidden="true" />
        <div className="container relative mx-auto px-6 md:px-8 py-12 md:py-16">
          <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.5 }} className="max-w-2xl">
            <span className="inline-flex items-center gap-2 rounded-full bg-primary/10 px-3 py-1 text-xs font-semibold text-primary">
              <Dumbbell className="h-3.5 w-3.5" aria-hidden="true" />
              {t('practice.title')}
            </span>
            <h1 className="mt-4 text-3xl md:text-4xl font-bold tracking-tight text-foreground">{t('practice.title')}</h1>
            <p className="mt-3 text-lg text-muted-foreground leading-relaxed">{t('practice.subtitle')}</p>
          </motion.div>
        </div>
      </section>

      {showDrill && (
        <div className="container mx-auto px-6 md:px-8 pt-4">
          <div role="tablist" aria-label={t('practice.title')} className="flex gap-2 border-b border-border">
            <button type="button" role="tab" aria-selected={activeTab === 'library'} className={tabClass(activeTab === 'library')} onClick={() => setTab('library')}>
              {t('practice.drill.library')}
            </button>
            <button type="button" role="tab" aria-selected={activeTab === 'drill'} className={tabClass(activeTab === 'drill')} onClick={() => setTab('drill')}>
              {t('practice.drill.tab')}
            </button>
          </div>
        </div>
      )}

      {activeTab === 'drill' && (
        <section className="container mx-auto px-6 md:px-8 py-8">
          <DrillTab templates={drillTemplates ?? []} />
        </section>
      )}

      {activeTab === 'library' && (
      <>
      {/* Filters */}
      <section className="container mx-auto px-6 md:px-8 py-6">
        <div className="flex flex-wrap items-center gap-3">
          <div className="relative flex-1 min-w-[200px]">
            <Search className="absolute start-3 top-2.5 h-4 w-4 text-muted-foreground" aria-hidden="true" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder={t('practice.filters.search')}
              className="w-full ps-9 pe-3 py-2 rounded-lg border border-border bg-background text-sm focus:outline-none focus:ring-2 focus:ring-primary"
            />
          </div>
          <select
            value={difficulty}
            onChange={(e) => setDifficulty(e.target.value as PracticeDifficulty | '')}
            className="px-3 py-2 rounded-lg border border-border bg-background text-sm"
            aria-label={t('practice.filters.difficulty')}
          >
            <option value="">{t('practice.filters.difficulty')}</option>
            <option value="beginner">{t('practice.filters.beginner')}</option>
            <option value="intermediate">{t('practice.filters.intermediate')}</option>
            <option value="advanced">{t('practice.filters.advanced')}</option>
          </select>
          <select
            value={problemType}
            onChange={(e) => setProblemType(e.target.value as PracticeProblemType | '')}
            className="px-3 py-2 rounded-lg border border-border bg-background text-sm"
            aria-label={t('practice.filters.type')}
          >
            <option value="">{t('practice.filters.type')}</option>
            <option value="coding">{t('practice.filters.coding')}</option>
            <option value="written">{t('practice.filters.written')}</option>
            <option value="conceptual">{t('practice.filters.conceptual')}</option>
          </select>
        </div>
      </section>

      {/* Problem grid */}
      <section className="container mx-auto px-6 md:px-8 pb-16">
        {isLoading ? (
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {[...Array(6)].map((_, i) => (
              <div key={i} className="h-36 rounded-2xl bg-muted animate-pulse" />
            ))}
          </div>
        ) : problems.length === 0 ? (
          <div className="text-center py-16 text-muted-foreground">{t('practice.empty')}</div>
        ) : (
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {problems.map((p, i) => (
              <motion.button
                key={p.id}
                initial={{ opacity: 0, y: 16 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.3, delay: Math.min(i * 0.03, 0.3) }}
                onClick={() => setActiveId(p.id)}
                className="group flex flex-col text-start rounded-2xl border border-border bg-card p-5 shadow-sm transition-all hover:shadow-md hover:-translate-y-0.5 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary"
              >
                <div className="flex items-center gap-2">
                  <Badge className={`${DIFFICULTY_TINT[p.difficulty]} border-0`}>{p.difficulty_display}</Badge>
                  <Badge variant="outline">{p.problem_type_display}</Badge>
                </div>
                <h3 className="mt-3 font-semibold text-foreground line-clamp-2">{p.title}</h3>
                <div className="mt-auto pt-4 flex items-center justify-between">
                  <span className="inline-flex items-center gap-1 text-xs font-medium text-primary">
                    <Trophy className="h-3.5 w-3.5" aria-hidden="true" />
                    {p.xp_reward} {t('practice.xp')}
                  </span>
                  <span className="text-sm font-medium text-primary group-hover:underline">{t('practice.solve')}</span>
                </div>
              </motion.button>
            ))}
          </div>
        )}
      </section>
      </>
      )}

      {activeId !== null && (
        <SolveModal
          problemId={activeId}
          isAuthenticated={isAuthenticated}
          onClose={() => setActiveId(null)}
        />
      )}
    </div>
  );
}

function SolveModal({
  problemId,
  isAuthenticated,
  onClose,
}: {
  problemId: number;
  isAuthenticated: boolean;
  onClose: () => void;
}) {
  const { t } = useTranslation();
  const [answer, setAnswer] = useState('');
  const [result, setResult] = useState<PracticeAttempt | null>(null);

  const { data: problem } = useQuery({
    queryKey: ['practice-problem', problemId],
    queryFn: async () => (await practiceApi.fetchProblem(problemId)).data as PracticeProblemDetail,
  });

  const submitMutation = useMutation({
    mutationFn: async () => {
      // The server grades. No browser-run output or result is sent.
      return (await practiceApi.submit(problemId, { submission: answer })).data;
    },
    onSuccess: (attempt) => {
      setResult(attempt);
      if (attempt.xp_awarded > 0) {
        toast.success(`+${attempt.xp_awarded} ${t('practice.xp')}`);
      }
    },
    onError: (err) =>
      toast.error(isAiUnavailable(err) ? t('common.aiUnavailable') : t('practice.submitting')),
  });

  const isCoding = problem?.problem_type === 'coding';
  const canSubmit = isCoding ? !!answer.trim() : !!answer.trim();

  return (
    <div className="fixed inset-0 z-[70] flex items-center justify-center p-4" onClick={onClose}>
      <div className="absolute inset-0 bg-black/60 backdrop-blur-sm" />
      <div
        className="relative bg-card text-foreground rounded-2xl shadow-2xl max-w-2xl w-full max-h-[90vh] overflow-y-auto border border-border"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="sticky top-0 bg-card/95 backdrop-blur border-b border-border px-6 py-4 flex items-start justify-between gap-4">
          <div>
            <h2 className="text-lg font-bold">{problem?.title ?? '…'}</h2>
            {problem && (
              <div className="mt-1 flex items-center gap-2">
                <Badge className={`${DIFFICULTY_TINT[problem.difficulty]} border-0`}>{problem.difficulty_display}</Badge>
                <span className="inline-flex items-center gap-1 text-xs font-medium text-primary">
                  <Trophy className="h-3.5 w-3.5" aria-hidden="true" />
                  {problem.xp_reward} {t('practice.xp')}
                </span>
              </div>
            )}
          </div>
          <button onClick={onClose} className="text-muted-foreground hover:text-foreground" aria-label={t('practice.close')}>
            <X className="h-5 w-5" />
          </button>
        </div>

        <div className="p-6 space-y-4">
          {problem && (
            <div className="rounded-xl border border-border bg-muted/30 p-4">
              <p className="whitespace-pre-line text-sm leading-relaxed text-foreground/90">{problem.prompt}</p>
            </div>
          )}

          {problem && (
            <PracticeStandardPanel
              objective={problem.objective}
              skill={problem.skill}
              completion_criteria={problem.completion_criteria}
              pass_score={problem.pass_score}
              prerequisites={problem.prerequisites}
              signedIn={isAuthenticated}
            />
          )}

          {!result && problem && (
            <>
              {isCoding ? (
                <Suspense fallback={<div className="h-48 bg-muted rounded-lg animate-pulse" />}>
                  <CodeSandbox
                    language={problem.language || 'python'}
                    initialCode={problem.starter_code || ''}
                    onSubmit={(code) => setAnswer(code)}
                  />
                </Suspense>
              ) : (
                <div>
                  <label className="block text-sm font-medium text-foreground mb-1.5">{t('practice.yourAnswer')}</label>
                  <Textarea
                    value={answer}
                    onChange={(e) => setAnswer(e.target.value)}
                    placeholder={t('practice.answerPlaceholder')}
                    rows={6}
                    className="resize-none"
                  />
                </div>
              )}

              {!isAuthenticated && (
                <p className="text-xs text-warning">{t('practice.loginToSubmit')}</p>
              )}

              <Button
                onClick={() => submitMutation.mutate()}
                disabled={!canSubmit || submitMutation.isPending || !isAuthenticated}
                className="w-full gap-2"
              >
                <Sparkles className="h-4 w-4" aria-hidden="true" />
                {submitMutation.isPending ? t('practice.submitting') : t('practice.submit')}
              </Button>
            </>
          )}

          {result && (
            <ResultView
              result={result}
              onRetry={() => {
                setResult(null);
                setAnswer('');
              }}
            />
          )}
        </div>
      </div>
    </div>
  );
}

export function ResultView({ result, onRetry }: { result: PracticeAttempt; onRetry: () => void }) {
  const { t } = useTranslation();
  const ev = result.evaluation;
  if (ev?.ungraded) {
    return (
      <div className="space-y-4" data-testid="practice-ungraded">
        <div className="rounded-xl border border-border bg-muted/30 p-4 font-semibold">{t('practice.result.ungraded')}</div>
        {ev.feedback && <p className="text-sm text-foreground/90 leading-relaxed">{ev.feedback}</p>}
        <Button variant="outline" onClick={onRetry} className="w-full gap-2">
          <RotateCcw className="h-4 w-4" aria-hidden="true" />
          {t('practice.tryAgain')}
        </Button>
      </div>
    );
  }
  return (
    <motion.div initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} className="space-y-4">
      <div className={`rounded-xl border p-4 ${result.passed ? 'border-success/40 bg-success/5' : 'border-warning/40 bg-warning/5'}`}>
        <div className="flex items-center justify-between">
          <span className="inline-flex items-center gap-2 font-semibold">
            <CheckCircle2 className={`h-5 w-5 ${result.passed ? 'text-success' : 'text-warning'}`} aria-hidden="true" />
            {result.passed ? t('practice.result.passed') : t('practice.result.notPassed')}
          </span>
          <span className="text-sm font-bold text-foreground">
            {t('practice.result.score')}: {result.score}/100
          </span>
        </div>
        {result.xp_awarded > 0 && (
          <p className="mt-2 text-sm font-medium text-primary">
            +{result.xp_awarded} {t('practice.result.xpEarned')}
          </p>
        )}
      </div>

      {ev?.feedback && <p className="text-sm text-foreground/90 leading-relaxed">{ev.feedback}</p>}

      {ev?.strengths?.length > 0 && (
        <div>
          <p className="text-xs font-semibold uppercase tracking-wide text-success mb-1">{t('practice.result.strengths')}</p>
          <ul className="list-disc list-inside text-sm text-muted-foreground space-y-0.5">
            {ev.strengths.map((s, i) => <li key={i}>{s}</li>)}
          </ul>
        </div>
      )}

      {ev?.improvements?.length > 0 && (
        <div>
          <p className="text-xs font-semibold uppercase tracking-wide text-warning mb-1">{t('practice.result.improvements')}</p>
          <ul className="list-disc list-inside text-sm text-muted-foreground space-y-0.5">
            {ev.improvements.map((s, i) => <li key={i}>{s}</li>)}
          </ul>
        </div>
      )}

      {ev?.next_steps?.length > 0 && (
        <div>
          <p className="text-xs font-semibold uppercase tracking-wide text-info mb-1">{t('practice.result.nextSteps')}</p>
          <ul className="list-disc list-inside text-sm text-muted-foreground space-y-0.5">
            {ev.next_steps.map((s, i) => <li key={i}>{s}</li>)}
          </ul>
        </div>
      )}

      <Button variant="outline" onClick={onRetry} className="w-full gap-2">
        <RotateCcw className="h-4 w-4" aria-hidden="true" />
        {t('practice.tryAgain')}
      </Button>
    </motion.div>
  );
}
