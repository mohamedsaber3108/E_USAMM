import { useParams } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { useTranslation } from 'react-i18next';
import { Helmet } from 'react-helmet-async';
import { certificatesApi, programsApi } from '@/api';
import { Card, CardContent } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import {
  Award,
  CheckCircle,
  XCircle,
  Calendar,
  User,
  BookOpen,
  Clock,
  Star,
  Shield,
  AlertTriangle,
} from 'lucide-react';
import { motion } from 'framer-motion';

export default function CertificateVerify() {
  const { certificate_id } = useParams<{ certificate_id: string }>();
  const { t, i18n } = useTranslation();

  const { data: verification, isLoading: courseLoading, error } = useQuery({
    queryKey: ['certificate-verify', certificate_id],
    queryFn: async () => {
      const response = await certificatesApi.verify(certificate_id!);
      return response.data;
    },
    enabled: !!certificate_id,
    retry: false,
  });

  // Not a course certificate: ask the programs API (404 while that flag is off).
  // The API sends `verified` (false for a revoked certificate). `valid` is the old name.
  const isVerified = (verification?.verified ?? verification?.valid) === true;
  const courseFailed = !courseLoading && (!!error || !isVerified);
  const programQuery = useQuery({
    queryKey: ['program-certificate-verify', certificate_id],
    queryFn: async () => (await programsApi.verifyCertificate(certificate_id!)).data,
    enabled: !!certificate_id && courseFailed,
    retry: false,
  });
  const isLoading = courseLoading || (courseFailed && programQuery.isPending);
  // A revoked program certificate answers 200 with status "revoked" and the same printed fields (RQ-082).
  const programRevoked = programQuery.data?.status === 'revoked';
  const programCert =
    programQuery.data?.valid || programRevoked ? programQuery.data?.certificate ?? undefined : undefined;
  const isAr = i18n.language === 'ar';

  const formatDate = (dateStr: string) => {
    return new Date(dateStr).toLocaleDateString(undefined, {
      year: 'numeric',
      month: 'long',
      day: 'numeric',
    });
  };

  if (isLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gradient-to-b from-background to-muted/30">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary mx-auto mb-4"></div>
          <p className="text-muted-foreground">{t('certificates.verifying')}</p>
        </div>
      </div>
    );
  }

  if (programCert) {
    return (
      <div className="min-h-screen bg-gradient-to-b from-background to-muted/30 py-8 px-4" data-testid="program-verify">
        <Helmet>
          <title>{t('certificates.verifyTitle')} - {programCert.program_title} | E-USAM</title>
          <meta name="robots" content="noindex" />
        </Helmet>
        <div className="container mx-auto max-w-2xl">
          <div className="flex justify-center mb-6">
            {programRevoked ? (
              <Badge className="bg-red-500/10 text-red-700 border-red-500/30 px-4 py-2 text-sm" data-testid="program-verify-revoked">
                <XCircle className="h-4 w-4 me-2" />
                {t('programCerts.verifyRevokedTitle')}
              </Badge>
            ) : (
              <Badge className="bg-green-500/10 text-green-600 border-green-500/20 px-4 py-2 text-sm">
                <CheckCircle className="h-4 w-4 me-2" />
                {t('certificates.validCertificate')}
              </Badge>
            )}
          </div>
          {programRevoked && (
            <p role="alert" className="mb-4 text-center text-sm text-red-700" data-testid="program-verify-revoked-note">
              {(isAr ? programQuery.data?.message_ar : programQuery.data?.message_en) || t('programCerts.verifyRevokedBody')}
            </p>
          )}
          <Card className="overflow-hidden shadow-xl">
            <div
              className="bg-gradient-to-r from-primary to-primary/80 text-primary-foreground p-8 text-center"
              data-testid="program-verify-header"
              style={
                programCert.kind === 'simulation' && /^#[0-9A-Fa-f]{6}$/.test(programCert.accent_color ?? '')
                  ? { background: programCert.accent_color as string }
                  : undefined
              }
            >
              <Award className="h-8 w-8 mx-auto mb-3" />
              <h1 className="text-3xl font-bold">
                {t(programCert.kind === 'simulation' ? 'certificates.simulationVerifyTitle' : 'certificates.programVerifyTitle')}
              </h1>
            </div>
            <CardContent className="p-8 text-center">
              <p className="text-sm text-muted-foreground mb-2">{t('certificates.recipient')}</p>
              <h2 className="text-2xl font-bold text-primary mb-6">{programCert.recipient_name}</h2>
              <p className="text-sm text-muted-foreground mb-2">
                {t(programCert.kind === 'simulation' ? 'certificates.simulationCertifies' : 'certificates.programCertifies')}
              </p>
              <h3 className="text-xl font-semibold mb-6">{programCert.program_title}</h3>
              <p className="text-sm text-muted-foreground">
                {t('certificates.issuedDate')}: {formatDate(programCert.issued_at)}
              </p>
              <p className="mt-4 text-sm text-muted-foreground font-mono break-all" dir="ltr">
                {programCert.verification_code}
              </p>
            </CardContent>
          </Card>
        </div>
      </div>
    );
  }

  if (error || !verification || !isVerified || !verification.certificate) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gradient-to-b from-background to-muted/30 p-4">
        <Helmet>
          <title>{t('certificates.verifyTitle')} | E-USAM</title>
        </Helmet>
        <motion.div
          initial={{ opacity: 0, scale: 0.95 }}
          animate={{ opacity: 1, scale: 1 }}
          className="max-w-md w-full"
        >
          <Card className="border-destructive/50">
            <CardContent className="pt-8 pb-8 text-center">
              <div className="w-20 h-20 rounded-full bg-destructive/10 flex items-center justify-center mx-auto mb-6">
                <XCircle className="h-10 w-10 text-destructive" />
              </div>
              <h1 className="text-2xl font-bold mb-2">{t('certificates.invalidTitle')}</h1>
              <p className="text-muted-foreground mb-6">
                {verification?.message || t('certificates.invalidMessage')}
              </p>
              <div className="flex items-center justify-center gap-2 text-sm text-muted-foreground">
                <AlertTriangle className="h-4 w-4" />
                <span>{t('certificates.contactSupport')}</span>
              </div>
            </CardContent>
          </Card>
        </motion.div>
      </div>
    );
  }

  const cert = verification.certificate;
  // Flat fields from the API first, then the old nested ones.
  const recipient = cert.user_name || `${cert.user?.first_name ?? ''} ${cert.user?.last_name ?? ''}`.trim();
  const courseTitle = cert.course_title ?? cert.course?.title ?? '';
  const code = cert.verification_code ?? certificate_id ?? '';
  const hasScore = cert.final_score !== null && cert.final_score !== undefined;
  const hasTime = typeof cert.time_spent_minutes === 'number';
  const hasXp = typeof cert.total_xp_earned === 'number';

  return (
    <>
      <Helmet>
        <title>{t('certificates.verifyTitle')} - {courseTitle} | E-USAM</title>
      </Helmet>

      <div className="min-h-screen bg-gradient-to-b from-background to-muted/30 py-8 px-4">
        <div className="container mx-auto max-w-4xl">
          {/* Valid Badge */}
          <motion.div
            initial={{ opacity: 0, y: -20 }}
            animate={{ opacity: 1, y: 0 }}
            className="flex justify-center mb-6"
          >
            <Badge className="bg-green-500/10 text-green-600 border-green-500/20 px-4 py-2 text-sm">
              <CheckCircle className="h-4 w-4 me-2" />
              {t('certificates.validCertificate')}
            </Badge>
          </motion.div>

          {/* Certificate Card */}
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.1 }}
          >
            <Card className="overflow-hidden shadow-xl">
              {/* Certificate Header */}
              <div className="bg-gradient-to-r from-primary to-primary/80 text-primary-foreground p-8 text-center">
                <div className="flex justify-center mb-4">
                  <div className="w-16 h-16 rounded-full bg-white/10 flex items-center justify-center">
                    <Award className="h-8 w-8" />
                  </div>
                </div>
                <h1 className="text-3xl font-bold mb-2">{t('certificates.certificateOfCompletion')}</h1>
                <p className="text-primary-foreground/80">{t('certificates.thisCertifies')}</p>
              </div>

              {/* Certificate Body */}
              <CardContent className="p-8">
                {/* Recipient Name */}
                <div className="text-center mb-8">
                  <p className="text-sm text-muted-foreground mb-2">{t('certificates.recipient')}</p>
                  <h2 className="text-3xl font-bold text-primary">
                    {recipient}
                  </h2>
                </div>

                {/* Course Info */}
                <div className="text-center mb-8">
                  <p className="text-sm text-muted-foreground mb-2">{t('certificates.hasCompleted')}</p>
                  <h3 className="text-xl font-semibold">{courseTitle}</h3>
                </div>

                {/* Stats Grid */}
                <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-8">
                  <div className="text-center p-4 rounded-lg bg-muted/50">
                    <Calendar className="h-5 w-5 mx-auto mb-2 text-muted-foreground" />
                    <p className="text-xs text-muted-foreground mb-1">{t('certificates.issuedDate')}</p>
                    <p className="font-semibold text-sm">{formatDate(cert.completion_date)}</p>
                  </div>
                  {hasScore && (
                    <div className="text-center p-4 rounded-lg bg-muted/50">
                      <Star className="h-5 w-5 mx-auto mb-2 text-muted-foreground" />
                      <p className="text-xs text-muted-foreground mb-1">{t('certificates.score')}</p>
                      <p className="font-semibold text-sm">{cert.final_score}%</p>
                    </div>
                  )}
                  {hasTime && (
                    <div className="text-center p-4 rounded-lg bg-muted/50">
                      <Clock className="h-5 w-5 mx-auto mb-2 text-muted-foreground" />
                      <p className="text-xs text-muted-foreground mb-1">{t('certificates.timeSpent')}</p>
                      <p className="font-semibold text-sm">
                        {Math.floor(cert.time_spent_minutes! / 60)}h {cert.time_spent_minutes! % 60}m
                      </p>
                    </div>
                  )}
                  {hasXp && (
                    <div className="text-center p-4 rounded-lg bg-muted/50">
                      <Award className="h-5 w-5 mx-auto mb-2 text-muted-foreground" />
                      <p className="text-xs text-muted-foreground mb-1">{t('certificates.xpEarned')}</p>
                      <p className="font-semibold text-sm">{cert.total_xp_earned} XP</p>
                    </div>
                  )}
                </div>

                {/* Verification Info */}
                <div className="border-t pt-6">
                  <div className="flex flex-wrap items-center justify-between gap-4">
                    <div className="flex items-center gap-2">
                      <Shield className="h-5 w-5 text-green-500" />
                      <span className="text-sm text-muted-foreground">
                        {t('certificates.verifiedOn')} {formatDate(new Date().toISOString())}
                      </span>
                    </div>
                    <div className="text-sm text-muted-foreground">
                      <span className="font-mono" dir="ltr">{code}</span>
                    </div>
                  </div>
                </div>
              </CardContent>
            </Card>
          </motion.div>

          {/* Additional Info */}
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            transition={{ delay: 0.3 }}
            className="mt-6 text-center text-sm text-muted-foreground"
          >
            <div className="flex flex-wrap items-center justify-center gap-4">
              {cert.user?.email && (
                <div className="flex items-center gap-1">
                  <User className="h-4 w-4" />
                  <span>{t('certificates.issuedTo')}: {cert.user.email}</span>
                </div>
              )}
              {cert.course?.slug && (
                <div className="flex items-center gap-1">
                  <BookOpen className="h-4 w-4" />
                  <span>{t('certificates.courseId')}: {cert.course.slug}</span>
                </div>
              )}
            </div>
          </motion.div>
        </div>
      </div>
    </>
  );
}