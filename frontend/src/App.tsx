import { Suspense, lazy } from "react";
import { Toaster } from "@/components/ui/toaster";
import { Toaster as Sonner } from "@/components/ui/sonner";
import { TooltipProvider } from "@/components/ui/tooltip";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { BrowserRouter, Routes, Route } from "react-router-dom";
import { AnimatePresence } from "framer-motion";
import { AuthProvider } from "@/contexts/AuthContext";
import { Navbar } from "@/components/Navbar";
import { Footer } from "@/components/Footer";
import { PWAInstallPrompt } from "@/components/PWAInstallPrompt";
import { ErrorBoundary } from "@/components/ErrorBoundary";
import { CookieConsent } from "@/components/CookieConsent";
import { LoadingSpinner } from "@/components/LoadingSpinner";
import { useAnalyticsInit, usePageTracking } from "@/hooks/useAnalytics";

// Lazy load pages for code splitting
// This reduces the initial bundle size significantly
const Landing = lazy(() => import("./pages/Landing"));
const CourseCatalog = lazy(() => import("./pages/CourseCatalog"));
const CourseDetail = lazy(() => import("./pages/CourseDetail"));
const CoursePlayer = lazy(() => import("./pages/CoursePlayer"));
const MyLearning = lazy(() => import("./pages/MyLearning"));
const MyCertificates = lazy(() => import("./pages/MyCertificates"));
const VerifyCertificate = lazy(() => import("./pages/VerifyCertificate"));
const Login = lazy(() => import("./pages/Login"));
const Register = lazy(() => import("./pages/Register"));
const NotFound = lazy(() => import("./pages/NotFound"));
const Offline = lazy(() => import("./pages/Offline"));

// Page loading fallback component
function PageLoader() {
  return (
    <div className="min-h-screen flex items-center justify-center">
      <LoadingSpinner size="lg" />
    </div>
  );
}

// Analytics wrapper component
function AnalyticsWrapper() {
  useAnalyticsInit();
  usePageTracking();
  return null;
}

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 5 * 60 * 1000,
      retry: 2,
    },
  },
});

const App = () => (
  <QueryClientProvider client={queryClient}>
    <AuthProvider>
      <TooltipProvider>
        <Toaster />
        <Sonner />
        <BrowserRouter>
          {/* Analytics tracking */}
          <AnalyticsWrapper />

          {/* Skip to content link for keyboard users */}
          <a href="#main-content" className="skip-to-content">
            Skip to main content
          </a>
          <Navbar />
          <main
            id="main-content"
            className="min-h-screen"
            role="main"
            aria-label="Main content"
          >
            <AnimatePresence mode="wait">
              <Routes>
                {/* Public Pages - Landing, Auth */}
                <Route
                  path="/"
                  element={
                    <ErrorBoundary>
                      <Suspense fallback={<PageLoader />}>
                        <Landing />
                      </Suspense>
                    </ErrorBoundary>
                  }
                />
                <Route
                  path="/login"
                  element={
                    <ErrorBoundary>
                      <Suspense fallback={<PageLoader />}>
                        <Login />
                      </Suspense>
                    </ErrorBoundary>
                  }
                />
                <Route
                  path="/register"
                  element={
                    <ErrorBoundary>
                      <Suspense fallback={<PageLoader />}>
                        <Register />
                      </Suspense>
                    </ErrorBoundary>
                  }
                />

                {/* Course Pages - Catalog, Detail, Player */}
                <Route
                  path="/courses"
                  element={
                    <ErrorBoundary>
                      <Suspense fallback={<PageLoader />}>
                        <CourseCatalog />
                      </Suspense>
                    </ErrorBoundary>
                  }
                />
                <Route
                  path="/courses/:slug"
                  element={
                    <ErrorBoundary>
                      <Suspense fallback={<PageLoader />}>
                        <CourseDetail />
                      </Suspense>
                    </ErrorBoundary>
                  }
                />
                <Route
                  path="/player/:slug"
                  element={
                    <ErrorBoundary>
                      <Suspense fallback={<PageLoader />}>
                        <CoursePlayer />
                      </Suspense>
                    </ErrorBoundary>
                  }
                />

                {/* User Dashboard Pages */}
                <Route
                  path="/my-learning"
                  element={
                    <ErrorBoundary>
                      <Suspense fallback={<PageLoader />}>
                        <MyLearning />
                      </Suspense>
                    </ErrorBoundary>
                  }
                />
                <Route
                  path="/my-certificates"
                  element={
                    <ErrorBoundary>
                      <Suspense fallback={<PageLoader />}>
                        <MyCertificates />
                      </Suspense>
                    </ErrorBoundary>
                  }
                />

                {/* Certificate Verification */}
                <Route
                  path="/verify"
                  element={
                    <ErrorBoundary>
                      <Suspense fallback={<PageLoader />}>
                        <VerifyCertificate />
                      </Suspense>
                    </ErrorBoundary>
                  }
                />
                <Route
                  path="/verify/:code"
                  element={
                    <ErrorBoundary>
                      <Suspense fallback={<PageLoader />}>
                        <VerifyCertificate />
                      </Suspense>
                    </ErrorBoundary>
                  }
                />

                {/* Utility Pages */}
                <Route
                  path="/offline"
                  element={
                    <ErrorBoundary>
                      <Suspense fallback={<PageLoader />}>
                        <Offline />
                      </Suspense>
                    </ErrorBoundary>
                  }
                />
                <Route
                  path="*"
                  element={
                    <ErrorBoundary>
                      <Suspense fallback={<PageLoader />}>
                        <NotFound />
                      </Suspense>
                    </ErrorBoundary>
                  }
                />
              </Routes>
            </AnimatePresence>
          </main>
          <Footer />
          {/* PWA Install Prompt */}
          <PWAInstallPrompt />
          {/* Cookie Consent Banner */}
          <CookieConsent />
        </BrowserRouter>
      </TooltipProvider>
    </AuthProvider>
  </QueryClientProvider>
);

export default App;
