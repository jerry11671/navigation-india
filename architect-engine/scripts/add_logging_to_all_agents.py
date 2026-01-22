"""
Script to add structured logging to all agents
Adds logging at key decision points only (no over-logging)
"""

import re
from pathlib import Path


AGENTS_TO_UPDATE = [
    "app/brain/c_suite/coo.py",
    "app/brain/c_suite/cmo.py",
    "app/brain/c_suite/clo.py",
    "app/brain/c_suite/cso.py",
    "app/brain/c_suite/chro.py",
    "app/brain/c_suite/cdo.py",
    "app/brain/c_suite/cro.py",
    "app/brain/c_suite/cio.py",
    "app/brain/auto_coder.py",
    "app/brain/evaluator.py",
    "app/brain/compliance_engine.py",
    "app/brain/auditor.py",
    "app/brain/navigate_bot.py",
    "app/services/forge.py",
]


def add_logging_import(content: str) -> str:
    """Add structured logger import if not present"""
    if "from app.core.structured_logger import" in content:
        return content
    
    # Find first import block
    lines = content.split('\n')
    import_end_idx = 0
    
    for i, line in enumerate(lines):
        if line.startswith('from ') or line.startswith('import '):
            import_end_idx = i + 1
    
    # Insert after last import
    lines.insert(import_end_idx, "from app.core.structured_logger import create_logger, LogCategory")
    
    return '\n'.join(lines)


def add_logger_to_init(content: str, agent_name: str, category: str = "AGENT") -> str:
    """Add logger initialization to __init__ method"""
    if "self.logger = create_logger" in content:
        return content
    
    # Find __init__ method
    init_pattern = r'(def __init__\(self.*?\):.*?)(self\.\w+\s*=)'
    
    def replacer(match):
        init_signature = match.group(1)
        first_assignment = match.group(2)
        
        logger_line = f'\n        self.logger = create_logger("{agent_name}", LogCategory.{category})\n        '
        
        return init_signature + logger_line + first_assignment
    
    content = re.sub(init_pattern, replacer, content, count=1, flags=re.DOTALL)
    
    # Add agent_started() call at end of __init__
    if "self.logger.agent_started()" not in content:
        # Find end of __init__ (before next method)
        init_end_pattern = r'(def __init__\(self.*?\n(?:.*?\n)*?)(    def \w+)'
        
        def add_started(match):
            init_body = match.group(1)
            next_method = match.group(2)
            
            return init_body + "\n        self.logger.agent_started()\n\n" + next_method
        
        content = re.sub(init_end_pattern, add_started, content, count=1, flags=re.DOTALL)
    
    return content


def main():
    """Add logging to all agents"""
    base_dir = Path(__file__).resolve().parents[2]
    
    agent_names = {
        "coo.py": "COO",
        "cmo.py": "CMO",
        "clo.py": "CLO",
        "cso.py": "CSO",
        "chro.py": "CHRO",
        "cdo.py": "CDO",
        "cro.py": "CRO",
        "cio.py": "CIO",
        "auto_coder.py": "AutoCoder",
        "evaluator.py": "Evaluator",
        "compliance_engine.py": "ComplianceEngine",
        "auditor.py": "Auditor",
        "navigate_bot.py": "NavigateBot",
        "forge.py": "Forge",
    }
    
    for agent_file in AGENTS_TO_UPDATE:
        file_path = base_dir / agent_file
        
        if not file_path.exists():
            print(f"⚠️ File not found: {agent_file}")
            continue
        
        agent_name = agent_names.get(file_path.name, file_path.stem.upper())
        
        print(f"📝 Adding logging to {agent_name}...")
        
        try:
            content = file_path.read_text(encoding='utf-8')
            
            # Add import
            content = add_logging_import(content)
            
            # Add logger to __init__
            category = "SERVICE" if "forge.py" in agent_file else "AGENT"
            content = add_logger_to_init(content, agent_name, category)
            
            # Write back
            file_path.write_text(content, encoding='utf-8')
            
            print(f"   ✅ {agent_name} updated")
            
        except Exception as e:
            print(f"   ❌ Failed to update {agent_name}: {e}")
    
    print("\n✅ Logging integration complete!")


if __name__ == "__main__":
    main()
