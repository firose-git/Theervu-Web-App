export async function parseJsonResponse<T extends Record<string, unknown>>(
  res: Response
): Promise<{ data: Partial<T>; isJson: boolean }> {
  const raw = await res.text();
  if (!raw) return { data: {}, isJson: false };
  try {
    const parsed = JSON.parse(raw) as unknown;
    if (parsed && typeof parsed === "object") {
      return { data: parsed as Partial<T>, isJson: true };
    }
    return { data: {}, isJson: false };
  } catch {
    return { data: {}, isJson: false };
  }
}
