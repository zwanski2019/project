import streamlit as st
import requests
import sqlite3
import json
from datetime import datetime, timedelta
from pathlib import Path
from streamlit.components.v1 import html

# =========================
# CONFIG & CONSTANTS
# =========================

TMDB_API_KEY = st.secrets.get("TMDB_API_KEY", "YOUR_TMDB_API_KEY")
TMDB_BASE_URL = "https://api.themoviedb.org/3"
SPORTSRC_API_URL = "https://sportsrc.org/api/matches/football?status=live,upcoming"
DB_PATH = Path("zwanski_user_data.db")

st.set_page_config(
    page_title="Zwanski Live – Free Movies, TV & Live Sports for UNHCR",
    layout="wide",
    page_icon="🎬",
)

# =========================
# DB INITIALIZATION
# =========================


def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute(
        """
        CREATE TABLE IF NOT EXISTS favorites (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT NOT NULL,
            item_type TEXT NOT NULL,
            item_id TEXT NOT NULL,
            item_data TEXT NOT NULL,
            UNIQUE(user_id, item_type, item_id)
        )
        """
    )
    c.execute(
        """
        CREATE TABLE IF NOT EXISTS watch_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT NOT NULL,
            item_type TEXT NOT NULL,
            item_id TEXT NOT NULL,
            item_title TEXT,
            watched_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """
    )
    conn.commit()
    conn.close()


init_db()

USER_ID = "default_user"

# =========================
# THEME & GLOBAL CSS
# =========================


def ensure_session_defaults():
    if "theme" not in st.session_state:
        st.session_state.theme = "dark"
    if "rtl" not in st.session_state:
        st.session_state.rtl = False
    if "current_view" not in st.session_state:
        st.session_state.current_view = "home"
    if "current_item" not in st.session_state:
        st.session_state.current_item = None


def apply_theme():
    dark = st.session_state.theme == "dark"
    bg = "#050816" if dark else "#f6f7fb"
    card_bg = "#0b1020" if dark else "#ffffff"
    text = "#f5f5f5" if dark else "#111827"
    accent = "#00c6ff"
    accent2 = "#0072ff"

    st.markdown(
        f"""
        <style>
        :root {{
            --bg-color: {bg};
            --card-bg: {card_bg};
            --text-color: {text};
            --accent-color: {accent};
            --accent-color-2: {accent2};
        }}

        .stApp {{
            background: radial-gradient(circle at top, #1d3557 0, var(--bg-color) 55%);
            color: var(--text-color);
        }}

        html, body, [class*="css"]  {{
            color: var(--text-color) !important;
        }}

        p, span, div {{
            color: var(--text-color);
        }}

        h1, h2, h3, h4, h5, h6 {{
            color: var(--text-color);
            font-family: "Inter", system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
        }}

        .zw-card {{
            background: radial-gradient(circle at top left, rgba(0,198,255,0.18), transparent 60%), var(--card-bg);
            border-radius: 16px;
            padding: 1rem;
            border: 1px solid rgba(148,163,184,0.22);
            box-shadow: 0 18px 45px rgba(15,23,42,0.65);
            transition: transform 0.15s ease, box-shadow 0.15s ease, border-color 0.15s ease;
        }}
        .zw-card:hover {{
            transform: translateY(-4px);
            border-color: rgba(59,130,246,0.8);
            box-shadow: 0 22px 60px rgba(15,23,42,0.85);
        }}

        .zw-badge-live {{
            background: linear-gradient(90deg, #ef233c, #d90429);
            color: white;
            padding: 0.25rem 0.75rem;
            border-radius: 999px;
            font-size: 0.75rem;
            font-weight: 700;
            letter-spacing: .06em;
            text-transform: uppercase;
        }}

        .zw-badge-upcoming {{
            background: rgba(56,189,248,0.18);
            color: #38bdf8;
            padding: 0.25rem 0.75rem;
            border-radius: 999px;
            font-size: 0.75rem;
            font-weight: 600;
        }}

        .zw-pill {{
            padding: 0.15rem 0.6rem;
            border-radius: 999px;
            background: rgba(148, 163, 184, 0.25);
            font-size: 0.7rem;
        }}

        .zw-primary-btn {{
            background: linear-gradient(135deg, var(--accent-color), var(--accent-color-2));
            color: white !important;
            padding: 0.5rem 0.9rem;
            border-radius: 999px;
            border: none;
            font-size: 0.85rem;
            font-weight: 600;
            cursor: pointer;
            text-decoration: none;
            display: inline-flex;
            align-items: center;
            gap: 0.35rem;
        }}

        .zw-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fill, minmax(230px, 1fr));
            gap: 1rem;
        }}

        .zw-poster {{
            border-radius: 12px;
            width: 100%;
            height: 320px;
            object-fit: cover;
        }}

        .zw-sport-card-teams {{
            font-weight: 700;
            font-size: 1rem;
        }}

        .zw-muted {{
            color: rgba(148, 163, 184, 0.95);
            font-size: 0.82rem;
        }}

        .zw-charity-banner {{
            border-radius: 16px;
            padding: 1rem 1.25rem;
            background: radial-gradient(circle at left, rgba(56,189,248,0.35), transparent 55%), rgba(15,23,42,0.9);
            border: 1px solid rgba(56,189,248,0.6);
            box-shadow: 0 18px 45px rgba(15,23,42,0.9);
        }}

        .zw-progress-outer {{
            width: 100%;
            border-radius: 999px;
            border: 1px solid rgba(148,163,184,0.4);
            padding: 3px;
        }}

        .zw-progress-inner {{
            height: 10px;
            border-radius: 999px;
            background: linear-gradient(90deg, #22c55e, #a3e635);
        }}

        .zw-rtl {{
            direction: rtl;
            text-align: right;
        }}

        .zw-source-buttons {{
            display: flex;
            flex-wrap: wrap;
            gap: 0.35rem;
        }}
        .zw-source-btn {{
            border-radius: 999px;
            padding: 0.2rem 0.7rem;
            border: 1px solid rgba(148,163,184,0.4);
            font-size: 0.8rem;
            cursor: pointer;
            background: rgba(15,23,42,0.5);
            color: var(--text-color);
        }}
        .zw-source-btn.active {{
            border-color: var(--accent-color);
            background: linear-gradient(135deg, rgba(0,198,255,0.2), rgba(0,114,255,0.25));
        }}

        @media (max-width: 768px) {{
            .zw-poster {{
                height: 260px;
            }}
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )

    st.markdown(
        """
        <link rel="manifest" href="/zwanski-manifest.json">
        <meta name="theme-color" content="#050816">
        """,
        unsafe_allow_html=True,
    )


# =========================
# CACHED API HELPERS
# =========================


@st.cache_data(ttl=300)
def tmdb_get(endpoint, params=None):
    if params is None:
        params = {}
    params["api_key"] = TMDB_API_KEY
    params.setdefault("language", "en-US")
    url = f"{TMDB_BASE_URL}{endpoint}"
    try:
        resp = requests.get(url, params=params, timeout=10)
        resp.raise_for_status()
        return {"ok": True, "data": resp.json()}
    except Exception as e:
        return {"ok": False, "error": str(e)}


@st.cache_data(ttl=300)
def fetch_sports_matches():
    try:
        resp = requests.get(SPORTSRC_API_URL, timeout=12)
        resp.raise_for_status()
        data = resp.json()
        if isinstance(data, dict) and "matches" in data:
            return {"ok": True, "matches": data["matches"]}
        if isinstance(data, list):
            return {"ok": True, "matches": data}
        return {"ok": False, "error": "Unexpected SportSRC response structure"}
    except Exception as e:
        return {"ok": False, "error": str(e)}


# =========================
# DB HELPERS
# =========================


def add_favorite(user_id, item_type, item_id, item_data):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    try:
        c.execute(
            """
            INSERT OR IGNORE INTO favorites (user_id, item_type, item_id, item_data)
            VALUES (?, ?, ?, ?)
            """,
            (user_id, item_type, str(item_id), json.dumps(item_data)),
        )
        conn.commit()
    finally:
        conn.close()


def remove_favorite(user_id, item_type, item_id):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    try:
        c.execute(
            "DELETE FROM favorites WHERE user_id = ? AND item_type = ? AND item_id = ?",
            (user_id, item_type, str(item_id)),
        )
        conn.commit()
    finally:
        conn.close()


def is_favorite(user_id, item_type, item_id):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    try:
        c.execute(
            "SELECT 1 FROM favorites WHERE user_id = ? AND item_type = ? AND item_id = ?",
            (user_id, item_type, str(item_id)),
        )
        return c.fetchone() is not None
    finally:
        conn.close()


def get_favorites(user_id):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    try:
        c.execute(
            "SELECT item_type, item_id, item_data FROM favorites WHERE user_id = ? ORDER BY id DESC",
            (user_id,),
        )
        rows = c.fetchall()
    finally:
        conn.close()
    items = []
    for item_type, item_id, item_data in rows:
        try:
            data = json.loads(item_data)
        except Exception:
            data = {}
        items.append({"item_type": item_type, "item_id": item_id, "data": data})
    return items


def add_watch_history(user_id, item_type, item_id, item_title):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    try:
        c.execute(
            """
            INSERT INTO watch_history (user_id, item_type, item_id, item_title)
            VALUES (?, ?, ?, ?)
            """,
            (user_id, item_type, str(item_id), item_title),
        )
        conn.commit()
    finally:
        conn.close()


def get_watch_history(user_id, limit=20):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    try:
        c.execute(
            """
            SELECT item_type, item_id, item_title, watched_at
            FROM watch_history
            WHERE user_id = ?
            ORDER BY watched_at DESC
            LIMIT ?
            """,
            (user_id, limit),
        )
        rows = c.fetchall()
    finally:
        conn.close()
    history = []
    for item_type, item_id, item_title, watched_at in rows:
        history.append(
            {
                "item_type": item_type,
                "item_id": item_id,
                "item_title": item_title,
                "watched_at": watched_at,
            }
        )
    return history


# =========================
# PLAYER RENDERING
# =========================


def render_hls_player(hls_url: str):
    player_html = f"""
    <video id="zw-video" controls autoplay style="width: 100%; max-height: 70vh; border-radius: 12px; background:#000;">
        <source src="{hls_url}" type="application/x-mpegURL">
        Your browser does not support the video tag.
    </video>
    <script src="https://cdn.jsdelivr.net/npm/hls.js@latest"></script>
    <script>
      const video = document.getElementById('zw-video');
      if (window.Hls && Hls.isSupported()) {{
          const hls = new Hls();
          hls.loadSource("{hls_url}");
          hls.attachMedia(video);
          hls.on(Hls.Events.MANIFEST_PARSED, function() {{
              video.play();
          }});
      }} else if (video.canPlayType('application/vnd.apple.mpegurl')) {{
          video.src = "{hls_url}";
          video.addEventListener('loadedmetadata', function() {{
              video.play();
          }});
      }}
    </script>
    """
    html(player_html, height=520)


def render_iframe_player(embed_url: str):
    iframe_html = f"""
    <iframe
        src="{embed_url}"
        width="100%"
        height="520"
        style="border-radius: 12px; border:none; background:#000;"
        frameborder="0"
        allowfullscreen
        allow="encrypted-media; autoplay; fullscreen">
    </iframe>
    """
    html(iframe_html, height=540)


def render_video_player(source_list, key_prefix="player"):
    if not source_list:
        st.error("No streaming sources available for this content yet.")
        return

    labels = [s["label"] for s in source_list]
    selected_label = st.selectbox(
        "Stream source",
        labels,
        index=0,
        key=f"{key_prefix}-source-select",
    )
    current_source = next(s for s in source_list if s["label"] == selected_label)

    cols = st.columns([3, 1])
    with cols[1]:
        st.caption("If one server lags or is blocked, try another.")

    if current_source["kind"] == "hls":
        render_hls_player(current_source["url"])
    else:
        render_iframe_player(current_source["url"])


# =========================
# DATA ADAPTERS
# =========================


def normalize_sport_match(raw):
    home = (
        raw.get("home_team")
        or raw.get("home")
        or raw.get("homeName")
        or raw.get("home_name")
        or "Home"
    )
    away = (
        raw.get("away_team")
        or raw.get("away")
        or raw.get("awayName")
        or raw.get("away_name")
        or "Away"
    )
    league = (
        raw.get("league")
        or raw.get("competition")
        or raw.get("tournament")
        or "Football"
    )
    status = (raw.get("status") or "").lower() or "upcoming"
    ts = raw.get("kickoff_time") or raw.get("timestamp") or raw.get("start_time")

    kickoff_dt = None
    if isinstance(ts, (int, float)):
        kickoff_dt = datetime.utcfromtimestamp(ts)
    elif isinstance(ts, str):
        try:
            kickoff_dt = datetime.fromisoformat(ts.replace("Z", "+00:00"))
        except Exception:
            kickoff_dt = None

    embeds = raw.get("embeds") or raw.get("streams") or []
    normalized_embeds = []
    if isinstance(embeds, dict):
        embeds = [embeds]
    for idx, e in enumerate(embeds):
        if not isinstance(e, dict):
            continue
        label = (
            e.get("provider")
            or e.get("name")
            or e.get("title")
            or f"Server {idx+1}"
        )
        url = e.get("embed_url") or e.get("url") or e.get("src")
        if not url:
            continue
        kind = "hls" if ".m3u8" in url or "m3u8" in url else "iframe"
        normalized_embeds.append({"label": label, "url": url, "kind": kind})

    match_id = raw.get("id") or f"{home}-{away}-{ts}"

    return {
        "id": str(match_id),
        "home": home,
        "away": away,
        "league": league,
        "status": status,
        "kickoff": kickoff_dt,
        "embeds": normalized_embeds,
        "raw": raw,
    }


def format_kickoff(kickoff_dt: datetime | None):
    if kickoff_dt is None:
        return "TBA", "Kickoff time to be announced"
    local = kickoff_dt
    now = datetime.utcnow()
    delta = local - now
    if delta.total_seconds() <= 0:
        return "Live now", "Started a few moments ago"
    total_sec = int(delta.total_seconds())
    hours = total_sec // 3600
    mins = (total_sec % 3600) // 60
    if hours:
        label = f"In {hours}h {mins}m"
    else:
        label = f"In {mins} min"
    detail = local.strftime("%Y-%m-%d %H:%M UTC")
    return label, detail


# =========================
# UI COMPONENTS
# =========================


def sidebar_layout():
    with st.sidebar:
        st.markdown(
            "### Zwanski Live\n"
            "Free movies, TV & live sports.\n\n"
            "**100% ad revenue → UNHCR.**",
        )

        theme_on = st.toggle("Dark mode", value=(st.session_state.theme == "dark"))
        st.session_state.theme = "dark" if theme_on else "light"

        st.session_state.rtl = st.checkbox(
            "Arabic / RTL layout", value=st.session_state.rtl
        )

        st.markdown("---")

        search_query = st.text_input(
            "🔍 Global search", placeholder="Search movies, TV or sports…"
        )
        if search_query:
            st.session_state.current_view = "search"
            st.session_state.search_query = search_query

        st.markdown("### Sections")
        choice = st.radio(
            "Navigate",
            ["Home", "Movies", "TV Shows", "Live Sports", "Favorites & History"],
            label_visibility="collapsed",
        )

        view_map = {
            "Home": "home",
            "Movies": "movies",
            "TV Shows": "tv",
            "Live Sports": "sports",
            "Favorites & History": "favorites",
        }
        st.session_state.current_view = view_map[choice]

        st.markdown("---")
        st.markdown("#### UNHCR Donation Progress")
        raised = 27500
        goal = 50000
        pct = min(raised / goal, 1.0)
        st.markdown(
            f"""
            <div class="zw-charity-banner">
                <div style="display:flex;justify-content:space-between;align-items:center;gap:.75rem;flex-wrap:wrap;">
                    <div>
                        <div style="font-size:.8rem;letter-spacing:.08em;text-transform:uppercase;color:#a5f3fc;">
                            Powered by Ads, Directed to UNHCR
                        </div>
                        <div style="font-weight:700;font-size:1rem;margin-top:2px;">
                            ${raised:,.0f} raised of ${goal:,.0f} goal
                        </div>
                    </div>
                    <div style="text-align:right;font-size:.8rem;color:#e5e7eb;">
                        Every stream helps fund protection, food & shelter<br/>for refugees worldwide.
                    </div>
                </div>
                <div style="margin-top:.55rem;" class="zw-progress-outer">
                    <div class="zw-progress-inner" style="width:{pct*100:.1f}%"></div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.caption(
            "Zwanski Live is not affiliated with UNHCR, we just love what they do."
        )


def rtl_wrap(text_md: str) -> str:
    if st.session_state.rtl:
        return f'<div class="zw-rtl">{text_md}</div>'
    return text_md


def render_movie_card(movie, item_type="movie"):
    poster_path = movie.get("poster_path")
    title = movie.get("title") or movie.get("name") or "Untitled"
    overview = movie.get("overview") or ""
    release = movie.get("release_date") or movie.get("first_air_date") or "—"
    rating = movie.get("vote_average") or 0
    tmdb_id = movie.get("id")

    st.markdown('<div class="zw-card">', unsafe_allow_html=True)
    image_url = (
        f"https://image.tmdb.org/t/p/w342{poster_path}" if poster_path else None
    )
    if image_url:
        st.image(image_url, use_column_width=True)

    st.markdown(f"**{title}**")
    meta_cols = st.columns(2)
    with meta_cols[0]:
        st.markdown(
            f'<span class="zw-pill">⭐ {rating:.1f}</span>', unsafe_allow_html=True
        )
    with meta_cols[1]:
        st.markdown(
            f'<div style="text-align:right;"><span class="zw-muted">{release}</span></div>',
            unsafe_allow_html=True,
        )
    if overview:
        st.markdown(
            f'<p class="zw-muted" style="margin-top:.4rem;min-height:3rem;">{overview[:140]}{"…" if len(overview) > 140 else ""}</p>',
            unsafe_allow_html=True,
        )

    btn_cols = st.columns([1.2, 1])
    with btn_cols[0]:
        if st.button("▶ Watch", key=f"watch-{item_type}-{tmdb_id}"):
            st.session_state.current_item = {"type": item_type, "data": movie}
            st.session_state.current_view = "player"
    with btn_cols[1]:
        fav = is_favorite(USER_ID, item_type, tmdb_id)
        label = "★ Favorited" if fav else "☆ Favorite"
        if st.button(label, key=f"fav-{item_type}-{tmdb_id}"):
            if fav:
                remove_favorite(USER_ID, item_type, tmdb_id)
                st.experimental_rerun()
            else:
                add_favorite(USER_ID, item_type, tmdb_id, movie)
                st.experimental_rerun()

    st.markdown("</div>", unsafe_allow_html=True)


def render_sport_card(match: dict):
    kickoff_label, kickoff_detail = format_kickoff(match["kickoff"])
    status = match["status"]
    live = status == "live"
    home = match["home"]
    away = match["away"]
    league = match["league"]
    match_id = match["id"]

    st.markdown('<div class="zw-card">', unsafe_allow_html=True)
    header_cols = st.columns([2.3, 1.1])
    with header_cols[0]:
        st.markdown(
            f'<div class="zw-sport-card-teams">{rtl_wrap(f"{home} vs {away}")}</div>',
            unsafe_allow_html=True,
        )
        st.markdown(
            f'<div class="zw-muted" style="margin-top:2px;">{rtl_wrap(league)}</div>',
            unsafe_allow_html=True,
        )
    with header_cols[1]:
        if live:
            st.markdown('<div class="zw-badge-live">LIVE</div>', unsafe_allow_html=True)
        else:
            st.markdown(
                '<div class="zw-badge-upcoming">UPCOMING</div>', unsafe_allow_html=True
            )

    st.markdown(
        f'<div class="zw-muted" style="margin-top:.4rem;">{kickoff_label} • {kickoff_detail}</div>',
        unsafe_allow_html=True,
    )

    btn_cols = st.columns([1.4, 1])
    with btn_cols[0]:
        if st.button("▶ Watch match", key=f"watch-sport-{match_id}"):
            st.session_state.current_item = {"type": "sports", "data": match}
            st.session_state.current_view = "player"
    with btn_cols[1]:
        fav = is_favorite(USER_ID, "sports", match_id)
        label = "★ Favorited" if fav else "☆ Favorite"
        if st.button(label, key=f"fav-sport-{match_id}"):
            if fav:
                remove_favorite(USER_ID, "sports", match_id)
                st.experimental_rerun()
            else:
                add_favorite(USER_ID, "sports", match_id, match)
                st.experimental_rerun()

    st.markdown("</div>", unsafe_allow_html=True)


# =========================
# VIEWS
# =========================


def view_home():
    st.markdown("### Zwanski Live")
    st.markdown(
        rtl_wrap(
            "Enjoy free movies, series and live football – while all ad revenue goes to **UNHCR** to protect and support refugees."
        ),
        unsafe_allow_html=True,
    )

    col1, col2 = st.columns([1.6, 1])
    with col1:
        st.markdown(
            rtl_wrap(
                "- **No subscriptions. No shady popups.**\n"
                "- **Global sports + Hollywood & Arabic favorites.**\n"
                "- **Every stream helps fund life‑saving aid.**"
            )
        )
    with col2:
        st.info(
            "Tip: On mobile, add Zwanski Live to your home screen to use it like an app."
        )

    st.markdown("### Trending now")

    with st.spinner("Loading trending movies & shows from TMDB…"):
        movies_res = tmdb_get("/trending/movie/week")
        shows_res = tmdb_get("/trending/tv/week")

    if not movies_res["ok"]:
        st.error(f"TMDB error (movies): {movies_res['error']}")
    if not shows_res["ok"]:
        st.error(f"TMDB error (tv): {shows_res['error']}")

    movies = (movies_res.get("data") or {}).get("results", [])[:8]
    shows = (shows_res.get("data") or {}).get("results", [])[:8]

    tab_movies, tab_tv = st.tabs(["🎬 Movies", "📺 TV Shows"])
    with tab_movies:
        st.markdown('<div class="zw-grid">', unsafe_allow_html=True)
        for m in movies:
            render_movie_card(m, "movie")
        st.markdown("</div>", unsafe_allow_html=True)

    with tab_tv:
        st.markdown('<div class="zw-grid">', unsafe_allow_html=True)
        for tv in shows:
            render_movie_card(tv, "tv")
        st.markdown("</div>", unsafe_allow_html=True)


def view_movies():
    st.markdown("### Movies")
    tabs = st.tabs(["🔥 Popular", "⭐ Top Rated", "🆕 Now Playing", "🔍 Search"])

    with tabs[0]:
        with st.spinner("Fetching popular movies…"):
            res = tmdb_get("/movie/popular", params={"page": 1})
        if not res["ok"]:
            st.error(res["error"])
        else:
            movies = res["data"].get("results", [])[:20]
            st.markdown('<div class="zw-grid">', unsafe_allow_html=True)
            for m in movies:
                render_movie_card(m, "movie")
            st.markdown("</div>", unsafe_allow_html=True)

    with tabs[1]:
        with st.spinner("Fetching top rated movies…"):
            res = tmdb_get("/movie/top_rated", params={"page": 1})
        if not res["ok"]:
            st.error(res["error"])
        else:
            movies = res["data"].get("results", [])[:20]
            st.markdown('<div class="zw-grid">', unsafe_allow_html=True)
            for m in movies:
                render_movie_card(m, "movie")
            st.markdown("</div>", unsafe_allow_html=True)

    with tabs[2]:
        with st.spinner("Fetching now playing movies…"):
            res = tmdb_get("/movie/now_playing", params={"page": 1})
        if not res["ok"]:
            st.error(res["error"])
        else:
            movies = res["data"].get("results", [])[:20]
            st.markdown('<div class="zw-grid">', unsafe_allow_html=True)
            for m in movies:
                render_movie_card(m, "movie")
            st.markdown("</div>", unsafe_allow_html=True)

    with tabs[3]:
        q = st.text_input("Search movies on TMDB", key="movie-search-input")
        if q:
            with st.spinner("Searching movies…"):
                res = tmdb_get("/search/movie", params={"query": q})
            if not res["ok"]:
                st.error(res["error"])
            else:
                movies = res["data"].get("results", [])[:30]
                st.markdown('<div class="zw-grid">', unsafe_allow_html=True)
                for m in movies:
                    render_movie_card(m, "movie")
                st.markdown("</div>", unsafe_allow_html=True)


def view_tv():
    st.markdown("### TV Shows")
    tabs = st.tabs(["🔥 Popular", "⭐ Top Rated", "📺 On the Air", "🔍 Search"])

    with tabs[0]:
        with st.spinner("Fetching popular TV shows…"):
            res = tmdb_get("/tv/popular", params={"page": 1})
        if not res["ok"]:
            st.error(res["error"])
        else:
            shows = res["data"].get("results", [])[:20]
            st.markdown('<div class="zw-grid">', unsafe_allow_html=True)
            for tv in shows:
                render_movie_card(tv, "tv")
            st.markdown("</div>", unsafe_allow_html=True)

    with tabs[1]:
        with st.spinner("Fetching top rated TV shows…"):
            res = tmdb_get("/tv/top_rated", params={"page": 1})
        if not res["ok"]:
            st.error(res["error"])
        else:
            shows = res["data"].get("results", [])[:20]
            st.markdown('<div class="zw-grid">', unsafe_allow_html=True)
            for tv in shows:
                render_movie_card(tv, "tv")
            st.markdown("</div>", unsafe_allow_html=True)

    with tabs[2]:
        with st.spinner("Fetching on‑air TV shows…"):
            res = tmdb_get("/tv/on_the_air", params={"page": 1})
        if not res["ok"]:
            st.error(res["error"])
        else:
            shows = res["data"].get("results", [])[:20]
            st.markdown('<div class="zw-grid">', unsafe_allow_html=True)
            for tv in shows:
                render_movie_card(tv, "tv")
            st.markdown("</div>", unsafe_allow_html=True)

    with tabs[3]:
        q = st.text_input("Search TV shows on TMDB", key="tv-search-input")
        if q:
            with st.spinner("Searching TV shows…"):
                res = tmdb_get("/search/tv", params={"query": q})
            if not res["ok"]:
                st.error(res["error"])
            else:
                shows = res["data"].get("results", [])[:30]
                st.markdown('<div class="zw-grid">', unsafe_allow_html=True)
                for tv in shows:
                    render_movie_card(tv, "tv")
                st.markdown("</div>", unsafe_allow_html=True)


def view_sports():
    st.markdown("### Live & Upcoming Football")
    st.caption(
        "Powered by SportSRC – if a stream fails, try another server. Some leagues may be geo‑blocked."
    )

    with st.spinner("Fetching live & upcoming matches…"):
        res = fetch_sports_matches()

    if not res["ok"]:
        st.error(f"SportSRC error: {res['error']}")
        return

    matches_raw = res.get("matches") or []
    matches = [normalize_sport_match(m) for m in matches_raw]
    if not matches:
        st.info(
            "No live or upcoming football streams at the moment. Please check back later."
        )
        return

    def sort_key(m):
        live = 0 if m["status"] == "live" else 1
        ts = m["kickoff"].timestamp() if m["kickoff"] else 1e15
        return (live, ts)

    matches = sorted(matches, key=sort_key)
    st.markdown('<div class="zw-grid">', unsafe_allow_html=True)
    for match in matches:
        render_sport_card(match)
    st.markdown("</div>", unsafe_allow_html=True)


def view_favorites():
    st.markdown("### Favorites & Watch History")

    favs = get_favorites(USER_ID)
    history = get_watch_history(USER_ID, limit=25)

    tab_fav, tab_hist = st.tabs(["★ Favorites", "⏱ Watch History"])

    with tab_fav:
        if not favs:
            st.info(
                "You haven't added any favorites yet. Look for the ☆ button on movies, shows and matches."
            )
        else:
            st.markdown('<div class="zw-grid">', unsafe_allow_html=True)
            for item in favs:
                typ = item["item_type"]
                data = item["data"]
                if typ in ("movie", "tv"):
                    render_movie_card(data, typ)
                elif typ == "sports":
                    match = normalize_sport_match(data["raw"]) if "raw" in data else data
                    render_sport_card(match)
            st.markdown("</div>", unsafe_allow_html=True)

    with tab_hist:
        if not history:
            st.info("Your watch history is empty.")
        else:
            for h in history:
                t = h["item_type"]
                title = h["item_title"] or "(Unknown title)"
                ts = h["watched_at"]
                meta = f"{t.upper()} • {ts}"
                st.markdown(f"**{title}**")
                st.caption(meta)
                st.markdown("---")


def view_player():
    ctx = st.session_state.current_item
    if not ctx:
        st.info("Choose a movie, show or match to start watching.")
        return

    typ = ctx["type"]
    data = ctx["data"]

    if typ in ("movie", "tv"):
        title = data.get("title") or data.get("name") or "Untitled"
        poster_path = data.get("poster_path")
        overview = data.get("overview") or ""
        tmdb_id = data.get("id")
        year = (data.get("release_date") or data.get("first_air_date") or "—")[:4]

        add_watch_history(USER_ID, typ, tmdb_id, title)

        st.markdown(f"### {rtl_wrap(title)}", unsafe_allow_html=True)
        st.caption(f"{typ.upper()} • {year}")

        cols = st.columns([1, 2])
        with cols[0]:
            if poster_path:
                image_url = f"https://image.tmdb.org/t/p/w342{poster_path}"
                st.image(image_url, use_column_width=True)
            if overview:
                st.markdown("**Overview**")
                st.markdown(overview)

        source_list = []

        if typ == "movie":
            movie_id_str = data.get("id")
            source_list.extend(
                [
                    {
                        "label": "VidSrc (Auto)",
                        "url": f"https://vidsrc.to/embed/movie/{movie_id_str}",
                        "kind": "iframe",
                    },
                    {
                        "label": "VidSrc PRO",
                        "url": f"https://vidsrc.vip/embed/movie/{movie_id_str}",
                        "kind": "iframe",
                    },
                    {
                        "label": "2Embed",
                        "url": f"https://www.2embed.to/embed/tmdb/movie?id={movie_id_str}",
                        "kind": "iframe",
                    },
                ]
            )
        else:
            tv_id = data.get("id")
            source_list.extend(
                [
                    {
                        "label": "VidSrc Series",
                        "url": f"https://vidsrc.to/embed/tv/{tv_id}",
                        "kind": "iframe",
                    },
                    {
                        "label": "2Embed Series",
                        "url": f"https://www.2embed.to/embed/tmdb/tv?id={tv_id}",
                        "kind": "iframe",
                    },
                ]
            )

        st.markdown("#### Choose server")
        render_video_player(source_list, key_prefix=f"{typ}-{tmdb_id}")

    elif typ == "sports":
        match = data
        title = f"{match['home']} vs {match['away']}"
        add_watch_history(USER_ID, "sports", match["id"], title)

        st.markdown(f"### {rtl_wrap(title)}", unsafe_allow_html=True)
        st.caption(f"Football • {match['league']}")
        kickoff_label, kickoff_detail = format_kickoff(match["kickoff"])
        st.markdown(
            f'<span class="zw-muted">{kickoff_label} • {kickoff_detail}</span>',
            unsafe_allow_html=True,
        )
        st.markdown("#### Choose server")
        render_video_player(match["embeds"], key_prefix=f"sport-{match['id']}")

    else:
        st.error("Unknown content type.")


def view_search():
    query = st.session_state.get("search_query", "")
    if not query:
        st.info("Type in the sidebar search to find movies, shows and matches.")
        return

    st.markdown(f"### Global search: “{query}”")

    tab_m, tab_tv, tab_s = st.tabs(["🎬 Movies", "📺 TV", "⚽ Sports"])

    with tab_m:
        with st.spinner("Searching movies…"):
            res = tmdb_get("/search/movie", params={"query": query})
        if not res["ok"]:
            st.error(res["error"])
        else:
            movies = res["data"].get("results", [])[:20]
            if not movies:
                st.info("No movies found.")
            else:
                st.markdown('<div class="zw-grid">', unsafe_allow_html=True)
                for m in movies:
                    render_movie_card(m, "movie")
                st.markdown("</div>", unsafe_allow_html=True)

    with tab_tv:
        with st.spinner("Searching TV shows…"):
            res = tmdb_get("/search/tv", params={"query": query})
        if not res["ok"]:
            st.error(res["error"])
        else:
            shows = res["data"].get("results", [])[:20]
            if not shows:
                st.info("No TV shows found.")
            else:
                st.markdown('<div class="zw-grid">', unsafe_allow_html=True)
                for tv in shows:
                    render_movie_card(tv, "tv")
                st.markdown("</div>", unsafe_allow_html=True)

    with tab_s:
        with st.spinner("Filtering live & upcoming matches…"):
            res = fetch_sports_matches()
        if not res["ok"]:
            st.error(res["error"])
        else:
            matches_raw = res.get("matches") or []
            matches = [normalize_sport_match(m) for m in matches_raw]
            q_low = query.lower()
            filtered = [
                m
                for m in matches
                if q_low in m["home"].lower()
                or q_low in m["away"].lower()
                or q_low in m["league"].lower()
            ]
            if not filtered:
                st.info("No matching football games right now.")
            else:
                st.markdown('<div class="zw-grid">', unsafe_allow_html=True)
                for m in filtered:
                    render_sport_card(m)
                st.markdown("</div>", unsafe_allow_html=True)


# =========================
# MAIN
# =========================


def main():
    ensure_session_defaults()
    apply_theme()
    sidebar_layout()

    view = st.session_state.current_view

    if view == "home":
        view_home()
    elif view == "movies":
        view_movies()
    elif view == "tv":
        view_tv()
    elif view == "sports":
        view_sports()
    elif view == "favorites":
        view_favorites()
    elif view == "player":
        view_player()
    elif view == "search":
        view_search()
    else:
        view_home()


if __name__ == "__main__":
    main()


