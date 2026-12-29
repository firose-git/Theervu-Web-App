import { FeaturePage } from "@/components/pages/feature-page";

export const metadata = { title: "Privacy" };

export default function Page() {
  return (
    <FeaturePage
      title={"Privacy notice (Pilot)"}
      description={
        "This notice explains how THEERVU handles personal information and supporting evidence during the controlled Tamil Nadu pilot. A formal legal review is required before broad public launch."
      }
      bullets={[
        "Data collected: Account details (name, email, preferred language), case descriptions, supporting files you upload, and operational/security audit logs.",
        "Purpose: Used solely to organize your problem, extract unconfirmed candidate facts for your review, provide source-backed guidance, and prepare editable complaint drafts.",
        "Private storage & isolation: Cases and evidence are owner-isolated and accessed only through authenticated server-side checks. Passwords use scrypt hashing with random salts, and sessions use HttpOnly signed cookies.",
        "No external AI or OCR processing during pilot: Both external LLM and external OCR providers are disabled (LLM_PROVIDER=none, OCR_PROVIDER=none). Private evidence is not sent to third-party AI or OCR services.",
        "Account & deletion requests: You can submit an account deletion request from your account workspace, which records an auditable request for operator processing.",
        "Pilot limitation: Do not upload government IDs, banking passwords, or payment-card numbers that are unnecessary for your case. Formal statutory privacy review (including applicable Indian privacy law) should be completed prior to public launch.",
      ]}
    />
  );
}
