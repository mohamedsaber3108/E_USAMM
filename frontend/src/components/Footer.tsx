export function Footer() {
  return (
    <footer className="bg-card border-t border-border py-8 mt-16">
      <div className="container mx-auto px-4">
        <div className="flex flex-col md:flex-row justify-between items-center gap-4">
          <div>
            <span className="text-foreground font-bold text-lg">E-USAM</span>
            <p className="text-sm text-muted-foreground mt-1">Gamified learning platform</p>
          </div>
          <p className="text-sm text-muted-foreground">&copy; {new Date().getFullYear()} E-USAM. All rights reserved.</p>
        </div>
      </div>
    </footer>
  );
}