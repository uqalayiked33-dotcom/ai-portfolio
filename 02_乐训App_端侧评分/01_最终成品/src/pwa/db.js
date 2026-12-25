// src/pwa/db.js
// 乐训 web-pwa IndexedDB 封装（ES module，浏览器端）
// 训练会话持久化：含分数 JSON 与录音 blob 引用，刷新后可回看历史（T6）。

const DB_NAME = "letrain";
const DB_VERSION = 1;
const STORE_SESSIONS = "sessions";

// 打开（或首次创建）数据库。升级时建表并建索引。
export function openDB() {
  return new Promise((resolve, reject) => {
    if (typeof indexedDB === "undefined") {
      reject(new Error("当前环境不支持 IndexedDB"));
      return;
    }
    const req = indexedDB.open(DB_NAME, DB_VERSION);
    req.onupgradeneeded = (event) => {
      const db = event.target.result;
      if (!db.objectStoreNames.contains(STORE_SESSIONS)) {
        const store = db.createObjectStore(STORE_SESSIONS, {
          keyPath: "id",
        });
        store.createIndex("byCreatedAt", "createdAt", { unique: false });
        store.createIndex("byExercise", "exercise", { unique: false });
      }
    };
    req.onsuccess = () => resolve(req.result);
    req.onerror = () => reject(req.error);
  });
}

// 生成会话 id：时间戳 + 随机后缀，避免多会话碰撞。
function makeId() {
  return `${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 8)}`;
}

/**
 * 保存一次训练会话。
 * @param {object} session 字段：
 *   - exercise {string} 练习名/曲目标识
 *   - score {object} 评分 JSON（T5/T9 产出，可序列化）
 *   - audioBlob {Blob} [可选] 录音 blob（m4a/webm/wav）
 *   - meta {object} [可选] 附加信息（BPM、拍号等）
 *   - instrumentId {string} [可选] 所选乐器 id（v1 新增）
 *   - instrumentType {string} [可选] 乐器发音类型，如 "percussion"（v1 新增）
 * @returns {Promise<string>} 会话 id
 */
export async function putSession(session) {
  if (!session || typeof session !== "object") {
    throw new Error("putSession 需要一个会话对象");
  }
  const db = await openDB();
  try {
    // meta 向后兼容：若调用方在顶层传了 instrumentId/instrumentType，也并入 meta 记录
    const metaIn = session.meta ?? {};
    const meta = {
      ...metaIn,
      instrumentId:
        session.instrumentId ?? metaIn.instrumentId ?? null,
      instrumentType:
        session.instrumentType ?? metaIn.instrumentType ?? null,
    };
    const record = {
      id: session.id ?? makeId(),
      exercise: session.exercise ?? "untitled",
      score: session.score ?? null,
      audioBlob: session.audioBlob ?? null, // 直接存 Blob，IndexedDB 原生支持
      audioType: session.audioBlob ? (session.audioBlob.type || "audio/webm") : null,
      meta,
      createdAt: session.createdAt ?? Date.now(),
    };
    return await new Promise((resolve, reject) => {
      const tx = db.transaction(STORE_SESSIONS, "readwrite");
      const req = tx.objectStore(STORE_SESSIONS).put(record);
      req.onsuccess = () => resolve(record.id);
      req.onerror = () => reject(req.error);
    });
  } finally {
    db.close();
  }
}

// 取回单条会话（含录音 blob）。
export async function getSession(id) {
  const db = await openDB();
  try {
    return await new Promise((resolve, reject) => {
      const tx = db.transaction(STORE_SESSIONS, "readonly");
      const req = tx.objectStore(STORE_SESSIONS).get(id);
      req.onsuccess = () => resolve(req.result || null);
      req.onerror = () => reject(req.error);
    });
  } finally {
    db.close();
  }
}

/**
 * 列出历史会话（不含录音 blob 主体，仅摘要）按时间倒序。
 * @param {object} [opts]
 * @param {number} [opts.limit] 最多返回条数
 * @returns {Promise<Array>} 摘要列表
 */
export async function getSessions(opts = {}) {
  const db = await openDB();
  try {
    return await new Promise((resolve, reject) => {
      const tx = db.transaction(STORE_SESSIONS, "readonly");
      const store = tx.objectStore(STORE_SESSIONS);
      const idx = store.index("byCreatedAt");
      const out = [];
      // 倒序游标
      const req = idx.openCursor(null, "prev");
      req.onsuccess = (e) => {
        const cursor = e.target.result;
        if (!cursor) {
          resolve(opts.limit ? out.slice(0, opts.limit) : out);
          return;
        }
        const r = cursor.value;
        out.push({
          id: r.id,
          exercise: r.exercise,
          score: r.score,
          meta: r.meta,
          createdAt: r.createdAt,
          hasAudio: !!r.audioBlob,
          audioType: r.audioType,
        });
        if (opts.limit && out.length >= opts.limit) {
          resolve(out);
          return;
        }
        cursor.continue();
      };
      req.onerror = () => reject(req.error);
    });
  } finally {
    db.close();
  }
}

// 删除一条会话。
export async function deleteSession(id) {
  const db = await openDB();
  try {
    return await new Promise((resolve, reject) => {
      const tx = db.transaction(STORE_SESSIONS, "readwrite");
      const req = tx.objectStore(STORE_SESSIONS).delete(id);
      req.onsuccess = () => resolve(true);
      req.onerror = () => reject(req.error);
    });
  } finally {
    db.close();
  }
}
