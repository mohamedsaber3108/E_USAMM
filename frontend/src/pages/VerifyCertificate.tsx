import { useState } from "react";
import { useParams, Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { certificatesApi, CertificateVerification } from "@/api";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import {
  Award,
  User,
  BookOpen,
  Calendar,
  Trophy,
  CheckCircle,
  XCircle,
  Search,
  AlertCircle,
} from "lucide-react";

export default function VerifyCertificate() {
  const { code } = useParams<{ code?: string }>();
  const [inputCode, setInputCode] = useState(code || "");
  const [searchCode, setSearchCode] = useState(code || "");

  // Only run query if we have a code to search for
  const { data, isLoading, error, refetch } = useQuery({
    queryKey: ["verify-certificate", searchCode],
    queryFn: () => certificatesApi.verifyCertificate(searchCode),
    enabled: !!searchCode,
    retry: false,
  });

  const verification: CertificateVerification | undefined = data?.data;

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault();
    if (inputCode.trim()) {
      setSearchCode(inputCode.trim());
    }
  };

  return (
    <div className="min-h-screen bg-gray-50 py-12 px-4">
      <div className="container mx-auto max-w-2xl">
        {/* Header */}
        <div className="text-center mb-8">
          <div className="inline-flex items-center justify-center w-16 h-16 bg-teal-100 rounded-full mb-4">
            <Award className="w-8 h-8 text-teal-700" />
          </div>
          <h1 className="text-3xl font-bold text-gray-900 mb-2">
            Certificate Verification
          </h1>
          <p className="text-gray-600">
            Verify the authenticity of a certificate
          </p>
        </div>

        {/* Search Form */}
        <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6 mb-6">
          <form onSubmit={handleSearch} className="flex gap-3">
            <div className="flex-1">
              <Input
                placeholder="Enter verification code (e.g., CERT-XXXX-XXXX)"
                value={inputCode}
                onChange={(e) => setInputCode(e.target.value)}
                className="w-full"
              />
            </div>
            <Button
              type="submit"
              className="bg-teal-700 hover:bg-teal-800"
              disabled={!inputCode.trim() || isLoading}
            >
              {isLoading ? (
                <span className="animate-pulse">Verifying...</span>
              ) : (
                <>
                  <Search className="w-4 h-4 mr-2" />
                  Verify
                </>
              )}
            </Button>
          </form>
        </div>

        {/* Results */}
        {searchCode && (
          <div className="bg-white rounded-xl shadow-sm border border-gray-200 overflow-hidden">
            {isLoading ? (
              <div className="p-8 text-center">
                <div className="animate-pulse space-y-4">
                  <div className="h-8 bg-gray-200 rounded w-1/2 mx-auto" />
                  <div className="h-4 bg-gray-200 rounded w-3/4 mx-auto" />
                  <div className="h-4 bg-gray-200 rounded w-1/2 mx-auto" />
                </div>
              </div>
            ) : error ? (
              <div className="p-8 text-center">
                <XCircle className="w-16 h-16 text-red-500 mx-auto mb-4" />
                <h3 className="text-xl font-semibold text-gray-900 mb-2">
                  Certificate Not Found
                </h3>
                <p className="text-gray-600 mb-4">
                  No certificate found with the verification code:{" "}
                  <span className="font-mono">{searchCode}</span>
                </p>
                <p className="text-sm text-gray-500">
                  Please check the code and try again, or contact support if you
                  believe this is an error.
                </p>
              </div>
            ) : verification ? (
              <VerificationResult verification={verification} />
            ) : null}
          </div>
        )}

        {/* Info section */}
        <div className="mt-8 text-center text-sm text-gray-500">
          <p>
            Each certificate has a unique verification code that can be used to
            confirm its authenticity.
            <br />
            The verification code can be found on the certificate or shared by
            the certificate holder.
          </p>
        </div>
      </div>
    </div>
  );
}

function VerificationResult({
  verification,
}: {
  verification: CertificateVerification;
}) {
  const cert = verification.certificate;
  const isValid = verification.valid && cert?.status === "active";

  if (!cert) {
    return (
      <div className="p-8 text-center">
        <AlertCircle className="w-16 h-16 text-yellow-500 mx-auto mb-4" />
        <h3 className="text-xl font-semibold text-gray-900 mb-2">
          Unable to Verify
        </h3>
        <p className="text-gray-600">{verification.message}</p>
      </div>
    );
  }

  return (
    <>
      {/* Status header */}
      <div
        className={`p-6 text-center ${isValid ? "bg-green-50" : "bg-red-50"}`}
      >
        {isValid ? (
          <>
            <CheckCircle className="w-16 h-16 text-green-500 mx-auto mb-4" />
            <h3 className="text-xl font-semibold text-green-800 mb-1">
              Valid Certificate
            </h3>
            <p className="text-green-600">
              This certificate is authentic and valid
            </p>
          </>
        ) : (
          <>
            <XCircle className="w-16 h-16 text-red-500 mx-auto mb-4" />
            <h3 className="text-xl font-semibold text-red-800 mb-1">
              Certificate Revoked
            </h3>
            <p className="text-red-600">
              This certificate has been revoked and is no longer valid
            </p>
          </>
        )}
      </div>

      {/* Certificate details */}
      <div className="p-6 space-y-6">
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <div className="flex items-start gap-3">
            <User className="w-5 h-5 text-gray-400 mt-0.5" />
            <div>
              <p className="text-sm text-gray-500">Recipient</p>
              <p className="font-semibold text-gray-900">{cert.user_name}</p>
            </div>
          </div>

          <div className="flex items-start gap-3">
            <BookOpen className="w-5 h-5 text-gray-400 mt-0.5" />
            <div>
              <p className="text-sm text-gray-500">Course</p>
              <p className="font-semibold text-gray-900">{cert.course_title}</p>
            </div>
          </div>

          <div className="flex items-start gap-3">
            <Calendar className="w-5 h-5 text-gray-400 mt-0.5" />
            <div>
              <p className="text-sm text-gray-500">Issue Date</p>
              <p className="font-semibold text-gray-900">
                {new Date(cert.issued_at).toLocaleDateString()}
              </p>
            </div>
          </div>

          <div className="flex items-start gap-3">
            <Trophy className="w-5 h-5 text-gray-400 mt-0.5" />
            <div>
              <p className="text-sm text-gray-500">Score</p>
              <p className="font-semibold text-gray-900">
                {cert.score}/{cert.max_score} ({cert.percentage}%)
              </p>
            </div>
          </div>
        </div>

        {/* XP Earned */}
        <div className="bg-gray-50 rounded-lg p-4 flex items-center justify-between">
          <span className="text-gray-600">XP Earned</span>
          <span className="text-xl font-bold text-teal-700">
            +{cert.xp_earned} XP
          </span>
        </div>

        {/* Certificate ID */}
        <div className="border-t pt-4">
          <p className="text-sm text-gray-500 mb-1">Certificate ID</p>
          <p className="font-mono text-sm text-gray-700">
            {cert.certificate_id}
          </p>
        </div>

        {/* Status badge */}
        <div className="flex justify-center">
          <span
            className={`inline-flex items-center gap-2 px-4 py-2 rounded-full text-sm font-medium ${
              isValid
                ? "bg-green-100 text-green-800"
                : "bg-red-100 text-red-800"
            }`}
          >
            {isValid ? (
              <>
                <CheckCircle className="w-4 h-4" />
                Verified
              </>
            ) : (
              <>
                <XCircle className="w-4 h-4" />
                Revoked
              </>
            )}
          </span>
        </div>
      </div>
    </>
  );
}
