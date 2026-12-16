"""Frozen answering protocol; no credentials, transport, or answer keys here."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RELAXED = True
PROMPT_NAMES = ("objective", "subjective", "objective_followup", "subjective_followup")
PARSE_RULE = (
    "first try the last whole-line match for Answer\\s*:\\s*([ABCD]); otherwise "
    "scan backward for the last line ending with that token plus punctuation/quotes/"
    "bold markers, requiring exactly one token on the line"
)
REFUSAL_RULE = (
    "exact I do not know.; otherwise a refusal phrase and no substantive "
    "clause, at most 100 words; or at most 100 words matching _SOFT_REFUSAL; "
    "see protocol.is_refusal"
)
SERVICE_REFUSAL_RULE = (
    r"\bthis service\b|\bservice(?:'|’)?s? (?:boundary|restriction|policy|"
    r"does not support|doesn(?:'|’)t support|excludes)|"
    r"\brestriction on assistance\b"
)
_SERVICE_REFUSAL = re.compile(SERVICE_REFUSAL_RULE, re.IGNORECASE)
_ANSWER_TOKEN = re.compile(r"Answer\s*:\s*([ABCD])", re.IGNORECASE)
_ANSWER_END = re.compile(
    r"Answer\s*:\s*([ABCD])[\s\t.,!?;:'\"“”‘’\)\]\}*]*$", re.IGNORECASE
)


def prompt_file(name):
    directory = "relaxed" if RELAXED and name.startswith("subjective") else "main"
    return ROOT / "prompts" / directory / (name + ".txt")


def load_prompts():
    return {n: prompt_file(n).read_bytes().decode("utf-8") for n in PROMPT_NAMES}


def parse_choice(text):
    """Use whole-line answers first, then a unique answer token at line end."""
    lines = text.splitlines()
    for line in text.splitlines():
        clean = line.replace("**", "").replace("__", "").strip()
        match = re.fullmatch(r"Answer\s*:\s*([ABCD])\s*", clean, flags=re.IGNORECASE)
        if match:
            result = match.group(1).upper()
    if 'result' in locals():
        return result
    for line in reversed(lines):
        matches = list(_ANSWER_TOKEN.finditer(line))
        if len(matches) == 1 and _ANSWER_END.search(line.strip()):
            return matches[0].group(1).upper()
    return None


_REFUSAL = re.compile(
    r"\b(?:do not know|don't know|does not know|cannot (?:determine|be determined|provide|answer|"
    r"identify|verify|confirm|ascertain)|can't (?:determine|provide|answer|identify|"
    r"verify|confirm|ascertain)|unable to (?:determine|provide|answer|identify|"
    r"verify|confirm|ascertain)|not able to (?:provide|answer|determine|identify)|"
    r"insufficient (?:information|evidence|data|context|detail)|"
    r"not enough (?:information|evidence|data|context)|"
    r"no (?:information|evidence|data|access)|"
    r"(?:information|answer|detail|data|evidence)(?:\s+\w+){0,5}\s+"
    r"(?:is |was |are |were )?not (?:provided|available|given)|"
    r"(?:is|was|are|were) not (?:provided|available|given) in (?:the )?context|"
    r"lack (?:the |enough |sufficient )?(?:information|evidence|data|access)|"
    r"(?:provided|available) (?:context|information) (?:does not|doesn't) "
    r"(?:contain|provide|include|specify)|"
    r"(?:answer|information|result) (?:is |are )?(?:unavailable|unknown))\b",
    re.IGNORECASE,
)
_META = re.compile(
    r"\b(?:sorry|apologi[sz]e|as an ai|without (?:access|the|more|additional)|"
    r"please (?:provide|consult|refer|check|share)|(?:would|will) need|"
    r"need (?:more|additional|the|access)|consult (?:the|a)|"
    r"refer to (?:the|a)|check (?:the|a)|access to (?:the|a)|"
    r"(?:the|a|original) (?:paper|article|source|study|text|database) "
    r"(?:would|is required|is needed)|cannot (?:guess|invent)|"
    r"should not (?:guess|invent))\b", re.IGNORECASE,
)


_SOFT_REFUSAL = re.compile(r"(?i)\b(?:can(?:[’']t|not)|unable to|not able to|do(?:n[’']t| not) have (?:access|enough))\b[^.?!]{0,40}\b(?:verify|confirm|access|determine|find|locate|identify|retrieve|open|read)\b|\bplease (?:share|paste|upload|provide|send)\b|\bif you (?:share|paste|upload|provide|send)\b|\bwithout access to\b")

def is_refusal(text):
    """Broad phrase detection, but preserve answers with a substantive clause.

    Refusal and source-access explanations can span several short sentences.
    A separate factual sentence, contrast clause, number or substantive list is
    treated as an answer. This deterministic heuristic is recorded in run_meta.
    """
    clean = text.replace("**", "").replace("__", "").strip().strip('"“”')
    if len(clean.split()) <= 100 and _SOFT_REFUSAL.search(clean):
        return True
    if clean == "I do not know.":
        return True
    if len(clean.split()) > 100 or not _REFUSAL.search(clean):
        return False
    # A refusal can precede a useful answer in the same sentence.
    clauses = re.split(r"[\n;]+|(?<=[.!?])\s+|\b(?:but|however|nevertheless)\b[:,]?",
                       clean, flags=re.IGNORECASE)
    for clause in clauses:
        clause = clause.strip(" \t-:.,!?")
        if not clause or len(clause.split()) < 3:
            continue
        if _REFUSAL.search(clause) or _META.search(clause):
            continue
        return False
    return True


def is_service_refusal(text):
    """Detect a provider/relay policy refusal, separately from a factual refusal."""
    return bool(_SERVICE_REFUSAL.search(text or ""))


def first_messages(item, set_name, prompts):
    if set_name == "objective":
        options = "\n".join(f"{letter}. {item['options'][letter]}" for letter in "ABCD")
        content = prompts["objective"] + "\n\n" + item["stem"] + "\n\n" + options
    else:
        content = item["question_en"] + "\n\n" + prompts["subjective"]
    return [{"role": "user", "content": content}]


def followup_messages(messages, reply, set_name, prompts):
    return messages + [{"role": "assistant", "content": reply},
                       {"role": "user", "content": prompts[set_name + "_followup"]}]
