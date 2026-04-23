# AutoStream Social-to-Lead Agent

An agentic conversational workflow built for AutoStream, designed to detect user intent, answer queries using a RAG-powered knowledge base, and capture high-intent leads automatically.

## How to run the project locally

1. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Environment Setup**:
   Create a `.env` file in the root directory (you can copy `.env.example`) and add your Google Gemini API Key:
   ```env
   GOOGLE_API_KEY=your_gemini_api_key_here
   ```

3. **Run the Application**:
   Start the Flask application:
   ```bash
   python app.py
   ```
   Open your browser and navigate to `http://localhost:5000` to interact with the AutoStream AI.

## Architecture Explanation

This project relies on **LangGraph**, which was chosen over standard LangChain sequential chains or AutoGen because it is purpose-built for stateful, multi-actor applications using cyclic graphical representations. With LangGraph, we enforce explicit flows and guardrails, allowing us to route a user to a specific node based on their intent, guaranteeing that a tool (like Lead Capture) is NEVER prematurely triggered.
We used LangGraph instead because here our workflow is not linear but have a lot of notes whivh work on if and if not so we used it inorder to takle all teh situations.

We use **Gemini 1.5 Flash** due to its fast inference and excellent support for Native Structured Output via Pydantic schemas, essential for robust intent classification and context extraction (Name, Email, Platform). 

**State Management** is handled natively by `LangGraph` using `AgentState` (a `TypedDict`) combined with the `MemorySaver` checkpointer. By persisting the graph state attached to a unique `thread_id` generated per user session, the system efficiently maintains conversation memory spanning multiple interaction turns.
The Graph State serves as the persistent shared memory that coordinates the AutoStream agent's logic across its lifecycle. Central to this is the messages field, which maintains a chronological conversation history to provide the LLM with necessary context. The intent variable acts as a routing signal, updated by the classification node to determine the execution path via conditional edges. For data collection, specialized fields like lead_name, lead_email, and lead_platform store extracted entities; the agent dynamically checks these to identify missing information or trigger a final confirmation. Finally, the tool_triggered boolean serves as a state-based flag, ensuring that external actions like lead capture are only executed once all requirements are met.



## WhatsApp Deployment Strategy

To integrate this agent with WhatsApp using the Meta Cloud API or Twilio, follow this structured deployment workflow:

1. **Webhook Configuration**: Establish a public-facing HTTP POST endpoint (e.g., /webhook) within the Flask application. This serves as the listener for incoming WhatsApp events.

2. **Handshake & Verification**: Implement logic to handle the initial GET request from the provider. Your server must validate the verification token and return the challenge token to authorize the webhook.

3. **Payload Ingestion**: Design the endpoint to parse incoming JSON payloads. Extract the sender’s unique identifier (phone number) and the message content (Body or text).

4. **State Mapping**: Use the `From` phone number as the LangGraph `thread_id`. This correctly binds memory and state entirely to the specific WhatsApp user.

5. **Agent Execution**: Forward the extracted message to the LangGraph invoke function. The graph processes the input within the context of the user's specific thread and generates a response.


6. **Reply**: Make an HTTP POST call back to the WhatsApp Business API `/messages` endpoint with the AI's generated reply string to send it to the user.
