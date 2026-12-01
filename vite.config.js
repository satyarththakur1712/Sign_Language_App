import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// default vite config, nothing special here
export default defineConfig({
  plugins: [react()],
});
