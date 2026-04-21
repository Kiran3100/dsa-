from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field

# --- Source Payload Models ---
# These models match the structure of your input payload

class Identity(BaseModel):
    user_id: str
    tenant_id: str
    name: str
    email: str

class FileInfo(BaseModel):
    file_name: str
    file_type: str
    size: int
    access_level: str
    storage_provider_id: str
    file_path: str

class UserInfo(BaseModel):
    identity: Identity
    # Other fields (auth, rbac, etc.) are ignored by default if not defined
    # unless you want to validate them too.

class AIFrameworkResponse(BaseModel):
    correlation_id: str
    status: str
    result_type: str
    user_info: UserInfo
    files: List[FileInfo] = []

# --- Adapter Logic ---

class PayloadAdapter:
    @staticmethod
    def transform(raw_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Converts the full AIFrameworkResponse into the streamlined target format.
        """
        # 1. Parse and Validate input
        source = AIFrameworkResponse(**raw_data)
        
        # 2. Construct the target structure
        # We manually pick only the fields required for the target payload
        target_payload = {
            "correlation_id": source.correlation_id,
            "files": [f.model_dump() for f in source.files],
            "user_info": {
                "identity": source.user_info.identity.model_dump()
            }
        }
        
        return target_payload

# --- Usage Example ---
if __name__ == "__main__":
    # This represents the data you provided
    input_payload = {
        "correlation_id": "inject-public-001",
        "status": "SUCCESS",
        "result_type": "files",
        "user_info": {
            "identity": {
                "user_id": "A101",
                "tenant_id": "DSAI1000",
                "name": "Haripriya",
                "email": "haripriya@gmail.com"
            }
        },
        "files": [
            {
                "file_name": "resume_haripriya.pdf",
                "file_type": "pdf",
                "size": 204800,
                "access_level": "private",
                "storage_provider_id": "internal_storage",
                "file_path": "D:/data/uploads/Haripriya_Sreekutty_Python.pdf"
            }
        ]
    }

    adapted_data = PayloadAdapter.transform(input_payload)
    
    import json
    print(json.dumps(adapted_data, indent=2))