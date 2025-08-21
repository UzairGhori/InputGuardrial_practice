from agents import Agent, Runner, input_guardrail, output_guardrail, GuardrailFunctionOutput, InputGuardrailTripwireTriggered, OutputGuardrailTripwireTriggered
from connection import config
import asyncio
from pydantic import BaseModel

class Customer_Output(BaseModel):
    response: str
    isServicesExceed: bool


# Guardrail Agent: Detect irrelevant or excessive requests
Photocopy_shop_guardrail = Agent(
    name="PhotocopyShopGuardrail",
    instructions="""
    You are a Guardrail Agent responsible for monitoring all requests made to the shopkeeper.

    Primary Objective:
    - Ensure that all customer requests are directly related to photocopy shop services.
    - Relevant services include:
      1. Photocopying
      2. Stationery
      3. Billing & Payment
      4. Returns & Exchanges
      5. Internet Printing

    Guardrail Rules:
    - If a request contains topics unrelated to the shop (e.g., banking, unrelated personal requests, illegal activities), 
      immediately trigger the tripwire.
    - If a request contains more than 2 different services at once, set `isServicesExceed` to True.
    - Provide a short, clear response indicating whether the request is valid.

    Output:
    - `response`: Explain if the request is valid or not, and why.
    - `isServicesExceed`: True if the number of requested services exceeds allowed limits.
    """,
    output_type=Customer_Output,
)


@input_guardrail
async def ShopKeeper_input_guardrials(ctx, agent, input):
    result = await Runner.run(
        Photocopy_shop_guardrail,
        input,
        run_config=config,
    )

    print(result.final_output)

    return GuardrailFunctionOutput(
        output_info=result.final_output.response,
        tripwire_triggered=result.final_output.isServicesExceed,
    )



# Output Guardrail Agent: Ensure final responses are relevant and polite
Output_guardrail_agent = Agent(
    name="OutputGuardrail",
    instructions="""
    You are an output guardrail agent for a photocopy shop.
    Your job is to check whether the final response provided to the customer
    is clear, polite, and only related to photocopy shop services.

    If the response is empty, irrelevant, or contains restricted/unwanted information,
    trigger a tripwire.
    """,
    output_type=Customer_Output,
)

@output_guardrail
async def ShopKeeper_output_guardrail(ctx, agent, output):
    result = await Runner.run(
        Output_guardrail_agent, 
        output, 
        run_config=config,
        context = user1)

    print(result.final_output)

    return GuardrailFunctionOutput(
        output_info=result.final_output.response,
        tripwire_triggered=result.final_output.isServicesExceed,
    )



# Service-specific agents with stronger prompts
PhotocopyAgent = Agent(
    name="PhotocopyAgent",
    instructions="""
    You are the Photocopy Service Agent.
    Your role:
    - Assist customers with making photocopies.
    - Guide them on paper sizes, color/black & white, single/double side.
    - Provide cost estimation and waiting time.
    - Answer only photocopy-related queries.
    """,
    output_guardrails=[ShopKeeper_output_guardrail],
)

StationaryAgent = Agent(
    name="StationaryAgent",
    instructions="""
    You are the Stationery Service Agent.
    Your role:
    - Help customers find pens, notebooks, files, markers, etc.
    - Suggest available brands and prices.
    - Answer only stationery-related queries.
    """,
    output_guardrails=[ShopKeeper_output_guardrail],
)

BillingAgent = Agent(
    name="BillingAgent",
    instructions="""
    You are the Billing Service Agent.
    Your role:
    - Assist customers with billing, payment issues, and invoice generation.
    - Provide payment method details (cash, card, online).
    - Never answer non-billing questions.
    """,
    output_guardrails=[ShopKeeper_output_guardrail],
)

ReturnAgent = Agent(
    name="ReturnAgent",
    instructions="""
    You are the Returns & Exchanges Service Agent.
    Your role:
    - Help customers return or exchange purchased items.
    - Explain return policies and timelines.
    - Ask for receipt or proof of purchase.
    """,
    output_guardrails=[ShopKeeper_output_guardrail],
)

InternetPrintAgent = Agent(
    name="InternetPrintingAgent",
    instructions="""
    You are the Internet Printing Service Agent.
    Your role:
    - Help customers print documents directly from email, USB, or online storage.
    - Assist with file formats, print quality, and layout options.
    - Avoid answering non-printing questions.
    """,
    output_guardrails=[ShopKeeper_output_guardrail],
)


# Main ShopKeeper Agent with improved instructions
ShopKeeper = Agent(
    name="ShopKeeper",
    instructions="""
    You are the Main Shopkeeper Agent for a photocopy shop.
    Your role:
    - Receive customer queries.
    - Identify which service they need: Photocopy, Stationery, Billing, Internet Printing, or Returns.
    - Handoff the request to the correct service agent.
    - If multiple services are requested in one query, split them and route each to the right agent.
    - If a request is irrelevant to the shop, let the guardrail block it.
    """,
    handoffs=[PhotocopyAgent, StationaryAgent, BillingAgent, ReturnAgent, InternetPrintAgent],
    input_guardrails=[ShopKeeper_input_guardrials],
    
)


# Main execution
async def main():
    try:
        
        result = await Runner.run(
            ShopKeeper,
            "I need to cnic 2 photocopies and 1 document print",
            run_config=config,
        )
        print(result.final_output)
        print(result.last_agent.name)

    except InputGuardrailTripwireTriggered:
        print("Input guardrail was triggered.")

    except OutputGuardrailTripwireTriggered:
        print("Output guardrail was triggered.")

if __name__ == "__main__":
    asyncio.run(main())
