import {
  BookOpen,
  HelpCircle,
  Zap,
  MessageCircle,
  Star,
  Layers,
} from "lucide-react";

export type CardCategory =
  | "all"
  | "knowledge"
  | "quiz"
  | "action"
  | "discussion"
  | "power";

interface CategoryFilterProps {
  activeCategory: CardCategory;
  onCategoryChange: (category: CardCategory) => void;
  cardCounts: Record<CardCategory, number>;
}

const categories: {
  id: CardCategory;
  label: string;
  icon: typeof BookOpen;
  colorClass: string;
}[] = [
  {
    id: "all",
    label: "All Cards",
    icon: Layers,
    colorClass:
      "category-pill bg-gradient-to-r from-usam-teal to-usam-accent text-white hover:opacity-90",
  },
  {
    id: "knowledge",
    label: "Knowledge",
    icon: BookOpen,
    colorClass: "category-pill-blue",
  },
  {
    id: "quiz",
    label: "Quiz",
    icon: HelpCircle,
    colorClass: "category-pill-red",
  },
  {
    id: "action",
    label: "Action",
    icon: Zap,
    colorClass: "category-pill-green",
  },
  {
    id: "discussion",
    label: "Discussion",
    icon: MessageCircle,
    colorClass: "category-pill-yellow",
  },
  {
    id: "power",
    label: "Power",
    icon: Star,
    colorClass: "category-pill-black",
  },
];

export const CategoryFilter = ({
  activeCategory,
  onCategoryChange,
  cardCounts,
}: CategoryFilterProps) => {
  return (
    <div className="flex flex-wrap gap-3 justify-center">
      {categories.map(({ id, label, icon: Icon, colorClass }) => (
        <button
          key={id}
          onClick={() => onCategoryChange(id)}
          className={`category-pill ${colorClass} ${activeCategory === id ? "active ring-2 ring-offset-2" : ""}`}
        >
          <div className="flex items-center gap-2">
            <Icon className="w-4 h-4" />
            <span>{label}</span>
            <span
              className={`px-2 py-0.5 rounded-full text-xs font-bold ${
                id === "all" || id === "discussion"
                  ? "bg-black/20"
                  : "bg-white/30"
              }`}
            >
              {cardCounts[id]}
            </span>
          </div>
        </button>
      ))}
    </div>
  );
};
