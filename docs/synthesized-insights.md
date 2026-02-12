# Synthesized Insights Feature

## Goal
Automatically learn from conversation history and surface useful patterns/insights.

## Implementation Summary

### What We Extract
1. **Architectural patterns** (how you structure code)
2. **Problem-solutions** (bugs you've hit + fixes)
3. **Decisions** (why you chose X over Y)
4. **Learning progression** (what you're exploring)

### How Synthesis Works

**When:** After every session (SessionEnd hook)

**Process:**
1. Read last session (~30k tokens)
2. Read insights/index.md (~3k tokens)
3. Claude synthesizes updates
4. Updates specific markdown files + index

**Token Budget:** ~33k tokens per synthesis (well under 200k limit)

### Storage Structure

```
~/.cc-recall/insights/
├── index.md              # Lightweight catalog (always load)
├── architectural/        # Pattern files (load on demand)
├── problems/            # Solution files (load on demand)
├── decisions/           # Decision files (load on demand)
└── learning/            # Learning progression (load on demand)
```

### How Retrieval Works

**Layer 1: Index (Always Loaded)**
- At session start: Load insights/index.md (~3k tokens)
- Shows WHAT exists (summaries, not full details)
- Claude sees catalog of available knowledge

**Layer 2: Details (Load on Demand)**
- When relevant: Claude loads specific category files
- User explicit: `/insights <query>` command
- Progressive disclosure: Only fetch what's needed

## Key Design Decisions

### ✅ Decided

1. **Scope:** Extract all four types (architectural, problems, decisions, learning)
2. **Trigger:** Automatic after every session
3. **Storage:** Markdown files (no vector DB needed for insights)
4. **Retrieval:** Progressive disclosure (index → details)
5. **Quality:** Show raw evidence, no confidence scores

### Storage Format

**Markdown-based:**
- LLMs can read directly (no preprocessing)
- Version-controllable
- Human-readable
- No vector DB needed for insights layer

**Deduplication:**
- Canonical source + cross-references
- Check index before creating new files
- Update existing insights, don't duplicate

## Complementary to Skills

**Skills:** How to do tasks (generic procedures)
**Insights:** Your way of thinking (personal patterns)

Skills + Insights = Personalized execution

## How It Works

### **Three-Way Synthesis System**

**1. Automatic (Every 20 Prompts)**
- **Hook:** `UserPromptSubmit`
- **Script:** `hooks/prompt-counter-synthesize.sh`
- **Trigger:** Counts prompts, synthesizes every 20th prompt
- **Mode:** Background, non-blocking
- **State:** Tracked in `~/.cc-recall/prompt-count.json`

**2. Suggested (At Milestones)**
- **Source:** `~/.claude/CLAUDE.md`
- **Trigger:** Claude suggests synthesis after significant work
- **Examples:** After solving problems, making decisions, completing features
- **User action:** Run `/synthesize` when suggested

**3. Manual (User Control)**
- **Command:** `/synthesize`
- **Location:** `~/.claude/commands/synthesize.md`
- **Use:** Anytime you want to capture insights
- **Mode:** Interactive, immediate

### **Configuration**

All hooks configured in `~/.claude/settings.local.json`:

```json
{
  "hooks": {
    "UserPromptSubmit": [{
      "command": "~/memory-projects/cc-recall/hooks/prompt-counter-synthesize.sh",
      "timeout": 5
    }],
    "SessionEnd": [{
      "command": "~/memory-projects/cc-recall/hooks/session-end-index.sh",
      "timeout": 30
    }]
  }
}
```

### **State Tracking**

```bash
# Prompt counter state
~/.cc-recall/prompt-count.json

# Synthesis logs
~/.cc-recall/synthesis.log

# Insights output
~/memory-projects/cc-recall/insights/index.md
```

## Commands

```bash
# Manual synthesis (incremental)
uv run synthesize-insights --incremental

# Or use the slash command
/synthesize

# Check synthesis logs
tail -f ~/.cc-recall/synthesis.log

# Check prompt counter
cat ~/.cc-recall/prompt-count.json

# Full backfill (already done)
uv run backfill-auto --auto
```

## Design Principles

- Markdown over vector DB (simpler, sufficient)
- Progressive disclosure (index → details)
- Show evidence, let users decide
- Automatic extraction (no manual curation)
- Complementary to skills (not duplicating)
