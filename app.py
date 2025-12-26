import streamlit as st
import feedparser
import pandas as pd
import os
import urllib.parse
from datetime import datetime
import time
import base64

# --- Configuration ---
st.set_page_config(
    page_title="My Nexus Intelligence",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- Constants ---

# Group A: Competitors (Unchanged)
GROUP_A_KEYWORDS = [
    "三菱商事 ヘルスケア",
    "伊藤忠商事 ヘルスケア",
    "住友商事 ヘルスケア",
    "丸紅 ヘルスケア"
]

# Group B: Mitsui (Unchanged)
GROUP_B_KEYWORDS = [
    "三井物産 ヘルスケア",
    "エームサービス",
    "IHH Healthcare",
    "R-Pharm",
    "メフォス",
    "三井物産フォーサイト",
    "DaVita",
    "仙台うみの杜水族館",
    "MBK Wellness"
]

# Group C: DTx / Digital Health (New)
GROUP_C_KEYWORDS = [
    "DTx",
    "デジタルセラピューティクス",
    "治療用アプリ",
    "デジタルヘルス",
    "CureApp",
    "サスメド",
    "Welby",
    "住友ファーマ DTx"
]

# AI Pick Keywords (Stricter)
IMPORTANT_KEYWORDS = [
    "買収", "出資", "資本提携", "新会社", "設立", 
    "Acquisition", "Invest", "Joint Venture", "Launch"
]

CLIPPED_NEWS_FILE = "clipped_news.csv"

# --- Functions ---

def get_base64_of_bin_file(bin_file):
    with open(bin_file, 'rb') as f:
        data = f.read()
    return base64.b64encode(data).decode()

def set_css_background():
    '''
    Sets a deep space CSS background with stars using radial gradients.
    '''
    page_bg_css = '''
    <style>
    .stApp {
        background-color: #050505;
        background-image: 
            radial-gradient(white, rgba(255,255,255,.2) 2px, transparent 3px),
            radial-gradient(white, rgba(255,255,255,.15) 1px, transparent 2px),
            radial-gradient(white, rgba(255,255,255,.1) 2px, transparent 3px);
        background-size: 550px 550px, 350px 350px, 250px 250px;
        background-position: 0 0, 40px 60px, 130px 270px;
        background-attachment: fixed;
    }
    
    /* Custom Title */
    h1 {
        font-family: 'Segoe UI', Roboto, Helvetica, Arial, sans-serif;
        text-transform: uppercase;
        background: linear-gradient(90deg, #00E5FF, #BF55EC);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        text-shadow: 0 0 10px rgba(0, 229, 255, 0.5);
        font-weight: 800;
        letter-spacing: 2px;
    }

    /* AI Pick Badge */
    .ai-pick-badge {
        background: linear-gradient(90deg, #FF4B1F, #FF9068); 
        color: white;
        padding: 4px 12px;
        border-radius: 20px;
        font-weight: bold;
        font-size: 0.9em;
        box-shadow: 0 0 10px rgba(255, 75, 31, 0.6);
        margin-right: 10px;
        display: inline-block;
        border: 1px solid rgba(255, 255, 255, 0.3);
    }
    
    /* Buttons */
    .stButton > button {
        background-color: transparent !important;
        border: 2px solid #00E5FF !important;
        color: #00E5FF !important;
        border-radius: 5px;
        font-weight: bold;
        transition: all 0.3s ease;
    }
    .stButton > button:hover {
        background-color: #00E5FF !important;
        color: #000 !important;
        box-shadow: 0 0 15px #00E5FF;
    }
    
    /* Sidebar */
    section[data-testid="stSidebar"] {
        background-color: rgba(14, 17, 23, 0.95) !important;
        border-right: 1px solid #00E5FF;
    }
    
    /* News Item Container Style (Optional readability improvement) */
    div[data-testid="stVerticalBlock"] > div > div {
        /* Ensuring text is readable on black */
        color: #E0E0E0;
    }
    
    </style>
    '''
    st.markdown(page_bg_css, unsafe_allow_html=True)

def is_important(title):
    """Checks if the title contains any important keywords."""
    for keyword in IMPORTANT_KEYWORDS:
        if keyword in title:
            return True
    return False

def get_news(query):
    """Fetches news from Google News RSS for a given query."""
    encoded_query = urllib.parse.quote(query)
    rss_url = f"https://news.google.com/rss/search?q={encoded_query}&hl=ja&gl=JP&ceid=JP:ja"
    feed = feedparser.parse(rss_url)
    news_list = []
    for entry in feed.entries:
        # Parse date
        if hasattr(entry, 'published_parsed') and entry.published_parsed:
            dt = datetime.fromtimestamp(time.mktime(entry.published_parsed))
        else:
            dt = datetime.now()

        # AI Pick Logic
        ai_pick = is_important(entry.title)

        news_list.append({
            "Title": entry.title,
            "Link": entry.link,
            "Published_Date_Obj": dt,
            "Published_Date_Str": dt.strftime("%Y年%m月%d日 %H:%M"),
            "Source": entry.source.title if hasattr(entry, 'source') else "Google News",
            "Keyword": query,
            "Is_AI_Pick": ai_pick
        })
    return news_list

def load_saved_news():
    """Loads saved news from CSV."""
    if os.path.exists(CLIPPED_NEWS_FILE):
        return pd.read_csv(CLIPPED_NEWS_FILE)
    else:
        # Schema updated to include AI Pick status
        return pd.DataFrame(columns=["Title", "Link", "Published_Date", "Keyword", "Saved_Date", "Is_AI_Pick"])

def save_to_csv(news_item):
    """Saves a single news item to CSV, avoiding duplicates."""
    df = load_saved_news()
    
    # Check for duplicates based on Link
    if not df.empty and news_item["Link"] in df["Link"].values:
        return False # Already saved

    # Prepare save data
    save_data = {
        "Title": news_item["Title"],
        "Link": news_item["Link"],
        "Published_Date": news_item["Published_Date_Str"],
        "Keyword": news_item["Keyword"],
        "Saved_Date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "Is_AI_Pick": news_item["Is_AI_Pick"]
    }

    new_row = pd.DataFrame([save_data])
    
    # Append to file
    if not os.path.exists(CLIPPED_NEWS_FILE):
        new_row.to_csv(CLIPPED_NEWS_FILE, index=False, encoding='utf-8-sig')
    else:
        new_row.to_csv(CLIPPED_NEWS_FILE, mode='a', header=False, index=False, encoding='utf-8-sig')
    
    return True

def display_news_list(news_list):
    """Helper to display a list of news dictionaries."""
    if not news_list:
        st.warning("No news found.")
        return

    # De-duplicate listing in UI
    seen_links = set()
    unique_news = []
    for item in news_list:
        if item['Link'] not in seen_links:
            unique_news.append(item)
            seen_links.add(item['Link'])

    # Sort Priority: 1. Is_AI_Pick (True first), 2. Date (Newest first)
    unique_news.sort(key=lambda x: (x['Is_AI_Pick'], x['Published_Date_Obj']), reverse=True)
            
    st.write(f"Found {len(unique_news)} articles.")

    for i, item in enumerate(unique_news):
        with st.container():
            col1, col2 = st.columns([0.8, 0.2])
            with col1:
                title_display = item['Title']
                if item['Is_AI_Pick']:
                    # Use custom HTML badge
                    st.markdown(f'<span class="ai-pick-badge">🔥 AI Pick</span> <span style="font-weight:bold; font-size:1.2em;">{title_display}</span>', unsafe_allow_html=True)
                else:
                    st.subheader(title_display)

                st.write(f"**Source:** {item['Source']} | **Date:** {item['Published_Date_Str']}")
                st.markdown(f"[Read Article]({item['Link']})", unsafe_allow_html=True)
                st.caption(f"Keyword: {item['Keyword']}")
            with col2:
                save_key = f"save_{i}_{item['Link']}"
                if st.button("Clip 📌", key=save_key):
                    success = save_to_csv(item)
                    if success:
                        st.toast(f"Saved: {item['Title']}", icon="✅")
                    else:
                        st.toast("Already saved!", icon="ℹ️")
            st.divider()

# --- Main App ---

def main():
    # Inject CSS
    set_css_background()

    st.title("My Nexus Intelligence") 

    # Sidebar
    st.sidebar.title("Navigation")
    app_mode = st.sidebar.radio("Go to", [
        "A: 総合商社ヘルスケア",
        "B: 三井物産ヘルスケア",
        "C: DTx / デジタルヘルス",
        "Saved Articles"
    ])

    if app_mode == "A: 総合商社ヘルスケア":
        st.header("A: 総合商社ヘルスケア")
        st.caption("Searching for: " + ", ".join([k.split()[0] for k in GROUP_A_KEYWORDS]))
        
        all_news = []
        with st.spinner("Fetching Group A news..."):
            for keyword in GROUP_A_KEYWORDS:
                all_news.extend(get_news(keyword))
        
        display_news_list(all_news)

    elif app_mode == "B: 三井物産ヘルスケア":
        st.header("B: 三井物産ヘルスケア")
        
        filter_option = st.selectbox("Filter:", ["All"] + GROUP_B_KEYWORDS)
        target_keywords = GROUP_B_KEYWORDS if filter_option == "All" else [filter_option]
        
        all_news = []
        with st.spinner(f"Fetching news for {filter_option}..."):
            for keyword in target_keywords:
                all_news.extend(get_news(keyword))
                
        display_news_list(all_news)

    elif app_mode == "C: DTx / デジタルヘルス":
        st.header("C: DTx / デジタルヘルス")
        st.caption("Searching for: " + ", ".join(GROUP_C_KEYWORDS))
        
        all_news = []
        with st.spinner("Fetching Group C news..."):
            for keyword in GROUP_C_KEYWORDS:
                all_news.extend(get_news(keyword))
        
        display_news_list(all_news)

    elif app_mode == "Saved Articles":
        st.header("Saved Articles (Clipped)")
        df = load_saved_news()
        if df.empty:
            st.info("No saved articles yet.")
        else:
            st.dataframe(df)
            
            csv = df.to_csv(index=False).encode('utf-8-sig')
            st.download_button(
                "Download CSV",
                csv,
                "my_clipped_news.csv",
                "text/csv",
                key='download-csv'
            )

if __name__ == "__main__":
    main()
