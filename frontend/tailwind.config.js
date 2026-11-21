/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        brand: {
          50: "#f0fdf6",
          100: "#dcfce9",
          200: "#bbf7d3",
          300: "#86efb0",
          400: "#4ade85",
          500: "#22c563",
          600: "#16a34e",
          700: "#15803f",
          800: "#166534",
          900: "#14532b",
        },
        ink: {
          50: "#f7f8f9",
          100: "#eceef1",
          200: "#d5d9e0",
          300: "#b1b9c4",
          400: "#8791a1",
          500: "#697184",
          600: "#545a6c",
          700: "#454958",
          800: "#3b3e4a",
          900: "#25262e",
        },
      },
      fontFamily: {
        sans: ["Inter", "ui-sans-serif", "system-ui", "sans-serif"],
      },
    },
  },
  plugins: [],
};
