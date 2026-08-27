import { describe, it, expect, beforeEach, vi } from 'vitest';
import {
  shouldShowOnboarding,
  isOnboardingComplete,
  resetOnboarding,
} from './engine';

const STORAGE_KEY = 'eusam_onboarding';

describe('TourEngine', () => {
  beforeEach(() => {
    localStorage.clear();
  });

  describe('shouldShowOnboarding', () => {
    it('returns true when no onboarding state exists in localStorage', () => {
      expect(shouldShowOnboarding()).toBe(true);
    });

    it('returns false when onboarding is marked completed', () => {
      localStorage.setItem(
        STORAGE_KEY,
        JSON.stringify({ currentIndex: 10, completed: true, skipped: false })
      );
      expect(shouldShowOnboarding()).toBe(false);
    });

    it('returns false when onboarding is marked skipped', () => {
      localStorage.setItem(
        STORAGE_KEY,
        JSON.stringify({ currentIndex: 3, completed: false, skipped: true })
      );
      expect(shouldShowOnboarding()).toBe(false);
    });

    it('returns true when onboarding is in progress (not completed or skipped)', () => {
      localStorage.setItem(
        STORAGE_KEY,
        JSON.stringify({ currentIndex: 5, completed: false, skipped: false })
      );
      expect(shouldShowOnboarding()).toBe(true);
    });
  });

  describe('isOnboardingComplete', () => {
    it('returns false when localStorage is empty', () => {
      expect(isOnboardingComplete()).toBe(false);
    });

    it('returns true when completed flag is set', () => {
      localStorage.setItem(
        STORAGE_KEY,
        JSON.stringify({ completed: true, skipped: false })
      );
      expect(isOnboardingComplete()).toBe(true);
    });

    it('returns true when skipped flag is set', () => {
      localStorage.setItem(
        STORAGE_KEY,
        JSON.stringify({ completed: false, skipped: true })
      );
      expect(isOnboardingComplete()).toBe(true);
    });
  });

  describe('resetOnboarding', () => {
    it('clears onboarding state from localStorage', () => {
      localStorage.setItem(
        STORAGE_KEY,
        JSON.stringify({ completed: true, skipped: false })
      );
      resetOnboarding();
      expect(localStorage.getItem(STORAGE_KEY)).toBeNull();
    });

    it('after reset, shouldShowOnboarding returns true', () => {
      localStorage.setItem(
        STORAGE_KEY,
        JSON.stringify({ completed: true, skipped: false })
      );
      resetOnboarding();
      expect(shouldShowOnboarding()).toBe(true);
    });
  });

  describe('resume from partial tour', () => {
    it('persisted currentIndex reflects where user left off', () => {
      localStorage.setItem(
        STORAGE_KEY,
        JSON.stringify({
          currentIndex: 7,
          completed: false,
          skipped: false,
          startedAt: '2026-01-01T00:00:00Z',
          lastPage: '/courses',
        })
      );

      const state = JSON.parse(localStorage.getItem(STORAGE_KEY)!);
      expect(state.currentIndex).toBe(7);
      expect(state.lastPage).toBe('/courses');
      expect(shouldShowOnboarding()).toBe(true);
    });

    it('handles corrupted localStorage gracefully', () => {
      localStorage.setItem(STORAGE_KEY, 'not valid json{{{');
      expect(isOnboardingComplete()).toBe(false);
      expect(shouldShowOnboarding()).toBe(true);
    });
  });
});
