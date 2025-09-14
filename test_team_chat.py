#!/usr/bin/env python3
"""
Test script to demonstrate team member differentiation
"""

import httpx
import json
import time
import sys

# Fix encoding for Windows
if sys.platform == "win32":
    import locale
    locale.setlocale(locale.LC_ALL, '')
    sys.stdout.reconfigure(encoding='utf-8')

API_URL = "http://localhost:8000"

def test_team_chat():
    """Test chat with different team members"""

    # Team member credentials
    team_members = [
        {
            "identifier": "anike@prohunt.ai",
            "name": "Anike",
            "messages": [
                "What's our current investor pipeline?",
                "Show me the latest metrics",
                "What did the team work on today?"
            ]
        },
        {
            "identifier": "teammate1@prohunt.ai",
            "name": "Developer",
            "messages": [
                "What's the status of the API integration?",
                "Show me the code architecture",
                "Any bugs reported today?"
            ]
        },
        {
            "identifier": "teammate2@prohunt.ai",
            "name": "Product Manager",
            "messages": [
                "What features are customers requesting?",
                "Show me the product roadmap",
                "What's the user feedback?"
            ]
        }
    ]

    print("="*60)
    print("Testing ProHunt AI Brain - Team Member Differentiation")
    print("="*60)

    # Simulate concurrent conversations
    for member in team_members:
        print(f"\n--- {member['name']} is chatting ---")

        for message in member['messages']:
            print(f"\n{member['name']}: {message}")

            # Send request
            response = httpx.post(
                f"{API_URL}/chat",
                json={
                    "identifier": member["identifier"],
                    "message": message
                }
            )

            if response.status_code == 200:
                data = response.json()
                print(f"AI Response: {data['response']}")
                print(f"Stats: {data['your_stats']}")
            else:
                print(f"Error: {response.text}")

            time.sleep(0.5)  # Small delay between messages

    # Check team activity
    print("\n" + "="*60)
    print("Team Activity Summary")
    print("="*60)

    activity_response = httpx.get(f"{API_URL}/team/activity")
    if activity_response.status_code == 200:
        activity = activity_response.json()
        print(json.dumps(activity, indent=2))

    # Check individual member stats
    print("\n" + "="*60)
    print("Individual Member Statistics")
    print("="*60)

    for member in team_members:
        stats_response = httpx.get(f"{API_URL}/member/{member['identifier']}/stats")
        if stats_response.status_code == 200:
            stats = stats_response.json()
            print(f"\n{member['name']}:")
            print(f"  Total messages: {stats['member']['stats']['messages']}")
            print(f"  Recent conversations: {len(stats['conversations'])}")

if __name__ == "__main__":
    test_team_chat()