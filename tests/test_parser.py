import os
import sys
import unittest
import json
import shutil
from typing import Dict, Any

# Adjust path to import modules from parent directory
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from modules.metadata import MetadataExtractor
from modules.dialogue import DialogueParser
from modules.flags import FlagTracker

class TestParser(unittest.TestCase):
    """Test cases for the narrative parser modules."""
    
    def setUp(self):
        """Set up test environment."""
        # Create necessary directories
        os.makedirs("exports", exist_ok=True)
        os.makedirs("schemas", exist_ok=True)
        
        # Path to sample narratives
        self.samples_dir = os.path.join(os.path.dirname(__file__), 'samples')
        self.sample_file = os.path.join(self.samples_dir, 'sample_narrative.md')
        
    def tearDown(self):
        """Clean up after tests."""
        # Remove export files generated during tests
        export_files = [f for f in os.listdir('exports') if f.startswith('sample_narrative')]
        for file in export_files:
            os.remove(os.path.join('exports', file))
    
    def test_metadata_extraction(self):
        """Test the metadata extraction module."""
        # Create metadata extractor
        extractor = MetadataExtractor()
        
        # Read the sample narrative
        with open(self.sample_file, 'r', encoding='utf-8') as f:
            content = f.read()
            
        # Extract metadata
        metadata = extractor.process(content)
        
        # Verify basic metadata elements
        self.assertIsInstance(metadata, dict)
        self.assertIn('title', metadata)
        self.assertIn('characters', metadata)
        
        # Check that characters were extracted
        self.assertGreater(len(metadata['characters']), 0)
        
    def test_dialogue_extraction(self):
        """Test the dialogue extraction module."""
        # Create metadata and dialogue extractors
        metadata_extractor = MetadataExtractor()
        dialogue_parser = DialogueParser()
        
        # Read the sample narrative
        with open(self.sample_file, 'r', encoding='utf-8') as f:
            content = f.read()
            
        # Extract metadata first
        metadata = metadata_extractor.process(content)
        
        # Extract dialogue using metadata
        dialogue_data = dialogue_parser.process(content, metadata)
        
        # Verify dialogue structure
        self.assertIsInstance(dialogue_data, dict)
        self.assertIn('dialogue_lines', dialogue_data)
        self.assertIn('conversations', dialogue_data)
        self.assertTrue(dialogue_data['metadata_available'])
        
        # Check that dialogue lines were extracted
        self.assertGreater(len(dialogue_data['dialogue_lines']), 0)
        
        # Verify dialogue line structure
        first_line = dialogue_data['dialogue_lines'][0]
        self.assertIn('speaker', first_line)
        self.assertIn('line', first_line)
        
        # Check conversation grouping
        self.assertGreater(len(dialogue_data['conversations']), 0)
        
    def test_flag_extraction(self):
        """Test the flag extraction module."""
        # Create all extractors
        metadata_extractor = MetadataExtractor()
        dialogue_parser = DialogueParser()
        flag_tracker = FlagTracker()
        
        # Read the sample narrative
        with open(self.sample_file, 'r', encoding='utf-8') as f:
            content = f.read()
            
        # Extract metadata first
        metadata = metadata_extractor.process(content)
        
        # Extract dialogue using metadata
        dialogue_data = dialogue_parser.process(content, metadata)
        
        # Extract flags using both metadata and dialogue
        flags_data = flag_tracker.process(content, dialogue_data)
        
        # Verify flags structure
        self.assertIsInstance(flags_data, dict)
        self.assertIn('story_flags', flags_data)
        self.assertIn('plot_decisions', flags_data)
        self.assertIn('state_changes', flags_data)
        
    def test_full_pipeline(self):
        """Test the full processing pipeline."""
        # Create all extractors
        metadata_extractor = MetadataExtractor()
        dialogue_parser = DialogueParser()
        flag_tracker = FlagTracker()
        
        # Read the sample narrative
        with open(self.sample_file, 'r', encoding='utf-8') as f:
            content = f.read()
            
        # Run the pipeline
        metadata = metadata_extractor.process(content)
        dialogue_data = dialogue_parser.process(content, metadata)
        flags_data = flag_tracker.process(content, dialogue_data)
        
        # Save outputs
        metadata_file = metadata_extractor.save_output(metadata, self.sample_file)
        dialogue_file = dialogue_parser.save_output(dialogue_data, self.sample_file)
        flags_file = flag_tracker.save_output(flags_data, self.sample_file)
        
        # Verify that files were created
        self.assertTrue(os.path.exists(metadata_file))
        self.assertTrue(os.path.exists(dialogue_file))
        self.assertTrue(os.path.exists(flags_file))
        
        # Load and verify metadata JSON
        with open(metadata_file, 'r') as f:
            loaded_metadata = json.load(f)
            self.assertEqual(metadata, loaded_metadata)
            
        # Load and verify dialogue JSON
        with open(dialogue_file, 'r') as f:
            loaded_dialogue = json.load(f)
            self.assertEqual(dialogue_data['dialogue_lines'][0]['speaker'],
                             loaded_dialogue['dialogue_lines'][0]['speaker'])
            
        # Load and verify flags JSON
        with open(flags_file, 'r') as f:
            loaded_flags = json.load(f)
            self.assertEqual(flags_data['metadata_available'],
                             loaded_flags['metadata_available'])
            
    def test_character_inference(self):
        """Test character inference from dialogue."""
        # Create metadata extractor
        extractor = MetadataExtractor()
        
        # Create a simple test content with dialogue
        test_content = """
        # Test Narrative
        
        "I don't think we should go this way," said Alice.
        
        Bob replied, "But this is the only path we know."
        
        "We could try the forest," Charlie suggested.
        """
        
        # Extract metadata
        metadata = extractor.process(test_content)
        
        # Verify that characters were inferred
        self.assertIn('Alice', metadata['characters'])
        self.assertIn('Bob', metadata['characters'])
        self.assertIn('Charlie', metadata['characters'])
        
    def test_dialogue_patterns(self):
        """Test different dialogue patterns."""
        # Create parsers
        metadata_extractor = MetadataExtractor()
        dialogue_parser = DialogueParser()
        
        # Create a test content with multiple dialogue patterns
        test_content = """
        # Test Dialogue Patterns
        
        "Pattern one," said Alice.
        
        Bob replied, "Pattern two."
        
        "Pattern three," Bob continued.
        
        Alice: "Pattern four."
        
        "Pattern five." Bob looked thoughtful.
        
        "Pattern six," whispered Alice.
        """
        
        # Process content
        metadata = metadata_extractor.process(test_content)
        dialogue_data = dialogue_parser.process(test_content, metadata)
        
        # Verify dialogue extraction
        self.assertEqual(len(dialogue_data['dialogue_lines']), 6)
        
        # Check speaker attribution
        speakers = [line['speaker'] for line in dialogue_data['dialogue_lines']]
        self.assertIn('Alice', speakers)
        self.assertIn('Bob', speakers)
        
        # Check line content
        lines = [line['line'] for line in dialogue_data['dialogue_lines']]
        self.assertIn('Pattern one', lines)
        self.assertIn('Pattern two', lines)
        self.assertIn('Pattern three', lines)
        self.assertIn('Pattern four', lines)
        self.assertIn('Pattern five', lines)
        self.assertIn('Pattern six', lines)

if __name__ == '__main__':
    unittest.main()
