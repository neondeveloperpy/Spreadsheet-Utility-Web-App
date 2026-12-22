/** Tailwind build config. Rebuild the stylesheet with:
 *   npx tailwindcss@3.4.17 -c tailwind.config.js -i assets/tailwind.input.css -o static/css/tailwind.css --minify
 *
 * Brand tokens come from the logo: deep indigo, white faces and a grey
 * "extruded" side face. The `blue` scale is remapped to that indigo so every
 * existing blue-* class picks up the brand colour.
 */
module.exports = {
  content: ["./app/**/*.py", "./static/js/app.js"],
  theme: {
    extend: {
      fontFamily: {
        sans: ['"Bricolage Grotesque Variable"', "ui-sans-serif", "system-ui", "-apple-system", '"Segoe UI"', "Roboto", "sans-serif"],
      },
      colors: {
        ink: "#17019E",
        night: "#0E0066",
        side: "#C4C4D6",
        marker: "#FFD93D",
        paper: "#F4F3FD",
        blue: {
          50: "#F0EEFF", 100: "#E2DEFF", 200: "#C7BFFF", 300: "#A294FF", 400: "#7A66F5",
          500: "#4F37D6", 600: "#2D12B8", 700: "#17019E", 800: "#11007A", 900: "#0B0052",
        },
        slate: { 200: "#DAD8F0", 300: "#C5C2E4" },
      },
      borderRadius: { lg: "4px", xl: "6px", "2xl": "8px" },
      boxShadow: {
        sm: "2px 2px 0 0 #A9A8D0",
        md: "4px 4px 0 0 #A9A8D0",
        lg: "6px 6px 0 0 #A9A8D0",
      },
    },
  },
  plugins: [],
};
