from datetime import datetime
from typing import List, Optional, Dict, Any
from packages.common.schemas.base import BaseSchema

class ExternalLink(BaseSchema):
    name: str
    url: str

class CreatorProfileResponse(BaseSchema):
    username: str
    nick_name: str
    avatar_url: Optional[str] = None
    positioning: Optional[str] = None
    bio: Optional[str] = None
    expertise_tags: Optional[List[str]] = None
    external_links: Optional[List[Dict[str, str]]] = None # List of dicts like {"name": "...", "url": "..."}

class PublicAgentResponse(BaseSchema):
    id: int
    name: str
    description: Optional[str] = None
    tags: Optional[List[str]] = None
    example_questions: Optional[List[str]] = None
    example_dialogue: Optional[str] = None
    is_featured: bool
    use_count: int
    version: Optional[str] = None
    published_at: Optional[datetime] = None

class CreatorPageResponse(BaseSchema):
    creator: CreatorProfileResponse
    featured_agents: List[PublicAgentResponse]
    all_agents: List[PublicAgentResponse]


