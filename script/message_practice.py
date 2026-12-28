import sqlite3


conn = sqlite3.connect('messages.db')
c = conn.cursor()

c.execute('''CREATE TABLE IF NOT EXISTS messages
             (channel_id INTEGER, message_id INTEGER, text TEXT ,PRIMARY KEY (channel_id, message_id))''')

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
conn = sqlite3.connect('messages.db')
c = conn.cursor()

c.execute("""
    CREATE TABLE IF NOT EXISTS messages (
        channel_id INTEGER NOT NULL,
        message_id INTEGER NOT NULL,
        text TEXT,
        PRIMARY KEY (channel_id, message_id)
    )
""")
for message in messages:
    c.execute("""
        INSERT INTO messages (
            channel_id,
            message_id,
            text
        )
        VALUES (?, ?, ?)
        ON CONFLICT(channel_id, message_id)
        DO NOTHING
    """, (
        message["channel_id"],
        message["message_id"],
        message["text"]
    ))

conn.commit()

