import type { Language } from "./types";

export const dict = {
  en: {
    nav_overview: "Overview",
    nav_mandis: "Mandi Intelligence",
    nav_advisor: "AI Selling Advisor",
    nav_forecast: "Price Forecasting",
    nav_calculator: "Profit Calculator",
    nav_explorer: "Market Explorer",
    nav_history: "Decision History",
    nav_settings: "Settings",
    tagline: "Smarter Markets. Better Harvests. Higher Returns.",
    demo_badge: "DEMO DATA MODE",
    live_badge: "LIVE DATA",
    quick_analysis: "New Selling Analysis",
    search_placeholder: "Search pages, crops, mandis… (Ctrl+K)",
    sell_now: "Sell Immediately",
    store_later: "Store & Sell Later",
    transport_alt: "Transport to Alt Mandi",
    projected_note: "Projected estimate — not guaranteed profit",
    back_to_site: "Brand Home",
  },
  hi: {
    nav_overview: "सारांश",
    nav_mandis: "मंडी इंटेलिजेंस",
    nav_advisor: "AI बिक्री सलाहकार",
    nav_forecast: "भाव पूर्वानुमान",
    nav_calculator: "लाभ कैलकुलेटर",
    nav_explorer: "मंडी मानचित्र",
    nav_history: "निर्णय इतिहास",
    nav_settings: "सेटिंग्स",
    tagline: "स्मार्ट बाजार। बेहतर उपज। अधिक रिटर्न।",
    demo_badge: "डेमो डेटा मोड",
    live_badge: "लाइव डेटा",
    quick_analysis: "नया बिक्री विश्लेषण",
    search_placeholder: "फसल, मंडी या पेज खोजें… (Ctrl+K)",
    sell_now: "तुरंत बेचें",
    store_later: "भंडारण करें और बेचें",
    transport_alt: "दूसरी मंडी भेजें",
    projected_note: "अनुमानित रिटर्न — गारंटीड लाभ नहीं",
    back_to_site: "मुख्य पृष्ठ",
  },
} as const;

export function t(lang: Language, key: keyof typeof dict.en): string {
  return dict[lang]?.[key] ?? dict.en[key];
}
