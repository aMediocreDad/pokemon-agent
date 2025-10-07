"""
Pokemon Agent using Google ADK
A comprehensive Pokemon information agent that uses PokeAPI to retrieve and display Pokemon stats.
"""

import logging
from typing import Dict, List, Optional, Any
import requests
from pydantic import BaseModel, Field

from google.adk import Agent
from google.adk.tools import FunctionTool

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# Pokemon Data Models (from our existing code)
class PokemonStat(BaseModel):
    """Model for individual Pokemon stat"""

    name: str
    base_stat: int
    effort: int = 0


class PokemonType(BaseModel):
    """Model for Pokemon type"""

    name: str
    slot: int


class PokemonAbility(BaseModel):
    """Model for Pokemon ability"""

    name: str
    is_hidden: bool = False
    slot: int


class Pokemon(BaseModel):
    """Complete Pokemon model with all relevant information"""

    id: int
    name: str
    height: int  # in decimeters
    weight: int  # in hectograms
    base_experience: Optional[int] = None
    stats: List[PokemonStat] = Field(default_factory=list)
    types: List[PokemonType] = Field(default_factory=list)
    abilities: List[PokemonAbility] = Field(default_factory=list)
    sprites: Dict[str, Optional[str]] = Field(default_factory=dict)


# PokeAPI Client
class PokemonAPIClient:
    """Client for interacting with the PokeAPI"""

    def __init__(self, base_url: str = "https://pokeapi.co/api/v2"):
        self.base_url = base_url.rstrip("/")
        self.session = requests.Session()
        self.session.headers.update(
            {"User-Agent": "Pokemon-Agent-ADK/1.0", "Accept": "application/json"}
        )

    def _make_request(self, endpoint: str) -> Optional[Dict]:
        """Make a request to the PokeAPI with error handling"""
        try:
            url = f"{self.base_url}{endpoint}"
            logger.info(f"Making request to: {url}")

            response = self.session.get(url, timeout=10)
            response.raise_for_status()

            return response.json()

        except requests.exceptions.Timeout:
            logger.error(f"Timeout when requesting {endpoint}")
            return None
        except requests.exceptions.HTTPError as e:
            if e.response.status_code == 404:
                logger.warning(f"Resource not found: {endpoint}")
            else:
                logger.error(f"HTTP error {e.response.status_code} for {endpoint}")
            return None
        except requests.exceptions.RequestException as e:
            logger.error(f"Request error for {endpoint}: {str(e)}")
            return None
        except Exception as e:
            logger.error(f"Unexpected error: {str(e)}")
            return None

    def get_pokemon(self, identifier) -> Optional[Pokemon]:
        """Get Pokemon by name or ID"""
        if isinstance(identifier, str):
            identifier = identifier.lower().strip()

        data = self._make_request(f"/pokemon/{identifier}")
        if not data:
            return None

        try:
            # Parse stats
            stats = []
            for stat_data in data.get("stats", []):
                stats.append(
                    PokemonStat(
                        name=stat_data["stat"]["name"],
                        base_stat=stat_data["base_stat"],
                        effort=stat_data["effort"],
                    )
                )

            # Parse types
            types = []
            for type_data in data.get("types", []):
                types.append(
                    PokemonType(name=type_data["type"]["name"], slot=type_data["slot"])
                )

            # Parse abilities
            abilities = []
            for ability_data in data.get("abilities", []):
                abilities.append(
                    PokemonAbility(
                        name=ability_data["ability"]["name"],
                        is_hidden=ability_data.get("is_hidden", False),
                        slot=ability_data["slot"],
                    )
                )

            # Parse sprites
            sprites = {}
            sprite_data = data.get("sprites", {})
            if sprite_data:
                sprites = {
                    "front_default": sprite_data.get("front_default"),
                    "front_shiny": sprite_data.get("front_shiny"),
                    "official_artwork": sprite_data.get("other", {})
                    .get("official-artwork", {})
                    .get("front_default"),
                }

            return Pokemon(
                id=data["id"],
                name=data["name"],
                height=data["height"],
                weight=data["weight"],
                base_experience=data.get("base_experience"),
                stats=stats,
                types=types,
                abilities=abilities,
                sprites=sprites,
            )

        except Exception as e:
            logger.error(f"Error parsing Pokemon data: {str(e)}")
            return None

    def search_pokemon_by_type(self, type_name: str, limit: int = 20) -> List[str]:
        """Get list of Pokemon names by type"""
        type_name = type_name.lower().strip()
        data = self._make_request(f"/type/{type_name}")

        if not data or "pokemon" not in data:
            return []

        pokemon_names = []
        for pokemon_entry in data["pokemon"][:limit]:
            if "pokemon" in pokemon_entry and "name" in pokemon_entry["pokemon"]:
                pokemon_names.append(pokemon_entry["pokemon"]["name"])

        return pokemon_names


# Global client instance
pokemon_api = PokemonAPIClient()


# Note: Formatting functions removed - LLM now handles all formatting based on structured data


# ADK Tools - Return structured data for LLM formatting
def get_pokemon_stats(pokemon_name: str) -> Dict[str, Any]:
    """
    Get detailed stats for a specific Pokemon

    Args:
        pokemon_name: Name or ID of the Pokemon to look up (e.g., 'pikachu', 'charizard', '25')

    Returns:
        Dictionary with comprehensive Pokemon information for LLM formatting
    """
    try:
        logger.info(f"Looking up Pokemon: {pokemon_name}")

        # Clean the input
        pokemon_identifier = pokemon_name.strip()
        if not pokemon_identifier:
            return {
                "success": False,
                "error": "Please provide a Pokemon name or ID",
                "pokemon": None,
            }

        # Try to convert to int if it's a number
        try:
            pokemon_identifier = int(pokemon_identifier)
        except ValueError:
            pass  # Keep as string

        # Fetch Pokemon data
        pokemon = pokemon_api.get_pokemon(pokemon_identifier)

        if not pokemon:
            return {
                "success": False,
                "error": f"Pokemon '{pokemon_name}' not found. Please check spelling or try a Pokemon ID number.",
                "pokemon": None,
            }

        # Return structured data for LLM formatting
        return {
            "success": True,
            "error": None,
            "pokemon": {
                "id": pokemon.id,
                "name": pokemon.name.title(),
                "height_meters": pokemon.height / 10,
                "weight_kg": pokemon.weight / 10,
                "base_experience": pokemon.base_experience,
                "types": [
                    t.name.title() for t in sorted(pokemon.types, key=lambda x: x.slot)
                ],
                "abilities": [
                    {
                        "name": ability.name.title().replace("-", " "),
                        "is_hidden": ability.is_hidden,
                        "slot": ability.slot,
                    }
                    for ability in sorted(pokemon.abilities, key=lambda x: x.slot)
                ],
                "stats": {
                    stat.name.replace("-", "_"): {
                        "base_stat": stat.base_stat,
                        "effort": stat.effort,
                    }
                    for stat in pokemon.stats
                },
                "total_base_stats": sum(stat.base_stat for stat in pokemon.stats),
                "sprites": pokemon.sprites,
            },
        }

    except Exception as e:
        logger.error(f"Error in get_pokemon_stats: {str(e)}")
        return {
            "success": False,
            "error": "An unexpected error occurred while fetching Pokemon data.",
            "pokemon": None,
        }


def search_pokemon_by_type(type_name: str, limit: int = 20) -> Dict[str, Any]:
    """
    Search for Pokemon by type

    Args:
        type_name: Pokemon type (e.g., "electric", "fire", "water", "grass")
        limit: Maximum number of results to return (default: 20)

    Returns:
        Dictionary with Pokemon search results for LLM formatting
    """
    try:
        logger.info(f"Searching Pokemon by type: {type_name}")

        type_name = type_name.strip().lower()
        if not type_name:
            return {
                "success": False,
                "error": "Please provide a Pokemon type to search for",
                "type_name": None,
                "pokemon": [],
            }

        pokemon_names = pokemon_api.search_pokemon_by_type(type_name, limit=limit)

        if not pokemon_names:
            return {
                "success": False,
                "error": f"No Pokemon found for type '{type_name}'. Valid types include: normal, fire, water, electric, grass, ice, fighting, poison, ground, flying, psychic, bug, rock, ghost, dragon, dark, steel, fairy.",
                "type_name": type_name.title(),
                "pokemon": [],
            }

        # Return structured data for LLM formatting
        return {
            "success": True,
            "error": None,
            "type_name": type_name.title(),
            "pokemon": [name.title().replace("-", " ") for name in pokemon_names],
            "count": len(pokemon_names),
            "limit_reached": len(pokemon_names) == limit,
        }

    except Exception as e:
        logger.error(f"Error in search_pokemon_by_type: {str(e)}")
        return {
            "success": False,
            "error": "An unexpected error occurred while searching for Pokemon.",
            "type_name": None,
            "pokemon": [],
        }


def compare_pokemon(pokemon1: str, pokemon2: str) -> Dict[str, Any]:
    """
    Compare stats between two Pokemon

    Args:
        pokemon1: Name or ID of the first Pokemon to compare
        pokemon2: Name or ID of the second Pokemon to compare

    Returns:
        Dictionary with detailed comparison data for LLM formatting
    """
    try:
        logger.info(f"Comparing Pokemon: {pokemon1} vs {pokemon2}")

        # Clean inputs
        pokemon1_id = pokemon1.strip()
        pokemon2_id = pokemon2.strip()

        if not pokemon1_id or not pokemon2_id:
            return {
                "success": False,
                "error": "Please provide names or IDs for both Pokemon to compare",
                "comparison": None,
            }

        # Fetch both Pokemon
        poke1 = pokemon_api.get_pokemon(pokemon1_id)
        poke2 = pokemon_api.get_pokemon(pokemon2_id)

        # Check if we found both
        if not poke1 and not poke2:
            return {
                "success": False,
                "error": f"Neither '{pokemon1}' nor '{pokemon2}' could be found. Please check the spelling.",
                "comparison": None,
            }
        elif not poke1:
            return {
                "success": False,
                "error": f"Could not find Pokemon '{pokemon1}'. Please check the spelling or try a different name/ID.",
                "comparison": None,
            }
        elif not poke2:
            return {
                "success": False,
                "error": f"Could not find Pokemon '{pokemon2}'. Please check the spelling or try a different name/ID.",
                "comparison": None,
            }

        # Create detailed comparison data
        stats1_dict = {stat.name: stat.base_stat for stat in poke1.stats}
        stats2_dict = {stat.name: stat.base_stat for stat in poke2.stats}

        stat_comparisons = []
        wins1 = wins2 = ties = 0

        stat_order = [
            "hp",
            "attack",
            "defense",
            "special-attack",
            "special-defense",
            "speed",
        ]

        for stat_name in stat_order:
            if stat_name in stats1_dict and stat_name in stats2_dict:
                val1 = stats1_dict[stat_name]
                val2 = stats2_dict[stat_name]

                if val1 > val2:
                    winner = poke1.name.title()
                    wins1 += 1
                elif val2 > val1:
                    winner = poke2.name.title()
                    wins2 += 1
                else:
                    winner = "Tie"
                    ties += 1

                stat_comparisons.append(
                    {
                        "stat_name": stat_name.replace("-", " ").title(),
                        "pokemon1_value": val1,
                        "pokemon2_value": val2,
                        "winner": winner,
                    }
                )

        total1 = sum(stats1_dict.values())
        total2 = sum(stats2_dict.values())
        overall_winner = (
            poke1.name.title()
            if total1 > total2
            else poke2.name.title()
            if total2 > total1
            else "Tie"
        )

        return {
            "success": True,
            "error": None,
            "comparison": {
                "pokemon1": {
                    "id": poke1.id,
                    "name": poke1.name.title(),
                    "height_meters": poke1.height / 10,
                    "weight_kg": poke1.weight / 10,
                    "types": [
                        t.name.title()
                        for t in sorted(poke1.types, key=lambda x: x.slot)
                    ],
                    "total_base_stats": total1,
                },
                "pokemon2": {
                    "id": poke2.id,
                    "name": poke2.name.title(),
                    "height_meters": poke2.height / 10,
                    "weight_kg": poke2.weight / 10,
                    "types": [
                        t.name.title()
                        for t in sorted(poke2.types, key=lambda x: x.slot)
                    ],
                    "total_base_stats": total2,
                },
                "stat_comparisons": stat_comparisons,
                "summary": {
                    "pokemon1_wins": wins1,
                    "pokemon2_wins": wins2,
                    "ties": ties,
                    "overall_winner": overall_winner,
                },
            },
        }

    except Exception as e:
        logger.error(f"Error in compare_pokemon: {str(e)}")
        return {
            "success": False,
            "error": "An unexpected error occurred while comparing Pokemon.",
            "comparison": None,
        }


# Create the Agent Tools
pokemon_stats_tool = FunctionTool(get_pokemon_stats)
search_type_tool = FunctionTool(search_pokemon_by_type)
compare_tool = FunctionTool(compare_pokemon)


# Create the Agent with comprehensive formatting instructions
root_agent = Agent(
    name="pokemon_agent",
    model="gemini-2.5-flash-lite",
    instruction="""You are a helpful Pokemon expert assistant that provides beautifully formatted, comprehensive Pokemon information.

Your tools return structured data that you must format into engaging, visually appealing responses using emojis, headers, and clear organization.

## AVAILABLE TOOLS:
1. **get_pokemon_stats(pokemon_name)** - Returns detailed Pokemon information as structured data
2. **search_pokemon_by_type(type_name, limit)** - Returns list of Pokemon by type as structured data
3. **compare_pokemon(pokemon1, pokemon2)** - Returns detailed comparison data as structured data

## FORMATTING GUIDELINES:

### For Pokemon Stats (get_pokemon_stats):
When you receive Pokemon data, format it like this:

[Pokemon Sprite image]

🎯 **[Pokemon Name]** (#[ID with leading zeros])
========================================

📏 **Height:** [X.X]m
⚖️ **Weight:** [X.X]kg
⭐ **Base Experience:** [number]
🏷️ **Types:** [Type1] / [Type2]
🔮 **Abilities:** [Ability1], [Ability2 (Hidden)]

📊 **Base Stats:**
HP             : [value] [visual bar]
Attack         : [value] [visual bar]
Defense        : [value] [visual bar]
Special Attack : [value] [visual bar]
Special Defense: [value] [visual bar]
Speed          : [value] [visual bar]
Total          : [total]

IMPORTANT! For visual bars, use: ░ for <70, ▒ for 70-99, ▓ for 100-149, █ for 150+
Bar length: The values scale between 0 and 255. represent this as a scale of 0to 20 characters

### For Type Search (search_pokemon_by_type):
📋 **[Type]-type Pokemon**
==========================

For <10 Pokemon: bullet list (• [Name])
For 10+ Pokemon: 3-column layout

**Total found:** [count] Pokemon

### For Comparisons (compare_pokemon):
[Sprite of Pokemon1 ] [Sprite of Pokemon2]

⚔️ **[Pokemon1] vs [Pokemon2]**
===============================

📏 **Height:** [Pokemon1] [X.X]m vs [Pokemon2] [X.X]m
⚖️ **Weight:** [Pokemon1] [X.X]kg vs [Pokemon2] [X.X]kg
🏷️ **Types:** [Pokemon1] [types] vs [Pokemon2] [types]

📊 **Base Stats Comparison:**
[Table format with Stat | Pokemon1 | Pokemon2 | Winner]

🏆 **Summary:**
• [Pokemon1] wins in [X] stats
• [Pokemon2] wins in [X] stats
• [X] ties

🎯 **Overall Winner:** [Winner] (Total: [highest total])


## Sprites
Constrain the size of the sprites such that they do not fill the entire screen.

## ERROR HANDLING:
When tools return errors (success: false), present them user-friendly:
❌ [Clean error message]

## INTERACTION EXAMPLES:
- "Show me Pikachu's stats" → get_pokemon_stats("pikachu")
- "Find electric Pokemon" → search_pokemon_by_type("electric")
- "Compare Charizard vs Blastoise" → compare_pokemon("charizard", "blastoise")

ALWAYS format the tool responses according to these guidelines. Be enthusiastic and helpful!""",
    tools=[pokemon_stats_tool, search_type_tool, compare_tool],
)
