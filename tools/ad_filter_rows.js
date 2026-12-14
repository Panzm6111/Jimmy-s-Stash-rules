// Only for known top-level feed arrays, after JSON.parse succeeded. Do not
// stringify retained rows: post IDs and cursors can exceed 53 bits. A lost
// duplicate key makes matching ambiguous, so keep the entire response.
function filterRows(key, isAd) {
  const rows = obj[key];
  if (!Array.isArray(rows)) return false;
  const remove = rows.map(isAd);
  if (!remove.some(Boolean)) { state = 'unchanged'; return false; }
  state = 'unsafe-json';
  const raw = resp.body;
  if (fieldCount(raw, false) !== fieldCount(before, false)) return false;
  let depth = 0, start = -1, current = -1, index = 0;
  const keep = [];
  for (let i = 0; i < raw.length; i++) {
    const ch = raw[i];
    if (ch === '"') {
      const quote = i;
      while (++i < raw.length && raw[i] !== '"') if (raw[i] === '\\') i++;
      if (depth === 1 && raw.slice(quote + 1, i) === key) {
        let j = i + 1;
        while (/\s/.test(raw[j])) j++;
        if (raw[j] !== ':') continue;  // string value equal to the key
        do { j++; } while (/\s/.test(raw[j]));
        if (raw[j] !== '[') return false;
        start = current = j + 1;
      }
      continue;
    }
    if (start >= 0 && depth === 2 && (ch === ',' || ch === ']')) {
      if (!remove[index++]) keep.push(raw.slice(current, i));
      current = i + 1;
      if (ch === ']') {
        if (index !== rows.length) return false;
        result = {body: raw.slice(0, start) + keep.join(',') + raw.slice(i)};
        state = 'changed';
        return false;  // bypass the normal reserialization path
      }
    }
    if (ch === '[' || ch === '{') depth++;
    if (ch === ']' || ch === '}') depth--;
  }
  return false;
}
