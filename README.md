🧭 TravelMate — Rule-Based AI Chatbot (Tourism Edition)

Project 1 · DecodeLabs Industrial Training Kit · Batch 2026

A rule-based chatbot that plans trips — destinations, budgets, packing lists, currency conversion, and a unique Transport & Stays Finder that recommends budget-friendly buses, trains, and hotels. Built with pure control-flow and dictionary logic (no ML), with an optional hybrid AI fallback for open-ended questions.

Comes in two versions:

File	Interface
tourism_bot.py	Terminal chatbot (colored CLI)
tourism_bot_gui.py	Desktop GUI (Tkinter) — recommended for demos
✨ Features
🏖️ Destination Recommender — matches trip vibes (beach / mountain / history / adventure / city) to real places
🚏 Transport & Stays Finder (unique feature) — finds buses, trains, and hotels for a destination, auto-tagging the cheapest options as ⭐ Best Value / 💰 Budget Friendly
💰 Budget Estimator — interactive flow that calculates a trip cost from days + travel style
🎒 Smart Packing List — generates a checklist based on destination type
💱 Currency Converter — offline demo exchange rates
📅 Best Time to Visit — season lookup for popular destinations
🗺️ Itinerary Builder — add stops, view your plan, save it to a .txt file
🎲 Random Travel Facts
🧠 Flexible understanding — responds to natural phrasing ("where should I go for a beach trip?"), not just exact commands, using keyword + fuzzy matching (typo-tolerant)
🔑 Optional Smart Answers (GUI only) — hand off anything the rules can't answer to Claude, using your own Anthropic API key (kept in memory only)
📦 Requirements
Python 3.8+
No external packages required for the terminal bot
GUI version uses Tkinter (ships with standard Python — no install needed)
Optional: colorama (terminal colors) and anthropic (Smart Answers in the GUI)

Install optional extras:

bash
pip install colorama anthropic
🚀 Running the Project
Terminal version
bash
python tourism_bot.py
GUI version (recommended)
bash
python tourism_bot_gui.py

A window opens with a sidebar of quick-action buttons and a chat area — click a button or type a question and press Enter.

⚠️ File names matter. Run python tourism_bot_gui.py exactly — not python run tourism_bot_gui.py, and make sure the file is saved with underscores, not spaces.

🕹️ Example Commands (terminal)
destinations beach
besttime goa
pack mountain
currency 100 usd inr
budget
itinerary add Goa
itinerary view
itinerary save
fact
help
bye

The GUI version understands these as natural sentences too — e.g. "where should I go for a beach trip?", "how much for 5 days?", "bus to manali".

🔑 Enabling Smart Answers (GUI only, optional)
pip install anthropic
Get an API key from console.anthropic.com
In the app, click 🔑 Smart Answers: OFF in the sidebar and paste your key
Ask anything — questions the rule-based logic can't handle are passed to Claude

The key is stored in memory only for that session and is never written to disk.

🗂️ Project Structure
rule based ai chatbot/
├── tourism_bot.py          # Terminal chatbot
├── tourism_bot_gui.py      # Desktop GUI chatbot
├── my_itinerary.txt        # Generated when you save an itinerary
└── README.md                # This file
🧠 How It Works (Architecture)
User Input
    │
    ▼
Sanitize (lowercase + strip)
    │
    ▼
Keyword / Fuzzy Intent Match  ──► Match found ──► Instant rule-based reply
    │
    ▼
No match
    │
    ▼
Smart Answers enabled? ──► Yes ──► Pass to Claude API (hybrid fallback)
    │
    ▼
   No
    │
    ▼
Graceful fallback message

This mirrors a real-world hybrid AI architecture: deterministic rules handle common cases instantly and predictably (fast, traceable, zero hallucination risk), while an LLM fallback handles the long tail of open-ended questions.

📚 Key Concepts Demonstrated
Control flow & decision-making logic (if/else, dictionaries over if-elif ladders)
Continuous input loop with a clean exit condition
Dictionary-based O(1) lookups vs. linear if-elif chains
Input sanitization and fallback handling
Basic fuzzy string matching (difflib) for typo tolerance
File I/O (saving itineraries)
GUI development with Tkinter (widgets, popups, threading for non-blocking API calls)
Hybrid rule-based + LLM architecture
📄 License

Educational project — DecodeLabs Industrial Training Kit, Batch 2026.

📬 Contact

DecodeLabs 📞 +91 89330 06408 ✉️ decodelabs.tech@gmail.com 🌐 www.decodelabs.tech 📍 Greater Lucknow, India