import { useState } from "react";
import { useNavigate, Link } from "react-router-dom";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { useAuth } from "@/contexts/AuthContext";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { registerSchema, RegisterFormData } from "@/lib/validations";
import { CheckCircle, Eye, EyeOff } from "lucide-react";

export default function Register() {
  const { register: registerUser } = useAuth();
  const navigate = useNavigate();
  const [error, setError] = useState("");
  const [success, setSuccess] = useState(false);
  const [showPassword, setShowPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting, isValid },
    watch,
  } = useForm<RegisterFormData>({
    resolver: zodResolver(registerSchema),
    mode: "onChange",
    defaultValues: {
      email: "",
      password: "",
      confirmPassword: "",
      first_name: "",
      last_name: "",
      acceptTerms: false,
    },
  });

  const password = watch("password");

  // Password strength indicator
  const getPasswordStrength = (pwd: string) => {
    if (!pwd) return { strength: 0, label: "", color: "" };
    let strength = 0;
    if (pwd.length >= 8) strength++;
    if (/[A-Z]/.test(pwd)) strength++;
    if (/[a-z]/.test(pwd)) strength++;
    if (/[0-9]/.test(pwd)) strength++;
    if (/[^A-Za-z0-9]/.test(pwd)) strength++;

    if (strength <= 2) return { strength, label: "Weak", color: "bg-red-500" };
    if (strength <= 3)
      return { strength, label: "Fair", color: "bg-yellow-500" };
    if (strength <= 4) return { strength, label: "Good", color: "bg-blue-500" };
    return { strength, label: "Strong", color: "bg-green-500" };
  };

  const passwordStrength = getPasswordStrength(password);

  const onSubmit = async (data: RegisterFormData) => {
    setError("");
    try {
      await registerUser({
        first_name: data.first_name,
        last_name: data.last_name,
        email: data.email,
        password1: data.password,
        password2: data.confirmPassword,
      });
      setSuccess(true);
      setTimeout(() => navigate("/"), 500);
    } catch (err: unknown) {
      const error = err as {
        response?: {
          data?: {
            email?: string[];
            password1?: string[];
            non_field_errors?: string[];
          };
        };
      };
      const responseData = error.response?.data;
      const msg =
        responseData?.email?.[0] ||
        responseData?.password1?.[0] ||
        responseData?.non_field_errors?.[0] ||
        "Registration failed.";
      setError(msg);
    }
  };

  return (
    <div className="min-h-[80vh] flex items-center justify-center px-4 py-8">
      <div className="w-full max-w-md">
        <div className="bg-white rounded-2xl shadow-lg border border-gray-100 p-8">
          <h1 className="text-2xl font-bold text-gray-900 mb-1">
            Create account
          </h1>
          <p className="text-sm text-gray-500 mb-6">
            Start your learning journey
          </p>

          {success && (
            <div
              className="bg-green-50 text-green-700 text-sm rounded-lg p-3 mb-4 flex items-center gap-2"
              role="alert"
              aria-live="polite"
            >
              <CheckCircle className="w-4 h-4" />
              Account created successfully! Redirecting...
            </div>
          )}

          {error && (
            <div
              className="bg-red-50 text-red-700 text-sm rounded-lg p-3 mb-4"
              role="alert"
              aria-live="polite"
            >
              {error}
            </div>
          )}

          <form
            onSubmit={handleSubmit(onSubmit)}
            className="space-y-4"
            aria-label="Registration form"
          >
            <div className="grid grid-cols-2 gap-3">
              <div>
                <Label htmlFor="first_name">First Name</Label>
                <Input
                  id="first_name"
                  autoComplete="given-name"
                  aria-required="true"
                  aria-invalid={errors.first_name ? "true" : "false"}
                  aria-describedby={
                    errors.first_name ? "first_name-error" : undefined
                  }
                  {...register("first_name")}
                  className={
                    errors.first_name ? "border-red-500 focus:ring-red-500" : ""
                  }
                />
                {errors.first_name && (
                  <p
                    id="first_name-error"
                    className="text-sm text-red-600 mt-1"
                    role="alert"
                  >
                    {errors.first_name.message}
                  </p>
                )}
              </div>
              <div>
                <Label htmlFor="last_name">Last Name</Label>
                <Input
                  id="last_name"
                  autoComplete="family-name"
                  aria-required="true"
                  aria-invalid={errors.last_name ? "true" : "false"}
                  aria-describedby={
                    errors.last_name ? "last_name-error" : undefined
                  }
                  {...register("last_name")}
                  className={
                    errors.last_name ? "border-red-500 focus:ring-red-500" : ""
                  }
                />
                {errors.last_name && (
                  <p
                    id="last_name-error"
                    className="text-sm text-red-600 mt-1"
                    role="alert"
                  >
                    {errors.last_name.message}
                  </p>
                )}
              </div>
            </div>

            <div>
              <Label htmlFor="email">Email</Label>
              <Input
                id="email"
                type="email"
                autoComplete="email"
                aria-required="true"
                aria-invalid={errors.email ? "true" : "false"}
                aria-describedby={errors.email ? "email-error" : undefined}
                {...register("email")}
                className={
                  errors.email ? "border-red-500 focus:ring-red-500" : ""
                }
                placeholder="you@example.com"
              />
              {errors.email && (
                <p
                  id="email-error"
                  className="text-sm text-red-600 mt-1"
                  role="alert"
                >
                  {errors.email.message}
                </p>
              )}
            </div>

            <div>
              <Label htmlFor="password">Password</Label>
              <div className="relative">
                <Input
                  id="password"
                  type={showPassword ? "text" : "password"}
                  autoComplete="new-password"
                  aria-required="true"
                  aria-invalid={errors.password ? "true" : "false"}
                  aria-describedby="password-requirements"
                  {...register("password")}
                  className={
                    errors.password
                      ? "border-red-500 focus:ring-red-500 pr-10"
                      : "pr-10"
                  }
                />
                <button
                  type="button"
                  onClick={() => setShowPassword(!showPassword)}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-gray-500 hover:text-gray-700"
                  aria-label={showPassword ? "Hide password" : "Show password"}
                >
                  {showPassword ? (
                    <EyeOff className="w-4 h-4" />
                  ) : (
                    <Eye className="w-4 h-4" />
                  )}
                </button>
              </div>

              {/* Password strength indicator */}
              {password && (
                <div className="mt-2">
                  <div className="flex gap-1 mb-1">
                    {[1, 2, 3, 4, 5].map((i) => (
                      <div
                        key={i}
                        className={`h-1 flex-1 rounded-full transition-colors ${
                          i <= passwordStrength.strength
                            ? passwordStrength.color
                            : "bg-gray-200"
                        }`}
                      />
                    ))}
                  </div>
                  <p className="text-xs text-gray-500">
                    Password strength:{" "}
                    <span
                      className={`font-medium ${passwordStrength.color.replace("bg-", "text-")}`}
                    >
                      {passwordStrength.label}
                    </span>
                  </p>
                </div>
              )}

              <div
                id="password-requirements"
                className="text-xs text-gray-500 mt-2 space-y-1"
              >
                <p className={password?.length >= 8 ? "text-green-600" : ""}>
                  {password?.length >= 8 ? "✓" : "○"} At least 8 characters
                </p>
                <p className={/[A-Z]/.test(password) ? "text-green-600" : ""}>
                  {/[A-Z]/.test(password) ? "✓" : "○"} At least one uppercase
                  letter
                </p>
                <p className={/[a-z]/.test(password) ? "text-green-600" : ""}>
                  {/[a-z]/.test(password) ? "✓" : "○"} At least one lowercase
                  letter
                </p>
                <p className={/[0-9]/.test(password) ? "text-green-600" : ""}>
                  {/[0-9]/.test(password) ? "✓" : "○"} At least one number
                </p>
              </div>

              {errors.password && (
                <p className="text-sm text-red-600 mt-1" role="alert">
                  {errors.password.message}
                </p>
              )}
            </div>

            <div>
              <Label htmlFor="confirmPassword">Confirm Password</Label>
              <div className="relative">
                <Input
                  id="confirmPassword"
                  type={showConfirmPassword ? "text" : "password"}
                  autoComplete="new-password"
                  aria-required="true"
                  aria-invalid={errors.confirmPassword ? "true" : "false"}
                  aria-describedby={
                    errors.confirmPassword ? "confirmPassword-error" : undefined
                  }
                  {...register("confirmPassword")}
                  className={
                    errors.confirmPassword
                      ? "border-red-500 focus:ring-red-500 pr-10"
                      : "pr-10"
                  }
                />
                <button
                  type="button"
                  onClick={() => setShowConfirmPassword(!showConfirmPassword)}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-gray-500 hover:text-gray-700"
                  aria-label={
                    showConfirmPassword ? "Hide password" : "Show password"
                  }
                >
                  {showConfirmPassword ? (
                    <EyeOff className="w-4 h-4" />
                  ) : (
                    <Eye className="w-4 h-4" />
                  )}
                </button>
              </div>
              {errors.confirmPassword && (
                <p
                  id="confirmPassword-error"
                  className="text-sm text-red-600 mt-1"
                  role="alert"
                >
                  {errors.confirmPassword.message}
                </p>
              )}
            </div>

            <div className="flex items-start gap-2">
              <input
                type="checkbox"
                id="acceptTerms"
                {...register("acceptTerms")}
                className="mt-1 rounded border-gray-300 text-teal-600 focus:ring-teal-500"
                aria-invalid={errors.acceptTerms ? "true" : "false"}
                aria-describedby={
                  errors.acceptTerms ? "acceptTerms-error" : undefined
                }
              />
              <div>
                <Label htmlFor="acceptTerms" className="font-normal text-sm">
                  I agree to the{" "}
                  <Link to="/terms" className="text-teal-700 hover:underline">
                    Terms of Service
                  </Link>{" "}
                  and{" "}
                  <Link to="/privacy" className="text-teal-700 hover:underline">
                    Privacy Policy
                  </Link>
                </Label>
                {errors.acceptTerms && (
                  <p
                    id="acceptTerms-error"
                    className="text-sm text-red-600 mt-1"
                    role="alert"
                  >
                    {errors.acceptTerms.message}
                  </p>
                )}
              </div>
            </div>

            <Button
              type="submit"
              className="w-full bg-teal-700 hover:bg-teal-800"
              disabled={isSubmitting || !isValid}
              aria-busy={isSubmitting}
            >
              {isSubmitting ? "Creating Account..." : "Create Account"}
            </Button>
          </form>

          <p className="text-sm text-gray-500 text-center mt-6">
            Already have an account?{" "}
            <Link
              to="/login"
              className="text-teal-700 font-medium hover:underline"
            >
              Sign in
            </Link>
          </p>
        </div>
      </div>
    </div>
  );
}
