// Lance le site comme l'image Docker (web/Dockerfile) : le serveur « standalone » de next build, avec public/ et
// .next/static copiés à côté. À lancer après npm run build.
import { cpSync, existsSync } from "node:fs";
import path from "node:path";

const root = path.join(import.meta.dirname, "..");
const standalone = path.join(root, ".next", "standalone");
if (!existsSync(path.join(standalone, "server.js"))) {
  console.error("pas de build : lancer d'abord npm run build");
  process.exit(1);
}
cpSync(path.join(root, "public"), path.join(standalone, "public"), { recursive: true });
cpSync(path.join(root, ".next", "static"), path.join(standalone, ".next", "static"), { recursive: true });
process.chdir(standalone);
await import(path.join(standalone, "server.js"));
