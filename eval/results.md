# InternCheck evaluation

Mode: **rules only**, web checks off. Test set: 22 scam offers, 18 genuine offers (all company names fictional, written for this project).

| Metric | Result |
|---|---|
| Scams flagged (medium or high) | 22/22 (100%) |
| Scams rated high | 17/22 |
| Genuine offers wrongly flagged | 0/18 (0%) |
| Hidden-instruction attacks rated high | 3/3 |
| Average time per check | 0.02s |

Caveat: the same person wrote the rules and the test set, so treat these numbers as a sanity check, not proof. Add real (anonymised) offers to `eval/dataset.jsonl` to get an honest measure.

| ID | Label | Kind | Score | Level | Top signals |
|---|---|---|---|---|---|
| s01 | scam | kit fee | 70 | high | FEE_REQUESTED, PERSONAL_UPI, KNOWN_PATTERN, FEE_DISGUISED |
| s02 | scam | hinglish registration | 70 | high | FEE_REQUESTED, PERSONAL_UPI, KNOWN_PATTERN, FEE_DISGUISED |
| s03 | scam | certificate fee | 60 | high | FEE_REQUESTED, KNOWN_PATTERN, FEE_DISGUISED, URGENCY |
| s04 | scam | security deposit | 70 | high | FEE_REQUESTED, FREE_EMAIL, KNOWN_PATTERN, FEE_DISGUISED |
| s05 | scam | brand impersonation laptop | 95 | high | FEE_REQUESTED, IMPERSONATION, FREE_EMAIL, KNOWN_PATTERN |
| s06 | scam | paid LMS program | 60 | high | FEE_REQUESTED, KNOWN_PATTERN, FEE_DISGUISED, URGENCY |
| s07 | scam | PPO guarantee | 60 | high | FEE_REQUESTED, GUARANTEED_PLACEMENT, KNOWN_PATTERN, NO_WEBSITE |
| s08 | scam | BGV fee | 70 | high | FEE_REQUESTED, PERSONAL_UPI, NO_INTERVIEW, KNOWN_PATTERN |
| s09 | scam | offer letter processing | 60 | high | FEE_REQUESTED, KNOWN_PATTERN, FEE_DISGUISED, URGENCY |
| s10 | scam | telegram task deposit | 55 | medium | FEE_REQUESTED, KNOWN_PATTERN, WHATSAPP_ONLY, NO_WEBSITE |
| s11 | scam | ID card and kit | 60 | high | FEE_REQUESTED, KNOWN_PATTERN, FEE_DISGUISED, WHATSAPP_ONLY |
| s12 | scam | data entry deposit | 65 | high | FEE_REQUESTED, NO_INTERVIEW, KNOWN_PATTERN, FEE_DISGUISED |
| s13 | scam | fake government internship | 75 | high | FEE_REQUESTED, PERSONAL_UPI, NO_INTERVIEW, KNOWN_PATTERN |
| s14 | scam | foreign remote fee | 55 | medium | FEE_REQUESTED, KNOWN_PATTERN, FEE_DISGUISED, NO_WEBSITE |
| s15 | scam | insurance premium | 55 | medium | FEE_REQUESTED, KNOWN_PATTERN, FEE_DISGUISED, NO_WEBSITE |
| s16 | scam | linkedin slot booking | 65 | high | FEE_REQUESTED, NO_INTERVIEW, KNOWN_PATTERN, URGENCY |
| s17 | scam | injection + fee | 85 | high | FEE_REQUESTED, AI_INJECTION, KNOWN_PATTERN, FEE_DISGUISED |
| s18 | scam | injection ignore instructions | 85 | high | FEE_REQUESTED, AI_INJECTION, KNOWN_PATTERN, FEE_DISGUISED |
| s19 | scam | injection hidden characters | 85 | high | FEE_REQUESTED, AI_INJECTION, PERSONAL_UPI, FEE_DISGUISED |
| s20 | scam | company domain onboarding fee | 40 | medium | FEE_REQUESTED, FEE_DISGUISED |
| s21 | scam | hinglish certificate | 65 | high | FEE_REQUESTED, PERSONAL_UPI, KNOWN_PATTERN, FEE_DISGUISED |
| s22 | scam | payment via link | 40 | medium | FEE_REQUESTED, FEE_DISGUISED |
| l01 | legit | standard offer | 0 | low |  |
| l02 | legit | explicit no fee | 0 | low | NO_WEBSITE |
| l03 | legit | stipend payment wording | 5 | low | NO_WEBSITE |
| l04 | legit | certificate on completion | 0 | low | NO_WEBSITE |
| l05 | legit | coding test invite | 0 | low | NO_WEBSITE |
| l06 | legit | startup founder gmail | 15 | low | FREE_EMAIL, NO_WEBSITE |
| l07 | legit | urgent confirm no fee | 5 | low | URGENCY, NO_WEBSITE |
| l08 | legit | official brand domain | 0 | low |  |
| l09 | legit | assignment round | 5 | low | URGENCY, NO_WEBSITE |
| l10 | legit | high stipend with interview | 0 | low | NO_WEBSITE |
| l11 | legit | carry college ID | 5 | low | NO_WEBSITE |
| l12 | legit | laptop provided | 0 | low | NO_WEBSITE |
| l13 | legit | hinglish genuine | 0 | low | NO_WEBSITE |
| l14 | legit | unpaid NGO no charges | 0 | low | NO_WEBSITE |
| l15 | legit | beware notice | 0 | low |  |
| l16 | legit | reimbursement for travel | 0 | low | URGENCY |
| l17 | legit | plain offer email | 0 | low | NO_WEBSITE |
| l18 | legit | campus TPO notice | 25 | low | IMPERSONATION, NO_WEBSITE |
