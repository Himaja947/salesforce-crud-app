import requests


API_VERSION = "v65.0"


def get_headers(access_token):
    return {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json"
    }


def salesforce_query(
    access_token: str,
    instance_url: str,
    soql: str
):
    url = (
        f"{instance_url}"
        f"/services/data/{API_VERSION}/query"
    )

    response = requests.get(
        url,
        headers=get_headers(access_token),
        params={"q": soql},
        timeout=30
    )

    response.raise_for_status()

    return response.json()


def create_record(
    access_token: str,
    instance_url: str,
    object_name: str,
    data: dict
):
    url = (
        f"{instance_url}"
        f"/services/data/{API_VERSION}"
        f"/sobjects/{object_name}"
    )

    response = requests.post(
        url,
        headers=get_headers(access_token),
        json=data,
        timeout=30
    )

    response.raise_for_status()

    return response.json()


def update_record(
    access_token: str,
    instance_url: str,
    object_name: str,
    record_id: str,
    data: dict
):
    url = (
        f"{instance_url}"
        f"/services/data/{API_VERSION}"
        f"/sobjects/{object_name}"
        f"/{record_id}"
    )

    response = requests.patch(
        url,
        headers=get_headers(access_token),
        json=data,
        timeout=30
    )

    response.raise_for_status()

    return {
        "success": True,
        "message": "Record updated successfully"
    }


def delete_record(
    access_token: str,
    instance_url: str,
    object_name: str,
    record_id: str
):
    url = (
        f"{instance_url}"
        f"/services/data/{API_VERSION}"
        f"/sobjects/{object_name}"
        f"/{record_id}"
    )

    response = requests.delete(
        url,
        headers=get_headers(access_token),
        timeout=30
    )

    response.raise_for_status()

    return {
        "success": True,
        "message": "Record deleted successfully"
    }


def get_record(
    access_token: str,
    instance_url: str,
    object_name: str,
    record_id: str,
    fields: str
):
    url = (
        f"{instance_url}"
        f"/services/data/{API_VERSION}"
        f"/sobjects/{object_name}"
        f"/{record_id}"
    )

    response = requests.get(
        url,
        headers=get_headers(access_token),
        params={"fields": fields},
        timeout=30
    )

    response.raise_for_status()

    return response.json()