// An audited letter endpoint can be unknown or a region without a point.
// In either case a correspondent's home cannot supply its missing coordinates.
const fs = require('node:fs');
const path = require('node:path');

function registerReviewedEndpoints(db) {
  const packet = path.resolve(__dirname, '../../data/source_maps/phase2d/changes.jsonl');
  const reviewed = { origin: new Set(), dest: new Set() };
  const endpoints = db.prepare(`SELECT origin_place, origin_lat, origin_lon, origin_confidence,
    dest_place, dest_lat, dest_lon, dest_confidence FROM letters WHERE id = ?`);
  for (const line of fs.readFileSync(packet, 'utf8').trimEnd().split('\n')) {
    const entry = JSON.parse(line);
    if (entry.table !== 'letters') continue;
    const row = endpoints.get(entry.id);
    if (!row) continue;
    for (const side of ['origin', 'dest']) {
      if (row[side + '_lat'] !== null) continue;
      const fields = Object.keys(entry.after).filter((field) => field.startsWith(side + '_'));
      if (fields.length && fields.every((field) => row[field] === entry.after[field])) {
        reviewed[side].add(entry.id);
      }
    }
  }
  db.function('reviewed_endpoint', { deterministic: true }, (id, side) =>
    Number(reviewed[side].has(id)));
}

module.exports = { registerReviewedEndpoints };
