import json
import os
import sys
import urllib.error
import urllib.request

API_URL = "https://pokeapi.co/api/v2/pokemon/"
SAVE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pokedex.json")


class Pokemon:
    def __init__(self, poke_id, name, types, stats, height, weight, base_exp, abilities):
        self.id = poke_id
        self.name = name
        self.types = types
        self.stats = stats
        self.height = height
        self.weight = weight
        self.base_exp = base_exp
        self.abilities = abilities

    @classmethod
    def from_api(cls, data):
        return cls(
            data["id"],
            data["name"],
            [t["type"]["name"] for t in data["types"]],
            {s["stat"]["name"]: s["base_stat"] for s in data["stats"]},
            data["height"] / 10,
            data["weight"] / 10,
            data.get("base_experience") or 0,
            [a["ability"]["name"] for a in data["abilities"]],
        )

    @classmethod
    def from_dict(cls, d):
        return cls(**d)

    def to_dict(self):
        return dict(self.__dict__)

    def get_pokemon_info(self):
        return (
            f"#{self.id:04d} {self.name.title()} is a {'/'.join(self.types)}-type Pokémon "
            f"with an attack stat of {self.stats.get('attack', 0)} "
            f"and base experience of {self.base_exp}."
        )

    def card(self):
        lines = [
            "=" * 44,
            f" #{self.id:04d}  {self.name.title()}",
            "=" * 44,
            f" Type:      {' / '.join(t.title() for t in self.types)}",
            f" Height:    {self.height} m",
            f" Weight:    {self.weight} kg",
            f" Base EXP:  {self.base_exp}",
            f" Abilities: {', '.join(a.replace('-', ' ').title() for a in self.abilities)}",
            "-" * 44,
        ]
        for name, value in self.stats.items():
            bar = "█" * (value // 10)
            lines.append(f" {name.replace('special-', 'sp. ').title():<11} {value:>3} {bar}")
        lines.append(f" {'Total':<11} {sum(self.stats.values()):>3}")
        lines.append("=" * 44)
        return "\n".join(lines)


def get_pokemon(name_or_id):
    query = str(name_or_id).strip().lower().replace(" ", "-")
    if not query:
        return None
    request = urllib.request.Request(API_URL + query, headers={"User-Agent": "Pokedex/1.0"})
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            return Pokemon.from_api(json.load(response))
    except urllib.error.HTTPError as e:
        if e.code == 404:
            print(f"Pokémon '{name_or_id}' not found.")
        else:
            print(f"API error: {e.code}")
    except urllib.error.URLError as e:
        print(f"Network error: {e.reason}")
    return None


class Pokedex:
    def __init__(self, save_file=SAVE_FILE):
        self.save_file = save_file
        self.pokemons = {}
        self.load()

    def add_pokemon(self, pokemon):
        self.pokemons[pokemon.name] = pokemon
        self.save()

    def remove_pokemon(self, name):
        removed = self.pokemons.pop(name.strip().lower(), None)
        if removed:
            self.save()
        return removed

    def sorted_pokemons(self):
        return sorted(self.pokemons.values(), key=lambda p: p.id)

    def display_all(self):
        if not self.pokemons:
            print("Your Pokédex is empty.")
            return
        for pokemon in self.sorted_pokemons():
            print(pokemon.get_pokemon_info())

    def filter_by_type(self, poke_type):
        poke_type = poke_type.strip().lower()
        return [p for p in self.sorted_pokemons() if poke_type in p.types]

    def save(self):
        with open(self.save_file, "w", encoding="utf-8") as f:
            json.dump([p.to_dict() for p in self.sorted_pokemons()], f, indent=2)

    def load(self):
        if not os.path.exists(self.save_file):
            return
        try:
            with open(self.save_file, encoding="utf-8") as f:
                for d in json.load(f):
                    p = Pokemon.from_dict(d)
                    self.pokemons[p.name] = p
        except (json.JSONDecodeError, TypeError, KeyError):
            print("Save file is corrupted; starting with an empty Pokédex.")


MENU = """
🔎 POKÉDEX
 1. Search Pokémon (name or number)
 2. Show my Pokédex
 3. Show Pokémon card from my Pokédex
 4. Filter my Pokédex by type
 5. Remove Pokémon
 6. Compare two Pokémon
 0. Exit
"""


def compare(a, b):
    print(f"\n{'Stat':<12}{a.name.title():>12}{b.name.title():>12}")
    for stat in a.stats:
        va, vb = a.stats[stat], b.stats.get(stat, 0)
        mark = "<" if va < vb else ">" if va > vb else "="
        print(f"{stat.replace('special-', 'sp. ').title():<12}{va:>12}{vb:>12}  {mark}")
    ta, tb = sum(a.stats.values()), sum(b.stats.values())
    print(f"{'Total':<12}{ta:>12}{tb:>12}")
    winner = a if ta > tb else b if tb > ta else None
    print(f"Stronger overall: {winner.name.title()}" if winner else "It's a tie!")


def main():
    for stream in (sys.stdout, sys.stdin):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    pokedex = Pokedex()
    while True:
        print(MENU)
        choice = input("Choose an option: ").strip()
        if choice == "1":
            pokemon = get_pokemon(input("Pokémon name or number: "))
            if pokemon:
                print(pokemon.card())
                if pokemon.name in pokedex.pokemons:
                    print("Already in your Pokédex.")
                elif input("Add to your Pokédex? (y/n): ").strip().lower() == "y":
                    pokedex.add_pokemon(pokemon)
                    print(f"{pokemon.name.title()} was added!")
        elif choice == "2":
            pokedex.display_all()
            print(f"\nTotal caught: {len(pokedex.pokemons)}")
        elif choice == "3":
            pokemon = pokedex.pokemons.get(input("Name: ").strip().lower())
            print(pokemon.card() if pokemon else "Not in your Pokédex.")
        elif choice == "4":
            results = pokedex.filter_by_type(input("Type (e.g. fire): "))
            for p in results:
                print(p.get_pokemon_info())
            if not results:
                print("No Pokémon of that type in your Pokédex.")
        elif choice == "5":
            removed = pokedex.remove_pokemon(input("Name to remove: "))
            print(f"{removed.name.title()} was released." if removed else "Not in your Pokédex.")
        elif choice == "6":
            a = get_pokemon(input("First Pokémon: "))
            b = get_pokemon(input("Second Pokémon: ")) if a else None
            if a and b:
                compare(a, b)
        elif choice == "0":
            print("Goodbye, Trainer!")
            break
        else:
            print("Invalid option.")


if __name__ == "__main__":
    main()

