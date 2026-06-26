import { useState, useMemo } from "react";
import { Header } from "@/components/Header";
import { CategoryFilter, CardCategory } from "@/components/CategoryFilter";
import { CourseOverview } from "@/components/CourseOverview";
import { GameCard } from "@/components/GameCard";
import { CardModal } from "@/components/CardModal";
import {
  allCards,
  knowledgeCards,
  quizCards,
  actionCards,
  discussionCards,
  powerCards,
  Card,
} from "@/data/courseContent";

const Index = () => {
  const [activeCategory, setActiveCategory] = useState<CardCategory>("all");
  const [flippedCards, setFlippedCards] = useState<Set<string>>(new Set());
  const [expandedCard, setExpandedCard] = useState<Card | null>(null);
  const [points, setPoints] = useState(0);

  const cardCounts: Record<CardCategory, number> = {
    all: allCards.length,
    knowledge: knowledgeCards.length,
    quiz: quizCards.length,
    action: actionCards.length,
    discussion: discussionCards.length,
    power: powerCards.length,
  };

  const filteredCards = useMemo(() => {
    switch (activeCategory) {
      case "knowledge":
        return knowledgeCards;
      case "quiz":
        return quizCards;
      case "action":
        return actionCards;
      case "discussion":
        return discussionCards;
      case "power":
        return powerCards;
      default:
        return allCards;
    }
  }, [activeCategory]);

  const allCurrentFlipped = useMemo(() => {
    return filteredCards.every((card) => flippedCards.has(card.id));
  }, [filteredCards, flippedCards]);

  const handleFlipCard = (cardId: string) => {
    setFlippedCards((prev) => {
      const newSet = new Set(prev);
      if (newSet.has(cardId)) {
        newSet.delete(cardId);
      } else {
        newSet.add(cardId);
        // Add points when revealing a card for the first time
        const card = allCards.find((c) => c.id === cardId);
        if (card && !prev.has(cardId)) {
          setPoints((p) => p + Math.floor(card.points / 3));
        }
      }
      return newSet;
    });
  };

  const handleFlipAll = () => {
    if (allCurrentFlipped) {
      // Hide all current cards
      setFlippedCards((prev) => {
        const newSet = new Set(prev);
        filteredCards.forEach((card) => newSet.delete(card.id));
        return newSet;
      });
    } else {
      // Reveal all current cards
      setFlippedCards((prev) => {
        const newSet = new Set(prev);
        filteredCards.forEach((card) => {
          if (!prev.has(card.id)) {
            setPoints((p) => p + Math.floor(card.points / 3));
          }
          newSet.add(card.id);
        });
        return newSet;
      });
    }
  };

  const handleResetAll = () => {
    setFlippedCards(new Set());
    setPoints(0);
  };

  const handleExpandCard = (card: Card) => {
    setExpandedCard(card);
  };

  const handleCloseModal = () => {
    setExpandedCard(null);
  };

  // Group cards by type for organized display
  const groupedCards = useMemo(() => {
    if (activeCategory !== "all") {
      return { [activeCategory]: filteredCards };
    }
    return {
      knowledge: knowledgeCards,
      quiz: quizCards,
      action: actionCards,
      discussion: discussionCards,
      power: powerCards,
    };
  }, [activeCategory, filteredCards]);

  const categoryLabels: Record<string, string> = {
    knowledge: "📘 Knowledge Cards — Core Course Content",
    quiz: "🔴 Quiz Cards — Test Your Understanding",
    action: "🟢 Action Cards — Practical Challenges",
    discussion: "🟡 Discussion Cards — Reflect & Share",
    power: "⚫ Power Cards — Game Changers",
  };

  return (
    <div className="min-h-screen bg-background">
      <Header
        points={points}
        onFlipAll={handleFlipAll}
        onResetAll={handleResetAll}
        allFlipped={allCurrentFlipped}
      />

      <main className="container mx-auto px-4 py-8">
        {/* Course Overview */}
        <CourseOverview />

        {/* Category Filter */}
        <div
          className="mb-8 animate-slide-up"
          style={{ animationDelay: "0.1s" }}
        >
          <h3 className="text-center text-lg font-heading font-medium text-muted-foreground mb-4">
            Select Card Type
          </h3>
          <CategoryFilter
            activeCategory={activeCategory}
            onCategoryChange={setActiveCategory}
            cardCounts={cardCounts}
          />
        </div>

        {/* Progress Bar */}
        <div
          className="mb-8 animate-slide-up"
          style={{ animationDelay: "0.2s" }}
        >
          <div className="flex justify-between text-sm text-muted-foreground mb-2">
            <span>Cards Revealed</span>
            <span>
              {flippedCards.size} / {allCards.length}
            </span>
          </div>
          <div className="progress-bar">
            <div
              className="progress-fill"
              style={{
                width: `${(flippedCards.size / allCards.length) * 100}%`,
              }}
            />
          </div>
        </div>

        {/* Cards Grid - Organized by Type */}
        {Object.entries(groupedCards).map(([type, cards]) => (
          <section key={type} className="mb-10 animate-fade-in">
            <h3 className="text-xl font-heading font-semibold text-foreground mb-4 pb-2 border-b border-border">
              {categoryLabels[type]}
            </h3>
            <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-5 xl:grid-cols-6 gap-4">
              {cards.map((card, index) => (
                <div
                  key={card.id}
                  className="animate-scale-in"
                  style={{ animationDelay: `${index * 0.05}s` }}
                >
                  <GameCard
                    card={card}
                    isFlipped={flippedCards.has(card.id)}
                    onFlip={() => handleFlipCard(card.id)}
                    onExpand={() => handleExpandCard(card)}
                  />
                </div>
              ))}
            </div>
          </section>
        ))}

        {/* Instructions */}
        <div className="mt-12 text-center text-muted-foreground animate-fade-in">
          <p className="text-sm">
            💡 <strong>Tip:</strong> Click any card to flip it. Click a revealed
            card to expand and see full details.
          </p>
        </div>
      </main>

      {/* Card Modal */}
      {expandedCard && (
        <CardModal card={expandedCard} onClose={handleCloseModal} />
      )}
    </div>
  );
};

export default Index;
