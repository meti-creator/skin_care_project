messages = [
    {
        "channel_id": 1001,
        "message_id": 150,
        "text": "the best cerave cleanser , price 1500 birr",

    },
    {
        "channel_id": 1002,
        "message_id": 151,
        "text": "great for sensitive skin! sunblock price 2000 birr",
    },
    {
        "channel_id": 1001,
        "message_id": 152,
        "text": "moisturizer for dry skin! price 2500 birr",
    }
]

seen = set()

for message in messages:
    unique_key = (
        message["channel_id"],
        message["message_id"]
    )

    if unique_key in seen:
        print("Duplicate detected:", unique_key)
        continue

    seen.add(unique_key)

    print("Unique key:", unique_key)
    print("Description:", message["text"])
    print("-" * 40) 
