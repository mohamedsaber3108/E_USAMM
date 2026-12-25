import { Toaster } from "@/components/ui/toaster";
import { Toaster as Sonner } from "@/components/ui/sonner";
import { TooltipProvider } from "@/components/ui/tooltip";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { BrowserRouter, Routes, Route, useLocation } from "react-router-dom";
import { lazy, Suspense, useEffect, useRef, useState, Component, type ReactNode, type ErrorInfo } from "react";
import { useRouteFocus } from "@/lib/routeFocus";
import { AnimatePresence, motion } from "framer-motion";
import { useReducedMotion } from "@/lib/motionData";
import { pageTransition } from "@/lib/pageTransition";
import { useTranslation } from "react-i18next";
import { MotionRoot } from "@/components/MotionRoot";
import { HelmetProvider } from "react-helmet-async";
import { AuthProvider, useAuth } from "@/contexts/AuthContext";
import { ThemeProvider } from "@/contexts/ThemeContext";
import { TourProvider } from "@/contexts/TourContext";
import { Navbar } from "@/components/Navbar";
import { Footer } from "@/components/Footer";
import { ProtectedRoute, AdminRoute } from "@/components/ProtectedRoute";
import AdminLayout from "@/components/admin/AdminLayout";
import LoadingSpinner from "@/components/LoadingSpinner";
import WelcomeOverlayEager from "@/components/WelcomeOverlay";
import MasarCompanionEager from "@/components/MasarCompanion";
import PWAPromptEager from "@/components/PWAPrompt";
import { isAuthFlowOn } from "@/lib/wtAuthFlow";
import { CookieConsentProvider } from "@/contexts/CookieConsentContext";
import { CurrencyProvider } from "@/contexts/CurrencyContext";
import CookieConsentBanner from "@/components/CookieConsentBanner";
import { Guard } from "@/components/ErrorBoundary"; // WT-15
import { createQueryClientConfig } from "@/lib/networkToast"; // WT-16
import client from "@/api/client";
import { usePageTitle } from "@/hooks/usePageTitle"; // WT-10
import { useHeartbeat } from "@/hooks/useHeartbeat";
import { useApplyProfileLanguage } from "@/hooks/useApplyProfileLanguage";
import { isV2PlayRoute } from "@/features/simplay/machine";
import "@/lib/onboarding/resetTour"; // Makes window.resetTour() available

// Lazy load pages and heavy components for better performance
const TourEngine = lazy(() => import("@/components/TourEngine").then(m => ({ default: m.TourEngine })));
const Landing = lazy(() => import("./pages/Landing"));
const Dashboard = lazy(() => import("./pages/Dashboard"));
const Review = lazy(() => import("./pages/Review"));
const Categories = lazy(() => import("./pages/Categories"));
const CourseCatalog = lazy(() => import("./pages/CourseCatalog"));
const CourseDetail = lazy(() => import("./pages/CourseDetail"));
const CoursePlayer = lazy(() => import("./pages/CoursePlayer"));
const LearnPlayer = lazy(() => import("./pages/LearnPlayer"));
const MasteryCheck = lazy(() => import("./pages/MasteryCheck"));
const DeckPresenter = lazy(() => import("./pages/DeckPresenter"));
const ProgramPath = lazy(() => import("./pages/ProgramPath"));
const ProgramTeach = lazy(() => import("./pages/ProgramTeach"));
const DeckStudy = lazy(() => import("./pages/DeckStudy"));
const DeckJoin = lazy(() => import("./pages/DeckJoin"));
const CourseAssessment = lazy(() => import("./pages/CourseAssessment"));
const MyLearning = lazy(() => import("./pages/MyLearning"));
const Pricing = lazy(() => import("./pages/Pricing"));
const Checkout = lazy(() => import("./pages/Checkout"));
const PaymentResult = lazy(() => import("./pages/PaymentResult"));
const FAQ = lazy(() => import("./pages/FAQ"));
const About = lazy(() => import("./pages/About"));
const Contact = lazy(() => import("./pages/Contact"));
const Login = lazy(() => import("./pages/Login"));
const Register = lazy(() => import("./pages/Register"));
const VerifyEmail = lazy(() => import("./pages/VerifyEmail"));
const ForgotPassword = lazy(() => import("./pages/ForgotPassword"));
const ResetPassword = lazy(() => import("./pages/ResetPassword"));
const MFAVerify = lazy(() => import("./pages/MFAVerify"));
const CareerPaths = lazy(() => import("./pages/CareerPaths"));
const LearningPaths = lazy(() => import("./pages/LearningPaths"));
const RoadmapDetail = lazy(() => import("./pages/RoadmapDetail"));
const MyCareerPath = lazy(() => import("./pages/MyCareerPath"));
const Leaderboard = lazy(() => import("./pages/Leaderboard"));
const Leagues = lazy(() => import("./pages/Leagues"));
const Challenges = lazy(() => import("./pages/Challenges"));
const Badges = lazy(() => import("./pages/Badges"));
const Certificates = lazy(() => import("./pages/Certificates"));
const CertificateVerify = lazy(() => import("./pages/CertificateVerify"));
const Notifications = lazy(() => import("./pages/Notifications"));
const AICoach = lazy(() => import("./pages/AICoach"));
const Profile = lazy(() => import("./pages/Profile"));
const NotFound = lazy(() => import("./pages/NotFound"));
const Onboarding = lazy(() => import("./pages/Onboarding"));
const Bundles = lazy(() => import("./pages/Bundles"));
const BundleDetail = lazy(() => import("./pages/BundleDetail"));
const AdminDashboard = lazy(() => import("./pages/AdminDashboard"));
const Simulations = lazy(() => import("./pages/Simulations"));
const SimulationDetail = lazy(() => import("./pages/SimulationDetail"));
const SimulationHistory = lazy(() => import("./pages/SimulationHistory"));
const SimulationResultPage = lazy(() => import("./pages/SimulationResultPage"));
const SimulationPlayV2 = lazy(() => import("./pages/SimulationPlayV2"));
const SimulationStakeholders = lazy(() => import("./pages/SimulationStakeholders"));
const SimulationKinds = lazy(() => import("./pages/SimulationKinds"));
const SimulationPlayer = lazy(() => import("./pages/SimulationPlayer"));
const DynamicSimulationPlayer = lazy(() => import("./pages/DynamicSimulationPlayer"));
const CareerJourney = lazy(() => import("./pages/CareerJourney"));
const AdminSimulationGenerator = lazy(() => import("./pages/AdminSimulationGenerator"));
const AdminChallenges = lazy(() => import("./pages/AdminChallenges"));
const AdminUsers = lazy(() => import("./pages/AdminUsers"));
const AdminKnowledge = lazy(() => import("./pages/AdminKnowledge"));
const AdminCourses = lazy(() => import("./pages/AdminCourses"));
const AdminBundles = lazy(() => import("./pages/AdminBundles"));
const AdminCertificates = lazy(() => import("./pages/AdminCertificates"));
const AdminNotifications = lazy(() => import("./pages/AdminNotifications"));
const AdminLearningPaths = lazy(() => import("./pages/AdminLearningPaths"));
const AdminRoadmaps = lazy(() => import("./pages/AdminRoadmaps"));
const AdminContentStandards = lazy(() => import("./pages/AdminContentStandards"));
const AdminPracticeTemplates = lazy(() => import("./pages/AdminPracticeTemplates"));
const AdminPrograms = lazy(() => import("./pages/AdminPrograms"));
const AdminProgramCertificates = lazy(() => import("./pages/AdminProgramCertificates"));
const AdminCertificateOverview = lazy(() => import("./pages/AdminCertificateOverview"));
const AdminDecks = lazy(() => import("./pages/AdminDecks"));
const AdminProgramDeckSettings = lazy(() => import("./pages/AdminProgramDeckSettings"));
const AdminMasarSettings = lazy(() => import("./pages/AdminMasarSettings"));
const AdminCohortDashboard = lazy(() => import("./pages/AdminCohortDashboard"));
const AdminCohort = lazy(() => import("./pages/AdminCohort"));
const AdminGradingQueue = lazy(() => import("./pages/AdminGradingQueue"));
const AdminLiveNow = lazy(() => import("./pages/AdminLiveNow"));
const AdminScenarios = lazy(() => import("./pages/AdminScenarios"));
const AdminSimulationDaily = lazy(() => import("./pages/AdminSimulationDaily"));
const AdminSystemHealth = lazy(() => import("./pages/AdminSystemHealth"));
const AdminBackup = lazy(() => import("./pages/AdminBackup"));
const AdminIntegrations = lazy(() => import("./pages/AdminIntegrations"));
const AdminFeatureFlags = lazy(() => import("./pages/AdminFeatureFlags"));
const AdminAIControl = lazy(() => import("./pages/AdminAIControl"));
const AdminStaffMFA = lazy(() => import("./pages/AdminStaffMFA"));
const AdminSessions = lazy(() => import("./pages/AdminSessions"));
const AdminAIInsights = lazy(() => import("./pages/AdminAIInsights"));
const AdminApprovals = lazy(() => import("./pages/AdminApprovals"));
const AdminSponsorProposals = lazy(() => import("./pages/AdminSponsorProposals"));
const AdminMailboxes = lazy(() => import("./pages/AdminMailboxes"));
const AdminSegments = lazy(() => import("./pages/AdminSegments"));
const AdminAutomations = lazy(() => import("./pages/AdminAutomations"));
const AdminPeopleImport = lazy(() => import("./pages/AdminPeopleImport"));
const AdminCampaigns = lazy(() => import("./pages/AdminCampaigns"));
const AdminFunnels = lazy(() => import("./pages/AdminFunnels"));
const AdminProgramBuilder = lazy(() => import("./pages/AdminProgramBuilder"));
const AdminInbox = lazy(() => import("./pages/AdminInbox"));
const AdminRoles = lazy(() => import("./pages/AdminRoles"));
const AdminDirectory = lazy(() => import("./pages/AdminDirectory"));
const AdminExport = lazy(() => import("./pages/AdminExport"));
const AdminDiscussions = lazy(() => import("./pages/AdminDiscussions"));
const AdminXpRules = lazy(() => import("./pages/AdminXpRules"));
const AdminAuditLog = lazy(() => import("./pages/AdminAuditLog"));
const AdminLeaderboardAnalytics = lazy(() => import("./pages/AdminLeaderboardAnalytics"));
const KnowledgeLibrary = lazy(() => import("./pages/KnowledgeLibrary"));
const Programs = lazy(() => import("./pages/Programs"));
const StrategyStudio = lazy(() => import("./pages/StrategyStudio"));
const InkStoryPage = lazy(() => import("./pages/InkStoryPage"));
const AdminInkStories = lazy(() => import("./pages/AdminInkStories"));
const PartnerRewards = lazy(() => import("./pages/PartnerRewards"));
const AdminPartnerRewards = lazy(() => import("./pages/AdminPartnerRewards"));
const AdminCopilot = lazy(() => import("./pages/AdminCopilot"));
const SkillTree = lazy(() => import("./pages/SkillTree"));
const ProgramDetail = lazy(() => import("./pages/ProgramDetail"));
const LearningAnalytics = lazy(() => import("./pages/LearningAnalytics"));
const Solutions = lazy(() => import("./pages/Solutions"));
const Practice = lazy(() => import("./pages/Practice"));
const Features = lazy(() => import("./pages/Features"));
const LegalCenter = lazy(() => import("./pages/LegalCenter"));
const PrivacyCenter = lazy(() => import("./pages/PrivacyCenter"));
const AdminFinance = lazy(() => import("./pages/AdminFinance"));
const AdminPromoCodes = lazy(() => import("./pages/AdminPromoCodes"));
const AdminPricing = lazy(() => import("./pages/AdminPricing"));
const AdminPackages = lazy(() => import("./pages/AdminPackages"));

// WT-18a: build variable VITE_WT_LAZY_WIDGETS unset = the eager components above, as before.
// Set = lazy chunks; the off branch is dropped at build time so the eager imports leave the entry chunk.
// The test is written inline (not through a helper) so the bundler can fold it to a constant.
// fix1: each dynamic import has its own catch, so a failed chunk renders nothing and never blanks the app,
// whatever VITE_WT_ERROR_BOUNDARY says. shortcut: a rejected import stays rejected until reload (React.lazy caches it).
const widgetLoadFailed = (name: string) => (error: unknown): { default: () => null } => {
  console.error(`[WT-18a] widget chunk failed to load: ${name}`, error);
  return { default: () => null };
};
const WelcomeOverlay = import.meta.env.VITE_WT_LAZY_WIDGETS === 'true' ? lazy(() => import("@/components/WelcomeOverlay").catch(widgetLoadFailed("WelcomeOverlay"))) : WelcomeOverlayEager;
const MasarCompanion = import.meta.env.VITE_WT_LAZY_WIDGETS === 'true' ? lazy(() => import("@/components/MasarCompanion").catch(widgetLoadFailed("MasarCompanion"))) : MasarCompanionEager;
const PWAPrompt = import.meta.env.VITE_WT_LAZY_WIDGETS === 'true' ? lazy(() => import("@/components/PWAPrompt").catch(widgetLoadFailed("PWAPrompt"))) : PWAPromptEager;

const queryClient = new QueryClient(createQueryClientConfig()); // WT-16: unset build variable = old options

// Error boundary for routed pages
class ErrorBoundary extends Component<{ children: ReactNode }, { hasError: boolean; error: Error | null }> {
  constructor(props: { children: ReactNode }) {
    super(props);
    this.state = { hasError: false, error: null };
  }
  static getDerivedStateFromError(error: Error) {
    return { hasError: true, error };
  }
  componentDidCatch(error: Error, info: ErrorInfo) {
    console.error('App Error:', error, info);
  }
  render() {
    if (this.state.hasError) {
      return (
        <div className="min-h-screen flex items-center justify-center p-8">
          <div className="text-center max-w-md">
            <h1 className="text-2xl font-bold text-gray-900 dark:text-white mb-4">Something went wrong</h1>
            <p className="text-gray-600 dark:text-gray-300 mb-4">{this.state.error?.message}</p>
            <button
              onClick={() => { this.setState({ hasError: false, error: null }); window.location.reload(); }}
              className="px-4 py-2 bg-teal-700 text-white rounded-lg hover:bg-teal-800"
            >
              Reload Page
            </button>
          </div>
        </div>
      );
    }
    return this.props.children;
  }
}

function AnimatedRoutes() {
  const location = useLocation();
  const page = pageTransition(location.pathname, useReducedMotion() ?? false);
  usePageTitle(); // WT-10

  return (
    <AnimatePresence mode="wait">
      <motion.div
        key={location.pathname}
        initial={page.initial}
        animate={page.animate}
        exit={page.exit}
        transition={page.transition}
      >
        <ErrorBoundary>
        <Guard>
        <Suspense fallback={<LoadingSpinner />}>
          <Routes location={location}>
            <Route path="/" element={<Landing />} />
            <Route path="/dashboard" element={<ProtectedRoute><Dashboard /></ProtectedRoute>} />
            <Route path="/review" element={<ProtectedRoute><Review /></ProtectedRoute>} />
            <Route path="/categories" element={<Categories />} />
            <Route path="/courses" element={<CourseCatalog />} />
            <Route path="/courses/:slug" element={<CourseDetail />} />
            <Route path="/player/:slug" element={<CoursePlayer />} />
            <Route path="/learn/:slug" element={<ProtectedRoute><LearnPlayer /></ProtectedRoute>} />
            <Route path="/learn/:slug/check/:moduleId" element={<ProtectedRoute><MasteryCheck /></ProtectedRoute>} />
            <Route path="/present/:deckId" element={<ProtectedRoute><DeckPresenter mode="screen" /></ProtectedRoute>} />
            <Route path="/present/:deckId/console" element={<ProtectedRoute><DeckPresenter mode="console" /></ProtectedRoute>} />
            <Route path="/programs/:slug/cohorts/:cohortId/path" element={<ProtectedRoute><ProgramPath /></ProtectedRoute>} />
            <Route path="/teach/cohorts/:cohortId" element={<ProtectedRoute><ProgramTeach /></ProtectedRoute>} />
            <Route path="/decks/:deckId" element={<ProtectedRoute><DeckStudy /></ProtectedRoute>} />
            <Route path="/join" element={<ProtectedRoute><DeckJoin /></ProtectedRoute>} />
            <Route path="/join/:code" element={<ProtectedRoute><DeckJoin /></ProtectedRoute>} />
            <Route path="/course/:slug/assessment" element={<CourseAssessment />} />
            <Route path="/my-learning" element={<ProtectedRoute><MyLearning /></ProtectedRoute>} />
            <Route path="/pricing" element={<Pricing />} />
            <Route path="/checkout/result/:orderId" element={<ProtectedRoute><PaymentResult /></ProtectedRoute>} />
            <Route path="/checkout/:slug" element={<ProtectedRoute><Checkout /></ProtectedRoute>} />
            <Route path="/faq" element={<FAQ />} />
            <Route path="/about" element={<About />} />
            <Route path="/contact" element={<Contact />} />
            <Route path="/careers" element={<CareerPaths />} />
            <Route path="/careers/:slug" element={<RoadmapDetail />} />
            <Route path="/my-path" element={<ProtectedRoute><MyCareerPath /></ProtectedRoute>} />
            <Route path="/learning-paths" element={<LearningPaths />} />
            <Route path="/leaderboard" element={<Leaderboard />} />
            <Route path="/leagues" element={<Leagues />} />
            <Route path="/challenges" element={<Challenges />} />
            <Route path="/badges" element={<Badges />} />
            <Route path="/certificates" element={<Certificates />} />
            <Route path="/certificates/verify/:certificate_id" element={<CertificateVerify />} />
            <Route path="/notifications" element={<Notifications />} />
            <Route path="/bundles" element={<Bundles />} />
            <Route path="/bundles/:id" element={<BundleDetail />} />
            <Route path="/knowledge" element={<KnowledgeLibrary />} />
            <Route path="/programs" element={<Programs />} />
            <Route path="/stories/:id" element={<ProtectedRoute><InkStoryPage /></ProtectedRoute>} />
            <Route path="/rewards" element={<ProtectedRoute><PartnerRewards /></ProtectedRoute>} />
            <Route path="/strategy-studio" element={<ProtectedRoute><StrategyStudio /></ProtectedRoute>} />
            <Route path="/strategy-studio/:kind" element={<ProtectedRoute><StrategyStudio /></ProtectedRoute>} />
            <Route path="/programs/:slug" element={<ProgramDetail />} />
            <Route path="/skill-tree" element={<ProtectedRoute><SkillTree /></ProtectedRoute>} />
            <Route path="/simulations" element={<Simulations />} />
            <Route path="/simulations/history" element={<SimulationHistory />} />
            <Route path="/simulations/result/:sessionId" element={<SimulationResultPage />} />
            <Route path="/simulations/:slug" element={<SimulationDetail />} />
            <Route path="/simulations/:slug/play" element={<SimulationPlayV2 />} />
            <Route path="/simulations/stakeholders/:scenario" element={<SimulationStakeholders />} />
            <Route path="/simulations/kinds/:scenario" element={<SimulationKinds />} />
            <Route path="/simulations/play/:slug" element={<SimulationPlayer />} />
            <Route path="/simulations/dynamic/:sessionId" element={<DynamicSimulationPlayer />} />
            <Route path="/career-journey/:sequenceId" element={<CareerJourney />} />
            <Route path="/ai-coach" element={<AICoach />} />
            <Route path="/profile" element={<ProtectedRoute><Profile /></ProtectedRoute>} />
            <Route path="/profile/edit" element={<ProtectedRoute><Profile /></ProtectedRoute>} />
            <Route path="/analytics" element={<ProtectedRoute><LearningAnalytics /></ProtectedRoute>} />
            <Route path="/onboarding" element={<Onboarding />} />
            <Route element={<AdminLayout />}>
            <Route path="/admin" element={<AdminRoute><AdminDashboard /></AdminRoute>} />
            <Route path="/admin/simulations/generate" element={<AdminRoute><AdminSimulationGenerator /></AdminRoute>} />
            <Route path="/admin/challenges" element={<AdminRoute><AdminChallenges /></AdminRoute>} />
            <Route path="/admin/users" element={<AdminRoute><AdminUsers /></AdminRoute>} />
            <Route path="/admin/knowledge" element={<AdminRoute><AdminKnowledge /></AdminRoute>} />
            <Route path="/admin/courses" element={<AdminRoute><AdminCourses /></AdminRoute>} />
            <Route path="/admin/bundles" element={<AdminRoute><AdminBundles /></AdminRoute>} />
            <Route path="/admin/certificates" element={<AdminRoute><AdminCertificates /></AdminRoute>} />
            <Route path="/admin/notifications" element={<AdminRoute><AdminNotifications /></AdminRoute>} />
            <Route path="/admin/learning-paths" element={<AdminRoute><AdminLearningPaths /></AdminRoute>} />
            <Route path="/admin/roadmaps" element={<AdminRoute><AdminRoadmaps /></AdminRoute>} />
            <Route path="/admin/content-standards" element={<AdminRoute><AdminContentStandards /></AdminRoute>} />
            <Route path="/admin/practice-templates" element={<AdminRoute><AdminPracticeTemplates /></AdminRoute>} />
            <Route path="/admin/programs" element={<AdminRoute><AdminPrograms /></AdminRoute>} />
            <Route path="/admin/programs/certificates" element={<AdminRoute><AdminProgramCertificates /></AdminRoute>} />
            <Route path="/admin/programs/certificates/overview" element={<AdminRoute><AdminCertificateOverview /></AdminRoute>} />
            <Route path="/admin/decks" element={<AdminRoute><AdminDecks /></AdminRoute>} />
            <Route path="/admin/programs/:id/deck-settings" element={<AdminRoute><AdminProgramDeckSettings /></AdminRoute>} />
            <Route path="/admin/programs/builder" element={<AdminRoute><AdminProgramBuilder /></AdminRoute>} />
            <Route path="/admin/programs/masar" element={<AdminRoute><AdminMasarSettings /></AdminRoute>} />
            {/* Instructors are not staff, so this one is ProtectedRoute; the API answers 403 to everyone else. */}
            <Route path="/admin/programs/cohorts" element={<AdminRoute><AdminCohortDashboard /></AdminRoute>} />
            <Route path="/admin/programs/grading" element={<ProtectedRoute><AdminGradingQueue /></ProtectedRoute>} />
            <Route path="/admin/programs/:id/cohorts/:cid" element={<AdminRoute><AdminCohort /></AdminRoute>} />
            <Route path="/admin/ops/live" element={<AdminRoute><AdminLiveNow /></AdminRoute>} />
            <Route path="/admin/simulations/scenarios" element={<AdminRoute><AdminScenarios /></AdminRoute>} />
            <Route path="/admin/simulations/daily" element={<AdminRoute><AdminSimulationDaily /></AdminRoute>} />
            <Route path="/admin/system-health" element={<AdminRoute><AdminSystemHealth /></AdminRoute>} />
            <Route path="/admin/backup" element={<AdminRoute><AdminBackup /></AdminRoute>} />
            <Route path="/admin/integrations" element={<AdminRoute><AdminIntegrations /></AdminRoute>} />
            <Route path="/admin/ink-stories" element={<AdminRoute><AdminInkStories /></AdminRoute>} />
            <Route path="/admin/partner-rewards" element={<AdminRoute><AdminPartnerRewards /></AdminRoute>} />
            <Route path="/admin/copilot" element={<AdminRoute><AdminCopilot /></AdminRoute>} />
            <Route path="/admin/feature-flags" element={<AdminRoute><AdminFeatureFlags /></AdminRoute>} />
            <Route path="/admin/ai-control" element={<AdminRoute><AdminAIControl /></AdminRoute>} />
            <Route path="/admin/staff-mfa" element={<AdminRoute><AdminStaffMFA /></AdminRoute>} />
            <Route path="/admin/security/sessions" element={<AdminRoute><AdminSessions /></AdminRoute>} />
            <Route path="/admin/ai-control/insights" element={<AdminRoute><AdminAIInsights /></AdminRoute>} />
            <Route path="/admin/approvals" element={<AdminRoute><AdminApprovals /></AdminRoute>} />
            <Route path="/admin/sponsors/:sponsorId/proposals" element={<AdminRoute><AdminSponsorProposals /></AdminRoute>} />
            <Route path="/admin/ops/mailboxes" element={<AdminRoute><AdminMailboxes /></AdminRoute>} />
            <Route path="/admin/ops/segments" element={<AdminRoute><AdminSegments /></AdminRoute>} />
            <Route path="/admin/ops/automations" element={<AdminRoute><AdminAutomations /></AdminRoute>} />
            <Route path="/admin/people-import" element={<AdminRoute><AdminPeopleImport /></AdminRoute>} />
            <Route path="/admin/ops/campaigns" element={<AdminRoute><AdminCampaigns /></AdminRoute>} />
            <Route path="/admin/ops/funnels" element={<AdminRoute><AdminFunnels /></AdminRoute>} />
            <Route path="/admin/inbox" element={<AdminRoute><AdminInbox /></AdminRoute>} />
            <Route path="/admin/access/roles" element={<AdminRoute><AdminRoles /></AdminRoute>} />
            <Route path="/admin/access/directory" element={<AdminRoute><AdminDirectory /></AdminRoute>} />
            <Route path="/admin/access/export" element={<AdminRoute><AdminExport /></AdminRoute>} />
            <Route path="/admin/discussions" element={<AdminRoute><AdminDiscussions /></AdminRoute>} />
            <Route path="/admin/xp-rules" element={<AdminRoute><AdminXpRules /></AdminRoute>} />
            <Route path="/admin/audit-log" element={<AdminRoute><AdminAuditLog /></AdminRoute>} />
            <Route path="/admin/leaderboard-analytics" element={<AdminRoute><AdminLeaderboardAnalytics /></AdminRoute>} />
            <Route path="/admin/finance" element={<AdminRoute><AdminFinance /></AdminRoute>} />
            <Route path="/admin/pricing" element={<AdminRoute><AdminPricing /></AdminRoute>} />
            <Route path="/admin/packages" element={<AdminRoute><AdminPackages /></AdminRoute>} />
            <Route path="/admin/promo-codes" element={<AdminRoute><AdminPromoCodes /></AdminRoute>} />
            </Route>
            <Route path="/solutions" element={<Solutions />} />
            <Route path="/solutions/individuals" element={<Solutions audience="individuals" />} />
            <Route path="/solutions/business" element={<Solutions audience="business" />} />
            <Route path="/solutions/government" element={<Solutions audience="government" />} />
            <Route path="/practice" element={<Practice />} />
            <Route path="/features" element={<Features />} />
            <Route path="/legal" element={<LegalCenter />} />
            <Route path="/legal/:slug" element={<LegalCenter />} />
            <Route path="/privacy-center" element={<ProtectedRoute><PrivacyCenter /></ProtectedRoute>} />
            <Route path="/login" element={<Login />} />
            <Route path="/register" element={<Register />} />
            <Route path="/verify-email" element={<VerifyEmail />} />
            <Route path="/forgot-password" element={<ForgotPassword />} />
            <Route path="/reset-password/:uid/:token" element={<ResetPassword />} />
            <Route path="/mfa-verify" element={<MFAVerify />} />
            <Route path="*" element={<NotFound />} />
          </Routes>
        </Suspense>
        </Guard>
        </ErrorBoundary>
      </motion.div>
    </AnimatePresence>
  );
}

const FULL_SCREEN_ROUTES = ['/ai-coach', '/simulations/play', '/simulations/dynamic'];


function AppContent() {
  const { i18n } = useTranslation();
  const { user, isAuthenticated, isLoading } = useAuth();
  const location = useLocation();
  const [showWelcome, setShowWelcome] = useState(false);
  const mainRef = useRef<HTMLElement>(null);
  useRouteFocus(location.pathname, mainRef);
  const [isFirstLogin, setIsFirstLogin] = useState<boolean | null>(null);
  useApplyProfileLanguage(); // AR3: apply the language saved on the account
  useHeartbeat(!isLoading && isAuthenticated); // P20-A1: server 404 while flag off stops it
  const hideFooter = FULL_SCREEN_ROUTES.some(route => location.pathname.startsWith(route)) || isV2PlayRoute(location.pathname) || location.pathname.startsWith('/player/') || location.pathname.startsWith('/learn/');


  // RTL/LTR direction is handled by i18n/index.ts (applyDirection on languageChanged)
  // No duplicate useEffect needed here.

  // Check if this is first login
  useEffect(() => {
    const checkFirstLogin = async () => {
      if (!isLoading && isAuthenticated && user) {
        try {
          const response = await client.get('/auth/user/');
          const profile = response.data.profile;

          // WT-51: sign-up goes straight to /onboarding, so the welcome overlay must not open there.
          const onGuidedStart = isAuthFlowOn() && (location.pathname === '/register' || location.pathname === '/onboarding');
          if (profile?.is_first_login === true && !onGuidedStart) {
            setIsFirstLogin(true);
            setShowWelcome(true);
          } else {
            setIsFirstLogin(false);
          }
        } catch (error) {
          // Silently default to false — non-critical, don't expose error details
          setIsFirstLogin(false);
        }
      }
    };

    checkFirstLogin();
  }, [isAuthenticated, isLoading, user]);

  const handleCloseWelcome = () => {
    setShowWelcome(false);
    setIsFirstLogin(false);
  };

  return (
    <>
      <a
        href="#main-content"
        className="sr-only focus:not-sr-only focus:fixed focus:start-4 focus:top-4 focus:z-[80] focus:rounded-md focus:bg-background focus:px-4 focus:py-2 focus:text-foreground focus:ring-2 focus:ring-ring"
      >
        {i18n.t('common.skipToContent')}
      </a>
      <Guard scope="widget"><Navbar /></Guard>
      <main id="main-content" ref={mainRef} tabIndex={-1} aria-label={i18n.t('common.mainContent')} className="min-h-screen focus:outline-none">
        <AnimatedRoutes />
      </main>
      {!hideFooter && <Guard scope="widget"><Footer /></Guard>}

      {/* First Login Welcome Overlay */}
      {showWelcome && isFirstLogin && user && (
        <Suspense fallback={null}>
          <Guard scope="widget">
            <WelcomeOverlay
              userName={user.first_name || user.email.split('@')[0]}
              onClose={handleCloseWelcome}
            />
          </Guard>
        </Suspense>
      )}
      
      {/* Masar — Unified Learning Companion (WT-18a: Suspense is a no-op while the widget is eager) */}
      <Suspense fallback={null}><Guard scope="widget"><MasarCompanion /></Guard></Suspense>

      {/* Interactive Tour System - Lazy loaded */}
      <Suspense fallback={null}>
        <Guard scope="widget"><TourEngine /></Guard>
      </Suspense>

      {/* PWA Install Prompt */}
      <Suspense fallback={null}><Guard scope="widget"><PWAPrompt /></Guard></Suspense>

      {/* Cookie consent banner + reopenable preferences (gates optional trackers) */}
      <CookieConsentBanner />

    </>
  );
}

const App = () => {
  return (
  <MotionRoot>
  <HelmetProvider>
  <QueryClientProvider client={queryClient}>
    <ThemeProvider>
        <AuthProvider>
          <TourProvider>
            <TooltipProvider>
              <Toaster />
              <Sonner />
              <BrowserRouter>
                <CookieConsentProvider>
                  <CurrencyProvider>
                    <Guard><AppContent /></Guard>
                  </CurrencyProvider>
                </CookieConsentProvider>
              </BrowserRouter>
            </TooltipProvider>
          </TourProvider>
        </AuthProvider>
    </ThemeProvider>
  </QueryClientProvider>
  </HelmetProvider>
  </MotionRoot>
  );
};

export default App;
