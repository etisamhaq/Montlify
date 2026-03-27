import React, { useEffect, useState } from 'react';
import { BrowserRouter as Router, Routes, Route, useLocation } from 'react-router-dom';
import { QueryClientProvider } from '@tanstack/react-query';
import { Toaster } from 'react-hot-toast';
import { GoogleOAuthProvider } from '@react-oauth/google';
import { HelmetProvider } from 'react-helmet-async';
import { useAuthStore } from './store/authStore';
import { analytics, usePageTracking } from './services/analytics';
import { ThemeProvider } from './contexts/ThemeContext';
import { queryClient } from './services/queryClient';

// Pages
import HomePage from './pages/HomePage';
import LoginPage from './pages/LoginPage';
import RegisterPage from './pages/RegisterPage';
import DashboardPage from './pages/DashboardPage';
import ToolsPage from './pages/ToolsPage';
import ToolPage from './pages/ToolPage';
import ProfilePage from './pages/ProfilePage';
import PricingPage from './pages/PricingPage';
import AboutPage from './pages/AboutPage';
import ContactPage from './pages/ContactPage';
import BlogPage from './pages/BlogPage';
import BlogPostPage from './pages/BlogPostPage';
import FeaturesPage from './pages/FeaturesPage';
import PrivacyPage from './pages/PrivacyPage';
import TermsPage from './pages/TermsPage';
import NotFoundPage from './pages/NotFoundPage';
import HistoryPage from './pages/HistoryPage';
import ReferralPage from './pages/ReferralPage';
import ForgotPasswordPage from './pages/ForgotPasswordPage';
import ResetPasswordPage from './pages/ResetPasswordPage';
import VerifyEmailPage from './pages/VerifyEmailPage';
import WorkflowsPage from './pages/WorkflowsPage';
import TryToolsPage from './pages/TryToolsPage';
import SharedResultPage from './pages/SharedResultPage';
import ToolLandingPage from './pages/ToolLandingPage';
import ForPersonaPage from './pages/ForPersonaPage';
import MarketplacePage from './pages/MarketplacePage';
import MarketplaceToolDetailPage from './pages/MarketplaceToolDetailPage';
import AgentsPage from './pages/AgentsPage';
import AgentRunDetailPage from './pages/AgentRunDetailPage';
import CommunityPage from './pages/community/CommunityPage';
import PostDetailPage from './pages/community/PostDetailPage';
import NewPostPage from './pages/community/NewPostPage';
import EditPostPage from './pages/community/EditPostPage';
import MyPostsPage from './pages/community/MyPostsPage';
import SolutionAutomationPage from './pages/solutions/SolutionAutomationPage';
import SolutionAgentsPage from './pages/solutions/SolutionAgentsPage';
import SolutionOptimizationPage from './pages/solutions/SolutionOptimizationPage';
import RequestSuccessPage from './pages/solutions/RequestSuccessPage';
import MyServiceRequestsPage from './pages/solutions/MyServiceRequestsPage';
import AdminServiceRequestsPage from './pages/solutions/AdminServiceRequestsPage';

// Layouts
import MainLayout from './components/layouts/MainLayout';
import AuthLayout from './components/layouts/AuthLayout';

// Components
import PrivateRoute from './components/PrivateRoute';
import LoadingScreen from './components/LoadingScreen';
import ScrollToTop from './components/ScrollToTop';
import ErrorBoundary from './components/ErrorBoundary';
import { AppWithAnalytics } from './components/AppWithAnalytics';
import ChatBot from './components/ChatBot';

const GOOGLE_CLIENT_ID = process.env.REACT_APP_GOOGLE_CLIENT_ID || '';

// Hide ChatBot on auth pages where it's irrelevant
const ConditionalChatBot: React.FC = () => {
  const location = useLocation();
  const authPaths = ['/login', '/register', '/forgot-password', '/reset-password', '/verify-email'];
  if (authPaths.some(path => location.pathname.startsWith(path))) return null;
  return <ChatBot />;
};

function App() {
  const { fetchUser, user } = useAuthStore();
  const [isInitialized, setIsInitialized] = useState(false);

  useEffect(() => {
    fetchUser().finally(() => setIsInitialized(true));
  }, [fetchUser]);

  useEffect(() => {
    // Set user ID for analytics
    if (user?.id) {
      analytics.setUserId(user.id);
    }
  }, [user]);

  if (!isInitialized) {
    return <LoadingScreen />;
  }

  return (
    <HelmetProvider>
    <GoogleOAuthProvider clientId={GOOGLE_CLIENT_ID}>
    <QueryClientProvider client={queryClient}>
      <ThemeProvider>
        <Router>
          <ScrollToTop />
          <AppWithAnalytics>
            <ErrorBoundary>
            <div className="min-h-screen">
            <Toaster
            position="top-right"
            toastOptions={{
              duration: 4000,
              style: {
                background: '#363636',
                color: '#fff',
              },
              success: {
                style: {
                  background: '#10b981',
                },
              },
              error: {
                style: {
                  background: '#ef4444',
                },
              },
            }}
          />
          <Routes>
            {/* Public routes */}
            <Route element={<MainLayout />}>
              <Route path="/" element={<HomePage />} />
              <Route path="/pricing" element={<PricingPage />} />
              <Route path="/about" element={<AboutPage />} />
              <Route path="/contact" element={<ContactPage />} />
              <Route path="/blog" element={<BlogPage />} />
              <Route path="/blog/:slug" element={<BlogPostPage />} />
              <Route path="/features" element={<FeaturesPage />} />
              <Route path="/workflows" element={<WorkflowsPage />} />
              <Route path="/privacy" element={<PrivacyPage />} />
              <Route path="/terms" element={<TermsPage />} />
              <Route path="/try-tools" element={<TryToolsPage />} />
              <Route path="/shared/:shareId" element={<SharedResultPage />} />
              <Route path="/community" element={<CommunityPage />} />
              <Route path="/community/post/:slug" element={<PostDetailPage />} />

              {/* Solutions landing pages */}
              <Route path="/solutions/automation" element={<SolutionAutomationPage />} />
              <Route path="/solutions/agents" element={<SolutionAgentsPage />} />
              <Route path="/solutions/optimization" element={<SolutionOptimizationPage />} />
              <Route path="/solutions/request-success" element={<RequestSuccessPage />} />

              {/* SEO: Public tool landing pages — crawlable by Google */}
              <Route path="/tool/:slug" element={<ToolLandingPage />} />

              {/* SEO: Persona-based discovery pages */}
              <Route path="/for/:personaId" element={<ForPersonaPage />} />
            </Route>

            {/* Auth routes */}
            <Route element={<AuthLayout />}>
              <Route path="/login" element={<LoginPage />} />
              <Route path="/register" element={<RegisterPage />} />
              <Route path="/forgot-password" element={<ForgotPasswordPage />} />
              <Route path="/reset-password" element={<ResetPasswordPage />} />
              <Route path="/verify-email" element={<VerifyEmailPage />} />
            </Route>

            {/* Protected routes (authenticated tool interface) */}
            <Route element={<PrivateRoute />}>
              <Route element={<MainLayout />}>
                <Route path="/dashboard" element={<DashboardPage />} />
                <Route path="/tools" element={<ToolsPage />} />
                <Route path="/tools/:slug" element={<ToolPage />} />
                <Route path="/history" element={<HistoryPage />} />
                <Route path="/marketplace" element={<MarketplacePage />} />
                <Route path="/marketplace/:slug" element={<MarketplaceToolDetailPage />} />
                <Route path="/agents" element={<AgentsPage />} />
                <Route path="/agents/runs/:runId" element={<AgentRunDetailPage />} />
                <Route path="/referrals" element={<ReferralPage />} />
                <Route path="/profile" element={<ProfilePage />} />
                <Route path="/community/new" element={<NewPostPage />} />
                <Route path="/community/edit/:slug" element={<EditPostPage />} />
                <Route path="/community/my-posts" element={<MyPostsPage />} />
                <Route path="/solutions/my-requests" element={<MyServiceRequestsPage />} />
                <Route path="/admin/service-requests" element={<AdminServiceRequestsPage />} />
              </Route>
            </Route>

            {/* Catch all - 404 */}
            <Route element={<MainLayout />}>
              <Route path="*" element={<NotFoundPage />} />
            </Route>
          </Routes>
          <ConditionalChatBot />
          </div>
          </ErrorBoundary>
          </AppWithAnalytics>
        </Router>
      </ThemeProvider>
    </QueryClientProvider>
    </GoogleOAuthProvider>
    </HelmetProvider>
  );
}

export default App;