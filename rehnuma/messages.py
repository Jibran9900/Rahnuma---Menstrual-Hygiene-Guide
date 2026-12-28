"""Fixed system messages in English (en), Roman Urdu (ru) and Urdu script (ur)."""

UMANG = "0311 7786264"

T = {
    "welcome": {
        "en": ("Assalam o Alaikum! I am Rehnuma, a free and private guide on periods, puberty and health after delivery.\n\n"
               "My answers are checked by doctors, but I am not a doctor. Your name and number are never stored in our records.\n\n"
               "Reply 1 to start."),
        "ru": ("Assalam o Alaikum! Main Rehnuma hoon, mahwari, balughat aur delivery ke baad sehat ke baare mein muft aur raazdaraana guide.\n\n"
               "Mere jawab doctors ne check kiye hain, lekin main doctor nahi hoon. Aap ka naam aur number hamare record mein kabhi nahi rakha jata.\n\n"
               "Shuru karne ke liye 1 likhein."),
        "ur": ("السلام علیکم! میں رہنما ہوں، ماہواری، بلوغت اور زچگی کے بعد صحت کے بارے میں مفت اور رازدارانہ گائیڈ۔\n\n"
               "میرے جوابات ڈاکٹروں نے چیک کیے ہیں، لیکن میں ڈاکٹر نہیں ہوں۔ آپ کا نام اور نمبر ہمارے ریکارڈ میں کبھی نہیں رکھا جاتا۔\n\n"
               "شروع کرنے کے لیے 1 لکھیں۔"),
    },
    "ask_district": {
        "en": "Thank you! Which city or district do you live in? This helps us understand what women need in different areas. Reply SKIP if you prefer not to say.",
        "ru": "Shukriya! Aap kis shehar ya zile mein rehti hain? Is se humein mukhtalif ilaqon ki khawateen ki zaroorat samajhne mein madad milti hai. Agar nahi batana chahtin to SKIP likhein.",
        "ur": "شکریہ! آپ کس شہر یا ضلع میں رہتی ہیں؟ اس سے ہمیں مختلف علاقوں کی خواتین کی ضرورت سمجھنے میں مدد ملتی ہے۔ اگر نہیں بتانا چاہتیں تو SKIP لکھیں۔",
    },
    "menu_intro": {
        "en": "Ask me anything in your own words, by text or voice note. Or pick a topic by number:",
        "ru": "Mujh se apne alfaaz mein kuch bhi poochein, likh kar ya voice note se. Ya topic ka number likhein:",
        "ur": "مجھ سے اپنے الفاظ میں کچھ بھی پوچھیں، لکھ کر یا وائس نوٹ سے۔ یا موضوع کا نمبر لکھیں:",
    },
    "menu_tools": {
        "en": "Cycle tracker: send PERIOD on the day your period starts, and NEXT to see when the next one may come.\nMENU shows this list. DELETE erases your data.",
        "ru": "Cycle tracker: jis din mahwari shuru ho, PERIOD likhein, aur agli mahwari ka andaza dekhne ke liye NEXT likhein.\nMENU se yeh list dobara aayegi. DELETE se aap ka data mit jayega.",
        "ur": "سائیکل ٹریکر: جس دن ماہواری شروع ہو، PERIOD لکھیں، اور اگلی ماہواری کا اندازہ دیکھنے کے لیے NEXT لکھیں۔\nMENU سے یہ فہرست دوبارہ آئے گی۔ DELETE سے آپ کا ڈیٹا مٹ جائے گا۔",
    },
    "topic_intro": {
        "en": "Questions about {topic}. Reply with a number:",
        "ru": "{topic} ke baare mein sawal. Number likhein:",
        "ur": "{topic} کے بارے میں سوالات۔ نمبر لکھیں:",
    },
    "no_match": {
        "en": "Sorry, I do not have a doctor checked answer for that yet. I have noted your question so our doctors can add it.",
        "ru": "Maazrat, is sawal ka doctor ka check kiya hua jawab abhi mere paas nahi. Main ne aap ka sawal note kar liya hai taake hamare doctors isay shamil kar sakein.",
        "ur": "معذرت، اس سوال کا ڈاکٹر کا چیک کیا ہوا جواب ابھی میرے پاس نہیں۔ میں نے آپ کا سوال نوٹ کر لیا ہے تاکہ ہمارے ڈاکٹر اسے شامل کر سکیں۔",
    },
    "did_you_mean": {
        "en": "Did you mean one of these? Reply with a number, or MENU:",
        "ru": "Kya aap ka matlab in mein se koi tha? Number likhein, ya MENU:",
        "ur": "کیا آپ کا مطلب ان میں سے کوئی تھا؟ نمبر لکھیں، یا MENU:",
    },
    "footer": {
        "en": "Reply MENU for more topics.",
        "ru": "Mazeed topics ke liye MENU likhein.",
        "ur": "مزید موضوعات کے لیے MENU لکھیں۔",
    },
    "crisis": {
        "en": (f"I am really glad you told me. You are not alone and you deserve help right now.\n\n"
               f"Please call the Umang mental health helpline: {UMANG} (free, confidential).\n"
               f"If you are in danger now, call 1122 or go to the nearest hospital.\n\n"
               f"Please also tell someone you trust who is near you."),
        "ru": (f"Mujhe khushi hai ke aap ne mujhe bataya. Aap akeli nahi hain aur aap ko abhi madad milni chahiye.\n\n"
               f"Umang mental health helpline par call karein: {UMANG} (muft aur raazdaraana).\n"
               f"Agar abhi khatra hai to 1122 par call karein ya qareebi hospital jayein.\n\n"
               f"Apne paas kisi bharosemand shakhs ko bhi zaroor batayein."),
        "ur": (f"مجھے خوشی ہے کہ آپ نے مجھے بتایا۔ آپ اکیلی نہیں ہیں اور آپ کو ابھی مدد ملنی چاہیے۔\n\n"
               f"امنگ مینٹل ہیلتھ ہیلپ لائن پر کال کریں: {UMANG} (مفت اور رازدارانہ)۔\n"
               f"اگر ابھی خطرہ ہے تو 1122 پر کال کریں یا قریبی ہسپتال جائیں۔\n\n"
               f"اپنے پاس کسی بھروسہ مند شخص کو بھی ضرور بتائیں۔"),
    },
    "emergency": {
        "en": "This could be serious. Please go to the nearest hospital NOW or call 1122 (or Edhi 115). Do not wait to see if it gets better.",
        "ru": "Yeh sangeen ho sakta hai. Baraye meharbani ABHI qareebi hospital jayein ya 1122 (ya Edhi 115) par call karein. Behtar hone ka intezar na karein.",
        "ur": "یہ سنگین ہو سکتا ہے۔ براہ مہربانی ابھی قریبی ہسپتال جائیں یا 1122 (یا ایدھی 115) پر کال کریں۔ بہتر ہونے کا انتظار نہ کریں۔",
    },
    "urgent": {
        "en": "Severe belly pain should be checked by a doctor today. If you also feel faint, are bleeding heavily, or might be pregnant, go to a hospital now or call 1122.",
        "ru": "Pait mein shadeed dard ka aaj hi doctor se check up karwayein. Agar saath behoshi lage, khoon bohat zyada ho, ya hamal ka imkan ho to abhi hospital jayein ya 1122 par call karein.",
        "ur": "پیٹ میں شدید درد کا آج ہی ڈاکٹر سے چیک اپ کروائیں۔ اگر ساتھ بے ہوشی لگے، خون بہت زیادہ ہو، یا حمل کا امکان ہو تو ابھی ہسپتال جائیں یا 1122 پر کال کریں۔",
    },
    "period_logged": {
        "en": "Noted: your period started on {date}. I will use this to estimate your next period. Send NEXT any time.",
        "ru": "Note kar liya: aap ki mahwari {date} ko shuru hui. Is se main agli mahwari ka andaza lagaungi. Kabhi bhi NEXT likhein.",
        "ur": "نوٹ کر لیا: آپ کی ماہواری {date} کو شروع ہوئی۔ اس سے میں اگلی ماہواری کا اندازہ لگاؤں گی۔ کبھی بھی NEXT لکھیں۔",
    },
    "next_period": {
        "en": "Your next period may start around {date} (between {start} and {end}). This is an estimate, not a guarantee.",
        "ru": "Aap ki agli mahwari taqreeban {date} ko shuru ho sakti hai ({start} se {end} ke darmiyan). Yeh sirf andaza hai.",
        "ur": "آپ کی اگلی ماہواری تقریباً {date} کو شروع ہو سکتی ہے ({start} سے {end} کے درمیان)۔ یہ صرف اندازہ ہے۔",
    },
    "no_cycle_data": {
        "en": "I do not have your dates yet. Send PERIOD on the day your period starts and I will start tracking.",
        "ru": "Abhi mere paas aap ki tareekhein nahi hain. Jis din mahwari shuru ho, PERIOD likhein aur main tracking shuru kar dungi.",
        "ur": "ابھی میرے پاس آپ کی تاریخیں نہیں ہیں۔ جس دن ماہواری شروع ہو، PERIOD لکھیں اور میں ٹریکنگ شروع کر دوں گی۔",
    },
    "irregular_cycle": {
        "en": "Your recent cycles were shorter than 21 or longer than 35 days. If this keeps happening, it is worth seeing a doctor.",
        "ru": "Aap ke haaliya cycle 21 din se chhote ya 35 din se lambe the. Agar aisa hota rahe to doctor ko dikhana behtar hai.",
        "ur": "آپ کے حالیہ سائیکل 21 دن سے چھوٹے یا 35 دن سے لمبے تھے۔ اگر ایسا ہوتا رہے تو ڈاکٹر کو دکھانا بہتر ہے۔",
    },
    "deleted": {
        "en": "All your data has been deleted. Send any message if you want to start again.",
        "ru": "Aap ka saara data mita diya gaya hai. Dobara shuru karna ho to koi bhi message bhejein.",
        "ur": "آپ کا سارا ڈیٹا مٹا دیا گیا ہے۔ دوبارہ شروع کرنا ہو تو کوئی بھی پیغام بھیجیں۔",
    },
    "voice_failed": {
        "en": "Sorry, I could not understand that voice note. Could you please type your question?",
        "ru": "Maazrat, main voice note samajh nahi saki. Kya aap apna sawal likh kar bhej sakti hain?",
        "ur": "معذرت، میں وائس نوٹ سمجھ نہیں سکی۔ کیا آپ اپنا سوال لکھ کر بھیج سکتی ہیں؟",
    },
    "unsupported": {
        "en": "I can read text and voice notes. Please send your question as text or a voice note.",
        "ru": "Main text aur voice note samajh sakti hoon. Apna sawal likh kar ya voice note mein bhejein.",
        "ur": "میں تحریر اور وائس نوٹ سمجھ سکتی ہوں۔ اپنا سوال لکھ کر یا وائس نوٹ میں بھیجیں۔",
    },
}

MONTHS = {
    "en": ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
    "ru": ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"],
    "ur": ["جنوری", "فروری", "مارچ", "اپریل", "مئی", "جون", "جولائی", "اگست", "ستمبر", "اکتوبر", "نومبر", "دسمبر"],
}


def t(key: str, lang: str, **kwargs) -> str:
    return T[key][lang].format(**kwargs)


def fmt_date(d, lang: str) -> str:
    return f"{d.day} {MONTHS[lang][d.month - 1]}"
