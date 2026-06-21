/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,jsx}",
  ],
  theme: {
    extend: {
      colors: {
        paper: "#F6F3EC",      // warm paper background
        ink: "#1F2421",         // near-black ink for text
        ledger: "#2B3A32",      // deep forest green - secondary text / borders
        gold: "#9C6B1F",         // muted brass/gold accent (ticker tape, not neon)
        "gold-light": "#C99A4A",
        rule: "#D9D2C2",          // hairline rule color
        positive: "#3F6E4E",       // gains - muted green
        negative: "#9C3B2E",        // losses - brick red
        panel: "#FCFAF5",            // card background, slightly lighter than paper
      },
      fontFamily: {
        serif: ["'Source Serif 4'", "Georgia", "serif"],
        sans: ["'Inter'", "system-ui", "sans-serif"],
        mono: ["'IBM Plex Mono'", "ui-monospace", "monospace"],
      },
      boxShadow: {
        panel: "0 1px 2px rgba(31,36,33,0.06), 0 1px 0 rgba(31,36,33,0.04)",
      },
      borderRadius: {
        sm: "2px",
      },
    },
  },
  plugins: [],
}

