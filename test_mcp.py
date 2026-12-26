
import asyncio
import os
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

MCP_URL = "http://127.0.0.1:8001/mcp"
TOKEN = os.getenv("TWIGGY_TOKEN")

ORDER_ID = "3895362b-fcb6-4318-83b8-cb01ac59ba3e"


async def main():
    headers = {"Authorization": f"Bearer {TOKEN}"}

    async with streamablehttp_client(
        MCP_URL, headers=headers
    ) as (read_stream, write_stream, get_session_id):

        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()

            for tool_name, arguments in [
                ("track_order", {"order_id": ORDER_ID}),
                ("cancel_order", {"order_id": ORDER_ID}),
            ]:
                print(f"\n--- Testing {tool_name} ---")

                result = await session.call_tool(tool_name, arguments)

                for item in result.content:
                    if hasattr(item, "text"):
                        print(item.text)

                print("Error:", result.isError)


if __name__ == "__main__":
    asyncio.run(main())
