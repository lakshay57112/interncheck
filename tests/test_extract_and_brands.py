from app.agents.intake import rule_facts
from app.agents.registry import decode_cin
from app.brands import find_brand_by_name, find_brand_claim, is_official, looks_like
from app.text_utils import extract_phones, extract_upi_ids, format_inr, registrable_domain


def test_upi_vs_email():
    text = "Pay to skillnest.hr@ybl or email skillnest.careers@gmail.com"
    assert extract_upi_ids(text) == ["skillnest.hr@ybl"]


def test_phones():
    assert extract_phones("WhatsApp: +91 98765 43210 or 9123456780") == ["9876543210", "9123456780"]


def test_registrable_domain():
    assert registrable_domain("https://careers.example.co.in/jobs") == "example.co.in"
    assert registrable_domain("www.infosys.com") == "infosys.com"


def test_inr_format():
    assert format_inr(100000) == "1,00,000"
    assert format_inr(2999) == "2,999"


def test_cin_decode():
    info = decode_cin("U72900KA2019PTC123456")
    assert info and info["year"] == 2019 and info["state"] == "KA" and info["type"] == "Private company"
    assert decode_cin("U72900ZZ2019PTC123456") is None  # unknown state code
    assert decode_cin("ABC123") is None


def test_brand_claims_ignore_products():
    assert find_brand_claim("Fill this Google Form to apply for our startup internship") is None
    brand, _ = find_brand_claim("Greetings from Infosys Limited! You are selected.")
    assert brand["name"] == "Infosys"


def test_lookalike_domains():
    infosys = find_brand_by_name("Infosys")
    assert is_official("infosys.com", infosys)
    assert looks_like("infosys-careers.co.in", infosys)
    assert looks_like("inf0sys.com", infosys)
    assert not looks_like("brightleaf.example", infosys)


def test_rule_facts_from_whatsapp_offer():
    facts = rule_facts(
        "You are selected at SkillNest Technologies. Pay a refundable kit fee of ₹2,999 to skillnest.hr@ybl. "
        "Email: skillnest.careers@gmail.com Website: www.skillnestcareers.example"
    )
    assert facts.company_name == "SkillNest Technologies"
    assert facts.fee_requested and facts.fee_amount_inr == 2999
    assert facts.upi_ids == ["skillnest.hr@ybl"]
    assert facts.website and "skillnestcareers.example" in facts.website
