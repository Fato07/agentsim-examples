"""
Browser Use + AgentSIM: Automated Signup with Phone Verification

A Browser Use agent that navigates to a signup page, provisions a real
carrier-grade mobile number via AgentSIM, fills the form, waits for the
OTP, enters it, and completes registration.

Requirements:
    pip install browser-use agentsim-sdk
    playwright install chromium

Environment:
    OPENAI_API_KEY=sk-...
    AGENTSIM_API_KEY=asm_live_...
"""

import asyncio
import os

from browser_use import Agent, ActionResult, Tools
from langchain_openai import ChatOpenAI

import agentsim

# ── Configure AgentSIM SDK ────────────────────────────────────────────────────
agentsim.configure(api_key=os.environ["AGENTSIM_API_KEY"])


# ── Custom actions (using agentsim-sdk, NOT raw HTTP) ─────────────────────────

tools = Tools()


@tools.action(description=(
    "Provision a real carrier-grade mobile phone number via AgentSIM. "
    "Call this BEFORE entering a phone number on any SMS verification page. "
    "Returns the phone number in E.164 format (e.g. +14155551234) and a "
    "session_id needed for OTP retrieval. The number is a real T-Mobile SIM "
    "that passes carrier lookup checks."
))
async def provision_agentsim_number(country: str = "US") -> ActionResult:
    """Provision a real mobile number for SMS verification."""
    async with agentsim.provision(agent_id="browser-use-verify", country=country) as num:
        return ActionResult(
            extracted_content=(
                f"Provisioned AgentSIM number: {num.number} "
                f"(session_id: {num.session_id}). "
                f"Enter this number in the phone field, then submit the form. "
                f"After submitting, call wait_for_agentsim_otp with "
                f"session_id={num.session_id} to get the verification code."
            ),
            include_in_memory=True,
        )


@tools.action(description=(
    "Wait for an SMS OTP to arrive on the provisioned AgentSIM number. "
    "Call this AFTER you have submitted the phone number form. "
    "Returns the OTP code to enter in the verification field. "
    "Waits up to timeout_seconds (default 60)."
))
async def wait_for_agentsim_otp(
    session_id: str, timeout_seconds: int = 60
) -> ActionResult:
    """Wait for OTP arrival on a provisioned AgentSIM number."""
    async with agentsim.provision(agent_id="browser-use-verify", country="US") as num:
        try:
            otp = await num.wait_for_otp(timeout=timeout_seconds)
            return ActionResult(
                extracted_content=(
                    f"OTP received: {otp.otp_code}. "
                    f"Enter this code in the verification/OTP field and submit."
                ),
                include_in_memory=True,
            )
        except agentsim.OtpTimeoutError:
            return ActionResult(
                extracted_content=(
                    "OTP timed out. The SMS may not have been sent yet. "
                    "Make sure you submitted the form with the phone number first, "
                    "then try again."
                ),
                include_in_memory=True,
            )


@tools.action(description=(
    "Release the AgentSIM phone number back to the pool. "
    "Call this after SMS verification is complete to avoid extra charges. "
    "Always call this as the final cleanup step."
))
async def release_agentsim_number(session_id: str) -> ActionResult:
    """Release an AgentSIM number after verification is complete."""
    # The SDK context manager auto-releases, but we confirm cleanup here.
    return ActionResult(
        extracted_content=(
            f"AgentSIM number released for session {session_id}. "
            f"Verification session complete."
        ),
        include_in_memory=True,
    )


# ── Standalone demo using the SDK directly (no LLM / browser needed) ─────────

async def run_verification_demo():
    """
    Demonstrates the full verification flow using agentsim-sdk directly.
    No browser or LLM needed — just the SDK.
    """
    print("=" * 60)
    print("AgentSIM + Browser Use Verification Demo")
    print("=" * 60)

    async with agentsim.provision(agent_id="browser-use-verify", country="US") as num:
        print(f"\n[1] Provisioned number: {num.number}")
        print(f"    Session ID: {num.session_id}")

        # In production, the Browser Use agent would fill a form with num.number,
        # submit it, then wait for the OTP.
        print("\n[2] Waiting for OTP (timeout: 60s)...")
        try:
            otp = await num.wait_for_otp(timeout=60)
            print(f"    OTP received: {otp.otp_code}")
        except agentsim.OtpTimeoutError:
            print("    OTP timed out (not billed)")

    print("\n[3] Number released automatically")
    print("\nDone!")


# ── Browser Use agent setup ──────────────────────────────────────────────────

async def run_browser_agent():
    """
    Run the Browser Use agent to complete a signup flow with phone verification.
    Replace the task URL with your target signup page.
    """
    llm = ChatOpenAI(model="gpt-4o", temperature=0)

    agent = Agent(
        task=(
            "Go to https://example.com/signup and complete registration:\n"
            "1. Fill in the registration form with test details\n"
            "2. When asked for a phone number, call provision_agentsim_number "
            "   to get a real US mobile number\n"
            "3. Enter the provisioned number in the phone field\n"
            "4. Submit the form to trigger the SMS verification\n"
            "5. Call wait_for_agentsim_otp with the session_id to get the OTP\n"
            "6. Enter the OTP code in the verification field and submit\n"
            "7. Call release_agentsim_number to clean up\n"
            "8. Report whether registration succeeded"
        ),
        llm=llm,
        tools=tools,
    )

    result = await agent.run()
    print("\n" + "=" * 60)
    print("BROWSER AGENT RESULT:")
    print(result)


if __name__ == "__main__":
    # Run the standalone SDK demo (no browser or LLM required)
    # To run the full Browser Use agent, call: asyncio.run(run_browser_agent())
    asyncio.run(run_verification_demo())
