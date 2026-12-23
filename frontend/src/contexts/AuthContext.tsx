import React, { createContext, useContext, useState, useEffect, useCallback } from 'react';
import { authApi } from '@/api';
import { clearLearnerCaches } from '@/components/decks/deckOffline';

interface User {
  id: number;
  email: string;
  first_name: string;
  last_name: string;
  is_staff?: boolean;
  is_superuser?: boolean;
  profile?: { language?: string; language_set?: boolean };
  admin_language_enabled?: boolean;
}

interface AuthContextType {
  user: User | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (data: { email: string; password1: string; password2: string; first_name: string; last_name: string; age_confirmed: boolean }) => Promise<void>;
  logout: () => Promise<void>;
  forgotPassword: (email: string) => Promise<void>;
  resetPassword: (uid: string, token: string, newPassword: string) => Promise<void>;
  socialLogin: (provider: 'google' | 'github', tokenOrCode: string, ageConfirmed?: boolean) => Promise<void>;
  // Cognito login. NO screen calls this yet (Login uses /auth/login/); a future Cognito
  // login screen must show <AgeConfirmPrompt> on 'age_required' and call again with true.
  cognitoLogin: (email: string, password: string, ageConfirmed?: boolean) => Promise<'ok' | 'mfa' | 'age_required'>;
  // Used by MFAVerify.tsx and VerifyEmail.tsx.
  verifyMFA: (code: string) => Promise<void>;
  mfaChallenge: { challenge_name: string; session?: string; email?: string } | null;
  clearMFA: () => void;
  setMfaChallenge: (c: { challenge_name: string; session?: string; email?: string } | null) => void;
  verifyEmail: (email: string, code: string) => Promise<void>;
  resendCode: (email: string) => Promise<void>;
  pendingVerificationEmail: string | null;
  clearPendingVerification: () => void;
}

const PENDING_KEY = 'pendingVerificationEmail';

const AuthContext = createContext<AuthContextType | null>(null);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [mfaChallenge, setMfaChallenge] = useState<AuthContextType['mfaChallenge']>(null);
  const [pendingVerificationEmail, setPendingEmail] = useState<string | null>(() => {
    try {
      return sessionStorage.getItem(PENDING_KEY);
    } catch {
      return null;
    }
  });

  // Keeps the pending email across a reload (sessionStorage), not across tabs.
  const setPendingState = (email: string | null) => {
    setPendingEmail(email);
    try {
      if (email) sessionStorage.setItem(PENDING_KEY, email);
      else sessionStorage.removeItem(PENDING_KEY);
    } catch {
      /* storage blocked: keep state only */
    }
  };

  const fetchUser = useCallback(async () => {
    try {
      const { data } = await authApi.getUser();
      setUser(data);
    } catch {
      setUser(null);
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchUser();
  }, [fetchUser]);

  const login = async (email: string, password: string) => {
    await authApi.login(email, password);
    await fetchUser();
  };

  const register = async (data: { email: string; password1: string; password2: string; first_name: string; last_name: string; age_confirmed: boolean }) => {
    await authApi.register(data);
    await fetchUser();
  };

  const logout = async () => {
    try {
      await authApi.logout();
    } finally {
      // Runs even if the logout request fails: saved decks and cached API replies must not outlive the session.
      await clearLearnerCaches().catch(() => undefined);
    }
    setUser(null);
  };

  const forgotPassword = async (email: string) => {
    await authApi.forgotPassword(email);
  };

  const resetPassword = async (uid: string, token: string, newPassword: string) => {
    await authApi.resetPassword(uid, token, newPassword, newPassword);
  };

  const verifyEmail = async (email: string, code: string) => {
    await authApi.verifyEmail(email, code);
    setPendingState(null);
  };

  const resendCode = async (email: string) => {
    await authApi.resendCode(email);
  };

  const clearPendingVerification = () => setPendingState(null);

  const clearMFA = () => setMfaChallenge(null);

  // shortcut: nothing calls setMfaChallenge yet, because /auth/login/ never returns a
  // Cognito challenge. Wire it when the Login page uses the Cognito login.
  const verifyMFA = async (code: string) => {
    if (!mfaChallenge || !mfaChallenge.session || !mfaChallenge.email) {
      throw new Error('No MFA session active. Please sign in again.');
    }
    await authApi.verifyMFA({
      session: mfaChallenge.session,
      code,
      email: mfaChallenge.email,
      challenge_name: mfaChallenge.challenge_name,
    });
    setMfaChallenge(null);
    await fetchUser();
  };

  const cognitoLogin = async (email: string, password: string, ageConfirmed = false) => {
    try {
      const { data } = await authApi.cognitoLogin(email, password, ageConfirmed);
      if (data?.mfa_required) {
        setMfaChallenge({ challenge_name: data.challenge_name, session: data.session, email: data.email });
        return 'mfa' as const;
      }
    } catch (err: any) {
      if (err?.response?.status === 400 && err.response?.data?.code === 'age_confirmation_required') {
        return 'age_required' as const;
      }
      throw err;
    }
    await fetchUser();
    return 'ok' as const;
  };

  const socialLogin = async (provider: 'google' | 'github', tokenOrCode: string, ageConfirmed = false) => {
    if (provider === 'google') {
      await authApi.googleLogin(tokenOrCode, ageConfirmed);
    } else {
      await authApi.githubLogin(tokenOrCode, ageConfirmed);
    }
    await fetchUser();
  };

  return (
    <AuthContext.Provider value={{
      user,
      isAuthenticated: !!user,
      isLoading,
      login,
      register,
      logout,
      forgotPassword,
      resetPassword,
      socialLogin,
      cognitoLogin,
      verifyEmail,
      resendCode,
      pendingVerificationEmail,
      clearPendingVerification,
      verifyMFA,
      mfaChallenge,
      clearMFA,
      setMfaChallenge,
    }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used within AuthProvider');
  return ctx;
}
