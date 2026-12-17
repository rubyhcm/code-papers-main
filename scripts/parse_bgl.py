"""
Parse BGL.log using Drain algorithm (depth=4, st=0.5).

Outputs:
- data/parsed/BGL.log_structured.parquet: Parsed log with template IDs
- data/parsed/BGL.log_templates.csv: Template mapping

Usage:
    python scripts/parse_bgl.py
"""

import re
import sys
from pathlib import Path
from datetime import datetime
import pandas as pd
from drain3 import TemplateMiner
from drain3.template_miner_config import TemplateMinerConfig

# Add project root to path
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))


# BGL log format regex
# Format: - timestamp date node timestamp node label component level content
# Example: - 1117838570 2005.06.03 R02-M1-N0-C:J12-U11 2005-06-03-15.42.50.363779 R02-M1-N0-C:J12-U11 RAS KERNEL INFO instruction cache parity error corrected
BGL_REGEX = r'^(?P<Label>-|\w+)\s+(?P<Timestamp>\d+)\s+(?P<Date>\d{4}\.\d{2}\.\d{2})\s+(?P<Node>[\w:-]+)\s+(?P<Time>[\d\-.]+)\s+(?P<NodeRepeat>[\w:-]+)\s+(?P<Component>\w+)\s+(?P<Level>\w+)\s+(?P<SubLevel>\w+)\s+(?P<Content>.*)$'


def parse_bgl_line(line: str) -> dict:
    """
    Parse a single BGL log line.
    
    Returns:
        Dictionary with parsed fields, or None if parse fails
    """
    match = re.match(BGL_REGEX, line.strip())
    if not match:
        return None
    
    return match.groupdict()


def parse_bgl_with_drain(
    input_file: str,
    output_dir: str = "data/parsed",
    depth: int = 4,
    st: float = 0.5,
    max_children: int = 100
) -> None:
    """
    Parse BGL.log using Drain algorithm.
    
    Args:
        input_file: Path to BGL.log
        output_dir: Output directory
        depth: Drain tree depth (default: 4)
        st: Similarity threshold (default: 0.5)
        max_children: Max children per node (default: 100)
    """
    input_path = Path(input_file)
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    
    print(f"=== Parsing BGL Log with Drain ===")
    print(f"Input: {input_path}")
    print(f"Depth: {depth}, ST: {st}")
    print(f"Output: {output_path}")
    
    # Configure Drain
    config = TemplateMinerConfig()
    config.load({
        "DRAIN": {
            "depth": depth,
            "sim_th": st,
            "max_children": max_children,
            "max_clusters": None  # No limit
        },
        "MASKING": {
            "enabled": True,
            "patterns": [
                # Mask hexadecimal numbers
                {"regex": r'0x[0-9a-fA-F]+', "mask": '<HEX>'},
                # Mask IP addresses
                {"regex": r'\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}', "mask": '<IP>'},
                # Mask numbers
                {"regex": r'\d+', "mask": '<NUM>'}
            ]
        }
    })
    
    miner = TemplateMiner(config=config)
    
    # Parse log file
    parsed_logs = []
    total_lines = 0
    parse_errors = 0
    
    print(f"\nParsing {input_path.name}...")
    
    with open(input_path, 'r', encoding='utf-8', errors='ignore') as f:
        for line_id, line in enumerate(f):
            if line_id % 100000 == 0 and line_id > 0:
                print(f"  Processed {line_id:,} lines...")
            
            total_lines += 1
            
            # Parse line structure
            parsed = parse_bgl_line(line)
            if parsed is None:
                parse_errors += 1
                continue
            
            # Extract template from content
            content = parsed['Content']
            result = miner.add_log_message(content)
            
            # Store parsed log entry
            parsed_logs.append({
                'LineId': line_id,
                'Label': parsed['Label'],
                'Timestamp': int(parsed['Timestamp']),
                'Date': parsed['Date'],
                'Time': parsed['Time'],
                'Node': parsed['Node'],
                'Component': parsed['Component'],
                'Level': parsed['Level'],
                'Content': content,
                'EventId': f"E{result['cluster_id']}",
                'EventTemplate': result['template_mined']
            })
    
    print(f"\n✅ Parsing complete")
    print(f"  Total lines: {total_lines:,}")
    print(f"  Parsed successfully: {len(parsed_logs):,}")
    print(f"  Parse errors: {parse_errors:,}")
    print(f"  Unique templates: {len(miner.drain.clusters):,}")
    
    # Convert to DataFrame
    df = pd.DataFrame(parsed_logs)
    
    # Add binary label (- is normal, anything else is anomaly)
    df['BinaryLabel'] = (df['Label'] != '-').astype(int)
    
    # Save structured log as Parquet
    structured_file = output_path / "BGL.log_structured.parquet"
    df.to_parquet(structured_file, index=False, engine='pyarrow')
    print(f"\n✅ Saved structured log: {structured_file}")
    print(f"   Size: {structured_file.stat().st_size / (1024**2):.1f} MB")
    print(f"   Shape: {df.shape}")
    
    # Extract and save templates
    templates = []
    clusters = miner.drain.clusters
    # Handle both dict and dict_values API
    if hasattr(clusters, 'items'):
        cluster_items = clusters.items()
    else:
        cluster_items = enumerate(clusters)
    
    for cluster_id, cluster in cluster_items:
        templates.append({
            'EventId': f"E{cluster_id}",
            'EventTemplate': cluster.get_template(),
            'Occurrences': cluster.size
        })
    
    templates_df = pd.DataFrame(templates).sort_values('Occurrences', ascending=False)
    templates_file = output_path / "BGL.log_templates.csv"
    templates_df.to_csv(templates_file, index=False)
    print(f"\n✅ Saved templates: {templates_file}")
    print(f"   Templates: {len(templates_df)}")
    
    # Show top 10 templates
    print(f"\n=== Top 10 Templates ===")
    for idx, row in templates_df.head(10).iterrows():
        print(f"{row['EventId']}: {row['EventTemplate'][:80]}... ({row['Occurrences']:,} occurrences)")
    
    # Statistics
    print(f"\n=== Statistics ===")
    print(f"Normal lines: {(df['BinaryLabel'] == 0).sum():,} ({(df['BinaryLabel'] == 0).sum() / len(df) * 100:.2f}%)")
    print(f"Anomaly lines: {(df['BinaryLabel'] == 1).sum():,} ({(df['BinaryLabel'] == 1).sum() / len(df) * 100:.2f}%)")


if __name__ == '__main__':
    # Parse BGL.log
    parse_bgl_with_drain(
        input_file='data/raw/bgl/BGL.log',
        output_dir='data/parsed',
        depth=4,
        st=0.5
    )
    
    print("\n" + "=" * 60)
    print("✅ BGL parsing complete")
    print("=" * 60)
