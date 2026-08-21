from benchmark.databases.cognodb import CognoDBClient


def main():
    client = CognoDBClient()

    try:
        connected = client.verify_connection()

        if connected:
            print("✅ Successfully connected to CognoDB")
        else:
            print("❌ Connection test failed")

    finally:
        client.close()


if __name__ == "__main__":
    main()
