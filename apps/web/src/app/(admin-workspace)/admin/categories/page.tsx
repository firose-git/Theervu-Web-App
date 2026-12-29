import {
  AdminCategoriesManager,
  type AdminCategoryRow,
} from "@/components/admin/admin-categories-manager";
import { fetchFastApiSSR } from "@/lib/server/fastapi-ssr";

export default async function AdminCategoriesPage() {
  const data = await fetchFastApiSSR<{ categories: AdminCategoryRow[] }>("/admin/categories");
  const categories = data?.categories ?? [];
  return (
    <>
      <span className="eyebrow">KNOWLEDGE &amp; TAXONOMY</span>
      <h1 className="page-title">Issue categories</h1>
      <p className="muted">Add or pause consumer issue categories dynamically.</p>
      <div className="section-gap">
        <AdminCategoriesManager initialItems={categories} />
      </div>
    </>
  );
}
