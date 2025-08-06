#!/usr/bin/env python
"""Update tool implementation status"""
import os
import sys
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from tools.models import Tool

# List of implemented tool slugs (based on frontend component mapping)
IMPLEMENTED_TOOLS = [
    'paraphrase',
    'grammar-check',
    'essay-writer',  # Maps to EssayGeneratorTool
    'summarizer',
    'plagiarism-check',
    'writing-improver',
    'outline-generator',
    'translator',
    'title-generator',
    'tone-analyzer',
    'citation-generator',
    'flashcard-creator',
    'quiz-generator',
    'research-assistant',
    'meta-description-generator',
    'video-chat',
]

# These tools exist in the database but are not implemented yet
UNIMPLEMENTED_TOOLS = [
    # Any additional tools that might be in the database but not implemented
]

def update_implementation_status():
    """Update the is_implemented field for all tools"""
    
    # First, mark all tools as not implemented
    Tool.objects.update(is_implemented=False)
    
    # Then mark implemented tools
    implemented_count = 0
    for slug in IMPLEMENTED_TOOLS:
        updated = Tool.objects.filter(slug=slug).update(is_implemented=True)
        if updated:
            implemented_count += 1
            print(f"✓ Marked '{slug}' as implemented")
        else:
            print(f"✗ Tool '{slug}' not found in database")
    
    # Show unimplemented tools
    unimplemented_tools = Tool.objects.filter(is_implemented=False)
    if unimplemented_tools.exists():
        print("\n\nTools marked as 'Coming Soon':")
        for tool in unimplemented_tools:
            print(f"  - {tool.name} ({tool.slug})")
    
    total_tools = Tool.objects.count()
    print(f"\n\nSummary:")
    print(f"Total tools: {total_tools}")
    print(f"Implemented: {implemented_count}")
    print(f"Coming Soon: {total_tools - implemented_count}")

if __name__ == '__main__':
    print("Updating tool implementation status...")
    print("=" * 50)
    update_implementation_status()
    print("\nDone!")