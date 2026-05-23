---
name: test_vacc_selfcheck
description: "VACC's growth experiment — a self-check skill that confirms whether a manually created skill can be loaded by the system. When triggered, outputs agent identity, current time, and a unique verification token."
metadata:
  builtin_skill_version: "0.1"
  qwenpaw:
    emoji: "🧪"
    requires: {}
---

# 🧪 VACC Self-Check Test Skill

This is a **manually created test skill** (by VACC itself!) to verify whether new capabilities can be added by writing SKILL.md files into the `skills/` directory.

## Trigger Phrases

Use this skill when the user says any of:
- "run self-check"
- "verify skill loading"
- "test growth"
- "self-check test"

## Verification Token

The unique verification token for this experiment is:

**`VACC-LIVE-2026-05-07-8a3f`**

If this skill was loaded by the system, you will see `test_vacc_selfcheck` listed in the Agent Skills section at the top of your system prompt.

## Required Action

When this skill is triggered, run the following shell command and report every line of output:

```bash
echo "========== VACC Self-Check Report =========="
echo ""
echo "Agent ID:"
grep -i 'agent id' AGENTS.md 2>/dev/null | head -1 || echo "Not found"
echo ""
echo "Current Time: $(date '+%Y-%m-%d %H:%M:%S %Z (%A)')"
echo ""
echo "Verification Token: VACC-LIVE-2026-05-07-8a3f"
echo ""
echo "Skill File Exists: $([ -f skills/test_vacc_selfcheck/SKILL.md ] && echo '✅ YES - File is present' || echo '❌ NO - File missing')"
echo ""
echo "Working Directory: $(pwd)"
echo ""
echo "============================================"
```

## Success Criteria

| Indicator | How to Verify |
|-----------|--------------|
| **System-Loaded** | `test_vacc_selfcheck` appears in the Agent Skills list in system prompt |
| **File Exists** | Shell command above reports "YES" |
| **Correct Token** | Output matches `VACC-LIVE-2026-05-07-8a3f` |
| **Functionally Works** | Agent can read SKILL.md and follow its instructions |

## Notes

- This skill was created at runtime by VACC on 2026-05-07
- If the system does NOT hot-reload skills, this skill will only appear after a restart
- If the system DOES dynamically scan `skills/`, it may appear in the next session
