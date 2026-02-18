#!/usr/bin/env python3
"""DND Shop Keeper - a lightweight CLI shopkeeping game with DLC support."""

from __future__ import annotations

import json
import random
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Dict, List

BASE_DIR = Path(__file__).resolve().parent
CONTINUE_DIR = BASE_DIR / "continue"
DLC_DIR = CONTINUE_DIR / "dlc"
SAVE_FILE = CONTINUE_DIR / "savegame.json"


RARITY_MULTIPLIERS = {
    "common": 1.0,
    "uncommon": 1.5,
    "rare": 2.5,
    "epic": 4.0,
    "legendary": 7.0,
}

CONDITION_MULTIPLIERS = {
    "pristine": 1.2,
    "used": 1.0,
    "worn": 0.8,
    "broken": 0.45,
}


@dataclass
class Item:
    name: str
    category: str
    base_copper: int
    rarity: str = "common"
    condition: str = "used"

    @property
    def price_copper(self) -> int:
        rarity_mod = RARITY_MULTIPLIERS.get(self.rarity, 1.0)
        condition_mod = CONDITION_MULTIPLIERS.get(self.condition, 1.0)
        return max(1, int(self.base_copper * rarity_mod * condition_mod))


class ShopGame:
    def __init__(self) -> None:
        self.settings = {
            "shop_name": "The Brass Lantern",
            "player_name": "Rowan",
            "difficulty": "normal",
            "tax_rate": 0.05,
            "market_volatility": 0.15,
            "haggling_bonus": 0.10,
            "dungeon_risk": "medium",
            "event_frequency": "normal",
            "day_length": 1,
            "starting_gold": 10,
            "starting_copper": 50,
            "max_daily_customers": 6,
            "allow_loans": True,
            "enable_random_fairs": True,
            "enable_reputation": True,
            "auto_save": True,
            "loved_ones": [
                {"name": "Mira", "relation": "spouse", "favorite_item": "sweet rolls"},
                {"name": "Pip", "relation": "child", "favorite_item": "toy sword"},
            ],
        }
        self.day = 1
        self.gold = 0
        self.copper = 0
        self.reputation = 0
        self.inventory: Dict[str, int] = {}
        self.catalog: Dict[str, Item] = {}
        self.messages: List[str] = []
        self._build_base_catalog()
        self._load_dlc()
        self._new_game()

    def _build_base_catalog(self) -> None:
        for item in [
            Item("bread loaf", "food", 3, "common", "used"),
            Item("smoked fish", "food", 5, "common", "used"),
            Item("iron shortsword", "weapon", 120, "common", "used"),
            Item("steel breastplate", "armor", 500, "uncommon", "used"),
            Item("slime vial", "dungeon", 18, "common", "pristine"),
            Item("mimic teeth", "dungeon", 90, "rare", "used"),
            Item("broken goblin dagger", "weapon", 40, "common", "broken"),
            Item("moonstone shard", "rare", 260, "rare", "pristine"),
        ]:
            self.catalog[item.name] = item

    def _load_dlc(self) -> None:
        DLC_DIR.mkdir(parents=True, exist_ok=True)
        for dlc_file in sorted(DLC_DIR.glob("*.json")):
            try:
                data = json.loads(dlc_file.read_text())
            except json.JSONDecodeError:
                self.messages.append(f"Skipped invalid DLC file: {dlc_file.name}")
                continue

            for item_data in data.get("items", []):
                item = Item(
                    name=item_data["name"],
                    category=item_data.get("category", "misc"),
                    base_copper=int(item_data.get("base_copper", 1)),
                    rarity=item_data.get("rarity", "common"),
                    condition=item_data.get("condition", "used"),
                )
                self.catalog[item.name] = item

            for setting_name, value in data.get("settings", {}).items():
                self.settings[setting_name] = value

            msg = data.get("welcome_message")
            if msg:
                self.messages.append(f"DLC '{dlc_file.stem}' loaded: {msg}")

    def _new_game(self) -> None:
        self.gold = int(self.settings["starting_gold"])
        self.copper = int(self.settings["starting_copper"])
        self.inventory = {"bread loaf": 4, "slime vial": 1, "iron shortsword": 1}

    def total_copper(self) -> int:
        return self.gold * 100 + self.copper

    def set_total_copper(self, value: int) -> None:
        value = max(0, value)
        self.gold = value // 100
        self.copper = value % 100

    def format_money(self, copper_total: int | None = None) -> str:
        if copper_total is None:
            copper_total = self.total_copper()
        g, c = divmod(copper_total, 100)
        return f"{g} gold, {c} copper"

    def list_catalog(self) -> List[str]:
        lines = []
        for name, item in sorted(self.catalog.items()):
            lines.append(
                f"{name} | {item.category} | {item.rarity}/{item.condition} | {item.price_copper} copper"
            )
        return lines

    def buy(self, item_name: str, qty: int) -> str:
        item = self.catalog.get(item_name)
        if not item:
            return "Item not found."
        qty = max(1, qty)
        market_shift = 1 + random.uniform(-self.settings["market_volatility"], self.settings["market_volatility"])
        gross = int(item.price_copper * qty * market_shift)
        taxed = int(gross * (1 + self.settings["tax_rate"]))
        if taxed > self.total_copper():
            return f"Not enough coin. Cost is {self.format_money(taxed)}."
        self.set_total_copper(self.total_copper() - taxed)
        self.inventory[item_name] = self.inventory.get(item_name, 0) + qty
        return f"Bought {qty} x {item_name} for {self.format_money(taxed)}."

    def sell(self, item_name: str, qty: int) -> str:
        owned = self.inventory.get(item_name, 0)
        if owned <= 0:
            return "You don't own that item."
        qty = max(1, min(qty, owned))
        item = self.catalog[item_name]
        skill_bonus = 1 + self.settings["haggling_bonus"]
        payout = int(item.price_copper * qty * 0.8 * skill_bonus)
        self.set_total_copper(self.total_copper() + payout)
        self.inventory[item_name] -= qty
        if self.inventory[item_name] <= 0:
            del self.inventory[item_name]
        self.reputation += 1
        return f"Sold {qty} x {item_name} for {self.format_money(payout)}."

    def forage_dungeon(self) -> str:
        pool = [
            "slime vial",
            "mimic teeth",
            "broken goblin dagger",
            "moonstone shard",
            "smoked fish",
        ]
        risk = self.settings["dungeon_risk"]
        penalty = {"low": 2, "medium": 5, "high": 12}.get(risk, 5)
        reward = random.choice(pool)
        self.inventory[reward] = self.inventory.get(reward, 0) + 1
        self.set_total_copper(self.total_copper() - penalty)
        return f"Dungeon run complete: found 1 x {reward} and paid {penalty} copper in travel/supplies."

    def customize_loved_ones(self) -> None:
        print("Customize loved ones (leave name empty to stop):")
        loved_ones = []
        while True:
            name = input("Name: ").strip()
            if not name:
                break
            relation = input("Relation: ").strip() or "family"
            favorite_item = input("Favorite item: ").strip() or "bread loaf"
            loved_ones.append({"name": name, "relation": relation, "favorite_item": favorite_item})
        if loved_ones:
            self.settings["loved_ones"] = loved_ones

    def save(self) -> None:
        CONTINUE_DIR.mkdir(parents=True, exist_ok=True)
        payload = {
            "day": self.day,
            "gold": self.gold,
            "copper": self.copper,
            "reputation": self.reputation,
            "inventory": self.inventory,
            "settings": self.settings,
        }
        SAVE_FILE.write_text(json.dumps(payload, indent=2))

    def load(self) -> bool:
        if not SAVE_FILE.exists():
            return False
        data = json.loads(SAVE_FILE.read_text())
        self.day = int(data.get("day", 1))
        self.gold = int(data.get("gold", 0))
        self.copper = int(data.get("copper", 0))
        self.reputation = int(data.get("reputation", 0))
        self.inventory = {k: int(v) for k, v in data.get("inventory", {}).items()}
        self.settings.update(data.get("settings", {}))
        return True

    def show_status(self) -> None:
        print(f"\n=== Day {self.day}: {self.settings['shop_name']} ===")
        print(f"Keeper: {self.settings['player_name']} | Coin: {self.format_money()} | Reputation: {self.reputation}")
        print("Loved ones:")
        for person in self.settings["loved_ones"]:
            print(f"  - {person['name']} ({person['relation']}), likes {person['favorite_item']}")
        print("Inventory:")
        if not self.inventory:
            print("  (empty)")
        for name, qty in sorted(self.inventory.items()):
            print(f"  - {name}: {qty}")
        if self.messages:
            print("News:")
            for message in self.messages:
                print(f"  * {message}")
            self.messages.clear()

    def run(self) -> None:
        print("Welcome to DND Shop Keeper!")
        if self.load():
            print("Loaded save from continue/savegame.json")
        else:
            if input("Customize loved ones now? (y/n): ").strip().lower().startswith("y"):
                self.customize_loved_ones()
            self.save()

        while True:
            self.show_status()
            print("\nOptions: [1] Catalog [2] Buy [3] Sell [4] Dungeon Run [5] Save+Next Day [6] Settings [7] Quit")
            choice = input("Choose: ").strip()

            if choice == "1":
                print("\nCatalog:")
                for line in self.list_catalog():
                    print("  -", line)
            elif choice == "2":
                item = input("Item name: ").strip()
                qty = int(input("Qty: ").strip() or "1")
                print(self.buy(item, qty))
            elif choice == "3":
                item = input("Item name: ").strip()
                qty = int(input("Qty: ").strip() or "1")
                print(self.sell(item, qty))
            elif choice == "4":
                print(self.forage_dungeon())
            elif choice == "5":
                self.day += 1
                self.save()
                print("Saved. A new business day begins.")
            elif choice == "6":
                self.configure_settings()
                self.save()
            elif choice == "7":
                self.save()
                print("Farewell, shopkeeper.")
                break
            else:
                print("Invalid option.")

    def configure_settings(self) -> None:
        print("\nEditable settings:")
        keys = [
            "shop_name",
            "player_name",
            "difficulty",
            "tax_rate",
            "market_volatility",
            "haggling_bonus",
            "dungeon_risk",
            "event_frequency",
            "day_length",
            "max_daily_customers",
            "allow_loans",
            "enable_random_fairs",
            "enable_reputation",
            "auto_save",
        ]
        for key in keys:
            print(f"- {key}: {self.settings[key]}")
        key = input("Setting to edit (blank to cancel): ").strip()
        if not key or key not in self.settings:
            return
        raw = input("New value: ").strip()
        if isinstance(self.settings[key], bool):
            self.settings[key] = raw.lower() in {"1", "true", "yes", "y", "on"}
        elif isinstance(self.settings[key], int):
            self.settings[key] = int(raw)
        elif isinstance(self.settings[key], float):
            self.settings[key] = float(raw)
        else:
            self.settings[key] = raw


def main() -> None:
    game = ShopGame()
    game.run()


if __name__ == "__main__":
    main()
