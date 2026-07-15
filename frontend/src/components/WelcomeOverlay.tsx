import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { motion, AnimatePresence } from 'framer-motion';
import { Button } from '@/components/ui/button';
import client from '@/api/client';

interface WelcomeOverlayProps {
  userName: string;
  onClose: () => void;
}

export default function WelcomeOverlay({ userName, onClose }: WelcomeOverlayProps) {
  const { t, i18n } = useTranslation();
  const navigate = useNavigate();
  const isAr = i18n.language === 'ar';
  const [isClosing, setIsClosing] = useState(false);

  const handlePathChoice = async (choice: 'self_directed' | 'masar_guided') => {
    try {
      // Mark first login as complete and store path choice
      await client.patch('/auth/user/', {
        profile: {
          is_first_login: false,
          onboarding_path_choice: choice,
        },
      });

      setIsClosing(true);
      setTimeout(() => {
        onClose();
        if (choice === 'masar_guided') {
          navigate('/onboarding');
        } else {
          navigate('/courses');
        }
      }, 300);
    } catch (error) {
      console.error('Failed to update onboarding choice:', error);
      // Proceed anyway
      setIsClosing(true);
      setTimeout(() => {
        onClose();
        if (choice === 'masar_guided') {
          navigate('/onboarding');
        } else {
          navigate('/courses');
        }
      }, 300);
    }
  };

  return (
    <AnimatePresence>
      {!isClosing && (
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          transition={{ duration: 0.3 }}
          className="fixed inset-0 z-50 flex items-center justify-center bg-background/80 backdrop-blur-md"
          onClick={(e) => {
            if (e.target === e.currentTarget) {
              // Allow closing by clicking backdrop
              handlePathChoice('self_directed');
            }
          }}
        >
          <motion.div
            initial={{ opacity: 0, scale: 0.9, y: 20 }}
            animate={{ opacity: 1, scale: 1, y: 0 }}
            exit={{ opacity: 0, scale: 0.9, y: 20 }}
            transition={{ duration: 0.4, ease: [0.22, 1, 0.36, 1] }}
            className="relative max-w-3xl w-full mx-4 bg-card rounded-3xl border border-border/60 dark:border-white/10 shadow-2xl overflow-hidden"
            onClick={(e) => e.stopPropagation()}
          >
            {/* Decorative background */}
            <div className="absolute inset-0 bg-gradient-to-br from-primary/5 via-transparent to-transparent pointer-events-none" />

            <div className="relative p-8 md:p-12">
              {/* Welcome Header */}
              <div className="text-center mb-8">
                <motion.div
                  initial={{ scale: 0 }}
                  animate={{ scale: 1 }}
                  transition={{ duration: 0.5, delay: 0.2, type: 'spring' }}
                  className="inline-block mb-6"
                >
                  <div className="w-20 h-20 mx-auto rounded-2xl bg-gradient-to-br from-primary to-primary/70 flex items-center justify-center text-white shadow-lg">
                    <svg className="w-10 h-10" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                      <path
                        strokeLinecap="round"
                        strokeLinejoin="round"
                        strokeWidth={1.5}
                        d="M14 10h4.764a2 2 0 011.789 2.894l-3.5 7A2 2 0 0115.263 21h-4.017c-.163 0-.326-.02-.485-.06L7 20m7-10V5a2 2 0 00-2-2h-.095c-.5 0-.905.405-.905.905 0 .714-.211 1.412-.608 2.006L7 11v9m7-10h-2M7 20H5a2 2 0 01-2-2v-6a2 2 0 012-2h2.5"
                      />
                    </svg>
                  </div>
                </motion.div>

                <motion.h1
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ duration: 0.5, delay: 0.3 }}
                  className="text-3xl md:text-4xl font-bold text-foreground mb-3"
                  dir={isAr ? 'rtl' : 'ltr'}
                >
                  {isAr ? `مرحباً ${userName}! 🎉` : `Welcome ${userName}! 🎉`}
                </motion.h1>

                <motion.p
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ duration: 0.5, delay: 0.4 }}
                  className="text-lg text-muted-foreground max-w-xl mx-auto leading-relaxed"
                  dir={isAr ? 'rtl' : 'ltr'}
                >
                  {isAr
                    ? 'نحن سعداء بانضمامك إلى E-USAM. دعنا نبدأ رحلة التعلم الخاصة بك!'
                    : "We're thrilled to have you join E-USAM. Let's start your learning journey!"}
                </motion.p>
              </div>

              {/* Path Choice */}
              <div className="mb-6">
                <motion.p
                  initial={{ opacity: 0 }}
                  animate={{ opacity: 1 }}
                  transition={{ duration: 0.5, delay: 0.5 }}
                  className="text-center text-foreground font-medium mb-6"
                  dir={isAr ? 'rtl' : 'ltr'}
                >
                  {isAr ? 'كيف تفضل أن تبدأ؟' : 'How would you like to get started?'}
                </motion.p>

                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  {/* Option 1: Self-Directed */}
                  <motion.div
                    initial={{ opacity: 0, x: -20 }}
                    animate={{ opacity: 1, x: 0 }}
                    transition={{ duration: 0.5, delay: 0.6 }}
                  >
                    <button
                      onClick={() => handlePathChoice('self_directed')}
                      className="w-full text-left p-6 rounded-2xl border-2 border-border/60 dark:border-white/10 hover:border-primary hover:bg-primary/5 transition-all duration-300 group"
                    >
                      <div className="flex items-start gap-4" dir={isAr ? 'rtl' : 'ltr'}>
                        <div className="w-12 h-12 rounded-xl bg-blue-100 dark:bg-blue-900/20 flex items-center justify-center text-blue-600 dark:text-blue-400 flex-shrink-0 group-hover:scale-110 transition-transform">
                          <svg className="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                            <path
                              strokeLinecap="round"
                              strokeLinejoin="round"
                              strokeWidth={1.5}
                              d="M19 11H5m14 0a2 2 0 012 2v6a2 2 0 01-2 2H5a2 2 0 01-2-2v-6a2 2 0 012-2m14 0V9a2 2 0 00-2-2M5 11V9a2 2 0 012-2m0 0V5a2 2 0 012-2h6a2 2 0 012 2v2M7 7h10"
                            />
                          </svg>
                        </div>
                        <div className="flex-1">
                          <h3 className="font-bold text-foreground mb-1">
                            {isAr ? 'أريد اختيار دوراتي الخاصة' : 'I want to choose my own courses'}
                          </h3>
                          <p className="text-sm text-muted-foreground leading-relaxed">
                            {isAr
                              ? 'تصفح 55+ دورة واختر ما يناسب اهتماماتك.'
                              : 'Browse 55+ courses and pick what interests you.'}
                          </p>
                        </div>
                      </div>
                    </button>
                  </motion.div>

                  {/* Option 2: Masar-Guided */}
                  <motion.div
                    initial={{ opacity: 0, x: 20 }}
                    animate={{ opacity: 1, x: 0 }}
                    transition={{ duration: 0.5, delay: 0.7 }}
                  >
                    <button
                      onClick={() => handlePathChoice('masar_guided')}
                      className="w-full text-left p-6 rounded-2xl border-2 border-primary/50 bg-primary/5 hover:border-primary hover:bg-primary/10 transition-all duration-300 group relative overflow-hidden"
                    >
                      {/* Recommended badge */}
                      <span className="absolute top-3 end-3 bg-primary text-primary-foreground text-[10px] font-bold uppercase tracking-wider px-2 py-1 rounded-full">
                        {isAr ? 'موصى به' : 'Recommended'}
                      </span>

                      <div className="flex items-start gap-4" dir={isAr ? 'rtl' : 'ltr'}>
                        <div className="w-12 h-12 rounded-xl bg-primary/20 flex items-center justify-center text-primary flex-shrink-0 group-hover:scale-110 transition-transform">
                          <svg className="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                            <path
                              strokeLinecap="round"
                              strokeLinejoin="round"
                              strokeWidth={1.5}
                              d="M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.754-.988-2.386l-.548-.547z"
                            />
                          </svg>
                        </div>
                        <div className="flex-1">
                          <h3 className="font-bold text-foreground mb-1">
                            {isAr ? 'دع مسار يوجه رحلة التعلم' : 'Let Masar guide my learning journey'}
                          </h3>
                          <p className="text-sm text-muted-foreground leading-relaxed">
                            {isAr
                              ? 'أجب على بعض الأسئلة واحصل على مسار تعلم مخصص.'
                              : 'Answer a few questions and get a personalized learning path.'}
                          </p>
                        </div>
                      </div>
                    </button>
                  </motion.div>
                </div>
              </div>

              {/* Info Note */}
              <motion.div
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                transition={{ duration: 0.5, delay: 0.8 }}
                className="text-center"
              >
                <p className="text-xs text-muted-foreground" dir={isAr ? 'rtl' : 'ltr'}>
                  {isAr
                    ? '💡 يمكنك دائمًا تغيير اختيارك لاحقًا من لوحة التحكم'
                    : '💡 You can always change your choice later from your dashboard'}
                </p>
              </motion.div>
            </div>
          </motion.div>
        </motion.div>
      )}
    </AnimatePresence>
  );
}
