"""
Gmail Integration for ProHunt AI Brain
Learns from email conversations and extracts knowledge
"""

from typing import List, Dict, Optional, Tuple
from datetime import datetime, timedelta
import asyncio
import base64
import re
from enum import Enum
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
import pickle
import os
import json

class EmailCategory(Enum):
    INVESTOR = "investor"
    CUSTOMER = "customer"
    TEAM = "team"
    VENDOR = "vendor"
    RECRUITMENT = "recruitment"
    GENERAL = "general"

class GmailIntegration:
    """
    Production-grade Gmail integration with intelligent email processing
    """

    def __init__(self, credentials_file: str = None, token_file: str = "gmail_token.pickle",
                 knowledge_engine=None):
        self.credentials_file = credentials_file
        self.token_file = token_file
        self.knowledge_engine = knowledge_engine
        self.service = None
        self.processed_emails = set()  # Track processed email IDs
        self.email_patterns = self._initialize_patterns()
        self.important_domains = self._load_important_domains()

    def _initialize_patterns(self) -> Dict:
        """
        Initialize regex patterns for email categorization
        """
        return {
            "investor": [
                r"funding|investment|valuation|series [a-z]|term sheet",
                r"portfolio|venture|capital|equity|shares",
                r"due diligence|pitch deck|investor deck"
            ],
            "customer": [
                r"subscription|pricing|demo|trial|features",
                r"support|issue|bug|problem|complaint",
                r"feedback|review|testimonial|satisfaction"
            ],
            "recruitment": [
                r"candidate|interview|resume|cv|application",
                r"hiring|position|role|job|opening",
                r"offer letter|compensation|salary"
            ],
            "team": [
                r"standup|meeting|sprint|retrospective",
                r"project|milestone|deadline|deliverable",
                r"team update|progress report|status"
            ]
        }

    def _load_important_domains(self) -> List[str]:
        """
        Load list of important email domains to prioritize
        """
        return [
            # Investor domains
            "sequoiacap.com", "a16z.com", "greylock.com", "benchmark.com",
            "accel.com", "kleinerperkins.com", "gv.com", "nea.com",

            # Customer domains (will be dynamically updated)
            "gmail.com", "outlook.com", "yahoo.com",  # Personal emails

            # Business domains
            "linkedin.com", "indeed.com", "glassdoor.com"  # Job platforms
        ]

    async def authenticate(self):
        """
        Authenticate with Gmail API
        """
        SCOPES = [
            'https://www.googleapis.com/auth/gmail.readonly',
            'https://www.googleapis.com/auth/gmail.modify',
            'https://www.googleapis.com/auth/gmail.labels'
        ]

        creds = None

        # Load token if exists
        if os.path.exists(self.token_file):
            with open(self.token_file, 'rb') as token:
                creds = pickle.load(token)

        # Refresh or get new token
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
            else:
                if not self.credentials_file:
                    raise ValueError("Credentials file required for first authentication")

                flow = Flow.from_client_secrets_file(
                    self.credentials_file, SCOPES,
                    redirect_uri='urn:ietf:wg:oauth:2.0:oob'
                )

                auth_url, _ = flow.authorization_url(prompt='consent')
                print(f"Please visit this URL to authorize: {auth_url}")
                code = input("Enter the authorization code: ")

                flow.fetch_token(code=code)
                creds = flow.credentials

            # Save credentials
            with open(self.token_file, 'wb') as token:
                pickle.dump(creds, token)

        self.service = build('gmail', 'v1', credentials=creds)
        return True

    async def sync_emails(self, query: str = None, max_results: int = 100,
                         days_back: int = 30) -> Dict:
        """
        Sync emails from Gmail with intelligent filtering
        """
        if not self.service:
            await self.authenticate()

        results = {
            "emails_processed": 0,
            "new_knowledge": [],
            "categories": {},
            "errors": []
        }

        try:
            # Build query
            if not query:
                date_filter = (datetime.now() - timedelta(days=days_back)).strftime('%Y/%m/%d')
                query = f"after:{date_filter}"

            # Get emails
            response = self.service.users().messages().list(
                userId='me',
                q=query,
                maxResults=max_results
            ).execute()

            messages = response.get('messages', [])

            for message in messages:
                if message['id'] not in self.processed_emails:
                    email_data = await self._process_email(message['id'])
                    if email_data:
                        results["new_knowledge"].append(email_data)
                        results["emails_processed"] += 1

                        # Track categories
                        category = email_data.get("category", "general")
                        results["categories"][category] = results["categories"].get(category, 0) + 1

                        # Store in knowledge engine
                        if self.knowledge_engine:
                            await self._store_email_knowledge(email_data)

                        self.processed_emails.add(message['id'])

        except Exception as e:
            results["errors"].append(f"Sync error: {str(e)}")

        return results

    async def _process_email(self, email_id: str) -> Optional[Dict]:
        """
        Process individual email and extract knowledge
        """
        try:
            # Get email details
            email = self.service.users().messages().get(
                userId='me',
                id=email_id
            ).execute()

            # Extract headers
            headers = self._extract_headers(email['payload']['headers'])

            # Extract body
            body = self._extract_body(email['payload'])

            # Clean and process content
            cleaned_body = self._clean_email_content(body)

            # Categorize email
            category = self._categorize_email(headers, cleaned_body)

            # Extract entities and insights
            insights = self._extract_insights(cleaned_body, category)

            # Determine importance score
            importance = self._calculate_importance(headers, category, insights)

            return {
                "id": email_id,
                "subject": headers.get("subject", "No Subject"),
                "from": headers.get("from", "Unknown"),
                "to": headers.get("to", ""),
                "date": headers.get("date", ""),
                "category": category.value,
                "body": cleaned_body[:2000],  # Limit size
                "insights": insights,
                "importance": importance,
                "thread_id": email.get("threadId"),
                "labels": email.get("labelIds", [])
            }

        except Exception as e:
            print(f"Error processing email {email_id}: {e}")
            return None

    def _extract_headers(self, headers: List[Dict]) -> Dict:
        """
        Extract relevant headers from email
        """
        header_dict = {}
        important_headers = ["From", "To", "Subject", "Date", "Cc", "Reply-To"]

        for header in headers:
            name = header.get("name")
            if name in important_headers:
                header_dict[name.lower()] = header.get("value", "")

        return header_dict

    def _extract_body(self, payload: Dict) -> str:
        """
        Extract email body from payload
        """
        body = ""

        if 'parts' in payload:
            for part in payload['parts']:
                if part['mimeType'] == 'text/plain':
                    data = part['body']['data']
                    body += base64.urlsafe_b64decode(data).decode('utf-8', errors='ignore')
                elif part['mimeType'] == 'text/html' and not body:
                    data = part['body']['data']
                    html = base64.urlsafe_b64decode(data).decode('utf-8', errors='ignore')
                    body = self._html_to_text(html)
        elif payload.get('body', {}).get('data'):
            body = base64.urlsafe_b64decode(
                payload['body']['data']).decode('utf-8', errors='ignore')

        return body

    def _html_to_text(self, html: str) -> str:
        """
        Convert HTML to plain text
        """
        from bs4 import BeautifulSoup

        soup = BeautifulSoup(html, 'html.parser')

        # Remove script and style elements
        for script in soup(["script", "style"]):
            script.decompose()

        text = soup.get_text()
        lines = (line.strip() for line in text.splitlines())
        chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
        text = '\n'.join(chunk for chunk in chunks if chunk)

        return text

    def _clean_email_content(self, content: str) -> str:
        """
        Clean email content removing signatures, quotes, etc.
        """
        lines = content.split('\n')
        cleaned_lines = []
        in_quote = False

        for line in lines:
            # Skip quoted text
            if line.startswith('>'):
                in_quote = True
                continue

            # Skip common signature indicators
            if any(sig in line.lower() for sig in ['regards', 'sincerely', 'best,', 'thanks,']):
                break

            # Skip forwarded message headers
            if 'forwarded message' in line.lower():
                break

            # Skip reply separators
            if re.match(r'^-+\s*original message\s*-+', line, re.IGNORECASE):
                break

            if not in_quote:
                cleaned_lines.append(line)

        return '\n'.join(cleaned_lines).strip()

    def _categorize_email(self, headers: Dict, body: str) -> EmailCategory:
        """
        Categorize email based on content and sender
        """
        from_email = headers.get("from", "").lower()
        subject = headers.get("subject", "").lower()
        combined_text = f"{subject} {body[:500]}".lower()

        # Check sender domain
        for domain in self.important_domains[:10]:  # Check investor domains
            if domain in from_email:
                return EmailCategory.INVESTOR

        # Check patterns
        for category, patterns in self.email_patterns.items():
            for pattern in patterns:
                if re.search(pattern, combined_text, re.IGNORECASE):
                    return EmailCategory[category.upper()]

        # Check if from team member (simplified check)
        if any(domain in from_email for domain in ["prohunt.ai", "prohunt.com"]):
            return EmailCategory.TEAM

        return EmailCategory.GENERAL

    def _extract_insights(self, content: str, category: EmailCategory) -> Dict:
        """
        Extract key insights based on email category
        """
        insights = {
            "key_points": [],
            "action_items": [],
            "entities": [],
            "sentiment": "neutral"
        }

        # Extract action items
        action_patterns = [
            r"(?:please|could you|can you|will you|would you)\s+([^.?]+)",
            r"(?:need to|have to|must|should)\s+([^.?]+)",
            r"(?:action item|todo|task):\s*([^.?]+)"
        ]

        for pattern in action_patterns:
            matches = re.findall(pattern, content, re.IGNORECASE)
            insights["action_items"].extend(matches[:3])  # Limit to 3

        # Extract key points based on category
        if category == EmailCategory.INVESTOR:
            # Look for numbers, percentages, funding amounts
            number_patterns = [
                r"\$[\d,]+[MKB]?",  # Dollar amounts
                r"\d+%",  # Percentages
                r"series [a-z]",  # Funding rounds
                r"\d+x",  # Multiples
            ]
            for pattern in number_patterns:
                matches = re.findall(pattern, content, re.IGNORECASE)
                insights["key_points"].extend(matches)

        elif category == EmailCategory.CUSTOMER:
            # Look for feature requests, issues
            if "feature" in content.lower():
                insights["key_points"].append("Feature request mentioned")
            if "issue" in content.lower() or "problem" in content.lower():
                insights["key_points"].append("Issue reported")

        # Simple sentiment analysis
        positive_words = ["great", "excellent", "happy", "pleased", "wonderful", "fantastic"]
        negative_words = ["disappointed", "frustrated", "unhappy", "problem", "issue", "concern"]

        content_lower = content.lower()
        positive_count = sum(1 for word in positive_words if word in content_lower)
        negative_count = sum(1 for word in negative_words if word in content_lower)

        if positive_count > negative_count:
            insights["sentiment"] = "positive"
        elif negative_count > positive_count:
            insights["sentiment"] = "negative"

        return insights

    def _calculate_importance(self, headers: Dict, category: EmailCategory,
                             insights: Dict) -> float:
        """
        Calculate importance score (0-1)
        """
        score = 0.5  # Base score

        # Category importance
        category_scores = {
            EmailCategory.INVESTOR: 0.9,
            EmailCategory.CUSTOMER: 0.8,
            EmailCategory.RECRUITMENT: 0.7,
            EmailCategory.TEAM: 0.6,
            EmailCategory.VENDOR: 0.5,
            EmailCategory.GENERAL: 0.3
        }
        score = category_scores.get(category, 0.5)

        # Boost for action items
        if insights["action_items"]:
            score += 0.1

        # Boost for key entities/amounts
        if insights["key_points"]:
            score += 0.1

        # Adjust for sentiment
        if insights["sentiment"] == "negative":
            score += 0.1  # Negative feedback is important

        # Check sender importance
        from_email = headers.get("from", "").lower()
        for domain in self.important_domains[:10]:
            if domain in from_email:
                score += 0.2
                break

        return min(score, 1.0)  # Cap at 1.0

    async def _store_email_knowledge(self, email_data: Dict):
        """
        Store email knowledge in the knowledge engine
        """
        if not self.knowledge_engine:
            return

        from ..knowledge_engine import SourceType

        # Prepare content
        content = f"""
Email from: {email_data['from']}
Subject: {email_data['subject']}
Date: {email_data['date']}
Category: {email_data['category']}

Content:
{email_data['body']}

Key Insights:
- Action Items: {', '.join(email_data['insights']['action_items'])}
- Key Points: {', '.join(email_data['insights']['key_points'])}
- Sentiment: {email_data['insights']['sentiment']}
"""

        metadata = {
            "email_id": email_data["id"],
            "from": email_data["from"],
            "subject": email_data["subject"],
            "category": email_data["category"],
            "importance": email_data["importance"],
            "thread_id": email_data.get("thread_id"),
            "insights": email_data["insights"]
        }

        # Determine source type based on category
        source_map = {
            "investor": SourceType.INVESTOR_DOC,
            "team": SourceType.TEAM_INPUT,
            "customer": SourceType.INTERNAL,
            "general": SourceType.INTERNAL
        }

        source_type = source_map.get(email_data["category"], SourceType.INTERNAL)

        await self.knowledge_engine.add_knowledge(
            content=content,
            source_type=source_type,
            metadata=metadata
        )

    async def monitor_inbox(self, callback, check_interval: int = 300):
        """
        Monitor inbox for new emails
        """
        if not self.service:
            await self.authenticate()

        while True:
            try:
                # Check for new emails
                results = await self.sync_emails(
                    query="is:unread",
                    max_results=10
                )

                if results["emails_processed"] > 0:
                    # Trigger callback with new emails
                    await callback(results["new_knowledge"])

                    # Mark as read
                    for email in results["new_knowledge"]:
                        self.service.users().messages().modify(
                            userId='me',
                            id=email["id"],
                            body={'removeLabelIds': ['UNREAD']}
                        ).execute()

                await asyncio.sleep(check_interval)

            except Exception as e:
                print(f"Monitoring error: {e}")
                await asyncio.sleep(check_interval)

    async def search_emails(self, query: str, max_results: int = 20) -> List[Dict]:
        """
        Search emails with Gmail query syntax
        """
        if not self.service:
            await self.authenticate()

        try:
            response = self.service.users().messages().list(
                userId='me',
                q=query,
                maxResults=max_results
            ).execute()

            messages = response.get('messages', [])
            results = []

            for message in messages:
                email_data = await self._process_email(message['id'])
                if email_data:
                    results.append(email_data)

            return results

        except Exception as e:
            print(f"Search error: {e}")
            return []