import { FeaturePage } from "@/components/pages/feature-page";

export const metadata = { title: "Contact THEERVU" };

export default function Page() {
  return (
    <FeaturePage
      title={"Contact THEERVU"}
      description={
        "Verified public support contact details will be published here once the controlled pilot support channel is activated and approved."
      }
      bullets={[
        "Pilot participants: Use the dedicated support channel provided in your pilot onboarding invitation.",
        "Security safety: Never send passwords, one-time codes, or payment-card details via email or support messages.",
        "Evidence safety: Do not email sensitive case documents; keep all supporting files inside your private authenticated THEERVU workspace.",
        "Official grievance filing: For formal consumer complaints in India, submit directly through official portals such as the National Consumer Helpline (consumerhelpline.gov.in) or e-Jagriti (e-jagriti.gov.in).",
      ]}
    />
  );
}
