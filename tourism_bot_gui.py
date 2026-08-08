"""
==========================================================
 Project 1 : Rule-Based AI Chatbot -- "TravelMate" (GUI)
 Theme   : Tourism & Travel Assistant
 DecodeLabs - Industrial Training Kit (Batch 2026)
==========================================================
A desktop GUI (built with Tkinter, which ships with every
standard Python install -- no pip install needed) for the
same rule-based logic as the terminal version, redesigned
so students can interact by clicking quick-action buttons
instead of memorizing commands.
 
Run:  python tourism_bot_gui.py
"""
 
import os
import re
import random
import threading
import difflib
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime
 
try:
    import anthropic  # optional -- only needed for the AI hybrid fallback
except ImportError:
    anthropic = None
 
# ==========================================================
# THEME / COLORS
# ==========================================================
BG_MAIN = "#0f172a"        # deep navy
BG_SIDEBAR = "#111c33"
BG_CHAT = "#f4f7fb"
BUBBLE_USER = "#2563eb"
BUBBLE_BOT = "#e2e8f0"
TEXT_USER = "#ffffff"
TEXT_BOT = "#0f172a"
ACCENT = "#22c55e"
HEADER_TEXT = "#ffffff"
FONT_MAIN = ("Segoe UI", 11)
FONT_BOLD = ("Segoe UI", 11, "bold")
FONT_TITLE = ("Segoe UI", 16, "bold")
FONT_SIDEBTN = ("Segoe UI", 10, "bold")
 
 
# ==========================================================
# KNOWLEDGE BASE (same rule-based data as the terminal bot)
# ==========================================================
DESTINATIONS = {
    "Beach": [("Goa", "India"), ("Bali", "Indonesia"), ("Maldives", "Maldives")],
    "Mountain": [("Manali", "India"), ("Interlaken", "Switzerland"), ("Banff", "Canada")],
    "History": [("Jaipur", "India"), ("Rome", "Italy"), ("Athens", "Greece")],
    "Adventure": [("Rishikesh", "India"), ("Queenstown", "New Zealand"), ("Moab", "USA")],
    "City": [("Mumbai", "India"), ("Tokyo", "Japan"), ("New York", "USA")],
}
 
BEST_TIME = {
    "goa": "November to February (cool, dry season).",
    "manali": "March to June, or December for snow.",
    "jaipur": "October to March (avoids summer heat).",
    "bali": "April to October (dry season).",
    "rishikesh": "September to April.",
    "tokyo": "March-May (cherry blossoms) or Oct-Nov (autumn colors).",
    "rome": "April to June, or September to October.",
}
 
PACKING_LISTS = {
    "Beach": ["Swimwear", "Sunscreen SPF 50+", "Flip-flops", "Sunglasses", "Light cotton clothes", "Waterproof phone pouch"],
    "Mountain": ["Thermal jacket", "Trekking shoes", "Woolen cap & gloves", "Power bank", "First-aid kit", "Refillable water bottle"],
    "History": ["Comfortable walking shoes", "Modest clothing for temples", "Camera", "Portable charger", "Offline maps"],
    "Adventure": ["Quick-dry clothes", "Sturdy backpack", "Rain jacket", "Energy snacks", "First-aid kit"],
    "City": ["Comfortable sneakers", "Day bag", "Metro/transit card", "Universal adapter", "Light jacket"],
}
 
CURRENCY_RATES_TO_INR = {
    "USD": 87.0, "EUR": 94.0, "GBP": 110.0, "JPY": 0.58, "AUD": 57.0, "INR": 1.0,
}
 
BUDGET_RATE_PER_DAY = {"Budget": 2000, "Mid-range": 5000, "Luxury": 12000}
 
TRAVEL_FACTS = [
    "France is the most visited country in the world, welcoming over 90 million tourists a year.",
    "Japan has over 5.5 million vending machines -- some sell umbrellas or hot ramen!",
    "The Great Wall of China is NOT visible from space with the naked eye -- that's a myth.",
    "Venice is built on more than 100 small islands connected by 400+ bridges.",
    "Iceland has no mosquitoes -- one of the very few places on Earth without them.",
    "Bhutan measures national progress using 'Gross National Happiness' instead of just GDP.",
]
 
GREETINGS = {"hi", "hello", "hey", "yo", "namaste"}
EXIT_WORDS = {"bye", "exit", "quit", "goodbye"}
SIMPLE_REPLIES = {
    "how are you": "Running smooth and ready to plan your next trip!",
    "who are you": "I'm TravelMate, your rule-based travel planning assistant.",
    "thanks": "You're welcome! Safe travels.",
    "thank you": "Anytime! Happy to help you explore.",
}
FALLBACK = ("I'm not fully sure about that one. Try rephrasing, use a button on "
            "the left, or turn on Smart Answers (top of the sidebar) for open-ended questions.")
 
# ==========================================================
# SESSION STATE
# ==========================================================
session = {"user_name": None, "itinerary": [], "api_key": None}
 
 
# ==========================================================
# WIDER, FUZZY / KEYWORD-BASED UNDERSTANDING
# ==========================================================
# Instead of matching one exact sentence per reply, each intent has a bag of
# keywords. Any message is scored against every intent (substring match +
# fuzzy match for typos), and the best-scoring intent above a threshold wins.
# This lets many different phrasings reach the same handler.
 
INTENT_KEYWORDS = {
    "greeting": ["hi", "hello", "hey", "namaste", "yo", "good morning", "good evening"],
    "howareyou": ["how are you", "how r u", "how are u", "how's it going"],
    "whoareyou": ["who are you", "your name", "what are you"],
    "thanks": ["thanks", "thank you", "thnx", "appreciate it"],
    "destinations": ["destination", "where should i go", "where to go", "place to visit",
                      "recommend a place", "suggest a place", "trip idea", "vacation spot"],
    "besttime": ["best time", "when should i visit", "when to visit", "which season", "good time to go"],
    "packing": ["pack", "packing", "what should i bring", "what to carry", "checklist"],
    "budget": ["budget", "cost", "how much money", "how much will it cost", "expense", "price of trip"],
    "currency": ["currency", "convert", "exchange rate", "usd", "eur", "gbp", "inr", "jpy"],
    "itinerary": ["itinerary", "my trip plan", "my schedule", "travel plan"],
    "fact": ["fact", "fun fact", "did you know", "trivia", "tell me something"],
    "help": ["help", "what can you do", "options", "commands"],
}
 
DESTINATION_VIBES = {v.lower(): v for v in DESTINATIONS}          # "beach" -> "Beach"
ALL_PLACE_NAMES = list(BEST_TIME.keys())                          # for fuzzy place lookup
 
 
def _best_intent(text: str):
    """Score every intent by keyword/substring + fuzzy match, return the winner.
    Scoring is per-PHRASE (not per-word) so short filler words like 'a' or 'to'
    can't rack up false matches across unrelated intents."""
    words = re.findall(r"[a-zA-Z']+", text)
 
    def whole_word_in_text(token: str) -> bool:
        # \b boundaries stop "yo" from matching inside "tokyo" or "you"
        return re.search(r"\b" + re.escape(token) + r"\b", text) is not None
 
    GENERIC_WORDS = {"good", "time", "trip", "place", "need", "want", "your", "what"}
 
    def phrase_score(phrase: str) -> int:
        if whole_word_in_text(phrase):
            return 3  # whole phrase found verbatim -- strongest signal
        # otherwise judge by the single most distinctive (longest) word in the
        # phrase, ignoring short/generic filler words that match almost anything
        content_words = [w for w in phrase.split() if len(w) >= 4 and w not in GENERIC_WORDS]
        if not content_words:
            return 0
        anchor = max(content_words, key=len)
        if whole_word_in_text(anchor):
            return 2
        if difflib.get_close_matches(anchor, words, n=1, cutoff=0.82):
            return 1  # typo-tolerant match, e.g. "buget" -> "budget"
        return 0
 
    # collect every intent's best phrase score, then prefer the intent whose
    # winning phrase is the most specific (longest) on ties -- e.g. "how are
    # you" (multi-word, specific) should beat a stray single-word coincidence.
    scored = []
    for intent, phrases in INTENT_KEYWORDS.items():
        best_phrase, best_p_score = None, 0
        for phrase in phrases:
            s = phrase_score(phrase)
            if s > best_p_score:
                best_phrase, best_p_score = phrase, s
        if best_p_score > 0:
            scored.append((intent, best_p_score, len(best_phrase)))
 
    if not scored:
        return None
 
    scored.sort(key=lambda t: (t[1], t[2]), reverse=True)
    top_intent, top_score, _ = scored[0]
    return top_intent if top_score >= 2 else None
 
 
def _find_place_in_text(text: str):
    """Detect a known destination name mentioned anywhere in the sentence."""
    for place in ALL_PLACE_NAMES:
        if place in text:
            return place
    words = re.findall(r"[a-zA-Z']+", text)
    for w in words:
        match = difflib.get_close_matches(w, ALL_PLACE_NAMES, n=1, cutoff=0.8)
        if match:
            return match[0]
    return None
 
 
def _article(word: str) -> str:
    return "an" if word[:1].lower() in "aeiou" else "a"
 
 
def _find_vibe_in_text(text: str):
    for vibe_lower, vibe in DESTINATION_VIBES.items():
        if vibe_lower in text:
            return vibe
    return None
 
 
def free_text_reply(raw_text: str):
    """Understands a much wider range of phrasing than exact commands.
    Returns (reply_text, needs_ai_fallback: bool)."""
    text = raw_text.lower().strip()
    if not text:
        return "Please type something, or use a button on the left.", False
 
    if text.startswith("myname"):
        name = text.replace("myname", "").strip().title()
        if name:
            session["user_name"] = name
            return f"Nice to meet you, {name}! I'll remember that.", False
        return "Tell me your name like: myname Alex", False
 
    intent = _best_intent(text)
 
    if intent == "greeting":
        name = f" {session['user_name']}" if session["user_name"] else ""
        return f"Hello{name}! Where would you like to go today?", False
 
    if intent == "howareyou":
        return SIMPLE_REPLIES["how are you"], False
 
    if intent == "whoareyou":
        return SIMPLE_REPLIES["who are you"], False
 
    if intent == "thanks":
        return SIMPLE_REPLIES["thanks"], False
 
    if intent == "besttime":
        place = _find_place_in_text(text)
        if place:
            return f"Best time to visit {place.title()}: {BEST_TIME[place]}", False
        return ("Which place? I know goa, manali, jaipur, bali, rishikesh, tokyo, rome. "
                "Try: 'best time to visit goa'."), False
 
    if intent == "destinations":
        vibe = _find_vibe_in_text(text)
        if vibe:
            places = ", ".join(f"{p} ({c})" for p, c in DESTINATIONS[vibe])
            return f"For {_article(vibe)} {vibe.lower()} trip, consider: {places}", False
        return "What vibe? Try beach, mountain, history, adventure, or city -- or click 'Destinations' on the left.", False
 
    if intent == "packing":
        vibe = _find_vibe_in_text(text)
        if vibe:
            checklist = "\n • " + "\n • ".join(PACKING_LISTS[vibe])
            return f"Here's your {vibe.lower()} packing checklist:{checklist}", False
        return "Packing for what kind of trip? Try 'pack for a beach trip', or click 'Packing List' on the left.", False
 
    if intent == "budget":
        return "Use the 'Budget Estimator' button on the left -- I'll ask your days and travel style.", False
 
    if intent == "currency":
        return "Use the 'Currency Converter' button on the left, or type e.g. 'currency 100 usd inr'.", False
 
    if intent == "itinerary":
        return "Use the 'My Itinerary' button on the left to add stops and save your plan.", False
 
    if intent == "fact":
        return random.choice(TRAVEL_FACTS), False
 
    if intent == "help":
        return None, "help"  # handled specially by caller
 
    if text.startswith("besttime"):
        place = text.replace("besttime", "").strip()
        season = BEST_TIME.get(place)
        if season:
            return f"Best time to visit {place.title()}: {season}", False
 
    place = _find_place_in_text(text)
    if place:
        return f"{place.title()}? Best time to go is {BEST_TIME[place]}", False
 
    # last resort before giving up: a bare vibe word ("beach", "adventure"...)
    # is itself a strong enough signal to suggest destinations
    vibe = _find_vibe_in_text(text)
    if vibe:
        places = ", ".join(f"{p} ({c})" for p, c in DESTINATIONS[vibe])
        return f"For {_article(vibe)} {vibe.lower()} trip, consider: {places}", False
 
    # Nothing matched confidently -- signal the caller to try the AI hybrid fallback
    return None, True
 
 
# ==========================================================
# OPTIONAL AI HYBRID FALLBACK (Claude API, your own key)
# ==========================================================
SYSTEM_PROMPT = (
    "You are TravelMate, a friendly, concise tourism and travel assistant inside a "
    "student desktop app. Answer the user's question helpfully in 2-4 short sentences. "
    "Prefer travel/tourism context when relevant, but you can answer general questions too."
)
 
 
def ask_ai(user_text: str) -> str:
    if anthropic is None:
        return ("Smart Answers needs the 'anthropic' package. Install it with:\n"
                "pip install anthropic")
    if not session.get("api_key"):
        return FALLBACK
    try:
        client = anthropic.Anthropic(api_key=session["api_key"])
        response = client.messages.create(
            model="claude-sonnet-5",
            max_tokens=300,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_text}],
        )
        parts = [block.text for block in response.content if getattr(block, "type", "") == "text"]
        return "".join(parts).strip() or FALLBACK
    except Exception as exc:
        return f"Smart Answers couldn't reach the API ({exc}). Falling back to my normal rules."
 
 
# ==========================================================
# GUI APPLICATION
# ==========================================================
class TravelMateApp:
    def __init__(self, root):
        self.root = root
        root.title("TravelMate — Tourism Chatbot | DecodeLabs Project 1")
        root.geometry("920x640")
        root.configure(bg=BG_MAIN)
        root.minsize(760, 520)
 
        self._build_layout()
        self._welcome()
 
    # ---------------------------------------------------
    # LAYOUT
    # ---------------------------------------------------
    def _build_layout(self):
        # Header
        header = tk.Frame(self.root, bg=BG_MAIN, height=64)
        header.pack(side="top", fill="x")
        tk.Label(header, text="🧭  TravelMate", bg=BG_MAIN, fg=HEADER_TEXT,
                  font=FONT_TITLE).pack(side="left", padx=18, pady=14)
        tk.Label(header, text="Rule-Based Tourism Assistant · Project 1 · DecodeLabs",
                  bg=BG_MAIN, fg="#94a3b8", font=("Segoe UI", 9)).pack(side="left", pady=14)
 
        body = tk.Frame(self.root, bg=BG_MAIN)
        body.pack(fill="both", expand=True)
 
        # ---- Sidebar (quick actions students can click) ----
        sidebar = tk.Frame(body, bg=BG_SIDEBAR, width=210)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)
 
        self.smart_status_lbl = tk.Label(
            sidebar, text="🔑  Smart Answers: OFF", bg=BG_SIDEBAR, fg="#f87171",
            font=("Segoe UI", 9, "bold"), anchor="w", cursor="hand2", padx=16, pady=10
        )
        self.smart_status_lbl.pack(fill="x", pady=(16, 0))
        self.smart_status_lbl.bind("<Button-1>", lambda e: self.open_api_key_popup())
 
        tk.Frame(sidebar, bg="#1e293b", height=1).pack(fill="x", padx=16, pady=10)
 
        tk.Label(sidebar, text="QUICK ACTIONS", bg=BG_SIDEBAR, fg="#64748b",
                  font=("Segoe UI", 9, "bold")).pack(pady=(0, 8), padx=16, anchor="w")
 
        actions = [
            ("🏖️  Destinations", self.open_destinations),
            ("💰  Budget Estimator", self.open_budget),
            ("🎒  Packing List", self.open_packing),
            ("💱  Currency Converter", self.open_currency),
            ("🗺️  My Itinerary", self.open_itinerary),
            ("🎲  Random Travel Fact", self.show_fact),
            ("❓  Help", self.show_help),
        ]
        for label, cmd in actions:
            self._sidebar_button(sidebar, label, cmd)
 
        tk.Frame(sidebar, bg="#1e293b", height=1).pack(fill="x", padx=16, pady=14)
        tk.Label(sidebar, text="Type free-form questions\nin the box below too!",
                  bg=BG_SIDEBAR, fg="#64748b", font=("Segoe UI", 8), justify="left").pack(
                  padx=16, anchor="w")
 
        # ---- Chat area ----
        chat_frame = tk.Frame(body, bg=BG_CHAT)
        chat_frame.pack(side="left", fill="both", expand=True)
 
        self.canvas = tk.Canvas(chat_frame, bg=BG_CHAT, highlightthickness=0)
        scrollbar = ttk.Scrollbar(chat_frame, orient="vertical", command=self.canvas.yview)
        self.messages_frame = tk.Frame(self.canvas, bg=BG_CHAT)
 
        self.messages_frame.bind(
            "<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        )
        self.canvas.create_window((0, 0), window=self.messages_frame, anchor="nw", width=670)
        self.canvas.configure(yscrollcommand=scrollbar.set)
 
        self.canvas.pack(side="left", fill="both", expand=True, padx=(10, 0), pady=10)
        scrollbar.pack(side="right", fill="y", pady=10)
 
        # mouse-wheel scrolling
        self.canvas.bind_all("<MouseWheel>", lambda e: self.canvas.yview_scroll(int(-e.delta / 120), "units"))
 
        # ---- Input row ----
        input_row = tk.Frame(self.root, bg=BG_MAIN, height=60)
        input_row.pack(side="bottom", fill="x")
 
        self.entry = tk.Entry(input_row, font=FONT_MAIN, bg="#1e293b", fg="white",
                               insertbackground="white", relief="flat")
        self.entry.pack(side="left", fill="x", expand=True, padx=(16, 8), pady=12, ipady=8)
        self.entry.bind("<Return>", lambda e: self.send_message())
        self.entry.focus_set()
 
        send_btn = tk.Button(input_row, text="Send ➤", command=self.send_message,
                              bg=ACCENT, fg="white", font=FONT_BOLD, relief="flat",
                              activebackground="#16a34a", cursor="hand2", padx=18)
        send_btn.pack(side="right", padx=(0, 16), pady=12)
 
    def _sidebar_button(self, parent, text, command):
        btn = tk.Button(parent, text=text, command=command, anchor="w",
                         bg=BG_SIDEBAR, fg="#e2e8f0", font=FONT_SIDEBTN,
                         relief="flat", activebackground="#1e293b",
                         activeforeground=ACCENT, cursor="hand2", bd=0, padx=16, pady=10)
        btn.pack(fill="x")
        btn.bind("<Enter>", lambda e: btn.configure(bg="#1e293b"))
        btn.bind("<Leave>", lambda e: btn.configure(bg=BG_SIDEBAR))
 
    # ---------------------------------------------------
    # CHAT BUBBLE RENDERING
    # ---------------------------------------------------
    def _add_bubble(self, text, sender="bot"):
        row = tk.Frame(self.messages_frame, bg=BG_CHAT)
        row.pack(fill="x", pady=6, padx=6)
 
        is_user = sender == "user"
        bubble_bg = BUBBLE_USER if is_user else BUBBLE_BOT
        text_fg = TEXT_USER if is_user else TEXT_BOT
        anchor_side = "e" if is_user else "w"
 
        bubble = tk.Label(row, text=text, bg=bubble_bg, fg=text_fg, font=FONT_MAIN,
                           wraplength=440, justify="left", padx=14, pady=10)
        bubble.pack(side="right" if is_user else "left", anchor=anchor_side)
 
        tag = "You" if is_user else "TravelMate"
        tag_lbl = tk.Label(row, text=tag, bg=BG_CHAT, fg="#94a3b8", font=("Segoe UI", 8))
        tag_lbl.pack(side="right" if is_user else "left", anchor=anchor_side, padx=4)
 
        self.root.after(10, lambda: self.canvas.yview_moveto(1.0))
 
    def bot_say(self, text):
        self._add_bubble(text, sender="bot")
 
    def user_say(self, text):
        self._add_bubble(text, sender="user")
 
    def _welcome(self):
        self.bot_say("Hi! I'm TravelMate 👋 Your tourism planning assistant.")
        self.bot_say("Use the buttons on the left, or just type a question below and press Enter.")
 
    # ---------------------------------------------------
    # FREE-TEXT INPUT
    # ---------------------------------------------------
    def send_message(self):
        text = self.entry.get().strip()
        if not text:
            return
        self.entry.delete(0, tk.END)
        self.user_say(text)
 
        if text.lower() in EXIT_WORDS:
            self.bot_say("Goodbye! Have an amazing trip. ✈️")
            self.root.after(1200, self.root.destroy)
            return
 
        reply, needs_fallback = free_text_reply(text)
 
        if needs_fallback == "help":
            self.show_help()
            return
 
        if needs_fallback is True:
            # No rule matched confidently -- try the AI hybrid, or graceful fallback.
            if session.get("api_key"):
                self._ask_ai_threaded(text)
            else:
                self.bot_say(FALLBACK)
            return
 
        self.bot_say(reply)
 
    def _ask_ai_threaded(self, user_text):
        """Runs the API call off the main thread so the UI never freezes."""
        thinking_bubble = self._add_thinking_bubble()
 
        def worker():
            answer = ask_ai(user_text)
            self.root.after(0, lambda: self._replace_thinking_bubble(thinking_bubble, answer))
 
        threading.Thread(target=worker, daemon=True).start()
 
    def _add_thinking_bubble(self):
        row = tk.Frame(self.messages_frame, bg=BG_CHAT)
        row.pack(fill="x", pady=6, padx=6)
        bubble = tk.Label(row, text="TravelMate is thinking…", bg=BUBBLE_BOT, fg=TEXT_BOT,
                           font=("Segoe UI", 11, "italic"), padx=14, pady=10)
        bubble.pack(side="left", anchor="w")
        self.root.after(10, lambda: self.canvas.yview_moveto(1.0))
        return bubble
 
    def _replace_thinking_bubble(self, bubble, new_text):
        bubble.configure(text=new_text, font=FONT_MAIN)
        self.root.after(10, lambda: self.canvas.yview_moveto(1.0))
 
    # ---------------------------------------------------
    # QUICK ACTION: DESTINATIONS
    # ---------------------------------------------------
    def open_destinations(self):
        win = self._popup("Find a Destination", 360, 200)
        tk.Label(win, text="What kind of trip are you in the mood for?",
                  font=FONT_MAIN, bg="white").pack(pady=(20, 10))
 
        vibe_var = tk.StringVar(value="Beach")
        dropdown = ttk.Combobox(win, textvariable=vibe_var, values=list(DESTINATIONS.keys()),
                                 state="readonly", font=FONT_MAIN)
        dropdown.pack(pady=6)
 
        def submit():
            vibe = vibe_var.get()
            places = ", ".join(f"{p} ({c})" for p, c in DESTINATIONS[vibe])
            self.user_say(f"Show me {vibe.lower()} destinations")
            self.bot_say(f"For {_article(vibe)} {vibe.lower()} trip, consider: {places}")
            win.destroy()
 
        self._popup_submit_btn(win, submit)
 
    # ---------------------------------------------------
    # QUICK ACTION: BUDGET ESTIMATOR
    # ---------------------------------------------------
    def open_budget(self):
        win = self._popup("Budget Estimator", 360, 260)
 
        tk.Label(win, text="How many days is your trip?", font=FONT_MAIN, bg="white").pack(pady=(20, 6))
        days_entry = tk.Entry(win, font=FONT_MAIN, justify="center")
        days_entry.insert(0, "5")
        days_entry.pack(pady=4)
 
        tk.Label(win, text="Travel style:", font=FONT_MAIN, bg="white").pack(pady=(14, 6))
        style_var = tk.StringVar(value="Mid-range")
        dropdown = ttk.Combobox(win, textvariable=style_var, values=list(BUDGET_RATE_PER_DAY.keys()),
                                 state="readonly", font=FONT_MAIN)
        dropdown.pack(pady=4)
 
        def submit():
            try:
                days = int(days_entry.get())
                if days <= 0:
                    raise ValueError
            except ValueError:
                messagebox.showerror("Invalid input", "Please enter a valid number of days.")
                return
            style = style_var.get()
            rate = BUDGET_RATE_PER_DAY[style]
            total = rate * days
            self.user_say(f"Estimate budget: {days} days, {style}")
            self.bot_say(f"Estimated cost for a {days}-day {style.lower()} trip: "
                         f"₹{total:,} (≈ ₹{rate:,}/day, excluding flights).")
            win.destroy()
 
        self._popup_submit_btn(win, submit)
 
    # ---------------------------------------------------
    # QUICK ACTION: PACKING LIST
    # ---------------------------------------------------
    def open_packing(self):
        win = self._popup("Packing List Generator", 360, 200)
        tk.Label(win, text="What type of trip are you packing for?",
                  font=FONT_MAIN, bg="white").pack(pady=(20, 10))
 
        kind_var = tk.StringVar(value="Beach")
        dropdown = ttk.Combobox(win, textvariable=kind_var, values=list(PACKING_LISTS.keys()),
                                 state="readonly", font=FONT_MAIN)
        dropdown.pack(pady=6)
 
        def submit():
            kind = kind_var.get()
            checklist = "\n • " + "\n • ".join(PACKING_LISTS[kind])
            self.user_say(f"Packing list for {kind.lower()} trip")
            self.bot_say(f"Here's your {kind.lower()} packing checklist:{checklist}")
            win.destroy()
 
        self._popup_submit_btn(win, submit)
 
    # ---------------------------------------------------
    # QUICK ACTION: CURRENCY CONVERTER
    # ---------------------------------------------------
    def open_currency(self):
        win = self._popup("Currency Converter", 360, 260)
 
        tk.Label(win, text="Amount:", font=FONT_MAIN, bg="white").pack(pady=(20, 4))
        amt_entry = tk.Entry(win, font=FONT_MAIN, justify="center")
        amt_entry.insert(0, "100")
        amt_entry.pack(pady=4)
 
        row = tk.Frame(win, bg="white")
        row.pack(pady=14)
 
        from_var = tk.StringVar(value="USD")
        to_var = tk.StringVar(value="INR")
        codes = list(CURRENCY_RATES_TO_INR.keys())
 
        tk.Label(row, text="From", bg="white", font=("Segoe UI", 9)).grid(row=0, column=0, padx=10)
        tk.Label(row, text="To", bg="white", font=("Segoe UI", 9)).grid(row=0, column=1, padx=10)
        ttk.Combobox(row, textvariable=from_var, values=codes, state="readonly", width=8).grid(row=1, column=0, padx=10)
        ttk.Combobox(row, textvariable=to_var, values=codes, state="readonly", width=8).grid(row=1, column=1, padx=10)
 
        def submit():
            try:
                amount = float(amt_entry.get())
            except ValueError:
                messagebox.showerror("Invalid input", "Please enter a valid amount.")
                return
            frm, to = from_var.get(), to_var.get()
            in_inr = amount * CURRENCY_RATES_TO_INR[frm]
            converted = in_inr / CURRENCY_RATES_TO_INR[to]
            self.user_say(f"Convert {amount:g} {frm} to {to}")
            self.bot_say(f"{amount:g} {frm} ≈ {converted:,.2f} {to} (offline demo rate)")
            win.destroy()
 
        self._popup_submit_btn(win, submit)
 
    # ---------------------------------------------------
    # QUICK ACTION: ITINERARY
    # ---------------------------------------------------
    def open_itinerary(self):
        win = self._popup("My Itinerary", 380, 340)
 
        tk.Label(win, text="Add a stop:", font=FONT_MAIN, bg="white").pack(pady=(16, 4))
        place_entry = tk.Entry(win, font=FONT_MAIN, justify="center")
        place_entry.pack(pady=4)
 
        listbox = tk.Listbox(win, font=FONT_MAIN, height=6)
        listbox.pack(pady=10, padx=20, fill="both", expand=True)
        for p in session["itinerary"]:
            listbox.insert(tk.END, p)
 
        def add_stop():
            place = place_entry.get().strip().title()
            if not place:
                return
            session["itinerary"].append(place)
            listbox.insert(tk.END, place)
            place_entry.delete(0, tk.END)
 
        def save_and_close():
            if not session["itinerary"]:
                messagebox.showinfo("Nothing to save", "Add at least one stop first.")
                return
            with open("my_itinerary.txt", "w", encoding="utf-8") as f:
                f.write(f"Trip Itinerary - generated {datetime.now().strftime('%Y-%m-%d %H:%M')}\n")
                f.write("=" * 40 + "\n")
                for i, place in enumerate(session["itinerary"], start=1):
                    f.write(f"{i}. {place}\n")
            self.user_say("Save my itinerary")
            self.bot_say(f"Saved {len(session['itinerary'])} stop(s) to 'my_itinerary.txt'.")
            win.destroy()
 
        btn_row = tk.Frame(win, bg="white")
        btn_row.pack(pady=8)
        tk.Button(btn_row, text="+ Add", command=add_stop, bg="#e2e8f0",
                  relief="flat", padx=12, pady=6, cursor="hand2").pack(side="left", padx=6)
        tk.Button(btn_row, text="Save to file", command=save_and_close, bg=ACCENT, fg="white",
                  relief="flat", padx=12, pady=6, cursor="hand2").pack(side="left", padx=6)
 
    # ---------------------------------------------------
    # QUICK ACTION: FACT / HELP
    # ---------------------------------------------------
    def show_fact(self):
        self.user_say("Tell me a travel fact")
        self.bot_say(random.choice(TRAVEL_FACTS))
 
    def show_help(self):
        self.user_say("Help")
        self.bot_say(
            "Here's how to use me:\n"
            "• Click any button on the left for guided help (destinations, budget, "
            "packing, currency, itinerary).\n"
            "• Type naturally too -- 'where should I go for a beach trip?', "
            "'how much for 5 days?', 'best time to visit tokyo' all work.\n"
            "• Turn on 🔑 Smart Answers (top of sidebar) with your own Anthropic API "
            "key and I can answer literally anything else you ask."
        )
 
    # ---------------------------------------------------
    # SMART ANSWERS (optional AI hybrid) SETUP
    # ---------------------------------------------------
    def open_api_key_popup(self):
        win = self._popup("Enable Smart Answers", 380, 260)
 
        tk.Label(win, text="🔑 Smart Answers (optional)", font=FONT_BOLD, bg="white").pack(pady=(18, 4))
        tk.Label(
            win,
            text=("When my rules can't answer something, I can pass the\n"
                  "question to Claude so I can respond to almost anything.\n"
                  "Paste your own Anthropic API key below (kept in memory\n"
                  "only, never saved to disk)."),
            font=("Segoe UI", 9), bg="white", justify="left", fg="#475569"
        ).pack(padx=20, pady=(0, 10))
 
        key_entry = tk.Entry(win, font=FONT_MAIN, show="•", width=34)
        if session.get("api_key"):
            key_entry.insert(0, session["api_key"])
        key_entry.pack(pady=6)
 
        def enable():
            key = key_entry.get().strip()
            if not key:
                messagebox.showerror("Missing key", "Paste a valid API key, or click Disable instead.")
                return
            if anthropic is None:
                messagebox.showerror(
                    "Package missing",
                    "Run this in your terminal first, then reopen the app:\n\npip install anthropic"
                )
                return
            session["api_key"] = key
            self.smart_status_lbl.configure(text="🔑  Smart Answers: ON", fg=ACCENT)
            self.bot_say("Smart Answers enabled -- ask me anything now! 🚀")
            win.destroy()
 
        def disable():
            session["api_key"] = None
            self.smart_status_lbl.configure(text="🔑  Smart Answers: OFF", fg="#f87171")
            self.bot_say("Smart Answers turned off. I'll stick to my own rules.")
            win.destroy()
 
        btn_row = tk.Frame(win, bg="white")
        btn_row.pack(pady=16)
        tk.Button(btn_row, text="Enable", command=enable, bg=ACCENT, fg="white",
                  relief="flat", padx=16, pady=8, cursor="hand2").pack(side="left", padx=6)
        tk.Button(btn_row, text="Disable", command=disable, bg="#e2e8f0",
                  relief="flat", padx=16, pady=8, cursor="hand2").pack(side="left", padx=6)
 
    # ---------------------------------------------------
    # POPUP HELPERS
    # ---------------------------------------------------
    def _popup(self, title, w, h):
        win = tk.Toplevel(self.root)
        win.title(title)
        win.geometry(f"{w}x{h}")
        win.configure(bg="white")
        win.resizable(False, False)
        win.transient(self.root)
        win.grab_set()
        return win
 
    def _popup_submit_btn(self, win, command):
        tk.Button(win, text="Submit", command=command, bg=ACCENT, fg="white",
                  font=FONT_BOLD, relief="flat", padx=20, pady=8,
                  cursor="hand2").pack(pady=18)
 
 
# ==========================================================
# ENTRY POINT
# ==========================================================
if __name__ == "__main__":
    root = tk.Tk()
    app = TravelMateApp(root)
    root.mainloop()
 

