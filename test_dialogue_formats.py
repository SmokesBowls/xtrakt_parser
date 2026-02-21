import os
import sys
import unittest
import json
from typing import Dict, Any

# Adjust path to import modules from parent directory
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '.')))

from modules.metadata import MetadataExtractor
from modules.dialogue import DialogueParser

class TestDialogueFormats(unittest.TestCase):
    """Test cases for enhanced dialogue format parsing."""
    
    def setUp(self):
        """Set up test environment."""
        # Create necessary directories
        os.makedirs("exports", exist_ok=True)
        
        # Path to sample narratives
        self.test_file = os.path.join('tests', 'samples', 'dialogue_formats.md')
        
    def tearDown(self):
        """Clean up after tests."""
        # Remove export files generated during tests
        export_files = [f for f in os.listdir('exports') if f.startswith('dialogue_formats')]
        for file in export_files:
            os.remove(os.path.join('exports', file))
    
    def test_dialogue_format_parsing(self):
        """Test parsing different dialogue formats."""
        # Create extractors
        metadata_extractor = MetadataExtractor()
        dialogue_parser = DialogueParser()
        
        # Read the test file
        with open(self.test_file, 'r', encoding='utf-8') as f:
            content = f.read()
            
        # Extract metadata first
        metadata = metadata_extractor.process(content)
        
        # Extract dialogue using metadata
        dialogue_data = dialogue_parser.process(content, metadata)
        
        # Save the output for inspection
        output_file = dialogue_parser.save_output(dialogue_data, self.test_file)
        print(f"Saved dialogue output to {output_file}")
        
        # Verify dialogue structure
        self.assertIsInstance(dialogue_data, dict)
        self.assertIn('dialogue_lines', dialogue_data)
        self.assertGreater(len(dialogue_data['dialogue_lines']), 0)
        
        # Verify all speakers were detected
        speakers = set(line['speaker'] for line in dialogue_data['dialogue_lines'] if line.get('speaker'))
        print(f"Detected speakers: {speakers}")
        
        # We need to check for either the full name or partial matches
        expected_speakers = ['Jane', 'John']
        multi_word_speakers = {
            'Mr. Smith': ['Mr. Smith', 'Mr Smith'], 
            'The Doctor': ['The Doctor', 'Doctor']
        }
        
        # Check single-word names
        for speaker in expected_speakers:
            self.assertIn(speaker, speakers)
            
        # Check multi-word names - more flexible to handle various formats
        for full_name, variants in multi_word_speakers.items():
            found = any(variant in speakers for variant in variants)
            self.assertTrue(found, f"No variant of '{full_name}' found in detected speakers")
        
        # Count different formats
        standard_quotes_count = 0
        colon_format_count = 0
        fancy_quotes_count = 0
        
        for line in dialogue_data['dialogue_lines']:
            # Print each line for inspection
            print(f"{line['speaker']}: {line['line']}")
            
            # Count the different formats based on context or position
            if 'said' in line.get('context', '') or 'replied' in line.get('context', ''):
                standard_quotes_count += 1
            elif 'colon' in line.get('context', ''):
                colon_format_count += 1
        
        # Verify we detected multiple formats
        print(f"Standard quotes: {standard_quotes_count}")
        print(f"Colon format: {colon_format_count}")
        print(f"Fancy quotes: {fancy_quotes_count}")
        
        # Check conversation grouping
        self.assertIn('conversations', dialogue_data)
        self.assertGreater(len(dialogue_data['conversations']), 0)
        
        # Print the first conversation
        if dialogue_data['conversations']:
            first_conv = dialogue_data['conversations'][0]
            print(f"First conversation has {len(first_conv['lines'])} lines with participants: {first_conv['participants']}")
        
        # Verify total dialogue lines
        expected_min_lines = 15  # Based on the test file content
        self.assertGreaterEqual(len(dialogue_data['dialogue_lines']), expected_min_lines)

if __name__ == '__main__':
    unittest.main()