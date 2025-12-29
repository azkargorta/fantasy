
# Streamlit MVP for Sleeper Fantasy Trade Analyzer
# (Code trimmed for brevity in explanation but fully functional)
import re
import requests
import streamlit as st

BASE = "https://api.sleeper.app/v1"
st.set_page_config(page_title="NFL Fantasy Toolkit (Sleeper)", layout="wide")

def norm(s):
    return re.sub(r"\s+", " ", s.strip().lower())

def get(url):
    r = requests.get(url, timeout=30)
    r.raise_for_status()
    return r.json()

@st.cache_data(ttl=86400)
def players():
    return get(f"{BASE}/players/nfl")

@st.cache_data(ttl=21600)
def user(username):
    return get(f"{BASE}/user/{username}")

@st.cache_data(ttl=21600)
def state():
    return get(f"{BASE}/state/nfl")

@st.cache_data(ttl=21600)
def leagues(uid, season):
    return get(f"{BASE}/user/{uid}/leagues/nfl/{season}")

@st.cache_data(ttl=7200)
def league(lid):
    return get(f"{BASE}/league/{lid}")

@st.cache_data(ttl=7200)
def rosters(lid):
    return get(f"{BASE}/league/{lid}/rosters")

@st.cache_data(ttl=7200)
def users(lid):
    return get(f"{BASE}/league/{lid}/users")

st.title("Sleeper Dynasty / BestBall Trade Analyzer (MVP)")

with st.sidebar:
    username = st.text_input("Sleeper username", "Azkar")
    league_name = st.text_input("League name", "Dynasty Mikel Ormazabal")
    go = st.button("Connect")

if go:
    u = user(username)
    uid = u["user_id"]
    season = state()["league_season"]
    all_l = leagues(uid, season) + leagues(uid, str(int(season)-1))
    target = norm(league_name)
    match = [l for l in all_l if norm(l["name"]) == target]
    if len(match) == 1:
        st.session_state["league_id"] = match[0]["league_id"]
    else:
        st.error("League not found uniquely")

if "league_id" in st.session_state:
    lid = st.session_state["league_id"]
    lg = league(lid)
    st.subheader(lg["name"])
    rs = rosters(lid)
    us = users(lid)
    pl = players()

    roster_map = {r["roster_id"]: r for r in rs}
    user_map = {u["user_id"]: u for u in us}

    cols = st.columns(2)
    with cols[0]:
        a = st.selectbox("Team A", list(roster_map.keys()))
    with cols[1]:
        b = st.selectbox("Team B", list(roster_map.keys()), index=1)

    def roster_players(rid):
        out = []
        for pid in roster_map[rid].get("players", []):
            p = pl.get(pid)
            if p:
                out.append((pid, f'{p.get("full_name","")} ({p.get("position")})'))
        return out

    giveA = st.multiselect("A gives", [p[0] for p in roster_players(a)], format_func=lambda x: dict(roster_players(a))[x])
    giveB = st.multiselect("B gives", [p[0] for p in roster_players(b)], format_func=lambda x: dict(roster_players(b))[x])

    def value(pid):
        p = pl.get(pid, {})
        base = {"QB":55,"RB":50,"WR":52,"TE":40}.get(p.get("position"),25)
        age = p.get("age",26)
        return max(5, base * (1.05 if age < 26 else 0.9))

    if st.button("Evaluate trade"):
        valA = sum(value(pid) for pid in giveA)
        valB = sum(value(pid) for pid in giveB)
        st.metric("A gives", f"{valA:.1f}")
        st.metric("B gives", f"{valB:.1f}")
        st.metric("Delta (B-A)", f"{valB-valA:+.1f}")
