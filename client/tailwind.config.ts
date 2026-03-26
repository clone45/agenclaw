import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./src/pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/components/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/app/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        primary: "#4F46E5",
        "primary-dark": "#3730A3",
        secondary: "#C7D2FE",
        background: "#F9FAFB",
        "background-alt": "#EEF2FF",
        text: "#1F2937",
        "text-muted": "#6B7280",
      },
    },
  },
  plugins: [require("@tailwindcss/typography")],
};

export default config;
