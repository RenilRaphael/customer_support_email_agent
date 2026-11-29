from langchain.tools import tool
from dotenv import load_dotenv
import os, mysql.connector,vectorization

retriever = vectorization.load_vector()
load_dotenv()

@tool('previousCustomer', description="Use this tool to retreive previous conversations with customer.")
def previousCustomer(email:str):
    try:
        conn = mysql.connector.connect(
            host = "localhost",
            user = "root",
            password = os.getenv("MYSQL_PASS"),
            database = "dume_support"
        )
        cursor = conn.cursor()
        cursor.execute("""
    SELECT i.body, o.response 
    FROM inbox i 
    JOIN outbox o ON i.id = o.inbox_id 
    WHERE i.email = %s
""", (email,))
        rows = cursor.fetchall()
        if rows:
            return rows
        else:
            return f"New customer"
    except:
        return f"New customer"
    finally:
        cursor.close()
        conn.close()

@tool('searchStoreFAQ', description="Searches the store's knowledge base to answer common questions about products, troubleshooting, or warranty.")
def searchStoreFAQ(query:str):
    relevant_docs = retriever.invoke(query)
    context = "\n\n".join([doc.page_content for doc in relevant_docs])
    return f"Here is the exact information retrieved from the stores kb:\n\n{context}"



@tool("getCustomerOrderInfo", description="Use this tool when the customer mentions an order, delivery, warranty, etc of a product they purchased/own. It retrieves their customer ID, order status, and warranty details.")
def getCustomerOrderInfo(email: str):
    """
    Retrieves customer ID, order status, and warranty details for a given email. If warranty = 0, it means warranty has expired.
    """
    try:
        conn = mysql.connector.connect(
            host="localhost",
            user="root",
            password=os.getenv("MYSQL_PASS"),
            database="dume_support"
        )
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT customer_id FROM customer WHERE email = %s", (email,))
        customer = cursor.fetchone()
        if not customer:
            cursor.close()
            conn.close()
            return "Customer not found in database."
        
        customer_id = customer['customer_id']
        cursor.execute(
            "SELECT product_name, status, warranty FROM order_info WHERE customer_id = %s", 
            (customer_id,)
        )
        orders = cursor.fetchall()
        cursor.close()
        conn.close()
        
        if orders:
            return f"Customer ID: {customer_id}\nOrders: {orders}"
        else:
            return f"Customer ID: {customer_id}\nNo orders found."
            
    except Exception as e:
        return f"Database error: {e}"

def reply_email(inbox_id,subject,response = None):
    try:
        conn = mysql.connector.connect(
        host = "localhost",
        user = "root",
        password = os.getenv("MYSQL_PASS"),
        database = "dume_support"
        )
        cursor = conn.cursor()
        if response == None:
            sql_query = """
                                INSERT INTO reply_log (inbox_id, response, reason) 
                                VALUES (%s, %s, %s)
                            """
            response = 0
            reason = "SPAM"
            values = (inbox_id, response, reason)
            cursor.execute(sql_query, values)
            conn.commit()
        else:
            sql_query = """
                        INSERT INTO outbox (inbox_id, subject, response) 
                        VALUES (%s, %s, %s)
                    """
            values = (inbox_id, subject, response)
            cursor.execute(sql_query, values)
            conn.commit()
            sql_query = """
                        INSERT INTO reply_log (inbox_id, response) 
                        VALUES (%s, %s)
                    """
            values = (inbox_id, 1)
            cursor.execute(sql_query, values)
            conn.commit()
    except mysql.connector.Error as err:
        print(f"Database error occurred: {err}")
    finally:
        cursor.close()
        conn.close()
