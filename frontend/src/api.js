import { API_BASE_URL } from './config';


let googleKey = null;
export const setGoogleKey = (key) => {
  googleKey = key || null;
};

function readDetail(data) {
  const detail = data && data.detail;
  if (typeof detail === 'string') return detail;
  if (Array.isArray(detail) && detail.length) {
    const first = detail[0];
    const field = first.loc && first.loc[first.loc.length - 1];
    return field ? `${field}: ${first.msg}` : first.msg;
  }
  return null;
}

// Shown to the user: no server URL. Details go to the dev console only.
const networkError = (e) => {
  console.log('Network error:', API_BASE_URL, e && e.message);
  return 'Cannot reach the server. Please check your internet connection and try again.';
};

// JSON requests (auth endpoints)
async function request(path, { method = 'POST', body, token } = {}) {
  const headers = { 'Content-Type': 'application/json' };
  if (token) headers.Authorization = `Bearer ${token}`;

  let res;
  try {
    res = await fetch(`${API_BASE_URL}${path}`, {
      method,
      headers,
      body: body ? JSON.stringify(body) : undefined,
    });
  } catch (e) {
    throw new Error(networkError(e));
  }

  let data = null;
  try {
    data = await res.json();
  } catch (e) {}

  if (!res.ok) throw new Error(readDetail(data) || `Request failed (${res.status})`);
  return data;
}


function xhrSend(url, { method, headers, form }) {
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    xhr.open(method, url);
    Object.entries(headers).forEach(([k, v]) => xhr.setRequestHeader(k, v));
    xhr.timeout = 120000; // LLM calls can be slow
    xhr.onload = () => {
      let data = null;
      try {
        data = JSON.parse(xhr.responseText);
      } catch (e) {}
      resolve({ ok: xhr.status >= 200 && xhr.status < 300, status: xhr.status, data });
    };
    xhr.onerror = () => reject(new Error('Network request failed'));
    xhr.ontimeout = () => reject(new Error('Request timed out'));
    xhr.send(form || null);
  });
}


async function formRequest(path, { method = 'POST', form, token } = {}) {
  const headers = {};
  if (token) headers.Authorization = `Bearer ${token}`;
  if (googleKey) headers['X-Google-Api-Key'] = googleKey;

  let r;
  try {
    r = await xhrSend(`${API_BASE_URL}${path}`, { method, headers, form });
  } catch (e) {
    throw new Error(networkError(e));
  }

  if (!r.ok) throw new Error(readDetail(r.data) || `Request failed (${r.status})`);
  return r.data;
}


export const registerUser = (username, email, password) =>
  request('/auth/register', { body: { username, email, password } });

export const loginUser = (username, password) =>
  request('/auth/login', { body: { username, password } });

export const deleteAccount = (token, username, password) =>
  request('/auth/delete-account', { method: 'DELETE', token, body: { username, password } });


export async function validateGoogleKey(key) {
  try {
    const res = await fetch('https://generativelanguage.googleapis.com/v1beta/models?pageSize=1', {
      headers: { 'x-goog-api-key': key },
    });
    if (res.ok) return { ok: true };
    if (res.status === 400 || res.status === 401 || res.status === 403) {
      return { ok: false, message: 'Google rejected this key. Copy it again from aistudio.google.com/apikey.' };
    }
    return { ok: false, message: `Google returned status ${res.status}. Try again in a moment.` };
  } catch (e) {
    return { ok: false, message: 'Could not reach Google. Check your internet connection.' };
  }
}



export async function startSkillsInterview(token, skills, number) {
  const data = await formRequest(
    `/skills/generate-questions-from-skills?skills=${encodeURIComponent(skills)}&number=${number}`,
    { token }
  );
  const flat = data.questions.flatMap((g) => g.questions);
  return {
    mode: 'skills',
    sessionId: data.session_id,
    questions: flat.map((q, i) => ({ id: String(i), text: q, tag: 'Skills' })),
  };
}

export async function startResumeInterview(token, file, count) {
  if (!file || !file.uri) throw new Error('Resume file is missing. Please pick it again.');
  const form = new FormData();
  form.append('file', {
    uri: file.uri,
    name: file.name || 'resume.pdf',
    type: file.mimeType || 'application/pdf',
  });
  const data = await formRequest(`/resume/generate-questions?count=${count}`, { form, token });
  return {
    mode: 'resume',
    sessionId: data.session_id,
    questions: data.questions.map((q) => ({
      id: q.question_id,
      text: q.question,
      tag: q.skill_or_project,
    })),
  };
}


export async function submitAnswer(token, session, question, { text, audioUri }) {
  const form = new FormData();
  form.append('session_id', session.sessionId);
  const audio = audioUri ? { uri: audioUri, name: 'answer.m4a', type: 'audio/m4a' } : null;

  if (session.mode === 'skills') {
    form.append('question_index', question.id);
    if (audio) {
      form.append('audio', audio);
      const r = await formRequest('/skills/submit-voice-answer', { form, token });
      return { score: r.score, feedback: r.feedback, transcript: r.transcribed_text };
    }
    form.append('answer', text);
    const r = await formRequest('/skills/submit-text-answer', { form, token });
    return { score: r.score, feedback: r.feedback };
  }

  form.append('question_id', question.id);
  form.append('answer_type', audio ? 'voice' : 'typing');
  if (audio) form.append('audio', audio);
  else form.append('answer_text', text);
  const r = await formRequest('/resume/submit-answer', { form, token });
  return { score: r.evaluation.score, feedback: r.evaluation.feedback, transcript: r.evaluation.answer };
}

export async function getReport(token, session, candidateName) {
  if (session.mode === 'skills') {
    const form = new FormData();
    form.append('session_id', session.sessionId);
    if (candidateName) form.append('candidate_name', candidateName);
    return formRequest('/skills/generate-report', { form, token });
  }
  const q = candidateName ? `?candidate_name=${encodeURIComponent(candidateName)}` : '';
  return formRequest(`/resume/report/${session.sessionId}${q}`, { method: 'GET', token });
}