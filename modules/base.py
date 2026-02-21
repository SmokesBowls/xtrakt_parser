import os
import json
import logging
import csv
from typing import Dict, Any, Optional, List

logger = logging.getLogger("xtrakt")

class Module:
    """Base class for all parser modules."""
    
    def __init__(self):
        self.name = self.__class__.__name__.lower()
        self.schema_path = self._get_schema_path()
        
    def _get_schema_path(self) -> Optional[str]:
        """Get the path to the schema file for this module."""
        schema_filename = f"{self.name}_schema.json"
        schema_path = os.path.join("schemas", schema_filename)
        
        if os.path.exists(schema_path):
            return schema_path
        return None
        
    def process(self, content: str, previous_output: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Process the content and return structured data.
        
        Args:
            content: The raw content to process
            previous_output: Output from the previous module in the pipeline
            
        Returns:
            Structured data extracted from the content
        """
        raise NotImplementedError("Each module must implement its own process method")
    
    def validate(self, data: Dict[str, Any]) -> bool:
        """
        Validate the data against the schema.
        
        Args:
            data: The data to validate
            
        Returns:
            True if valid, False otherwise
        """
        if not self.schema_path:
            logger.warning(f"No schema found for {self.name} module")
            return True
            
        try:
            import jsonschema
            
            with open(self.schema_path, 'r') as f:
                schema = json.load(f)
                
            jsonschema.validate(data, schema)
            return True
        except ImportError:
            logger.warning("jsonschema package not installed, skipping validation")
            return True
        except Exception as e:
            logger.error(f"Validation failed: {e}")
            return False
    
    def save_output(self, data: Dict[str, Any], input_file: str) -> str:
        """
        Save the output to a file.
        
        Args:
            data: The data to save
            input_file: The original input file path
            
        Returns:
            Path to the saved output file
        """
        base_name = os.path.splitext(os.path.basename(input_file))[0]
        
        # Save as JSON
        json_path = os.path.join("exports", f"{base_name}.{self.name}.json")
        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
            
        logger.debug(f"Saved JSON output to {json_path}")
        
        # Save as CSV if appropriate
        for key, value in data.items():
            if isinstance(value, list) and len(value) > 0 and isinstance(value[0], dict):
                csv_path = os.path.join("exports", f"{base_name}.{self.name}.{key}.csv")
                try:
                    self._save_csv(value, csv_path)
                    logger.debug(f"Saved CSV output for {key} to {csv_path}")
                except Exception as e:
                    logger.error(f"Failed to save CSV: {e}")
        
        return json_path
    
    def _save_csv(self, data: List[Dict[str, Any]], output_path: str) -> None:
        """
        Save a list of dictionaries as a CSV file.
        
        Args:
            data: The list of dictionaries to save
            output_path: The path to save the CSV file
        """
        if not data:
            return
            
        fieldnames = data[0].keys()
        
        with open(output_path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(data)
    
    def create_manifest(self, input_file: str, output_file: str, next_module: str) -> None:
        """
        Create a manifest file for the next module in the pipeline.
        
        Args:
            input_file: The original input file path
            output_file: The path to the output file from this module
            next_module: The name of the next module
        """
        base_name = os.path.splitext(os.path.basename(input_file))[0]
        manifest_path = os.path.join("exports", f"{base_name}.{self.name}_to_{next_module.lower()}.manifest.json")
        
        manifest = {
            "input_file": input_file,
            "output_file": output_file,
            "module": self.name,
            "next_module": next_module,
            "timestamp": str(os.path.getmtime(output_file))
        }
        
        with open(manifest_path, 'w', encoding='utf-8') as f:
            json.dump(manifest, f, indent=2)
            
        logger.debug(f"Created manifest at {manifest_path}")
