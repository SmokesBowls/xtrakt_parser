import re
import os
import json
import logging
from typing import Dict, Any, List, Optional, Set, Tuple
from .base import Module

logger = logging.getLogger("xtrakt")

class FlagTracker(Module):
    """
    Module for extracting narrative flags and events from text.
    
    This module identifies:
    - Story flags (e.g., for quest tracking)
    - Key plot decisions
    - State changes
    """
    
    def __init__(self):
        super().__init__()
        
    def process(self, content: str, previous_output: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Extract flags from the content.
        
        Args:
            content: The raw content to process
            previous_output: Output from previous module
            
        Returns:
            Dictionary containing extracted flags
        """
        logger.info("Extracting narrative flags")
        
        # Initialize flags structure
        flags_data = {
            "story_flags": [],
            "plot_decisions": [],
            "state_changes": [],
            "metadata_available": previous_output is not None,
            "dialogue_available": previous_output is not None and "dialogue_lines" in previous_output
        }
        
        # Extract explicit flag annotations
        flag_annotations = self._extract_flag_annotations(content)
        flags_data["story_flags"] = flag_annotations
        
        # Extract decision points
        decision_annotations = self._extract_decision_annotations(content)
        flags_data["plot_decisions"] = decision_annotations
        
        # Extract state changes
        state_changes = self._extract_state_changes(content)
        flags_data["state_changes"] = state_changes
        
        # Consider dialogue for inferring implicit state changes
        if flags_data["dialogue_available"] and previous_output:
            implicit_states = self._infer_states_from_dialogue(previous_output.get("dialogue_lines", []))
            flags_data["state_changes"].extend(implicit_states)
            
        return flags_data
        
    def _extract_flag_annotations(self, content: str) -> List[Dict[str, Any]]:
        """
        Extract flag annotations from the content.
        
        Args:
            content: The content to process
            
        Returns:
            List of flag dictionaries
        """
        flags = []
        
        # Look for @flag annotations
        flag_pattern = r'@flag\s*:?\s*([^@\n]+)'
        matches = re.finditer(flag_pattern, content, re.IGNORECASE)
        
        for match in matches:
            flag_text = match.group(1).strip()
            
            # Check for flag with value
            if '=' in flag_text:
                flag_name, flag_value = flag_text.split('=', 1)
                flags.append({
                    "flag": flag_name.strip(),
                    "value": flag_value.strip(),
                    "type": "explicit"
                })
            else:
                flags.append({
                    "flag": flag_text,
                    "value": "true",
                    "type": "explicit"
                })
                
        return flags
        
    def _extract_decision_annotations(self, content: str) -> List[Dict[str, Any]]:
        """
        Extract decision point annotations from the content.
        
        Args:
            content: The content to process
            
        Returns:
            List of decision dictionaries
        """
        decisions = []
        
        # Look for @decision annotations
        decision_pattern = r'@decision\s*:?\s*([^@\n]+)'
        matches = re.finditer(decision_pattern, content, re.IGNORECASE)
        
        for match in matches:
            decision_text = match.group(1).strip()
            
            # Check for decision with options
            if ':' in decision_text:
                decision_name, options_text = decision_text.split(':', 1)
                options = [opt.strip() for opt in options_text.split(',')]
                
                decisions.append({
                    "decision": decision_name.strip(),
                    "options": options,
                    "type": "explicit"
                })
            else:
                decisions.append({
                    "decision": decision_text,
                    "options": ["yes", "no"],  # Default binary choice
                    "type": "explicit"
                })
                
        return decisions
        
    def _extract_state_changes(self, content: str) -> List[Dict[str, Any]]:
        """
        Extract state change annotations from the content.
        
        Args:
            content: The content to process
            
        Returns:
            List of state change dictionaries
        """
        state_changes = []
        
        # Look for @state annotations
        state_pattern = r'@state\s*:?\s*([^@\n]+)'
        matches = re.finditer(state_pattern, content, re.IGNORECASE)
        
        for match in matches:
            state_text = match.group(1).strip()
            
            # Parse the state description
            if ':' in state_text:
                entity, state = state_text.split(':', 1)
                state_changes.append({
                    "entity": entity.strip(),
                    "state": state.strip(),
                    "type": "explicit"
                })
            else:
                state_changes.append({
                    "entity": "story",
                    "state": state_text,
                    "type": "explicit"
                })
                
        return state_changes
        
    def _infer_states_from_dialogue(self, dialogue_lines: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Infer state changes from dialogue content.
        
        Args:
            dialogue_lines: List of dialogue line dictionaries
            
        Returns:
            List of inferred state change dictionaries
        """
        inferred_states = []
        
        # Look for key phrases that suggest state changes
        state_change_phrases = [
            (r'(?:i|we) (?:have|found|discovered) the ([a-z\s]+)', "found_{0}"),
            (r'(?:i|we) (?:need|must|should) (?:to)? ([a-z\s]+)', "quest_{0}"),
            (r'(?:i|we) (?:will|shall) ([a-z\s]+)', "intent_{0}"),
            (r'(?:the|that) ([a-z\s]+) is (?:destroyed|broken|lost)', "{0}_destroyed"),
            (r'(?:the|that) ([a-z\s]+) is (?:fixed|repaired|found)', "{0}_fixed"),
        ]
        
        for line in dialogue_lines:
            dialogue_text = line.get("line", "")
            
            for pattern, flag_template in state_change_phrases:
                matches = re.finditer(pattern, dialogue_text.lower())
                
                for match in matches:
                    item = match.group(1).strip().replace(" ", "_")
                    flag = flag_template.format(item)
                    
                    # Only add if not a duplicate
                    if not any(s["entity"] == item and s["state"] == flag for s in inferred_states):
                        inferred_states.append({
                            "entity": item,
                            "state": "true",
                            "flag": flag,
                            "type": "inferred",
                            "source_line": line.get("id", 0)
                        })
                    
        return inferred_states
