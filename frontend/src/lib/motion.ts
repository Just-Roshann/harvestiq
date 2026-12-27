/**
 * HARVESTIQ Central Motion Design Language
 * Unified animation profiles, springs, easings, and durations across the entire platform.
 */

export const MOTION_EASE = {
  refined: [0.22, 1, 0.36, 1] as const,
  cinematic: [0.16, 1, 0.3, 1] as const,
  elasticOut: [0.34, 1.56, 0.64, 1] as const,
  exit: [0.4, 0, 1, 1] as const,
};

export const MOTION_DURATION = {
  instant: 0.14,
  fast: 0.24,
  refined: 0.42,
  cinematic: 0.85,
  counter: 0.9,
};

export const MOTION_SPRING = {
  tactile: { type: "spring" as const, stiffness: 420, damping: 28, mass: 0.7 },
  magnetic: { type: "spring" as const, stiffness: 260, damping: 20, mass: 0.45 },
  card: { type: "spring" as const, stiffness: 320, damping: 26, mass: 0.85 },
  cursor: { type: "spring" as const, stiffness: 520, damping: 36, mass: 0.35 },
  cursorRing: { type: "spring" as const, stiffness: 180, damping: 22, mass: 0.6 },
  settle: { type: "spring" as const, stiffness: 210, damping: 24, mass: 0.9 },
};

export const MOTION_STAGGER = {
  tight: 0.045,
  normal: 0.075,
  editorial: 0.11,
};

export const MOTION_PROFILES = {
  INSTANT: { duration: MOTION_DURATION.instant, ease: MOTION_EASE.refined },
  REFINED: { duration: MOTION_DURATION.refined, ease: MOTION_EASE.refined },
  SPRING: MOTION_SPRING.tactile,
  CINEMATIC: { duration: MOTION_DURATION.cinematic, ease: MOTION_EASE.cinematic },
  SCROLL_LINKED: { scrub: 0.85, ease: "none" as const },
};
