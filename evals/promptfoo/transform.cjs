// promptfoo response transform: the agent streams Server-Sent Events; the reply is the "done" event's answer.
module.exports = (json, text) => {
  let answer = '';
  for (const line of String(text || '').split('\n')) {
    if (!line.startsWith('data:')) continue;
    try {
      const ev = JSON.parse(line.slice(5).trim());
      if (ev.type === 'done') answer = ev.answer || '';
      if (ev.type === 'error' && !answer) answer = `ERROR: ${ev.detail || ''}`;
    } catch (_) { /* keep-alive or partial line */ }
  }
  return answer;
};
