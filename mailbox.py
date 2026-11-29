import mysql.connector
import os
from dotenv import load_dotenv

load_dotenv()

def get_db_connection():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password=os.getenv("MYSQL_PASS"),
        database="dume_support"
    )

def add_email_to_inbox():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    print("--- DumE Email ---")
    print("Type 'quit' at the email prompt to exit.\n")
    
    while True:
        email = input("From (email address): ")
        if email.lower() == 'quit': 
            break
            
        subject = input("Subject: ")
        print("Body (press Enter on an empty line to finish):")
        lines = []
        while True:
            line = input()
            if not line: 
                break
            lines.append(line)
        body = "\n".join(lines)
        
        try:
            cursor.execute(
                "INSERT INTO inbox (email, subject, body, status) VALUES (%s, %s, %s, 0)",
                (email, subject, body)
            )
            conn.commit()
            print(f"Email from {email} added to inbox!\n")
        except Exception as e:
            print(f"Database Error: {e}\n")
            
    cursor.close()
    conn.close()

if __name__ == "__main__":
    add_email_to_inbox()