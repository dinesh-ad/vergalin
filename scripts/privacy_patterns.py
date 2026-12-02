"""The patterns that find private data in text: full dates, contact and identity numbers.

One copy for every check that reads them: what the data may say, what the built pages may show, and
check-birth-dates.py. The checks of the family's own data use this file too, byte for byte; each
copy's tests hold its sha256, so a change here must be made there in the same step. Each pattern
names a kind; callers report the kind and where, never the matched text.

A full date is a day, a month and a year, in figures or with the month's name: English, the English
months as Tamil writes them, or the Tamil calendar's. A name counts only beside a day and a year,
with a separator on each side, so a short one such as மே or ஆடி is never found inside another word.
"""

import re
from typing import Final

_MONTH = (
    r"(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?"
    r"|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\.?"
)
_DAY = r"(?:[12][0-9]|3[01]|0?[1-9])(?:st|nd|rd|th)?"
_TAMIL_MONTH = (
    "(?:ஜனவரி|பிப்ரவரி|மார்ச்|ஏப்ரல்|மே|ஜூன்|ஜூலை|ஆகஸ்ட்|செப்டம்பர்|அக்டோபர்|நவம்பர்|டிசம்பர்"
    "|தை|மாசி|பங்குனி|சித்திரை|வைகாசி|ஆனி|ஆடி|ஆவணி|புரட்டாசி|ஐப்பசி|கார்த்திகை|மார்கழி)"
)
_GAP = r"[\s,./-]+"
FULL_DATE: Final = re.compile(
    "|".join(
        (
            rf"\b{_DAY}(?:\s+of)?[\s,/-]+{_MONTH}[\s,/-]+\d{{4}}\b",  # day, month, year
            rf"\b{_MONTH}[\s,/-]+{_DAY},?[\s,/-]+\d{{4}}\b",  # month, day, year
            r"(?<!\d)\d{1,2}[./-]\d{1,2}[./-](?:\d{4}|\d{2})(?!\d)",  # all figures, the year last
            r"(?<!\d)\d{4}[./-]\d{1,2}[./-]\d{1,2}(?!\d)",  # all figures, the year first
            rf"(?<!\d)\d{{4}}{_GAP}{_MONTH}{_GAP}{_DAY}\b",  # year, month, day
            # A Tamil month, after the day, before it, or after the year.
            rf"(?<!\d)\d{{1,2}}{_GAP}{_TAMIL_MONTH}{_GAP}\d{{4}}(?!\d)",
            rf"(?<![\w\u0b80-\u0bff]){_TAMIL_MONTH}{_GAP}\d{{1,2}},?{_GAP}\d{{4}}(?!\d)",
            rf"(?<!\d)\d{{4}}{_GAP}{_TAMIL_MONTH}{_GAP}\d{{1,2}}(?!\d)",
        )
    ),
    re.IGNORECASE,
)
# By pattern, in every string and number. Digits next to the match make it another number.
PATTERNS: Final = (
    ("an email address", re.compile(r"[\w.%+-]+@[\w-]+(?:\.[\w-]+)*\.[a-z]{2,}", re.I)),
    (
        "a phone number",
        re.compile(
            r"\+\d[\d ().-]{6,}\d"  # international, any country
            r"|(?<!\d)[6-9]\d{4}[ -]?\d{5}(?!\d)"  # an Indian mobile number
            r"|(?<!\d)0\d{2,4}[ -]?\d{6,8}(?!\d)"  # an Indian landline with its area code
        ),
    ),
    ("a postal code", re.compile(r"(?<!\d)[1-9]\d{2} ?\d{3}(?!\d)")),
    ("an identity number", re.compile(r"(?<!\d)\d{4}[ -]?\d{4}[ -]?\d{4}(?!\d)")),
    ("a tax identity number", re.compile(r"(?<![a-z0-9])[a-z]{5}\d{4}[a-z](?![a-z0-9])", re.I)),
)
