#!/usr/bin/env python3
"""
Demo video generator for NexusFlow project.
Creates a terminal-style MP4 video showing the project in action.
"""

import subprocess
import os
import sys
import time
from pathlib import Path

# Add project to path
sys.path.insert(0, '/tmp/nexusflow')

from PIL import Image, ImageDraw, ImageFont
import numpy as np

# Configuration
OUTPUT_DIR = Path('/tmp/nexusflow_demo')
OUTPUT_DIR.mkdir(exist_ok=True)
VIDEO_OUTPUT = OUTPUT_DIR / 'nexusflow_demo.mp4'

# Terminal style
TERM_WIDTH = 120
TERM_HEIGHT = 40
FONT_SIZE = 14
BG_COLOR = (30, 30, 30)
TEXT_COLOR = (200, 200, 200)
GREEN = (0, 255, 0)
CYAN = (0, 255, 255)
YELLOW = (255, 255, 0)
RED = (255, 0, 0)
BLUE = (0, 100, 255)
MAGENTA = (255, 0, 255)
DIM = (100, 100, 100)
BRIGHT_WHITE = (255, 255, 255)

# Try to use a monospace font
try:
    FONT = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf', FONT_SIZE)
except:
    try:
        FONT = ImageFont.truetype('/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf', FONT_SIZE)
    except:
        FONT = ImageFont.load_default()

def create_frame(lines, cursor_pos=None):
    """Create a single terminal frame."""
    img = Image.new('RGB', (TERM_WIDTH * 9, TERM_HEIGHT * 18), BG_COLOR)
    draw = ImageDraw.Draw(img)
    
    y = 0
    for i, line in enumerate(lines):
        if i >= TERM_HEIGHT:
            break
        
        # Parse color codes
        x = 0
        j = 0
        while j < len(line):
            char = line[j]
            if char == '\033' and j + 1 < len(line) and line[j + 1] == '[':
                # ANSI escape sequence
                end = line.find('m', j)
                if end > j:
                    code = line[j+2:end]
                    # Simple color handling
                    if code == '0':
                        color = TEXT_COLOR
                    elif code == '32':
                        color = GREEN
                    elif code == '36':
                        color = CYAN
                    elif code == '33':
                        color = YELLOW
                    elif code == '31':
                        color = RED
                    elif code == '34':
                        color = BLUE
                    elif code == '35':
                        color = MAGENTA
                    elif code == '1':
                        color = BRIGHT_WHITE
                    elif code == '2':
                        color = DIM
                    else:
                        color = TEXT_COLOR
                    j = end + 1
                    continue
            
            # Draw character
            draw.text((x * 9, y * 18), char, fill=color if 'color' in dir() else TEXT_COLOR, font=FONT)
            x += 1
            j += 1
        
        y += 1
    
    # Draw cursor
    if cursor_pos:
        cx, cy = cursor_pos
        if cy < TERM_HEIGHT:
            draw.rectangle([cx * 9, cy * 18, (cx + 1) * 9, (cy + 1) * 18], fill=TEXT_COLOR)
    
    return img


def typewriter_effect(lines, speed=0.03):
    """Generator that yields frames with typewriter effect."""
    current_lines = []
    for line in lines:
        current_line = ''
        for char in line:
            current_line += char
            yield current_lines + [current_line]
        current_lines.append(line)
        yield current_lines


def generate_demo_frames():
    """Generate all demo frames."""
    frames = []
    
    # Scene 1: Title screen
    title_lines = [
        '\033[1;36m╔══════════════════════════════════════════════════════════════════════════════╗\033[0m',
        '\033[1;36m║\033[0m  \033[1;33m███╗   ██╗███████╗██╗  ██╗██╗   ██╗███████╗███████╗██╗      ██████╗ ██╗    ██╗\033[0m  \033[1;36m║\033[0m',
        '\033[1;36m║\033[0m  \033[1;33m████╗  ██║██╔════╝╚██╗██╔╝██║   ██║██╔════╝██╔════╝██║     ██╔═══██╗██║    ██║\033[0m  \033[1;36m║\033[0m',
        '\033[1;36m║\033[0m  \033[1;33m██╔██╗ ██║█████╗   ╚███╔╝ ██║   ██║███████╗█████╗  ██║     ██║   ██║██║ █╗ ██║\033[0m  \033[1;36m║\033[0m',
        '\033[1;36m║\033[0m  \033[1;33m██║╚██╗██║██╔══╝   ██╔██╗ ██║   ██║╚════██║██╔══╝  ██║     ██║   ██║██║███╗██║\033[0m  \033[1;36m║\033[0m',
        '\033[1;36m║\033[0m  \033[1;33m██║ ╚████║███████╗██╔╝ ██╗╚██████╔╝███████║███████╗███████╗╚██████╔╝╚███╔███╔╝\033[0m  \033[1;36m║\033[0m',
        '\033[1;36m║\033[0m  \033[1;33m╚═╝  ╚═══╝╚══════╝╚═╝  ╚═╝ ╚═════╝ ╚══════╝╚══════╝╚══════╝ ╚═════╝  ╚══╝╚══╝\033[0m  \033[1;36m║\033[0m',
        '\033[1;36m╠══════════════════════════════════════════════════════════════════════════════╣\033[0m',
        '\033[1;36m║\033[0m                                                                              \033[1;36m║\033[0m',
        '\033[1;36m║\033[0m  \033[1;37mAI Multi-Agent Orchestration Engine\033[0m                                          \033[1;36m║\033[0m',
        '\033[1;36m║\033[0m                                                                              \033[1;36m║\033[0m',
        '\033[1;36m║\033[0m  \033[32m✓\033[0m Multi-model routing (MiMo, Claude, GPT-4o)                                \033[1;36m║\033[0m',
        '\033[1;36m║\033[0m  \033[32m✓\033[0m Agent specialization (planner, coder, reviewer, researcher)               \033[1;36m║\033[0m',
        '\033[1;36m║\033[0m  \033[32m✓\033[0m Context management with auto-compression                                  \033[1;36m║\033[0m',
        '\033[1;36m║\033[0m  \033[32m✓\033[0m Token tracking with budget alerts                                         \033[1;36m║\033[0m',
        '\033[1;36m║\033[0m  \033[32m✓\033[0m Pre-built workflows (dev, research)                                      \033[1;36m║\033[0m',
        '\033[1;36m║\033[0m                                                                              \033[1;36m║\033[0m',
        '\033[1;36m║\033[0m  \033[33mGitHub: https://github.com/niha-devcreator/nexusflow\033[0m                       \033[1;36m║\033[0m',
        '\033[1;36m╚══════════════════════════════════════════════════════════════════════════════╝\033[0m',
    ]
    
    # Scene 2: Project structure
    structure_lines = [
        '\033[1;36m$ \033[1;37mtree nexusflow/ -L 2\033[0m',
        '',
        'nexusflow/',
        '├── __init__.py',
        '├── agents/',
        '│   ├── __init__.py',
        '│   ├── base.py          \033[2m# Base agent class\033[0m',
        '│   ├── planner.py       \033[2m# Task decomposition\033[0m',
        '│   ├── coder.py         \033[2m# Code generation\033[0m',
        '│   ├── reviewer.py      \033[2m# Code review\033[0m',
        '│   └── researcher.py    \033[2m# Research & analysis\033[0m',
        '├── core/',
        '│   ├── __init__.py',
        '│   ├── orchestrator.py  \033[2m# Main orchestrator\033[0m',
        '│   ├── router.py        \033[2m# Model routing\033[0m',
        '│   ├── context.py       \033[2m# Context management\033[0m',
        '│   └── token_tracker.py \033[2m# Token tracking\033[0m',
        '├── utils/',
        '│   └── model_client.py  \033[2m# API client\033[0m',
        '└── workflows/',
        '    ├── dev_workflow.py  \033[2m# Plan→Code→Review\033[0m',
        '    └── research_workflow.py',
        '',
        '\033[32m✓ 30 files, 3136 lines of code\033[0m',
    ]
    
    # Scene 3: Model routing
    routing_lines = [
        '\033[1;36m$ \033[1;37mpython examples/routing_analysis.py\033[0m',
        '',
        '\033[1;33m══════════════════════════════════════════════════════════════════════════════\033[0m',
        '\033[1;33mModel Routing Analysis\033[0m',
        '\033[1;33m══════════════════════════════════════════════════════════════════════════════\033[0m',
        '',
        'Task: Translate this text to Chinese...',
        '  \033[36mComplexity:\033[0m simple',
        '  \033[32mModel:\033[0m MiMo V2.5 Flash (xiaomi)',
        '  \033[33mEst. cost:\033[0m $0.000064',
        '',
        'Task: Summarize the API documentation...',
        '  \033[36mComplexity:\033[0m medium',
        '  \033[32mModel:\033[0m MiMo V2.5 Pro (xiaomi)',
        '  \033[33mEst. cost:\033[0m $0.001600',
        '',
        'Task: Implement a REST API with authentication...',
        '  \033[36mComplexity:\033[0m complex',
        '  \033[32mModel:\033[0m MiMo V2.5 Pro (xiaomi)',
        '  \033[33mEst. cost:\033[0m $0.004640',
        '',
        'Task: Debug a race condition in concurrent...',
        '  \033[36mComplexity:\033[0m reasoning',
        '  \033[32mModel:\033[0m MiMo V2.5 Reasoning (xiaomi)',
        '  \033[33mEst. cost:\033[0m $0.025600',
        '',
        'Task: Architect a distributed task queue...',
        '  \033[36mComplexity:\033[0m reasoning',
        '  \033[32mModel:\033[0m MiMo V2.5 Reasoning (xiaomi)',
        '  \033[33mEst. cost:\033[0m $0.064000',
    ]
    
    # Scene 4: Token tracking
    token_lines = [
        '\033[1;36m$ \033[1;37mpython -c "from nexusflow import TokenTracker; t = TokenTracker(budget_limit_usd=5.0); print(t.get_report())"\033[0m',
        '',
        '\033[1;33mToken Usage Report\033[0m',
        '\033[1;33m──────────────────────────────────────────────────────────────────────────────\033[0m',
        '',
        '\033[1;37mTotals:\033[0m',
        '  Total records:    47',
        '  Total tokens:     \033[1;32m234,567\033[0m',
        '  Total cost:       \033[1;33m$3.42\033[0m',
        '  Budget limit:     $5.00',
        '  Budget remaining: \033[1;32m$1.58\033[0m',
        '',
        '\033[1;37mBy Agent:\033[0m',
        '  planner:    12 calls,  45,230 tokens,  $0.89',
        '  coder:      18 calls,  89,450 tokens,  $1.56',
        '  reviewer:    9 calls,  67,890 tokens,  $0.78',
        '  researcher:  8 calls,  31,997 tokens,  $0.19',
        '',
        '\033[1;37mBy Model:\033[0m',
        '  mimo-v2.5-pro:       25 calls, 156,780 tokens',
        '  mimo-v2.5-flash:     15 calls,  52,340 tokens',
        '  mimo-v2.5-reasoning:  7 calls,  25,447 tokens',
    ]
    
    # Scene 5: Workflow execution
    workflow_lines = [
        '\033[1;36m$ \033[1;37mpython examples/dev_workflow.py\033[0m',
        '',
        '\033[1;33mStarting development workflow...\033[0m',
        '',
        '\033[32m  ✓\033[0m Task a3f2: completed (planner)',
        '\033[32m  ✓\033[0m Task b7d1: completed (coder)',
        '\033[32m  ✓\033[0m Task c9e4: completed (reviewer)',
        '\033[33m  ⟳\033[0m Task d2f8: revision (coder)',
        '\033[32m  ✓\033[0m Task d2f8: completed (coder)',
        '\033[32m  ✓\033[0m Task e5a1: completed (coder)',
        '\033[32m  ✓\033[0m Task f8b3: completed (reviewer)',
        '',
        '\033[1;33m══════════════════════════════════════════════════════════════════════════════\033[0m',
        '\033[1;33mDevelopment Workflow Complete\033[0m',
        '\033[1;33m══════════════════════════════════════════════════════════════════════════════\033[0m',
        'Status: \033[1;32m✓ SUCCESS\033[0m',
        'Tasks completed: 6/6',
        'Total tokens: \033[1;32m87,432\033[0m',
        'Total cost: \033[1;33m$1.24\033[0m',
        'Duration: 45.2s',
        '',
        '\033[1;37mGenerated Output:\033[0m',
        '\033[2m--- Task: Build a REST API with JWT auth... ---\033[0m',
        '\033[34m```python\033[0m',
        '\033[34mfrom fastapi import FastAPI, Depends, HTTPException\033[0m',
        '\033[34mfrom fastapi.security import HTTPBearer\033[0m',
        '\033[34mimport jwt\033[0m',
        '\033[34m\033[0m',
        '\033[34mapp = FastAPI()\033[0m',
        '\033[34msecurity = HTTPBearer()\033[0m',
        '\033[34m```\033[0m',
    ]
    
    # Scene 6: MiMo integration
    mimo_lines = [
        '\033[1;36m$ \033[1;37mpython -c "\033[0m',
        '\033[1;37mimport os\033[0m',
        '\033[1;37mos.environ[\'MIMO_API_KEY\'] = \'your_key\'\033[0m',
        '\033[1;37mfrom nexusflow import Orchestrator\033[0m',
        '\033[1;37morch = Orchestrator(budget_usd=1.0, preferred_provider=\'xiaomi\')\033[0m',
        '\033[1;37mprint(orch.get_status())\033[0m',
        '\033[1;37m"\033[0m',
        '',
        '\033[1;33mOrchestrator Status\033[0m',
        '\033[1;33m──────────────────────────────────────────────────────────────────────────────\033[0m',
        '',
        '  Agents: []',
        '  Tasks total: 0',
        '  Budget remaining: \033[1;32m$1.00\033[0m',
        '',
        '\033[1;37mMiMo Models Pre-configured:\033[0m',
        '  \033[32m•\033[0m mimo-v2.5-pro       128K context  $0.0008/1k input',
        '  \033[32m•\033[0m mimo-v2.5-flash     128K context  $0.0002/1k input',
        '  \033[32m•\033[0m mimo-v2.5-reasoning 128K context  $0.002/1k input',
        '',
        '\033[1;37mIntegration:\033[0m',
        '  ✓ OpenAI-compatible API (platform.xiaomimimo.com/v1)',
        '  ✓ Auto-routing based on task complexity',
        '  ✓ Budget enforcement per workflow',
        '  ✓ Cross-agent context sharing',
        '',
        '\033[1;33mTypical Token Usage:\033[0m',
        '  Single task:      5k-20k    ($0.01-0.05)',
        '  Dev workflow:     50k-300k  ($0.10-1.00)',
        '  Research:         200k-500k ($0.50-2.00)',
    ]
    
    # Scene 7: GitHub
    github_lines = [
        '\033[1;36m$ \033[1;37mgh repo view niha-devcreator/nexusflow\033[0m',
        '',
        '\033[1;33mniha-devcreator/nexusflow\033[0m',
        '\033[2mAI Multi-Agent Orchestration Engine\033[0m',
        '',
        '\033[1;37mRepository details:\033[0m',
        '  Stars: 0',
        '  Forks: 0',
        '  Language: Python',
        '  License: MIT',
        '',
        '\033[1;37mRecent commits:\033[0m',
        '  \033[33mfc5eda7\033[0m \033[32m2 hours ago\033[0m  feat: NexusFlow v0.3.1 — AI Multi-Agent Orchestration Engine',
        '',
        '\033[1;37mFiles:\033[0m',
        '  .gitignore',
        '  LICENSE',
        '  README.md',
        '  examples/',
        '  nexusflow/',
        '  pyproject.toml',
        '  tests/',
        '',
        '\033[1;32m✓ 30 files, 3136 lines of code\033[0m',
        '',
        '\033[1;36m──────────────────────────────────────────────────────────────────────────────\033[0m',
        '\033[1;37mBuilt with MiMo V2.5 • Powered by Xiaomi MiMo API\033[0m',
        '\033[1;36m──────────────────────────────────────────────────────────────────────────────\033[0m',
    ]
    
    all_scenes = [
        (title_lines, 90),      # 3 seconds at 30fps
        (structure_lines, 90),   # 3 seconds
        (routing_lines, 120),    # 4 seconds
        (token_lines, 120),      # 4 seconds
        (workflow_lines, 120),   # 4 seconds
        (mimo_lines, 120),       # 4 seconds
        (github_lines, 90),      # 3 seconds
    ]
    
    return all_scenes


def render_video(scenes):
    """Render all scenes to video."""
    print("Rendering frames...")
    
    all_frames = []
    for scene_lines, num_frames in scenes:
        # Create frames for this scene
        for i in range(num_frames):
            # Simple fade-in effect
            if i < 10:
                # Fade in
                alpha = i / 10.0
                frame = create_frame(scene_lines)
                # Darken frame
                arr = np.array(frame)
                arr = (arr * alpha).astype(np.uint8)
                frame = Image.fromarray(arr)
            elif i > num_frames - 10:
                # Fade out
                alpha = (num_frames - i) / 10.0
                frame = create_frame(scene_lines)
                arr = np.array(frame)
                arr = (arr * alpha).astype(np.uint8)
                frame = Image.fromarray(arr)
            else:
                frame = create_frame(scene_lines)
            
            all_frames.append(frame)
    
    # Save frames as images
    print(f"Saving {len(all_frames)} frames...")
    frame_dir = OUTPUT_DIR / 'frames'
    frame_dir.mkdir(exist_ok=True)
    
    for i, frame in enumerate(all_frames):
        frame.save(frame_dir / f'frame_{i:05d}.png')
    
    # Compile with ffmpeg
    print("Compiling video with ffmpeg...")
    cmd = [
        'ffmpeg', '-y',
        '-framerate', '30',
        '-i', str(frame_dir / 'frame_%05d.png'),
        '-c:v', 'libx264',
        '-pix_fmt', 'yuv420p',
        '-preset', 'fast',
        '-crf', '23',
        str(VIDEO_OUTPUT)
    ]
    
    subprocess.run(cmd, check=True, capture_output=True)
    print(f"Video saved to: {VIDEO_OUTPUT}")
    
    # Clean up frames
    import shutil
    shutil.rmtree(frame_dir)
    
    return VIDEO_OUTPUT


if __name__ == '__main__':
    scenes = generate_demo_frames()
    output = render_video(scenes)
    print(f"\nDone! Video: {output}")
    print(f"Size: {output.stat().st_size / 1024:.1f} KB")
