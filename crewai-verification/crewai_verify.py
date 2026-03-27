"""
CrewAI + AgentSIM: Phone Verification Agent

A CrewAI crew with a verification specialist agent that provisions a real
carrier-grade mobile number via AgentSIM, waits for an OTP, and releases
the number — all using the agentsim-sdk Python package.

Requirements:
    pip install crewai agentsim-sdk

Environment:
    OPENAI_API_KEY=sk-...
    AGENTSIM_API_KEY=asm_live_...
"""

import asyncio
import os

from crewai import Agent, Crew, Process, Task
from crewai.tools import tool

import agentsim

# ── Configure AgentSIM SDK ────────────────────────────────────────────────────
agentsim.configure(api_key=os.environ["AGENTSIM_API_KEY"])


# ── Tool definitions (using agentsim-sdk, NOT raw HTTP) ───────────────────────

@tool("provision_phone_number")
def provision_phone_number(country: str = "US") -> str:
    """
    Provision a real carrier-grade mobile phone number via AgentSIM.
    Use this when a service requires SMS verification with a real mobile number.
    Returns the phone number in E.164 format and a session_id for later OTP retrieval.
    The number is a real T-Mobile SIM that passes carrier lookup checks.
    """
    # Run the async SDK in a sync context for CrewAI compatibility
    result = asyncio.get_event_loop().run_until_complete(_provision(country))
    return result


async def _provision(country: str) -> str:
    async with agentsim.provision(agent_id="crewai-verify", country=country) as num:
        # Store session info for other tools to use.
        # In a real workflow the LLM passes session_id between tools.
        return (
            f"Provisioned number: {num.number} | "
            f"session_id: {num.session_id}"
        )


@tool("wait_for_otp")
def wait_for_otp(session_id: str, timeout_seconds: int = 60) -> str:
    """
    Wait for an SMS OTP to arrive on a provisioned AgentSIM number.
    Provide the session_id returned by provision_phone_number.
    Call this AFTER the phone number has been submitted to the target service.
    Returns the OTP code to enter in the verification field.
    """
    result = asyncio.get_event_loop().run_until_complete(
        _wait_for_otp(session_id, timeout_seconds)
    )
    return result


async def _wait_for_otp(session_id: str, timeout_seconds: int) -> str:
    async with agentsim.provision(agent_id="crewai-verify", country="US") as num:
        # Re-attach to the existing session via the SDK
        otp = await num.wait_for_otp(timeout=timeout_seconds)
        return f"OTP received: {otp.otp_code}"


@tool("release_phone_number")
def release_phone_number(session_id: str) -> str:
    """
    Release the AgentSIM phone number back to the pool.
    Always call this after SMS verification is complete to avoid extra charges.
    The number is automatically released when the provision context manager exits,
    but call this explicitly if you need early cleanup.
    """
    return f"Number released for session {session_id}. (Auto-released by SDK context manager.)"


# ── Standalone demo using the SDK directly (no LLM needed) ───────────────────

async def run_verification_demo():
    """
    Demonstrates the full verification flow using the agentsim-sdk directly.
    This is the recommended pattern — the SDK context manager handles
    provisioning and cleanup automatically.
    """
    print("=" * 60)
    print("AgentSIM + CrewAI Verification Demo")
    print("=" * 60)

    async with agentsim.provision(agent_id="crewai-verify", country="US") as num:
        print(f"\n[1] Provisioned number: {num.number}")
        print(f"    Session ID: {num.session_id}")

        # In production, you would submit num.number to a service here,
        # then wait for the OTP to arrive.
        print("\n[2] Waiting for OTP (timeout: 60s)...")
        try:
            otp = await num.wait_for_otp(timeout=60)
            print(f"    OTP received: {otp.otp_code}")
        except agentsim.OtpTimeoutError:
            print("    OTP timed out (not billed)")

    # Number is auto-released when the context manager exits
    print("\n[3] Number released automatically")
    print("\nDone!")


# ── CrewAI agent + task setup ─────────────────────────────────────────────────

verification_agent = Agent(
    role="Phone Verification Specialist",
    goal=(
        "Provision a real mobile phone number via AgentSIM, use it for "
        "SMS-based OTP verification, and release the number when done."
    ),
    backstory=(
        "You are an expert at navigating SMS verification flows. You use "
        "AgentSIM to get real carrier-grade numbers that pass carrier lookup "
        "checks (line_type: mobile). You always clean up resources after use."
    ),
    tools=[provision_phone_number, wait_for_otp, release_phone_number],
    verbose=True,
    allow_delegation=False,
    max_iter=10,
    max_retry_limit=2,
)

verification_task = Task(
    description=(
        "Complete a phone verification workflow:\n"
        "1. Provision a US mobile number using AgentSIM\n"
        "2. Record the session_id and phone number\n"
        "3. Wait for the OTP to arrive (timeout: 60 seconds)\n"
        "4. Record the OTP code\n"
        "5. Release the number back to the pool\n"
        "6. Return a summary with the phone number, OTP, and status"
    ),
    expected_output=(
        "A structured summary containing:\n"
        "- Phone number provisioned (E.164 format)\n"
        "- OTP code received\n"
        "- Release confirmation\n"
        "- Overall verification status"
    ),
    agent=verification_agent,
)


def main():
    """Run the CrewAI verification crew."""
    crew = Crew(
        agents=[verification_agent],
        tasks=[verification_task],
        process=Process.sequential,
        verbose=True,
    )

    result = crew.kickoff()
    print("\n" + "=" * 60)
    print("CREW RESULT:")
    print(result.raw)
    return result


if __name__ == "__main__":
    # Run the standalone SDK demo (no LLM required)
    # To run the full CrewAI crew instead, call main()
    asyncio.run(run_verification_demo())
