import { useParams, useNavigate, Navigate } from 'react-router-dom';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { coursesApi, cardsApi, certificatesApi, CardType, CourseContent, Certificate } from '@/api';
import { useAuth } from '@/contexts/AuthContext';
import { useState, useMemo, useEffect, lazy, Suspense } from 'react';
import { Button } from '@/components/ui/button';
import { useTranslation } from 'react-i18next';
import SEO from '@/components/SEO';
import { triggerCourseCompleted, triggerLessonCompleted } from '@/components/MasarCompanion';
import { motion } from 'framer-motion';
import { useReducedMotion } from '@/lib/motionData';
import { toast } from 'sonner';
import { Lock } from 'lucide-react';
import { modeChangeNotice, readAndRememberMode } from '@/lib/modeChange';
import { courseAccessLocked } from '@/lib/courseAccess';
import CourseAccessLocked from '@/components/CourseAccessLocked';

const Confetti = lazy(() => import('react-confetti'));
const CodeSandbox = lazy(() => import('@/components/CodeSandbox'));
const AIWorkspace = lazy(() => import('@/components/AIWorkspace'));
const CardVisualElement = lazy(() => import('@/components/CardVisualElement'));
const DiscussionPanel = lazy(() => import('@/components/DiscussionPanel'));

const cardTypeColors: Record<string, { bg: string; text: string; border: string }> = {
  knowledge: { bg: 'from-red-500 to-red-600', text: 'text-white', border: 'border-red-400' },
  quiz: { bg: 'from-blue-500 to-blue-600', text: 'text-white', border: 'border-blue-400' },
  action: { bg: 'from-emerald-500 to-emerald-600', text: 'text-white', border: 'border-emerald-400' },
  discussion: { bg: 'from-amber-400 to-amber-500', text: 'text-gray-900', border: 'border-amber-400' },
  power: { bg: 'from-gray-800 to-gray-900', text: 'text-white', border: 'border-gray-600' },
};

type FilterType = 'all' | 'knowledge' | 'quiz' | 'action' | 'discussion' | 'power';

export default function CoursePlayer() {
  const { t, i18n } = useTranslation();
  const isAr = i18n.language === 'ar';
  const { slug } = useParams<{ slug: string }>();
  const { isAuthenticated, isLoading: isAuthLoading } = useAuth();
  const navigate = useNavigate();
  const queryClient = useQueryClient();

  const [filter, setFilter] = useState<FilterType>('all');
  const [expandedCard, setExpandedCard] = useState<CardType | null>(null);
  const [quizAnswer, setQuizAnswer] = useState<number | null>(null);
  const [actionText, setActionText] = useState('');
  const [showConfetti, setShowConfetti] = useState(false);
  const reduceMotion = !!useReducedMotion();
  const [showCompletionModal, setShowCompletionModal] = useState(false);
  const [certificate, setCertificate] = useState<Certificate | null>(null);
  // The plan does not include the certificate yet. The server keeps it and issues it later.
  const [certificatePending, setCertificatePending] = useState<{ en: string; ar: string } | null>(null);
  const [assessmentRequired, setAssessmentRequired] = useState(false);

  const { data, isPending, error } = useQuery({
    queryKey: ['course-content', slug],
    queryFn: () => coursesApi.fetchContent(slug!),
    enabled: !!slug && isAuthenticated,
    retry: (failureCount, err: any) => {
      if (err?.response?.status >= 400 && err?.response?.status < 500) return false;
      return failureCount < 2;
    },
  });

  const revealMutation = useMutation({
    mutationFn: (cardId: number) => cardsApi.reveal(cardId),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['course-content', slug] }),
  });

  const completeMutation = useMutation({
    mutationFn: ({ cardId, answer }: { cardId: number; answer: any }) =>
      cardsApi.complete(cardId, answer),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['course-content', slug] }),
    onError: (err) => {
      const msg = completeErrorMessage(err, t);
      if (msg) toast(msg);
    },
  });

  const content: CourseContent | undefined = data?.data;
  const enrollment = content?.enrollment;
  // O19-3.2b: a short notice when the course switched mode since the learner's last visit.
  const [modeNotice, setModeNotice] = useState<'nowGuided' | 'nowBrowse' | null>(null);
  const modeNow = content?.learning_mode === 'guided' ? 'guided' : 'browse';
  const courseKey = content?.id;
  useEffect(() => {
    if (courseKey == null) return;
    setModeNotice(modeChangeNotice(readAndRememberMode(courseKey, modeNow), modeNow));
  }, [courseKey, modeNow]);

  // Fetch certificate when course is already completed (e.g. returning to a completed course)
  useEffect(() => {
    if (enrollment && enrollment.status === 'completed' && !certificate) {
      let retries = 0;
      let cancelled = false;
      const fetchCertificate = async () => {
        if (cancelled) return;
        try {
          const response = await certificatesApi.fetchAll();
          const data = response.data as any;
          const certs: Certificate[] = Array.isArray(data) ? data : data.results ?? [];

          const courseCert = certs.find((cert: Certificate) => {
            return Number(cert.course?.id) === Number(content?.id);
          });

          if (courseCert && !cancelled) {
            setCertificate(courseCert);
          } else if (retries < 5 && !cancelled) {
            retries++;
            setTimeout(fetchCertificate, 2000);
          }
        } catch {
          if (retries < 3 && !cancelled) {
            retries++;
            setTimeout(fetchCertificate, 3000);
          }
        }
      };
      fetchCertificate();
      return () => { cancelled = true; };
    }
  }, [enrollment?.status, content?.id, certificate]);

  const filteredCards = useMemo(() => {
    if (!content?.cards) return [];
    if (filter === 'all') return content.cards;
    return content.cards.filter(c => c.card_type === filter);
  }, [content?.cards, filter]);

  if (isAuthLoading) return (
    <div className="container mx-auto px-4 py-12">
      <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-5 gap-4">
        {Array.from({ length: 12 }).map((_, i) => (
          <div key={i} className="aspect-[2.5/3.5] bg-gray-100 dark:bg-gray-800 rounded-xl animate-pulse" />
        ))}
      </div>
    </div>
  );

  if (!isAuthenticated) {
    return <Navigate to={`/login?redirect=/player/${slug}`} replace />;
  }

  if (isPending) return (
    <div className="container mx-auto px-4 py-12">
      <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-5 gap-4">
        {Array.from({ length: 12 }).map((_, i) => (
          <div key={i} className="aspect-[2.5/3.5] bg-gray-100 dark:bg-gray-800 rounded-xl animate-pulse" />
        ))}
      </div>
    </div>
  );

  const locked = courseAccessLocked(error);
  if (locked) return <CourseAccessLocked body={locked} slug={slug} />;

  if (error || !content) return (
    <div className="container mx-auto px-4 py-16 text-center">
      <p className="text-gray-500 dark:text-gray-400 text-lg" dir={isAr ? 'rtl' : 'ltr'}>
        {(error as any)?.response?.status === 403
          ? t('player.needEnroll')
          : t('player.failed')}
      </p>
      <Button className="mt-4" onClick={() => navigate(`/courses/${slug}`)}>{t('player.goToCourse')}</Button>
    </div>
  );

  const progress = enrollment
    ? { pct: enrollment.progress_percentage, revealed: enrollment.cards_revealed, total: content.total_cards, points: enrollment.points_earned, totalPoints: content.total_points }
    : { pct: 0, revealed: 0, total: content.total_cards, points: 0, totalPoints: content.total_points };

  const discussionLessonId =
    expandedCard?.lesson_id ??
    content.cards.find((c) => c.id === content.next_card_id)?.lesson_id ??
    content.cards.find((c) => c.lesson_id != null)?.lesson_id ??
    null;

  const handleCardClick = (card: CardType) => {
    if (card.locked) {
      toast(t('player.guided.locked'));
      return;
    }
    if (!card.is_revealed) {
      revealMutation.mutate(card.id);
    }
    setExpandedCard(card);
    setQuizAnswer(null);
    setActionText('');
  };

  const handleComplete = () => {
    if (!expandedCard) return;
    const answer = expandedCard.card_type === 'quiz' ? quizAnswer : actionText || 'completed';
    completeMutation.mutate(
      { cardId: expandedCard.id, answer },
      {
        onSuccess: (res) => {
          // Update local expanded card state
          setExpandedCard(prev => prev ? {
            ...prev,
            is_completed: true,
            is_correct: res.data.is_correct ?? null,
            user_answer: answer,
          } : null);

          // Trigger lesson completion celebration (every few cards)
          const completedCount = (enrollment?.cards_revealed || 0) + 1;
          if (completedCount % 5 === 0) {
            triggerLessonCompleted();
          }

          // Handle course completion with certificate
          if (res.data.course_completed && res.data.certificate?.generated) {
            setShowConfetti(true);
            setShowCompletionModal(true);
            setTimeout(() => setShowConfetti(false), 8000);
            if (content?.title) {
              triggerCourseCompleted(content.title);
            }
            const fetchCert = async () => {
              try {
                const response = await certificatesApi.fetchAll();
                const data = response.data as any;
                const certs: Certificate[] = Array.isArray(data) ? data : data.results ?? [];
                const courseCert = certs.find((c: Certificate) =>
                  c.certificate_id === res.data.certificate.certificate_id ||
                  Number(c.course?.id) === Number(content?.id)
                );
                if (courseCert) setCertificate(courseCert);
              } catch {
                // Certificate fetch failed silently
              }
            };
            fetchCert();
          } else if (res.data.course_completed && res.data.certificate?.pending_plan) {
            setCertificatePending({
              en: res.data.certificate.message_en,
              ar: res.data.certificate.message_ar,
            });
            setShowConfetti(true);
            setShowCompletionModal(true);
            setTimeout(() => setShowConfetti(false), 8000);
            if (content?.title) {
              triggerCourseCompleted(content.title);
            }
          } else if (res.data.assessment_required) {
            setAssessmentRequired(true);
            setShowCompletionModal(true);
          }
        }
      }
    );
  };

  const filters: { key: FilterType; label: string; color: string }[] = [
    { key: 'all', label: t('player.filters.all'), color: 'bg-gray-600' },
    { key: 'knowledge', label: t('player.filters.knowledge'), color: 'bg-red-500' },
    { key: 'quiz', label: t('player.filters.quiz'), color: 'bg-blue-500' },
    { key: 'action', label: t('player.filters.action'), color: 'bg-emerald-500' },
    { key: 'discussion', label: t('player.filters.discussion'), color: 'bg-amber-400' },
    { key: 'power', label: t('player.filters.power'), color: 'bg-gray-800' },
  ];

  return (
    <div className="min-h-screen bg-gray-50 dark:bg-gray-900 dark:bg-gray-900">
      <SEO
        title={content.title}
        description={t('player.playingCourse', { title: content.title })}
        url={`/player/${slug}`}
      />
      {/* Top bar */}
      <div className="bg-white dark:bg-gray-800 border-b sticky top-16 z-40">
        <div className="container mx-auto px-4 py-3">
          <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3">
            <div>
              <h1 className="text-lg font-bold text-gray-900 dark:text-white line-clamp-1">{content.title}</h1>
              <p className="text-sm text-gray-500 dark:text-gray-400 dark:text-gray-400">
                {progress.revealed}/{progress.total} {t('player.cards')} · {progress.points}/{progress.totalPoints} {t('player.pts')}
              </p>
              <ModeChangeNotice notice={modeNotice} onDismiss={() => setModeNotice(null)} />
              {content.learning_mode === 'guided' && (
                <GuidedNextBar cards={content.cards} nextCardId={content.next_card_id} onOpen={handleCardClick} />
              )}
            </div>
            <div className="flex items-center gap-3">
              {/* Circular progress */}
              <div className="relative w-12 h-12">
                <svg className="w-12 h-12 -rotate-90" viewBox="0 0 36 36">
                  <circle cx="18" cy="18" r="16" fill="none" stroke="#e5e7eb" strokeWidth="2.5" />
                  <circle
                    cx="18" cy="18" r="16" fill="none"
                    stroke={progress.pct >= 100 ? '#10b981' : progress.pct >= 70 ? '#f59e0b' : '#3b82f6'}
                    strokeWidth="2.5"
                    strokeDasharray={`${progress.pct} 100`}
                    strokeLinecap="round"
                  />
                </svg>
                <span className="absolute inset-0 flex items-center justify-center text-xs font-bold">
                  {Math.round(progress.pct)}%
                </span>
              </div>
            </div>
          </div>

          {/* Filters */}
          <div className="flex gap-2 mt-3 overflow-x-auto pb-1">
            {filters.map(f => (
              <button
                key={f.key}
                onClick={() => setFilter(f.key)}
                className={`flex items-center gap-1.5 px-3 py-1.5 rounded-full text-xs font-medium transition whitespace-nowrap ${
                  filter === f.key
                    ? 'bg-teal-700 text-white'
                    : 'bg-white dark:bg-gray-800 border text-gray-600 dark:text-gray-300 hover:bg-gray-50'
                }`}
              >
                <span className={`w-2 h-2 rounded-full ${f.color}`} />
                {f.label}
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* Card grid */}
      <div className="container mx-auto px-4 py-6">
        <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-5 xl:grid-cols-6 gap-4">
          {filteredCards.map(card => (
            card.locked ? <LockedCard key={card.id} card={card} onClick={() => handleCardClick(card)} /> : <GameCard
              key={card.id}
              card={card}
              onClick={() => handleCardClick(card)}
            />
          ))}
        </div>
      </div>

      {/* P03 A4b: discussion for the lesson being worked on (guided lessons; hidden while the server flag is off) */}
      {content.learning_mode === 'guided' && discussionLessonId != null && (
        <Suspense fallback={null}>
          <DiscussionPanel key={discussionLessonId} lessonId={discussionLessonId} />
        </Suspense>
      )}

      {/* Card modal */}
      {expandedCard && (
        <CardModal
          card={expandedCard}
          onClose={() => setExpandedCard(null)}
          quizAnswer={quizAnswer}
          setQuizAnswer={setQuizAnswer}
          actionText={actionText}
          setActionText={setActionText}
          onComplete={handleComplete}
          isCompleting={completeMutation.isPending}
          completionResult={completeMutation.data?.data}
        />
      )}

      {/* Confetti */}
      {showConfetti && !reduceMotion && (
        <Suspense fallback={null}>
          <Confetti width={window.innerWidth} height={window.innerHeight} recycle={false} numberOfPieces={500} />
        </Suspense>
      )}

      {/* Completion modal with certificate */}
      {showCompletionModal && enrollment && (
        <div className="fixed inset-0 z-[60] flex items-center justify-center p-4">
          <div className="absolute inset-0 bg-black/60 backdrop-blur-sm" onClick={() => setShowCompletionModal(false)} />
          <div className="relative bg-white dark:bg-gray-800 rounded-2xl shadow-2xl max-w-lg w-full p-8 text-center">
            {/* Trophy animation */}
            <motion.div
              initial={{ scale: 0, rotate: -180 }}
              animate={{ scale: 1, rotate: 0 }}
              transition={{ type: 'spring', stiffness: 200, damping: 15 }}
              className="text-7xl mb-4"
            >
              🏆
            </motion.div>

            <h2 className="text-3xl font-bold text-gray-900 dark:text-white mb-2" dir={isAr ? 'rtl' : 'ltr'}>
              {t('player.completion.title')}
            </h2>
            <p className="text-gray-600 dark:text-gray-300 mb-4" dir={isAr ? 'rtl' : 'ltr'}>
              {t('player.completion.congrats')} {content?.total_cards} {t('player.completion.cardsAndEarned')} {enrollment.points_earned} {t('player.completion.pointsExclaim')}
            </p>

            {assessmentRequired ? (
              <motion.div
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.3 }}
                className="mb-6 p-6 bg-gradient-to-br from-blue-50 to-indigo-50 dark:from-blue-900/20 dark:to-indigo-900/20 rounded-xl border-2 border-blue-200 dark:border-blue-800"
              >
                <div className="text-4xl mb-3">📝</div>
                <p className="text-sm font-semibold text-gray-900 dark:text-white mb-1">
                  {isAr ? 'الاختبار النهائي مطلوب' : 'Final Assessment Required'}
                </p>
                <p className="text-xs text-gray-600 dark:text-gray-400 mb-4">
                  {isAr ? 'أكمل الاختبار النهائي للحصول على الشهادة' : 'Pass the final assessment to earn your certificate'}
                </p>
                <Button onClick={() => { setShowCompletionModal(false); navigate(`/course/${slug}/assessment`); }}>
                  {isAr ? 'ابدأ الاختبار' : 'Take Assessment'}
                </Button>
              </motion.div>
            ) : (
              <>
                {/* Certificate preview */}
                <motion.div
                  initial={{ opacity: 0, y: 20 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: 0.3 }}
                  className="mb-6 p-6 bg-gradient-to-br from-amber-50 to-yellow-50 dark:from-amber-900/20 dark:to-yellow-900/20 rounded-xl border-2 border-amber-200 dark:border-amber-800"
                >
                  <div className="text-4xl mb-3">🎓</div>
                  <p className="text-sm font-semibold text-gray-900 dark:text-white mb-1">
                    {isAr ? 'شهادة إتمام' : 'Certificate of Completion'}
                  </p>
                  <p className="text-xs text-gray-600 dark:text-gray-400 mb-4">
                    {content?.title}
                  </p>
                  {certificate ? (
                    <div className="flex gap-2 justify-center">
                      <Button
                        size="sm"
                        variant="outline"
                        onClick={() => window.open(certificate.pdf_file, '_blank')}
                        className="gap-1"
                      >
                        <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
                          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.542 7-1.274 4.057-5.064 7-9.542 7-4.477 0-8.268-2.943-9.542-7z" />
                        </svg>
                        {isAr ? 'عرض' : 'View'}
                      </Button>
                      <Button
                        size="sm"
                        variant="outline"
                        onClick={() => {
                          const link = document.createElement('a');
                          link.href = certificate.pdf_file;
                          link.download = `certificate-${content?.slug}.pdf`;
                          link.click();
                          toast.success(isAr ? 'جاري التحميل...' : 'Downloading...');
                        }}
                        className="gap-1"
                      >
                        <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4" />
                        </svg>
                        {isAr ? 'تحميل' : 'Download'}
                      </Button>
                      <Button
                        size="sm"
                        variant="outline"
                        onClick={() => {
                          navigator.clipboard.writeText(certificate.share_url);
                          toast.success(isAr ? 'تم نسخ الرابط!' : 'Link copied!');
                        }}
                        className="gap-1"
                      >
                        <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8.684 13.342C8.886 12.938 9 12.482 9 12c0-.482-.114-.938-.316-1.342m0 2.684a3 3 0 110-2.684m0 2.684l6.632 3.316m-6.632-6l6.632-3.316m0 0a3 3 0 105.367-2.684 3 3 0 00-5.367 2.684zm0 9.316a3 3 0 105.368 2.684 3 3 0 00-5.368-2.684z" />
                        </svg>
                        {isAr ? 'مشاركة' : 'Share'}
                      </Button>
                    </div>
                  ) : certificatePending ? (
                    <p
                      role="status"
                      className="text-sm text-gray-700 dark:text-gray-300"
                      dir={isAr ? 'rtl' : 'ltr'}
                      data-testid="certificate-pending"
                    >
                      {isAr ? certificatePending.ar : certificatePending.en}
                    </p>
                  ) : (
                    <div className="text-center py-2">
                      <div className="inline-flex items-center gap-2 text-sm text-gray-500">
                        <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-teal-700"></div>
                        {isAr ? 'جاري إنشاء الشهادة...' : 'Generating certificate...'}
                      </div>
                    </div>
                  )}
                </motion.div>
              </>
            )}

            {/* Action buttons */}
            <div className="flex gap-3 justify-center">
              <Button onClick={() => { setShowCompletionModal(false); navigate(`/courses/${slug}`); }}>
                {t('player.completion.reviewCourse')}
              </Button>
              <Button variant="outline" onClick={() => { setShowCompletionModal(false); navigate('/courses'); }}>
                {t('player.completion.browseMore')}
              </Button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

/** O19-3.2b: one-time line when the course switched mode. The live region always exists,
 * so screen readers announce the text when it appears; the button sits outside it. */
/** Text for a failed complete call. Only card_not_revealed (409) has its own message. */
export function completeErrorMessage(err: unknown, t: (key: string) => string): string | null {
  const res = (err as { response?: { status?: number; data?: { code?: string } } })?.response;
  return res?.status === 409 && res.data?.code === 'card_not_revealed' ? t('player.cardNotRevealed') : null;
}

export function ModeChangeNotice({ notice, onDismiss }: { notice: 'nowGuided' | 'nowBrowse' | null; onDismiss: () => void }) {
  const { t } = useTranslation();
  return (
    <div className={notice ? 'mt-2 flex flex-wrap items-center gap-2 text-sm text-foreground' : 'sr-only'}>
      <p role="status" data-testid="mode-change-notice">{notice ? t(`player.guided.${notice}`) : ''}</p>
      {notice && (
        <button
          type="button"
          className="min-h-[32px] rounded px-2 text-xs underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
          onClick={onDismiss}
        >
          {t('player.guided.dismiss')}
        </button>
      )}
    </div>
  );
}

/** O19-3.2b: guided-mode line under the title: what comes next, with a button to open it. */
export function GuidedNextBar({ cards, nextCardId, onOpen }: { cards: CardType[]; nextCardId: number | null | undefined; onOpen: (card: CardType) => void }) {
  const { t } = useTranslation();
  const next = cards.find((c) => c.id === nextCardId);
  return (
    <div className="flex flex-wrap items-center gap-2 mt-2 text-sm" data-testid="guided-next-bar">
      <span className="rounded-full bg-primary/10 text-primary px-2.5 py-0.5 text-xs font-semibold">{t('player.guided.badge')}</span>
      {next ? (
        <>
          <span className="text-muted-foreground">{t('player.guided.next')}:</span>
          <span className="font-medium">{next.title}</span>
          <button
            type="button"
            onClick={() => onOpen(next)}
            className="ms-1 inline-flex items-center min-h-11 sm:min-h-0 rounded-md border border-border px-3 sm:px-2 py-1 sm:py-0.5 text-sm sm:text-xs hover:bg-muted transition-colors duration-hover focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
          >
            {t('player.guided.open')}
          </button>
        </>
      ) : (
        <span className="text-muted-foreground">{t('player.guided.allDone')}</span>
      )}
    </div>
  );
}

/** O19-3.2b: a card that opens once the earlier cards are done. Shows title only, never content. */
export function LockedCard({ card, onClick }: { card: CardType; onClick?: () => void }) {
  const { t } = useTranslation();
  return (
    <button
      type="button"
      aria-disabled="true"
      onClick={onClick}
      aria-label={t('player.guided.lockedLabel', { title: card.title })}
      data-testid="locked-card"
      className="w-full aspect-[2.5/3.5] rounded-xl cursor-not-allowed focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring border-2 border-dashed border-border bg-muted/60 text-muted-foreground p-3 flex flex-col items-center justify-center gap-2 text-center select-none"
    >
      <Lock className="w-6 h-6" aria-hidden="true" />
      <span className="text-xs font-semibold line-clamp-2">{card.title}</span>
      <span className="text-[11px]">{t('player.guided.locked')}</span>
    </button>
  );
}

function GameCard({ card, onClick }: { card: CardType; onClick: () => void }) {
  const { t } = useTranslation();
  const colors = cardTypeColors[card.card_type];
  const isRevealed = card.is_revealed;

  return (
    <div
      data-tour="card"
      onClick={onClick}
      className="cursor-pointer group"
      style={{ perspective: '1000px' }}
    >
      <div
        className={`aspect-[2.5/3.5] relative transition-transform duration-500 rounded-xl`}
        style={{
          transformStyle: 'preserve-3d',
          transform: isRevealed ? 'rotateY(180deg)' : 'rotateY(0deg)',
        }}
      >
        {/* Back face (unrevealed) */}
        <div
          data-tour="reveal-button"
          className="absolute inset-0 rounded-xl bg-gradient-to-b from-teal-700 to-teal-900 flex items-center justify-center border-2 border-teal-600 shadow-md group-hover:shadow-lg transition-shadow"
          style={{ backfaceVisibility: 'hidden' }}
        >
          <div className="text-center">
            <div className="text-3xl text-white/30 font-bold mb-1">U</div>
            <div className="text-white/40 text-xs">{t('player.clickReveal')}</div>
          </div>
        </div>

        {/* Front face (revealed) */}
        <div
          className={`absolute inset-0 rounded-xl bg-gradient-to-b ${colors.bg} ${colors.text} p-3 flex flex-col shadow-md group-hover:shadow-lg group-hover:scale-105 transition-all`}
          style={{ backfaceVisibility: 'hidden', transform: 'rotateY(180deg)' }}
        >
          <div className="flex justify-between items-start text-xs opacity-80 mb-2">
            <span className="uppercase font-bold tracking-wider">{card.card_type}</span>
            <span className="font-bold">{card.points}pts</span>
          </div>
          <div className="flex-1 flex items-center">
            <h3 className="text-sm font-semibold leading-tight line-clamp-3">{card.title}</h3>
          </div>
          <div className="flex justify-between items-center text-xs opacity-70 mt-2">
            <span>{t('player.clickExpand')}</span>
            {card.is_completed && <span>{t('player.completed')}</span>}
          </div>
        </div>
      </div>
    </div>
  );
}

export function CardModal({
  card, onClose, quizAnswer, setQuizAnswer, actionText, setActionText,
  onComplete, isCompleting, completionResult,
}: {
  card: CardType;
  onClose: () => void;
  quizAnswer: number | null;
  setQuizAnswer: (v: number | null) => void;
  actionText: string;
  setActionText: (v: string) => void;
  onComplete: () => void;
  isCompleting: boolean;
  completionResult?: any;
}) {
  const { t, i18n } = useTranslation();
  const isAr = i18n.language === 'ar';
  const colors = cardTypeColors[card.card_type];
  const isCompleted = card.is_completed || !!completionResult;

  // Optional visual elements attached to a card's details by the generation
  // engine. Prefer Arabic details when viewing in Arabic; fall back to base.
  const detailsAr = (card as { details_ar?: Record<string, unknown> }).details_ar;
  const rawVisuals =
    (isAr && detailsAr && detailsAr.visualElements) ||
    (card.details && (card.details as Record<string, unknown>).visualElements) ||
    null;
  const visualElements = Array.isArray(rawVisuals)
    ? rawVisuals
    : rawVisuals
      ? [rawVisuals]
      : [];

  return (
    <div className="fixed inset-0 z-[70] flex items-center justify-center p-4" onClick={onClose}>
      <div className="absolute inset-0 bg-black/60 backdrop-blur-sm" />
      <div
        className="relative bg-white dark:bg-gray-800 rounded-2xl shadow-2xl max-w-2xl w-full max-h-[90vh] overflow-y-auto"
        onClick={e => e.stopPropagation()}
      >
        {/* Header */}
        <div className={`bg-gradient-to-r ${colors.bg} ${colors.text} rounded-t-2xl p-6`}>
          <button onClick={onClose} className="absolute top-4 end-4 text-white/70 hover:text-white text-xl">✕</button>
          <span className="text-xs uppercase font-bold tracking-wider opacity-80">{card.card_type}</span>
          <h2 className="text-xl font-bold mt-1">{card.title}</h2>
          <span className="text-sm opacity-80">{card.points} {t('player.modal.points')}</span>
        </div>

        <div className="p-6 space-y-4">
          <div className="bg-gray-50 dark:bg-gray-700/50 rounded-xl p-4 border border-gray-200 dark:border-gray-600">
            <p className="text-gray-800 dark:text-gray-100 leading-relaxed text-[15px]">{card.content}</p>
          </div>

          {/* Knowledge card details - structured layout */}
          {card.card_type === 'knowledge' && card.details && (
            <div className="space-y-3">
              {card.details.explanation && (
                <div className="border border-blue-200 dark:border-blue-800 rounded-xl overflow-hidden">
                  <div className="bg-blue-50 dark:bg-blue-900/30 px-4 py-2.5 flex items-center gap-2">
                    <span className="text-blue-600 dark:text-blue-400">📖</span>
                    <span className="font-semibold text-sm text-blue-800 dark:text-blue-200">{t('player.modal.explanation')}</span>
                  </div>
                  <div className="px-4 py-3">
                    <p className="text-sm text-gray-700 dark:text-gray-200 leading-relaxed whitespace-pre-line">{String(card.details.explanation)}</p>
                  </div>
                </div>
              )}
              {card.details.example && (
                <div className="border border-emerald-200 dark:border-emerald-800 rounded-xl overflow-hidden">
                  <div className="bg-emerald-50 dark:bg-emerald-900/30 px-4 py-2.5 flex items-center gap-2">
                    <span className="text-emerald-600 dark:text-emerald-400">💡</span>
                    <span className="font-semibold text-sm text-emerald-800 dark:text-emerald-200">{t('player.modal.example')}</span>
                  </div>
                  <div className="px-4 py-3">
                    <pre className="text-sm text-gray-700 dark:text-gray-200 leading-relaxed whitespace-pre-wrap font-mono bg-gray-50 dark:bg-gray-800 rounded-lg p-3">{String(card.details.example)}</pre>
                  </div>
                </div>
              )}
              {card.details.whyItMatters && (
                <div className="border border-amber-200 dark:border-amber-800 rounded-xl overflow-hidden">
                  <div className="bg-amber-50 dark:bg-amber-900/30 px-4 py-2.5 flex items-center gap-2">
                    <span className="text-amber-600 dark:text-amber-400">🎯</span>
                    <span className="font-semibold text-sm text-amber-800 dark:text-amber-200">{t('player.modal.whyMatters')}</span>
                  </div>
                  <div className="px-4 py-3">
                    <p className="text-sm text-gray-700 dark:text-gray-200 leading-relaxed whitespace-pre-line">{String(card.details.whyItMatters)}</p>
                  </div>
                </div>
              )}
            </div>
          )}

          {/* Quiz card */}
          {card.card_type === 'quiz' && card.details?.options && (
            <div className="space-y-2">
              {(card.details.options as string[]).map((opt: string, i: number) => {
                const isSelected = quizAnswer === i;
                const showResult = !!completionResult;
                // The right answer comes from the server's complete response only.
                const isCorrect = completionResult?.correct_answer === i;
                let optClass = 'border rounded-lg p-3 cursor-pointer transition';
                if (showResult && isCorrect) optClass += ' bg-green-50 border-green-500';
                else if (showResult && isSelected && !isCorrect) optClass += ' bg-red-50 border-red-500';
                else if (isSelected) optClass += ' bg-blue-50 border-blue-500';
                else optClass += ' hover:bg-gray-50';

                return (
                  <div
                    key={i}
                    className={isCompleted ? optClass.replace('cursor-pointer', 'cursor-default') : optClass}
                    aria-disabled={isCompleted || undefined}
                    onClick={() => !isCompleted && setQuizAnswer(i)}
                  >
                    <span className="text-sm">{opt}</span>
                  </div>
                );
              })}
              {completionResult?.explanation && (
                <div className="bg-blue-50 border border-blue-200 rounded-lg p-3 mt-3">
                  <p className="text-sm text-blue-800">{t('player.modal.explanation')} {String(completionResult.explanation)}</p>
                  {Array.isArray(completionResult.wrongAnswerExplanations) &&
                    typeof quizAnswer === 'number' &&
                    completionResult.wrongAnswerExplanations[quizAnswer] && (
                      <p className="text-sm text-blue-800 mt-1">{String(completionResult.wrongAnswerExplanations[quizAnswer])}</p>
                    )}
                </div>
              )}
              {completionResult && (
                <div className={`text-center p-3 rounded-lg font-medium ${completionResult.is_correct ? 'bg-green-100 text-green-800' : 'bg-red-100 text-red-800'}`}>
                  {completionResult.is_correct ? t('player.modal.correct') : t('player.modal.incorrect')} — {completionResult.points_awarded} {t('player.pts')}
                </div>
              )}
            </div>
          )}

          {/* Action card */}
          {card.card_type === 'action' && (
            <div className="space-y-3">
              {card.details?.timeLimit && (
                <p className="text-sm text-gray-500 dark:text-gray-400">{t('player.modal.timeLimit')} {String(card.details.timeLimit)}</p>
              )}
              {card.details?.expectedOutput && (
                <p className="text-sm text-gray-600 dark:text-gray-300">{t('player.modal.expected')} {String(card.details.expectedOutput)}</p>
              )}
              {card.details?.language ? (
                <Suspense fallback={<div className="h-48 bg-muted rounded-lg animate-pulse" />}>
                  <CodeSandbox
                    language={card.details.language as string}
                    initialCode={(card.details?.starterCode as string) || ''}
                    expectedOutput={(card.details?.expectedOutput as string) || ''}
                    onSubmit={(code, output) => setActionText(JSON.stringify({ code, output }))}
                    readOnly={isCompleted}
                  />
                </Suspense>
              ) : (
                <textarea
                  className="w-full border rounded-lg p-3 text-sm min-h-[100px] focus:outline-none focus:ring-2 focus:ring-teal-500"
                  placeholder={t('player.modal.writePlaceholder')}
                  value={actionText}
                  onChange={e => setActionText(e.target.value)}
                  disabled={isCompleted}
                />
              )}
            </div>
          )}

          {/* Discussion card */}
          {card.card_type === 'discussion' && card.details && (
            <div className="space-y-3">
              {card.details.discussionGoal && (
                <div className="bg-amber-50 border border-amber-200 rounded-lg p-3">
                  <p className="text-sm text-amber-800">{t('player.modal.goal')} {String(card.details.discussionGoal)}</p>
                </div>
              )}
              {card.details.followUp && (
                <div className="bg-gray-50 dark:bg-gray-900 border rounded-lg p-3">
                  <p className="text-sm text-gray-700 dark:text-gray-200">{t('player.modal.followUp')} {String(card.details.followUp)}</p>
                </div>
              )}
            </div>
          )}

          {/* Power card */}
          {card.card_type === 'power' && card.details && (
            <div className="space-y-3">
              {card.details.usageRule && (
                <div className="bg-gray-100 dark:bg-gray-800 rounded-lg p-3">
                  <p className="text-sm text-gray-700 dark:text-gray-200">{t('player.modal.rule')} {String(card.details.usageRule)}</p>
                </div>
              )}
              {card.details.learningEffect && (
                <div className="bg-purple-50 border border-purple-200 rounded-lg p-3">
                  <p className="text-sm text-purple-800">{t('player.modal.learningEffect')} {String(card.details.learningEffect)}</p>
                </div>
              )}
            </div>
          )}

          {/* Optional visual elements (chart / table / diagram) — engine-decided,
              renders for any card type, degrades gracefully if malformed */}
          {visualElements.length > 0 && (
            <div className="space-y-3">
              {visualElements.map((el, i) => (
                <Suspense key={i} fallback={<div className="h-48 bg-muted rounded-lg animate-pulse" />}>
                  <CardVisualElement element={el} />
                </Suspense>
              ))}
            </div>
          )}

          {/* AI Workspace - shown for all interactive card types */}
          {(card.card_type === 'action' || card.card_type === 'discussion' || card.card_type === 'quiz') && (
            <Suspense fallback={<div className="h-24 bg-muted rounded-lg animate-pulse" />}>
              <AIWorkspace
                cardId={card.id}
                cardType={card.card_type}
                cardTitle={card.title}
                submission={card.card_type === 'action' ? actionText : card.card_type === 'quiz' ? String(quizAnswer ?? '') : ''}
                onEvaluationComplete={(eval_data) => {
                  if (eval_data.passed && !isCompleted) {
                    onComplete();
                  }
                }}
              />
            </Suspense>
          )}

          {/* Action buttons */}
          <div className="flex gap-3 pt-2">
            {!isCompleted && (card.card_type === 'quiz' || card.card_type === 'action') && (
              <Button
                className="bg-teal-700 hover:bg-teal-800"
                onClick={onComplete}
                disabled={isCompleting || (card.card_type === 'quiz' && quizAnswer === null) || (card.card_type === 'action' && !actionText.trim())}
              >
                {isCompleting ? t('player.modal.submitting') : t('player.modal.submit')}
              </Button>
            )}
            {!isCompleted && (card.card_type === 'discussion' || card.card_type === 'knowledge' || card.card_type === 'power') && (
              <Button
                className="bg-teal-700 hover:bg-teal-800"
                onClick={onComplete}
                disabled={isCompleting}
              >
                {isCompleting ? t('player.modal.completing') : card.card_type === 'knowledge' ? t('player.modal.gotIt') : t('player.modal.markComplete')}
              </Button>
            )}
            <Button variant="outline" onClick={onClose}>{t('player.modal.close')}</Button>
          </div>
        </div>
      </div>
    </div>
  );
}
