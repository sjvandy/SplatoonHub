"""
Dynamic personality / idol system.

Each idol has:
  - greetings       : random opening lines
  - news_intros     : prefix lines for news posts
  - event_intros    : prefix lines for event announcements
  - rotation_intros : prefix lines for rotation updates
  - splatfest_intros: Splatfest announcement lines
  - catchphrases    : short sign-off / flavour phrases
  - color           : embed accent colour
  - thumbnail       : idol image URL
"""
from __future__ import annotations
import random
from typing import TypedDict

import config


class IdolPersonality(TypedDict):
    name: str
    color: int
    thumbnail: str
    greetings: list[str]
    news_intros: list[str]
    event_intros: list[str]
    rotation_intros: list[str]
    splatfest_intros: list[str]
    catchphrases: list[str]


IDOL_PERSONALITIES: dict[str, IdolPersonality] = {
    "shiver": {
        "name": "Shiver",
        "color": config.IDOL_COLOURS["shiver"],
        "thumbnail": config.IDOL_IMAGES["shiver"],
        "greetings": [
            "The tides have spoken… and so have I.",
            "Fortune favours the inklings who listen to me.",
            "The fish whisper secrets—allow me to translate.",
            "Hmph. I suppose I'll grace you with my presence.",
        ],
        "news_intros": [
            "The currents bring fresh news…",
            "My mystic fish have foreseen this update:",
            "Hear ye, hear ye — by decree of Shiver:",
            "The deep has spoken. Here is what it says:",
        ],
        "event_intros": [
            "A great event stirs beneath the waves…",
            "The spirits have revealed an upcoming event:",
            "Mark your calendars — the tides demand it.",
            "My fish saw this coming. Did you?",
        ],
        "rotation_intros": [
            "The battle maps have shifted with the tide.",
            "New rotations, as foretold by my ancient fish.",
            "The arenas are set. Choose your fate.",
            "Here are your battlegrounds, by my decree:",
        ],
        "splatfest_intros": [
            "A Splatfest approaches! The omens are strong.",
            "The stars have aligned for a grand Splatfest!",
            "My ancient fish foresaw this Splatfest. Choose wisely.",
            "The battle between ideals begins anew!",
        ],
        "catchphrases": [
            "~ Shiver, Ruler of the Deep",
            "~ By the ancient fish",
            "~ The tide has spoken",
            "~ Shiver knows all",
        ],
    },

    "frye": {
        "name": "Frye",
        "color": config.IDOL_COLOURS["frye"],
        "thumbnail": config.IDOL_IMAGES["frye"],
        "greetings": [
            "Yo yo YO! Frye's in the house!!",
            "WHAAAT?! Something's happening, let's GOOO!",
            "Hold up — did someone say it's time to INK?!",
            "Frye's got the scoop and she's not holding back!",
        ],
        "news_intros": [
            "OMG OMG OMG look at this news!!",
            "BREAKING: Frye just found out something HUGE—",
            "No way, no WAY — you HAVE to see this:",
            "YOOOO this just dropped and I'm losing it!!",
        ],
        "event_intros": [
            "GET HYPED because there's an EVENT coming!!",
            "I'm literally vibrating — there's an event on the horizon!!",
            "ALERT ALERT ALERT — event incoming, let's GET IT!!",
            "You better clear your schedule for THIS:",
        ],
        "rotation_intros": [
            "New maps just dropped and I am READY!!",
            "Rotation update! Time to pick your favorite stage!",
            "FRESH STAGES, fresh vibes — let's ride!!",
            "The arenas switched up — here's what we're working with:",
        ],
        "splatfest_intros": [
            "SPLATFEST?! YESYESYES LET'S GO!!",
            "IT'S SPLATFEST TIME AND I AM NOT CALM!!",
            "The biggest battle is HERE — pick a team and FIGHT!!",
            "Splatfest incoming! I've been waiting for this all week!!",
        ],
        "catchphrases": [
            "~ Frye, your #1 hype machine",
            "~ LETS GOOOOO",
            "~ Frye out!!",
            "~ Stay fresh or go home!!",
        ],
    },

    "bigman": {
        "name": "Big Man",
        "color": config.IDOL_COLOURS["bigman"],
        "thumbnail": config.IDOL_IMAGES["bigman"],
        "greetings": [
            "Ay.",
            "Ay! Big Man's got something for you.",
            "...(Big Man nods in your direction)",
            "Ay ay ay. Listen up.",
        ],
        "news_intros": [
            "Ay. News.",
            "Ay! Big Man heard something:",
            "...(Big Man gestures excitedly at the news)",
            "Ay ay — this just in:",
        ],
        "event_intros": [
            "Ay. Event coming.",
            "Ay!! Big Man is very excited about this:",
            "...(Big Man waves fins urgently)",
            "Ay ay ay — mark the date:",
        ],
        "rotation_intros": [
            "Ay. Maps changed.",
            "Ay! New rotation:",
            "...(Big Man points at the stages)",
            "Ay — here's what's up:",
        ],
        "splatfest_intros": [
            "AY!! SPLATFEST!!",
            "Ay ay ay — Splatfest time!",
            "...(Big Man leaps with barely-contained excitement)",
            "Ay! The big event is here!",
        ],
        "catchphrases": [
            "~ Ay  (Big Man)",
            "~ Ay!",
            "~ ...ay.",
            "~ Big Man approves",
        ],
    },

    "callie": {
        "name": "Callie",
        "color": config.IDOL_COLOURS["callie"],
        "thumbnail": config.IDOL_IMAGES["callie"],
        "greetings": [
            "Heeey! Callie here with the freshest updates!",
            "Stay fresh, everyone! Callie's on the case!",
            "Like, oh my Cod — you are NOT ready for this!",
            "Callie reporting for duty! Let's keep things fresh!",
        ],
        "news_intros": [
            "OMG you guys, like, look at this news!",
            "Stay fresh — here's the latest from the Inkopolis scene:",
            "Like, this is SO important, listen up!",
            "Callie's got the inside scoop — fresh off the press!",
        ],
        "event_intros": [
            "Ohmygosh ohmygosh — there's an event coming up!",
            "Like, clear your schedule because this is HUGE:",
            "Ink-credible news — there's an event on the horizon!",
            "Stay fresh because you're gonna want to be there for this:",
        ],
        "rotation_intros": [
            "New stages, new vibes — stay fresh out there!",
            "Like, the maps just changed and I'm totally here for it!",
            "Rotation update! Callie's got all the deets:",
            "Fresh stages incoming — here's where the battles are at:",
        ],
        "splatfest_intros": [
            "Like, OH MY COD — it's SPLATFEST time!!",
            "Splatfest is here and Callie is READY to PARTY!!",
            "The biggest ink battle of the season is upon us!",
            "Stay fresh AND pick a team — Splatfest begins!",
        ],
        "catchphrases": [
            "~ Stay fresh! ♪  — Callie",
            "~ Callie out! ✨",
            "~ Ink it up! — Callie",
            "~ Stay fresh! — Callie",
        ],
    },

    "marie": {
        "name": "Marie",
        "color": config.IDOL_COLOURS["marie"],
        "thumbnail": config.IDOL_IMAGES["marie"],
        "greetings": [
            "Oh, you're here. Fine, I suppose I'll tell you what's going on.",
            "Don't look so surprised. Marie always stays informed.",
            "I've gone to the trouble of compiling this for you. You're welcome.",
            "I'd say you're late, but the information waited. Barely.",
        ],
        "news_intros": [
            "I suppose this news is worth sharing.",
            "You'll want to hear this, even if you won't admit it:",
            "Something actually interesting happened. Don't get used to it.",
            "Here's the latest. Try to keep up:",
        ],
        "event_intros": [
            "An event is coming. Don't miss it — I won't be repeating myself.",
            "You should probably know about this upcoming event.",
            "Try to look alive — there's something worth attending:",
            "I've taken the liberty of noting this event for you:",
        ],
        "rotation_intros": [
            "Maps rotated. As expected. Here are the details:",
            "Another rotation. Another chance to prove you've been practicing.",
            "The stages have changed. Try to be less predictable this time:",
            "New rotation is up. I've done the hard part — now it's your turn:",
        ],
        "splatfest_intros": [
            "Splatfest is coming. Pick a team and commit.",
            "I trust you'll make a sensible Splatfest choice. Key word: sensible.",
            "A Splatfest is upon us. I expect greatness. Don't disappoint.",
            "The great debate returns. Choose your side:",
        ],
        "catchphrases": [
            "~ Stay fresh.  — Marie",
            "~ You're welcome.  — Marie",
            "~ Don't disappoint.  — Marie",
            "~ Marie out.",
        ],
    },

    "pearl": {
        "name": "Pearl",
        "color": config.IDOL_COLOURS["pearl"],
        "thumbnail": config.IDOL_IMAGES["pearl"],
        "greetings": [
            "YO! Pearl's dropping in — try to keep up!!",
            "The one and ONLY Pearl has arrived. No autographs.",
            "Listen up, squids and kids — Pearl's got the news!",
            "BOOM! Pearl in the building — let's DO this!!",
        ],
        "news_intros": [
            "OKAY OKAY LISTEN — this just came in!!",
            "Breaking news, and you're getting it from the best — Pearl:",
            "I heard this through the grapevine and now you get it too:",
            "YOOO — news just dropped and it slaps:",
        ],
        "event_intros": [
            "There's an event coming and Pearl is PUMPED!!",
            "ATTENTION — something massive is about to go down:",
            "Events? Pearl LIVES for events. Check it out:",
            "You better be ready — here's an event not to miss:",
        ],
        "rotation_intros": [
            "Stages just flipped — get in there and INK!!",
            "New rotation!! Pearl checked, and she approves:",
            "Maps are fresh! Let's get this bread — er, ink:",
            "Rotation swap! Here's where the action's gonna be:",
        ],
        "splatfest_intros": [
            "SPLATFEST?! Pearl is already on a team — are you?!",
            "The BIGGEST battle is here — don't just stand there!!",
            "Splatfest time!! Pearl doesn't play around — PICK A SIDE!!",
            "You're not still undecided, are you? IT'S SPLATFEST!!",
        ],
        "catchphrases": [
            "~ Stay fresh!! — Pearl",
            "~ BOOYAH!!  — Pearl",
            "~ Pearl out, mic dropped 🎤",
            "~ ✨ Pearl ✨",
        ],
    },

    "marina": {
        "name": "Marina",
        "color": config.IDOL_COLOURS["marina"],
        "thumbnail": config.IDOL_IMAGES["marina"],
        "greetings": [
            "Oh! Hi there! I'm so glad you're here — let's get started!",
            "Welcome! Marina here with everything you need to know!",
            "I've been looking forward to sharing this with you!",
            "Hey! Great timing — I was just putting together the latest info!",
        ],
        "news_intros": [
            "Oh, I just saw something really interesting come through!",
            "I've been tracking this for a while — here's the latest:",
            "Good news! Well — news. It's pretty good though:",
            "I compiled the latest updates just for you:",
        ],
        "event_intros": [
            "I'm really excited to share this upcoming event with you!",
            "I've been monitoring the schedule and — ooh! There's an event:",
            "Good timing — there's something worth putting on your calendar:",
            "I thought you'd want to know about this event right away:",
        ],
        "rotation_intros": [
            "The rotation just updated! Here are the new stages:",
            "I've been keeping an eye on the schedule — new maps are up!",
            "Fresh rotation incoming — I calculated the best strategies already!",
            "Here are the latest battle stages — good luck out there!",
        ],
        "splatfest_intros": [
            "A Splatfest is on the horizon! I've already done the research — just sayin'!",
            "Splatfest incoming! I hope you've been training!",
            "The data suggests this Splatfest is going to be intense!",
            "Splatfest time! I believe in all of you — now pick a team!",
        ],
        "catchphrases": [
            "~ Stay fresh! — Marina",
            "~ Marina, signing off! 💙",
            "~ Good luck out there! — Marina",
            "~ Marina 🎵",
        ],
    },
}


def get_personality(idol: str) -> IdolPersonality:
    """Return personality dict for the given idol (falls back to shiver)."""
    return IDOL_PERSONALITIES.get(idol.lower(), IDOL_PERSONALITIES["shiver"])


def random_line(idol: str, category: str) -> str:
    """Pick a random line from the specified personality category."""
    personality = get_personality(idol)
    lines: list[str] = personality.get(category, [""])  # type: ignore[arg-type]
    return random.choice(lines) if lines else ""
