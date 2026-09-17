const API_BASE = "http://localhost:8002";

// Offline static build (`npm run build:offline`): read bundled JSON instead of
// hitting the backend. Generation/mutation endpoints have no backend to talk
// to, so they reject with a clear message.
const OFFLINE = import.meta.env.VITE_OFFLINE === "true";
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

  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;

    buffer += decoder.decode(value, { stream: true });
    const lines = buffer.split("\n");
    buffer = lines.pop() || "";

    let currentEvent = "message";
    for (const line of lines) {
      if (line.startsWith("event:")) {
        currentEvent = line.slice(6).trim();
      } else if (line.startsWith("data:")) {
        const dataStr = line.slice(5).trim();
        if (!dataStr) continue;
        try {
          const data = JSON.parse(dataStr);
          onEvent(currentEvent, data);
        } catch {
          onEvent(currentEvent, dataStr);
        }
        currentEvent = "message";
      }
    }
  }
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

export async function getStepDetail(step, bookId, onEvent, detailLevel = "normal", previousSteps = [], learningContext = []) {
  if (OFFLINE) return offlineUnavailable("生成步骤详情");
  return postSSE("/api/step-detail", {
    step,
    book_id: bookId,
    detail_level: detailLevel,
    previous_steps: previousSteps,
    learning_context: learningContext,
  }, onEvent);
}

export async function scanGitHub(url) {
  if (OFFLINE) return offlineUnavailable("扫描 GitHub 仓库");
  return postJSON("/api/github-scan", { url });
}

export async function parseGitHubFiles(repoName, files) {
  if (OFFLINE) return offlineUnavailable("解析 GitHub 文件");
  return postJSON("/api/github-parse", { repo_name: repoName, files });
}

export async function chatWithModel(question, stepTitle = "", stepObjective = "", history = [], learningContext = []) {
  if (OFFLINE) return offlineUnavailable("AI 对话/讲解");
  return postJSON("/api/chat", {
    question,
    step_title: stepTitle,
    step_objective: stepObjective,
    history,
    learning_context: learningContext,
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

export async function saveCacheToFile(plans, activePlanKey) {
  if (OFFLINE) return { ok: true }; // no backend to persist to in static mode
  return postJSON("/api/cache/save", { plans, activePlanKey });
}

export async function loadCacheFromFile() {
  if (OFFLINE) return fetchOfflineJSON("cache.json");
  const res = await fetch(`${API_BASE}/api/cache/load`);
  if (!res.ok) throw new Error(`Failed to load cache: ${res.status}`);
  return res.json();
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
