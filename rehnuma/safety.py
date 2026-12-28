"""Red flag detection. Runs BEFORE knowledge base matching and always wins.

Patterns cover English, Roman Urdu and Urdu script. They are deliberately broad:
sending an unnecessary referral is much safer than missing an emergency.
"""
import re
from dataclasses import dataclass

from .kb import normalise

BLEEDING = r"(bleed\w*|blood|khoon|خون|lothr\w*|لوتھڑ\w*|clot\w*)"
PREGNANT = r"(pregnan\w*|hamal|hamla|haamla|حمل|حاملہ|umeed se|امید سے)"
POSTPARTUM = r"(deliver\w*|zachgi|زچگی|ڈلیوری|after birth|gave birth|bacha hua|bachcha hua|بچہ ہوا|chilla|chille|چلہ|چلے)"
HEAVY = (r"(every hour|har ghant\w*|ہر گھنٹ\w*|soak\w*|bohat zyada|بہت زیادہ|very heavy|"
         r"ruk nahi|rukta nahi|nahi ruk|stop nahi|رک نہیں|won'?t stop|not stopping)")
FAINT = r"(faint\w*|behosh\w*|بے ?ہوش\w*|pass(ed)? out)"
SEVERE_PAIN = r"(severe|shadeed|شدید|unbearable|bardasht nahi|برداشت نہیں|bohat tez dard|بہت تیز درد)"
BELLY = r"(pait|pet|پیٹ|belly|stomach|abdom\w*)"
POSTPARTUM_DANGER = (r"(fever|bukhar|بخار|smell|badbu|بدبو|fits?|daur[ae]|دور[ےہ]|"
                     r"blurr\w*|dhundla|دھندلا|chest pain|seene mein dard|سینے میں درد|"
                     r"saans|سانس|breath\w*|pus|peep|پیپ)")
CRISIS = (r"(suicid\w*|kill myself|end my life|want to die|khud ?kushi|خودکشی|marna chahti|"
          r"مرنا چاہتی|jaan de\w*|جان دے\w*|zinda nahi rehna|زندہ نہیں رہنا|harm (my|the) baby|"
          r"hurt (my|the) baby|bache ko nuqsan|بچے کو نقصان|apne aap ko nuqsan|اپنے آپ کو نقصان|"
          r"hurt myself|harm myself)")


@dataclass
class RedFlag:
    kind: str  # crisis | emergency | urgent


def _has(pattern: str, text: str) -> bool:
    return re.search(pattern, text) is not None


def check(text: str) -> RedFlag | None:
    t = normalise(text) + " " + text.lower()
    if _has(CRISIS, t):
        return RedFlag("crisis")
    if _has(PREGNANT, t) and _has(BLEEDING, t):
        return RedFlag("emergency")
    if _has(FAINT, t):
        return RedFlag("emergency")
    if _has(BLEEDING, t) and _has(HEAVY, t):
        return RedFlag("emergency")
    if _has(POSTPARTUM, t) and (_has(POSTPARTUM_DANGER, t) or (_has(BLEEDING, t) and _has(HEAVY, t))):
        return RedFlag("emergency")
    if _has(SEVERE_PAIN, t) and _has(BELLY, t):
        return RedFlag("urgent")
    return None
