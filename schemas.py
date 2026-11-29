from typing import List, Optional
from pydantic import BaseModel, Field


# --- Nested Helper Models (Gemini Structured-Output Friendly) ---

class CompetitorItem(BaseModel):
    name: str = Field(description="Competitor name.")
    strengths: str = Field(description="Key strengths of this competitor.")
    weaknesses: str = Field(description="Key weaknesses or gaps of this competitor.")


class FeatureRow(BaseModel):
    feature: str = Field(description="Product feature or capability.")
    details: List[str] = Field(description="How your idea and competitors compare on this feature.")


class SwotAnalysis(BaseModel):
    Strengths: List[str] = Field(default_factory=list, description="Internal strengths.")
    Weaknesses: List[str] = Field(default_factory=list, description="Internal weaknesses.")
    Opportunities: List[str] = Field(default_factory=list, description="External market opportunities.")
    Threats: List[str] = Field(default_factory=list, description="External competitive or market threats.")


class BusinessModelCanvas(BaseModel):
    key_partners: List[str] = Field(default_factory=list, description="Key partners and suppliers.")
    key_activities: List[str] = Field(default_factory=list, description="Key core activities.")
    value_propositions: List[str] = Field(default_factory=list, description="Core value propositions.")
    customer_relationships: List[str] = Field(default_factory=list, description="Customer relationship strategies.")
    customer_segments: List[str] = Field(default_factory=list, description="Target customer segments.")
    key_resources: List[str] = Field(default_factory=list, description="Key resources required.")
    channels: List[str] = Field(default_factory=list, description="Distribution and sales channels.")
    cost_structure: List[str] = Field(default_factory=list, description="Major cost drivers.")
    revenue_streams: List[str] = Field(default_factory=list, description="Primary revenue streams.")


class StartupCostItem(BaseModel):
    category: str = Field(description="Initial startup cost category.")
    amount: float = Field(description="Estimated upfront cost amount.")


class MonthlyOpexItem(BaseModel):
    category: str = Field(description="Monthly operating expense category.")
    amount: float = Field(description="Estimated monthly expense amount.")


class PitchSlide(BaseModel):
    slide_number: int = Field(description="Slide number in sequence.")
    title: str = Field(description="Slide title.")
    key_message: str = Field(description="Main takeaway or talking points for the slide.")


# --- Individual Agent Output Schemas ---

class IdeaValidationOutput(BaseModel):
    problem_statement: str = Field(description="Refined statement of the core problem being solved.")
    target_audience: str = Field(description="Primary user segment and buyer persona.")
    value_proposition: str = Field(description="Core value proposition of the product.")
    feasibility_score: int = Field(description="Feasibility score from 1 to 10.")
    suggested_improvements: List[str] = Field(description="Key recommendations to improve the concept.")


class MarketResearchOutput(BaseModel):
    market_trends: List[str] = Field(description="Top growth drivers and market dynamics.")
    tam: str = Field(description="Total Addressable Market size estimate.")
    sam: str = Field(description="Serviceable Addressable Market size estimate.")
    som: str = Field(description="Serviceable Obtainable Market size estimate.")
    customer_needs: List[str] = Field(description="Unmet customer needs and pain points.")
    key_opportunities: List[str] = Field(description="Market opportunities and timing triggers.")


class CompetitorAnalysisOutput(BaseModel):
    direct_competitors: List[CompetitorItem] = Field(
        default_factory=list,
        description="List of direct competitors with strengths and weaknesses.",
    )
    indirect_competitors: List[str] = Field(
        default_factory=list,
        description="Indirect alternatives or status-quo solutions.",
    )
    feature_matrix: List[FeatureRow] = Field(
        default_factory=list,
        description="Feature comparison rows across competitors.",
    )
    swot_analysis: SwotAnalysis = Field(
        default_factory=SwotAnalysis,
        description="SWOT analysis with Strengths, Weaknesses, Opportunities, and Threats.",
    )
    differentiation_strategy: str = Field(
        description="Core competitive moat and positioning strategy."
    )


class BusinessModelOutput(BaseModel):
    recommended_model: str = Field(description="E.g., B2B SaaS, Marketplace, Usage-based.")
    revenue_streams: List[str] = Field(description="Primary monetization channels.")
    pricing_strategy: str = Field(description="Pricing tiers, packaging, and strategy.")
    customer_acquisition_channels: List[str] = Field(
        description="GTM acquisition channels (SEO, Direct Sales, PLG, etc.)."
    )
    business_model_canvas: BusinessModelCanvas = Field(
        default_factory=BusinessModelCanvas,
        description="Structured Business Model Canvas blocks.",
    )


class FinancialPlanningOutput(BaseModel):
    startup_costs: List[StartupCostItem] = Field(
        default_factory=list,
        description="Initial capital required breakdown.",
    )
    monthly_opex: List[MonthlyOpexItem] = Field(
        default_factory=list,
        description="Estimated monthly operating expenses.",
    )
    revenue_forecast_12m: List[float] = Field(
        default_factory=list,
        description="Month-by-month revenue projections for Year 1.",
    )
    break_even_month: int = Field(description="Estimated month when cash flow turns positive.")
    financial_risks: List[str] = Field(
        default_factory=list,
        description="Key financial risks and burn rate considerations.",
    )


class InvestorPitchOutput(BaseModel):
    executive_summary: str = Field(description="High-level investor pitch summary.")
    funding_recommendation: str = Field(
        description="Recommended ask amount, valuation range, and use of funds."
    )
    pitch_deck_outline: List[PitchSlide] = Field(
        default_factory=list,
        description="Slide-by-slide deck content (8-10 slides).",
    )
    go_to_market_summary: str = Field(description="High-level summary of GTM strategy.")


# --- LangGraph Shared State ---

class AdvisorState(BaseModel):
    user_idea: str
    target_audience: Optional[str] = None

    # Agent Outputs
    validation: Optional[IdeaValidationOutput] = None
    market_research: Optional[MarketResearchOutput] = None
    competitor_analysis: Optional[CompetitorAnalysisOutput] = None
    business_model: Optional[BusinessModelOutput] = None
    financial_plan: Optional[FinancialPlanningOutput] = None
    investor_pitch: Optional[InvestorPitchOutput] = None

    # Execution & Human Intercept Controls
    human_approved: bool = False
    final_report_md: Optional[str] = None
    error_logs: List[str] = Field(default_factory=list)
