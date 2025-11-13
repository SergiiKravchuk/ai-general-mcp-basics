import json
from typing import Optional, Any

from mcp import ClientSession, ListToolsResult
from mcp.client.streamable_http import streamablehttp_client
from mcp.types import CallToolResult, TextContent, GetPromptResult, ReadResourceResult, Resource, TextResourceContents, BlobResourceContents, Prompt
from pydantic import AnyUrl
from mcp.types import Tool


class MCPClient:
    """Handles MCP server connection and tool execution"""

    def __init__(self, mcp_server_url: str) -> None:
        self.mcp_server_url = mcp_server_url
        self.session: Optional[ClientSession] = None
        self._streams_context = None
        self._session_context = None

    async def __aenter__(self):
        self._streams_context = streamablehttp_client(url=self.mcp_server_url)
        read_stream, write_stream, _ = await self._streams_context.__aenter__()  # TODO: check if it is possible to achieve using the `with` block

        self._session_context = ClientSession(read_stream, write_stream)
        self.session = await self._session_context.__aenter__()

        init_result = await self.session.initialize()
        print(f"MCP server connection initialization result: \n {json.dumps(init_result.model_dump(), indent=3)}")

        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session and self._session_context:
            await self._session_context.__aexit__(exc_type, exc_val, exc_tb)

        if self._streams_context:
            await self._streams_context.__aexit__(exc_type, exc_val, exc_tb)

    @staticmethod
    def _make_tool_schema(tool: Tool) -> dict[str, Any]:
        return {
            "type": "function",
            "function": {
                "name": tool.name,
                "description": tool.description,
                "parameters": tool.inputSchema
            }
        }

    async def get_tools(self) -> list[dict[str, Any]]:
        """Get available tools from MCP server"""
        if not self.session:
            raise RuntimeError("MCP client not connected. Call connect() first.")

        return [self._make_tool_schema(tool) for tool in (await self.session.list_tools()).tools]

    async def call_tool(self, tool_name: str, tool_args: dict[str, Any]) -> Any:
        """Call a specific tool on the MCP server"""
        if not self.session:
            raise RuntimeError("MCP client not connected. Call connect() first.")

        tool_result = await self.session.call_tool(name=tool_name, arguments=tool_args)
        content = tool_result.content[0]
        print(f"    ⚙️: {content}\n")

        if isinstance(content, TextContent):
            return content.text
        return content

    async def get_resources(self) -> list[Resource]:
        """Get available resources from MCP server"""
        if not self.session:
            raise RuntimeError("MCP client not connected.")

        try:
            available_resources = await self.session.list_resources()
            return available_resources.resources
        except Exception as e:
            print(f"Error during retrieving resources from the server: {e}")
            return []

    async def get_resource(self, uri: AnyUrl) -> str:
        """Get specific resource content"""
        if not self.session:
            raise RuntimeError("MCP client not connected.")

        try:
            resource = (await self.session.read_resource(uri)).contents[0]
            if isinstance(resource, TextResourceContents):
                return resource.text
            elif isinstance(resource, BlobResourceContents):
                return resource.blob
            else:
                print(f"Unsupported resource type {resource}")
                return ""
        except Exception as e:
            print(f"Error during retrieving resources from the server: {e}")
            return ""


    async def get_prompts(self) -> list[Prompt]:
        """Get available prompts from MCP server"""
        if not self.session:
            raise RuntimeError("MCP client not connected.")

        try:
            available_prompts = await self.session.list_prompts()
            return available_prompts.prompts
        except Exception as e:
            print(f"Error during retrieving prompts from the server: {e}")
            return []

    async def get_prompt(self, name: str) -> str:
        """Get specific prompt content"""
        if not self.session:
            raise RuntimeError("MCP client not connected.")

        try:
            prompt = await self.session.get_prompt(name)

            content = ""
            for message in prompt.messages:
                content_container = message.content

                match content_container:
                    case TextContent(text=text): content += text + "\n"
                    case _: pass
            return content
        except Exception as e:
            print(f"Error during retrieving a prompt from the server: {e}")
            return ""
