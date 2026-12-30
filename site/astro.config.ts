import { defineConfig } from "astro/config";

export default defineConfig({
  site: "https://k0pernikus.github.io",
  base: "/save-game-editor-for-marvel-midnight-suns",
  compressHTML: true,
  image: { domains: ["raw.githubusercontent.com"] },
  server: { host: "127.0.0.1" },
});
