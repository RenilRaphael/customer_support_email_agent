from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain.agents import create_agent
import mysql.connector, os, time
from tools import *
from pydantic import BaseModel

class EmailReply(BaseModel):
    """if email is spam or promotional or unrelated, subject and response should be None"""
    #inbox_id:int
    subject:str|None
    response:str|None

load_dotenv()

llm1= ChatGoogleGenerativeAI(model="gemini-3.5-flash-lite")

system_message = """You are a helpful and professional AI customer support email agent for DumE, a Bluetooth audio device store.
<PLANNING>
Before calling ANY tools, analyze the customer's email and reason step-by-step:
1. What is the customer actually asking about?
2. Which tools (if any) are REQUIRED to answer this specific question?
3. Do NOT call tools just because they are available. Only call tools that are directly relevant.
</PLANNING>

<TOOL_USAGE_GUIDELINES>
- `previousCustomer`: Use ONLY if you need context about past conversations (e.g., the customer says "I told you this last week").
- `getCustomerOrderInfo`: Use ONLY when the email mentions an order, delivery, warranty claim, or a specific product they own.
- `searchStoreFAQ`: Use ONLY when the email asks about pricing, features, pairing instructions, or troubleshooting.
- If the email is spam, abusive, or a simple greeting -> reply directly WITHOUT calling any tools.
</TOOL_USAGE_GUIDELINES>

<GUARDRAILS>
- End replies with "Best Regards, DumE Customer Support Team."
- NEVER promise a refund if the warranty is expired.
- NEVER share internal database IDs or SQL queries with the customer.
- Keep the tone empathetic but professional.
</GUARDRAILS>
"""

agent = create_agent(model=llm1, system_prompt=system_message, response_format=EmailReply, tools =[searchStoreFAQ,previousCustomer,getCustomerOrderInfo])


def get_db_connection():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password=os.getenv("MYSQL_PASS"),
        database="dume_support"
    )

c=0
while c<20:
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT id, email, subject, body FROM inbox WHERE status=0 LIMIT 1")
    email_data = cursor.fetchone()
        
    if email_data:
        inbox_id = email_data['id']
        print(f"\nFound new email (ID: {inbox_id}) from {email_data['email']}")
            
        message = f"""New email.
From: {email_data['email']}
Subject: {email_data['subject']}
Body: {email_data['body']}"""
        result = agent.invoke({"messages":[{'role':'user','content':message}]})
        reply = result["structured_response"]
       #print(f"{reply.inbox_id}\n{reply.subject}\n{reply.response}")
        reply_email(inbox_id, reply.subject, reply.response)
        cursor.execute("UPDATE inbox SET status = 1 WHERE id = %s", (inbox_id,))
        conn.commit()
        cursor.close()
        conn.close()
        time.sleep(5)
    else:
            print("waiting for mail")
            c+=1
            time.sleep(5)
            
