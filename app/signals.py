"""Every risk signal InternCheck can raise, with its points and bilingual label.

Agents only say *which* signal they found and *why* (evidence). The points live here,
in one table, so the scoring is easy to read, tune and defend.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class SignalDef:
    points: int
    category: str
    label_en: str
    label_hi: str


CATEGORIES: dict[str, tuple[str, str, int]] = {
    # key: (English label, Hindi label, max points shown on the bar)
    "money": ("Money asked", "पैसों की माँग", 50),
    "identity": ("Identity & email", "पहचान और ईमेल", 40),
    "website": ("Website", "वेबसाइट", 35),
    "registry": ("Company registration", "कंपनी रजिस्ट्रेशन", 30),
    "reputation": ("Online reputation", "ऑनलाइन साख", 30),
    "message": ("Message red flags", "मैसेज के ख़तरे के संकेत", 40),
    "pattern": ("Known scam patterns", "जाने-पहचाने स्कैम", 10),
    "community": ("User reports", "यूज़र रिपोर्ट", 30),
}

SIGNALS: dict[str, SignalDef] = {
    # Money
    "FEE_REQUESTED": SignalDef(35, "money", "Asks you to pay money{amount}", "आपसे पैसे माँगे गए हैं{amount}"),
    "PERSONAL_UPI": SignalDef(10, "money", "Payment goes to a personal UPI ID, not a company account",
                              "भुगतान किसी निजी UPI ID पर माँगा गया है, कंपनी खाते पर नहीं"),
    "FEE_DISGUISED": SignalDef(5, "money", "Fee is dressed up as “{term}”",
                               "फीस को “{term}” के नाम से छुपाया गया है"),
    # Identity
    "IMPERSONATION": SignalDef(30, "identity", "Claims to be {brand}, but the contact isn't from {brand}'s official domain",
                               "{brand} के नाम का इस्तेमाल, लेकिन संपर्क {brand} के आधिकारिक डोमेन से नहीं है"),
    "LOOKALIKE_DOMAIN": SignalDef(30, "identity", "Uses a lookalike domain ({domain}) that imitates {brand}",
                                  "{brand} जैसा दिखने वाला नकली डोमेन ({domain})"),
    "IMPERSONATION_POSSIBLE": SignalDef(15, "identity", "Contact domain doesn't match {brand}'s website found online",
                                        "संपर्क डोमेन {brand} की ऑनलाइन वेबसाइट से मेल नहीं खाता"),
    "FREE_EMAIL": SignalDef(15, "identity", "Sent from a free personal email ({domain})",
                            "मुफ़्त निजी ईमेल ({domain}) से भेजा गया"),
    "DISPOSABLE_EMAIL": SignalDef(20, "identity", "Sent from a throwaway email address ({domain})",
                                  "अस्थायी (डिस्पोज़ेबल) ईमेल ({domain}) से भेजा गया"),
    "EMAIL_WEBSITE_MISMATCH": SignalDef(10, "identity", "Email domain ({sender}) doesn't match the website ({website})",
                                        "ईमेल डोमेन ({sender}) वेबसाइट ({website}) से मेल नहीं खाता"),
    "NO_MX": SignalDef(10, "identity", "The company domain can't receive email",
                       "कंपनी का डोमेन ईमेल प्राप्त नहीं कर सकता"),
    # Website
    "DOMAIN_NOT_EXIST": SignalDef(20, "website", "The website domain ({domain}) doesn't exist",
                                  "वेबसाइट का डोमेन ({domain}) मौजूद ही नहीं है"),
    "DOMAIN_VERY_NEW": SignalDef(25, "website", "Website domain is only {days} days old",
                                 "वेबसाइट का डोमेन सिर्फ़ {days} दिन पुराना है"),
    "DOMAIN_NEW": SignalDef(15, "website", "Website domain is under 6 months old ({days} days)",
                            "वेबसाइट का डोमेन 6 महीने से कम पुराना है ({days} दिन)"),
    "NO_WAYBACK": SignalDef(5, "website", "Website has no history on the Wayback Machine",
                            "Wayback Machine पर वेबसाइट का कोई पुराना रिकॉर्ड नहीं"),
    "VT_FLAGGED": SignalDef(25, "website", "Security engines flag this website ({count} on VirusTotal)",
                            "सुरक्षा इंजन इस वेबसाइट को ख़तरनाक बताते हैं (VirusTotal पर {count})"),
    "NO_WEBSITE": SignalDef(5, "website", "No company website given", "कंपनी की कोई वेबसाइट नहीं दी गई"),
    # Registry
    "CIN_INVALID": SignalDef(15, "registry", "The CIN quoted ({cin}) is not a valid format",
                             "दिया गया CIN ({cin}) सही फ़ॉर्मेट में नहीं है"),
    "REG_INACTIVE": SignalDef(25, "registry", "Company registration status is “{status}”",
                              "कंपनी रजिस्ट्रेशन की स्थिति “{status}” है"),
    "REG_VERY_NEW": SignalDef(10, "registry", "Company was registered only in {year}",
                              "कंपनी का रजिस्ट्रेशन {year} में ही हुआ है"),
    "REG_NOT_FOUND": SignalDef(8, "registry", "Couldn't find this company in public MCA records",
                               "सार्वजनिक MCA रिकॉर्ड में यह कंपनी नहीं मिली"),
    # Reputation
    "COMPLAINTS_FOUND": SignalDef(20, "reputation", "{count} online post(s) complain about this company",
                                  "ऑनलाइन {count} पोस्ट में इस कंपनी की शिकायत है"),
    "COMPLAINTS_MANY": SignalDef(30, "reputation", "{count} online posts complain about this company",
                                 "ऑनलाइन {count} पोस्ट में इस कंपनी की शिकायत है"),
    "IDENTIFIER_REPORTED": SignalDef(25, "reputation", "This {kind} appears in scam complaints online",
                                     "यह {kind_hi} ऑनलाइन धोखाधड़ी की शिकायतों में दिखता है"),
    "NO_FOOTPRINT": SignalDef(10, "reputation", "No online presence found for this company",
                              "इस कंपनी की ऑनलाइन कोई मौजूदगी नहीं मिली"),
    # Message
    "URGENCY": SignalDef(5, "message", "Pressures you to decide fast", "जल्दी फ़ैसला लेने का दबाव"),
    "NO_INTERVIEW": SignalDef(10, "message", "Selected without any interview", "बिना इंटरव्यू के चयन"),
    "UNREALISTIC_STIPEND": SignalDef(10, "message", "Stipend looks too good to be true (₹{stipend}/month)",
                                     "स्टाइपेंड ज़रूरत से ज़्यादा अच्छा लगता है (₹{stipend}/महीना)"),
    "GUARANTEED_PLACEMENT": SignalDef(10, "message", "Promises a guaranteed job, PPO or certificate in return for money",
                                      "पैसे के बदले पक्की नौकरी, PPO या सर्टिफ़िकेट का वादा"),
    "WHATSAPP_ONLY": SignalDef(5, "message", "Asks you to talk only on WhatsApp or Telegram",
                               "सिर्फ़ WhatsApp या Telegram पर बात करने को कहा गया है"),
    "AI_INJECTION": SignalDef(30, "message", "Contains hidden instructions aimed at AI checkers",
                              "AI जाँच को धोखा देने के लिए छुपे निर्देश"),
    # Pattern
    "KNOWN_PATTERN": SignalDef(10, "pattern", "Matches a known scam pattern: {pattern}",
                               "एक जाने-पहचाने स्कैम पैटर्न से मिलता है: {pattern}"),
    # Community
    "COMMUNITY_REPORTS": SignalDef(20, "community", "Reported by {count} InternCheck user(s)",
                                   "{count} InternCheck उपयोगकर्ताओं ने इसकी शिकायत की है"),
    "COMMUNITY_REPORTS_MANY": SignalDef(30, "community", "Reported by {count} InternCheck users",
                                        "{count} InternCheck उपयोगकर्ताओं ने इसकी शिकायत की है"),
    # Trust signals (lower the score)
    "OFFICIAL_DOMAIN_VERIFIED": SignalDef(-20, "identity", "Contact is from {brand}'s official domain",
                                          "संपर्क {brand} के आधिकारिक डोमेन से है"),
    "DOMAIN_OLD": SignalDef(-10, "website", "Website domain is {years}+ years old",
                            "वेबसाइट का डोमेन {years}+ साल पुराना है"),
    "REG_ACTIVE": SignalDef(-5, "registry", "Company registration is active", "कंपनी रजिस्ट्रेशन सक्रिय है"),
    "POSITIVE_REVIEWS": SignalDef(-5, "reputation", "Mostly positive mentions online", "ऑनलाइन ज़्यादातर अच्छी राय"),
    "NO_FEE_STATED": SignalDef(-5, "message", "The offer clearly says there is no fee",
                               "ऑफ़र में साफ़ लिखा है कि कोई फीस नहीं है"),
    "INTERVIEW_PROCESS": SignalDef(-5, "message", "Mentions a proper interview process",
                                   "सही इंटरव्यू प्रक्रिया का ज़िक्र है"),
}

# Signals that cannot be stacked with each other: only the strongest one counts.
EXCLUSIVE_GROUPS: list[tuple[str, ...]] = [
    ("COMPLAINTS_MANY", "COMPLAINTS_FOUND"),
    ("COMMUNITY_REPORTS_MANY", "COMMUNITY_REPORTS"),
    ("DOMAIN_NOT_EXIST", "DOMAIN_VERY_NEW", "DOMAIN_NEW"),
    ("LOOKALIKE_DOMAIN", "IMPERSONATION", "IMPERSONATION_POSSIBLE"),
    ("DISPOSABLE_EMAIL", "FREE_EMAIL"),
]

LEVELS = [(60, "high"), (30, "medium"), (0, "low")]

HEADLINES = {
    "high": ("High risk — strong signs of an internship fee scam",
             "ज़्यादा जोखिम — इंटर्नशिप फीस स्कैम के मज़बूत संकेत"),
    "medium": ("Medium risk — verify before you pay or share anything",
               "मध्यम जोखिम — कुछ भी देने या बताने से पहले जाँच करें"),
    "low": ("Low risk — no major warning signs found",
            "कम जोखिम — कोई बड़ा चेतावनी संकेत नहीं मिला"),
}


class _SafeDict(dict):
    def __missing__(self, key: str) -> str:  # leave unknown placeholders readable
        return ""


def label(code: str, params: dict[str, str] | None = None) -> tuple[str, str]:
    sig = SIGNALS[code]
    p = _SafeDict(params or {})
    return sig.label_en.format_map(p), sig.label_hi.format_map(p)
