import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Em desenvolvimento o acesso é feito pelo Nginx (porta NGINX_HOST_PORT),
// que encaminha /api para o backend e o restante para este servidor.
export default defineConfig({
  plugins: [react()],
  server: { host: true, port: 5173, strictPort: true },
});
