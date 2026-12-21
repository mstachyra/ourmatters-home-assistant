import { defineConfig } from "vite";

// Jeden plik ES module z wbudowanym Lit, zapisywany bezpośrednio do integracji (serwuje go HA).
export default defineConfig({
  build: {
    lib: { entry: "src/ourmatters-card.ts", formats: ["es"], fileName: () => "ourmatters-card.js" },
    outDir: "../custom_components/ourmatters/frontend",
    emptyOutDir: false,
    target: "es2022",
    minify: true,
    sourcemap: false,
  },
});
