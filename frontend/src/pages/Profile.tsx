import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { useTranslation } from 'react-i18next';
import { useAuth } from '@/contexts/AuthContext';
import { useTheme } from '@/contexts/ThemeContext';
import { useNavigate } from 'react-router-dom';
import { authApi, analyticsApi, certificatesApi, badgesApi, bundlesApi } from '@/api';
import SEO from '@/components/SEO';
import client from '@/api/client';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge as UIBadge } from '@/components/ui/badge';
import { Switch } from '@/components/ui/switch';
import { Separator } from '@/components/ui/separator';
import { Avatar, AvatarFallback, AvatarImage } from '@/components/ui/avatar';
import { 
  User, 
  Mail, 
  Shield, 
  Trophy, 
  Award, 
  Settings, 
  Globe, 
  Moon, 
  Bell,
  ChevronRight,
  Download,
  ExternalLink,
  Lock,
  Key,
  CheckCircle
} from 'lucide-react';

import LoadingSpinner from '@/components/LoadingSpinner';
import LeaderboardOptOutSwitch from '@/components/LeaderboardOptOutSwitch';
import MotionDataSection from '@/components/MotionDataSection';
import { motionDataEnabled } from '@/lib/motionData';
import { useState } from 'react';
import { toast } from 'sonner';
import { AlertDialog, AlertDialogAction, AlertDialogCancel, AlertDialogContent, AlertDialogDescription, AlertDialogFooter, AlertDialogHeader, AlertDialogTitle } from '@/components/ui/alert-dialog';

// Level names mapping
const levelNames: Record<number, string> = {
  1: 'Explorer',
  2: 'Learner',
  3: 'Practitioner',
  4: 'Builder',
  5: 'Specialist',
  6: 'Expert',
  7: 'Mentor',
  8: 'Master',
  9: 'Pioneer',
  10: 'Luminary',
};

// Level colors
const levelColors: Record<number, string> = {
  1: 'text-gray-600',
  2: 'text-green-600',
  3: 'text-blue-600',
  4: 'text-purple-600',
  5: 'text-amber-600',
  6: 'text-rose-600',
  7: 'text-teal-600',
  8: 'text-indigo-600',
  9: 'text-pink-600',
  10: 'text-yellow-600',
};

// XP thresholds for each level
const levelThresholds: Record<number, number> = {
  1: 0,
  2: 500,
  3: 1500,
  4: 3500,
  5: 7000,
  6: 12000,
  7: 20000,
  8: 32000,
  9: 50000,
  10: 75000,
};

// Calculate progress to next level
function calculateLevelProgress(totalXp: number): { currentLevel: number; progress: number; xpToNext: number } {
  let currentLevel = 1;
  for (let lvl = 10; lvl >= 1; lvl--) {
    if (totalXp >= levelThresholds[lvl]) {
      currentLevel = lvl;
      break;
    }
  }
  
  const nextLevel = Math.min(currentLevel + 1, 10);
  const currentThreshold = levelThresholds[currentLevel];
  const nextThreshold = levelThresholds[nextLevel];
  const xpInLevel = totalXp - currentThreshold;
  const xpNeeded = nextThreshold - currentThreshold;
  const progress = nextLevel > currentLevel ? Math.min((xpInLevel / xpNeeded) * 100, 100) : 100;
  
  return { currentLevel, progress, xpToNext: nextThreshold - totalXp };
}

// Section wrapper component
function ProfileSection({ 
  title, 
  icon: Icon, 
  children,
  className = ''
}: { 
  title: string; 
  icon: React.ElementType; 
  children: React.ReactNode;
  className?: string;
}) {
  return (
    <Card className={`overflow-hidden ${className}`}>
      <CardHeader className="pb-4">
        <CardTitle className="flex items-center gap-2 text-lg">
          <Icon className="h-5 w-5 text-primary" />
          {title}
        </CardTitle>
      </CardHeader>
      <CardContent>
        {children}
      </CardContent>
    </Card>
  );
}

export default function Profile() {
  const { t, i18n } = useTranslation();
  const { user, isAuthenticated, isLoading: authLoading } = useAuth();
  const { theme, toggleTheme } = useTheme();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const isAr = i18n.language === 'ar';
  
  // Local state for preferences
  const [emailNotifications, setEmailNotifications] = useState(true);
  const [preferencesLoading, setPreferencesLoading] = useState(false);
  
  // Fetch user stats
  const { data: statsData, isLoading: statsLoading } = useQuery({
    queryKey: ['user-stats'],
    queryFn: () => analyticsApi.getMyStats(),
  });
  
  // Fetch user badges
  const { data: badgesData } = useQuery({
    queryKey: ['my-badges'],
    queryFn: () => badgesApi.fetchMyBadges(),
  });
  
  // Fetch certificates
  const { data: certificatesData, isLoading: certificatesLoading } = useQuery({
    queryKey: ['certificates'],
    queryFn: () => certificatesApi.fetchAll(),
  });

  // Fetch user's learning path bundles
  const { data: bundlesData, isLoading: bundlesLoading } = useQuery({
    queryKey: ['my-bundles'],
    queryFn: () => bundlesApi.fetchMyBundles(),
    enabled: isAuthenticated,
  });

  // Fetch full user profile
  const { data: profileData, isLoading: profileLoading } = useQuery({
    queryKey: ['user-profile'],
    queryFn: () => client.get('/auth/user/'),
  });
  
  // EDU-SEC-10: sign out on every device, then go to sign-in.
  const [confirmSignOutAll, setConfirmSignOutAll] = useState(false);
  const signOutAllMutation = useMutation({
    mutationFn: () => authApi.revokeAllSessions(),
    onSuccess: () => {
      queryClient.clear();
      window.location.assign('/login');
    },
    onError: (err: unknown) => {
      // An already-ended session answers 401: the visitor is signed out anyway, so go to sign-in.
      if ((err as { response?: { status?: number } })?.response?.status === 401) {
        queryClient.clear();
        window.location.assign('/login');
        return;
      }
      toast.error(t('profile.signOutEverywhere.failed'));
    },
  });

  // Update profile mutation
  const updateProfileMutation = useMutation({
    mutationFn: (data: { profile?: { language?: string; email_notifications?: boolean } }) =>
      client.patch('/auth/user/', data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['user-profile'] });
      toast.success(t('profile.preferencesSaved') || 'Preferences saved');
    },
    onError: () => {
      toast.error(t('profile.preferencesError') || 'Failed to save preferences');
    },
  });
  
  // Redirect if not authenticated
  if (authLoading) {
    return <LoadingSpinner />;
  }

  // Auth is enforced by <ProtectedRoute> in App.tsx; this is a defensive
  // fallback that renders nothing rather than navigating during render.
  if (!isAuthenticated) {
    return null;
  }
  
  const stats = statsData?.data;
  const badges = badgesData?.data || [];
  const certificates = certificatesData?.data || [];
  const profile = profileData?.data;
  const userProfile = profile?.profile;

  // Extract bundles
  const bundlesResponse = bundlesData?.data;
  const bundles = Array.isArray(bundlesResponse) ? bundlesResponse : (bundlesResponse?.results || []);
  
  // Calculate level progress
  const levelInfo = stats ? calculateLevelProgress(stats.total_xp) : { currentLevel: 1, progress: 0, xpToNext: 500 };
  
  // Handle language change
  const handleLanguageChange = (lang: string) => {
    i18n.changeLanguage(lang);
    setPreferencesLoading(true);
    updateProfileMutation.mutate(
      { profile: { language: lang } },
      {
        onSettled: () => setPreferencesLoading(false),
      }
    );
  };
  
  // Handle theme change
  const handleThemeChange = (checked: boolean) => {
    if (theme !== (checked ? 'dark' : 'light')) {
      toggleTheme();
    }
  };
  
  // Handle notifications change
  const handleNotificationsChange = (checked: boolean) => {
    setEmailNotifications(checked);
    setPreferencesLoading(true);
    updateProfileMutation.mutate(
      { profile: { email_notifications: checked } },
      {
        onSettled: () => setPreferencesLoading(false),
      }
    );
  };
  
  // Get initials for avatar
  const getInitials = () => {
    if (user?.first_name && user?.last_name) {
      return `${user.first_name[0]}${user.last_name[0]}`.toUpperCase();
    }
    return user?.email?.[0]?.toUpperCase() || 'U';
  };
  
  const isLoading = statsLoading || profileLoading;
  
  return (
    <div className="container mx-auto px-4 py-8 max-w-4xl">
      {/* Header */}
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-gray-900 dark:text-white" dir={isAr ? 'rtl' : 'ltr'}>
          {t('nav.profile')}
        </h1>
        <p className="text-gray-600 dark:text-gray-300 mt-1" dir={isAr ? 'rtl' : 'ltr'}>
          {t('profile.subtitle') || 'Manage your account and preferences'}
        </p>
      </div>
      
      {isLoading ? (
        <LoadingSpinner />
      ) : (
        <div className="space-y-6">
          {/* Avatar & Basic Info Card */}
          <Card className="overflow-hidden">
            <CardContent className="pt-6">
              <div className="flex flex-col sm:flex-row items-center gap-6">
                {/* Avatar */}
                <div className="relative">
                  <Avatar className="h-24 w-24 border-4 border-primary/20">
                    <AvatarImage src={userProfile?.avatar_url} alt={user?.first_name} />
                    <AvatarFallback className="text-2xl font-bold bg-primary/10 text-primary">
                      {getInitials()}
                    </AvatarFallback>
                  </Avatar>
                  <div className="absolute -bottom-1 -end-1 bg-primary text-white rounded-full p-1.5">
                    <Award className="h-4 w-4" />
                  </div>
                </div>
                
                {/* Name & Level */}
                <div className="flex-1 text-center sm:text-start">
                  <h2 className="text-2xl font-bold text-gray-900 dark:text-white">
                    {user?.first_name} {user?.last_name}
                  </h2>
                  <p className="text-gray-500 dark:text-gray-400 flex items-center justify-center sm:justify-start gap-1 mt-1">
                    <Mail className="h-4 w-4" />
                    {user?.email}
                  </p>
                  
                  {/* Level Badge */}
                  <div className="mt-3 flex items-center justify-center sm:justify-start gap-2">
                    <UIBadge 
                      variant="outline" 
                      className={`${levelColors[levelInfo.currentLevel]} border-current px-3 py-1`}
                    >
                      <Trophy className="h-3.5 w-3.5 me-1.5" />
                      Level {levelInfo.currentLevel} - {levelNames[levelInfo.currentLevel]}
                    </UIBadge>
                    <UIBadge variant="secondary" className="bg-amber-100 text-amber-700 dark:bg-amber-900/30 dark:text-amber-400">
                      {stats?.total_xp?.toLocaleString() || 0} XP
                    </UIBadge>
                  </div>
                </div>
                
                {/* Edit Profile Button */}
                <Button 
                  variant="outline" 
                  className="gap-2"
                  onClick={() => navigate('/profile/edit')}
                >
                  <User className="h-4 w-4" />
                  {t('profile.editProfile') || 'Edit Profile'}
                </Button>
              </div>
              
              {/* Level Progress Bar */}
              {levelInfo.currentLevel < 10 && (
                <div className="mt-6 pt-6 border-t border-gray-200 dark:border-gray-700">
                  <div className="flex justify-between text-sm mb-2">
                    <span className="text-gray-600 dark:text-gray-400">
                      {t('profile.progressToNext') || 'Progress to next level'}
                    </span>
                    <span className="font-medium text-primary">
                      {levelInfo.xpToNext.toLocaleString()} XP {t('profile.remaining') || 'remaining'}
                    </span>
                  </div>
                  <div className="h-2.5 bg-gray-200 dark:bg-gray-700 rounded-full overflow-hidden">
                    <div 
                      className="h-full bg-gradient-to-r from-primary to-teal-500 rounded-full transition-all duration-500"
                      style={{ width: `${levelInfo.progress}%` }}
                    />
                  </div>
                </div>
              )}
            </CardContent>
          </Card>
          
          {/* Personal Info Section */}
          <ProfileSection title={t('profile.personalInfo') || 'Personal Information'} icon={User}>
            <div className="space-y-4">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <label className="text-sm text-gray-500 dark:text-gray-400">
                    {t('auth.firstName')}
                  </label>
                  <p className="font-medium text-gray-900 dark:text-white mt-1">
                    {user?.first_name || '—'}
                  </p>
                </div>
                <div>
                  <label className="text-sm text-gray-500 dark:text-gray-400">
                    {t('auth.lastName')}
                  </label>
                  <p className="font-medium text-gray-900 dark:text-white mt-1">
                    {user?.last_name || '—'}
                  </p>
                </div>
              </div>
              <Separator />
              <div>
                <label className="text-sm text-gray-500 dark:text-gray-400">
                  {t('auth.email')}
                </label>
                <p className="font-medium text-gray-900 dark:text-white mt-1 flex items-center gap-2">
                  {user?.email}
                  <UIBadge variant="secondary" className="text-xs bg-green-100 text-green-700 dark:bg-green-900/30 dark:text-green-400">
                    <CheckCircle className="h-3 w-3 me-1" />
                    {t('profile.verified') || 'Verified'}
                  </UIBadge>
                </p>
              </div>
            </div>
          </ProfileSection>
          
          {/* Security Section */}
          <ProfileSection title={t('profile.security') || 'Security'} icon={Shield}>
            <div className="space-y-4">
              <div className="flex items-center justify-between">
                <div>
                  <p className="font-medium text-gray-900 dark:text-white">
                    {t('profile.password') || 'Password'}
                  </p>
                  <p className="text-sm text-gray-500 dark:text-gray-400">
                    ••••••••••••
                  </p>
                </div>
                <Button 
                  variant="outline" 
                  size="sm"
                  className="gap-2"
                  onClick={() => navigate('/auth/password/reset')}
                >
                  <Key className="h-4 w-4" />
                  {t('profile.changePassword') || 'Change Password'}
                </Button>
              </div>
              <div className="flex items-center justify-between gap-4">
                <div>
                  <p className="font-medium text-gray-900 dark:text-white">{t('profile.signOutEverywhere.title')}</p>
                  <p className="text-sm text-gray-500 dark:text-gray-400">{t('profile.signOutEverywhere.hint')}</p>
                </div>
                <Button variant="outline" size="sm" className="shrink-0" onClick={() => setConfirmSignOutAll(true)} disabled={signOutAllMutation.isPending}>
                  {t('profile.signOutEverywhere.button')}
                </Button>
              </div>
              <AlertDialog open={confirmSignOutAll} onOpenChange={setConfirmSignOutAll}>
                <AlertDialogContent>
                  <AlertDialogHeader>
                    <AlertDialogTitle>{t('profile.signOutEverywhere.confirmTitle')}</AlertDialogTitle>
                    <AlertDialogDescription>{t('profile.signOutEverywhere.confirmBody')}</AlertDialogDescription>
                  </AlertDialogHeader>
                  <AlertDialogFooter>
                    <AlertDialogCancel>{t('profile.signOutEverywhere.cancel')}</AlertDialogCancel>
                    <AlertDialogAction onClick={() => signOutAllMutation.mutate()}>{t('profile.signOutEverywhere.confirm')}</AlertDialogAction>
                  </AlertDialogFooter>
                </AlertDialogContent>
              </AlertDialog>
            </div>
          </ProfileSection>
          
          {/* Achievements Section */}
          <ProfileSection title={t('profile.achievements') || 'Achievements'} icon={Trophy}>
            <div className="space-y-6">
              {/* Stats Grid */}
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
                <div className="text-center p-3 rounded-lg bg-primary/5">
                  <p className="text-2xl font-bold text-primary">{stats?.total_xp?.toLocaleString() || 0}</p>
                  <p className="text-xs text-gray-500 dark:text-gray-400">Total XP</p>
                </div>
                <div className="text-center p-3 rounded-lg bg-amber-500/10">
                  <p className="text-2xl font-bold text-amber-600">{levelInfo.currentLevel}</p>
                  <p className="text-xs text-gray-500 dark:text-gray-400">{t('leaderboard.level')}</p>
                </div>
                <div className="text-center p-3 rounded-lg bg-teal-500/10">
                  <p className="text-2xl font-bold text-teal-600">{stats?.courses_completed || 0}</p>
                  <p className="text-xs text-gray-500 dark:text-gray-400">{t('myLearning.completed')}</p>
                </div>
                <div className="text-center p-3 rounded-lg bg-rose-500/10">
                  <p className="text-2xl font-bold text-rose-600">{stats?.current_streak || 0}</p>
                  <p className="text-xs text-gray-500 dark:text-gray-400">🔥 {t('badges.progress')}</p>
                </div>
              </div>
              
              {/* Recent Badges */}
              {badges.length > 0 && (
                <div>
                  <h4 className="text-sm font-medium text-gray-700 dark:text-gray-300 mb-3">
                    {t('profile.recentBadges') || 'Recent Badges'} ({badges.length})
                  </h4>
                  <div className="flex flex-wrap gap-2">
                    {badges.slice(0, 6).map((userBadge) => (
                      <div 
                        key={userBadge.id}
                        className="flex items-center gap-2 px-3 py-1.5 rounded-full bg-gray-100 dark:bg-gray-800 border border-gray-200 dark:border-gray-700"
                      >
                        <span className="text-lg">{userBadge.badge.icon}</span>
                        <span className="text-sm font-medium text-gray-700 dark:text-gray-300">
                          {isAr ? userBadge.badge.title_ar : userBadge.badge.title}
                        </span>
                      </div>
                    ))}
                    {badges.length > 6 && (
                      <Button 
                        variant="ghost" 
                        size="sm" 
                        className="gap-1"
                        onClick={() => navigate('/badges')}
                      >
                        +{badges.length - 6} {t('common.viewMore')}
                        <ChevronRight className="h-4 w-4" />
                      </Button>
                    )}
                  </div>
                </div>
              )}
              
              {/* View All Badges */}
              <Button 
                variant="outline" 
                className="w-full gap-2"
                onClick={() => navigate('/badges')}
              >
                <Award className="h-4 w-4" />
                {t('profile.viewAllBadges') || 'View All Badges'}
                <ChevronRight className="h-4 w-4 ms-auto" />
              </Button>
            </div>
          </ProfileSection>

          {/* Learning Paths Section */}
          {bundles.length > 0 && (
            <ProfileSection
              title={isAr ? 'مساراتي التعليمية' : 'My Learning Paths'}
              icon={Trophy}
            >
              <div className="space-y-3">
                {bundles.map((bundle: any) => (
                  <div
                    key={bundle.id}
                    className="flex items-center justify-between p-4 rounded-lg border-2 border-teal-200 dark:border-teal-800 bg-gradient-to-br from-teal-50 to-cyan-50 dark:from-teal-900/20 dark:to-cyan-900/20 hover:shadow-md transition-all"
                  >
                    <div className="flex items-center gap-3 flex-1">
                      <div className="w-12 h-12 rounded-lg bg-gradient-to-br from-teal-500 to-cyan-600 flex items-center justify-center flex-shrink-0 shadow-md">
                        <Trophy className="h-6 w-6 text-white" />
                      </div>
                      <div className="flex-1 min-w-0">
                        <p className="font-semibold text-gray-900 dark:text-white">
                          {isAr ? bundle.title_ar || bundle.title : bundle.title}
                        </p>
                        <div className="flex items-center gap-3 mt-1">
                          <p className="text-sm text-gray-600 dark:text-gray-400">
                            {bundle.course_count} {isAr ? 'دورات' : 'courses'}
                          </p>
                          <div className="flex items-center gap-1">
                            <div className="h-1.5 w-24 bg-gray-200 dark:bg-gray-700 rounded-full overflow-hidden">
                              <div
                                className="h-full bg-gradient-to-r from-teal-500 to-cyan-600 rounded-full"
                                style={{ width: `${(bundle.enrolled_count / bundle.course_count) * 100}%` }}
                              />
                            </div>
                            <span className="text-xs text-teal-600 dark:text-teal-400 font-medium">
                              {bundle.enrolled_count}/{bundle.course_count}
                            </span>
                          </div>
                        </div>
                      </div>
                    </div>
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => navigate('/my-learning')}
                      className="shrink-0"
                    >
                      <ChevronRight className="h-4 w-4" />
                    </Button>
                  </div>
                ))}
                <Button
                  variant="outline"
                  className="w-full gap-2"
                  onClick={() => navigate('/my-learning')}
                >
                  <Trophy className="h-4 w-4" />
                  {isAr ? 'عرض جميع المسارات' : 'View All Learning Paths'}
                  <ChevronRight className="h-4 w-4 ms-auto" />
                </Button>
              </div>
            </ProfileSection>
          )}

          {/* Certificates Section */}
          <ProfileSection 
            title={t('profile.certificates') || 'Certificates'} 
            icon={Award}
          >
            {certificatesLoading ? (
              <div className="py-8 text-center">
                <LoadingSpinner />
              </div>
            ) : certificates.length > 0 ? (
              <div className="space-y-3">
                {certificates.map((cert) => (
                  <div 
                    key={cert.id}
                    className="flex items-center justify-between p-4 rounded-lg border border-gray-200 dark:border-gray-700 hover:bg-gray-50 dark:hover:bg-gray-800/50 transition-colors"
                  >
                    <div className="flex items-center gap-3">
                      <div className="w-12 h-12 rounded-lg bg-gradient-to-br from-primary/20 to-teal-500/20 flex items-center justify-center">
                        <Award className="h-6 w-6 text-primary" />
                      </div>
                      <div>
                        <p className="font-medium text-gray-900 dark:text-white">
                          {cert.course.title}
                        </p>
                        <p className="text-sm text-gray-500 dark:text-gray-400">
                          {new Date(cert.completion_date).toLocaleDateString()}
                        </p>
                      </div>
                    </div>
                    <div className="flex items-center gap-2">
                      <Button 
                        variant="ghost" 
                        size="icon"
                        onClick={() => window.open(cert.share_url, '_blank')}
                      >
                        <ExternalLink className="h-4 w-4" />
                      </Button>
                      <Button 
                        variant="outline" 
                        size="sm"
                        className="gap-2"
                        onClick={() => {
                          toast.info(t('profile.downloading') || 'Downloading certificate...');
                          certificatesApi.download(cert.id).then((response) => {
                            const url = window.URL.createObjectURL(new Blob([response.data as unknown as BlobPart]));
                            const link = document.createElement('a');
                            link.href = url;
                            link.setAttribute('download', `certificate-${cert.certificate_id}.pdf`);
                            document.body.appendChild(link);
                            link.click();
                            link.remove();
                            window.URL.revokeObjectURL(url);
                          });
                        }}
                      >
                        <Download className="h-4 w-4" />
                        {t('profile.download') || 'Download'}
                      </Button>
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <div className="text-center py-8">
                <div className="w-16 h-16 rounded-full bg-gray-100 dark:bg-gray-800 flex items-center justify-center mx-auto mb-4">
                  <Award className="h-8 w-8 text-gray-400" />
                </div>
                <p className="text-gray-500 dark:text-gray-400">
                  {t('profile.noCertificates') || 'No certificates yet'}
                </p>
                <p className="text-sm text-gray-400 dark:text-gray-500 mt-1">
                  {t('profile.completeCourses') || 'Complete courses to earn certificates'}
                </p>
              </div>
            )}
          </ProfileSection>
          
          {/* Preferences Section */}
          <ProfileSection title={t('profile.preferences') || 'Preferences'} icon={Settings}>
            <div className="space-y-6">
              {/* Language */}
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <Globe className="h-5 w-5 text-gray-500" />
                  <div>
                    <p className="font-medium text-gray-900 dark:text-white">
                      {t('profile.language') || 'Language'}
                    </p>
                    <p className="text-sm text-gray-500 dark:text-gray-400">
                      {isAr ? 'العربية' : 'English'}
                    </p>
                  </div>
                </div>
                <div className="flex gap-2">
                  <Button 
                    variant={i18n.language === 'en' ? 'default' : 'outline'}
                    size="sm"
                    onClick={() => handleLanguageChange('en')}
                    disabled={preferencesLoading}
                  >
                    English
                  </Button>
                  <Button 
                    variant={i18n.language === 'ar' ? 'default' : 'outline'}
                    size="sm"
                    onClick={() => handleLanguageChange('ar')}
                    disabled={preferencesLoading}
                  >
                    العربية
                  </Button>
                </div>
              </div>
              
              <Separator />
              
              {/* Theme */}
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <Moon className="h-5 w-5 text-gray-500" />
                  <div>
                    <p className="font-medium text-gray-900 dark:text-white">
                      {t('profile.darkMode') || 'Dark Mode'}
                    </p>
                    <p className="text-sm text-gray-500 dark:text-gray-400">
                      {theme === 'dark' ? t('profile.enabled') || 'Enabled' : t('profile.disabled') || 'Disabled'}
                    </p>
                  </div>
                </div>
                <Switch 
                  checked={theme === 'dark'}
                  onCheckedChange={handleThemeChange}
                />
              </div>
              
              <Separator />
              
              {/* Email Notifications */}
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <Bell className="h-5 w-5 text-gray-500" />
                  <div>
                    <p className="font-medium text-gray-900 dark:text-white">
                      {t('profile.emailNotifications') || 'Email Notifications'}
                    </p>
                    <p className="text-sm text-gray-500 dark:text-gray-400">
                      {t('profile.emailNotificationsDesc') || 'Receive updates about your progress'}
                    </p>
                  </div>
                </div>
                <Switch 
                  checked={emailNotifications}
                  onCheckedChange={handleNotificationsChange}
                  disabled={preferencesLoading}
                />
              </div>
            </div>
          </ProfileSection>

          {/* Privacy */}
          <ProfileSection title={t('profile.privacy')} icon={Shield}>
            <LeaderboardOptOutSwitch />
          </ProfileSection>

          {/* WT-40: Motion and data (build variable VITE_WT_MOTION_DATA; unset = no section) */}
          {motionDataEnabled() && (
            <ProfileSection title={t('wt40.title')} icon={Settings}>
              <MotionDataSection />
            </ProfileSection>
          )}
        </div>
      )}
    </div>
  );
}