import type { Metadata, Viewport } from "next";
import { GoogleTranslateBridge } from "@/components/navigation/language-switcher";
import "./globals.css";

export const metadata: Metadata = {
  title: {
    default: "THEERVU — Every problem deserves a solution",
    template: "%s | THEERVU",
  },
  description:
    "Understand your problem, organise your evidence and prepare your next step with THEERVU.",
  applicationName: "THEERVU",
};

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  themeColor: "#0c282d",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body>
        <GoogleTranslateBridge />
        {children}
      </body>
    </html>
  );
}