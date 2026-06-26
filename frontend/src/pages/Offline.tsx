import { WifiOff, RefreshCw } from "lucide-react";
import { Button } from "@/components/ui/button";
import { useEffect, useState } from "react";

export default function Offline() {
  const [isOnline, setIsOnline] = useState(navigator.onLine);

  useEffect(() => {
    const handleOnline = () => setIsOnline(true);
    const handleOffline = () => setIsOnline(false);

    window.addEventListener("online", handleOnline);
    window.addEventListener("offline", handleOffline);

    return () => {
      window.removeEventListener("online", handleOnline);
      window.removeEventListener("offline", handleOffline);
    };
  }, []);

  const handleRetry = () => {
    if (navigator.onLine) {
      window.location.reload();
    }
  };

  if (isOnline) {
    handleRetry();
  }

  return (
    <div
      className="min-h-screen flex items-center justify-center px-4 bg-gradient-to-br from-[#0a2929] via-[#0d3333] to-[#0f3d3d]"
      role="main"
      aria-label="Offline notification"
    >
      <div className="text-center text-white max-w-md">
        <div className="mb-8">
          <WifiOff
            className="w-24 h-24 mx-auto text-teal-300 opacity-80"
            aria-hidden="true"
          />
        </div>
        <h1 className="text-3xl font-bold mb-4">You're Offline</h1>
        <p className="text-teal-200/80 mb-8 leading-relaxed">
          It looks like you've lost your internet connection. Don't worry, your
          progress has been saved and will sync when you're back online.
        </p>
        <Button
          onClick={handleRetry}
          className="bg-white text-teal-900 hover:bg-teal-50 font-semibold px-8 py-3"
          aria-label="Retry connection"
        >
          <RefreshCw className="w-4 h-4 mr-2" aria-hidden="true" />
          Try Again
        </Button>
        <p className="text-teal-300/60 text-sm mt-6">
          Your cached content will be available once you reconnect.
        </p>
      </div>
    </div>
  );
}
