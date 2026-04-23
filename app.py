from flask import Flask, render_template, request, jsonify
from langchain_core.messages import HumanMessage
from src.graph import app_graph
import os

app = Flask(__name__)

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/chat", methods=["POST"])
def chat():
    data = request.json
    user_message = data.get("message")
    session_id = data.get("session_id", "default_session")
    
    config = {"configurable": {"thread_id": session_id}}
    
    # Input to graph
    inputs = {"messages": [HumanMessage(content=user_message)]}
    
    # Run graph
    try:
        response = app_graph.invoke(inputs, config=config)
        agent_message = response["messages"][-1].content
        
        # Extract text if the LLM returned a list of blocks
        if isinstance(agent_message, list):
            agent_message = "".join([m.get("text", "") if isinstance(m, dict) else str(m) for m in agent_message])
            
        return jsonify({"response": agent_message})
    except Exception as e:
        print(f"Error: {e}")
        return jsonify({"response": "An error occurred while processing your request. Please check the backend."}), 500

if __name__ == "__main__":
    app.run(debug=True, port=5000)
