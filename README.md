```markdown
```
# DumE Customer Support Email Agent

An autonomous AI email agent built for **DumE**, a Bluetooth audio device store. The agent reads incoming customer emails, retrieves relevant information from a relational database (MySQL) and a vector knowledge base (ChromaDB), applies business guardrails, and drafts professional email responses. It also intelligently filters out spam and abusive emails without generating a reply.

---

## 1. Database Setup (CRITICAL FIRST STEP)

To ensure a frictionless setup and provide evaluators with a consistent testing environment, **this project includes a pre-configured SQL dump file**. 

Using the dump file (`dume_support_dump.sql`) is highly recommended over manual setup because it automatically creates the database schema, establishes foreign key relationships, and pre-populates the database with 6 customers, their order histories, and 8 diverse test emails (including legitimate queries, expired warranty claims, angry customers, and spam).

### How to import the database:
1. Ensure MySQL is installed and running on your machine.
2. Open your terminal or command prompt.
3. Run the following command (you will be prompted for your MySQL root password):
   ```bash
   mysql -u root -p < dume_support_dump.sql
   ```
4. Verify the import by logging into MySQL and checking the tables:
   ```sql
   USE dume_support;
   SHOW TABLES; -- Should show: customer, inbox, order_info, outbox, reply_log
   SELECT * FROM inbox; -- Should show 8 pre-loaded test emails
   ```

*(Note: If you prefer to build from scratch, you can run `python setup_database.py` and manually execute the INSERT queries, but the dump file is the intended method).*

---

## 2. Environment Setup

Create a `.env` file in the root directory and add the following variables:

```env
# Google Gemini API Key (Get from Google AI Studio)
GOOGLE_API_KEY=your_gemini_api_key_here

# MySQL Password
MYSQL_PASS=your_mysql_root_password

# LangSmith Tracing (Free tier at smith.langchain.com)
LANGCHAIN_TRACING_V2=true
LANGCHAIN_ENDPOINT=https://api.smith.langchain.com
LANGCHAIN_API_KEY=your_langsmith_api_key_here
LANGCHAIN_PROJECT=dume_email_agent
```

---

## 3. Installation

Install the required Python dependencies:

```bash
pip install langchain langchain-google-genai langchain-chroma langgraph mysql-connector-python python-dotenv pydantic
```

---

## 4. How to Run

1. **Initialize the Knowledge Base:** 
   On the first run, the agent will automatically read `dumE_FAQ.txt` and embed it into a local ChromaDB vector store. (Subsequent runs will load it instantly).
2. **Start the Agent Worker:**
   ```bash
   python agent.py
   ```
   The agent will connect to MySQL, fetch the first `unread` email (status=0), process it through the LLM, write the response to the `outbox` (or `reply_log` if spam), and mark the email as `processed` (status=1). It will loop until all unread emails are processed.

---

## 5. Architecture & Task Components

This project is explicitly designed to satisfy the 9 core components of an advanced AI Agent:

### 1. Planning
The system prompt forces the LLM to analyze the email context and decide *which* tools are necessary before taking action, preventing unnecessary API calls.

### 2. Skills
The agent acts as a Tier-1 Customer Support Representative, capable of technical troubleshooting, order tracking, warranty verification, and professional email drafting.

### 3. Orchestration
The `while` loop in `agent.py` acts as the orchestrator, continuously polling the MySQL `inbox` for unread events, passing them to the ReAct agent, and handling the database state updates.

### 4. Observability
The system maintains a `reply_log` table that tracks the outcome of every processed email (e.g., `response=1` for replied, `response=0` for spam/ignored), providing a clear audit trail of agent actions.

### 5. Tools
The agent has access to 5 distinct tools:
* `searchStoreFAQ`: RAG-based retrieval from ChromaDB for manuals and FAQs.
* `getCustomerOrderInfo`: Looks up the internal customer ID via email then fetches order status, product, and warranty details.
* `previousCustomer`: Retrieves past email threads for context.

### 6. Memory
Instead of relying on fragile in-memory chat history, the agent uses the `previousCustomer` tool to query the `inbox` and `outbox` tables.

### 7. Tracing
Integrated with **LangSmith**. Every LLM thought, tool call, and tool output is visually traced. Evaluators can inspect the exact reasoning path the agent took for any specific email via the LangSmith dashboard.

### 8. Guardrails
* **Structured Output:** Uses Pydantic (`EmailReply`) to force the LLM to output `subject=None` and `response=None` if it detects spam, preventing the `reply_email` tool from being triggered.
* **Business Logic:** The system prompt strictly forbids the agent from promising refunds if the `getCustomerOrderInfo` tool returns `warranty=0`.
* **Tone:** Enforces a professional sign-off and prevents the leaking of internal SQL queries or database IDs to the customer.

### 9. Evaluation
The pre-populated `dume_support_dump.sql` acts as an evaluation dataset. It contains:
* Simple FAQ, User guide and Troubleshooting queries (Tests RAG)
* Order tracking requests (Tests DB Tools)
* Expired warranty claims (Tests Business Guardrails)
* Abusive/Crypto spam (Tests Spam Guardrails & Structured Output)
Evaluators can simply check the `outbox` and `reply_log` tables after running the script to verify a 100% accuracy rate on the test suite.

---

## 6. Project Structure

```text
├── agent.py                 # Main orchestration loop & LangGraph agent definition
├── tools.py                 # MySQL and RAG tool definitions for the agent
├── vectorization.py         # ChromaDB embedding and retrieval logic
├── mailbox.py        # (Optional) Python script to "send mail" to the inbox table, run simultaneously in another terminal.
├── dume_support_dump.sql    # REQUIRED: Pre-configured DB with schema and test data
├── dumE_FAQ.txt             # Knowledge base text file for RAG
├── .env                     # Environment variables (API keys, DB credentials)
└── README.md                # Project documentation
```
> **⚠️ Disclaimer:** "DumE" is a completely fictional entity created solely for the purpose of this portfolio project. This repository is for educational and demonstration purposes only.
```
