import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./src/pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/components/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/app/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        forest: {
          DEFAULT: "#14231E",
          deep: "#0E1A16",
          soft: "#1E332C",
          muted: "#2A443B",
        },
        gold: {
          DEFAULT: "#D2B77C",
          light: "#E4CF9E",
          dark: "#B49552",
          amber: "#DF9E28",
        },
        ivory: {
          DEFAULT: "#EAE7DC",
          paper: "#F7F5EF",
          warm: "#F1EEE6",
          line: "#DCD7C9",
        },
        sage: {
          DEFAULT: "#7C9780",
          soft: "#A7B9A9",
          dark: "#56705A",
          olive: "#628532",
        },
        danger: "#A63A32",
      },
      fontFamily: {
        sans: ["var(--font-manrope)", "system-ui", "sans-serif"],
        serif: ["var(--font-fraunces)", "Georgia", "serif"],
        mono: ["var(--font-jetbrains)", "ui-monospace", "monospace"],
      },
      boxShadow: {
        glass: "0 20px 60px -20px rgba(20, 35, 30, 0.16)",
        card: "0 1px 2px rgba(20, 35, 30, 0.04), 0 8px 24px -12px rgba(20, 35, 30, 0.08)",
        "card-hover": "0 4px 12px rgba(20, 35, 30, 0.06), 0 20px 44px -16px rgba(20, 35, 30, 0.14)",
        gold: "0 0 0 1px rgba(210, 183, 124, 0.35), 0 12px 32px -10px rgba(210, 183, 124, 0.25)",
      },
      borderRadius: {
        "2xl": "1.125rem",
        "3xl": "1.5rem",
      },
      keyframes: {
        marquee: {
          "0%": { transform: "translateX(0%)" },
          "100%": { transform: "translateX(-50%)" },
        },
        shimmer: {
          "0%": { backgroundPosition: "-200% 0" },
          "100%": { backgroundPosition: "200% 0" },
        },
        pulseSoft: {
          "0%, 100%": { opacity: "0.7" },
          "50%": { opacity: "1" },
        },
      },
      animation: {
        marquee: "marquee 36s linear infinite",
        shimmer: "shimmer 3.2s linear infinite",
        "pulse-soft": "pulseSoft 2.4s ease-in-out infinite",
      },
    },
  },
  plugins: [],
};

export default config;
