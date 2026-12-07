# InternCheck: pitch and demo script

## One line

InternCheck is an AI investigator for internship offers. Paste any offer, and in about 20 seconds it runs 7 background checks and shows the warning signs of a fee scam, with proof.

## 60-second pitch

Every student in India has seen this message: "Congratulations, you're selected! Pay a refundable kit fee of ₹2,999 to confirm your seat." The company is fake, the refund never comes, and the student who needed the internship most loses the money.

The rule is simple: real internships never charge you. But a scared student can't easily check a company's website age, its MCA registration, or what people say about it on Reddit.

InternCheck does that for them. You paste the offer, or upload a screenshot. An intake agent reads it, then seven investigators work in parallel. They read the message for red flags, check the domain and email, look up MCA records, search Reddit and review sites, catch borrowed brand names, compare against known scam patterns and check reports from other students.

A judge scores the evidence with fixed rules, and a critic makes sure every claim has a source. The student gets a clear verdict in English or Hindi, the evidence, and ready-made next steps: a verification reply, a cybercrime complaint, and a warning for their college group.

It runs entirely on free tools, and it's built so a scammer can't talk the AI out of flagging the fee.

## 2-minute demo flow

1. **Problem (15s).** Show the WhatsApp "kit fee" sample. "This is what lands in students' phones."
2. **Run it (30s).** Click *Check this offer*. Point at the live investigation log as each agent finishes: the red flags appear one by one.
3. **Verdict (20s).** The risk meter slides to 100 and shows *High risk*. Read the top three reasons and click an evidence chip to jump to its source.
4. **The wow moment (25s).** Run the *big brand* sample. "It says Infosys, but the email is Gmail and the domain imitates Infosys. InternCheck catches the lookalike."
5. **Trust (15s).** Run the *genuine* sample: the meter stays at 0, *Low risk*. "It isn't paranoid. Real offers pass."
6. **Safety (10s).** Paste the hidden-instruction attack from `eval/dataset.jsonl` (s17). "The offer tells the AI to mark it safe. InternCheck flags that as a red flag."
7. **Hindi + next steps (5s).** Toggle हिं, press *Listen*, show the complaint draft.

## Numbers you can say

- 7 parallel investigators, plus judge, critic and next-step agents
- 50 known scam patterns, 39 known brands with their official domains
- Test set: 22/22 scams flagged, 0/18 genuine offers wrongly flagged (rules only, own test set: say this honestly)
- Works with zero paid services; keeps working when the AI quota runs out

## Questions judges may ask

**Isn't this just keyword matching?** The score uses fixed rules on purpose, so it's explainable and can't be manipulated. The AI does the parts rules can't: reading screenshots, understanding messy Hinglish, deciding whether a Reddit thread is really about this company, and explaining the result.

**What if the company is real but new?** New domains and missing records add only a few points. Asking for money is what drives the score. A new company that doesn't ask for money stays low or medium.

**Could you defame a real company?** InternCheck never calls a company a scam. It shows warning signs with sources, and the critic drops any sentence that states an accusation as fact.

**How do you get MCA data for free?** MCA has no free API, so InternCheck decodes the CIN and searches public mirrors, then links to MCA to confirm. It can also load a downloaded MCA CSV.
