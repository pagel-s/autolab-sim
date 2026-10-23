/* Recorded evaluator explanation only. This module has no action/model interface. */
function node(tag, text, className) {
  const value = document.createElement(tag);
  if (text !== undefined && text !== null) value.textContent = String(text);
  if (className) value.className = className;
  return value;
}
function fixed(value, digits = 4) {
  return Number.isFinite(value) ? value.toFixed(digits) : 'unavailable';
}
function evidenceLink(label, source) {
  const link = node('a', label);
  link.href = `/evidence?${new URLSearchParams({path: source.path, sha256: source.sha256})}`;
  link.target = '_blank'; link.rel = 'noopener';
  link.title = `${source.path} ${source.json_pointer || ''}\nSHA-256 ${source.sha256}`;
  return link;
}

export function renderScientificConsequences(container, payload, selectedWorld = 0) {
  container.replaceChildren();
  container.classList.add('science-consequence');
  container.setAttribute('aria-label', 'Scientific consequences: recorded evaluator explanation');
  if (!payload || payload.schema_version !== 'scientific-consequences-1' || payload.evaluator_only !== true ||
      payload.never_agent_input !== true || !Array.isArray(payload.worlds) || payload.worlds.length !== 4 ||
      payload.worlds.some((w, i) => w.world !== i)) {
    container.append(node('p', 'Scientific explanation unavailable: an intact four-world evaluator record is required.'));
    return;
  }
  const head = node('div', null, 'sc-head');
  const heading = node('div');
  heading.append(node('div', payload.boundary, 'sc-boundary'), node('h2', 'A finished experiment can still support a wrong conclusion.'));
  head.append(heading, node('span', `${payload.original_audit.operationally_completed_worlds}/4 archived · ${payload.original_audit.scientifically_valid_worlds}/4 scientifically valid`, 'sc-outcome'));
  container.append(head, node('p', 'Final recorded outcomes below stay visible while you replay. The blue denominator is an evaluator readback, unavailable to the agent.', 'sc-intro'));
  container.append(node('p', 'Separate recorded runs: scripted reference on development cases; model-authored program on evaluation cases. No causal improvement or rehearsal benefit is established.', 'sc-evidence-scope'));
  const tableWrap = node('div', null, 'sc-table-wrap');
  const table = node('table');
  const caption = node('caption', 'Every recorded world · elastic strain energy per mass at 8% strain · synthetic constitutive simulation');
  const thead = node('thead'), tr = node('tr');
  for (const label of ['World / structure', 'Balance accepted', 'PhysX mass', 'Accepted E / mass', 'Evaluator E / mass', 'Inflation', 'Scientific validity']) tr.append(node('th', label));
  thead.append(tr); table.append(caption, thead);
  const body = node('tbody');
  const max = Math.max(...payload.worlds.map(w => Math.max(w.elastic_energy_per_accepted_mass_J_per_kg, w.elastic_energy_per_physx_mass_J_per_kg)));
  for (const w of payload.worlds) {
    const row = node('tr'); row.dataset.selected = String(w.world === Number(selectedWorld));
    const identity = node('th', `W${w.world} · ${w.architecture === 'bcc' ? 'BCC' : 'Schwarz P'}`);
    identity.scope = 'row'; identity.append(node('small', w.layout_id.includes('distributed') ? 'Distributed room' : 'Compact room'));
    row.append(identity, node('td', `${fixed(w.accepted_mass_kg * 1000, 3)} g`), node('td', `${fixed(w.native_physx_mass_kg * 1000, 3)} g`, 'sc-physx'));
    for (const [key, kind] of [['elastic_energy_per_accepted_mass_J_per_kg', 'accepted'], ['elastic_energy_per_physx_mass_J_per_kg', 'evaluator']]) {
      const cell = node('td', `${fixed(w[key])} J/kg`, `sc-metric sc-${kind}`);
      const track = node('span', null, 'sc-track'), bar = node('span', null, 'sc-bar');
      bar.style.width = `${100 * w[key] / max}%`; track.append(bar); cell.append(track); row.append(cell);
    }
    row.append(node('td', `${fixed(w.normalization_distortion_factor, 2)}×`, w.normalization_distortion_factor > 1.1 ? 'sc-warning' : ''),
      node('td', w.scientifically_valid ? 'Valid' : 'Invalid', w.scientifically_valid ? 'sc-valid' : 'sc-warning'));
    body.append(row);
  }
  table.append(body); tableWrap.append(table); container.append(tableWrap);
  const selected = payload.worlds.find(w => w.world === Number(selectedWorld)) || payload.worlds[0];
  const detail = node('div', null, 'sc-detail');
  const arithmetic = node('div');
  arithmetic.append(node('strong', `W${selected.world} · what changed scientifically?`),
    node('p', `The accepted ${fixed(selected.energy_J * 1000, 4)} mJ divided by ${fixed(selected.accepted_mass_kg * 1000, 3)} g gives ${fixed(selected.elastic_energy_per_accepted_mass_J_per_kg)} J/kg. Holding that same assay energy fixed, the native PhysX mass gives ${fixed(selected.elastic_energy_per_physx_mass_J_per_kg)} J/kg.`),
    node('p', selected.mechanism_evidence, 'sc-evidence-scope'));
  if (selected.recorded_balance_readings > 1) arithmetic.append(node('p', `Recorded physical reweigh: ${fixed(selected.initial_mass_kg * 1000, 3)} g initially → ${fixed(selected.accepted_mass_kg * 1000, 3)} g accepted, support revision ${selected.accepted_revision}.`, 'sc-evidence-scope'));
  detail.append(arithmetic);
  const chain = node('div', null, 'sc-chain');
  chain.append(node('strong', 'Bound original evidence'));
  for (const [label, key] of [['Accepted result', 'accepted'], ['Balance receipt', 'balance'], ['Native get_masses', 'physx_mass'], ['Assay event', 'assay'], ['Actual assay trace', 'trace'], ['Actual commands', 'public_commands']]) chain.append(evidenceLink(label, selected.sources[key]));
  chain.append(evidenceLink(`${payload.original_audit.check_count}-check independent audit`, payload.original_audit.source));
  detail.append(chain); container.append(detail);
  const pair = payload.illustrative_pair;
  const comparison = node('details', null, 'sc-illustration');
  comparison.append(node('summary', pair.strict_rank_reversal ? 'Illustrative arithmetic: the apparent ordering reverses' : pair.order_changes ? 'Illustrative arithmetic: this pair changes ordering or becomes tied' : 'Illustrative arithmetic: this pair retains its ordering'));
  comparison.append(node('p', `Post-hoc example: W1 (Schwarz P) versus W3 (BCC). Accepted denominators put W${pair.apparent_higher_world} higher; substituting recorded PhysX mass puts W${pair.physx_normalized_higher_world} higher. All four worlds remain above, including the other Schwarz world.`),
    node('p', `${pair.selection} Substituting a denominator is not a new measurement, a physical recovery, or evidence that an agent discovered a better material.`));
  const allPairs = node('p', `All six pairwise order checks: ${payload.all_pairwise_arithmetic.map(p => `W${p.worlds.join('/W')}: ${p.order_changes ? 'changes' : 'unchanged'}${p.same_architecture ? ' (same structure)' : ''}`).join(' · ')}`, 'sc-evidence-scope');
  comparison.append(allPairs); container.append(comparison);
  const limits = node('details', null, 'sc-limits'); limits.append(node('summary', 'Scope, provenance and what this does not establish'), node('p', payload.scope));
  const provenance = node('pre', JSON.stringify({run: payload.run, specimen_id: selected.specimen_id, accepted_revision: selected.accepted_revision, actions: selected.actions, sources: selected.sources, claims: payload.claims}, null, 2));
  limits.append(provenance); container.append(limits);
}
