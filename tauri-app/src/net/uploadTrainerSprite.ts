function isDataImageUrl(value: string | null | undefined): boolean {
  return !!value && /^data:image\//i.test(value.trim());
}

/** Put an embedded picture on the server and return its address, so it is not sent along with every message. */
export async function uploadTrainerSpriteIfNeeded(apiBase: string, trainerSprite?: string | null): Promise<string | null | undefined> {
  if (!trainerSprite) return trainerSprite;
  const trimmed = trainerSprite.trim();
  if (!isDataImageUrl(trimmed)) return trimmed;
  try {
    const res = await fetch(`${apiBase.replace(/\/+$/, '')}/api/trainer-sprites/upload`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ dataUrl: trimmed, prefix: 'trainer' }),
    });
    if (!res.ok) return trimmed;
    const payload = await res.json().catch(() => ({} as any));
    const url = typeof payload?.url === 'string' ? payload.url.trim() : '';
    return url || trimmed;
  } catch {
    return trimmed;
  }
}
