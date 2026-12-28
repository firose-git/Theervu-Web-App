import crypto from "node:crypto";
import fs from "node:fs";
import path from "node:path";
import { NextResponse } from "next/server";
import { getUserSession } from "@/lib/server/auth";
import {
  appendAuditLog,
  appendNotification,
  mutateStore,
  readStore,
  UPLOADS_DIR,
} from "@/lib/server/store";

const MAX_BYTES = 5 * 1024 * 1024; // 5 MB
const ALLOWED_TYPES = new Set([
  "application/pdf",
  "application/x-pdf",
  "image/png",
  "image/jpeg",
  "image/jpg",
  "image/pjpeg",
  "image/webp",
  "text/plain",
]);
const ALLOWED_EXT = new Set([".pdf", ".png", ".jpg", ".jpeg", ".webp", ".txt"]);

function safeExt(fileName: string): string {
  const ext = path.extname(fileName).toLowerCase();
  return ALLOWED_EXT.has(ext) ? ext : "";
}

function matchesMagicBytes(ext: string, buffer: Buffer): boolean {
  if (ext === ".pdf") {
    return buffer.length >= 5 && buffer.subarray(0, 5).toString("ascii") === "%PDF-";
  }
  if (ext === ".png") {
    return (
      buffer.length >= 8 &&
      buffer.subarray(0, 8).equals(Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]))
    );
  }
  if (ext === ".jpg" || ext === ".jpeg") {
    return (
      buffer.length >= 3 &&
      buffer[0] === 0xff &&
      buffer[1] === 0xd8 &&
      buffer[2] === 0xff
    );
  }
  if (ext === ".webp") {
    return (
      buffer.length >= 12 &&
      buffer.subarray(0, 4).toString("ascii") === "RIFF" &&
      buffer.subarray(8, 12).toString("ascii") === "WEBP"
    );
  }
  if (ext === ".txt") {
    return !buffer.includes(0x00);
  }
  return false;
}

export async function GET(request: Request) {
  const session = await getUserSession();
  if (!session) return NextResponse.json({ error: "Not authenticated." }, { status: 401 });

  const caseIdFilter = new URL(request.url).searchParams.get("caseId");
  const store = readStore();
  const documents = store.documents.filter(
    (doc) => doc.userId === session.sub && (!caseIdFilter || doc.caseId === caseIdFilter)
  );
  return NextResponse.json({ documents });
}

export async function POST(request: Request) {
  const session = await getUserSession();
  if (!session) return NextResponse.json({ error: "Please sign in to upload documents." }, { status: 401 });

  let formData: FormData;
  try {
    formData = await request.formData();
  } catch {
    return NextResponse.json({ error: "Invalid upload request." }, { status: 400 });
  }

  const caseId = String(formData.get("caseId") ?? "").trim();
  const file = formData.get("file");

  if (!caseId) {
    return NextResponse.json({ error: "Select a case to attach this document to." }, { status: 400 });
  }
  if (!(file instanceof File)) {
    return NextResponse.json({ error: "Choose a file to upload." }, { status: 400 });
  }
  if (file.size <= 0 || file.size > MAX_BYTES) {
    return NextResponse.json({ error: "File must be between 1 byte and 5 MB." }, { status: 400 });
  }

  const ext = safeExt(file.name);
  if (!ext || (!ALLOWED_TYPES.has(file.type) && file.type !== "")) {
    return NextResponse.json(
      { error: "Only PDF, PNG, JPG, WEBP, or TXT files are allowed." },
      { status: 400 }
    );
  }

  const buffer = Buffer.from(await file.arrayBuffer());
  if (!matchesMagicBytes(ext, buffer)) {
    return NextResponse.json(
      { error: `File contents do not match the ${ext} file format.` },
      { status: 400 }
    );
  }

  const storeSnapshot = readStore();
  const ownedCase = storeSnapshot.cases.find(
    (item) => item.id === caseId && item.userId === session.sub
  );
  if (!ownedCase) {
    return NextResponse.json({ error: "Case not found or access denied." }, { status: 404 });
  }

  const docId = `DOC-${crypto.randomBytes(4).toString("hex").toUpperCase()}`;
  const storedFileName = `${docId}${ext}`;
  const checksumSha256 = crypto.createHash("sha256").update(buffer).digest("hex");

  fs.mkdirSync(UPLOADS_DIR, { recursive: true });
  fs.writeFileSync(path.join(UPLOADS_DIR, storedFileName), buffer);

  const safeOriginalName = path.basename(file.name).slice(0, 140);

  const created = await mutateStore((store) => {
    const entry = {
      id: docId,
      caseId,
      userId: session.sub,
      originalName: safeOriginalName,
      storedFileName,
      mimeType: file.type || "application/octet-stream",
      sizeBytes: file.size,
      checksumSha256,
      status: "uploaded" as const,
      uploadedAt: new Date().toISOString(),
    };
    store.documents.unshift(entry);
    appendAuditLog(store, {
      actorType: "user",
      actorEmail: session.email,
      action: "DOCUMENT_UPLOADED",
      detail: `${entry.id} -> ${caseId} (${safeOriginalName})`,
    });
    appendNotification(store, {
      userId: session.sub,
      kind: "document",
      title: "Document uploaded",
      message: `"${safeOriginalName}" was attached to case ${caseId}.`,
      href: `/app/cases/${caseId}`,
    });
    return entry;
  });

  return NextResponse.json({ document: created }, { status: 201 });
}
