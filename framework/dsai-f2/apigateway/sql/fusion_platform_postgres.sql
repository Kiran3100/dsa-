-- ===============================
-- PostgreSQL Fusion Platform Script
-- ===============================

-- Drop existing tables and types
DROP TABLE IF EXISTS service_enablement CASCADE;
DROP TABLE IF EXISTS data_models CASCADE;
DROP TABLE IF EXISTS user_roles CASCADE;
DROP TABLE IF EXISTS user_tokens CASCADE;
DROP TABLE IF EXISTS file_upload_policies CASCADE;
DROP TABLE IF EXISTS customer_onboarding_checklist CASCADE;
DROP TABLE IF EXISTS onboarding_checklist CASCADE;
DROP TABLE IF EXISTS services CASCADE;
DROP TABLE IF EXISTS idp_config CASCADE;
DROP TABLE IF EXISTS tools_integration CASCADE;
DROP TABLE IF EXISTS ai_model_keys CASCADE;
DROP TABLE IF EXISTS ai_models CASCADE;
DROP TABLE IF EXISTS file_storage CASCADE;
DROP TABLE IF EXISTS storage_provider_config CASCADE;
DROP TABLE IF EXISTS fusion_config CASCADE;
DROP TABLE IF EXISTS licenses CASCADE;
DROP TABLE IF EXISTS roles CASCADE;
DROP TABLE IF EXISTS users CASCADE;
DROP TABLE IF EXISTS customers CASCADE;

-- Drop custom types
DROP TYPE IF EXISTS customer_status CASCADE;
DROP TYPE IF EXISTS user_status CASCADE;
DROP TYPE IF EXISTS api_key_type CASCADE;
DROP TYPE IF EXISTS environment CASCADE;
DROP TYPE IF EXISTS license_status CASCADE;
DROP TYPE IF EXISTS provider_type CASCADE;
DROP TYPE IF EXISTS access_level CASCADE;
DROP TYPE IF EXISTS virus_scan_status CASCADE;
DROP TYPE IF EXISTS file_status CASCADE;
DROP TYPE IF EXISTS ai_provider CASCADE;
DROP TYPE IF EXISTS idp_provider CASCADE;
DROP TYPE IF EXISTS protocol_type CASCADE;
DROP TYPE IF EXISTS scope_type CASCADE;
DROP TYPE IF EXISTS role_type CASCADE;
DROP TYPE IF EXISTS storage_type CASCADE;
DROP TYPE IF EXISTS onboarding_status CASCADE;
DROP TYPE IF EXISTS fusion_status CASCADE;

-- ===============================
-- Create Custom Types (ENUM)
-- ===============================
CREATE TYPE customer_status AS ENUM ('ACTIVE','INACTIVE','SUSPENDED');
CREATE TYPE user_status AS ENUM ('ACTIVE','INACTIVE');
CREATE TYPE api_key_type AS ENUM ('INTERNAL','EXTERNAL');
CREATE TYPE environment AS ENUM ('DEV','QA','PROD');
CREATE TYPE license_status AS ENUM ('ACTIVE','EXPIRED','SUSPENDED');
CREATE TYPE provider_type AS ENUM ('LOCAL','AWS','AZURE','GCP','FTP','SFTP');
CREATE TYPE access_level AS ENUM ('PRIVATE','CONFIDENTIAL','GLOBAL','TEMP');
CREATE TYPE virus_scan_status AS ENUM ('PENDING','CLEAN','INFECTED');
CREATE TYPE file_status AS ENUM ('ACTIVE','DELETED');
CREATE TYPE ai_provider AS ENUM ('OPENAI','AWS','AZURE','GCP','LOCAL');
CREATE TYPE idp_provider AS ENUM ('OKTA','AZURE_AD','KEYCLOAK');
CREATE TYPE protocol_type AS ENUM ('OIDC','SAML');
CREATE TYPE scope_type AS ENUM ('DEV','QA','PROD');
CREATE TYPE role_type AS ENUM ('PENDING','COMPLETED');
CREATE TYPE storage_type AS ENUM ('S3','DB','FILESYSTEM');
CREATE TYPE onboarding_status AS ENUM ('PENDING','COMPLETED');
CREATE TYPE fusion_status AS ENUM ('ACTIVE','INACTIVE');

-- ===============================
-- CUSTOMERS Table
-- ===============================
CREATE TABLE customers (
    customer_id BIGSERIAL PRIMARY KEY,
    customer_code VARCHAR(100) NOT NULL UNIQUE,
    customer_name VARCHAR(255) NOT NULL,
    contact_email VARCHAR(255),
    contact_address VARCHAR(500),
    contact_phone VARCHAR(50),
    status customer_status DEFAULT 'ACTIVE',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_customers_code ON customers(customer_code);

-- ===============================
-- USERS Table
-- ===============================
CREATE TABLE users (
    user_id BIGSERIAL PRIMARY KEY,
    customer_id BIGINT REFERENCES customers(customer_id) ON DELETE CASCADE,
    first_name VARCHAR(100),
    last_name VARCHAR(100),
    username VARCHAR(100) UNIQUE,
    password_hash VARCHAR(255),
    email VARCHAR(255),
    status user_status DEFAULT 'ACTIVE',
    last_login TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_users_customer ON users(customer_id);
CREATE INDEX idx_users_email ON users(email);

-- ===============================
-- LICENSES Table
-- ===============================
CREATE TABLE licenses (
    license_id BIGSERIAL PRIMARY KEY,
    customer_id BIGINT NOT NULL REFERENCES customers(customer_id) ON DELETE CASCADE,
    api_key VARCHAR(255),
    api_key_type api_key_type,
    plan VARCHAR(100),
    environment environment,
    start_date DATE,
    end_date DATE,
    max_users INT,
    status license_status DEFAULT 'ACTIVE',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_licenses_customer ON licenses(customer_id);

-- ===============================
-- STORAGE_PROVIDER_CONFIG Table
-- ===============================
CREATE TABLE storage_provider_config (
    storage_provider_id BIGSERIAL PRIMARY KEY,
    customer_id BIGINT REFERENCES customers(customer_id) ON DELETE CASCADE,
    provider provider_type,
    bucket_name VARCHAR(255),
    container_name VARCHAR(255),
    base_path VARCHAR(500),
    region VARCHAR(100),
    project_id VARCHAR(255),
    endpoint_url VARCHAR(255),
    environment environment,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_storage_customer ON storage_provider_config(customer_id);

-- ===============================
-- FILE_STORAGE Table
-- ===============================
CREATE TABLE file_storage (
    file_id CHAR(36) PRIMARY KEY,
    customer_id BIGINT REFERENCES customers(customer_id) ON DELETE CASCADE,
    uploaded_by BIGINT REFERENCES users(user_id) ON DELETE SET NULL,
    file_name VARCHAR(255),
    file_path VARCHAR(1000),
    file_size_bytes BIGINT,
    file_type VARCHAR(50),
    access_level access_level,
    storage_provider VARCHAR(50),
    checksum VARCHAR(128),
    virus_scan_status virus_scan_status DEFAULT 'PENDING',
    virus_scan_date TIMESTAMP,
    status file_status DEFAULT 'ACTIVE',
    uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_file_storage_customer ON file_storage(customer_id);
CREATE INDEX idx_file_storage_uploaded_by ON file_storage(uploaded_by);

-- ===============================
-- AI_MODELS Table
-- ===============================
CREATE TABLE ai_models (
    ai_model_id BIGSERIAL PRIMARY KEY,
    model_name VARCHAR(255) NOT NULL,
    provider ai_provider,
    model_url VARCHAR(500),
    modality VARCHAR(50),
    default_version VARCHAR(50),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ===============================
-- AI_MODEL_KEYS Table
-- ===============================
CREATE TABLE ai_model_keys (
    api_key_id BIGSERIAL PRIMARY KEY,
    customer_id BIGINT REFERENCES customers(customer_id) ON DELETE CASCADE,
    ai_model_id BIGINT REFERENCES ai_models(ai_model_id) ON DELETE CASCADE,
    api_key_encrypted TEXT,
    is_active BOOLEAN DEFAULT TRUE,
    scope scope_type,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_ai_model_keys_customer ON ai_model_keys(customer_id);

-- ===============================
-- FUSION_CONFIG Table
-- ===============================
CREATE TABLE fusion_config (
    fusion_config_id BIGSERIAL PRIMARY KEY,
    fusion_name VARCHAR(100),
    customer_id BIGINT REFERENCES customers(customer_id) ON DELETE CASCADE,
    external_auth_required BOOLEAN DEFAULT FALSE,
    environment environment,
    status fusion_status DEFAULT 'ACTIVE',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_fusion_config_customer ON fusion_config(customer_id);

-- ===============================
-- IDP_CONFIG Table
-- ===============================
CREATE TABLE idp_config (
    idp_id BIGSERIAL PRIMARY KEY,
    fusion_config_id BIGINT REFERENCES fusion_config(fusion_config_id) ON DELETE CASCADE,
    provider idp_provider,
    protocol protocol_type,
    client_id VARCHAR(255),
    client_secret_encrypted VARCHAR(500),
    issuer_url VARCHAR(500),
    redirect_url VARCHAR(500),
    scopes JSON,
    metadata_xml TEXT,
    config_json JSON,
    is_enabled BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ===============================
-- TOOLS_INTEGRATION Table
-- ===============================
CREATE TABLE tools_integration (
    tool_id BIGSERIAL PRIMARY KEY,
    customer_id BIGINT REFERENCES customers(customer_id) ON DELETE CASCADE,
    tool_name VARCHAR(255),
    environment environment,
    key_name VARCHAR(255),
    api_key_encrypted TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    expires_at TIMESTAMP
);

CREATE INDEX idx_tools_integration_customer ON tools_integration(customer_id);

-- ===============================
-- USER_TOKENS Table
-- ===============================
CREATE TABLE user_tokens (
    token_id BIGSERIAL PRIMARY KEY,
    user_id BIGINT REFERENCES users(user_id) ON DELETE CASCADE,
    token VARCHAR(500),
    token_expiration_time TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_user_tokens_user ON user_tokens(user_id);

-- ===============================
-- ROLES Table
-- ===============================
CREATE TABLE roles (
    role_id BIGSERIAL PRIMARY KEY,
    role_name VARCHAR(100),
    role_scope VARCHAR(100),
    description VARCHAR(255)
);

-- ===============================
-- USER_ROLES Table
-- ===============================
CREATE TABLE user_roles (
    user_id BIGINT NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    role_id BIGINT NOT NULL REFERENCES roles(role_id) ON DELETE CASCADE,
    assigned_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (user_id, role_id)
);

-- ===============================
-- FILE_UPLOAD_POLICIES Table
-- ===============================
CREATE TABLE file_upload_policies (
    policy_id BIGSERIAL PRIMARY KEY,
    customer_id BIGINT REFERENCES customers(customer_id) ON DELETE CASCADE,
    policy_name VARCHAR(255),
    policy_description TEXT,
    max_file_size_mb INT,
    allowed_file_types JSON,
    blocked_file_types JSON,
    max_files_per_user_daily INT,
    max_total_storage_gb DECIMAL(10,2),
    require_virus_scan BOOLEAN DEFAULT FALSE,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_file_policies_customer ON file_upload_policies(customer_id);

-- ===============================
-- ONBOARDING_CHECKLIST Table
-- ===============================
CREATE TABLE onboarding_checklist (
    checklist_id BIGSERIAL PRIMARY KEY,
    checklist_name VARCHAR(255),
    description TEXT,
    category VARCHAR(100),
    is_mandatory BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ===============================
-- CUSTOMER_ONBOARDING_CHECKLIST Table
-- ===============================
CREATE TABLE customer_onboarding_checklist (
    customer_checklist_id BIGSERIAL PRIMARY KEY,
    customer_id BIGINT NOT NULL REFERENCES customers(customer_id) ON DELETE CASCADE,
    checklist_id BIGINT NOT NULL REFERENCES onboarding_checklist(checklist_id) ON DELETE CASCADE,
    status onboarding_status DEFAULT 'PENDING',
    completion_percentage INT,
    updated_at TIMESTAMP
);

CREATE INDEX idx_cust_onboarding_customer ON customer_onboarding_checklist(customer_id);

-- ===============================
-- SERVICES Table
-- ===============================
CREATE TABLE services (
    service_id BIGSERIAL PRIMARY KEY,
    service_code VARCHAR(100) NOT NULL UNIQUE,
    service_name VARCHAR(255) NOT NULL
);

-- ===============================
-- SERVICE_ENABLEMENT Table
-- ===============================
CREATE TABLE service_enablement (
    service_enablement_id BIGSERIAL PRIMARY KEY,
    service_id BIGINT NOT NULL REFERENCES services(service_id) ON DELETE CASCADE,
    fusion_config_id BIGINT REFERENCES fusion_config(fusion_config_id) ON DELETE CASCADE,
    is_enabled BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_service_enablement_service ON service_enablement(service_id);
CREATE INDEX idx_service_enablement_fusion ON service_enablement(fusion_config_id);

-- ===============================
-- DATA_MODELS Table
-- ===============================
CREATE TABLE data_models (
    data_model_id BIGSERIAL PRIMARY KEY,
    fusion_config_id BIGINT REFERENCES fusion_config(fusion_config_id) ON DELETE CASCADE,
    data_model_name VARCHAR(255),
    data_model_version VARCHAR(50),
    storage_type storage_type,
    is_active BOOLEAN DEFAULT FALSE,
    metadata JSON,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_data_models_fusion ON data_models(fusion_config_id);

-- ===============================
-- Additional Useful Indexes
-- ===============================
CREATE INDEX idx_file_storage_access_level ON file_storage(access_level);
CREATE INDEX idx_file_storage_status ON file_storage(status);
CREATE INDEX idx_service_enablement_is_enabled ON service_enablement(is_enabled);
CREATE INDEX idx_ai_models_provider ON ai_models(provider);
CREATE INDEX idx_licenses_status ON licenses(status);
CREATE INDEX idx_users_status ON users(status);
CREATE INDEX idx_fusion_config_status ON fusion_config(status);
