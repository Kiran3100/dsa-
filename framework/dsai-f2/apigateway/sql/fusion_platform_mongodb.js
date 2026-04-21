// ===============================
// MongoDB Fusion Platform Script
// ===============================
// Switch to your database
use fusion_platform_db;

// ===============================
// DROP EXISTING COLLECTIONS
// ===============================
db.customers.drop();
db.users.drop();
db.licenses.drop();
db.storage_provider_config.drop();
db.file_storage.drop();
db.ai_models.drop();
db.ai_model_keys.drop();
db.fusion_config.drop();
db.idp_config.drop();
db.tools_integration.drop();
db.user_tokens.drop();
db.roles.drop();
db.user_roles.drop();
db.file_upload_policies.drop();
db.onboarding_checklist.drop();
db.customer_onboarding_checklist.drop();
db.services.drop();
db.service_enablement.drop();
db.data_models.drop();

// ===============================
// CUSTOMERS COLLECTION
// ===============================
db.createCollection("customers", {
    validator: {
        $jsonSchema: {
            bsonType: "object",
            required: ["customer_code", "customer_name"],
            properties: {
                _id: { bsonType: "objectId" },
                customer_code: {
                    bsonType: "string",
                    minLength: 1,
                    maxLength: 100
                },
                customer_name: {
                    bsonType: "string",
                    minLength: 1,
                    maxLength: 255
                },
                contact_email: { bsonType: "string" },
                contact_address: { bsonType: "string" },
                contact_phone: { bsonType: "string" },
                status: {
                    enum: ["ACTIVE", "INACTIVE", "SUSPENDED"],
                    default: "ACTIVE"
                },
                created_at: { bsonType: "date" },
                updated_at: { bsonType: "date" }
            }
        }
    }
});

db.customers.createIndex({ customer_code: 1 }, { unique: true });
db.customers.createIndex({ created_at: 1 });

// ===============================
// USERS COLLECTION
// ===============================
db.createCollection("users", {
    validator: {
        $jsonSchema: {
            bsonType: "object",
            properties: {
                _id: { bsonType: "objectId" },
                customer_id: { bsonType: "objectId" },
                first_name: { bsonType: "string" },
                last_name: { bsonType: "string" },
                username: { bsonType: "string" },
                password_hash: { bsonType: "string" },
                email: { bsonType: "string" },
                status: {
                    enum: ["ACTIVE", "INACTIVE"],
                    default: "ACTIVE"
                },
                last_login: { bsonType: "date" },
                created_at: { bsonType: "date" },
                updated_at: { bsonType: "date" }
            }
        }
    }
});

db.users.createIndex({ username: 1 }, { unique: true });
db.users.createIndex({ customer_id: 1 });
db.users.createIndex({ email: 1 });
db.users.createIndex({ created_at: 1 });

// ===============================
// LICENSES COLLECTION
// ===============================
db.createCollection("licenses", {
    validator: {
        $jsonSchema: {
            bsonType: "object",
            required: ["customer_id"],
            properties: {
                _id: { bsonType: "objectId" },
                customer_id: { bsonType: "objectId" },
                api_key: { bsonType: "string" },
                api_key_type: { enum: ["INTERNAL", "EXTERNAL"] },
                plan: { bsonType: "string" },
                environment: { enum: ["DEV", "QA", "PROD"] },
                start_date: { bsonType: "date" },
                end_date: { bsonType: "date" },
                max_users: { bsonType: "int" },
                status: {
                    enum: ["ACTIVE", "EXPIRED", "SUSPENDED"],
                    default: "ACTIVE"
                },
                created_at: { bsonType: "date" }
            }
        }
    }
});

db.licenses.createIndex({ customer_id: 1 });
db.licenses.createIndex({ api_key: 1 });
db.licenses.createIndex({ status: 1 });

// ===============================
// STORAGE_PROVIDER_CONFIG COLLECTION
// ===============================
db.createCollection("storage_provider_config", {
    validator: {
        $jsonSchema: {
            bsonType: "object",
            properties: {
                _id: { bsonType: "objectId" },
                customer_id: { bsonType: "objectId" },
                provider: { enum: ["LOCAL", "AWS", "AZURE", "GCP", "FTP", "SFTP"] },
                bucket_name: { bsonType: "string" },
                container_name: { bsonType: "string" },
                base_path: { bsonType: "string" },
                region: { bsonType: "string" },
                project_id: { bsonType: "string" },
                endpoint_url: { bsonType: "string" },
                environment: { enum: ["DEV", "QA", "PROD"] },
                created_at: { bsonType: "date" },
                updated_at: { bsonType: "date" }
            }
        }
    }
});

db.storage_provider_config.createIndex({ customer_id: 1 });
db.storage_provider_config.createIndex({ provider: 1 });

// ===============================
// FILE_STORAGE COLLECTION
// ===============================
db.createCollection("file_storage", {
    validator: {
        $jsonSchema: {
            bsonType: "object",
            properties: {
                _id: { bsonType: "string" },
                customer_id: { bsonType: "objectId" },
                uploaded_by: { bsonType: "objectId" },
                file_name: { bsonType: "string" },
                file_path: { bsonType: "string" },
                file_size_bytes: { bsonType: "long" },
                file_type: { bsonType: "string" },
                access_level: { enum: ["PRIVATE", "CONFIDENTIAL", "GLOBAL", "TEMP"] },
                storage_provider: { bsonType: "string" },
                checksum: { bsonType: "string" },
                virus_scan_status: {
                    enum: ["PENDING", "CLEAN", "INFECTED"],
                    default: "PENDING"
                },
                virus_scan_date: { bsonType: "date" },
                status: {
                    enum: ["ACTIVE", "DELETED"],
                    default: "ACTIVE"
                },
                uploaded_at: { bsonType: "date" },
                updated_at: { bsonType: "date" }
            }
        }
    }
});

db.file_storage.createIndex({ customer_id: 1 });
db.file_storage.createIndex({ uploaded_by: 1 });
db.file_storage.createIndex({ access_level: 1 });
db.file_storage.createIndex({ status: 1 });

// ===============================
// AI_MODELS COLLECTION
// ===============================
db.createCollection("ai_models", {
    validator: {
        $jsonSchema: {
            bsonType: "object",
            required: ["model_name"],
            properties: {
                _id: { bsonType: "objectId" },
                model_name: { bsonType: "string" },
                provider: { enum: ["OPENAI", "AWS", "AZURE", "GCP", "LOCAL"] },
                model_url: { bsonType: "string" },
                modality: { bsonType: "string" },
                default_version: { bsonType: "string" },
                created_at: { bsonType: "date" }
            }
        }
    }
});

db.ai_models.createIndex({ provider: 1 });
db.ai_models.createIndex({ model_name: 1 });

// ===============================
// AI_MODEL_KEYS COLLECTION
// ===============================
db.createCollection("ai_model_keys", {
    validator: {
        $jsonSchema: {
            bsonType: "object",
            properties: {
                _id: { bsonType: "objectId" },
                customer_id: { bsonType: "objectId" },
                ai_model_id: { bsonType: "objectId" },
                api_key_encrypted: { bsonType: "string" },
                is_active: { bsonType: "bool", default: true },
                scope: { enum: ["DEV", "QA", "PROD"] },
                created_at: { bsonType: "date" }
            }
        }
    }
});

db.ai_model_keys.createIndex({ customer_id: 1 });
db.ai_model_keys.createIndex({ ai_model_id: 1 });
db.ai_model_keys.createIndex({ is_active: 1 });

// ===============================
// FUSION_CONFIG COLLECTION
// ===============================
db.createCollection("fusion_config", {
    validator: {
        $jsonSchema: {
            bsonType: "object",
            properties: {
                _id: { bsonType: "objectId" },
                fusion_name: { bsonType: "string" },
                customer_id: { bsonType: "objectId" },
                external_auth_required: { bsonType: "bool", default: false },
                environment: { enum: ["DEV", "QA", "PROD"] },
                status: {
                    enum: ["ACTIVE", "INACTIVE"],
                    default: "ACTIVE"
                },
                created_at: { bsonType: "date" },
                updated_at: { bsonType: "date" }
            }
        }
    }
});

db.fusion_config.createIndex({ customer_id: 1 });
db.fusion_config.createIndex({ fusion_name: 1 });
db.fusion_config.createIndex({ status: 1 });

// ===============================
// IDP_CONFIG COLLECTION
// ===============================
db.createCollection("idp_config", {
    validator: {
        $jsonSchema: {
            bsonType: "object",
            properties: {
                _id: { bsonType: "objectId" },
                fusion_config_id: { bsonType: "objectId" },
                provider: { enum: ["OKTA", "AZURE_AD", "KEYCLOAK"] },
                protocol: { enum: ["OIDC", "SAML"] },
                client_id: { bsonType: "string" },
                client_secret_encrypted: { bsonType: "string" },
                issuer_url: { bsonType: "string" },
                redirect_url: { bsonType: "string" },
                scopes: { bsonType: "array" },
                metadata_xml: { bsonType: "string" },
                config_json: { bsonType: "object" },
                is_enabled: { bsonType: "bool", default: true },
                created_at: { bsonType: "date" }
            }
        }
    }
});

db.idp_config.createIndex({ fusion_config_id: 1 });
db.idp_config.createIndex({ provider: 1 });

// ===============================
// TOOLS_INTEGRATION COLLECTION
// ===============================
db.createCollection("tools_integration", {
    validator: {
        $jsonSchema: {
            bsonType: "object",
            properties: {
                _id: { bsonType: "objectId" },
                customer_id: { bsonType: "objectId" },
                tool_name: { bsonType: "string" },
                environment: { enum: ["DEV", "QA", "PROD"] },
                key_name: { bsonType: "string" },
                api_key_encrypted: { bsonType: "string" },
                created_at: { bsonType: "date" },
                expires_at: { bsonType: "date" }
            }
        }
    }
});

db.tools_integration.createIndex({ customer_id: 1 });
db.tools_integration.createIndex({ tool_name: 1 });
db.tools_integration.createIndex({ expires_at: 1 });

// ===============================
// USER_TOKENS COLLECTION
// ===============================
db.createCollection("user_tokens", {
    validator: {
        $jsonSchema: {
            bsonType: "object",
            properties: {
                _id: { bsonType: "objectId" },
                user_id: { bsonType: "objectId" },
                token: { bsonType: "string" },
                token_expiration_time: { bsonType: "date" },
                created_at: { bsonType: "date" },
                updated_at: { bsonType: "date" }
            }
        }
    }
});

db.user_tokens.createIndex({ user_id: 1 });
db.user_tokens.createIndex({ token: 1 });
db.user_tokens.createIndex(
    { token_expiration_time: 1 },
    { expireAfterSeconds: 0 }  // TTL index
);

// ===============================
// ROLES COLLECTION
// ===============================
db.createCollection("roles", {
    validator: {
        $jsonSchema: {
            bsonType: "object",
            properties: {
                _id: { bsonType: "objectId" },
                role_name: { bsonType: "string" },
                role_scope: { bsonType: "string" },
                description: { bsonType: "string" }
            }
        }
    }
});

db.roles.createIndex({ role_name: 1 });

// ===============================
// USER_ROLES COLLECTION
// ===============================
db.createCollection("user_roles", {
    validator: {
        $jsonSchema: {
            bsonType: "object",
            properties: {
                _id: { bsonType: "objectId" },
                user_id: { bsonType: "objectId" },
                role_id: { bsonType: "objectId" },
                assigned_at: { bsonType: "date" }
            }
        }
    }
});

db.user_roles.createIndex({ user_id: 1, role_id: 1 }, { unique: true });
db.user_roles.createIndex({ user_id: 1 });
db.user_roles.createIndex({ role_id: 1 });

// ===============================
// FILE_UPLOAD_POLICIES COLLECTION
// ===============================
db.createCollection("file_upload_policies", {
    validator: {
        $jsonSchema: {
            bsonType: "object",
            properties: {
                _id: { bsonType: "objectId" },
                customer_id: { bsonType: "objectId" },
                policy_name: { bsonType: "string" },
                policy_description: { bsonType: "string" },
                max_file_size_mb: { bsonType: "int" },
                allowed_file_types: { bsonType: "array" },
                blocked_file_types: { bsonType: "array" },
                max_files_per_user_daily: { bsonType: "int" },
                max_total_storage_gb: { bsonType: "double" },
                require_virus_scan: { bsonType: "bool", default: false },
                is_active: { bsonType: "bool", default: true },
                created_at: { bsonType: "date" },
                updated_at: { bsonType: "date" }
            }
        }
    }
});

db.file_upload_policies.createIndex({ customer_id: 1 });

// ===============================
// ONBOARDING_CHECKLIST COLLECTION
// ===============================
db.createCollection("onboarding_checklist", {
    validator: {
        $jsonSchema: {
            bsonType: "object",
            properties: {
                _id: { bsonType: "objectId" },
                checklist_name: { bsonType: "string" },
                description: { bsonType: "string" },
                category: { bsonType: "string" },
                is_mandatory: { bsonType: "bool", default: false },
                created_at: { bsonType: "date" }
            }
        }
    }
});

db.onboarding_checklist.createIndex({ category: 1 });

// ===============================
// CUSTOMER_ONBOARDING_CHECKLIST COLLECTION
// ===============================
db.createCollection("customer_onboarding_checklist", {
    validator: {
        $jsonSchema: {
            bsonType: "object",
            properties: {
                _id: { bsonType: "objectId" },
                customer_id: { bsonType: "objectId" },
                checklist_id: { bsonType: "objectId" },
                status: {
                    enum: ["PENDING", "COMPLETED"],
                    default: "PENDING"
                },
                completion_percentage: { bsonType: "int" },
                updated_at: { bsonType: "date" }
            }
        }
    }
});

db.customer_onboarding_checklist.createIndex({ customer_id: 1 });
db.customer_onboarding_checklist.createIndex({ customer_id: 1, checklist_id: 1 }, { unique: true });

// ===============================
// SERVICES COLLECTION
// ===============================
db.createCollection("services", {
    validator: {
        $jsonSchema: {
            bsonType: "object",
            required: ["service_code", "service_name"],
            properties: {
                _id: { bsonType: "objectId" },
                service_code: { bsonType: "string" },
                service_name: { bsonType: "string" }
            }
        }
    }
});

db.services.createIndex({ service_code: 1 }, { unique: true });
db.services.createIndex({ service_name: 1 });

// ===============================
// SERVICE_ENABLEMENT COLLECTION
// ===============================
db.createCollection("service_enablement", {
    validator: {
        $jsonSchema: {
            bsonType: "object",
            required: ["service_id"],
            properties: {
                _id: { bsonType: "objectId" },
                service_id: { bsonType: "objectId" },
                fusion_config_id: { bsonType: "objectId" },
                is_enabled: { bsonType: "bool", default: false },
                created_at: { bsonType: "date" }
            }
        }
    }
});

db.service_enablement.createIndex({ service_id: 1 });
db.service_enablement.createIndex({ fusion_config_id: 1 });
db.service_enablement.createIndex({ service_id: 1, fusion_config_id: 1 }, { unique: true });
db.service_enablement.createIndex({ is_enabled: 1 });

// ===============================
// DATA_MODELS COLLECTION
// ===============================
db.createCollection("data_models", {
    validator: {
        $jsonSchema: {
            bsonType: "object",
            properties: {
                _id: { bsonType: "objectId" },
                fusion_config_id: { bsonType: "objectId" },
                data_model_name: { bsonType: "string" },
                data_model_version: { bsonType: "string" },
                storage_type: { enum: ["S3", "DB", "FILESYSTEM"] },
                is_active: { bsonType: "bool", default: false },
                metadata: { bsonType: "object" },
                created_at: { bsonType: "date" }
            }
        }
    }
});

db.data_models.createIndex({ fusion_config_id: 1 });
db.data_models.createIndex({ data_model_name: 1 });
db.data_models.createIndex({ is_active: 1 });

// ===============================
// VERIFICATION COMMANDS
// ===============================

// List all collections
print("Collections created:");
show collections;

// Display collection schemas
print("\nCustomers schema:");
db.customers.getValidator();

print("\nUsers schema:");
db.users.getValidator();

print("\nAll collections and indexes created successfully!");
