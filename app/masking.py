import re

EMAIL = re.compile(r"[\w.%+-]+@(?:[\w-]+\.)+[A-Za-z]{2,}")
PHONE = re.compile(r"(?<![\w.$])\+?\(?\d[\d\s().-]{7,}\d(?!\w)")
DATE = re.compile(r"\d{4}-\d\d-\d\d")
PUBLIC_ADDRESS = "help@larkline.example"  # the help pages tell customers to write to it


def mask(text: str) -> tuple[str, int, int]:
    """Replace emails and phone numbers. Returns the text, the emails masked and the phones masked."""
    emails = phones = 0

    def email(match: re.Match) -> str:
        nonlocal emails
        if match.group().lower() == PUBLIC_ADDRESS:
            return match.group()
        emails += 1
        return "[email]"

    def phone(match: re.Match) -> str:
        nonlocal phones
        found = match.group()
        digits = sum(c.isdigit() for c in found)
        if DATE.match(found) or not (8 if found[0] == "+" else 10) <= digits <= 15:
            return found
        phones += 1
        return "[phone]"

    return PHONE.sub(phone, EMAIL.sub(email, text)), emails, phones


def masked(data):
    """The same data without emails and phone numbers in any text, however deep."""
    if isinstance(data, str):
        return mask(data)[0]
    if isinstance(data, dict):
        return {masked(key): masked(value) for key, value in data.items()}
    if isinstance(data, list | tuple):
        return [masked(value) for value in data]
    return data
