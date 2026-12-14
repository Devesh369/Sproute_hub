/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    "./backend/web/templates/**/*.html",
    "./backend/webadmin/templates/**/*.html",
    "./backend/appadmin/templates/**/*.html"
  ],
  theme: {
    extend: {
      colors: {
        leaf: {
          DEFAULT: "#2D5A27",
          light: "#3A6B35",
          dark: "#1F401B"
        },
        cream: {
          DEFAULT: "#FAF7F2",
          dark: "#EFE8DC"
        },
        terracotta: {
          DEFAULT: "#C85A32",
          dark: "#A34522"
        },
        charcoal: {
          DEFAULT: "#1F2421",
          muted: "#4A524D"
        }
      },
      fontFamily: {
        display: ["Fraunces", "Georgia", "serif"],
        sans: ["Inter", "system-ui", "sans-serif"]
      }
    }
  },
  plugins: []
};
