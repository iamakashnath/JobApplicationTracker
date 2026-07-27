"""Demo script to fetch data from Arkham API using ArkmClient."""

from arkm_client import ArkmClient
import json


def main():
    client = ArkmClient()
    entity_name = "ethereum"

    print(f"=== Fetching data for entity: {entity_name} ===\n")

    try:
        data = client.balances(entity_name)
        print(f"[balances] OK — {type(data).__name__}")
        print(json.dumps(data, indent=2)[:500])
    except Exception as e:
        print(f"[balances] FAILED: {e}")


if __name__ == "__main__":
    main()

