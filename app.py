import asyncio
import json
import logging
from typing import AsyncGenerator, Dict, Any, Optional
from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

# Import shared state and compiled graph from previous steps
from schemas import AdvisorState
from graph import app as langgraph_app

from fastapi.responses import Response
from pdf_generator import generate_pdf_report

# Set up logger
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("startup_advisor_api")

app = FastAPI(
    title="A1 Startup Strategy Advisor API",
    description="Multi-Agent LangGraph Orchestration Backend with Real-Time SSE Streaming",
    version="1.0.0"
)

# Enable CORS for Next.js / Streamlit frontends
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Adjust for production security
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# --- Request & Response API Models ---

class AnalysisRequest(BaseModel):
    user_idea: str = Field(..., description="The startup idea concept.")
    target_audience: Optional[str] = Field(None, description="Optional target market/audience.")
    thread_id: str = Field(..., description="Unique session/thread ID for memory persistence.")


class ApprovalRequest(BaseModel):
    thread_id: str = Field(..., description="Thread ID of the paused execution.")
    approved: bool = Field(True, description="Whether the founder approves final report compilation.")


class ThreadStateResponse(BaseModel):
    thread_id: str
    next_node: Optional[str]
    is_paused: bool
    state: Dict[str, Any]


# --- SSE Streaming Generator Function ---

async def event_generator(user_idea: str, target_audience: Optional[str], thread_id: str) -> AsyncGenerator[str, None]:
    """
    Streams node completion events in real-time using Server-Sent Events (SSE).
    """
    config = {"configurable": {"thread_id": thread_id}}
    initial_input = {
        "user_idea": user_idea,
        "target_audience": target_audience
    }

    try:
        # Stream events asynchronously node-by-node
        async for event in langgraph_app.astream(initial_input, config=config, stream_mode="updates"):
            for node_name, node_output in event.items():
                logger.info(f"Node completed: {node_name}")
                
                # Format event response
                data = {
                    "event": "node_complete",
                    "node": node_name,
                    "output": node_output,
                    "thread_id": thread_id
                }
                yield f"data: {json.dumps(data, default=str)}\n\n"
                await asyncio.sleep(0.1)  # Yield control to event loop

        # Check if paused at human-in-the-loop breakpoint
        state_snapshot = await asyncio.to_thread(langgraph_app.get_state, config)
        if state_snapshot.next and "report_compilation" in state_snapshot.next:
            pause_data = {
                "event": "awaiting_approval",
                "message": "Agent tasks complete. Founder approval required before final report synthesis.",
                "next_node": "report_compilation",
                "thread_id": thread_id
            }
            yield f"data: {json.dumps(pause_data)}\n\n"

    except Exception as e:
        logger.error(f"Error during graph execution for thread {thread_id}: {e}")
        error_data = {
            "event": "error",
            "message": str(e),
            "thread_id": thread_id
        }
        yield f"data: {json.dumps(error_data)}\n\n"


# --- REST API Endpoints ---

@app.get("/health", tags=["Health"])
async def health_check():
    """Service health check."""
    return {"status": "healthy", "service": "A1 Startup Advisor API"}


@app.post("/api/v1/analyze", tags=["Advisor Engine"])
async def start_analysis(request: AnalysisRequest):
    """
    Triggers multi-agent graph execution and streams progress updates via SSE (Server-Sent Events).
    """
    return StreamingResponse(
        event_generator(
            user_idea=request.user_idea,
            target_audience=request.target_audience,
            thread_id=request.thread_id
        ),
        media_type="text/event-stream"
    )


@app.get("/api/v1/state/{thread_id}", response_model=ThreadStateResponse, tags=["Advisor Engine"])
async def get_execution_state(thread_id: str):
    """
    Inspects current thread snapshot, outputs, and whether it is awaiting founder approval.
    """
    config = {"configurable": {"thread_id": thread_id}}
    state_snapshot = await asyncio.to_thread(langgraph_app.get_state, config)

    if not state_snapshot.values:
        raise HTTPException(status_code=404, detail="Thread ID not found or expired.")

    next_node = state_snapshot.next[0] if state_snapshot.next else None
    is_paused = next_node == "report_compilation"

    return ThreadStateResponse(
        thread_id=thread_id,
        next_node=next_node,
        is_paused=is_paused,
        state=state_snapshot.values
    )


@app.post("/api/v1/approve", tags=["Advisor Engine"])
async def approve_and_finalize(request: ApprovalRequest):
    """
    Resumes graph execution after human founder approval to synthesize the final markdown report.
    """
    config = {"configurable": {"thread_id": request.thread_id}}
    state_snapshot = await asyncio.to_thread(langgraph_app.get_state, config)

    if not state_snapshot.next:
        return {"status": "already_completed", "message": "Graph execution already completed."}

    if not request.approved:
        return {
            "status": "rejected",
            "message": "Report generation cancelled by user. State remains preserved."
        }

    # Resume graph execution passing None as input to continue from breakpoint
    resumed_outputs = []
    async for event in langgraph_app.astream(None, config=config, stream_mode="updates"):
        for node_name, node_output in event.items():
            resumed_outputs.append({node_name: node_output})

    final_state = await asyncio.to_thread(langgraph_app.get_state, config)

    return {
        "status": "success",
        "thread_id": request.thread_id,
        "final_report": final_state.values.get("final_report_md"),
        "executed_nodes": resumed_outputs
    }

@app.get("/api/v1/export/pdf/{thread_id}", tags=["Advisor Engine"])
async def export_pdf_report(thread_id: str):
    """
    Fetches the thread state from LangGraph memory and generates a downloadable PDF file.
    """
    config = {"configurable": {"thread_id": thread_id}}
    state_snapshot = await asyncio.to_thread(langgraph_app.get_state, config)

    if not state_snapshot.values:
        raise HTTPException(status_code=404, detail="Thread ID not found or report not generated.")

    state_data = state_snapshot.values
    markdown_report = state_data.get("final_report_md")
    
    if not markdown_report:
        raise HTTPException(status_code=400, detail="Final strategy report has not been synthesized yet.")

    # Generate PDF binary
    pdf_bytes = generate_pdf_report(state_data=state_data, markdown_report=markdown_report)

    filename = f"Startup_Strategy_{thread_id[:6]}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f"attachment; filename={filename}"
        }
    )
    