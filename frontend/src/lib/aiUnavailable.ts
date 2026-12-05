// The backend answers 503 with code "ai_unavailable" when the AI is off or the daily cap is reached.
export const isAiUnavailable = (err: any): boolean =>
  err?.response?.status === 503 && err?.response?.data?.code === 'ai_unavailable';
