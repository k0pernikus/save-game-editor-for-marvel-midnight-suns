import { defineConfig, fontProviders } from "astro/config";

export default defineConfig({
  site: "https://k0pernikus.github.io",
  base: "/save-game-editor-for-marvel-midnight-suns",
  compressHTML: true,
  image: { domains: ["raw.githubusercontent.com"] },
  fonts: [
    {
      provider: fontProviders.fontsource(),
      name: "Saira Stencil One",
      cssVariable: "--font-stamp",
      weights: [400],
      styles: ["normal"],
      subsets: ["latin"],
    },
  ],
});
