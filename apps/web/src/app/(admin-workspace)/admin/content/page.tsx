import {
  AdminContentManager,
  type AdminReviewRow,
} from "@/components/admin/admin-content-manager";
import { fetchFastApiSSR } from "@/lib/server/fastapi-ssr";

export default async function AdminContentPage() {
  const data = await fetchFastApiSSR<{ reviews: AdminReviewRow[] }>("/admin/content");
  const reviews = data?.reviews ?? [];
  return (
    <>
      <span className="eyebrow">WEBSITE CONTENT</span>
      <h1 className="page-title">Content &amp; pending reviews</h1>
      <p className="muted">Moderate user feedback before publication. Unapproved entries stay hidden from the public site.</p>
      <div className="section-gap">
        <AdminContentManager initialReviews={reviews} />
      </div>
    </>
  );
}
