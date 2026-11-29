from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver
from schemas import AdvisorState
from nodes import (
    idea_validation_node,
    market_research_node,
    competitor_analysis_node,
    business_model_node,
    financial_planning_node,
    investor_pitch_node,
    report_compilation_node,
)

# Instantiate StateGraph with shared state model
workflow = StateGraph(AdvisorState)

# 1. Add all Agent Nodes
workflow.add_node("idea_validation", idea_validation_node)
workflow.add_node("market_research", market_research_node)
workflow.add_node("competitor_analysis", competitor_analysis_node)
workflow.add_node("business_model", business_model_node)
workflow.add_node("financial_planning", financial_planning_node)
workflow.add_node("investor_pitch", investor_pitch_node)
workflow.add_node("report_compilation", report_compilation_node)

# 2. Wire Sequential Execution Pipeline
workflow.add_edge(START, "idea_validation")
workflow.add_edge("idea_validation", "market_research")
workflow.add_edge("market_research", "competitor_analysis")
workflow.add_edge("competitor_analysis", "business_model")
workflow.add_edge("business_model", "financial_planning")
workflow.add_edge("financial_planning", "investor_pitch")
workflow.add_edge("investor_pitch", "report_compilation")
workflow.add_edge("report_compilation", END)

# 3. Add Memory Checkpointer for Human-in-the-Loop Interruption
memory = MemorySaver()

# Compile app with breakpoint prior to report compilation (for Founder Approval)
app = workflow.compile(
    checkpointer=memory,
    interrupt_before=["report_compilation"]
)

