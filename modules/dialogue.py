import re
import os
import json
import logging
from typing import Dict, Any, List, Optional, Set, Tuple
from .base import Module

logger = logging.getLogger("xtrakt")

class DialogueParser(Module):
    """
    Module for extracting dialogue from narrative text.
    
    This module identifies:
    - Individual dialogue lines with speaker attribution
    - Conversational groupings
    - Contextual information and emotions
    """
    SYSTEM_SPEAKER = None
    LABEL_TELEMETRY_AS_SYSTEM = True
    
    def __init__(self):
        super().__init__()
        
    def process(self, content: str, previous_output: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Extract dialogue from the content.
        
        Args:
            content: The raw content to process
            previous_output: Output from previous module (metadata)
            
        Returns:
            Dictionary containing extracted dialogue data
        """
        logger.info("Extracting dialogue")
        
        # Initialize dialogue structure
        dialogue_data = {
            "dialogue_lines": [],
            "conversations": [],
            "metadata_available": previous_output is not None
        }
        
        # Use character list from metadata if available
        characters = []
        if previous_output and "characters" in previous_output:
            characters = previous_output["characters"]
            logger.debug(f"Using {len(characters)} characters from metadata")
            
        # Store in cache for speaker validation
        self._known_characters_cache = set(characters)
        
        # Extract dialogue lines
        dialogue_lines = self._extract_dialogue_lines(content, characters)
        dialogue_data["dialogue_lines"] = dialogue_lines
        
        # Group conversations
        if dialogue_lines:
            dialogue_data["conversations"] = self._group_conversations(dialogue_lines)
            
        # Add stats for debugging and profiling
        if logger.level <= logging.DEBUG:
            dialogue_data["stats"] = {
                "total_lines": len(dialogue_lines),
                "conversations": len(dialogue_data["conversations"]),
                "character_counts": self._count_speakers(dialogue_lines)
            }
            
        return dialogue_data
        
    def _extract_dialogue_lines(self, content: str, known_characters: List[str]) -> List[Dict[str, Any]]:
        """
        Extract individual dialogue lines from the content.
        
        Args:
            content: The content to process
            known_characters: List of character names from metadata
            
        Returns:
            List of dialogue line dictionaries
        """
        self._known_characters_cache = known_characters
        dialogue_lines = []
        line_id = 1
        
        # Build the character pattern if we have known characters
        character_pattern = None
        if known_characters:
            # Sort characters by length (longest first) to avoid partial matches
            sorted_characters = sorted(known_characters, key=len, reverse=True)
            # Escape special regex characters in names
            character_names = '|'.join(re.escape(name) for name in sorted_characters)
            character_pattern = rf'({character_names})'
            logger.debug(f"Known characters: {sorted_characters}")
            logger.debug(f"Using character pattern: {character_pattern}")
        
        # Split content into paragraphs - handle different newline styles
        paragraphs = re.split(r'\n\s*\n', content)
        
        # Process each paragraph
        for paragraph_idx, paragraph in enumerate(paragraphs):
            paragraph = paragraph.strip()
            if not paragraph:
                continue
                
            # Skip paragraphs that look like metadata or section headers
            if paragraph.startswith('@') or paragraph.startswith('#'):
                continue
            
            # Check for dialogue patterns
            dialogue = self._extract_dialogue_from_paragraph(paragraph, character_pattern, line_id, paragraph_idx)
            
            # Process the dialogue lines to ensure proper speaker names
            if dialogue:
                # Try to match partial speaker names to full character names
                for line in dialogue:
                    speaker = line["speaker"]
                    
                    # If we have known characters and the speaker isn't already in the list,
                    # try to find if it's a partial match for a full character name
                    if known_characters and speaker and speaker not in known_characters:
                        for character in known_characters:
                            # Check if the character name contains this speaker name or vice versa
                            if (speaker in character and len(speaker) > 2) or (character in speaker and len(character) > 2):
                                logger.debug(f"Replacing partial speaker name '{speaker}' with full name '{character}'")
                                line["speaker"] = character
                                break
                
                dialogue_lines.extend(dialogue)
                line_id += len(dialogue)
                
        return dialogue_lines
        
    def _extract_dialogue_from_paragraph(
        self, paragraph: str, character_pattern: Optional[str], 
        start_id: int, paragraph_idx: int
    ) -> List[Dict[str, Any]]:
        """
        Extract dialogue from a single paragraph.
        
        Args:
            paragraph: The paragraph to process
            character_pattern: Regex pattern for known characters or None
            start_id: Starting ID for dialogue lines
            paragraph_idx: Index of the paragraph in the content
            
        Returns:
            List of dialogue line dictionaries
        """
        dialogue_lines = []
        seen_spans = set()
        
        # Define patterns for compound names with titles
        title_pattern = r'(?:Mr\.|Mrs\.|Ms\.|Dr\.|The)'
        name_pattern = r'(?:' + title_pattern + r'|[A-Z])[a-z\'-]+'
        compound_name_pattern = r'(?:' + name_pattern + r'\s*)+'
        
        # Enhanced patterns to capture different quote styles and formats
        
        # Check for any kind of quotation marks
        if not any(q in paragraph for q in ['"', '"', '"', "'"]):
            # Try the colon patterns even if no quotes are present
            # Pattern: Fully Quoted Dialogue with Colon - works with different quote styles
            quoted_colon_pattern = r'^(' + compound_name_pattern + r'):\s*[""](.+?)[""]\s*[\.\?!,;]?$'
            match = re.search(quoted_colon_pattern, paragraph)
            if match:
                speaker = match.group(1).strip()
                line = match.group(2).strip()
                
                if self._speaker_ok(speaker):
                    dialogue_lines.append({
                        "id": start_id + len(dialogue_lines),
                        "speaker": speaker,
                        "line": line,
                        "paragraph": paragraph_idx,
                        "context": self._extract_context(paragraph, match.start(), match.end())
                    })
                return dialogue_lines
            
            # Unquoted Dialogue Fallback Pattern
            unquoted_pattern = r'^(' + compound_name_pattern + r'):\s*(.+)$'
            match = re.search(unquoted_pattern, paragraph)
            if match:
                speaker = match.group(1).strip()
                line = match.group(2).strip()
                
                if self._speaker_ok(speaker):
                    dialogue_lines.append({
                        "id": start_id + len(dialogue_lines),
                        "speaker": speaker,
                        "line": line,
                        "paragraph": paragraph_idx,
                        "context": self._extract_context(paragraph, match.start(), match.end())
                    })
                return dialogue_lines
            
            return []
        
        # Pattern 1: "Dialogue," said Character. - works with regular and fancy quotes
        pattern1 = r'[""]([^""]+(?:,|\.|\?|!|;))[""][\s\.]*(?:said|replied|asked|shouted|whispered|mumbled|suggested|continued)\s+(' + compound_name_pattern + r')'
        for match in re.finditer(pattern1, paragraph):
            line = match.group(1).strip()
            speaker = match.group(2).strip()
            
            if self._speaker_ok(speaker):
                dialogue_lines.append({
                    "id": start_id + len(dialogue_lines),
                    "speaker": speaker,
                    "line": line,
                    "paragraph": paragraph_idx,
                    "context": self._extract_context(paragraph, match.start(), match.end())
                })
                seen_spans.add(match.span(1))
            
        # Pattern 2: Character said, "Dialogue." - works with regular and fancy quotes
        pattern2 = r'(' + compound_name_pattern + r')\s+(?:said|replied|asked|shouted|whispered|mumbled|suggested|continued),\s*[""]([^""]+)[""]\.*'
        for match in re.finditer(pattern2, paragraph):
            speaker = match.group(1).strip()
            line = match.group(2).strip()
            
            if self._speaker_ok(speaker):
                dialogue_lines.append({
                    "id": start_id + len(dialogue_lines),
                    "speaker": speaker,
                    "line": line,
                    "paragraph": paragraph_idx,
                    "context": self._extract_context(paragraph, match.start(), match.end())
                })
                seen_spans.add(match.span(2))
            
        # Pattern 3: "Dialogue," Character said/replied.
        pattern3 = r'[""]([^""]+(?:,|\.|\?|!|;))[""][\s\.]*(?:|then\s+|suddenly\s+)(' + compound_name_pattern + r')\s+(?:said|replied|asked|shouted|whispered|mumbled|suggested|continued)'
        for match in re.finditer(pattern3, paragraph):
            line = match.group(1).strip()
            speaker = match.group(2).strip()
            
            if self._speaker_ok(speaker):
                dialogue_lines.append({
                    "id": start_id + len(dialogue_lines),
                    "speaker": speaker,
                    "line": line,
                    "paragraph": paragraph_idx,
                    "context": self._extract_context(paragraph, match.start(), match.end())
                })
                seen_spans.add(match.span(1))
            
        # Pattern 4: Fully Quoted Dialogue with Colon
        pattern4 = r'(' + compound_name_pattern + r'):\s*[""](.+?)[""]\s*[\.\?!,;]?'
        for match in re.finditer(pattern4, paragraph):
            speaker = match.group(1).strip()
            line = match.group(2).strip()
            
            if self._speaker_ok(speaker):
                dialogue_lines.append({
                    "id": start_id + len(dialogue_lines),
                    "speaker": speaker,
                    "line": line,
                    "paragraph": paragraph_idx,
                    "context": self._extract_context(paragraph, match.start(), match.end())
                })
                seen_spans.add(match.span(2))
            
        # Pattern 5: Unquoted Dialogue with Colon - only check if no other matches found
        if not dialogue_lines:
            pattern5 = r'(' + compound_name_pattern + r'):\s*(.+)$'
            match = re.search(pattern5, paragraph)
            if match:
                speaker = match.group(1).strip()
                line = match.group(2).strip()
                
                if self._speaker_ok(speaker):
                    dialogue_lines.append({
                        "id": start_id + len(dialogue_lines),
                        "speaker": speaker,
                        "line": line, 
                        "paragraph": paragraph_idx,
                        "context": self._extract_context(paragraph, match.start(), match.end())
                    })
        
        # If we have known characters, look for alternating dialogue with exact character names
        if character_pattern and not dialogue_lines:
            pattern6 = rf'{character_pattern}:\s*[""]?([^"""]+)[""]?'
            for match in re.finditer(pattern6, paragraph):
                speaker = match.group(1).strip()
                line = match.group(2).strip()
                
                if self._speaker_ok(speaker):
                    dialogue_lines.append({
                        "id": start_id + len(dialogue_lines),
                        "speaker": speaker,
                        "line": line,
                        "paragraph": paragraph_idx,
                        "context": self._extract_context(paragraph, match.start(), match.end())
                    })
                    seen_spans.add(match.span(2))
        
        # Pattern 7: Plain dialogue fallback - keep all quotes even if unattributed
        if any(q in paragraph for q in ['"', '"', '"']):
            pattern7 = r'[""]([^""]+)[""]\.*'
            for match in re.finditer(pattern7, paragraph):
                if match.span(1) in seen_spans:
                    continue
                
                # Check if this span was already captured by previous patterns
                line = match.group(1).strip()
                speaker = self._guess_speaker(paragraph, match.start(), match.end(), character_pattern)

                # If no speaker found, check if it's telemetry
                if speaker is None and self._looks_telemetry_or_system(line):
                    if self.LABEL_TELEMETRY_AS_SYSTEM:
                        speaker = self.SYSTEM_SPEAKER

                dialogue_lines.append({
                    "id": start_id + len(dialogue_lines),
                    "speaker": speaker,
                    "line": line,
                    "paragraph": paragraph_idx,
                    "context": self._extract_context(paragraph, match.start(), match.end())
                })
                seen_spans.add(match.span(1))
        
        if dialogue_lines:
            for line in dialogue_lines:
                logger.debug(f"Extracted dialogue - Speaker: '{line['speaker']}', Line: '{line['line']}'")
        
        return dialogue_lines

    def _speaker_ok(self, speaker: str) -> bool:
        s = speaker.strip()
        if not s:
            return False

        # Reject if it's a common word that should never be a speaker
        deny = {
            "the", "a", "an", "and", "but", "or", "so", "then", "when", "because",
            "physical", "water", "tectonic", "extend", "three", "it's", "that", "they",
            "one", "we", "i", "you", "he", "she", "it", "this", "these", "those",
            "manifested", "earth", "stone", "life", "form", "body", "conduit", "vrill",
        }
        if s.lower() in deny:
            return False

        # Reject if it looks like a sentence fragment (e.g., "The water")
        if re.search(r"\b(?:is|are|was|were|have|has|had|been|being)\b", s.lower()):
            return False

        # If it's a single word and not in known characters, reject (we'll rely on known list)
        if len(s.split()) == 1 and hasattr(self, '_known_characters_cache') and self._known_characters_cache:
            if s not in self._known_characters_cache:
                return False

        # Accept if it's a proper name (starts with capital, contains only letters/apostrophes/hyphens/dots)
        if not re.match(r"^[A-Z][a-zA-Z'\-\.]*(?:\s+[A-Z][a-zA-Z'\-\.]*)*$", s):
            return False

        return True

    def _looks_telemetry_or_system(self, line: str) -> bool:
        """Check if a line looks like system telemetry or automation."""
        # Simple heuristics for telemetry/system lines
        telemetry_patterns = [
            r'^[A-Z0-9_]{3,}:', # SCREAMING_CAPS:
            r'^\[.*\]$',         # [Bracketed]
            r'^\(.*\)$',         # (Parenthetical)
            r'^[0-9.: ]+[A-Z]+', # 12:00:00 INFO
        ]
        return any(re.search(p, line) for p in telemetry_patterns)
        
    def _guess_speaker(self, paragraph: str, start_pos: int, end_pos: int, character_pattern: Optional[str]) -> Optional[str]:
        before = paragraph[:start_pos]
        after = paragraph[end_pos:]

        # 1) If we have known characters, look for them first (most reliable)
        if character_pattern:
            m = re.search(character_pattern, before)
            if m:
                cand = m.group(1)
                if self._speaker_ok(cand):
                    return cand

        # 2) Generic name pattern (but only if it passes speaker_ok)
        m = re.search(r"\b((?:(?:Mr\.|Mrs\.|Ms\.|Dr\.|The)\s+)?[A-Z][a-zA-Z'\-]+(?:\s+[A-Z][a-zA-Z'\-]+)*)\b", before)
        if m:
            cand = m.group(1).strip()
            if self._speaker_ok(cand):
                return cand

        # 3) Look for "said Name" after the quote
        m = re.search(r"^\s*(?:said|replied|asked|shouted|whispered|mumbled|suggested|continued)\s+((?:(?:Mr\.|Mrs\.|Ms\.|Dr\.|The)\s+)?[A-Z][a-zA-Z'\-]+(?:\s+[A-Z][a-zA-Z'\-]*)*)", after, re.IGNORECASE)
        if m:
            cand = m.group(1).strip()
            if self._speaker_ok(cand):
                return cand

        # 4) Look for known characters after the quote (less common)
        if character_pattern:
            m = re.search(character_pattern, after)
            if m:
                cand = m.group(1)
                if self._speaker_ok(cand):
                    return cand

        # No valid speaker found
        return None
        
    def _extract_context(self, paragraph: str, start_pos: int, end_pos: int) -> str:
        """
        Extract contextual information around a dialogue line.
        
        Args:
            paragraph: The paragraph containing the dialogue
            start_pos: Start position of the dialogue attribution
            end_pos: End position of the dialogue attribution
            
        Returns:
            Contextual information or empty string
        """
        # Look for emotional cues after dialogue
        after_text = paragraph[end_pos:].strip()
        emotion_patterns = [
            r'^\s*(?:with|in) a\s+([a-z]+)\s+(?:tone|voice)',
            r'^\s*,\s+([a-z]+)(?:ly)?',
            r'^\s*\.\s+(?:His|Her|Their)\s+(?:voice|tone|expression)\s+was\s+([a-z]+)'
        ]
        
        for pattern in emotion_patterns:
            match = re.search(pattern, after_text)
            if match:
                return match.group(1)
                
        # No specific emotion found
        return ""
        
    def _group_conversations(self, dialogue_lines: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Group dialogue lines into conversations.
        
        Args:
            dialogue_lines: List of dialogue line dictionaries
            
        Returns:
            List of conversation dictionaries
        """
        if not dialogue_lines:
            return []
            
        conversations = []
        current_conv = {
            "conversation_id": 1,
            "participants": set(),
            "lines": []
        }
        
        # Track the paragraphs to determine conversation breaks
        last_paragraph = dialogue_lines[0]["paragraph"]
        skip_paragraphs = 1
        
        for line in dialogue_lines:
            # Check if this line is in a new section of the text
            if line["paragraph"] > last_paragraph + skip_paragraphs:
                # If we have a current conversation, save it
                if current_conv["lines"]:
                    participants = list(current_conv["participants"])
                    conversations.append({
                        "conversation_id": current_conv["conversation_id"],
                        "participants": participants,
                        "lines": current_conv["lines"],
                        "line_count": len(current_conv["lines"])
                    })
                    
                    # Start a new conversation
                    current_conv = {
                        "conversation_id": len(conversations) + 1,
                        "participants": set(),
                        "lines": []
                    }
            
            # Add this line to the current conversation
            if line["speaker"]:
                current_conv["participants"].add(line["speaker"])
            current_conv["lines"].append({
                "id": line["id"],
                "speaker": line["speaker"],
                "line": line["line"],
                "context": line["context"]
            })
            
            last_paragraph = line["paragraph"]
        
        # Add the final conversation if it has lines
        if current_conv["lines"]:
            participants = list(current_conv["participants"])
            conversations.append({
                "conversation_id": current_conv["conversation_id"],
                "participants": participants,
                "lines": current_conv["lines"],
                "line_count": len(current_conv["lines"])
            })
            
        return conversations
        
    def _count_speakers(self, dialogue_lines: List[Dict[str, Any]]) -> Dict[str, int]:
        """
        Count the number of lines per speaker.
        
        Args:
            dialogue_lines: List of dialogue line dictionaries
            
        Returns:
            Dictionary mapping speaker names to line counts
        """
        speaker_counts = {}
        
        for line in dialogue_lines:
            speaker = line.get("speaker", "Unknown")
            if speaker in speaker_counts:
                speaker_counts[speaker] += 1
            else:
                speaker_counts[speaker] = 1
                
        return speaker_counts
