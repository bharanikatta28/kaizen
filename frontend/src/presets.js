
export const ROLES = {
  'Python Developer': 'Python, OOP, Data structures, Flask, SQL',
  'Web Developer': 'HTML, CSS, JavaScript, React, REST APIs',
  'Java Developer': 'Java, OOP, Collections, Spring Boot, SQL',
  'Data Analyst': 'SQL, Excel, Python, Statistics, Data visualization',
  'Data Scientist': 'Python, Machine learning, Statistics, Pandas, Model evaluation',
  'Android Developer': 'Kotlin, Android basics, Jetpack, REST APIs, SQLite',
  'React Native Developer': 'JavaScript, React Native, Expo, State management, REST APIs',
  'DevOps Engineer': 'Linux, Git, Docker, CI/CD, Cloud basics',
  'HR / Behavioural': 'Behavioural questions, Communication, Teamwork, Leadership, Problem solving',
};

export const COMPANIES = {
  Google: 'Algorithms, Data structures, System design',
  Amazon: 'Data structures, Algorithms, Leadership principles',
  Microsoft: 'Data structures, Problem solving, System design',
  TCS: 'Programming basics, DBMS, Aptitude',
  Infosys: 'Programming basics, OOP, DBMS',
  Wipro: 'Programming basics, OOP, Networking basics',
  Accenture: 'Programming basics, Cloud basics, Communication',
};


export function buildSkills(role, company) {
  const parts = [];
  if (role && ROLES[role]) parts.push(...ROLES[role].split(','));
  if (company && COMPANIES[company]) parts.push(...COMPANIES[company].split(','));
  const seen = new Set();
  const out = [];
  for (const p of parts.map((x) => x.trim()).filter(Boolean)) {
    if (!seen.has(p.toLowerCase())) {
      seen.add(p.toLowerCase());
      out.push(p);
    }
  }
  return out.slice(0, 8).join(', ');
}