-- Création de la table weather_data
CREATE TABLE IF NOT EXISTS weather_data (
    id SERIAL PRIMARY KEY,
    extracted_at TIMESTAMP,
    processed_at TIMESTAMP,
    city VARCHAR(100) NOT NULL,
    country VARCHAR(10),
    latitude DECIMAL(10,6),
    longitude DECIMAL(10,6),
    temperature DECIMAL(5,2),
    feels_like DECIMAL(5,2),
    temp_min DECIMAL(5,2),
    temp_max DECIMAL(5,2),
    humidity INTEGER,
    pressure INTEGER,
    visibility_km DECIMAL(6,2),
    weather_main VARCHAR(50),
    weather_description VARCHAR(100),
    weather_icon VARCHAR(10),
    wind_speed_ms DECIMAL(6,2),
    wind_speed_kmh DECIMAL(6,2),
    wind_direction_deg DECIMAL(6,2),
    cloudiness_percent INTEGER,
    sunrise TIMESTAMP,
    sunset TIMESTAMP,
    temperature_category VARCHAR(20),
    wind_category VARCHAR(30),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Index pour optimiser les requêtes
CREATE INDEX IF NOT EXISTS idx_weather_city ON weather_data(city);
CREATE INDEX IF NOT EXISTS idx_weather_created_at ON weather_data(created_at);