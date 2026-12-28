/** Typed FastAPI /api/v1 client contracts aligned with THEERVU backend routes. */

const API_BASE_URL = (process.env.NEXT_PUBLIC_API_BASE_URL ?? "/api/v1").replace(/\/+$/, "");

export class ApiError extends Error {
  constructor(
    message: string,
    public readonly status: number,
    public readonly code?: string,
    public readonly correlationId?: string
  ) {
    super(message);
    this.name = "ApiError";
  }
}

type ApiRequestOptions = Omit<RequestInit, "body"> & { body?: unknown };

export async function apiRequest<T>(path: string, options: ApiRequestOptions = {}): Promise<T> {
  if (!path.startsWith("/")) throw new Error("API path must begin with /");
  const headers = new Headers(options.headers);
  headers.set("Accept", "application/json");
  if (options.body !== undefined) headers.set("Content-Type", "application/json");

  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...options,
    headers,
    body: options.body === undefined ? undefined : JSON.stringify(options.body),
    credentials: "include",
    cache: "no-store",
  });

  if (!response.ok) {
    let message = "The request could not be completed.";
    let code: string | undefined;
    let correlationId: string | undefined;
    try {
      const payload = (await response.json()) as {
        error?: { message?: string; code?: string; correlation_id?: string };
        message?: string;
        detail?: string;
        code?: string;
      };
      message = payload.error?.message ?? payload.message ?? payload.detail ?? message;
      code = payload.error?.code ?? payload.code;
      correlationId = payload.error?.correlation_id;
    } catch {
      /* Keep safe fallback message. */
    }
    throw new ApiError(message, response.status, code, correlationId);
  }

  if (response.status === 204) return undefined as T;
  return response.json() as Promise<T>;
}

/** Real FastAPI /api/v1 endpoint catalog mapped to backend routers. */
export const API_V1_ENDPOINTS = {
  auth: {
    register: "/auth/register",
    login: "/auth/login",
    logout: "/auth/logout",
    me: "/auth/me",
    profile: "/auth/profile",
    changePassword: "/auth/change-password",
    forgotPassword: "/auth/forgot-password",
    resetPassword: "/auth/reset-password",
    guestSessions: "/auth/guest-sessions",
    convertGuest: "/auth/guest-sessions/convert",
    deletionRequest: "/auth/deletion-request",
  },
  cases: {
    list: "/cases",
    create: "/cases",
    detail: (caseId: string) => `/cases/${encodeURIComponent(caseId)}`,
    events: (caseId: string) => `/cases/${encodeURIComponent(caseId)}/events`,
    processing: (caseId: string) => `/cases/${encodeURIComponent(caseId)}/processing`,
    facts: (caseId: string) => `/cases/${encodeURIComponent(caseId)}/facts`,
    confirmFacts: (caseId: string) => `/cases/${encodeURIComponent(caseId)}/facts/confirm`,
    classify: (caseId: string) => `/cases/${encodeURIComponent(caseId)}/classify`,
    guidance: (caseId: string) => `/cases/${encodeURIComponent(caseId)}/guidance`,
    drafts: (caseId: string) => `/cases/${encodeURIComponent(caseId)}/drafts`,
    feedback: (caseId: string) => `/cases/${encodeURIComponent(caseId)}/feedback`,
  },
  documents: {
    list: "/documents",
    upload: "/documents",
    item: (docId: string) => `/documents/${encodeURIComponent(docId)}`,
  },
  chat: {
    conversations: "/chat/conversations",
    messages: (convId: string) => `/chat/conversations/${encodeURIComponent(convId)}/messages`,
  },
  notifications: "/notifications",
  admin: {
    login: "/admin/auth/login",
    logout: "/admin/auth/logout",
    me: "/admin/auth/me",
    overview: "/admin/overview",
    users: "/admin/users",
    cases: "/admin/cases",
    categories: "/admin/categories",
    knowledgeSources: "/admin/knowledge-sources",
    resolutionRules: "/admin/resolution-rules",
    content: "/admin/content",
    auditLogs: "/admin/audit-logs",
    settings: "/admin/settings",
    staff: "/admin/staff",
  },
} as const;
