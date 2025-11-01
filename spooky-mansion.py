#!/usr/bin/env python3
"""
Spooky Mansion - a Halloween-themed CLI roguelite.
Explore a haunted grid, collect ritual items, survive monsters, and escape!

Portfolio highlights:
- Clean architecture (Game, Player, World, Encounter systems)
- argparse, dataclasses, typing
- Deterministic seeding for tests
- Simple save/load (JSON) with tuple-key serialization
- Defensive input parsing + graceful exits
- Minimal logging for debugging (spooky.log)
"""
from __future__ import annotations

import argparse
import json
import logging
import os
import random
import sys
import textwrap
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional, Tuple

# ---------- Logging ----------
LOG_PATH = "spooky.log"
logging.basicConfig(
    filename=LOG_PATH,
    level=logging.INFO,
    format="%(asctime)s %(levelname)s: %(message)s",
)

# ---------- ANSI helpers (fallback if unsupported) ----------
def color(s: str, code: str) -> str:
    if sys.stdout.isatty():
        return f"\033[{code}m{s}\033[0m"
    return s

def green(s: str) -> str: return color(s, "32")
def red(s: str) -> str: return color(s, "31")
def yellow(s: str) -> str: return color(s, "33")
def cyan(s: str) -> str: return color(s, "36")
def magenta(s: str) -> str: return color(s, "35")
def bold(s: str) -> str: return color(s, "1")

# ---------- Game data ----------
MAP_SIZE = 5
FOYER: Tuple[int, int] = (0, 0)
RITUAL_ITEMS = {"Candle", "Skull", "Grimoire"}
COMMON_ITEMS = {"Bandage", "Holy Water", "Garlic", "Salt"}

class TileType(Enum):
    EMPTY = "."
    TRAP = "^"
    TREASURE = "*"
    MONSTER = "!"
    PUZZLE = "?"

@dataclass
class Entity:
    name: str
    hp: int
    attack: Tuple[int, int]  # (min, max)

    def is_alive(self) -> bool:
        return self.hp > 0

    def roll_damage(self) -> int:
        return random.randint(*self.attack)

@dataclass
class Player(Entity):
    sanity: int = 10
    inventory: List[str] = field(default_factory=list)
    position: Tuple[int, int] = field(default_factory=lambda: FOYER)
    seen: Dict[Tuple[int, int], bool] = field(default_factory=dict)

    def add_item(self, item: str) -> None:
        self.inventory.append(item)

    def has_all_ritual_items(self) -> bool:
        return all(item in self.inventory for item in RITUAL_ITEMS)

@dataclass
class Monster(Entity):
    kind: str = "Monster"

    @staticmethod
    def random_monster() -> "Monster":
        table = [
            ("Ghost", 8, (1, 4)),
            ("Zombie", 10, (2, 5)),
            ("Vampire", 12, (3, 6)),
            ("Skeleton", 9, (2, 5)),
            ("Witch", 11, (2, 6)),
            ("Werewolf", 14, (3, 7)),
            ("Mummy", 10, (1, 4)),
            ("Poltergeist", 7, (1, 5)),
            ("Pumpkin Fiend", 8, (2, 5)),
            ("Shadow", 9, (1, 3)),
            ("Ghoul", 10, (2, 5)),
            ("Banshee", 9, (1, 5)),
            ("Demon", 15, (4, 8)),
        ]
        name, hp, atk = random.choice(table)
        return Monster(name=name, hp=hp, attack=atk, kind=name)

@dataclass
class Tile:
    ttype: TileType
    revealed: bool = False
    payload: Optional[dict] = None
    triggered: bool = False

@dataclass
class World:
    size: int = MAP_SIZE
    grid: Dict[Tuple[int, int], Tile] = field(default_factory=dict)

    def in_bounds(self, pos: Tuple[int, int]) -> bool:
        x, y = pos
        return 0 <= x < self.size and 0 <= y < self.size

    def tile(self, pos: Tuple[int, int]) -> Tile:
        return self.grid.setdefault(pos, Tile(TileType.EMPTY))

    def reveal(self, pos: Tuple[int, int]) -> None:
        self.tile(pos).revealed = True

    def render_map(self, player_pos: Tuple[int, int], seen: Dict[Tuple[int, int], bool]) -> str:
        # Fog-of-war mini-map
        lines: List[str] = []
        for y in range(self.size):
            row = []
            for x in range(self.size):
                pos = (x, y)
                char = "?"
                if seen.get(pos) or pos == player_pos:
                    if pos == player_pos:
                        char = "P"
                    elif pos == FOYER:
                        char = "F"
                    else:
                        tile = self.tile(pos)
                        char = tile.ttype.value
                row.append(char)
            lines.append(" ".join(row))
        return "\n".join(lines)

# ---------- Position key helpers for JSON ----------
def pos_to_key(pos: Tuple[int, int]) -> str:
    x, y = pos
    return f"{x},{y}"

def key_to_pos(key: str) -> Tuple[int, int]:
    x_str, y_str = key.split(",")
    return (int(x_str), int(y_str))

# ---------- Encounters ----------
def encounter_trap(player: Player) -> str:
    dmg = random.randint(1, 4)
    player.hp = max(0, player.hp - dmg)
    player.sanity = max(0, player.sanity - 1)
    return red(f"A hidden spike trap! You take {dmg} damage and lose 1 sanity.")

def encounter_treasure(player: Player, tile: Tile) -> str:
    # Either ritual item or common item
    if tile.payload and tile.payload.get("item"):
        item = tile.payload["item"]
    else:
        pool = list((RITUAL_ITEMS | COMMON_ITEMS) - set(player.inventory))
        item = random.choice(pool) if pool else "Bandage"
        tile.payload = {"item": item}
    player.add_item(item)
    return green(f"You found a {item}!")

def encounter_puzzle(player: Player) -> str:
    riddles = [
        # Classic logic riddles
        {"q": "I have cities but no houses, mountains but no trees, and water but no fish. What am I?", "a": "map"},
        {"q": "What gets wetter the more it dries?", "a": "towel"},
        {"q": "The more you take, the more you leave behind. What am I?", "a": "footsteps"},
        {"q": "What has many teeth but can’t bite?", "a": "comb"},
        {"q": "What has a head and a tail but no body?", "a": "coin"},
        {"q": "What belongs to you but others use it more than you do?", "a": "name"},
        {"q": "What has keys but can’t open locks?", "a": "piano"},
        {"q": "What has one eye but cannot see?", "a": "needle"},
        {"q": "What can fill a room but takes up no space?", "a": "light"},
        {"q": "What runs but never walks, has a mouth but never talks?", "a": "river"},
        {"q": "Feed me and I live, give me a drink and I die. What am I?", "a": "fire"},
        {"q": "What has to be broken before you can use it?", "a": "egg"},
        {"q": "I shave every day, but my beard stays the same. Who am I?", "a": "barber"},
        {"q": "What can you hold in your left hand but not in your right?", "a": "right hand"},
        {"q": "What has lots of eyes but can’t see?", "a": "potato"},
        {"q": "If you drop me I’m sure to crack, but give me a smile and I’ll smile back. What am I?", "a": "mirror"},
        {"q": "What goes up but never comes down?", "a": "age"},
        {"q": "I’m tall when I’m young and short when I’m old. What am I?", "a": "candle"},
        {"q": "What has a neck but no head?", "a": "bottle"},
        {"q": "What has hands but can’t clap?", "a": "clock"},

        # Sound / sense
        {"q": "I speak without a mouth and hear without ears. I have no body, but I come alive with wind. What am I?", "a": "echo"},
        {"q": "The more of me there is, the less you see. What am I?", "a": "darkness"},
        {"q": "I can fly without wings and cry without eyes. What am I?", "a": "cloud"},
        {"q": "What disappears as soon as you say its name?", "a": "silence"},
        {"q": "You can see me in water, but I never get wet. What am I?", "a": "reflection"},
        {"q": "I follow you by day, but vanish at night. What am I?", "a": "shadow"},

        # Wordplay / object
        {"q": "I start with an E, end with an E, and contain one letter. What am I?", "a": "envelope"},
        {"q": "I have a ring, but no finger. What am I?", "a": "phone"},
        {"q": "What has pages but isn’t a plant?", "a": "book"},
        {"q": "What has a bark, but no bite, and doesn’t growl?", "a": "tree"},
        {"q": "What invention lets you look right through a wall?", "a": "window"},

        # Time & life
        {"q": "I am not alive, yet I grow; I don’t have lungs, yet I need air. What am I?", "a": "fire"},
        {"q": "What moves around the world but stays in the corner?", "a": "stamp"},
        {"q": "What can travel the world while staying in the same spot?", "a": "stamp"},
        {"q": "I am measured in hours and serve by being devoured. What am I?", "a": "candle"},
        {"q": "What is so fragile that saying its name breaks it?", "a": "silence"},

        # Spooky / Halloween flavor
        {"q": "I have a lid and a body but no breath. The rich need me, the poor have me, and if you eat me you die. What am I?", "a": "nothing"},  # playful twist
        {"q": "I’m a home for the dead, carried by the living. What am I?", "a": "coffin"},
        {"q": "I hang in corners and spin all night, catching what flees the light. What am I?", "a": "spiderweb"},
        {"q": "Orange grin with candle light, I guard the porch on Halloween night. What am I?", "a": "jack o lantern"},
        {"q": "I can be cracked, made, told, and played. What am I?", "a": "joke"},
        {"q": "I’m found in a graveyard but I never died. What am I?", "a": "tombstone"},
        {"q": "I drink without a mouth and fly without wings; I only come out when the moonlight sings. What am I?", "a": "bat"},
        {"q": "I ride the wind but don’t have feet; witches use me for a seat. What am I?", "a": "broom"},
        {"q": "I rattle when I’m angry and I grin without skin. What am I?", "a": "skeleton"},
    ]
    r = random.choice(riddles)
    print(yellow("A whispering voice poses a riddle..."))
    print(cyan(r["q"]))
    ans = input("> ").strip().lower()
    if r["a"] in ans:
        # reward: sanity or item
        if random.random() < 0.5:
            player.sanity = min(12, player.sanity + 2)
            return green("The spirits are pleased. You gain 2 sanity.")
        else:
            item_candidates = COMMON_ITEMS - set(player.inventory)
            item = random.choice(list(item_candidates)) if item_candidates else "Salt"
            player.add_item(item)
            return green(f"A hidden compartment opens. You gain {item}.")
    else:
        player.sanity = max(0, player.sanity - 2)
        return red("The walls shriek. Wrong! You lose 2 sanity.")

def encounter_monster(player: Player) -> str:
    m = Monster.random_monster()
    print(magenta(f"A {m.name} appears!"))
    while m.is_alive() and player.is_alive():
        print(f"Your HP {player.hp}, Sanity {player.sanity} | {m.name} HP {m.hp}")
        cmd = input("Choose: [attack/use/run] > ").strip().lower()
        if cmd.startswith("a"):
            dmg = max(1, player.roll_damage())
            m.hp = max(0, m.hp - dmg)
            print(green(f"You strike the {m.name} for {dmg}."))
        elif cmd.startswith("u"):
            if not player.inventory:
                print(yellow("You fumble—no items to use."))
            else:
                print("Inventory:", ", ".join(player.inventory))
                item = input("Use which? > ").strip()
                if item not in player.inventory:
                    print(yellow("That item isn't in your pack."))
                else:
                    outcome = use_item_in_combat(player, m, item)
                    print(outcome)
        elif cmd.startswith("r"):
            if random.random() < 0.5:
                print(cyan("You slip into the shadows and escape!"))
                return "You fled."
            else:
                print(yellow("The monster blocks your path!"))
        else:
            print("Invalid choice.")
        # Monster turn if alive
        if m.is_alive():
            spirits = {"Ghost", "Poltergeist", "Specter", "Banshee"}
            ward = 1 if ("Salt" in player.inventory and m.kind in spirits) else 0
            mdmg = max(1, m.roll_damage() - ward)
            player.hp = max(0, player.hp - mdmg)
            print(red(f"The {m.name} claws for {mdmg}."))
            if random.random() < 0.25:
                player.sanity = max(0, player.sanity - 1)
                print(red("Your courage falters (-1 sanity)."))
    if player.is_alive():
        # reward on victory
        if random.random() < 0.6:
            item_candidates = COMMON_ITEMS - set(player.inventory)
            item = random.choice(list(item_candidates)) if item_candidates else "Bandage"
            player.add_item(item)
            print(green(f"The {m.name} drops {item}."))
        return green(f"You defeated the {m.name}!")
    return red("You have fallen...")

def use_item_in_combat(player: Player, m: Monster, item: str) -> str:
    """Item effects in combat, extended for more monsters."""
    def deal(dmg: int) -> int:
        m.hp = max(0, m.hp - dmg)
        return dmg

    # Healing
    if item == "Bandage":
        heal = random.randint(3, 6)
        player.hp += heal
        player.inventory.remove(item)
        return green(f"You patch wounds (+{heal} HP).")

    # Offensive / utility items
    if item == "Holy Water":
        # Strong vs undead/spirits/demonic casters
        strong = {"Vampire", "Ghost", "Banshee", "Specter", "Poltergeist", "Mummy", "Demon", "Witch"}
        dmg = random.randint(5, 8) if m.kind in strong else random.randint(2, 4)
        deal(dmg)
        player.inventory.remove(item)
        return green(f"Hiss! The {m.name} takes {dmg} damage.")

    if item == "Garlic":
        if m.kind == "Vampire":
            deal(4)
            player.inventory.remove(item)
            return green("The vampire recoils (-4 HP)!")
        return yellow("It smells nice. Not helpful.")

    if item == "Salt":
        # Stuns or harms spirits; otherwise just flavor
        spirit_kinds = {"Ghost", "Poltergeist", "Specter", "Banshee"}
        if m.kind in spirit_kinds and random.random() < 0.5:
            dmg = random.randint(3, 5)
            deal(dmg)
            return green(f"Salt circle flares! {m.name} staggers (-{dmg} HP).")
        return yellow("You scatter salt. Spooky.")

    # Optional: if you later add this item to COMMON_ITEMS, it's ready.
    if item == "Silver Dagger":
        # Strong vs Werewolf, decent vs others
        dmg = 6 if m.kind == "Werewolf" else 3
        deal(dmg)
        # Don't auto-remove; it's a weapon, not a consumable
        return green(f"You strike with the silver dagger (-{dmg} HP).")

    return yellow("Nothing happens...")

# ---------- Game engine ----------
@dataclass
class Game:
    world: World
    player: Player
    running: bool = True
    won: bool = False

    def describe_tile(self, pos: Tuple[int, int]) -> None:
        tile = self.world.tile(pos)
        t = tile.ttype
        if t == TileType.EMPTY:
            print("Dust and cobwebs.")
        elif t == TileType.TRAP:
            print("Something feels off...")
        elif t == TileType.TREASURE:
            print("A glint catches your eye.")
        elif t == TileType.MONSTER:
            print("You sense a malevolent presence.")
        elif t == TileType.PUZZLE:
            print("Strange symbols line the walls.")

    def process_tile(self, pos: Tuple[int, int]) -> None:
        tile = self.world.tile(pos)
        self.world.reveal(pos)
        self.player.seen[pos] = True
        t = tile.ttype

        if pos == FOYER and self.player.has_all_ritual_items():
            print(bold(green("You arrange the Candle, Skull, and Grimoire... The ritual completes!")))
            self.won = True
            self.running = False
            return

        # Trigger encounters only once per tile
        if getattr(tile, "triggered", False):
            return
        tile.triggered = True

        if t == TileType.TRAP:
            print(encounter_trap(self.player))
        elif t == TileType.TREASURE:
            print(encounter_treasure(self.player, tile))
        elif t == TileType.MONSTER:
            print(encounter_monster(self.player))
        elif t == TileType.PUZZLE:
            print(encounter_puzzle(self.player))

    def move(self, dx: int, dy: int) -> None:
        x, y = self.player.position
        new_pos = (x + dx, y + dy)
        if not self.world.in_bounds(new_pos):
            print(yellow("A wall of shadow blocks your way."))
            return
        self.player.position = new_pos
        logging.info("Moved to %s", new_pos)
        self.process_tile(new_pos)

    def show_status(self) -> None:
        print(f"HP: {self.player.hp} | Sanity: {self.player.sanity}")
        needed = RITUAL_ITEMS - set(self.player.inventory)
        if not needed:
            print(green("Ritual: READY (return to the foyer to escape)"))
        else:
            print(yellow(f"Ritual items needed: {', '.join(sorted(needed))}"))

    def show_inventory(self) -> None:
        if self.player.inventory:
            print("Inventory:", ", ".join(self.player.inventory))
        else:
            print("Your pockets are empty.")

    def show_map(self) -> None:
        print(self.world.render_map(self.player.position, self.player.seen))

    def save(self, path: str) -> None:
        # Ensure folder exists if user passed a nested path
        dir_name = os.path.dirname(path)
        if dir_name:
            os.makedirs(dir_name, exist_ok=True)

        data = {
            "player": {
                "name": self.player.name,
                "hp": self.player.hp,
                "attack": list(self.player.attack),  # JSON-friendly
                "sanity": self.player.sanity,
                "inventory": list(self.player.inventory),
                "position": list(self.player.position),
                "seen": {pos_to_key(k): v for k, v in self.player.seen.items()},
            },
            "world": {
                "size": self.world.size,
                "grid": {
                    pos_to_key((x, y)): {
                        "ttype": tile.ttype.name,
                        "revealed": tile.revealed,
                        "payload": tile.payload,
                        "triggered": getattr(tile, "triggered", False),
                    }
                    for (x, y), tile in self.world.grid.items()
                },
            },
        }
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
        print(green(f"Game saved to {path}."))

    @staticmethod
    def load(path: str) -> "Game":
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)

        p = data["player"]
        player = Player(
            name=p["name"],
            hp=int(p["hp"]),
            attack=tuple(p["attack"]),
            sanity=int(p["sanity"]),
            inventory=list(p.get("inventory", [])),
            position=tuple(p.get("position", [0, 0])),
            seen={key_to_pos(k): bool(v) for k, v in p.get("seen", {}).items()},
        )

        w = World(size=int(data["world"]["size"]))
        for k, v in data["world"]["grid"].items():
            x, y = key_to_pos(k)
            tile = Tile(TileType[v["ttype"]], bool(v["revealed"]), v.get("payload"))
            if v.get("triggered"):
                tile.triggered = True
            w.grid[(x, y)] = tile

        return Game(world=w, player=player)

# ---------- World generation ----------
def generate_world(size: int = MAP_SIZE) -> World:
    w = World(size=size)
    # Seed tiles with a balanced mix
    coords = [(x, y) for x in range(size) for y in range(size) if (x, y) != FOYER]
    random.shuffle(coords)

    def place(kind: TileType, count: int, payloads: Optional[List[dict]] = None):
        for i in range(count):
            if not coords:
                break
            pos = coords.pop()
            w.grid[pos] = Tile(kind, revealed=False, payload=(payloads[i] if payloads and i < len(payloads) else None))

    # Ensure all ritual items are present
    payloads = [{"item": itm} for itm in sorted(RITUAL_ITEMS)]
    place(TileType.TREASURE, count=3, payloads=payloads)

    # Random mix
    place(TileType.TRAP, count=4)
    place(TileType.MONSTER, count=5)
    place(TileType.PUZZLE, count=3)
    # Fill remaining with empties/occasional treasure
    for pos in coords:
        if random.random() < 0.15:
            w.grid[pos] = Tile(TileType.TREASURE)
        else:
            w.grid[pos] = Tile(TileType.EMPTY)
    # Foyer should be revealed
    w.reveal(FOYER)
    return w

# ---------- Game loop ----------
def main() -> int:
    parser = argparse.ArgumentParser(
        prog="spooky_mansion",
        description="Explore a haunted mansion, collect ritual items, and escape.",
    )
    parser.add_argument("--seed", type=int, help="Random seed (for deterministic runs).")
    parser.add_argument("--load", type=str, help="Load a saved game from JSON.")
    args = parser.parse_args()

    if args.seed is not None:
        random.seed(args.seed)

    try:
        if args.load:
            game = Game.load(args.load)
            print(green(f"Loaded game from {args.load}."))
        else:
            world = generate_world()
            player = Player(name="You", hp=20, attack=(2, 5))
            player.seen[FOYER] = True
            game = Game(world=world, player=player)

        print(bold(magenta("\n🕯️  Welcome to Spooky Mansion  🕯️")))
        print(textwrap.fill(
            "Find the Candle, Skull, and Grimoire. Return to the foyer (F) and perform "
            "the ritual to escape. Beware of traps and monsters!", width=78
        ))
        print("\nType 'help' for commands.\n")

        game.process_tile(game.player.position)

        while game.running and game.player.is_alive():
            cmd = input("> ").strip().lower()
            logging.info("CMD: %s", cmd)
            if not cmd:
                continue
            if cmd in {"n", "north"}:
                game.move(0, -1)
            elif cmd in {"s", "south"}:
                game.move(0, 1)
            elif cmd in {"e", "east"}:
                game.move(1, 0)
            elif cmd in {"w", "west"}:
                game.move(-1, 0)
            elif cmd == "look":
                game.describe_tile(game.player.position)
            elif cmd == "status":
                game.show_status()
            elif cmd == "inventory":
                game.show_inventory()
            elif cmd.startswith("use "):
                item = cmd[4:].strip()
                if item in game.player.inventory:
                    # Use out of combat: small effects
                    if item == "Bandage":
                        heal = random.randint(2, 4)
                        game.player.hp += heal
                        game.player.inventory.remove(item)
                        print(green(f"You tend your wounds (+{heal} HP)."))
                    elif item == "Holy Water":
                        game.player.sanity = min(12, game.player.sanity + 1)
                        game.player.inventory.remove(item)
                        print(green("You feel protected (+1 sanity)."))
                    else:
                        print(yellow("Best saved for combat..."))
                else:
                    print(yellow("You don't have that."))
            elif cmd == "map":
                game.show_map()
            elif cmd.startswith("save"):
                parts = cmd.split(maxsplit=1)
                path = (parts[1] if len(parts) == 2 else "save.json")
                try:
                    game.save(path)
                except OSError as e:
                    print(red(f"Failed to save: {e}"))
                except (TypeError, ValueError) as e:
                    print(red(f"Serialization error: {e}"))
            elif cmd in {"help", "h", "?"}:
                print(textwrap.dedent("""\
                    Commands:
                      n/s/e/w        Move
                      look           Describe the room
                      inventory      Show items
                      use <item>     Use item (Bandage/Holy Water/etc.)
                      status         Show HP/Sanity and ritual status
                      map            Show discovered map
                      save [file]    Save game (default save.json)
                      quit           Exit game
                """))
            elif cmd in {"quit", "exit"}:
                print("Goodbye...")
                game.running = False
            else:
                print(yellow("Unrecognized command. Type 'help'."))

            if game.player.hp <= 0:
                break

        if game.won:
            print(bold(green("\n✨ The ritual completes. Dawn breaks. You are free! ✨")))
            return 0
        if not game.player.is_alive():
            print(bold(red("\n💀 Your story ends in the Spooky Mansion... 💀")))
            return 1
        return 0
    except KeyboardInterrupt:
        print("\nInterrupted. Stay spooky!")
        return 130

if __name__ == "__main__":
    sys.exit(main())
