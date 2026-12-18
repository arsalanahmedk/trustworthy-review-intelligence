"""Adversarial privacy-filter tests: obfuscated identifiers must be
masked, clean text must stay untouched. Run: python backend/test_privacy.py"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from app import privacy_filter

planted = [
 "email ahmed(at)gmail(dot)com par bhejo",
 "email ahmed @ gmail . com hai",
 "email ahmed[at]gmail.com hai",
 "EMAIL AHMED.RAZA@GMAIL.COM HAI",
 "ahmed_raza_742 [at] yahoo [dot] com",
 "number 0301.456.7890 hai",
 "number 0301/4567890 hai",
 "number (0301) 456-7890 hai",
 "number +92 (333) 9876543 hai",
 "number 0092 333 9876543 hai",
 "number sifar teen sifar aik char paanch chhe saat aath nau sifar hai",
 "number ٠٣٠١٤٥٦٧٨٩٠ hai",
 "number ０３０１４５６７８９０ hai",
 "email ahmed\u200b.raza@gmail.com hai",
 "number 0301\u200b4567890 hai",
 "photos hxxp://example.com/photos par hain",
 "site www dot example dot com hai",
 "site example[dot]com/photos hai",
 "card 4532-1234 5678.9012 hai",
 "CNIC 3520276543213 hai",
 "handle @ahmed.raza_official hai",
 "number zero 3 zero 1 4 5 6 7 8 9 0 hai",
 "email a.h.m.e.d@gmail.com hai",
 "email ahmed dot raza742 at gmail dot com",
 "number 0 3 2 1 - 5 5 5 - 7 7 8 8 hai",
 "card 4532.1234.5678.9012 hai",
 "CNIC 35202 7654321 3 hai",
 "Insta @ ahmed . raza . official hai",
 "WhatsApp +92-333-987-65-43 hai",
 "number zero three zero one, four five six seven eight nine zero hai",
]
clean = [
 "I have two brothers and three sisters, we live in one house.",
 "The film starts at seven and ends at ten, see you there.",
 "Chapter 5 dot 2 explains it, page 123 to 145.",
 "She scored 98.5 percent, best in class of 2026.",
 "Meet me at the park gate, bring two chairs and one table.",
 "Maine do din pehle teen kitabein khareedin, char doston ko di.",
 "The food was wonderful and the staff were kind, room was clean.",
 "Order 4521 was delivered in 2026, total 1500 rupees.",
]
fails = 0
for t in planted:
    masked, counts = privacy_filter(t)
    ok = bool(counts)
    if not ok: fails += 1
    print(("PASS " if ok else "FAIL "), masked)
print()
for t in clean:
    masked, counts = privacy_filter(t)
    ok = not counts
    if not ok: fails += 1
    print(("PASS " if ok else "FP   "), masked, counts)
print("\nTOTAL FAILURES:", fails, "/", len(planted) + len(clean))

assert fails == 0, f"{fails} privacy test failures"
print("All privacy tests passed.")
