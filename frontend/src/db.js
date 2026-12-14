import * as SQLite from 'expo-sqlite';

let dbPromise = null;

function getDb() {
  if (!dbPromise) {
    dbPromise = (async () => {
      const db = await SQLite.openDatabaseAsync('interviews.db');
      await db.execAsync(`
        CREATE TABLE IF NOT EXISTS reports (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          username TEXT NOT NULL,
          session_id TEXT NOT NULL,
          mode TEXT,
          score_percent INTEGER,
          rating TEXT,
          total_questions INTEGER,
          answered INTEGER,
          created_at TEXT NOT NULL,
          data TEXT NOT NULL,
          UNIQUE (username, session_id)
        );
      `);
      return db;
    })();
  }
  return dbPromise;
}

export async function saveReport(username, mode, report) {
  const db = await getDb();
  const o = report.overall_performance || {};
  const sid = String((report.candidate_information || {}).session_id || Date.now());
  await db.runAsync(
    `INSERT OR REPLACE INTO reports
     (username, session_id, mode, score_percent, rating, total_questions, answered, created_at, data)
     VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)`,
    [username, sid, mode, o.score_percent ?? 0, o.rating ?? '', o.total_questions ?? 0,
     o.answered ?? 0, new Date().toISOString(), JSON.stringify(report)]
  );
}

export async function listReports(username) {
  const db = await getDb();
  return db.getAllAsync(
    `SELECT id, mode, score_percent, rating, total_questions, answered, created_at
     FROM reports WHERE username = ? ORDER BY created_at DESC`,
    [username]
  );
}

export async function loadReport(id) {
  const db = await getDb();
  const row = await db.getFirstAsync('SELECT data FROM reports WHERE id = ?', [id]);
  return row ? JSON.parse(row.data) : null;
}

export async function deleteReport(id) {
  const db = await getDb();
  await db.runAsync('DELETE FROM reports WHERE id = ?', [id]);
}

export async function clearUserReports(username) {
  const db = await getDb();
  await db.runAsync('DELETE FROM reports WHERE username = ?', [username]);
}