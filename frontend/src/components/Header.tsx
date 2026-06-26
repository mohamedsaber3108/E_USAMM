import { Trophy, RotateCcw, Eye, EyeOff } from "lucide-react";

interface HeaderProps {
  points: number;
  onFlipAll: () => void;
  onResetAll: () => void;
  allFlipped: boolean;
}

export const Header = ({
  points,
  onFlipAll,
  onResetAll,
  allFlipped,
}: HeaderProps) => {
  return (
    <header className="gradient-dark text-white py-6 px-4 shadow-lg">
      <div className="container mx-auto">
        <div className="flex flex-col md:flex-row items-center justify-between gap-4">
          {/* Logo */}
          <div className="flex items-center gap-4">
            <div className="relative">
              <div className="w-14 h-14 rounded-xl bg-white/10 backdrop-blur flex items-center justify-center animate-pulse-glow">
                <span className="text-2xl font-heading font-bold">U</span>
              </div>
            </div>
            <div>
              <h1 className="text-2xl font-heading font-bold tracking-tight">
                USAM
              </h1>
              <p className="text-sm text-white/70">UNO Smart Active Method</p>
            </div>
          </div>

          {/* Course Title */}
          <div className="text-center flex-1 hidden lg:block">
            <h2 className="text-lg font-heading font-medium">Find Your Why</h2>
            <p className="text-sm text-white/70">
              Skills, Niche & Value Proposition
            </p>
          </div>

          {/* Actions & Points */}
          <div className="flex items-center gap-4">
            <div className="flex gap-2">
              <button
                onClick={onFlipAll}
                className="flex items-center gap-2 px-4 py-2 bg-white/10 hover:bg-white/20 rounded-lg transition-colors"
              >
                {allFlipped ? (
                  <EyeOff className="w-4 h-4" />
                ) : (
                  <Eye className="w-4 h-4" />
                )}
                <span className="hidden sm:inline">
                  {allFlipped ? "Hide All" : "Reveal All"}
                </span>
              </button>
              <button
                onClick={onResetAll}
                className="flex items-center gap-2 px-4 py-2 bg-white/10 hover:bg-white/20 rounded-lg transition-colors"
              >
                <RotateCcw className="w-4 h-4" />
                <span className="hidden sm:inline">Reset</span>
              </button>
            </div>
            <div className="points-badge">
              <Trophy className="w-5 h-5" />
              <span>{points}</span>
              <span className="text-sm opacity-80">pts</span>
            </div>
          </div>
        </div>
      </div>
    </header>
  );
};
