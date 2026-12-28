import crypto from "node:crypto";
import fs from "node:fs";
import path from "node:path";

export type StoredUser = {
  id: string;
  fullName: string;
  email: string;
  passwordHash: string;
  createdAt: string;
  updatedAt: string;
};

export type CaseStatus =
  | "draft"
  | "submitted"
  | "in_review"
  | "needs_info"
  | "guidance_ready"
  | "prepared"
  | "resolved"
  | "closed";

export type StoredCase = {
  id: string;
  userId: string;
  userName: string;
  userEmail: string;
  title: string;
  category: string;
  description: string;
  incidentDate: string;
  amount: string;
  expectedOutcome: string;
  status: CaseStatus;
  createdAt: string;
  updatedAt: string;
};

export type StoredDocument = {
  id: string;
  caseId: string;
  userId: string;
  originalName: string;
  storedFileName: string;
  mimeType: string;
  sizeBytes: number;
  checksumSha256?: string;
  status: "uploaded" | "verified";
  uploadedAt: string;
};

export type StoredNotification = {
  id: string;
  userId: string;
  title: string;
  message: string;
  kind: "case" | "document" | "security" | "guidance";
  href?: string;
  read: boolean;
  createdAt: string;
};

export type StoredResetToken = {
  tokenHash: string;
  userId: string;
  email: string;
  expiresAt: string;
  usedAt: string | null;
  createdAt: string;
};

export type AuditLogEntry = {
  id: string;
  actorType: "user" | "admin" | "system";
  actorEmail: string;
  action: string;
  detail: string;
  createdAt: string;
};

export type CategoryItem = {
  id: string;
  name: string;
  description: string;
  active: boolean;
  updatedAt: string;
};

export type KnowledgeSourceItem = {
  id: string;
  title: string;
  jurisdiction: string;
  sourceUrl: string;
  status: "verified" | "pending_review" | "draft";
  updatedAt: string;
};

export type ResolutionRuleItem = {
  id: string;
  title: string;
  category: string;
  version: string;
  status: "active" | "review" | "draft";
  updatedAt: string;
};

export type ReviewModerationItem = {
  id: string;
  displayName: string;
  context: string;
  quote: string;
  rating: number;
  status: "pending" | "approved" | "rejected";
  createdAt: string;
};

export type SiteSettings = {
  platformName: string;
  heroAnnouncement: string;
  defaultLanguage: "en" | "ta";
  maintenanceNotice: string;
  updatedAt: string;
};

export type LocalStore = {
  users: StoredUser[];
  cases: StoredCase[];
  documents: StoredDocument[];
  notifications: StoredNotification[];
  resetTokens: StoredResetToken[];
  auditLogs: AuditLogEntry[];
  categories: CategoryItem[];
  knowledgeSources: KnowledgeSourceItem[];
  resolutionRules: ResolutionRuleItem[];
  reviews: ReviewModerationItem[];
  settings: SiteSettings;
};

export const DATA_DIR = path.join(process.cwd(), ".data");
export const UPLOADS_DIR = path.join(DATA_DIR, "uploads");
const STORE_PATH = path.join(DATA_DIR, "theervu-store.json");

function defaultCategories(): CategoryItem[] {
  const now = new Date().toISOString();
  return [
    { id: "cat-delivery", name: "Product not delivered", description: "Missing, delayed, or unverified delivery claims.", active: true, updatedAt: now },
    { id: "cat-refund", name: "Refund or replacement", description: "Delayed refunds, return disputes, and cancellations.", active: true, updatedAt: now },
    { id: "cat-defect", name: "Defective product", description: "Damaged, faulty, or not-as-described goods.", active: true, updatedAt: now },
    { id: "cat-warranty", name: "Warranty and repairs", description: "After-sales support and unresolved warranty claims.", active: true, updatedAt: now },
    { id: "cat-billing", name: "Billing or overcharging", description: "Unexpected fees, duplicate charges, and invoice errors.", active: true, updatedAt: now },
    { id: "cat-service", name: "Service quality issue", description: "Incomplete or poor service delivery disputes.", active: true, updatedAt: now },
  ];
}

function defaultKnowledgeSources(): KnowledgeSourceItem[] {
  const now = new Date().toISOString();
  return [
    { id: "src-cpa-2019", title: "Consumer Protection Act, 2019", jurisdiction: "India / Tamil Nadu", sourceUrl: "https://consumeraffairs.nic.in", status: "pending_review", updatedAt: now },
    { id: "src-ecomm-2020", title: "Consumer Protection (E-Commerce) Rules, 2020", jurisdiction: "India", sourceUrl: "https://consumeraffairs.nic.in", status: "pending_review", updatedAt: now },
    { id: "src-nch", title: "National Consumer Helpline (1915)", jurisdiction: "India", sourceUrl: "https://consumerhelpline.gov.in", status: "draft", updatedAt: now },
  ];
}

function defaultResolutionRules(): ResolutionRuleItem[] {
  const now = new Date().toISOString();
  return [
    { id: "rule-refund-checklist", title: "Refund Delay Evidence Checklist", category: "Refund or replacement", version: "v1.0", status: "review", updatedAt: now },
    { id: "rule-delivery-timeline", title: "Missing Delivery Escalation Flow", category: "Product not delivered", version: "v1.0", status: "review", updatedAt: now },
    { id: "rule-warranty-triage", title: "Warranty Claim Readiness Rules", category: "Warranty and repairs", version: "v0.9", status: "draft", updatedAt: now },
  ];
}

function defaultSettings(): SiteSettings {
  return {
    platformName: "THEERVU",
    heroAnnouncement: "Every problem deserves a solution",
    defaultLanguage: "en",
    maintenanceNotice: "",
    updatedAt: new Date().toISOString(),
  };
}

function emptyStore(): LocalStore {
  return {
    users: [],
    cases: [],
    documents: [],
    notifications: [],
    resetTokens: [],
    auditLogs: [],
    categories: defaultCategories(),
    knowledgeSources: defaultKnowledgeSources(),
    resolutionRules: defaultResolutionRules(),
    reviews: [],
    settings: defaultSettings(),
  };
}

export function readStore(): LocalStore {
  try {
    if (!fs.existsSync(STORE_PATH)) return emptyStore();
    const raw = fs.readFileSync(STORE_PATH, "utf8");
    const parsed = JSON.parse(raw) as Partial<LocalStore>;
    return {
      users: Array.isArray(parsed.users) ? parsed.users : [],
      cases: Array.isArray(parsed.cases) ? parsed.cases : [],
      documents: Array.isArray(parsed.documents) ? parsed.documents : [],
      notifications: Array.isArray(parsed.notifications) ? parsed.notifications : [],
      resetTokens: Array.isArray(parsed.resetTokens) ? parsed.resetTokens : [],
      auditLogs: Array.isArray(parsed.auditLogs) ? parsed.auditLogs : [],
      categories: Array.isArray(parsed.categories) && parsed.categories.length > 0 ? parsed.categories : defaultCategories(),
      knowledgeSources: Array.isArray(parsed.knowledgeSources) ? parsed.knowledgeSources : defaultKnowledgeSources(),
      resolutionRules: Array.isArray(parsed.resolutionRules) ? parsed.resolutionRules : defaultResolutionRules(),
      reviews: Array.isArray(parsed.reviews) ? parsed.reviews : [],
      settings: parsed.settings && typeof parsed.settings === "object" ? { ...defaultSettings(), ...parsed.settings } : defaultSettings(),
    };
  } catch {
    return emptyStore();
  }
}

export function writeStore(store: LocalStore): void {
  fs.mkdirSync(DATA_DIR, { recursive: true });
  const tempPath = `${STORE_PATH}.${process.pid}.${Date.now()}.tmp`;
  fs.writeFileSync(tempPath, JSON.stringify(store, null, 2), "utf8");
  fs.renameSync(tempPath, STORE_PATH);
}

let writeQueue: Promise<unknown> = Promise.resolve();

export function mutateStore<T>(fn: (store: LocalStore) => T): Promise<T> {
  const next = writeQueue.then(() => {
    const store = readStore();
    const result = fn(store);
    writeStore(store);
    return result;
  });
  writeQueue = next.catch(() => undefined);
  return next;
}

export function appendAuditLog(
  store: LocalStore,
  entry: Omit<AuditLogEntry, "id" | "createdAt">
): void {
  store.auditLogs.unshift({
    id: crypto.randomUUID(),
    createdAt: new Date().toISOString(),
    ...entry,
  });
  if (store.auditLogs.length > 300) {
    store.auditLogs.length = 300;
  }
}

export function appendNotification(
  store: LocalStore,
  entry: Omit<StoredNotification, "id" | "read" | "createdAt">
): void {
  store.notifications.unshift({
    id: crypto.randomUUID(),
    read: false,
    createdAt: new Date().toISOString(),
    ...entry,
  });
  if (store.notifications.length > 500) {
    store.notifications.length = 500;
  }
}

export function sanitizeUser(user: StoredUser, caseCount = 0) {
  return {
    id: user.id,
    fullName: user.fullName,
    email: user.email,
    caseCount,
    createdAt: user.createdAt,
    updatedAt: user.updatedAt,
  };
}

export function generateCaseId(): string {
  const year = new Date().getFullYear();
  const suffix = crypto.randomBytes(3).toString("hex").toUpperCase();
  return `THV-${year}-${suffix}`;
}
