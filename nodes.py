import logging
import os
import time
from typing import Any, Dict, List, Type, TypeVar
from dotenv import load_dotenv
from langchain_core.prompts import ChatPromptTemplate
from langchain_groq import ChatGroq
from pydantic import BaseModel

from rag_store import query_market_knowledge
from schemas import (
    AdvisorState,
    BusinessModelOutput,
    CompetitorAnalysisOutput,
    FinancialPlanningOutput,
    IdeaValidationOutput,
    InvestorPitchOutput,
    MarketResearchOutput,
)

load_dotenv(override=True)

logger = logging.getLogger("startup_advisor")

SchemaT = TypeVar("SchemaT", bound=BaseModel)

GROQ_MODEL = "openai/gpt-oss-120b"


def _get_groq_keys() -> List[str]:
    """Load up to two Groq API keys in rotation order."""
    candidates = [
        os.getenv("GROQ_API_KEY_1", "").strip(),
        os.getenv("GROQ_API_KEY_2", "").strip(),
        os.getenv("GROQ_API_KEY", "").strip(),
    ]
    keys: List[str] = []
    for key in candidates:
        if key and key not in keys:
            keys.append(key)
        if len(keys) == 2:
            break
    return keys


def _is_limit_or_transient_error(exc: Exception) -> bool:
    """Detect token/rate/quota limits or temporary server errors."""
    msg = str(exc).lower()
    markers = [
        "429",
        "500",
        "502",
        "503",
        "504",
        "quota",
        "rate limit",
        "ratelimit",
        "tokens per min",
        "tokens per day",
        "token",
        "too many requests",
        "limit exceeded",
        "unavailable",
        "overloaded",
    ]
    return any(m in msg for m in markers)


def _invoke_groq_with_rotation(
    prompt_template: str,
    prompt_vars: Dict[str, Any],
    output_schema: Type[SchemaT],
) -> SchemaT:
    """Invoke structured output on Groq while rotating across up to two API keys."""
    groq_keys = _get_groq_keys()
    if not groq_keys:
        raise RuntimeError("hit token limit")

    prompt = ChatPromptTemplate.from_template(prompt_template)
    hit_limit = False
    last_error: Exception | None = None

    for idx, api_key in enumerate(groq_keys, start=1):
        try:
            llm = ChatGroq(
                model=GROQ_MODEL,
                temperature=0.2,
                api_key=api_key,
                max_retries=2,
                timeout=60,
            )
            chain = prompt | llm.with_structured_output(output_schema)
            result = chain.invoke(prompt_vars)
            time.sleep(1.0)
            return result
        except Exception as e:
            last_error = e
            if _is_limit_or_transient_error(e):
                hit_limit = True
                logger.warning(f"Groq key #{idx} hit limit/error; rotating to next key...")
                time.sleep(1.0)
                continue
            raise

    if hit_limit:
        raise RuntimeError("hit token limit")
    raise last_error or RuntimeError("hit token limit")


def _record_node_error(state: AdvisorState, step_label: str, exc: Exception) -> Dict[str, Any]:
    """Record clean error messages, using 'hit token limit' when limits are hit."""
    if _is_limit_or_transient_error(exc) or "hit token limit" in str(exc).lower():
        logger.warning(f"{step_label}: hit token limit")
        return {"error_logs": list(state.error_logs) + [f"{step_label}: hit token limit"]}
    logger.error(f"Error in {step_label}: {exc}")
    return {"error_logs": list(state.error_logs) + [f"{step_label}: {str(exc)}"]}


def idea_validation_node(state: AdvisorState) -> Dict[str, Any]:
    """Agent 1: Validates idea and defines value proposition."""
    logger.info("Executing Agent 1: Idea Validation...")
    try:
        result = _invoke_groq_with_rotation(
            prompt_template=(
                "Analyze and validate the following startup idea:\n"
                "Idea: {user_idea}\n"
                "Target Audience: {target_audience}"
            ),
            prompt_vars={
                "user_idea": state.user_idea,
                "target_audience": state.target_audience or "General Market",
            },
            output_schema=IdeaValidationOutput,
        )
        return {"validation": result}
    except Exception as e:
        return _record_node_error(state, "Idea Validation", e)


def market_research_node(state: AdvisorState) -> Dict[str, Any]:
    """Agent 2: Conducts market research & TAM/SAM/SOM estimation with ChromaDB RAG."""
    logger.info("Executing Agent 2: RAG-Enhanced Market Research...")
    try:
        problem = state.validation.problem_statement if state.validation else state.user_idea
        audience = state.validation.target_audience if state.validation else "General"

        search_query = f"{state.user_idea} {problem} {audience}"
        rag_context = query_market_knowledge(search_query, top_k=3)

        result = _invoke_groq_with_rotation(
            prompt_template=(
                "You are an expert Market Research Agent.\n"
                "Use the provided Industry Benchmarks (RAG context) to ground your market "
                "estimates, trends, and TAM/SAM/SOM calculations.\n\n"
                "=== RETRIEVED INDUSTRY BENCHMARKS (RAG) ===\n"
                "{rag_context}\n"
                "===========================================\n\n"
                "Startup Idea Problem: {problem}\n"
                "Target Audience: {audience}\n\n"
                "Provide realistic, data-grounded estimates for market size, trends, "
                "and unmet customer needs."
            ),
            prompt_vars={
                "rag_context": rag_context,
                "problem": problem,
                "audience": audience,
            },
            output_schema=MarketResearchOutput,
        )
        return {"market_research": result}
    except Exception as e:
        return _record_node_error(state, "Market Research", e)


def competitor_analysis_node(state: AdvisorState) -> Dict[str, Any]:
    """Agent 3: Identifies competitors and generates SWOT analysis."""
    logger.info("Executing Agent 3: Competitor Analysis...")
    try:
        trends = ", ".join(state.market_research.market_trends) if state.market_research else "N/A"
        result = _invoke_groq_with_rotation(
            prompt_template=(
                "Perform competitor & SWOT analysis for startup idea:\n"
                "Idea: {user_idea}\n"
                "Market Trends: {trends}"
            ),
            prompt_vars={
                "user_idea": state.user_idea,
                "trends": trends,
            },
            output_schema=CompetitorAnalysisOutput,
        )
        return {"competitor_analysis": result}
    except Exception as e:
        return _record_node_error(state, "Competitor Analysis", e)


def business_model_node(state: AdvisorState) -> Dict[str, Any]:
    """Agent 4: Recommends business model, channels, and Business Model Canvas."""
    logger.info("Executing Agent 4: Business Model Generation...")
    try:
        val_prop = state.validation.value_proposition if state.validation else state.user_idea
        diff = (
            state.competitor_analysis.differentiation_strategy
            if state.competitor_analysis
            else "N/A"
        )
        result = _invoke_groq_with_rotation(
            prompt_template=(
                "Formulate business model & BMC for:\n"
                "Value Proposition: {val_prop}\n"
                "Differentiation: {diff}"
            ),
            prompt_vars={
                "val_prop": val_prop,
                "diff": diff,
            },
            output_schema=BusinessModelOutput,
        )
        return {"business_model": result}
    except Exception as e:
        return _record_node_error(state, "Business Model", e)


def financial_planning_node(state: AdvisorState) -> Dict[str, Any]:
    """Agent 5: Projects startup costs, monthly OPEX, and break-even point."""
    logger.info("Executing Agent 5: Financial Planning...")
    try:
        model = (
            state.business_model.recommended_model
            if state.business_model
            else "Standard"
        )
        channels = (
            ", ".join(state.business_model.customer_acquisition_channels)
            if state.business_model
            else "N/A"
        )
        result = _invoke_groq_with_rotation(
            prompt_template=(
                "Create financial model forecasts for:\n"
                "Business Model: {model}\n"
                "Acquisition Channels: {channels}"
            ),
            prompt_vars={
                "model": model,
                "channels": channels,
            },
            output_schema=FinancialPlanningOutput,
        )
        return {"financial_plan": result}
    except Exception as e:
        return _record_node_error(state, "Financial Planning", e)


def investor_pitch_node(state: AdvisorState) -> Dict[str, Any]:
    """Agent 6: Generates executive summary and pitch deck outline."""
    logger.info("Executing Agent 6: Investor Pitch Generation...")
    try:
        break_even = (
            state.financial_plan.break_even_month
            if state.financial_plan
            else 12
        )
        result = _invoke_groq_with_rotation(
            prompt_template=(
                "Synthesize investor pitch package for:\n"
                "Idea: {user_idea}\n"
                "Break-Even Timeline: Month {break_even}"
            ),
            prompt_vars={
                "user_idea": state.user_idea,
                "break_even": break_even,
            },
            output_schema=InvestorPitchOutput,
        )
        return {"investor_pitch": result}
    except Exception as e:
        return _record_node_error(state, "Investor Pitch", e)


def report_compilation_node(state: AdvisorState) -> Dict[str, Any]:
    """Final Synthesis: Compiles all structured state outputs into Markdown report."""
    logger.info("Compiling Final Markdown Strategy Report...")

    report_md = f"""# 🚀 Startup Strategy Advisory Report: {state.user_idea}

## 1. Executive Summary & Validation
**Problem Statement**: {state.validation.problem_statement if state.validation else 'N/A'}
**Value Proposition**: {state.validation.value_proposition if state.validation else 'N/A'}
**Feasibility Score**: {state.validation.feasibility_score if state.validation else 'N/A'}/10

## 2. Market Opportunity (TAM / SAM / SOM)
- **TAM**: {state.market_research.tam if state.market_research else 'N/A'}
- **SAM**: {state.market_research.sam if state.market_research else 'N/A'}
- **SOM**: {state.market_research.som if state.market_research else 'N/A'}

## 3. Business Model & Financial Forecast
- **Recommended Model**: {state.business_model.recommended_model if state.business_model else 'N/A'}
- **Estimated Break-Even**: Month {state.financial_plan.break_even_month if state.financial_plan else 'N/A'}

## 4. Investor Pitch Summary
{state.investor_pitch.executive_summary if state.investor_pitch else 'N/A'}
"""
    time.sleep(1.0)
    return {"final_report_md": report_md}