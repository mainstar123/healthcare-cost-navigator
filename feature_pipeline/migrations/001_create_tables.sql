-- Create providers table
CREATE TABLE IF NOT EXISTS providers (
    id SERIAL PRIMARY KEY,
    provider_id VARCHAR(50) UNIQUE NOT NULL,
    provider_name VARCHAR(255) NOT NULL,
    provider_city VARCHAR(100) NOT NULL,
    provider_state VARCHAR(10) NOT NULL,
    provider_zip_code VARCHAR(20) NOT NULL,
    latitude DECIMAL(10, 8),
    longitude DECIMAL(11, 8),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Create procedures table
CREATE TABLE IF NOT EXISTS procedures (
    id SERIAL PRIMARY KEY,
    provider_id VARCHAR(50) NOT NULL,
    ms_drg_code INTEGER NOT NULL,
    ms_drg_definition TEXT NOT NULL,
    total_discharges INTEGER DEFAULT 0,
    average_covered_charges DECIMAL(15, 2) DEFAULT 0.00,
    average_total_payments DECIMAL(15, 2) DEFAULT 0.00,
    average_medicare_payments DECIMAL(15, 2) DEFAULT 0.00,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(provider_id, ms_drg_code),
    FOREIGN KEY (provider_id) REFERENCES providers(provider_id) ON DELETE CASCADE
);

-- Create ratings table
CREATE TABLE IF NOT EXISTS ratings (
    id SERIAL PRIMARY KEY,
    provider_id VARCHAR(50) UNIQUE NOT NULL,
    rating DECIMAL(3, 1) CHECK (rating >= 1.0 AND rating <= 10.0),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (provider_id) REFERENCES providers(provider_id) ON DELETE CASCADE
);

-- Create indexes for better performance
CREATE INDEX IF NOT EXISTS idx_providers_zip_code ON providers(provider_zip_code);
CREATE INDEX IF NOT EXISTS idx_providers_state ON providers(provider_state);
CREATE INDEX IF NOT EXISTS idx_procedures_drg_code ON procedures(ms_drg_code);
CREATE INDEX IF NOT EXISTS idx_procedures_charges ON procedures(average_covered_charges);
CREATE INDEX IF NOT EXISTS idx_ratings_rating ON ratings(rating);

-- Create a view for combined provider and procedure data
CREATE OR REPLACE VIEW provider_procedures AS
SELECT 
    p.provider_id,
    p.provider_name,
    p.provider_city,
    p.provider_state,
    p.provider_zip_code,
    p.latitude,
    p.longitude,
    pr.ms_drg_code,
    pr.ms_drg_definition,
    pr.total_discharges,
    pr.average_covered_charges,
    pr.average_total_payments,
    pr.average_medicare_payments,
    r.rating,
    p.created_at,
    p.updated_at
FROM providers p
LEFT JOIN procedures pr ON p.provider_id = pr.provider_id
LEFT JOIN ratings r ON p.provider_id = r.provider_id;

-- Create function to calculate distance between two points
CREATE OR REPLACE FUNCTION calculate_distance(
    lat1 DECIMAL, lon1 DECIMAL, 
    lat2 DECIMAL, lon2 DECIMAL
) RETURNS DECIMAL AS $$
BEGIN
    RETURN 6371 * acos(
        cos(radians(lat1)) * cos(radians(lat2)) * 
        cos(radians(lon2) - radians(lon1)) + 
        sin(radians(lat1)) * sin(radians(lat2))
    );
END;
$$ LANGUAGE plpgsql;
