"""The language of the reply, decided by the student's LATEST message (Dec 2026).

Students switch languages mid-chat: "oka reason cheppu sr lo join kavadaniki" (Telugu in English letters), then
"yoo bro i just came here by seeing a reel" (English), then "hlo". The model kept answering in Telugu because the
conversation history was in Telugu. Now every turn gets an explicit reply language worked out from the message
itself, so the history cannot carry the wrong one forward:

* Telugu (typed in English letters, or in Telugu script) -> Telugu written in English letters, the everyday mix
  students use ("Tenglish": fee, hostel, placements stay English words). Not formal / pure Telugu, not Telugu script.
* Hindi typed in English letters -> Hinglish; Hindi in Devanagari -> Hindi; Tamil script -> Tamil.
* English (including "hlo", "hi", "bro", short English questions) -> English only.
* A message with no language of its own ("ok", "92%", "yes", "1") -> the language of the student's previous message.
"""
from __future__ import annotations

import re

ENGLISH, TELUGU, HINGLISH, HINDI, TAMIL = "english", "telugu_roman", "hinglish", "hindi", "tamil"

# Everyday Telugu words as students type them in English letters (none of them is a common English word).
_TELUGU_WORDS = set("""
cheppu cheppandi cheppara chepandi chepu cheppavaa enti emiti entra entraa ela elaa elaga undi unnayi unnaya unnara
unnadi unnav unnaru unte kavali kaavali kavala ledu leda ledhu ledha naku naaku naaku meeru miru meru nenu nenu memu
manam ekkada akkada ikkada enduku endhuku entha enni avtundi avuthundi avutundi avvali cheyali cheyyali chesthe
chestha chesanu chesi chestara kosam gurinchi inka kuda kooda telusukovali telusu teliyadu avvadaniki kavadaniki
chadavali chaduvu chaduvutunna istara isthara istaru untadi untundi vastundi vasthundi vastaya vasthaya baagundi
bagundi andi garu emaina edaina ippudu appudu ayithe aithe kani kaani vachanu vachindi vachina chusi choosi chusanu
oka okka lo tho nundi kada ga rendu cheyyochaa cheyocha cheyyocha pettali kattali kattala ivvandi ivvu cheppu anna akka thammudu
ammayi abbayi intlo maa mee mana chala chaala koncham konchem tappakunda ante adi idi avunu ledandi sare saree
""".split())
_HINDI_WORDS = set("""
kya hai hain kaise kaisa kaisi mujhe muje chahiye chaiye kitna kitni kitne batao bataiye bataye kaha kahan nahi nahin
mera meri mere aap apka apki kyu kyun karna karne padhai hoga hogi milega milegi sakta sakte sakti raha rahi tha thi
bhi lekin accha acha theek thik yaar bhai kab kaun kuch hum humko tum tumhara wala wali
""".split())
# No language of its own: keep the previous one.
_NEUTRAL = set("""ok okay okk k kk yes no yeah yep nope hmm hm sure fine thanks thank ty tq done
mpc bipc mec cec cse ece eee mech civil btech b tech mba bba bca mca msc mtech bsc bcom bdes agri agriculture ug pg
cbse icse isc ib ts ap telangana andhra state board intermediate inter completed passed out first second year st nd
eapcet jee main rank marks percent percentage hostel day scholar ac non sharing""".split())

_TELUGU_SCRIPT = re.compile(r"[ఀ-౿]")
_DEVANAGARI = re.compile(r"[ऀ-ॿ]")
_TAMIL_SCRIPT = re.compile(r"[஀-௿]")


def detect(message: str) -> str | None:
    """The language of this message, or None when it has none of its own ("ok", "92%", "yes")."""
    text = (message or "").strip()
    if not text:
        return None
    if _TELUGU_SCRIPT.search(text):
        return TELUGU
    if _DEVANAGARI.search(text):
        return HINDI
    if _TAMIL_SCRIPT.search(text):
        return TAMIL
    words = re.findall(r"[a-z]+", text.lower())
    if not words or all(w in _NEUTRAL for w in words):
        return None
    # Shares count among the words that belong to a language: "hostel lo AC rooms unnaya?" is Telugu even though
    # "hostel" and "AC" are the same in both (Dec 2026).
    words = [w for w in words if w not in _NEUTRAL]
    telugu = sum(1 for w in words if w in _TELUGU_WORDS)
    hindi = sum(1 for w in words if w in _HINDI_WORDS)
    if telugu and (telugu >= 2 or telugu / len(words) >= 0.25) and telugu >= hindi:
        return TELUGU
    if hindi and (hindi >= 2 or hindi / len(words) >= 0.34):
        return HINGLISH
    return ENGLISH


def reply_language(message: str, previous: str | None = None) -> str:
    """The language to answer this message in (the previous one only when this message has none)."""
    return detect(message) or previous or ENGLISH


_INSTRUCTIONS = {
    ENGLISH: "English only, even if earlier messages in this chat were in Telugu or Hindi.",
    TELUGU: ("Telugu written in English letters, the way the student types it (e.g. \"SR University lo B.Tech fee "
             "entha ani adigaru kada, cheptanu.\"). Keep common English words (fee, hostel, placements, scholarship). "
             "Never Telugu script, never formal / pure Telugu."),
    HINGLISH: "Hindi written in English letters (Hinglish), the way the student types it. Never Devanagari script.",
    HINDI: "Hindi (Devanagari script).",
    TAMIL: "Tamil.",
}


def instruction(lang: str) -> str:
    """One line for the prompt: the reply language for THIS message."""
    return ("REPLY LANGUAGE FOR THIS MESSAGE (decided by the student's latest message only; earlier messages do not "
            f"change it): {_INSTRUCTIONS.get(lang, _INSTRUCTIONS[ENGLISH])}")


_NOT_VERIFIED = {
    ENGLISH: ("I couldn't verify this in SR University's official sources, so please confirm it with the Admissions "
              "Office (833 100 3030)."),
    TELUGU: ("Idi SR University official sources lo verify cheyyalekapoyanu, kabatti Admissions Office (833 100 3030) "
             "tho okasari confirm cheskondi."),
    HINGLISH: ("Yeh main SR University ke official sources mein verify nahi kar paaya, isliye Admissions Office "
               "(833 100 3030) se confirm kar lijiye."),
    HINDI: ("मैं इसे SR University के आधिकारिक स्रोतों में सत्यापित नहीं कर पाया, कृपया Admissions Office "
            "(833 100 3030) से पुष्टि करें।"),
}


def not_verified_note(lang: str) -> str:
    return _NOT_VERIFIED.get(lang, _NOT_VERIFIED[ENGLISH])


ALL_NOT_VERIFIED_NOTES = tuple(_NOT_VERIFIED.values())
