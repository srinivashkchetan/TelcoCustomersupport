/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        // NovaCell brand placeholders — swap for real tokens.
        nova: {
          DEFAULT: "#5b3df5",
          fg: "#ffffff",
          muted: "#6b7280",
        },
      },
    },
  },
  plugins: [],
};
