import { cookies } from "next/headers";

const API_BACKEND_ORIGIN = (
  process.env.API_BACKEND_ORIGIN ?? "http://127.0.0.1:8000"
).replace(/\/+$/, "");

export async function fetchFastApiSSR<T>(path: string): Promise<T | null> {
  const cookieStore = await cookies();
  const cookieHeader = cookieStore
    .getAll()
    .map((c) => `${c.name}=${c.value}`)
    .join("; ");

  try {
    const res = await fetch(`${API_BACKEND_ORIGIN}/api/v1${path}`, {
      headers: {
        Accept: "application/json",
        ...(cookieHeader ? { Cookie: cookieHeader } : {}),
      },
      cache: "no-store",
    });
    if (!res.ok) return null;
    return (await res.json()) as T;
  } catch {
    return null;
  }
}
