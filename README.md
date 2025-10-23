# Medical Professionals GIS Analytics Dashboard

An extensive Streamlit application demonstrating MongoDB's geospatial capabilities through the analysis of medical professionals' distribution and data. The app includes interactive maps, proximity searches, clustering, and comprehensive analytics dashboards.

![Medical GIS Dashboard](https://i.imgur.com/6HGkq7M.png)

## Features

- **MongoDB Geospatial Integration**
  - Utilizes `$near`, `$geoWithin`, and other MongoDB GIS operators
  - Creates and uses 2dsphere indexes for efficient spatial queries
  - Implements geospatial aggregation pipelines

- **Data Generation & Management**
  - Dynamically generates ~1,000 medical professionals with realistic attributes
  - Supports multiple geographic regions (NYC, SF, LA, Chicago, Miami)
  - Creates properly structured GeoJSON Point data

- **Interactive Visualizations**
  - Dynamic maps with PyDeck for 3D visualization
  - Proximity search with visual radius representation
  - Cluster visualization with color-coded points

- **Advanced Analytics**
  - K-means clustering analysis of professional distribution
  - Specialty distribution charts and statistics
  - Experience vs. rating correlation analysis
  - Hospital coverage analysis with proximity metrics

## Project Structure

```
.
├── main.py               # Streamlit application entry point
├── lib/
│   ├── __init__.py       # Package initialization
│   ├── db.py             # MongoDB connection and query helpers
│   ├── data_gen.py       # Mock data generation utilities
│   └── analytics.py      # Data analysis and clustering functions
├── README.md             # Documentation
└── requirements.txt      # Python dependencies
```

## Installation & Setup

1. **Prerequisites**
   - Python 3.7+
   - MongoDB server running locally or remotely

2. **Install Dependencies**
   ```bash
   pip install -r requirements.txt
   # OR if you have uv installed
   uv pip install -r requirements.txt
   ```

3. **Environment Configuration**
   - Set `MONGO_URI` if not using default (`mongodb://localhost:27017`)
   - Set `MONGO_DB` to change database name (default: `medical_gis`)

4. **Run the Application**
   ```bash
   streamlit run main.py
   ```

## Usage Guide

1. **Data Seeding**
   - Select a region and seed size in the sidebar
   - Click "Ensure Indexes" to create the necessary MongoDB indexes
   - Click "Generate & Seed Data" to populate your MongoDB collection

2. **Geospatial Search**
   - Enter coordinates or use the default values
   - Set the search radius and result limit
   - Click "Find Nearby" to execute MongoDB's $near query
   - Filter results by specialty using the dropdown

3. **Analytics**
   - Explore the distribution of professionals by specialty, rating, and experience
   - View correlation charts between experience and consultation volume
   - Analyze rating patterns across different experience levels

4. **Clustering**
   - Adjust the K value for K-means clustering
   - Run the clustering analysis to see professional distribution patterns
   - View cluster statistics including size and average ratings

5. **Hospital Coverage**
   - Analyze the distribution of professionals around key hospitals
   - View detailed breakdown of specialists available near each facility

## MongoDB Geospatial Features Used

- **2dsphere Indexing**: For efficient geospatial queries
- **$near Operator**: Finding professionals within a certain radius
- **GeoJSON Points**: Standard-compliant location representation
- **Geospatial Aggregation**: Grid-based clustering using MongoDB's aggregation framework
- **Spatial Joins**: Connecting professionals with nearby hospitals and facilities

## Performance Considerations

- The application includes batch processing for large data generation
- Proper indexing ensures efficient geospatial queries
- For production environments with larger datasets:
  - Implement pagination for large result sets
  - Add more specific indexes based on common query patterns
  - Consider using MongoDB Atlas for scalable cloud-based deployment

## Security Notes

For production environments:
- Implement proper MongoDB authentication
- Add input validation for all user inputs
- Consider using MongoDB Atlas with network security rules
- Implement API rate limiting for public-facing applications
