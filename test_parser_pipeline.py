import os
import sys
import unittest
import json
import logging
from typing import Dict, Any

# Set up logging
logging.basicConfig(level=logging.DEBUG, 
                    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
                    handlers=[logging.StreamHandler()])

logger = logging.getLogger("xtrakt")

# Adjust path to import modules from parent directory
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '.')))

from modules.metadata import MetadataExtractor
from modules.dialogue import DialogueParser
from modules.flags import FlagTracker

class TestParserPipeline(unittest.TestCase):
    """Test cases for the full parser pipeline with all enhancements."""
    
    def setUp(self):
        """Set up test environment."""
        # Create necessary directories
        os.makedirs("exports", exist_ok=True)
        
        # Path to sample narratives
        self.dialogue_test_file = os.path.join('tests', 'samples', 'dialogue_formats.md')
        self.narrative_test_file = os.path.join('tests', 'samples', 'sample_narrative.md')
        
    def tearDown(self):
        """Clean up after tests."""
        # Remove export files generated during tests
        export_files = [f for f in os.listdir('exports') if f.startswith('test_')]
        for file in export_files:
            os.remove(os.path.join('exports', file))
    
    def test_pipeline_with_dialogue_formats(self):
        """Test the full pipeline with various dialogue formats."""
        # Create all modules
        metadata_extractor = MetadataExtractor()
        dialogue_parser = DialogueParser()
        flag_tracker = FlagTracker()
        
        # Read the test file
        with open(self.dialogue_test_file, 'r', encoding='utf-8') as f:
            content = f.read()
            
        # Run the pipeline
        metadata = metadata_extractor.process(content)
        dialogue_data = dialogue_parser.process(content, metadata)
        flags_data = flag_tracker.process(content, dialogue_data)
        
        # Save outputs with a specific prefix for this test
        prefix = "test_dialogue_formats"
        metadata_file = os.path.join('exports', f'{prefix}.metadataextractor.json')
        dialogue_file = os.path.join('exports', f'{prefix}.dialogueparser.json')
        flags_file = os.path.join('exports', f'{prefix}.flagtracker.json')
        
        with open(metadata_file, 'w', encoding='utf-8') as f:
            json.dump(metadata, f, indent=2)
        
        with open(dialogue_file, 'w', encoding='utf-8') as f:
            json.dump(dialogue_data, f, indent=2)
            
        with open(flags_file, 'w', encoding='utf-8') as f:
            json.dump(flags_data, f, indent=2)
        
        # Verify dialogue extraction
        self.assertIn('characters', metadata)
        self.assertIn('dialogue_lines', dialogue_data)
        
        # Check that we correctly identified multi-word names
        character_names = set(metadata['characters'])
        print(f"Extracted character names: {character_names}")
        self.assertIn('Mr. Smith', character_names)
        self.assertIn('The Doctor', character_names)
        
        # Check dialogue line attribution
        speakers = set(line['speaker'] for line in dialogue_data['dialogue_lines'] if line.get('speaker'))
        print(f"Speakers in dialogue: {speakers}")
        
        # Verify that all characters have dialogue attributions
        for character in character_names:
            if character in ['Mr. Smith', 'The Doctor', 'Jane', 'John']:
                self.assertTrue(
                    any(character == speaker or character in speakers for speaker in speakers),
                    f"Character '{character}' has no dialogue attribution"
                )
    
    def test_pipeline_with_sample_narrative(self):
        """Test the full pipeline with the sample narrative."""
        # Create all modules
        metadata_extractor = MetadataExtractor()
        dialogue_parser = DialogueParser()
        flag_tracker = FlagTracker()
        
        # Read the test file
        with open(self.narrative_test_file, 'r', encoding='utf-8') as f:
            content = f.read()
            
        # Run the pipeline
        metadata = metadata_extractor.process(content)
        dialogue_data = dialogue_parser.process(content, metadata)
        flags_data = flag_tracker.process(content, dialogue_data)
        
        # Save outputs with a specific prefix for this test
        prefix = "test_sample_narrative"
        metadata_file = os.path.join('exports', f'{prefix}.metadataextractor.json')
        dialogue_file = os.path.join('exports', f'{prefix}.dialogueparser.json')
        flags_file = os.path.join('exports', f'{prefix}.flagtracker.json')
        
        with open(metadata_file, 'w', encoding='utf-8') as f:
            json.dump(metadata, f, indent=2)
        
        with open(dialogue_file, 'w', encoding='utf-8') as f:
            json.dump(dialogue_data, f, indent=2)
            
        with open(flags_file, 'w', encoding='utf-8') as f:
            json.dump(flags_data, f, indent=2)
        
        # Verify metadata extraction
        self.assertIn('characters', metadata)
        self.assertGreater(len(metadata['characters']), 0)
        print(f"Extracted metadata characters: {metadata['characters']}")
        
        # Verify dialogue extraction
        self.assertIn('dialogue_lines', dialogue_data)
        self.assertGreater(len(dialogue_data['dialogue_lines']), 0)
        
        # Verify dialogue groups
        self.assertIn('conversations', dialogue_data)
        self.assertGreater(len(dialogue_data['conversations']), 0)
        print(f"Found {len(dialogue_data['conversations'])} conversations")
        
        # Verify flags extraction
        self.assertIn('story_flags', flags_data)
        self.assertGreater(len(flags_data['story_flags']), 0)
        print(f"Extracted flags: {flags_data['story_flags']}")
        
        # Verify state changes
        self.assertIn('state_changes', flags_data)
        self.assertGreater(len(flags_data['state_changes']), 0)
        print(f"Extracted state changes: {flags_data['state_changes']}")

if __name__ == '__main__':
    unittest.main()