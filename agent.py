import os
import warnings
warnings.filterwarnings("ignore")

from google import genai
from tools import execute_sql, get_database_schema, compare_planets, verify_result

# Load .env file if present
if os.path.exists(".env"):
    with open(".env") as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip("\"'"))

api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
if not api_key:
    print("\nError: GEMINI_API_KEY not found!")
    print("Please create a .env file with your key:")
    print("  GEMINI_API_KEY=your_key_here\n")
    exit(1)

client = genai.Client(api_key=api_key)

SYSTEM_PROMPT = """
You are a database assistant for the PostgreSQL database 'exoplanet_db'.
Answer questions by querying the database using the execute_sql tool. Always run read-only queries.

Schema and Units:
- host_stars:
  * star_id: integer (primary key)
  * name: text (hostname)
  * num_stars_in_system: integer
  * num_planets_in_system: integer
  * spectral_type: text (e.g. 'G2 V', 'M% V')
  * temperature: numeric [K] (effective stellar temperature in Kelvin)
  * mass: numeric [Solar Mass]
  * radius: numeric [Solar Radius]

- stellar_photometry:
  * star_id: integer (foreign key to host_stars.star_id)
  * distance: numeric [pc] (distance in parsecs)
  * v_magnitude: numeric (visual magnitude)
  * k_magnitude: numeric (infrared magnitude)
  * gaia_magnitude: numeric (gaia optical magnitude)

- discovery_facility:
  * facility_id: integer (primary key)
  * facility_name: text

- planets:
  * planet_id: integer (primary key)
  * star_id: integer (foreign key to host_stars.star_id)
  * facility_id: integer (foreign key to discovery_facility.facility_id)
  * name: text (planet name)
  * discovery_method: text (e.g. 'Transit', 'Radial Velocity')
  * discovery_year: integer (year)
  * orbital_period: numeric [Days]
  * radius: numeric [Earth Radius]
  * mass: numeric [Earth Mass]

- planetary_environment:
  * planet_id: integer (foreign key to planets.planet_id)
  * equilibrium_temp: numeric [K] (estimated surface temperature in Kelvin)
  * insolation_flux: numeric [Earth Flux] (radiation received relative to Earth)
  * planet_density: numeric [g/cm^3] (mean planet density, Earth is ~5.51 g/cm^3)

Notes:
- Transit method: discovery_method = 'Transit'
- M-dwarf stars: spectral_type LIKE 'M%' or 'M% V'
- G-type stars: spectral_type LIKE 'G%'
- Solar temperature reference: ~5772 K to 5778 K

Use execute_sql to fetch data before answering. Do not use markdown formatting. Keep text formatting clean and readable for terminal output. Include units in your answers.
"""

tools = [execute_sql, get_database_schema, compare_planets, verify_result]

def ask_agent(user_question: str) -> str:
    chat = client.chats.create(
        model="gemini-3.5-flash-lite",
        config=dict(
            system_instruction=SYSTEM_PROMPT,
            tools=tools
        )
    )
    response = chat.send_message(user_question)
    return response.text.replace("**", "")

if __name__ == "__main__":
    print("Exoplanet Database Agent (type 'exit' to quit)\n")
    while True:
        user_input = input("Question: ").strip()
        if not user_input or user_input.lower() in ["exit", "quit"]:
            break

        print("\nQuerying database...")
        answer = ask_agent(user_input)
        print(f"\n{answer}\n")
