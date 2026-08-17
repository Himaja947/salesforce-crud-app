from typing import Dict, Any

import requests
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from auth import router as auth_router
from session import session_data


# ============================================================
# FASTAPI APP
# ============================================================

app = FastAPI(
    title="Salesforce CRUD API",
    description="CRUD operations for Salesforce standard objects",
    version="1.0.0"
)


# ============================================================
# CORS
# ============================================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:5500",
        "http://localhost:5500",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================================
# AUTH ROUTES
# ============================================================

app.include_router(auth_router)


# ============================================================
# SALESFORCE API VERSION
# ============================================================

SALESFORCE_API_VERSION = "v65.0"


# ============================================================
# OBJECT CONFIGURATION
# ============================================================

OBJECT_CONFIG = {

    "Account": {
        "fields": [
            "Id",
            "Name",
            "Phone",
            "Industry",
            "Website",
            "Type",
        ],
        "create_fields": [
            "Name",
            "Phone",
            "Industry",
            "Website",
            "Type",
        ],
    },

    "Opportunity": {
        "fields": [
            "Id",
            "Name",
            "Amount",
            "StageName",
            "CloseDate",
            "Probability",
        ],
        "create_fields": [
            "Name",
            "Amount",
            "StageName",
            "CloseDate",
            "Probability",
        ],
    },

    "Lead": {
        "fields": [
            "Id",
            "FirstName",
            "LastName",
            "Company",
            "Email",
            "Phone",
            "Status",
        ],
        "create_fields": [
            "FirstName",
            "LastName",
            "Company",
            "Email",
            "Phone",
            "Status",
        ],
    },

    "Contact": {
        "fields": [
            "Id",
            "FirstName",
            "LastName",
            "Email",
            "Phone",
            "Title",
            "Department",
        ],
        "create_fields": [
            "FirstName",
            "LastName",
            "Email",
            "Phone",
            "Title",
            "Department",
        ],
    },

    "Case": {
        "fields": [
            "Id",
            "CaseNumber",
            "Subject",
            "Status",
            "Priority",
            "Origin",
            "Description",
        ],
        "create_fields": [
            "Subject",
            "Status",
            "Priority",
            "Origin",
            "Description",
        ],
    },
}


# ============================================================
# VALIDATE OBJECT
# ============================================================

def validate_object(object_name: str):

    if object_name not in OBJECT_CONFIG:

        raise HTTPException(
            status_code=400,
            detail=(
                f"Unsupported Salesforce object: "
                f"{object_name}. "
                f"Allowed objects: "
                f"{', '.join(OBJECT_CONFIG.keys())}"
            ),
        )


# ============================================================
# GET SALESFORCE SESSION
# ============================================================

def get_salesforce_session():

    access_token = session_data.get(
        "access_token"
    )

    instance_url = session_data.get(
        "instance_url"
    )


    if not access_token or not instance_url:

        raise HTTPException(
            status_code=401,
            detail=(
                "Salesforce authentication required. "
                "Please login again."
            ),
        )


    return access_token, instance_url


# ============================================================
# SALESFORCE HEADERS
# ============================================================

def get_headers():

    access_token, _ = get_salesforce_session()

    return {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json",
    }


# ============================================================
# SALESFORCE BASE URL
# ============================================================

def get_base_url():

    _, instance_url = get_salesforce_session()

    return (
        f"{instance_url}"
        f"/services/data/{SALESFORCE_API_VERSION}"
    )


# ============================================================
# HOME
# ============================================================

@app.get("/")
def root():

    return {
        "message": "Salesforce CRUD API is running",
        "supported_objects": list(
            OBJECT_CONFIG.keys()
        ),
    }


# ============================================================
# GET SUPPORTED OBJECTS
# ============================================================

@app.get("/api/objects")
def get_objects():

    return {
        "objects": [
            {
                "name": object_name,
                "fields": config["fields"],
            }
            for object_name, config
            in OBJECT_CONFIG.items()
        ]
    }


# ============================================================
# GET OBJECT FIELDS
# ============================================================

@app.get("/api/{object_name}/fields")
def get_object_fields(
    object_name: str
):

    validate_object(object_name)

    return {
        "object": object_name,
        "fields": OBJECT_CONFIG[
            object_name
        ]["fields"],
    }


# ============================================================
# GET RECORDS
#
# Example:
#
# /api/Account?offset=0&limit=20
# /api/Account?offset=20&limit=20
# /api/Lead?offset=40&limit=20
#
# ============================================================

@app.get("/api/{object_name}")
def get_records(
    object_name: str,
    offset: int = Query(
        default=0,
        ge=0
    ),
    limit: int = Query(
        default=20,
        ge=1,
        le=20
    ),
):

    validate_object(object_name)

    access_token, instance_url = (
        get_salesforce_session()
    )


    fields = OBJECT_CONFIG[
        object_name
    ]["fields"]


    field_string = ", ".join(fields)


    # Salesforce SOQL
    query = (
        f"SELECT {field_string} "
        f"FROM {object_name} "
        f"ORDER BY CreatedDate DESC "
        f"LIMIT {limit} "
        f"OFFSET {offset}"
    )


    url = (
        f"{instance_url}"
        f"/services/data/"
        f"{SALESFORCE_API_VERSION}"
        f"/query"
    )


    try:

        response = requests.get(
            url,
            headers={
                "Authorization":
                    f"Bearer {access_token}"
            },
            params={
                "q": query
            },
            timeout=30,
        )

    except requests.RequestException as exc:

        raise HTTPException(
            status_code=500,
            detail=(
                "Could not connect to Salesforce: "
                f"{str(exc)}"
            ),
        )


    # Salesforce authentication expired
    if response.status_code == 401:

        raise HTTPException(
            status_code=401,
            detail="Salesforce session expired",
        )


    if response.status_code != 200:

        try:
            error_details = response.json()
        except Exception:
            error_details = response.text

        raise HTTPException(
            status_code=response.status_code,
            detail=error_details,
        )


    data = response.json()


    records = data.get(
        "records",
        []
    )


    return {
        "object": object_name,
        "records": records,
        "count": len(records),
        "offset": offset,
        "limit": limit,
        "has_more": len(records) == limit,
    }


# ============================================================
# GET SINGLE RECORD
#
# Example:
#
# GET /api/Account/001xxxxxxxxxxxx
#
# ============================================================

@app.get("/api/{object_name}/{record_id}")
def get_record(
    object_name: str,
    record_id: str
):

    validate_object(object_name)

    access_token, instance_url = (
        get_salesforce_session()
    )


    fields = OBJECT_CONFIG[
        object_name
    ]["fields"]


    field_string = ", ".join(fields)


    query = (
        f"SELECT {field_string} "
        f"FROM {object_name} "
        f"WHERE Id = '{record_id}' "
        f"LIMIT 1"
    )


    url = (
        f"{instance_url}"
        f"/services/data/"
        f"{SALESFORCE_API_VERSION}"
        f"/query"
    )


    try:

        response = requests.get(
            url,
            headers={
                "Authorization":
                    f"Bearer {access_token}"
            },
            params={
                "q": query
            },
            timeout=30,
        )

    except requests.RequestException as exc:

        raise HTTPException(
            status_code=500,
            detail=str(exc),
        )


    if response.status_code == 401:

        raise HTTPException(
            status_code=401,
            detail="Salesforce session expired",
        )


    if response.status_code != 200:

        try:
            details = response.json()
        except Exception:
            details = response.text

        raise HTTPException(
            status_code=response.status_code,
            detail=details,
        )


    data = response.json()

    records = data.get(
        "records",
        []
    )


    if not records:

        raise HTTPException(
            status_code=404,
            detail="Record not found",
        )


    return records[0]


# ============================================================
# CREATE RECORD
#
# POST /api/Account
#
# Body:
#
# {
#   "data": {
#       "Name": "Test Account",
#       "Phone": "9876543210",
#       "Industry": "Technology"
#   }
# }
#
# ============================================================

@app.post("/api/{object_name}")
def create_record(
    object_name: str,
    payload: Dict[str, Any]
):

    validate_object(object_name)

    access_token, instance_url = (
        get_salesforce_session()
    )


    data = payload.get(
        "data",
        payload
    )


    if not isinstance(data, dict):

        raise HTTPException(
            status_code=400,
            detail="Request data must be an object",
        )


    allowed_fields = OBJECT_CONFIG[
        object_name
    ]["create_fields"]


    # Keep only allowed fields
    clean_data = {
        key: value
        for key, value in data.items()
        if key in allowed_fields
        and value not in ("", None)
    }


    if not clean_data:

        raise HTTPException(
            status_code=400,
            detail="No valid fields supplied",
        )


    # Name is required for most objects
    if (
        object_name in [
            "Account",
            "Opportunity",
        ]
        and not clean_data.get("Name")
    ):

        raise HTTPException(
            status_code=400,
            detail="Name is required",
        )


    # Lead requires Company
    if (
        object_name == "Lead"
        and not clean_data.get("Company")
    ):

        raise HTTPException(
            status_code=400,
            detail="Company is required for Lead",
        )


    # Contact requires LastName
    if (
        object_name == "Contact"
        and not clean_data.get("LastName")
    ):

        raise HTTPException(
            status_code=400,
            detail="LastName is required for Contact",
        )


    url = (
        f"{instance_url}"
        f"/services/data/"
        f"{SALESFORCE_API_VERSION}"
        f"/sobjects/"
        f"{object_name}"
    )


    try:

        response = requests.post(
            url,
            headers=get_headers(),
            json=clean_data,
            timeout=30,
        )

    except requests.RequestException as exc:

        raise HTTPException(
            status_code=500,
            detail=str(exc),
        )


    if response.status_code == 401:

        raise HTTPException(
            status_code=401,
            detail="Salesforce session expired",
        )


    if response.status_code not in [
        200,
        201
    ]:

        try:
            details = response.json()
        except Exception:
            details = response.text

        raise HTTPException(
            status_code=response.status_code,
            detail=details,
        )


    result = response.json()


    return {
        "message": (
            f"{object_name} created successfully"
        ),
        "object": object_name,
        "id": result.get("id"),
        "success": result.get(
            "success",
            True
        ),
    }


# ============================================================
# UPDATE RECORD
#
# PATCH /api/Account/{id}
#
# ============================================================

@app.patch("/api/{object_name}/{record_id}")
def update_record(
    object_name: str,
    record_id: str,
    payload: Dict[str, Any]
):

    validate_object(object_name)

    access_token, instance_url = (
        get_salesforce_session()
    )


    data = payload.get(
        "data",
        payload
    )


    if not isinstance(data, dict):

        raise HTTPException(
            status_code=400,
            detail="Request data must be an object",
        )


    allowed_fields = OBJECT_CONFIG[
        object_name
    ]["create_fields"]


    clean_data = {
        key: value
        for key, value in data.items()
        if key in allowed_fields
        and value is not None
    }


    if not clean_data:

        raise HTTPException(
            status_code=400,
            detail="No valid fields supplied",
        )


    url = (
        f"{instance_url}"
        f"/services/data/"
        f"{SALESFORCE_API_VERSION}"
        f"/sobjects/"
        f"{object_name}/"
        f"{record_id}"
    )


    try:

        response = requests.patch(
            url,
            headers=get_headers(),
            json=clean_data,
            timeout=30,
        )

    except requests.RequestException as exc:

        raise HTTPException(
            status_code=500,
            detail=str(exc),
        )


    if response.status_code == 401:

        raise HTTPException(
            status_code=401,
            detail="Salesforce session expired",
        )


    if response.status_code not in [
        200,
        204
    ]:

        try:
            details = response.json()
        except Exception:
            details = response.text

        raise HTTPException(
            status_code=response.status_code,
            detail=details,
        )


    return {
        "message": (
            f"{object_name} updated successfully"
        ),
        "object": object_name,
        "id": record_id,
        "success": True,
    }


# ============================================================
# DELETE RECORD
#
# DELETE /api/Account/{id}
#
# ============================================================

@app.delete("/api/{object_name}/{record_id}")
def delete_record(
    object_name: str,
    record_id: str
):

    validate_object(object_name)

    access_token, instance_url = (
        get_salesforce_session()
    )


    url = (
        f"{instance_url}"
        f"/services/data/"
        f"{SALESFORCE_API_VERSION}"
        f"/sobjects/"
        f"{object_name}/"
        f"{record_id}"
    )


    try:

        response = requests.delete(
            url,
            headers=get_headers(),
            timeout=30,
        )

    except requests.RequestException as exc:

        raise HTTPException(
            status_code=500,
            detail=str(exc),
        )


    if response.status_code == 401:

        raise HTTPException(
            status_code=401,
            detail="Salesforce session expired",
        )


    if response.status_code not in [
        200,
        204
    ]:

        try:
            details = response.json()
        except Exception:
            details = response.text

        raise HTTPException(
            status_code=response.status_code,
            detail=details,
        )


    return {
        "message": (
            f"{object_name} deleted successfully"
        ),
        "object": object_name,
        "id": record_id,
        "success": True,
    }