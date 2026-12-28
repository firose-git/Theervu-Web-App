import { AdminContentManager } from "@/components/admin/admin-content-manager";
import { readStore } from "@/lib/server/store";

export default function AdminContentPage() {
  const store = readStore();
  return (
    <>
      <span className="eyebrow">WEBSITE CONTENT</span>
      <h1 className="page-title">Content &amp; pending reviews</h1>
      <p className="muted">Moderate user feedback before publication. Unapproved entries stay hidden from the public site.</p>
      <div className="section-gap">
        <AdminContentManager initialReviews={store.reviews} />
      </div>
    </>
  );
}
