from typing import List, Type

from .base import Module
from .metadata import MetadataExtractor
from .dialogue import DialogueParser
from .flags import FlagTracker

# Define the module order for the full pipeline
PIPELINE_ORDER: List[Type[Module]] = [
    MetadataExtractor,
    DialogueParser,
    FlagTracker
]

__all__ = [
    'Module',
    'MetadataExtractor', 
    'DialogueParser', 
    'FlagTracker', 
    'PIPELINE_ORDER'
]
