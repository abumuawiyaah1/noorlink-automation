from __future__ import annotations

from datetime import datetime
from typing import Any, List, Optional

from sqlalchemy import DateTime, SmallInteger, String, Text, func
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base


class CreatorOutreachCompetitorPolicy(Base):
    __tablename__ = "creator_outreach_competitor_policy"

    id: Mapped[int] = mapped_column(SmallInteger, primary_key=True, default=1)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    summary: Mapped[str] = mapped_column(Text, nullable=False, default="")
    brands: Mapped[List[Any]] = mapped_column(JSONB, nullable=False, default=list)
    ig_handles: Mapped[List[Any]] = mapped_column(JSONB, nullable=False, default=list)
    caption_markers: Mapped[List[Any]] = mapped_column(JSONB, nullable=False, default=list)
    ig_search_line_short: Mapped[str] = mapped_column(Text, nullable=False, default="")
    blog_search_terms: Mapped[str] = mapped_column(Text, nullable=False, default="")
    steps: Mapped[List[Any]] = mapped_column(JSONB, nullable=False, default=list)
    gift_allowed_risks: Mapped[Optional[List[str]]] = mapped_column(
        ARRAY(String), nullable=False, server_default="{'clear','caution'}"
    )