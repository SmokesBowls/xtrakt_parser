#!/usr/bin/env python3
import os
import sys
import argparse
import logging
import time
import json
from datetime import datetime
from typing import List, Dict, Any, Optional, Type

# Import modules
from modules.base import Module
from modules import PIPELINE_ORDER
from modules.metadata import MetadataExtractor
from modules.dialogue import DialogueParser
from modules.flags import FlagTracker

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger("xtrakt")

# Create directories if they don't exist
os.makedirs("exports", exist_ok=True)
os.makedirs("schemas", exist_ok=True)

# Module name to class mapping
MODULE_MAPPING = {
    "metadata": MetadataExtractor,
    "meta": MetadataExtractor,
    "dialogue": DialogueParser,
    "flags": FlagTracker
}

# Global profiling flag
PROFILING_ENABLED = False

def read_file(filepath: str) -> str:
    """Read content from a file."""
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            return f.read()
    except Exception as e:
        logger.error(f"Failed to read file {filepath}: {e}")
        raise IOError(f"Could not read file: {e}")

def run_pipeline(input_file: str, validate: bool = False) -> None:
    """
    Run the full pipeline on an input file.

    Args:  
        input_file: Path to input file  
        validate: Whether to validate outputs against schemas  
    """  
    logger.info(f"Starting pipeline for {input_file}")  
    pipeline_start_time = time.time()  
  
    # Get the base name for output files  
    base_name = os.path.splitext(os.path.basename(input_file))[0]  
  
    # Read input content  
    raw_content = read_file(input_file)  
  
    # Log debug info if in debug mode  
    if logger.level <= logging.DEBUG:  
        logger.debug(f"File content preview (first 200 chars): {raw_content[:200]}...")  
        logger.debug(f"File size: {len(raw_content)} characters")  
  
    # Set environment variable for modules to access the current file  
    os.environ['XTRAKT_CURRENT_FILE'] = input_file  
  
    # Run each module in the pipeline  
    previous_output = None  
    for module_class in PIPELINE_ORDER:  
        module = module_class()  
        module_name = module.name  
          
        logger.info(f"Running {module_name} module")  
          
        # Debug info for module  
        if logger.level <= logging.DEBUG:  
            logger.debug(f"Module {module_name} details:")  
            logger.debug(f"  - Class: {module_class.__name__}")  
            if module.schema_path:  
                logger.debug(f"  - Schema: {module.schema_path}")  
          
        # Start timing if profiling is enabled  
        start_time = None  
        if PROFILING_ENABLED:  
            start_time = time.time()  
              
        # Process the content  
        result = module.process(raw_content, previous_output)  
          
        # End timing and report if profiling is enabled  
        if PROFILING_ENABLED and start_time is not None:  
            elapsed = time.time() - start_time  
            print(f"[PROFILE] {module_class.__name__} completed in {elapsed:.2f}s")  
            # Also log to file if debug is enabled  
            if logger.level <= logging.DEBUG:  
                logger.debug(f"PROFILE: {module_class.__name__} completed in {elapsed:.2f}s")  
                  
                # Log result stats if in debug mode  
                if isinstance(result, dict):  
                    for key, value in result.items():  
                        if isinstance(value, list):  
                            logger.debug(f"  - {key}: {len(value)} items")  
                        elif not isinstance(value, dict):  # Skip nested dictionaries for clarity  
                            logger.debug(f"  - {key}: {value}")  
          
        # Validate if requested  
        if validate and not module.validate(result):  
            logger.error(f"Validation failed for {module_name} output")  
            continue  
              
        # Save the output  
        output_file = module.save_output(result, input_file)  
          
        # Create manifest for the next module if not the last one  
        next_index = PIPELINE_ORDER.index(module_class) + 1  
        if next_index < len(PIPELINE_ORDER):  
            next_module = PIPELINE_ORDER[next_index].__name__  
            module.create_manifest(input_file, output_file, next_module)  
          
        # Update previous output for next module  
        previous_output = result  
      
    # Report total pipeline time if profiling is enabled      
    if PROFILING_ENABLED:  
        total_elapsed = time.time() - pipeline_start_time  
        print(f"[PROFILE] Total pipeline completed in {total_elapsed:.2f}s")  
          
    logger.info(f"Pipeline completed for {input_file}")

def run_direct(input_file: str, module_names: List[str], validate: bool = False) -> None:
    """
    Run specific modules directly on an input file.

    Args:  
        input_file: Path to input file  
        module_names: List of module names to run  
        validate: Whether to validate outputs against schemas  
    """  
    logger.info(f"Running direct mode for {input_file} with modules: {', '.join(module_names)}")  
    direct_start_time = time.time()

    raw_content = read_file(input_file)
    os.environ['XTRAKT_CURRENT_FILE'] = input_file

    for module_name in module_names:
        if module_name not in MODULE_MAPPING:
            logger.error(f"Unknown module: {module_name}")
            continue

        module_class = MODULE_MAPPING[module_name]
        module = module_class()

        logger.info(f"Running {module_name} module")

        if logger.level <= logging.DEBUG:
            logger.debug(f"Module {module_name} details:")
            logger.debug(f"  - Class: {module_class.__name__}")
            if module.schema_path:
                logger.debug(f"  - Schema: {module.schema_path}")

        start_time = None
        if PROFILING_ENABLED:
            start_time = time.time()

        result = module.process(raw_content)

        if PROFILING_ENABLED and start_time is not None:
            elapsed = time.time() - start_time
            print(f"[PROFILE] {module_class.__name__} completed in {elapsed:.2f}s")
            if logger.level <= logging.DEBUG:
                logger.debug(f"PROFILE: {module_class.__name__} completed in {elapsed:.2f}s")
                if isinstance(result, dict):
                    for key, value in result.items():
                        if isinstance(value, list):
                            logger.debug(f"  - {key}: {len(value)} items")
                        elif not isinstance(value, dict):
                            logger.debug(f"  - {key}: {value}")

        if validate and not module.validate(result):
            logger.error(f"Validation failed for {module_name} output")
            continue

        module.save_output(result, input_file)
        logger.info(f"Module {module_name} completed for {input_file}")

    if PROFILING_ENABLED:
        total_elapsed = time.time() - direct_start_time
        print(f"[PROFILE] Direct mode completed in {total_elapsed:.2f}s")

def main():
    """Main entry point for the Xtrakt parser."""
    parser = argparse.ArgumentParser(
        description="Xtrakt: A modular content parsing system"
    )

    # Add subparsers for different commands  
    subparsers = parser.add_subparsers(dest="command", help="Command to run")  
      
    # Common arguments for both modes  
    common_args = argparse.ArgumentParser(add_help=False)  
    common_args.add_argument("--debug", action="store_true", help="Enable debug logging")  
    common_args.add_argument("--profile", action="store_true", help="Show timing for each module")  
    common_args.add_argument("--validate", "-v", action="store_true", help="Validate outputs against schemas")  
      
    # Pipeline command  
    pipeline_parser = subparsers.add_parser("pipeline", parents=[common_args], help="Run the full pipeline")  
    pipeline_parser.add_argument("--input", "-i", required=True, help="Input file to process")  
      
    # Direct command  
    direct_parser = subparsers.add_parser("direct", parents=[common_args], help="Run specific modules directly")  
    direct_parser.add_argument("--input", "-i", required=True, help="Input file to process")  
    direct_parser.add_argument("--modules", "-m", required=True, help="Comma-separated list of modules to run")  
      
    # Parse arguments  
    args = parser.parse_args()  
      
    # Configure debug logging if requested  
    if hasattr(args, 'debug') and args.debug:  
        logger.setLevel(logging.DEBUG)  
        # Create a debug log file  
        debug_handler = logging.FileHandler("xtrakt_debug.log", mode='w')  
        debug_handler.setFormatter(logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s'))  
        logger.addHandler(debug_handler)  
        logger.debug("Debug mode enabled")  
      
    # Set profiling flag if requested  
    if hasattr(args, 'profile') and args.profile:  
        global PROFILING_ENABLED  
        PROFILING_ENABLED = True  
        logger.info("Profiling enabled")  
      
    if args.command == "pipeline":  
        run_pipeline(args.input, args.validate)  
    elif args.command == "direct":  
        module_names = args.modules.split(",")  
        run_direct(args.input, module_names, args.validate)  
    else:  
        parser.print_help()  
        return 1  
          
    return 0

if __name__ == "__main__":
    sys.exit(main())
