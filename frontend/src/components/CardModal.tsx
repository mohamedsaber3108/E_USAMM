import { Card } from "@/data/courseContent";
import {
  BookOpen,
  HelpCircle,
  Zap,
  MessageCircle,
  Star,
  X,
  CheckCircle,
  Lightbulb,
  Target,
} from "lucide-react";
import { motion, AnimatePresence } from "framer-motion";
import { modalOverlayVariants, modalContentVariants } from "@/lib/animations";

interface CardModalProps {
  card: Card;
  onClose: () => void;
}

const getCardGradient = (type: Card["type"]) => {
  switch (type) {
    case "knowledge":
      return "from-blue-500 to-blue-600";
    case "quiz":
      return "from-red-500 to-red-600";
    case "action":
      return "from-emerald-500 to-emerald-600";
    case "discussion":
      return "from-amber-400 to-amber-500";
    case "power":
      return "from-gray-800 to-gray-900";
    default:
      return "from-blue-500 to-blue-600";
  }
};

const getTextColor = (type: Card["type"]) => {
  return type === "discussion" ? "text-gray-900" : "text-white";
};

const getCardIcon = (type: Card["type"]) => {
  switch (type) {
    case "knowledge":
      return BookOpen;
    case "quiz":
      return HelpCircle;
    case "action":
      return Zap;
    case "discussion":
      return MessageCircle;
    case "power":
      return Star;
    default:
      return BookOpen;
  }
};

const getCardLabel = (type: Card["type"]) => {
  switch (type) {
    case "knowledge":
      return "Knowledge Card";
    case "quiz":
      return "Quiz Card";
    case "action":
      return "Action Card";
    case "discussion":
      return "Discussion Card";
    case "power":
      return "Power Card";
    default:
      return "Card";
  }
};

export const CardModal = ({ card, onClose }: CardModalProps) => {
  const Icon = getCardIcon(card.type);
  const gradient = getCardGradient(card.type);
  const textColor = getTextColor(card.type);
  const subtextColor =
    card.type === "discussion" ? "text-gray-700" : "text-white/80";
  const borderColor =
    card.type === "discussion" ? "border-gray-900/20" : "border-white/20";

  return (
    <motion.div
      className="fixed inset-0 bg-black/70 backdrop-blur-sm z-50 flex items-center justify-center p-4"
      onClick={onClose}
      initial="initial"
      animate="animate"
      exit="exit"
      variants={modalOverlayVariants}
    >
      <motion.div
        className={`max-w-2xl w-full max-h-[90vh] overflow-auto rounded-2xl shadow-2xl bg-gradient-to-br ${gradient} ${textColor}`}
        onClick={(e) => e.stopPropagation()}
        variants={modalContentVariants}
      >
        {/* Header */}
        <div className={`p-6 border-b ${borderColor}`}>
          <div className="flex items-center justify-between mb-4">
            <div className="flex items-center gap-3">
              <div
                className={`p-2 rounded-lg ${card.type === "discussion" ? "bg-gray-900/10" : "bg-white/20"}`}
              >
                <Icon className="w-6 h-6" />
              </div>
              <div>
                <span
                  className={`text-sm font-medium uppercase tracking-wide ${subtextColor}`}
                >
                  {getCardLabel(card.type)}
                </span>
                <div className="flex items-center gap-2 mt-1">
                  <span className="text-2xl font-bold">{card.points}</span>
                  <span className={`text-sm ${subtextColor}`}>points</span>
                </div>
              </div>
            </div>
            <button
              onClick={onClose}
              className={`p-2 rounded-full ${card.type === "discussion" ? "hover:bg-gray-900/10" : "hover:bg-white/20"} transition-colors`}
            >
              <X className="w-6 h-6" />
            </button>
          </div>
          <h2 className="text-2xl font-heading font-bold">{card.title}</h2>
        </div>

        {/* Content */}
        <div className="p-6 space-y-6">
          {/* Main Content */}
          <div>
            <p className="text-lg leading-relaxed font-body-regular">
              {card.content}
            </p>
          </div>

          {/* Knowledge Card Details */}
          {card.type === "knowledge" && card.details && (
            <>
              {card.details.explanation && (
                <div className="p-4 rounded-xl bg-white/10">
                  <div className="flex items-center gap-2 mb-2">
                    <Lightbulb className="w-5 h-5" />
                    <span className="font-semibold">Explanation</span>
                  </div>
                  <p className={`${subtextColor} leading-relaxed`}>
                    {card.details.explanation}
                  </p>
                </div>
              )}
              {card.details.example && (
                <div className="p-4 rounded-xl bg-white/10">
                  <div className="flex items-center gap-2 mb-2">
                    <Target className="w-5 h-5" />
                    <span className="font-semibold">Real Example</span>
                  </div>
                  <p className={`${subtextColor} leading-relaxed`}>
                    {card.details.example}
                  </p>
                </div>
              )}
              {card.details.whyItMatters && (
                <div className="p-4 rounded-xl bg-white/10 border-l-4 border-white">
                  <div className="flex items-center gap-2 mb-2">
                    <CheckCircle className="w-5 h-5" />
                    <span className="font-semibold">Why This Matters</span>
                  </div>
                  <p className={`${subtextColor} leading-relaxed italic`}>
                    {card.details.whyItMatters}
                  </p>
                </div>
              )}
            </>
          )}

          {/* Quiz Card Details */}
          {card.type === "quiz" && card.details?.options && (
            <div className="space-y-3">
              <p className="font-semibold mb-3">Options:</p>
              {card.details.options.map((option, index) => (
                <div
                  key={index}
                  className={`p-3 rounded-lg ${
                    index === card.details?.correctAnswer
                      ? "bg-white/30 border-2 border-white"
                      : "bg-white/10"
                  }`}
                >
                  <span className="font-bold mr-2">
                    {String.fromCharCode(65 + index)}.
                  </span>
                  {option}
                  {index === card.details?.correctAnswer && (
                    <span className="ml-2 text-sm">✓ Correct</span>
                  )}
                </div>
              ))}
              {card.details.explanation && (
                <div className="mt-4 p-4 bg-white/10 rounded-xl">
                  <p className="font-semibold mb-2">Explanation:</p>
                  <p className={subtextColor}>{card.details.explanation}</p>
                </div>
              )}
            </div>
          )}

          {/* Action Card Details */}
          {card.type === "action" && card.details && (
            <div className="space-y-4">
              {card.details.timeLimit && (
                <div className="flex items-center gap-3 p-3 bg-white/10 rounded-lg">
                  <span className="font-semibold">⏱ Time Limit:</span>
                  <span>{card.details.timeLimit}</span>
                </div>
              )}
              {card.details.expectedOutput && (
                <div className="p-4 bg-white/10 rounded-xl">
                  <p className="font-semibold mb-2">Expected Output:</p>
                  <p className={subtextColor}>{card.details.expectedOutput}</p>
                </div>
              )}
              {card.details.instructorTip && (
                <div className="p-4 bg-white/20 rounded-xl border-l-4 border-white">
                  <p className="font-semibold mb-2">💡 Instructor Tip:</p>
                  <p className={subtextColor}>{card.details.instructorTip}</p>
                </div>
              )}
            </div>
          )}

          {/* Discussion Card Details */}
          {card.type === "discussion" && card.details && (
            <div className="space-y-4">
              {card.details.discussionGoal && (
                <div className="p-4 bg-gray-900/10 rounded-xl">
                  <p className="font-semibold mb-2">🎯 Discussion Goal:</p>
                  <p className={subtextColor}>{card.details.discussionGoal}</p>
                </div>
              )}
              {card.details.followUp && (
                <div className="p-4 bg-gray-900/10 rounded-xl">
                  <p className="font-semibold mb-2">💬 Follow-up Question:</p>
                  <p className={subtextColor}>{card.details.followUp}</p>
                </div>
              )}
            </div>
          )}

          {/* Power Card Details */}
          {card.type === "power" && card.details && (
            <div className="space-y-4">
              {card.details.usageRule && (
                <div className="p-4 bg-white/10 rounded-xl">
                  <p className="font-semibold mb-2">📋 Usage Rule:</p>
                  <p className={subtextColor}>{card.details.usageRule}</p>
                </div>
              )}
              {card.details.learningEffect && (
                <div className="p-4 bg-white/20 rounded-xl border-l-4 border-white">
                  <p className="font-semibold mb-2">🎓 Learning Effect:</p>
                  <p className={subtextColor}>{card.details.learningEffect}</p>
                </div>
              )}
            </div>
          )}
        </div>

        {/* Footer */}
        <div className={`p-4 border-t ${borderColor} text-center`}>
          <p className={`text-sm ${subtextColor}`}>
            Click anywhere outside to close
          </p>
        </div>
      </motion.div>
    </motion.div>
  );
};
