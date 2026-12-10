"""Adaptive Language Intelligence for SRU Buddy (docs/75-adaptive-language-intelligence.md).

registry   languages (BCP 47) and scripts (ISO 15924), with the measured support status
detect     language + script + confidence of a message (script and words; no model call)
requests   explicit requests: "Explain in English", "Telugu lo cheppu", "Telugu script lo", "from now on Hindi"
resolve    the reply language and script for this turn (priority order of spec section 6)
instruct   the prompt line for the reply model
normalize  English gloss of a multilingual question for retrieval and the code's English-word rules
quality    script / language / number checks on a finished reply
localize   code-written text and chips in the student's language (cached, number-checked)
"""
from . import detect, instruct, localize, normalize, quality, registry, requests, resolve  # noqa: F401
