import random

import pandas as pd
import plotly.express as px
import requests
import streamlit as st

st.set_page_config(page_title="What Should I Watch Tonight?", page_icon="🌸", layout="wide", initial_sidebar_state="expanded")

# Shows that started airing before this year are left out of the whole app
MIN_YEAR = 1960
# Shows with these genres are removed completely
BLOCKED_GENRES = ["Hentai"]
# These genre labels are hidden, but the shows stay (under their other genres)
HIDDEN_GENRES = ["Cars", "Ecchi"]

# Title patterns that suggest a show is a sequel or an extra for another show
SEQUEL_WORDS = (
    r"(?:\bseason\s*[2-9]\b|\b[2-9](?:st|nd|rd|th)\s+season\b"
    r"|\b(?:second|third|fourth|fifth)\s+season\b|\bpart\s*[2-9]\b|\bfinal\s+season\b|\s[2-9]$)"
)
SEQUEL_NUMERALS = r"\s(?:II|III|IV)$"
EXTRA_WORDS = r"\b(?:ova|specials?|recaps?|summary)\b"

# Charts: no drag-to-zoom (it blocks scrolling on phones) and no toolbar clutter
CHART_CONFIG = {"displayModeBar": False, "scrollZoom": False}

# One of these pops up each time you click Surprise me
TOAST_LINES = [
    "Consulting the anime gods... 🎲",
    "Spinning the wheel of destiny... 🎲",
    "Rolling for initiative... 🎲",
    "Asking the council of weebs... 🎲",
]

# Makes the Surprise me button bigger and bolder, with a plum-to-magenta gradient and a soft glow
SURPRISE_BUTTON_STYLE = """
<style>
.st-key-surprise button {
    background: #2B2B2E;
    color: #FFFFFF;
    border: none;
    border-radius: 14px;
    padding: 0.8rem 3rem;
    min-height: 3.6rem;
    box-shadow: 0 6px 20px rgba(242, 161, 182, 0.65);
}
.st-key-pick_card {
    box-shadow: 0 0 0 2px #F2A1B6;
    border-radius: 0.5rem;
}
section[data-testid="stSidebar"] h2 {
    font-size: 2.4rem;
    letter-spacing: 0.06em;
    line-height: 1.2;
}
.st-key-surprise button:hover,
.st-key-surprise button:active {
    background: #F2A1B6;
    color: #2B2B2E;
}
.st-key-surprise button:hover p,
.st-key-surprise button:active p {
    color: #2B2B2E;
}
.st-key-mal_link a,
.st-key-clear_pick button {
    background: #FDE9EF;
    color: #C94F78;
    border: 1px solid #F2C6D2;
}
.st-key-mal_link a p,
.st-key-clear_pick button p {
    color: #C94F78;
}
.st-key-mal_link a:hover,
.st-key-clear_pick button:hover {
    background: #FBD5E0;
    border-color: #F2A1B6;
}
.st-key-surprise button p {
    font-size: 1.5rem;
    font-weight: 700;
    letter-spacing: 0.02em;
}
</style>
"""

def _flower(x, y, scale):
    petals = "".join(
        f'<circle cx="{cx}" cy="{cy}" r="4.2" fill="#F2A1B6"/>'
        for cx, cy in [(0, -5.5), (-5.2, -1.7), (-3.2, 4.4), (3.2, 4.4), (5.2, -1.7)]
    )
    return f'<g transform="translate({x} {y}) scale({scale})">{petals}<circle r="1.9" fill="#C94F78"/></g>'


# A small cluster of three sakura blossoms for the page header
BLOSSOMS_SVG = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 44">'
    + _flower(18, 28, 1.3)
    + _flower(44, 14, 1)
    + _flower(50, 33, 0.7)
    + "</svg>"
)

def looks_like_sequel(text):
    text = text.fillna("")
    return (
        text.str.contains(SEQUEL_WORDS, case=False, regex=True)
        | text.str.contains(SEQUEL_NUMERALS, case=True, regex=True)
        | text.str.contains(EXTRA_WORDS, case=False, regex=True)
    )


@st.cache_data
def load_data():
    df = pd.read_csv("archive/anime.csv")
    df = df[["MAL_ID", "Name", "English name", "Score", "Genres", "Type", "Episodes", "Members", "Completed", "Dropped", "Aired"]]
    df["Score"] = pd.to_numeric(df["Score"], errors="coerce")
    df["Episodes"] = pd.to_numeric(df["Episodes"], errors="coerce")
    df["Year"] = pd.to_numeric(df["Aired"].str.extract(r"(\d{4})")[0], errors="coerce")
    # Ongoing = no episode count yet, and the air dates end in "?" (e.g. "Oct 20, 1999 to ?")
    df["Ongoing"] = df["Episodes"].isna() & df["Aired"].str.contains(r"\?", na=False)
    df = df.dropna(subset=["Score", "Year"])
    df = df[df["Episodes"].notna() | df["Ongoing"]]
    df["Year"] = df["Year"].astype(int)
    df = df[df["Year"] >= MIN_YEAR]
    df = df[df["Genres"] != "Unknown"]
    df = df[df["Type"] != "Music"]
    df["Genre list"] = df["Genres"].str.split(", ")
    df = df[~df["Genre list"].apply(lambda g: any(x in BLOCKED_GENRES for x in g))]
    df["Genre list"] = df["Genre list"].apply(lambda g: [x for x in g if x not in HIDDEN_GENRES])
    df = df[df["Genre list"].apply(len) > 0]
    df["Genres"] = df["Genre list"].apply(", ".join)
    df["Title"] = df["English name"].where(df["English name"] != "Unknown", df["Name"])
    df["Likely sequel"] = looks_like_sequel(df["Name"]) | looks_like_sequel(df["English name"])
    return df


@st.cache_data(ttl=86400, show_spinner=False)
def fetch_poster(mal_id):
    """Ask AniList for the cover image. Raises on failure, so failures are never cached."""
    query = "query ($id: Int) { Media(idMal: $id, type: ANIME) { coverImage { large } } }"
    response = requests.post(
        "https://graphql.anilist.co",
        json={"query": query, "variables": {"id": int(mal_id)}},
        timeout=5,
    )
    response.raise_for_status()
    return response.json()["data"]["Media"]["coverImage"]["large"]


def get_poster(mal_id):
    try:
        return fetch_poster(mal_id)
    except Exception:
        return None  # no picture is fine, the card still shows


df = load_data()

title_col, blossom_col = st.columns([8, 1])
title_col.title("What should I watch tonight?")
title_col.caption("Tell me your mood. I'll find your next obsession.")
title_col.caption("Your filters live in the sidebar. On a phone, tap the » arrow at the top left.")
blossom_col.image(BLOSSOMS_SVG, width=90)

# ---------- Sidebar filters ----------
st.sidebar.header("Your mood")
all_genres = sorted({g for genres in df["Genre list"] for g in genres})
chosen_genres = st.sidebar.multiselect("Genres", all_genres)
chosen_types = st.sidebar.pills(
    "Type", sorted(df["Type"].unique()), selection_mode="multi", default=["TV"]
)
min_score = st.sidebar.slider(
    "Minimum score", 1.0, 10.0, 7.0, 0.1, help="Because life is too short for bad anime."
)

# Movies are always 1 episode, so the episode boxes are greyed out when only Movie is picked
movie_only = chosen_types == ["Movie"]
ep_max = int(df["Episodes"].max())
st.sidebar.markdown("Episodes")
ep_left, ep_right = st.sidebar.columns(2)
min_eps = ep_left.number_input(
    "At least", min_value=1, max_value=ep_max, value=1, step=1, disabled=movie_only
)
max_eps = ep_right.number_input(
    "At most",
    min_value=1,
    max_value=ep_max,
    value=26,
    step=1,
    disabled=movie_only,
    help="12 is one cozy season. 100+ is a lifestyle.",
)
if not movie_only and min_eps > max_eps:
    st.sidebar.warning("Math says no. 'At least' should be bigger than 'at most'.")

min_members = st.sidebar.slider("Minimum popularity (members)", 0, 100000, 5000, 1000)
year_min, year_max = int(df["Year"].min()), int(df["Year"].max())
years = st.sidebar.slider("Released between", year_min, year_max, (year_min, year_max))
hide_sequels = st.sidebar.checkbox(
    "Hide sequels",
    value=True,
    help="No homework: skips seasons 2+, OVAs, and specials so you can start at episode 1.",
)
include_ongoing = st.sidebar.checkbox(
    "Include ongoing series (e.g. One Piece, the eternal commitment)",
    value=False,
    help="Ongoing shows have no final episode count, so the episode boxes don't apply to them.",
)

if not chosen_types:
    chosen_types = list(df["Type"].unique())

if movie_only:
    episode_ok = pd.Series(True, index=df.index)
else:
    episode_ok = df["Episodes"].between(min_eps, max_eps)  # ongoing shows (no count) are False here
if include_ongoing:
    episode_ok = episode_ok | df["Ongoing"]
else:
    episode_ok = episode_ok & ~df["Ongoing"]

filtered = df[
    (df["Type"].isin(chosen_types))
    & (df["Score"] >= min_score)
    & episode_ok
    & (df["Members"] >= min_members)
    & (df["Year"].between(years[0], years[1]))
]
if hide_sequels:
    filtered = filtered[~filtered["Likely sequel"]]
if chosen_genres:
    filtered = filtered[filtered["Genre list"].apply(lambda g: all(x in g for x in chosen_genres))]

# ---------- Matches + Surprise me ----------
match_count = len(filtered)
if match_count == 0:
    matches_line = "0 matches. Your standards are legendary."
elif match_count < 10:
    matches_line = f"Only {match_count} {'match' if match_count == 1 else 'matches'}. Picky tonight, huh?"
else:
    matches_line = f"{match_count} matches. Plenty to procrastinate with."
st.subheader(matches_line)

st.markdown(SURPRISE_BUTTON_STYLE, unsafe_allow_html=True)
if st.button("🎲 Surprise me!", type="primary", key="surprise"):
    if filtered.empty:
        st.warning("The dice came up empty. Your filters are strict, so loosen them a little.")
    else:
        st.toast(random.choice(TOAST_LINES))
        st.session_state["pick_id"] = int(filtered.sample(1).iloc[0]["MAL_ID"])

if "pick_id" in st.session_state:
    pick = df[df["MAL_ID"] == st.session_state["pick_id"]].iloc[0]
    poster = get_poster(int(pick["MAL_ID"]))
    episodes_text = "Ongoing" if pick["Ongoing"] else f"{int(pick['Episodes'])} episodes"
    

    with st.container(border=True, key="pick_card"):
        st.caption("🎲 The dice have spoken")
        if poster:
            image_col, info_col = st.columns([1, 3])
            image_col.image(poster)
        else:
            info_col = st.container()
        with info_col:
            st.markdown(f"## {pick['Title']}")
            st.write(f"**{pick['Type']}** · {int(pick['Year'])} · {episodes_text} · Score {pick['Score']:.2f}")
            st.caption(pick["Genres"])
            link_col, clear_col, _ = st.columns([2, 1, 3])
            link_col.link_button("View on MyAnimeList", f"https://myanimelist.net/anime/{int(pick['MAL_ID'])}", key="mal_link")
            clear_col.button("Clear", on_click=lambda: st.session_state.pop("pick_id", None), key="clear_pick")

# ---------- Results table ----------
SORT_OPTIONS = {
    "Score (best first)": "Score",
    "Episodes (most first, ongoing on top)": "Episodes",
    "Year (newest first)": "Year",
    "Popularity (most first)": "Members",
}
sort_col, rows_col, _ = st.columns([2, 1, 3])
sort_choice = sort_col.selectbox("Sort by", list(SORT_OPTIONS))
rows_to_show = rows_col.number_input("Rows to show", min_value=5, max_value=100, value=20, step=5)

if SORT_OPTIONS[sort_choice] == "Episodes":
    ordered = filtered.sort_values(["Ongoing", "Episodes", "Score"], ascending=[False, False, False], na_position="last")
else:
    ordered = filtered.sort_values(SORT_OPTIONS[sort_choice], ascending=False, na_position="last")
top = ordered.head(int(rows_to_show))
table = top[["Title", "Year", "Type", "Episodes", "Score", "Genres", "Members"]]
table_settings = dict(
    hide_index=True,
    column_config={
        "Year": st.column_config.NumberColumn(format="%d"),
        "Episodes": st.column_config.NumberColumn(
            format="%d", help="Blank means the series is still airing, so there is no final episode count."
        ),
        "Score": st.column_config.NumberColumn(format="%.2f"),
        "Members": st.column_config.NumberColumn(format="%d"),
    },
)
try:
    st.dataframe(table, placeholder="", **table_settings)  # placeholder="" keeps missing Episodes cells blank
except TypeError:  # older Streamlit versions don't have the placeholder option
    st.dataframe(table, **table_settings)
if top["Ongoing"].any():
    st.caption("Blank episodes = still airing. The finale hasn't happened yet.")

# ---------- Score vs. popularity ----------
st.subheader("Score vs. popularity")
st.caption("Showing your current picks. Top-left corner = high scores from small audiences. Fun to explore, but fewer ratings means less reliable scores.")
if filtered.empty:
    st.info("Nothing to plot. Your filters scared everything away.")
else:
    scatter_data = filtered.assign(**{"Episodes shown": filtered["Episodes"].apply(lambda x: "Ongoing" if pd.isna(x) else str(int(x)))})
    fig1 = px.scatter(
        scatter_data,
        x="Members",
        y="Score",
        color="Type",
                color_discrete_map={
            "TV": "#F2A1B6",
            "Movie": "#A8D8EA",
            "OVA": "#B5E2C6",
            "ONA": "#D4C5F0",
            "Special": "#FFD9A0",
        },
        hover_name="Title",
        hover_data={"Year": True, "Episodes shown": True, "Genres": True, "Members": ":,", "Score": ":.2f"},
        log_x=True,
        opacity=0.7,
    )
    fig1.update_traces(marker=dict(size=9, line=dict(width=0.8, color="rgba(43,43,46,0.35)")))
    fig1.update_layout( xaxis_title="Popularity (members, log scale)",
        yaxis_title="Score",
        dragmode=False,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0, title_text=""),
        margin=dict(l=10, r=10, t=30, b=10),)
    fig1.update_xaxes(
        tickvals=[5000, 10000, 20000, 50000, 100000, 200000, 500000, 1000000, 2000000],
        ticktext=["5k", "10k", "20k", "50k", "100k", "200k", "500k", "1M", "2M"],
    )
    st.plotly_chart(fig1, config=CHART_CONFIG)

# ---------- Genre bubble chart ----------
st.subheader("Genre showdown: the big, the beloved, and the both")
BASIS_OPTIONS = [
    "Number of shows",
    "Average score",
    "Typical show popularity",
]
basis = st.segmented_control("Rank the top 10 genres by", BASIS_OPTIONS, default="Number of shows")
if basis is None:  # clicking the same button again deselects it
    basis = "Number of shows"

TOP_N = 10
MIN_SHOWS = 20
st.caption(
    f"Showing the top {TOP_N} genres by **{basis.lower()}**. Each bubble is a genre, and a bigger bubble "
    f"means more total viewers. Genres need at least {MIN_SHOWS} shows to be ranked, and only shows "
    "that meet the minimum popularity on the left are counted."
)

exploded = df[df["Members"] >= min_members].explode("Genre list")
genre_stats = (
    exploded.groupby("Genre list")
    .agg(
        Shows=("Title", "count"),
        AvgScore=("Score", "mean"),
        TotalMembers=("Members", "sum"),
        Completed=("Completed", "sum"),
        Dropped=("Dropped", "sum"),
    )
    .reset_index()
)
genre_stats["AvgScore"] = genre_stats["AvgScore"].round(2)
genre_stats["AvgMembers"] = (genre_stats["TotalMembers"] / genre_stats["Shows"]).round(0)
genre_stats["CompletionRate"] = (
    genre_stats["Completed"] / (genre_stats["Completed"] + genre_stats["Dropped"]) * 100
).round(1)
genre_stats = genre_stats[genre_stats["Shows"] >= MIN_SHOWS]

sort_column = {
    "Number of shows": "Shows",
    "Average score": "AvgScore",
    "Typical show popularity": "AvgMembers",
}[basis]
genre_stats = genre_stats.sort_values(sort_column, ascending=False).head(TOP_N)

if genre_stats.empty:
    st.info("Not enough shows to rank at this popularity level. Lower the minimum popularity.")
else:
    fig2 = px.scatter(
        genre_stats,
        x="Shows",
        y="AvgScore",
        size="TotalMembers",
        text="Genre list",
        hover_name="Genre list",
        hover_data={
            "Shows": True,
            "AvgScore": ":.2f",
            "TotalMembers": ":,",
            "AvgMembers": ":,.0f",
            "Genre list": False,
        },
        size_max=50,
    )
    fig2.update_traces(
        textposition="top center",
        textfont=dict(color="#2E2229"),
                marker=dict(color="#F2A1B6", opacity=0.9, line=dict(color="#C94F78", width=1.5)),
    )
    fig2.update_layout(xaxis_title="Number of shows",
        yaxis_title="Average score",
        dragmode=False,
        margin=dict(l=10, r=10, t=30, b=10),)
    st.plotly_chart(fig2, config=CHART_CONFIG)