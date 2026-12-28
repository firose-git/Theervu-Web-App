import fs from "node:fs";
import path from "node:path";
import { NextResponse } from "next/server";
import { getUserSession } from "@/lib/server/auth";
import { appendAuditLog, mutateStore, readStore, UPLOADS_DIR } from "@/lib/server/store";

export async function GET(
  _request: Request,
  context: { params: Promise<{ docId: string }> }
) {
  const session = await getUserSession();
  if (!session) return NextResponse.json({ error: "Not authenticated." }, { status: 401 });

  const { docId } = await context.params;
  const store = readStore();
  const doc = store.documents.find((item) => item.id === docId && item.userId === session.sub);
  if (!doc) return NextResponse.json({ error: "Document not found." }, { status: 404 });

  const resolved = path.resolve(UPLOADS_DIR, path.basename(doc.storedFileName));
  if (!resolved.startsWith(path.resolve(UPLOADS_DIR)) || !fs.existsSync(resolved)) {
    return NextResponse.json({ error: "Stored file missing." }, { status: 404 });
  }

  const content = fs.readFileSync(resolved);
  return new NextResponse(content, {
    status: 200,
    headers: {
      "Content-Type": doc.mimeType,
      "Content-Disposition": `attachment; filename="${doc.originalName.replace(/["\r\n]/g, "")}"`,
      "Cache-Control": "private, no-store",
    },
  });
}

export async function DELETE(
  _request: Request,
  context: { params: Promise<{ docId: string }> }
) {
  const session = await getUserSession();
  if (!session) return NextResponse.json({ error: "Not authenticated." }, { status: 401 });

  const { docId } = await context.params;
  const removed = await mutateStore((store) => {
    const idx = store.documents.findIndex(
      (item) => item.id === docId && item.userId === session.sub
    );
    if (idx === -1) return null;
    const [doc] = store.documents.splice(idx, 1);
    appendAuditLog(store, {
      actorType: "user",
      actorEmail: session.email,
      action: "DOCUMENT_DELETED",
      detail: `${doc.id} (${doc.originalName})`,
    });
    return doc;
  });

  if (!removed) return NextResponse.json({ error: "Document not found." }, { status: 404 });

  const resolved = path.resolve(UPLOADS_DIR, path.basename(removed.storedFileName));
  if (resolved.startsWith(path.resolve(UPLOADS_DIR)) && fs.existsSync(resolved)) {
    fs.unlinkSync(resolved);
  }
  return NextResponse.json({ ok: true });
}
