#!/usr/bin/env python3
"""
Demo script showing streaming agent functionality in action.
"""
import asyncio
import sys
import os

# Add src directory to path
sys.path.insert(0, os.path.join(os.getcwd(), 'src'))

# Load environment
from dotenv import load_dotenv
load_dotenv()

# Agent-related imports
from google.adk.runners import Runner
from cli.agent_integration import call_agent_async_streaming, get_session_service
from agents.agent import root_agent

# Constants
APP_NAME = "DeepFlame Agent CLI"
USER_ID = "demo_user"
session_id = "demo_streaming_session"

async def demo_streaming():
    """Demo streaming functionality with real agent responses."""
    print("🚀 DeepFlame Agent Streaming Demo")
    print("=" * 50)

    session_service = get_session_service()
    await session_service.create_session(
        app_name=APP_NAME,
        user_id=USER_ID,
        session_id=session_id,
    )

    runner = Runner(
        agent=root_agent,
        app_name=APP_NAME,
        session_service=session_service,
    )

    queries = [
        "Hello, what can you help me with?",
        "Tell me about CFD basics",
        "How do I set up a simple OpenFOAM case?"
    ]

    for i, query in enumerate(queries, 1):
        print(f"\n📝 Query {i}: {query}")
        print("🤖 Streaming Response:")

        response_parts = []
        event_count = 0

        async for event in call_agent_async_streaming(runner, USER_ID, session_id, query):
            event_count += 1

            if event['type'] == 'tool_call_start':
                tool_name = event['data']['tool_name']
                args = event['data'].get('tool_args', {})
                complexity = event['data'].get('estimated_complexity', 'medium')
                args_preview = ", ".join(f"{k}={repr(v)[:20]}" for k, v in args.items())
                print(f"\n🔧 [TOOL] {tool_name}")
                if args_preview:
                    print(f"   Args: {args_preview}")
                print(f"   Status: Running... (estimated: {complexity})", end='', flush=True)

            elif event['type'] == 'tool_call_complete':
                tool_name = event['data']['tool_name']
                status = event['data']['status']
                execution_time = event['data']['execution_time']
                result_summary = event['data']['result_summary']

                if status == 'error':
                    print(f"\n🔧 [TOOL] {tool_name} ❌ Failed in {execution_time:.2f}s")
                    print(f"   Error: {event['data'].get('error', 'Unknown error')}")
                else:
                    print(f"\n🔧 [TOOL] {tool_name} ✅ Completed in {execution_time:.2f}s")
                    if result_summary:
                        print(f"   Result: {result_summary}")

            elif event['type'] == 'delegation_start':
                agent = event['data']['agent']
                print(f"\n👥 [DELEGATION] Transferring to {agent}...", flush=True)

            elif event['type'] == 'delegation_complete':
                agent = event['data']['agent']
                print(f"👥 [DELEGATION] {agent} completed", flush=True)

            elif event['type'] == 'iteration_start':
                if event['iteration'] > 0:
                    print(f"\n🔄 [ITERATION {event['iteration']}] Analyzing...", flush=True)

            elif event['type'] == 'error':
                print(f"\n❌ [ERROR] {event['data']['message']}", flush=True)

            elif event['type'] == 'final_response':
                response_parts.append(event['data']['text'])
                break

        print(f"\n📊 Events processed: {event_count}")
        print("-" * 50)

if __name__ == "__main__":
    asyncio.run(demo_streaming())