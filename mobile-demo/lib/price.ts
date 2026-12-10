export type PriceResult = { ok: true; value: number | undefined } | { ok: false };
export function parsePrice(raw: string, optional = false): PriceResult {
  const s = raw.trim();
  if (!s) return optional ? { ok: true, value: undefined } : { ok: false };
  if (!/^(?:\d+(?:\.\d+)?|\.\d+)$/.test(s)) return { ok: false };
  const value = Number(s);
  return Number.isFinite(value) && value > 0 ? { ok: true, value } : { ok: false };
}
