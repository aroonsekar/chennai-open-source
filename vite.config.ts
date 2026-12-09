import { defineConfig } from "vite";
export default defineConfig({
  build: {
    rollupOptions: {
      input: {
        game: "index.html",
        world: "world.html",
        walking: "play.html",
        character: "character.html",
        roads: "roads.html",
        driving: "auto.html",
      },
    },
  },
});
