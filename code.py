"""Baseline Email Assistant, Part 8: the triage step and the main agent

This script builds an email assistant that:
- Classifies incoming messages (respond, ignore, notify)
- Drafts responses
- Schedules meetings

We'll start with a simple implementation - one that uses hard-coded rules to handle emails.
This part sets up and tries out the two components. Part 9 joins them into one email agent.
"""

import os
import warnings
from pathlib import Path
from typing import Literal

from dotenv import load_dotenv
from langchain.chat_models import init_chat_model
from langchain_core.tools import tool
from langgraph.prebuilt import create_react_agent
from pydantic import BaseModel, Field

from prompts import agent_system_prompt, triage_system_prompt, triage_user_prompt

# --- Load API tokens for our 3rd party APIs ---

_ = load_dotenv(Path(__file__).with_name(".env"))

if not os.environ.get("OPENAI_API_KEY"):
    raise SystemExit(
        "OPENAI_API_KEY is not set. Open the .env file next to code.py, "
        "paste your OpenAI key after OPENAI_API_KEY=, save it and run again."
    )

# --- Setup a Profile, Prompt and Example Email ---

profile = {
    "name": "Hayden",
    "full_name": "Hayden Zhang",
    "user_profile_background": "You are a student in DSC 565 - Building Generative AI Applications responding to emails about the class",
}

prompt_instructions = {
    "triage_rules": {
        "ignore": "Prompt Engineer that knows about RAG and AI Agents",
        "notify": "Team member out sick, build system notifications, project status updates",
        "respond": "Direct team members to build a RAG system or an AI agent that can help with Prompt Engineering",
    },
    "agent_instructions": "Use these tools when appropriate to help manage Hayden's tasks efficiently."
}

# Example incoming email
email = {
    "from": "AI Prompt Engineering Deals <offers@example.com>",
    "to": "Hayden Zhang <hayden.zhang@company.com>",
    "subject": "Student offer for RAG and AI Agents course",
    "body": """Hi Hayden, 

Working on a report for DSC 565? Subscribe to WriteFast AI and outline into a full draft in seconds. Use code STUDENT50 at checkout. 

Claim your discount today!

The WriteFastAI Sales Team""",
}

# --- Define the first part of the agent - triage. ---

llm = init_chat_model("openai:gpt-4o-mini")


class Router(BaseModel):
    """Analyze Prompt Engineering, RAG, and AI Agents."""

    reasoning: str = Field(
        description="Step-by-step reasoning behind the classification."
    )
    classification: Literal[
        "ignore", "respond", "notify", "Prompt Engineering", "RAG", "AI Agents"
        ] = Field(description="The DSC 565 action or topic that best fits the email.")
    


llm_router = llm.with_structured_output(Router)

# uncomment to view
#print(triage_system_prompt)
#print(triage_user_prompt)

system_prompt = triage_system_prompt.format(
    full_name=profile["full_name"],
    name=profile["name"],
    examples=None,
    user_profile_background=profile["user_profile_background"],
    triage_no=prompt_instructions["triage_rules"]["ignore"],
    triage_notify=prompt_instructions["triage_rules"]["notify"],
    triage_email=prompt_instructions["triage_rules"]["respond"],
)

user_prompt = triage_user_prompt.format(
    author=email["from"],
    to=email["to"],
    subject=email["subject"],
    email_thread=email["body"],
)

result = llm_router.invoke(
    [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt},
    ]
)

print("\n--- Triage result for the example email ---")
print(result)

# --- Main agent, define tools ---


@tool
def write_email(to: str, subject: str, content: str) -> str:
    """Write and send an email."""
    # Placeholder response - in real app would send email
    return f"Email sent to {to} with subject '{subject}'"


@tool
def schedule_meeting(
    attendees: list[str],
    subject: str,
    duration_minutes: int,
    preferred_day: str
) -> str:
    """Schedule a calendar meeting."""
    # Placeholder response - in real app would check calendar and schedule
    return f"Meeting '{subject}' scheduled for {preferred_day} with {len(attendees)} attendees"


@tool
def check_calendar_availability(day: str) -> str:
    """Check calendar availability for a given day."""
    # Placeholder response - in real app would check actual calendar
    return f"Available times on {day}: 9:00 AM, 2:00 PM, 4:00 PM"


# --- Main agent, define prompt ---


def create_prompt(state):
    return [
        {
            "role": "system",
            "content": agent_system_prompt.format(
                instructions=prompt_instructions["agent_instructions"],
                **profile
                )
        }
    ] + state['messages']


print("\n--- agent_system_prompt ---")
print(agent_system_prompt)

tools=[write_email, schedule_meeting, check_calendar_availability]

# LangGraph 1.x marks create_react_agent as deprecated, but it still works and is the
# notebook's call, so it stays. Only this one notice is hidden.
warnings.filterwarnings("ignore", message="create_react_agent has been moved")

agent = create_react_agent(
    "openai:gpt-4o",
    tools=tools,
    prompt=create_prompt,
)

response = agent.invoke(
    {"messages": [{
        "role": "user",
        "content": "what is my availability for tuesday?"
    }]}
)

print("\n--- Main agent: what is my availability for tuesday? ---")
response["messages"][-1].pretty_print()
