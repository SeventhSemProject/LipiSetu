import { createContext, useContext } from "react";
import type { Method, Script, Tag } from "./api";

export type Language = "en" | "ne";

const en = {
  search: "Search",
  compare: "Compare",
  about: "About",
  tagline: "Ask Nepali Wikipedia in any script",
  inputLabel: "Your question, in Devanagari, Roman script or mixed with English",
  placeholder: "Type a question",
  try: "Try",
  method: "Search method",
  notReady: "Not ready yet",
  mock: "Demo mode: a simple stand-in search over a small sample of passages. Not our real results.",
  howRead: "How your question was read",
  spelledAs: "In Devanagari",
  noModel: "The transliteration model is not available, so Roman words are searched as typed.",
  answer: "Answer",
  answering: "Writing an answer…",
  answerFailed: "The answer could not be made. The passages below still work.",
  generated: "Written by a language model from the passages. Check the sources.",
  extractive: "A sentence taken from the top passage.",
  showRoman: "Show in Roman script",
  autoRoman: "auto-romanized",
  sources: "Sources",
  passages: "Passages",
  searching: "Searching…",
  nothing: "No passage matches this question. Try other words.",
  failed: "The search did not work. Check that the server is running, then try again.",
  retry: "Try again",
  readAll: "Read the full passage",
  close: "Close",
  wikipedia: "Open in Wikipedia",
  loading: "Loading…",
  loadFailed: "This could not be loaded.",
  fallback: (wanted: string, used: string) =>
    `${wanted} is not loaded yet, so these results come from ${used}.`,
  compareIntro: "The same question, searched in two ways.",
  inBoth: "in both lists",
  onlyHere: "only in this list",
  aboutTitle: "About LipiSetu",
  aboutText:
    "Many people type Nepali in Roman letters, but Nepali Wikipedia is written in Devanagari. A search that compares letters misses pages when the scripts differ. LipiSetu measures that gap and tests ways to close it.",
  pipeline: "From question to answer",
  steps: [
    ["Question", "Any script"],
    ["Clean up", "Repair the encoding"],
    ["Tag each word", "Devanagari, Romanized or English"],
    ["Search", "Method A: spell Roman words in Devanagari, then keyword search. Dense and Method B: compare meanings. Method C: join both kinds"],
    ["Answer", "In Nepali, with its sources"],
  ],
  results: "Evaluation results",
  noResults: "No results yet. This table fills in when the evaluation has been run.",
  sourceNote: "Passages come from Nepali Wikipedia, CC BY-SA 4.0.",
};

const ne: typeof en = {
  search: "खोज",
  compare: "तुलना",
  about: "परिचय",
  tagline: "नेपाली विकिपिडियालाई जुनसुकै लिपिमा सोध्नुहोस्",
  inputLabel: "तपाईंको प्रश्न, देवनागरी, रोमन वा अङ्ग्रेजी मिसाएर",
  placeholder: "प्रश्न लेख्नुहोस्",
  try: "यी हेर्नुहोस्",
  method: "खोज्ने विधि",
  notReady: "अझै तयार छैन",
  mock: "नमुना मोड: थोरै अनुच्छेदमा गरिएको साधारण खोज। यो हाम्रो वास्तविक नतिजा होइन।",
  howRead: "तपाईंको प्रश्न यसरी बुझियो",
  spelledAs: "देवनागरीमा",
  noModel: "लिप्यन्तरण मोडेल उपलब्ध छैन, त्यसैले रोमन शब्द जस्ताको तस्तै खोजिन्छ।",
  answer: "उत्तर",
  answering: "उत्तर तयार हुँदैछ…",
  answerFailed: "उत्तर तयार हुन सकेन। तलका अनुच्छेद भने हेर्न सकिन्छ।",
  generated: "भाषा मोडेलले अनुच्छेदबाट लेखेको। स्रोत जाँच्नुहोस्।",
  extractive: "पहिलो अनुच्छेदबाट लिइएको वाक्य।",
  showRoman: "रोमन लिपिमा देखाउनुहोस्",
  autoRoman: "स्वचालित रोमन",
  sources: "स्रोत",
  passages: "अनुच्छेद",
  searching: "खोज्दैछ…",
  nothing: "यो प्रश्नसँग मिल्ने अनुच्छेद भेटिएन। अरू शब्द प्रयोग गर्नुहोस्।",
  failed: "खोज्न सकिएन। सर्भर चलेको छ कि छैन हेरेर फेरि प्रयास गर्नुहोस्।",
  retry: "फेरि प्रयास गर्नुहोस्",
  readAll: "पूरा अनुच्छेद पढ्नुहोस्",
  close: "बन्द गर्नुहोस्",
  wikipedia: "विकिपिडियामा हेर्नुहोस्",
  loading: "लोड हुँदैछ…",
  loadFailed: "लोड गर्न सकिएन।",
  fallback: (wanted, used) => `${wanted} अहिले उपलब्ध छैन, त्यसैले यो नतिजा ${used} को हो।`,
  compareIntro: "एउटै प्रश्न, दुई तरिकाले खोजिएको।",
  inBoth: "दुवै सूचीमा",
  onlyHere: "यो सूचीमा मात्र",
  aboutTitle: "लिपि सेतुको परिचय",
  aboutText:
    "धेरै मानिस नेपाली भाषा रोमन अक्षरमा टाइप गर्छन्, तर नेपाली विकिपिडिया देवनागरीमा लेखिएको छ। लिपि फरक भएपछि अक्षर मिलाउने खोजले पृष्ठहरू छुटाउँछ। लिपि सेतुले यो अन्तर नाप्छ र घटाउने तरिका जाँच्छ।",
  pipeline: "प्रश्नदेखि उत्तरसम्म",
  steps: [
    ["प्रश्न", "जुनसुकै लिपि"],
    ["सफाइ", "अक्षरको इन्कोडिङ मिलाउने"],
    ["शब्द छुट्याउने", "देवनागरी, रोमन वा अङ्ग्रेजी"],
    ["खोज", "विधि A: रोमन शब्दलाई देवनागरीमा बदलेर शब्द खोज्ने। Dense र विधि B: अर्थ दाँज्ने। विधि C: दुवै जोड्ने"],
    ["उत्तर", "नेपालीमा, स्रोतसहित"],
  ],
  results: "मूल्याङ्कनको नतिजा",
  noResults: "अहिलेसम्म नतिजा छैन। मूल्याङ्कन भएपछि यहाँ देखिनेछ।",
  sourceNote: "अनुच्छेद नेपाली विकिपिडियाबाट लिइएका हुन्, CC BY-SA 4.0।",
};

export const LABELS = { en, ne };
export const LanguageContext = createContext<Language>("en");
export const useLabels = () => LABELS[useContext(LanguageContext)];

export const METHOD_NAMES: Record<Method, string> = {
  bm25: "BM25",
  dense: "Dense",
  A: "Method A",
  B: "Method B",
  C: "Method C",
};

export const METHOD_NOTES: Record<Method, { en: string; ne: string }> = {
  bm25: { en: "Keywords, as typed", ne: "टाइप गरिएकै शब्द" },
  dense: { en: "Meaning, base model", ne: "अर्थ, मूल मोडेल" },
  A: { en: "Transliterate, then keywords", ne: "लिप्यन्तरण, अनि शब्द" },
  B: { en: "Meaning, trained on both scripts", ne: "अर्थ, दुवै लिपिमा तालिम" },
  C: { en: "A joined with search by meaning", ne: "A र अर्थ खोज सँगै" },
};

export const SCRIPT_NAMES: Record<Script, { en: string; ne: string }> = {
  devanagari: { en: "Devanagari", ne: "देवनागरी" },
  romanized: { en: "Romanized Nepali", ne: "रोमन नेपाली" },
  english: { en: "English", ne: "अङ्ग्रेजी" },
  mixed: { en: "Mixed", ne: "मिश्रित" },
  unknown: { en: "Unknown", ne: "थाहा भएन" },
};

export const TAG_NAMES: Record<Tag, { en: string; ne: string }> = {
  dev: { en: "Devanagari", ne: "देवनागरी" },
  rom: { en: "Romanized", ne: "रोमन" },
  eng: { en: "English", ne: "अङ्ग्रेजी" },
  num: { en: "Number", ne: "अङ्क" },
  other: { en: "Other", ne: "अन्य" },
};
