export function Footer() {
  return (
    <footer
      className="bg-gray-900 text-gray-400 py-8 mt-16"
      role="contentinfo"
      aria-label="Site footer"
    >
      <div className="container mx-auto px-4">
        <div className="flex flex-col md:flex-row justify-between items-center gap-4">
          <div>
            <span className="text-white font-bold text-lg">E-USAM</span>
            <p className="text-sm mt-1">Gamified learning platform</p>
          </div>
          <p className="text-sm">
            &copy; {new Date().getFullYear()} E-USAM. All rights reserved.
          </p>
        </div>
      </div>
    </footer>
  );
}
