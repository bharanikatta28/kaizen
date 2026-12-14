
const esc = (s) =>
  String(s == null ? '' : s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const num = (n) => (Number.isFinite(Number(n)) ? Number(n) : 0);

const barRow = (label, pct, right) => {
  const p = Math.max(0, Math.min(100, num(pct)));
  return `<tr><td style="padding:8px 0 2px 0;font-size:13px">${esc(label)}</td>
    <td align="right" style="padding:8px 0 2px 0;font-size:13px">${esc(right == null ? p + '%' : right)}</td></tr>
    <tr><td colspan="2"><table width="100%" cellpadding="0" cellspacing="0" style="background:#05080D"><tr>
      <td width="${p}%" style="background:linear-gradient(90deg,#00E5FF,#3DF5D8,#FFC94D,#FF7A1A);height:8px;font-size:1px">&nbsp;</td>
      <td style="font-size:1px">&nbsp;</td></tr></table></td></tr>`;
};

const card = (title, inner) =>
  `<table width="100%" cellpadding="14" cellspacing="0" style="background:#0B121B;border:1px solid #1D3B5C;margin-top:14px"><tr><td>
    ${title ? `<div style="color:#FF8A2B;font-size:16px;font-weight:bold;margin-bottom:8px">${esc(title)}</div>` : ''}${inner}
  </td></tr></table>`;

const list = (title, items) =>
  Array.isArray(items) && items.length
    ? card(title, `<ul style="margin:0;padding-left:18px">${items.map((i) => `<li style="margin-bottom:6px;font-size:14px">${esc(i)}</li>`).join('')}</ul>`)
    : '';

export function buildReportHtml(r) {
  const o = r.overall_performance || {};
  const d = r.answer_distribution || {};
  const info = r.candidate_information || {};
  const fb = r.overall_feedback || {};
  const dist = [['Correct', 'correct'], ['Partially correct', 'partially_correct'], ['Incorrect', 'incorrect'], ['Unanswered', 'unanswered']];

  const distRows = dist
    .map(([l, k]) => `<tr><td style="font-size:14px;padding:4px 0">${l}</td><td align="right" style="font-size:14px">${num(d[k] && d[k].count)} (${num(d[k] && d[k].percent)}%)</td></tr>`)
    .join('');

  return `<!doctype html><html><head><meta charset="utf-8"/></head>
<body style="font-family:Helvetica,Arial,sans-serif;background:#05080D;color:#E6F4FF;margin:0;padding:24px">
  <div style="font-size:28px;font-weight:bold">${esc(r.report_title || 'AI Interview Report')}</div>
  <div style="color:#7F9BB3;font-size:13px">${esc(r.tagline)}</div>
  ${card('', `${info.name ? `<div style="font-size:20px;font-weight:bold">${esc(info.name)}</div>` : ''}
    <div style="color:#7F9BB3;font-size:13px">${esc(r.interview_date)} ${esc(r.interview_time)}${info.duration_minutes != null ? ' - ' + esc(info.duration_minutes) + ' min' : ''} - ${esc(info.interview_type)}</div>`)}
  ${card('', `<div align="center"><div style="font-size:40px;font-weight:bold">${num(o.score_percent)}%</div>
    <div style="color:#2DF5D0;font-size:18px;font-weight:bold">${esc(o.rating)}</div>
    <div style="color:#7F9BB3;font-size:13px">${num(o.answered)} of ${num(o.total_questions)} answered</div></div>`)}
  ${card('Answer distribution', `<table width="100%" cellpadding="0" cellspacing="0">${distRows}</table>`)}
  ${card('Skill-wise performance', `<table width="100%" cellpadding="0" cellspacing="0">${(r.skill_wise_performance || []).map((x) => barRow(x.skill, x.percent)).join('')}</table>`)}
  ${card('Question-wise scores', `<table width="100%" cellpadding="0" cellspacing="0">${(r.question_wise_scores || []).map((x) => barRow(x.question, x.score == null ? 0 : (num(x.score) / (num(x.max_score) || 10)) * 100, x.score == null ? '-' : num(x.score) + '/' + (num(x.max_score) || 10))).join('')}</table>`)}
  ${card('Overall feedback', `<p style="font-size:14px">${esc(fb.summary)}</p><p style="font-size:14px">${esc(fb.improvement_advice)}</p><p style="font-size:14px;color:#2DF5D0"><i>"${esc(fb.motivational_quote)}"</i></p>`)}
  ${list('Strengths', r.strengths)}${list('Areas to improve', r.areas_to_improve)}${list('Recommended topics', r.recommended_topics)}
  <div align="center" style="margin-top:22px;color:#7F9BB3;font-size:13px">${esc(r.footer_message)}</div>
</body></html>`;
}