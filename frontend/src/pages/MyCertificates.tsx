import { useQuery } from "@tanstack/react-query";
import { useNavigate, Link } from "react-router-dom";
import { certificatesApi, Certificate } from "@/api";
import { useAuth } from "@/contexts/AuthContext";
import { Button } from "@/components/ui/button";
import { Navigate } from "react-router-dom";
import {
  Download,
  Share2,
  Award,
  Calendar,
  Trophy,
  CheckCircle,
} from "lucide-react";
import { useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { LoadingSpinner, CardSkeleton } from "@/components/LoadingSpinner";
import { ErrorMessage } from "@/components/ErrorBoundary";
import {
  staggerContainerVariants,
  staggerItemVariants,
  successMessageVariants,
} from "@/lib/animations";

export default function MyCertificates() {
  const { isAuthenticated, isLoading: authLoading } = useAuth();
  const navigate = useNavigate();
  const [copiedId, setCopiedId] = useState<string | null>(null);

  const { data, isLoading, error, refetch } = useQuery({
    queryKey: ["my-certificates"],
    queryFn: () => certificatesApi.getMyCertificates(),
    enabled: isAuthenticated,
  });

  const certificates: Certificate[] = data?.data || [];

  const handleDownload = async (cert: Certificate) => {
    try {
      const response = await certificatesApi.downloadCertificate(
        cert.certificate_id,
      );
      const url = window.URL.createObjectURL(new Blob([response.data]));
      const link = document.createElement("a");
      link.href = url;
      link.setAttribute("download", `certificate-${cert.certificate_id}.pdf`);
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);
    } catch (err) {
      console.error("Download failed:", err);
    }
  };

  const handleShare = async (cert: Certificate) => {
    const verificationUrl = `${window.location.origin}/verify/${cert.verification_code}`;
    try {
      await navigator.clipboard.writeText(verificationUrl);
      setCopiedId(cert.certificate_id);
      setTimeout(() => setCopiedId(null), 2000);
    } catch (err) {
      console.error("Copy failed:", err);
    }
  };

  if (authLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <LoadingSpinner size="lg" text="Loading..." />
      </div>
    );
  }

  if (!isAuthenticated) {
    return <Navigate to="/login?redirect=/my-certificates" replace />;
  }

  if (isLoading) {
    return (
      <div className="container mx-auto px-4 py-8">
        <h1 className="text-3xl font-bold text-gray-900 mb-2">
          My Certificates
        </h1>
        <p className="text-gray-600 mb-8">Your earned certificates</p>
        <CardSkeleton count={3} />
      </div>
    );
  }

  if (error) {
    return (
      <div className="container mx-auto px-4 py-16">
        <ErrorMessage
          title="Failed to Load Certificates"
          message="We couldn't load your certificates. Please check your connection and try again."
          onRetry={() => refetch()}
          retryText="Retry"
        />
      </div>
    );
  }

  return (
    <div className="container mx-auto px-4 py-8">
      <h1 className="text-3xl font-bold text-gray-900 mb-2">My Certificates</h1>
      <p className="text-gray-600 mb-8">
        Your earned certificates and achievements
      </p>

      {certificates.length === 0 ? (
        <div className="text-center py-16 bg-gray-50 rounded-xl">
          <Award className="w-16 h-16 text-gray-400 mx-auto mb-4" />
          <h3 className="text-xl font-semibold text-gray-900 mb-2">
            No certificates yet
          </h3>
          <p className="text-gray-500 mb-6">
            Complete a course to earn your first certificate!
          </p>
          <Link to="/courses">
            <Button className="bg-teal-700 hover:bg-teal-800">
              Browse Courses
            </Button>
          </Link>
        </div>
      ) : (
        <motion.div
          className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6"
          variants={staggerContainerVariants}
          initial="initial"
          animate="animate"
        >
          {certificates.map((cert) => (
            <CertificateCard
              key={cert.id}
              certificate={cert}
              onDownload={handleDownload}
              onShare={handleShare}
              isCopied={copiedId === cert.certificate_id}
            />
          ))}
        </motion.div>
      )}
    </div>
  );
}

function CertificateCard({
  certificate,
  onDownload,
  onShare,
  isCopied,
}: {
  certificate: Certificate;
  onDownload: (cert: Certificate) => void;
  onShare: (cert: Certificate) => void;
  isCopied: boolean;
}) {
  const statusColor =
    certificate.status === "active"
      ? "bg-green-100 text-green-800"
      : "bg-red-100 text-red-800";
  const scoreColor =
    certificate.percentage >= 90
      ? "text-green-600"
      : certificate.percentage >= 70
        ? "text-blue-600"
        : "text-gray-600";

  return (
    <motion.div
      className="bg-white rounded-xl border border-gray-200 overflow-hidden shadow-sm"
      variants={staggerItemVariants}
      whileHover={{ y: -4, boxShadow: "0 12px 24px rgba(0, 0, 0, 0.12)" }}
      transition={{ duration: 0.2 }}
    >
      {/* Certificate header with decorative border */}
      <div className="bg-gradient-to-br from-teal-600 to-teal-800 p-6 text-white relative">
        <div className="absolute top-2 right-2">
          <span
            className={`text-xs px-2 py-1 rounded-full font-medium ${statusColor}`}
          >
            {certificate.status === "active" ? "✓ Valid" : "Revoked"}
          </span>
        </div>
        <div className="flex items-center justify-center mb-2">
          <Award className="w-12 h-12" />
        </div>
        <h3 className="text-lg font-bold text-center line-clamp-2">
          {certificate.course_title}
        </h3>
      </div>

      {/* Certificate details */}
      <div className="p-4 space-y-3">
        <div className="flex items-center gap-2 text-sm text-gray-600">
          <Calendar className="w-4 h-4" />
          <span>
            Issued: {new Date(certificate.issued_at).toLocaleDateString()}
          </span>
        </div>

        <div className="flex items-center gap-2 text-sm">
          <Trophy className={`w-4 h-4 ${scoreColor}`} />
          <span className={scoreColor}>
            Score: {certificate.score}/{certificate.max_score} (
            {certificate.percentage}%)
          </span>
        </div>

        <div className="flex items-center gap-2 text-sm text-gray-600">
          <CheckCircle className="w-4 h-4 text-teal-600" />
          <span>+{certificate.xp_earned} XP earned</span>
        </div>

        <div className="pt-2 border-t">
          <p className="text-xs text-gray-500 mb-1">Certificate ID</p>
          <p className="text-xs font-mono text-gray-700 truncate">
            {certificate.certificate_id}
          </p>
        </div>

        {/* Action buttons */}
        <div className="flex gap-2 pt-2">
          <Button
            variant="outline"
            size="sm"
            className="flex-1"
            onClick={() => onDownload(certificate)}
            disabled={certificate.status !== "active"}
          >
            <Download className="w-4 h-4 mr-1" />
            Download
          </Button>
          <Button
            variant="outline"
            size="sm"
            className="flex-1"
            onClick={() => onShare(certificate)}
          >
            {isCopied ? (
              <>
                <CheckCircle className="w-4 h-4 mr-1 text-green-600" />
                Copied!
              </>
            ) : (
              <>
                <Share2 className="w-4 h-4 mr-1" />
                Share
              </>
            )}
          </Button>
        </div>
      </div>
    </motion.div>
  );
}
