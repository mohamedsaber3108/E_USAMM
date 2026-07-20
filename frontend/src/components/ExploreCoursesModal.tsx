import { useNavigate } from 'react-router-dom';
import { Dialog, DialogContent } from '@/components/ui/dialog';
import { motion } from 'framer-motion';
import { BookOpen, Sparkles } from 'lucide-react';

interface ExploreCoursesModalProps {
  open: boolean;
  onClose: (open: boolean) => void;
}

export function ExploreCoursesModal({ open, onClose }: ExploreCoursesModalProps) {
  const navigate = useNavigate();

  const handleBrowseCourses = () => {
    onClose(false);
    navigate('/courses');
  };

  const handleAIGuidance = () => {
    onClose(false);
    navigate('/ai-coach');
  };

  return (
    <Dialog open={open} onOpenChange={onClose}>
      <DialogContent className="max-w-2xl sm:rounded-2xl">
        <div className="text-center mb-8 pt-4">
          <motion.div
            initial={{ opacity: 0, y: -10 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.4 }}
          >
            <h2 className="text-2xl md:text-3xl font-bold mb-2">
              How would you like to explore?
            </h2>
            <p className="text-muted-foreground">
              Choose your learning journey
            </p>
          </motion.div>
        </div>
        
        <div className="grid md:grid-cols-2 gap-6 pb-4">
          {/* Option 1: Browse Catalog */}
          <motion.div
            initial={{ opacity: 0, x: -20 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ duration: 0.4, delay: 0.1 }}
            whileHover={{ scale: 1.02, y: -4 }}
            whileTap={{ scale: 0.98 }}
            className="border-2 rounded-xl p-6 cursor-pointer hover:border-primary transition-all duration-300 group"
            onClick={handleBrowseCourses}
          >
            <div className="flex flex-col items-center text-center">
              <div className="w-16 h-16 rounded-2xl bg-primary/10 flex items-center justify-center mb-4 group-hover:bg-primary/20 transition-colors duration-300">
                <BookOpen className="w-8 h-8 text-primary" />
              </div>
              <h3 className="text-xl font-bold mb-2">Browse Courses</h3>
              <p className="text-sm text-muted-foreground leading-relaxed">
                Explore our full catalog and choose courses that interest you
              </p>
            </div>
          </motion.div>

          {/* Option 2: AI Guidance */}
          <motion.div
            initial={{ opacity: 0, x: 20 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ duration: 0.4, delay: 0.2 }}
            whileHover={{ scale: 1.02, y: -4 }}
            whileTap={{ scale: 0.98 }}
            className="border-2 rounded-xl p-6 cursor-pointer hover:border-primary bg-gradient-to-br from-primary/5 to-purple-500/5 transition-all duration-300 group"
            onClick={handleAIGuidance}
          >
            <div className="flex flex-col items-center text-center">
              <div className="w-16 h-16 rounded-2xl bg-gradient-to-br from-primary/20 to-purple-500/20 flex items-center justify-center mb-4 group-hover:from-primary/30 group-hover:to-purple-500/30 transition-colors duration-300">
                <Sparkles className="w-8 h-8 text-primary" />
              </div>
              <h3 className="text-xl font-bold mb-2">Let Masar Guide Me</h3>
              <p className="text-sm text-muted-foreground leading-relaxed">
                Get personalized course recommendations based on your goals
              </p>
            </div>
          </motion.div>
        </div>
      </DialogContent>
    </Dialog>
  );
}