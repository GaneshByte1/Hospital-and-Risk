"""
MedRisk AI — AI Copilot Chat Widget
Floating chat panel for all dashboard pages.
"""
import streamlit as st
import requests

API_URL = "http://127.0.0.1:8000"


def render_copilot_widget(patient_context: dict = None):
    """
    Render the AI Copilot chat widget.
    
    Args:
        patient_context: Optional dict with current patient data for context injection
    """
    # Initialize chat history in session state
    if "copilot_history" not in st.session_state:
        st.session_state.copilot_history = []

    with st.expander("🤖 **MedRisk AI Copilot**", expanded=False):
        # Context indicator
        if patient_context:
            patient_name = patient_context.get("patient", {}).get("name", "Unknown")
            st.markdown(f"""
            <div style="background: #1a237e33; border: 1px solid #1a237e; border-radius: 8px; 
                        padding: 8px 12px; margin-bottom: 10px; font-size: 12px; color: #90caf9;">
                📋 Context: <strong>{patient_name}</strong> — Patient data auto-injected
            </div>
            """, unsafe_allow_html=True)

        # Suggested prompts
        st.markdown("##### 💡 Quick Prompts")
        prompt_cols = st.columns(2)

        suggested_prompts = []
        if patient_context:
            suggested_prompts = [
                "Summarize this patient's condition",
                "Why was this patient marked high risk?",
                "What does the SHAP explanation mean?",
                "Suggest next steps for this patient",
            ]
        else:
            suggested_prompts = [
                "What does SpO2 below 90 mean?",
                "Explain the Shock Index",
                "What are signs of sepsis?",
                "Which doctor has the lightest load?",
            ]

        for i, prompt in enumerate(suggested_prompts):
            col = prompt_cols[i % 2]
            with col:
                if st.button(f"💬 {prompt}", key=f"copilot_prompt_{i}", use_container_width=True):
                    _send_copilot_query(prompt, patient_context)

        # Chat input
        st.markdown("---")
        user_query = st.text_input(
            "Ask the Copilot...",
            key="copilot_input",
            placeholder="Type your question here...",
        )

        if st.button("Send", key="copilot_send", type="primary", use_container_width=True):
            if user_query:
                _send_copilot_query(user_query, patient_context)

        # Display chat history
        if st.session_state.copilot_history:
            st.markdown("---")
            st.markdown("##### 💬 Conversation")
            for i, msg in enumerate(reversed(st.session_state.copilot_history[-5:])):
                # User message
                st.markdown(f"""
                <div style="background: #1a237e; border-radius: 12px 12px 4px 12px; 
                            padding: 10px 14px; margin: 6px 0; margin-left: 40px;">
                    <div style="font-size: 11px; color: #90caf9; margin-bottom: 4px;">You</div>
                    <div style="color: #e0e0e0; font-size: 14px;">{msg['query']}</div>
                </div>
                """, unsafe_allow_html=True)

                # Copilot response
                source_color = "#4CAF50" if msg.get("source_tag") == "[Patient Data]" else "#2196F3"
                source_tag = msg.get("source_tag", "")
                st.markdown(f"""
                <div style="background: #1e1e2e; border-radius: 12px 12px 12px 4px; 
                            padding: 10px 14px; margin: 6px 0; margin-right: 40px;
                            border-left: 3px solid {source_color};">
                    <div style="display: flex; justify-content: space-between; margin-bottom: 4px;">
                        <span style="font-size: 11px; color: #b0bec5;">🤖 MedRisk Copilot</span>
                        <span style="font-size: 10px; color: {source_color}; font-weight: 600;">{source_tag}</span>
                    </div>
                    <div style="color: #e0e0e0; font-size: 14px; line-height: 1.5;">{msg['response']}</div>
                </div>
                """, unsafe_allow_html=True)

            if st.button("🗑️ Clear History", key="copilot_clear"):
                st.session_state.copilot_history = []
                st.rerun()


def _send_copilot_query(query: str, patient_context: dict = None):
    """Send a query to the Copilot API."""
    try:
        patient_id = None
        if patient_context and "patient" in patient_context:
            patient_id = patient_context["patient"].get("id")

        response = requests.post(
            f"{API_URL}/api/copilot/chat",
            json={"query": query, "patient_id": patient_id},
            timeout=30,
        )

        if response.status_code == 200:
            data = response.json()
            st.session_state.copilot_history.append({
                "query": query,
                "response": data.get("response", "No response"),
                "source_tag": data.get("source_tag", ""),
                "model": data.get("model", "unknown"),
            })
        else:
            st.session_state.copilot_history.append({
                "query": query,
                "response": f"Error: API returned status {response.status_code}",
                "source_tag": "[Error]",
            })
    except requests.exceptions.ConnectionError:
        st.session_state.copilot_history.append({
            "query": query,
            "response": "⚠️ Cannot connect to the backend API. Make sure the FastAPI server is running on port 8000.",
            "source_tag": "[Offline]",
        })
    except Exception as e:
        st.session_state.copilot_history.append({
            "query": query,
            "response": f"Error: {str(e)}",
            "source_tag": "[Error]",
        })

    st.rerun()
