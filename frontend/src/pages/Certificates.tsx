import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { useTranslation } from 'react-i18next';
import { Link } from 'react-router-dom';
import { certificatesApi, programsApi, Certificate } from '@/api';
import { Button } from '@/components/ui/button';
import { Card, CardContent } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import {
  Award,
  Download,
  Share2,
  ExternalLink,
  Calendar,
  Trophy,
  Clock,
  Star,
  FileText,
} from 'lucide-react';
import { motion } from 'framer-motion';
import { toast } from 'sonner';
import SEO from '@/components/SEO';

export default function Certificates() {
  const { t } = useTranslation();
  const [filterCourse, setFilterCourse] = useState<string>('all');

  const { data: certificates, isLoading } = useQuery({
    queryKey: ['certificates'],
    queryFn: async () => {
      const response = await certificatesApi.fetchAll();
      const data = response.data as any;
      return (Array.isArray(data) ? data : data.results ?? []) as Certificate[];
    },
  });

  // Program certificates: a 404 (flag off) or any error just hides the section.
  const { data: programCerts } = useQuery({
    queryKey: ['certificates', 'programs'],
    queryFn: async () => (await programsApi.myCertificates()).data.results ?? [],
    retry: false,
  });
  const programRows = programCerts ?? [];

  const filteredCertificates = certificates?.filter((cert) =>
    filterCourse === 'all' ? true : cert.course.id.toString() === filterCourse
  );

  const uniqueCourses = certificates
    ? [...new Set(certificates.map((c) => c.course))].map((c) => c)
    : [];

  const handleDownload = async (cert: Certificate) => {
    try {
      const response = await certificatesApi.download(cert.id);
      const url = window.URL.createObjectURL(new Blob([response.data]));
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', `certificate-${cert.certificate_id}.pdf`);
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);
      toast.success(t('certificates.downloadSuccess'));
    } catch {
      toast.error(t('certificates.downloadError'));
    }
  };

  const handleShare = async (cert: Certificate) => {
    const shareUrl = `${window.location.origin}/certificates/verify/${cert.verification_code}`;
    if (navigator.share) {
      try {
        await navigator.share({
          title: `${t('certificates.certificate')} - ${cert.course.title}`,
          text: t('certificates.shareText', { course: cert.course.title }),
          url: shareUrl,
        });
      } catch {
        navigator.clipboard.writeText(shareUrl);
        toast.success(t('certificates.linkCopied'));
      }
    } else {
      navigator.clipboard.writeText(shareUrl);
      toast.success(t('certificates.linkCopied'));
    }
  };

  const formatDate = (dateStr: string) => {
    return new Date(dateStr).toLocaleDateString(undefined, {
      year: 'numeric',
      month: 'long',
      day: 'numeric',
    });
  };

  if (isLoading) {
    return (
      <div className="flex items-center justify-center min-h-[60vh]">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary"></div>
      </div>
    );
  }

  return (
    <>
      <SEO
        title={t('certificates.pageTitle')}
        description={t('certificates.seoDescription', 'View and download your earned certificates. Share your achievements with employers and on social media.')}
        url="/certificates"
      />

      <div className="container mx-auto px-4 py-8">
        {/* Header */}
        <div className="mb-8">
          <div className="flex items-center gap-3 mb-2">
            <div className="p-2 bg-primary/10 rounded-lg">
              <Award className="h-6 w-6 text-primary" />
            </div>
            <h1 className="text-3xl font-bold">{t('certificates.title')}</h1>
          </div>
          <p className="text-muted-foreground">{t('certificates.subtitle')}</p>
        </div>

        {/* Filters */}
        {certificates && certificates.length > 0 && (
          <div className="flex flex-wrap gap-4 mb-6">
            <Select value={filterCourse} onValueChange={setFilterCourse}>
              <SelectTrigger className="w-[250px]">
                <SelectValue placeholder={t('certificates.filterByCourse')} />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">{t('certificates.allCourses')}</SelectItem>
                {uniqueCourses.map((course) => (
                  <SelectItem key={course.id} value={course.id.toString()}>
                    {course.title}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
        )}

        {/* Certificates Grid */}
        {filteredCertificates && filteredCertificates.length > 0 ? (
          <div className="earned-certificates grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6" data-tour="certificates">
            {filteredCertificates.map((cert, index) => (
              <motion.div
                key={cert.id}
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: index * 0.1 }}
              >
                <Card className="overflow-hidden hover:shadow-lg transition-shadow group">
                  {/* Certificate Preview */}
                  <div className="relative h-48 bg-gradient-to-br from-primary/20 via-primary/10 to-secondary/20 flex items-center justify-center">
                    <div className="absolute inset-0 opacity-10">
                      <div className="absolute top-4 start-4">
                        <Trophy className="h-12 w-12 text-primary" />
                      </div>
                      <div className="absolute bottom-4 end-4">
                        <Star className="h-8 w-8 text-primary" />
                    </div>
                    </div>
                    <div className="text-center z-10">
                      <Award className="h-16 w-16 text-primary mx-auto mb-2" />
                      <p className="text-sm font-medium text-muted-foreground">
                        {cert.course.title}
                      </p>
                    </div>
                    <Badge className="absolute top-3 end-3" variant="secondary">
                      <FileText className="h-3 w-3 me-1" />
                      {cert.certificate_id.slice(0, 8)}
                    </Badge>
                  </div>

                  <CardContent className="p-4">
                    <h3 className="font-semibold text-lg mb-3 line-clamp-1">
                      {cert.course.title}
                    </h3>

                    <div className="space-y-2 text-sm text-muted-foreground mb-4">
                      <div className="flex items-center gap-2">
                        <Calendar className="h-4 w-4" />
                        <span>{formatDate(cert.completion_date)}</span>
                      </div>
                      {cert.final_score !== null && (
                        <div className="flex items-center gap-2">
                          <Star className="h-4 w-4" />
                          <span>
                            {t('certificates.score')}: {cert.final_score}%
                          </span>
                        </div>
                      )}
                      <div className="flex items-center gap-2">
                        <Clock className="h-4 w-4" />
                        <span>
                          {Math.floor(cert.time_spent_minutes / 60)}h {cert.time_spent_minutes % 60}m
                        </span>
                      </div>
                    </div>

                    <div className="flex gap-2">
                      <Button
                        size="sm"
                        className="flex-1"
                        onClick={() => handleDownload(cert)}
                      >
                        <Download className="h-4 w-4 me-1" />
                        {t('certificates.download')}
                      </Button>
                      <Button
                        size="sm"
                        variant="outline"
                        onClick={() => handleShare(cert)}
                      >
                        <Share2 className="h-4 w-4" />
                      </Button>
                      <Link to={`/certificates/verify/${cert.verification_code}`}>
                        <Button size="sm" variant="ghost">
                          <ExternalLink className="h-4 w-4" />
                        </Button>
                      </Link>
                    </div>
                  </CardContent>
                </Card>
              </motion.div>
            ))}
          </div>
        ) : programRows.length > 0 ? null : (
          <div className="text-center py-16">
            <Award className="h-16 w-16 text-muted-foreground mx-auto mb-4" />
            <h3 className="text-xl font-semibold mb-2">{t('certificates.noCertificates')}</h3>
            <p className="text-muted-foreground mb-6">{t('certificates.completeCourse')}</p>
            <Link to="/courses">
              <Button>{t('certificates.browseCourses')}</Button>
            </Link>
          </div>
        )}

        {programRows.length > 0 && (
          <section className="mt-10" aria-labelledby="program-certificates" data-testid="program-certificates">
            <h2 id="program-certificates" className="text-xl font-semibold mb-4">
              {t(programRows.some((r) => r.kind === 'simulation') ? 'certificates.simulationSection' : 'certificates.programSection')}
            </h2>
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
              {programRows.map((row) => (
                <Card key={row.verification_code} className="overflow-hidden">
                  <CardContent className="p-4">
                    <div className="flex items-center gap-2 mb-2">
                      <Award className="h-5 w-5 text-primary" />
                      <h3 className="font-semibold line-clamp-1">{row.program_title}</h3>
                    </div>
                    {row.kind === 'simulation' && (
                      <Badge variant="secondary" className="mb-2" data-testid="cert-kind-simulation">
                        {t('certificates.kindSimulation')}
                      </Badge>
                    )}
                    <p className="text-sm text-muted-foreground flex items-center gap-2 mb-4">
                      <Calendar className="h-4 w-4" />
                      {formatDate(row.issued_at)}
                    </p>
                    <Link to={row.verify_path} className="text-sm font-medium text-primary underline">
                      {t('certificates.programView')}
                    </Link>
                  </CardContent>
                </Card>
              ))}
            </div>
          </section>
        )}
      </div>
    </>
  );
}