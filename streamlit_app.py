import uuid
from typing import Any, Dict
import pandas as pd
import streamlit as st

from graph import app as langgraph_app
from pdf_generator import generate_pdf_report

st.set_page_config(
    page_title="A1 Startup Strategy Advisor",
    page_icon="🚀",
    layout="wide",
    initial_sidebar_state="expanded",
)


def as_dict(obj: Any) -> Dict[str, Any]:
    """Convert Pydantic models or dict-like objects into a plain dictionary."""
    if obj is None:
        return {}
    if isinstance(obj, dict):
        return obj
    if hasattr(obj, "model_dump"):
        return obj.model_dump()
    return {}


def is_limit_message(text: str) -> bool:
    """Check whether a message indicates a token, quota, or rate limit."""
    low = (text or "").lower()
    return any(
        token in low
        for token in [
            "hit token limit",
            "429",
            "quota",
            "rate limit",
            "ratelimit",
            "resource_exhausted",
            "resource exhausted",
            "too many requests",
        ]
    )


# --- Session State Initialization ---
if "thread_id" not in st.session_state:
    st.session_state.thread_id = str(uuid.uuid4())
if "agent_outputs" not in st.session_state:
    st.session_state.agent_outputs = {}
if "execution_status" not in st.session_state:
    st.session_state.execution_status = "idle"  # idle, running, awaiting_approval, completed
if "final_report" not in st.session_state:
    st.session_state.final_report = None


# --- Preset Ideas Catalog ---
PRESET_IDEAS = {
    "Select a preset or enter custom...": {
        "idea": "",
        "audience": "",
    },
    "⚖️ B2B LegalTech Assistant": {
        "idea": (
            "An AI-powered platform for solo practitioners and boutique law firms that "
            "automates client onboarding, document intake, and initial contract research "
            "to save attorneys 15+ hours per week."
        ),
        "audience": "Boutique law firms & solo attorneys (1-10 lawyers)",
    },
    "🩺 HealthTech Clinic Intake": {
        "idea": (
            "An automated patient intake and follow-up messaging platform using smart SMS "
            "reminders to reduce patient no-shows for dental and specialty medical clinics."
        ),
        "audience": "Independent dental and dermatology practices",
    },
    "🎓 EdTech STEM Micro-Learning": {
        "idea": (
            "An AI micro-learning app for engineering students that converts dense textbook "
            "chapters into daily 5-minute interactive quizzes and visual memory flashcards."
        ),
        "audience": "Undergraduate STEM university students",
    },
    "🥦 Food Logistics & Waste Reduction": {
        "idea": (
            "A B2B marketplace connecting local grocery stores with food banks and commercial "
            "surplus buyers to automatically re-route near-expiry food items."
        ),
        "audience": "Regional grocery chains & commercial food distributors",
    },
}


# --- Sidebar Setup ---
with st.sidebar:
    st.title("⚙️ Control Panel")
    st.markdown("**Multi-Agent Advisor System**")
    st.info(f"**Session ID:**\n`{st.session_state.thread_id[:8]}...`")

    if st.button("🔄 Reset Session", use_container_width=True):
        st.session_state.thread_id = str(uuid.uuid4())
        st.session_state.agent_outputs = {}
        st.session_state.execution_status = "idle"
        st.session_state.final_report = None
        st.rerun()

    st.markdown("---")
    st.markdown("### 🤖 Agent Pipeline")
    agents = [
        "1. Idea Validation Agent",
        "2. Market Research Agent (RAG)",
        "3. Competitor Analysis Agent",
        "4. Business Model Agent",
        "5. Financial Planning Agent",
        "6. Investor Pitch Agent",
    ]
    for agent in agents:
        st.caption(f"✓ {agent}")


# --- Header & Input Form ---
st.title("🚀 A1 Startup Strategy Advisor")
st.markdown(
    "Transform your startup concept into an investor-ready business strategy "
    "through multi-agent collaboration."
)

selected_preset = st.selectbox(
    "💡 Choose a Sample Startup Idea (or select to type custom):",
    list(PRESET_IDEAS.keys()),
)

default_idea = PRESET_IDEAS[selected_preset]["idea"]
default_audience = PRESET_IDEAS[selected_preset]["audience"]

with st.form("startup_input_form"):
    col1, col2 = st.columns([2, 1])
    with col1:
        user_idea = st.text_area(
            "Startup Idea Concept *",
            value=default_idea,
            placeholder="Describe your startup idea, the core problem it solves, and key features...",
            height=120,
        )
    with col2:
        target_audience = st.text_input(
            "Target Audience (Optional)",
            value=default_audience,
            placeholder="E.g., Solo attorneys, small businesses",
        )

    submit_button = st.form_submit_button(
        "⚡ Run Multi-Agent Strategy Analysis",
        use_container_width=True,
    )


# --- Native LangGraph Execution ---
if submit_button and user_idea.strip():
    st.session_state.thread_id = str(uuid.uuid4())
    st.session_state.execution_status = "running"
    st.session_state.agent_outputs = {}
    st.session_state.final_report = None

    progress_bar = st.progress(0, text="Initializing Agent Workflow...")
    status_text = st.empty()

    config = {"configurable": {"thread_id": st.session_state.thread_id}}
    initial_input = {
        "user_idea": user_idea.strip(),
        "target_audience": target_audience.strip() if target_audience else None,
    }

    node_weights = {
        "idea_validation": (16, "1. Idea Validation Agent"),
        "market_research": (33, "2. Market Research Agent (RAG)"),
        "competitor_analysis": (50, "3. Competitor Analysis Agent"),
        "business_model": (66, "4. Business Model Agent"),
        "financial_planning": (83, "5. Financial Planning Agent"),
        "investor_pitch": (100, "6. Investor Pitch Agent"),
    }

    try:
        for event in langgraph_app.stream(initial_input, config=config, stream_mode="updates"):
            for node_name, node_output in event.items():
                if isinstance(node_output, dict):
                    st.session_state.agent_outputs.update(node_output)
                pct, label = node_weights.get(node_name, (100, node_name))
                progress_bar.progress(pct, text=f"✅ Completed: {label}")
                status_text.info(f"Finished `{node_name}` — moving to next step...")

        state_snapshot = langgraph_app.get_state(config)
        st.session_state.agent_outputs = dict(state_snapshot.values)

        if state_snapshot.next and "report_compilation" in state_snapshot.next:
            st.session_state.execution_status = "awaiting_approval"
            progress_bar.progress(100, text="🎉 All 6 Agents Completed. Awaiting Founder Approval.")
            status_text.success(
                "Agents finished execution. Review findings below and click approve to compile final report."
            )
            st.rerun()

    except Exception as e:
        if is_limit_message(str(e)):
            st.warning("hit token limit")
        else:
            st.warning("hit token limit")
        st.session_state.execution_status = "idle"


# --- Friendly Token Limit / Notice Banner ---
errors = st.session_state.agent_outputs.get("error_logs") or []
if errors:
    if any(is_limit_message(str(err)) for err in errors):
        st.warning("hit token limit")
    else:
        for err in errors:
            st.warning(str(err))


# --- Display Agent Dashboard Results (6 Tabs) ---
if st.session_state.agent_outputs:
    st.markdown("---")
    st.subheader("📊 Multi-Agent Intelligence Dashboard")

    tabs = st.tabs([
        "💡 1. Validation",
        "📈 2. Market Research",
        "⚔️ 3. Competitors",
        "🧩 4. Business Model",
        "💰 5. Financials",
        "🎯 6. Investor Pitch",
    ])

    outputs = st.session_state.agent_outputs

    # Tab 1: Idea Validation
    with tabs[0]:
        val = as_dict(outputs.get("validation"))
        if val:
            m1, m2 = st.columns([3, 1])
            with m1:
                st.markdown(f"**Core Problem:** {val.get('problem_statement', 'N/A')}")
                st.markdown(f"**Value Proposition:** {val.get('value_proposition', 'N/A')}")
            with m2:
                st.metric("Feasibility Score", f"{val.get('feasibility_score', 'N/A')}/10")

            st.markdown("**Suggested Concept Enhancements:**")
            for item in val.get("suggested_improvements", []):
                st.markdown(f"- {item}")
        else:
            st.info("Validation data loading...")

    # Tab 2: Market Research (RAG Grounded)
    with tabs[1]:
        mr = as_dict(outputs.get("market_research"))
        if mr:
            c1, c2, c3 = st.columns(3)
            c1.metric("TAM (Total Market)", str(mr.get("tam", "N/A")))
            c2.metric("SAM (Serviceable)", str(mr.get("sam", "N/A")))
            c3.metric("SOM (Obtainable)", str(mr.get("som", "N/A")))

            col_a, col_b = st.columns(2)
            with col_a:
                st.markdown("**Top Market Trends:**")
                for t in mr.get("market_trends", []):
                    st.markdown(f"• {t}")
            with col_b:
                st.markdown("**Unmet Customer Needs:**")
                for n in mr.get("customer_needs", []):
                    st.markdown(f"• {n}")
        else:
            st.info("Market research data loading...")

    # Tab 3: Competitor Analysis & SWOT Grid
    with tabs[2]:
        comp = as_dict(outputs.get("competitor_analysis"))
        if comp:
            st.markdown(f"**Differentiation Strategy:** {comp.get('differentiation_strategy', 'N/A')}")

            st.markdown("#### ⚖️ SWOT Analysis Grid")
            swot = as_dict(comp.get("swot_analysis"))
            s1, s2 = st.columns(2)
            s3, s4 = st.columns(2)

            with s1:
                st.success("**Strengths**\n" + "\n".join([f"- {x}" for x in swot.get("Strengths", [])]))
            with s2:
                st.warning("**Weaknesses**\n" + "\n".join([f"- {x}" for x in swot.get("Weaknesses", [])]))
            with s3:
                st.info("**Opportunities**\n" + "\n".join([f"- {x}" for x in swot.get("Opportunities", [])]))
            with s4:
                st.error("**Threats**\n" + "\n".join([f"- {x}" for x in swot.get("Threats", [])]))
        else:
            st.info("Competitor analysis data loading...")

    # Tab 4: Business Model Canvas
    with tabs[3]:
        bm = as_dict(outputs.get("business_model"))
        if bm:
            st.markdown(f"**Recommended Model:** `{bm.get('recommended_model', 'N/A')}`")
            st.markdown(f"**Pricing Strategy:** {bm.get('pricing_strategy', 'N/A')}")

            st.markdown("#### 📐 Business Model Canvas Highlights")
            bmc = as_dict(bm.get("business_model_canvas"))
            st.json(bmc, expanded=False)
        else:
            st.info("Business model data loading...")

    # Tab 5: Financial Planning & Revenue Chart
    with tabs[4]:
        fin = as_dict(outputs.get("financial_plan"))
        if fin:
            st.metric("Break-Even Horizon", f"Month {fin.get('break_even_month', 'N/A')}")
            forecast = fin.get("revenue_forecast_12m", [])
            if forecast:
                st.markdown("#### 📈 Revenue Projections ($)")
                df_chart = pd.DataFrame({
                    "Month": [f"M{i + 1}" for i in range(len(forecast))],
                    "Revenue": forecast,
                })
                st.line_chart(df_chart, x="Month", y="Revenue")
        else:
            st.info("Financial plan data loading...")

    # Tab 6: Investor Pitch Summary
    with tabs[5]:
        pitch = as_dict(outputs.get("investor_pitch"))
        if pitch:
            st.markdown(f"**Funding Recommendation:**\n{pitch.get('funding_recommendation', 'N/A')}")
            st.markdown("**Executive Summary:**")
            st.info(pitch.get("executive_summary", "N/A"))
        else:
            st.info("Investor pitch data loading...")


# --- Human-in-the-Loop Founder Approval Gate ---
if st.session_state.execution_status == "awaiting_approval":
    st.markdown("---")
    st.warning(
        "✋ **Human Founder Approval Gate**: Review the multi-agent outputs above. "
        "Click below to approve and synthesize the final report."
    )

    if st.button("✅ Approve & Synthesize Report", type="primary", use_container_width=True):
        with st.spinner("Synthesizing Final Strategy Report..."):
            config = {"configurable": {"thread_id": st.session_state.thread_id}}

            for _ in langgraph_app.stream(None, config=config, stream_mode="updates"):
                pass

            final_snapshot = langgraph_app.get_state(config)
            st.session_state.agent_outputs = dict(final_snapshot.values)
            st.session_state.final_report = final_snapshot.values.get("final_report_md")
            st.session_state.execution_status = "completed"
            st.rerun()


# --- Final Strategy Report Display & Export ---
if st.session_state.final_report:
    st.markdown("---")
    st.success("🎉 **Final Startup Strategy Report Ready!**")

    with st.expander("📄 View Complete Strategy Report", expanded=True):
        st.markdown(st.session_state.final_report)

    col_dl1, col_dl2 = st.columns(2)

    with col_dl1:
        st.download_button(
            label="📥 Download Strategy Report (.md)",
            data=st.session_state.final_report,
            file_name=f"startup_strategy_{st.session_state.thread_id[:6]}.md",
            mime="text/markdown",
            use_container_width=True,
        )

    with col_dl2:
        config = {"configurable": {"thread_id": st.session_state.thread_id}}
        state_data = dict(langgraph_app.get_state(config).values)
        pdf_bytes = generate_pdf_report(
            state_data=state_data,
            markdown_report=st.session_state.final_report,
        )

        st.download_button(
            label="📄 Export Investor PDF Report (.pdf)",
            data=pdf_bytes,
            file_name=f"startup_strategy_{st.session_state.thread_id[:6]}.pdf",
            mime="application/pdf",
            use_container_width=True,
        )