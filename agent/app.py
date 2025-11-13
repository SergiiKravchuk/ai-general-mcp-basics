import asyncio
import base64
import json
import os

from mcp import Resource
from mcp.types import Prompt

from PIL import Image
from io import BytesIO

from agent.mcp_client import MCPClient
from agent.openai_client import OpenAIClient
from agent.models.message import Message, Role
from agent.prompts import SYSTEM_PROMPT


# https://remote.mcpservers.org/fetch/mcp
# Pay attention that `fetch` doesn't have resources and prompts

OPENAI_API_KEY = os.getenv('OPENAI_API_KEY')

def print_message(message: Message):
    print(f"{message.role.value.upper()} > {message.content}")


async def main():

    async with MCPClient("http://localhost:8005/mcp") as mcp_client:
        print("Available Resources\n" + "="*100)
        for resource in (await mcp_client.get_resources()):
            print(f"Resource:\nname:{resource.name}\ndescription:{resource.description}\nURI:{resource.uri}\n"
                  f"mimeType:{resource.mimeType}")

            if resource.mimeType.startswith("image"):
                blob = await mcp_client.get_resource(resource.uri)
                decoded_image_data = base64.b64decode(blob)
                image_stream = BytesIO(decoded_image_data)

                final_image = Image.open(image_stream)
                final_image.show()

        print("=" * 100, end="\n\n")

        print("Available Tools\n" + "="*100)
        tools = await mcp_client.get_tools()
        for tool in tools:
            print(f"Tool:\n{json.dumps(tool, indent=3)}")
        print("=" * 100)

        print("Available Prompts\n" + "="*100)
        prompts = await mcp_client.get_prompts()
        for prompt in prompts:
            print(f"Prompt:\nname:{prompt.name}\ndescription:{prompt.description}")
            prompt_content = await mcp_client.get_prompt(prompt.name)
            print(f"content:'\n{prompt_content[:100]}...'")
            print("-" * 75)
        print("=" * 100)

        open_ai_client = OpenAIClient(api_key=OPENAI_API_KEY, model="gpt-4o", tools=tools, mcp_client=mcp_client)


        search_user_tool_query = 'Is there any user named Tina George?'
        websearch_user_tool_query = 'I would like to add a new user but before that please find some public info about them, the name is Andrej Karpathy.'
        get_user_tool_query = 'Do we have a User with ID 303?'
        create_user_tool_query_valid = 'Create a new user with name Andrej Karpathy, email andrej.karpathy@bestai.com. He likes making videos about Generative AI and how they are built.'
        create_user_tool_query_invalid = 'Create a new User with name Don Family.'
        update_user_tool_query = "Update email to 'carrie.rhodes.bus@busnow.com' for user with the name Tina George"
        delete_user_tool_complex_query = 'Delete a user entry with the name Tina George'

        user_queries = [
            search_user_tool_query,
            get_user_tool_query,
            create_user_tool_query_valid,
            create_user_tool_query_invalid,
            update_user_tool_query,
            delete_user_tool_complex_query,
            websearch_user_tool_query
        ]

        system_message = Message(role=Role.SYSTEM, content=SYSTEM_PROMPT)

        for query in user_queries:
            user_message = Message(role=Role.USER, content=query)
            print_message(user_message)
            await open_ai_client.get_completion(messages=[system_message, user_message])
            print("\n" + "="*100)


if __name__ == "__main__":
    asyncio.run(main())
