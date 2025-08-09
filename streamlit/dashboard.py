import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from sqlalchemy import create_engine, text
from datetime import datetime, timedelta
import os
import logging
import time
from dotenv import load_dotenv

# Charger les variables d'environnement depuis le fichier .env
load_dotenv()

# Configuration de la page
st.set_page_config(
    page_title="Dashboard Météo",
    page_icon="🌤️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Configuration des logs
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class WeatherDashboard:
    def __init__(self):
        # Configuration de la base de données depuis les variables d'environnement
        self.db_host = os.getenv('DB_HOST', 'localhost')
        self.db_port = os.getenv('DB_PORT', '5432')
        self.db_name = os.getenv('DB_NAME', 'weather_db')
        self.db_user = os.getenv('DB_USER', 'postgres')
        self.db_password = os.getenv('DB_PASSWORD', 'password')
        
        # Construction de l'URL de connexion
        self.db_url = f"postgresql://{self.db_user}:{self.db_password}@{self.db_host}:{self.db_port}/{self.db_name}"
        
        try:
            self.engine = create_engine(self.db_url)
            self._test_connection()
            logger.info(f"✅ Connexion réussie à la base de données: {self.db_host}:{self.db_port}/{self.db_name}")
        except Exception as e:
            logger.error(f"❌ Erreur connexion base de données: {e}")
            st.error(f"❌ Erreur connexion base de données: {e}")
            st.error(f"Vérifiez vos variables d'environnement: DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASSWORD")
            st.stop()
    
    def _test_connection(self):
        """Test de connexion"""
        with self.engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    
    @st.cache_data(ttl=300)  # Cache 5 minutes
    def load_data(_self, hours_back=24):
        """Charge les données depuis PostgreSQL"""
        query = """
        SELECT * FROM weather_data 
        WHERE created_at >= NOW() - INTERVAL '%s hours'
        ORDER BY created_at DESC
        """ % hours_back
        
        try:
            df = pd.read_sql(query, _self.engine)
            if not df.empty:
                df['created_at'] = pd.to_datetime(df['created_at'])
                df['extracted_at'] = pd.to_datetime(df['extracted_at'])
            return df
        except Exception as e:
            logger.error(f"Erreur chargement données: {e}")
            st.error(f"Erreur chargement données: {e}")
            return pd.DataFrame()
    
    @st.cache_data(ttl=600)  # Cache 10 minutes
    def get_city_stats(_self):
        """Statistiques par ville"""
        query = """
        SELECT 
            city,
            COUNT(*) as total_records,
            ROUND(AVG(temperature), 1) as avg_temperature,
            ROUND(MIN(temperature), 1) as min_temperature,
            ROUND(MAX(temperature), 1) as max_temperature,
            ROUND(AVG(humidity), 0) as avg_humidity,
            MAX(created_at) as last_update
        FROM weather_data 
        WHERE created_at >= NOW() - INTERVAL '7 days'
        GROUP BY city
        ORDER BY city
        """
        try:
            return pd.read_sql(query, _self.engine)
        except Exception as e:
            logger.error(f"Erreur stats: {e}")
            st.error(f"Erreur stats: {e}")
            return pd.DataFrame()

def main():
    # Titre principal
    st.title("🌤️ Dashboard Météo ETL")
    st.markdown("---")
    
    # Vérification des variables d'environnement
    required_env_vars = ['DB_HOST', 'DB_PORT', 'DB_NAME', 'DB_USER', 'DB_PASSWORD']
    missing_vars = [var for var in required_env_vars if not os.getenv(var)]
    
    if missing_vars:
        st.error(f"❌ Variables d'environnement manquantes: {', '.join(missing_vars)}")
        st.info("""
        📝 **Configuration requise:**
        - DB_HOST=localhost
        - DB_PORT=5432
        - DB_NAME=weather_db
        - DB_USER=laila
        - DB_PASSWORD=laila
        """)
        st.stop()
    
    # Initialisation du dashboard
    dashboard = WeatherDashboard()
    
    # Sidebar pour les contrôles
    st.sidebar.header("📊 Contrôles")
    
    # Affichage de la configuration DB (sans mot de passe)
    st.sidebar.markdown("### 🔌 Configuration DB")
    st.sidebar.text(f"Host: {os.getenv('DB_HOST')}")
    st.sidebar.text(f"Port: {os.getenv('DB_PORT')}")
    st.sidebar.text(f"Database: {os.getenv('DB_NAME')}")
    st.sidebar.text(f"User: {os.getenv('DB_USER')}")
    
    # Sélection de la période
    time_options = {
        "Dernière heure": 1,
        "Dernières 6 heures": 6,
        "Dernières 24 heures": 24,
        "Derniers 3 jours": 72,
        "Dernière semaine": 168
    }
    
    selected_period = st.sidebar.selectbox(
        "Période d'analyse",
        options=list(time_options.keys()),
        index=2  # 24h par défaut
    )
    
    hours_back = time_options[selected_period]
    
    # Bouton de rafraîchissement
    if st.sidebar.button("🔄 Actualiser les données"):
        st.cache_data.clear()
        st.rerun()
    
    # Chargement des données
    with st.spinner("Chargement des données..."):
        df = dashboard.load_data(hours_back)
        stats_df = dashboard.get_city_stats()
    
    if df.empty:
        st.warning("⚠️ Aucune donnée trouvée pour la période sélectionnée")
        st.info("Vérifiez que votre pipeline ETL a bien inséré des données dans la table weather_data")
        st.stop()
    
    # Métriques principales
    st.header("📈 Vue d'ensemble")
    
    col1, col2, col3, col4, col5 = st.columns(5)
    
    with col1:
        st.metric(
            "Total enregistrements",
            f"{len(df):,}",
            delta=f"+{len(df)} nouveaux"
        )
    
    with col2:
        st.metric(
            "Villes suivies",
            len(df['city'].unique())
        )
    
    with col3:
        avg_temp = df['temperature'].mean()
        st.metric(
            "Température moyenne",
            f"{avg_temp:.1f}°C"
        )
    
    with col4:
        avg_humidity = df['humidity'].mean()
        st.metric(
            "Humidité moyenne",
            f"{avg_humidity:.0f}%"
        )
    
    with col5:
        last_update = df['created_at'].max()
        st.metric(
            "Dernière MAJ",
            last_update.strftime("%H:%M")
        )
    
    st.markdown("---")
    
    # Graphiques principaux
    col_left, col_right = st.columns(2)
    
    with col_left:
        st.subheader("🌡️ Températures par ville")
        
        # Graphique température
        fig_temp = px.line(
            df.sort_values('created_at'),
            x='created_at',
            y='temperature',
            color='city',
            title="Évolution des températures",
            labels={'temperature': 'Température (°C)', 'created_at': 'Heure'}
        )
        fig_temp.update_layout(height=400)
        st.plotly_chart(fig_temp, use_container_width=True)
    
    with col_right:
        st.subheader("💧 Humidité par ville")
        
        # Graphique humidité
        fig_humidity = px.bar(
            df.groupby('city')['humidity'].mean().reset_index(),
            x='city',
            y='humidity',
            title="Humidité moyenne par ville",
            labels={'humidity': 'Humidité (%)', 'city': 'Ville'}
        )
        fig_humidity.update_layout(height=400)
        st.plotly_chart(fig_humidity, use_container_width=True)
    
    # Tableau de bord détaillé
    st.header("🗺️ Données détaillées")
    
    # Sélection de ville
    selected_cities = st.multiselect(
        "Filtrer par villes",
        options=sorted(df['city'].unique()),
        default=sorted(df['city'].unique())[:5]  # 5 premières par défaut
    )
    
    if selected_cities:
        filtered_df = df[df['city'].isin(selected_cities)]
        
        # Graphique combiné
        fig_combined = make_subplots(
            rows=2, cols=2,
            subplot_titles=('Température vs Humidité', 'Vitesse du vent', 
                          'Pression atmosphérique', 'Couverture nuageuse'),
            specs=[[{"secondary_y": False}, {"secondary_y": False}],
                   [{"secondary_y": False}, {"secondary_y": False}]]
        )
        
        # Scatter température vs humidité
        for city in selected_cities:
            city_data = filtered_df[filtered_df['city'] == city]
            if not city_data.empty:
                fig_combined.add_trace(
                    go.Scatter(
                        x=city_data['temperature'],
                        y=city_data['humidity'],
                        mode='markers',
                        name=city,
                        text=city_data['weather_description'] if 'weather_description' in city_data.columns else city,
                        hovertemplate="<b>%{text}</b><br>Temp: %{x}°C<br>Humidité: %{y}%"
                    ),
                    row=1, col=1
                )
        
        # Vitesse du vent
        if 'wind_speed_kmh' in filtered_df.columns:
            wind_avg = filtered_df.groupby('city')['wind_speed_kmh'].mean().reset_index()
            fig_combined.add_trace(
                go.Bar(
                    x=wind_avg['city'],
                    y=wind_avg['wind_speed_kmh'],
                    name="Vent (km/h)",
                    showlegend=False
                ),
                row=1, col=2
            )
        
        # Pression
        if 'pressure' in filtered_df.columns:
            pressure_avg = filtered_df.groupby('city')['pressure'].mean().reset_index()
            fig_combined.add_trace(
                go.Bar(
                    x=pressure_avg['city'],
                    y=pressure_avg['pressure'],
                    name="Pression (hPa)",
                    showlegend=False
                ),
                row=2, col=1
            )
        
        # Couverture nuageuse
        if 'cloudiness_percent' in filtered_df.columns:
            clouds_avg = filtered_df.groupby('city')['cloudiness_percent'].mean().reset_index()
            fig_combined.add_trace(
                go.Bar(
                    x=clouds_avg['city'],
                    y=clouds_avg['cloudiness_percent'],
                    name="Nuages (%)",
                    showlegend=False
                ),
                row=2, col=2
            )
        
        fig_combined.update_layout(height=600, showlegend=True)
        st.plotly_chart(fig_combined, use_container_width=True)
        
        # Tableau des données récentes
        st.subheader("📋 Données récentes")
        
        # Colonnes à afficher (vérification de l'existence)
        base_cols = ['city', 'temperature', 'humidity', 'created_at']
        optional_cols = ['feels_like', 'weather_description', 'wind_speed_kmh']
        
        display_cols = base_cols + [col for col in optional_cols if col in filtered_df.columns]
        
        recent_data = filtered_df[display_cols].head(20).copy()
        recent_data['created_at'] = recent_data['created_at'].dt.strftime('%H:%M:%S')
        
        column_config = {
            "temperature": st.column_config.NumberColumn("Temp (°C)", format="%.1f"),
            "humidity": st.column_config.NumberColumn("Humidité (%)", format="%d"),
            "created_at": "Heure"
        }
        
        if 'feels_like' in recent_data.columns:
            column_config["feels_like"] = st.column_config.NumberColumn("Ressenti (°C)", format="%.1f")
        if 'wind_speed_kmh' in recent_data.columns:
            column_config["wind_speed_kmh"] = st.column_config.NumberColumn("Vent (km/h)", format="%.1f")
        
        st.dataframe(
            recent_data,
            column_config=column_config,
            use_container_width=True
        )
    
    # Statistiques globales
    st.header("📊 Statistiques globales")
    
    if not stats_df.empty:
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("🏙️ Statistiques par ville")
            st.dataframe(
                stats_df,
                column_config={
                    "avg_temperature": st.column_config.NumberColumn("Temp moy (°C)", format="%.1f"),
                    "min_temperature": st.column_config.NumberColumn("Temp min (°C)", format="%.1f"),
                    "max_temperature": st.column_config.NumberColumn("Temp max (°C)", format="%.1f"),
                    "avg_humidity": st.column_config.NumberColumn("Humidité moy (%)", format="%.0f"),
                    "total_records": "Nb records"
                },
                use_container_width=True
            )
        
        with col2:
            st.subheader("🌡️ Distribution des températures")
            
            # Histogramme des températures
            fig_hist = px.histogram(
                df,
                x='temperature',
                nbins=20,
                title="Distribution des températures",
                labels={'temperature': 'Température (°C)', 'count': 'Fréquence'}
            )
            st.plotly_chart(fig_hist, use_container_width=True)
    
    # Carte météo (si les colonnes latitude/longitude existent)
    if 'latitude' in df.columns and 'longitude' in df.columns:
        st.header("🗺️ Carte météo")
        
        # Données pour la carte (dernière mesure par ville)
        latest_by_city = df.sort_values('created_at').groupby('city').tail(1)
        
        fig_map = px.scatter_mapbox(
            latest_by_city,
            lat='latitude',
            lon='longitude',
            size='temperature',
            color='temperature',
            hover_name='city',
            hover_data={
                'temperature': ':.1f',
                'humidity': True,
                'weather_description': True if 'weather_description' in latest_by_city.columns else False,
                'wind_speed_kmh': ':.1f' if 'wind_speed_kmh' in latest_by_city.columns else False
            },
            color_continuous_scale='RdYlBu_r',
            size_max=15,
            zoom=5,
            center={"lat": 46.5, "lon": 2.0},  # Centre de la France
            mapbox_style="open-street-map",
            title="Températures actuelles par ville"
        )
        
        fig_map.update_layout(height=500)
        st.plotly_chart(fig_map, use_container_width=True)
    
    # Section de monitoring ETL
    st.header("⚙️ Monitoring ETL")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        # Fréquence des extractions
        if not df.empty:
            extractions_by_hour = df.groupby(df['created_at'].dt.floor('H')).size().reset_index()
            extractions_by_hour.columns = ['heure', 'nb_extractions']
            
            fig_freq = px.bar(
                extractions_by_hour,
                x='heure',
                y='nb_extractions',
                title="Extractions par heure"
            )
            st.plotly_chart(fig_freq, use_container_width=True)
    
    with col2:
        # Statut des villes
        st.subheader("Statut par ville")
        city_status = df.groupby('city').agg({
            'created_at': 'max',
            'id': 'count' if 'id' in df.columns else 'size'
        }).reset_index()
        city_status.columns = ['Ville', 'Dernière MAJ', 'Nb records']
        city_status['Status'] = city_status['Dernière MAJ'].apply(
            lambda x: "🟢 Actif" if (datetime.now() - x.tz_localize(None) if x.tzinfo else datetime.now() - x).seconds < 7200 
            else "🟡 Ancien"
        )
        st.dataframe(city_status, use_container_width=True)
    
    with col3:
        # Métriques de qualité
        st.subheader("Qualité des données")
        
        quality_metrics = {
            "Complétude": f"{(1 - df.isnull().sum().sum() / (len(df) * len(df.columns))) * 100:.1f}%",
            "Doublons": f"{df.duplicated().sum()} ({(df.duplicated().sum()/len(df)*100):.1f}%)",
            "Valeurs aberrantes": f"{len(df[(df['temperature'] < -50) | (df['temperature'] > 60)])}",
            "Dernière extraction": df['extracted_at'].max().strftime('%H:%M:%S') if 'extracted_at' in df.columns and not df.empty else "N/A"
        }
        
        for metric, value in quality_metrics.items():
            st.metric(metric, value)

# Interface utilisateur
def run_dashboard():
    # Menu latéral
    st.sidebar.markdown("## 🎛️ Configuration")
    
    # Auto-refresh
    auto_refresh = st.sidebar.checkbox("🔄 Actualisation automatique (30s)")
    
    if auto_refresh:
        time.sleep(30)
        st.rerun()
    
    # Section de contrôle ETL
    st.sidebar.markdown("---")
    st.sidebar.markdown("## ⚙️ Contrôle ETL")
    
    if st.sidebar.button("🚀 Déclencher ETL manuel"):
        with st.spinner("Exécution ETL en cours..."):
            # Ici vous pourriez appeler votre pipeline ETL
            # run_etl_pipeline()
            st.success("ETL déclenché ! (simulation)")
            time.sleep(2)
            st.rerun()
    
    # Export des données
    st.sidebar.markdown("---")
    st.sidebar.markdown("## 📥 Export")
    
    if st.sidebar.button("📊 Préparer CSV"):
        try:
            dashboard = WeatherDashboard()
            csv_data = dashboard.load_data(24).to_csv(index=False)
            st.sidebar.download_button(
                label="⬇️ Télécharger CSV",
                data=csv_data,
                file_name=f"weather_data_{datetime.now().strftime('%Y%m%d_%H%M')}.csv",
                mime="text/csv"
            )
        except Exception as e:
            st.sidebar.error(f"Erreur export: {e}")
    
    # Alertes et notifications
    st.sidebar.markdown("---")
    st.sidebar.markdown("## 🚨 Alertes")
    
    # Seuils d'alerte
    temp_threshold = st.sidebar.slider("Seuil température (°C)", -10, 40, 30)
    wind_threshold = st.sidebar.slider("Seuil vent (km/h)", 0, 100, 50)
    
    # Vérification des alertes
    try:
        dashboard = WeatherDashboard()
        df_current = dashboard.load_data(1)  # Dernière heure
        if not df_current.empty:
            alerts = []
            
            # Alertes température
            hot_cities = df_current[df_current['temperature'] > temp_threshold]['city'].unique()
            if len(hot_cities) > 0:
                alerts.append(f"🌡️ Température élevée: {', '.join(hot_cities)}")
            
            # Alertes vent (si la colonne existe)
            if 'wind_speed_kmh' in df_current.columns:
                windy_cities = df_current[df_current['wind_speed_kmh'] > wind_threshold]['city'].unique()
                if len(windy_cities) > 0:
                    alerts.append(f"💨 Vent fort: {', '.join(windy_cities)}")
            
            if alerts:
                for alert in alerts:
                    st.sidebar.warning(alert)
            else:
                st.sidebar.success("✅ Aucune alerte")
    except Exception as e:
        st.sidebar.error(f"Erreur alertes: {e}")
    
    # Footer
    st.markdown("---")
    st.markdown(
        """
        <div style='text-align: center; color: gray;'>
        🌤️ Dashboard Météo ETL - Mis à jour automatiquement<br>
        Données fournies par OpenWeatherMap API
        </div>
        """, 
        unsafe_allow_html=True
    )

if __name__ == "__main__":
    main()
    run_dashboard()