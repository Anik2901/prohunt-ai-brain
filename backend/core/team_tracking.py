"""
Team Contribution Tracking System
Tracks individual team member contributions and knowledge additions
"""

from typing import Dict, List, Optional
from datetime import datetime
from enum import Enum
import json
import hashlib
from sqlalchemy import Column, String, Integer, DateTime, Float, JSON, ForeignKey, Text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship

Base = declarative_base()

class ContributionType(Enum):
    KNOWLEDGE_ADDED = "knowledge_added"
    QUESTION_ASKED = "question_asked"
    FEEDBACK_GIVEN = "feedback_given"
    DOCUMENT_UPLOADED = "document_uploaded"
    INTEGRATION_SYNCED = "integration_synced"
    CONVERSATION = "conversation"

class TeamMember(Base):
    """
    Model for team members with individual tracking
    """
    __tablename__ = 'team_members'

    id = Column(String, primary_key=True)
    email = Column(String, unique=True, nullable=False)
    name = Column(String, nullable=False)
    role = Column(String)  # developer, designer, manager, etc.
    department = Column(String)  # engineering, product, sales, etc.
    avatar_url = Column(String)
    created_at = Column(DateTime, default=datetime.utcnow)
    last_active = Column(DateTime)

    # Personal settings
    preferences = Column(JSON)  # UI preferences, notification settings
    api_key = Column(String, unique=True)

    # Knowledge specialization
    expertise_areas = Column(JSON)  # ["backend", "investor-relations", "product"]

    # Statistics
    total_contributions = Column(Integer, default=0)
    knowledge_score = Column(Float, default=0.0)
    questions_asked = Column(Integer, default=0)
    questions_answered = Column(Integer, default=0)

    # Relationships
    contributions = relationship("Contribution", back_populates="member")
    knowledge_nodes = relationship("TeamKnowledge", back_populates="contributor")

class Contribution(Base):
    """
    Track individual contributions
    """
    __tablename__ = 'contributions'

    id = Column(String, primary_key=True)
    member_id = Column(String, ForeignKey('team_members.id'))
    type = Column(String, nullable=False)
    content = Column(Text)
    metadata = Column(JSON)
    timestamp = Column(DateTime, default=datetime.utcnow)
    impact_score = Column(Float, default=1.0)

    # What was contributed
    knowledge_id = Column(String)  # If knowledge was added
    conversation_id = Column(String)  # If it was a conversation
    document_id = Column(String)  # If document was uploaded

    # Relationships
    member = relationship("TeamMember", back_populates="contributions")

class TeamKnowledge(Base):
    """
    Knowledge with contributor attribution
    """
    __tablename__ = 'team_knowledge'

    id = Column(String, primary_key=True)
    content = Column(Text, nullable=False)
    contributor_id = Column(String, ForeignKey('team_members.id'))
    source_type = Column(String)
    category = Column(String)  # product, technical, business, customer

    # Collaboration
    reviewed_by = Column(JSON)  # List of member IDs who reviewed
    edited_by = Column(JSON)  # List of member IDs who edited
    upvotes = Column(JSON)  # Member IDs who upvoted
    downvotes = Column(JSON)  # Member IDs who downvoted

    # Metadata
    tags = Column(JSON)
    visibility = Column(String, default="team")  # team, department, personal
    is_verified = Column(String)  # verified_by member_id

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Usage tracking
    times_referenced = Column(Integer, default=0)
    usefulness_score = Column(Float, default=0.0)

    # Relationships
    contributor = relationship("TeamMember", back_populates="knowledge_nodes")

class TeamTracker:
    """
    Manages team contributions and personalization
    """

    def __init__(self, db_session):
        self.db_session = db_session
        self.contribution_weights = {
            ContributionType.KNOWLEDGE_ADDED: 5.0,
            ContributionType.DOCUMENT_UPLOADED: 4.0,
            ContributionType.FEEDBACK_GIVEN: 2.0,
            ContributionType.QUESTION_ASKED: 1.0,
            ContributionType.CONVERSATION: 1.5,
            ContributionType.INTEGRATION_SYNCED: 3.0
        }

    async def identify_member(self, identifier: str) -> Optional[TeamMember]:
        """
        Identify team member by email, api_key, or id
        """
        async with self.db_session() as session:
            # Try different identifiers
            member = await session.execute(
                select(TeamMember).where(
                    (TeamMember.email == identifier) |
                    (TeamMember.api_key == identifier) |
                    (TeamMember.id == identifier)
                )
            )
            return member.scalar_one_or_none()

    async def track_contribution(
        self,
        member_id: str,
        contribution_type: ContributionType,
        content: str = None,
        metadata: Dict = None
    ) -> str:
        """
        Track a team member's contribution
        """
        contribution_id = hashlib.md5(
            f"{member_id}{contribution_type.value}{datetime.now()}".encode()
        ).hexdigest()

        async with self.db_session() as session:
            # Create contribution record
            contribution = Contribution(
                id=contribution_id,
                member_id=member_id,
                type=contribution_type.value,
                content=content,
                metadata=metadata,
                impact_score=self.contribution_weights[contribution_type]
            )
            session.add(contribution)

            # Update member statistics
            member = await session.get(TeamMember, member_id)
            if member:
                member.total_contributions += 1
                member.knowledge_score += self.contribution_weights[contribution_type]
                member.last_active = datetime.now()

                if contribution_type == ContributionType.QUESTION_ASKED:
                    member.questions_asked += 1

            await session.commit()

        return contribution_id

    async def get_member_dashboard(self, member_id: str) -> Dict:
        """
        Get personalized dashboard for team member
        """
        async with self.db_session() as session:
            member = await session.get(TeamMember, member_id)
            if not member:
                return {}

            # Get recent contributions
            recent_contributions = await session.execute(
                select(Contribution)
                .where(Contribution.member_id == member_id)
                .order_by(Contribution.timestamp.desc())
                .limit(10)
            )

            # Get member's knowledge nodes
            knowledge_nodes = await session.execute(
                select(TeamKnowledge)
                .where(TeamKnowledge.contributor_id == member_id)
                .order_by(TeamKnowledge.created_at.desc())
                .limit(5)
            )

            return {
                "member": {
                    "name": member.name,
                    "role": member.role,
                    "department": member.department,
                    "expertise": member.expertise_areas
                },
                "stats": {
                    "total_contributions": member.total_contributions,
                    "knowledge_score": member.knowledge_score,
                    "questions_asked": member.questions_asked,
                    "questions_answered": member.questions_answered,
                    "last_active": member.last_active.isoformat() if member.last_active else None
                },
                "recent_activity": [
                    {
                        "type": c.type,
                        "content": c.content[:100] if c.content else None,
                        "timestamp": c.timestamp.isoformat(),
                        "impact": c.impact_score
                    }
                    for c in recent_contributions.scalars()
                ],
                "knowledge_contributed": [
                    {
                        "id": k.id,
                        "category": k.category,
                        "content": k.content[:200],
                        "usefulness": k.usefulness_score,
                        "references": k.times_referenced
                    }
                    for k in knowledge_nodes.scalars()
                ]
            }

    async def get_team_leaderboard(self, period: str = "week") -> List[Dict]:
        """
        Get team leaderboard for contributions
        """
        async with self.db_session() as session:
            # Calculate time filter
            if period == "week":
                since = datetime.now() - timedelta(days=7)
            elif period == "month":
                since = datetime.now() - timedelta(days=30)
            else:
                since = datetime.min

            # Get top contributors
            members = await session.execute(
                select(TeamMember)
                .where(TeamMember.last_active >= since)
                .order_by(TeamMember.knowledge_score.desc())
                .limit(10)
            )

            leaderboard = []
            for member in members.scalars():
                # Get contribution breakdown
                contributions = await session.execute(
                    select(
                        Contribution.type,
                        func.count(Contribution.id),
                        func.sum(Contribution.impact_score)
                    )
                    .where(
                        Contribution.member_id == member.id,
                        Contribution.timestamp >= since
                    )
                    .group_by(Contribution.type)
                )

                breakdown = {
                    row[0]: {"count": row[1], "impact": row[2]}
                    for row in contributions
                }

                leaderboard.append({
                    "member": {
                        "id": member.id,
                        "name": member.name,
                        "role": member.role,
                        "avatar": member.avatar_url
                    },
                    "score": member.knowledge_score,
                    "contributions": member.total_contributions,
                    "breakdown": breakdown,
                    "badges": self._calculate_badges(member, breakdown)
                })

            return leaderboard

    def _calculate_badges(self, member: TeamMember, breakdown: Dict) -> List[str]:
        """
        Calculate achievement badges for team member
        """
        badges = []

        # Contribution milestones
        if member.total_contributions >= 100:
            badges.append("🏆 Centurion")
        elif member.total_contributions >= 50:
            badges.append("⭐ Rising Star")
        elif member.total_contributions >= 10:
            badges.append("🌱 Contributor")

        # Specialization badges
        if member.questions_answered >= 20:
            badges.append("🎓 Mentor")

        if breakdown.get("knowledge_added", {}).get("count", 0) >= 10:
            badges.append("📚 Knowledge Keeper")

        if breakdown.get("document_uploaded", {}).get("count", 0) >= 5:
            badges.append("📄 Archivist")

        # Score-based badges
        if member.knowledge_score >= 500:
            badges.append("🌟 Expert")
        elif member.knowledge_score >= 200:
            badges.append("💡 Specialist")

        return badges

    async def suggest_collaborators(
        self,
        member_id: str,
        topic: str
    ) -> List[Dict]:
        """
        Suggest team members to collaborate with based on expertise
        """
        async with self.db_session() as session:
            # Find members with relevant expertise
            all_members = await session.execute(
                select(TeamMember).where(TeamMember.id != member_id)
            )

            suggestions = []
            for member in all_members.scalars():
                if not member.expertise_areas:
                    continue

                # Check expertise match
                relevance = 0
                for area in member.expertise_areas:
                    if area.lower() in topic.lower():
                        relevance += 1

                if relevance > 0:
                    # Get their recent activity in this area
                    recent_knowledge = await session.execute(
                        select(func.count(TeamKnowledge.id))
                        .where(
                            TeamKnowledge.contributor_id == member.id,
                            TeamKnowledge.category.in_(member.expertise_areas)
                        )
                    )

                    suggestions.append({
                        "member": {
                            "id": member.id,
                            "name": member.name,
                            "role": member.role
                        },
                        "expertise": member.expertise_areas,
                        "relevance": relevance,
                        "contributions": recent_knowledge.scalar(),
                        "last_active": member.last_active.isoformat() if member.last_active else None
                    })

            # Sort by relevance and activity
            suggestions.sort(key=lambda x: (x["relevance"], x["contributions"]), reverse=True)

            return suggestions[:5]

class PersonalizedKnowledge:
    """
    Personalize knowledge based on team member's role and history
    """

    def __init__(self, team_tracker: TeamTracker):
        self.team_tracker = team_tracker

    async def get_personalized_response(
        self,
        member_id: str,
        query: str,
        knowledge_results: List[Dict]
    ) -> List[Dict]:
        """
        Personalize knowledge results based on member's profile
        """
        member = await self.team_tracker.identify_member(member_id)
        if not member:
            return knowledge_results

        # Score and rerank based on member's context
        scored_results = []
        for result in knowledge_results:
            score = result.get("confidence", 0.5)

            # Boost score for member's department
            if member.department and member.department in str(result.get("metadata", {})):
                score *= 1.2

            # Boost score for member's expertise areas
            if member.expertise_areas:
                for area in member.expertise_areas:
                    if area in result.get("content", "").lower():
                        score *= 1.1

            # Boost score for content from same team
            if result.get("metadata", {}).get("contributor_department") == member.department:
                score *= 1.15

            result["personalized_score"] = min(score, 1.0)
            result["personalized_for"] = member_id
            scored_results.append(result)

        # Sort by personalized score
        scored_results.sort(key=lambda x: x["personalized_score"], reverse=True)

        return scored_results