#!/usr/bin/env python3
"""
Netlify serverless function that wraps ArkmClient.balances().

Called via redirect: /api/balances/:entity  →  /.netlify/functions/balances?entity=:splat
"""

import json
import sys
import os

# Add the project root to sys.path so we can import arkm_client
_project_root = os.path.realpath(os.path.join(os.path.dirname(__file__), "../.."))
if _project_root not in sys.path:
    sys.path.insert(0, _project_root)

from arkm_client import ArkmClient

client = ArkmClient()


def handler(event, context):
    """
    Netlify Python function handler.
    event["queryStringParameters"] contains the query params.
    """
    headers = {
        "Access-Control-Allow-Origin": "*",
        "Access-Control-Allow-Headers": "Content-Type",
        "Access-Control-Allow-Methods": "GET, OPTIONS",
        "Content-Type": "application/json",
    }

    # Handle preflight CORS
    if event.get("httpMethod") == "OPTIONS":
        return {"statusCode": 204, "headers": headers, "body": ""}

    # Get entity name from query string
    params = event.get("queryStringParameters") or {}
    entity = params.get("entity", "").strip()

    if not entity:
        return {
            "statusCode": 400,
            "headers": headers,
            "body": json.dumps({"error": "Missing entity name"}),
        }

    try:
        data = client.balances(entity)
        # Extract only the "balances" field, same as the frontend expects
        balances = data.get("balances", data)
        return {
            "statusCode": 200,
            "headers": headers,
            "body": json.dumps(balances, indent=2),
        }
    except Exception as e:
        return {
            "statusCode": 502,
            "headers": headers,
            "body": json.dumps({"error": f"Arkham API error: {str(e)}"}),
        }

