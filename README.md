# DND Shop Keeper (CLI)

A simple game where you run a fantasy store, gather materials from dungeons, and trade with a gold/copper economy.

## Currency
- `1 gold = 100 copper`
- Copper is treated roughly like a dollar-scale unit.

## Features
- Buy and sell food, armor, weapons, and dungeon loot (slime vial, mimic teeth, etc.).
- Rare items cost more.
- Broken items cost less.
- Dungeon gathering runs for resource collection.
- Loved ones are customizable in-game.
- Large editable settings menu (taxes, volatility, haggling, reputation, events, and more).
- Save/continue support in the `continue/` folder.
- DLC support by dropping JSON files into `continue/dlc/`.

## Run
```bash
python3 continue_game.py
```

## DLC format
Create `*.json` files in `continue/dlc/`:

```json
{
  "welcome_message": "Optional text shown when loaded.",
  "settings": {
    "event_frequency": "high"
  },
  "items": [
    {
      "name": "new item",
      "category": "misc",
      "base_copper": 25,
      "rarity": "common",
      "condition": "used"
    }
  ]
}
```
