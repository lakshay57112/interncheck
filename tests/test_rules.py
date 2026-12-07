import pytest

from app.agents.rules import detect_fee, detect_interview, detect_no_interview, detect_stipend, detect_urgency


@pytest.mark.parametrize("text,amount", [
    ("Pay a refundable training kit fee of ₹2,999 to confirm your seat.", 2999),
    ("A security deposit of INR 5,000 is mandatory and refundable.", 5000),
    ("Seat confirm karne ke liye ₹1499 registration fees jama karein.", 1499),
    ("Kindly make the payment of Rs 1,750 for onboarding.", 1750),
    ("Insurance premium of ₹1,800 must be paid to the HR coordinator.", 1800),
    ("Sirf certificate ke liye 499 rupaye lagenge.", 499),
    ("Please transfer ₹999 as registration amount to prism.pay@axl.", 999),
])
def test_fee_is_detected(text, amount):
    fee = detect_fee(text)
    assert fee.requested
    assert fee.amount == amount


@pytest.mark.parametrize("text", [
    "There is no registration fee or deposit of any kind.",
    "Brightleaf never charges candidates any fee, deposit or charge at any stage of hiring.",
    "We will pay you a stipend of ₹18,000 per month. Payment is made via bank transfer on the 5th.",
    "Selected candidates will receive a certificate on completion.",
    "Please carry your college ID card on your first day.",
    "Stipend of ₹15,000 per month is paid monthly.",
    "We will reimburse your travel expenses within 15 days.",
])
def test_no_fee_false_positive(text):
    assert not detect_fee(text).requested


def test_no_fee_statement_is_noticed():
    assert detect_fee("Internship ka stipend ₹12,000 hai. There is no fee for participation.").no_fee_stated


def test_stipend_not_counted_as_fee():
    fee = detect_fee("Stipend ₹25,000/month. Pay a kit fee of ₹2,999 today.")
    assert fee.amount == 2999
    assert detect_stipend("Stipend: ₹25,000/month") == 25000


def test_interview_signals():
    assert detect_no_interview("No interview required – you were selected directly.")
    assert detect_interview("Thank you for completing the technical interview last week.")
    assert not detect_interview("No interview required.")


def test_urgency():
    assert detect_urgency("Pay within 24 hours. Only 2 seats left!")
    assert not detect_urgency("Please join on 5 January.")
