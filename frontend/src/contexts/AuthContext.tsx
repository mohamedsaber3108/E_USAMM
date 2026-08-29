import React, { createContext, useContext, useState, useEffect, useCallback } from 'react';
import { authApi } from '@/api';

interface User {
  id: number;
  email: string;
  first_name: string;
  last_name: string;
  is_staff?: boolean;
  is_superuser?: boolean;
}

interface MFAChallenge {
  session: string;
  challenge_name: string;
  email: string;
}

interface AuthContextType {
  user: User | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  mfaChallenge: MFAChallenge | null;
  pendingVerificationEmail: string | null;
  login: (email: string, password: string) => Promise<void>;
  register: (data: { email: string; password1: string; password2: string; first_name: string; last_name: string }) => Promise<void>;
  logout: () => Promise<void>;
  verifyEmail: (email: string, code: string) => Promise<void>;
  resendCode: (email: string) => Promise<void>;
  verifyMFA: (code: string) => Promise<void>;
  forgotPassword: (email: string) => Promise<void>;
  resetPassword: (email: string, code: string, newPassword: string) => Promise<void>;
  clearMFA: () => void;
  clearPendingVerification: () => void;
}

const AuthContext = createContext<AuthContextType | null>(null);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [mfaChallenge, setMfaChallenge] = useState<MFAChallenge | null>(null);
  const [pendingVerificationEmail, setPendingVerificationEmail] = useState<string | null>(null);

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
    const { data } = await authApi.login(email, password);

    if (data.requires_verification) {
      setPendingVerificationEmail(data.email);
      throw { requiresVerification: true, email: data.email };
    }

    if (data.mfa_required) {
      setMfaChallenge({
        session: data.session,
        challenge_name: data.challenge_name,
        email: data.email,
      });
      throw { mfaRequired: true };
    }

    await fetchUser();
  };

  const register = async (data: { email: string; password1: string; password2: string; first_name: string; last_name: string }) => {
    await authApi.register(data);
    setPendingVerificationEmail(data.email);
  };

  const verifyEmail = async (email: string, code: string) => {
    await authApi.verifyEmail(email, code);
    setPendingVerificationEmail(null);
  };

  const resendCode = async (email: string) => {
    await authApi.resendCode(email);
  };

  const verifyMFA = async (code: string) => {
    if (!mfaChallenge) throw new Error('No MFA challenge active');
    await authApi.verifyMFA({
      session: mfaChallenge.session,
      code,
      email: mfaChallenge.email,
      challenge_name: mfaChallenge.challenge_name,
    });
    setMfaChallenge(null);
    await fetchUser();
  };

  const forgotPassword = async (email: string) => {
    await authApi.forgotPassword(email);
  };

  const resetPassword = async (email: string, code: string, newPassword: string) => {
    await authApi.resetPassword(email, code, newPassword);
  };

  const logout = async () => {
    await authApi.logout();
    setUser(null);
    setMfaChallenge(null);
    setPendingVerificationEmail(null);
  };

  const clearMFA = () => setMfaChallenge(null);
  const clearPendingVerification = () => setPendingVerificationEmail(null);

  return (
    <AuthContext.Provider value={{
      user,
      isAuthenticated: !!user,
      isLoading,
      mfaChallenge,
      pendingVerificationEmail,
      login,
      register,
      logout,
      verifyEmail,
      resendCode,
      verifyMFA,
      forgotPassword,
      resetPassword,
      clearMFA,
      clearPendingVerification,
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
