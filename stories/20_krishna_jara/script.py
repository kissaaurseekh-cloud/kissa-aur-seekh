# LENGTH TEST (Akshita, 8 Dec 2026): ~40-45 s version of the v3 Short (YouTube's channel assistant suggested 45-60 s;
# we test it on one strong topic and compare with the 20-25 s Shorts before changing the format).
# Same v3 rules otherwise: hook question from frame 1, no setup, one line per scene, ONE spoken seekh line,
# SILENT ~1.2 s Subscribe outro that loops back to the hook.
# F = narrator. Katha: Mahabharat, Stri Parva (Gandhari's curse, Krishna accepts it) + Mausal Parva (the Yadavas
# destroy each other at Prabhas; Krishna in yoga in the forest; the hunter Jara takes his foot for a deer;
# Krishna comforts him and returns to his dham). "Jara was Bali in his previous birth" is a tradition -> maana jaata hai.
SCENES = [
 ("hook", [("F","भगवान कृष्ण को तीर किसने मारा?")]),
 ("gandhari", [("F","महाभारत के बाद, सौ पुत्र खो चुकी गांधारी, कृष्ण के सामने आईं।")]),
 ("shrap", [("F","और श्राप दिया, छत्तीस साल बाद, तुम्हारा कुल भी आपस में लड़कर मिट जाएगा!")]),
 ("smile", [("F","कृष्ण ने श्राप रोका नहीं, बस मुस्कुराकर स्वीकार कर लिया।")]),
 ("yadav", [("F","छत्तीस साल बाद, यदुवंशी सचमुच आपस में लड़कर मिट गए।")]),
 ("van", [("F","तब कृष्ण, अकेले जंगल में, एक पेड़ के नीचे ध्यान में बैठ गए।")]),
 ("teer", [("F","दूर से जरा नाम के शिकारी ने, उनके पैर को हिरण समझा, और तीर चला दिया!")]),
 ("kshama", [("F","जरा रो पड़ा, पर कृष्ण ने मुस्कुराकर उसे माफ़ कर दिया।")]),
 ("bali", [("F","माना जाता है, जरा पिछले जन्म में बाली था, जिसे राम ने छिपकर बाण मारा था!")]),
 ("dham", [("F","भगवान ने भी कर्म का हिसाब चुकाया, और अपने धाम लौट गए।")]),
 ("lesson", [("F","कर्म का हिसाब, भगवान भी नहीं टालते।")]),
 ("outro", []),
]
