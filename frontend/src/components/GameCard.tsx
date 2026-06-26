import { Card } from "@/data/courseContent";
import { BookOpen, HelpCircle, Zap, MessageCircle, Star } from "lucide-react";

interface GameCardProps {
  card: Card;
  isFlipped: boolean;
  onFlip: () => void;
  onExpand: () => void;
}

const getCardColor = (type: Card["type"]) => {
  switch (type) {
    case "knowledge":
      return "card-blue";
    case "quiz":
      return "card-red";
    case "action":
      return "card-green";
    case "discussion":
      return "card-yellow";
    case "power":
      return "card-black";
    default:
      return "card-blue";
  }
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
      return "Knowledge";
    case "quiz":
      return "Quiz";
    case "action":
      return "Action";
    case "discussion":
      return "Discussion";
    case "power":
      return "Power";
    default:
      return "Card";
  }
};

export const GameCard = ({
  card,
  isFlipped,
  onFlip,
  onExpand,
}: GameCardProps) => {
  const Icon = getCardIcon(card.type);
  const colorClass = getCardColor(card.type);
  const cardLabel = getCardLabel(card.type);

  const handleClick = () => {
    if (!isFlipped) {
      onFlip();
    } else {
      onExpand();
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === "Enter" || e.key === " ") {
      e.preventDefault();
      handleClick();
    }
  };

  return (
    <div
      className={`game-card ${colorClass} ${isFlipped ? "flipped" : ""}`}
      onClick={handleClick}
      onKeyDown={handleKeyDown}
      tabIndex={0}
      role="button"
      aria-label={`${cardLabel} card: ${card.title}. ${card.points} points. ${isFlipped ? "Press Enter to expand" : "Press Enter to flip"}`}
      aria-pressed={isFlipped}
    >
      <div className="card-inner">
        {/* Card Back */}
        <div className="card-face card-back">
          <div className="text-center">
            <div className="text-3xl font-heading font-bold text-white mb-2">
              USAM
            </div>
            <div className="text-xs text-white/70 uppercase tracking-widest">
              UNO Smart Active Method
            </div>
          </div>
        </div>

        {/* Card Front */}
        <div className="card-face card-front p-4 flex flex-col">
          {/* Header */}
          <div className="flex items-center justify-between mb-3">
            <div className="flex items-center gap-2">
              <Icon className="w-4 h-4" />
              <span className="text-xs font-semibold uppercase tracking-wide opacity-80">
                {getCardLabel(card.type)}
              </span>
            </div>
            <div className="flex items-center gap-1 bg-white/20 px-2 py-0.5 rounded-full">
              <span className="text-xs font-bold">{card.points}</span>
              <span className="text-[10px]">pts</span>
            </div>
          </div>

          {/* Title */}
          <h3 className="font-heading font-semibold text-sm leading-tight mb-2">
            {card.title}
          </h3>

          {/* Content Preview */}
          <p className="text-xs opacity-90 leading-relaxed flex-grow overflow-hidden">
            {card.content.length > 100
              ? card.content.substring(0, 100) + "..."
              : card.content}
          </p>

          {/* Footer Hint */}
          <div className="mt-3 pt-2 border-t border-white/20">
            <p className="text-[10px] opacity-70 text-center">Tap to expand</p>
          </div>
        </div>
      </div>
    </div>
  );
};
