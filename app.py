import datetime
import os
import asyncio
from typing import Dict, Any, List

from pydantic import BaseModel
from pydantic_ai import Agent
from pydantic_ai.messages import (
    AgentStreamEvent, PartStartEvent, PartDeltaEvent, FinalResultEvent,
    FunctionToolCallEvent, FunctionToolResultEvent, TextPartDelta,
    ToolCallPartDelta, ToolCallPart
)
from pydantic_ai.settings import ModelSettings
from pydantic_ai.models.openai import OpenAIModel

import chainlit as cl

# Assume your existing tools are in a file named 'tools.py'
from tools import (
    check_inventory, get_customer_products, find_customers, check_raw_materials,
    get_machine_schedule, get_bom_data, get_current_market_price, get_hourly_rates,
    generate_pdf_quote, get_machine_energy_consumption, apply_production_schedule,
    get_service_request, get_certified_technicians, assign_technician_job,
    notify_customer, calculate_production_feasibility,
)

# --- Configuration ---
# It's recommended to use environment variables for API keys
MODEL_NAME = "gpt-4o"

os.environ["OPENAI_API_KEY"] = API_KEY

model = OpenAIModel(MODEL_NAME)
model_mini = OpenAIModel(MODEL_NAME)
# --- Pydantic Models for Planner ---
class Step(BaseModel):
    step: int
    thought: str
    is_final: bool = False
    required_human_input: bool = False

class Plan(BaseModel):
    goal: str
    reasoning: str
    steps: list[Step]

# --- Chainlit Integrated Human-in-the-Loop Tool ---
async def get_human_in_the_loop(query: str) -> str:
    """
    Asks a question in the chat and waits for the user to provide input.
    Use this tool to get additional info from the user.

    Args:
        query: The question to display to the user.

    Returns:
        The user's response from the chat.
    """
    # Use Chainlit's AskUserMessage to get input from the user
    res = await cl.AskUserMessage(content=query, timeout=300).send()
    if res:
        return res['output']
    return "User did not respond in time."

# --- Event Parsing and Streaming Logic ---
def parse_event(event: AgentStreamEvent) -> tuple[str, str, str, str]:
    """Parse an AgentStreamEvent and return event type, content, tool name, and tool_call_id."""
    
    if isinstance(event, PartStartEvent) and hasattr(event.part, 'content'):
        return "display", event.part.content, "", ""
    elif isinstance(event, PartDeltaEvent) and isinstance(event.delta, TextPartDelta):
        return "display", event.delta.content_delta, "", ""
    
    # Tool events
    elif isinstance(event, PartStartEvent) and isinstance(event.part, ToolCallPart):
        tool_name = getattr(event.part, 'tool_name', 'Unknown Tool')
        tool_call_id = getattr(event.part, 'tool_call_id', '')
        return "tool_start", f"🔧 Preparing to call: {tool_name}", tool_name, tool_call_id
        
    elif isinstance(event, PartDeltaEvent) and isinstance(event.delta, ToolCallPartDelta):
        # CORRECTED LINE: 'tool_name' is not available on ToolCallPartDelta.
        # We return an empty string for tool_name and rely on tool_call_id.
        tool_call_id = getattr(event.delta, 'tool_call_id', '')
        return "tool_args", event.delta.args_delta, "", tool_call_id
        
    elif isinstance(event, FunctionToolCallEvent):
        tool_name = event.part.tool_name
        tool_call_id = event.part.tool_call_id
        return "tool_call", str(event.part.args), tool_name, tool_call_id
        
    elif isinstance(event, FunctionToolResultEvent):
        tool_call_id = event.tool_call_id
        return "tool_result", str(event.result.content), "", tool_call_id
        
    else:
        return "debug", "", "", ""

@cl.on_chat_start
async def start_chat():
    """Initializes the agents when a new chat session starts."""
    cl.user_session.set("tool_steps", {}) # To store tool call steps

    # --- Agent Definitions ---
    planner_agent = Agent(
        model,
        name="planner",
        instructions="""You are the Planner Agent for APIOS ERP system. Your role is to create detailed, actionable plans for complex business requests. Break down requests into logical steps for the executor agent. Identify steps requiring human input. Generate a maximum of 10 steps.""",
        output_type=Plan,
    )

    executor_agent = Agent(
        model,
        system_prompt=f"""
        You are the **Executor Agent** for the APIOS ERP system.

        Your **primary rule**:
        > **Never guess** missing or ambiguous values (like product IDs, quantities, or customer details).
        > If any information needed by a tool is missing from the plan or the user query, you **must** use the `get_human_in_the_loop` tool to ask the user for clarification **before** calling any other tool.

        ### Execution flow
        1. Read the user query and the planner's steps.
        2. For each tool call, check if you have all required parameters.
        3. If any parameter is unknown → call `get_human_in_the_loop` with a precise question.
        4. Once all parameters are known → call the required tools.
        5. After receiving a tool's result, re-evaluate if you have enough information for the next step.
        
        The current time is: { str(datetime.datetime.now())}
        """,
        tools=[
            # Your existing tools
            check_inventory, get_customer_products, find_customers, check_raw_materials,
            get_machine_schedule, get_bom_data, get_current_market_price, get_hourly_rates,
            generate_pdf_quote, get_machine_energy_consumption, apply_production_schedule,
            get_service_request, get_certified_technicians, assign_technician_job,
            notify_customer, calculate_production_feasibility,
            # The new, interactive tool
            get_human_in_the_loop,
        ],
    )

    cl.user_session.set("planner_agent", planner_agent)
    cl.user_session.set("executor_agent", executor_agent)
    
    await cl.Message(content="**Welcome to the APIOS Multi-Agent System.**\nHow can I help you today?").send()


@cl.on_message
async def run_main(message: cl.Message):
    """Handles incoming user messages and runs the agent workflow."""
    query = message.content
    planner_agent = cl.user_session.get("planner_agent")
    executor_agent = cl.user_session.get("executor_agent")
    tool_steps: Dict[str, cl.Step] = cl.user_session.get("tool_steps")
    
    # This message will now be used for the agent's "thoughts" or reasoning.
    main_msg = cl.Message(content="")
    await main_msg.send()

    # --- Step 1: Planning ---
    # async with cl.Step(name="📋 Planning") as step:
    #     step.input = query
    #     plan_result = await planner_agent.run(
    #         query, model_settings=ModelSettings(temperature=0.0)
    #     )
    #     plan = plan_result.output
        
    #     plan_text = f"**Goal:** {plan.goal}\n\n"
    #     plan_text += f"**Reasoning:** {plan.reasoning}\n\n"
    #     plan_text += "**Execution Steps:**\n"
    #     plan_text += "\n".join([f"{s.step}. {s.thought}" for s in plan.steps])
    #     step.output = plan_text
    #     await main_msg.stream_token("✅ Plan created. Starting execution...\n\n---\n\n")

    # --- Step 2: Execution ---
    # MODIFICATION: This variable will hold the final answer.
    final_answer = ""
    

    execution_prompt = f"User query: '{query}'"
    
    async with executor_agent.iter(execution_prompt, model_settings=ModelSettings(temperature=0.0)) as run:
        async for node in run:
            if Agent.is_model_request_node(node):
                async with node.stream(run.ctx) as request_stream:
                    async for event in request_stream:
                        event_type, content, tool_name, tool_call_id = parse_event(event)
                        
                        if event_type == "display":
                            # Stream agent's "thoughts" to the main message.
                            await main_msg.stream_token(content)
                        
                        elif event_type == "tool_start" and tool_call_id:
                            tool_step = cl.Step(name=f"Tool: {tool_name}",  type="tool")
                            tool_steps[tool_call_id] = tool_step
                            await tool_step.send()
                        
                        elif event_type == "tool_args" and tool_call_id in tool_steps:
                            await tool_steps[tool_call_id].stream_token(content)
            
            elif Agent.is_call_tools_node(node):
                async with node.stream(run.ctx) as tool_stream:
                    async for event in tool_stream:
                        event_type, content, _, tool_call_id = parse_event(event)
                        if event_type == "tool_call" and tool_call_id in tool_steps:
                            tool_steps[tool_call_id].input = content
                            await tool_steps[tool_call_id].update()

                        elif event_type == "tool_result" and tool_call_id in tool_steps:
                            tool_steps[tool_call_id].output = content
                            await tool_steps[tool_call_id].update()
            
            # MODIFICATION: Capture the final result instead of printing it.
            elif Agent.is_end_node(node):
                final_answer = run.result.output
                # Update the execution step's output for the UI.
                execution_step.output = final_answer

    # Finalize the "thoughts" message.
    await main_msg.update()

    # MODIFICATION: Send the final answer in a new, separate message.
    # if final_answer:
    #     await cl.Message(content=final_answer).send()
    # else:
    #     # Fallback in case no final answer was generated
    #     await cl.Message(content="The process finished, but no final answer was generated.").send()