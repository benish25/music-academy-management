/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        navy: {
          950: "#060B18",
          900: "#0B1120",
          800: "#111A2E",
          700: "#1B2642",
        },
        accent: {
          50: "#F5F3FF",
          100: "#EDE9FE",
          200: "#DDD6FE",
          500: "#8B5CF6",
          600: "#7C3AED",
          700: "#6D28D9",
        },
      },
      fontFamily: {
        sans: ["Inter", "system-ui", "sans-serif"],
        display: ["Plus Jakarta Sans", "Inter", "system-ui", "sans-serif"],
      },
      boxShadow: {
        card: "0 1px 3px 0 rgba(11, 17, 32, 0.06), 0 1px 2px -1px rgba(11, 17, 32, 0.04)",
        elevated: "0 10px 25px -5px rgba(11, 17, 32, 0.08), 0 8px 10px -6px rgba(11, 17, 32, 0.04)",
      },
    },
  },
  plugins: [],
};
