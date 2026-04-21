-- ===============================
-- customers
-- ===============================
CREATE TABLE customers (
    customer_id BIGINT PRIMARY KEY AUTO_INCREMENT,
    customer_code VARCHAR(100) UNIQUE NOT NULL,
    customer_name VARCHAR(255) NOT NULL,
    contact_email VARCHAR(255),
    contact_address VARCHAR(500),
    contact_phone VARCHAR(50),
    status ENUM('ACTIVE','INACTIVE','SUSPENDED'),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

-- ===============================
-- users
-- ===============================
CREATE TABLE users (
    user_id BIGINT PRIMARY KEY AUTO_INCREMENT,
    customer_id BIGINT,
    first_name VARCHAR(100),
    last_name VARCHAR(100),
    username VARCHAR(100) UNIQUE,
    password_hash VARCHAR(255),
    email VARCHAR(255),
    status ENUM('ACTIVE','INACTIVE'),
    last_login TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

-- ===============================
-- licenses
-- ===============================
CREATE TABLE licenses (
    license_id BIGINT PRIMARY KEY AUTO_INCREMENT,
    customer_id BIGINT NOT NULL,
    api_key VARCHAR(255),
    api_key_type ENUM('INTERNAL','EXTERNAL'),
    plan VARCHAR(100),
    environment ENUM('DEV','QA','PROD'),
    start_date DATE,
    end_date DATE,
    max_users INT,
    status ENUM('ACTIVE','EXPIRED','SUSPENDED'),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (customer_id) REFERENCES customers(customer_id)
);

-- ===============================
-- storage_provider_config
-- ===============================
CREATE TABLE storage_provider_config (
    storage_provider_id BIGINT PRIMARY KEY AUTO_INCREMENT,
    customer_id BIGINT,
    provider ENUM('LOCAL','AWS','AZURE','GCP','FTP','SFTP'),
    bucket_name VARCHAR(255),
    container_name VARCHAR(255),
    base_path VARCHAR(500),
    region VARCHAR(100),
    project_id VARCHAR(255),
    endpoint_url VARCHAR(255),
    environment ENUM('DEV','QA','PROD'),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (customer_id) REFERENCES customers(customer_id)
);

-- ===============================
-- file_storage
-- ===============================
CREATE TABLE file_storage (
    file_id CHAR(36) PRIMARY KEY,
    customer_id BIGINT,
    uploaded_by BIGINT,
    file_name VARCHAR(255),
    file_path VARCHAR(1000),
    file_size_bytes BIGINT,
    file_type VARCHAR(50),
    access_level ENUM('PRIVATE','CONFIDENTIAL','GLOBAL','TEMP'),
    storage_provider VARCHAR(50),
    checksum VARCHAR(128),
    virus_scan_status ENUM('PENDING','CLEAN','INFECTED'),
    virus_scan_date TIMESTAMP,
    status ENUM('ACTIVE','DELETED'),
    uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (customer_id) REFERENCES customers(customer_id),
    FOREIGN KEY (uploaded_by) REFERENCES users(user_id)
);
-- ===============================
-- AI Models
-- ===============================
CREATE TABLE ai_models (
    ai_model_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    model_name VARCHAR(255) NOT NULL,
    provider ENUM('OPENAI','AWS','AZURE','GCP','LOCAL'),
    model_url VARCHAR(500),
    modality VARCHAR(50),
    default_version VARCHAR(50),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ===============================
-- AI Models Keys
-- ===============================
CREATE TABLE ai_model_keys (
    api_key_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    customer_id BIGINT,
    ai_model_id BIGINT,
    api_key_encrypted TEXT,
    is_active BOOLEAN DEFAULT TRUE,
    scope ENUM('DEV','QA','PROD'),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (customer_id) REFERENCES customers(customer_id),
    FOREIGN KEY (ai_model_id) REFERENCES ai_models(ai_model_id)
);

-- ===============================
-- IDP Config
-- ===============================
CREATE TABLE idp_config (
    idp_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    fusion_config_id BIGINT,
    provider ENUM('OKTA','AZURE_AD','KEYCLOAK'),
    protocol ENUM('OIDC','SAML'),
    client_id VARCHAR(255),
    client_secret_encrypted VARCHAR(500),
    issuer_url VARCHAR(500),
    redirect_url VARCHAR(500),
    scopes JSON,
    metadata_xml LONGTEXT,
    config_json JSON,
    is_enabled BOOLEAN,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ===============================
-- Tools Integration
-- ===============================
CREATE TABLE tools_integration (
    tool_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    customer_id BIGINT,
    tool_name VARCHAR(255),
    environment ENUM('DEV','QA','PROD'),
    key_name VARCHAR(255),
    api_key_encrypted TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    expires_at TIMESTAMP,
    FOREIGN KEY (customer_id) REFERENCES customers(customer_id)
);

-- ===============================
-- User Tokens
-- ===============================
CREATE TABLE user_tokens (
    token_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    user_id BIGINT,
    token VARCHAR(500),
    token_expiration_time TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(user_id)
);

-- ===============================
-- Roles
-- ===============================
CREATE TABLE roles (
    role_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    role_name VARCHAR(100),
    role_scope VARCHAR(100),
    description VARCHAR(255)
);
CREATE TABLE user_roles (
  user_id   BIGINT NOT NULL,
  role_id   BIGINT NOT NULL,
  assigned_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (user_id, role_id),
  FOREIGN KEY (user_id) REFERENCES users(user_id),
  FOREIGN KEY (role_id) REFERENCES roles(role_id)
);


-- ===============================
-- File Upload Policies
-- ===============================
CREATE TABLE file_upload_policies (
    policy_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    customer_id BIGINT,
    policy_name VARCHAR(255),
    policy_description TEXT,
    max_file_size_mb INT,
    allowed_file_types JSON,
    blocked_file_types JSON,
    max_files_per_user_daily INT,
    max_total_storage_gb DECIMAL(10,2),
    require_virus_scan BOOLEAN,
    is_active BOOLEAN,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (customer_id) REFERENCES customers(customer_id)
);

-- ===============================
-- Onboarding Checklist
-- ===============================
CREATE TABLE onboarding_checklist (
    checklist_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    checklist_name VARCHAR(255),
    description TEXT,
    category VARCHAR(100),
    is_mandatory BOOLEAN,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ===============================
-- Customer Onboarding Checklist
-- ===============================
CREATE TABLE customer_onboarding_checklist (
    customer_checklist_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    customer_id BIGINT,
    checklist_id BIGINT,
    status ENUM('PENDING','COMPLETED'),
    completion_percentage INT,
    updated_at TIMESTAMP,
    FOREIGN KEY (customer_id) REFERENCES customers(customer_id),
    FOREIGN KEY (checklist_id) REFERENCES onboarding_checklist(checklist_id)
);

-- ===============================
-- Fusion config
-- ===============================
CREATE TABLE fusion_config (
    fusion_config_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    fusion_name VARCHAR(100),
    customer_id BIGINT,
    external_auth_required BOOLEAN,
    environment ENUM('DEV','QA','PROD'),
    status ENUM('ACTIVE','INACTIVE'),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (customer_id) REFERENCES customers(customer_id)
);

-- ===============================
-- Services
-- ===============================
CREATE TABLE services (
    service_id bigint AUTO_INCREMENT PRIMARY KEY,
    service_code VARCHAR(100) NOT NULL,
    service_name VARCHAR(255) NOT NULL,
    UNIQUE KEY uq_service_code (service_code)
);

-- ===============================
-- Service Enablement
-- ===============================
CREATE TABLE service_enablement (
  service_enablement_id bigint NOT NULL AUTO_INCREMENT,
  service_id bigint NOT NULL,
  fusion_config_id bigint DEFAULT NULL,
  is_enabled  BOOLEAN DEFAULT FALSE,
  created_at timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (service_enablement_id),
  KEY fusion_config_id (fusion_config_id),
  CONSTRAINT services__ibfk_1 FOREIGN KEY (service_id) REFERENCES services (service_id),
  CONSTRAINT service_enablement_ibfk_1 FOREIGN KEY (fusion_config_id) REFERENCES fusion_config (fusion_config_id)
);


-- ===============================
-- Data Models
-- ===============================
CREATE TABLE data_models (
    data_model_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    fusion_config_id BIGINT,
    data_model_name VARCHAR(255),
    data_model_version VARCHAR(50),
    storage_type ENUM('S3','DB','FILESYSTEM'),
    is_active BOOLEAN,
    metadata JSON,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (fusion_config_id) REFERENCES fusion_config(fusion_config_id)
);
