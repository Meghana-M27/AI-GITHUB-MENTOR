/** @type {import('tailwindcss').Config} */
export default {
  darkMode: "class",
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        base: {
          DEFAULT: "#10121A",
          surface: "#171A24",
          raised: "#1F2330",
          border: "#2A2F40",
        },
        ink: {
          DEFAULT: "#ECEEF5",
          muted: "#9498AC",
          faint: "#5D6178",
        },
        signal: {
          DEFAULT: "#E8A33D",
          soft: "#F4C878",
        },
        diff: {
          add: "#3FB950",
          addSoft: "#1B3624",
          remove: "#F85149",
          removeSoft: "#3B1E1E",
        },
      },
      fontFamily: {
        display: ["'JetBrains Mono'", "monospace"],
        body: ["'Inter'", "sans-serif"],
        mono: ["'JetBrains Mono'", "monospace"],
      },
      backgroundImage: {
        "grid-fade":
          "radial-gradient(circle at 1px 1px, rgba(148,152,172,0.15) 1px, transparent 0)",
      },
    },
  },
  plugins: [],
};
