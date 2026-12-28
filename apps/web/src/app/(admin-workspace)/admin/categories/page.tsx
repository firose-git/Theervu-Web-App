import { AdminCategoriesManager } from "@/components/admin/admin-categories-manager";
import { readStore } from "@/lib/server/store";

export default function AdminCategoriesPage() {
  const store = readStore();
  return (
    <>
      <span className="eyebrow">KNOWLEDGE &amp; TAXONOMY</span>
      <h1 className="page-title">Issue categories</h1>
      <p className="muted">Add, pause, or remove consumer issue categories dynamically.</p>
      <div className="section-gap">
        <AdminCategoriesManager initialItems={store.categories} />
      </div>
    </>
  );
}
