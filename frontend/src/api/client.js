import { consumeSSE } from "../utils/sse";
import { mergeLearningCache, localLearningSnapshot } from "../utils/learningCache";

const API_BASE = import.meta.env.VITE_API_BASE || "http://localhost:8002";

// Offline static build (`npm run build:offline`): read bundled JSON instead of
// hitting the backend. Generation/mutation endpoints have no backend to talk
// to, so they reject with a clear message.
const OFFLINE = import.meta.env.VITE_OFFLINE === "true";
const LOCAL_CACHE_KEY = "topdown-learning-cache-v2";

const OFFLINE_DATA = `${import.meta.env.BASE_URL}offline-data`;

async function fetchOfflineJSON(name) {
  const res = await fetch(`${OFFLINE_DATA}/${name}`);
  if (!res.ok) throw new Error(`离线数据加载失败 ${name}: ${res.status}`);
  return res.json();
}

function offlineUnavailable(feature) {
  return Promise.reject(
    new Error(`离线静态模式下「${feature}」不可用，需要运行后端服务。`)
  );
}

export async function postJSON(path, body) {
  const res = await fetch(`${API_BASE}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!res.ok) {
    const text = await res.text();
    throw new Error(`API error ${res.status}: ${text}`);
  }
  return res.json();
}

export async function postSSE(path, body, onEvent) {
  const res = await fetch(`${API_BASE}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!res.ok) {
    const text = await res.text();
    throw new Error(`API error ${res.status}: ${text}`);
  }

  return consumeSSE(res.body, onEvent);
}

export async function fetchBooks() {
  if (OFFLINE) return fetchOfflineJSON("books.json");
  const res = await fetch(`${API_BASE}/api/books`);
  if (!res.ok) throw new Error(`Failed to fetch books: ${res.status}`);
  return res.json();
}

export async function parseBook(name, content) {
  if (OFFLINE) return offlineUnavailable("解析书籍");
  return postJSON("/api/parse-book", { name, content });
}

export async function generateSteps(goal, bookId, onEvent) {
  if (OFFLINE) return offlineUnavailable("生成学习步骤");
  return postSSE("/api/generate-steps", { goal, book_id: bookId }, onEvent);
}

export async function getStepDetail(step, bookId, onEvent, detailLevel = "normal") {
  if (OFFLINE) return offlineUnavailable("生成步骤详情");
  return postSSE("/api/step-detail", { step, book_id: bookId, detail_level: detailLevel }, onEvent);
}

export async function scanGitHub(url) {
  if (OFFLINE) return offlineUnavailable("扫描 GitHub 仓库");
  return postJSON("/api/github-scan", { url });
}

export async function parseGitHubFiles(repoName, files) {
  if (OFFLINE) return offlineUnavailable("解析 GitHub 文件");
  return postJSON("/api/github-parse", { repo_name: repoName, files });
}

export async function chatWithModel(question, stepTitle = "", stepObjective = "", history = [], context = {}) {
  if (OFFLINE) return offlineUnavailable("AI 对话/讲解");
  return postJSON("/api/chat", {
    question,
    step_title: stepTitle,
    step_objective: stepObjective,
    history,
    ...context,
  });
}

export async function webSearch(query, maxResults = 8) {
  if (OFFLINE) return offlineUnavailable("联网搜索");
  return postJSON("/api/web-search", { query, max_results: maxResults });
}

export async function regenerateRadar(step, knowledgeMap = []) {
  if (OFFLINE) return offlineUnavailable("重新生成学习雷达");
  return postJSON("/api/regenerate-radar", { step, knowledge_map: knowledgeMap });
}

export function persistCacheLocally(plans, activePlanKey) {
  try {
    localStorage.setItem(LOCAL_CACHE_KEY, JSON.stringify(localLearningSnapshot(plans, activePlanKey)));
    return true;
  } catch {
    return false;
  }
}

export async function saveCacheToFile(plans, activePlanKey) {
  const savedLocally = persistCacheLocally(plans, activePlanKey);
  if (OFFLINE) {
    if (!savedLocally) throw new Error("浏览器无法保存记录，请检查存储空间或浏览器隐私设置。");
    return { ok: true };
  }
  return postJSON("/api/cache/save", { plans, activePlanKey });
}

export async function loadCacheFromFile() {
  let local = null;
  try { local = JSON.parse(localStorage.getItem(LOCAL_CACHE_KEY)); } catch { /* No usable local snapshot. */ }
  if (OFFLINE) return mergeLearningCache(await fetchOfflineJSON("cache.json"), local);
  try {
    const res = await fetch(`${API_BASE}/api/cache/load`);
    if (!res.ok) throw new Error(`Failed to load cache: ${res.status}`);
    return mergeLearningCache(await res.json(), local);
  } catch (error) {
    if (local?.plans) return local;
    throw error;
  }
}

export async function getKnowledgeMapStatus(bookId) {
  if (OFFLINE) return offlineUnavailable("知识图谱状态");
  const res = await fetch(`${API_BASE}/api/knowledge-map/${bookId}/status`);
  if (!res.ok) throw new Error(`Status check failed: ${res.status}`);
  return res.json();
}

export async function exportBookWiki(bookId) {
  if (OFFLINE) return offlineUnavailable("导出知识图谱");
  return postJSON(`/api/knowledge-map/${bookId}/export`, {});
}

export async function getExportProgress(bookId) {
  if (OFFLINE) return offlineUnavailable("导出进度");
  const res = await fetch(`${API_BASE}/api/knowledge-map/${bookId}/export-progress`);
  if (!res.ok) throw new Error(`Progress check failed: ${res.status}`);
  return res.json();
}

export async function getKnowledgeGraph(bookId) {
  if (OFFLINE) return fetchOfflineJSON(`knowledge-map/${bookId}.json`);
  const res = await fetch(`${API_BASE}/api/knowledge-map/${bookId}/graph`);
  if (!res.ok) throw new Error(`Graph fetch failed: ${res.status}`);
  return res.json();
}

export async function getCurriculumSource(bookId, chunkId) {
  if (OFFLINE) {
    const sources = await fetchOfflineJSON("sources.json");
    const source = sources[bookId]?.[chunkId];
    if (!source) throw new Error("离线包中缺少本段原书内容，请更新离线课程包。");
    return source;
  }
  const res = await fetch(`${API_BASE}/api/curriculum/source/${encodeURIComponent(bookId)}/${encodeURIComponent(chunkId)}`);
  if (!res.ok) throw new Error(`原书内容加载失败（${res.status}），请重试。`);
  return res.json();
}

export function getWorkbenchURL() {
  return OFFLINE ? `${OFFLINE_DATA}/learning-workbench.zip` : `${API_BASE}/api/curriculum/workbench`;
}

export async function fetchLadder() {
  // 阶梯的真相在后端的 artifacts/cards 里，离线包导出不了它。
  if (OFFLINE) return offlineUnavailable('学习台阶梯');
  const response = await fetch(`${API_BASE}/api/ladder`);
  if (!response.ok) throw new Error('阶梯加载失败');
  return response.json();
}

export async function fetchLadderPart(partId) {
  // 零件编号进路径，必须编码；h01 之外的编号以后可能带后缀。
  if (OFFLINE) return offlineUnavailable('零件详情');
  const response = await fetch(`${API_BASE}/api/ladder/parts/${encodeURIComponent(partId)}`);
  if (!response.ok) throw new Error('零件加载失败');
  return response.json();
}

export async function saveLadderCard(partId, text) {
  if (OFFLINE) return offlineUnavailable('卡片保存');
  const response = await fetch(`${API_BASE}/api/ladder/parts/${encodeURIComponent(partId)}/card`, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ text }),
  });
  if (!response.ok) {
    const message = await response.text();
    throw new Error(`卡片保存失败（${response.status}）：${message}`);
  }
  return response.json();
}

export async function fetchAlbum() {
  // 相册不是错误态：离线包里没有快照，就如实说「还没有」。
  if (OFFLINE) return { prompt: 'Every effort moves you', shots: [] };
  const response = await fetch(`${API_BASE}/api/ladder/album`);
  if (!response.ok) throw new Error('相册加载失败');
  return response.json();
}

export async function postCoach(action, partId, payload = {}) {
  // payload 放在前面：调用方不能用自己的 action / part_id 覆盖掉真实值。
  if (OFFLINE) return offlineUnavailable('教练');
  return postJSON('/api/ladder/coach', { ...payload, action, part_id: partId });
}
