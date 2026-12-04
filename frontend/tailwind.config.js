/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    "./app/**/*.{js,jsx}",
    "./components/**/*.{js,jsx}",
    "./features/**/*.{js,jsx}",
  ],
  theme: {
    extend: {
      colors: {
        primary: "#171717",
        positive: "#16a34a",
        negative: "#dc2626",
        warning: "#d97706",
      },
    },
  },
  plugins: [],
};
