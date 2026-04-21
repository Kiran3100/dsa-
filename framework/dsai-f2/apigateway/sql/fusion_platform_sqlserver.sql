-- ===============================
-- SQL Server Fusion Platform Script
-- ===============================

-- Drop existing tables
IF OBJECT_ID('service_enablement', 'U') IS NOT NULL DROP TABLE service_enablement;
IF OBJECT_ID('data_models', 'U') IS NOT NULL DROP TABLE data_models;
IF OBJECT_ID('user_roles', 'U') IS NOT NULL DROP TABLE user_roles;
IF OBJECT_ID('user_tokens', 'U') IS NOT NULL DROP TABLE user_tokens;
IF OBJECT_ID('file_upload_policies', 'U') IS NOT NULL DROP TABLE file_upload_policies;
IF OBJECT_ID('customer_onboarding_checklist', 'U') IS NOT NULL DROP TABLE customer_onboarding_checklist;
IF OBJECT_ID('onboarding_checklist', 'U') IS NOT NULL DROP TABLE onboarding_checklist;
IF OBJECT_ID('services', 'U') IS NOT NULL DROP TABLE services;
IF OBJECT_ID('idp_config', 'U') IS NOT NULL DROP TABLE idp_config;
IF OBJECT_ID('tools_integration', 'U') IS NOT NULL DROP TABLE tools_integration;
IF OBJECT_ID('ai_model_keys', 'U') IS NOT NULL DROP TABLE ai_model_keys;
IF OBJECT_ID('ai_models', 'U') IS NOT NULL DROP TABLE ai_models;
IF OBJECT_ID('file_storage', 'U') IS NOT NULL DROP TABLE file_storage;
IF OBJECT_ID('storage_provider_config', 'U') IS NOT NULL DROP TABLE storage_provider_config;
IF OBJECT_ID('fusion_config', 'U') IS NOT NULL DROP TABLE fusion_config;
IF OBJECT_ID('licenses', 'U') IS NOT NULL DROP TABLE licenses;
IF OBJECT_ID('roles', 'U') IS NOT NULL DROP TABLE roles;
IF OBJECT_ID('users', 'U') IS NOT NULL DROP TABLE users;
IF OBJECT_ID('customers', 'U') IS NOT NULL DROP TABLE customers;

-- ===============================
-- CUSTOMERS Table
-- ===============================
CREATE TABLE customers (
    customer_id BIGINT PRIMARY KEY IDENTITY(1,1),
    customer_code VARCHAR(100) NOT NULL UNIQUE,
    customer_name VARCHAR(255) NOT NULL,
    contact_email VARCHAR(255),
    contact_address VARCHAR(500),
    contact_phone VARCHAR(50),
    status VARCHAR(50) DEFAULT 'ACTIVE' CHECK (status IN ('ACTIVE','INACTIVE','SUSPENDED')),
    created_at DATETIME2 DEFAULT GETDATE(),
    updated_at DATETIME2 DEFAULT GETDATE()
);

-- ===============================
-- USERS Table
-- ===============================
CREATE TABLE users (
    user_id BIGINT PRIMARY KEY IDENTITY(1,1),
    customer_id BIGINT,
    first_name VARCHAR(100),
    last_name VARCHAR(100),
    username VARCHAR(100) UNIQUE,
    password_hash VARCHAR(255),
    email VARCHAR(255),
    status VARCHAR(50) DEFAULT 'ACTIVE' CHECK (status IN ('ACTIVE','INACTIVE')),
    last_login DATETIME2,
    created_at DATETIME2 DEFAULT GETDATE(),
    updated_at DATETIME2 DEFAULT GETDATE(),
    CONSTRAINT fk_users_customer FOREIGN KEY (customer_id) REFERENCES customers(customer_id)
);

-- ===============================
-- LICENSES Table
-- ===============================
CREATE TABLE licenses (
    license_id BIGINT PRIMARY KEY IDENTITY(1,1),
    customer_id BIGINT NOT NULL,
    api_key VARCHAR(255),
    api_key_type VARCHAR(50) CHECK (api_key_type IN ('INTERNAL','EXTERNAL')),
    plan VARCHAR(100),
    environment VARCHAR(50) CHECK (environment IN ('DEV','QA','PROD')),
    start_date DATE,
    end_date DATE,
    max_users INT,
    status VARCHAR(50) DEFAULT 'ACTIVE' CHECK (status IN ('ACTIVE','EXPIRED','SUSPENDED')),
    created_at DATETIME2 DEFAULT GETDATE(),
    CONSTRAINT fk_licenses_customer FOREIGN KEY (customer_id) REFERENCES customers(customer_id)
);

-- ===============================
-- STORAGE_PROVIDER_CONFIG Table
-- ===============================
CREATE TABLE storage_provider_config (
    storage_provider_id BIGINT PRIMARY KEY IDENTITY(1,1),
    customer_id BIGINT,
    provider VARCHAR(50) CHECK (provider IN ('LOCAL','AWS','AZURE','GCP','FTP','SFTP')),
    bucket_name VARCHAR(255),
    container_name VARCHAR(255),
    base_path VARCHAR(500),
    region VARCHAR(100),
    project_id VARCHAR(255),
    endpoint_url VARCHAR(255),
    environment VARCHAR(50) CHECK (environment IN ('DEV','QA','PROD')),
    created_at DATETIME2 DEFAULT GETDATE(),
    updated_at DATETIME2 DEFAULT GETDATE(),
    CONSTRAINT fk_storage_customer FOREIGN KEY (customer_id) REFERENCES customers(customer_id)
);

-- ===============================
-- FILE_STORAGE Table
-- ===============================
CREATE TABLE file_storage (
    file_id CHAR(36) PRIMARY KEY,
    customer_id BIGINT,
    uploaded_by BIGINT,
    file_name VARCHAR(255),
    file_path VARCHAR(1000),
    file_size_bytes BIGINT,
    file_type VARCHAR(50),
    access_level VARCHAR(50) CHECK (access_level IN ('PRIVATE','CONFIDENTIAL','GLOBAL','TEMP')),
    storage_provider VARCHAR(50),
    checksum VARCHAR(128),
    virus_scan_status VARCHAR(50) DEFAULT 'PENDING' CHECK (virus_scan_status IN ('PENDING','CLEAN','INFECTED')),
    virus_scan_date DATETIME2,
    status VARCHAR(50) DEFAULT 'ACTIVE' CHECK (status IN ('ACTIVE','DELETED')),
    uploaded_at DATETIME2 DEFAULT GETDATE(),
    updated_at DATETIME2 DEFAULT GETDATE(),
    CONSTRAINT fk_file_storage_customer FOREIGN KEY (customer_id) REFERENCES customers(customer_id),
    CONSTRAINT fk_file_storage_user FOREIGN KEY (uploaded_by) REFERENCES users(user_id)
);

-- ===============================
-- AI_MODELS Table
-- ===============================
CREATE TABLE ai_models (
    ai_model_id BIGINT PRIMARY KEY IDENTITY(1,1),
    model_name VARCHAR(255) NOT NULL,
    provider VARCHAR(50) CHECK (provider IN ('OPENAI','AWS','AZURE','GCP','LOCAL')),
    model_url VARCHAR(500),
    modality VARCHAR(50),
    default_version VARCHAR(50),
    created_at DATETIME2 DEFAULT GETDATE()
);

-- ===============================
-- AI_MODEL_KEYS Table
-- ===============================
CREATE TABLE ai_model_keys (
    api_key_id BIGINT PRIMARY KEY IDENTITY(1,1),
    customer_id BIGINT,
    ai_model_id BIGINT,
    api_key_encrypted NVARCHAR(MAX),
    is_active BIT DEFAULT 1,
    scope VARCHAR(50) CHECK (scope IN ('DEV','QA','PROD')),
    created_at DATETIME2 DEFAULT GETDATE(),
    CONSTRAINT fk_ai_model_keys_customer FOREIGN KEY (customer_id) REFERENCES customers(customer_id),
    CONSTRAINT fk_ai_model_keys_model FOREIGN KEY (ai_model_id) REFERENCES ai_models(ai_model_id)
);

-- ===============================
-- FUSION_CONFIG Table
-- ===============================
CREATE TABLE fusion_config (
    fusion_config_id BIGINT PRIMARY KEY IDENTITY(1,1),
    fusion_name VARCHAR(100),
    customer_id BIGINT,
    external_auth_required BIT DEFAULT 0,
    environment VARCHAR(50) CHECK (environment IN ('DEV','QA','PROD')),
    status VARCHAR(50) DEFAULT 'ACTIVE' CHECK (status IN ('ACTIVE','INACTIVE')),
    created_at DATETIME2 DEFAULT GETDATE(),
    updated_at DATETIME2 DEFAULT GETDATE(),
    CONSTRAINT fk_fusion_config_customer FOREIGN KEY (customer_id) REFERENCES customers(customer_id)
);

-- ===============================
-- IDP_CONFIG Table
-- ===============================
CREATE TABLE idp_config (
    idp_id BIGINT PRIMARY KEY IDENTITY(1,1),
    fusion_config_id BIGINT,
    provider VARCHAR(50) CHECK (provider IN ('OKTA','AZURE_AD','KEYCLOAK')),
    protocol VARCHAR(50) CHECK (protocol IN ('OIDC','SAML')),
    client_id VARCHAR(255),
    client_secret_encrypted VARCHAR(500),
    issuer_url VARCHAR(500),
    redirect_url VARCHAR(500),
    scopes NVARCHAR(MAX),
    metadata_xml NVARCHAR(MAX),
    config_json NVARCHAR(MAX),
    is_enabled BIT DEFAULT 1,
    created_at DATETIME2 DEFAULT GETDATE(),
    CONSTRAINT fk_idp_config_fusion FOREIGN KEY (fusion_config_id) REFERENCES fusion_config(fusion_config_id)
);

-- ===============================
-- TOOLS_INTEGRATION Table
-- ===============================
CREATE TABLE tools_integration (
    tool_id BIGINT PRIMARY KEY IDENTITY(1,1),
    customer_id BIGINT,
    tool_name VARCHAR(255),
    environment VARCHAR(50) CHECK (environment IN ('DEV','QA','PROD')),
    key_name VARCHAR(255),
    api_key_encrypted NVARCHAR(MAX),
    created_at DATETIME2 DEFAULT GETDATE(),
    expires_at DATETIME2,
    CONSTRAINT fk_tools_customer FOREIGN KEY (customer_id) REFERENCES customers(customer_id)
);

-- ===============================
-- USER_TOKENS Table
-- ===============================
CREATE TABLE user_tokens (
    token_id BIGINT PRIMARY KEY IDENTITY(1,1),
    user_id BIGINT,
    token VARCHAR(500),
    token_expiration_time DATETIME2,
    created_at DATETIME2 DEFAULT GETDATE(),
    updated_at DATETIME2 DEFAULT GETDATE(),
    CONSTRAINT fk_user_tokens_user FOREIGN KEY (user_id) REFERENCES users(user_id)
);

-- ===============================
-- ROLES Table
-- ===============================
CREATE TABLE roles (
    role_id BIGINT PRIMARY KEY IDENTITY(1,1),
    role_name VARCHAR(100),
    role_scope VARCHAR(100),
    description VARCHAR(255)
);

-- ===============================
-- USER_ROLES Table
-- ===============================
CREATE TABLE user_roles (
    user_id BIGINT NOT NULL,
    role_id BIGINT NOT NULL,
    assigned_at DATETIME2 DEFAULT GETDATE(),
    PRIMARY KEY (user_id, role_id),
    CONSTRAINT fk_user_roles_user FOREIGN KEY (user_id) REFERENCES users(user_id),
    CONSTRAINT fk_user_roles_role FOREIGN KEY (role_id) REFERENCES roles(role_id)
);

-- ===============================
-- FILE_UPLOAD_POLICIES Table
-- ===============================
CREATE TABLE file_upload_policies (
    policy_id BIGINT PRIMARY KEY IDENTITY(1,1),
    customer_id BIGINT,
    policy_name VARCHAR(255),
    policy_description NVARCHAR(MAX),
    max_file_size_mb INT,
    allowed_file_types NVARCHAR(MAX),
    blocked_file_types NVARCHAR(MAX),
    max_files_per_user_daily INT,
    max_total_storage_gb DECIMAL(10,2),
    require_virus_scan BIT DEFAULT 0,
    is_active BIT DEFAULT 1,
    created_at DATETIME2 DEFAULT GETDATE(),
    updated_at DATETIME2 DEFAULT GETDATE(),
    CONSTRAINT fk_file_policies_customer FOREIGN KEY (customer_id) REFERENCES customers(customer_id)
);

-- ===============================
-- ONBOARDING_CHECKLIST Table
-- ===============================
CREATE TABLE onboarding_checklist (
    checklist_id BIGINT PRIMARY KEY IDENTITY(1,1),
    checklist_name VARCHAR(255),
    description NVARCHAR(MAX),
    category VARCHAR(100),
    is_mandatory BIT DEFAULT 0,
    created_at DATETIME2 DEFAULT GETDATE()
);

-- ===============================
-- CUSTOMER_ONBOARDING_CHECKLIST Table
-- ===============================
CREATE TABLE customer_onboarding_checklist (
    customer_checklist_id BIGINT PRIMARY KEY IDENTITY(1,1),
    customer_id BIGINT,
    checklist_id BIGINT,
    status VARCHAR(50) DEFAULT 'PENDING' CHECK (status IN ('PENDING','COMPLETED')),
    completion_percentage INT,
    updated_at DATETIME2,
    CONSTRAINT fk_cust_onboarding_cust FOREIGN KEY (customer_id) REFERENCES customers(customer_id),
    CONSTRAINT fk_cust_onboarding_checklist FOREIGN KEY (checklist_id) REFERENCES onboarding_checklist(checklist_id)
);

-- ===============================
-- SERVICES Table
-- ===============================
CREATE TABLE services (
    service_id BIGINT PRIMARY KEY IDENTITY(1,1),
    service_code VARCHAR(100) NOT NULL UNIQUE,
    service_name VARCHAR(255) NOT NULL
);

-- ===============================
-- SERVICE_ENABLEMENT Table
-- ===============================
CREATE TABLE service_enablement (
    service_enablement_id BIGINT PRIMARY KEY IDENTITY(1,1),
    service_id BIGINT NOT NULL,
    fusion_config_id BIGINT,
    is_enabled BIT DEFAULT 0,
    created_at DATETIME2 DEFAULT GETDATE(),
    CONSTRAINT fk_service_enablement_service FOREIGN KEY (service_id) REFERENCES services(service_id),
    CONSTRAINT fk_service_enablement_fusion FOREIGN KEY (fusion_config_id) REFERENCES fusion_config(fusion_config_id)
);

-- ===============================
-- DATA_MODELS Table
-- ===============================
CREATE TABLE data_models (
    data_model_id BIGINT PRIMARY KEY IDENTITY(1,1),
    fusion_config_id BIGINT,
    data_model_name VARCHAR(255),
    data_model_version VARCHAR(50),
    storage_type VARCHAR(50) CHECK (storage_type IN ('S3','DB','FILESYSTEM')),
    is_active BIT DEFAULT 0,
    metadata NVARCHAR(MAX),
    created_at DATETIME2 DEFAULT GETDATE(),
    CONSTRAINT fk_data_models_fusion FOREIGN KEY (fusion_config_id) REFERENCES fusion_config(fusion_config_id)
);

-- ===============================
-- Create Indexes
-- ===============================
CREATE INDEX idx_customers_code ON customers(customer_code);
CREATE INDEX idx_users_customer ON users(customer_id);
CREATE INDEX idx_users_email ON users(email);
CREATE INDEX idx_licenses_customer ON licenses(customer_id);
CREATE INDEX idx_storage_customer ON storage_provider_config(customer_id);
CREATE INDEX idx_file_storage_customer ON file_storage(customer_id);
CREATE INDEX idx_file_storage_uploaded_by ON file_storage(uploaded_by);
CREATE INDEX idx_ai_model_keys_customer ON ai_model_keys(customer_id);
CREATE INDEX idx_tools_integration_customer ON tools_integration(customer_id);
CREATE INDEX idx_user_tokens_user ON user_tokens(user_id);
CREATE INDEX idx_file_policies_customer ON file_upload_policies(customer_id);
CREATE INDEX idx_cust_onboarding_customer ON customer_onboarding_checklist(customer_id);
CREATE INDEX idx_fusion_config_customer ON fusion_config(customer_id);
CREATE INDEX idx_service_enablement_service ON service_enablement(service_id);
CREATE INDEX idx_service_enablement_fusion ON service_enablement(fusion_config_id);
CREATE INDEX idx_data_models_fusion ON data_models(fusion_config_id);
