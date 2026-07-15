import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { motion } from 'framer-motion';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Textarea } from '@/components/ui/textarea';
import SEO from '@/components/SEO';
import { useToast } from '@/hooks/use-toast';

export default function Contact() {
  const { t, i18n } = useTranslation();
  const { toast } = useToast();
  const isAr = i18n.language === 'ar';

  const [formData, setFormData] = useState({
    name: '',
    email: '',
    subject: '',
    message: '',
  });
  const [isSubmitting, setIsSubmitting] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setIsSubmitting(true);

    try {
      // TODO: Wire up to backend API endpoint /api/contact/
      await new Promise((resolve) => setTimeout(resolve, 1500)); // Simulate API call

      toast({
        title: isAr ? 'تم الإرسال بنجاح!' : 'Message Sent!',
        description: isAr
          ? 'شكرًا لتواصلك معنا. سنرد عليك في أقرب وقت ممكن.'
          : 'Thank you for reaching out. We\'ll get back to you as soon as possible.',
      });

      setFormData({ name: '', email: '', subject: '', message: '' });
    } catch (error) {
      toast({
        title: isAr ? 'خطأ' : 'Error',
        description: isAr
          ? 'حدث خطأ أثناء إرسال رسالتك. يرجى المحاولة مرة أخرى.'
          : 'An error occurred while sending your message. Please try again.',
        variant: 'destructive',
      });
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleChange = (e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement>) => {
    setFormData((prev) => ({ ...prev, [e.target.name]: e.target.value }));
  };

  const contactInfo = [
    {
      icon: (
        <svg className="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path
            strokeLinecap="round"
            strokeLinejoin="round"
            strokeWidth={1.5}
            d="M3 8l7.89 5.26a2 2 0 002.22 0L21 8M5 19h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z"
          />
        </svg>
      ),
      label: 'Email',
      label_ar: 'البريد الإلكتروني',
      value: 'support@usamif.com',
      href: 'mailto:support@usamif.com',
    },
    {
      icon: (
        <svg className="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path
            strokeLinecap="round"
            strokeLinejoin="round"
            strokeWidth={1.5}
            d="M21 12a9 9 0 01-9 9m9-9a9 9 0 00-9-9m9 9H3m9 9a9 9 0 01-9-9m9 9c1.657 0 3-4.03 3-9s-1.343-9-3-9m0 18c-1.657 0-3-4.03-3-9s1.343-9 3-9m-9 9a9 9 0 019-9"
          />
        </svg>
      ),
      label: 'Website',
      label_ar: 'الموقع',
      value: 'edu.usamif.com',
      href: 'https://edu.usamif.com',
    },
  ];

  return (
    <div className="min-h-screen bg-background">
      <SEO
        title="Contact Us | E-USAM"
        description="Get in touch with the E-USAM team. We're here to help with any questions about courses, pricing, or technical support."
        url="/contact"
      />

      {/* Hero */}
      <section className="pt-24 pb-12 bg-gradient-to-b from-primary/5 to-transparent">
        <div className="container mx-auto px-6 md:px-8">
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.6 }}
            className="max-w-2xl mx-auto text-center"
          >
            <span className="inline-block px-4 py-1.5 bg-primary/10 text-primary text-xs font-semibold rounded-full mb-4 uppercase tracking-wider">
              {isAr ? 'اتصل بنا' : 'Contact Us'}
            </span>
            <h1 className="text-4xl md:text-5xl font-bold text-foreground mb-4">
              {isAr ? 'دعنا نتحدث' : 'Let\'s Talk'}
            </h1>
            <p className="text-lg text-muted-foreground">
              {isAr
                ? 'هل لديك سؤال أو اقتراح؟ نحن هنا للمساعدة.'
                : 'Have a question or suggestion? We\'re here to help.'}
            </p>
          </motion.div>
        </div>
      </section>

      {/* Content */}
      <section className="pb-20">
        <div className="container mx-auto px-6 md:px-8">
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-12 max-w-6xl mx-auto">
            {/* Contact Info */}
            <motion.div
              initial={{ opacity: 0, x: -30 }}
              animate={{ opacity: 1, x: 0 }}
              transition={{ duration: 0.6 }}
              className="lg:col-span-1"
            >
              <h2 className="text-2xl font-bold text-foreground mb-6" dir={isAr ? 'rtl' : 'ltr'}>
                {isAr ? 'معلومات الاتصال' : 'Contact Information'}
              </h2>

              <div className="space-y-6">
                {contactInfo.map((item, i) => (
                  <div key={i} className="flex items-start gap-4" dir={isAr ? 'rtl' : 'ltr'}>
                    <div className="w-12 h-12 rounded-xl bg-primary/10 flex items-center justify-center text-primary flex-shrink-0">
                      {item.icon}
                    </div>
                    <div>
                      <p className="text-sm font-semibold text-foreground mb-1">
                        {isAr ? item.label_ar : item.label}
                      </p>
                      <a
                        href={item.href}
                        className="text-sm text-muted-foreground hover:text-primary transition-colors"
                        target={item.href.startsWith('http') ? '_blank' : undefined}
                        rel={item.href.startsWith('http') ? 'noopener noreferrer' : undefined}
                      >
                        {item.value}
                      </a>
                    </div>
                  </div>
                ))}
              </div>

              <div className="mt-10 p-6 bg-muted/50 rounded-xl border border-border/60 dark:border-white/8">
                <h3 className="font-semibold text-foreground mb-2" dir={isAr ? 'rtl' : 'ltr'}>
                  {isAr ? 'ساعات العمل' : 'Business Hours'}
                </h3>
                <p className="text-sm text-muted-foreground" dir={isAr ? 'rtl' : 'ltr'}>
                  {isAr ? 'الأحد - الخميس: 9:00 - 18:00 (GMT+3)' : 'Sunday - Thursday: 9:00 AM - 6:00 PM (GMT+3)'}
                </p>
                <p className="text-sm text-muted-foreground mt-1" dir={isAr ? 'rtl' : 'ltr'}>
                  {isAr ? 'نرد عادةً في غضون 24 ساعة' : 'We typically respond within 24 hours'}
                </p>
              </div>
            </motion.div>

            {/* Contact Form */}
            <motion.div
              initial={{ opacity: 0, x: 30 }}
              animate={{ opacity: 1, x: 0 }}
              transition={{ duration: 0.6, delay: 0.1 }}
              className="lg:col-span-2"
            >
              <div className="bg-card rounded-2xl border border-border/60 dark:border-white/8 p-8">
                <h2 className="text-2xl font-bold text-foreground mb-6" dir={isAr ? 'rtl' : 'ltr'}>
                  {isAr ? 'أرسل لنا رسالة' : 'Send Us a Message'}
                </h2>

                <form onSubmit={handleSubmit} className="space-y-6">
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                    <div>
                      <label
                        htmlFor="name"
                        className="block text-sm font-medium text-foreground mb-2"
                        dir={isAr ? 'rtl' : 'ltr'}
                      >
                        {isAr ? 'الاسم' : 'Name'}
                      </label>
                      <Input
                        id="name"
                        name="name"
                        type="text"
                        value={formData.name}
                        onChange={handleChange}
                        placeholder={isAr ? 'اسمك الكامل' : 'Your full name'}
                        required
                        dir={isAr ? 'rtl' : 'ltr'}
                      />
                    </div>

                    <div>
                      <label
                        htmlFor="email"
                        className="block text-sm font-medium text-foreground mb-2"
                        dir={isAr ? 'rtl' : 'ltr'}
                      >
                        {isAr ? 'البريد الإلكتروني' : 'Email'}
                      </label>
                      <Input
                        id="email"
                        name="email"
                        type="email"
                        value={formData.email}
                        onChange={handleChange}
                        placeholder={isAr ? 'بريدك الإلكتروني' : 'your.email@example.com'}
                        required
                        dir={isAr ? 'rtl' : 'ltr'}
                      />
                    </div>
                  </div>

                  <div>
                    <label
                      htmlFor="subject"
                      className="block text-sm font-medium text-foreground mb-2"
                      dir={isAr ? 'rtl' : 'ltr'}
                    >
                      {isAr ? 'الموضوع' : 'Subject'}
                    </label>
                    <Input
                      id="subject"
                      name="subject"
                      type="text"
                      value={formData.subject}
                      onChange={handleChange}
                      placeholder={isAr ? 'موضوع رسالتك' : 'What is this about?'}
                      required
                      dir={isAr ? 'rtl' : 'ltr'}
                    />
                  </div>

                  <div>
                    <label
                      htmlFor="message"
                      className="block text-sm font-medium text-foreground mb-2"
                      dir={isAr ? 'rtl' : 'ltr'}
                    >
                      {isAr ? 'الرسالة' : 'Message'}
                    </label>
                    <Textarea
                      id="message"
                      name="message"
                      value={formData.message}
                      onChange={handleChange}
                      placeholder={isAr ? 'كيف يمكننا مساعدتك؟' : 'How can we help you?'}
                      rows={6}
                      required
                      dir={isAr ? 'rtl' : 'ltr'}
                    />
                  </div>

                  <Button
                    type="submit"
                    size="lg"
                    className="w-full md:w-auto"
                    disabled={isSubmitting}
                  >
                    {isSubmitting
                      ? isAr
                        ? 'جاري الإرسال...'
                        : 'Sending...'
                      : isAr
                      ? 'إرسال الرسالة'
                      : 'Send Message'}
                  </Button>
                </form>
              </div>
            </motion.div>
          </div>
        </div>
      </section>
    </div>
  );
}
