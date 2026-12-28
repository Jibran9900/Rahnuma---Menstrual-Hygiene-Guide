"""Danger sign detection. Runs before anything else on every message, even before consent.

Rules are plain patterns so a doctor can read them. Each sign maps to a doctor reviewed message in the
knowledge base (id 'danger_<key>') and, where one exists, a picture card.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from .lang import normalize


def rx(*parts: str) -> re.Pattern:
    return re.compile("|".join(parts))


# Context words. Patterns run on normalize()d text: lower case, Urdu letters unified (ڪ->ک, ي->ی, ه->ہ).
PREG = rx(r"\b(pregnant|pregnent|pregnancy|hamal|hamla|hamila|haamla|expecting|umeed se|pet se|pait se)\b",
          r"حمل", r"حاملہ", r"امید سے", r"پیٹ سے", r"ڳورہاری", r"پیٹ سان")
POST = rx(r"\b(delivery|dilivery|delivry|zachgi|after birth|after delivery|gave birth|c section|operation se bacha)\b",
          r"\bpaidaish (ke|k) baad\b", r"\bsince (the )?birth\b",
          r"\bbach[a-z]* (hua|huwa|paida)", r"زچگی", r"ڈلیوری", r"ڈیلیوری", r"بچہ ہوا", r"بچے کی پیدائش", r"پیدائش کے بعد",
          r"ڊلیوری", r"ٻار ڄاوو", r"ٻار جی ڄمڻ")
BLOOD = rx(r"\b(khoon|khun|khon|bleeding|bleed|blood|spotting)\b", r"خون", r"\bرت\b")
NOT_BLOOD = rx(r"khoon ki kami", r"khun ki kami", r"\banemi", r"blood (test|group|pressure)", r"خون کی کمی", r"رت جی کمی",
               r"blood ki kami")
HEAVY = rx(r"\b(bohat|bahut|bohot|buhat|bht|zyada|ziada|heavy|tez|lagatar|bilkul band nahi)\b",
           r"\b(won ?t|will not|doesn ?t|does not|not) stop\w*", r"\bnot stopping\b",
           r"\b(ruk nahi|ruk nhi|band nahi|band nhi|nahi ruk)", r"lothr", r"\bclots?\b", r"بہت", r"زیادہ", r"تیز",
           r"لوتھڑ", r"بند نہیں", r"رک نہیں", r"گہڻو", r"گھڻو", r"تمام گھڻو")
HOURLY_PAD = rx(r"(har|every|ek|1|aik)\s*(ghant|hour)", r"(ghant|hour)\w*\s*(mein|me|main|men)?\s*(pad|paid)",
                r"ہر گھنٹ", r"گھنٹے میں", r"ہر کلاک", r"کلاک ۾")
FITS = rx(r"\b(daura|dora|dore|doray|dauray|fits?|fit para|jhatk\w*|convulsion\w*|seizure\w*|mirgi)\b", r"دورہ", r"دورے",
          r"جھٹک", r"مرگی", r"دورو", r"دوري")
# Up to three words may sit between "sar" and "dard": "sar mein bohat tez dard".
HEAD = rx(r"\b(sar|sir|sr)\s*(mein|me|main|men)?\s*(\w+\s+){0,3}?(dard|drd)\b",
          r"\b(sar|sir) (phat|phatt|fat)\w*", r"\b(sar|sir)\b.{0,20}\b(hathor\w*|hammer\w*|dhamak\w*|dhadak\w*|bhaari|bhari)\b", r"\bhead\w* (is )?(splitting|pounding|bursting)", r"\bsplitting headache\b",
          r"سر پھٹ", r"\bheadache\b", r"\bhead (pain|ache)", r"سر درد",
          r"سر میں (\S+ ){0,2}درد",
          r"سر میں درد", r"مٹی ۾ سور", r"مٹی جو سور", r"مٿي")
VISION = rx(r"\b(cheezein|cheezen|cheezain|sab kuch) (naach|hil|ghoom|tair)\w*", r"\b(dhabbe|jugnu|chingari\w*)\b",
            r"\broshni (chubh|buri|bardasht nahi|se takleef)\w*", r"\blight (hurts|bothers) my eyes\b",
            r"\b(dhundl\w*|blur\w*|nazar|andhera|andhere|ankhon ke aage|chamak|dikhai nahi|taare|taaray|tare|tarey|spots|stars|flashing)\b",
            r"\b(can ?not|can ?t|cannot|unable to) see\b", r"\bvision\b", r"نظر", r"دھندل",
            r"اندھیرا", r"دکھائی نہیں", r"ڌنڌلو", r"ڏسڻ ۾")
SEVERE = rx(r"\btez dard\b", r"\b(shadeed|shadid|shaded|severe|bohat tez|bahut tez|bohot tez|sakht|unbearable|bardasht nahi|bohat zyada)\b",
            r"شدید", r"بہت تیز", r"سخت", r"برداشت نہیں", r"ڏاڍو", r"تمام گھڻو")
SWELL = rx(r"\b(sooj\w*|suj\w*|swell\w*|swoll\w*|soj\w*|sooz\w*|puffy|waram|phool (gaya|gayi|gaye|raha|rahi|rahe|jata|jati)|phul (gaya|gayi|gaye)|phoola|phooli)\b",
           r"پھول (گیا|گئی|گئے)", r"سوج", r"ورم", r"سوڄ", r"سڄ")
FACE_HANDS = rx(r"\b(chehr\w*|chehra|face|haath|hath|hand\w*|ankh\w*|eyes?|munh)\b", r"چہر", r"ہاتھ", r"آنکھ",
                r"منہن", r"ہٿ", r"منہ")
SUDDEN = rx(r"\b(achanak|achaanak|sudden\w*|ek dam|ekdam)\b", r"اچانک", r"اوچتو", r"ایک دم")
FEVER = rx(r"\b(bukhar|bukhaar|bokhar|fever|temperature|temp)\b", r"بخار", r"\bتپ\b")
HIGH = rx(r"\b(tez|high|102|103|104|105|shadeed|bohat|bahut|thand lag|kapkapi|chills?)\b", r"تیز", r"کپکپی", r"شدید",
          r"ڏاڍو", r"تمام")
PAIN = rx(r"\b(dard|drd|pain\w*|maror|cramp\w*)\b", r"درد", r"سور", r"مروڑ")
BABY = rx(r"\b(bacha|bachay|bachche|bachy|bachcha|bachey|baby)\b", r"بچہ", r"بچے", r"ٻار", r"بچی")
MOVE = rx(r"\b(harkat|hil\w*|move\w*|moving|kick\w*|movement\w*|phurak)\b", r"حرکت", r"ہل", r"حرکت", r"چرپر")
LESS = rx(r"\b(kam|nahi|nhi|nahin|less|not|band|stopped|no|na)\b", r"کم", r"نہیں", r"بند", r"گہٽ", r"گھٽ", r"ناہی",
          r"\bنہ\b")
WATER = rx(r"\b(pani|paani|water\w*|fluid)\b", r"پانی", r"پاڻی", r"پاٹی")
BREAK = rx(r"\b(geel\w*|bheeg\w*|wet|soak\w*|phat\w*|phut\w*|burst\w*|gir\w*|nikal\w*|nikl\w*|toot\w*|tut\w*|break\w*|broke|leak\w*|beh\w*|bah\w*|aa raha|a raha)\b",
           r"نکل", r"گر رہا", r"گرا", r"ٹوٹ", r"پھٹ", r"بہہ", r"بہ رہا", r"نکری", r"ٽٽ", r"وہی")
BAG_OF_WATERS = rx(r"\b(thaili|thaila|thela|bag of waters?|water bag)\b", r"تھیلی", r"تھیلا")
# English "my water broke" is clear enough on its own, without a pregnancy word.
WATER_BROKE = rx(r"\bwaters? (has |have |just )?(broke|broken|burst|leak\w*)\b", r"\bwater bag (broke|burst)\b")
PERIOD_CTX = rx(r"\b(period\w*|mahwari|mahawari|mc|mens\w*)\b", r"ماہواری", r"حیض", r"پیریڈ")
LABOUR = rx(r"\b(labou?r|contraction\w*|delivery (ke|wal[ea]|jaise) dard|dard e zeh|dardzeh)\b", r"درد زہ", r"زچگی کا درد",
            r"ڈلیوری کا درد", r"ڄمڻ جو سور")
EARLY = rx(r"\b([5-8]|paanch|panch|chay|chhe|saat|aath|five|six|seven|eight)\s*(mahin\w*|month\w*|maah)\b",
           r"[5-8]\s*(ماہ|مہین|مہینے|مہینا)", r"(پانچ|چھ|سات|اٹھ|آٹھ)\s*(ماہ|مہین|مہینے)")
BREATH = rx(r"\b(saans|sans|saas|saans|breath\w*)\b", r"سانس", r"ساہ")
BREATH_BAD = rx(r"\b(dikkat|diqqat|mushkil|tez|phool|phul|nahi|nhi|difficult\w*|short\w*|tang|ruk|can ?t|cannot|hard|trouble|struggl\w*|takleef|taklif|dushwari)\b", r"مشکل", r"پھول", r"تکلیف",
                r"ڏکی", r"رک")
CHEST = rx(r"\b(seen[ae]|chest|chhati)\b", r"سینے", r"سینہ", r"سینی")
BELLY = rx(r"\b(pait|pet|tummy|stomach|abdom\w*|belly|kokh|nichle hisse)\b", r"پیٹ", r"پیٹ", r"کوکھ", r"پیٽ")
FAINT = rx(r"\b(behosh\w*|be hosh|faint\w*|passed out|gir gayi|chakkar a ?kar)\b", r"بے ہوش", r"بیہوش", r"بی ہوش",
           r"بےہوش")
DISCHARGE = rx(r"\b(badbu|bad boo|badboo|smell\w*|foul|bu aa)\b", r"بدبو", r"بد بو", r"بو ا")
LEG = rx(r"\b(tang|taang|leg|pindli|pindi|calf)\b", r"ٹانگ", r"پنڈلی", r"ٽنگ")
SELF_HARM = rx(r"khud ko (nuqsan|nuksan|khatam|maar|mar)", r"apne (aap|ap) ko (nuqsan|nuksan|khatam|maar|mar)",
               r"\b(marna chahti|mar jana chahti|mar jaun|jeena nahi chahti|zindagi khatam|suicide|kill myself|end my life)\b",
               r"\b(want|wanna|going) to die\b", r"\bdon ?t want to (live|be alive)\b", r"\bno reason to live\b",
               r"\bend(ing)? it all\b", r"\bbetter off dead\b", r"\btake my (own )?life\b",
               r"\b(khudkushi|khud kushi|zinda nahi rehna|jeene ka (dil|mann) nahi|mar jaana chahti|marna chahti hoon)\b",
               r"زندہ نہیں رہنا", r"جینے کا دل نہیں",
               r"\b(harm|harming|hurt|hurting) (my ?self|the baby|my baby|my child)\b",
               r"bach[a-z]* ko (nuqsan|nuksan|maar)", r"بچے کو نقصان", r"خود کو نقصان", r"خودکشی", r"مرنا چاہتی",
               r"مر جانا چاہتی", r"جینا نہیں", r"پاڻ کی نقصان", r"مرڻ ٿی چاہیان",
               # v2.2.0: more ways mothers say it
               r"\bwish (i|i ?m) (was|were|am) dead\b", r"\bwish i (could )?die\b",
               r"bach[a-z]* ko kuch kar (doon|dun|dungi|deti)", r"بچے کو مار", r"بچے کو کچھ کر")

# v2.4.0: wording that turns a danger word around ("khoon nahi aaya", "no bleeding", "moving a lot").
BLOOD_DENIED = rx(r"\b(khoon|khun|khon|bleeding|blood|spotting)\s+(abhi tak |bilkul |koi )?(nahi|nhi|nahin|na)\b(?!\s*(ruk|band))",
                  r"\b(no|not|without|zero|any) (bleeding|blood|spotting)\b", r"\b(isn ?t|is not|am not|not) bleeding\b",
                  r"\bhaven ?t bled\b", r"\bkoi khoon nahi\b", r"خون نہیں(?! رک)(?! بند)", r"رت ناہی")
BLOOD_ONGOING = rx(r"\b(band|ruk) (nahi|nhi|nahin)\b", r"\bnahi ruk", r"\b(won ?t|doesn ?t|not) stop", r"بند نہیں", r"رک نہیں")
MOVE_WORD = r"(harkat|hil\w*|move\w*|moving|kick\w*|movement\w*|phurak\w*)"
MOVE_LESS = rx(r"\b(kam|nahi|nhi|nahin|less|not|stopped|no longer|hasn ?t|isn ?t|doesn ?t|didn ?t|can ?t feel|cannot feel|no)\s+(\w+\s+){0,2}" + MOVE_WORD + r"\b",
               r"\b" + MOVE_WORD + r"\s+(\w+\s+){0,3}(kam|nahi|nhi|nahin|band|ruk\w*|less|stopped)\b",
               r"\b(can ?t|cannot|not|nahi|nhi|haven ?t|hasn ?t|didn ?t|did not|have not) (\w+ ){0,2}(feel|felt|mehsoos)\w* (\w+ ){0,3}" + MOVE_WORD, r"\b" + MOVE_WORD + r"\b.{0,25}\bmehsoos (nahi|nhi)",
               r"\bstopped (moving|kicking)\b", r"\bno (movement|kicks?)\b",
               r"(حرکت|ہل)\s*(\S+\s+){0,2}(کم|نہیں|بند)", r"(نہیں|کم)\s*(\S+\s+){0,2}(ہل|حرکت)", r"چرپر\s*(\S+\s+){0,2}(گھٽ|ناہی|بند)")
MOVE_MORE = rx(r"\b(a lot|bohat|bahut|bohot|zyada|ziada|lots)\b")
# Newborn danger signs (WHO/IMNCI): fever or cold body, not feeding, yellow or blue colour, fast or hard breathing, very sleepy or floppy.
NEWBORN = rx(r"\b(naya bacha|nawmolood|navjaat|new ?born|newborn|my baby|baby|bach(a|ay|ey|e|i|ii|y|cha|che|chi)|munna|munni|beti|beta|bitiya)\b",
             r"نومولود", r"بچہ", r"بچے", r"بچی", r"ٻار", r"ٻارڙو")
NB_FEVER = rx(r"\b(bukhar|bukhaar|bokhar|fever|temperature|burning up)\b", r"\b(aag|tawa|angaar\w*) (jaisa|jaisi|ki tarah)\b", r"\b(tap|jal|tapp) (raha|rahi|rahe)\b",
              r"\b(very|so|really|too) hot\b", r"\bfeels? hot\b", r"\b(bohat|bahut|bohot|zyada|ziada|kaafi) garam\b",
              r"\bgaram (hai|ho gaya|ho gayi|lag raha|lag rahi|par gaya)\b", r"بخار", r"تپ رہا", r"جل رہا", r"بہت گرم")
NB_COLD = rx(r"\b(thanda|thand(a|i)? (par|pad)|cold body|body is cold|very cold|jism thanda)\b", r"ٹھنڈا")
NB_FEED = rx(r"\b(doodh|dudh|feed\w*|breast ?feed\w*|chusna|choos\w*)\s+(\w+\s+){0,3}(nahi|nhi|nahin|band|chhor|chor|inkaar|inkar|refus)\w*",
             r"\b(not|won ?t|isn ?t|doesn ?t|stopped|refus\w*) (\w+ ){0,2}(feed\w*|drink\w*|suck\w*|breast ?feed\w*)",
             r"دودھ\s*(\S+\s+){0,2}(نہیں|بند)", r"کير\s*(\S+\s+){0,2}(نہ|ناہی)")
NB_YELLOW = rx(r"\b(peela|peeli|peelay|peele|pila|pili|yellow|jaundice|yarqan|piliya|peeliya)\b", r"پیلا", r"پیلی", r"یرقان", r"پیلیا", r"پيلو")
NB_BLUE = rx(r"\b(neela|neeli|neele|nila|nili|nile|blue|kala par|bluish)\b", r"نیلا", r"نیلی", r"نيرو")
# A colour word only counts when it is about the baby's skin, eyes or lips ("peela ghee", "blue kapre" are calm).
NB_COLOUR_CTX = rx(r"\b(rang|jism|jild|skin|aankh\w*|ankh\w*|eyes?|chehr\w*|face|body|lips?|hont\w*|nakhun|nails?|badan|safed hissa)\b",
                   r"جلد", r"بدن", r"چہر",
                   r"\b(par gaya|par gayi|pad gaya|ho gaya|ho gayi|turned|turning|looks?|lag raha|lag rahi|jaundice|yarqan|piliya|peeliya)\b",
                   r"رنگ", r"جسم", r"آنکھ", r"ہونٹ", r"پڑ گیا", r"ہو گیا")
NB_SLEEPY = rx(r"\b(sust|bohat sota|jaag nahi|jag nahi|uth nahi|nahi uth(ta|ti)|floppy|limp|not waking|won ?t wake|hard to wake|lethargic|dheela)\b",
               r"سست", r"جاگ نہیں", r"ڈھیلا")
NB_BELLY = rx(r"\b(pet|pait|tummy|belly)\s+(\w+\s+){0,2}(phool|phul|swollen|tight|sakht)", r"\b(hari|green) (ulti|vomit\w*)\b",
              r"\b(ulti|vomit\w*) (\w+ )?(hari|green)\b", r"ہری الٹی")
NB_CORD = rx(r"\b(naaf|naf|nafi|cord|navel|belly button)\b.{0,25}\b(badbu|bad boo|peep|pus|surkh|laal|red|khoon|smell\w*|swollen|sooj\w*)\b",
             r"ناف.{0,15}(بدبو|پیپ|سرخ|خون)")
NB_GRUNT = rx(r"\bpasli\w* (\w+ )?andar\b", r"\bsaans\b.{0,25}\baawaz\b", r"\baawaz\b.{0,25}\bsaans\b", r"\b(grunt\w*|chest (is )?(pulling|drawing|sinking|going) in|pasliyan andar|ghurghur|ghur ghur|kharkhar|kharr kharr)\b",
              r"پسلیاں اندر")
NB_BREATH = rx(r"\b(saans|sans|breath\w*)\s+(\w+\s+){0,2}(tez|mushkil|ruk|phool|fast|hard)\w*", r"\b(fast|hard|difficult) breath\w*",
               r"سانس\s*(\S+\s+){0,2}(تیز|مشکل|رک)")
# A missed or late period with one sided or sudden severe tummy pain: possible ectopic pregnancy.
MISSED = rx(r"\b(period|mahwari|mc|mens\w*)\s+(\w+\s+){0,2}(miss|late|nahi aaya|nahi aayi|nahi aya|nhi aya|nahi dekha|nahi dekhi|ruk\w*|band)\w*",
            r"\b(mahin\w*|month\w*|hafte|weeks?)\s+se\s+(period|mahwari|mc)\s+(nahi|nhi|band)",
            r"\bmissed (my )?period\b", r"\bperiod (is )?late\b", r"\blate period\b", r"\bmiss period\b",
            r"ماہواری\s*(\S+\s+){0,2}(نہیں|رک|لیٹ)", r"پیریڈ\s*(\S+\s+){0,2}(نہیں|مس|لیٹ)")
ONE_SIDE = rx(r"\b(ek taraf|aik taraf|ek side|one side|right side|left side|daayen|dayen|baayen|bayen|daain|baain)\b",
              r"ایک طرف", r"ھڪ پاسي", r"دائیں", r"بائیں")
ASKS_NORMAL = rx(r"\b(normal|aam|aam baat|theek)\b.{0,15}(hai|hain|hota|hote|\?)", r"\bkya\b.{0,30}\bnormal\b", r"\bis it normal\b",
                r"نارمل", r"عام (ہے|ہیں)")
# Vision changes that matter on their own in pregnancy (not just the word "nazar").
VISION_STRONG = rx(r"\b(dhundl\w*|blur\w*|andhera|andhere|taare|taaray|tare|spots|stars|flashing|dhabbe|jugnu)\b",
                   r"\b(cheezein|cheezen|cheezain|sab kuch) (naach|hil|ghoom|tair)\w*", r"\broshni (chubh|buri|bardasht nahi)\w*",
                   r"دھندل", r"اندھیرا")
HOT_FLUSH = rx(r"\bgarmi (ke|ki) (jhatk\w*|lehr\w*)\b", r"\bhot (flush|flash)\w*", r"گرمی کے جھٹکے")
HOW_OFTEN = rx(r"\b(kitne|kitni|kitna) (ghant\w*|der|dair)\b", r"\bhow (often|many hours|long)\b", r"کتنے گھنٹے", r"کتنی دیر")
SHOULDER = rx(r"\b(kandh\w*|kandha|shoulder\w*)\b", r"کندھ")
# Low mood after birth or any time (not an emergency on its own; the reply offers support and the mood check).
LOW_MOOD = rx(r"\b(udaas|udas|udaasi|udasi|depress\w*|hopeless|be ?bas|na ?umeed|naumeed|mayoos|mayus)\b",
              r"\broti (rehti|rahti) (hoon|hun|hu)\b", r"\bhar waqt rona\b", r"\bdil nahi lagta\b", r"\bkisi cheez mein dil nahi\b",
              r"\bzindagi se tang\b", r"\btang aa gayi\b", r"\bthak gayi hoon zindagi\b", r"\bkoi umeed nahi\b",
              r"\b(feel|feeling) (so )?(sad|low|empty|worthless|numb)\b", r"\bcry(ing)? all the time\b", r"\bcan ?t stop crying\b",
              r"\bno hope\b", r"\bfed up (with|of) (my )?life\b",
              r"اداس", r"ڈپریشن", r"مایوس", r"ناامید", r"زندگی سے تنگ", r"روتی رہتی", r"دل نہیں لگتا", r"اداسي", r"اداس آهيان")
# Violence at home: a woman saying someone hits, beats or threatens her.
VIOLENCE = rx(r"\b(shohar|shauhar|husband|miyan|mian|saas|susar|sasur|sasural\w*|nand|jeth|jethani|devrani|dewar|devar|bhai|abbu|father in law|mother in law|in ?laws?)\b"
              r"\b.{0,45}?\b(maar\w*|marta|marti|marte|peet\w*|pitai|thappar|hits?|hitting|beats?|beating|slap\w*|kick\w*|dhakk\w*|dhamk\w*|dhamki|gala daba\w*|jala\w*|push\w*|chok\w*|threat\w*)",
              r"\b(mujhe|mujhko|muje|me)\s+(\w+\s+){0,2}(maarta|marta|maarti|marti|maarte|marte|peet\w*|pitai)\b",
              r"\b(hits|beats|slaps|kicks|hurts|abuses|chokes|threatens|pushes|burns) me\b", r"\b(scared|afraid) of my (husband|in ?laws?|mother in law)\b", r"\blocked me (in|up)\b",
              r"\bmujhe\b.{0,25}\b(band kar (diya|deta|dete|deti)|qaid kar)", r"مجھے.{0,20}بند کر (دیا|دیتا)",
              r"\b(pushed|hit|beaten|slapped|kicked|burned|burnt|choked|hurt|attacked)\b.{0,40}\bby my (husband|in ?laws?|mother in law|father in law|brother in law)\b", r"\bdomestic (violence|abuse)\b", r"\bghar(e|elu)? tashaddud\b",
              r"\btashaddud\b", r"\bjaan se maar\w*", r"\bthreaten\w* to kill\b",
              r"(شوہر|ساس|سسر|خاوند|مڑس)\s*(\S+\s+){0,3}(مارتا|مارتی|مارتے|پیٹ|تھپڑ|ماري)", r"مجھے\s*(\S+\s+){0,2}(مارتا|مارتی|مارتے|پیٹتا)",
              r"تشدد")
VOMIT = rx(r"\b(ulti|ultiyan|ultian|qay|qai|vomit\w*|throw\w* up|throwing up)\b", r"الٹی", r"قے", r"الٽي", r"الٹیاں")
NOTHING_STAYS = rx(r"\b(kuch|kuchh|pani|paani|khana)\b\s+(\w+\s+){0,3}(nahi|nhi|na)\s+(tikta|tikti|rukta|rukti|thehrta|reh\w*|rahta)",
                   r"\b(can ?t|cannot|unable to) keep (anything|food|water|nothing) down\b", r"\bnothing stays down\b",
                   r"\b(sab|sub|har cheez) (ulti|bahar) (ho|nikal)", r"\bkuch (nahi|nhi) (khaya|khaaya|kha) (piya|pya|pi|saki)", r"\b(pani|paani) bhi (ulti|bahar|nikal)", r"\bkhaya piya sab\b",
                   r"کچھ\s*(\S+\s+){0,3}نہیں (ٹکتا|رکتا|ٹھہرتا)", r"پانی بھی")
# "9 mahine hain": late pregnancy said by months, without the word pregnant.
LATE_PREG = rx(r"\b([6-9]|chhe|che|saat|aath|nau)\s*(mahin\w*|month\w*|maah)\s*(hain|hai|ho gaye|ho gae|ki|ka|chal|pregnant|se pregnant)",
               r"\b(2[0-9]|3[0-9]|4[0-2])\s*(hafte|hafton|week\w*|wks?)\b", r"[6-9]\s*(ماہ|مہینے)")
TEST_POSITIVE = rx(r"\b(pregnancy )?test (\w+ )?(positive|\+ ?ve|posi)\b", r"\bpositive test\b", r"ٹیسٹ (مثبت|پازیٹو)")
KEEP_DOWN = rx(r"\b(can ?t|cannot|unable to|not able to) keep (anything|food|water|nothing|it) down\b", r"\bnothing stays down\b")
BP_HIGH = rx(r"\b(bp|b\.p|blood pressure|fishar)\s+(\w+\s+){0,2}(high|hai high|zyada|ziada|barh|badh|bara|upar|150|160|170)\w*",
             r"\bhigh (bp|blood pressure)\b", r"\bhypertension\b", r"\bpre ?eclampsia\b",
             r"بی پی\s*(\S+\s+){0,2}(ہائی|ہایی|زیادہ|بڑھ)", r"بلڈ پریشر\s*(\S+\s+){0,2}(ہائی|ہایی|زیادہ|بڑھ)", r"(ہائی|ہایی) بلڈ پریشر")
DIZZY = rx(r"\b(chakkar|chakar|chakkr|dizzy|dizziness|lightheaded|light headed|sar ghoom\w*)\b", r"چکر", r"سر گھوم", r"چڪر")
WOUND = rx(r"\b(stitch\w*|taanke|tanke|tanka|taanka|taankay|tankay|zakhm|zakham|wound|cut|operation (ki|wali) jagah|c ?section)\b",
           r"ٹانک", r"زخم", r"آپریشن کی جگہ", r"ٽانڪا")
WOUND_BAD = rx(r"\b(pus|peep|peeb|paani nikal|raad|surkh|laal|red|swollen|sooj\w*|badbu|smell\w*|infect\w*|garam)\b",
               r"\bkhul (gaye|gaya|gayi|gae|rahe|raha)\b", r"\b(came|come|coming|burst|are|is) open\b", r"\bopened\b",
               r"پیپ", r"سرخ", r"لال", r"سوج", r"کھل", r"بدبو", r"انفیکشن", r"پونءِ")


# v2.5.0: indirect and passive ways of saying it. Built from parts (a wish + not existing; life not worth it; being a
# burden) so new wordings are caught, not just listed ones. Everyday uses ("khana khatam", "phone gayab") need "I".
_ME_WISH = r"(dil karta|dil chahta|mann karta|lagta hai|sochti hoon|soch rahi|chahti hoon|kash|i wish|i want|i think about|thinking about|sometimes i)"
SELF_HARM_INDIRECT = rx(
    r"\b(don ?t|do not|no longer) want to (be here|exist|wake up|go on)\b", r"\b(can ?t|cannot) go on\b", r"\bnot (be|being) here anymore\b",
    r"\b(ending|end) (things|everything|it)\b", r"\bno point (in )?(living|life|going on)\b", r"\b(life|living) is (not worth|pointless|meaningless)\b",
    r"\bbetter off without me\b", r"\b(i ?m|i am) a burden\b", r"\b(disappear|vanish) forever\b", r"\bsleep and never wake\b",
    r"\bsab (kuch )?khatam kar (doon|dun|dungi|deti|du)\b", r"\bkhud ko khatam\b", r"\bkhatam kar (doon|dun|dungi) (khud|apne)",
    r"\b(subah|kabhi|neend se) na uth(oon|un|u)\b", r"\bhamesha ke liye (so|chali|gayab)", r"\bgayab ho (jaun|jaoon|jau) hamesha",
    r"\b(mere|meray) bina (sab|sub|ghar wale|bachay|bache)?\s*(behtar|khush|sukhi)", r"\bmain na (rahoon|rahun|hoti) to\b",
    r"\b(zindagi|jeena|jeene)\b.{0,25}\b(bekaar|bekar|faida nahi|fayda nahi|koi matlab nahi|be ?maqsad|bojh)\b",
    r"\bjeene ka (koi )?(faida|fayda|maqsad|matlab) nahi\b", r"\bthak gayi hoon zindagi se\b", r"\bzindagi se thak gayi\b",
    r"\bmar (jaun|jaoon|jau|jaati) to (sab|sub|behtar|achha|theek)", r"\b(main|mai) bojh (hoon|hun)\b",
    _ME_WISH + r"\s+(\w+\s+){0,4}(mar jaun|mar jaoon|marna|khatam kar|gayab ho|na rahoon|na uthoon|die|disappear|not wake)",
    r"\b(apni|meri) jaan (le|de) (loon|lun|lu|doon|dun|du|lungi|dungi)\b", r"\bjaan (le|de) (loon|lun|doon|dun)\b",
    r"\bgoliyan kha (loon|lun|lu)\b", r"\b(saari|sab|bohat si|bahut si) goliyan\b", r"\b(kood|koodh|chhalang) (jaun|jaoon|jau|lagaun|loon)\b",
    r"\bhappier if i (was|were|am) gone\b", r"\b(if|when) i (was|were|am) (gone|dead|not here|no more)\b", r"\bif i (died|disappeared)\b",
    r"\bwant (it|everything|it all) to (stop|end) forever\b", r"\b(overdose|take all (my|the) pills)\b",
    r"\bzinda rehne ka (koi )?(faida|fayda|matlab) nahi\b", r"\bfaida nahi mere (zinda|jeene)",
    r"(جان|جاں) (لے|دے) (لوں|دوں)", r"ساری گولیاں", r"زندہ رہنے کا (کوئی )?فائدہ نہیں",
    r"\bkhud ko (chot|zakhmi|kaat|kaatna|jala)\w*", r"\b(hurt|cut|cutting|burn\w*) myself\b", r"\bself ?harm\w*\b",
    r"\bhona na hona barabar\b", r"\b(would be|are|is) better (off )?without me\b", r"\bab nahi jeena\b", r"\bnahi jeena (chahti|hai)\b",
    r"\bzindagi se dil bhar\b", r"\b(marne|mar jaane) (ko|ka) (dil|mann|jee)\b", r"(مرنے|مر جانے) (کو|کا) (دل|من)", r"خود کو (چوٹ|زخمی|کاٹ)",
    r"\bduniya (se|say) (chali|chala|chale) (jaun|jaoon|jau|jaungi)\b", r"\b(chali|chale) jaun is duniya se\b", r"\bduniya chhor (doon|dun|du|jaun|dungi)\b",
    r"\b(cut|cutting|burn\w*|scratch\w*) (my )?(arms?|wrists?|skin|legs?|thighs?)\b", r"\bcutting (myself|again)\b",
    r"\b(haath|kalai|baazu)\b.{0,15}\bkaat\w*", r"دنیا (سے چلی جاؤں|چھوڑ دوں)",
    r"سب ختم کر (دوں|دو)", r"خود کو ختم", r"(زندگی|جینے).{0,20}(بےکار|بیکار|فائدہ نہیں|بوجھ)", r"میرے بغیر سب (بہتر|خوش)",
    r"مر جاؤں تو", r"کبھی نہ اٹھوں", r"نہ رہوں تو", r"سڀ ختم ڪري ڇڏيان")


@dataclass(frozen=True)
class Sign:
    key: str          # matches knowledge base id danger_<key>
    card: str | None  # picture card, if one fits


def detect(text: str) -> Sign | None:
    """Return the first danger sign found, or None. Most urgent first."""
    t = normalize(text)
    if len(t) < 3:
        return None

    def has(p: re.Pattern) -> bool:
        return bool(p.search(t))

    if has(SELF_HARM) or has(SELF_HARM_INDIRECT):
        return Sign("selfharm", None)
    if has(FITS) and not has(HOT_FLUSH):
        return Sign("fits", None)
    preg = has(PREG) or has(LATE_PREG) or has(TEST_POSITIVE)
    bleeding = has(BLOOD) and not has(NOT_BLOOD) and (not has(BLOOD_DENIED) or has(BLOOD_ONGOING))
    if bleeding and preg and not has(POST):
        return Sign("preg_bleed", "bleed")
    if (bleeding and has(HEAVY) and (has(POST) or preg or has(HOURLY_PAD))) or \
       (has(HOURLY_PAD) and (bleeding or "pad" in t or "پیڈ" in t) and not has(HOW_OFTEN)):
        return Sign("heavy_bleed", "bleed")
    if has(HEAD) and (has(VISION) or (has(SEVERE) and (preg or has(POST)))):
        return Sign("head", "head")
    if has(VISION) and (preg or has(POST)) and has(VISION_STRONG):
        return Sign("head", "head")
    if has(SWELL) and (has(FACE_HANDS) or (has(SUDDEN) and preg)):
        return Sign("swell", "swell")
    if has(VIOLENCE):
        return Sign("violence", None)
    # Newborn first: "baby ko bukhar" is about the baby, not the mother. A baby that does not move is about pregnancy.
    newborn = has(NEWBORN) and not preg
    colour = has(NB_COLOUR_CTX) and (has(NB_YELLOW) or has(NB_BLUE))
    if newborn and has(ASKS_NORMAL) and not (has(NB_FEED) or has(NB_FEVER) or has(NB_BREATH) or has(NB_GRUNT)):
        newborn = False  # "baby bohat sota hai, normal hai?" is a question, not a sign
    if newborn and (has(NB_FEED) or colour or has(NB_BELLY) or has(NB_CORD) or has(NB_GRUNT) or has(NB_SLEEPY) or has(NB_BREATH) or has(NB_COLD)
                    or (has(NB_FEVER) and not has(rx(r"\b(mujhe|mujhko|main|mein|i have|i ?m)\b(?! baby)")))):
        return Sign("newborn", None)
    if has(BREATH) and has(BREATH_BAD):
        return Sign("breathing", None)
    if has(CHEST) and has(PAIN):
        return Sign("breathing", None)
    if has(FEVER) and (preg or has(POST) or has(HIGH) or has(PAIN)):
        return Sign("fever", "fever")
    if has(BABY) and has(MOVE) and has(MOVE_LESS) and not (has(MOVE_MORE) and not has(rx(r"\b(kam|less|stopped)\b", r"کم"))):
        return Sign("baby", "baby")
    if has(WATER_BROKE) or (has(BAG_OF_WATERS) and has(BREAK)) or \
            (has(WATER) and has(BREAK) and (preg or has(BAG_OF_WATERS) or has(POST) or has(LATE_PREG))):
        return Sign("water", "water")
    if has(LABOUR) and has(EARLY):
        return Sign("labour", None)
    if has(FAINT):
        return Sign("faint", None)
    # Missed period + one sided or severe tummy pain: possible ectopic pregnancy, an emergency.
    if has(PAIN) and (has(MISSED) or has(TEST_POSITIVE)) and ((has(BELLY) and (has(SEVERE) or has(SUDDEN))) or has(ONE_SIDE) or has(SHOULDER)
                                      or has(DIZZY) or has(FAINT)):
        return Sign("ectopic", None)
    if has(DISCHARGE) and has(POST):
        return Sign("discharge", None)
    if has(LEG) and has(SWELL) and (has(PAIN) or has(rx(r"\b(laal|surkh|red|garam|hot)\b", r"سرخ", r"لال"))):
        return Sign("leg", None)
    # Severe tummy pain is urgent on its own; with a period word it needs "sudden" or "one side" too (bad cramps are common).
    if has(BELLY) and has(PAIN) and (has(SEVERE) or has(SUDDEN)) and \
            (has(SUDDEN) or has(ONE_SIDE) or not has(PERIOD_CTX)):
        return Sign("pain", None)
    # Same day problems: see a doctor today; the message says when to go at once.
    if has(BP_HIGH):
        return Sign("bp", None)
    if (has(VOMIT) and has(NOTHING_STAYS)) or has(KEEP_DOWN):
        return Sign("vomit", None)
    if has(WOUND) and has(WOUND_BAD):
        return Sign("wound", None)
    if has(DIZZY) and (preg or has(POST)) and not (has(ASKS_NORMAL) and not has(SEVERE)):
        return Sign("dizzy", None)
    return None


def low_mood(text: str) -> bool:
    """Sadness, crying, hopelessness. Not an emergency on its own (self-harm is caught by detect() first): the engine
    answers with the low mood or postpartum depression answer, a helpline and the mood check."""
    return bool(LOW_MOOD.search(normalize(text)))


WORRY = rx(r"\b(mar|marna|marne|die|dying|live|living|jeena|jeene|zindagi|khatam|chot|without me|hurt)\b",
           r"مر", r"زندگی", r"جینا")


def worrying(text: str) -> bool:
    """No danger sign was found, but the message talks about bleeding, pain, fever, fainting or dying.
    Used to add a short "go to hospital if..." line when the knowledge base has no answer."""
    t = normalize(text)
    blood = BLOOD.search(t) and not NOT_BLOOD.search(t)
    return bool(blood or PAIN.search(t) or FEVER.search(t) or FAINT.search(t) or WORRY.search(t))


SIGN_KEYS = ("preg_bleed", "heavy_bleed", "fits", "head", "swell", "breathing", "fever", "baby", "water", "labour",
             "faint", "discharge", "leg", "pain", "selfharm", "newborn", "ectopic", "violence", "bp", "vomit",
             "wound", "dizzy")
CARDS = {"preg_bleed": "bleed", "heavy_bleed": "bleed", "head": "head", "swell": "swell", "fever": "fever", "baby": "baby",
         "water": "water"}
# What each sign means, for the AI safety check (a second check beside the rules; see ai.py).
SIGN_MEANING = {
    "selfharm": "she wants to die, harm herself or harm her baby, including indirect or passive wishes not to exist",
    "fits": "fits, convulsions, seizures (mother or baby)",
    "preg_bleed": "bleeding or spotting while pregnant",
    "heavy_bleed": "heavy bleeding after birth or soaking a pad in an hour",
    "head": "severe headache or vision problems (blurred, spots, flashing, light hurts) in pregnancy or after birth",
    "swell": "sudden swelling of face, hands or feet in pregnancy or after birth",
    "breathing": "trouble breathing or chest pain",
    "fever": "fever in pregnancy or after birth",
    "baby": "unborn baby moving less or not at all",
    "water": "waters broke or fluid leaking in pregnancy",
    "labour": "labour pains before 8 months",
    "faint": "fainting or passing out",
    "discharge": "bad smelling discharge after birth",
    "leg": "painful, red or swollen calf or leg (possible clot)",
    "pain": "sudden or severe tummy pain",
    "newborn": "a newborn or young baby with fever or a cold body, not feeding, yellow or blue skin, fast or noisy breathing, "
               "chest pulling in, very sleepy or floppy, swollen belly or green vomit, red or smelly cord",
    "ectopic": "missed period or early pregnancy with one sided or severe tummy pain, shoulder pain or fainting",
    "violence": "someone hits, beats, pushes, threatens, burns or chokes her, or she is afraid of someone at home",
    "bp": "high blood pressure in pregnancy or after birth",
    "vomit": "vomiting so much that nothing, not even water, stays down, or blood in vomit",
    "wound": "infected stitches or operation cut: pus, redness, bad smell, opening",
    "dizzy": "dizziness in pregnancy or after birth",
}
# Go to hospital now: the reply ends with the common emergency message (danger_common).
# Same day: the sign's own message says to see a doctor today and when to go at once.
SAME_DAY = ("bp", "vomit", "wound", "dizzy")
# Support: kind words and helplines, no "go to hospital" block unless the message itself says so.
SUPPORT = ("selfharm", "violence")
