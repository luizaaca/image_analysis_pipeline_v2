from dataclasses import dataclass, field
from typing import List, Optional

@dataclass
class IptcData:
    """A data class to hold IPTC metadata fields."""
    object_name: Optional[str] = None
    caption_abstract: Optional[str] = None
    keywords: List[str] = field(default_factory=list)
    category: Optional[str] = None
    supplemental_category: List[str] = field(default_factory=list)
    special_instructions: Optional[str] = None
    byline: Optional[str] = None
    byline_title: Optional[str] = None
    credit: Optional[str] = None
    source: Optional[str] = None
    copyright_notice: Optional[str] = None
    contact: Optional[str] = None
    city: Optional[str] = None
    province_state: Optional[str] = None
    country_name: Optional[str] = None
    country_code: Optional[str] = None
    date_created: Optional[str] = None
    time_created: Optional[str] = None