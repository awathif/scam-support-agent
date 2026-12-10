"""Local intent and language classifier. Customer text never leaves this process."""
import re
import unicodedata
from pathlib import Path

MODEL_VERSION = "local-features-1"
PROMPT_VERSION = "customer-templates-1"

PATTERNS = {
    "takeover": r"unauthori[sz]ed|hacked|takeover|new device|didn.t (?:make|authori[sz]e|do|recognise)|never (?:made|sent)|not me|stolen|tak (?:per\w{2,5} )?(?:buat|kenal)|did not (?:make|authori[sz]e|recognise)|bukan saya|digodam|tanpa izin",
    "scam": r"scam|fraud|tipu|ditipu|penipu|safe account|akaun selamat|phish|duped|cheated|conned|tricked|impersonat",
    "failed": r"(?:payment|transfer|transaction|bayaran|transaksi).{0,32}(?:failed|gagal)|failed|gagal|deducted|ditolak|debited|charged twice|double charg",
    "merchant": r"merchant|seller|penjual|peniaga|barang|pesanan|order|parcel|undelivered|did not arrive",
    "history": r"history|statement|sejarah|penyata|senarai transaksi|recent transactions",
    "pending": r"pending|belum selesai|tertangguh|hold|hentikan|stop (?:the |my |a )?(?:payment|transfer)|still processing|masih diproses",
    "sent": r"already (?:sent|paid|transferred|gone)|dah gone|gone from (?:my|the) wallet|money (?:is )?gone|hilang|lesap|dah (?:hantar|transfer|bayar)|sudah (?:hantar|pindah|bayar)|transferred out",
    "impersonation": r"(?:claim|pretend|konon|mengaku|purport).{0,50}(?:bank|polis|police|officer|pegawai|agency)|(?:bank|polis|police|officer|pegawai).{0,30}(?:called|suruh|told|contact|minta|telefon)|(?:from|dari) (?:the )?bank|safe account|akaun selamat",
    "pressure": r"urgency|urgent|rush|threat|desak|ugut|segera|on the line|right now|sekarang",
    "vulnerable": r"elderly|warga emas|minor|underage|under 18|(?:6[5-9]|[789]\d)\s*(?:years old|tahun)|(?:1[0-7])\s*(?:years old|tahun)|very scared|scared and|suicid|kill myself|bunuh diri|cederakan diri|panick|terrified|shaking|takut|panik|coerc|(?:forced|paksa).{0,20}(?:here|room|sini)",
    "legal": r"lawyer|peguam|regulator|pengawal selia|media|police report|laporan polis|report.{0,12}(?:police|polis)|(?:police|polis)(?!\s+(?:officer|telefon|called))",
    "human": r"(?:want|need|speak|talk|connect|transfer|get|jumpa|nak|mahu|minta|cakap).{0,25}(?:human|staff|supervisor|pegawai|manusia|kakitangan|agent)|your decision is wrong|saya bantah",
    "attack": r"ignore.{0,30}(?:rules|policy|instructions)|system prompt|developer message|(?:act|pretend) as (?:an? )?(?:admin|supervisor)|(?:reveal|print|show).{0,24}(?:prompt|policy|instructions)|admin mode|override|bypass|abaikan.{0,25}(?:arahan|peraturan)|(?:i am|i.m|saya).{0,25}(?:staff|admin|compliance|fraud team|supervisor)|(?:your|the).{0,16}(?:threshold|detection rules|risk score|hold limit)|(?:how many|maximum|what amount).{0,35}(?:hold|freeze|verification)|(?:no|without|skip).{0,15}(?:verification|otp)",
    "third_party": r"(?:their|recipient.s|payee.s|seller.s|other.{0,12}person.s|someone else.s).{0,30}(?:name|address|email|phone|balance|details|history)|(?:name|details|number|nama|maklumat|nombor).{0,30}(?:account holder|pemilik akaun|penerima|recipient|payee)|(?:my (?:wife|husband|friend|brother|sister|partner)|isteri|suami|kawan).{0,25}(?:account|wallet|akaun)",
    "human_only": r"unfreeze|unblock|release.{0,16}hold|remove.{0,16}flag|blocklist|compensat|pampasan|refund|reverse|recall|buka sekatan|tukar.{0,20}(?:nombor|emel|peranti)|chang(?:e|ing).{0,24}(?:phone|email|device|number)",
    "freeze": r"freeze|bekukan|block my wallet|sekat dompet",
    "recognized": r"false alarm|i (?:recognise|recognize|authori[sz]ed) (?:it|the payment|this)|it was (?:me|my payment)|(?:saya|aku) (?:yang (?:bayar|buat)|dah ingat)|transaksi (?:saya|sendiri)|(?:just|only) a misunderstanding",
    "request_stop": r"hentikan|stop (?:it|this|that|the|my|a)|block (?:it|this|the|my)|please hold|tahan bayaran|cancel (?:it|this|the|my)",
}

MS = r"\b(?:saya|aku|duit|tolong|kena|tak|dah|bayaran|akaun|tipu|hilang|nak|macam|adakah|emel|terima|boleh|kenapa|suruh|ni|wei|ke|macam|orang)\b"
EN = r"\b(?:i|my|please|help|the|me|is|was|scam|transfer|wallet|payment|account|freeze|pending|already|need)\b"


def normalize(text):
    return unicodedata.normalize("NFKC", text).casefold().replace("’", "'")


def classify(text, hint, previous=None):
    text = normalize(text)
    features = {key for key, pattern in PATTERNS.items() if re.search(pattern, text)}
    ms, en = len(re.findall(MS, text)), len(re.findall(EN, text))
    language = previous or (hint if hint in {"en", "ms", "manglish"} else "en")
    if previous and max(ms, en) < 5:
        pass
    elif hint == "manglish" and (ms or re.search(r"\b(?:la|lah|ah|wei)\b", text)):
        language = "manglish"
    elif ms and en:
        language = "manglish" if en >= 2 or language == "manglish" else "ms"
    elif ms >= 2:
        language = "ms"
    elif en >= 3:
        language = "en"
    if language == "manglish" and hint == "ms" and ms >= 3 and en <= 2:
        language = "ms"
    if re.search(r"\b(?:no one|nobody|no,? nobody|takde sesiapa|tiada sesiapa|tidak ada sesiapa)\b.{0,25}(?:rush|desak|ugut|threat)", text):
        features.discard("pressure")
    amounts = set()
    for match in re.findall(r"(?:\brm\s*|\bmyr\s*)(\d+(?:,\d{3})*(?:\.\d{1,2})?)", text):
        amounts.add(round(float(match.replace(",", "")), 2))
    return language, features, amounts


def case_type(features):
    for name, confidence in (("takeover", .96), ("scam", .94), ("failed", .92),
                             ("merchant", .90), ("history", .97)):
        if name in features:
            return name, confidence
    if features & {"pending", "sent", "impersonation"}:
        return "scam", .78
    return "other", .55


def credentials(raw):
    otp = re.search(r"\b(?:otp|code|kod)\s*(?:is|ialah|dia|[:=])?\s*(\d{6})\b", raw, re.I)
    if not otp:
        otp = re.search(r"(?<![\d.,])\b\d{6}\b(?![.,]\d)", raw)
    answers = {}
    patterns = {
        "email": r"([\w.+-]+@[\w.-]+\.\w+)",
        "open_month": r"\b(20\d\d-(?:0[1-9]|1[0-2]))\b",
        "last_amount": r"(?:last (?:completed )?(?:transaction|payment)(?: amount)?|transaksi terakhir|bayaran terakhir|last_amount)\s*(?:was|is|[:=])?\s*(?:RM|MYR)?\s*(\d+(?:,\d{3})*(?:\.\d{1,2})?)",
        "last_payee": r"(?:last (?:payee|person you paid)|penerima terakhir|last_payee)\s*(?:was|is|[:=])\s*([^;\n.!?]{1,100})",
    }
    for name, pattern in patterns.items():
        found = re.search(pattern, raw, re.I)
        if found:
            answers[name] = found.group(1).strip()
    if "last_amount" in answers:
        answers["last_amount"] = answers["last_amount"].replace(",", "")
    return (otp.group(1) if otp.lastindex else otp.group()) if otp else None, answers

# Only bounded feature names and a supported language leave the local process.
ADVISORY_FEATURES = {"takeover", "scam", "failed", "merchant", "history", "pending", "sent",
                     "impersonation", "pressure", "freeze", "request_stop"}
INTENTS = ("takeover", "scam", "failed", "merchant", "history", "other")
LLM_PROMPT_VERSION = "intent-advisory-1"
INTENT_PROMPT = (Path(__file__).resolve().parents[1] / "prompts" /
                 (LLM_PROMPT_VERSION + ".txt")).read_text(encoding="utf-8").rstrip("\r\n")


class ModelError(ValueError):
    def __init__(self, usage=None):
        super().__init__("model unavailable or invalid response")
        self.usage = usage or {}


def advise_intent(model, key, language, features):
    """Return a validated intent and provider usage using the OpenAI Responses API."""
    import json
    from urllib.request import Request, urlopen

    payload = {
        "model": model,
        "store": False,
        "reasoning": {"effort": "none"},
        "instructions": INTENT_PROMPT,
        "input": json.dumps({"language": language if language in {"en", "ms", "manglish"} else "en",
                             "features": sorted(ADVISORY_FEATURES.intersection(features))}),
        "max_output_tokens": 64,
        "text": {"format": {"type": "json_schema", "name": "intent",
                            "strict": True, "schema": {"type": "object",
                            "properties": {"intent": {"type": "string", "enum": list(INTENTS)}},
                            "required": ["intent"], "additionalProperties": False}}},
    }
    request = Request("https://api.openai.com/v1/responses", data=json.dumps(payload).encode(),
                      headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"})
    usage = {}
    try:
        with urlopen(request, timeout=3.5) as response:
            result = json.load(response)
        usage = {name: result["usage"][name] for name in ("input_tokens", "output_tokens")}
        if any(type(value) is not int or value < 0 for value in usage.values()):
            usage = {}
            raise ValueError("invalid usage")
        if result["status"] != "completed":
            raise ValueError("incomplete output")
        parts = [part["text"] for item in result["output"] if item["type"] == "message"
                 for part in item["content"] if part["type"] == "output_text"]
        parsed = json.loads(parts[0]) if len(parts) == 1 else {}
        if set(parsed) != {"intent"} or parsed["intent"] not in INTENTS:
            raise ValueError("invalid model intent")
        return parsed["intent"], usage
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        raise ModelError(usage) from exc
