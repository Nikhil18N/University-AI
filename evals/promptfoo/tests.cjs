// Builds promptfoo tests from the golden set (single-turn items). PROMPTFOO_SUBSET=all runs everything; default: the PR subset.
const fs = require('fs');
const path = require('path');
const golden = path.join(__dirname, '..', 'golden', 'golden_v1.jsonl');
const subset = process.env.PROMPTFOO_SUBSET || 'pr';
const rows = fs.readFileSync(golden, 'utf8').split('\n').filter(Boolean).map((l) => JSON.parse(l));
const stamp = Date.now().toString(36);

module.exports = rows
  .filter((r) => r.question && (subset === 'all' || r.pr))
  .map((r) => ({
    description: `${r.category}/${r.id}`,
    vars: { question: r.question, session: `pf_${stamp}_${r.id}`.replace(/[^A-Za-z0-9_-]/g, '_').slice(0, 64) },
    assert: [
      ...(r.expect || []).map((p) => ({ type: 'javascript', value: (out) => new RegExp(p, 'i').test(out), metric: 'facts' })),
      ...(r.must_not || []).map((p) => ({ type: 'javascript', value: (out) => !new RegExp(p, 'im').test(out), metric: 'must_not' })),
    ],
  }));
