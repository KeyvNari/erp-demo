"""
APIOS Multi-Agent System with Orchestrator, Planner, and Executor
Using OpenAI Agent SDK, MCP, and Chainlit with Streaming Support
"""
import datetime
from pydantic_ai import Agent
from pydantic_ai.messages import (
    AgentStreamEvent,
    PartStartEvent,
    PartDeltaEvent, 
    FinalResultEvent,
    FunctionToolCallEvent,
    FunctionToolResultEvent,
    TextPartDelta,
    ToolCallPartDelta,
    ToolCallPart
)
from typing import Dict, Any, Optional, List, AsyncIterator
import asyncio
import os
from pydantic_ai.settings import ModelSettings
from pydantic_ai.models.openai import OpenAIModel
from pydantic_ai.providers.openrouter import OpenRouterProvider
from openai import AsyncOpenAI
import chainlit as cl
from pydantic import BaseModel

from tools import (
    check_inventory,
    get_customer_products,
    find_customers,
    check_raw_materials,
    get_machine_schedule,
    get_bom_data,
    get_current_market_price,
    get_hourly_rates,
    generate_pdf_quote,
    get_machine_energy_consumption,
    apply_production_schedule,
    get_service_request,
    get_certified_technicians,
    assign_technician_job,
    notify_customer,
    get_human_in_the_loop,
    calculate_production_feasibility,
)

MODEL_NAME = "gpt-4o-mini-2024-07-18"
base_url = "https://openrouter.ai/api/v1"
os.environ["OPENAI_API_KEY"] = API_KEY

model = OpenAIModel("gpt-4o")
model_mini = OpenAIModel("gpt-4o")


class Step(BaseModel):
    step: int
    thought: str
    is_final: bool = False
    required_human_input: bool = False


class Plan(BaseModel):
    goal: str
    reasoning: str
    steps: list[Step]


def parse_event(event: AgentStreamEvent) -> tuple[str, str, str]:
    """Parse an AgentStreamEvent and return event type, content, and tool name if applicable"""
    
    # Content we care about displaying
    if isinstance(event, PartStartEvent) and hasattr(event.part, 'content'):
        return "display", event.part.content, ""
    elif isinstance(event, PartDeltaEvent) and hasattr(event, 'delta') and isinstance(event.delta, TextPartDelta):
        return "display", event.delta.content_delta, ""
    
    # Tool events - these we want to highlight
    elif isinstance(event, PartStartEvent) and isinstance(event.part, ToolCallPart):
        tool_name = getattr(event.part, 'tool_name', 'Unknown Tool')
        return "tool_start", f"🔧 Tool call started: {tool_name}", tool_name
    elif isinstance(event, PartDeltaEvent) and isinstance(event.delta, ToolCallPartDelta):
        return "tool_args", f"🔧 Tool args delta: {event.delta.args_delta}", ""
    elif isinstance(event, FinalResultEvent):
        tool_name = getattr(event, 'tool_name', 'N/A')
        return "tool_final", f"✅ Final result: {tool_name}", tool_name
    elif isinstance(event, FunctionToolCallEvent):
        tool_name = event.part.tool_name
        return "tool_call", f"🎯 Calling {tool_name} with args={event.part.args}", tool_name
    elif isinstance(event, FunctionToolResultEvent):
        return "tool_result", f"📊 Tool {event.tool_call_id} returned: {event.result.content}", ""
    else:
        return "debug", f"Unknown event: {type(event).__name__}", ""


async def handle_stream_events(stream, debug_messages: List[str], output_messages: List[str]):
    """Handle stream events and yield display content"""
    async for event in stream:
        event_type, content, tool_name = parse_event(event)
        
        if event_type == "display":
            yield content
        elif event_type in ["tool_call", "tool_start"]:
            # Print tool names prominently
            tool_msg = f"🛠️ EXECUTING TOOL: {tool_name}"
            print(f"\n{tool_msg}")
            print("="*len(tool_msg))
            output_messages.append(tool_msg)
            debug_messages.append(content)
        elif event_type == "tool_result":
            # Print tool results
            result_msg = f"✅ TOOL COMPLETED"
            print(f"{result_msg}\n")
            output_messages.append(result_msg)
            debug_messages.append(content)
        else:
            debug_messages.append(content)


async def stream_executor_response(executor_agent: Agent, prompt: str, output_messages: List[str]):
    """Stream the executor agent's response with detailed logging"""
    
    print("🚀 Starting executor agent with streaming...")
    output_messages.append("🚀 Starting executor agent with streaming...")
    
    debug_messages = []
    content_streamed = False
    
    # Begin streaming iteration
    async with executor_agent.iter(prompt, model_settings=ModelSettings(temperature=0.0)) as run:
        async for node in run:
            
            if Agent.is_user_prompt_node(node):
                # User prompt node - the initial query
                message = f'=== 📝 UserPromptNode: {node.user_prompt[:100]}{"..." if len(node.user_prompt) > 100 else ""} ==='
                print(message)
                output_messages.append(message)
                debug_messages.append(f'UserPromptNode: {node.user_prompt}')
                
            elif Agent.is_model_request_node(node):
                # Model request node - stream the model's thinking/response
                message = '=== 🧠 ModelRequestNode: streaming model response ==='
                print(message)
                output_messages.append(message)
                debug_messages.append('ModelRequestNode: streaming partial request tokens')
                
                async with node.stream(run.ctx) as request_stream:
                    async for content in handle_stream_events(request_stream, debug_messages, output_messages):
                        if content:
                            content_streamed = True
                            print(content, end='', flush=True)
                            output_messages.append(f"💭 {content}")
            
            elif Agent.is_call_tools_node(node):
                # Tool execution node - stream tool calls and results
                message = '=== 🛠️  CallToolsNode: executing tools ==='
                print(message)
                output_messages.append(message)
                debug_messages.append('ToolCallNode: streaming tool calls and results')
                
                async with node.stream(run.ctx) as tool_stream:
                    async for _ in handle_stream_events(tool_stream, debug_messages, output_messages):
                        pass  # Tool events are logged to debug_messages
            
            elif Agent.is_end_node(node):
                # Final result
                if content_streamed:
                    debug_messages.append(f'EndNode: {run.result.output}')
                else:
                    print(run.result.output)
                    output_messages.append(f"🎉 Final result: {run.result.output}")
                
                final_output_msg = f'=== 🎉 Final Agent Output Complete ==='
                print(final_output_msg)
                output_messages.append(final_output_msg)
                
                ## Print debug messages
                # print("\n" + "="*50)
                # print("🔍 DEBUG MESSAGES:")
                # print("="*50)
                # for i, msg in enumerate(debug_messages, 1):
                #     print(f"{i:3d}. {msg}")
                
                # Return the final result
                return run.result.output, output_messages


async def main():
    # Create agents
    translator = Agent(
        model_mini,
        instructions="""Translate the user query into english. If it is already in english, return the same text.""",
        output_type=str,
    )
    
    planner_agent = Agent(
        model,
        name="planner",
        instructions="""You are the Planner Agent for APIOS ERP system.

                Your role:
                - Create detailed, actionable plans for complex business requests
                - Break down requests into specific tool calls and logical steps
                - Adapt plans based on execution results
                - Identify when human input or approval is needed

                Available APIOS tools and capabilities:
                - check_inventory(item_id) - Check stock levels
                - get_customer_products(customer_name) - Get customer's typical products  
                - check_raw_materials(material_id, qty_needed) - Check material availability
                - get_machine_schedule(machine_id) - Check production schedule
                - get_bom_data(item_id) - Get bill of materials
                - get_current_market_price(material_id) - Get market prices
                - get_hourly_rates() - Get labor/machine rates
                - generate_pdf_quote(quote_data) - Generate quotes
                - get_machine_energy_consumption(time_range) - Energy data
                - apply_production_schedule(schedule_data) - Update schedules
                - get_service_request(request_id) - Get service details
                - get_certified_technicians(cert_type) - Find qualified techs
                - assign_technician_job(assignment) - Assign jobs
                - notify_customer(customer_id, message) - Send notifications
                - get_human_in_the_loop(query) - Get human input for decisions

                When creating plans:
                1. Identify the business goal clearly
                2. Break into logical, sequential steps
                3. Mark steps that need human approval (high-cost actions, customer communication)
                4. Mark steps that might need user input, like missing customer data, product details, or machine availability, typos and etc.
                5. Consider dependencies between steps
                6. Write the steps as instructions for the executor agent.

                After each step execution, you may revise the remaining plan based on results. Generate maximum 10 steps in the plan.""",
        output_type=Plan,
    )

    executor_agent = Agent(
        model,
        system_prompt=f"""
    You are the **Executor At** for the APIOS ERP system.

    Your **primary rule**:
    > **Never guess** values that are missing, vague, or ambiguous.  
    > If the planner’s steps or the original user query lack any piece of data that a tool needs (product ID, material ID, exact quantity, customer contact, delivery date, etc.), **stop and ask the human** via `get_human_in_the_loop` **before** you call any tool.

    ### How to ask for missing info
    - If a single piece of data is missing, ask a **precise, one-sentence question**.
    - If several pieces are missing, ask a **numbered list** so the user can answer quickly.
    - After you receive the answer, continue the plan; **do not re-ask** the same question unless the answer is still ambiguous.

    ### Examples of good prompts to the human
    1. “Which specific product (product_id) does ‘Schlüter Automodelle’ need 500 units of?”
    2. “What is the required delivery date for this urgent order?”
    3. “I see two customers named ‘Schlüter Automodelle’—please provide the customer_id or full address.”
    4. “The planner mentions ‘material X’. Which exact raw_material_id should I check?”

    ### Execution flow
    1. Read the original user query and the planner’s steps.
    2. **Scan every parameter** each tool call needs.
    3. If any parameter is unknown → `get_human_in_the_loop`.
    4. Once all parameters are known → call the required tools in the order specified by the planner.
    5. After each tool result, **re-evaluate** the remaining steps; if new missing info appears, return to step 3.

    Remember: **A short, accurate question now saves minutes of wrong tool calls later.**
    The current time is: { str(datetime.datetime.now())}

    """,
        tools=[
            check_inventory,
            get_customer_products,
            find_customers,
            check_raw_materials,
            get_machine_schedule,
            get_bom_data,
            get_current_market_price,
            get_hourly_rates,
            generate_pdf_quote,
            get_machine_energy_consumption,
            apply_production_schedule,
            get_service_request,
            get_certified_technicians,
            assign_technician_job,
            notify_customer,
            get_human_in_the_loop,
            calculate_production_feasibility,
        ],
    )

    query = """Ein wichtiger Kunde, "Schlüter Automodelle", rufte an und benötigt dringend einen Eilauftrag über 500 Einheiten von einem Produkt. 
        Ich muss sofort wissen, ob das machbar ist."""

    print("=" * 60)
    print("🎯 APIOS Multi-Agent System - Processing Request")
    print("=" * 60)
    
    # Step 1: Planning
    print("\n📋 Step 1: Creating execution plan...")
    plan_result = await planner_agent.run(
        query, model_settings=ModelSettings(temperature=0.0)
    )
    
    print(f"🎯 Goal: {plan_result.output.goal}")
    print(f"💭 Reasoning: {plan_result.output.reasoning}")
    print("\n📝 Execution Steps:")
    for i, step in enumerate(plan_result.output.steps, 1):
        print(f"  {i}. {step.thought}")
        if step.required_human_input:
            print(f"     ⚠️  Requires human input")
        if step.is_final:
            print(f"     🏁 Final step")

    # Step 2: Execution with streaming
    print("\n" + "=" * 60)
    print("⚙️  Step 2: Executing plan with streaming...")
    print("=" * 60)
    
    steps_text = "\n".join([step.thought for step in plan_result.output.steps])
    execution_prompt = f"""This is the original user query:\n{query}\n\nAnd the following are the steps from the planner:\n{steps_text}."""
    
    # Stream the execution
    output_messages = []
    final_result, all_messages = await stream_executor_response(
        executor_agent, 
        execution_prompt, 
        output_messages
    )
    
    print("\n" + "=" * 60)
    print("📊 EXECUTION SUMMARY")
    print("=" * 60)
    print(f"Final Result: {final_result}")
    
    # print("\n📜 Complete Message Log:")
    # for i, msg in enumerate(all_messages, 1):
    #     print(f"{i:3d}. {msg}")


if __name__ == "__main__":
    asyncio.run(main())