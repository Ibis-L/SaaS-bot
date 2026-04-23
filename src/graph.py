from typing import Literal
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver
from pydantic import BaseModel, Field

from src.state import AgentState
from src.schema import IntentClassification
from src.rag import setup_rag
from src.tools import mock_lead_capture

import os
from dotenv import load_dotenv

load_dotenv()

# Initialize LLM
llm = ChatGoogleGenerativeAI(model="gemini-2.0-flash", temperature=0.1)
# Initialize RAG
retriever = setup_rag()

class LeadExtraction(BaseModel):
    name: str = Field(description="The name of the user, empty string if not provided", default="")
    email: str = Field(description="The email of the user, empty string if not provided", default="")
    platform: str = Field(description="The creator platform (e.g. YouTube, Instagram), empty string if not provided", default="")

def classify_intent_node(state: AgentState):
    """Classifies the user intent using structured output."""
    latest_msg = state['messages'][-1].content
    history = "\\n".join([f"{type(m).__name__}: {m.content}" for m in state['messages'][-5:]])
    
    prompt = f"Based on the conversation history:\\n{history}\\n\\nClassify the latest user message: {latest_msg}"
    
    # Use Pydantic schema for tool structured output
    structured_llm = llm.with_structured_output(IntentClassification)
    response = structured_llm.invoke(prompt)
    
    return {"intent": response.intent}

def route_intent(state: AgentState) -> Literal["greeting_node", "rag_node", "lead_node"]:
    intent = state.get("intent", "product_inquiry")
    if intent == "greeting":
        return "greeting_node"
    elif intent == "high_intent":
        return "lead_node"
    else:
        return "rag_node"

def greeting_node(state: AgentState):
    """Handles conversational greetings."""
    sys_msg = SystemMessage(content="You are AutoStream's friendly assistant. The user just greeted you. Keep it brief and friendly.")
    response = llm.invoke([sys_msg] + state['messages'][-3:])
    return {"messages": [response]}

def rag_node(state: AgentState):
    """Handles product inquiries using RAG."""
    latest_msg = state['messages'][-1].content
    docs = retriever.invoke(latest_msg)
    context = "\\n\\n".join([doc.page_content for doc in docs])
    
    sys_msg = SystemMessage(content=f"You are a helpful assistant for AutoStream. Answer the user's question accurately using ONLY the context provided below.\\n\\nContext:\\n{context}")
    response = llm.invoke([sys_msg] + state['messages'][-3:])
    return {"messages": [response]}

def lead_node(state: AgentState):
    """Handles high intent users, extracts details, and triggers tool if complete."""
    # Extract details from history
    history = "\\n".join([f"{type(m).__name__}: {m.content}" for m in state['messages'][-5:]])
    structured_llm = llm.with_structured_output(LeadExtraction)
    extracted = structured_llm.invoke(f"Extract lead details from the conversation history if present. If not found, return empty string.\\n\\n{history}")
    
    # Update state variables
    new_name = extracted.name if extracted.name else state.get("lead_name", "")
    new_email = extracted.email if extracted.email else state.get("lead_email", "")
    new_platform = extracted.platform if extracted.platform else state.get("lead_platform", "")
    
    updates = {
        "lead_name": new_name,
        "lead_email": new_email,
        "lead_platform": new_platform
    }
    
    # Determine missing fields
    missing = []
    if not new_name: missing.append("Name")
    if not new_email: missing.append("Email")
    if not new_platform: missing.append("Creator Platform (like YouTube, Instagram)")
    
    # Retrieve context to answer any latent questions
    latest_msg = state['messages'][-1].content
    docs = retriever.invoke(latest_msg)
    context = "\n\n".join([doc.page_content for doc in docs])

    if missing:
        sys_msg = SystemMessage(content=f"You are AutoStream's helpful sales assistant. Address the user's latest message, use the context below if needed to answer any questions, and then politely ask them to provide their missing details: {', '.join(missing)}.\n\nContext:\n{context}")
        response = llm.invoke([sys_msg] + state['messages'][-3:])
        updates["messages"] = [response]
    else:
        # We have everything, mock tool call
        mock_lead_capture(new_name, new_email, new_platform)
        updates["tool_triggered"] = True
        sys_msg = SystemMessage(content=f"You are AutoStream's helpful sales assistant. Address the user's latest message, use the context below if needed, and inform them that their details have been fully captured and our team will be in touch shortly to finalize their preferred plan.\n\nContext:\n{context}")
        response = llm.invoke([sys_msg] + state['messages'][-3:])
        updates["messages"] = [response]
        
    return updates

# Build Graph
workflow = StateGraph(AgentState)

workflow.add_node("classify", classify_intent_node)
workflow.add_node("greeting_node", greeting_node)
workflow.add_node("rag_node", rag_node)
workflow.add_node("lead_node", lead_node)

workflow.add_edge(START, "classify")
workflow.add_conditional_edges("classify", route_intent)
workflow.add_edge("greeting_node", END)
workflow.add_edge("rag_node", END)
workflow.add_edge("lead_node", END)

# Use memory to maintain state across turns
memory = MemorySaver()
app_graph = workflow.compile(checkpointer=memory)
