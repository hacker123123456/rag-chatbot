/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      colors: {
        paper: "#FAF7F0",
        "paper-dim": "#F1ECE0",
        ink: "#211F1B",
        "ink-soft": "#5B564C",
        "ink-faint": "#8C8677",
        rule: "#DDD5C3",
        accent: "#2B5D5E",
        "accent-soft": "#E1EAE7",
        "accent-strong": "#1B4142",
        flag: "#A8451F",
        "flag-soft": "#F3E4DA",
      },
      fontFamily: {
        serif: ["'Source Serif 4'", "ui-serif", "Georgia", "serif"],
        sans: ["'Inter'", "ui-sans-serif", "system-ui", "sans-serif"],
        mono: ["'IBM Plex Mono'", "ui-monospace", "SFMono-Regular", "monospace"],
      },
      boxShadow: {
        card: "0 1px 0 rgba(33,31,27,0.08), 0 6px 16px -8px rgba(33,31,27,0.18)",
      },
    },
  },
  plugins: [],
};
