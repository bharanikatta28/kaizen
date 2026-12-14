
const SINGLE_LETTER_SKILLS = ['c', 'r'];

export function checkSkills(text) {
  const parts = String(text || '')
    .split(/[,;\n]/)
    .map((x) => x.trim())
    .filter(Boolean);

  if (parts.length === 0) return 'Enter at least one skill.';
  if (parts.length > 12) return 'Enter at most 12 skills.';

  for (const p of parts) {
    if (!/[A-Za-z]/.test(p)) return `"${p}" is not a skill. Use names such as Python, SQL or React.`;
    if (p.length < 2 && !SINGLE_LETTER_SKILLS.includes(p.toLowerCase())) return `"${p}" is too short to be a skill.`;
    if (p.length > 40) return `"${p.slice(0, 20)}…" is too long. Enter one skill at a time, separated by commas.`;
    if (/(.)\1{3,}/.test(p)) return `"${p}" does not look like a real skill.`;
  }
  return null;
}