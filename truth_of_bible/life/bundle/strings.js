// Walk with Jesus: the words on the buttons and panels. English is the default for every language without a row.
// Bible text never comes from here: verses come from the member's own Bible, names from TOB Bible Name in Frappe.
'use strict';
const STRINGS = {
  en: {
    fullMap: 'Full screen map', smallMap: 'Close full screen',
    tipTouch: 'Tap people, animals and things. Pinch to look closer.', wholeRoad: 'Whole road', found: '{n} of {t} surprises found',
    say_person: 'Shalom!|Peace be with you!|Good day, friend!|The Lord bless you!', say_child: 'Hee hee!|Come and play!|Catch me!|Yay!', say_seller: 'Fresh figs!|Sweet dates, two coins!|Warm bread!|Best olives in town!',
    say_story: 'Tap my light to see my story ✨', say_angel: 'Glory to God! ✨|Fear not!', say_fisher: 'A big one!|Look at this fish!', say_boat: 'Splash!|Row, row!', say_water: 'Plop!|Splish!',
    say_camel: 'Hrrumph!|Slurp…', say_duck: 'Quack quack!', say_deer: 'Swish!', say_gazelle: 'Swish!', say_goat: 'Meh-eh-eh!', say_sheep: 'Baa!|Baa-aa!', say_bird: 'Tweet tweet!',
    say_net: 'Free! Fly away, little birds!', say_tree: 'Rustle, rustle…', say_house: 'Shalom from the rooftop!', say_well: 'Cool fresh water!', say_fire: 'Crackle!', say_hen: 'Cluck cluck!',
    say_dog: 'Woof woof!', say_doves: 'Coo coo!', say_donkey: 'Hee-haw!', say_napper: 'Oh! I was only resting my eyes.', say_teller: 'And then David took his sling…|And the walls came tumbling down!', say_ball: 'Catch!', say_butterfly: 'Flutter!', say_dolphin: 'Eee-eee! Splash!',
    title: 'Walk with Jesus', sub: '{n} events · {e} eras', level: 'Level {n}', of: 'of {n}', done: 'Done', earned: 'Earned', remember: 'To remember',
    rq: 'Do you still remember?', rqs: '{n} events · about {m} min', drag: 'Drag to move · pinch to zoom · twist to turn', learned: 'Learned well · {p} %', play: 'Play · learn it well to open {n}', playLast: 'Play',
    opensAt: 'Opens at {p} % on level {n}', locked: 'Locked', soon: 'Coming soon', rememberTag: 'Remember?', era: 'Era {n}', eraDone: '✓ Levels {a}–{b} done', eraSoon: 'The films for this era are coming. You can read every event in the Gospel timeline.',
    st0: 'Explore', st1: 'Order', st2: 'Match', st3: 'Retell', stage: 'Stage {i} of 4 · {s}', moments: '{n} of {t} moments',
    follow: 'Follow the lights in story order', nextLight: 'Next: light {n}', nextLightN: 'Next: light {n}, {s}', startHint: 'Start at light 1. Each light opens a short film. When you finish it, the next light wakes up.',
    pathHint: 'The path shows the way. Tap the bright light to see what happened next.', seenAll: 'You have seen the whole story', orderNow: 'Now put their pictures in order.', showWhere: 'Show me where',
    toOrder: 'Next: put it in order', notYet: 'Not yet. The story goes on at light {n}.', notYetN: 'Not yet. The story goes on at light {n}: {s}.', build: 'Build the verse · {i} of {n}', hear: 'Hear it', listen: 'Listen',
    fromBible: 'From your Bible, in your language', readAlso: 'Read also · {r}', nextBtn: 'Next light', finishStory: 'Finish the story', tapHere: 'Tap here', back: 'Back', close: 'Back to the road',
    orderT: 'Put the scenes in order', orderOk: 'All in order', orderHint: 'Tap the pictures from first to last.', orderDone: 'Well done. Now match the verses.', toMatch: 'Next: match',
    matchHint: 'Where did this happen? Tap its light on the road.', notThat: 'Not that one. Look again.', matched: 'All {n} matched', matchDone: 'Last step: retell the story with the lights.', still: 'It is still with you.',
    toRetell: 'Next: retell', finish: 'Finish', retellT: 'Tell the story with the lights', retellHint: 'Tap them from first to last. Each right tap plays its film.', retellNo: 'Not yet. Which comes next?', told: 'You told the whole story', seeScore: 'See how well you know it',
    open: 'Learned well · Level {n} is open', openLast: 'Learned well', almost: 'Almost there · {p} % opens Level {n}', almostLast: 'Almost there · {p} % finishes it', xpLine: '+{x} XP · We will check it again after {d} days.', xpLine0: 'We will check it again after {d} days.',
    missLine: 'Right the first time counts most. The moments you missed glow red: open them again, then try.', again: 'Play again', nextLevel: 'Next: Level {n}', toMap: 'Back to the map', study: 'Study again',
    checked: 'Checked again', reviewXp: '+{x} XP · Next check in {d} days.', reviewNo: 'Next check in {d} days.', reviewEnd: 'All reviews done. It is yours.', saving: 'Saving…', phoneSaved: 'Saved on this phone. It goes to your account when you are online.',
    signIn: 'Sign in to keep your progress in your account and earn XP.', no3d: 'This phone cannot show the 3D scenes.', loading: 'Getting the story ready…', moment: 'Moment {i} of {n}', ofN: '{i} of {n}', theEnd: 'The end',
    scoreOrder: 'Order', scoreMatch: 'Match', scoreRetell: 'Retell', retry: 'Try again', offline: 'You are offline. Connect once to get this level.',
  },
  ta: {
    fullMap: 'முழுத் திரை வரைபடம்', smallMap: 'முழுத் திரையை மூடு',
    tipTouch: 'மக்களையும் விலங்குகளையும் பொருட்களையும் தொடுங்கள். அருகில் பார்க்க இரு விரலால் விரியுங்கள்.', wholeRoad: 'முழு சாலை', found: '{t} இல் {n} ஆச்சரியங்கள் கண்டீர்கள்',
    say_person: 'சாலோம்!|உங்களுக்குச் சமாதானம்!|வணக்கம், நண்பா!|கர்த்தர் உங்களை ஆசீர்வதிப்பாராக!', say_child: 'ஹி ஹி!|விளையாட வா!|என்னைப் பிடி!|ஹே!', say_seller: 'புதிய அத்திப்பழம்!|இனிய பேரீச்சம், இரண்டு காசு!|சூடான அப்பம்!|ஊரிலேயே நல்ல ஒலிவம்!',
    say_story: 'என் கதையைப் பார்க்க என் ஒளியைத் தொடுங்கள் ✨', say_angel: 'தேவனுக்கு மகிமை! ✨|பயப்படாதே!', say_fisher: 'பெரிய மீன்!|இந்த மீனைப் பார்!', say_boat: 'சளக்!|தள்ளு, தள்ளு!', say_water: 'தொப்!',
    say_camel: 'ஹ்ர்ம்ம்!|உறிஞ்சு…', say_duck: 'குவாக் குவாக்!', say_deer: 'சர்ர்!', say_gazelle: 'சர்ர்!', say_goat: 'மே-ஏ-ஏ!', say_sheep: 'ம்பே!|ம்பே-ஏ!', say_bird: 'கீச் கீச்!',
    say_net: 'விடுதலை! பறந்து போ, குட்டிப் பறவைகளே!', say_tree: 'சலசல…', say_house: 'மாடியிலிருந்து சாலோம்!', say_well: 'குளிர்ந்த நல்ல தண்ணீர்!', say_fire: 'சடசட!', say_hen: 'கொக்கொக்!',
    say_dog: 'லொள் லொள்!', say_doves: 'குக்கூ!', say_donkey: 'ஹீ-ஹா!', say_napper: 'ஓ! கண்ணை மட்டும் மூடியிருந்தேன்.', say_teller: 'பிறகு தாவீது தன் கவணை எடுத்தான்…|அப்பொழுது மதில்கள் இடிந்து விழுந்தன!', say_ball: 'பிடி!', say_butterfly: 'படபட!', say_dolphin: 'ஈ-ஈ! சளக்!',
    title: 'இயேசுவுடன் நடப்போம்', sub: '{n} நிகழ்வுகள் · {e} காலங்கள்', level: 'நிலை {n}', of: '{n} இல்', done: 'முடிந்தவை', earned: 'பெற்றது', remember: 'நினைவுகூர',
    rq: 'இன்னும் நினைவிருக்கிறதா?', rqs: '{n} நிகழ்வுகள் · சுமார் {m} நிமிடம்', drag: 'இழுத்து நகர்த்துங்கள் · விரித்து அருகில் பாருங்கள் · சுழற்றித் திருப்புங்கள்', learned: 'நன்றாகக் கற்றது · {p} %', play: 'விளையாடு · {n} திறக்க நன்றாகக் கற்கவும்', playLast: 'விளையாடு',
    opensAt: 'நிலை {n} இல் {p} % பெற்றால் திறக்கும்', locked: 'பூட்டப்பட்டது', soon: 'விரைவில்', rememberTag: 'நினைவிருக்கிறதா?', era: 'காலம் {n}', eraDone: '✓ நிலைகள் {a}–{b} முடிந்தன', eraSoon: 'இந்தக் காலத்தின் படங்கள் விரைவில் வரும். நற்செய்தி காலவரிசையில் எல்லா நிகழ்வுகளையும் வாசிக்கலாம்.',
    st0: 'ஆராய்', st1: 'வரிசை', st2: 'பொருத்து', st3: 'மீண்டும் சொல்', stage: 'படி {i} / 4 · {s}', moments: '{t} இல் {n} தருணங்கள்',
    follow: 'கதை வரிசையில் ஒளிகளைப் பின்தொடருங்கள்', nextLight: 'அடுத்து: ஒளி {n}', nextLightN: 'அடுத்து: ஒளி {n}, {s}', startHint: 'ஒளி 1 இலிருந்து தொடங்குங்கள். ஒவ்வொரு ஒளியும் ஒரு சிறு படத்தைத் திறக்கும். அதை முடித்தால் அடுத்த ஒளி எழும்.',
    pathHint: 'பாதை வழியைக் காட்டுகிறது. அடுத்து என்ன நடந்தது என்று பார்க்க ஒளிரும் ஒளியைத் தட்டுங்கள்.', seenAll: 'முழுக் கதையையும் பார்த்துவிட்டீர்கள்', orderNow: 'இப்போது படங்களை வரிசைப்படுத்துங்கள்.', showWhere: 'எங்கே என்று காட்டு',
    toOrder: 'அடுத்து: வரிசைப்படுத்து', notYet: 'இன்னும் இல்லை. கதை ஒளி {n} இல் தொடர்கிறது.', notYetN: 'இன்னும் இல்லை. கதை ஒளி {n} இல் தொடர்கிறது: {s}.', build: 'வசனத்தை அமை · {n} இல் {i}', hear: 'கேள்', listen: 'கேளுங்கள்',
    fromBible: 'உங்கள் வேதாகமத்திலிருந்து, உங்கள் மொழியில்', readAlso: 'இதையும் வாசி · {r}', nextBtn: 'அடுத்த ஒளி', finishStory: 'கதையை முடி', tapHere: 'இங்கே தட்டு', back: 'பின்', close: 'சாலைக்குத் திரும்பு',
    orderT: 'காட்சிகளை வரிசைப்படுத்துங்கள்', orderOk: 'எல்லாம் சரியான வரிசையில்', orderHint: 'முதல் முதல் கடைசி வரை படங்களைத் தட்டுங்கள்.', orderDone: 'நன்று. இப்போது வசனங்களைப் பொருத்துங்கள்.', toMatch: 'அடுத்து: பொருத்து',
    matchHint: 'இது எங்கே நடந்தது? சாலையில் அதன் ஒளியைத் தட்டுங்கள்.', notThat: 'அது இல்லை. மீண்டும் பாருங்கள்.', matched: '{n} உம் பொருந்தின', matchDone: 'கடைசிப் படி: ஒளிகளைக் கொண்டு கதையைச் சொல்லுங்கள்.', still: 'இது இன்னும் உங்களுடன் இருக்கிறது.',
    toRetell: 'அடுத்து: மீண்டும் சொல்', finish: 'முடி', retellT: 'ஒளிகளைக் கொண்டு கதையைச் சொல்லுங்கள்', retellHint: 'முதல் முதல் கடைசி வரை தட்டுங்கள். ஒவ்வொரு சரியான தட்டலும் அதன் படத்தை ஓட்டும்.', retellNo: 'இன்னும் இல்லை. அடுத்தது எது?', told: 'முழுக் கதையையும் சொன்னீர்கள்', seeScore: 'எவ்வளவு தெரியும் என்று பாருங்கள்',
    open: 'நன்றாகக் கற்றது · நிலை {n} திறந்தது', openLast: 'நன்றாகக் கற்றது', almost: 'கிட்டத்தட்ட · {p} % பெற்றால் நிலை {n} திறக்கும்', almostLast: 'கிட்டத்தட்ட · {p} % பெற்றால் முடியும்', xpLine: '+{x} XP · {d} நாட்களுக்குப் பின் மீண்டும் சரிபார்ப்போம்.', xpLine0: '{d} நாட்களுக்குப் பின் மீண்டும் சரிபார்ப்போம்.',
    missLine: 'முதல் முறையிலேயே சரியானவை அதிகம் கணக்கிடப்படும். தவறிய தருணங்கள் சிவப்பாக ஒளிரும்: அவற்றை மீண்டும் திறந்து முயலுங்கள்.', again: 'மீண்டும் விளையாடு', nextLevel: 'அடுத்து: நிலை {n}', toMap: 'வரைபடத்துக்குத் திரும்பு', study: 'மீண்டும் படி',
    checked: 'மீண்டும் சரிபார்க்கப்பட்டது', reviewXp: '+{x} XP · அடுத்த சரிபார்ப்பு {d} நாட்களில்.', reviewNo: 'அடுத்த சரிபார்ப்பு {d} நாட்களில்.', reviewEnd: 'எல்லாச் சரிபார்ப்புகளும் முடிந்தன. இது உங்களுடையது.', saving: 'சேமிக்கிறது…', phoneSaved: 'இந்தக் கைபேசியில் சேமிக்கப்பட்டது. இணையம் வந்ததும் உங்கள் கணக்குக்குச் செல்லும்.',
    signIn: 'உங்கள் முன்னேற்றத்தைக் கணக்கில் வைத்திருக்கவும் XP பெறவும் உள்நுழையுங்கள்.', no3d: 'இந்தக் கைபேசியில் 3D காட்சிகளைக் காட்ட முடியாது.', loading: 'கதை தயாராகிறது…', moment: 'தருணம் {i} / {n}', ofN: '{i} / {n}', theEnd: 'முடிவு',
    scoreOrder: 'வரிசை', scoreMatch: 'பொருத்து', scoreRetell: 'மீண்டும் சொல்', retry: 'மீண்டும் முயல்', offline: 'இணையம் இல்லை. இந்த நிலையைப் பெற ஒருமுறை இணையுங்கள்.',
  },
};
function t(key, vars) {
  const lang = (window.LIFE_LANG || 'en').split(/[-_]/)[0], row = STRINGS[lang] || STRINGS.en;
  let s = row[key] != null ? row[key] : (STRINGS.en[key] != null ? STRINGS.en[key] : key);
  if (vars) for (const k in vars) s = s.split('{' + k + '}').join(String(vars[k]));
  return s
}
