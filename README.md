# 🎃 Spooky Mansion 🕯️

*A Halloween-themed command-line adventure — explore, survive, and escape.*

![Spooky Mansion GIF](spooky-mansion.gif)

---

## 👻 Overview

**Spooky Mansion** is a lightweight, single-file Python roguelite where you explore a haunted mansion, collect cursed ritual items, and try to escape before the horrors claim your sanity.  

It’s a vibe-coded Halloween project that got *way* out of hand — but in a good way.  
Every tile hides danger or discovery: traps, monsters, riddles, or ancient relics.  
It’s part dungeon crawl, part text adventure, and 100% spooky vibes.  

---

## 🕹️ Gameplay

You awaken in the **foyer** of an old mansion.  
Your goal:  
> Find the **Candle**, **Skull**, and **Grimoire**, then return to the foyer to perform the ritual and escape.

Beware of traps, monsters, and riddles whispered by the walls.  
Survive long enough to bring the ritual together — or join the mansion’s eternal residents.

---

## 💀 Features

- 5×5 haunted grid with fog-of-war exploration  
- Turn-based combat against a variety of monsters (Ghosts, Zombies, Vampires, Banshees, and more!)  
- Interactive riddles and puzzles with randomized challenges  
- Lightweight item system (Bandages, Holy Water, Garlic, Salt, etc.)  
- Save and load game progress (`save.json` or a custom name)  
- Deterministic seed mode for testing and repeatable runs  
- Zero dependencies — runs with just the Python standard library  
- Tastefully **vibe-coded** with care, chaos, and spooky coffee energy ☕

---

## 🧭 Commands

| Command | Description |
|----------|-------------|
| `n`, `s`, `e`, `w` | Move north, south, east, west |
| `look` | Describe your current room |
| `inventory` | Show carried items |
| `use <item>` | Use an item (Bandage, Holy Water, etc.) |
| `status` | View health, sanity, and ritual progress |
| `map` | Display discovered rooms |
| `save [file]` | Save game (default `save.json`) |
| `quit` | Exit the game |
| `help` | Show this list again |

---

## 🧟‍♂️ Monsters

The mansion’s residents include all manner of cursed and restless beings.  
Each has unique traits and weaknesses — some fear **Holy Water**, others **Salt**, and a few only fall to silver or fire.

**Full Monster Roster:**

- 👻 **Ghost** – ethereal and sanity-draining  
- 🧟 **Zombie** – slow but strong  
- 🧛 **Vampire** – deadly and cunning, weak to garlic and holy water  
- 🩻 **Skeleton** – brittle but persistent  
- 🧙 **Witch** – hexes you with dark magic  
- 🐺 **Werewolf** – savage and fast, vulnerable to silver  
- 🩹 **Mummy** – wrapped in ancient curses, flammable  
- **Poltergeist** – mischievous spirit that may steal items  
- 🎃 **Pumpkin Fiend** – seasonal menace that explodes on death  
- 👤 **Shadow** – elusive shape that dodges attacks  
- **Ghoul** – regenerates slightly after feeding  
- **Banshee** – screams to reduce your sanity  
- 👿 **Demon** – the ultimate evil; fear the infernal

Defeating these monsters can reward healing items or rare loot — but some fights are best avoided.

---

## 🪄 Items

The mansion hides both useful tools and ritual relics. Some heal, some protect, and others banish what should not be.

| Item | Type | Effect |
|------|------|---------|
| **Candle** | Ritual Item | One of the three items required to complete the escape ritual. |
| **Skull** | Ritual Item | A cursed relic tied to the mansion’s dark power. |
| **Grimoire** | Ritual Item | The ancient book that completes the ritual circle. |
| **Bandage** | Common Item | Restores a small amount of health. |
| **Holy Water** | Common Item | Damages undead and spirits; restores sanity when used outside combat. |
| **Garlic** | Common Item | Weakens vampires during combat. |
| **Salt** | Common Item | Repels spirits and wards against ghostly attacks. |

Collect all three ritual items, return to the foyer, and perform the ritual to win the game.

---

## 🧩 Riddles

Encounter mysterious puzzles whispered from the dark.  
Answer correctly to earn items or sanity — fail, and lose your nerve.  
There are over **30** riddles, from classic logic to Halloween-themed horrors.

---

## 🎮 Starting a New Game  

To begin a fresh adventure, simply run the game from your terminal:

`python spooky_mansion.py`

You can also start a deterministic (testable) run with a fixed random seed:

`python spooky_mansion.py --seed 42`

---

## 💾 Saving and Loading

Save progress anytime:

`save mygame.json`

Resume your game by running:

`python spooky_mansion.py --load mygame.json`
