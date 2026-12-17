"""Pharmacovigilance Module: Transparent Rule & Lexicon NLP Extraction Pipeline.

NOTE: This module uses transparent regex pattern matching, domain lexicons, and
keyword-tier severity classification (not black-box deep learning) so all extracted
entities and triage decisions remain fully explainable.
"""

from __future__ import annotations

import re

SYNTHETIC_DRUG_LEXICON = [
    "atorvastatin",
    "metformin",
    "amoxicillin",
    "lisinopril",
    "ibuprofen",
    "cefuroxime",
    "azithromycin",
    "omeprazole",
    "paracetamol",
    "acetaminophen",
    "amlodipine",
    "warfarin",
    "insulin glargine",
    "ondansetron",
    "ciprofloxacin",
    "losartan",
    "levothyroxine",
    "pantoprazole",
]

REACTION_SEVERITY_LEXICON = {
    "High": [
        "anaphylaxis",
        "anaphylactic",
        "angioedema",
        "shortness of breath",
        "dyspnea",
        "hepatotoxicity",
        "elevated liver enzymes",
        "stevens-johnson",
        "severe hypotension",
        "bronchospasm",
        "chest pain",
        "syncope",
        "internal bleeding",
        "gi bleed",
    ],
    "Moderate": [
        "urticaria",
        "hives",
        "skin rash",
        "rash",
        "vomiting",
        "tachycardia",
        "palpitations",
        "hypotension",
        "bradycardia",
        "swelling",
        "dizziness",
        "blurred vision",
        "peripheral edema",
        "myalgia",
    ],
    "Low": [
        "nausea",
        "mild headache",
        "headache",
        "fatigue",
        "dry mouth",
        "drowsiness",
        "mild stomach upset",
        "dyspepsia",
        "insomnia",
    ],
}

TIMING_PATTERNS = [
    r"\b(?:within|after|about|around)\s+\d+\s*(?:minutes?|mins?|hours?|hrs?|days?|weeks?)\b(?:\s+of\s+[a-z\s]+)?",
    r"\b\d+\s*(?:minutes?|mins?|hours?|hrs?|days?|weeks?)\s+(?:after|post|following)\s+[a-z\s]+\b",
    r"\b(?:immediately|shortly)\s+(?:after|following)\s+[a-z\s]+\b",
    r"\bon\s+day\s+\d+(?:\s+of\s+[a-z\s]+)?\b",
]


def analyze_adverse_event_report(report_text: str) -> dict:
    """Extract drug name, reaction, timing, and severity using transparent NLP rules."""
    text_clean = " ".join(report_text.strip().split())
    text_lower = text_clean.lower()

    # 1. Extract drug name(s)
    found_drugs = [drug.title() for drug in SYNTHETIC_DRUG_LEXICON if re.search(rf"\b{re.escape(drug)}\b", text_lower)]
    if not found_drugs:
        # Fallback pattern: word preceding dosage like "500 mg" or "20mg"
        dosage_match = re.findall(r"\b([A-Z][a-zA-Z\-]{3,})\s+\d+\s*(?:mg|mcg|g|ml)\b", text_clean)
        found_drugs = list(dict.fromkeys(dosage_match))
    extracted_drug = ", ".join(found_drugs) if found_drugs else "Unidentified Synthetic Agent"

    # 2. Extract adverse reactions and compute severity tier
    found_reactions: list[str] = []
    severity_level = "Low"
    for tier in ("High", "Moderate", "Low"):
        for term in REACTION_SEVERITY_LEXICON[tier]:
            if re.search(rf"\b{re.escape(term)}\b", text_lower):
                if term not in found_reactions:
                    found_reactions.append(term)
                if tier == "High":
                    severity_level = "High"
                elif tier == "Moderate" and severity_level != "High":
                    severity_level = "Moderate"

    extracted_reaction = ", ".join(r.title() for r in found_reactions) if found_reactions else "Unspecified Symptom"

    # 3. Extract timing / onset expression
    timing_matches: list[str] = []
    for pattern in TIMING_PATTERNS:
        for match in re.findall(pattern, text_lower):
            cleaned_match = match.strip(" .,;")
            if cleaned_match and cleaned_match not in timing_matches:
                timing_matches.append(cleaned_match)
    extracted_timing = timing_matches[0].capitalize() if timing_matches else "Onset timing not specified"

    # All synthetic PV reports are flagged for human review; High/Moderate/unmatched are prioritized
    flagged_for_review = 1

    explanation = (
        f"Transparent Rule/Lexicon NLP Pipeline: Matched drug='{extracted_drug}', "
        f"reaction(s)='{extracted_reaction}', timing='{extracted_timing}'. "
        f"Severity tier='{severity_level}' assigned via explicit clinical-term severity lexicon; "
        f"flagged for mandatory human pharmacovigilance verification."
    )

    return {
        "extracted_drug": extracted_drug,
        "extracted_reaction": extracted_reaction,
        "extracted_timing": extracted_timing,
        "severity_level": severity_level,
        "flagged_for_review": flagged_for_review,
        "extraction_explanation": explanation,
    }


def get_pharmacovigilance_metadata() -> dict:
    """Return transparent metadata for the pharmacovigilance NLP pipeline."""
    return {
        "module": "Pharmacovigilance",
        "algorithm": "Transparent Regex + Domain Lexicon Entity Extraction & Tiered Severity Triage (Rule-Based NLP)",
        "training_data": "None — deterministic dictionary and regex pattern rules over synthetic narratives",
    }
