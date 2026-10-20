/**
 * Export backend cache + books into static JSON for the offline build.
 *
 * Mirrors backend/routers/cache.py load_cache(): reads the lightweight
 * plans.json index and reassembles each plan's heavy per-step caches
 * (stepDetailCache + aiCache) from data/cache/steps/<planDir>/step_*.json.
 *
 * Outputs to frontend/public/offline-data/:
 *   - cache.json   { plans, activePlanKey }   (same shape as /api/cache/load)
 *   - books.json   [ { book_id, title, chunk_count } ]  (same as /api/books)
 *
 * Run from the frontend dir: node scripts/export-offline-data.mjs
 */
import crypto from "node:crypto";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { execFileSync } from "node:child_process";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const BACKEND_DATA = path.resolve(__dirname, "../../backend/data");
const CACHE_DIR = path.join(BACKEND_DATA, "cache");
const STEPS_DIR = path.join(CACHE_DIR, "steps");
const PLANS_FILE = path.join(CACHE_DIR, "plans.json");
const BOOKS_DIR = path.join(BACKEND_DATA, "books");
const OUT_DIR = path.resolve(__dirname, "../public/offline-data");

function planDigest(planKey) {
  // Matches Python: hashlib.md5(plan_key.encode("utf-8")).hexdigest()[:8]
  return crypto.createHash("md5").update(planKey, "utf8").digest("hex").slice(0, 8);
}

function findPlanDir(planKey) {
  if (!fs.existsSync(STEPS_DIR)) return null;
  const suffix = `-${planDigest(planKey)}`;
  const match = fs.readdirSync(STEPS_DIR).find((d) => d.endsWith(suffix));
  return match ? path.join(STEPS_DIR, match) : null;
}

function readStepCaches(planKey) {
  const stepDetailCache = {};
  const aiCache = {};
  const dir = findPlanDir(planKey);
  if (!dir || !fs.existsSync(dir)) return { stepDetailCache, aiCache };
  for (const fname of fs.readdirSync(dir)) {
    if (!fname.endsWith(".json")) continue;
    const stepId = fname.slice(0, -".json".length);
    let entry;
    try {
      entry = JSON.parse(fs.readFileSync(path.join(dir, fname), "utf8"));
    } catch {
      continue;
    }
    if (entry.stepDetail != null) stepDetailCache[stepId] = entry.stepDetail;
    if (entry.aiCache != null) aiCache[stepId] = entry.aiCache;
  }
  return { stepDetailCache, aiCache };
}

function buildCache() {
  if (!fs.existsSync(PLANS_FILE)) {
    console.warn("[offline-export] plans.json not found — writing empty cache");
    return { plans: {}, activePlanKey: null };
  }
  const data = JSON.parse(fs.readFileSync(PLANS_FILE, "utf8"));
  const plans = data.plans || {};
  for (const [planKey, plan] of Object.entries(plans)) {
    if (!plan) continue;
    const { stepDetailCache, aiCache } = readStepCaches(planKey);
    plan.stepDetailCache = stepDetailCache;
    plan.aiCache = aiCache;
  }
  return { plans, activePlanKey: data.activePlanKey ?? null };
}

function buildBooks() {
  const books = [];
  if (!fs.existsSync(BOOKS_DIR)) return books;
  for (const filename of fs.readdirSync(BOOKS_DIR)) {
    if (!filename.endsWith(".json")) continue;
    try {
      const data = JSON.parse(fs.readFileSync(path.join(BOOKS_DIR, filename), "utf8"));
      books.push({
        book_id: data.book_id || filename.slice(0, -5),
        title: data.title || "",
        chunk_count: (data.chunks || []).length,
      });
    } catch {
      continue;
    }
  }
  return books;
}

function main() {
  fs.mkdirSync(OUT_DIR, { recursive: true });

  const cache = buildCache();
  const books = buildBooks();

  fs.writeFileSync(path.join(OUT_DIR, "cache.json"), JSON.stringify(cache));
  fs.writeFileSync(path.join(OUT_DIR, "books.json"), JSON.stringify(books));
  if (Object.values(cache.plans).some((plan) => plan?.contentVersion === 3)) {
    execFileSync(process.env.PYTHON || "python3", [
      path.resolve(__dirname, "../../backend/scripts/export_learning_assets.py"), OUT_DIR,
    ], { stdio: "inherit" });
  }

  const planCount = Object.keys(cache.plans).length;
  const stepCount = Object.values(cache.plans).reduce(
    (n, p) => n + Object.keys(p.stepDetailCache || {}).length,
    0
  );
  console.log(
    `[offline-export] wrote ${OUT_DIR}\n` +
      `  cache.json: ${planCount} plan(s), ${stepCount} cached step detail(s), activePlanKey=${cache.activePlanKey}\n` +
      `  books.json: ${books.length} book(s)`
  );
}

main();
