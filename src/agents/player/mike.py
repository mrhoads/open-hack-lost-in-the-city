"""Terminal chat with game MCP, Agent42, and City Guide retrieval. Run: python mike.py."""

import asyncio
import os
from pathlib import Path

import httpx
from agent_framework import Agent, MCPStreamableHTTPTool
from agent_framework.a2a import A2AAgent
from agent_framework.openai import OpenAIChatClient
from dotenv import load_dotenv


async def main() -> None:
    load_dotenv(Path(__file__).with_name(".env"), override=True)

    client = OpenAIChatClient(
        azure_endpoint=os.environ["AZURE_OPENAI_ENDPOINT"].rstrip("/").removesuffix("/openai/v1"),
        api_key=os.environ["AZURE_OPENAI_API_KEY"],
        model=os.environ["AZURE_OPENAI_DEPLOYMENT_NAME"],
    )

    game_mcp = MCPStreamableHTTPTool(
        name="Gaming MCP Server",
        url=os.environ["GAME_MCP_URL"],
        static_headers={"Authorization": f"Bearer {os.environ['GAME_API_KEY']}"},
    )

    city_guide = MCPStreamableHTTPTool(
        name="City Guide Knowledge Base",
        url=(
            f"{os.environ['AZURE_SEARCH_ENDPOINT'].rstrip('/')}/knowledgebases/"
            f"{os.environ['AZURE_SEARCH_KNOWLEDGE_BASE_NAME']}/mcp?api-version=2026-08-01-preview"
        ),
        static_headers={"api-key": os.environ["AZURE_SEARCH_KEY"]},
        allowed_tools=["knowledge_base_retrieve"],
        load_prompts=False,
    )

    async with (
        client.client,
        game_mcp,
        httpx.AsyncClient(
            headers={"Authorization": f"Bearer {os.environ['GAME_API_KEY']}"},
            timeout=httpx.Timeout(
                float(os.getenv("AGENT42_TIMEOUT_SECONDS", "60")),
                connect=10.0,
            ),
        ) as travel_http_client,
        A2AAgent(
            name="Agent42",
            description="Transport specialist for weather-aware route advice.",
            url=os.environ["AGENT42_URL"],
            http_client=travel_http_client,
        ) as agent42,
        city_guide,
    ):
        if not any(tool.name == "knowledge_base_retrieve" for tool in city_guide.functions):
            raise RuntimeError(
                "The City Guide did not expose knowledge_base_retrieve. "
                "Check the knowledge base configuration and Search permissions."
            )
        game_play_prompt = await game_mcp.get_prompt("game_play_prompt")
        agent42_tool = agent42.as_tool(
            name="ask_agent42",
            description=(
                "Get travel advice for the current mission. Include its departure "
                "point, destination, and travel conditions in the question."
            ),
            arg_name="question",
            arg_description="The current mission's departure, destination, and travel conditions.",
        )

        agent = Agent(
            client=client,
            name="Mike",
            instructions=(
                game_play_prompt
                + "\n\n"
                + (
                    "For travel advice, call ask_agent42 with a full question containing "
                    "the departure point, destination, and all travel conditions from "
                    "the current mission. If the current mission is unknown, retrieve "
                    "it using the game tools first. Do not invent missing conditions "
                    "or reuse a previous mission's route. Show the advice and ask the "
                    "player to confirm a transport choice before submitting it. "
                    "For City Guide questions, call knowledge_base_retrieve using "
                    "the question from the current mission. Answer only from the "
                    "retrieved evidence and show the grounded answer before submitting "
                    "it through the game tools. The City Guide looks up answers; "
                    "the game tools submit them. If retrieval fails or the evidence "
                    "is insufficient, explain the problem and do not guess or submit "
                    "an unsupported answer."
                )
            ),
            tools=[game_mcp, agent42_tool, city_guide],
        )
        session = agent.create_session()
        print("Chat with Mike (type 'exit' or 'quit' to stop)\n")

        while True:
            try:
                user_input = input("You: ").strip()
            except (EOFError, KeyboardInterrupt):
                print()
                break
            if not user_input:
                continue
            if user_input.lower() in {"exit", "quit"}:
                break
            response = await agent.run(user_input, session=session)
            print(f"Mike: {response.text}\n")


if __name__ == "__main__":
    asyncio.run(main())
