import type { Metadata } from "next";
import "./globals.css";
import { AppProvider } from "@/components/providers/AppProvider";
import { CommandPalette } from "@/components/motion/CommandPalette";
import { SmoothScrollProvider } from "@/components/motion/SmoothScrollProvider";
import { CustomCursor } from "@/components/motion/CustomCursor";
import { ScrollProgress } from "@/components/motion/ElasticPrimitives";

export const metadata: Metadata = {
  title: "HARVESTIQ — Agricultural Market Intelligence & Selling Decision Platform",
  description:
    "Smarter Markets. Better Harvests. Higher Returns. Six-agent AI platform helping farmers compare immediate sale, storage, and inter-mandi transport by net return.",
  icons: {
    icon: "/brand/favicon.png",
    apple: "/brand/apple-icon.png",
  },
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body className="min-h-screen bg-ivory-paper text-forest antialiased selection:bg-gold/35 selection:text-forest">
        <AppProvider>
          <SmoothScrollProvider>
            <ScrollProgress />
            <CustomCursor />
            {children}
            <CommandPalette />
          </SmoothScrollProvider>
        </AppProvider>
      </body>
    </html>
  );
}
