const $ = (id) => document.getElementById(id);
let currentPlan = null;
const sample = `Web application project\nBuild a small Flask application that helps students understand assignment instructions.\nInclude a form where students can paste an assignment brief.\nShow a checklist and a suggested time plan.\nWrite a README explaining how to run the application and its limitations.\nTest input validation and error handling.\nSubmit the source code as a GitHub repository and include two screenshots.\nDeadline: 15 January 2027 at 23:59, Europe/Helsinki.\nYou do not need to deploy the application online.\nAn account system is optional.`;
const updateCount = () => { $('counter').textContent = `${$('brief').value.length.toLocaleString('en')} / 12,000`; };
$('brief').addEventListener('input', updateCount);
$('sample').addEventListener('click', () => { $('brief').value = sample; updateCount(); $('brief').focus(); });
$('engine').addEventListener('change', () => {
  $('privacy').textContent = $('engine').value === 'llm'
    ? 'LLM mode sends your brief to the AI provider configured by the server operator. Do not include personal or confidential material.'
    : 'Local mode processes the text on this app’s server. It makes no external AI calls and does not save the brief to a database. Avoid personal or confidential material.';
});

function node(tag, text, cls) { const el = document.createElement(tag); if (text !== undefined) el.textContent = text; if (cls) el.className = cls; return el; }
function citation(id) {
  const a = node('a', id, 'citation'); a.href = `#source-${id}`;
  a.setAttribute('aria-label', `View source statement ${id}`);
  a.addEventListener('click', () => { $('sources').closest('details').open = true; });
  return a;
}
function listEvidence(id, items, fallback) {
  const ul = $(id); ul.replaceChildren();
  if (!items.length) ul.append(node('li', fallback, 'missing'));
  items.forEach(item => { const li = node('li'); li.append(node('span', item.text), citation(item.source_id)); ul.append(li); });
}
function updateProgress() {
  const checked = $('tasks').querySelectorAll('input:checked').length;
  $('progress').textContent = `${checked} / ${currentPlan.tasks.length} items checked`;
}
function render(plan) {
  currentPlan = plan;
  $('empty').hidden = true; $('results').hidden = false;
  $('mode-badge').hidden = false; $('mode-badge').textContent = plan.engine_label;
  $('summary').textContent = plan.summary; $('notice').textContent = plan.notice;
  $('tasks').replaceChildren();
  if (!plan.tasks.length) $('tasks').append(node('p', 'No clear action statements detected. Review the source brief.', 'missing'));
  plan.tasks.forEach((task, i) => {
    const row = node('div', undefined, 'task');
    const label = node('label'); const input = node('input'); input.type = 'checkbox'; input.id = `task-${i}`;
    input.addEventListener('change', updateProgress);
    label.append(input, node('span', task.text)); row.append(label, citation(task.source_id)); $('tasks').append(row);
  });
  updateProgress();
  listEvidence('constraints', plan.constraints, 'None detected.');
  $('constraints-section').hidden = !plan.constraints.length;
  listEvidence('deadlines', plan.deadlines, 'Not detected — confirm with your teacher.');
  listEvidence('submission', plan.submission, 'Not detected — confirm format and channel.');
  $('schedule').replaceChildren();
  plan.schedule.forEach(block => { const div = node('div', undefined, 'time-block'); div.append(node('strong', `${block.minutes} min`), node('h4', block.title), node('p', block.detail)); $('schedule').append(div); });
  $('questions').replaceChildren(...plan.questions.map(q => node('li', q)));
  $('sources').replaceChildren(...plan.sources.map(s => { const li = node('li'); li.id = `source-${s.id}`; li.append(node('b', `${s.id} `), node('span', s.text)); return li; }));
}
$('brief-form').addEventListener('submit', async (event) => {
  event.preventDefault(); $('error').hidden = true;
  const button = $('analyze'); button.disabled = true; button.firstElementChild.textContent = 'Reading your brief…';
  document.querySelector('.result-panel').setAttribute('aria-busy', 'true');
  const controller = new AbortController(); const timer = setTimeout(() => controller.abort(), 35000);
  try {
    const response = await fetch('/api/plan', { method: 'POST', headers: { 'Content-Type': 'application/json' }, signal: controller.signal,
      body: JSON.stringify({ brief: $('brief').value, minutes: Number($('minutes').value), engine: $('engine').value }) });
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || 'Could not analyse this brief.');
    render(result);
  } catch (error) {
    $('error').textContent = error.name === 'AbortError' ? 'The request timed out. Try Local NLP mode or a shorter brief.' : error.message;
    $('error').hidden = false;
  } finally {
    clearTimeout(timer); button.disabled = false; button.firstElementChild.textContent = 'Make my brief clearer';
    document.querySelector('.result-panel').setAttribute('aria-busy', 'false');
  }
});
$('download').addEventListener('click', () => {
  if (!currentPlan) return;
  const p = currentPlan; const checked = Array.from($('tasks').querySelectorAll('input')).map(i => i.checked);
  const lines = ['# StudyBrief plan', '', `Mode: ${p.engine_label}`, '', p.summary, '', '## Checklist',
    ...p.tasks.map((t, i) => `- [${checked[i] ? 'x' : ' '}] ${t.text} [${t.source_id}]`),
    '', '## Deadline statements', ...(p.deadlines.length ? p.deadlines.map(d => `- ${d.text} [${d.source_id}]`) : ['Not detected. Confirm with your teacher.']),
    '', '## Submission', ...(p.submission.length ? p.submission.map(d => `- ${d.text} [${d.source_id}]`) : ['Not detected. Confirm with your teacher.']),
    '', '## Constraints and optional items', ...p.constraints.map(d => `- ${d.text} [${d.source_id}]`),
    '', '## Suggested time plan', ...p.schedule.map(s => `- ${s.title}: ${s.minutes} minutes. ${s.detail}`),
    '', '## Clarify first', ...p.questions.map(q => `- ${q}`), '', '## Original source statements', ...p.sources.map(s => `- [${s.id}] ${s.text}`), '', p.notice];
  const url = URL.createObjectURL(new Blob([lines.join('\n')], {type:'text/markdown;charset=utf-8'}));
  const a = node('a'); a.href = url; a.download = 'studybrief-plan.md'; document.body.append(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
});
