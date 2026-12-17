/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        cream: "#F7F5F0",
        card: "#FFFFFF",
        border: "#E8E4DC",
      },
    },
  },
  plugins: [],
};
