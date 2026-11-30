import os
import pandas as pd
import streamlit as st

if os.path.exists(".env"):
  with open(".env") as f:
    for line in f:
      line = line.strip()
      if line and not line.startswith("#") and "=" in line:
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip().strip("\"'"))

from agent import ask_agent
from tools import execute_sql

st.set_page_config(page_title="Exoplanet Database Query", layout="wide")

st.title("Exoplanet Database Query Interface")
st.write(
    "Ask questions about `exoplanet_db` in plain English or run direct"
    " read-only SQL queries."
)

#schema ref
with st.sidebar:
  st.header("Database Schema")
  st.markdown("""
    - **host_stars**: `star_id`, `name`, `num_stars_in_system`, `num_planets_in_system`, `spectral_type`, `temperature` [K], `mass` [Solar], `radius` [Solar]
    - **stellar_photometry**: `star_id`, `distance` [pc], `v_magnitude`, `k_magnitude`, `gaia_magnitude`
    - **discovery_facility**: `facility_id`, `facility_name`
    - **planets**: `planet_id`, `star_id`, `facility_id`, `name`, `discovery_method`, `discovery_year`, `orbital_period` [Days], `radius` [Earth], `mass` [Earth]
    - **planetary_environment**: `planet_id`, `equilibrium_temp` [K], `insolation_flux` [Earth Flux], `planet_density` [g/cm³]
    """)

  st.divider()
  st.header("Example Questions")
  examples = [
      "Which 10 exoplanets have the shortest orbital periods?",
      "How many planets were discovered using the Transit method?",
      "List planets with an equilibrium temperature between 250 K and 320 K.",
      "What are the top 5 discovery facilities by planet count?",
      "Show planets orbiting G-type stars that are smaller than 2 Earth radii.",
  ]
  for ex in examples:
    if st.button(ex, use_container_width=True):
      st.session_state["prompt_input"] = ex

#main tabs
tab_llm, tab_sql = st.tabs(["Natural Language (LLM)", "Direct SQL"])

#natural language agent
with tab_llm:
  user_query = st.text_input(
      "Ask a question about exoplanets:",
      value=st.session_state.get("prompt_input", ""),
      placeholder="e.g., Show me the 5 largest exoplanets by radius",
  )

  if st.button("Ask Agent", type="primary"):
    if not user_query.strip():
      st.warning("Please enter a question first.")
    else:
      with st.spinner("Agent is querying exoplanet_db..."):
        try:
          answer = ask_agent(user_query)
          st.subheader("Answer")
          st.write(answer)
        except Exception as e:
          st.error(f"Agent Error: {e}")

#direct SQL
with tab_sql:
  sql_query = st.text_area(
      "Run a read-only SELECT query against exoplanet_db:",
      value=(
          "SELECT p.name AS planet, h.name AS host_star, p.discovery_method,"
          " p.discovery_year, p.radius\nFROM planets p\nJOIN host_stars h ON"
          " p.star_id = h.star_id\nLIMIT 15;"
      ),
      height=140,
  )

  if st.button("Run SQL"):
    result = execute_sql(sql_query)
    if "error" in result:
      st.error(f"SQL Error: {result['error']}")
    else:
      st.success(f"Returned {result['row_count']} total rows (showing up to 100).")
      df = pd.DataFrame(result["rows"], columns=result["columns"])
      st.dataframe(df, use_container_width=True)