import { Suspense } from "react";
import { AuthForm } from "@/components/auth/auth-form";

export default function LoginPage() {
  return (
    <Suspense fallback={<div className="form-wrap"><div className="form-card">Loading...</div></div>}>
      <AuthForm mode="login" />
    </Suspense>
  );
}
