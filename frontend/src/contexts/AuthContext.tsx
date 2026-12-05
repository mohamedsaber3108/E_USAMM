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

interface AuthContextType {
  user: User | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (data: { email: string; password1: string; password2: string; first_name: string; last_name: string }) => Promise<void>;
  logout: () => Promise<void>;
  forgotPassword: (email: string) => Promise<void>;
  resetPassword: (uid: string, token: string, newPassword: string) => Promise<void>;
  socialLogin: (provider: 'google' | 'github', tokenOrCode: string) => Promise<void>;
  // Used by MFAVerify.tsx and VerifyEmail.tsx. AuthProvider does not provide these yet
  // (see the cast on the Provider value below). Types only; behaviour unchanged.
  verifyMFA: (code: string) => Promise<void>;
  mfaChallenge: { challenge_name: string; session?: string; email?: string } | null;
  clearMFA: () => void;
  verifyEmail: (email: string, code: string) => Promise<void>;
  resendCode: (email: string) => Promise<void>;
  pendingVerificationEmail: string | null;
  clearPendingVerification: () => void;
}

const AuthContext = createContext<AuthContextType | null>(null);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [isLoading, setIsLoading] = useState(true);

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

  const register = async (data: { email: string; password1: string; password2: string; first_name: string; last_name: string }) => {
    await authApi.register(data);
    await fetchUser();
  };

  const logout = async () => {
    await authApi.logout();
    setUser(null);
  };

  const forgotPassword = async (email: string) => {
    await authApi.forgotPassword(email);
  };

  const resetPassword = async (uid: string, token: string, newPassword: string) => {
    await authApi.resetPassword(uid, token, newPassword, newPassword);
  };

  const socialLogin = async (provider: 'google' | 'github', tokenOrCode: string) => {
    if (provider === 'google') {
      await authApi.googleLogin(tokenOrCode);
    } else {
      await authApi.githubLogin(tokenOrCode);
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
    } as AuthContextType}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used within AuthProvider');
  return ctx;
}
