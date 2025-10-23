import streamlit as st
import pandas as pd
import numpy as np
import pydeck as pdk
import os
import time
import altair as alt

from lib import db, data_gen, analytics

# Configure the Streamlit page
st.set_page_config(
    page_title="Medical Professionals GIS Dashboard", 
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for better UI
st.markdown("""
<style>
    .main-header {color:#1E88E5; font-size:45px !important; font-weight:600}
    .sub-header {color:#0D47A1; font-size:30px !important}
    .block-container {padding-top: 1rem; padding-bottom: 1rem}
    .stMetricValue {font-size:24px !important}
</style>
""", unsafe_allow_html=True)

# Sidebar controls
with st.sidebar:
    st.image("https://cdn-icons-png.flaticon.com/512/4350/4350901.png", width=100)
    st.title("Medical GIS Dashboard")
    
    # Database connection info
    MONGO_URI = os.environ.get('MONGO_URI', 'mongodb://localhost:27017')
    DB_NAME = os.environ.get('MONGO_DB', 'medical_gis')
    col_count = db.count_docs()
    
    st.markdown("### Database Connection")
    st.markdown(f"**MongoDB**: `{MONGO_URI}`")
    st.markdown(f"**Database**: `{DB_NAME}`")
    st.markdown(f"**Documents**: `{col_count}`")
    
    st.divider()
    
    # Data Generation Controls
    st.markdown("### Data Management")
    seed_size = st.number_input('Seed size', min_value=100, max_value=5000, value=1000, step=100)
    
    region_options = {
        'New York City': (-74.25909, 40.477399, -73.700181, 40.917577),
        'San Francisco': (-122.5149, 37.7081, -122.3570, 37.8324),
        'Los Angeles': (-118.6682, 33.7037, -118.1553, 34.3373),
        'Chicago': (-87.9402, 41.6445, -87.5241, 42.0229),
        'Miami': (-80.3181, 25.6270, -80.1173, 25.8557)
    }
    
    region = st.selectbox('Region (bbox)', list(region_options.keys()))
    bbox = region_options[region]
    
    col1, col2 = st.columns(2)
    
    with col1:
        if st.button('🗂️ Ensure Indexes'):
            db.ensure_indexes()
            st.success('✅ Indexes created!')
    
    with col2:
        if st.button('🗑️ Drop Collection', type="secondary"):
            coll = db.get_collection()
            coll.drop()
            st.warning('⚠️ Collection dropped')
            st.rerun()
    
    if st.button('🔄 Generate & Seed Data', type="primary"):
        progress_bar = st.progress(0)
        status_text = st.empty()
        
        # Generate in batches for better UX
        batch_size = 200
        num_batches = int(seed_size / batch_size)
        inserted_total = 0
        
        for i in range(num_batches):
            status_text.text(f"Generating batch {i+1}/{num_batches}...")
            docs = data_gen.generate_bulk(batch_size, bbox=bbox)
            inserted = db.insert_many(docs)
            inserted_total += inserted
            progress_bar.progress((i+1)/num_batches)
            time.sleep(0.1)  # Small delay for UI effect
            
        status_text.text(f"✅ Inserted {inserted_total} documents")
        time.sleep(1)
        st.rerun()
    
    st.divider()
    st.info("👨‍💻 Application by Copilot", icon="ℹ️")

# Main content
st.markdown('<p class="main-header">Medical Professionals GIS Analytics</p>', unsafe_allow_html=True)
st.markdown("""
This dashboard demonstrates MongoDB's geospatial capabilities by analyzing the distribution of medical 
professionals. Use the sidebar to generate data and explore the analytics below.
""")

tab1, tab2, tab3, tab4 = st.tabs(["📍 Geospatial Search", "📊 Analytics", "🔍 Clustering", "🏥 Hospital Coverage"])

# Tab 1: Geospatial Search
with tab1:
    st.markdown('<p class="sub-header">Proximity Search</p>', unsafe_allow_html=True)
    st.markdown("Find medical professionals near a specific location using MongoDB's `$near` geospatial operator.")
    
    # Controls
    col1, col2, col3 = st.columns([1, 1, 1])
    with col1:
        center_lon = float(st.number_input('Center longitude', value=-73.9857, format="%.4f"))
    with col2:
        center_lat = float(st.number_input('Center latitude', value=40.7484, format="%.4f"))
    with col3:
        radius_km = st.slider('Search radius (km)', min_value=0.5, max_value=10.0, value=2.0, step=0.5)
        radius_m = int(radius_km * 1000)
    
    limit = st.slider('Max results', min_value=10, max_value=1000, value=200)
    
    search_col1, search_col2 = st.columns([1, 3])
    with search_col1:
        if st.button('🔍 Find Nearby', type="primary", use_container_width=True):
            with st.spinner('Querying MongoDB...'):
                docs = db.find_nearby(center_lon, center_lat, max_distance_meters=radius_m, limit=limit)
                st.session_state['last_query'] = docs
                st.session_state['search_center'] = (center_lon, center_lat)
                st.session_state['search_radius'] = radius_m
            
            if docs:
                st.success(f'✅ Found {len(docs)} professionals within {radius_km}km')
            else:
                st.warning('No results found. Try increasing the radius or generate more data.')
    
    with search_col2:
        # Specialty filter if results exist
        if 'last_query' in st.session_state and st.session_state['last_query']:
            all_docs = st.session_state['last_query']
            specialties = sorted(list(set(doc.get('specialty', 'Unknown') for doc in all_docs)))
            selected_specialty = st.multiselect('Filter by specialty', options=['All'] + specialties, default='All')
            
            if 'All' not in selected_specialty and selected_specialty:
                filtered_docs = [doc for doc in all_docs if doc.get('specialty') in selected_specialty]
            else:
                filtered_docs = all_docs
            
            st.session_state['filtered_docs'] = filtered_docs
        else:
            st.info("Run a search to see results")
            filtered_docs = []
            st.session_state['filtered_docs'] = filtered_docs
    
    # Display results
    if 'filtered_docs' in st.session_state and st.session_state['filtered_docs']:
        data = st.session_state['filtered_docs']
        df = pd.DataFrame(data)
        
        # Extract coordinates for map
        df['lon'] = df['location'].apply(lambda x: x['coordinates'][0])
        df['lat'] = df['location'].apply(lambda x: x['coordinates'][1])
        
        # Calculate distance from center for each point
        if 'search_center' in st.session_state:
            center_lon, center_lat = st.session_state['search_center']
            
            # Map visualization with PyDeck
            view_state = pdk.ViewState(
                longitude=center_lon,
                latitude=center_lat,
                zoom=13,
                pitch=50
            )
            
            # Create the search radius circle layer
            radius_layer = pdk.Layer(
                "ScatterplotLayer",
                data=[{"position": [center_lon, center_lat]}],
                get_position="position",
                get_radius=st.session_state['search_radius'],
                get_fill_color=[0, 0, 255, 20],
                pickable=True
            )
            
            # Create points for medical professionals
            point_layer = pdk.Layer(
                "ScatterplotLayer",
                data=df,
                get_position=["lon", "lat"],
                get_radius=50,
                get_fill_color=[255, 0, 0, 140],
                pickable=True
            )
            
            st.pydeck_chart(pdk.Deck(
                map_style="mapbox://styles/mapbox/light-v9",
                initial_view_state=view_state,
                layers=[radius_layer, point_layer],
                tooltip={"text": "{name}\n{specialty}\nRating: {rating}"}
            ))
        else:
            st.map(df)
        
        # Data table with results
        st.markdown("### Search Results")
        display_df = df[['professional_id', 'name', 'specialty', 'rating', 'experience_years', 'consultations']].head(50)
        st.dataframe(display_df, use_container_width=True)
    
# Tab 2: Analytics
with tab2:
    st.markdown('<p class="sub-header">Professional Distribution Analytics</p>', unsafe_allow_html=True)
    
    # Create a 2x2 grid for metrics and charts
    metric_col1, metric_col2, metric_col3, metric_col4 = st.columns(4)
    
    # Get analytics data
    coll = db.get_collection()
    total = coll.count_documents({})
    
    # Calculate metrics
    with metric_col1:
        st.metric("Total Professionals", f"{total:,}")
        
    with metric_col2:
        avg_rating = list(coll.aggregate([{'$group': {'_id': None, 'avg': {'$avg': '$rating'}}}]))
        avg_rating_val = round(avg_rating[0]['avg'], 2) if avg_rating else "N/A"
        st.metric("Average Rating", avg_rating_val)
        
    with metric_col3:
        avg_exp = list(coll.aggregate([{'$group': {'_id': None, 'avg': {'$avg': '$experience_years'}}}]))
        avg_exp_val = round(avg_exp[0]['avg'], 1) if avg_exp else "N/A" 
        st.metric("Avg. Experience (years)", avg_exp_val)
        
    with metric_col4:
        total_consultations = list(coll.aggregate([{'$group': {'_id': None, 'sum': {'$sum': '$consultations'}}}]))
        total_consult_val = f"{int(total_consultations[0]['sum']):,}" if total_consultations else "N/A"
        st.metric("Total Consultations", total_consult_val)
    
    st.divider()
    
    # Charts section
    chart_col1, chart_col2 = st.columns(2)
    
    with chart_col1:
        st.markdown("### Specialty Distribution")
        specialty_aggs = db.aggregate_by_specialty()
        
        if specialty_aggs:
            sa_df = pd.DataFrame(specialty_aggs).rename(columns={'_id': 'specialty'})
            sa_df['specialty'] = sa_df['specialty'].fillna('Unknown')
            
            # Create a horizontal bar chart with Altair
            chart = alt.Chart(sa_df).mark_bar().encode(
                x=alt.X('count:Q', title='Number of Professionals'),
                y=alt.Y('specialty:N', title='Specialty', sort='-x'),
                tooltip=['specialty', 'count']
            ).properties(height=400)
            
            st.altair_chart(chart, use_container_width=True)
    
    with chart_col2:
        st.markdown("### Rating Distribution")
        
        # Create rating buckets
        pipeline = [
            {'$bucket': {
                'groupBy': '$rating', 
                'boundaries': [1, 2, 3, 4, 5, 6], 
                'default': 'Other',
                'output': {'count': {'$sum': 1}}
            }}
        ]
        
        rating_buckets = list(coll.aggregate(pipeline))
        
        if rating_buckets:
            rb_df = pd.DataFrame(rating_buckets).rename(columns={'_id': 'rating'})
            rb_df['rating'] = rb_df['rating'].apply(lambda x: f"{x}-{x+0.99}" if isinstance(x, (int, float)) else x)
            
            # Create a histogram with Altair
            chart = alt.Chart(rb_df).mark_bar().encode(
                x=alt.X('rating:O', title='Rating Range'),
                y=alt.Y('count:Q', title='Number of Professionals'),
                color=alt.Color('rating:N', scale=alt.Scale(scheme='blues')),
                tooltip=['rating', 'count']
            ).properties(height=400)
            
            st.altair_chart(chart, use_container_width=True)
    
    chart_col3, chart_col4 = st.columns(2)
    
    with chart_col3:
        st.markdown("### Experience Years")
        
        # Create experience buckets
        pipeline = [
            {'$bucket': {
                'groupBy': '$experience_years', 
                'boundaries': [0, 5, 10, 15, 20, 25, 30, 35, 40], 
                'default': '40+',
                'output': {'count': {'$sum': 1}, 'avg_rating': {'$avg': '$rating'}}
            }}
        ]
        
        exp_buckets = list(coll.aggregate(pipeline))
        
        if exp_buckets:
            exp_df = pd.DataFrame(exp_buckets).rename(columns={'_id': 'experience'})
            exp_df['experience'] = exp_df['experience'].apply(
                lambda x: f"{x}-{x+4}" if isinstance(x, (int, float)) else x
            )
            exp_df['avg_rating'] = exp_df['avg_rating'].round(2)
            
            # Create a dual axis chart with Altair
            bar = alt.Chart(exp_df).mark_bar().encode(
                x=alt.X('experience:O', title='Years of Experience'),
                y=alt.Y('count:Q', title='Number of Professionals'),
                tooltip=['experience', 'count', 'avg_rating']
            )
            
            line = alt.Chart(exp_df).mark_line(color='red').encode(
                x=alt.X('experience:O'),
                y=alt.Y('avg_rating:Q', title='Average Rating', scale=alt.Scale(domain=[3.5, 5])),
                tooltip=['experience', 'avg_rating']
            )
            
            st.altair_chart(alt.layer(bar, line).resolve_scale(y='independent'), use_container_width=True)
            
    with chart_col4:
        st.markdown("### Consultations vs Experience")
        
        # Sample documents for scatter plot
        sample_docs = list(coll.aggregate([{'$sample': {'size': 500}}]))
        
        if sample_docs:
            sample_df = pd.DataFrame(sample_docs)
            
            scatter = alt.Chart(sample_df).mark_circle().encode(
                x=alt.X('experience_years:Q', title='Experience (Years)'),
                y=alt.Y('consultations:Q', title='Consultations'),
                color=alt.Color('rating:Q', scale=alt.Scale(scheme='viridis')),
                tooltip=['name', 'specialty', 'experience_years', 'consultations', 'rating']
            ).properties(height=400)
            
            st.altair_chart(scatter, use_container_width=True)

# Tab 3: Clustering
with tab3:
    st.markdown('<p class="sub-header">Geospatial Clustering Analysis</p>', unsafe_allow_html=True)
    st.markdown("Analyze the distribution of medical professionals using K-means clustering and MongoDB geospatial aggregations.")
    
    cluster_col1, cluster_col2 = st.columns([1, 3])
    
    with cluster_col1:
        k = st.slider('Number of clusters (K)', min_value=2, max_value=20, value=8)
        sample_size = st.slider('Sample size', min_value=200, max_value=2000, value=1000, step=100)
        run_clustering = st.button('🧩 Run Clustering Analysis', type="primary")
    
    with cluster_col2:
        if run_clustering or 'cluster_results' in st.session_state:
            with st.spinner('Computing clusters...'):
                # Fetch sample data for clustering
                sample_docs = list(coll.aggregate([{'$sample': {'size': sample_size}}]))
                
                if sample_docs:
                    # Run clustering
                    cl = analytics.kmeans_clusters(sample_docs, k=k)
                    st.session_state['cluster_results'] = cl
                    st.session_state['cluster_docs'] = sample_docs
                    
                    # Create dataframe with cluster assignments
                    docs_df = pd.DataFrame(sample_docs)
                    docs_df['lon'] = docs_df['location'].apply(lambda x: x['coordinates'][0])
                    docs_df['lat'] = docs_df['location'].apply(lambda x: x['coordinates'][1])
                    docs_df['cluster'] = cl['labels']
                    
                    # Get cluster centers
                    centers = pd.DataFrame(cl['centers'], columns=['lon', 'lat'])
                    centers['is_center'] = True
                    
                    # Create summary
                    summary = analytics.cluster_summary(sample_docs, cl['labels'])
                    st.session_state['cluster_summary'] = summary
                    
                    st.success(f"✅ Identified {k} clusters from {len(sample_docs)} professionals")
                else:
                    st.error("No data available for clustering. Please generate data first.")
    
    # Display clustering results
    if 'cluster_results' in st.session_state and 'cluster_docs' in st.session_state:
        docs_df = pd.DataFrame(st.session_state['cluster_docs'])
        docs_df['lon'] = docs_df['location'].apply(lambda x: x['coordinates'][0])
        docs_df['lat'] = docs_df['location'].apply(lambda x: x['coordinates'][1])
        docs_df['cluster'] = st.session_state['cluster_results']['labels']
        
        centers = pd.DataFrame(st.session_state['cluster_results']['centers'], columns=['lon', 'lat'])
        centers['cluster'] = range(len(centers))
        
        # Create map visualization
        view_state = pdk.ViewState(
            longitude=docs_df['lon'].mean(),
            latitude=docs_df['lat'].mean(),
            zoom=10,
            pitch=45
        )
        
        # Layer for points colored by cluster
        point_layer = pdk.Layer(
            "ScatterplotLayer",
            data=docs_df,
            get_position=["lon", "lat"],
            get_radius=50,
            get_fill_color=[255, "cluster * 30", 128, 180],
            pickable=True
        )
        
        # Layer for cluster centers
        center_layer = pdk.Layer(
            "ScatterplotLayer",
            data=centers,
            get_position=["lon", "lat"],
            get_radius=300,
            get_fill_color=[0, 0, 0, 100],
            get_line_color=[0, 0, 0],
            get_line_width=5,
            pickable=True,
            stroked=True
        )
        
        st.pydeck_chart(pdk.Deck(
            map_style="mapbox://styles/mapbox/light-v9",
            initial_view_state=view_state,
            layers=[point_layer, center_layer],
            tooltip={"text": "Cluster {cluster}"}
        ))
        
        # Display cluster summary
        if 'cluster_summary' in st.session_state:
            st.markdown("### Cluster Summary")
            summary_df = pd.DataFrame(st.session_state['cluster_summary'])
            
            summ_col1, summ_col2 = st.columns([2, 3])
            
            with summ_col1:
                st.dataframe(summary_df, use_container_width=True)
            
            with summ_col2:
                # Create a bar chart of cluster sizes
                cluster_chart = alt.Chart(summary_df).mark_bar().encode(
                    x=alt.X('cluster:N', title='Cluster ID'),
                    y=alt.Y('count:Q', title='Number of Professionals'),
                    color=alt.Color('avg_rating:Q', scale=alt.Scale(scheme='viridis')),
                    tooltip=['cluster', 'count', 'avg_rating']
                ).properties(height=300)
                
                st.altair_chart(cluster_chart, use_container_width=True)

# Tab 4: Hospital Coverage Analysis
with tab4:
    st.markdown('<p class="sub-header">Hospital Coverage Analysis</p>', unsafe_allow_html=True)
    st.markdown("""
    Analyze medical professionals' distribution around key hospitals using MongoDB geospatial queries.
    This demonstrates the power of MongoDB's `$near` operator for proximity analysis.
    """)
    
    # Run hospital coverage analysis
    if st.button('🏥 Analyze Hospital Coverage', type="primary"):
        with st.spinner('Running spatial analysis...'):
            coverage_radius = 2.0  # km
            coverage = db.spatial_join_with_hospitals(coverage_radius)
            st.session_state['hospital_coverage'] = coverage
            
            # Create points for hospitals
            hospitals = []
            for h in coverage:
                hospitals.append({
                    'name': h['hospital'],
                    'lon': h['location'][0],
                    'lat': h['location'][1],
                    'count': h['professional_count']
                })
            
            hospital_df = pd.DataFrame(hospitals)
            st.session_state['hospitals'] = hospital_df
            
            st.success(f"✅ Analyzed coverage for {len(hospital_df)} hospitals")
    
    # Display hospital coverage results
    if 'hospital_coverage' in st.session_state and 'hospitals' in st.session_state:
        coverage = st.session_state['hospital_coverage']
        hospital_df = st.session_state['hospitals']
        
        # Create map visualization
        view_state = pdk.ViewState(
            longitude=hospital_df['lon'].mean(),
            latitude=hospital_df['lat'].mean(),
            zoom=12,
            pitch=45
        )
        
        # Create circles for hospital coverage
        hospital_layer = pdk.Layer(
            "ScatterplotLayer",
            data=hospital_df,
            get_position=["lon", "lat"],
            get_radius=2000,  # 2km in meters
            get_fill_color=[0, 64, 128, 60],
            pickable=True
        )
        
        # Create points for hospitals
        point_layer = pdk.Layer(
            "ScatterplotLayer",
            data=hospital_df,
            get_position=["lon", "lat"],
            get_radius=200,
            get_fill_color=[0, 140, 240, 240],
            get_line_color=[255, 255, 255],
            get_line_width=2,
            pickable=True,
            stroked=True
        )
        
        st.pydeck_chart(pdk.Deck(
            map_style="mapbox://styles/mapbox/light-v9",
            initial_view_state=view_state,
            layers=[hospital_layer, point_layer],
            tooltip={"text": "{name}\n{count} professionals nearby"}
        ))
        
        # Display hospital data
        st.markdown("### Hospital Coverage Summary")
        
        for i, h in enumerate(coverage):
            with st.expander(f"{h['hospital']} - {h['professional_count']} professionals"):
                st.write(f"**Location**: {h['location']}")
                st.write(f"**Coverage radius**: 2 km")
                st.write(f"**Total professionals**: {h['professional_count']}")
                st.write("**Specialties covered**:")
                st.write(', '.join(h['specialties']))

# Create the __init__.py file in the lib folder to make it a proper package
def main():
    st.markdown("App is running!")


if __name__ == "__main__":
    main()
