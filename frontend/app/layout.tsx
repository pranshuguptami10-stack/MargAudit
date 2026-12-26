import type { Metadata } from "next";
import "./globals.css";
export const metadata: Metadata = { title: "MargAudit — Roads, Records, Accountability", description: "Explore mapped roads and sourced public infrastructure records in Gwalior." };
export default function RootLayout({children}:{children:React.ReactNode}) { return <html lang="en"><body>{children}</body></html>; }
