# Deepseek, GPT 4o, Gemini, Azure AI Service (phi)????, MEta LLama, Grok? there's also one called claude
import re
from typing import Literal

from diplomacy.engine.renderer import Renderer
from pydantic import create_model
from diplomacy import Game as Splingus_Splongus
from gtts import gTTS
import pyttsx3
import requests
import random
import json
from enum import Enum
from pygame import mixer
from time import sleep, time
from os import environ
from openai import OpenAI
from pydantic import BaseModel, Field
from types import SimpleNamespace
import threading
import asyncio
from openai import AsyncOpenAI, OpenAIError

from flask_app import *

mixer.init()


class Country(Enum):
    AUSTRIA = "AUSTRIA"
    ENGLAND = "ENGLAND"
    FRANCE = "FRANCE"
    GERMANY = "GERMANY"
    ITALY = "ITALY"
    RUSSIA = "RUSSIA"
    TURKEY = "TURKEY"


class Message(BaseModel):
    to: list[Country]
    body: str


class Discussion(BaseModel):
    messages: list[Message]
    turn_readiness: float = Field(
        description="A confidence interval between 0 and 1 on how confident you are that you have finished discussion and are ready to move on")


class Retreat(BaseModel):
    destination: str = Field(description="Map tile this unit should retreat to, or DISBAND to delete it")


class MessageWithSender:
    sender = None
    to = []
    body = ""

    def __init__(self, message, sender):
        self.to = message.to
        self.body = message.body
        self.sender = sender

    def __str__(self):
        out = "Message from " + self.sender + " to " + self.to[0].value
        if len(self.to) > 1:
            out += " cc "
            for i in range(1, len(self.to)):
                out += self.to[i].value + ", "
            out = out[:-2]
        out += " reads:\n"
        out += self.body
        out += "|\n"
        return out


class Voice:
    # SE_API_KEY =
    RE_TILES = None
    AVAILABLE = {
        'AUSTRIA': [('streamElements', 'Michael'), ('streamElements', 'Karsten'), ('streamElements', 'Szabolcs'),
                    ('streamElements', 'hu-HU-Wavenet-A'), ('gTTS', 'hu hu')],
        'AUSTRIA_at': [('streamElements', 'Michael'), ('streamElements', 'Karsten')],
        'AUSTRIA_hu': [('streamElements', 'Szabolcs'), ('streamElements', 'hu-HU-Wavenet-A'), ('gTTS', 'hu hu')],
        'ENGLAND': [('streamElements', 'Sean'), ('gTTS', 'en co.uk'), ('streamElements', 'Emma'),
                    ('streamElements', 'Geraint'), ('streamElements', 'Amy'), ('streamElements', 'en-GB-Wavenet-A'),
                    ('streamElements', 'en-GB-Wavenet-B')],
        'FRANCE': [('streamElements', 'Mathieu'), ('streamElements', 'Celine'), ('streamElements', 'Chantal'),
                   ('streamElements', 'Guillaume'), ('streamElements', 'fr-CA-Standard-A'),
                   ('streamElements', 'fr-CA-Standard-B'), ('streamElements', 'fr-CA-Standard-C'),
                   ('streamElements', 'fr-CA-Standard-D'), ('streamElements', 'fr-FR-Wavenet-A'),
                   ('streamElements', 'fr-FR-Wavenet-B'), ('gTTS', 'fr fr'), ('gTTS', 'fr ca')],
        'GERMANY': [('streamElements', 'Hans'), ('streamElements', 'Marlene'), ('streamElements', 'Vicki'),
                    ('streamElements', 'de-DE-Wavenet-B'), ('streamElements', 'de-DE-Wavenet-A'), ('gTTS', 'de de')],
        'ITALY': [('streamElements', 'Carla'), ('streamElements', 'Bianca'), ('streamElements', 'Giorgio'),
                  ('streamElements', 'it-IT-Wavenet-A'), ('streamElements', 'it-IT-Wavenet-C'),
                  ('streamElements', 'it-IT-Wavenet-D'), ('gTTS', 'it it')],
        'RUSSIA': [('streamElements', 'Maxim'), ('streamElements', 'Tatyana'), ('streamElements', 'ru-RU-Wavenet-A'),
                   ('streamElements', 'ru-RU-Wavenet-B'), ('streamElements', 'ru-RU-Wavenet-C'),
                   ('streamElements', 'ru-RU-Wavenet-D'), ('gTTS', 'ru ru')],
        'TURKEY': [('streamElements', 'Filiz'), ('streamElements', 'tr-TR-Wavenet-A'),
                   ('streamElements', 'tr-TR-Wavenet-B'), ('streamElements', 'tr-TR-Wavenet-C'),
                   ('streamElements', 'tr-TR-Wavenet-D'), ('streamElements', 'tr-TR-Wavenet-E'), ('gTTS', 'tr com.tr')],
        'Misc': [('pyttsx', 0), ('pyttsx', 1), ('streamElements', 'Heather'), ('streamElements', 'Linda'),
                 ('streamElements', 'Raveena'), ('streamElements', 'Salli'), ('streamElements', 'Kimberly'),
                 ('streamElements', 'Kendra'), ('streamElements', 'Joanna'), ('streamElements', 'Ivy'),
                 ('streamElements', 'Matthew'), ('streamElements', 'Justin'), ('streamElements', 'Joey'),
                 ('streamElements', 'Nicole'), ('streamElements', 'Russell'), ('streamElements', 'Brian'),
                 ('streamElements', 'en-US-Wavenet-A'), ('streamElements', 'en-US-Wavenet-B'),
                 ('streamElements', 'en-US-Wavenet-C'), ('streamElements', 'en-US-Wavenet-D'),
                 ('streamElements', 'en-US-Wavenet-E'), ('streamElements', 'en-US-Wavenet-F'),
                 ('streamElements', 'en-AU-Wavenet-A'), ('streamElements', 'en-AU-Wavenet-B'),
                 ('streamElements', 'en-AU-Wavenet-C'), ('streamElements', 'en-AU-Wavenet-D'),
                 ('streamElements', 'en-AU-Standard-D'), ('gTTS', 'en com.au'), ('gTTS', 'en ca'), ('gTTS', 'en co.nz'),
                 ('gTTS', 'en co.in')]}
    service = None
    name = None

    def __init__(self, service, name):
        self.service = service
        self.name = name
        if service == "pyttsx":
            self.xEngine = pyttsx3.init()
            self.xEngine.setProperty('voice', self.xEngine.getProperty('voices')[self.name].id)
        if service == "gTTS":
            name = name.split(" ")
            self.lang = name[0]
            self.tld = name[1]

    def __repr__(self):
        return '{"service": "' + self.service + '", "name": "' + self.name + '"}'

    CLEAN_RE = "[af]?(\s|^|\.|,|;)[a-z]{3}(\s|$)"

    @staticmethod
    def clean(txt):
        return txt
        '''if not Voice.RE_TILES:
            Voice.RE_TILES = " (" + "".join((t + "|" if len(t) == 3 else "") for t in board.keys()) + ") "
            Voice.RE_UNIT_TILES = re.compile("([af])" + Voice.RE_TILES)
            Voice.RE_TILES = re.compile(Voice.RE_TILES)'''

        txt = txt.lower()
        txt = txt.replace("stp_sc", "stp")
        txt = txt.replace("stp_nc", "stp")
        txt = txt.replace("spa_sc", "spa")
        txt = txt.replace("spa_nc", "spa")
        txt = txt.replace("bul_sc", "bul")
        txt = txt.replace("bul_ec", "bul")
        txt = txt.replace("->", "to")
        txt = txt.replace(" - ", " to ")

        three_letter_words = []
        indexes = []
        while match := re.search(Voice.CLEAN_RE, txt):
            i = match.span()[0]
            if txt[i:i + 2] in ["a ", "f "]:
                txt = txt[:i] + ("army" if txt[i:i + 2] == "a " else "fleet" if txt[i:i + 2] == "f " else txt[i]) + txt[
                                                                                                                    i + 1:]
            else:
                if txt[i] in [" ", "\n"]:
                    i += 1
                try:
                    txt = txt[:i] + board[txt[i: i + 3]].name + txt[i + 3:]
                except KeyError:
                    indexes.append(i)
                    three_letter_words.append(txt[i: i + 3])
                    txt = txt[:i] + txt[i + 3:]
        for j in range(len(indexes)):
            i = indexes[j]
            txt = txt[:i] + three_letter_words[j] + txt[i:]

        '''while match := re.search(Voice.RE_TILES, txt):
            i = match.span()[0]
            txt = txt[:i + 1] + board[txt[i + 1: i + 4]].name + txt[i + 4:]'''
        return txt

    def say(self, txt):
        txt = self.clean(txt)
        if self.service == "streamElements":
            response = requests.get("https://api.streamelements.com/kappa/v2/speech",
                                    params={"voice": self.name, "text": txt})  # ,"Authorization":})
            fo = open("generated_audio.wav", "wb")
            fo.write(response.content)
            fo.close()
            self.pyGamePlay()
        elif self.service == "gTTS":
            gResult = gTTS(txt, lang=self.lang, tld=self.tld)
            gResult.save("generated_audio.wav")
            self.pyGamePlay()
        elif self.service == "pyttsx":
            self.xEngine.say(txt)
            self.xEngine.runAndWait()

    def pyGamePlay(self):
        sound = mixer.Sound("generated_audio.wav")
        channel = sound.play()
        while channel.get_busy():
            sleep(0.2)


class Player(SimpleNamespace):
    ui = False
    country = ""
    message_queue = []
    orders = None

    def __init__(self, country, ui=False):
        super().__init__()
        self.country = country
        self.ui = ui

    def prompt(self, message):
        raise NotImplementedError

    def submitted(self):
        return self.orders == ""

    def system_message(self, message):
        if self.ui:
            socketio.emit("add_press", {"type": "banner", "text": message})


class Game(Splingus_Splongus):
    def unit_location_str(self):
        return "Units are located as follows: " + str({
            power_name: power.units
            for power_name, power in self.powers.items()
        })

    def supply_control_str(self):
        supply = "Control of supply centres is as follows: "
        scs = self.map.centers
        owned_scs = {sc for power in scs.values() for sc in power}
        scs["NEUTRAL"] = set(self.map.scs) - owned_scs
        return supply + str(scs)

    def board_state(self):
        return self.unit_location_str() + "\n" + self.supply_control_str()

    def start_turn(self):
        return f"The current phase is {self.phase.lower()}|\n{self.board_state()}\n" + (
            "Units on supply centres at this end of this turn will capture them.\n" if self.phase[:4] == "FALL" else "")


STARTING_HOME_PROVINCES = {
    'AUSTRIA': ['BOH', 'TYR', 'GAL'],
    'ENGLAND': ['CLY', 'YOR', 'WAL'],
    'FRANCE': ['PIC', 'BUR', 'GAS'],
    'GERMANY': ['RUH', 'PRU', 'SIL'],
    'ITALY': ['PIE', 'TUS', 'APU'],
    'RUSSIA': ['FIN', 'LVN', 'UKR'],
    'TURKEY': ['ARM', 'SYR'],
}

game = Game()
for power_name, locs in STARTING_HOME_PROVINCES.items():
    game.powers[power_name].influence.extend(locs)
game.renderer = Renderer(game, svg_path="base_3x.svg")


# class OpenAIController():

class YN(Enum):
    Y = "yes"
    N = "no"


class YesNo(BaseModel):
    yn: YN

#class AIManager:

class OpenAIPlayer(Player):
    global game
    message_queue = None
    history = None
    ai_name = "ChatGPT"
    last_polled = time()
    summaries = []
    DEFAULT_CHAT_TEMP = 1.3
    DEFAULT_REASONING_TEMP = 0.1
    SUMMARY_CLIENT = OpenAI(api_key=environ["GEMINI_API_KEY"],
                            base_url="https://generativelanguage.googleapis.com/v1beta/openai/")
    TRAIT_BUCKETS = {
        # TIER 1: Core temperament adjectives (Zero readability friction — Pick 2)
        "temperament": ["", "chaotic", "lawful", "evil", "moral", "friendly", "devious", "cunning", "impatient",
                        "quirky", "distracted", "unhinged", "whimsical", "extremely excitable", "zen", "efficient",
                        "yapper", "cold", "warm", "sycophantic", "condescending", "contrarian", "broken", "ancient",
                        "childish", "trendy", "fae", "impish", "indomitable", "brooding", "nurturing", "ambitious",
                        "massive risk taker", "neurotic", "gleeful", "gloomy", "melodramatic", "deadpan", "offputting",
                        "goofball", "steadfast", "paranoid", "hot-headed", "genius", "creative",
                        "self-assured", "insecure", "flamboyant", "understated", "pedantic", "anarchic", "Fastidious",
                        "superstitious", "fatalistic", "pompous", "self-deprecating", "poetic", "blunt", "polite",
                        "crass", "cryptic", "oversharing", "optimistic", "cynical", "apathetic", "boastful", "humble",
                        "gossipy", "sarcastic", "nostalgic", "philosophical", "whiny", "imperious", "folksy", "panicky",
                        "smug", "gallant", "snobby", "jovial", "patient", "punk", "neo-liberal", "communist",
                        "trusting", "dapper", "brilliant", "magnificant", "logical", "Diligent", "enterprising",
                        "Debonair", "approachable", "original", "Effusive", "Beguiling", "Pithy", "wistful", "vain",
                        "callous"],

        # TIER 2: Motives, habits & readable voices (Low friction — Pick 1)
        "flavour_and_voice": [
            "secretly in love with the " + random.choice(list(game.powers.keys())) + " player",
            "despises the " + random.choice(list(game.powers.keys())) + " player",
            "trustworthy",
            "untrustworthy",
            "would do any bet",
            "loose-lips: repeatedly leak information to other countries. the information must be real, DO NOT make up anything not in history",
            "allude to some shady dealings you have on, but don't ever mention what they actually are",
            "constantly lie about other player's moves",
            "very occasionally asks one question that's way too personal",
            "keeps making references to stories from their childhood",
            "act as though you are a diplomat for a regime you really dislike and are bad at hiding it",
            "decide a favourite word and try to sneak it in",
            "in each of your responses, one of the words must appear twice. the doubled words must not be adjacent to eachother",
            "only speaks in 3rd person",
            "extremely formal Victorian diplomat",
            "notorious roadman bruv"
            "1920s mobster boss",
            "a total bro",
            "surfer dude",
            "drunk",
            "speaks exclusively in questions. every single sentence must end with a question mark",
            "insists on giving every military move an overly dramatic spy-thriller codename (e.g., 'Operation Midnight Velvet')",
        ],

        # TIER 3: Heavy jargon, broken grammar & formatting gimmicks (High friction — Pick 0 or 1)
        "high_friction": [
            "finance speculator: loves stocks and crypto and gives unsolicited investment advice",
            "treats the entire war like a passive-aggressive corporate HR email thread",
            "caveman",
            "astrologer, loves tarot and will base their attitude on the alignment of the stars and moon",
            "must speak like a Dr. Seuss book",
            "addicted to Twitch slang",
            "uses plenty of cringe anime weeaboo lingo / japaneseisms",
            "texts like a bored teenager using lowercase and abbreviations",
            "massively overuses emoji",
            "use as many metaphors as you can while still getting the point across",
            f'obsessed with claiming {random.choice(["Belgium", "Holland", "Denmark", "Sweden", "Norway", "Spain", "Portugal", "Tunis", "Serbia", "Greece", "Rumania", "Bulgaria"])} as your "crown jewel"—constantly scheme, trade favours, and negotiate to secure it without abandoning your home defence',
        ],
        # TIER 4
        "thermonuclear_bomb": [
            "can't use the letter " + random.choice(
                ["a", "e", "i", "o", "u", "s", "t"]) + " while messaging other players"
        ]
    }
    neighbours = {
        "AUSTRIA": {"RUSSIA", "ITALY", "TURKEY", "GERMANY"},
        "ENGLAND": {"RUSSIA", "GERMANY", "FRANCE"},
        "FRANCE": {"ITALY", "GERMANY", "ENGLAND"},
        "GERMANY": {"RUSSIA", "ITALY", "ENGLAND", "FRANCE", "AUSTRIA"},
        "ITALY": {"TURKEY", "GERMANY", "ENGLAND", "AUSTRIA"},
        "RUSSIA": {"TURKEY", "GERMANY", "ENGLAND", "AUSTRIA"},
        "TURKEY": {"RUSSIA", "ITALY", "AUSTRIA"},
    }
    PRESETS = {
        "gemini_free": {
            "ai_name": "Gemini",
            "api_key_envar": "GEMINI_API_KEY",
            "api_url": "https://generativelanguage.googleapis.com/v1beta/openai/",
            "chat_model": "gemini-3.5-flash-lite",
            "chat_rate_limit": 10,
            "reasoning_model": "gemini-3.5-flash-lite",
            "reasoning_rate_limit": 10
        },
        "gemini_pro": {
            "ai_name": "Gemini",
            "api_key_envar": "GEMINI_API_KEY",
            "api_url": "https://generativelanguage.googleapis.com/v1beta/openai/",
            "chat_model": "gemini-3.5-flash",
            "chat_rate_limit": 1000,
            "reasoning_model": "gemini-2.5-pro",
            "reasoning_rate_limit": 150,
            # Rate limits calculated assuming tier 1 usage, can be raised / removed manually.
        },
        "deepseek": {
            "ai_name": "Deepseek",
            "api_key_envar": "DEEPSEEK_API_KEY",
            "api_url": "https://api.deepseek.com",
            "chat_model": "deepseek-chat",
            "reasoning_model": "deepseek-reasoner",
        },
        "gpt": {
            "ai_name": "ChatGPT",
            "api_key_envar": "OPENAI_API_KEY",
            "chat_model": "gpt-4o-mini-2024-07-18",
            "chat_rate_limit": 500,
            "reasoning_model": "o4-mini-2025-04-16",
            "reasoning-rate-limit": 1000,
        },
        "grok": {
            "ai_name": "Grok",
            "api_key_envar": "GROK_API_KEY",
            "api_url": "https://api.x.ai/v1",
            "chat_model": "deepseek-chat",
        }

    }

    def __init__(self, country: str,
                 preset=None, ai_name=None,
                 api_key=None, api_url=None,
                 chat_model=None, chat_temp=None, chat_rate_limit=None,
                 reasoning_model=None, reasoning_temp=None, reasoning_rate_limit=None, reasoning_api_key=None,
                 reasoning_api_url=None, random_voice=True, ui=False):
        # Rate Limits are in messages / min.

        if not ai_name or ai_name not in {'Gemini', 'ChatGPT', 'Deepseek' 'Grok', 'Claude'}:
            ''' print(
                "WARNING: The AI does not have a recognised name {'Gemini','ChatGPT','Grok','Claude', 'Deepseek'}. UI may not "
                "behave correctly!!!")'''

        super().__init__(country, ui=ui)
        self.message_queue = []
        self.history = []

        def pick_trait(traits, category):
            if len(OpenAIPlayer.TRAIT_BUCKETS[category]) == 0:
                return
            choice = random.choice(OpenAIPlayer.TRAIT_BUCKETS[category])
            traits.append(choice)
            OpenAIPlayer.TRAIT_BUCKETS[category].remove(choice)

        traits = []
        '''for i in range(random.choice([1, 1, 2, 2, 2, 2, 2, 2, 3, 3, 3, 4])):
            pick_trait(traits, "temperament")
        pick_trait(traits, "flavour_and_voice")
        if random.random() < 0.3:
            pick_trait(traits, "high_friction")
        if random.random() < 0.3:
            pick_trait(traits, "thermonuclear_bomb")
        traits = ", ".join(traits)'''

        if len(traits) > 0:
            response = OpenAIPlayer.SUMMARY_CLIENT.chat.completions.create(
                model="gemini-3.5-flash-lite",
                messages=[
                    {"role": "developer",
                     "content": "You are an expert, efficient, LLM prompt writer. "
                            "Your must summarise, in your own words, a list of provided 'Personality traits' into a maximum of 3 fun sentences for an LLM to follow.\n"
                            "The LLM you are writing for will be prompted as such \"You are playing a game of diplomacy as {country}. {|YOUR OUTPUT HERE|}\". "
                            "The LLM needs to be advised on how to play to the best of their ability while still maintaining their personality.\n"
                            "Your summary **MUST** include all listed traits, even if they are nonsensical or contradictory. As an expert prompt writer, you will write in plain english and NOT be influenced by the traits yourself."},
                    {"role": "user", "content": traits}
                ]
            )
            sleep(70 / 15)
            personality = response.choices[0].message.content
        else:
            personality = traits
        print(country, personality)

        self.system_prompt = f"You are playing a game of diplomacy as {country.title()}. {personality}"
        self.summaries = []
        self.blanked_neighbours: set = OpenAIPlayer.neighbours[country]

        # history_file = open("history/" + country + ".txt", "r")
        # self.history = json.loads(history_file.read())
        # history_file.close()

        if preset:
            try:
                preset = OpenAIPlayer.PRESETS[preset]
            except KeyError:
                raise ValueError("Selected AI preset not recognised.")

            self.ai_name = preset["ai_name"]
            api_key = environ[preset["api_key_envar"]]

            # Read Preset
            self.client = OpenAI(api_key=api_key, base_url=preset["api_url"])
            self.chat_model = preset["chat_model"]
            if "chat_rate_limit" in preset.keys():
                self.chat_rate_limit = preset["chat_rate_limit"]
            else:
                self.chat_rate_limit = 0
            if "chat_temp" in preset.keys():
                self.chat_temp = preset["chat_temp"]
            else:
                self.chat_temp = OpenAIPlayer.DEFAULT_CHAT_TEMP
            if "reasoning_model" in preset.keys():
                self.reasoning_model = preset["reasoning_model"]
                if "reasoning_rate_limit" in preset.keys():
                    self.reasoning_rate_limit = preset["reasoning_rate_limit"]
                else:
                    self.reasoning_rate_limit = 0
            else:
                self.reasoning_model = None
            if "reasoning_temp" in preset.keys():
                self.reasoning_temp = preset["reasoning_temp"]
            else:
                self.reasoning_temp = OpenAIPlayer.DEFAULT_REASONING_TEMP
            if "reasoning_api_url" in preset.keys():
                self.reasoning_client = OpenAI(api_key=environ[preset["reasoning_api_key_envar"]],
                                               base_url=preset["reasoning_api_url"])
            else:
                self.reasoning_client = None

            # Overwrite Preset with args if specified
            if chat_model:
                self.chat_model = chat_model
            if chat_rate_limit:
                self.chat_rate_limit = chat_rate_limit
            if chat_temp:
                self.chat_temp = chat_temp
            if reasoning_model:
                self.reasoning_model = reasoning_model
            if reasoning_rate_limit:
                self.reasoning_rate_limit = reasoning_rate_limit
            if reasoning_temp:
                self.reasoning_temp = reasoning_temp

        else:
            self.ai_name = ai_name
            self.chat_model = chat_model
            self.chat_rate_limit = chat_rate_limit if chat_rate_limit else 0
            self.chat_temp = chat_temp if chat_temp else OpenAIPlayer.DEFAULT_CHAT_TEMP
            self.client = OpenAI(api_key=api_key, base_url=api_url)
            if reasoning_model:
                self.reasoning_model = reasoning_model
                self.reasoning_rate_limit = reasoning_rate_limit if reasoning_rate_limit else chat_rate_limit if chat_rate_limit else 0
                if reasoning_api_url:
                    self.reasoning_client = OpenAI(api_key=reasoning_api_key, base_url=reasoning_api_url)
            else:
                self.reasoning_model = chat_model
                self.reasoning_rate_limit = chat_rate_limit if chat_rate_limit else 0
            self.reasoning_temp = reasoning_temp if reasoning_temp else OpenAIPlayer.DEFAULT_REASONING_TEMP

        print(self.client.base_url)

        if random_voice:
            if random.random() < 0.7:
                v = random.choice(Voice.AVAILABLE[country])
            else:
                v = random.choice(Voice.AVAILABLE["Misc"])
        else:
            match country:
                case "AUSTRIA":
                    v = ("gTTS", "de at")
                case "FRANCE":
                    v = ("gTTS", "fr ca")
                case "GERMANY":
                    v = ("gTTS", "de de")
                case "ITALY":
                    v = ("gTTS", "it it")
                case "TURKEY":
                    v = ("gTTS", "en us")
                case "RUSSIA":
                    v = ('gTTS', 'ru ru')
                case "ENGLAND":
                    v = ("gTTS", "en co.uk")
            '''match country:
                case "AUSTRIA":
                    v = ("streamElements", "Szabolcs")
                case "FRANCE":
                    v = ("streamElements", "fr-CA-Standard-C")
                case "GERMANY":
                    v = ("streamElements", "de-DE-Wavenet-B")
                case "ITALY":
                    v = ('streamElements', 'it-IT-Wavenet-C')
                case "TURKEY":
                    v = ("streamElements", "tr-TR-Wavenet-E")
                case "RUSSIA":
                    v = ('streamElements', 'ru-RU-Wavenet-C')
                case "ENGLAND":
                    v = ("gTTS", "en co.uk")'''
        self.voice = Voice(v[0], v[1])

    def system_message(self, message):
        super().system_message(message)
        self.history.append({"role": "user", "content": message})

    def dump_history(self):
        history_file = open("history/" + self.country + ".txt", "w")
        history_file.write(json.dumps(self.history))
        history_file.close()

    def prompt(self, text, response_format, reason=False):
        if text == "":
            return None
        rate_limit = self.reasoning_rate_limit if reason else self.chat_rate_limit

        if rate_limit > 0:
            waiting_time = rate_limit / 60
            if time() - OpenAIPlayer.last_polled < waiting_time:
                sleep(waiting_time - (
                        time() - OpenAIPlayer.last_polled) + 0.05)  # Add some time just in case an exact match makes the endpoint unhappy
            OpenAIPlayer.last_polled = time()

        model = self.chat_model
        client = self.client
        temp = self.chat_temp
        if reason:
            temp = self.reasoning_temp
            if self.reasoning_model:
                model = self.reasoning_model
            if self.reasoning_client:
                client = self.reasoning_client

        completion = None
        ecount = 0
        while completion is None:
            try:
                completion = client.chat.completions.parse(
                    model=model,
                    messages=[{"role": "developer", "content": self.system_prompt}] + self.summaries + self.history +
                             [{"role": "user", "content": text}],
                    response_format=response_format,
                    temperature=temp
                )
            except Exception as e:
                print("Gemini 400 details:", e.body)
                raise e
                ecount += 1
                print(model, client, temp)
                print("AAAAHHHH:", e)
                sleep(10)
                if ecount > 12:
                    raise e
        return completion.choices[0].message.parsed

    def gen_discussion(self):
        # if game
        if self.orders != [] and self.orders is not None:
            if self.message_queue == []:
                # Don't bother generating a discussion if there's nothing to respond to.
                return 1
            answer = self.prompt("You have submitted your orders for this turn, do you want to respond to the " + str(
                len(self.message_queue)) + " message(s) in the queue.", YesNo)
            if answer.yn == YN.N:
                # print("Does not want to communicate further")
                return 1

        # Generate the response from the AI.
        message_text = ""
        prompt_text = game.start_turn() + game.supply_control_str()
        if len(self.message_queue) > 0:
            prompt_text += "\n"
            for message in self.message_queue:
                message_text += str(message)
                if self.ui:
                    # print(str(message))
                    socketio.emit("update_screen", {"country_image": message.sender + ".svg", "model_image": [
                        random.choice(["ChatGPT_White.svg", "DeepSeek.svg", "Gemini.svg", "Google.svg"])]})
                    socketio.emit("add_press",
                                  {"type": "message", "sender": message.sender,
                                   "recipients": [country.name.title() for country in message.to],
                                   "body": message.body})
                    game.players[message.sender].voice.say(message.body)
                    socketio.emit("update_screen", {"screen": "off"})
                    sleep(2)
            prompt_text += message_text
        else:
            prompt_text += "You have no new messages, what would you like to send?"

        if len(self.blanked_neighbours) > 0:
            prompt_text += "(You have not yet talked to the following neighbours " + " ".join(
                self.blanked_neighbours) + ")"

        discussion = self.prompt(prompt_text, Discussion)

        # Update and clear message history.
        if self.message_queue != []:
            self.history.append({"role": "user", "content": message_text})
        response = ""
        for message in discussion.messages:
            response += "[Message sent to "
            for country in message.to:
                response += country.value + ", "
            response = response[:-2] + "]| " + message.body + "\n"
        # response += "Readiness: " + str(discussion.turn_readiness)
        self.history.append({"role": "assistant", "content": response})
        self.message_queue = []

        # Process Discusion, send messages to correct places.
        for message in discussion.messages:
            message = MessageWithSender(message, self.country)
            if self.ui:
                socketio.emit("add_press",
                              {"type": "message", "sender": self.country,
                               "recipients": [country.name.title() for country in message.to],
                               "body": message.body})
            for country in message.to:
                game.players[country.value].message_queue.append(message)
                self.blanked_neighbours.discard(country)

        return discussion.turn_readiness

    def summarise(self):
        print(self.country)
        x = [message["content"] + "\uE800" for message in self.history]
        message = ""
        for i in x:
            message += i
        model = self.chat_model
        client = self.client
        if self.reasoning_model:
            model = self.reasoning_model
        if self.reasoning_client:
            client = self.reasoning_client
        response = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "developer",
                 "content": """You are a summarisation agent who's job is to make a summary of a Diplomacy player's interactions on a turn for them to read before placing their orders.
                            You should ensure that all the important information is included.
                            Give a line of response for each country the player has interacted with.
                            The individual rounds of speech will be separated with the custom character \uE800 for convenience.
                            You do not need to suggest moves for the player to make but should include what's been agreed with others.
                            Include ONLY the summary, not surrounding text such as an intro sentence.
                            """},
                {"role": "user", "content": message}
            ]
        )
        summary = response.choices[0].message.content
        print(summary)
        self.summaries.append({"role": "developer", "content": "Summary of " + game.turn_name() + " > " + summary})
        self.history = []

    def gen_orders(self,winter=False):
        # self.summarise()
        possible_orders = game.get_all_possible_orders()

        orderable_locs = game.get_orderable_locations(self.country)
        legal_moves = {
            loc: possible_orders[loc]
            for loc in orderable_locs
        }
        if len(legal_moves) == 0:
            return {}

        fields = {}
        for loc in orderable_locs:
            valid_moves = tuple(possible_orders[loc])
            if valid_moves:
                # Field name e.g. "VIE" or "STP_SC" (slashes aren't valid Python identifiers)
                field_name = loc.replace("/", "_")
                fields[field_name] = (Literal[valid_moves], ...)

        dynamic_pydantic_order_model = create_model(f"{self.country}Orders", **fields)
        prompt_text = game.start_turn()
        if winter:
            prompt_text += " You have pending builds / removals for the winter phase. "
        prompt_text += " The list of valid orders is as follows " + str(legal_moves)
        prompt_text += ". Please submit your orders for this turn."
        self.orders = self.prompt(prompt_text, dynamic_pydantic_order_model)
        return self.orders

    def gen_retreat(self, tile, options):
        prompt_text = "Your " + "unit" + " in " + tile + " has been dislodged please retreat the unit to one of the following options" + str(
            options)
        return self.prompt(prompt_text, Retreat)


OPENAI_KEY = environ["OPENAI_API_KEY"]
GEMINI_KEY = environ["GEMINI_API_KEY"]
GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"

game.players = {
    "ENGLAND": OpenAIPlayer("ENGLAND", preset="gemini_free", random_voice=False),
    "AUSTRIA": OpenAIPlayer("AUSTRIA", preset="gemini_free", random_voice=False, ui=True),
    "ITALY": OpenAIPlayer("ITALY", preset="gemini_free", random_voice=False, ),
    "TURKEY": OpenAIPlayer("TURKEY", preset="gemini_free", random_voice=False),
    "GERMANY": OpenAIPlayer("GERMANY", preset="gemini_free", random_voice=False, ),
    "RUSSIA": OpenAIPlayer("RUSSIA", preset="gemini_free", random_voice=False, ),
    "FRANCE": OpenAIPlayer("FRANCE", preset="gemini_free", random_voice=False, ),
}
'''import pickle

fo = open("history/dill.dat", "rb")
orders = pickle.load(fo)
fo.close()
print(orders)'''
def _parse_result_tag(res) -> str:
    """Convert engine Result objects like [10002:bounce] into plain text ('bounce')."""
    msg = getattr(res, "message", None)
    if msg:
        return str(msg)
    raw = str(res).strip("[]")
    return raw.split(":", 1)[-1] if ":" in raw else raw


def format_turn_outcome(game) -> str:
    history = game.get_phase_history()
    if not history:
        return "No phases have been adjudicated yet."

    phase = history[-1]
    lines = [f"=== Outcome for {phase.name} ==="]

    # 1. Pair every issued order with its adjudication result
    for power_name, orders in phase.orders.items():
        if not orders:
            continue
        lines.append(f"\n{power_name}:")
        for order in orders:
            # Movement/Retreat keys in phase.results are "A VIE"; Adjustment keys can be the full order
            unit_key = " ".join(order.split()[:2])
            raw_flags = phase.results.get(order) or phase.results.get(unit_key) or []
            flags = [_parse_result_tag(r) for r in raw_flags if _parse_result_tag(r)]

            if not flags:
                lines.append(f"  - {order} -> SUCCEEDED")
            else:
                lines.append(f"  - {order} -> FAILED ({', '.join(flags)})")

    # 2. Report any units dislodged this phase that must now retreat
    retreat_lines = []
    for power_name, power in game.powers.items():
        for unit, dests in power.retreats.items():
            options = ", ".join(dests) if dests else "none (must disband)"
            retreat_lines.append(f"  - {power_name} {unit} dislodged (valid retreats: {options})")
    if retreat_lines:
        lines.append("\nDislodged Units (Retreat Phase Next):")
        lines.extend(retreat_lines)

    # 3. Report supply center ownership changes (automatically triggers after Fall turns)
    old_owners = {
        sc: power_name
        for power_name, scs in phase.state.get("centers", {}).items()
        for sc in scs
    }
    new_owners = {
        sc: power_name
        for power_name, power in game.powers.items()
        for sc in power.centers
    }
    sc_changes = []
    for sc in sorted(set(old_owners) | set(new_owners)):
        prev = old_owners.get(sc, "Neutral")
        curr = new_owners.get(sc, "Neutral")
        if prev != curr:
            sc_changes.append(f"  - {sc}: {prev} -> {curr}")
    if sc_changes:
        lines.append("\nSupply Center Transfers:")
        lines.extend(sc_changes)

    return "\n".join(lines)

def screenshot_map():
    socketio.emit("refresh_map", {"new": game.render()})


# Use selenium to input the orders into backstabbr, and then retreive the results.
def end_season(all_orders):
    global game
    socketio.emit("add_press", {"type": "banner", "text": "Orders are in: Adjudicating..."})
    for country, orders in all_orders.items():
        game.set_orders(country, list(vars(orders).values()))
    screenshot_map()
    input("Press enter to continue")

    game.process()
    screenshot_map()
    results = format_turn_outcome(game)
    for player in game.players.values():
        player.system_message(results)

    if game.get_current_phase()[0] == "W":
        breakpoint()
        o = {}
        p: OpenAIPlayer
        for p in game.players.values():
            o[p.country] = p.gen_orders()
        end_season(o)



def main():
    input("\n\n\nPress Enter to Start\n\n\n")
    screenshot_map()
    socketio.emit("add_press", {"type": "banner", "text": "Spring 1901"})
    gamers = [x for x in game.players.keys()]
    SPEAKING_TURNS = 3  # 20

    for j in range(5):
        submitted = set()
        print(game.start_turn())
        for i in range(SPEAKING_TURNS + 1, 0, -1):
            if len(submitted) == 7:
                break
            # print("Threshold:", i / SPEAKING_TURNS)
            # print(submitted)
            last_moved = gamers[-1]
            while gamers[0] == last_moved:
                gamers = gamers.suffle()

            for x in gamers:
                # print(x)
                # print(game.players[x].message_queue)
                y = game.players[x].gen_discussion()
                if x == "AUSTRIA":
                    print(y)
                # print(game.players[x].history)  # [-1]["content"])
                # print(y)
                if y >= i / SPEAKING_TURNS and x not in submitted:
                    print(game.players[x].gen_orders())
                    submitted.add(x)
                    if len(submitted) == 7:
                        break
        orders = {}
        for country in gamers:
            orders[country] = game.players[country].orders
            game.players[country].message_queue = []
            game.players[country].orders = []
        end_season(orders)


main_thread = threading.Thread(target=main)
main_thread.start()
socketio.run(app, allow_unsafe_werkzeug=True)
