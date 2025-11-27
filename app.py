# ================ pokedex.py – FINAL CLEAN & FUTURE-PROOF ================
import streamlit as st
import pandas as pd
import pickle
import plotly.graph_objects as go

# ------------------ SAFE DATA LOADING ------------------
@st.cache_resource
def load_data():
    # Model (joblib or pickle)
    try:
        import joblib
        model = joblib.load("legendary_predictor.pkl")
    except:
        with open("legendary_predictor.pkl", "rb") as f:
            model = pickle.load(f)
    
    with open("feature_columns.pkl", "rb") as f:
        feature_columns = pickle.load(f)
    
    df = pd.read_pickle("pokemon_df.pkl")
    
    # Auto-fix missing columns
    if 'Generation' not in df.columns:
        def get_gen(n):
            n = int(n)
            thresholds = [151,251,386,493,649,721,809,898,1025]
            for i, t in enumerate(thresholds, 1):
                if n <= t:
                    return i
            return 9
        df['Generation'] = df['#'].apply(get_gen)

    if 'Abilities' not in df.columns:
        df['Abilities'] = "Unknown"

    if 'Is_Legendary' not in df.columns:
        df['Is_Legendary'] = df['Total'] >= 580

    # Clean Type2 (avoid float/NaN issues)
    df['Type2'] = df['Type2'].fillna("").astype(str)

    return model, feature_columns, df

model, feature_columns, df = load_data()

# Type colors
type_colors = {
    'Normal': '#A8A77A', 'Fire': '#EE8130', 'Water': '#6390F0', 'Grass': '#7AC74C',
    'Electric': '#F7D02C', 'Ice': '#96D9D6', 'Fighting': '#C22E28', 'Poison': '#A33EA1',
    'Ground': '#E2BF65', 'Flying': '#A98FF3', 'Psychic': '#F95587', 'Bug': '#A6B91A',
    'Rock': '#B6A136', 'Ghost': '#735797', 'Dragon': '#6F35FC', 'Dark': '#705746',
    'Steel': '#B7B7CE', 'Fairy': '#D685AD'
}

# Model input prep
def prepare_features(row):
    feats = ["Total","HP","Attack","Defense","Sp. Atk","Sp. Def","Speed","Type1","Type2"]
    data = {k: [row[k]] for k in feats}
    df_in = pd.DataFrame(data)
    encoded = pd.get_dummies(df_in, columns=["Type1","Type2"])
    encoded = encoded.reindex(columns=feature_columns, fill_value=0)
    return encoded

# Radar chart
@st.cache_data
def radar_chart(stats):
    cats = ['HP','Attack','Defense','Sp. Atk','Sp. Def','Speed']
    fig = go.Figure()
    fig.add_trace(go.Scatterpolar(
        r=stats + stats[:1],
        theta=cats + [cats[0]],
        fill='toself',
        line_color='#00CC96',
        fillcolor='rgba(0,204,150,0.3)'
    ))
    fig.update_layout(
        polar=dict(radialaxis=dict(visible=True, range=[0,255])),
        showlegend=False,
        height=450,
        title="Base Stats Radar"
    )
    return fig

# ------------------ APP ------------------
st.set_page_config(page_title="Ultimate Pokédex", page_icon="Pokemon", layout="wide")
st.title("Ultimate Pokémon Pokédex")
st.caption("1,025+ Pokémon • Full Stats • Legendary AI • Custom Creator")

# Filters
st.sidebar.header("Filters")
gens = sorted(df['Generation'].unique())
sel_gens = st.sidebar.multiselect("Generation", gens, default=gens)
sel_types = st.sidebar.multiselect("Primary Type", sorted(df['Type1'].unique()))
leg_only = st.sidebar.checkbox("Legendary Only")

# Apply filters
filtered = df[df['Generation'].isin(sel_gens)]
if sel_types:
    filtered = filtered[filtered['Type1'].isin(sel_types)]
if leg_only:
    filtered = filtered[filtered['Is_Legendary']]

# Search
q = st.text_input("Search", placeholder="Pikachu, Charizard, 150...")
if q:
    filtered = filtered[
        filtered['Name'].str.contains(q, case=False, na=False) |
        filtered['#'].astype(str).str.contains(q)
    ]

filtered = filtered.sort_values('#')
st.sidebar.write(f"**{len(filtered)} Pokémon**")

if filtered.empty:
    st.warning("No Pokémon found!")
    st.stop()

# Pokémon selector
poke = st.selectbox("Choose a Pokémon", filtered['Name'])
row = filtered[filtered['Name'] == poke].iloc[0]

# Layout
c1, c2 = st.columns([1, 3])

with c1:
    pid = str(int(row['#']))
    normal = f"https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/{pid}.png"
    shiny = f"https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/shiny/{pid}.png"
    if st.checkbox("Shiny", False):
        st.image(shiny, use_container_width=True)   # Fixed!
    else:
        st.image(normal, use_container_width=True)  # Fixed!

with c2:
    st.header(f"#{int(row['#']):04d} {row['Name']}")
    if row.get('Form') and str(row['Form']).strip():
        st.caption(f"_{row['Form']}_")

    t1, t2, t3 = st.columns(3)
    with t1:
        col = type_colors.get(row['Type1'], '#888')
        st.markdown(f"<div style='background:{col};color:white;padding:12px;border-radius:15px;text-align:center;font-weight:bold'>{row['Type1']}</div>", True)
    type2 = str(row['Type2']).strip()
    if type2 and type2 != 'nan':
        with t2:
            col = type_colors.get(type2, '#888')
            st.markdown(f"<div style='background:{col};color:white;padding:12px;border-radius:15px;text-align:center;font-weight:bold'>{type2}</div>", True)
    with t3:
        st.markdown("<div style='background:#FFD700;color:black;padding:12px;border-radius:15px;text-align:center;font-weight:bold'>Gen " + str(row['Generation']) + "</div>", True)

    if row['Is_Legendary']:
        st.markdown("<h2 style='text-align:center;color:gold;'>LEGENDARY</h2>", True)

# Stats
st.subheader("Base Stats")
st.metric("Total", int(row['Total']))
cols = st.columns(6)
for col, stat in zip(cols, ['HP','Attack','Defense','Sp. Atk','Sp. Def','Speed']):
    with col:
        st.metric(stat, int(row[stat]))

st.plotly_chart(radar_chart([row[s] for s in ['HP','Attack','Defense','Sp. Atk','Sp. Def','Speed']]), use_container_width=True)

# Abilities
st.subheader("Abilities")
for a in [x.strip() for x in str(row.get('Abilities','')).split(',') if x.strip()]:
    st.write("• " + a)

# AI
st.subheader("AI Legendary Detector")
prob = model.predict_proba(prepare_features(row))[0][1] * 100
st.metric("Legendary Probability", f"{prob:.2f}%")
if prob > 95:
    st.balloons()
    st.success("AI: 100% LEGENDARY!")
elif prob > 70:
    st.warning("Very high chance!")
else:
    st.info("Regular Pokémon")

# Custom Creator
st.markdown("---")
st.subheader("Create Your Own Pokémon")
with st.form("creator"):
    c1,c2,c3 = st.columns(3)
    with c1: hp = st.slider("HP",1,255,100); attack = st.slider("Attack",1,255,120)
    with c2: defense = st.slider("Defense",1,255,100); spatk = st.slider("Sp. Atk",1,255,130)
    with c3: spdef = st.slider("Sp. Def",1,255,100); speed = st.slider("Speed",1,255,110)
    type1 = st.selectbox("Primary Type", sorted(df['Type1'].unique()))
    type2 = st.selectbox("Secondary Type", ["None"]+sorted(df['Type2'].dropna().unique().tolist()))

    if st.form_submit_button("Check Legendary Status"):
        total = hp+attack+defense+spatk+spdef+speed
        custom = {"Total":total,"HP":hp,"Attack":attack,"Defense":defense,
                  "Sp. Atk":spatk,"Sp. Def":spdef,"Speed":speed,
                  "Type1":type1,"Type2":type2 if type2!="None" else ""}
        prob = model.predict_proba(prepare_features(custom))[0][1] * 100
        st.metric("Total BST", total)
        st.metric("Legendary Chance", f"{prob:.2f}%")
        if prob > 80: st.balloons(); st.success("LEGENDARY CREATED!")
        elif prob > 50: st.warning("Pseudo-Legendary!")
        else: st.info("Strong Pokémon!")