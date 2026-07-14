import { Link } from 'react-router-dom';

export function Footer() {
  return (
    <footer className="bg-card/50 border-t border-border/60">
      <div className="container mx-auto px-6 md:px-8 py-14 md:py-18">
        <div className="grid grid-cols-2 md:grid-cols-12 gap-10 md:gap-8">
          {/* Brand */}
          <div className="col-span-2 md:col-span-4">
            <Link to="/" className="inline-block text-xl font-bold text-foreground hover:text-primary transition-colors">
              <span className="text-primary">E</span>-USAM
            </Link>
            <p className="text-sm text-muted-foreground mt-4 leading-relaxed max-w-[280px]">
              Card-based learning that sticks. Master skills through interactive cards, gamified progress, and expert-crafted courses.
            </p>
            <div className="flex items-center gap-3 mt-5">
              <span className="inline-flex items-center gap-1.5 text-xs text-muted-foreground bg-muted/50 px-2.5 py-1 rounded-md">
                <svg className="w-3 h-3 text-emerald-500" fill="currentColor" viewBox="0 0 8 8"><circle cx="4" cy="4" r="3" /></svg>
                All systems operational
              </span>
            </div>
          </div>

          {/* Platform */}
          <div className="md:col-span-2">
            <h4 className="text-xs font-semibold text-foreground uppercase tracking-wider mb-4">Platform</h4>
            <ul className="space-y-3">
              <li><Link to="/courses" className="text-sm text-muted-foreground hover:text-foreground transition-colors">Courses</Link></li>
              <li><Link to="/leaderboard" className="text-sm text-muted-foreground hover:text-foreground transition-colors">Leaderboard</Link></li>
              <li><Link to="/ai-coach" className="text-sm text-muted-foreground hover:text-foreground transition-colors">AI Coach</Link></li>
            </ul>
          </div>

          {/* Learn */}
          <div className="md:col-span-2">
            <h4 className="text-xs font-semibold text-foreground uppercase tracking-wider mb-4">Learn</h4>
            <ul className="space-y-3">
              <li><Link to="/courses?difficulty=beginner" className="text-sm text-muted-foreground hover:text-foreground transition-colors">Beginner</Link></li>
              <li><Link to="/courses?difficulty=intermediate" className="text-sm text-muted-foreground hover:text-foreground transition-colors">Intermediate</Link></li>
              <li><Link to="/courses?difficulty=advanced" className="text-sm text-muted-foreground hover:text-foreground transition-colors">Advanced</Link></li>
            </ul>
          </div>

          {/* Account */}
          <div className="md:col-span-2">
            <h4 className="text-xs font-semibold text-foreground uppercase tracking-wider mb-4">Account</h4>
            <ul className="space-y-3">
              <li><Link to="/login" className="text-sm text-muted-foreground hover:text-foreground transition-colors">Sign In</Link></li>
              <li><Link to="/register" className="text-sm text-muted-foreground hover:text-foreground transition-colors">Create Account</Link></li>
              <li><Link to="/my-learning" className="text-sm text-muted-foreground hover:text-foreground transition-colors">My Learning</Link></li>
            </ul>
          </div>

          {/* Resources */}
          <div className="md:col-span-2">
            <h4 className="text-xs font-semibold text-foreground uppercase tracking-wider mb-4">Company</h4>
            <ul className="space-y-3">
              <li><Link to="/register" className="text-sm text-muted-foreground hover:text-foreground transition-colors">Get Started</Link></li>
              <li><Link to="/courses" className="text-sm text-muted-foreground hover:text-foreground transition-colors">Browse All</Link></li>
            </ul>
          </div>
        </div>

        {/* Bottom */}
        <div className="mt-14 pt-7 border-t border-border/50 flex flex-col sm:flex-row items-center justify-between gap-3">
          <p className="text-xs text-muted-foreground/70">
            &copy; {new Date().getFullYear()} E-USAM. All rights reserved.
          </p>
          <p className="text-xs text-muted-foreground/50">
            Built for learners who do, not just watch.
          </p>
        </div>
      </div>
    </footer>
  );
}
