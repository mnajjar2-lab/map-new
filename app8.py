import streamlit as st
import folium
import requests
import pandas as pd
import numpy as np
from streamlit_folium import st_folium
from folium.plugins import MarkerCluster, HeatMap

# Settings
SETTINGS = {
    "MAIN_COLOR": "#023F02",
    "BG_COLOR": "#FFFFFF",
    "MAP_TILES": "CartoDB Positron",
    "DASHBOARD_TITLE": "🌲Portland Heritage Trees محمد النجار "
}

# Load data
@st.cache_data(ttl= 60*60)
def get_clean_data():
    url = "https://www.portlandmaps.com/arcgis/rest/services/Public/Parks_Misc/MapServer/21/query"
    params = {'where': '1=1', 'outFields': '*', 'f': 'geojson'}
    try:
        # محاولة جلب البيانات مع مهلة زمنية 5 ثواني
        response = requests.get(url, params=params, timeout=5).json()
        rows = []
        for f in response['features']:
            props = f['properties']
            props['lat'] = f['geometry']['coordinates'][1]
            props['lon'] = f['geometry']['coordinates'][0]
            rows.append(props)
        return pd.DataFrame(rows)
    except Exception as e:
        # خطة بديلة: إذا فشل النت، نولد بيانات وهمية لكي لا يتوقف البرنامج
        st.warning("⚠️ تعذر الاتصال بالمصدر، تم تشغيل وضع البيانات الافتراضية.")
        fake_data = pd.DataFrame({
            'COMMON': np.random.choice(['Douglas-fir', 'Oak', 'Maple', 'Cedar'], 100),
            'HEIGHT': np.random.randint(20, 150, 100),
            'DIAMETER': np.random.randint(10, 80, 100),
            'lat': np.random.uniform(45.50, 45.55, 100),
            'lon': np.random.uniform(-122.70, -122.65, 100)
        })
        return fake_data

df = get_clean_data()

# الكود التالي يبقى كما هو تماماً ليعمل على البيانات سواء كانت حقيقية أو وهمية
if not df.empty:
    st.title(SETTINGS["DASHBOARD_TITLE"])
    
    # === SIDEBAR FILTERS ===
    st.sidebar.header("🔍 Filters")
    
    all_species = sorted(df['COMMON'].dropna().unique())
    choice = st.sidebar.selectbox("Tree Species:", ["All"] + all_species)
    
    min_height, max_height = int(df['HEIGHT'].min()), int(df['HEIGHT'].max())
    height_range = st.sidebar.slider("Height Range (feet):", min_height, max_height, (min_height, max_height))
    
    min_diameter, max_diameter = int(df['DIAMETER'].min()), int(df['DIAMETER'].max())
    diameter_range = st.sidebar.slider("Diameter Range (inches):", min_diameter, max_diameter, (min_diameter, max_diameter))
    
    st.sidebar.markdown("---")
    st.sidebar.header("🗺️ Map Style")
    map_type = st.sidebar.radio("Visualization Type:", ["Markers", "Marker Cluster", "HeatMap"])
    
    # === APPLY FILTERS ===
    df_filtered = df.copy()
    if choice != "All":
        df_filtered = df_filtered[df_filtered['COMMON'] == choice]
    df_filtered = df_filtered[(df_filtered['HEIGHT'] >= height_range[0]) & (df_filtered['HEIGHT'] <= height_range[1])]
    df_filtered = df_filtered[(df_filtered['DIAMETER'] >= diameter_range[0]) & (df_filtered['DIAMETER'] <= diameter_range[1])]
    
    # === LAYOUT ===
    col_map, col_stats = st.columns([3, 1])
    
    with col_map:
        st.subheader(f"Map View - {len(df_filtered)} Trees")
        m = folium.Map(location=[45.523, -122.676], zoom_start=12, tiles=SETTINGS["MAP_TILES"])
        
        if map_type == "HeatMap":
            locations = df_filtered[['lat', 'lon']].values.tolist()
            HeatMap(locations, radius=15, blur=10).add_to(m)
        elif map_type == "Marker Cluster":
            cluster = MarkerCluster().add_to(m)
            for _, row in df_filtered.iterrows():
                folium.CircleMarker([row['lat'], row['lon']], radius=8, color=SETTINGS["MAIN_COLOR"], fill=True).add_to(cluster)
        else:
            for _, row in df_filtered.iterrows():
                folium.CircleMarker([row['lat'], row['lon']], radius=8, color=SETTINGS["MAIN_COLOR"], fill=True).add_to(m)
        
        st_folium(m, width=700, height=500, returned_objects=[])
    
    with col_stats:
        st.subheader("📊 Statistics")
        st.metric("Total Trees", len(df_filtered))
        st.metric("Avg Height", f"{df_filtered['HEIGHT'].mean():.1f} ft")
        st.dataframe(df_filtered[['COMMON', 'HEIGHT', 'DIAMETER']].head(10))

else:
    st.error("❌ Could not load data.")