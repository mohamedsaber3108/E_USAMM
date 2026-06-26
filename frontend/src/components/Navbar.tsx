import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "@/contexts/AuthContext";
import { useState, useRef, useEffect } from "react";
import { Button } from "@/components/ui/button";
import { Award } from "lucide-react";

export function Navbar() {
  const { user, isAuthenticated, logout } = useAuth();
  const navigate = useNavigate();
  const [menuOpen, setMenuOpen] = useState(false);
  const menuButtonRef = useRef<HTMLButtonElement>(null);
  const menuRef = useRef<HTMLDivElement>(null);

  const handleLogout = async () => {
    await logout();
    navigate("/");
  };

  // Close menu on Escape key
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape" && menuOpen) {
        setMenuOpen(false);
        menuButtonRef.current?.focus();
      }
    };
    document.addEventListener("keydown", handleKeyDown);
    return () => document.removeEventListener("keydown", handleKeyDown);
  }, [menuOpen]);

  // Trap focus in mobile menu when open
  useEffect(() => {
    if (menuOpen && menuRef.current) {
      const focusableElements = menuRef.current.querySelectorAll("a, button");
      if (focusableElements.length > 0) {
        (focusableElements[0] as HTMLElement).focus();
      }
    }
  }, [menuOpen]);

  return (
    <nav
      className="sticky top-0 z-50 bg-white/80 backdrop-blur-md border-b border-gray-200"
      role="navigation"
      aria-label="Main navigation"
    >
      <div className="container mx-auto px-4 h-16 flex items-center justify-between">
        <Link
          to="/"
          className="text-xl font-bold text-teal-800"
          aria-label="E-USAM - Home"
        >
          E-USAM
        </Link>

        {/* Desktop nav */}
        <div
          className="hidden md:flex items-center gap-6"
          role="menubar"
          aria-label="Main menu"
        >
          <Link
            to="/"
            className="text-sm font-medium text-gray-600 hover:text-teal-700 transition"
            role="menuitem"
          >
            Home
          </Link>
          <Link
            to="/courses"
            className="text-sm font-medium text-gray-600 hover:text-teal-700 transition"
            role="menuitem"
          >
            Courses
          </Link>
          {isAuthenticated && (
            <Link
              to="/my-learning"
              className="text-sm font-medium text-gray-600 hover:text-teal-700 transition"
              role="menuitem"
            >
              My Learning
            </Link>
          )}
        </div>

        <div className="hidden md:flex items-center gap-3">
          {isAuthenticated ? (
            <div className="flex items-center gap-3">
              <Link
                to="/my-certificates"
                className="text-teal-700 hover:text-teal-800 transition p-2 rounded-lg focus:ring-2 focus:ring-teal-500"
                aria-label="My Certificates"
              >
                <Award className="w-5 h-5" aria-hidden="true" />
              </Link>
              <span
                className="text-sm text-gray-600"
                aria-label={`Logged in as ${user?.first_name || user?.email}`}
              >
                {user?.first_name || user?.email}
              </span>
              <Button
                variant="outline"
                size="sm"
                onClick={handleLogout}
                aria-label="Log out of your account"
              >
                Logout
              </Button>
            </div>
          ) : (
            <>
              <Button
                variant="ghost"
                size="sm"
                onClick={() => navigate("/login")}
                aria-label="Log in to your account"
              >
                Login
              </Button>
              <Button
                size="sm"
                onClick={() => navigate("/register")}
                className="bg-teal-700 hover:bg-teal-800"
                aria-label="Create a new account"
              >
                Sign Up
              </Button>
            </>
          )}
        </div>

        {/* Mobile hamburger */}
        <button
          ref={menuButtonRef}
          className="md:hidden p-2 rounded-lg focus:ring-2 focus:ring-teal-500"
          onClick={() => setMenuOpen(!menuOpen)}
          aria-expanded={menuOpen}
          aria-controls="mobile-menu"
          aria-label={menuOpen ? "Close menu" : "Open menu"}
        >
          <svg
            className="w-6 h-6"
            fill="none"
            stroke="currentColor"
            viewBox="0 0 24 24"
            aria-hidden="true"
          >
            {menuOpen ? (
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M6 18L18 6M6 6l12 12"
              />
            ) : (
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M4 6h16M4 12h16M4 18h16"
              />
            )}
          </svg>
        </button>
      </div>

      {/* Mobile menu */}
      {menuOpen && (
        <div
          ref={menuRef}
          id="mobile-menu"
          className="md:hidden bg-white border-t px-4 py-3 space-y-2"
          role="menu"
          aria-label="Mobile menu"
        >
          <Link
            to="/"
            className="block py-2 text-gray-700 focus:ring-2 focus:ring-teal-500 rounded"
            onClick={() => setMenuOpen(false)}
            role="menuitem"
          >
            Home
          </Link>
          <Link
            to="/courses"
            className="block py-2 text-gray-700 focus:ring-2 focus:ring-teal-500 rounded"
            onClick={() => setMenuOpen(false)}
            role="menuitem"
          >
            Courses
          </Link>
          {isAuthenticated ? (
            <>
              <Link
                to="/my-learning"
                className="block py-2 text-gray-700 focus:ring-2 focus:ring-teal-500 rounded"
                onClick={() => setMenuOpen(false)}
                role="menuitem"
              >
                My Learning
              </Link>
              <Link
                to="/my-certificates"
                className="block py-2 text-gray-700 focus:ring-2 focus:ring-teal-500 rounded"
                onClick={() => setMenuOpen(false)}
                role="menuitem"
              >
                My Certificates
              </Link>
              <button
                className="block py-2 text-red-600 focus:ring-2 focus:ring-red-500 rounded w-full text-left"
                onClick={() => {
                  handleLogout();
                  setMenuOpen(false);
                }}
                role="menuitem"
              >
                Logout
              </button>
            </>
          ) : (
            <>
              <Link
                to="/login"
                className="block py-2 text-gray-700 focus:ring-2 focus:ring-teal-500 rounded"
                onClick={() => setMenuOpen(false)}
                role="menuitem"
              >
                Login
              </Link>
              <Link
                to="/register"
                className="block py-2 text-teal-700 font-medium focus:ring-2 focus:ring-teal-500 rounded"
                onClick={() => setMenuOpen(false)}
                role="menuitem"
              >
                Sign Up
              </Link>
            </>
          )}
        </div>
      )}
    </nav>
  );
}
