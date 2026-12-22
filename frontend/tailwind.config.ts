import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./app/**/*.{ts,tsx}",
    "./components/**/*.{ts,tsx}",
    "./hooks/**/*.{ts,tsx}",
    "./lib/**/*.{ts,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        cream: "#FBF3E4",
        paper: "#FFFAF0",
        line: "#E8D9BC",
        ink: { DEFAULT: "#241B17", soft: "#5E5149" },
        chili: { DEFAULT: "#D3361D", dark: "#A82612", soft: "#FCE3DC" },
        saffron: { DEFAULT: "#F2A20F", dark: "#9A5F00", soft: "#FDEFC8" },
        leaf: { DEFAULT: "#2F7A4F", soft: "#DCEFE2" },
      },
      fontFamily: {
        sans: ["var(--font-inter)", "system-ui", "sans-serif"],
        display: ["var(--font-fraunces)", "Georgia", "serif"],
      },
      boxShadow: {
        lift: "0 1px 0 #E8D9BC, 0 10px 28px -16px rgba(120, 60, 20, 0.35)",
        pop: "0 20px 50px -20px rgba(120, 40, 10, 0.45)",
      },
    },
  },
  plugins: [],
};

export default config;
