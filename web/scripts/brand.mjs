import { copyFile, mkdir } from "node:fs/promises";

const destination = new URL("../public/brand/", import.meta.url);
await mkdir(destination, { recursive: true });

for (const [source, name] of [
  ["assets/fonts/PlusJakartaSans-800.ttf", "jakarta.ttf"],
  ["assets/fonts/PlusJakartaSans-OFL.txt", "jakarta-license.txt"],
]) {
  await copyFile(new URL(`../../flutter_client/${source}`, import.meta.url), new URL(name, destination));
}
