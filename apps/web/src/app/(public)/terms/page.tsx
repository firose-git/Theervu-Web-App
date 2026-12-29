import { FeaturePage } from "@/components/pages/feature-page";

export const metadata = { title: "Terms of use" };

export default function Page() {
  return (
    <FeaturePage
      title={"Terms of use (Pilot)"}
      description={
        "These terms govern participation in the controlled THEERVU pilot in Tamil Nadu, India. Final legal review is required before broad public launch."
      }
      bullets={[
        "Preparation support only: THEERVU helps you understand consumer-service problems, organize evidence, confirm facts, and prepare drafts. It is not a law firm, government authority, or official grievance portal.",
        "No outcome guarantee: Guidance and drafts do not guarantee refunds, replacements, compensation, or any legal or commercial decision.",
        "No automatic submission: THEERVU never submits complaints or requests to external portals on your behalf. You review, decide, and submit material yourself.",
        "Fact verification responsibility: Extracted candidate facts must be reviewed and explicitly confirmed or corrected by you before relying on them in any draft.",
        "Evidence & acceptable use: Only upload documents you are authorized to share (PDF, PNG, JPG, WEBP, TXT up to 5 MB). Do not upload malicious, unlawful, or unrelated sensitive files.",
        "Pilot availability: Features such as OCR for scanned PDFs/images and automated malware scanning are not active in the current pilot baseline. Service availability may change during pilot updates.",
      ]}
    />
  );
}
