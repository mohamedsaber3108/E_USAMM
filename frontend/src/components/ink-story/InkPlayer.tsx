/**
 * InkPlayer - Interactive narrative player using inkjs (MIT license)
 *
 * Feature: P27-09 INK_STORY_ENABLED
 * License: inkjs v2.2.0 is MIT licensed
 *
 * Usage:
 *   <InkPlayer storyUrl="/stories/mystory.json" />
 */
import React, { useEffect, useState, useCallback } from 'react';
import { Story } from 'inkjs';

interface InkPlayerProps {
  /** URL to fetch the compiled ink story JSON */
  storyUrl: string;
  /** Optional CSS class for styling */
  className?: string;
  /** Callback when story completes */
  onComplete?: () => void;
}

interface StoryState {
  text: string[];
  choices: { text: string; index: number }[];
  isComplete: boolean;
  tags: string[];
}

/**
 * InkPlayer component renders an ink narrative story interactively.
 * Uses inkjs (MIT) to run compiled .ink.json stories in the browser.
 */
export function InkPlayer({ storyUrl, className, onComplete }: InkPlayerProps): React.ReactElement {
  const [story, setStory] = useState<Story | null>(null);
  const [state, setState] = useState<StoryState>({
    text: [],
    choices: [],
    isComplete: false,
    tags: [],
  });
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  // Load story from URL
  useEffect(() => {
    setLoading(true);
    setError(null);

    fetch(storyUrl)
      .then((res) => {
        if (!res.ok) throw new Error(`Failed to load story: ${res.status}`);
        return res.json();
      })
      .then((json) => {
        const inkStory = new Story(json);
        setStory(inkStory);
        advanceStory(inkStory);
      })
      .catch((err) => {
        setError(err.message);
        setLoading(false);
      });
  }, [storyUrl]);

  // Advance story to next choice or end
  const advanceStory = useCallback((inkStory: Story) => {
    const text: string[] = [];
    const tags: string[] = [];

    while (inkStory.canContinue) {
      text.push(inkStory.Continue() || '');
      if (inkStory.currentTags) {
        tags.push(...inkStory.currentTags);
      }
    }

    const choices = inkStory.currentChoices.map((c) => ({
      text: c.text,
      index: c.index,
    }));

    const isComplete = !inkStory.canContinue && choices.length === 0;

    setState({ text, choices, isComplete, tags });
    setLoading(false);

    if (isComplete && onComplete) {
      onComplete();
    }
  }, [onComplete]);

  // Handle choice selection
  const selectChoice = useCallback((index: number) => {
    if (!story) return;

    story.ChooseChoiceIndex(index);
    advanceStory(story);
  }, [story, advanceStory]);

  // Restart story
  const restart = useCallback(() => {
    if (!story) return;
    story.ResetState();
    advanceStory(story);
  }, [story, advanceStory]);

  if (loading) {
    return (
      <div className={className} data-testid="ink-player-loading">
        Loading story...
      </div>
    );
  }

  if (error) {
    return (
      <div className={className} data-testid="ink-player-error" role="alert">
        Error: {error}
      </div>
    );
  }

  return (
    <div className={className} data-testid="ink-player">
      {/* Story text content */}
      <div data-testid="ink-story-text" className="ink-story-text">
        {state.text.map((line, i) => (
          <p key={i}>{line}</p>
        ))}
      </div>

      {/* Tags (for debugging/metadata) */}
      {state.tags.length > 0 && (
        <div data-testid="ink-story-tags" className="ink-story-tags" hidden>
          {state.tags.map((tag, i) => (
            <span key={i}>{tag}</span>
          ))}
        </div>
      )}

      {/* Choices */}
      {state.choices.length > 0 && (
        <div data-testid="ink-story-choices" className="ink-story-choices" role="list">
          {state.choices.map((choice) => (
            <button
              key={choice.index}
              onClick={() => selectChoice(choice.index)}
              data-testid={`choice-${choice.index}`}
              role="listitem"
            >
              {choice.text}
            </button>
          ))}
        </div>
      )}

      {/* Story complete */}
      {state.isComplete && (
        <div data-testid="ink-story-complete" className="ink-story-complete">
          <p>Story complete.</p>
          <button onClick={restart} data-testid="ink-restart">
            Restart
          </button>
        </div>
      )}
    </div>
  );
}

export default InkPlayer;
