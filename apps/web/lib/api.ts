const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";
const TENANT_ID = process.env.NEXT_PUBLIC_TENANT_ID ?? "demo-law-firm";

async function handle<T>(res: Response): Promise<T> {
  if (!res.ok) {
    throw new Error(`API ${res.status}: ${await res.text()}`);
  }
  return res.json() as Promise<T>;
}

/** Every request carries the tenant. Data isolation is enforced on the backend. */
export async function apiFetch<T>(path: string, init: RequestInit = {}): Promise<T> {
  const extra = (init.headers ?? {}) as Record<string, string>;
  const res = await fetch(`${API_URL}${path}`, {
    ...init,
    headers: { "X-Tenant-Id": TENANT_ID, "Content-Type": "application/json", ...extra },
    cache: "no-store",
  });
  return handle<T>(res);
}

/** Multipart upload: the browser sets the Content-Type boundary itself. */
export async function apiUpload<T>(path: string, form: FormData): Promise<T> {
  const res = await fetch(`${API_URL}${path}`, {
    method: "POST",
    body: form,
    headers: { "X-Tenant-Id": TENANT_ID },
    cache: "no-store",
  });
  return handle<T>(res);
}
