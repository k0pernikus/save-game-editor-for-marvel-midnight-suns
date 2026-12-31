import { defineConfig } from "astro/config";

export default defineConfig({
  site: "https://k0pernikus.github.io",
  base: "/save-game-editor-for-marvel-midnight-suns",
  compressHTML: true,
  server: { host: "127.0.0.1" },
});
