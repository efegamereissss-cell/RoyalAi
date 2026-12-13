#!/usr/bin/env node
/**
 * Kurulum dosyasını site klasörüne kopyalar ve version.json'daki SHA-256'yı günceller.
 *
 * Kullanım:
 *   node copy-download.mjs ../dist/setup/"ROYAL AI SETUP.exe"
 */
import { createHash } from "node:crypto";
import { copyFileSync, mkdirSync, readFileSync, statSync, writeFileSync } from "node:fs";
import { basename, dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const src = process.argv[2];
if (!src) {
  console.error("Kullanım: node copy-download.mjs <setup.exe yolu>");
  process.exit(1);
}

const srcAbs = resolve(src);
const target = join(here, "downloads", "ROYAL-AI-SETUP.exe");
mkdirSync(join(here, "downloads"), { recursive: true });
copyFileSync(srcAbs, target);

const bytes = statSync(target).size;
const hash = createHash("sha256").update(readFileSync(target)).digest("hex");

const versionPath = join(here, "version.json");
const version = JSON.parse(readFileSync(versionPath, "utf8"));
version.size = `${(bytes / 1024 / 1024).toFixed(0)} MB`;
version.sha256 = hash;
version.released = new Date().toISOString().slice(0, 10);
writeFileSync(versionPath, JSON.stringify(version, null, 2) + "\n");

console.log(`✓ ${basename(target)} kopyalandı`);
console.log(`  boyut : ${version.size}`);
console.log(`  sha256: ${hash}`);
