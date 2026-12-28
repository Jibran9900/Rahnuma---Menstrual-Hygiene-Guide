"""Everything Rehnuma says outside the doctor reviewed knowledge base, in four languages.

Order in each tuple: Roman Urdu, Urdu, Sindhi, English. Sindhi wording should be checked by a Sindhi
speaker before the pilot. Button titles must stay under 20 characters, list rows under 24.
"""
from __future__ import annotations

ORDER = ("ro", "ur", "sd", "en")

T: dict[str, tuple[str, str, str, str]] = {
    # first contact and consent
    "welcome": (
        "Assalam o alaikum! 🌸 Main *Rehnuma* hoon: mahwari, hamal aur delivery ke baad ki sehat mein aap ki saathi. "
        "Doctor se jaanchi hui maloomat, muft aur raaz mein.\n\n🔒 Hum aap ka naam ya number save nahi karte, sirf ek code aur "
        "woh tareekhen jo aap batayein. DELETE likh kar kabhi bhi sab mita sakti hain.\n\nShuru karein?",
        "السلام علیکم! 🌸 میں *رہنما* ہوں: ماہواری، حمل اور زچگی کے بعد کی صحت میں آپ کی ساتھی۔ ڈاکٹر سے جانچی ہوئی معلومات، مفت اور راز میں۔\n\n"
        "🔒 ہم آپ کا نام یا نمبر محفوظ نہیں کرتے، صرف ایک کوڈ اور وہ تاریخیں جو آپ بتائیں۔ DELETE لکھ کر کبھی بھی سب مٹا سکتی ہیں۔\n\nشروع کریں؟",
        "السلام عليڪم! 🌸 مان *رهنما* آهيان: حيض، حمل ۽ ٻار ڄمڻ کان پوءِ جي صحت ۾ توهان جي ساٿي. ڊاڪٽر کان جانچيل معلومات، مفت ۽ راز ۾.\n\n"
        "🔒 اسين توهان جو نالو يا نمبر محفوظ نٿا ڪريون، رڳو هڪ ڪوڊ ۽ اهي تاريخون جيڪي توهان ٻڌايو. DELETE لکي ڪڏهن به سڀ ڊاهي سگهو ٿا.\n\nشروع ڪريون؟",
        "Assalam o alaikum! 🌸 I'm *Rehnuma*, your companion for periods, pregnancy and health after delivery. "
        "Doctor checked information, free and private.\n\n🔒 We never save your name or number, only a code and the dates you "
        "tell us. Type DELETE any time to erase everything.\n\nShall we start?"),
    "yes_start": ("Haan, shuru karein", "ہاں، شروع کریں", "ها، شروع ڪريو", "Yes, start"),
    "no": ("Nahi", "نہیں", "نه", "No"),
    "yes": ("Haan", "ہاں", "ها", "Yes"),
    "declined": (
        "Theek hai. Hum ne kuch save nahi kiya. Jab chahein 'salam' likh kar dobara shuru karein 🌸",
        "ٹھیک ہے۔ ہم نے کچھ محفوظ نہیں کیا۔ جب چاہیں 'سلام' لکھ کر دوبارہ شروع کریں 🌸",
        "ٺيڪ آهي. اسان ڪجهه به محفوظ نه ڪيو. جڏهن چاهيو 'سلام' لکي ٻيهر شروع ڪريو 🌸",
        "OK. We saved nothing. Type 'salam' whenever you want to start again 🌸"),
    "ask_district": (
        "Shukriya 🌸 Aap kis shehar ya zile mein rehti hain? (jaise Karachi, Hyderabad, Thatta)\nIs se humein pata chalta hai ke "
        "kis ilaqe mein kya zaroorat hai.",
        "شکریہ 🌸 آپ کس شہر یا ضلع میں رہتی ہیں؟ (جیسے کراچی، حیدرآباد، ٹھٹھہ)\nاس سے ہمیں پتا چلتا ہے کہ کس علاقے میں کیا ضرورت ہے۔",
        "مهرباني 🌸 توهان ڪهڙي شهر يا ضلعي ۾ رهو ٿا؟ (جيئن ڪراچي، حيدرآباد، ٺٽو)\nان مان اسان کي خبر پوي ٿي ته ڪهڙي علائقي ۾ ڪهڙي ضرورت آهي.",
        "Thank you 🌸 Which city or district do you live in? (for example Karachi, Hyderabad, Thatta)\nThis tells us what each "
        "area needs."),
    # main menu
    "menu": (
        "Kis cheez mein madad chahiye? Neeche se chunein, ya apna sawal seedha likhein ya voice note bhejein.",
        "کس چیز میں مدد چاہیے؟ نیچے سے چنیں، یا اپنا سوال سیدھا لکھیں یا وائس نوٹ بھیجیں۔",
        "ڪهڙي ڳالهه ۾ مدد گهرجي؟ هيٺان چونڊيو، يا پنهنجو سوال سڌو لکو يا وائس نوٽ موڪليو.",
        "How can I help? Choose below, or just type your question or send a voice note."),
    "choose": ("Chunein", "چنیں", "چونڊيو", "Choose"),
    "back": ("⬅ Wapas", "⬅ واپس", "⬅ واپس", "⬅ Back"),
    "menu_btn": ("🏠 Menu", "🏠 مینو", "🏠 مينيو", "🏠 Menu"),
    "nav_body": ("Aur kuch?", "اور کچھ؟", "ٻيو ڪجهه؟", "Anything else?"),
    # everyday replies ("shukriya", "ok", "khuda hafiz", a 👍): a kind word, never "no answer"
    "st_thanks": ("Aap ka bhi shukriya 🌸 Kuch aur poochna ho to likhein, ya MENU likhein.",
                  "آپ کا بھی شکریہ 🌸 کچھ اور پوچھنا ہو تو لکھیں، یا MENU لکھیں۔",
                  "توهان جو به ٿورائتو 🌸 ٻيو ڪجهه پڇڻو هجي ته لکو، يا MENU لکو.",
                  "Thank you too 🌸 Type another question any time, or MENU."),
    "st_ok": ("👍 Kuch aur poochna ho to likhein, ya MENU likhein.",
              "👍 کچھ اور پوچھنا ہو تو لکھیں، یا MENU لکھیں۔",
              "👍 ٻيو ڪجهه پڇڻو هجي ته لکو، يا MENU لکو.",
              "👍 Type another question any time, or MENU."),
    "st_bye": ("Khuda hafiz 🌸 Apna khayal rakhein. Jab chahein 'salam' likh kar wapas aayein.",
               "خدا حافظ 🌸 اپنا خیال رکھیں۔ جب چاہیں 'سلام' لکھ کر واپس آئیں۔",
               "خدا حافظ 🌸 پنهنجو خيال رکو. جڏهن چاهيو 'سلام' لکي واپس اچو.",
               "Goodbye 🌸 Take care. Type 'salam' whenever you want to come back."),
    "more_q": ("➡ Aur sawal", "➡ مزید سوال", "➡ وڌيڪ سوال", "➡ More questions"),
    "m_periods": ("Mahwari", "ماہواری", "حيض", "Periods"),
    "m_pregnancy": ("Hamal", "حمل", "حمل", "Pregnancy"),
    "m_after": ("Delivery ke baad", "زچگی کے بعد", "ٻار ڄمڻ کان پوءِ", "After delivery"),
    "m_cards": ("Tasveer cards", "تصویری کارڈ", "تصويري ڪارڊ", "Picture cards"),
    "m_bachat": ("Bachat", "بچت", "بچت", "Bachat savings"),
    "m_shop": ("Kamfit aur Neatex", "کیمفٹ اور نیٹیکس", "ڪيمفٽ ۽ نيٽيڪس", "Kamfit and Neatex"),
    "m_cycle": ("Period ki tareekh", "ماہواری کی تاریخ", "حيض جي تاريخ", "Period dates"),
    "m_settings": ("Zaban aur privacy", "زبان اور پرائیویسی", "ٻولي ۽ پرائيويسي", "Language, privacy"),
    "m_agent": ("Agent hisaab", "ایجنٹ حساب", "ايجنٽ حساب", "Agent records"),
    "topic_pick": ("Kaunsa sawal? Number chunein ya apna sawal likhein.", "کون سا سوال؟ نمبر چنیں یا اپنا سوال لکھیں۔",
                   "ڪهڙو سوال؟ نمبر چونڊيو يا پنهنجو سوال لکو.", "Which question? Choose one or type your own."),
    "ai_label": ("_AI jawab: doctor ka jaancha hua nahi. Sehat ke liye lady doctor se zaroor milein._",
                 "_اے آئی جواب: ڈاکٹر کا جانچا ہوا نہیں۔ صحت کے لیے لیڈی ڈاکٹر سے ضرور ملیں۔_",
                 "_اي آءِ جواب: ڊاڪٽر جو جانچيل ناهي. صحت لاءِ ليڊي ڊاڪٽر سان ضرور ملو._",
                 "_AI answer: not checked by a doctor. For your health, please see a lady doctor._"),
    "welcome_ai": (
        "🤖 Kuch aam sawalon ke jawab AI (Anthropic company ka Claude) likhta hai. Us ke liye aap ka sawal, bina naam ya number, "
        "unhein bheja jaata hai; hum use save nahi karte. AI jawab par saaf likha hota hai ke woh doctor ka jaancha hua nahi.",
        "🤖 کچھ عام سوالوں کے جواب اے آئی (اینتھروپک کمپنی کا کلاڈ) لکھتا ہے۔ اس کے لیے آپ کا سوال، بغیر نام یا نمبر، انہیں بھیجا جاتا ہے؛ "
        "ہم اسے محفوظ نہیں کرتے۔ اے آئی جواب پر صاف لکھا ہوتا ہے کہ وہ ڈاکٹر کا جانچا ہوا نہیں۔",
        "🤖 ڪجهه عام سوالن جا جواب اي آءِ (اينٿروپڪ ڪمپني جو ڪلاڊ) لکي ٿو. ان لاءِ توهان جو سوال، نالي يا نمبر کان سواءِ، انهن ڏانهن موڪليو "
        "وڃي ٿو؛ اسين ان کي محفوظ نٿا ڪريون. اي آءِ جواب تي صاف لکيل هوندو آهي ته اهو ڊاڪٽر جو جانچيل ناهي.",
        "🤖 Some replies to general questions are written by AI (Claude, from the company Anthropic). For that, your question is "
        "sent to them without your name or number; we do not keep it. AI replies are clearly marked as not checked by a doctor."),
    "low_mood_safe": (
        "Aap ki baat sun kar dukh hua 💗 Aap akeli nahi hain, aur yeh ehsaas theek ho sakta hai. Kisi bharosemand shakhs se baat karein "
        "aur doctor ya LHW ko batayein. Agar khud ko ya bachay ko nuqsan pohanchane ka khayal aaye, to abhi 1122 par call karein.",
        "آپ کی بات سن کر دکھ ہوا 💗 آپ اکیلی نہیں ہیں، اور یہ احساس ٹھیک ہو سکتا ہے۔ کسی بھروسہ مند شخص سے بات کریں اور ڈاکٹر یا ایل ایچ ڈبلیو کو بتائیں۔ "
        "اگر خود کو یا بچے کو نقصان پہنچانے کا خیال آئے تو ابھی 1122 پر کال کریں۔",
        "توهان جي ڳالهه ٻڌي ڏک ٿيو 💗 توهان اڪيلا ناهيو، ۽ اهو احساس ٺيڪ ٿي سگهي ٿو. ڪنهن ڀروسي واري ماڻهوءَ سان ڳالهايو ۽ ڊاڪٽر يا ايل ايڇ ڊبليو کي ٻڌايو. "
        "جيڪڏهن پاڻ کي يا ٻار کي نقصان پهچائڻ جو خيال اچي ته هاڻي 1122 تي ڪال ڪريو.",
        "I'm sorry you are feeling this way 💗 You are not alone, and this can get better. Talk to someone you trust and tell a "
        "doctor or Lady Health Worker. If you have thoughts of harming yourself or your baby, call 1122 now."),
    "off_topic": ("Main sirf sehat ke sawalon mein madad karti hoon: mahwari, hamal, delivery ke baad, mood aur bachat 🌸 Neeche menu se chunein.",
                  "میں صرف صحت کے سوالوں میں مدد کرتی ہوں: ماہواری، حمل، زچگی کے بعد، موڈ اور بچت 🌸 نیچے مینو سے چنیں۔",
                  "مان رڳو صحت جي سوالن ۾ مدد ڪريان ٿي: حيض، حمل، ٻار ڄمڻ کان پوءِ، موڊ ۽ بچت 🌸 هيٺ مينيو مان چونڊيو.",
                  "I can only help with health questions: periods, pregnancy, after birth, mood and savings 🌸 Choose from the menu below."),
    "not_found": (
        "Maaf kijiye, is sawal ka jawab abhi mere paas nahi. Lady doctor ya Lady Health Worker behtar bata sakti hain. "
        "MENU likh kar mauzu chunein.",
        "معاف کیجیے، اس سوال کا جواب ابھی میرے پاس نہیں۔ لیڈی ڈاکٹر یا لیڈی ہیلتھ ورکر بہتر بتا سکتی ہیں۔ MENU لکھ کر موضوع چنیں۔",
        "معاف ڪجو، هن سوال جو جواب اڃا منهنجي وٽ ناهي. ليڊي ڊاڪٽر يا ليڊي هيلٿ ورڪر بهتر ٻڌائي سگهي ٿي. MENU لکي موضوع چونڊيو.",
        "Sorry, I don't have an answer to this yet. A lady doctor or Lady Health Worker can advise best. Type MENU to "
        "choose a topic."),
    "voice_unavailable": (
        "Maaf kijiye, abhi voice note samajh nahi sakti. Meharbani karke likh kar bhejein 🌸",
        "معاف کیجیے، ابھی وائس نوٹ سمجھ نہیں سکتی۔ مہربانی کر کے لکھ کر بھیجیں 🌸",
        "معاف ڪجو، اڃا وائس نوٽ سمجهي نٿي سگهان. مهرباني ڪري لکي موڪليو 🌸",
        "Sorry, I can't understand voice notes right now. Please type your message 🌸"),
    "voice_heard": ("🎙 Aap ne kaha: “{text}”", "🎙 آپ نے کہا: “{text}”", "🎙 توهان چيو: “{text}”", "🎙 You said: “{text}”"),
    "unsupported": ("Abhi main sirf text aur voice note samajh sakti hoon.", "ابھی میں صرف ٹیکسٹ اور وائس نوٹ سمجھ سکتی ہوں۔",
                    "اڃا مان رڳو ٽيڪسٽ ۽ وائس نوٽ سمجهي سگهان ٿي.", "Right now I can only read text and voice notes."),
    "menu_hint": ("MENU likh kar aur mauzu dekhein.", "مزید موضوعات کے لیے MENU لکیں۔", "وڌيڪ موضوع لاءِ MENU لکو.",
                  "Type MENU for more topics."),
    "danger_hint": ("Card se samjhein: neeche tasveer dekhein.", "تصویر سے سمجھیں:", "تصوير سان سمجهو:", "See the picture card:"),
    # settings
    "settings": ("Zaban, privacy ya data:", "زبان، پرائیویسی یا ڈیٹا:", "ٻولي، پرائيويسي يا ڊيٽا:", "Language, privacy or data:"),
    "s_lang": ("Zaban badlein", "زبان بدلیں", "ٻولي بدلايو", "Change language"),
    "s_hide": ("Raqam chhupayein", "رقم چھپائیں", "رقم لڪايو", "Hide amounts"),
    "s_show": ("Raqam dikhayein", "رقم دکھائیں", "رقم ڏيکاريو", "Show amounts"),
    "s_delete": ("Mera data mitayein", "میرا ڈیٹا مٹائیں", "منهنجو ڊيٽا ڊاهيو", "Delete my data"),
    "lang_pick": ("Kis zaban mein baat karein?", "کس زبان میں بات کریں؟", "ڪهڙي ٻولي ۾ ڳالهايون؟", "Which language?"),
    "lang_set": ("Theek hai, ab main Roman Urdu mein jawab doongi 🌸", "ٹھیک ہے، اب میں اردو میں جواب دوں گی 🌸",
                 "ٺيڪ آهي، هاڻي مان سنڌي ۾ جواب ڏيندس 🌸", "OK, I'll reply in English now 🌸"),
    "privacy_on": (
        "Raqam ab chhupi rahegi (PKR ••••), taa ke shared phone par koi na dekh sake. Dekhne ke liye DIKHAO likhein.",
        "رقم اب چھپی رہے گی (PKR ••••)، تاکہ شیئرڈ فون پر کوئی نہ دیکھ سکے۔ دیکھنے کے لیے DIKHAO لکھیں۔",
        "رقم هاڻي لڪل رهندي (PKR ••••)، ته جيئن گڏيل فون تي ڪو نه ڏسي سگهي. ڏسڻ لاءِ DIKHAO لکو.",
        "Amounts are now hidden (PKR ••••) so no one else on a shared phone can see them. Type SHOW to see them."),
    "privacy_off": ("Raqam ab nazar aayegi.", "رقم اب نظر آئے گی۔", "رقم هاڻي نظر ايندي.", "Amounts are now shown."),
    "neutral": ("Rehnuma 🌸", "رہنما 🌸", "رهنما 🌸", "Rehnuma 🌸"),
    "delete_confirm": (
        "Kya aap apna sara data mitana chahti hain? Bachat plan, tareekhen aur hisaab sab mit jayega. Wallet ke paisay aap ke "
        "wallet mein hi rahenge.",
        "کیا آپ اپنا سارا ڈیٹا مٹانا چاہتی ہیں؟ بچت پلان، تاریخیں اور حساب سب مٹ جائے گا۔ والٹ کے پیسے آپ کے والٹ میں ہی رہیں گے۔",
        "ڇا توهان پنهنجو سڄو ڊيٽا ڊاهڻ چاهيو ٿا؟ بچت پلان، تاريخون ۽ حساب سڀ ڊهي ويندا. والٽ جا پئسا توهان جي والٽ ۾ ئي رهندا.",
        "Do you want to delete all your data? Your Bachat plan, dates and records will be erased. Money in your wallet "
        "stays in your wallet."),
    "delete_yes": ("Haan, mita dein", "ہاں، مٹا دیں", "ها، ڊاهيو", "Yes, delete"),
    "deleted": (
        "Aap ka sara data mita diya gaya. Allah hafiz 🌸 Dobara shuru karne ke liye 'salam' likhein.",
        "آپ کا سارا ڈیٹا مٹا دیا گیا۔ اللہ حافظ 🌸 دوبارہ شروع کرنے کے لیے 'سلام' لکھیں۔",
        "توهان جو سڄو ڊيٽا ڊاهيو ويو. الله حافظ 🌸 ٻيهر شروع ڪرڻ لاءِ 'سلام' لکو.",
        "All your data has been deleted. Goodbye 🌸 Type 'salam' to start again."),
    "delete_cancel": ("Theek hai, kuch nahi mitaya.", "ٹھیک ہے، کچھ نہیں مٹایا۔", "ٺيڪ آهي، ڪجهه به نه ڊاهيو.",
                      "OK, nothing was deleted."),
    # period log
    "cycle": ("Period ki tareekh:", "ماہواری کی تاریخ:", "حيض جي تاريخ:", "Period dates:"),
    "c_today": ("Aaj shuru hua", "آج شروع ہوئی", "اڄ شروع ٿيو", "Started today"),
    "c_other": ("Purani tareekh", "پرانی تاریخ", "پراڻي تاريخ", "Earlier date"),
    "c_when": ("Agla period kab?", "اگلی کب؟", "ايندڙ ڪڏهن؟", "When is the next?"),
    "c_logged": ("Likh liya ✓ Period shuru: {date}. Agla andaza: NEXT likhein.",
                 "لکھ لیا ✓ ماہواری شروع: {date}۔ اگلا اندازہ: NEXT لکھیں۔",
                 "لکي ورتو ✓ حيض شروع: {date}. ايندڙ اندازو: NEXT لکو.",
                 "Saved ✓ Period started: {date}. Type NEXT for the next date."),
    "c_ask_date": ("Tareekh likhein, jaise 12-11-2026.", "تاریخ لکھیں، جیسے 12-11-2026۔", "تاريخ لکو، جيئن 12-11-2026.",
                   "Type the date, for example 12-11-2026."),
    "c_bad_date": ("Tareekh samajh nahi aayi. Aise likhein: 12-11-2026.", "تاریخ سمجھ نہیں آئی۔ ایسے لکھیں: 12-11-2026۔",
                   "تاريخ سمجهه ۾ نه آئي. هيئن لکو: 12-11-2026.", "I couldn't read that date. Type it like 12-11-2026."),
    "c_need": ("Pehle PERIOD likh kar apne period ki tareekh batayein.", "پہلے PERIOD لکھ کر اپنی ماہواری کی تاریخ بتائیں۔",
               "پهريان PERIOD لکي پنهنجي حيض جي تاريخ ٻڌايو.", "First type PERIOD to tell me when your period started."),
    "c_next_msg": (
        "Agla period taqreeban *{date}* ko (do din aage peeche). Aap ka average cycle: {days} din.",
        "اگلی ماہواری تقریباً *{date}* کو (دو دن آگے پیچھے)۔ آپ کا اوسط سائیکل: {days} دن۔",
        "ايندڙ حيض لڳ ڀڳ *{date}* تي (ٻه ڏينهن اڳتي پوئتي). توهان جو اوسط سائيڪل: {days} ڏينهن.",
        "Your next period is likely around *{date}* (two days either way). Your average cycle: {days} days."),
    "c_default": ("Abhi ek hi tareekh hai, is liye 28 din ka andaza lagaya.", "ابھی ایک ہی تاریخ ہے، اس لیے 28 دن کا اندازہ لگایا۔",
                  "اڃا هڪ ئي تاريخ آهي، تنهن ڪري 28 ڏينهن جو اندازو لڳايو.", "I only have one date so far, so I assumed 28 days."),
    "c_irregular": (
        "Agar cycle aksar 21 din se kam ya 35 din se zyada ho, to lady doctor ko dikhayein.",
        "اگر سائیکل اکثر 21 دن سے کم یا 35 دن سے زیادہ ہو تو لیڈی ڈاکٹر کو دکھائیں۔",
        "جيڪڏهن سائيڪل اڪثر 21 ڏينهن کان گهٽ يا 35 ڏينهن کان وڌيڪ هجي ته ليڊي ڊاڪٽر کي ڏيکاريو.",
        "If your cycle is often shorter than 21 or longer than 35 days, see a lady doctor."),
    # picture cards
    "cards": (
        "Yeh khatray ki nishaniyan hain. Jis tasveer jaisi takleef ho, us ka number chunein. Inn mein se koi bhi ho to foran "
        "hospital jaayein.",
        "یہ خطرے کی نشانیاں ہیں۔ جس تصویر جیسی تکلیف ہو، اس کا نمبر چنیں۔ ان میں سے کوئی بھی ہو تو فوراً ہسپتال جائیں۔",
        "هي خطري جون نشانيون آهن. جنهن تصوير جهڙي تڪليف هجي، ان جو نمبر چونڊيو. انهن مان ڪا به هجي ته فوري اسپتال وڃو.",
        "These are danger signs. Choose the picture that matches. If you have any of them, go to hospital now."),
    "card_bleed": ("Bohat khoon", "بہت زیادہ خون", "تمام گهڻو رت", "Heavy bleeding"),
    "card_head": ("Shadeed sar dard", "شدید سر درد", "سخت مٿي جو سور", "Bad headache"),
    "card_swell": ("Achanak sujan", "اچانک سوجن", "اوچتو سوڄ", "Sudden swelling"),
    "card_fever": ("Tez bukhar", "تیز بخار", "تيز بخار", "High fever"),
    "card_baby": ("Bachay ki harkat kam", "بچے کی حرکت کم", "ٻار جي حرڪت گهٽ", "Baby moving less"),
    "card_water": ("Pani pehle girna", "وقت سے پہلے پانی", "وقت کان اڳ پاڻي", "Waters break early"),
    # Bachat savings
    "b_intro": (
        "*Bachat*: delivery ke kharchay ke liye har hafte thori bachat, aap ke *apne wallet* mein.\n\n🔒 Rehnuma paisay kabhi "
        "nahi rakhti, na udhaar deti hai. Har payment aap apne wallet mein apne PIN se approve karti hain.",
        "*بچت*: زچگی کے خرچے کے لیے ہر ہفتے تھوڑی بچت، آپ کے *اپنے والٹ* میں۔\n\n🔒 رہنما پیسے کبھی نہیں رکھتی، نہ ادھار دیتی ہے۔ "
        "ہر ادائیگی آپ اپنے والٹ میں اپنے PIN سے منظور کرتی ہیں۔",
        "*بچت*: ٻار ڄمڻ جي خرچ لاءِ هر هفتي ٿوري بچت، توهان جي *پنهنجي والٽ* ۾.\n\n🔒 رهنما ڪڏهن به پئسا نٿي رکي، نه اوڌر ڏئي ٿي. "
        "هر ادائيگي توهان پنهنجي والٽ ۾ پنهنجي PIN سان منظور ڪريو ٿا.",
        "*Bachat*: save a little each week for the birth, in *your own wallet*.\n\n🔒 Rehnuma never holds or lends money. "
        "You approve every payment in your wallet with your PIN."),
    "b_age": ("Kya aap ki umar 18 saal ya us se zyada hai?", "کیا آپ کی عمر 18 سال یا اس سے زیادہ ہے؟",
              "ڇا توهان جي عمر 18 سال يا ان کان وڌيڪ آهي؟", "Are you 18 or older?"),
    "b_under18": (
        "Bachat 18 saal ya us se zyada umar ki khawateen ke liye hai. Sehat ke sawal hamesha khule hain 🌸",
        "بچت 18 سال یا اس سے زیادہ عمر کی خواتین کے لیے ہے۔ صحت کے سوال ہمیشہ کھلے ہیں 🌸",
        "بچت 18 سال يا ان کان وڌيڪ عمر جي عورتن لاءِ آهي. صحت جا سوال هميشه کليل آهن 🌸",
        "Bachat is for women aged 18 and over. Health questions are always open 🌸"),
    "b_link": (
        "Apna mobile wallet jorein. Wallet aap ke apne naam par rahega; Rehnuma sirf payment ki darkhwast bhej sakti hai.",
        "اپنا موبائل والٹ جوڑیں۔ والٹ آپ کے اپنے نام پر رہے گا؛ رہنما صرف ادائیگی کی درخواست بھیج سکتی ہے۔",
        "پنهنجو موبائل والٽ ڳنڍيو. والٽ توهان جي پنهنجي نالي تي رهندو؛ رهنما رڳو ادائيگي جي درخواست موڪلي سگهي ٿي.",
        "Link your mobile wallet. It stays in your own name; Rehnuma can only send payment requests."),
    "b_link_btn": ("Wallet jorein", "والٹ جوڑیں", "والٽ ڳنڍيو", "Link wallet"),
    "b_linked": ("Wallet jur gaya ✓", "والٹ جڑ گیا ✓", "والٽ ڳنڍجي ويو ✓", "Wallet linked ✓"),
    "b_demo": ("(Demo wallet: koi asli paisa nahi)", "(ڈیمو والٹ: کوئی اصلی پیسہ نہیں)", "(ڊيمو والٽ: ڪو به اصلي پئسو ناهي)",
               "(Demo wallet: no real money)"),
    "b_pending": (
        "Apne wallet app mein PIN se approve karein. Approve hote hi Rehnuma ko pata chal jayega.",
        "اپنی والٹ ایپ میں PIN سے منظور کریں۔ منظور ہوتے ہی رہنما کو پتا چل جائے گا۔",
        "پنهنجي والٽ ايپ ۾ PIN سان منظور ڪريو. منظور ٿيندي ئي رهنما کي خبر پئجي ويندي.",
        "Approve it with your PIN in your wallet app. Rehnuma will know as soon as you do."),
    "b_failed": ("Payment nahi ho saki. Thori dair baad koshish karein.", "ادائیگی نہیں ہو سکی۔ تھوڑی دیر بعد کوشش کریں۔",
                 "ادائيگي نه ٿي سگهي. ٿوري دير کان پوءِ ڪوشش ڪريو.", "The payment didn't go through. Please try again later."),
    "b_due": (
        "Delivery ki tareekh likhein (jaise 15-03-2027).\nTareekh nahi pata? Kitne mahine ho gaye hain, sirf number likhein (2 se 8).",
        "زچگی کی تاریخ لکھیں (جیسے 15-03-2027)۔\nتاریخ نہیں پتا؟ کتنے مہینے ہو گئے ہیں، صرف نمبر لکھیں (2 سے 8)۔",
        "ٻار ڄمڻ جي تاريخ لکو (جيئن 15-03-2027).\nتاريخ جي خبر ناهي؟ ڪيترا مهينا ٿيا آهن، رڳو نمبر لکو (2 کان 8).",
        "Type your due date (for example 15-03-2027).\nNot sure? Type how many months pregnant you are (2 to 8)."),
    "b_due_bad": (
        "Yeh tareekh theek nahi lagti. Dobara likhein, jaise 15-03-2027, ya mahine (2 se 8).",
        "یہ تاریخ ٹھیک نہیں لگتی۔ دوبارہ لکھیں، جیسے 15-03-2027، یا مہینے (2 سے 8)۔",
        "هي تاريخ ٺيڪ نٿي لڳي. ٻيهر لکو، جيئن 15-03-2027، يا مهينا (2 کان 8).",
        "That date doesn't look right. Try again, like 15-03-2027, or months (2 to 8)."),
    "b_goal": (
        "Delivery tak *{weeks} hafte* baqi hain 🌸 Delivery aur chaalees din ke liye kitna goal rakhein? Ya apni raqam likhein.\n"
        "{suggest} sirf andaza hai; asal kharcha hospital se poochein.",
        "زچگی تک *{weeks} ہفتے* باقی ہیں 🌸 زچگی اور چالیس دن کے لیے کتنا ہدف رکھیں؟ یا اپنی رقم لکھیں۔\n{suggest} صرف اندازہ ہے؛ اصل خرچہ ہسپتال سے پوچھیں۔",
        "ٻار ڄمڻ تائين *{weeks} هفتا* باقي آهن 🌸 ٻار ڄمڻ ۽ چاليهن ڏينهن لاءِ ڪيترو مقصد رکون؟ يا پنهنجي رقم لکو.\n{suggest} رڳو اندازو آهي؛ اصل خرچ اسپتال کان پڇو.",
        "*{weeks} weeks* to go 🌸 How much should the goal be for the birth and the forty days after? Or type your own amount.\n"
        "{suggest} is only an estimate; ask the hospital for the real cost."),
    "b_plan": (
        "Aap ka plan tayyar hai ✓", "آپ کا پلان تیار ہے ✓", "توهان جو پلان تيار آهي ✓", "Your plan is ready ✓"),
    "b_plan_tip": (
        "Har hafte BACHAT likh kar bachat karein. Plan jab chahein badal sakti hain.",
        "ہر ہفتے BACHAT لکھ کر بچت کریں۔ پلان جب چاہیں بدل سکتی ہیں۔",
        "هر هفتي BACHAT لکي بچت ڪريو. پلان جڏهن چاهيو بدلائي سگهو ٿا.",
        "Type BACHAT each week to save. You can change the plan any time."),
    "b_now": ("Abhi bachat karein", "ابھی بچت کریں", "هاڻي بچت ڪريو", "Save now"),
    "b_later": ("Baad mein", "بعد میں", "پوءِ", "Later"),
    "b_later_msg": ("Theek hai 🌸 BACHAT likh kar kabhi bhi wapas aayein.", "ٹھیک ہے 🌸 BACHAT لکھ کر کبھی بھی واپس آئیں۔",
                    "ٺيڪ آهي 🌸 BACHAT لکي ڪڏهن به واپس اچو.", "OK 🌸 Type BACHAT any time to come back."),
    "b_saved": ("Shabash! ✓ {amt} jama ho gaye.", "شاباش! ✓ {amt} جمع ہو گئے۔", "شاباس! ✓ {amt} جمع ٿي ويا.",
                "Well done! ✓ {amt} saved."),
    "b_goal_done": (
        "🎉 Goal poora! Yeh paisay aap ke wallet mein hain, delivery ke liye tayyar.",
        "🎉 ہدف پورا! یہ پیسے آپ کے والٹ میں ہیں، زچگی کے لیے تیار۔",
        "🎉 مقصد پورو! هي پئسا توهان جي والٽ ۾ آهن، ٻار ڄمڻ لاءِ تيار.",
        "🎉 Goal reached! The money is in your wallet, ready for the birth."),
    "b_amount": ("Kitni raqam? Sirf number likhein, jaise 500.", "کتنی رقم؟ صرف نمبر لکھیں، جیسے 500۔",
                 "ڪيتري رقم؟ رڳو نمبر لکو، جيئن 500.", "How much? Just type the number, like 500."),
    "b_amount_bad": ("Raqam {min} se {max} ke darmiyan likhein.", "رقم {min} سے {max} کے درمیان لکھیں۔",
                     "رقم {min} کان {max} جي وچ ۾ لکو.", "Type an amount between {min} and {max}."),
    "b_family": (
        "Ghar wale is code se aap ki bachat mein paisay bhej sakte hain:\n\n*{code}*\n\nWoh is number par likhein: TOPUP {code} 1000\n"
        "Paisay seedha aap ke wallet mein jaate hain; Rehnuma unhein nahi chhooti.",
        "گھر والے اس کوڈ سے آپ کی بچت میں پیسے بھیج سکتے ہیں:\n\n*{code}*\n\nوہ اس نمبر پر لکھیں: TOPUP {code} 1000\n"
        "پیسے سیدھے آپ کے والٹ میں جاتے ہیں؛ رہنما انہیں نہیں چھوتی۔",
        "گهر وارا هن ڪوڊ سان توهان جي بچت ۾ پئسا موڪلي سگهن ٿا:\n\n*{code}*\n\nهو هن نمبر تي لکن: TOPUP {code} 1000\n"
        "پئسا سڌا توهان جي والٽ ۾ وڃن ٿا؛ رهنما انهن کي هٿ نٿي لائي.",
        "Your family can add to your savings with this code:\n\n*{code}*\n\nThey send this number: TOPUP {code} 1000\n"
        "The money goes straight to your wallet; Rehnuma never touches it."),
    "topup_ok": ("Shukriya! {amt} bhej diye gaye ✓", "شکریہ! {amt} بھیج دیے گئے ✓", "مهرباني! {amt} موڪليا ويا ✓",
                 "Thank you! {amt} sent ✓"),
    "safety_net": (
        "⚠️ Agar khoon bohat zyada ho, dard shadeed ho, tez bukhar ho, behoshi ho ya apne aap ko nuqsan pohanchane ka khayal "
        "aaye, to foran qareebi hospital jaayein. Ambulance: 1122 ya Edhi 115.",
        "⚠️ اگر خون بہت زیادہ ہو، درد شدید ہو، تیز بخار ہو، بے ہوشی ہو یا خود کو نقصان پہنچانے کا خیال آئے تو فوراً قریبی ہسپتال جائیں۔ "
        "ایمبولینس: 1122 یا ایدھی 115۔",
        "⚠️ جيڪڏهن رت گهڻو هجي، سور سخت هجي، تيز بخار هجي، بيهوشي هجي يا پاڻ کي نقصان پهچائڻ جو خيال اچي ته فوري طور ويجهي "
        "اسپتال وڃو. ايمبولينس: 1122 يا ايڌي 115.",
        "⚠️ If the bleeding is heavy, the pain is severe, you have a high fever, you faint, or you have thoughts of harming "
        "yourself, go to the nearest hospital now. Ambulance: 1122 or Edhi 115."),
    "ask_which": ("Main theek se samajh nahi saki. Kya aap in mein se kisi ke baare mein pooch rahi hain?",
                  "میں ٹھیک سے سمجھ نہیں سکی۔ کیا آپ ان میں سے کسی کے بارے میں پوچھ رہی ہیں؟",
                  "مان چڱيءَ طرح سمجهي نه سگهيس. ڇا توهان انهن مان ڪنهن بابت پڇي رهيا آهيو؟",
                  "I didn't quite understand. Are you asking about one of these?"),
    "none_of_these": ("Inn mein se koi nahi", "ان میں سے کوئی نہیں", "انهن مان ڪو به نه", "None of these"),
    "slow_down": ("Bohat saare message aa gaye hain. Thori der baad likhein 🌸 Khatre ki nishani ho to foran hospital jaayein: 1122.",
                  "بہت سارے پیغام آ گئے ہیں۔ تھوڑی دیر بعد لکھیں 🌸 خطرے کی نشانی ہو تو فوراً ہسپتال جائیں: 1122۔",
                  "گهڻا پيغام اچي ويا آهن. ٿوري دير کان پوءِ لکو 🌸 خطري جي نشاني هجي ته فوري اسپتال وڃو: 1122.",
                  "That's a lot of messages. Please write again in a little while 🌸 If it is a danger sign, go to hospital now: 1122."),
    "too_many_tries": ("Bohat zyada ghalat code. 24 ghante baad dobara koshish karein.",
                       "بہت زیادہ غلط کوڈ۔ 24 گھنٹے بعد دوبارہ کوشش کریں۔",
                       "گهڻا غلط ڪوڊ. 24 ڪلاڪن کان پوءِ ٻيهر ڪوشش ڪريو.",
                       "Too many wrong codes. Please try again in 24 hours."),
    "topup_bad": ("Yeh code nahi mila. Aise likhein: TOPUP RB123456 1000", "یہ کوڈ نہیں ملا۔ ایسے لکھیں: TOPUP RB123456 1000",
                  "هي ڪوڊ نه مليو. هيئن لکو: TOPUP RB123456 1000", "Code not found. Type it like: TOPUP RB123456 1000"),
    "b_use": ("Wallet mein {amt} hain. Kis cheez ke liye?", "والٹ میں {amt} ہیں۔ کس چیز کے لیے؟",
              "والٽ ۾ {amt} آهن. ڪهڙي شيءِ لاءِ؟", "You have {amt} in your wallet. What is it for?"),
    "u_hospital": ("Hospital ka bill", "ہسپتال کا بل", "اسپتال جو بل", "Hospital bill"),
    "u_shop": ("Neatex ya Kamfit", "نیٹیکس یا کیمفٹ", "نيٽيڪس يا ڪيمفٽ", "Neatex or Kamfit"),
    "u_other": ("Kuch aur", "کچھ اور", "ٻيو ڪجهه", "Something else"),
    "b_empty": ("Abhi wallet mein bachat nahi hai.", "ابھی والٹ میں بچت نہیں ہے۔", "اڃا والٽ ۾ بچت ناهي.",
                "No savings in the wallet yet."),
    "b_spent": ("✓ {amt} ada ho gaye.", "✓ {amt} ادا ہو گئے۔", "✓ {amt} ادا ٿي ويا.", "✓ {amt} paid."),
    "b_not_enough": ("Wallet mein sirf {amt} hain.", "والٹ میں صرف {amt} ہیں۔", "والٽ ۾ رڳو {amt} آهن.",
                     "You only have {amt} in your wallet."),
    "b_history": ("Aap ka hisaab:", "آپ کا حساب:", "توهان جو حساب:", "Your record:"),
    "b_history_empty": ("Abhi koi entry nahi.", "ابھی کوئی اندراج نہیں۔", "اڃا ڪا داخلا ناهي.", "No entries yet."),
    "h_save": ("Bachat", "بچت", "بچت", "Saved"),
    "h_topup": ("Ghar walon se", "گھر والوں سے", "گهر وارن کان", "From family"),
    "h_spend": ("Istemal", "استعمال", "استعمال", "Used"),
    "b_menu": ("Aap ki bachat:", "آپ کی بچت:", "توهان جي بچت:", "Your savings:"),
    "bm_save": ("Is hafte ki bachat", "اس ہفتے کی بچت", "هن هفتي جي بچت", "This week's saving"),
    "bm_other": ("Aur raqam bachayein", "اور رقم بچائیں", "ٻي رقم بچايو", "Save another amount"),
    "bm_family": ("Ghar walon se", "گھر والوں سے", "گهر وارن کان", "From family"),
    "bm_use": ("Paisay istemal karein", "پیسے استعمال کریں", "پئسا استعمال ڪريو", "Use savings"),
    "bm_history": ("Hisaab dekhein", "حساب دیکھیں", "حساب ڏسو", "See record"),
    "bm_bag": ("Hospital bag", "ہسپتال بیگ", "اسپتال بيگ", "Hospital bag"),
    "bm_born": ("Baby aa gaya", "بچہ پیدا ہو گیا", "ٻار ڄمي پيو", "Baby has arrived"),
    "bm_buffer": ("Emergency fund", "ایمرجنسی فنڈ", "ايمرجنسي فنڊ", "Emergency fund"),
    "bm_change": ("Plan badlein", "پلان بدلیں", "پلان بدلايو", "Change plan"),
    "card_birth": ("Delivery ki bachat", "زچگی کی بچت", "ٻار ڄمڻ جي بچت", "Savings for the birth"),
    "card_buffer": ("Emergency fund", "ایمرجنسی فنڈ", "ايمرجنسي فنڊ", "Emergency fund"),
    "card_target": ("Is hafte ka target: {amt}", "اس ہفتے کا ہدف: {amt}", "هن هفتي جو مقصد: {amt}", "This week's target: {amt}"),
    "card_weeks": ("Hafta {week} · {left} hafte baqi", "ہفتہ {week} · {left} ہفتے باقی", "هفتو {week} · {left} هفتا باقي",
                   "Week {week} · {left} weeks to go"),
    "card_total": ("Wallet mein kul bachat: {amt}", "والٹ میں کل بچت: {amt}", "والٽ ۾ ڪل بچت: {amt}",
                   "Total saved in wallet: {amt}"),
    "bag": (
        "Hospital bag 36 hafte tak tayyar rakhein. Number likh kar ✓ lagayein, 0 likh kar wapas:",
        "ہسپتال بیگ 36 ہفتے تک تیار رکھیں۔ نمبر لکھ کر ✓ لگائیں، 0 لکھ کر واپس:",
        "اسپتال بيگ 36 هفتن تائين تيار رکو. نمبر لکي ✓ لڳايو، 0 لکي واپس:",
        "Have your hospital bag ready by week 36. Type a number to tick it, 0 to go back:"),
    "bag_items": (
        "ID card ki copy|Check up card aur reports|Neatex maternity pads|Saaf kapre aur towel|Bachay ke kapre aur kambal|Garam shawl|Phone aur charger",
        "شناختی کارڈ کی کاپی|چیک اپ کارڈ اور رپورٹس|نیٹیکس میٹرنٹی پیڈز|صاف کپڑے اور تولیہ|بچے کے کپڑے اور کمبل|گرم شال|فون اور چارجر",
        "شناختي ڪارڊ جي ڪاپي|چيڪ اپ ڪارڊ ۽ رپورٽون|نيٽيڪس ميٽرنٽي پيڊ|صاف ڪپڙا ۽ ٽوال|ٻار جا ڪپڙا ۽ ڪمبل|گرم شال|فون ۽ چارجر",
        "Copy of ID card|Check up card and reports|Neatex maternity pads|Clean cloths and a towel|Baby clothes and a blanket|A warm shawl|Phone and charger"),
    "born": (
        "Bohat mubarak ho! 🌸 Aap ki bachat aap ke wallet mein tayyar hai, hospital ke bill ke liye.",
        "بہت مبارک ہو! 🌸 آپ کی بچت آپ کے والٹ میں تیار ہے، ہسپتال کے بل کے لیے۔",
        "تمام گهڻيون مبارڪون! 🌸 توهان جي بچت توهان جي والٽ ۾ تيار آهي، اسپتال جي بل لاءِ.",
        "Congratulations! 🌸 Your savings are ready in your wallet for the hospital bill."),
    "born_bill": ("Bill ada karein", "بل ادا کریں", "بل ادا ڪريو", "Pay the bill"),
    "born_care": ("Chaalees din", "چالیس دن", "چاليهه ڏينهن", "The forty days"),
    "buffer_ask": ("Naya goal: mushkil waqt ke liye emergency fund. Har hafte kitna?",
                   "نیا ہدف: مشکل وقت کے لیے ایمرجنسی فنڈ۔ ہر ہفتے کتنا؟",
                   "نئون مقصد: ڏکئي وقت لاءِ ايمرجنسي فنڊ. هر هفتي ڪيترو؟",
                   "New goal: an emergency fund for hard times. How much each week?"),
    "buffer_ok": ("Emergency fund shuru ✓ Aap jab chahein rok sakti hain.", "ایمرجنسی فنڈ شروع ✓ آپ جب چاہیں روک سکتی ہیں۔",
                  "ايمرجنسي فنڊ شروع ✓ توهان جڏهن چاهيو روڪي سگهو ٿا.", "Emergency fund started ✓ Stop any time."),
    "show": ("Aap ke wallet mein kul bachat: {amt}", "آپ کے والٹ میں کل بچت: {amt}", "توهان جي والٽ ۾ ڪل بچت: {amt}",
             "Total saved in your wallet: {amt}"),
    # orders
    "shop": (
        "Kamfit aur Neatex, isi chat mein order karein aur apni community agent se lein.",
        "کیمفٹ اور نیٹیکس، اسی چیٹ میں آرڈر کریں اور اپنی کمیونٹی ایجنٹ سے لیں۔",
        "ڪيمفٽ ۽ نيٽيڪس، هن ئي چيٽ ۾ آرڊر ڪريو ۽ پنهنجي ڪميونٽي ايجنٽ کان وٺو.",
        "Order Kamfit and Neatex in this chat and collect them from your community agent."),
    "shop_qty": ("{name}: kitne pack? Chunein ya number likhein.", "{name}: کتنے پیک؟ چنیں یا نمبر لکھیں۔",
                 "{name}: ڪيترا پيڪ؟ چونڊيو يا نمبر لکو.", "{name}: how many packs? Choose or type a number."),
    "shop_pay": ("{name} × {qty} = *{total}*. Payment kaise karein gi?", "{name} × {qty} = *{total}*۔ ادائیگی کیسے کریں گی؟",
                 "{name} × {qty} = *{total}*. ادائيگي ڪيئن ڪندا؟", "{name} × {qty} = *{total}*. How will you pay?"),
    "pay_cash": ("Cash, agent ko", "نقد، ایجنٹ کو", "نقد، ايجنٽ کي", "Cash to agent"),
    "pay_wallet": ("Bachat wallet se", "بچت والٹ سے", "بچت والٽ مان", "From Bachat wallet"),
    "shop_done": (
        "Order ho gaya ✓\nOrder code: *{code}*\n{name} × {qty} = {total}\nPayment: {pay}\n\nApni community agent ko yeh code "
        "batayein; woh 1 se 2 din mein de dengi.",
        "آرڈر ہو گیا ✓\nآرڈر کوڈ: *{code}*\n{name} × {qty} = {total}\nادائیگی: {pay}\n\nاپنی کمیونٹی ایجنٹ کو یہ کوڈ بتائیں؛ وہ 1 سے 2 دن میں دے دیں گی۔",
        "آرڊر ٿي ويو ✓\nآرڊر ڪوڊ: *{code}*\n{name} × {qty} = {total}\nادائيگي: {pay}\n\nپنهنجي ڪميونٽي ايجنٽ کي هي ڪوڊ ٻڌايو؛ هوءَ 1 کان 2 ڏينهن ۾ ڏيندي.",
        "Order placed ✓\nOrder code: *{code}*\n{name} × {qty} = {total}\nPayment: {pay}\n\nTell your community agent this "
        "code; she will hand it over in 1 to 2 days."),
    "qty_bad": ("1 se 20 tak number likhein.", "1 سے 20 تک نمبر لکھیں۔", "1 کان 20 تائين نمبر لکو.", "Type a number from 1 to 20."),
    "demo_prices": ("(Demo prices)", "(ڈیمو قیمتیں)", "(ڊيمو قيمتون)", "(Demo prices)"),
    # Agent Hisaab
    "a_bad_code": ("Yeh agent code nahi mila. Swift Hygiene team se apna code lein.",
                   "یہ ایجنٹ کوڈ نہیں ملا۔ سوئفٹ ہائیجین ٹیم سے اپنا کوڈ لیں۔",
                   "هي ايجنٽ ڪوڊ نه مليو. سوئفٽ هائيجين ٽيم کان پنهنجو ڪوڊ وٺو.",
                   "Agent code not found. Ask the Swift Hygiene team for your code."),
    "a_info": (
        "*Agent Hisaab* community agents ke liye hai. Apna code is tarah bhejein: AGENT KHI4821X",
        "*ایجنٹ حساب* کمیونٹی ایجنٹس کے لیے ہے۔ اپنا کوڈ اس طرح بھیجیں: AGENT KHI4821X",
        "*ايجنٽ حساب* ڪميونٽي ايجنٽن لاءِ آهي. پنهنجو ڪوڊ هن طرح موڪليو: AGENT KHI4821X",
        "*Agent Hisaab* is for community agents. Send your code like this: AGENT KHI4821X"),
    "a_on": (
        "Agent mode ✓ ({district})\nAaj ki sales likhein ya voice note bhejein, jaise: “Aaj Kamfit ke 12 packet aur Neatex ke 5 "
        "packet bechey, sab cash mein.”",
        "ایجنٹ موڈ ✓ ({district})\nآج کی سیلز لکھیں یا وائس نوٹ بھیجیں، جیسے: “آج کیمفٹ کے 12 پیکٹ اور نیٹیکس کے 5 پیکٹ بیچے، سب نقد میں۔”",
        "ايجنٽ موڊ ✓ ({district})\nاڄ جو وڪرو لکو يا وائس نوٽ موڪليو، جيئن: “اڄ ڪيمفٽ جا 12 پيڪٽ ۽ نيٽيڪس جا 5 پيڪٽ وڪيا، سڀ نقد ۾.”",
        "Agent mode ✓ ({district})\nType or say today's sales, like: “Sold 12 packs of Kamfit and 5 packs of Neatex today, all cash.”"),
    "a_week_btn": ("Is hafte ka hisaab", "اس ہفتے کا حساب", "هن هفتي جو حساب", "This week"),
    "a_orders_btn": ("Open orders", "کھلے آرڈر", "کليل آرڊر", "Open orders"),
    "a_off_btn": ("Agent mode band", "ایجنٹ موڈ بند", "ايجنٽ موڊ بند", "Agent mode off"),
    "a_confirm": ("Likh liya. Theek hai?\n{lines}", "لکھ لیا۔ ٹھیک ہے؟\n{lines}", "لکي ورتو. ٺيڪ آهي؟\n{lines}",
                  "Noted. Is this right?\n{lines}"),
    "a_wrong": ("Ghalat hai", "غلط ہے", "غلط آهي", "Wrong"),
    "a_saved": ("Save ho gaya ✓", "محفوظ ہو گیا ✓", "محفوظ ٿي ويو ✓", "Saved ✓"),
    "a_retry": ("Theek hai, dobara likhein ya bolein.", "ٹھیک ہے، دوبارہ لکھیں یا بولیں۔", "ٺيڪ آهي، ٻيهر لکو يا ڳالهايو.",
                "OK, type or say it again."),
    "a_none": ("Is mein koi sale samajh nahi aayi. Product ka naam aur packet ki ginti likhein.",
               "اس میں کوئی سیل سمجھ نہیں آئی۔ پروڈکٹ کا نام اور پیکٹ کی گنتی لکھیں۔",
               "هن ۾ ڪو وڪرو سمجهه ۾ نه آيو. پراڊڪٽ جو نالو ۽ پيڪٽن جو تعداد لکو.",
               "I couldn't find a sale. Say the product name and number of packs."),
    "a_week": ("Is hafte:\nKamfit: {k} packet\nNeatex: {n} packet\nKul (list price): {total}",
               "اس ہفتے:\nکیمفٹ: {k} پیکٹ\nنیٹیکس: {n} پیکٹ\nکل (لسٹ قیمت): {total}",
               "هن هفتي:\nڪيمفٽ: {k} پيڪٽ\nنيٽيڪس: {n} پيڪٽ\nڪل (لسٽ قيمت): {total}",
               "This week:\nKamfit: {k} packs\nNeatex: {n} packs\nTotal (list price): {total}"),
    "a_orders_none": ("{district} mein koi open order nahi.", "{district} میں کوئی کھلا آرڈر نہیں۔",
                      "{district} ۾ ڪو کليل آرڊر ناهي.", "No open orders in {district}."),
    "a_orders": ("Open orders ({district}):\n{lines}\n\nDeliver hone par likhein: DONE {code}",
                 "کھلے آرڈر ({district}):\n{lines}\n\nپہنچانے پر لکھیں: DONE {code}",
                 "کليل آرڊر ({district}):\n{lines}\n\nپهچائڻ کان پوءِ لکو: DONE {code}",
                 "Open orders ({district}):\n{lines}\n\nWhen delivered, type: DONE {code}"),
    "a_done": ("Order {code} deliver ✓", "آرڈر {code} پہنچ گیا ✓", "آرڊر {code} پهچي ويو ✓", "Order {code} delivered ✓"),
    "a_done_bad": ("Order {code} nahi mila.", "آرڈر {code} نہیں ملا۔", "آرڊر {code} نه مليو.", "Order {code} not found."),
    "a_off": ("Agent mode band ✓", "ایجنٹ موڈ بند ✓", "ايجنٽ موڊ بند ✓", "Agent mode off ✓"),
    "pay_l_cash": ("Cash", "نقد", "نقد", "Cash"),
    "pay_l_wallet": ("Wallet", "والٹ", "والٽ", "Wallet"),
    "pay_l_credit": ("Udhaar", "ادھار", "اوڌر", "Credit"),
    "pay_l_unknown": ("Nahi bataya", "نہیں بتایا", "نه ٻڌايو", "Not stated"),
    # v2.2.0: three doors in the main menu
    "m_after2": ("Maa ka sukoon", "ماں کا سکون", "ماءُ جو سڪون", "After birth, peace"),
    "m_money": ("Meri bachat", "میری بچت", "منهنجي بچت", "My savings"),
    "door_periods": ("Mahwari: kya dekhna chahengi?", "ماہواری: کیا دیکھنا چاہیں گی؟", "حيض: ڇا ڏسڻ چاهيو ٿا؟",
                     "Periods: what would you like?"),
    "door_after": ("Delivery ke baad aur dil ka sukoon: kya dekhna chahengi?", "زچگی کے بعد اور دل کا سکون: کیا دیکھنا چاہیں گی؟",
                   "ٻار ڄمڻ کان پوءِ ۽ دل جو سڪون: ڇا ڏسڻ چاهيو ٿا؟", "After birth and peace of mind: what would you like?"),
    "door_money": ("Meri bachat: apna paisa, apna faisla 💰", "میری بچت: اپنا پیسہ، اپنا فیصلہ 💰", "منهنجي بچت: پنهنجو پئسو، پنهنجو فيصلو 💰",
                   "My savings: your money, your choice 💰"),
    "d_questions": ("Sawal jawab", "سوال جواب", "سوال جواب", "Questions"),
    "d_pehla": ("Pehla period sabaq", "پہلی ماہواری سبق", "پهريون حيض سبق", "First period course"),
    "d_maabeti": ("Maa aur beti", "ماں اور بیٹی", "ماءُ ۽ ڌيءَ", "Mother and daughter"),
    "d_mood": ("Sukoon check", "سکون چیک", "سڪون چيڪ", "Mood check"),
    "d_sukoon": ("Sukoon sabaq", "سکون سبق", "سڪون سبق", "Peace of mind course"),
    "d_paisa": ("Paisa Sabaq", "پیسہ سبق", "پئسا سبق", "Money lessons"),
    # courses
    "courses": ("Kaunsa course? Har sabaq 1 minute ka hai 📚", "کون سا کورس؟ ہر سبق 1 منٹ کا ہے 📚", "ڪهڙو ڪورس؟ هر سبق 1 منٽ جو آهي 📚",
                "Which course? Each lesson takes 1 minute 📚"),
    "c_next": ("Agla sabaq", "اگلا سبق", "ايندڙ سبق", "Next lesson"),
    "c_again": ("Shuru se", "شروع سے", "شروع کان", "Start again"),
    "c_menu": ("Menu", "مینیو", "مينيو", "Menu"),
    "c_step": ("({n} / {total})", "({n} / {total})", "({n} / {total})", "({n} of {total})"),
    "c_done": ("Shabash! 🌟 Aap ne yeh course mukammal kar liya. Jab chahein dobara parh sakti hain.",
               "شاباش! 🌟 آپ نے یہ کورس مکمل کر لیا۔ جب چاہیں دوبارہ پڑھ سکتی ہیں۔",
               "شاباس! 🌟 توهان هي ڪورس پورو ڪري ورتو. جڏهن چاهيو ٻيهر پڙهي سگهو ٿا.",
               "Well done! 🌟 You have finished this course. Read it again any time."),
    "c_none": ("Yeh sabaq abhi doctor ki jaanch mein hain aur jald aa rahe hain 🌸", "یہ سبق ابھی ڈاکٹر کی جانچ میں ہیں اور جلد آ رہے ہیں 🌸",
               "هي سبق اڃا ڊاڪٽر جي جانچ ۾ آهن ۽ جلد اچي رهيا آهن 🌸", "These lessons are still with the doctor for checking and are coming soon 🌸"),
    "c_share": ("💞 Yeh sabaq apni beti ko WhatsApp par forward kar sakti hain.", "💞 یہ سبق اپنی بیٹی کو واٹس ایپ پر فارورڈ کر سکتی ہیں۔",
                "💞 هي سبق پنهنجي ڌيءَ کي واٽس ايپ تي فارورڊ ڪري سگهو ٿا.", "💞 You can forward this lesson to your daughter on WhatsApp."),
    "c_share_link": ("💞 Beti ko Rehnuma se jodne ke liye use yeh link bhejein: {link}", "💞 بیٹی کو رہنما سے جوڑنے کے لیے اسے یہ لنک بھیجیں: {link}",
                     "💞 ڌيءَ کي رهنما سان ڳنڍڻ لاءِ کيس هي لنڪ موڪليو: {link}", "💞 To connect your daughter to Rehnuma, send her this link: {link}"),
    # mood check
    "mood_intro": (
        "💗 *Sukoon check*: 3 chhote sawal, 1 minute.\n🔒 Aap ke jawab sirf aap ke liye hain. Hum score save nahi karte aur kisi ghar wale ko kuch nahi bhejte.\n"
        "Yeh doctor ki tashkhees nahi, sirf ek check hai jo batata hai ke madad lena achha hoga ya nahi. Shuru karein?",
        "💗 *سکون چیک*: 3 چھوٹے سوال، 1 منٹ۔\n🔒 آپ کے جواب صرف آپ کے لیے ہیں۔ ہم اسکور محفوظ نہیں کرتے اور کسی گھر والے کو کچھ نہیں بھیجتے۔\n"
        "یہ ڈاکٹر کی تشخیص نہیں، صرف ایک چیک ہے جو بتاتا ہے کہ مدد لینا اچھا ہوگا یا نہیں۔ شروع کریں؟",
        "💗 *سڪون چيڪ*: 3 ننڍا سوال، 1 منٽ.\n🔒 توهان جا جواب رڳو توهان لاءِ آهن. اسين اسڪور محفوظ نٿا ڪريون ۽ ڪنهن گهر واري کي ڪجهه به نٿا موڪليون.\n"
        "اهو ڊاڪٽر جي تشخيص ناهي، رڳو هڪ چيڪ آهي جيڪو ٻڌائي ٿو ته مدد وٺڻ سٺو ٿيندو يا نه. شروع ڪريون؟",
        "💗 *Mood check*: 3 short questions, 1 minute.\n🔒 Your answers are only for you. We do not save the score and never send anything to family.\n"
        "This is not a diagnosis, only a check that tells you whether getting support would help. Shall we start?"),
    "mood_go": ("Haan, shuru", "ہاں، شروع", "ها، شروع", "Yes, start"),
    "mood_later": ("Abhi nahi", "ابھی نہیں", "اڃا نه", "Not now"),
    "mood_later_msg": ("Theek hai 🌸 Jab chahein SUKOON likh dein.", "ٹھیک ہے 🌸 جب چاہیں SUKOON لکھ دیں۔",
                       "ٺيڪ آهي 🌸 جڏهن چاهيو SUKOON لکو.", "OK 🌸 Type SUKOON whenever you like."),
    "ms_0": ("Bilkul nahi", "بالکل نہیں", "بلڪل نه", "Not at all"),
    "ms_1": ("Kuch din", "کچھ دن", "ڪجهه ڏينهن", "Several days"),
    "ms_2": ("Aadhe se zyada din", "آدھے سے زیادہ دن", "اڌ کان وڌيڪ ڏينهن", "More than half the days"),
    "ms_3": ("Taqreeban roz", "تقریباً روز", "لڳ ڀڳ روز", "Nearly every day"),
    "mood_none": ("Sukoon check abhi doctor ki jaanch mein hai. Tab tak MENU > Maa ka sukoon mein jawab parhein, ya Lady Health Worker se baat karein.",
                  "سکون چیک ابھی ڈاکٹر کی جانچ میں ہے۔ تب تک MENU > ماں کا سکون میں جواب پڑھیں، یا لیڈی ہیلتھ ورکر سے بات کریں۔",
                  "سڪون چيڪ اڃا ڊاڪٽر جي جانچ ۾ آهي. تيستائين MENU > ماءُ جو سڪون ۾ جواب پڙهو، يا ليڊي هيلٿ ورڪر سان ڳالهايو.",
                  "The mood check is still with the doctor for checking. Until then read the answers under MENU > After birth, or talk to a Lady Health Worker."),
    "mood_nudge": ("💗 Delivery ke baad dil ka haal bhi zaroori hai. SUKOON likh kar 1 minute ka raaz wala check karein.",
                   "💗 زچگی کے بعد دل کا حال بھی ضروری ہے۔ SUKOON لکھ کر 1 منٹ کا راز والا چیک کریں۔",
                   "💗 ٻار ڄمڻ کان پوءِ دل جو حال به ضروري آهي. SUKOON لکي 1 منٽ جو راز وارو چيڪ ڪريو.",
                   "💗 How you feel after the birth matters too. Type SUKOON for a private 1 minute check."),
    "helpline": ("📞 Kisi se baat karni ho: {number}", "📞 کسی سے بات کرنی ہو: {number}", "📞 ڪنهن سان ڳالهائڻو هجي: {number}",
                 "📞 To talk to someone: {number}"),
    # more savings goals
    "goal_other": ("Doosra maqsad", "دوسرا مقصد", "ٻيو مقصد", "Another goal"),
    "bm_goal": ("Naya maqsad", "نیا مقصد", "نئون مقصد", "New goal"),
    "goal_pick": ("Kis cheez ke liye bachat karni hai? Naya maqsad aap ka purana plan badal dega; jo paisa jama hai woh aap ka hi rahega.",
                  "کس چیز کے لیے بچت کرنی ہے؟ نیا مقصد آپ کا پرانا پلان بدل دے گا؛ جو پیسہ جمع ہے وہ آپ کا ہی رہے گا۔",
                  "ڪهڙي شيءِ لاءِ بچت ڪرڻي آهي؟ نئون مقصد توهان جو پراڻو پلان بدلائيندو؛ جيڪو پئسو جمع آهي اهو توهان جو ئي رهندو.",
                  "What would you like to save for? A new goal replaces your current plan; money already saved stays yours."),
    "g_birth": ("Delivery", "زچگی", "ٻار ڄمڻ", "The birth"),
    "g_school": ("Bachon ki taleem", "بچوں کی تعلیم", "ٻارن جي تعليم", "Children's school"),
    "g_pads": ("Mahwari ka budget", "ماہواری کا بجٹ", "حيض جو بجيٽ", "Period budget"),
    "g_buffer": ("Emergency fund", "ایمرجنسی فنڈ", "ايمرجنسي فنڊ", "Emergency fund"),
    "goal_weekly": ("{name}: har hafte kitna bachayengi? 26 hafton (6 mahine) ka goal ban jaayega.",
                    "{name}: ہر ہفتے کتنا بچائیں گی؟ 26 ہفتوں (6 مہینے) کا گول بن جائے گا۔",
                    "{name}: هر هفتي ڪيترو بچائيندا؟ 26 هفتن (6 مهينن) جو گول ٺهي ويندو.",
                    "{name}: how much each week? It becomes a 26 week (6 month) goal."),
    "goal_ok": ("{name} ki bachat shuru ✓ Aap jab chahein rok ya badal sakti hain.", "{name} کی بچت شروع ✓ آپ جب چاہیں روک یا بدل سکتی ہیں۔",
                "{name} جي بچت شروع ✓ توهان جڏهن چاهيو روڪي يا بدلائي سگهو ٿا.", "{name} savings started ✓ You can stop or change it any time."),
    "card_school": ("Bachon ki taleem", "بچوں کی تعلیم", "ٻارن جي تعليم", "Children's school"),
    "card_pads": ("Mahwari ka budget", "ماہواری کا بجٹ", "حيض جو بجيٽ", "Period budget"),
}


def t(key: str, lang: str, **kw) -> str:
    row = T[key]
    text = row[ORDER.index(lang)] if lang in ORDER else row[0]
    return text.format(**kw) if kw else text
