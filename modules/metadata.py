import re
import os
import json
import logging
from typing import Dict, Any, List, Optional, Set, Tuple
from .base import Module

logger = logging.getLogger("xtrakt")

class MetadataExtractor(Module):
    """
    Module for extracting metadata from narrative text.
    
    This module identifies:
    - Title and author information
    - Characters mentioned in the text
    - Setting information
    - Tags and themes
    """
    
    def __init__(self):
        super().__init__()
        
    def process(self, content: str, previous_output: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Extract metadata from the content.
        
        Args:
            content: The raw content to process
            previous_output: Output from previous module (not used in this module)
            
        Returns:
            Dictionary containing extracted metadata
        """
        logger.info("Extracting metadata")
        
        # Initialize metadata structure
        metadata = {
            "title": "",
            "author": "",
            "characters": [],
            "locations": [],
            "tags": [],
            "summary": ""
        }
        
        # Extract frontmatter if present
        frontmatter, content_without_frontmatter = self._extract_frontmatter(content)
        if frontmatter:
            self._process_frontmatter(frontmatter, metadata)
            
        # Use content without frontmatter for further processing
        processed_content = content_without_frontmatter if content_without_frontmatter else content
        
        # Extract title if not in frontmatter
        if not metadata["title"]:
            metadata["title"] = self._extract_title(processed_content)
            
        # Extract character names from special annotations
        character_annotations = self._extract_character_annotations(processed_content)
        if character_annotations:
            metadata["characters"] = list(character_annotations)
            
        # Infer character names from text if none were explicitly defined
        if not metadata["characters"]:
            inferred_characters = self._infer_characters_from_text(processed_content)
            metadata["characters"] = list(inferred_characters)
            
        # Extract location information
        metadata["locations"] = list(self._extract_locations(processed_content))
        
        # Extract tags
        metadata["tags"] = list(self._extract_tags(processed_content))
        
        # Extract summary if present in annotations
        metadata["summary"] = self._extract_summary(processed_content)
        
        return metadata
        
    def _extract_frontmatter(self, content: str) -> Tuple[str, str]:
        """
        Extract YAML frontmatter if present (between --- markers).
        
        Args:
            content: The raw content
            
        Returns:
            Tuple of (frontmatter, content_without_frontmatter)
        """
        frontmatter_pattern = r'^---\s*\n(.*?)\n---\s*\n'
        match = re.search(frontmatter_pattern, content, re.DOTALL)
        
        if match:
            frontmatter = match.group(1)
            content_without_frontmatter = content[match.end():]
            return frontmatter, content_without_frontmatter
            
        return "", content
        
    def _process_frontmatter(self, frontmatter: str, metadata: Dict[str, Any]) -> None:
        """
        Process YAML frontmatter and update metadata.
        
        Args:
            frontmatter: The extracted frontmatter
            metadata: The metadata dict to update
        """
        for line in frontmatter.split('\n'):
            line = line.strip()
            if not line or ':' not in line:
                continue
                
            key, value = line.split(':', 1)
            key = key.strip().lower()
            value = value.strip()
            
            if key == 'title':
                metadata["title"] = value
            elif key == 'author':
                metadata["author"] = value
            elif key == 'characters':
                chars = [c.strip() for c in value.split(',')]
                metadata["characters"].extend(chars)
            elif key == 'locations' or key == 'setting':
                locs = [l.strip() for l in value.split(',')]
                metadata["locations"].extend(locs)
            elif key == 'tags':
                tags = [t.strip() for t in value.split(',')]
                metadata["tags"].extend(tags)
            elif key == 'summary':
                metadata["summary"] = value
                
    def _extract_title(self, content: str) -> str:
        """
        Extract title from the content.
        
        Args:
            content: The content to process
            
        Returns:
            Extracted title or empty string
        """
        # Look for first # heading
        title_match = re.search(r'^#\s+(.+)$', content, re.MULTILINE)
        if title_match:
            return title_match.group(1).strip()
            
        # Otherwise, try to use first line
        lines = content.split('\n')
        for line in lines:
            line = line.strip()
            if line:
                # Cap title length
                return line[:100] if len(line) > 100 else line
                
        return ""
        
    def _extract_character_annotations(self, content: str) -> Set[str]:
        """
        Extract character names from @character annotations.
        
        Args:
            content: The content to process
            
        Returns:
            Set of character names
        """
        characters = set()
        
        # Look for @character annotations
        char_pattern = r'@characters?\s*:?\s*([^@\n]+)'
        matches = re.finditer(char_pattern, content, re.IGNORECASE)
        
        for match in matches:
            char_list = match.group(1).strip()
            # Split by comma or semicolon, preserving the full character names
            for char in re.split(r',|;', char_list):
                char = char.strip()
                if char:
                    # Add character name exactly as it appears in the annotation
                    characters.add(char)
                    
                    # For multi-word names, also log them to debug output
                    if ' ' in char:
                        logger.debug(f"Detected multi-word character name: {char}")
                    
        return characters
        
    def _infer_characters_from_text(self, content: str) -> Set[str]:
        """
        Infer character names from dialogue attribution and narrative context.
        
        Args:
            content: The content to process
            
        Returns:
            Set of inferred character names
        """
        characters = set()
        
        # Pattern to match dialogue attribution with support for multi-word names
        # Examples: "Text," said John Smith. | The Doctor said, "Text" | "Text," Mr. Smith replied
        # This pattern captures compound names (including titles and multi-word names)
        title_pattern = r'(?:Mr\.|Mrs\.|Ms\.|Dr\.|The)'
        name_pattern = r'(?:' + title_pattern + r'|[A-Z])[a-z\'-]+'
        compound_name_pattern = r'(?:' + name_pattern + r'\s*)+' 
        
        dialogue_patterns = [
            # "Text," said John Smith.
            r'"[^"]+(?:,|\.|\?|!)"\s+(?:said|replied|asked|shouted|whispered|mumbled|suggested|continued)\s+(' + compound_name_pattern + r')',
            
            # John Smith said, "Text"
            r'(' + compound_name_pattern + r')\s+(?:said|replied|asked|shouted|whispered|mumbled|suggested|continued),\s+"[^"]+"',
            
            # "Text," John Smith replied
            r'"[^"]+(?:,|\.|\?|!)"\s+(' + compound_name_pattern + r')\s+(?:said|replied|asked|shouted|whispered|mumbled|suggested|continued)',
            
            # "Text" said John Smith
            r'"[^"]+"\s+(?:said|replied|asked|shouted|whispered|mumbled|suggested|continued)\s+(' + compound_name_pattern + r')',
            
            # Character: "Text"
            r'(' + compound_name_pattern + r'):\s*"[^"]+"'
        ]
        
        # Apply all dialogue patterns to find character names
        for pattern in dialogue_patterns:
            matches = re.finditer(pattern, content)
            for match in matches:
                character = match.group(1).strip()
                if character and len(character) > 1:  # Avoid single-letter matches
                    characters.add(character)
        
        # If still no characters found, look for capitalized names that appear multiple times
        if not characters:
            # Find full names (compound names with titles)
            name_pattern = r'\b(' + compound_name_pattern + r')\b'
            name_candidates = re.findall(name_pattern, content)
            
            # Count occurrences and keep those that appear multiple times
            from collections import Counter
            name_counter = Counter(name_candidates)
            
            # Only consider names that appear at least twice
            for name, count in name_counter.items():
                if count >= 2 and len(name) > 3:  # Ensure name is substantial
                    characters.add(name)
                    
        return characters
        
    def _extract_locations(self, content: str) -> Set[str]:
        """
        Extract location information from @location annotations.
        
        Args:
            content: The content to process
            
        Returns:
            Set of location names
        """
        locations = set()
        
        # Look for @location annotations
        loc_pattern = r'@(?:location|setting|place)s?\s*:?\s*([^@\n]+)'
        matches = re.finditer(loc_pattern, content, re.IGNORECASE)
        
        for match in matches:
            loc_list = match.group(1).strip()
            for loc in re.split(r',|;', loc_list):
                loc = loc.strip()
                if loc:
                    locations.add(loc)
                    
        return locations
        
    def _extract_tags(self, content: str) -> Set[str]:
        """
        Extract tags from @tag annotations.
        
        Args:
            content: The content to process
            
        Returns:
            Set of tags
        """
        tags = set()
        
        # Look for @tag annotations
        tag_pattern = r'@tags?\s*:?\s*([^@\n]+)'
        matches = re.finditer(tag_pattern, content, re.IGNORECASE)
        
        for match in matches:
            tag_list = match.group(1).strip()
            for tag in re.split(r',|;', tag_list):
                tag = tag.strip()
                if tag:
                    tags.add(tag)
                    
        return tags
        
    def _extract_summary(self, content: str) -> str:
        """
        Extract summary from @summary annotation.
        
        Args:
            content: The content to process
            
        Returns:
            Summary text or empty string
        """
        # Look for @summary annotation
        summary_pattern = r'@summary\s*:?\s*([^@\n]+)'
        match = re.search(summary_pattern, content, re.IGNORECASE)
        
        if match:
            return match.group(1).strip()
            
        return ""
